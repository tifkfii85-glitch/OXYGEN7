"""Forge 2 character rig, written from scratch. Units are metres, origin between the feet, y up (drawn negated)."""
import math, zlib
import skia

INK = "#241A5E"; SKIN = "#F1F3FD"; SHADE = "#C9C6EC"; EYE = "#140A66"

def col(h, f=1.0, a=255):
    r, g, b = (int(h[i:i + 2], 16) for i in (1, 3, 5))
    return skia.ColorSetARGB(a, *(min(255, int(v * f)) for v in (r, g, b)))
def fill(h, f=1.0, a=255): return skia.Paint(AntiAlias=True, Color=col(h, f, a))
def stroke(h, w, f=1.0): return skia.Paint(AntiAlias=True, Color=col(h, f), Style=skia.Paint.kStroke_Style, StrokeWidth=w, StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join)

def poly(pts, close=True):
    p = skia.Path(); p.moveTo(*pts[0])
    for q in pts[1:]: p.lineTo(*q)
    if close: p.close()
    return p
def blob(pts):
    """Closed smooth curve through the midpoints of pts."""
    p = skia.Path(); n = len(pts)
    mid = lambda i: ((pts[i][0] + pts[(i + 1) % n][0]) / 2, (pts[i][1] + pts[(i + 1) % n][1]) / 2)
    p.moveTo(*mid(n - 1))
    for i in range(n): p.quadTo(*pts[i], *mid(i))
    p.close(); return p
def ink(cv, path, color, ow=.014, outline=INK, shade=True):
    cv.drawPath(path, fill(color))
    if shade:                      # the light comes from the upper left, as in the 3D sets
        cv.save(); cv.clipPath(path, True)
        r = path.getBounds()
        cv.drawRect(skia.Rect.MakeLTRB(r.centerX() + r.width() * .22, r.top(), r.right() + 1, r.bottom() + 1), fill("#1A0F4A", a=48))
        cv.restore()
    cv.drawPath(path, stroke(outline, ow))

# ---------------------------------------------------------------- designs (age changes proportions, not only scale)
def C(h, head, leg, sh, hip, **kw):
    """h total height, head radius, leg length, shoulder and hip half widths (metres)."""
    return dict(h=h, head=head, leg=leg, sh=sh, hip=hip, **kw)
CAST = {
    "mc": C(1.52, .29, .50, .17, .12, top="#1C1450", sleeve="#2A1F6E", trim="#6A1EF0", string="#00BDF5", pants="#140D38", shoe="#1D58D8"),
    "gary": C(1.76, .29, .66, .21, .14, top="#5F9CC0", pants="#465684", shoe="#6B4030", hair="short", hc="#7A4526", glasses=True, stache="#7A4526", apron="#FF6FAE"),
    "victor": C(1.88, .28, .74, .26, .16, top="#241C2E", pants="#1C1726", shoe="#0F0D14", hair="slick", hc="#BFC3D4", beard="#8D8A99", coat=True),
    "mom": C(1.66, .28, .62, .17, .15, top="#8C4BB5", pants="#37335C", shoe="#5A2A40", hair="long", hc="#5A2A1E", lashes=True),
}
for i, (h, top, hair, hc) in enumerate([(1.55, "#C2543D", "bun", "#2A1E18"), (1.62, "#2E8B77", "short", "#6B3A24"), (1.5, "#C99A2E", "long", "#B5762E"),
                                       (1.68, "#3A68B8", "curly", "#1C1A2A"), (1.45, "#A23E62", "short", "#8C3B22"), (1.6, "#5C7A3A", "bun", "#C9A45C")]):
    CAST[f"x{i}"] = C(h, .28, h * .34, .17, .12, top=top, pants="#2E3252", shoe="#E9E7F7", hair=hair, hc=hc)

