"""2.5D vector character rig (Skia). Flat drawn art with soft cylinder shading, placed in 3D sets as billboards.
Units: feet at (0,0), y up is negative. Adult height about 600 units."""
import math, zlib
import skia

INK = "#2A1466"; SKIN = "#EAF5F8"; FACE_LINE = "#493080"; EYE = "#260A68"; BROW = "#321078"

def col(h, f=1.0, a=255):
    r, g, b = (int(h[i:i + 2], 16) for i in (1, 3, 5))
    if f > 1:
        r, g, b = (int(v + (255 - v) * (f - 1)) for v in (r, g, b))
    else:
        r, g, b = (int(v * f) for v in (r, g, b))
    return skia.Color(r, g, b, a)

def fill(c, f=1.0, a=255):
    return skia.Paint(AntiAlias=True, Color=col(c, f, a))

def line(c, w, f=1.0):
    return skia.Paint(AntiAlias=True, Color=col(c, f), Style=skia.Paint.kStroke_Style, StrokeWidth=w,
                      StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join)

def shaded(c, x0, x1, hi=1.18, lo=.68):
    """Horizontal light-to-dark gradient: reads as a paper cylinder."""
    return skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear(
        [(x0, 0), (x1, 0)], [col(c, hi), col(c), col(c, lo)], [0, .45, 1]))

def path(pts, close=True):
    p = skia.Path(); p.moveTo(*pts[0])
    for q in pts[1:]:
        p.lineTo(*q)
    if close:
        p.close()
    return p

def smooth(pts, close=True):
    p = skia.Path(); n = len(pts)
    mid = lambda a, b: ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    p.moveTo(*mid(pts[-1], pts[0]))
    for i in range(n):
        m = mid(pts[i], pts[(i + 1) % n]); p.quadTo(*pts[i], *m)
    p.close()
    return p

def tube(cv, pts, w, color, ow=9, edge=None):
    p = path(pts, False)
    cv.drawPath(p, line(edge or INK, w + ow))
    cv.drawPath(p, line(color, w, .82))
    cv.save(); cv.translate(-w * .12, -w * .05)
    cv.drawPath(p, line(color, w * .62))
    cv.restore()
    cv.save(); cv.translate(-w * .24, -w * .08)
    cv.drawPath(p, line(color, w * .16, 1.3))
    cv.restore()

def shape(cv, p, paint, ow=5.5, outline=INK):
    cv.drawPath(p, paint)
    if ow:
        cv.drawPath(p, line(outline, ow))

def oval(cv, x, y, rx, ry, paint, ow=0, outline=INK):
    r = skia.Rect.MakeLTRB(x - rx, y - ry, x + rx, y + ry)
    cv.drawOval(r, paint)
    if ow:
        cv.drawOval(r, line(outline, ow))

def ik(sh, target, l1, l2, bend):
    dx, dy = target[0] - sh[0], target[1] - sh[1]
    d = max(abs(l1 - l2) + 1, min(math.hypot(dx, dy), l1 + l2 - .5))
    base = math.atan2(dy, dx)
    a = math.acos(max(-1, min(1, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d))))
    el = (sh[0] + l1 * math.cos(base + bend * a), sh[1] + l1 * math.sin(base + bend * a))
    return el, (sh[0] + d * math.cos(base), sh[1] + d * math.sin(base))

# finger sets: (base offset along, across), angle offset, length
HANDS = {
    "relaxed": [((24, -14), -4, 22), ((27, 0), 2, 24), ((24, 14), 10, 20), ((20, 24), 20, 15)],
    "open":    [((24, -16), -18, 30), ((28, -3), -3, 33), ((26, 11), 13, 31), ((20, 22), 30, 24)],
    "fist":    [((24, -14), 0, 3), ((26, 0), 0, 3), ((24, 13), 0, 3), ((19, 22), 0, 3)],
    "point":   [((24, -14), -2, 38), ((25, 0), 0, 3), ((23, 13), 0, 3), ((18, 22), 0, 3)],
    "hold":    [((23, -14), 50, 20), ((25, 0), 55, 21), ((23, 13), 60, 19), ((18, 22), 62, 14)],
}
THUMB = {"relaxed": (-48, 20), "open": (-70, 26), "fist": (30, 17), "point": (40, 18), "hold": (0, 24)}

