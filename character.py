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
    "fear":      dict(eye=1.15, brow=(18, -4),  mouth="o"),
    "doubt":     dict(eye=0.6,  brow=(-3, 6),   mouth="flat", raise_one=14),
    "sleepy":    dict(eye=0.15, brow=(2, 0),    mouth="flat"),
}

OPEN, FIST, POINT, THUMB = [0, 0, 0, 0], [.9, 1, 1, 1], [.8, 0, 1, 1], [0, 1, 1, 1]
REST = (14, 4, 0, REL, 6)  # كتف، كوع، رسغ، ثني الأصابع، فتحها


# أشكال البق للكلام: (نص العرض، نص الارتفاع)
VISEMES = {"rest": None, "A": (18, 17), "E": (25, 9), "I": (20, 6), "O": (13, 16), "U": (8, 9), "M": (17, 2), "F": (19, 5)}
VIEWS = ("front", "side", "back")
PROPS = ("book", "phone", "ball")
MOTIONS = ("idle", "walk", "run", "wave", "point", "thumbs_up", "think", "talk", "sit", "hold")


def lipsync(cues, t):
    """cues = [(وقت البداية بالثانية, "A"), ...] مترتبة. يرجع شكل البق في اللحظة t."""
    shape = "rest"
    for start, v in cues:
        if start > t:
            break
        shape = v
    return shape


# المقاسات: جسم نحيف، رجلين أطول وأرفع، راس كبير مدوّر، إيدين أكبر
XS, LEG, HAND, THIN = 1.14, 1.18, 1.14, 0.95
TORSO = 1.32  # طول الجذع
ARM_COLOR = (62, 56, 96)


class _Body(C):
    def q(self, p):
        x, y = p
        if y < 160:
            y = y * LEG
        else:
            y = 160 * LEG + (min(y, 300) - 160) * TORSO + max(0, y - 300)
        return super().q((x * XS, y))


class _Scaled:
    """يكبّر أو يصغّر رسم جزء (إيد حوالين الرسغ، أو سُمك الرجل)."""
    def __init__(self, c, origin=None, k=1.0, width=1.0):
        self.c, self.o, self.k, self.w = c, origin, k, width

    def _p(self, p):
        if self.o is None:
            return p
        return (self.o[0] + (p[0] - self.o[0]) * self.k, self.o[1] + (p[1] - self.o[1]) * self.k)

    def cap(self, a, b, w, col, o=4):
        col = ARM_COLOR if col == BK and self.o is None and self.w == 1.0 else col
        self.c.cap(self._p(a), self._p(b), w * self.k * self.w, col, o)

    def oval(self, p, rx, ry, col, o=5):
        col = ARM_COLOR if col == BK and self.o is None and self.w == 1.0 else col
        thin = self.w if col == _rig["PN"] else 1
        self.c.oval(self._p(p), rx * self.k * thin, ry * self.k * thin, col, o)


_hand = _rig["hand"]
_rig["hand"] = lambda c, wr, *a: _hand(_Scaled(c, wr, HAND), wr, *a)


# ألوان اللبس: (الهودي، الدراعين، الحواف، الرباط). ضيفوا أي لبس جديد هنا
OUTFITS = {
    "hero":   ((40, 36, 60),   (62, 56, 96),   (128, 66, 214), (66, 214, 230)),
    "forest": ((34, 84, 66),   (48, 112, 88),  (236, 184, 72), (250, 240, 214)),
    "brick":  ((150, 52, 56),  (180, 70, 70),  (246, 222, 190), (60, 40, 70)),
}


def _wear(name):
    global BK, ARM_COLOR, PU, TE
    BK, ARM_COLOR, PU, TE = OUTFITS[name]
    _rig["BK"], _rig["PU"], _rig["TE"] = BK, PU, TE


def _shade(col, k=.72):
    return tuple(int(v * k) for v in col)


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
    elif name == "sit":
        R = L = (22, -30, 0, REL, 6)
    elif name == "hold":
        L = (28, 62, 0, [.3, .45, .5, .55], 2)
    elif name != "idle":
        raise ValueError("unknown motion: " + name)
    return R, L, lifts, bob, tilt


def _head(c, cx, cy, tilt):
    """راس مربع مدوّر بتدرج سماوي وخط كحلي."""
    rx, ry = 93, 98
    a = math.radians(tilt)

    def rot(x, y):
        return (cx + x * math.cos(a) - y * math.sin(a), cy + x * math.sin(a) + y * math.cos(a))

    pts = []
    for i in range(96):
        u = 2 * math.pi * i / 96
        co, si = math.cos(u), math.sin(u)
        pts.append(c.q(rot(rx * math.copysign(abs(co) ** .9, co),
                           ry * math.copysign(abs(si) ** .9, si))))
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


