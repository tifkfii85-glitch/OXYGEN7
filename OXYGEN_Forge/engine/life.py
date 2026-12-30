"""Background life: staggered, deterministic micro-actions and passing extras.

Each character has its own period and offset, so people never move together. Behaviour is a function of
global time, so it continues across cuts and renders identically every time."""
import math, zlib

PLACE = {"restaurant": ("sip", "eat", "talk", "talk"), "cafe": ("sip", "talk", "sip"), "cafe_night": ("sip", "talk"),
         "office": ("type", "paper", "type", "talk"), "boardroom": ("paper", "note", "talk"),
         "lobby": ("talk", "paper"), "cafeteria": ("eat", "sip", "talk"), "kitchen": ("talk",), "arena": ("talk",), "school_gate": ("talk", "adjust"), "bus": ("talk", "adjust"), "rooftop": ("talk",), "taxi": ("adjust",)}
# hand target (x outward, y down from the shoulder), hand angle, hand shape, prop
ARMS = {"sip": ((-30, 26), -120, "hold", "cup"), "eat": ((-36, 30), -130, "hold", None),
        "talk": ((60, 70), 5, "open", None), "type": ((-18, 118), 20, "relaxed", None),
        "paper": ((2, 80), -20, "hold", "paper"), "note": ((-26, 108), 30, "hold", None),
        "adjust": ((-34, 40), -100, "relaxed", None)}

def smooth(k):
    k = max(0.0, min(1.0, k)); return k * k * (3 - 2 * k)

def behaviour(cid, t, place, background, seated, toward, cue=None):
    """toward: -1/1 direction of the speaker. cue: seconds since something important was said."""
    seed = zlib.crc32(cid.encode())
    period = 3.4 + seed % 290 / 100
    w, ph = divmod(t + seed % 1000 / 137, period)
    pick = zlib.crc32(f"{cid}:{int(w)}".encode())
    env = smooth(ph / .7) * smooth((period * .78 - ph) / .7)          # ease in, hold, ease out, rest
    r = dict(turn=0.0, tilt=0.0, lean=0.0, gaze=0.0, arm=None, amount=0.0)
    kind = pick % 10
    if kind in (0, 1):                                    # look at the speaker
        r["turn"] = .32 * toward * env; r["gaze"] = toward * env
    elif kind == 2:                                       # glance away
        r["turn"] = -.26 * toward * env; r["gaze"] = -toward * env
    elif kind == 3:                                       # nod
        r["tilt"] = math.sin(ph * 7) * 3.0 * env
    elif kind == 4:                                       # posture shift
        r["lean"] = (2.6 if pick & 16 else -2.6) * env
    elif kind <= (8 if background else 5):                # place activity
        options = PLACE.get(place, ("talk",))
        act = options[(pick >> 5) % len(options)]
        if seated or act not in ("type",):
            r["arm"], r["amount"] = act, env
            if act in ("sip", "eat"):
                r["tilt"] = -4 * env
    if cue is not None:                                   # reactions ripple through the group
        d = cue - .15 - seed % 700 / 1000
        if 0 < d < .9:
            b = math.sin(d / .9 * math.pi)
            r["lean"] -= 2.0 * b; r["tilt"] += 3.5 * b; r["turn"] += .2 * toward * b
    if not background:                                    # principals stay calm
        for k in ("turn", "tilt", "lean", "gaze"):
            r[k] *= .5
        if r["arm"] not in (None, "talk", "adjust"):
            r["arm"], r["amount"] = None, 0.0
        r["amount"] *= .6
    return r

# set: list of (extra cast id, z, speed m/s, lane half width, action prop)
PASSERS = {"school_gate": [("x6", -2.7, .9, 10.0, "paper"), ("x9", -2.9, -.8, 10.0, None)], "cafeteria": [("x8", -2.3, .7, 8.0, "cup")],
           "restaurant": [("x8", -2.45, .75, 7.0, "cup")], "lobby": [("x5", -2.2, .9, 8.0, "paper")],
           "office": [("x7", -2.75, .7, 8.0, "paper")], "street_night": [("x6", -3.3, 1.0, 11.0, None), ("x9", -3.9, -.8, 11.0, None)],
           "cafe_ext": [("x6", -3.3, .9, 10.0, None), ("x10", -3.8, -.75, 10.0, None)], "cafe": [("x10", -2.2, .5, 7.0, "cup")]}

def passers(shot, t0, known):
    """Walking waiter / colleague / pedestrians behind the action."""
    out = {}
    for n, (cid, z, v, half, prop) in enumerate(PASSERS.get(shot["set"], [])):
        if cid in shot["cast"] or cid not in known:
            continue
        x = ((t0 * abs(v) + n * 5.3 + 2) % (2 * half)) - half
        x = x if v > 0 else -x
        out[cid] = dict(x=x, z=z, action="walk", expr="neutral", turn=.9 if v > 0 else -.9, vx=v, vz=0.0, passer=True, prop=prop)
    return out
