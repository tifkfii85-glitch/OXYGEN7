"""شخصية القناة: سماوي متدرج من غير شعر، براس مربع مدوّر، ولبس البطل.

frame = draw_hero(t, expression="happy", motion="wave")  # صورة RGBA شفافة
الملف ده مش بيعمل رندر لوحده.
"""
import math
from PIL import Image, ImageDraw

_rig = {"__name__": "rig"}
exec(open("rig.py", encoding="utf-8").read().split("bg=Image.open")[0], _rig)
C, arm, leg, REL = _rig["C"], _rig["arm"], _rig["leg"], _rig["REL"]
S, INK, BK, PU, TE = _rig["S"], _rig["INK"], _rig["BK"], _rig["PU"], _rig["TE"]

SKY_TOP, SKY_BOTTOM = (214, 244, 255), (104, 188, 244)
# لون الإيدين من نفس التدرج
_rig["SK"] = (178, 224, 252)

# eye: فتحة العين 0..1 | brow: (ارتفاع الطرف الداخلي، الطرف الخارجي) | mouth: الشكل
EXPRESSIONS = {
    "neutral":   dict(eye=1.0,  brow=(0, 6),    mouth="smirk"),
    "happy":     dict(eye=0.0,  brow=(10, 8),   mouth="grin"),
    "angry":     dict(eye=0.75, brow=(-12, 14), mouth="shout"),
    "surprised": dict(eye=1.2,  brow=(20, 18),  mouth="o"),
    "sad":       dict(eye=0.8,  brow=(14, -6),  mouth="frown"),
    "confused":  dict(eye=0.9,  brow=(0, 6),    mouth="flat", raise_one=16),
    "thinking":  dict(eye=0.55, brow=(2, 6),    mouth="flat", raise_one=10),
    "sleepy":    dict(eye=0.15, brow=(2, 0),    mouth="flat"),
}

OPEN, FIST, POINT, THUMB = [0, 0, 0, 0], [.9, 1, 1, 1], [.8, 0, 1, 1], [0, 1, 1, 1]
REST = (14, 4, 0, REL, 6)  # كتف، كوع، رسغ، ثني الأصابع، فتحها


def _motion(name, t):
    """يرجع (ذراع، ذراع، رفع الرجلين، ارتفاع الجسم، ميل الراس)."""
    R = L = REST
    lifts, bob, tilt = (0, 0), 0, 0
    if name in ("walk", "run"):
        fast = name == "run"
        ph = t * 2 * math.pi * (2.6 if fast else 1.7)
        amp = 1.0 if fast else .65
        lifts = (max(0, math.sin(ph)) * amp, max(0, -math.sin(ph)) * amp)
        bob = abs(math.sin(ph)) * (18 if fast else 8)
        swing = lambda s: ((30 if fast else 14) + s * math.sin(ph) * (16 if fast else 7),
                           (-70 if fast else 4) + s * math.sin(ph) * (30 if fast else 12),
                           0, FIST if fast else REL, 4)
        R, L = swing(-1), swing(1)
        tilt = math.sin(ph) * 2
    elif name == "wave":
        L = (75, 95 + 25 * math.sin(t * 11), 12 * math.sin(t * 11 - .8), OPEN, 14)
        tilt = 5
    elif name == "point":
        R, tilt = (72, 18, 0, POINT, 0), -4
    elif name == "thumbs_up":
        L, tilt = (48, -138, -5, THUMB, 0), 4
    elif name == "think":
        L, tilt = (35, -165, 0, POINT, 0), -6
    elif name == "talk":
        k = math.sin(t * 5)
        R = (38 + 6 * k, 55 + 12 * k, 0, OPEN, 10)
        L = (30 - 5 * k, 40 - 10 * k, 0, REL, 8)
        tilt = k * 3
    elif name != "idle":
        raise ValueError("unknown motion: " + name)
    return R, L, lifts, bob, tilt


