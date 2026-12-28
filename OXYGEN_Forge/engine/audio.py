"""Voice-over (untouched level) + synthesized SFX, ambience and music beds."""
import subprocess, wave
import numpy as np
from audio import mix as old
from engine import soundscape

SR = 48000
rng = np.random.default_rng(11)

def t_(d): return np.arange(int(d * SR)) / SR
def lp(x, n): 
    c = np.cumsum(np.concatenate([np.zeros(n), x])); return (c[n:] - c[:-n]) / n
def noise(d): return rng.standard_normal(int(d * SR))
def tone(f, d, decay=0.0, gain=.2):
    t = t_(d); return np.sin(2 * np.pi * f * t) * np.exp(-decay * t) * gain
def sweep(f0, f1, d, gain=.2):
    t = t_(d); return np.sin(2 * np.pi * np.cumsum(np.linspace(f0, f1, len(t))) / SR) * np.sin(np.pi * t / d) * gain
def seq(*parts):
    n = max(int(at * SR) + len(x) for at, x in parts)
    out = np.zeros(n)
    for at, x in parts:
        i = int(at * SR); out[i:i + len(x)] += x
    return out
def click(gain=.3, d=.05): return lp(noise(d), 3) * np.exp(-90 * t_(d)) * gain
def burst(d, n, decay, gain): return lp(noise(d), n) * np.exp(-decay * t_(d)) * gain

def sfx(name):
    if name in ("record_scratch", "bass_hit", "cup", "whoosh", "notification"):
        return old.sfx(name)
    m = {
        "flash": lambda: burst(.3, 4, 12, .2), "rewind": lambda: sweep(300, 1400, .7, .12), "alarm": lambda: seq(*[(i * .18, tone(1320, .1, 3, .12)) for i in range(4)]),
        "pop": lambda: sweep(300, 900, .12, .2), "cash": lambda: seq((0, click(.3)), (.07, tone(2093, .5, 9, .1)), (.1, tone(2637, .5, 9, .08))),
        "trombone": lambda: seq((0, tone(233, .24, 2, .12)), (.24, tone(220, .24, 2, .12)), (.48, sweep(208, 160, .6, .16))),
        "ding": lambda: tone(1568, .8, 5, .15), "heartbeat": lambda: seq((0, tone(55, .2, 14, .6)), (.28, tone(50, .2, 14, .45))),
        "glitch": lambda: np.sign(tone(120, .25, 0, 1)) * noise(.25) * .06, "shimmer": lambda: seq(*[(i * .06, tone(1200 * 1.26 ** i, .5, 8, .05)) for i in range(5)]),
        "slap": lambda: burst(.18, 2, 30, .35), "decline": lambda: seq((0, np.sign(tone(440, .14, 0, 1)) * .08), (.2, np.sign(tone(330, .2, 0, 1)) * .08)),
        "cough": lambda: seq((0, burst(.18, 8, 18, .5)), (.25, burst(.2, 8, 16, .4))), "door": lambda: seq((0, burst(.3, 30, 14, 1.0)), (0, tone(90, .3, 16, .3))),
        "smash": lambda: seq((0, burst(.6, 2, 9, .3)), *[(rng.uniform(0, .3), tone(rng.uniform(2000, 5000), .25, 20, .06)) for _ in range(9)]),
        "grab": lambda: burst(.2, 14, 20, .7), "tension_hit": lambda: seq((0, tone(73, 1.2, 3, .3)), (0, tone(77.8, 1.2, 3, .25))),
        "slide": lambda: lp(noise(.4), 10) * np.sin(np.pi * t_(.4) / .4) * .25, "marker": lambda: seq(*[(i * .14, sweep(1800, 2600, .1, .035)) for i in range(5)]),
        "sting": lambda: seq((0, tone(622, .9, 4, .09)), (0, tone(659, .9, 4, .09))), "powerup": lambda: sweep(220, 1100, .5, .15),
        "keys": lambda: seq(*[(i * .08, tone(3000 + 400 * (i % 3), .15, 30, .07)) for i in range(6)]),
        "engine": lambda: (tone(70, 1.0, 1.2, .25) + tone(141, 1.0, 1.2, .12)) * (1 + .5 * np.sin(2 * np.pi * 28 * t_(1.0))),
        "pencil_snap": lambda: seq((0, click(.6)), (.02, tone(1900, .08, 60, .2))), "monitor": lambda: seq((0, tone(988, .14, 2, .09)), (.6, tone(988, .14, 2, .09))),
        "pen": lambda: seq(*[(i * .11, sweep(1500, 2400, .09, .03)) for i in range(6)]), "tick": lambda: seq(*[(i * .25, click(.35, .03)) for i in range(5)]),
        "laugh": lambda: seq(*[(i * .17, sweep(330, 240, .13, .09)) for i in range(5)]), "sparkle": lambda: seq(*[(i * .07, tone(f, .4, 8, .07)) for i, f in enumerate((1047, 1319, 1568, 2093))]),
        "giggle": lambda: seq(*[(i * .11, sweep(700, 900, .08, .07)) for i in range(5)]), "buzz": lambda: seq((0, np.sign(tone(150, .25, 0, 1)) * .07), (.4, np.sign(tone(150, .25, 0, 1)) * .07)),
        "paper": lambda: burst(.35, 2, 8, .12), "chair": lambda: sweep(400, 180, .3, .08), "alarm_short": lambda: seq((0, sweep(600, 900, .2, .14)), (.22, sweep(600, 900, .2, .14))),
        "footsteps": lambda: seq(*[(i * .24, burst(.1, 24, 36, 1.3)) for i in range(7)]),
        "applause": lambda: seq(*[(rng.uniform(0, 1.6), burst(.06, 3, 60, .14)) for _ in range(140)]),
        "crowd": lambda: lp(noise(1.6), 20) * np.sin(np.pi * t_(1.6) / 1.6) * (1 + .6 * np.sin(2 * np.pi * 7 * t_(1.6))) * .45,
        "lock": lambda: seq((0, click(.5)), (.16, click(.6))), "knock": lambda: seq(*[(i * .22, seq((0, tone(160, .1, 30, .4)), (0, click(.2)))) for i in range(3)]),
        "coin": lambda: seq((0, tone(1760, .3, 10, .09)), (.09, tone(2349, .4, 9, .09))), "chime": lambda: seq((0, tone(1319, 1.0, 3.5, .14)), (.3, tone(1047, 1.2, 3, .14))),
        "freeze_ice": lambda: seq(*[(i * .09, tone(3200 - i * 250, .3, 14, .06)) for i in range(5)]), "low_hit": lambda: tone(49, 1.4, 2.5, .5),
        "thunder": lambda: lp(noise(2.2), 220) * np.exp(-1.4 * t_(2.2)) * 3.0, "siren": lambda: np.sin(2 * np.pi * np.cumsum(750 + 200 * np.sin(2 * np.pi * 1.5 * t_(1.8))) / SR) * np.sin(np.pi * t_(1.8) / 1.8) * .05,
        "scan": lambda: seq(*[(i * .09, tone(900 + i * 140, .06, 8, .07)) for i in range(7)]), "drip": lambda: sweep(1200, 500, .12, .2),
        "tires": lambda: sweep(900, 500, .7, .07) + lp(noise(.7), 4) * .05, "gong": lambda: tone(98, 2.4, 1.6, .3) + tone(147.5, 2.4, 2, .15) + tone(233, 2.4, 3, .08),
        "slam": lambda: seq((0, burst(.3, 20, 15, 1.2)), (0, tone(60, .5, 9, .5))), "powerdown": lambda: sweep(700, 80, 1.1, .16),
        "gavel": lambda: seq((0, tone(190, .15, 25, .45)), (0, click(.4)), (.24, tone(190, .15, 25, .45)), (.24, click(.4))),
        "fanfare": lambda: seq(*[(i * .13, tone(f, .8, 3.5, .1)) for i, f in enumerate((523, 659, 784, 1047))]),
        "stamp": lambda: seq((.5, burst(.2, 14, 22, 1.0)), (.5, tone(80, .3, 14, .4))),
        "infinity": lambda: sum(tone(f, 3.0, .9, .06) for f in (220, 330, 440.7, 662)),
    }
    if name not in m:
        raise ValueError(f"unknown sfx: {name}")
    return m[name]()

