"""Shot renderer. Each shot is one resumable checkpoint: segments/shot_NNNN.mp4 + .json (written last)."""
import hashlib, json, math, os, subprocess, zlib
from pathlib import Path
import numpy as np
import skia
from engine import chars, contact, inserts, life, sets, gl, staging
from engine.cast import CAST
from engine.timeline import FPS

W, H = gl.W, gl.H
ENGINE = Path(__file__).parent

def code_hash():
    h = hashlib.sha256()
    for n in ("chars.py", "cast.py", "sets.py", "gl.py", "inserts.py", "render.py", "contact.py", "staging.py", "life.py"):
        h.update((ENGINE / n).read_bytes())
    return h.hexdigest()[:12]

def shot_key(shot, extra):
    clean = {k: v for k, v in shot.items() if k not in ("sfx", "phrase", "talk")}
    return hashlib.sha256(json.dumps([clean, extra], sort_keys=True).encode()).hexdigest()[:16]

# ------------------------------------------------------------ camera
def actor_pos(a, lt):
    return a["x"] + a["vx"] * lt, a["z"] + a["vz"] * lt

def step_height(shot, z):
    return .2 if shot["set"] in ("cafe", "cafe_night") and z < -.95 else 0.0   # barista step

def head_y(cid, a):
    ch = CAST[cid]
    sitting = a["action"].startswith("sit")
    upm = ch["height"] / 600
    hip = (a["seat_top"] + contact.PELVIS) / upm if "seat_top" in a else (130 if sitting else 215) * ch.get("legs", 1.0)
    return (hip + 165 + 108) * upm, upm

FRAMING = {  # visible height (m), aim point below head centre (m), camera height offset, yaw deg
    "W": (3.7, .75, .75, 8), "F": (2.35, .55, .25, -7), "M": (1.55, .22, .08, 6), "C": (1.08, .05, .03, -5),
    "X": (.78, -.01, 0, 3), "TWO": (1.9, .34, .15, 0), "OTS": (1.55, .18, .12, 0), "HI": (2.6, .5, 1.9, 14), "LOW": (1.45, .12, -.55, -8),
}
CARS = {"cab1": (-3.6, 1.05, -.6), "cab2": (2.6, 1.05, -.6)}

def camera(shot, lt, dur, punch):
    parts = shot["cam"].split(":")
    kind, focus = parts[0], parts[1].split("+")
    move = parts[2] if len(parts) > 2 else "push"
    vis, drop, lift, yaw = FRAMING[kind]
    cast = shot["cast"]
    pts = []
    for f in focus:
        if f in CARS:
            pts.append(CARS[f]); vis, drop, yaw = 2.6, 0, (10 if f == "cab1" else -10)
        else:
            a = cast[f]; x, z = actor_pos(a, lt if move not in ("still",) else 0)
            pts.append((x, head_y(f, a)[0] + step_height(shot, z), z))
    aim = np.mean(pts, axis=0)
    if len(pts) > 1:
        spread = max(p[0] for p in pts) - min(p[0] for p in pts)
        vis = max(vis, (spread + .9) * 9 / 16)
    if kind == "OTS":
        aim = np.array(pts[0])
    aim = aim - np.array([0, drop - shot.get("lift", 0.0), 0])
    if punch:
        vis *= .78
        aim[1] += (pts[0][1] - aim[1]) * .35
        yaw = -yaw * 1.3
    fov = 34.0
    p = min(1, lt / max(dur, .1))
    dist = vis / 2 / math.tan(math.radians(fov) / 2)
    dist *= {"push": 1.05 - .1 * p, "pull": .93 + .12 * p}.get(move, 1.0)
    yaw = math.radians(yaw)
    ex, ez = aim[0] + math.sin(yaw) * dist, aim[2] + math.cos(yaw) * dist
    ey = max(.25, aim[1] + lift)
    tgt = aim.copy()
    side = np.array([math.cos(yaw), 0, -math.sin(yaw)])
    if move == "panr":
        tgt += side * (p - .5) * vis * .22
    if move == "panl":
        tgt -= side * (p - .5) * vis * .22
    if move == "tiltu":
        tgt[1] += (p - .65) * vis * .2
    if move == "tiltd":
        tgt[1] -= (p - .65) * vis * .2
    roll = 0.0
    if move == "shake":
        k = max(.25, 1 - p * 1.4) * vis * .012
        tgt = tgt + np.array([math.sin(lt * 47) * k, math.cos(lt * 39) * k, 0])
        roll = math.sin(lt * 31) * .008
    return (float(ex), float(ey), float(ez)), tuple(map(float, tgt)), fov, roll

