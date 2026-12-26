"""تحسين جودة رسم البطل فوق character.py من غير ما نغيّر الأصل.

from hero_style import draw_hero   # نفس معاملات character.draw_hero
"""
import math
from PIL import Image, ImageChops, ImageDraw, ImageFilter
import character as ch

S, INK = ch.S, ch.INK
EYE, BROW = (38, 20, 74), (30, 16, 70)
IRIS_TOP, IRIS_LOW = (116, 58, 190), (72, 226, 214)  # بنفسجي لتركواز
ch.EXPRESSIONS["neutral"]["brow"] = (4, 4)  # وضع عادي أهدى
ch.EXPRESSIONS["neutral"]["mouth"] = "smirk"

_face0, _head0, _body0, _arm0, _hand0 = ch._face, ch._head, ch._body, ch.arm, ch._rig["hand"]


def _brow(c, rot, x0, y0, x1, y1):
    """حاجب منحني، تخين من جوه ورفيع عند الطرف."""
    pts = []
    for i in range(13):
        u = i / 12
        pts.append((x0 + (x1 - x0) * u, y0 + (y1 - y0) * u + 7 * math.sin(math.pi * u)))
    for (a, b), k in zip(zip(pts, pts[1:]), range(12)):
        c.cap(rot(*a), rot(*b), 12 - 7 * k / 11, BROW, 0)


def _eye(c, rot, x, open_):
    h = 23 * open_
    c.oval(rot(x, -10), 19, h, EYE, 4)
    for i in range(7):  # تدرج جوه العين: غامق فوق وفاتح تحت
        u = i / 6
        col = tuple(int(a + (b - a) * u) for a, b in zip(IRIS_TOP, IRIS_LOW))
        c.oval(rot(x, -10 - h * (.08 + .5 * u)), 13 - 7 * u, h * (.6 - .44 * u), col, 0)
    c.oval(rot(x, -10 - h * .08), 6, h * .34, EYE, 0)
    c.oval(rot(x - 7, -10 + h * .42), 6, min(7, h * .32), (255, 255, 255), 0)
    c.oval(rot(x + 7, -10 - h * .38), 3, min(3, h * .15), (255, 255, 255), 0)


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
                    rot(x + 9, -10 + lift * .75), rot(x + 19, -10)], 7, INK)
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
    SWAP = {(24, 30, 130): EYE, (40, 110, 240): (92, 150, 204), (20, 18, 80): BROW}

    def oval(self, p, rx, ry, col, o=5):
        super().oval(p, rx, ry, self.SWAP.get(col, col), o)

    def cap(self, a, b, w, col, o=4):
        super().cap(a, b, w, self.SWAP.get(col, col), o)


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


def draw_hero(*args, **kwargs):
    return _outline(ch.draw_hero(*args, **kwargs))
