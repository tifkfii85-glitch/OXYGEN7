"""تحسين جودة رسم البطل فوق character.py من غير ما نغيّر الأصل.

from hero_style import draw_hero   # نفس معاملات character.draw_hero
"""
import math
from PIL import Image, ImageChops, ImageDraw, ImageFilter
import character as ch

S, INK = ch.S, ch.INK
# هوية العيون والحواجب (OXYGEN Forge). كل عنصر بيتغير لوحده: draw_hero(..., eyes={...})
EYE_DEFAULTS = {
    "eye_color": "#1C0162",
    "outline_color": "#2B0F6B",
    "brow_color": "#1A015F",
    "highlight_color": "#FFFFFF",
    "highlight_size": 6.0,
    "highlight_pos": (-0.36, 0.40),  # نسبة من نص العرض والارتفاع، أعلى الشمال
    "eye_shape": "oval",             # oval, round, soft
    "eye_size": 1.0,
    "brow_shape": "arc",             # arc, straight
    "brow_thickness": 1.0,
}
EYE_SHAPES = {"oval": (17, 23), "round": (20, 20), "soft": (20, 17)}
STYLE = dict(EYE_DEFAULTS)


def _rgb(c):
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) if isinstance(c, str) else tuple(c)


ch.EXPRESSIONS["neutral"]["brow"] = (4, 4)  # وضع عادي أهدى
ch.EXPRESSIONS["neutral"]["mouth"] = "smirk"

_face0, _head0, _body0, _arm0, _hand0 = ch._face, ch._head, ch._body, ch.arm, ch._rig["hand"]


def _brow(c, rot, x0, y0, x1, y1):
    """حاجب بنهايات مدورة."""
    bend = 7 if STYLE["brow_shape"] == "arc" else 0
    pts = [(x0 + (x1 - x0) * i / 12, y0 + (y1 - y0) * i / 12 + bend * math.sin(math.pi * i / 12)) for i in range(13)]
    for a, b in zip(pts, pts[1:]):
        c.cap(rot(*a), rot(*b), 11 * STYLE["brow_thickness"], _rgb(STYLE["brow_color"]), 0)


def _eye(c, rot, x, open_):
    w, h = EYE_SHAPES[STYLE["eye_shape"]]
    w, h = w * STYLE["eye_size"], h * STYLE["eye_size"] * open_
    c.oval(rot(x, -10), w + 3, h + 3, _rgb(STYLE["outline_color"]), 0)
    c.oval(rot(x, -10), w, h, _rgb(STYLE["eye_color"]), 0)
    px, py = STYLE["highlight_pos"]
    r = min(STYLE["highlight_size"], h * .4)
    c.oval(rot(x + px * w, -10 + py * h), r, r, _rgb(STYLE["highlight_color"]), 0)


def _face(c, rot, e, blink, talk, viseme=None, brows=(0, 0)):
    # البق من الرسم الأصلي، والعين والحاجب من هنا
    class MouthOnly:
        def __getattr__(self, name):
            def draw(*a):
                p = a[0][0] if name in ("line", "poly") else a[0]
                if p[1] < rot(0, -30)[1]:
                    getattr(c, name)(*a)
            return draw
    _face0(MouthOnly(), rot, e, blink, talk, viseme)
    for s in (-1, 1):
        x, open_ = s * 39, 0 if blink else e["eye"]
        if open_ < .1:
            lift = 8 if e["mouth"] == "grin" else -5
            c.line([rot(x - 19, -10), rot(x - 9, -10 + lift * .75), rot(x, -10 + lift),
                    rot(x + 9, -10 + lift * .75), rot(x + 19, -10)], 7, _rgb(STYLE["outline_color"]))
        else:
            _eye(c, rot, x, open_)
        inner, outer = e["brow"]
        up = (e.get("raise_one", 0) if s > 0 else 0) + brows[0 if s < 0 else 1] / 1.2
        _brow(c, rot, s * 17, 23 + inner * 1.2 + up * 1.2, s * 63, 21 + outer * 1.2 + up * 1.2)