# ------------------------------------------------------------ one frame
class Frames:
    def __init__(s, envelope):
        s.gl, s.env, s.sets, s.staged = gl.Renderer(), envelope, {}, {}

    def set(s, name):
        if name not in s.sets:
            s.sets[name] = sets.SETS[name]()
        return s.sets[name]

    def stage(s, shot, punch):
        """Apply the contact and staging rules to a shot (cached; the input shot is not modified)."""
        k = (shot["id"], punch)
        if k not in s.staged:
            cast, chairs = contact.resolve(shot["cast"], s.set(shot["set"]).seats)
            sh = dict(shot, cast=cast)
            dur = (shot["f1"] - shot["f0"]) / FPS
            eye, tgt, fov, _ = camera(sh, dur / 2, dur, punch)
            vp = gl.perspective(fov, W / H) @ gl.look_at(eye, tgt)
            def project(p):
                q = vp @ np.array([*p, 1.0])
                return None if q[3] <= .05 else ((q[0] / q[3] + 1) / 2 * W, (1 - q[1] / q[3]) / 2 * H)
            def head_point(sh_, cid, a):
                x, z = actor_pos(a, dur / 2)
                hy, upm = head_y(cid, a)
                return np.array([x, hy + step_height(sh_, z), z]), upm
            focus = shot["cam"].split(":")[1].split("+")
            taken = [(a["x"], a["z"]) for a in cast.values() if "seat_top" in a]
            free = contact.free_seats(s.set(shot["set"]).seats, taken)
            cast, lift = staging.solve(sh, focus, camera, head_point, project, W, H, free)
            if shot.get("acting"):
                cast.update(life.passers(shot, shot["f0"] / FPS, CAST))
            s.staged[k] = dict(sh, cast=cast, lift=lift), chairs
        return s.staged[k]

    def state(s, shot, cid, a, t, lt, frame):
        """Rig state for one character at one frame."""
        seed = zlib.crc32(cid.encode())
        blink = (frame + seed % 97) % (88 + seed % 41) < 4
        vis = "rest"
        speaker = shot["talk"] == cid
        if speaker or (shot["talk"] is None and "talk" in a["action"]):
            e = s.env[min(frame, len(s.env) - 1)]
            if e > .16:
                vis = ["a", "e", "o", "a", "m", "e"][int(t * 11 + seed % 5) % 6] if e > .3 else "m"
        if shot.get("mouth") is not None and not any(x <= frame < y for x, y in shot["mouth"]):
            vis = "rest"
        action = a["action"]
        hip = (a["seat_top"] + contact.PELVIS) * 600 / CAST[cid]["height"] if "seat_top" in a else None
        turn = a["turn"]
        extra = {}
        if shot.get("acting"):          # opt-in body acting / micro-motion
            bg = cid.startswith("x")
            extra = dict(acting=.7 if bg else 1.0, since=lt)
            speaking = vis != "rest" or speaker
            if not speaking and not a.get("passer") and action in ("stand", "sit", "brief", "talk", "sit_talk"):
                who = shot["talk"] or shot["cam"].split(":")[1].split("+")[0]
                tx = shot["cast"].get(who, {}).get("x", 0.0)
                cue = lt if (shot["w"] or shot["sfx"]) else None
                m = life.behaviour(cid, t, shot["set"], bg, action.startswith("sit"),
                                   1 if tx > a["x"] else -1, cue)
                turn += m["turn"]
                extra.update(mtilt=m["tilt"], mlean=m["lean"], gaze=m["gaze"])
                if m["arm"]:
                    target, ang, hand_shape, prop = life.ARMS[m["arm"]]
                    extra.update(micro=(target, ang, hand_shape, round(m["amount"], 2)))
                    if prop and m["amount"] > .5 and not a.get("prop"):
                        extra["held"] = prop
        return dict(hip=hip, prop=a.get("prop"), **extra, t=t, action=action, expr=a["expr"], turn=max(-1, min(1, turn if action != "back" else 0)),
                    back=action == "back", viseme=vis, blink=blink, tilt=(2.5 * math.sin(t * 7) if vis != "rest" else 0) + extra.pop("mtilt", 0))

    def world(s, shot, t, lt, dur, frame, punch):
        st = s.set(shot["set"])
        shot, chairs = s.stage(shot, punch)
        cam = camera(shot, lt, dur, punch)
        eye, tgt, fov, _ = cam
        vp = gl.perspective(fov, W / H) @ gl.look_at(eye, tgt)
        fwd = np.array(tgt) - np.array(eye)
        yaw = math.atan2(-fwd[0], -fwd[2])
        right = np.array([math.cos(yaw), 0, -math.sin(yaw)])
        sprites, anchors, hashes, visible = [], {}, {}, {}
        for cid, a in shot["cast"].items():
            x, z = actor_pos(a, lt)
            y0 = step_height(shot, z)
            hy, upm = head_y(cid, a)
            base = np.array([x, y0, z])
            top = base + [0, hy + 140 * upm, 0]
            pr = lambda p: (lambda q: (q[:2] / q[3] if q[3] > .05 else None, q[3]))(vp @ np.array([*p, 1.0]))
            (bn, bw), (tn, tw) = pr(base), pr(top)
            if tw <= .05 or bw <= .05:
                continue
            px_h = abs(tn[1] - bn[1]) * H / 2
            half = px_h * .55 / W * 2
            if tn[0] + half < -1 or tn[0] - half > 1 or max(tn[1], bn[1]) < -1.05 or min(tn[1], bn[1]) > 1.05:
                continue
            # OTS foreground characters must not hide the subject
            state = s.state(shot, cid, a, t, lt, frame)
            if shot["cam"].startswith("OTS:") and cid == shot["cam"].split(":")[1].split("+")[-1]:
                state["back"] = True
            units = hy / upm + 140
            ppu = float(np.clip(px_h / units, .2, 2.4))
            ppu = round(ppu * 20) / 20
            rgba = chars.sprite(CAST[cid], state, ppu)
            L, Tp, R, B = chars.BOX
            if a["action"].startswith("down"):       # knocked down: the whole figure tips over and lands
                k = min(1.0, lt / .45)
                ang = math.radians(78 * k * k) * (1 if a["turn"] >= 0 else -1)
                c_, s_ = math.cos(ang), math.sin(ang)
                P = lambda ux, uy: tuple(base + right * (ux * c_ - uy * s_) * upm + np.array([0, max(.02, -uy * c_ - ux * s_ + 70 * k) * upm, 0]))
                hy_top = 60 * upm
                top = base + [0, hy_top, 0]
            else:
                P = lambda ux, uy: tuple(base + right * ux * upm + np.array([0, -uy * upm, 0]))
            sprites.append((rgba, [P(L, B), P(R, B), P(L, Tp), P(R, Tp)], st.env["tint"], 1.0, cid))
            hashes[cid] = zlib.crc32(rgba.tobytes())
            head = base + [0, hy + 135 * upm, 0]
            (hn, hw_) = pr(head)
            if hn is not None:
                anchors[cid] = ((hn[0] + 1) / 2 * W, (1 - hn[1]) / 2 * H)
            (cn, _) = pr(base + [0, hy, 0])
            visible[cid] = bool(cn is not None and abs(cn[0]) < 1 and abs(cn[1]) < 1)
        # soft contact shadows are drawn by the sun shadow map for props; characters get a blob
        extra = [(f"seat:{c['kind']}", sets.chair_prop(c["kind"]), (c["x"], 0, c["z"])) for c in chairs]
        img, vp = s.gl.render(shot["set"], st, cam, t, sprites, extra)
        return img, anchors, hashes, visible

    def frame(s, shot, i, punch_at):
        """Returns RGBA frame and per-frame facts."""
        frame = shot["f0"] + i
        dur = (shot["f1"] - shot["f0"]) / FPS
        t, lt = frame / FPS, i / FPS
        fx = shot["fx"]
        hashes, visible, anchors = {}, {}, {}
        if shot["ins"] and shot["ins"] != "mirror_q":
            img = np.zeros((H, W, 4), np.uint8); img[..., 3] = 255
            surf = skia.Surface(img, colorType=skia.kRGBA_8888_ColorType)
            inserts.draw_insert(surf.getCanvas(), shot["ins"], lt, dur)
        else:
            if shot["ins"] == "mirror_q":
                img = np.zeros((H, W, 4), np.uint8); img[..., 3] = 255
                surf = skia.Surface(img, colorType=skia.kRGBA_8888_ColorType)
                inserts.draw_insert(surf.getCanvas(), "mirror_q", lt, dur)
            else:
                punch = punch_at is not None and i >= punch_at
                wt, wlt = t, lt
                if fx == "freeze":        # held pose with a slow push: the "freeze frame" of the script
                    wt, wlt, frame_ = shot["f0"] / FPS, 0, shot["f0"]
                    img, anchors, hashes, visible = s.world(shot, wt, 0, dur, frame_, punch)
                    k = 1 - .07 * lt / dur
                    cw, ch_ = int(W * k) // 2 * 2, int(H * k) // 2 * 2
                    crop = skia.Image.fromarray(img[(H - ch_) // 2:(H + ch_) // 2, (W - cw) // 2:(W + cw) // 2].copy(), colorType=skia.kRGBA_8888_ColorType)
                    surf = skia.Surface(img, colorType=skia.kRGBA_8888_ColorType)
                    surf.getCanvas().drawImageRect(crop, skia.Rect.MakeWH(W, H), skia.SamplingOptions(skia.FilterMode.kLinear))
                else:
                    img, anchors, hashes, visible = s.world(shot, wt, wlt, dur, frame, punch)
                    surf = skia.Surface(img, colorType=skia.kRGBA_8888_ColorType)
        cv = surf.getCanvas()
        if not shot["ins"] and shot.get("fly"):
            staged = s.stage(shot, punch_at is not None and i >= punch_at)[0]
            eye, tgt, fov, _ = camera(staged, lt, dur, punch_at is not None and i >= punch_at)
            vp = gl.perspective(fov, W / H) @ gl.look_at(eye, tgt)
            for item, a_, b_, t0, d_, arc in shot["fly"]:
                k = (lt - t0) / d_
                if k < 0 or (k > 1 and item not in ("sheet", "bowl")):
                    continue
                k = min(1.0, k)
                p = np.array(a_) + (np.array(b_) - np.array(a_)) * k + np.array([0, arc * 4 * k * (1 - k), 0])
                q = vp @ np.array([*p, 1.0])
                if q[3] <= .1:
                    continue
                scale = H / 2 / (q[3] * math.tan(math.radians(fov) / 2)) / 300
                inserts.flying(cv, item, (q[0] / q[3] + 1) / 2 * W, (1 - q[1] / q[3]) / 2 * H, scale, lt)
        if not shot["ins"]:
            env = s.set(shot["set"]).env
            if env["rain"]:
                rng = np.random.default_rng(5)          # three depths, each falling at its own speed
                for n, ln, speed, alpha, width in ((150, 14, 620, 45, 1.2), (80, 27, 980, 70, 2.0), (28, 52, 1500, 90, 3.0)):
                    p = skia.Paint(AntiAlias=True, Color=skia.ColorSetARGB(alpha, 215, 228, 255), StrokeWidth=width)
                    drop = frame / FPS * speed
                    xs, ys = rng.uniform(0, W + 160, n), rng.uniform(0, H + 90, n)
                    lens = rng.uniform(.7, 1.3, n) * ln
                    for x, y, l in zip((xs - drop * .25) % (W + 160), (ys + drop) % (H + 90) - 60, lens):
                        cv.drawLine(float(x), float(y), float(x - l * .25), float(y + l), p)
            tags = []
            for cid, spec in sorted((shot["w"] or {}).items(), key=lambda kv: anchors.get(kv[0], (0, 0))[0]):
                if cid not in anchors or not -150 < anchors[cid][0] < W + 150:
                    continue
                x, y = anchors[cid]
                k = shot.get("tag_scale", 1.0)
                half = inserts.label_half_width(spec) * k
                x, y = min(max(x, half + 8), W - half - 8), min(max(y, 180 if spec == "inf" else 96), H - 120)
                for _ in range(5):   # stack tags that would overlap
                    hit = [q for q in tags if abs(q[0] - x) < q[2] + half and abs(q[1] - y) < 84 * k]
                    if not hit:
                        break
                    top = min(q[1] for q in hit) - 86 * k
                    y = top if top > 70 * k else max(q[1] for q in hit) + 86 * k
                tags.append((x, y, half))
                inserts.label(cv, spec, x, y, lt, k)
            if fx == "nose" and "mc" in anchors and visible.get("mc"):
                s.nose(cv, shot, lt, dur, punch_at is not None and i >= punch_at, t)
        if fx in ("freeze", "flashback"):
            a = img[..., :3].astype(np.float32)
            gray = a @ np.array([.3, .59, .11], np.float32)
            tone = np.array([1.08, .98, .82], np.float32) if fx == "flashback" else np.array([.95, .98, 1.08], np.float32)
            keep = .45 if fx == "flashback" else .12
            img[..., :3] = np.clip((a * keep + gray[..., None] * (1 - keep)) * tone, 0, 255).astype(np.uint8)
        if fx == "red":
            p = skia.Paint(Shader=skia.GradientShader.MakeRadial((W / 2, H / 2), W * .62, [skia.ColorSetARGB(0, 200, 0, 30), skia.ColorSetARGB(int(150 * min(1, lt * 4)), 200, 0, 30)], [.55, 1]))
            cv.drawRect(skia.Rect.MakeWH(W, H), p)
        if fx == "flash" and lt < .25:
            cv.drawColor(skia.ColorSetARGB(int(230 * (1 - lt / .25)), 255, 255, 255), skia.BlendMode.kSrcOver)
        if fx == "hush":
            cv.drawColor(skia.ColorSetARGB(60, 10, 6, 40), skia.BlendMode.kSrcOver)
        if shot["cap"]:
            inserts.caption(cv, shot["cap"], lt)
        total_end = shot.get("black_from")
        if total_end is not None and frame >= total_end:
            cv.drawColor(skia.ColorBLACK)
        surf.flushAndSubmit()
        return img, hashes, visible

    def nose(s, cv, shot, lt, dur, punch, t):
        a = shot["cast"]["mc"]; x, z = actor_pos(a, lt)
        hy, upm = head_y("mc", a)
        eye, tgt, fov, _ = camera(shot, lt, dur, punch)
        vp = gl.perspective(fov, W / H) @ gl.look_at(eye, tgt)
        def scr(y):
            q = vp @ np.array([x + a["turn"] * 56 * upm, y, z, 1.0]); n = q[:3] / q[3]
            return (n[0] + 1) / 2 * W, (1 - n[1]) / 2 * H
        x0, y0 = scr(hy - 32 * upm); _, y1 = scr(hy - 58 * upm)
        ln = (y1 - y0) * min(1, .45 + lt)
        u = abs(y1 - y0) / 26
        cv.drawLine(x0 + 6 * u, y0, x0 + 6 * u, y0 + ln, chars.line("#B3122B", max(2, 7 * u)))
        chars.oval(cv, x0 + 6 * u, y0 + ln, 5 * u, 6 * u, chars.fill("#D31633"))

def punch_frame(shot):
    """Long shots get a punch-in cut, matching the reference's fast rhythm."""
    n = shot["f1"] - shot["f0"]
    return int(n * .55) if n > 2.4 * FPS and shot["cam"].split(":")[0] in ("W", "M") and not shot["ins"] and shot["fx"] != "freeze" else None

def seg_paths(out, shot):
    return Path(out) / f"shot_{shot['id']:04d}.mp4", Path(out) / f"shot_{shot['id']:04d}.json"

def count_frames(mp4):
    r = subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v:0", "-show_entries", "stream=nb_read_packets",
                        "-of", "csv=p=0", str(mp4)], capture_output=True, text=True)
    return int(r.stdout.strip().strip(",") or 0)