def hand(cv, wrist, ang, shape_="relaxed", flip=1):
    cv.save(); cv.translate(*wrist); cv.rotate(ang); cv.scale(1, flip)
    digits = []
    for (bx, by), da, ln in HANDS[shape_]:
        r = math.radians(da); digits.append([(bx, by), (bx + ln * math.cos(r), by + ln * math.sin(r))])
    ta, tl = THUMB[shape_]; r = math.radians(ta)
    thumb = [(8, -15), (8 + tl * math.cos(r), -15 + tl * math.sin(r))]
    palm = smooth([(-2, -15), (18, -23), (33, -16), (36, 6), (28, 27), (8, 24), (-4, 14)])
    cv.drawPath(palm, line(INK, 10))
    for d in digits:
        cv.drawPath(path(d, False), line(INK, 21))
    for d in digits:
        cv.drawPath(path(d, False), line(SKIN, 13))
    cv.drawPath(palm, fill(SKIN))
    for d in digits:
        cv.drawPath(path([d[0], ((d[0][0] + d[1][0]) / 2, (d[0][1] + d[1][1]) / 2)], False), line(SKIN, 12))
    cv.drawPath(path(thumb, False), line(INK, 22)); cv.drawPath(path(thumb, False), line(SKIN, 14))
    cv.restore()

# expression: brow inner dy, brow outer dy, brow lift, eye openness, lid, mouth
EXPR = {
    "neutral": (0, 0, 0, 1.0, .38, "flat"), "calm": (2, -2, 0, 1.0, .45, "smirk"),
    "smirk": (6, -4, 2, 1.0, .46, "smirk"), "happy": (-3, 1, 8, 1.0, .12, "smile"),
    "joy": (-4, 0, 14, 0.0, 0, "grin"), "sad": (-13, 7, 2, .9, .3, "frown"),
    "angry": (15, -9, -6, .95, .3, "frown"), "shock": (-6, -6, 24, 1.25, 0, "o"),
    "surprised": (-3, -3, 16, 1.15, .05, "small_o"), "fear": (-16, 3, 14, 1.15, .05, "wavy"),
    "doubt": (6, -2, 0, .9, .42, "side"), "pain": (-12, 6, -2, .25, .5, "wavy"),
    "evil": (16, -10, -2, .9, .5, "smirk"), "warm": (-4, 1, 6, 1.0, .2, "smile"),
    "tired": (-6, 6, -2, .9, .55, "flat"), "determined": (11, -7, -3, 1.0, .3, "flat"),
    "cry": (-13, 7, 2, .7, .35, "wavy"),
}
VISEMES = ("rest", "a", "e", "o", "m")

def _eye(cv, x, y, sx, open_, lid, skin, sparkle=False):
    rx, ry = 17 * sx, 23 * open_
    if open_ < .12:
        cv.drawPath(smooth_arc((x - 20 * sx, y + 4), (x, y - 14), (x + 20 * sx, y + 4)), line(EYE, 8))
        return
    oval(cv, x, y, rx + 3.5, ry + 3.5, fill(EYE))
    oval(cv, x - 5 * sx, y - ry * .2 + lid * ry * .5, 6.5 * sx, 6.5 * min(1, open_), fill("#FFFFFF"))
    if sparkle and open_ > .5:                    # second, small highlight as on the reference sheet
        oval(cv, x + 6 * sx, y + ry * .38, 3.2 * sx, 3.2, fill("#FFFFFF"))
    if lid > 0:
        top = y - ry - 8
        cut = top + 8 + 2 * ry * lid * .82
        cv.drawRect(skia.Rect.MakeLTRB(x - rx - 7, top, x + rx + 7, cut), fill(skin))
        cv.drawLine(x - rx - 7, cut, x + rx + 7, cut, line(EYE, 8))

def smooth_arc(a, b, c):
    p = skia.Path(); p.moveTo(*a); p.quadTo(*b, *c)
    return p

