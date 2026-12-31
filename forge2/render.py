#!/usr/bin/env python3
"""python forge2/render.py --stage plates|frames|audio|assemble|sheet  [--chunk i --chunks n]"""
import argparse, hashlib, json, math, os, random, subprocess, sys, zlib
from pathlib import Path
import numpy as np
import skia
sys.path.insert(0, str(Path(__file__).parent))
import film, rig

ROOT = film.ROOT; OUT = ROOT / "out2"; FPS = film.FPS
W, H = 1280, 720; OVER = 1.12; SENSOR = 36.0
END = float(os.environ.get("FORGE_END", "44.12"))
SAMPLES = int(os.environ.get("FORGE_SAMPLES", "48"))

# ------------------------------------------------------------ actors
def parse(text):
    f = text.split(); cid, x, y, expr = f[0], float(f[1]), float(f[2]), f[3]
    a = dict(id=cid, x=x, y=y, expr=expr, arms=("rest", "rest"), turn=0.0, lean=0.0, tilt=0.0)
    for tok in f[4:]:
        if "=" in tok:
            k, v = tok.split("=")
            a[{"t": "turn"}.get(k, k)] = v if k == "item" else float(v)
        elif tok in ("apron", "back", "sit"):
            a[tok] = True
        else:
            p = tok.split("/")
            a["arms"] = (p[0], p[-1])       # screen left, screen right
    return a

def top_of(a): return rig.CAST[a["id"]]["h"] - (rig.CAST[a["id"]]["leg"] * .38 if a.get("sit") else 0)

# ------------------------------------------------------------ cameras
FRAMING = {  # visible height (m), aim relative to the head centre (m), camera height relative to aim, yaw (deg)
    "wide": (3.5, -.55, .75, 9), "full": (2.35, -.55, .35, -11), "med": (1.45, -.25, .2, 13), "close": (.98, -.04, .06, -9),
    "xclose": (.7, .0, .0, 6), "insert": (.62, -.66, .4, -8), "high": (1.9, -.35, 1.6, 17), "low": (1.55, -.3, -.55, -14), "two": (1.9, -.35, .28, 4),
}
def camera(shot):
    actors = [parse(t) for t in shot["actors"]]
    kind, focus = shot["cam"].split(":")
    foc = [a for a in actors if a["id"] in focus.split("+")]
    vis, dz, lift, yaw = FRAMING[kind]
    pts = [(a["x"], a["y"], top_of(a) - rig.CAST[a["id"]]["head"]) for a in foc]
    aim = [float(np.mean([p[i] for p in pts])) for i in range(3)]
    if len(pts) > 1:
        vis = max(vis, (max(p[0] for p in pts) - min(p[0] for p in pts) + 1.1) * 9 / 16)
    aim[2] += dz
    lens = {"wide": 35, "full": 42, "high": 40, "low": 35}.get(kind, 55)
    fov = 2 * math.atan(SENSOR / 2 / lens)                    # horizontal
    dist = (vis * W / H) / 2 / math.tan(fov / 2)
    yr = math.radians(yaw)
    eye = [aim[0] + math.sin(yr) * dist, aim[1] - math.cos(yr) * dist, max(.3, aim[2] + lift)]
    d = math.dist(eye, aim)
    return dict(eye=[round(v, 3) for v in eye], target=[round(v, 3) for v in aim], lens=lens, focus=round(d, 3),
                fstop=1.2 if kind in ("close", "xclose", "insert") else 2.0 if kind == "med" else 4.0)

def plate_path(shot):
    cam = camera(shot)
    key = hashlib.sha256(json.dumps([shot["set"], cam, SAMPLES, (Path(__file__).parent / "sets3d.py").read_text()]).encode()).hexdigest()[:16]
    return OUT / "plates" / f"{key}.png", cam

class Cam:
    """Pinhole projection matching the Blender camera that rendered the plate."""
    def __init__(s, cam, dolly=0.0, pan=0.0):
        eye, tgt = np.array(cam["eye"], float), np.array(cam["target"], float)
        f = tgt - eye; dist = np.linalg.norm(f); f /= dist
        r = np.cross(f, [0, 0, 1]); r /= np.linalg.norm(r); u = np.cross(r, f)
        s.f, s.r, s.u, s.dist = f, r, u, dist
        s.focal = W / 2 / math.tan(math.atan(SENSOR / 2 / cam["lens"]))
        s.eye = eye + f * dolly + r * pan
        s.base, s.dolly, s.pan = eye, dolly, pan
    def project(s, p):
        v = np.array(p, float) - s.eye
        z = v @ s.f
        return (W / 2 + s.focal * (v @ s.r) / z, H / 2 - s.focal * (v @ s.u) / z, s.focal / z)

def move(shot, cam, k):
    d = cam["focus"]; e = k * k * (3 - 2 * k) * .5 + k * .5
    if shot["move"] == "push": return Cam(cam, dolly=d * .09 * e)
    if shot["move"] == "pull": return Cam(cam, dolly=d * .09 * (1 - e))
    if shot["move"] == "left": return Cam(cam, dolly=d * .03, pan=d * .045 * (.5 - e))
    if shot["move"] == "right": return Cam(cam, dolly=d * .03, pan=d * .045 * (e - .5))
    return Cam(cam)

