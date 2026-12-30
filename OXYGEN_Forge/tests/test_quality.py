"""Contact and staging checks over every shot of an episode (no rendering needed)."""
import argparse, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "pipeline")]
import produce
from engine import contact, gl, render, sets

r = produce.Run(argparse.Namespace(project=str(ROOT / __import__("os").environ.get("FORGE_PROJECT", "projects/episode_002"))))
fr = render.Frames.__new__(render.Frames)      # staging needs no GPU
fr.sets, fr.staged = {}, {}

def overlaps(shot, cast):
    dur = (shot["f1"] - shot["f0"]) / 30
    eye, tgt, fov, _ = render.camera(shot, dur / 2, dur, False)
    vp = gl.perspective(fov, gl.W / gl.H) @ gl.look_at(eye, tgt)
    heads = []
    for cid, a in cast.items():
        if a.get("passer"):          # walking extras cross behind on purpose
            continue
        x, z = render.actor_pos(a, dur / 2)
        hy, upm = render.head_y(cid, a)
        p = np.array([x, hy + render.step_height(shot, z), z, 1.0])
        c, e = vp @ p, vp @ (p + [0, 112 * upm, 0, 0])
        if c[3] > .05 and abs(c[0] / c[3]) < 1 and abs(c[1] / c[3]) < 1:
            heads.append((c[0] / c[3] * 640, c[1] / c[3] * 360, abs(e[1] / e[3] - c[1] / c[3]) * 360))
    return sum(np.hypot(a[0] - b[0], a[1] - b[1]) < .88 * (a[2] + b[2]) for i, a in enumerate(heads) for b in heads[i + 1:])

errors, before, after, seated, moved, left = [], 0, 0, 0, [], []
import numpy as _np, skia
from engine import inserts
for s in r.shots:                              # every insert must draw
    if s["ins"]:
        buf = _np.zeros((720, 1280, 4), _np.uint8)
        surf = skia.Surface(buf, colorType=skia.kRGBA_8888_ColorType)
        try:
            for lt in (0.0, .5, 2.0):
                inserts.draw_insert(surf.getCanvas(), s["ins"], lt, (s["f1"] - s["f0"]) / 30)
        except Exception as e:
            errors.append(f"shot {s['id']}: insert {s['ins']} failed: {e!r}")
for s in r.shots:
    if s["ins"]:
        continue
    staged, chairs = fr.stage(s, False)
    for cid, a in staged["cast"].items():
        if a["action"].startswith("sit"):
            seated += 1
            if "seat_top" not in a:
                errors.append(f"shot {s['id']}: {cid} sits on nothing")
    b = overlaps(s, contact.resolve(s["cast"], fr.set(s["set"]).seats)[0])
    a = overlaps(staged, staged["cast"])
    before, after = before + b, after + a
    if a:
        left.append(s["id"])
    if any(abs(staged["cast"][c]["x"] - s["cast"][c]["x"]) > 1e-6 for c in s["cast"] if c in staged["cast"]):
        moved.append(s["id"])
    if a > b:
        errors.append(f"shot {s['id']}: staging added a head overlap")
print(f"seated placements: {seated}  head overlaps: {before} -> {after}")
print("shots re-staged:", moved)
print("shots with remaining overlap:", left)
print("FAIL " + str(errors) if errors else "PASS")
sys.exit(bool(errors))