def head(cv, cx, cy, ch, expr, viseme, blink, turn, back=False, tilt=0, gaze=0.0):
    R = 112.0
    cv.save(); cv.translate(cx, cy); cv.rotate(tilt)
    hair, hc = ch.get("hair"), ch.get("hair_color", "#6B3A24")
    if hair in ("long", "bob", "bun", "ponytail"):
        if hair == "long":
            shape(cv, smooth([(-124, -40), (-132, 130), (-70, 158), (0, 140), (70, 158), (132, 130), (124, -40), (60, -138), (-60, -138)]), shaded(hc, -130, 130))
        elif hair == "bob":
            shape(cv, smooth([(-126, -40), (-130, 82), (-78, 98), (0, 80), (78, 98), (130, 82), (126, -40), (60, -138), (-60, -138)]), shaded(hc, -130, 130))
        elif hair == "bun":
            oval(cv, -turn * 40, -130, 48, 44, shaded(hc, -48, 48), 5.5)
        else:
            shape(cv, smooth([(60 - turn * 40, -100), (165 - turn * 90, -70), (150 - turn * 90, 90), (100 - turn * 60, 40)]), shaded(hc, 40, 170))
    oval(cv, 0, 0, R + 5, R + 2, fill(FACE_LINE))
    oval(cv, 0, 0, R, R - 3, fill("#C9DCE9"))
    cv.save()
    cv.clipPath(skia.Path().addOval(skia.Rect.MakeLTRB(-R, -R + 3, R, R - 3)), True)
    cv.drawCircle(-20, -22, R * 1.02, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeRadial(
        (-30, -35), R * 1.45, [col("#FFFFFF"), col(SKIN), col("#CBDDEA")], [0, .55, 1])))
    cv.restore()
    if not back:
        bi, bo, lift, open_, lid, mouth = EXPR[expr]
        fx = turn * 50
        eyecol = "#E6F1F7"
        if blink:
            open_ = 0
        for s in (-1, 1):
            sx = 1 - max(0, s * turn) * .38
            ex, ey = fx + s * 42 * (1 - abs(turn) * .22) + gaze * 7, 6
            _eye(cv, ex, ey, sx, open_, lid, eyecol, ch.get("sparkle", False))
            top = ey - 23 * max(open_, .7) * (1 - lid) - 17 - lift * .9 - (12 if expr == "doubt" and s > 0 else 0)
            cv.drawPath(smooth_arc((ex - s * 23 * sx, top + bi), (ex, top + (bi + bo) / 2 - 7), (ex + s * 25 * sx, top + bo)), line(BROW, 13))
        my, mx = 62, fx * 1.05
        dark = fill(EYE)
        if viseme == "rest":
            if mouth == "o":
                oval(cv, mx, my + 8, 15, 20, dark)
            elif mouth == "small_o":
                oval(cv, mx, my + 4, 9, 12, dark)
            elif mouth == "grin":
                shape(cv, smooth([(mx - 34, my - 8), (mx + 34, my - 8), (mx + 22, my + 22), (mx - 22, my + 22)]), dark, 4)
            else:
                pts = {"flat": [(-15, 2), (0, 3), (15, 1)], "smirk": [(-16, 4), (5, 8), (22, -4)],
                       "smile": [(-25, -4), (0, 20), (25, -4)], "frown": [(-19, 10), (0, -6), (19, 10)],
                       "wavy": [(-22, 6), (-6, -3), (20, 6)], "side": [(-6, 6), (8, 4), (22, -3)]}[mouth]
                cv.drawPath(smooth_arc(*[(mx + x, my + y) for x, y in pts]), line(EYE, 7))
        else:
            rx, ry = {"a": (17, 19), "e": (22, 9), "o": (11, 14), "m": (15, 3.5)}[viseme]
            if mouth in ("smile", "grin"):
                rx += 4
            oval(cv, mx, my + 5, rx, ry, dark)
            if ry > 12:
                oval(cv, mx, my + 5 + ry * .55, rx * .6, ry * .32, fill("#E2607F"))
        if ch.get("glasses"):
            for s in (-1, 1):
                sx = 1 - max(0, s * turn) * .38
                oval(cv, fx + s * 43, 6, 34 * sx, 32, fill("#BFE3FF", 1, 45), 7, ch["glasses"])
            cv.drawLine(fx - 10, 0, fx + 10, 0, line(ch["glasses"], 7))
        if ch.get("mustache"):
            shape(cv, smooth([(mx - 36, my - 4), (mx, my - 18), (mx + 36, my - 4), (mx + 18, my + 2), (mx, my - 6), (mx - 18, my + 2)]), fill(ch["mustache"]), 3)
        if ch.get("beard"):
            shape(cv, smooth([(-R + 8 + turn * 20, 36), (mx - 34, my + 20), (mx, my + 24), (mx + 34, my + 20), (R - 8 + turn * 20, 36), (62, 104), (0, 120), (-62, 104)]), shaded(ch["beard"], -90, 90), 4)
        if expr == "cry":
            for s in (-1, 1):
                k = (s * .5 + .5 + gaze * 0 + tilt * 0) * 0
                oval(cv, fx + s * 52, 44 + k, 7, 13, fill("#69D3FF"), 3)
        cv.drawPath(smooth_arc((R * .62, R * .66), (R * .86, R * .42), (R * .9, R * .08)), line("#FFFFFF", 6))
    # hair over the head
    if hair:
        if back:
            drop = {"long": 120, "bob": 72, "bun": 36, "ponytail": 40, "short": 30, "flat": 24, "curly": 60, "slick": 26, "grey": 20}[hair]
            shape(cv, smooth([(-118, -30), (-112, drop), (0, drop + 26), (112, drop), (118, -30), (66, -126), (-66, -126)]), shaded(hc, -118, 118))
        elif hair in ("long", "bob", "bun", "ponytail"):
            x = turn * 30
            shape(cv, smooth([(-117, 22), (-120, -62), (-70, -122), (0, -132), (70, -122), (120, -62), (117, 22), (96, -44), (48 + x, -62), (x + 8, -92), (-38 + x, -58), (-98, -34)]), shaded(hc, -118, 118))
        elif hair == "curly":
            for i in range(19):
                a = math.pi * (1.0 + i / 18 * 1.0)
                for rr, sz in ((100, 25), (80, 30)):
                    oval(cv, math.cos(a) * rr, math.sin(a) * rr - 6, sz, sz, shaded(hc, math.cos(a) * rr - sz, math.cos(a) * rr + sz), 4)
        elif hair == "flat":
            shape(cv, smooth([(-112, -34), (-100, -150), (-88, -166), (88, -166), (102, -150), (112, -34), (84, -78), (0, -84), (-84, -78)]), shaded(hc, -110, 110))
            for x in range(-78, 90, 26):
                cv.drawLine(x, -160, x + 4, -100, line(hc, 5, 1.3))
        elif hair == "slick":
            shape(cv, smooth([(-116, -8), (-108, -96), (-40, -136), (60, -132), (116, -80), (118, -8), (98, -58), (30, -82), (-60, -86), (-96, -56)]), shaded(hc, -115, 115))
        elif hair == "grey":
            for s in (-1, 1):
                shape(cv, smooth([(s * 112, -10), (s * 146, -46), (s * 120, -58), (s * 136, -90), (s * 82, -92), (s * 84, -60), (s * 100, -30)]), fill(hc), 5)
        else:  # short
            shape(cv, smooth([(-116, -6), (-112, -92), (-52, -134), (44, -136), (112, -94), (116, -6), (94, -54), (44, -74), (-4, -62), (-52, -76), (-96, -48)]), shaded(hc, -115, 115))
    if ch.get("helmet"):
        hcol = ch["helmet"]
        shape(cv, smooth([(-122, -28), (-112, -100), (-40, -142), (40, -142), (112, -100), (122, -28), (0, -56)]), shaded(hcol, -120, 120))
        for x in (-50, 0, 50):
            cv.drawLine(x, -126, x * 1.1, -76, line(INK, 8))
    if ch.get("cap"):
        shape(cv, smooth([(-110, -58), (-90, -122), (0, -142), (90, -122), (110, -58), (0, -80)]), shaded(ch["cap"], -110, 110))
        if not back:
            shape(cv, smooth([(-84 + turn * 40, -76), (turn * 70, -88), (84 + turn * 40, -76), (turn * 70, -52)]), fill(ch["cap"], .8))
    cv.restore()