# hand poses: offset from shoulder as a fraction of arm length (outward, down), hand angle deg, shape
ARM = {
    "rest": (.20, .97, 84, "open"), "hold": (-.38, .62, -168, "cup"), "bowl_low": (-.36, .72, -168, "cup"),
    "point": (1.0, .02, -4, "point"), "raise": (.34, -.72, -86, "open"), "shrug": (.62, .34, -30, "open"),
    "hips": (.18, .66, 140, "fist"), "behind": (-.20, .80, 150, "open"), "offer": (.62, .50, 0, "cup"),
    "cheer": (.45, -.82, -80, "fist"), "punch": (1.02, .08, -5, "fist"), "guard": (-.12, .12, -100, "fist"),
    "chin": (-.34, .02, -112, "fist"), "face": (-.40, -.28, -130, "open"), "chest": (-.45, .34, 175, "open"),
    "talk1": (.34, .50, -12, "open"), "talk2": (.55, .32, -38, "open"), "talk3": (.18, .42, -76, "point"), "phone": (-.20, .30, -120, "cup"),
}
EXPR = {  # brow inner, brow outer, brow lift, eye open, upper lid, mouth
    "calm": (0, 0, 0, 1, 0, "smile"), "happy": (-.1, 0, .25, 1, 0, "open"), "joy": (-.1, 0, .4, 0, 0, "grin"),
    "sad": (-.45, .2, .05, .92, .18, "frown"), "cry": (-.5, .25, .1, .55, .3, "wobble"), "angry": (.45, -.3, -.2, .95, .22, "frown"),
    "shock": (-.15, -.15, .75, 1.2, 0, "o"), "surprised": (-.1, -.1, .5, 1.12, 0, "o_small"), "fear": (-.5, .1, .5, 1.12, 0, "wobble"),
    "doubt": (.15, -.05, 0, .9, .3, "side"), "smirk": (.2, -.15, .1, .95, .22, "smirk"), "focus": (.28, -.18, -.05, 1, .12, "flat"),
    "tired": (-.15, .1, -.1, .9, .48, "flat"), "evil": (.5, -.35, -.1, .9, .34, "smirk"), "warm": (-.12, .05, .15, 1, .08, "smile"),
}

def ik(a, b, l1, l2, bend):
    dx, dy = b[0] - a[0], b[1] - a[1]
    d = max(.001, min(math.hypot(dx, dy), l1 + l2 - .001)); base = math.atan2(dy, dx)
    c = max(-1, min(1, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)))
    ang = base + bend * math.acos(c)
    return (a[0] + math.cos(ang) * l1, a[1] + math.sin(ang) * l1), (a[0] + math.cos(base) * d, a[1] + math.sin(base) * d)

def limb(cv, pts, w0, w1, color, outline=INK):
    """Tapered jointed limb with one continuous outline."""
    def seg(p, q, a, b):
        n = math.atan2(q[1] - p[1], q[0] - p[0]) + math.pi / 2
        c, s = math.cos(n), math.sin(n)
        quad = poly([(p[0] + c * a, p[1] + s * a), (q[0] + c * b, q[1] + s * b), (q[0] - c * b, q[1] - s * b), (p[0] - c * a, p[1] - s * a)])
        return [quad, skia.Path().addCircle(*p, a), skia.Path().addCircle(*q, b)]
    wm = (w0 + w1) / 2
    parts = seg(pts[0], pts[1], w0, wm) + seg(pts[1], pts[2], wm, w1)
    for k, p in enumerate(parts):
        if k != 1: cv.drawPath(p, stroke(outline, .022))      # no ring at the shoulder
    for p in parts: cv.drawPath(p, fill(color))

