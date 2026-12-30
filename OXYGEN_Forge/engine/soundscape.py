"""Stereo soundscape: layered per-location ambience, natural crowd/applause, ducking, loudness.
Everything is synthesized (no third-party samples). Beds are built from non-periodic layers."""
import numpy as np

SR = 48000

def _n(d): return int(d * SR)
def _smooth(x, n):
    c = np.cumsum(np.concatenate([np.zeros(n), x])); return (c[n:] - c[:-n]) / n
def _band(rng, m, lo, hi):
    """Noise limited to lo..hi Hz (two moving averages)."""
    x = rng.standard_normal(m)
    y = _smooth(x, max(1, int(SR / hi / 2)))
    return y - _smooth(y, max(2, int(SR / lo / 2)))
def _drift(rng, m, rate):
    """Slow random level curve around 1 (never repeats)."""
    k = max(3, int(m / SR * rate) + 3)
    return np.interp(np.linspace(0, k - 1, m), np.arange(k), rng.uniform(.6, 1.35, k))
def pan(x, p):
    a = (p + 1) * np.pi / 4
    return np.stack([x * np.cos(a), x * np.sin(a)], 1) * 1.414
def add(bus, x, at):
    i = int(at * SR)
    if i < 0:
        x, i = x[-i:], 0
    n = min(len(x), len(bus) - i)
    if n > 0:
        bus[i:i + n] += x[:n]

# ---- one-shot events ----------------------------------------------------------
def _t(d): return np.arange(_n(d)) / SR
def clink(r):
    f = r.uniform(2200, 4600); t = _t(.25)
    return (np.sin(2 * np.pi * f * t) + .5 * np.sin(2 * np.pi * f * 1.53 * t)) * np.exp(-r.uniform(18, 35) * t)
def key(r): return _band(r, _n(.03), 1500, 6000) * np.exp(-160 * _t(.03))
def step(r): return _band(r, _n(.11), 90, 900) * np.exp(-45 * _t(.11)) * 2.0
def rustle(r): return _band(r, _n(.3), 2000, 7000) * np.sin(np.pi * _t(.3) / .3) ** 2 * r.uniform(.4, 1)
def scrape(r): return _band(r, _n(.35), 200, 900) * np.sin(np.pi * _t(.35) / .35)
def passby(r):
    d = r.uniform(2.5, 4.5); t = _t(d)
    env = np.exp(-((t - d / 2) / (d / 5)) ** 2)
    return (_band(r, len(t), 60, 700) * 1.6 + .25 * np.sin(2 * np.pi * r.uniform(70, 110) * t)) * env
def phrase(r):
    """A distant unintelligible sentence: pitched buzz through two vowel bands, syllable by syllable."""
    f0 = r.uniform(105, 230); out = []
    for _ in range(r.integers(3, 8)):
        d = r.uniform(.09, .24); t = _t(d)
        src = np.sign(np.sin(2 * np.pi * np.cumsum(f0 * r.uniform(.85, 1.2) * np.linspace(1.05, .92, len(t))) / SR))
        f1 = r.uniform(350, 800)
        v = _smooth(src, int(SR / f1 / 2)); v = v - _smooth(v, int(SR / 180))
        out.append(v * np.sin(np.pi * t / d) ** 1.5)
        out.append(np.zeros(_n(r.uniform(0, .07))))
    return _smooth(np.concatenate(out), 14)

def events(r, bus, d, make, per_sec, gain, spread=.9, clusters=1):
    t = r.exponential(1 / per_sec)
    while t < d:
        p = r.uniform(-spread, spread); far = r.uniform(.35, 1.0)
        for k in range(int(r.integers(1, clusters + 1))):
            add(bus, pan(make(r) * gain * far, p), t + k * r.uniform(.07, .16))
        t += r.exponential(1 / per_sec)

def murmur(r, bus, d, voices, gain):
    for v in range(voices):
        p = r.uniform(-.95, .95); t = r.uniform(0, 1.5); far = r.uniform(.4, 1.0)
        while t < d - .3:
            x = phrase(r)
            add(bus, pan(x * gain * far, p), t)
            t += len(x) / SR + r.exponential(1.6)