def _face(c, rot, e, blink, talk, viseme=None, brows=(0, 0)):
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
        up = (e.get("raise_one", 0) if s > 0 else 0) + brows[0 if s < 0 else 1]
        c.cap(rot(s * 19, 22 + inner + up), rot(s * 61, 22 + outer + up), 11, (20, 18, 80), 0)
    shape = "o" if talk > .5 else e["mouth"]
    if viseme and VISEMES[viseme]:
        w, h = VISEMES[viseme]
        if h <= 2:
            c.line([rot(-w, -53), rot(w, -53)], 7, INK)
        else:
            c.oval(rot(0, -53), w, h, (86, 34, 96), 4)
    elif shape == "o":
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
    for side in (-1, 1):  # الكتفين
        c.oval((side * 54, 280 + b), 24, 24, BK, 4)
    c.line([(46, 270 + b), (50, 215 + b), (48, 172 + b)], 12, _shade(BK))  # ظل وطيات
    c.line([(-50, 190 + b), (-34, 180 + b), (-22, 182 + b)], 5, _shade(BK, .6))
    c.line([(24, 232 + b), (36, 224 + b), (50, 226 + b)], 5, _shade(BK, .6))
    c.cap((0, 292 + b), (0, 322 + b), 30, _rig["SK"], 4)  # رقبة قصيرة
    c.line([(-34, 310 + b), (0, 290 + b), (34, 310 + b)], 11, PU)  # ياقة
    c.cap((-54, 152 + b * .4), (54, 152 + b * .4), 22, PU)
    c.poly([(-36, 210 + b), (36, 210 + b), (48, 176 + b), (-48, 176 + b)], _shade(ARM_COLOR, .8))
    for s in (-1, 1):
        sw = math.sin(t * 3 + s) * 4
        c.cap((s * 19, 290 + b), (s * 23 + sw, 240 + b), 4, TE, 3)
        c.cap((s * 23 + sw, 240 + b), (s * 24 + sw, 226 + b), 9, TE, 3)


def _prop(c, name, x, y):
    if name == "book":
        c.poly([(x - 24, y - 6), (x + 24, y - 2), (x + 20, y + 58), (x - 28, y + 54)], (226, 84, 72))
        c.cap((x - 14, y + 36), (x + 8, y + 38), 7, (255, 238, 214), 0)
    elif name == "phone":
        c.poly([(x - 14, y - 4), (x + 14, y - 4), (x + 14, y + 46), (x - 14, y + 46)], (38, 40, 66))
        c.cap((x, y + 8), (x, y + 34), 18, (120, 200, 240), 0)
    elif name == "ball":
        c.oval((x, y + 24), 28, 28, (246, 168, 56))
    else:
        raise ValueError("unknown prop: " + name)


def _sit_legs(c, drop):
    for s in (-1, 1):
        hip, knee, foot = (s * 30, 160 - drop), (s * 52, 112 - drop * .4), (s * 50, 30)
        c.cap(hip, knee, 44, _rig["PN"])
        c.cap(knee, foot, 38, _rig["PN"])
        c.oval((s * 54, 20), 37, 23, _rig["WH"])
        c.cap((s * 40, 22), (s * 66, 22), 5, TE, 0)


def _side(c, t, e, b, motion, blink, talk, viseme):
    """منظر جانبي، الشخصية باصة لليمين. اعكس الصورة للشمال."""
    fast = motion == "run"
    moving = motion in ("walk", "run")
    ph = t * 2 * math.pi * (2.6 if fast else 1.7)
    skin, PN, WH = _rig["SK"], _rig["PN"], _rig["WH"]

    def joint(p, ang, length):  # الزاوية من تحت لقدام
        a = math.radians(ang)
        return (p[0] + math.sin(a) * length, p[1] + math.cos(a) * -length)

    def side_leg(phase):
        swing = math.sin(ph + phase) * (42 if fast else 26) if moving else 0
        bend = max(0, math.cos(ph + phase)) * (75 if fast else 40) if moving else 0
        hip = (0, 160 + b * .4)
        knee = joint(hip, swing, 66)
        foot = joint(knee, swing - bend, 66)
        c.cap(hip, knee, 42, PN)
        c.cap(knee, foot, 36, PN)
        c.oval((foot[0] + 14, foot[1] - 4), 40, 21, WH)
        c.cap((foot[0] + 2, foot[1]), (foot[0] + 30, foot[1]), 5, TE, 0)

    def side_arm(phase):
        swing = -math.sin(ph + phase) * (55 if fast else 28) if moving else 3
        shoulder = (0, 268 + b)
        elbow = joint(shoulder, swing, 62)
        wrist = joint(elbow, swing + (75 if fast else 14), 56)
        c.cap(shoulder, elbow, 36, ARM_COLOR)
        c.cap(elbow, wrist, 32, ARM_COLOR)
        c.cap(shoulder, elbow, 7, PU, 0)
        c.oval(joint(wrist, swing + 14, 20), 21, 23, skin, 4)
        c.cap(joint(elbow, swing + (75 if fast else 14), 44), wrist, 33, PU)

    side_arm(math.pi)
    side_leg(math.pi)
    side_leg(0)
    c.oval((-30, 290 + b), 58, 40, BK)
    c.poly([(-46, 300 + b), (36, 300 + b), (46, 150 + b * .4), (-48, 150 + b * .4)], BK)
    c.cap((-40, 154 + b * .4), (38, 154 + b * .4), 22, PU)
    c.cap((34, 286 + b), (44, 232 + b), 5, TE, 3)
    rot = _head(c, 6, 410 + b, 0)
    eye = 0 if blink else e["eye"]
    if eye < .1:
        c.line([rot(40, -10), rot(56, -5), rot(72, -10)], 7, INK)
    else:
        c.oval(rot(56, -10), 14, 22 * eye, (24, 30, 130), 4)
        c.oval(rot(59, -14), 7, 11 * eye, (40, 110, 240), 0)
    inner, outer = e["brow"]
    c.cap(rot(40, 22 + outer), rot(78, 22 + inner), 11, (20, 18, 80), 0)
    size = VISEMES.get(viseme) if viseme else None
    if size is None and (talk > .5 or e["mouth"] in ("o", "shout", "grin")):
        size = (16, 13)
    if size and size[1] > 2:
        c.oval(rot(62, -52), size[0] * .7, size[1], (86, 34, 96), 4)
    else:
        c.line([rot(48, -55), rot(64, -54), rot(80, -48 if e["mouth"] == "smirk" else -55)], 6, INK)
    side_arm(0)