def hand(cv, x, y, ang, shape, s, mirror):
    """Glove with three fingers and a thumb; the wrist cuff overlaps the sleeve."""
    cv.save(); cv.translate(x, y); cv.rotate(ang); cv.scale(s, s * mirror)
    fingers = []
    if shape == "fist":
        fingers = [((.035, k * .03), (.07, k * .032)) for k in (-1, 0, 1)]
    elif shape == "point":
        fingers = [((.04, -.03), (.145, -.034)), ((.035, .002), (.07, .004)), ((.035, .034), (.064, .036))]
    elif shape == "cup":
        fingers = [((.035, k * .03), (.092, k * .028 - .022)) for k in (-1, 0, 1)]
    else:
        fingers = [((.035, k * .03), (.11 - abs(k) * .012, k * .046)) for k in (-1, 0, 1)]
    thumb = ((.01, -.035), (.055, -.078) if shape != "fist" else (.06, -.04))
    palm = skia.Path().addOval(skia.Rect.MakeLTRB(-.012, -.055, .082, .055))
    for a, b in fingers + [thumb]: cv.drawLine(*a, *b, stroke(INK, .05))
    cv.drawPath(palm, stroke(INK, .022))
    for a, b in fingers + [thumb]: cv.drawLine(*a, *b, stroke(SKIN, .029))
    cv.drawPath(palm, fill(SKIN))
    cv.restore()

def prop(cv, item, x, y, s=1.0):
    cv.save(); cv.translate(x, y); cv.scale(s, s)
    if item == "bowl":
        ink(cv, blob([(-.17, -.07), (.17, -.07), (.17, -.04), (.10, .07), (.06, .08), (-.06, .08), (-.10, .07), (-.17, -.04)]), "#F7F4EE")
        cv.drawLine(-.135, -.015, .135, -.015, stroke("#2E7BD6", .022))
        ink(cv, skia.Path().addOval(skia.Rect.MakeLTRB(-.17, -.11, .17, -.03)), "#F7F4EE", shade=False)
        cv.drawOval(skia.Rect.MakeLTRB(-.14, -.096, .14, -.044), fill("#F08A2E"))
        for dx in (-.07, .05):
            p = skia.Path(); p.moveTo(dx, -.13); p.quadTo(dx + .05, -.17, dx, -.21); p.quadTo(dx - .05, -.25, dx, -.29)
            cv.drawPath(p, skia.Paint(AntiAlias=True, Color=skia.ColorSetARGB(170, 255, 255, 255), Style=skia.Paint.kStroke_Style, StrokeWidth=.018, StrokeCap=skia.Paint.kRound_Cap))
    elif item == "egg":
        ink(cv, skia.Path().addOval(skia.Rect.MakeLTRB(-.05, -.066, .05, .062)), "#FFF0D4")
    elif item == "drop":
        ink(cv, blob([(0, -.06), (.03, .01), (0, .045), (-.03, .01)]), "#F08A2E", .008)
    elif item == "broom":
        cv.drawLine(0, -.75, 0, .35, stroke(INK, .06)); cv.drawLine(0, -.75, 0, .35, stroke("#C98A4B", .04))
        ink(cv, poly([(-.07, .3), (.07, .3), (.15, .52), (-.15, .52)]), "#E9B44C")
    elif item == "sheet":
        ink(cv, blob([(-.36, -.14), (0, -.2), (.34, -.12), (.3, .24), (0, .18), (-.34, .26)]), "#BFE0FF")
        cv.drawLine(-.2, -.08, -.1, .16, stroke("#8FC0EC", .014)); cv.drawLine(.16, -.08, .1, .14, stroke("#8FC0EC", .014))
    cv.restore()