def targets(action, t, side, phase):
    """Hand target relative to the shoulder (x outward, y down), hand angle (0 = outward), hand shape."""
    s = math.sin
    sway = s(t * 1.7 + phase + side) * 4
    rest = ((26 + sway, 168 + s(t * 2.1 + phase) * 3), 82, "relaxed")
    r = side > 0  # right-hand (screen right) gestures
    if action == "stand":
        return rest
    if action == "talk":
        k = s(t * 3.1 + phase + side * 1.9)
        return ((52 + 18 * k, 84 + 30 * s(t * 2.2 + side + phase)), 6 + 22 * k, "open") if r or s(t * .9 + phase) > 0 else rest
    if action == "point":
        return ((172, 4 + s(t * 5) * 4), -4, "point") if r else rest
    if action == "raise":
        return ((62, -120 + s(t * 4) * 5), -86, "open") if r else rest
    if action == "shrug":
        return ((96, 54 + s(t * 3) * 6), -30, "open")
    if action == "phone":
        return ((-34, 54 + s(t * 2) * 3), -120, "hold") if r else rest
    if action == "hold":
        return ((-22 + s(t * 1.6) * 4, 82 + s(t * 2.3) * 3), -160 if not r else -150, "hold")
    if action == "offer":
        return ((86 + s(t * 2) * 8, 76), 4, "hold") if r else rest
    if action == "slap":
        k = max(0, s(t * 7)); return ((88, 40 + 70 * k), 30, "open") if r else rest
    if action == "cover":
        return ((-58, -46 + s(t * 6) * 2), -140, "open") if r else rest
    if action == "shock":
        return ((66 + s(t * 19) * 3, 18), -70, "open")
    if action == "chin":
        return ((-50, -8 + s(t * 2) * 2), -110, "fist") if r else ((-44, 92), 170, "relaxed")
    if action == "wipe":
        return ((-62 + s(t * 8) * 10, -38), -150, "relaxed") if r else rest
    if action == "cheer":
        return ((74, -118 + s(t * 10 + side) * 18), -80, "fist")
    if action == "knit":
        return ((-36 + s(t * 9 + side) * 9, 98 + s(t * 9 + side * 2) * 7), -170, "fist")
    if action == "slam":
        k = max(0, s(t * 5.5)); return ((70, 40 + 90 * k), 40, "fist")
    if action == "cross":
        return ((-74, 72 + (10 if r else 26) + s(t * 1.8) * 3), 170, "fist")
    if action == "clap":
        return ((-52 + 20 * abs(s(t * 11)), 62), -150, "open")
    if action == "brief":
        return ((24, 170), 88, "fist")
    if action == "punch":
        k = max(0, s(t * 7.5)) ** .6
        return ((40 + 138 * k, 30 - 24 * k), -6, "fist") if r else ((-20, 34), -110, "fist")
    if action == "guard":
        return ((-30 + s(t * 6 + side) * 6, 18 + s(t * 7 + side) * 7), -105, "fist")
    if action == "catch":
        return ((104 + s(t * 2) * 3, -8), -42, "hold") if r else rest
    if action == "throw":
        k = s(t * 5.5); return ((78 + 52 * k, -60 + 70 * k), -50 + 60 * k, "open") if r else rest
    if action == "behind":
        return ((-52, 132 + s(t * 2 + side)), 150, "relaxed")
    if action == "hips":
        return ((6, 118 + s(t * 2) * 3), 150, "fist")
    return rest

