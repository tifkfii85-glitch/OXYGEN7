"""Action library: (action, local time) -> pose. Poses are deterministic (no random motion)."""
import math
BASE = {"arm_l": (14, 6), "arm_r": (14, 6), "leg_l": (3, 0), "leg_r": (3, 0), "bob": 0, "tilt": 0, "hands": ("relaxed", "relaxed")}
POSES = {
    "idle": {}, "talk": {"arm_r": (30, 75), "hands": ("relaxed", "open")},
    "serve": {"arm_r": (38, 62), "hands": ("relaxed", "hold"), "prop": ("r", "cup")},
    "hold_cup": {"arm_r": (16, 92), "hands": ("relaxed", "hold"), "prop": ("r", "cup")},
    "hold_phone": {"arm_r": (18, 118), "hands": ("relaxed", "hold"), "prop": ("r", "phone")},
    "shocked": {"arm_l": (52, 96), "arm_r": (52, 96), "hands": ("open", "open"), "bob": -12},
    "raise_hand": {"arm_r": (150, 20), "hands": ("relaxed", "open")},
    "point": {"arm_r": (92, 4), "hands": ("relaxed", "point")},
    "think": {"arm_r": (26, 138), "tilt": 8}, "react": {"arm_l": (34, 30), "arm_r": (34, 30), "hands": ("open", "open")},
    "sit": {"leg_l": (70, 70), "leg_r": (70, 70), "bob": 70}, "walk": {}, "stand": {}}

def _mix(a, b, u):
    if isinstance(a, tuple) and isinstance(a[0], (int, float)):
        return tuple(x + (y - x) * u for x, y in zip(a, b))
    return a + (b - a) * u

def pose_at(keys, t):
    """keys = [(start_time, action), ...]. Blends over 0.25 s from the previous action."""
    i = max([n for n, k in enumerate(keys) if k[0] <= t] or [0])
    start, action = keys[i]
    cur = {**BASE, **POSES[action]}
    prev = {**BASE, **POSES[keys[i - 1][1]]} if i else cur
    u = min(1, max(0, (t - start) / .25))
    u = u * u * (3 - 2 * u)
    out = dict(cur)
    for k in ("arm_l", "arm_r", "leg_l", "leg_r", "bob", "tilt"):
        out[k] = _mix(prev[k], cur[k], u)
    out["bob"] += math.sin(t * 2.2) * 2.5  # breathing
    if action == "walk":
        s = math.sin(t * 2 * math.pi * 1.7)
        out.update(leg_l=(4, max(0, s) * 45), leg_r=(4, max(0, -s) * 45), arm_l=(14 + s * 9, 8), arm_r=(14 - s * 9, 8))
        out["bob"] -= abs(s) * 9
    if action == "talk":
        a, e = out["arm_r"]
        out["arm_r"] = (a, e + math.sin(t * 5) * 9)
    return out
