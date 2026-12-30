"""Staging rules solved once per shot (constant offsets, so nothing jitters):
head clearance between characters, no half-cut secondary faces, no cut focus heads."""
import numpy as np
from engine.cast import CAST

HEAD = 112          # head radius in rig units
OVERLAP = .88       # heads closer than this fraction of their combined radii collide
STEPS = [s * k * .12 for k in range(1, 9) for s in (1, -1)]

def solve(shot, focus, camera, head_point, project, W, H, free=()):
    """project(world_point) -> (px, py) or None. Returns (cast, lift in metres)."""
    cast = {k: dict(v) for k, v in shot["cast"].items()}

    def circle(cid):
        p, upm = head_point(shot, cid, cast[cid])
        c, e = project(p), project(p + np.array([0, HEAD * upm, 0]))
        return None if c is None or e is None else (c[0], c[1], abs(c[1] - e[1]))

    def bad(cid):
        me = circle(cid)
        if me is None:
            return 0
        x, y, r = me
        if x + r < 0 or x - r > W or y + r < 0 or y - r > H:
            return 0
        n = 0
        cut = max(r - x, x + r - W) / (2 * r)            # fraction of the head outside the frame
        if cid not in focus and .2 < cut < .85:
            n += 1
        for other in list(cast):
            if other == cid:
                continue
            o = circle(other)
            if o and np.hypot(x - o[0], y - o[1]) < OVERLAP * (r + o[2]):
                n += 1
        return n

    ots = shot["cam"].startswith("OTS:")
    for cid, a in list(cast.items()):
        if cid in focus or a["action"].startswith("sit") or a["vx"] or a["vz"] or ots:
            continue
        before = bad(cid)
        if not before:
            continue
        x0 = a["x"]
        for d in STEPS:
            a["x"] = x0 + d
            if not bad(cid):
                break
        else:
            a["x"] = x0

    free = list(free)
    for cid in [c for c in cast if c not in focus and cast[c]["action"].startswith("sit")]:
        if not bad(cid) or ots:                           # a seated blocker changes chair
            continue
        a, keep = cast[cid], dict(cast[cid])
        for seat_ in sorted(free, key=lambda q: abs(q[0] - keep["x"])):
            a["x"], a["z"], a["seat_top"] = seat_
            if not bad(cid):
                free.remove(seat_)
                break
        else:
            a.update(keep)
            if cid.startswith("x"):                       # anonymous extra: the chair is simply empty
                del cast[cid]

    lift = 0.0
    for cid in focus:                                     # focus heads keep their top inside the frame
        if cid not in cast:
            continue
        c = circle(cid)
        if c:
            over = -(c[1] - c[2]) / c[2]                  # head radii above the top edge
            if over > .15:
                p, upm = head_point(shot, cid, cast[cid])
                lift = max(lift, (over + .08) * HEAD * upm)
    return cast, min(lift, .2)