def held(cv, item, wrist, ang):
    """Prop attached to a hand: positioned from the wrist, so it follows every pose."""
    x, y = wrist[0] + math.cos(math.radians(ang)) * 30, wrist[1] + math.sin(math.radians(ang)) * 30
    box = lambda w, h, dy, c: shape(cv, path([(x - w, y + dy - h), (x + w, y + dy - h), (x + w, y + dy + h), (x - w, y + dy + h)]), fill(c), 5)
    if item == "phone":
        box(21, 36, -24, "#262B3A"); box(14, 27, -24, "#7FC8F8")
    elif item == "cup":
        shape(cv, path([(x - 27, y - 62), (x + 27, y - 62), (x + 19, y + 2), (x - 19, y + 2)]), fill("#FFFFFF"), 5)
        box(23, 11, -28, "#B5763E"); box(30, 5, -66, "#F4E2C0")
    elif item == "bowl":
        shape(cv, smooth([(x - 52, y - 34), (x + 52, y - 34), (x + 34, y + 6), (x - 34, y + 6)]), fill("#FFFFFF"), 5)
        oval(cv, x, y - 33, 50, 13, fill("#F2913D"), 4)
        for k in (-18, 14):
            cv.drawPath(smooth_arc((x + k, y - 52), (x + k + 14, y - 72), (x + k, y - 92)), line("#FFFFFF", 7))
    elif item in ("egg", "apple", "ball"):
        oval(cv, x, y - 14, 19, 24 if item == "egg" else 21, fill({"egg": "#FFF3DC", "apple": "#E5383B", "ball": "#F2B632"}[item]), 5)
    elif item in ("mug", "mug_glued"):
        box(25, 29, -28, "#3FC1C9"); oval(cv, x + 34, y - 30, 12, 15, fill("#3FC1C9", 1, 0), 8)
        if item == "mug_glued":
            cv.drawPath(path([(x - 22, y - 50), (x - 2, y - 30), (x - 14, y - 16), (x + 6, y - 2)], False), line("#FFE08A", 6))
    elif item == "bottle":
        box(15, 38, -34, "#2FBF71"); box(7, 12, -82, "#2FBF71")
    elif item == "broom":
        cv.drawLine(x, y - 190, x, y + 90, line("#B5763E", 14))
        shape(cv, path([(x - 20, y + 78), (x + 20, y + 78), (x + 44, y + 140), (x - 44, y + 140)]), fill("#E9B44C"), 5)
    elif item == "sheet":
        shape(cv, smooth([(x - 96, y - 34), (x, y - 48), (x + 74, y - 30), (x + 60, y + 96), (x - 4, y + 78), (x - 86, y + 100)]), fill("#BFE3FF"), 5)
    elif item == "camera":
        box(40, 28, -26, "#22222E"); oval(cv, x + 8, y - 26, 17, 17, fill("#7FC8F8"), 6); oval(cv, x - 24, y - 46, 6, 6, fill("#FF3B4E"))
    elif item == "paper":
        box(30, 40, -28, "#FFFFFF")
    elif item == "money":
        box(36, 19, -16, "#6FBF73"); oval(cv, x, y - 16, 10, 10, fill("#E4F5E0"), 3)