# ------------------------------------------------------------ one frame
def envelope():
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(film.VOICE), "-f", "f32le", "-ac", "1", "-ar", "24000", "-"])
    a = np.frombuffer(raw, np.float32); n = 24000 // FPS
    e = np.sqrt((a[:len(a) // n * n].reshape(-1, n) ** 2).mean(1))
    return np.clip(e / (np.percentile(e, 95) + 1e-9), 0, 1)

TINT = {"arena": (1.0, .965, .99), "living": (1.0, .975, .93), "kitchen": (1.0, .975, .92), "living_night": (.76, .76, .98), "kitchen_night": (.76, .76, .98)}

def smooth(x): x = max(0, min(1, x)); return x * x * (3 - 2 * x)
def pop(k):                      # snap into a pose with a small overshoot, then hold
    k = max(0, min(1, k)) - 1
    return 1 + 2.6 * k ** 3 + 1.6 * k ** 2

def state(a, shot, lt, frame, env):
    seed = zlib.crc32(a["id"].encode())
    speaking = shot.get("say") == a["id"]
    k = pop((lt - .04) / .3)
    arms = {}
    for side, name in zip((-1, 1), a["arms"]):
        tgt, rest = rig.ARM[name], rig.ARM["rest"]
        if name not in ("rest", "behind", "hold", "bowl_low"):
            beat = int(lt / 1.1)
            if speaking and side > 0 and beat:
                prev, tgt = rig.ARM[("talk1", "talk2", "talk3")[(beat - 1) % 3]] if beat > 1 else tgt, rig.ARM[("talk1", "talk2", "talk3")[(beat - 1) % 3 if beat == 1 else beat % 3]]
                rest, kk = prev, pop((lt - beat * 1.1) / .3)
            else:
                kk = k
            pose = tuple(rest[i] + (tgt[i] - rest[i]) * kk for i in range(3)) + (tgt[3],)
        else:
            pose = tgt
        if a["id"].startswith("x") and name == "cheer":
            pose = (pose[0], pose[1] + math.sin(lt * 11 + seed % 7 + side) * .09, pose[2], pose[3])
        arms[side] = pose
    mouth = float(env[min(frame, len(env) - 1)]) if speaking else 0.0
    mouth = 0.0 if mouth < .12 else mouth * (.65 + .35 * abs(math.sin(lt * 19)))
    return dict(t=lt + shot["id"], expr=a["expr"], arms=arms, mouth=mouth, blink=(frame + seed % 89) % (82 + seed % 37) < 4, turn=a["turn"],
                lean=a["lean"] * pop(lt / .35), tilt=a["tilt"] + (math.sin(lt * 6) * 1.5 if mouth else 0), item=a.get("item"), apron=a.get("apron"),
                back=a.get("back"), sit=a.get("sit"))

def draw_frame(shot, plate, cam, i, env):
    n = shot["f1"] - shot["f0"]; lt = i / FPS; frame = shot["f0"] + i
    c = move(shot, cam, i / max(1, n - 1))
    surf = skia.Surface(W, H); cv = surf.getCanvas()
    sx = sy = 0.0
    if shot.get("shake"):
        d = max(0, 1 - lt * 2.2) * 9; sx, sy = math.sin(lt * 61) * d, math.cos(lt * 47) * d
    cv.translate(sx, sy)
    # the 3D plate follows the camera: dolly scales it about the centre, a truck slides it, with the right depth
    base = Cam(cam); zoom = base.dist / (base.dist - c.dolly * .8)
    shift = -c.focal * c.pan / (base.dist * 1.7)
    pw, ph = W * OVER * zoom, H * OVER * zoom
    cv.drawImageRect(plate, skia.Rect.MakeXYWH(W / 2 - pw / 2 + shift, H / 2 - ph / 2, pw, ph), skia.SamplingOptions(skia.CubicResampler.Mitchell()))
    actors = sorted((parse(t) for t in shot["actors"]), key=lambda a: -c.project((a["x"], a["y"], 0))[2] * -1)
    for a in actors:
        fx, fy, ppm = c.project((a["x"], a["y"], 0))
        head = c.project((a["x"], a["y"], top_of(a)))
        ppm = (fy - head[1]) / top_of(a) if fy - head[1] > 1 else ppm
        shadow = skia.Paint(AntiAlias=True, Color=skia.ColorSetARGB(115, 20, 8, 30), MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, ppm * .045))
        cv.drawOval(skia.Rect.MakeXYWH(fx - ppm * .33, fy - ppm * .065, ppm * .72, ppm * .13), shadow)
        layer = skia.Paint(ColorFilter=skia.ColorFilters.Blend(skia.Color(*(int(255 * v) for v in TINT[shot["set"]])), skia.BlendMode.kModulate))
        cv.saveLayer(None, layer)
        cv.translate(fx, fy); cv.scale(ppm, ppm)
        rig.draw(cv, a["id"], state(a, shot, lt, frame, env))
        cv.restore()
    cv.resetMatrix()
    cv.drawPaint(skia.Paint(Shader=skia.GradientShader.MakeRadial((W / 2, H * .45), W * .68,
        [skia.ColorSetARGB(0, 20, 6, 40), skia.ColorSetARGB(0, 20, 6, 40), skia.ColorSetARGB(110, 20, 6, 40)], [0, .6, 1])))
    if shot.get("flash") and lt < .2:
        cv.drawColor(skia.ColorSetARGB(int(220 * (1 - lt / .2)), 255, 255, 255), skia.BlendMode.kSrcOver)
    if shot.get("cap"):
        font = skia.Font(skia.Typeface("DejaVu Sans", skia.FontStyle.Bold()), 34)
        tw = font.measureText(shot["cap"]); k = pop(lt / .3)
        cv.save(); cv.translate(48, 648); cv.scale(k, k)
        cv.drawRoundRect(skia.Rect.MakeXYWH(0, -40, tw + 36, 56), 12, 12, rig.fill("#FFFFFF"))
        cv.drawRoundRect(skia.Rect.MakeXYWH(0, -40, tw + 36, 56), 12, 12, rig.stroke(rig.INK, 4))
        cv.drawString(shot["cap"], 18, 0, font, rig.fill(rig.INK)); cv.restore()
    return surf.makeImageSnapshot()

# ------------------------------------------------------------ stages
def mine(items, a): return [x for i, x in enumerate(items) if i % a.chunks == a.chunk]

def plates(shots, a):
    import sets3d
    todo = {}
    for s in shots:
        p, cam = plate_path(s)
        if not p.exists(): todo[p] = (s["set"], cam)
    current = None
    for p, (name, cam) in sorted(mine(sorted(todo.items()), a), key=lambda kv: kv[1][0]):
        if name != current: sets3d.build(name); current = name
        p.parent.mkdir(parents=True, exist_ok=True)
        sets3d.render(cam, p, SAMPLES, (int(W * OVER), int(H * OVER)))
        print("plate", p.name, name, flush=True)

def frames(shots, a):
    env = envelope(); (OUT / "shots").mkdir(parents=True, exist_ok=True)
    for s in mine(shots, a):
        p, cam = plate_path(s); plate = skia.Image.open(str(p))
        ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                               "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", str(OUT / "shots" / f"{s['id']:04d}.mp4")], stdin=subprocess.PIPE)
        for i in range(s["f1"] - s["f0"]):
            ff.stdin.write(draw_frame(s, plate, cam, i, env).toarray(colorType=skia.kRGBA_8888_ColorType).tobytes())
        ff.stdin.close(); assert ff.wait() == 0
        print("shot", s["id"], s["at"], flush=True)

