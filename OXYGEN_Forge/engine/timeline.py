"""Turns SRT + voice pauses + shot direction into a frame-exact production timeline."""
import json, re, importlib.util
from pathlib import Path
from subtitles import srt
from engine import editing, master  # master applies the reference palette

FPS = 30

def norm(s):
    return re.findall(r"[a-z0-9]+", s.lower().replace("'", "").replace("’", ""))

def word_times(cues):
    """Distribute each cue's duration over its words by length."""
    out = []
    for c in cues:
        words = c["text"].split()
        weights = [len(w) + 1.5 + (3 if w[-1] in ".?!" else 0) for w in words]
        t = c["start"]
        for w, k in zip(words, weights):
            d = (c["end"] - c["start"]) * k / sum(weights)
            for tok in norm(w.replace("-", " ")):
                out.append((tok, t, t + d, w))
            t += d
    return out

def load_direction(project):
    spec = importlib.util.spec_from_file_location("direction", Path(project) / "direction.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m

def parse_cast(text, prev):
    if text is None:
        return {k: dict(v) for k, v in prev.items()}
    update = text.startswith("~")
    cast = {k: dict(v) for k, v in prev.items()} if update else {}
    for part in text.lstrip("~").split(";"):
        f = part.split()
        if not f:
            continue
        cast[f[0]] = dict(x=float(f[1]), z=float(f[2]), action=f[3], expr=f[4], turn=float(f[5]),
                          vx=float(f[6]) if len(f) > 6 else 0.0, vz=float(f[7]) if len(f) > 7 else 0.0)
    return cast

def quotes(words):
    """Time spans of quoted dialogue."""
    spans, start, last = [], None, None
    for tok, a, b, raw in words:
        if raw == last:
            continue
        last = raw
        if start is None and raw.startswith('"'):
            start = a
        if start is not None and raw.rstrip(",.").endswith('"'):
            spans.append((start, b)); start = None
    return spans

def build(project, srt_path, voice_duration, gaps):
    d = load_direction(project)
    cues = srt.align(srt.parse(srt_path), gaps, window=.6)
    words = word_times(cues)
    toks = [w[0] for w in words]
    pos, shots = 0, []
    for sc in d.SCENES:
        prev_cast, cur_set = {}, sc["set"]
        for sh in sc["shots"]:
            key = norm(sh["at"].replace("-", " "))
            for i in range(pos, len(toks) - len(key) + 1):
                if toks[i:i + len(key)] == key:
                    break
            else:
                raise SystemExit(f"scene {sc['n']}: phrase not found in SRT after word {pos}: {sh['at']!r}")
            t = words[i][1]
            # snap to a real pause in the voice when one is very close
            near = [g for g in gaps if abs(g[1] - .05 - t) < .3]
            floor = shots[-1]["t"] + .5 if shots else -1
            near = [g for g in near if g[1] - .05 > floor]
            if near:
                t = min(near, key=lambda g: abs(g[1] - .05 - t))[1] - .05
            pos = i + 1
            cur_set = sh.get("set") or cur_set
            prev_cast = parse_cast(sh.get("cast"), prev_cast)
            shots.append(dict(scene=sc["n"], set=cur_set, t=t, cam=sh["cam"], cast=prev_cast, phrase=sh["at"],
                              **{k: sh.get(k) for k in ("w", "ins", "cap", "sfx", "talk", "fx", "fly")}))
    shots[0]["t"] = 0.0
    for i in range(1, len(shots)):   # every shot stays on screen for at least 0.4 s
        shots[i]["t"] = max(shots[i]["t"], shots[i - 1]["t"] + .4)
    shots = editing.refine(shots, words, voice_duration)
    total = voice_duration + d.END_CARD
    shots.append(dict(scene=d.SCENES[-1]["n"], set=getattr(d, "END_SET", "lobby"), t=voice_duration, cam="-", cast={}, phrase="(end card)", w=None, ins="endcard",
                      cap=None, sfx=None, talk=None, fx=None, fly=None))
    f = [round(s["t"] * FPS) for s in shots] + [round(total * FPS)]
    for i, s in enumerate(shots):
        s.update(id=i, f0=f[i], f1=f[i + 1])
        if s["f1"] - s["f0"] < 6:
            raise SystemExit(f"shot {i} {s['phrase']!r} too short ({s['f1'] - s['f0']} frames)")
    last = shots[-2]
    last["black_from"] = last["f1"] - 9      # script: hard cut to black before the end card
    spoken = quotes(words)
    return shots, cues, spoken, d

def breakdown(shots, d, cues, out_dir):
    """scene_01.json ... scene_10.json: the full production breakdown."""
    out_dir = Path(out_dir); out_dir.mkdir(parents=True, exist_ok=True)
    for sc in d.SCENES:
        own = [s for s in shots if s["scene"] == sc["n"]]
        a, b = own[0]["f0"] / FPS, own[-1]["f1"] / FPS
        data = dict(scene_id=f"scene_{sc['n']:02d}", title=sc["title"], start_time=round(a, 3), end_time=round(b, 3), duration=round(b - a, 3),
                    dialogue=[c for c in cues if a - .2 <= c["start"] < b - .2], music=sc["music"], ambience=sc["ambience"],
                    environments=sorted({s["set"] for s in own}), characters=sorted({c for s in own for c in s["cast"]}),
                    shots=[dict(shot_id=s["id"], start_time=round(s["f0"] / FPS, 3), end_time=round(s["f1"] / FPS, 3), first_frame=s["f0"],
                                frames=s["f1"] - s["f0"], anchor=s["phrase"], environment=s["set"], camera=s["cam"],
                                insert=s["ins"], characters=s["cast"], net_worth=s["w"], on_screen_text=s["cap"], sfx=s["sfx"],
                                speaker=s["talk"], effect=s["fx"], transition="cut") for s in own])
        (out_dir / f"scene_{sc['n']:02d}.json").write_text(json.dumps(data, indent=1, ensure_ascii=False))