def _head(c, cx, cy, tilt):
    rot = _head0(c, cx, cy, tilt)
    # ضل ناعم على حرف الراس الأيمن والسفلي
    mask = Image.new("L", c.im.size, 0)
    pts = []
    for i in range(96):
        u = 2 * math.pi * i / 96
        co, si = math.cos(u), math.sin(u)
        pts.append(c.q(rot(89 * math.copysign(abs(co) ** .9, co), 94 * math.copysign(abs(si) ** .9, si))))
    ImageDraw.Draw(mask).polygon(pts, fill=255)
    box = mask.getbbox()
    m = mask.crop(box)
    moved = Image.new("L", m.size, 0)
    moved.paste(m, (-18 * S, -14 * S))
    shade = ImageChops.subtract(m, moved).filter(ImageFilter.GaussianBlur(5 * S))
    shade = ImageChops.multiply(shade, m).point(lambda v: v * 110 // 255)
    layer = Image.new("RGBA", m.size, (38, 80, 176, 0))
    layer.putalpha(shade)
    c.im.alpha_composite(layer, box[:2])
    return rot


def _body(c, b, t):
    _body0(c, b, t)
    # تنيات ولمعة على الهودي
    dark, light = ch._shade(ch.BK, .6), ch._shade(ch.ARM_COLOR, 1.35)
    for s in (-1, 1):
        c.line([(s * 56, 262 + b), (s * 45, 236 + b), (s * 46, 214 + b)], 5, dark)
        c.line([(s * 52, 176 + b), (s * 38, 168 + b)], 4, dark)
    c.line([(-58, 246 + b), (-52, 212 + b), (-52, 186 + b)], 5, light)


def _arm(c, side, p):
    _arm0(c, side, p)
    shoulder = (side * 62, 270)
    elbow = ch._rig["pol"](shoulder, p[0], 66, side)
    mid = ch._rig["mid"]
    a, b = mid(shoulder, elbow, .2), mid(shoulder, elbow, .7)
    c.cap((a[0] + side * 9, a[1]), (b[0] + side * 9, b[1]), 5, ch._shade(ch.ARM_COLOR, 1.9), 0)


class _Bold:
    """خط أوضح حوالين الصوابع."""
    def __init__(self, c):
        self.c = c

    def cap(self, a, b, w, col, o=4):
        self.c.cap(a, b, w, col, o + 1 if o else 0)

    def oval(self, p, rx, ry, col, o=5):
        self.c.oval(p, rx, ry, col, o)


class _Body(ch._Body):
    """ألوان العين والحاجب في المنظر الجانبي."""
    KEYS = {(24, 30, 130): "eye_color", (40, 110, 240): "eye_color", (20, 18, 80): "brow_color"}

    def _col(self, col):
        return _rgb(STYLE[self.KEYS[col]]) if col in self.KEYS else col

    def oval(self, p, rx, ry, col, o=5):
        super().oval(p, rx, ry, self._col(col), o)

    def cap(self, a, b, w, col, o=4):
        super().cap(a, b, w, self._col(col), o)


ch._face, ch._head, ch._body, ch.arm, ch._Body = _face, _head, _body, _arm, _Body
ch._rig["hand"] = lambda c, *a: _hand0(_Bold(c), *a)


def _outline(im, width=3):
    """خط خارجي أتخن حوالين الشخصية كلها."""
    box = im.getbbox()
    pad = width * S + 2
    box = (max(0, box[0] - pad), max(0, box[1] - pad), min(im.width, box[2] + pad), min(im.height, box[3] + pad))
    part = im.crop(box)
    grown = part.getchannel("A").filter(ImageFilter.MaxFilter(2 * width * S + 1)).filter(ImageFilter.GaussianBlur(1))
    back = Image.new("RGBA", part.size, INK + (0,))
    back.putalpha(grown)
    back.alpha_composite(part)
    im.paste(back, box[:2])
    return im


def draw_hero(*args, eyes=None, **kwargs):
    unknown = set(eyes or {}) - set(EYE_DEFAULTS)
    if unknown:
        raise ValueError("unknown eye settings: " + ", ".join(sorted(unknown)))
    STYLE.clear()
    STYLE.update(EYE_DEFAULTS, **(eyes or {}))
    return _outline(ch.draw_hero(*args, **kwargs))