def sheet(shots, a):
    env = envelope(); (OUT / "sheet").mkdir(parents=True, exist_ok=True)
    surf = None
    for k in range(0, len(shots), 16):
        surf = skia.Surface(1920, 1080); cv = surf.getCanvas()
        for j, s in enumerate(shots[k:k + 16]):
            p, cam = plate_path(s)
            if not p.exists(): continue
            img = draw_frame(s, skia.Image.open(str(p)), cam, int((s["f1"] - s["f0"]) * .7), env)
            cv.drawImageRect(img, skia.Rect.MakeXYWH(j % 4 * 480, j // 4 * 270, 480, 270), skia.SamplingOptions(skia.CubicResampler.Mitchell()))
            cv.drawString(f"{s['id']} {s['at']}", j % 4 * 480 + 6, j // 4 * 270 + 18, skia.Font(None, 16), rig.fill("#FFFF00"))
        surf.makeImageSnapshot().save(str(OUT / "sheet" / f"{k // 16:02d}.png"), skia.kPNG)

def assemble(shots, a):
    import sound
    lst = OUT / "concat.txt"; lst.write_text("".join(f"file 'shots/{s['id']:04d}.mp4'\n" for s in shots))
    mix = sound.build(shots, END, OUT / "mix.wav")
    final = OUT / "forge2_weak_dad.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-i", str(mix), "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", "48000", "-c:a", "aac", "-b:a", "192k", "-t", f"{shots[-1]['f1'] / FPS:.3f}", "-movflags", "+faststart", str(final)], check=True)
    info = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-count_frames", "-show_streams", "-of", "json", str(final)]))
    v = info["streams"][0]
    assert int(v["nb_read_frames"]) == shots[-1]["f1"], (v["nb_read_frames"], shots[-1]["f1"])
    assert all(x["f1"] == y["f0"] for x, y in zip(shots, shots[1:]))
    print("OK", final, v["nb_read_frames"], "frames", len(shots), "shots")

if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("--stage", required=True); p.add_argument("--chunk", type=int, default=0); p.add_argument("--chunks", type=int, default=1)
    a = p.parse_args()
    shots = film.timeline(END)
    OUT.mkdir(exist_ok=True)
    {"plates": plates, "frames": frames, "sheet": sheet, "assemble": assemble}[a.stage](shots, a)