# room tone (band, level) and event layers per location
def bed(kind, d, seed):
    r = np.random.default_rng(seed); m = _n(d)
    bus = np.zeros((m, 2))
    kind = {"kitchen": "cafe_night", "kitchen_night": "cafe_night", "school_gate": "lobby", "cafeteria": "restaurant", "academy": "boardroom",
            "car_cabin": "taxi", "porch": "rooftop", "living_night": "living"}.get(kind, kind)
    def tone(lo, hi, g):
        for c in range(2):                     # independent noise per ear = width
            bus[:, c] += _band(r, m, lo, hi) * _drift(r, m, .4) * g
    if kind in ("cafe", "cafe_night"):
        busy = 1.0 if kind == "cafe" else .35
        tone(80, 900, .022); murmur(r, bus, d, 5 if kind == "cafe" else 2, .030 * busy)
        events(r, bus, d, clink, .55 * busy, .014); events(r, bus, d, step, .25, .02, clusters=4); events(r, bus, d, scrape, .08, .015)
        events(r, bus, d, lambda q: _band(q, _n(1.6), 2500, 8000) * np.sin(np.pi * _t(1.6) / 1.6), .05 * busy, .012)   # steam wand
    elif kind == "restaurant":
        tone(90, 1000, .022); murmur(r, bus, d, 9, .030)
        events(r, bus, d, clink, 1.4, .015, clusters=2); events(r, bus, d, step, .35, .018, clusters=5); events(r, bus, d, scrape, .1, .015)
    elif kind in ("office", "lobby", "boardroom", "elevator"):
        tone(40, 260, .045); tone(1500, 5000, .002)
        if kind in ("office", "lobby"):
            murmur(r, bus, d, 3, .016); events(r, bus, d, step, .2, .018, clusters=4)
        if kind == "office":
            events(r, bus, d, key, 1.6, .03, .7, clusters=6)
        events(r, bus, d, rustle, .12, .016); events(r, bus, d, scrape, .05, .012)
    elif kind == "arena":
        tone(90, 900, .035); murmur(r, bus, d, 18, .030); events(r, bus, d, step, .5, .02, clusters=4)
    elif kind == "bus":
        tone(25, 160, .11); tone(300, 2500, .006); events(r, bus, d, passby, .18, .05); events(r, bus, d, clink, .2, .004)
        bus += pan(np.sin(2 * np.pi * np.cumsum(47 * _drift(r, m, .5) ** .25) / SR) * .02, 0)
    elif kind == "taxi":
        tone(25, 140, .12); tone(500, 3000, .008); events(r, bus, d, passby, .3, .07)
        bus += pan(np.sin(2 * np.pi * np.cumsum(62 * _drift(r, m, .7) ** .2) / SR) * .024, 0)
    elif kind in ("street_night", "alley", "cafe_ext"):
        tone(60, 500, .045); tone(2500, 9000, .010)                      # city + rain
        events(r, bus, d, passby, .22 if kind != "alley" else .08, .09); events(r, bus, d, step, .3, .02, clusters=6)
        events(r, bus, d, lambda q: _band(q, _n(.05), 1500, 5000) * np.exp(-90 * _t(.05)), 3.0, .012)   # drops
    elif kind in ("rooftop", "tower"):
        tone(60, 420, .055); tone(600, 1400, .006); events(r, bus, d, passby, .1, .025)
    else:
        tone(50, 400, .03)
    f = min(m // 2, _n(.25))
    ramp = np.linspace(0, 1, f)[:, None]
    bus[:f] *= ramp; bus[-f:] *= ramp[::-1]
    return bus

def applause(seed, d=3.6, people=28):
    """Each person claps at their own tempo, tone, position and start; the crowd swells then thins out."""
    r = np.random.default_rng(seed); bus = np.zeros((_n(d + .4), 2))
    for _ in range(people):
        lo = r.uniform(600, 1400); hi = lo * r.uniform(2.2, 3.8)
        period = r.uniform(.19, .36); t = r.uniform(0, .7); stop = d * r.uniform(.6, 1.0)
        p = r.uniform(-.95, .95); g = r.uniform(.25, 1.0)
        while t < stop:
            clap = _band(r, _n(.045), lo, hi) * np.exp(-_t(.045) * r.uniform(90, 160))
            add(bus, pan(clap * g * min(1.0, .35 + t) * min(1.0, (stop - t) * 1.6 + .2) * .16, p), t)
            t += period * r.uniform(.88, 1.12)
    for k in (1, 2):                                   # short room reflections
        add(bus, bus.copy()[:, ::-1] * .18 / k, .037 * k)
    return bus

def crowd(seed, d=2.6):
    r = np.random.default_rng(seed); bus = np.zeros((_n(d), 2))
    murmur(r, bus, d, 16, .09)
    for c in range(2):
        bus[:, c] += _band(r, len(bus), 250, 1800) * .10
    return bus * (np.sin(np.pi * np.arange(len(bus)) / len(bus)) ** .6)[:, None]

def duck(voice, floor=.45):
    """Gain curve for everything under the voice: fast down, slow back up."""
    hop = _n(.02)
    frames = len(voice) // hop + 1
    lev = np.array([np.sqrt(np.mean(voice[i * hop:(i + 1) * hop] ** 2)) if i * hop < len(voice) else 0.0 for i in range(frames)])
    want = np.where(lev > .012, floor, 1.0)
    g = np.empty(frames); cur = 1.0
    for i, w in enumerate(want):
        cur += (w - cur) * (.5 if w < cur else .045)
        g[i] = cur
    return np.interp(np.arange(len(voice)), np.arange(frames) * hop, g)