def head(cv, c, x, y, r, expr, mouth_open, blink, turn, back, tilt):
    cv.save(); cv.translate(x, y); cv.rotate(tilt)
    hair, hc = c.get("hair"), c.get("hc", "#5A3320")
    k = r / .29; cv.scale(k, k); R = .29
    if hair == "long":
        ink(cv, blob([(-.33, -.12), (-.35, .33), (-.2, .42), (0, .34), (.2, .42), (.35, .33), (.33, -.12), (.18, -.37), (-.18, -.37)]), hc)
    if hair == "bun":
        ink(cv, skia.Path().addCircle(-turn * .12, -.33, .115), hc)
    face = skia.Path().addCircle(0, 0, R)
    cv.drawPath(face, fill(SKIN))
    cv.save(); cv.clipPath(face, True)
    shade = skia.Path().addCircle(-.05, -.04, R * 1.01)
    cv.clipPath(shade, skia.ClipOp.kDifference, True); cv.drawPath(face, fill(SHADE)); cv.restore()
    cv.drawPath(face, stroke(INK, .016))
    if not back:
        bi, bo, lift, op, lid, mouth = EXPR[expr]
        if blink: op = 0
        fx = turn * .12
        for s in (-1, 1):
            sx = 1 - max(0, s * turn) * .34
            ex, ey = fx + s * .112 * (1 - .2 * abs(turn)), .012
            if op < .12:
                p = skia.Path(); up = -.04 if expr == "joy" else .02
                p.moveTo(ex - .05 * sx, ey); p.quadTo(ex, ey + up, ex + .05 * sx, ey)
                cv.drawPath(p, stroke(EYE, .022))
            else:
                rx, ry = .047 * sx, .064 * op
                oval = skia.Path().addOval(skia.Rect.MakeLTRB(ex - rx, ey - ry, ex + rx, ey + ry))
                cv.drawPath(oval, fill(EYE))
                cv.save(); cv.clipPath(oval, True)
                cv.drawOval(skia.Rect.MakeLTRB(ex - rx, ey + ry * .25, ex + rx, ey + ry * 1.5), fill("#4A2FD0", a=170))
                cv.restore()
                cv.drawCircle(ex - .014 * sx, ey - ry * .36, .018 * min(1, op), fill("#FFFFFF"))
                cv.drawCircle(ex + .016 * sx, ey + ry * .34, .009 * min(1, op), fill("#FFFFFF"))
                if lid > 0:
                    cut = ey - ry + 2 * ry * lid
                    cv.drawRect(skia.Rect.MakeLTRB(ex - rx - .012, ey - ry - .03, ex + rx + .012, cut), fill(SKIN))
                    cv.drawLine(ex - rx - .008, cut, ex + rx + .008, cut, stroke(EYE, .018))
                if c.get("lashes"):
                    cv.drawLine(ex + s * rx * .8, ey - ry * .6, ex + s * (rx + .03), ey - ry * .95, stroke(EYE, .014))
            top = ey - .092 - lift * .06 - (.035 if expr == "doubt" and s > 0 else 0)
            p = skia.Path()
            p.moveTo(ex - s * .058 * sx, top + bi * .08); p.quadTo(ex, top - .028 + (bi + bo) * .04, ex + s * .062 * sx, top + bo * .08)
            cv.drawPath(p, stroke(EYE, .032))
            cv.drawOval(skia.Rect.MakeXYWH(fx + s * .175 - .04, .082, .08, .036), fill("#B9A8EE", a=150))
        mx, my = fx * 1.1, .132
        if mouth_open > .05 or mouth in ("open", "grin", "o", "o_small"):
            if mouth in ("o", "o_small") and mouth_open <= .05:
                rr = .032 if mouth == "o" else .022
                cv.drawOval(skia.Rect.MakeLTRB(mx - rr, my - rr, mx + rr, my + rr * 1.3), fill(EYE))
            else:
                w = .058 if mouth == "grin" else .046
                h = .06 if mouth == "grin" else .016 + .045 * max(mouth_open, .35 if mouth == "open" else 0)
                p = skia.Path(); p.moveTo(mx - w, my - .012); p.quadTo(mx, my + .004, mx + w, my - .012); p.quadTo(mx + w * .6, my + h * 1.5, mx, my + h * 1.5 - .006); p.quadTo(mx - w * .6, my + h * 1.5, mx - w, my - .012)
                cv.drawPath(p, fill(EYE))
                cv.save(); cv.clipPath(p, True); cv.drawOval(skia.Rect.MakeLTRB(mx - w * .6, my + h * .9, mx + w * .6, my + h * 2), fill("#E2628A")); cv.restore()
        else:
            pts = {"smile": [(-.042, -.01), (0, .032), (.042, -.01)], "smirk": [(-.04, .01), (.01, .026), (.052, -.016)], "flat": [(-.032, .008), (0, .012), (.032, .006)],
                   "frown": [(-.042, .024), (0, -.014), (.042, .024)], "wobble": [(-.046, .014), (-.008, -.008), (.044, .016)], "side": [(-.012, .014), (.018, .01), (.048, -.006)]}[mouth]
            p = skia.Path(); p.moveTo(mx + pts[0][0], my + pts[0][1]); p.quadTo(mx + pts[1][0], my + pts[1][1], mx + pts[2][0], my + pts[2][1])
            cv.drawPath(p, stroke(EYE, .018))
        if c.get("glasses"):
            for s in (-1, 1):
                sx = 1 - max(0, s * turn) * .34
                rc = skia.Rect.MakeXYWH(fx + s * .114 - .083 * sx, -.066, .166 * sx, .148)
                cv.drawRoundRect(rc, .06, .06, fill("#BFE3FF", a=45)); cv.drawRoundRect(rc, .06, .06, stroke("#2A1F55", .017))
            cv.drawLine(fx - .033, -.005, fx + .033, -.005, stroke("#2A1F55", .016))
        if c.get("stache"):
            ink(cv, blob([(mx - .1, my + .008), (mx - .04, my - .05), (mx, my - .028), (mx + .04, my - .05), (mx + .1, my + .008), (mx + .03, my - .006), (mx, my - .014), (mx - .03, my - .006)]), c["stache"], .008, shade=False)
        if c.get("beard"):
            ink(cv, blob([(-.27 + turn * .05, .07), (mx - .1, my + .03), (mx, my + .06), (mx + .1, my + .03), (.27 + turn * .05, .07), (.17, .28), (0, .33), (-.17, .28)]), c["beard"], .012)
        if expr == "cry":
            for s in (-1, 1):
                ink(cv, blob([(fx + s * .14, .06), (fx + s * .165, .12), (fx + s * .14, .16), (fx + s * .115, .12)]), "#6FD2FF", .008, shade=False)
    if back:
        if hair: ink(cv, blob([(-.31, -.05), (-.28, .2 if hair != "long" else .38), (0, .27 if hair != "long" else .42), (.28, .2 if hair != "long" else .38), (.31, -.05), (.17, -.33), (-.17, -.33)]), hc)
    elif hair in ("short", "slick"):
        if hair == "short":
            ink(cv, blob([(-.30, .02), (-.31, -.22), (-.14, -.35), (.12, -.36), (.29, -.23), (.30, .02), (.245, -.13), (.13, -.19), (.04, -.155), (-.07, -.20), (-.17, -.165), (-.25, -.11)]), hc)
            p = skia.Path(); p.moveTo(-.18, -.25); p.quadTo(0, -.33, .16, -.27); cv.drawPath(p, stroke("#FFFFFF", .014))
        else:
            ink(cv, blob([(-.30, -.02), (-.27, -.27), (-.08, -.36), (.17, -.33), (.31, -.18), (.30, -.01), (.24, -.17), (.05, -.23), (-.18, -.21), (-.25, -.14)]), hc)
    elif hair == "long":
        ink(cv, blob([(-.31, .08), (-.32, -.2), (-.17, -.34), (0, -.36), (.19, -.33), (.32, -.19), (.31, .08), (.25, -.11), (.1, -.19), (.02, -.25), (-.1, -.15), (-.26, -.09)]), hc)
    elif hair == "bun":
        ink(cv, blob([(-.30, -.04), (-.27, -.27), (0, -.34), (.27, -.27), (.30, -.04), (.21, -.18), (0, -.22), (-.21, -.18)]), hc)
    elif hair == "curly":
        for i in range(11):
            a = math.pi * (1.02 + i / 10 * .96)
            ink(cv, skia.Path().addCircle(math.cos(a) * .27, math.sin(a) * .27 - .01, .085), hc, .01)
    cv.restore()

