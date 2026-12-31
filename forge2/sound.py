"""Voice-over (untouched) plus synthesized foley placed on the shot that shows the action."""
import subprocess, wave
import numpy as np
import film
SR = 48000
rng = np.random.default_rng(3)

def t(d): return np.arange(int(SR * d)) / SR
def lowpass(x, n): return np.convolve(x, np.ones(n) / n, "same")
def noise(d): return rng.uniform(-1, 1, int(SR * d))
def tone(f, d, decay): return np.sin(2 * np.pi * f * t(d)) * np.exp(-t(d) * decay)

def sfx(name):
    if name == "whoosh": d = .42; return (lowpass(noise(d), 24) * 2.2) * np.sin(np.pi * t(d) / d) ** 2
    if name == "ding": return (tone(1318, .7, 6) + .5 * tone(1976, .7, 8)) * .35
    if name == "chime": return sum(np.pad(tone(f, .8, 5), (int(SR * i * .09), int(SR * (.3 - i * .09))))for i, f in enumerate((880, 1108, 1318))) * .22
    if name == "sparkle": return sum(np.pad(tone(f, .25, 14), (int(SR * i * .06), int(SR * (.5 - i * .06)))) for i, f in enumerate((2093, 2637, 3136, 3951))) * .2
    if name == "pop": d = .14; return np.sin(2 * np.pi * np.cumsum(420 + 900 * t(d) / d) / SR) * np.exp(-t(d) * 22) * .6
    if name == "tick": return lowpass(noise(.05), 4) * np.exp(-t(.05) * 90)
    if name == "drip": d = .25; return np.sin(2 * np.pi * np.cumsum(500 + 1300 * t(d) / d) / SR) * np.exp(-t(d) * 16) * .4
    if name == "low": return tone(62, 1.1, 3.2) * .8
    if name == "breath": d = 1.0; return lowpass(noise(d), 40) * np.sin(np.pi * t(d) / d) * 1.3
    if name == "rewind": d = .5; return np.sin(2 * np.pi * np.cumsum(1400 - 1100 * t(d) / d) / SR) * np.sin(np.pi * t(d) / d) * .2 * (1 + np.sin(2 * np.pi * 28 * t(d)))
    if name == "giggle": return sum(np.pad(tone(f, .12, 25), (int(SR * i * .13), int(SR * (.4 - i * .13)))) for i, f in enumerate((700, 820, 760, 900))) * .25
    if name == "soft": return tone(392, 1.2, 2.5) * .12 + tone(494, 1.2, 2.5) * .1
    if name == "crowd":
        d = 2.2; x = lowpass(noise(d), 12) - lowpass(noise(d), 90)
        return x * np.sin(np.pi * t(d) / d) ** .6 * (1 + .5 * np.sin(2 * np.pi * 5.3 * t(d))) * .55
    raise KeyError(name)

def build(shots, end, path):
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(film.VOICE), "-t", str(end), "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"])
    voice = np.frombuffer(raw, np.float32).reshape(-1, 2)
    out = np.zeros((int(end * SR), 2)); out[:len(voice)] = voice
    for s in shots:
        if s.get("sfx"):
            x = sfx(s["sfx"]); i = int(s["t0"] * SR); n = min(len(x), len(out) - i)
            pan = rng.uniform(.8, 1.0)
            out[i:i + n] += x[:n, None] * np.array([pan, 1.8 - pan]) * .16
    pcm = (np.clip(out, -1, 1) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
    return path