def ambience(kind, d):
    n = noise(d)
    if kind == "rain":
        return (n - lp(n, 6)) * .010 + lp(n, 60) * .03
    if kind == "cafe":
        return lp(n, 30) * .035 * (1 + .5 * np.sin(2 * np.pi * .7 * t_(d))) + (n - lp(n, 6)) * .003
    if kind == "bus":
        return tone(52, d, 0, .02) + lp(n, 150) * .12
    if kind == "office":
        return lp(n, 40) * .018 + tone(120, d, 0, .003)
    if kind == "city":
        return lp(n, 200) * .12
    return lp(n, 80) * .025   # room

def music(kind, d):
    chords = {"tension": [(110, 130.8, 164.8), (103.8, 123.5, 155.6)], "wonder": [(261.6, 329.6, 392), (220, 277.2, 329.6), (174.6, 220, 261.6), (196, 246.9, 293.7)],
              "curious": [(220, 261.6, 329.6), (196, 246.9, 293.7)], "heist": [(146.8, 174.6, 220), (130.8, 155.6, 196)], "romance": [(261.6, 329.6, 392), (220, 261.6, 329.6), (174.6, 220, 261.6), (196, 246.9, 293.7)],
              "mystery": [(98, 146.8, 155.6), (92.5, 138.6, 146.8)], "chase": [(110, 130.8, 164.8), (116.5, 138.6, 174.6)], "calm": [(174.6, 220, 261.6), (164.8, 196, 246.9)],
              "clock": [(103.8, 130.8, 155.6), (98, 116.5, 146.8)], "warm": [(261.6, 329.6, 392), (349.2, 440, 523.3), (293.7, 370, 440), (392, 493.9, 587.3)]}[kind]
    bpm = {"heist": 112, "chase": 148, "clock": 60, "romance": 76, "warm": 80, "wonder": 92}.get(kind, 70)
    beat = 60 / bpm
    out = np.zeros(int(d * SR))
    bar = beat * 4
    for k in range(int(d / bar) + 1):
        ch = chords[k % len(chords)]
        i = int(k * bar * SR)
        t = t_(min(bar, d - k * bar))
        if not len(t):
            break
        env = np.minimum(1, t * 3) * np.minimum(1, (len(t) / SR - t) * 3)
        out[i:i + len(t)] += sum(np.sin(2 * np.pi * f * t) + .25 * np.sin(4 * np.pi * f * t) for f in ch) * env * .006
        for b in range(8):
            at = k * bar + b * beat / 2
            if at >= d - .4:
                break
            j = int(at * SR)
            if kind in ("heist", "chase"):
                x = tone(ch[0] / 2, .22, 14, .05) if b % 2 == 0 else click(.04)
            elif kind == "clock":
                x = click(.09, .03)
            elif kind in ("romance", "warm", "wonder", "calm"):
                x = tone(ch[b % 3] * 2, .5, 7, .014)
            else:
                x = tone(ch[0] / 2, .35, 9, .03) if b % 4 == 0 else np.zeros(1)
            out[j:j + len(x)] += x[:len(out) - j]
    fade = min(len(out) // 2, SR)
    out[:fade] *= np.linspace(0, 1, fade); out[-fade:] *= np.linspace(1, 0, fade)
    return out

def add(bus, x, at):
    i = int(at * SR)
    n = min(len(x), len(bus) - i)
    if n > 0:
        bus[i:i + n] += x[:n]

def build(voice_path, shots, direction, out_wav, fps=30):
    total = shots[-1]["f1"] / fps
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(voice_path), "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True, check=True)
    voice = np.frombuffer(r.stdout, np.float32)
    m = int(round(total * SR))
    voice_end = len(voice) / SR
    speech = np.zeros(m); speech[:len(voice)] += voice[:m]
    under = np.zeros((m, 2))               # ambience + music, ducked under the voice
    fx = np.zeros((m, 2))                  # action sounds, ducked lightly
    live = [s for s in shots if s["ins"] != "endcard"]
    run = []
    for i, s in enumerate(live):           # one continuous bed per stretch in the same location
        run.append(s)
        if i + 1 == len(live) or live[i + 1]["set"] != s["set"]:
            a, b = run[0]["f0"] / fps, run[-1]["f1"] / fps
            soundscape.add(under, soundscape.bed(run[0]["set"], b - a + .25, 100 + run[0]["id"]), a)
            run = []
    for sc in direction.SCENES:
        own = [s for s in live if s["scene"] == sc["n"]]
        a, b = own[0]["f0"] / fps, own[-1]["f1"] / fps
        mus = music(sc["music"], b - a) * 1.15
        lag = int(.012 * SR)               # a few ms between ears widens the pad
        soundscape.add(under, np.stack([mus, np.concatenate([np.zeros(lag), mus[:-lag]])], 1), a)
    hush = [s for s in shots if s["fx"] == "hush"]
    if hush:                               # script: cut to silence on the infinity symbol
        under[int(hush[0]["f0"] / fps * SR):int(voice_end * SR)] *= .08
    for s in shots:
        at = s["f0"] / fps + .02
        p = float(np.clip(next(iter(s["cast"].values()))["x"] / 4, -.5, .5)) if s["cast"] else 0.0
        for k, name in enumerate(s["sfx"] or []):
            if name == "applause":
                soundscape.add(fx, soundscape.applause(s["id"]) * .9, at)
            elif name == "crowd":
                soundscape.add(fx, soundscape.crowd(s["id"]) * .9, at)
            else:
                soundscape.add(fx, soundscape.pan(sfx(name) * .55, p), at + .12 * k)
        if s["w"]:
            soundscape.add(fx, soundscape.pan(sfx("pop") * .3, p), s["f0"] / fps)
    soundscape.add(under, soundscape.pan(music("warm", total - voice_end) * 2.2, 0), voice_end)
    g = soundscape.duck(speech)[:, None]
    mix = speech[:, None] * 1.0 + under * g + fx * (.35 + .65 * g)
    # loudness: bring speech to about -16 LUFS, then a soft limiter so nothing clips
    active = speech[np.abs(speech) > .01]
    mix *= min(3.0, .15 / (np.sqrt(np.mean(active ** 2)) + 1e-9))
    over = np.abs(mix) > .7
    mix[over] = np.sign(mix[over]) * (.7 + .18 * np.tanh((np.abs(mix[over]) - .7) / .18))
    peak = float(np.abs(mix).max())
    with wave.open(str(out_wav), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((mix * 32767).astype("<i2").tobytes())
    return dict(seconds=m / SR, voice_seconds=voice_end, peak=peak, channels=2)