def _head(c, cx, cy, tilt):
    """راس مربع مدوّر بتدرج سماوي وخط كحلي."""
    rx, ry = 100, 90
    a = math.radians(tilt)

    def rot(x, y):
        return (cx + x * math.cos(a) - y * math.sin(a), cy + x * math.sin(a) + y * math.cos(a))

    pts = []
    for i in range(96):
        u = 2 * math.pi * i / 96
        co, si = math.cos(u), math.sin(u)
        pts.append(c.q(rot(rx * math.copysign(abs(co) ** .72, co),
                           ry * math.copysign(abs(si) ** .72, si))))
    ys = [p[1] for p in pts]
    top, height = int(min(ys)), int(max(ys) - min(ys)) + 1
    ramp = Image.new("RGBA", (1, height))
    for y in range(height):
        k = y / max(1, height - 1)
        ramp.putpixel((0, y), tuple(int(p + (q - p) * k) for p, q in zip(SKY_TOP, SKY_BOTTOM)) + (255,))
    fill = Image.new("RGBA", c.im.size, (0, 0, 0, 0))
    fill.paste(ramp.resize((c.im.width, height)), (0, top))
    mask = Image.new("L", c.im.size, 0)
    ImageDraw.Draw(mask).polygon(pts, fill=255)
    c.im.paste(fill, (0, 0), mask)
    c.d.line(pts + pts[:3], fill=INK, width=5 * S, joint="curve")
    # لمعة خفيفة
    c.line([rot(-70, 40), rot(-55, 62), rot(-30, 72)], 9, (240, 252, 255))
    return rot


def _face(c, rot, e, blink, talk):
    for s in (-1, 1):
        x, open_ = s * 39, 0 if blink else e["eye"]
        if open_ < .1:
            lift = 7 if e["mouth"] == "grin" else -4
            c.line([rot(x - 18, -10), rot(x, -10 + lift), rot(x + 18, -10)], 7, INK)
        else:
            h = 22 * open_
            c.oval(rot(x, -10), 18, h, (24, 30, 130), 4)
            c.oval(rot(x, -10 - h * .22), 11, h * .55, (40, 110, 240), 0)
            c.oval(rot(x - 6, -10 + h * .4), 5, min(6, h * .3), (255, 255, 255), 0)
        inner, outer = e["brow"]
        up = e.get("raise_one", 0) if s > 0 else 0
        c.cap(rot(s * 19, 22 + inner + up), rot(s * 61, 22 + outer + up), 11, (20, 18, 80), 0)
    shape = "o" if talk > .5 else e["mouth"]
    if shape == "o":
        c.oval(rot(0, -53), 14, 17, (86, 34, 96), 4)
    elif shape in ("grin", "shout"):
        w = 27 if shape == "grin" else 22
        c.poly([rot(-w, -44), rot(w, -44), rot(w * .65, -66), rot(0, -72), rot(-w * .65, -66)], (86, 34, 96))
    else:
        curve = {"smirk": lambda x: .012 * x * x + .12 * x - 57,
                 "frown": lambda x: -.016 * x * x - 48,
                 "flat": lambda x: -53}[shape]
        c.line([rot(x, curve(x)) for x in (-22, -11, 0, 11, 22)], 6, INK)


def _body(c, b, t):
    c.oval((0, 292 + b), 88, 42, BK)
    c.poly([(-66, 292 + b), (-42, 306 + b), (42, 306 + b), (66, 292 + b), (60, 148 + b * .4), (-60, 148 + b * .4)], BK)
    c.cap((-54, 152 + b * .4), (54, 152 + b * .4), 22, PU)
    c.poly([(-36, 210 + b), (36, 210 + b), (48, 176 + b), (-48, 176 + b)], (50, 44, 74))
    for s in (-1, 1):
        sw = math.sin(t * 3 + s) * 4
        c.cap((s * 19, 290 + b), (s * 23 + sw, 240 + b), 4, TE, 3)
        c.cap((s * 23 + sw, 240 + b), (s * 24 + sw, 226 + b), 9, TE, 3)


def draw_hero(t=0.0, expression="neutral", motion="idle"):
    """صورة RGBA شفافة 2560x1440، رجلين الشخصية على ارتفاع 668*S."""
    e = EXPRESSIONS[expression]
    R, L, lifts, bob, tilt = _motion(motion, t)
    c = C()
    b = math.sin(t * 2.6) * 2.5 + bob
    leg(c, -1, lifts[0])
    leg(c, 1, lifts[1])
    _body(c, b, t)
    rot = _head(c, tilt * 1.2, 385 + b, tilt)
    blink = (t % 2.7) > 2.55
    talk = max(0, math.sin(t * 14)) if motion == "talk" else 0
    _face(c, rot, e, blink, talk)
    # الإيد المرفوعة للتفكير لازم تترسم فوق الوش، فالدراعين آخر حاجة
    for side, p in ((-1, R), (1, L)):
        arm(_Offset(c, b), side, p)
    return c.im


class _Offset:
    """يحرك الدراع مع الجسم لفوق وتحت."""
    def __init__(self, c, dy):
        self.c, self.dy = c, dy

    def cap(self, a, b, w, col, o=4):
        self.c.cap((a[0], a[1] + self.dy), (b[0], b[1] + self.dy), w, col, o)

    def oval(self, p, rx, ry, col, o=5):
        self.c.oval((p[0], p[1] + self.dy), rx, ry, col, o)

