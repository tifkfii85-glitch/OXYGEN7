"""Detects frozen characters from RENDERED PIXELS (not only the plan).
Each character's billboard is un-projected back to sprite space; where two planned sprites differ,
the two rendered images must differ the same way. A stale texture gives a correlation near zero."""
import json
import numpy as np
from PIL import Image
from characters.generator import draw_character

SIZE = (200, 225)

def _expected(spec, a):
    im = draw_character(spec, a["pose"], a["expression"], a["viseme"], a["blink"], a["turn"], ss=1).resize(SIZE)
    rgba = np.asarray(im, np.float32)
    return rgba[..., :3].mean(-1), rgba[..., 3] > 250

def _observed(path, quad):
    im = Image.open(path).convert("L")
    q = [v for x, y in quad for v in (x * im.width, y * im.height)]
    warp = lambda src: np.asarray(src.transform(SIZE, Image.Transform.QUAD, q, Image.Resampling.BILINEAR), np.float32)
    return warp(im), warp(Image.new("L", im.size, 255)) > 254

def check(frames, cast, rdir, threshold=.25):
    errors, warnings, scores = [], [], {}
    real = [f for f in frames if f["src"] == f["i"]]
    sample = real[::max(1, len(real) // 48)]
    for cid in real[0]["actors"]:
        states = {json.dumps([f["actors"][cid][k] for k in ("expression", "viseme", "blink")]) +
                  str([round(v / 4) for k in ("arm_l", "arm_r") for v in f["actors"][cid]["pose"][k]]) for f in real}
        if len(states) < 3:
            errors.append(f"{cid} is frozen in the animation plan")
            continue
        data = []
        for f in sample:
            path = f"{rdir}/{f['i']:05d}.png"
            with open(path[:-3] + "json") as j:
                quad = json.load(j)["quads"][cid]
            exp, mask = _expected(cast[cid], f["actors"][cid])
            obs, valid = _observed(path, quad)
            data.append((exp, obs, mask & valid))
        pairs = []
        for i in range(len(data)):
            for j in range(i + 1, len(data)):
                diff = data[i][0] - data[j][0]
                changed = (np.abs(diff) > 40) & data[i][2] & data[j][2]
                if changed.sum() >= 150:
                    pairs.append((int(changed.sum()), i, j))
        values = []
        for _, i, j in sorted(pairs, reverse=True)[:12]:
            changed = (np.abs(data[i][0] - data[j][0]) > 40) & data[i][2] & data[j][2]
            a, b = (data[i][0] - data[j][0])[changed], (data[i][1] - data[j][1])[changed]
            values.append(float(np.corrcoef(a, b)[0, 1]) if a.std() > 0 and b.std() > 0 else 0.0)
        if len(values) < 3:
            warnings.append(f"{cid}: too little visible change to test for freezing")
            continue
        scores[cid] = round(float(np.median(values)), 3)
        if scores[cid] < threshold:
            errors.append(f"{cid} looks frozen in the render (score {scores[cid]} < {threshold})")
    return errors, warnings, scores