def draw(cv, ch, st):
    """Draw character `ch` (design) in state `st` (action, expr, viseme, blink, turn, t)."""
    t, action, turn = st["t"], st.get("action", "stand"), st.get("turn", 0.0)
    back = st.get("back", False)
    phase = zlib.crc32(ch["id"].encode()) % 628 / 100
    top, pants, shoe = ch["top"], ch.get("pants", "#25204A"), ch.get("shoe", "#F4F3FF")
    trim = ch.get("trim")               # coloured garment edges (keeps dark clothing readable)
    kind = ch.get("kind", "hoodie")
    build, legk = ch.get("build", 1.0), ch.get("legs", 1.0)
    walking, running, sitting = action in ("walk", "run"), action == "run", action.startswith("sit")
    arm_action = action[4:] if action.startswith("sit_") else ("stand" if action == "sit" else action)
    freq = 16 if running else 9
    cyc = t * freq + phase
    bob = (abs(math.sin(cyc)) * (-22 if running else -10)) if walking else math.sin(t * 2.3 + phase) * 3.5
    hip_y = -215 * legk if not sitting else -(st.get("hip") or 130 * legk)
    kneeling = action.startswith("kneel")
    if kneeling:
        hip_y = -118 * legk
        arm_action = action[6:] if "_" in action else "hold"
    act, since = st.get("acting", 0), st.get("since", 9)
    hip_y += bob * (1 if walking else 0)
    lean = (16 if running else 5) * (1 if turn >= 0 else -1) * min(1, abs(turn) * 1.5) if walking else math.sin(t * 1.1 + phase) * 1.3
    sh_y = hip_y - 165 + (0 if walking else bob)
    if act and not walking:            # breathing and a slow weight shift; feet stay planted
        lean += math.sin(t * .7 + phase) * 1.6 * act
        sh_y += math.sin(t * 2.0 + phase) * 3 * act
    side_view = min(1.0, abs(turn))
    lean += st.get("mlean", 0.0)
    nod = 0.0
    if act:                             # emotional reaction at the start of the shot, then settle
        hit = math.sin(min(1.0, since / .5) * math.pi) * act
        expr = st.get("expr", "neutral")
        if expr in ("surprised", "shocked", "shock"):
            sh_y -= 12 * hit; lean -= 3 * hit
        elif expr == "angry":
            nod = 7 * hit; sh_y += 4 * act
        elif expr == "sad":
            nod = 4 * act; sh_y += 8 * act
    wsh = (80 - 22 * side_view) * build
    whip = (60 - 16 * side_view) * build
    sx0 = math.sin(math.radians(lean)) * 165
    head_c = (sx0 * 1.15 + turn * 8, sh_y - 108 + nod + (0 if walking else math.sin(t * 2.3 + phase - .6) * 1.5))

    def leg(s):
        hx = s * (30 - 14 * side_view) * build
        hip = (hx, hip_y)
        if sitting:
            # front view of a seated leg: the thigh comes toward the camera (a short, wide lap),
            # then the shin drops to the floor, or dangles from a high seat
            knee = (hx + s * 44 + turn * 70, hip_y + 46)
            ankle = (knee[0] + s * 2, min(-16, knee[1] + 118))
            tube(cv, [knee, ankle], 36 * build, pants)
            thigh = [(hx - s * 6, hip_y - 4), knee]
        elif kneeling:
            knee = (hx + s * 26 + turn * 40, -26)
            ankle = (hx + s * 2 - turn * 40, -16)
        elif walking:
            ph = cyc + (0 if s < 0 else math.pi)
            swing = math.sin(ph) * (105 if running else 66) * turn
            lift = max(0, math.cos(ph)) * (78 if running else 36)
            knee = (hx + swing * .55 + turn * 14, hip_y + 104 * legk - lift * .55)
            ankle = (hx + swing - turn * lift * .5, -16 - lift)
        else:
            knee = (hx + s * 4, hip_y + 104 * legk)
            ankle = (hx + s * 8, -16)
        if sitting:
            lap.append(thigh)
        else:
            tube(cv, [hip, knee, ankle], 40 * build, pants)
        fx = ankle[0] + turn * 18 + (0 if side_view > .4 else s * 6)
        shape(cv, smooth([(fx - 30, ankle[1] - 4), (fx + 22 + 14 * turn, ankle[1] - 6), (fx + 42 + 12 * turn, ankle[1] + 17), (fx - 38 + 12 * turn, ankle[1] + 18)]), shaded(shoe, fx - 40, fx + 42))
        if ch.get("sneaker"):                       # white sole and toe cap, two cyan laces
            tz = 12 * turn
            shape(cv, smooth([(fx + 14 + tz, ankle[1] + 2), (fx + 36 + tz, ankle[1] + 6), (fx + 42 + tz, ankle[1] + 16), (fx + 14 + tz, ankle[1] + 16)]), fill("#FFFFFF"), 3)
            shape(cv, path([(fx - 38 + tz, ankle[1] + 12), (fx + 42 + tz, ankle[1] + 12), (fx + 40 + tz, ankle[1] + 21), (fx - 36 + tz, ankle[1] + 21)]), fill("#FFFFFF"), 4)
            for k in (0, 9):
                cv.drawLine(fx - 10 + k + tz * .5, ankle[1] - 3 + k * .4, fx + 8 + k + tz * .5, ankle[1] - 1 + k * .4, line(ch["sneaker"], 5))

    def arm(s):
        sh = (sx0 + s * (wsh - 8), sh_y + 24)
        if walking:
            ph = cyc + (math.pi if s < 0 else 0)
            tgt = (30 + math.sin(ph) * 60 * s * (turn if side_view > .3 else .2), 150 - (60 if running else 0) - abs(math.cos(ph)) * 16)
            ang, hs = (40 if running else 80), ("fist" if running else "relaxed")
        else:
            tgt, ang, hs = targets(arm_action, t, s, phase)
            if sitting and arm_action == "stand":
                tgt, ang = (8, 146), 100          # hands rest on the thighs
            if act and since < .5 and arm_action != "stand":   # ease into the gesture
                k = since / .5 - 1; k = 1 + 2.4 * k ** 3 + 1.4 * k ** 2      # ease out with a small overshoot, then settle
                rt = targets("stand", t, s, phase)[0]
                tgt = (rt[0] + (tgt[0] - rt[0]) * k, rt[1] + (tgt[1] - rt[1]) * k)
        micro = st.get("micro")
        if micro and s > 0 and not walking:               # background activity blends over the pose
            mt, ma, mh, k = micro
            tgt = (tgt[0] + (mt[0] - tgt[0]) * k, tgt[1] + (mt[1] - tgt[1]) * k)
            ang += (ma - ang) * k
            hs = mh if k > .5 else hs
        wr = (sh[0] + s * tgt[0] * (1 - .2 * side_view), sh[1] + tgt[1])
        bend = -s if tgt[1] > -40 else s
        el, wr = ik(sh, wr, 98, 92, bend)
        tube(cv, [sh, el, wr], 44 * build, ch.get("sleeve", top), edge="#3A2C86" if trim else None)
        cuff = (wr[0] + (el[0] - wr[0]) * .16, wr[1] + (el[1] - wr[1]) * .16)
        cv.drawLine(*cuff, *wr, line(trim or ch.get("sleeve", top), 50 * build, 1.0 if trim else .72))
        a = ang if s > 0 else 180 - ang
        item = st.get("prop") or st.get("held") or ("phone" if arm_action == "phone" else None)
        if item and s > 0:
            held(cv, item, wr, a)          # drawn under the hand, so the fingers close on it
        hand(cv, wr, a, hs, 1 if s > 0 else -1)
        if ch["id"] == "dalton" and s < 0:
            oval(cv, wr[0], wr[1] + 34, 13, 13, fill("#F6C445"), 4)
        return wr

    # order: far limbs behind the body when turned
    far = -1 if turn >= 0 else 1
    lap = []
    leg(far); leg(-far)
    if side_view > .45:
        arm(far)
    if kind == "hoodie" and not back:
        oval(cv, sx0 - turn * 34, sh_y + 4, 86 * build, 42, fill(top, .62), 5.5, trim or INK)
    cx = sx0
    hem = hip_y + 12 + (64 if kind in ("coat", "torn", "dress") else 0)
    hw = whip * (1.4 if kind == "dress" else 1.12 if kind in ("coat", "torn") else 1)
    torso = [(cx - 40, sh_y - 8), (cx - wsh, sh_y + 14), (-hw - 4, hem - 14), (-hw + 8, hem), (hw - 8, hem), (hw + 4, hem - 14), (cx + wsh, sh_y + 14), (cx + 40, sh_y - 8)]
    cv.drawLine(sx0, sh_y - 14, head_c[0], head_c[1] + 90, line(INK, 46)); cv.drawLine(sx0, sh_y - 14, head_c[0], head_c[1] + 90, line("#C9DCE9", 36))
    body = path(torso)
    shape(cv, body, shaded(top, cx - wsh, cx + wsh), 7, "#3A2C86" if trim else INK)
    cv.save(); cv.clipPath(body, True)
    cx += turn * 30
    if not back:
        if kind == "hoodie":
            shape(cv, path([(cx - 40, hem - 92), (cx + 40, hem - 92), (cx + 56, hem - 40), (cx - 56, hem - 40)]), fill(top, .84), 4, trim or INK)
            cv.drawLine(-hw - 10, hem - 16, hw + 10, hem - 16, line(trim or top, 20 if not trim else 12, 1.0 if trim else .72))
            for s in (-1, 1):
                sw = math.sin(t * 3 + phase + s) * 4
                p = [(cx + s * 17, sh_y + 14), (cx + s * 24 + sw, sh_y + 48), (cx + s * 22 + sw, sh_y + 74)]
                cv.drawPath(path(p, False), line(INK, 13)); cv.drawPath(path(p, False), line(ch.get("string", "#4FE3F5"), 8))
        elif kind == "suit":
            shape(cv, path([(cx - 28, sh_y - 14), (cx + 28, sh_y - 14), (cx, sh_y + 92)]), fill(ch.get("shirt", "#FFFFFF")), 4)
            shape(cv, path([(cx - 9, sh_y + 2), (cx + 9, sh_y + 2), (cx + 13, sh_y + 68), (cx, sh_y + 84), (cx - 13, sh_y + 68)]), fill(ch.get("tie", "#C0283C")), 3)
            for s in (-1, 1):
                cv.drawPath(path([(cx + s * 30, sh_y - 14), (cx + s * 44, sh_y + 42), (cx + s * 4, sh_y + 98)], False), line(INK, 5))
            cv.drawLine(cx, sh_y + 98, cx, hem, line(INK, 4))
        elif kind == "apron":
            shape(cv, path([(cx - 36, sh_y + 46), (cx + 36, sh_y + 46), (cx + 52, hem + 20), (cx - 52, hem + 20)]), shaded(ch["apron"], cx - 52, cx + 52), 4)
            for s in (-1, 1):
                cv.drawLine(cx + s * 34, sh_y + 48, cx + s * 30, sh_y - 14, line(ch["apron"], 11))
            oval(cv, cx + 16, sh_y + 68, 22, 10, fill("#FFFFFF"), 3)
        elif kind in ("coat", "torn"):
            cv.drawLine(cx, sh_y + 26, cx, hem, line(INK, 5))
            for s in (-1, 1):
                shape(cv, path([(cx + s * 8, sh_y + 30), (cx + s * 46, sh_y - 16), (cx + s * 16, sh_y - 12)]), fill(top, .75), 4)
            for k in range(3):
                oval(cv, cx + 16, sh_y + 60 + k * 46, 7, 7, fill(INK))
            if kind == "torn":
                for px, py, c_ in ((-40, 50, "#8A7358"), (28, 130, "#6E6A50")):
                    shape(cv, path([(cx + px, sh_y + py), (cx + px + 34, sh_y + py + 6), (cx + px + 26, sh_y + py + 38), (cx + px - 4, sh_y + py + 30)]), fill(c_), 4)
                cv.drawPath(path([(-hw, hem - 6), (-hw * .6, hem - 30), (-hw * .3, hem - 4), (0, hem - 26), (hw * .4, hem - 4), (hw * .7, hem - 28), (hw, hem - 6)], False), line(INK, 6))
        elif kind == "dress":
            cv.drawLine(-hw, sh_y + 100, hw, sh_y + 100, line(top, 16, .7))
            cv.drawPath(smooth_arc((cx - 30, sh_y - 8), (cx, sh_y + 30), (cx + 30, sh_y - 8)), line(INK, 5))
        else:  # sweater / tee
            cv.drawPath(smooth_arc((cx - 34, sh_y - 10), (cx, sh_y + 24), (cx + 34, sh_y - 10)), line(top, 16, .7))
            cv.drawLine(-hw - 6, hem - 12, hw + 6, hem - 12, line(top, 14, .75))
    cv.restore()
    for thigh in lap:                      # thighs sit in front of the torso: this is what reads as "seated"
        cloth = top if kind == "dress" else pants          # a skirt covers the lap
        tube(cv, thigh, 50 * build, cloth)
        oval(cv, thigh[1][0], thigh[1][1], 25 * build, 24 * build, shaded(cloth, thigh[1][0] - 25, thigh[1][0] + 25))
    if side_view <= .45:
        arm(-1); arm(1)
    head(cv, head_c[0], head_c[1], ch, st.get("expr", "neutral"), st.get("viseme", "rest"), st.get("blink", False),
         turn, back, st.get("tilt", 0) + math.sin(t * 1.9 + phase) * 1.4 + act * 2.2 * math.sin(t * .8 + phase * 2), st.get("gaze", 0.0))
    if kind == "hoodie" and back:
        shape(cv, smooth([(sx0 - 70, sh_y - 16), (sx0 + 70, sh_y - 16), (sx0 + 52, sh_y + 62), (sx0, sh_y + 82), (sx0 - 52, sh_y + 62)]), shaded(top, sx0 - 70, sx0 + 70), 5.5, "#3A2C86" if trim else INK)
        if trim:
            cv.drawLine(cx - wsh * .82, hip_y - 4, cx + wsh * .82, hip_y - 4, line(trim, 11))
    if side_view > .45:
        arm(-far)

# sprite canvas in units
BOX = (-300, -780, 300, 40)  # left, top, right, bottom

def height_units(ch, sitting=False):
    return (130 if sitting else 215) * ch.get("legs", 1.0) + 165 + 108 + 115

def sprite(ch, st, px_per_unit, buf=None):
    """Rasterize to premultiplied RGBA array."""
    w, h = int((BOX[2] - BOX[0]) * px_per_unit), int((BOX[3] - BOX[1]) * px_per_unit)
    surf = skia.Surface.MakeRasterN32Premul(w, h)
    cv = surf.getCanvas(); cv.clear(0)
    cv.scale(px_per_unit, px_per_unit); cv.translate(-BOX[0], -BOX[1])
    draw(cv, ch, st)
    return surf.toarray(colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kPremul_AlphaType)
