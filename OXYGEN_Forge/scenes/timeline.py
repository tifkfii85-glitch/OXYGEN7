"""Stages 04/05: direction + aligned SRT + audio envelope -> per-frame animation and camera plan."""
import re
from animation.actions import pose_at
from camera.shots import camera_at
from characters.expressions import EXPRESSIONS

def _visemes(word):
    table = {"a": "A", "e": "E", "i": "E", "y": "E", "o": "O", "u": "U", "w": "U", "m": "M", "b": "M", "p": "M", "f": "F", "v": "F"}
    return [table[ch] for ch in re.sub(r"[^a-z]", "", word.lower()) if ch in table] or ["E"]

def viseme_at(cues, env, fps, t):
    """Mouth shape from the spoken letters, gated by real voice energy."""
    i = int(t * fps)
    if i >= len(env) or env[i] < .12:
        return "rest"
    for c in cues:
        if c["start"] <= t < c["end"]:
            seq = [v for w in c["text"].split() for v in _visemes(w)]
            return seq[int((t - c["start"]) / (c["end"] - c["start"]) * len(seq))]
    return "rest"

def _key(keys, t):
    value = keys[0][1]
    for start, v in keys:
        if start <= t:
            value = v
    return value

def check(direction, cast):
    for cid, a in direction["actors"].items():
        if cid not in cast:
            raise KeyError(f"direction uses unknown character '{cid}'")
        for _, e in a["expressions"]:
            if e not in EXPRESSIONS:
                raise KeyError(f"unknown expression '{e}' for {cid}")
    shots = direction["shots"]
    for a, b in zip(shots, shots[1:]):
        if abs(a["end"] - b["start"]) > 1e-3:
            raise ValueError(f"gap or overlap between shots at {a['end']}s")

def build(direction, cues, env, fps):
    dur = direction["duration"]
    frames = []
    for i in range(int(round(dur * fps))):
        t = i / fps
        src = min(i, int(direction.get("freeze_from", dur) * fps))
        ts = src / fps
        shot = next((s for s in direction["shots"] if s["start"] <= ts < s["end"]), direction["shots"][-1])
        pos, target, lens = camera_at(shot, ts)
        speaker = next((s["who"] for s in direction.get("speech", []) if s["start"] <= ts < s["end"]), None)
        actors = {}
        for n, (cid, a) in enumerate(direction["actors"].items()):
            blink = int((ts + n * 1.37) * fps) % int(3.4 * fps) < max(2, fps // 10)
            actors[cid] = {"pos": a["pos"], "pose": pose_at(a["actions"], ts), "expression": _key(a["expressions"], ts),
                           "viseme": viseme_at(cues, env, fps, ts) if speaker == cid else "rest",
                           "blink": blink, "turn": _key(a["turn"], ts)}
        frames.append({"i": i, "src": src, "t": t, "shot": shot["name"], "cam": [pos, target, lens],
                       "speaker": speaker, "actors": actors})
    return frames