def segment_ok(out, shot, key):
    mp4, meta = seg_paths(out, shot)
    try:
        m = json.loads(meta.read_text())
        return m["key"] == key and mp4.stat().st_size == m["bytes"]
    except (OSError, ValueError, KeyError):
        return False

def render_shot(frames, shot, out, key, on_frame=lambda f: None):
    mp4, meta = seg_paths(out, shot)
    part = mp4.with_suffix(".part.mp4")
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p", "-threads", "1", str(part)],
                          stdin=subprocess.PIPE)
    n, pa = shot["f1"] - shot["f0"], punch_frame(shot)
    chars_seen = {}
    prev, static_run, worst, dark = None, 0, 0, 0
    for i in range(n):
        img, hashes, visible = frames.frame(shot, i, pa)
        for c, h in hashes.items():
            if visible.get(c):
                chars_seen.setdefault(c, []).append(h)
        small = img[::12, ::12, :3].astype(np.int16)
        if prev is not None and np.abs(small - prev).max() < 3:
            static_run += 1; worst = max(worst, static_run)
        else:
            static_run = 0
        prev = small
        dark += int(small.mean() < 6)
        ff.stdin.write(img.tobytes())
        on_frame(shot["f0"] + i)
    ff.stdin.close()
    if ff.wait():
        raise RuntimeError(f"ffmpeg failed on shot {shot['id']}")
    os.replace(part, mp4)
    stats = dict(key=key, frames=n, bytes=mp4.stat().st_size, static_run=worst, dark_frames=dark,
                 characters={c: dict(seen=len(v), distinct=len(set(v))) for c, v in chars_seen.items()},
                 cast=sorted(shot["cast"]), insert=shot["ins"], freeze=shot["fx"] == "freeze")
    meta.with_suffix(".tmp").write_text(json.dumps(stats))
    os.replace(meta.with_suffix(".tmp"), meta)   # written last: marks the shot complete
