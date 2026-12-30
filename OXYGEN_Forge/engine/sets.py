"""3D environments built from primitives. Camera conventionally sits at +z looking toward -z. Units: metres."""
import math, random
import numpy as np
import skia
from engine import contact

def rgb(h):
    return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))

class Set:
    def __init__(s, **env):
        s.seats = []
        s.static, s.signs, s.movers = [], [], []
        s.env = dict(sundir=(.45, .8, .55), suncol=rgb("#8E7E62"), ambsky=rgb("#A9B4CC"), ambgnd=rgb("#8C7A70"),
                     sky_top=rgb("#3F8FE0"), sky_bot=rgb("#CBEBFA"), fogcol=rgb("#CBEBFA"), fog=0.0, lights=[],
                     tint=(1.0, 1.0, 1.0), rain=False)
        s.env.update(env)
        s.out = s.static

    def tri(s, pts, color, e=0.0, normals=None, uvs=((0, 0),) * 3):
        a, b, c = (np.array(p, float) for p in pts)
        if normals is None:
            n = np.cross(b - a, c - a); n /= (np.linalg.norm(n) or 1); normals = (n, n, n)
        col = rgb(color)
        for p, n, uv in zip((a, b, c), normals, uvs):
            s.out.append((*p, *n, *col, *uv, e))

    def quad(s, a, b, c, d, color, e=0.0):
        s.tri((a, b, c), color, e); s.tri((a, c, d), color, e)

    def box(s, x, y, z, w, h, d, color, e=0.0, ry=0.0):
        """(x,y,z) = centre of the base."""
        c, sn = math.cos(ry), math.sin(ry)
        p = lambda i, j, k: (x + i * w / 2 * c + k * d / 2 * sn, y + j * h, z - i * w / 2 * sn + k * d / 2 * c)
        for f in (((-1, 0, 1), (1, 0, 1), (1, 1, 1), (-1, 1, 1)), ((1, 0, -1), (-1, 0, -1), (-1, 1, -1), (1, 1, -1)),
                  ((1, 0, 1), (1, 0, -1), (1, 1, -1), (1, 1, 1)), ((-1, 0, -1), (-1, 0, 1), (-1, 1, 1), (-1, 1, -1)),
                  ((-1, 1, 1), (1, 1, 1), (1, 1, -1), (-1, 1, -1)), ((-1, 0, -1), (1, 0, -1), (1, 0, 1), (-1, 0, 1))):
            s.quad(*[p(*v) for v in f], color, e)

    def cyl(s, x, y, z, r, h, color, n=16, r2=None, e=0.0):
        r2 = r if r2 is None else r2
        for i in range(n):
            a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            pa, pb = (math.cos(a), math.sin(a)), (math.cos(b), math.sin(b))
            q = [(x + pa[0] * r, y, z + pa[1] * r), (x + pb[0] * r, y, z + pb[1] * r), (x + pb[0] * r2, y + h, z + pb[1] * r2), (x + pa[0] * r2, y + h, z + pa[1] * r2)]
            na, nb = (pa[0], 0, pa[1]), (pb[0], 0, pb[1])
            s.tri((q[0], q[2], q[1]), color, e, (na, nb, nb)); s.tri((q[0], q[3], q[2]), color, e, (na, na, nb))
            s.tri(((x, y + h, z), q[2], q[3]), color, e, ((0, 1, 0),) * 3)

    def ball(s, x, y, z, r, color, sq=1.0, n=10, e=0.0):
        def P(i, j):
            a, b = 2 * math.pi * i / (n * 1.4 // 1), math.pi * j / n - math.pi / 2
            d = (math.cos(b) * math.cos(a), math.sin(b), math.cos(b) * math.sin(a))
            return (x + d[0] * r, y + d[1] * r * sq, z + d[2] * r), d
        for i in range(int(n * 1.4)):
            for j in range(n):
                q = [P(i, j), P(i + 1, j), P(i + 1, j + 1), P(i, j + 1)]
                for t in ((0, 2, 1), (0, 3, 2)):
                    s.tri([q[k][0] for k in t], color, e, [q[k][1] for k in t])

    def floor(s, color, x0=-30, x1=30, z0=-30, z1=30, y=0.0):
        s.quad((x0, y, z1), (x1, y, z1), (x1, y, z0), (x0, y, z0), color)

    def checker(s, c1, c2, x0, x1, z0, z1, step=.6, y=.002):
        i = 0
        while x0 + i * step < x1:
            j = 0
            while z0 + j * step < z1:
                s.floor(c1 if (i + j) % 2 else c2, x0 + i * step, x0 + (i + 1) * step, z0 + j * step, z0 + (j + 1) * step, y)
                j += 1
            i += 1

    def sign(s, x, y, z, w, h, text, bg="#16314F", fg="#FFD861", glow=.6, ry=0.0, size=.62):
        """Text panel facing +z (rotated by ry)."""
        pw, ph = 512, max(32, int(512 * h / w))
        surf = skia.Surface(pw, ph); cv = surf.getCanvas()
        cv.clear(skia.Color(*[int(v * 255) for v in rgb(bg)]))
        lines = text.split("\n")
        fs = ph / len(lines) * size
        font = skia.Font(skia.Typeface("DejaVu Sans", skia.FontStyle.Bold()), fs)
        widest = max(font.measureText(l) for l in lines)
        if widest > pw * .92:
            font.setSize(fs * pw * .92 / widest)
        for i, l in enumerate(lines):
            cv.drawString(l, (pw - font.measureText(l)) / 2, ph / len(lines) * (i + .5) + font.getSize() * .36, font,
                          skia.Paint(AntiAlias=True, Color=skia.Color(*[int(v * 255) for v in rgb(fg)])))
        tex = surf.toarray(colorType=skia.kRGBA_8888_ColorType)
        c, sn = math.cos(ry), math.sin(ry)
        P = lambda i, j: (x + i * w / 2 * c, y + j * h / 2, z - i * w / 2 * sn)
        keep, s.out = s.out, []
        n = (sn, 0, c)
        s.tri((P(-1, -1), P(1, -1), P(1, 1)), bg, glow, (n,) * 3, ((0, 1), (1, 1), (1, 0)))
        s.tri((P(-1, -1), P(1, 1), P(-1, 1)), bg, glow, (n,) * 3, ((0, 1), (1, 0), (0, 0)))
        s.signs.append((s.out, tex)); s.out = keep

    def mover(s, build, fn):
        """Geometry added by build() moves by fn(t) -> (dx,dy,dz)."""
        keep, s.out = s.out, []
        build()
        def model(t):
            v = fn(t)
            if isinstance(v, np.ndarray):
                return v.astype("f4")
            m = np.eye(4, dtype="f4"); m[:3, 3] = v; return m
        s.movers.append((s.out, model)); s.out = keep

    def meshes(s):
        out = [(np.array(s.static, "f4"), None, None)]
        out += [(np.array(v, "f4"), tex, None) for v, tex in s.signs]
        out += [(np.array(v, "f4"), None, m) for v, m in s.movers]
        return out

    # ---- furniture / architecture -------------------------------------------------
    def window(s, x, y, z, w, h, glass="#9ED2F5", frame="#FFFFFF", e=.55, shutters=None):
        s.box(x, y, z, w, h, .04, glass, e)
        for dx in (-w / 2, 0, w / 2):
            s.box(x + dx, y, z + .03, .05, h, .04, frame)
        for dy in (0, h / 2, h):
            s.box(x, y + dy - .025, z + .03, w + .05, .05, .05, frame)
        if shutters:
            for sx in (-1, 1):
                s.box(x + sx * (w / 2 + w * .22), y, z + .02, w * .36, h, .05, shutters)

    def building(s, x, z, w, h, color, roof="#B5523B", lit=None, seed=0, depth=3.0, door=True):
        rnd = random.Random(seed)
        s.box(x, 0, z - depth / 2, w, h, depth, color)
        s.box(x, h, z - depth / 2, w + .25, .28, depth + .25, roof)
        cols = max(1, int(w / 1.3))
        for r in range(max(1, int((h - 1.6) / 1.3))):
            for c in range(cols):
                wx = x - w / 2 + (c + .5) * w / cols
                if lit:
                    on = rnd.random() < .5
                    s.box(wx, 1.9 + r * 1.3, z + .01, .6, .8, .03, lit if on else "#1B2444", 1.0 if on else 0)
                else:
                    s.window(wx, 1.9 + r * 1.3, z + .01, .55, .8, shutters=rnd.choice(["#3F6FB0", "#3E8C78", "#B5523B", None]))
        if door:
            s.box(x - w * .22, 0, z + .02, .85, 1.5, .05, rnd.choice(["#C2452F", "#2F6E62", "#35508F"]))

    def tree(s, x, z, sc=1.0, leaf="#4FA83A"):
        s.cyl(x, 0, z, .1 * sc, 1.5 * sc, "#7A5236", 8)
        for dx, dy, r in ((0, 2.0, .7), (-.45, 1.7, .45), (.48, 1.75, .48), (.1, 2.5, .42)):
            s.ball(x + dx * sc, dy * sc, z, r * sc, leaf, .85, 8)

    def plant(s, x, z, sc=1.0, y=0.0):
        s.cyl(x, y, z, .14 * sc, .28 * sc, "#C8703E", 10, r2=.18 * sc)
        for dx, dy, r in ((0, .45, .2), (-.12, .36, .13), (.13, .38, .14)):
            s.ball(x + dx * sc, y + dy * sc, z, r * sc, "#3F9B45", 1.1, 7)

    def lamp(s, x, z, on=False, h=3.2):
        s.cyl(x, 0, z, .05, h, "#2C3242", 8)
        s.ball(x, h + .1, z, .17, "#FFE9A8" if on else "#E8E8EE", e=1.0 if on else 0)

    def table(s, x, z, w=.9, d=.7, h=.72, top="#C98A52", leg="#7A5236", cloth=None):
        s.box(x, h - .05, z, w, .06, d, cloth or top)
        if cloth:
            s.box(x, h - .25, z + d / 2, w, .2, .02, cloth)
        for dx in (-1, 1):
            for dz in (-1, 1):
                s.box(x + dx * (w / 2 - .06), 0, z + dz * (d / 2 - .06), .06, h - .05, .06, leg)

    def chair(s, x, z, color="#D9822B", face=1):
        s.seats.append(contact.seat("chair", x, z, face=1))
        s.box(x, .4, z, .46, .06, .44, color)
        s.box(x, .46, z - face * .2, .46, .55, .06, color)
        for dx in (-.19, .19):
            for dz in (-.18, .18):
                s.box(x + dx, 0, z + dz, .04, .4, .04, "#3A3A48")

    def cup(s, x, y, z, color="#FFFFFF"):
        s.cyl(x, y, z, .04, .11, color, 10, r2=.055)

    def disc(s, x, y, z, r, depth, color, n=20):
        """Wheel-shaped cylinder whose axis runs along z."""
        for i in range(n):
            a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            pa, pb = (x + math.cos(a) * r, y + math.sin(a) * r), (x + math.cos(b) * r, y + math.sin(b) * r)
            for dz, nz in ((depth / 2, 1), (-depth / 2, -1)):
                s.tri(((x, y, z + dz), (*pa, z + dz), (*pb, z + dz)), color, 0, ((0, 0, nz),) * 3)
            na, nb = (math.cos(a), math.sin(a), 0), (math.cos(b), math.sin(b), 0)
            q = [(*pa, z - depth / 2), (*pb, z - depth / 2), (*pb, z + depth / 2), (*pa, z + depth / 2)]
            s.tri((q[0], q[1], q[2]), color, 0, (na, nb, nb)); s.tri((q[0], q[2], q[3]), color, 0, (na, nb, na))

    def car(s, x, z, color, ry=0.0, taxi=False):
        """Rounded saloon along x: body, sloped cabin, glass, wheels with hubs, lamps, bumpers."""
        def prism(pts, depth, col, e=0.0):          # side profile (x, y) extruded along z
            f = [(x + px, py, z + depth / 2) for px, py in pts]
            bk = [(x + px, py, z - depth / 2) for px, py in pts]
            for i in range(1, len(pts) - 1):
                s.tri((f[0], f[i], f[i + 1]), col, e, ((0, 0, 1),) * 3); s.tri((bk[0], bk[i + 1], bk[i]), col, e, ((0, 0, -1),) * 3)
            for i in range(len(pts)):
                j = (i + 1) % len(pts)
                dx, dy = pts[j][0] - pts[i][0], pts[j][1] - pts[i][1]
                l = math.hypot(dx, dy) or 1
                s.quad(f[i], bk[i], bk[j], f[j], col, e)
        prism([(-1.72, .38), (-1.6, .26), (1.6, .26), (1.72, .42), (1.68, .76), (1.1, .9), (-1.55, .9), (-1.72, .72)], 1.56, color)
        prism([(-1.15, .9), (.82, .9), (.42, 1.42), (-.78, 1.45)], 1.44, color)
        for pts in ([(-1.0, .96), (-.26, .96), (-.26, 1.35), (-.75, 1.36)], [(-.14, .96), (.66, .96), (.36, 1.34), (-.14, 1.35)]):
            prism(pts, 1.47, "#9CCBEF", .35)
        for wx in (-1.1, 1.1):
            for dz in (-.74, .74):
                side = 1 if dz > 0 else -1
                s.disc(x + wx, .33, z + dz, .33, .26, "#1A1A24")
                s.disc(x + wx, .33, z + dz + side * .135, .17, .02, "#D9DDE6")
                s.disc(x + wx, .33, z + dz + side * .15, .06, .02, "#6A7080")
        for dz in (-.5, .5):
            s.box(x + 1.71, .55, z + dz, .04, .13, .3, "#FFF3C4", .9)
            s.box(x - 1.72, .58, z + dz, .04, .12, .3, "#FF4A4A", .8)
        s.box(x + 1.68, .3, z, .12, .12, 1.5, "#2A2C36"); s.box(x - 1.68, .3, z, .12, .12, 1.5, "#2A2C36")
        if taxi:
            s.box(x - .2, 1.44, z, .55, .2, .34, "#FFF2B0", .9)
            s.box(x, .6, z + .79, 2.2, .09, .01, "#1A1A24")

    # ---- moving life ----------------------------------------------------------------
    def steam(s, x, y, z, n=4, seed=0):
        for k in range(n):
            s.mover(lambda: s.ball(x, y, z, .022 + .006 * k, "#F4F6FA", n=6, e=.5),
                    lambda t, k=k: (math.sin(t * 1.7 + k * 2 + seed) * .03, ((t * .16 + k / n) % 1) * .34, 0))

    def cloud(s, x, y, z, sc=1.0, speed=.25, seed=0):
        def puff():
            for dx, dy, r in ((-.9, 0, .6), (0, .25, .85), (.95, .02, .65), (.3, -.05, .7)):
                s.ball(x + dx * sc, y + dy * sc, z, r * sc, "#FFFFFF", .6, 9, .85)
        s.mover(puff, lambda t: (((t * speed + seed * 3) % 14) - 7, 0, 0))

def room(s, wall, floor, w=8, back=-2.6, h=3.6, side=True):
    s.floor(floor, -w / 2, w / 2, back, 9)
    s.box(0, 0, back - .1, w, h, .2, wall)
    if side:
        for sx in (-1, 1):
            s.box(sx * (w / 2 + .1), 0, back + 3.5, .2, h, 7, wall)
    s.box(0, 0, back + .02, w, .14, .04, "#FFFFFF")

INDOOR = dict(sundir=(.35, .75, .6), suncol=rgb("#6E5E46"), ambsky=rgb("#B9B4BE"), ambgnd=rgb("#97857A"))
NIGHT = dict(sundir=(-.4, .8, .45), suncol=rgb("#39456E"), ambsky=rgb("#55618F"), ambgnd=rgb("#302C4A"),
             sky_top=rgb("#070A24"), sky_bot=rgb("#27356B"), fogcol=rgb("#1B2450"), tint=(.78, .8, .95))

def cafe(night=False):
    env = dict(INDOOR)
    if night:
        env.update(suncol=rgb("#40384A"), ambsky=rgb("#6E6482"), ambgnd=rgb("#584456"), tint=(.9, .84, .88),
                   lights=[((-1.6, 2.6, -.6), rgb("#E8A85C")), ((1.6, 2.6, -.6), rgb("#E8A85C"))])
    else:
        env.update(tint=(.97, .98, 1.0), suncol=rgb("#565866"), ambsky=rgb("#B4B8CA"),
                   lights=[((0, 2.7, .2), rgb("#8A6338"))])
    s = Set(**env)
    room(s, "#8FB6A4" if not night else "#6E8D88", "#B98457", w=9, back=-2.8)
    s.checker("#C9986A", "#B5825A", -4.5, 4.5, -2.8, 6, .7)
    sky = "#1D2A55" if night else "#8FA8C4"
    for wx in (-3.3,):
        s.window(wx, 1.0, -2.69, 1.6, 1.7, sky, "#5A3A2A", .7)
    for i in range(14):
        s.box(-3.95 + i * .1, 1.1 + (i * 37 % 13) / 10, -2.66, .008, .24, .01, "#DCE8FF", 1)
    s.box(3.3, 0, -2.69, 1.2, 2.4, .05, "#6B3F2A"); s.window(3.3, 1.15, -2.64, .8, 1.0, sky, "#3A2418", .7)
    s.sign(3.3, 2.65, -2.66, 1.0, .28, "CLOSED" if night else "OPEN", "#7A1F2E" if night else "#1F6E4A", "#FFF6DA")
    # counter and back bar
    s.box(-.35, 0, -.72, 4.3, .78, .5, "#7B4A33"); s.box(-.35, .78, -.72, 4.5, .06, .62, "#E3C39B")
    for i in range(9):
        s.box(-2.25 + i * .47, .06, -.47, .05, .68, .02, "#5F3826")
    s.box(-1.9, .84, -.78, .55, .5, .4, "#C9CED8"); s.box(-1.9, 1.34, -.78, .6, .08, .45, "#8A909C")
    s.cup(-1.82, .84, -.52); s.cup(-1.98, .84, -.52, "#F2C14E")
    s.steam(-1.82, .98, -.52); s.steam(-1.98, .98, -.52, seed=2)
    s.box(1.35, .84, -.72, .32, .06, .26, "#2A2F3D"); s.box(1.35, .90, -.78, .26, .2, .04, "#3B4256"); s.box(1.35, .93, -.755, .2, .12, .01, "#7FE0B0", 1)
    for k, c in enumerate(["#E8743B", "#C94F6D", "#F2C14E"]):
        s.ball(-1.0 + k * .13, .90, -.6, .06, c, n=7)
    for y in (1.55, 2.0):
        s.box(-.2, y, -2.6, 3.0, .05, .25, "#6B3F2A")
        for i in range(14):
            s.cyl(-1.6 + i * .21, y + .05, -2.6, .06, .18 + (i % 3) * .05, ["#F4E2C0", "#C7663F", "#3F7C74", "#E9B44C"][i % 4], 8)
    s.sign(0, 2.62, -2.66, 2.0, .55, "MOCHA CORNER\ncoffee · pastry", "#2E3B35", "#FFE7A8")
    for x in (-1.6, 0, 1.6):
        s.cyl(x, 2.75, -.7, .006, .85, "#2A2A33", 6); s.cyl(x, 2.55, -.7, .2, .2, "#E9A23B", 14, r2=.06); s.ball(x, 2.56, -.7, .07, "#FFF0C0", e=1)
    for x, z in ((-3.0, 1.0), (3.1, .4)):
        s.table(x, z); s.chair(x - .65, z, face=1); s.chair(x + .65, z); s.cup(x, .73, z)
    s.plant(4.0, -2.2, 1.8); s.plant(-4.1, -2.0, 1.6)
    return s

def cafe_ext(night=False):
    s = Set(**(dict(NIGHT, rain=True) if night else dict(rain=True, sky_top=rgb("#6F8CB4"), sky_bot=rgb("#C3D2E2"), fogcol=rgb("#C3D2E2"), suncol=rgb("#5A5A66"), tint=(.96, .97, 1))))
    s.floor("#4B505E", -30, 30, -30, 30); s.floor("#B9B2A8", -15, 15, -4.6, -2.2, .01); s.floor("#B9B2A8", -15, 15, 2.6, 6, .01)
    for i in range(-10, 11):
        s.floor("#E8E8E0", i * 1.4, i * 1.4 + .7, .1, .22, .012)
    lit = "#FFD27A" if night else None
    s.building(0, -4.6, 4.4, 4.6, "#E8C98F", "#8C3F33", door=False, seed=3, lit=lit)
    s.box(0, 0, -4.55, 3.6, 1.7, .06, "#FFD58A" if night else "#F2D9A6", .75); s.box(1.3, 0, -4.5, .8, 1.65, .05, "#6B3F2A")
    for x in (-1.8, -.6, .6):
        s.box(x, 0, -4.48, .08, 1.7, .05, "#4A2E20")
    for i in range(10):
        s.box(-1.8 + i * .4, 1.7, -4.25, .4, .12, .7, ["#2E7D6B", "#F3E3C3"][i % 2])
    s.sign(0, 2.05, -4.5, 3.0, .45, "MOCHA CORNER", "#23403A", "#FFE7A8", .9)
    for k, (x, c) in enumerate(((-4.6, "#D98C6A"), (4.7, "#C9B5DE"), (-9, "#A9C79B"), (9.2, "#E3A95C"))):
        s.building(x, -4.6, 4.4, 4.0 + k % 3, c, seed=k + 9, lit=lit)
    for x in (-3.0, 3.1):
        s.lamp(x, -2.6, night)
    s.tree(-6.5, -3.2); s.tree(6.6, -3.2)
    s.mover(lambda: s.car(0, -1.35, "#3D7BD9"), lambda t: (((t * 3.2) % 34) - 17, 0, 0))
    for k, (cx, cy) in enumerate(((-5, 7.5), (4, 8.6))):
        s.cloud(cx, cy, -12, 1.1, seed=k)
    return s

def bedroom():
    s = Set(**dict(INDOOR, suncol=rgb("#8C6E48")))
    room(s, "#9DBFB5", "#C28E5E", w=6.4, back=-2.0)
    s.window(1.55, 1.15, -1.89, 1.2, 1.2, "#BFE4FA", "#FFFFFF", .85)
    for sx in (-.85, .85):
        s.box(1.55 + sx, .9, -1.82, .3, 1.65, .08, "#E8884A")
    s.box(-1.7, 0, -1.2, 1.5, .4, 1.5, "#7A4E33"); s.box(-1.7, .4, -1.2, 1.45, .18, 1.45, "#3E7BC4"); s.box(-1.7, .58, -1.7, 1.0, .14, .4, "#FFFFFF"); s.box(-1.7, 0, -1.95, 1.6, 1.1, .1, "#7A4E33")
    s.box(-.55, 0, -1.7, .45, .55, .4, "#A8683F"); s.cyl(-.55, .55, -1.7, .03, .25, "#4A4A55"); s.cyl(-.55, .76, -1.7, .2, .22, "#FFE3A0", 14, r2=.12, e=.9)
    s.sign(-1.6, 1.95, -1.87, .9, .55, "DREAM\nBIG-ISH", "#F3E3C3", "#35508F", .2)
    s.box(.25, 1.85, -1.88, .5, .5, .03, "#FFF7EA"); s.sign(.25, 2.1, -1.85, .4, .4, "TUE", "#E9573F", "#FFFFFF", .3)
    s.plant(2.7, -1.5, 1.7); s.floor("#D9534F", -1.0, 1.2, -.3, 1.0, .006)
    return s

def bus():
    env = dict(INDOOR, sky_top=rgb("#5AA6E6"), sky_bot=rgb("#D6F0FC"), suncol=rgb("#8A7A5C"))
    s = Set(**env)
    s.floor("#6E7486", -3, 3, -1.6, 9)
    s.floor("#565C6B", -40, 40, -30, -1.6, -1.0)
    def outside():
        rnd = random.Random(7)
        for i in range(-6, 30):
            x = i * 3.1
            s.box(x, -1, -9, 2.6, 3.0 + rnd.random() * 2.2, 2, rnd.choice(["#E8C98F", "#D98C6A", "#A9C79B", "#C9B5DE", "#F0D9B5"]))
            for r in range(3):
                for c in (-.7, 0, .7):
                    s.box(x + c, .1 + r * 1.0, -7.95, .4, .55, .03, "#6FA9D6", .5)
            s.ball(x + 1.5, .9, -6.5, .7, "#4FA83A", .9, 8)
    s.mover(outside, lambda t: (-((t * 4.5) % 31), 0, 0))
    s.box(0, 0, -1.6, 7.6, 1.05, .1, "#2E8C7E"); s.box(0, 1.05, -1.58, 7.6, .07, .14, "#D7DCE4"); s.box(0, 2.45, -1.6, 7.6, .7, .1, "#EFE6D2")
    for x in (-3.7, -1.9, -.1, 1.7, 3.5):
        s.box(x, 1.0, -1.6, .14, 1.5, .12, "#EFE6D2")
    for x in (-1.2, .9):
        s.cyl(x, 0, -.95, .028, 2.7, "#F2B632", 8)
    s.box(0, 2.3, -.95, 7, .05, .05, "#F2B632")
    for x in (-2.6, -1.65, 1.5, 2.45):
        s.seats.append(contact.seat("vehicle", x, -1.05, top=.58, depth=.62))
        s.box(x, .0, -1.05, .7, .48, .6, "#3A3F55"); s.box(x, .48, -1.05, .75, .1, .62, "#C2454E"); s.box(x, .55, -1.38, .75, .75, .12, "#C2454E")
    s.sign(-.1, 2.7, -1.53, 2.0, .28, "LINE 12 · DOWNTOWN", "#16314F", "#FFD861")
    for sx in (-3.9, 3.9):
        s.box(sx, 0, 1.5, .2, 3.2, 6.5, "#EFE6D2")
    return s

def office():
    s = Set(**dict(INDOOR, ambsky=rgb("#C2C6D4")))
    room(s, "#D8D3C8", "#7F8AA3", w=11, back=-3.4, side=True)
    for x in (-3.6, -1.2, 1.2, 3.6):
        s.window(x, .9, -3.29, 2.0, 2.1, "#A8D6F4", "#5B6478", .8)
        for k in range(5):
            s.box(x - .8 + k * .4, .95, -3.27, .3, .35 + (k * 7 % 5) * .17, .01, "#6E8FBF", .7)
    for x, z in ((-3.2, -1.5), (3.2, -1.5), (-3.6, .6), (3.6, .6)):
        s.table(x, z, 1.5, .7, top="#E7D2AE", leg="#59606F")
        s.box(x, .73, z - .15, .62, .4, .05, "#262B3A"); s.box(x, .77, z - .115, .55, .32, .01, "#7FC8F8", 1)
        s.box(x, .72, z + .15, .5, .025, .18, "#3A4052"); s.cup(x + .55, .73, z, "#E9573F"); s.chair(x, z - .75, "#3E5C99")
    s.plant(-5.0, -2.8, 2.2); s.plant(5.0, -2.8, 2.2); s.plant(0, -3.0, 1.6)
    s.sign(0, 3.3, -3.27, 2.4, .42, "BRIGHTLINE AGENCY", "#24344F", "#FFFFFF", .5)
    s.table(1.55, -.9, .9, .55, top="#E7D2AE", leg="#59606F"); s.box(1.4, .73, -.9, .3, .05, .22, "#FFFFFF"); s.box(1.7, .73, -.85, .2, .02, .02, "#F2B632")
    for x in (-2.4, 2.4):
        for z in (-1.6, .6):
            s.box(x, 3.45, z, 1.6, .05, .3, "#FFF8E0", 1)
    return s

def restaurant():
    s = Set(**dict(INDOOR, suncol=rgb("#8F7048"), ambsky=rgb("#C4B2A8"), lights=[((0, 2.6, .3), rgb("#7A5230"))]))
    room(s, "#D97F5B", "#A96F48", w=11, back=-3.2)
    s.checker("#E9D7B8", "#B8603F", -5.5, 5.5, -3.2, 5, .65)
    for x in (-3.2, 0, 3.2):
        s.window(x, 1.0, -3.09, 1.9, 1.6, "#BFE4FA", "#6B3F2A", .85)
        s.ball(x - .4, 1.25, -3.05, .35, "#5AAE4A", .9, 8)
        s.box(x, 2.68, -3.0, 2.1, .2, .3, "#B33A3A")
    s.sign(0, 3.15, -3.06, 2.4, .42, "LE PETIT JARDIN", "#3B1F1A", "#FFE1A0")
    s.table(0, -.05, 1.3, .7, cloth="#E8ECF2"); s.cyl(0, .73, -.15, .035, .22, "#4C8C6A"); s.ball(0, 1.0, -.15, .055, "#E2476A")
    for x in (-.4, .4):
        s.cyl(x, .73, .05, .15, .012, "#FFFFFF", 16); s.cup(x * 1.35, .73, -.2, "#BFE3FF")
    for x, z in ((-2.7, -1.5), (2.7, -1.5), (-3.7, .7), (3.7, .7)):
        s.table(x, z, .9, .7, cloth="#C94343"); s.chair(x - .65, z, "#8A5A38"); s.chair(x + .65, z, "#8A5A38"); s.cup(x, .73, z)
    s.plant(-5, -2.6, 2.0); s.plant(5, -2.6, 2.0)
    for x in (-2.7, 2.7):
        s.steam(x, .86, -1.5, 3, x)
    return s

def alley():
    s = Set(**dict(NIGHT, rain=True, lights=[((-1.6, 2.6, -1.2), rgb("#D89A50")), ((2.0, 2.4, 2.0), rgb("#4C66C8"))]))
    s.floor("#3A3E52", -3, 3, -30, 12)
    for sx in (-1, 1):
        s.box(sx * 2.7, 0, -8, .6, 6, 26, "#7A4A48" if sx < 0 else "#5C4A66")
        for k in range(9):
            z = 2.5 - k * 2.0
            for y in (1.7, 3.5):
                s.box(sx * 2.38, y, z, .03, .9, .7, "#FFD27A" if (k + (sx > 0) + int(y)) % 3 == 0 else "#151C36", .9 if (k + (sx > 0) + int(y)) % 3 == 0 else 0)
    s.box(-2.3, 0, -.9, .12, 2.3, 1.0, "#2F6E62"); s.ball(-2.2, 2.55, -.9, .12, "#FFE0A0", e=1)
    for z, c in ((-3.2, "#3F6B4C"), (-4.6, "#44557A")):
        s.box(1.75, 0, z, 1.0, 1.1, 1.0, c); s.box(1.75, 1.1, z, 1.05, .1, 1.05, "#20242F")
    for x, z in ((-.7, -2.0), (.9, -6), (-.3, .8)):
        s.floor("#5A6CA8", x - .5, x + .5, z - .25, z + .25, .006)
    s.building(0, -21, 8, 7, "#2A3158", lit="#FFC96B", seed=5)
    return s

def street(night=True):
    s = Set(**(dict(NIGHT, rain=True, lights=[((-2.5, 3.2, -1.8), rgb("#E0A458")), ((2.8, 3.2, -1.8), rgb("#E0A458"))]) if night else {}))
    s.floor("#3C4154" if night else "#596072", -60, 60, -60, 30)
    s.floor("#6A6C80" if night else "#C9C1B4", -30, 30, -4.8, -2.3, .01); s.floor("#6A6C80" if night else "#C9C1B4", -30, 30, 2.4, 7, .01)
    for i in range(-18, 19):
        s.floor("#D8D8C8", i * 1.6, i * 1.6 + .8, .0, .12, .012)
    rnd = random.Random(11)
    cols = ["#4A4F7A", "#6A4B6E", "#3F5E74", "#7A5A50"] if night else ["#E8C98F", "#D98C6A", "#A9C79B", "#C9B5DE"]
    x = -20.0
    k = 0
    while x < 20:
        w = 3 + rnd.random() * 2
        s.building(x + w / 2, -4.8, w, 3.8 + rnd.random() * 3, cols[k % 4], lit="#FFD27A" if night else None, seed=k)
        x += w + .15; k += 1
    for x in (-6, -2.5, 2.8, 6.5):
        s.lamp(x, -2.6, night)
    s.sign(-4.0, 2.4, -4.74, 1.8, .4, "24H PHARMACY", "#0F3A33", "#7BFFC0", 1)
    s.sign(3.6, 2.6, -4.74, 1.6, .4, "NOODLES", "#3A0F22", "#FF8AB0", 1)
    s.car(-3.6, -1.35, "#F2C029", taxi=True)
    s.car(2.6, -1.35, "#F2C029", taxi=True)
    return s

def taxi():
    s = Set(**dict(NIGHT, suncol=rgb("#4A4C70"), ambsky=rgb("#7A7AA6"), tint=(.9, .88, 1.0), lights=[((0, 1.9, .9), rgb("#8A6A50"))]))
    s.floor("#252A40", -40, 40, -40, -1.4, -.4); s.floor("#1E1E2C", -1.6, 1.6, -1.4, 4)
    def outside():
        rnd = random.Random(3)
        for i in range(-8, 30):
            x = i * 2.6
            h = 2 + rnd.random() * 4
            s.box(x, -.4, -10, 2.1, h, 2, "#2B3263")
            for _ in range(9):
                s.box(x + rnd.uniform(-.8, .8), rnd.uniform(.3, h - .6), -8.95, .18, .25, .03, rnd.choice(["#FFD27A", "#8FD8FF", "#FF9AC0"]), 1)
            s.cyl(x + 1.2, -.4, -6, .04, 2.6, "#1C2030", 6); s.ball(x + 1.2, 2.25, -6, .13, "#FFE4A0", e=1)
    s.mover(outside, lambda t: (-((t * 9) % 26), 0, 0))
    s.box(0, 0, -.95, 3.2, .85, .3, "#3A3048"); s.box(0, .0, -.6, 2.7, .42, .55, "#59405A")
    s.box(0, 1.55, -.95, 3.4, .9, .2, "#2A2438")
    s.box(0, 1.56, -.82, 3.0, .05, .06, "#8A86A8"); s.box(0, .86, -.78, 3.0, .06, .08, "#8A86A8")
    for x in (-1.5, 0, 1.5):
        s.box(x, .8, -.95, .26, .9, .2, "#2A2438")
    for x in (-.55, .6):
        s.seats.append(contact.seat("vehicle", x, -.6, top=.42, depth=.55))
    for x in (-.8, .8):
        s.box(x, .42, -.78, .75, .5, .18, "#6E4C68")
    for sx in (-1.75, 1.75):
        s.box(sx, 0, .6, .25, 1.0, 3.2, "#3A3048")
    return s

def rooftop():
    s = Set(**dict(NIGHT, suncol=rgb("#5A66A0"), ambsky=rgb("#6873A8"), tint=(.85, .86, 1.0), lights=[((1.4, 1.6, .8), rgb("#7A5A48"))]))
    s.floor("#4C5068", -5, 5, -2.2, 8)
    s.box(0, 0, -2.2, 10, .75, .3, "#8A7A90"); s.box(0, .75, -2.2, 10.1, .08, .38, "#B3A3B8")
    for x in (-3.4, 3.2):
        s.box(x, 0, -1.4, .9, .8, .8, "#5E6680"); s.cyl(x, .8, -1.4, .28, .1, "#3A4052")
    rnd = random.Random(21)
    for row, z in ((0, -9), (1, -16), (2, -26)):
        x = -30.0
        while x < 30:
            w = 1.6 + rnd.random() * 2.4
            top = rnd.uniform(-2.5, 1.6 + row * 1.5)
            s.box(x + w / 2, -12, z, w, 12 + top, 2, ["#232A55", "#1D2449", "#171D3C"][row])
            for _ in range(int(14 * w / 2)):
                s.box(x + rnd.uniform(.2, w - .2), rnd.uniform(-4, top - .3), z + 1.02, .14, .2, .02, rnd.choice(["#FFD27A", "#FFD27A", "#8FD8FF", "#FF9AC0"]), 1)
            x += w + .3
    s.ball(-9, 9, -30, 1.2, "#FFF4C8", e=1)
    return s

def boardroom():
    s = Set(**dict(INDOOR, ambsky=rgb("#BCC4DA"), suncol=rgb("#77705E")))
    room(s, "#4B556E", "#3E4660", w=11, back=-4.6)
    for x in (-3.9, -1.3, 1.3, 3.9):
        s.window(x, .5, -4.49, 2.35, 2.7, "#B7DCF5", "#2A3148", .85)
        for k in range(6):
            s.box(x - .95 + k * .38, .55, -4.47, .28, .5 + (k * 5 % 7) * .16, .01, "#7C98C0", .75)
    s.box(0, .68, -1.55, 4.6, .09, 1.25, "#7A4630"); s.box(0, 0, -1.55, 3.6, .68, .5, "#4A2A1E")
    for x in (-1.9, -1.1, -.3, .5, 1.3):
        s.box(x, .775, -1.25, .26, .012, .18, "#FFFFFF"); s.cup(x + .25, .77, -1.4, "#BFE3FF")
    for x in (-2.2, -1.32, -.44, .44, 1.32, 2.2):
        s.chair(x, -2.45, "#222838")
    s.sign(0, 3.4, -4.47, 2.8, .4, "CALDER INDUSTRIES", "#161C2E", "#E9C46A", .7)
    s.plant(-5, -3.9, 2.2); s.plant(5, -3.9, 2.2)
    for x in (-1.6, 1.6):
        s.box(x, 3.5, -1.5, 1.8, .05, .3, "#FFF6DA", 1)
    return s

def elevator():
    s = Set(**dict(INDOOR, suncol=rgb("#5C5446"), lights=[((0, 2.6, .4), rgb("#9A7A50"))]))
    s.floor("#6A4A42", -1.8, 1.8, -1.2, 5)
    s.box(0, 0, -1.3, 3.6, 3.2, .1, "#B9A87E")
    s.box(-.95, .35, -1.23, 1.35, 2.2, .02, "#CFE6F2", .45)
    for x in (-1.66, -.24):
        s.box(x, .3, -1.2, .07, 2.32, .05, "#8A6F3A")
    for y in (.3, 2.57):
        s.box(-.95, y, -1.2, 1.5, .07, .05, "#8A6F3A")
    for x in (-1.35, -1.2):
        s.box(x, 1.3, -1.215, .03, 1.1, .005, "#FFFFFF", .9)
    s.box(.95, 0, -1.23, 1.3, 2.6, .03, "#8E8F99"); s.box(.95, 0, -1.2, .02, 2.6, .02, "#3A3A44")
    s.sign(.95, 2.85, -1.22, .7, .25, "▼ LOBBY", "#111111", "#FF9D4D", 1)
    s.box(0, .9, -1.2, 3.5, .06, .1, "#E0C27A")
    for sx in (-1.85, 1.85):
        s.box(sx, 0, .8, .1, 3.2, 4.2, "#A8966C")
    return s

def lobby():
    s = Set(**dict(sky_top=rgb("#4F94DC"), suncol=rgb("#8E7C5C")))
    s.floor("#D9D2C6", -12, 12, -3, 9); s.checker("#E6E0D4", "#CFC7BA", -6, 6, -3, 4, 1.0)
    for x in range(-6, 7):
        s.box(x * 1.15, 0, -2.6, .09, 3.6, .09, "#3A465E")
    for y in (0, 2.5, 3.55):
        s.box(0, y, -2.6, 14, .09, .09, "#3A465E")
    s.floor("#B9B2A8", -30, 30, -8, -3); s.floor("#596072", -30, 30, -14, -8)
    for k, x in enumerate(range(-16, 17, 5)):
        s.building(x, -15, 4.6, 5 + k % 3, ["#E8C98F", "#D98C6A", "#A9C79B", "#C9B5DE"][k % 4], seed=k)
    for x in (-4.5, 4.2):
        s.tree(x, -6)
    s.plant(-4.4, -1.8, 2.3); s.plant(4.4, -1.8, 2.3)
    return s

def tower():
    """Flashback: the company headquarters."""
    s = Set(sundir=(.6, .5, .6), suncol=rgb("#B08850"), ambsky=rgb("#B9A8B0"), sky_top=rgb("#D98A5A"), sky_bot=rgb("#FFE2B0"), fogcol=rgb("#FFE2B0"), tint=(1.0, .93, .82))
    s.floor("#B89A78", -40, 40, -40, 20)
    s.box(0, 0, -7, 4.2, 9, 3, "#C9A878")
    for r in range(10):
        for c in range(6):
            s.box(-1.6 + c * .64, 1.7 + r * .7, -5.48, .46, .46, .03, "#7FA9D6", .5)
    s.box(0, 0, -5.45, 1.2, 1.4, .05, "#5A3A2A")
    s.sign(0, 1.6, -5.4, 2.6, .34, "CALDER INDUSTRIES", "#2A1C14", "#E9C46A", .6)
    for x, c in ((-6, "#A98C74"), (6, "#9C8A80"), (-11, "#B39A80"), (11, "#A58670")):
        s.building(x, -9, 3.6, 5, c, seed=int(x) + 20)
    for x in (-3.4, 3.4):
        s.tree(x, -3.5, 1.1, "#C9822F")
    return s

def chair_prop(kind):
    """Chair mesh at the origin, used when a seated character has no seat in the set."""
    if kind not in _PROPS:
        s = Set(**INDOOR)
        s.chair(0, 0, "#8A5A38")
        _PROPS[kind] = s
    return _PROPS[kind]

_PROPS = {}

SETS = {
    "cafe": cafe, "cafe_night": lambda: cafe(True), "cafe_ext": cafe_ext, "cafe_ext_night": lambda: cafe_ext(True),
    "bedroom": bedroom, "bus": bus, "office": office, "restaurant": restaurant, "alley": alley,
    "street_night": street, "taxi": taxi, "rooftop": rooftop, "boardroom": boardroom, "elevator": elevator, "lobby": lobby, "tower": tower,
}

# ---------------------------------------------------------------- episode 002
def kitchen(night=False):
    env = dict(NIGHT, lights=[((0, 2.6, .4), rgb("#C98A4A"))], tint=(.93, .86, .9)) if night else dict(INDOOR, suncol=rgb("#8C7048"), tint=(1.0, .98, .96))
    s = Set(**env)
    room(s, "#F2C879" if not night else "#8A6E6A", "#C98A5A", w=9, back=-2.8)
    s.checker("#F1E3C8", "#6FB7A8", -4.5, 4.5, -2.8, 6, .7)
    s.window(0, 1.15, -2.69, 1.8, 1.4, "#1D2A55" if night else "#AEDFF7", "#FFFFFF", .8)
    for x, w in ((-2.7, 2.6), (2.5, 2.2)):
        s.box(x, 0, -2.45, w, .9, .6, "#2F8F83"); s.box(x, .9, -2.45, w + .1, .06, .66, "#F4E2C0")
        s.box(x, 1.75, -2.6, w, .8, .35, "#2F8F83")
    s.box(-3.0, .96, -2.4, .55, .06, .45, "#22222E"); s.cyl(-3.0, 1.02, -2.4, .18, .22, "#C9CED8"); s.steam(-3.0, 1.26, -2.4, 4)
    s.box(3.9, 0, -2.4, .8, 1.9, .65, "#F4F6FA"); s.box(3.55, .9, -2.06, .05, .6, .04, "#8A909C")
    s.sign(-1.55, 1.9, -2.67, .8, .5, "SOUP\nIS LIFE", "#FFF6DA", "#C0283C", .25)
    s.table(2.6, .3, 1.1, .75, cloth="#E5686F"); s.chair(1.8, .3); s.chair(3.4, .3); s.cup(2.6, .73, .3)
    s.plant(-4.0, -1.7, 1.5)
    return s

def garage():
    s = Set(**dict(NIGHT, suncol=rgb("#3A3A58"), ambsky=rgb("#666A96"), tint=(.86, .84, .98), lights=[((0, 2.3, -.4), rgb("#E8B058"))]))
    room(s, "#6A6478", "#54505F", w=8, back=-2.8)
    for y in (1.0, 1.7, 2.4):
        s.box(-2.9, y, -2.55, 1.6, .06, .4, "#8A5A38")
        for i in range(4):
            s.box(-3.5 + i * .4, y + .06, -2.55, .28, .22 + i % 2 * .12, .28, ["#C2543D", "#3A68B8", "#C99A2E"][i % 3])
    s.box(1.5, 1.3, -2.68, 1.5, 1.5, .06, "#3B3148")
    s.ball(1.5, 2.35, -2.55, .27, "#9AA3B8", 1.1); s.box(1.5, 2.06, -2.5, .12, .22, .1, "#F2A33A")
    s.box(1.5, 1.55, -2.6, 1.1, .16, .05, "#4A2F22"); s.ball(1.5, 1.63, -2.55, .15, "#F2C14E", .9)
    s.cyl(0, 2.6, -.4, .006, 1.0, "#222230", 6); s.ball(0, 2.58, -.4, .11, "#FFE9B0", e=1)
    s.box(3.1, 0, -1.9, 1.3, .7, .9, "#44557A")
    return s

def school_gate():
    s = Set(sundir=(.4, .75, .5), suncol=rgb("#8F7C58"), ambsky=rgb("#B4C0DA"), sky_top=rgb("#3F8FE0"), sky_bot=rgb("#D5EEFB"))
    s.floor("#596072", -40, 40, -40, 30); s.floor("#CFC7BA", -14, 14, -3.0, 6, .01)
    s.building(0, -8, 9, 5.2, "#D9704F", "#8C3F33", seed=4)
    s.sign(0, 3.9, -7.9, 4.2, .6, "WESTFIELD HIGH", "#1F3C6B", "#FFFFFF", .5)
    for x in (-3.4, 3.4):
        s.box(x, 0, -3.3, .6, 2.4, .6, "#E8C98F"); s.ball(x, 2.6, -3.3, .25, "#E9C46A")
    for i in range(9):
        for sx in (-1, 1):
            s.box(sx * (3.9 + i * .35), 0, -3.3, .05, 1.6, .05, "#2C3242")
    for x in (-6.5, 6.5):
        s.tree(x, -4.5, 1.2)
    s.car(-4.6, -2.1, "#15151F")
    for k, (cx, cy) in enumerate(((-6, 8), (5, 9))):
        s.cloud(cx, cy, -14, 1.2, seed=k)
    return s

def cafeteria():
    s = Set(**dict(INDOOR, ambsky=rgb("#C9C8D8"), suncol=rgb("#77684E")))
    room(s, "#F0D9A8", "#B7BFD0", w=12, back=-3.6)
    s.checker("#D9DEEA", "#9FB0CF", -6, 6, -3.6, 6, .8)
    for x in (-3.8, 0, 3.8):
        s.window(x, 1.2, -3.49, 2.4, 1.6, "#BFE4FA", "#3A68B8", .85)
    s.sign(0, 3.2, -3.46, 2.6, .42, "CAFETERIA", "#C2452F", "#FFFFFF", .4)
    s.box(-4.4, 0, -2.6, 2.4, .95, .7, "#C9CED8"); s.box(-4.4, .95, -2.6, 2.5, .08, .76, "#7A828F")
    for i, c in enumerate(("#E5484D", "#F2C14E", "#2FBF71")):
        s.box(-5.1 + i * .65, 1.03, -2.55, .45, .1, .4, c)
    for x, z in ((-2.9, -.9), (2.9, -.9), (-3.8, 1.1), (3.8, 1.1)):
        s.table(x, z, 1.5, .7, top="#E9573F" if x < 0 else "#3A68B8", leg="#59606F")
        s.chair(x - .95, z, "#59606F"); s.chair(x + .95, z, "#59606F"); s.cup(x, .73, z)
    return s

def living(night=False):
    env = dict(NIGHT, lights=[((-2.2, 2.0, -1.0), rgb("#D89A58")), ((2.0, 2.3, .8), rgb("#6A5A8A"))], tint=(.9, .85, .94)) if night else dict(INDOOR, suncol=rgb("#8C7450"))
    s = Set(**env)
    room(s, "#7FB0A0" if not night else "#546A78", "#A8704A", w=9, back=-2.8)
    s.floor("#B5455A", -2.2, 2.2, -1.4, 1.4, .006)
    s.box(3.1, 0, -2.66, 1.1, 2.35, .06, "#6B3F2A"); s.ball(2.72, 1.1, -2.58, .07, "#E9C46A")
    s.window(-.6, 1.1, -2.69, 1.6, 1.4, "#141C40" if night else "#AEDFF7", "#FFFFFF", .75)
    s.box(-2.8, 0, -1.9, 2.0, .42, .8, "#3E7BC4"); s.box(-2.8, .42, -2.22, 2.0, .6, .2, "#3E7BC4")
    for sx in (-1.0, 1.0):
        s.box(-2.8 + sx, 0, -1.9, .22, .62, .82, "#33679F")
    s.box(1.2, 0, -2.4, 1.0, .5, .45, "#59405A"); s.box(1.2, .5, -2.45, .95, .6, .1, "#22222E"); s.box(1.2, .55, -2.39, .85, .5, .01, "#7FC8F8", 1)
    s.table(2.2, .5, .8, .6, h=.5); s.cup(2.2, .5, .5, "#3FC1C9")
    s.cyl(-4.0, 0, -2.3, .03, 1.5, "#4A4A55"); s.cyl(-4.0, 1.5, -2.3, .28, .3, "#FFE3A0", 14, r2=.16, e=.9)
    s.plant(4.1, -2.1, 1.6)
    return s

def academy():
    s = Set(**dict(NIGHT, suncol=rgb("#4A3A50"), ambsky=rgb("#7A6A8E"), tint=(.92, .84, .9), lights=[((-1.8, 2.8, .2), rgb("#C95A48")), ((2.0, 2.8, .2), rgb("#5A78C8"))]))
    room(s, "#4A2F3C", "#33303F", w=11, back=-3.6)
    s.floor("#8E2F3A", -3.2, 3.2, -2.2, 2.2, .008); s.floor("#B9444F", -2.4, 2.4, -1.6, 1.6, .012)
    for x in (-4.2, 3.6, 4.6):
        s.cyl(x, 2.0, -1.8, .006, 1.6, "#222230", 6); s.cyl(x, .7, -1.8, .26, 1.3, "#C2452F", 14); s.cyl(x, 1.9, -1.8, .27, .1, "#22222E", 14)
    s.sign(0, 2.75, -3.46, 3.0, .55, "KANE ACADEMY", "#17111E", "#E9C46A", .8)
    for x in (-2.4, -1.2, 0, 1.2, 2.4):
        s.box(x, 1.5, -3.48, .8, .9, .03, "#2A2438"); s.ball(x, 1.95, -3.4, .14, "#E9C46A")
    return s

def arena():
    s = Set(**dict(INDOOR, ambsky=rgb("#A9A6C8"), suncol=rgb("#8A7A60"), lights=[((0, 3.4, .5), rgb("#8A7040")), ((-3, 3, -1), rgb("#4A5A9A"))]))
    room(s, "#2C2A52", "#C08A55", w=14, back=-5.0, h=8)
    s.floor("#2E63B8", -3.4, 3.4, -2.3, 2.3, .008); s.floor("#E9C46A", -2.9, 2.9, -1.9, 1.9, .011); s.floor("#3A78D0", -2.75, 2.75, -1.75, 1.75, .014)
    rnd = random.Random(31)
    for row in range(3):
        s.box(0, row * .45, -3.4 - row * .55, 13, .45, .55, "#4A3F6B")
        for i in range(24):
            x = -6 + i * .52 + rnd.uniform(-.1, .1)
            z, base, col_, ph = -3.4 - row * .55, (row + 1) * .45, rnd.choice(["#E5484D", "#F2C14E", "#2FBF71", "#3A9AD9", "#C86AD0", "#F4F3FF"]), rnd.uniform(0, 6)
            s.mover(lambda: (s.cyl(x, base, z, .17, .34, col_, 8, r2=.1), s.ball(x, base + .5, z, .15, "#EBD9CF", n=6)),
                    lambda t, ph=ph: (0, abs(math.sin(t * 4.5 + ph)) * .09, 0))
    s.sign(0, 3.2, -4.88, 4.0, .7, "SATURDAY SHOWDOWN", "#7A1F2E", "#FFD861", .8)
    for x in (-5.2, 5.2):
        s.box(x, 3.3, -4.6, .7, .3, .2, "#FFF6DA", 1)
    return s

def porch():
    s = Set(**dict(NIGHT, lights=[((-1.0, 2.6, -1.6), rgb("#E8A85C"))]))
    s.floor("#3C4154", -40, 40, -40, 30); s.floor("#6A6C80", -8, 8, -3.0, 4, .01)
    s.building(0, -3.2, 7, 4.4, "#5C4A66", lit="#FFD27A", seed=12, door=False)
    s.box(-1.3, 0, -3.1, 1.2, 2.3, .08, "#7A2F35"); s.ball(-1.3, 2.65, -3.0, .14, "#FFE9A8", e=1)
    s.sign(1.2, 2.4, -3.1, 2.2, .45, "KANE ACADEMY", "#17111E", "#E9C46A", .9)
    s.lamp(3.6, -1.8, True); s.tree(-4.6, -2.0)
    return s

def car_cabin():
    s = taxi()
    s.env.update(sky_top=rgb("#D98A5A"), sky_bot=rgb("#FFE2B0"), suncol=rgb("#8A6A48"), ambsky=rgb("#B9A0A8"), tint=(1.0, .93, .86))
    return s

SETS.update({"kitchen": kitchen, "kitchen_night": lambda: kitchen(True), "garage": garage, "school_gate": school_gate, "cafeteria": cafeteria,
             "living": living, "living_night": lambda: living(True), "academy": academy, "arena": arena, "porch": porch, "car_cabin": car_cabin})
