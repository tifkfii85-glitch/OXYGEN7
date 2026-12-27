"""Audio stage: voice-over segment + synthesized SFX, ambience and music on one timeline."""
import subprocess, wave
import numpy as np

SR = 48000
_rng = np.random.default_rng(5)

def load(path, start, dur):
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(start), "-t", str(dur), "-i", path, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                       capture_output=True, check=True)
    x = np.frombuffer(r.stdout, np.float32)
    return np.pad(x, (0, max(0, int(dur * SR) - len(x))))[:int(dur * SR)].copy()

def _t(d): return np.arange(int(d * SR)) / SR
def _smooth(x, n): return np.convolve(x, np.ones(n) / n, "same")

def sfx(name, dur=1.0):
    if name == "record_scratch":
        t = _t(.55); f = 900 + 700 * np.sin(2 * np.pi * 5.5 * t)
        return (np.sin(2 * np.pi * np.cumsum(f) / SR) * .5 + _rng.standard_normal(len(t)) * .4) * np.exp(-3 * t) * .35
    if name == "bass_hit":
        t = _t(1.2); return np.sin(2 * np.pi * np.cumsum(45 + 70 * np.exp(-9 * t)) / SR) * np.exp(-3.2 * t) * .7
    if name == "cup":
        t = _t(.35); return (np.sin(2 * np.pi * 2350 * t) + .6 * np.sin(2 * np.pi * 3720 * t)) * np.exp(-18 * t) * .16
    if name == "whoosh":
        t = _t(.5); return _smooth(_rng.standard_normal(len(t)), 24) * np.sin(np.pi * t / .5) ** 2 * .8
    if name == "notification":
        t = _t(.45); return np.sin(2 * np.pi * np.where(t < .16, 880, 1320) * t) * np.exp(-6 * t) * .25
    if name == "rain":
        n = _rng.standard_normal(int(dur * SR)); return (n - _smooth(n, 12)) * .014 + _smooth(n, 60) * .06
    if name == "music":
        t = _t(dur); return sum(np.sin(2 * np.pi * f * t) for f in (146.8, 220, 277.2)) * (.75 + .25 * np.sin(2 * np.pi * .25 * t)) * .007
    raise ValueError(f"unknown sfx: {name}")

def mix(vo, events, out):
    bus = vo.copy(); dur = len(vo) / SR
    for e in events:
        s = sfx(e["name"], dur - e["t"]); i = int(e["t"] * SR)
        bus[i:i + len(s)] += s[:max(0, len(bus) - i)] * e.get("gain", 1.0)
    bus /= max(1.0, np.abs(bus).max() / .98)
    with wave.open(out, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((bus * 32767).astype("<i2").tobytes())

def envelope(vo, fps):
    n = SR // fps
    e = np.array([np.sqrt(np.mean(vo[i:i + n] ** 2)) for i in range(0, len(vo) - n + 1, n)])
    return e / (np.percentile(e, 95) + 1e-9)
