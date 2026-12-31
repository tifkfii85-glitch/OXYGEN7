"""Editing grammar: no dialogue shot is held longer than the reference videos hold theirs.
A long shot is cut at a word boundary into the original framing plus a motivated cut-in:
a listener's reaction when someone else is on screen, otherwise a change of shot size."""
import json
from pathlib import Path

PROFILE = json.loads((Path(__file__).resolve().parents[1] / "reference" / "style_profile.json").read_text())["targets"]

def _cut_point(a, b, words):
    lo, hi = a + PROFILE["min_part_s"], b - PROFILE["min_part_s"]
    inside = [(t, prev) for (_, t, _, _), (_, _, _, prev) in zip(words[1:], words) if lo <= t <= hi]
    if not inside:
        return None
    mid = (a + b) / 2
    # a cut after punctuation is worth up to 0.6 s of distance from the middle
    return min(inside, key=lambda c: abs(c[0] - mid) - (.6 if c[1][-1] in ".,?!" else 0))[0]

def _cut_in(shot, elapsed):
    kind, focus = shot["cam"].split(":")[:2]
    subjects = focus.split("+")
    cast = {k: dict(v) for k, v in shot["cast"].items()}
    for a in cast.values():                    # walkers carry on from where the cut left them
        a["x"] += a.get("vx", 0) * elapsed
        a["z"] += a.get("vz", 0) * elapsed
    others = [c for c, a in cast.items() if c not in subjects and not a.get("passer") and abs(a["x"]) < 2.2]
    if others and kind in ("M", "C", "X"):
        near = min(others, key=lambda c: abs(cast[c]["x"] - cast.get(subjects[0], {"x": 0})["x"]))
        cam = f"M:{near}:push"
    elif kind in ("W", "F", "TWO", "HI", "LOW"):
        cam = f"M:{subjects[0]}:push"
    else:
        cam = f"{'M' if kind in ('C', 'X') else 'C'}:{subjects[0]}:push"
    return dict(shot, cam=cam, cast=cast, cap=None, sfx=None, fx=None, fly=None)

def refine(shots, words, end):
    """shots: dicts with 't' (start, seconds), before frame numbers are assigned. end: voice duration."""
    from engine import motion  # noqa: F401  reference motion; imported here, once the renderer can load
    out = []
    for i, s in enumerate(shots):
        out.append(s)
        if s["ins"] or s["fly"]:
            continue
        b = shots[i + 1]["t"] if i + 1 < len(shots) else end
        if b - s["t"] <= PROFILE["split_above_s"]:
            continue
        t = _cut_point(s["t"], b, words)
        if t is not None:
            out.append(dict(_cut_in(s, t - s["t"]), t=t, phrase=s["phrase"] + " (cut-in)"))
    return out