def _back(c, t, b, R, L, lifts, tilt):
    for side, p in ((-1, R), (1, L)):
        arm(_Scaled(_Offset(c, b)), side, p)
    leg(_Scaled(c, width=THIN), -1, lifts[0])
    leg(_Scaled(c, width=THIN), 1, lifts[1])
    c.poly([(-66, 292 + b), (-42, 306 + b), (42, 306 + b), (66, 292 + b), (60, 148 + b * .4), (-60, 148 + b * .4)], BK)
    c.cap((-54, 152 + b * .4), (54, 152 + b * .4), 22, PU)
    _head(c, tilt * 1.2, 410 + b, tilt)
    c.oval((0, 284 + b), 76, 50, BK)
    c.line([(-48, 290 + b), (0, 254 + b), (48, 290 + b)], 8, PU)


def draw_hero(t=0.0, expression="neutral", motion="idle", view="front",
              viseme=None, prop="book", facing=1, outfit="hero", brows=(0, 0)):
    """صورة RGBA شفافة 2560x1440، رجلين الشخصية على ارتفاع 668*S.

    view: front / side / back. facing=-1 يعكس المنظر الجانبي للشمال.
    """
    if view not in VIEWS:
        raise ValueError("unknown view: " + view)
    _wear(outfit)
    e = EXPRESSIONS[expression]
    R, L, lifts, bob, tilt = _motion(motion, t)
    c = _Body()
    b = math.sin(t * 2.6) * 2.5 + bob
    blink = (t % 2.7) > 2.55
    talk = max(0, math.sin(t * 14)) if motion == "talk" and not viseme else 0
    if view == "side":
        _side(c, t, e, b, motion, blink, talk, viseme)
        return c.im.transpose(Image.FLIP_LEFT_RIGHT) if facing < 0 else c.im
    if view == "back":
        _back(c, t, b, R, L, lifts, tilt)
        return c.im
    drop = 55 if motion == "sit" else 0
    b -= drop
    if motion == "sit":
        _sit_legs(c, drop)
    else:
        leg(_Scaled(c, width=THIN), -1, lifts[0])
        leg(_Scaled(c, width=THIN), 1, lifts[1])
    _body(c, b, t)
    rot = _head(c, tilt * 1.2, 410 + b, tilt)
    _face(c, rot, e, blink, talk, viseme, brows)
    arm(_Scaled(_Offset(c, b)), -1, R)
    if motion == "hold":
        sh, el = L[0], L[1]
        elbow = _rig["pol"]((62, 270 + b), sh, 66, 1)
        wrist = _rig["pol"](elbow, sh + el, 60, 1)
        _prop(c, prop, wrist[0] + 14, wrist[1])
    arm(_Scaled(_Offset(c, b)), 1, L)
    return c.im


class _Offset:
    """يحرك الدراع مع الجسم لفوق وتحت."""
    def __init__(self, c, dy):
        self.c, self.dy = c, dy

    def cap(self, a, b, w, col, o=4):
        self.c.cap((a[0], a[1] + self.dy), (b[0], b[1] + self.dy), w, col, o)

    def oval(self, p, rx, ry, col, o=5):
        self.c.oval((p[0], p[1] + self.dy), rx, ry, col, o)

