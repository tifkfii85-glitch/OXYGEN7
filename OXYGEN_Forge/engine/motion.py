"""Reference motion language: snap into a pose with a small overshoot, then hold it.

The reference videos move in beats (look, gesture, settle) and do not sway their hands all the time.
Cyclic work (clap, knit, punch, run...) stays cyclic; every other gesture is a held pose, and talking
changes pose on a beat."""
import hashlib, math, zlib
from pathlib import Path
from engine import chars, render

BEAT = .9          # seconds a talking pose lasts
SNAP = .3          # seconds to travel to the next pose
HELD = {"stand", "point", "raise", "shrug", "phone", "hold", "offer", "cover", "chin", "cross", "hips", "behind", "brief", "catch"}
# talking poses: (x outward, y down from shoulder), hand angle, hand shape
TALK = [((52, 92), 0, "open"), ((74, 58), -24, "open"), ((30, 66), -62, "point"), ((92, 80), 14, "open"), ((26, 168), 82, "relaxed")]
_targets = chars.targets

def ease_back(k):
    """0 -> 1 with about 8 percent overshoot."""
    k = max(0.0, min(1.0, k)) - 1
    return 1 + 2.5 * k ** 3 + 1.5 * k ** 2

def _talk_pose(n, side, phase):
    pick = zlib.crc32(f"{n}:{phase:.2f}".encode())
    lead = 1 if pick % 4 else -1                 # mostly the screen-right hand gestures
    if side != lead and pick % 7:                # the other hand rests
        return TALK[-1]
    return TALK[(pick >> 3) % (len(TALK) - 1)]

def targets(action, t, side, phase):
    if action == "talk":
        n, into = divmod(t + phase, BEAT)
        a, b = _talk_pose(int(n) - 1, side, phase), _talk_pose(int(n), side, phase)
        x = min(1.0, into / SNAP)
        k = ease_back(x * x * (3 - 2 * x))           # ease in, fast travel, overshoot, settle
        pos = (a[0][0] + (b[0][0] - a[0][0]) * k, a[0][1] + (b[0][1] - a[0][1]) * k)
        return pos, a[1] + (b[1] - a[1]) * k, b[2] if into > SNAP / 2 else a[2]
    if action in HELD:
        pos, ang, shape_ = _targets(action, 0.0, side, 0.0)          # the pose itself, without sway
        breath = math.sin(t * 2.0 + phase) * 1.6
        return (pos[0], pos[1] + breath), ang, shape_
    return _targets(action, t, side, phase)

chars.targets = targets

# the new motion must invalidate every cached segment, so it is part of the code hash
_hash = render.code_hash
def code_hash():
    h = hashlib.sha256(_hash().encode())
    for n in ("motion.py", "master.py", "editing.py"):
        h.update((Path(__file__).parent / n).read_bytes())
    return h.hexdigest()[:12]
render.code_hash = code_hash