def draw(cv, cid, st):
    """st: t, expr, left/right (pose tuples), mouth 0..1, blink, turn, back, walk (phase or None), lean, item, apron, sit, down."""
    c = CAST[cid]; t = st["t"]; ph = zlib.crc32(cid.encode()) % 100 / 16
    turn, back = st.get("turn", 0), st.get("back", False)
    walk = st.get("walk")
    leg, r, h = c["leg"], c["head"], c["h"]
    breath = math.sin(t * 2.3 + ph) * .006
    bob = -abs(math.sin(walk)) * .035 if walk is not None else 0
    sit = st.get("sit", False)
    hip_y = -(leg if not sit else leg * .62) + bob
    head_y = -(h - r) + bob + breath + (leg * .38 if sit else 0)
    sh_y = head_y + r + .045
    lean = st.get("lean", 0)
    sx = lean * .5
    cw = 1 - .25 * abs(turn)
    for s in (-1, 1):                                                    # legs and sneakers
        hx = s * c["hip"] * .62 * cw
        swing = math.sin((walk or 0) + (0 if s < 0 else math.pi)) if walk is not None else 0
        lift = max(0, math.cos((walk or 0) + (0 if s < 0 else math.pi))) * .09 if walk is not None else 0
        ankle = (s * (c["hip"] * .72) * cw + swing * .17 * (turn or .35), -.055 - lift)
        if sit:
            knee = (hx + s * .09 + turn * .1, hip_y + .07)
        else:
            knee = (hx + s * .008 + swing * .09 * (turn or .35), (hip_y + ankle[1]) / 2 - lift * .3)
        limb(cv, [(hx, hip_y - .02), knee, ankle], .072, .056, c["pants"])
        fx = ankle[0] + turn * .05 + s * .012
        ink(cv, blob([(fx - .10, ankle[1] - .015), (fx + .04, ankle[1] - .05), (fx + .11, ankle[1] + .005), (fx + .11, -.004), (fx - .11, -.004)]), c["shoe"])
        cv.drawLine(fx - .095, -.012, fx + .1, -.012, stroke("#FFFFFF", .018))
        cv.drawLine(fx - .03, ankle[1] - .012, fx + .035, ankle[1] - .016, stroke("#8FE4FF" if cid == "mc" else "#FFFFFF", .012))
    sw, hw = c["sh"] * cw, c["hip"] * 1.12 * cw
    arm = h * .175 + .02
    wrists = {}
    def do_arm(s, pose):
        ox, oy, ang, shape = pose
        if walk is not None and pose == ARM["rest"]:
            a = math.sin(walk + (math.pi if s < 0 else 0))
            ox, oy = .2 + a * .5 * (turn or .25) * s, .92 - abs(a) * .1
        sh = (sx + s * (sw - .012), sh_y + .075)
        tgt = (sh[0] + s * ox * arm * 2 * (1 - .2 * abs(turn)), sh[1] + oy * arm * 2 * .92)
        bend = -s if oy > -.2 else s
        el, wr = ik(sh, tgt, arm, arm, bend)
        limb(cv, [sh, el, wr], .066, .047, c.get("sleeve", c["top"]), c.get("trim", INK))
        cuff = (wr[0] + (el[0] - wr[0]) * .2, wr[1] + (el[1] - wr[1]) * .2)
        cv.drawLine(*cuff, *wr, stroke(c.get("trim", c["top"]), .105, 1 if "trim" in c else .72))
        a = ang if s > 0 else 180 - ang
        wrists[s] = (wr, a, shape, s)
    def do_hand(s):
        wr, a, shape, _ = wrists[s]
        hand(cv, wr[0], wr[1], a, shape, 1.0 + (h - 1.6) * .25, 1 if s > 0 else -1)
    behind = [s for s in (-1, 1) if st["arms"][s] == ARM["behind"]]
    for s in behind: do_arm(s, st["arms"][s]); do_hand(s)
    if "hair" not in c and not back:                                      # hood behind the neck
        ink(cv, blob([(sx - sw - .03, sh_y + .03), (sx - .1, sh_y - .09), (sx + .1, sh_y - .09), (sx + sw + .03, sh_y + .03), (sx, sh_y + .12)]), c["top"], outline=c.get("trim", INK))
    cv.drawLine(sx, sh_y + .06, sx, head_y + r * .8, stroke(INK, .12)); cv.drawLine(sx, sh_y + .06, sx, head_y + r * .8, stroke(SHADE, .09))
    hem = hip_y + (.3 if c.get("coat") else .035)
    torso = blob([(sx - sw * .55, sh_y - .01), (sx - sw, sh_y + .03), (-hw - .012, hem - .05), (-hw, hem), (-hw + .03, hem + .012), (hw - .03, hem + .012), (hw, hem), (hw + .012, hem - .05), (sx + sw, sh_y + .03), (sx + sw * .55, sh_y - .01)])
    ink(cv, torso, c["top"])
    mx = sx + turn * .07
    if not back:
        if "trim" in c:
            ink(cv, poly([(mx - .065, hem - .15), (mx + .065, hem - .15), (mx + .105, hem - .045), (mx - .105, hem - .045)]), c["top"], .012, c["trim"], False)
            cv.drawLine(-hw + .012, hem - .012, hw - .012, hem - .012, stroke(c["trim"], .035))
            for s in (-1, 1):
                sway = math.sin(t * 2.6 + s) * .006
                p = [(mx + s * .035, sh_y + .06), (mx + s * .046 + sway, sh_y + .2)]
                cv.drawLine(*p[0], *p[1], stroke(INK, .034)); cv.drawLine(*p[0], *p[1], stroke(c["string"], .02))
        elif c.get("coat"):
            cv.drawLine(mx, sh_y + .08, mx, hem, stroke(INK, .012))
            for s in (-1, 1):
                ink(cv, poly([(mx + s * .02, sh_y + .12), (mx + s * .11, sh_y - .02), (mx + s * .035, sh_y - .01)]), "#3A2F4A", .01)
        else:
            p = skia.Path(); p.moveTo(mx - .08, sh_y); p.quadTo(mx, sh_y + .09, mx + .08, sh_y); cv.drawPath(p, stroke(INK, .016))
        ap = c.get("apron") or ("#FF6FAE" if st.get("apron") else None)
        if ap:
            top_y = sh_y + .14
            for s in (-1, 1):
                cv.drawLine(mx + s * .08, top_y, mx + s * .065, sh_y - .01, stroke(INK, .04)); cv.drawLine(mx + s * .08, top_y, mx + s * .065, sh_y - .01, stroke(ap, .025))
            ink(cv, blob([(mx - .105, top_y), (mx + .105, top_y), (mx + .1, top_y + .05), (mx + hw * 1.02, hem + .1), (mx + hw * .9, hem + .13), (mx - hw * .9, hem + .13), (mx - hw * 1.02, hem + .1), (mx - .1, top_y + .05)]), ap)
            ink(cv, poly([(mx - .07, hem - .03), (mx + .07, hem - .03), (mx + .06, hem + .06), (mx - .06, hem + .06)]), ap, .01, shade=False)
    front = [s for s in (-1, 1) if s not in behind]
    for s in front: do_arm(s, st["arms"][s])
    if st.get("item") and front:
        hs = [wrists[s][0] for s in front]
        if st["item"] in ("bowl", "sheet") and len(hs) == 2:
            px, py = (hs[0][0] + hs[1][0]) / 2, (hs[0][1] + hs[1][1]) / 2 - .06
        else:
            px, py = wrists[front[-1]][0]; py -= .06
        prop(cv, st["item"], px, py, st.get("item_s", 1.0))
    for s in front: do_hand(s)
    head(cv, c, sx * 1.3 + turn * .02, head_y, r, st["expr"], st.get("mouth", 0), st.get("blink", False), turn, back,
         st.get("tilt", 0) + math.sin(t * 1.4 + ph) * 1.2)
