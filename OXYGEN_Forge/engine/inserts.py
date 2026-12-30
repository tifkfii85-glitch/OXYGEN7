"""Full-screen 2D motion-graphic inserts (like the reference's watch/phone/calendar cut-ins) and overlays."""
import math, random, re
import skia
from engine import chars
from engine.cast import CAST
from engine.chars import col, fill, line, path, smooth, shape, oval, hand, INK

W, H = 1280, 720
END_LINES = (("Whose number would YOU check first?", 58, "#FFFFFF", .1), ("Comment below.", 52, "#7BFFC0", 1.0), ("Part 2 if this hits 100K likes.", 48, "#FFD861", 1.9))
_FACE = {}

def font(size, name="Poppins"):
    if name not in _FACE:
        _FACE[name] = skia.Typeface(name, skia.FontStyle.Bold())
    return skia.Font(_FACE[name], size)

def text(cv, s, x, y, size, color="#1B1150", anchor="m", outline=None, ow=8, maxw=None):
    f = font(size)
    w = f.measureText(s)
    if maxw and w > maxw:
        f.setSize(size * maxw / w); w = maxw
    x -= {"m": w / 2, "l": 0, "r": w}[anchor]
    if outline:
        cv.drawString(s, x, y, f, line(outline, ow))
    cv.drawString(s, x, y, f, fill(color))
    return w

def rrect(cv, x, y, w, h, r, color, ow=6, outline=INK):
    rect = skia.Rect.MakeXYWH(x, y, w, h)
    cv.drawRoundRect(rect, r, r, fill(color))
    if ow:
        cv.drawRoundRect(rect, r, r, line(outline, ow))

def ease(p):
    p = max(0, min(1, p)); return 1 - (1 - p) ** 3

def pop(p):
    p = max(0, min(1, p)); return 1 + 2.2 * (p - 1) ** 3 + 1.2 * (p - 1) ** 2

def backdrop(cv, c, t):
    cv.drawRect(skia.Rect.MakeWH(W, H), skia.Paint(Shader=skia.GradientShader.MakeRadial((W * .45, H * .4), W * .75, [col(c, 1.3), col(c), col(c, .7)], [0, .55, 1])))
    rnd = random.Random(c)
    for _ in range(14):
        x, y, r = rnd.uniform(0, W), rnd.uniform(0, H), rnd.uniform(18, 70)
        oval(cv, x + math.sin(t * .7 + r) * 18, y - t * (6 + r / 6), r, r, fill("#FFFFFF", 1, 22))

def sleeve_hand(cv, x, y, ang, sleeve, shape_="hold", scale=3.2, flip=1, edge=None):
    """Arm entering from off-screen ending in the cartoon glove."""
    a = math.radians(ang)
    sx, sy = x - math.cos(a) * 700, y - math.sin(a) * 700
    chars.tube(cv, [(sx, sy), (x, y)], 44 * scale, sleeve, 9 * scale * .7, edge)
    cv.drawLine(x - math.cos(a) * 46, y - math.sin(a) * 46, x, y, line(edge or sleeve, 52 * scale, 1.0 if edge else .72))
    cv.save(); cv.translate(x, y); cv.scale(scale * .8, scale * .8); hand(cv, (0, 0), ang, shape_, flip); cv.restore()

def phone(cv, x, y, w=360, h=640):
    rrect(cv, x, y, w, h, 48, "#1B1B33", 9)
    rrect(cv, x + 16, y + 16, w - 32, h - 32, 34, "#F3F1FF", 0)
    rrect(cv, x + w / 2 - 55, y + 24, 110, 24, 12, "#1B1B33", 0)

def terminal(cv, t, again):
    backdrop(cv, "#8E3B46" if t > .45 else "#3C5C8C", t)
    rrect(cv, 420, 120, 420, 560, 40, "#343B52")
    screen = "#C92A3E" if t > .45 else "#BFE8D8"
    rrect(cv, 460, 160, 340, 230, 20, screen)
    if t > .45:
        k = pop((t - .45) / .25)
        cv.save(); cv.translate(630, 270); cv.scale(k, k)
        text(cv, "DECLINED", 0, 10, 66, "#FFFFFF"); text(cv, "AGAIN" if again else "insufficient funds", 0, 64, 30, "#FFE1E1")
        cv.restore()
    else:
        text(cv, "PROCESSING" + "." * (int(t * 8) % 4), 630, 290, 38, "#1C4A3E")
    for r in range(4):
        for c in range(3):
            rrect(cv, 480 + c * 106, 420 + r * 62, 86, 44, 12, "#E8E9F5" if r < 3 else ["#E5484D", "#F2C14E", "#3DBE7B"][c], 4)
    y = 200 - ease(t / .3) * 60
    cv.save(); cv.translate(940, y + 130); cv.rotate(-10 + math.sin(t * 20) * (2 if t > .45 else 0))
    rrect(cv, -170, -105, 340, 210, 22, "#20223A"); rrect(cv, -140, -60, 66, 48, 8, "#F2C14E", 3); text(cv, "PLATINUM-ISH", 0, 65, 30, "#E9E9FF")
    cv.restore()
    sleeve_hand(cv, 1080, y + 190, 200, "#3D4152", "hold", 2.6, -1)

def paper(cv, x, y, w, h, color="#FFFDF4"):
    cv.drawRect(skia.Rect.MakeXYWH(x + 16, y + 18, w, h), fill("#000000", 1, 60))
    rrect(cv, x, y, w, h, 14, color)

def bars(cv, label, v0, v1, p, x, color):
    hh = 330 * (v0 + (v1 - v0) * ease(p)) / 45e6
    rrect(cv, x - 80, 560 - hh, 160, hh, 14, color)
    text(cv, label, x, 620, 44, "#FFFFFF", outline=INK)
    text(cv, f"${(v0 + (v1 - v0) * ease(p)) / 1e6:.0f}M", x, 535 - hh, 52, "#FFFFFF", outline=INK, ow=10)

def cupshape(cv, note=False, t=0):
    shape(cv, path([(-150, -200), (150, -200), (112, 210), (-112, 210)]), chars.shaded("#F7F3EA", -150, 150), 9)
    rrect(cv, -172, -240, 344, 52, 20, "#FFFFFF", 9)
    shape(cv, path([(-140, -90), (140, -90), (122, 100), (-122, 100)]), chars.shaded("#C58B5A", -140, 140), 8)
    if note:
        for i, (ln, size) in enumerate((("COME BACK", 46), ("AT CLOSE.", 46), ("TELL NO ONE", 40))):
            p = max(0, min(1, (t - .1 - i * .38) / .4))
            if p > 0:
                cv.save(); cv.clipRect(skia.Rect.MakeLTRB(-140, -90, -140 + 280 * p, 100))
                text(cv, ln, 0, -30 + i * 56, size, "#1A1340"); cv.restore()

def draw_insert(cv, kind, t, dur):
    """t = seconds since insert start."""
    z = 1 + .05 * t / max(dur, .1)
    cv.save(); cv.translate(W / 2, H / 2); cv.scale(z, z); cv.translate(-W / 2, -H / 2)
    cv.drawRect(skia.Rect.MakeLTRB(-50, -50, W + 50, H + 50), fill("#2B2350"))
    if kind in ("declined", "declined2"):
        terminal(cv, t, kind == "declined2")
    elif kind == "formula":
        backdrop(cv, "#2F6F8F", t)
        for i, (s, c) in enumerate((("WHAT YOU OWN", "#2FBF71"), ("−", None), ("WHAT YOU OWE", "#E5484D"), ("=", None), ("NET WORTH", "#F2B632"))):
            k = pop((t - i * .42) / .35)
            if t < i * .42:
                continue
            y = 130 + i * 122
            cv.save(); cv.translate(640, y); cv.scale(k, k)
            if c:
                rrect(cv, -320, -52, 640, 104, 34, c, 8); text(cv, s, 0, 22, 60, "#FFFFFF", outline=INK)
            else:
                text(cv, s, 0, 32, 100, "#FFFFFF", outline=INK, ow=12)
            cv.restore()
    elif kind.startswith("rules"):
        n = int(kind[-1])
        title = ["", "IT'S REAL.", "IT UPDATES LIVE.", "IT NEVER LIES.", "FOCUSING COSTS YOU."][n]
        backdrop(cv, ["", "#2E8C7E", "#3A68B8", "#7E57A8", "#B5364A"][n], t)
        k = pop(t / .35)
        cv.save(); cv.translate(640, 360); cv.scale(k, k); cv.rotate(-2)
        paper(cv, -450, -200, 900, 400)
        text(cv, f"RULE {n}", 0, -55, 100, "#C0283C"); text(cv, title, 0, 90, 80, "#1B1150", maxw=820)
        cv.restore()
    elif kind == "question":
        backdrop(cv, "#2C2A6B", t)
        for i, x in enumerate((420, 640, 860)):
            k = 1 + .14 * math.sin(t * 7 - i * .9)
            cv.save(); cv.translate(x, 420); cv.scale(k, k); text(cv, "?", 0, 0, 280, "#FFD861", outline=INK, ow=16); cv.restore()
        text(cv, "REMEMBER THIS", 640, 610, 56, "#FFFFFF", outline=INK)
    elif kind == "bignumber":
        backdrop(cv, "#B57A14", t)
        for i in range(24):
            a = i * math.pi / 12 + t * .25
            cv.drawPath(path([(640, 360), (640 + 900 * math.cos(a), 360 + 900 * math.sin(a)), (640 + 900 * math.cos(a + .11), 360 + 900 * math.sin(a + .11))]), fill("#FFF1B0", 1, 38))
        v = int(4812000000 * ease(t / min(2.2, dur * .7)))
        text(cv, "MAYA", 640, 230, 70, "#FFFFFF", outline=INK)
        text(cv, f"${v:,}", 640, 420, 140, "#FFE066", outline=INK, ow=20, maxw=1160)
        text(cv, "NET WORTH", 640, 530, 50, "#FFFFFF", outline=INK)
    elif kind in ("cupfall", "cupsmash"):
        backdrop(cv, "#4F7C74", t)
        cv.drawRect(skia.Rect.MakeLTRB(-50, 560, W + 50, H + 50), fill("#9A6A45"))
        cv.drawLine(-50, 560, W + 50, 560, line(INK, 7))
        if kind == "cupfall":
            p = min(1, t / dur)
            cv.save(); cv.translate(640, 130 + 330 * p * p); cv.rotate(20 + 130 * p); cv.scale(.72, .72); cupshape(cv); cv.restore()
            for k in range(3):
                cv.drawLine(520 + k * 110, 40, 520 + k * 110, 40 + 200 * p, line("#FFFFFF", 9))
            sleeve_hand(cv, 870, 150, 195, "#E65F8E", "open", 2.2, -1)
        else:
            s = ease(t / .35)
            oval(cv, 640, 600, 120 + 260 * s, 28 + 40 * s, fill("#6B3F22"))
            rnd = random.Random(4)
            for i in range(11):
                a = -math.pi * (i + .5) / 11
                d = 90 + rnd.uniform(60, 330) * s
                x, y = 640 + math.cos(a) * d, 590 + math.sin(a) * d * .55 * (1 - ease((t - .35) / .5) * .9)
                cv.save(); cv.translate(x, y); cv.rotate(rnd.uniform(-180, 180) * s)
                shape(cv, path([(-34, -20), (30, -30), (14, 34)]), fill("#F7F3EA"), 6); cv.restore()
            k = pop(t / .25)
            cv.save(); cv.translate(640, 220); cv.rotate(-6); cv.scale(k, k); text(cv, "CRASH!", 0, 0, 160, "#FFFFFF", outline=INK, ow=22); cv.restore()
    elif kind == "cup_note":
        backdrop(cv, "#A9653F", t)
        cv.save(); cv.translate(590, 390); cv.rotate(-4); cv.scale(1.25, 1.25); cupshape(cv, True, t); cv.restore()
        sleeve_hand(cv, 930, 470, 195, "#E65F8E", "hold", 3.0, -1)
    elif kind == "carkeys":
        backdrop(cv, "#C9832B", t)
        cv.save(); cv.translate(620, 330); cv.rotate(math.sin(t * 6) * 12)
        oval(cv, 0, 0, 70, 70, fill("#C9CFDA", 1, 0), 22, "#C9CFDA")
        rrect(cv, -75, 70, 150, 230, 50, "#F2C029", 9); shape(cv, path([(-32, 130), (32, 130), (24, 200), (0, 228), (-24, 200)]), fill("#111111"), 5)
        text(cv, "V12", 0, 268, 40, "#111111"); cv.restore()
        sleeve_hand(cv, 500, 300, 8, "#1F6F8B", "hold", 2.8)
        text(cv, "BRAND NEW!", 960, 180, 64, "#FFFFFF", outline=INK)
    elif kind == "layoffs":
        backdrop(cv, "#5B6478", t)
        paper(cv, 370, 60, 540, 640)
        text(cv, "LAYOFF LIST", 640, 160, 62, "#C0283C")
        for i, n in enumerate(("M. Turner", "R. Okafor", "Priya", "D. Klein", "S. Moreno")):
            y = 260 + i * 82
            if n == "Priya":
                cv.drawRect(skia.Rect.MakeXYWH(420, y - 50, 440 * ease((t - .15) / .5), 68), fill("#FFE066"))
            text(cv, f"{i + 1}.  {n}", 440, y, 48, "#1B1150", "l")
    elif kind == "hospital":
        backdrop(cv, "#3F8F97", t)
        paper(cv, 320, 70, 640, 600)
        rrect(cv, 370, 110, 90, 90, 18, "#E5484D"); cv.drawRect(skia.Rect.MakeXYWH(403, 128, 24, 54), fill("#FFFFFF")); cv.drawRect(skia.Rect.MakeXYWH(388, 143, 54, 24), fill("#FFFFFF"))
        text(cv, "ST. ANNE'S HOSPITAL", 690, 170, 34)
        for i in range(4):
            cv.drawLine(380, 260 + i * 52, 900 - (i % 2) * 90, 260 + i * 52, line("#B8B4D0", 14))
        text(cv, "BALANCE DUE", 640, 540, 50)
        pts = [(330 + i * 6.2, 610 + (-55 if (i + int(t * 40)) % 30 == 0 else 30 if (i + int(t * 40)) % 30 == 1 else 0)) for i in range(100)]
        cv.drawPath(path(pts, False), line("#2FBF71", 7))
    elif kind == "contract":
        backdrop(cv, "#2E7D5B", t)
        paper(cv, 370, 40, 540, 660)
        text(cv, "SERVICE CONTRACT", 640, 130, 42)
        for i in range(6):
            cv.drawLine(430, 190 + i * 46, 850 - (i % 3) * 60, 190 + i * 46, line("#B8B4D0", 13))
        text(cv, "FULL RATE", 640, 510, 60, "#2E7D5B")
        cv.drawLine(440, 620, 840, 620, line(INK, 5))
        p = ease(t / (dur * .7))
        sig = [(450 + 370 * i / 60 * p, 590 + math.sin(i * p * .55) * 26 * (1 - i / 80)) for i in range(61)]
        cv.drawPath(path(sig, False), line("#1A3FB0", 7))
        sleeve_hand(cv, sig[-1][0] + 120, sig[-1][1] + 60, 215, "#6B4F3A", "hold", 2.3, -1)
        cv.drawLine(sig[-1][0], sig[-1][1], sig[-1][0] + 140, sig[-1][1] - 70, line("#1A1A2E", 18))
    elif kind == "phone_v":
        backdrop(cv, "#B0476A", t)
        cv.save(); cv.translate(math.sin(t * 60) * 7 * (t < .7), 0)
        phone(cv, 460, 40)
        k = pop(t / .3)
        cv.save(); cv.translate(640, 300); cv.scale(k, k)
        rrect(cv, -150, -90, 300, 180, 30, "#FFFFFF", 6); oval(cv, -100, -45, 24, 24, fill("#E5484D"))
        text(cv, "new message", 30, -36, 26, "#6A6690"); text(cv, "V", 0, 68, 110, "#1B1150")
        cv.restore(); cv.restore()
        sleeve_hand(cv, 420, 590, -18, "#C8324B", "hold", 2.7)
    elif kind == "envelope":
        backdrop(cv, "#6B8F4E", t)
        x = 260 + 260 * ease(t / .6)
        cv.save(); cv.translate(x + 120, 360)
        shape(cv, path([(-200, -125), (200, -125), (200, 125), (-200, 125)]), fill("#EFD9A8"), 9)
        for i in range(3):
            rrect(cv, -170 + i * 18, -185 - i * 14 - 40 * ease((t - .5) / .4), 270, 80, 8, "#7FCB8F", 5)
        shape(cv, path([(-200, -125), (200, -125), (200, 125), (-200, 125)]), fill("#EFD9A8"), 9)
        cv.drawPath(path([(-200, -125), (0, 25), (200, -125)], False), line(INK, 7)); cv.restore()
        sleeve_hand(cv, x - 150, 420, -8, "#4F7A52", "hold", 2.6)
        sleeve_hand(cv, 1040 - 30 * ease(t / .5), 400, 188, "#C8324B", "open", 2.6, -1)
    elif kind == "soup":
        backdrop(cv, "#8A5A3A", t)
        cv.drawRect(skia.Rect.MakeLTRB(-50, 470, W + 50, H + 50), fill("#C98A52")); cv.drawLine(-50, 470, W + 50, 470, line(INK, 7))
        x = 500 + 90 * ease(t / .7)
        for i in range(3):
            sx = x - 70 + i * 70
            cv.drawPath(chars.smooth_arc((sx, 330), (sx + 45 * math.sin(t * 3 + i), 250), (sx, 170)), line("#FFFFFF", 14))
        shape(cv, smooth([(x - 180, 360), (x + 180, 360), (x + 120, 530), (x - 120, 530)]), chars.shaded("#3F7C9C", x - 180, x + 180), 8)
        oval(cv, x, 362, 172, 42, fill("#E8743B"), 8)
        shape(cv, path([(x + 250, 520), (x + 470, 520), (x + 360, 370)]), fill("#E9C58A"), 8)
        cv.drawLine(x + 292, 488, x + 428, 488, line("#5AAE4A", 22)); cv.drawLine(x + 312, 462, x + 408, 462, line("#E5484D", 16))
        sleeve_hand(cv, x - 210, 470, -14, "#E65F8E", "hold", 2.7)
    elif kind == "quote":
        backdrop(cv, "#5E4A86", t)
        for i, ln in enumerate(("“Money is a tool.", "Don't let it become", "a personality.”")):
            p = ease((t - i * .35) / .4)
            text(cv, ln, 640, 270 + i * 110 + 30 * (1 - p), 84, "#FFFFFF" if p > 0 else "#5E4A86", outline=INK if p > 0 else None, ow=12)
        text(cv, "— Dad", 900, 620, 50, "#FFD861")
    elif kind == "memorial":
        backdrop(cv, "#6E5A48", t)
        rrect(cv, 410, 80, 460, 540, 20, "#C9A24C", 10); rrect(cv, 445, 115, 390, 470, 8, "#E9DCC3", 6)
        cv.save(); cv.translate(640, 640); cv.clipRect(skia.Rect.MakeLTRB(-195, -525, 195, -55)); cv.translate(0, 8); cv.scale(.78, .78)
        chars.draw(cv, CAST["father"], dict(t=0.3 + t * .3, action="stand", expr="warm", turn=0)); cv.restore()
        cv.drawLine(780, 90, 865, 175, line("#14141E", 46))
    elif kind == "frozen":
        backdrop(cv, "#4C8FBF", t)
        rrect(cv, 340, 190, 600, 340, 36, "#E9F7FF", 9)
        text(cv, "CALDER TRUST", 640, 270, 46); text(cv, "$4,812,000,000", 640, 385, 78, "#8A6A10")
        k = pop((t - .25) / .3)
        if t > .25:
            cv.save(); cv.translate(640, 470); cv.rotate(-9); cv.scale(k, k); rrect(cv, -170, -48, 340, 96, 14, "#1B6FB0", 7); text(cv, "FROZEN", 0, 24, 66, "#FFFFFF"); cv.restore()
        for i in range(16):
            x = 350 + i * 39
            shape(cv, path([(x, 530), (x + 26, 530), (x + 13, 560 + (i * 29 % 60) * ease(t / .8))]), fill("#CFEFFF"), 4)
        text(cv, "VOTE: TOMORROW 9:00 AM", 640, 130, 44, "#FFFFFF", outline=INK)
    elif kind == "debt":
        backdrop(cv, "#3B2747", t)
        text(cv, "VOSS HOLDINGS", 640, 110, 58, "#FFFFFF", outline=INK)
        for i in range(5):
            cv.drawLine(180, 200 + i * 95, 1100, 200 + i * 95, line("#6A5A80", 3))
        pts = [(190, 640), (330, 610), (460, 620), (590, 530), (720, 510), (850, 400), (960, 350), (1080, 230)]
        n = max(2, int(2 + ease(t / (dur * .8)) * 6))
        cv.drawPath(path(pts[:n], False), line(INK, 26)); cv.drawPath(path(pts[:n], False), line("#FF4D6A", 14))
        text(cv, "DEBT UP", 330, 250, 56, "#FF8095", outline=INK)
    elif kind == "bribe":
        backdrop(cv, "#453A52", t)
        sleeve_hand(cv, 380, 370, 0, "#1B1B28", "hold", 3.0)
        sleeve_hand(cv, 900, 400, 180, "#3D4152", "open", 3.0, -1)
        for i in range(4):
            rrect(cv, 500 + i * 10, 330 - i * 26, 250, 100, 8, "#7FCB8F", 6); text(cv, "$", 625 + i * 10, 400 - i * 26, 56, "#1F5E36")
        text(cv, "+$50,000", 640, 160, 90, "#6BFF9E", outline=INK, ow=16)
    elif kind == "live":
        backdrop(cv, "#1F3A66", t)
        rnd = random.Random(2)
        for i in range(18):
            x, y = 190 + (i % 6) * 180, 170 + (i // 6) * 190
            v = rnd.randint(2, 900) * 1000 + int(t * 4 + i) % 3 * 500
            hot = i == 9 and t > .6
            rrect(cv, x - 80, y - 45, 160, 90, 22, "#F2B632" if hot else "#24476F", 5)
            text(cv, f"${v + (3000000 if hot else 0):,}", x, y + 12, 30, "#FFFFFF", maxw=145)
        text(cv, "EVERY NUMBER MOVES LIVE", 640, 660, 50, "#7BFFC0", outline=INK)
    elif kind == "cash500":
        backdrop(cv, "#33405F", t)
        cv.drawPath(smooth([(-60, 520), (400, 430), (900, 430), (1340, 520), (1340, 800), (-60, 800)]), fill("#1E2338"))
        for i in range(5):
            p = ease((t - i * .08) / .3)
            cv.save(); cv.translate(520 + i * 55, 520 - 300 * (1 - p)); cv.rotate(-20 + i * 9)
            rrect(cv, -140, -65, 280, 130, 10, "#7FCB8F", 6); text(cv, "$100", 0, 22, 62, "#1F5E36"); cv.restore()
        sleeve_hand(cv, 860, 330 + 90 * ease(t / .3), 145, CAST["mc"]["top"], "open", 2.8, -1, edge=CAST["mc"]["trim"])
    elif kind == "clock900" or kind == "hale11":
        backdrop(cv, "#7A5236", t)
        big = kind == "clock900"
        cx = 640 if big else 360
        oval(cv, cx, 360, 260, 260, fill("#B5763C"), 10); oval(cv, cx, 360, 225, 225, fill("#FFFDF4"), 8)
        for i, n in enumerate(range(1, 13)):
            a = math.radians(n * 30 - 90)
            text(cv, str(n), cx + 185 * math.cos(a), 360 + 185 * math.sin(a) + 14, 40)
        hr, mn = (9, 0) if big else (8, 58)
        for ang, ln, w_ in (((hr % 12 + mn / 60) * 30, 110, 20), (mn * 6, 165, 13), (t * 6 * 6 if big else t * 60, 180, 5)):
            a = math.radians(ang - 90)
            cv.drawLine(cx, 360, cx + ln * math.cos(a), 360 + ln * math.sin(a), line("#1B1150" if w_ > 5 else "#E5484D", w_))
        oval(cv, cx, 360, 18, 18, fill("#E5484D"), 5)
        if not big:
            text(cv, "8:58 AM", 930, 240, 72, "#FFFFFF", outline=INK)
            text(cv, "MR. HALE", 930, 370, 56, "#FFD861", outline=INK)
            text(cv, "$11,000,000", 930, 470, 80, "#6BFF9E", outline=INK, ow=14)
    elif kind == "briefcase":
        backdrop(cv, "#51607F", t)
        rrect(cv, 540, 140, 200, 100, 34, "#8D97AE", 10); rrect(cv, 340, 210, 600, 390, 34, "#C9D0DE", 10)
        cv.drawLine(340, 320, 940, 320, line(INK, 7))
        for x in (440, 790):
            rrect(cv, x, 296, 60, 52, 10, "#F2C14E", 6)
        cv.drawLine(420 + t * 400, 230, 340 + t * 400, 580, line("#FFFFFF", 26))
        sleeve_hand(cv, 640, 150, 90, "#C8324B", "fist", 2.4)
    elif kind == "swap":
        backdrop(cv, "#2A3355", t)
        text(cv, "SAME SECOND.  SAME AMOUNT.", 640, 100, 52, "#FFFFFF", outline=INK)
        bars(cv, "HALE", 11e6, 14e6, (t - .2) / .7, 380, "#2FBF71")
        bars(cv, "JESS", 40e6, 37e6, (t - .2) / .7, 900, "#E5484D")
        cv.drawLine(540, 380, 740, 380, line("#FFD861", 18)); shape(cv, path([(540, 340), (470, 380), (540, 420)]), fill("#FFD861"), 6)
        text(cv, "$3,000,000", 640, 340, 40, "#FFD861", outline=INK)
    elif kind == "paid":
        backdrop(cv, "#2E8C6A", t)
        paper(cv, 340, 80, 600, 580)
        text(cv, "ST. ANNE'S HOSPITAL", 640, 170, 40); text(cv, "Patient: Priya's mom", 640, 250, 36, "#6A6690")
        for i in range(3):
            cv.drawLine(400, 310 + i * 50, 880 - i * 70, 310 + i * 50, line("#B8B4D0", 13))
        if t > .5:
            k = pop((t - .5) / .25)
            cv.save(); cv.translate(640, 520); cv.rotate(-12); cv.scale(k, k)
            rrect(cv, -250, -68, 500, 136, 18, "#FFFDF4", 14, "#1F9D55"); text(cv, "PAID IN FULL", 0, 24, 66, "#1F9D55"); cv.restore()
    elif kind.startswith("mirror"):
        backdrop(cv, "#8B6F4A", t)
        rrect(cv, 290, -20, 700, 760, 30, "#D6ECF7", 22, "#8A6F3A")
        for x in (360, 420):
            cv.drawLine(x, 640, x + 190, 40, line("#FFFFFF", 22))
        cv.save(); cv.translate(640, 1080); cv.scale(1.42, 1.42)
        chars.draw(cv, CAST["mc"], dict(t=2 + t, action="stand", expr="surprised" if kind != "mirror_num" else "warm", turn=0)); cv.restore()
        if kind == "mirror_change" and int(t * 14) % 2:
            text(cv, "-$??,???", 640, 160, 100, "#FF6B7A", outline=INK, ow=16)
        elif kind == "mirror_num":
            k = pop(t / .35)
            cv.save(); cv.translate(640, 165); cv.scale(k, k); text(cv, "-$18,420", 0, 0, 120, "#FF5A6E", outline=INK, ow=20); cv.restore()
        else:
            k = 1 + .1 * math.sin(t * 8)
            cv.save(); cv.translate(640, 160); cv.scale(k, k); text(cv, "? ? ?", 0, 0, 110, "#FFD861", outline=INK, ow=18); cv.restore()
    elif kind == "endcard":
        backdrop(cv, "#141238", t)
        for i, (ln, size, c, at) in enumerate(END_LINES):
            if t > at:
                text(cv, ln, 640, 240 + i * 140 + 24 * (1 - ease((t - at) / .4)), size, c, outline=INK, ow=12, maxw=1180)
    elif kind.startswith("e2_"):
        story(cv, kind[3:], t)
    else:
        raise ValueError(f"unknown insert {kind}")
    cv.restore()

# ---------------------------------------------------------------- overlays
def money(v):
    return f"{'+' if v > 0 else '-' if v < 0 else ''}${abs(int(v)):,}"

def label_half_width(spec):
    if isinstance(spec, str) and spec.startswith("red:"):
        spec = spec[4:]
    if spec in ("???", "inf"):
        return 90
    v = float(spec[1] if isinstance(spec, (tuple, list)) else spec)
    big = max(abs(v), abs(float(spec[0])) if isinstance(spec, (tuple, list)) else 0) >= 1e9
    return font(56 if big else 46).measureText(money(v if not big else max(abs(v), 91e9 if abs(v) > 1e10 else 4.8e9))) / 2 + 30

def label(cv, spec, x, y, age, scale=1.0):
    """Floating net-worth tag above a head. spec: str number, (from,to), '???', 'inf'."""
    bobbing = math.sin(age * 3) * 4
    k = pop(age / .28) * scale
    red = isinstance(spec, str) and spec.startswith("red:")
    if red:
        spec = spec[4:]
    if isinstance(spec, (tuple, list)):
        a, b = float(spec[0]), float(spec[1])
        v = a + (b - a) * ease((age - .15) / .9)
        s, ref = money(v), v
        k *= 1 + .08 * max(0, math.sin(age * 16)) * (age < 1.1)
    elif spec == "???":
        s, ref = "? ? ?", None
        k *= 1 + .12 * math.sin(age * 7)
    elif spec == "inf":
        s, ref = "∞", None
        k *= 1.5 + .06 * math.sin(age * 4)
    else:
        ref = float(spec); s = money(ref)
    color = "#FFD84A" if ref is None or abs(ref) >= 1e8 else "#5CFF8F" if ref > 0 else "#FF5468"
    if spec == "inf":
        color = "#FFFFFF"
    if red:
        color = "#FF5468"
    size = 104 if spec == "inf" else 46 if ref is None or abs(ref) < 1e9 else 56
    f = font(size, "DejaVu Sans" if spec == "inf" else "Poppins")
    w = f.measureText(s)
    cv.save(); cv.translate(x, y + bobbing); cv.scale(k, k)
    glow = fill(color, 1, 120); glow.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 14))
    cv.drawRoundRect(skia.Rect.MakeXYWH(-w / 2 - 26, -size - 6, w + 52, size + 30), 26, 26, glow)
    rrect(cv, -w / 2 - 20, -size, w + 40, size + 18, 22, "#1B1244", 5, color)
    cv.drawString(s, -w / 2, -2, f, fill(color))
    cv.drawPath(path([(-12, 20), (12, 20), (0, 36)]), fill(color))
    cv.restore()

def caption(cv, s, age):
    k = ease(age / .25)
    f = font(36)
    w = f.measureText(s)
    x = -w - 60 + (w + 104) * k
    rrect(cv, x - 20, 618, w + 40, 62, 16, "#FFFDF4", 5)
    cv.drawString(s, x, 661, f, fill("#1B1150"))

# ---------------------------------------------------------------- episode 002
def flying(cv, item, x, y, k, t):
    cv.save(); cv.translate(x, y); cv.scale(k, k)
    if item == "sheet":
        w = math.sin(t * 7) * 30
        cv.scale(.5, .5)
        shape(cv, smooth([(-190, -80 + w), (0, -130 - w), (190, -70 + w), (160, 110 - w), (0, 70 + w), (-170, 120 - w)]), fill("#BFE3FF"), 8)
    elif item == "cat":
        cv.drawPath(path([(70, 0), (120, -30), (112, -90)], False), line("#E8873A", 26))
        oval(cv, 0, 0, 82, 54, fill("#F29A4A"), 8); oval(cv, -74, -38, 46, 40, fill("#F29A4A"), 8)
        for sx in (-104, -54):
            shape(cv, path([(sx - 16, -64), (sx + 4, -102), (sx + 20, -66)]), fill("#F29A4A"), 7)
        for ex in (-90, -62):
            oval(cv, ex, -42, 7, 9, fill("#260A68"))
    elif item == "drop":
        shape(cv, smooth([(0, -30), (20, 4), (0, 26), (-20, 4)]), fill("#F2913D"), 5)
    elif item == "books":
        cv.rotate(t * 260)
        for i, c in enumerate(("#3F6FB0", "#C2452F", "#2FBF71")):
            rrect(cv, -60, -52 + i * 34, 120, 30, 6, c, 6)
    else:
        cv.rotate(t * 420 if item not in ("bowl",) else math.sin(t * 9) * 8)
        chars.held(cv, item, (-30, 20), 0)
    cv.restore()

def story(cv, what, t):
    k = pop(t / .3)
    if what == "title":
        backdrop(cv, "#3A1F5C", t)
        cv.save(); cv.translate(640, 320); cv.scale(k, k)
        text(cv, "YOUR \"WEAK\" DAD", 0, -40, 96, "#FFD861", outline=INK, ow=18)
        text(cv, "trained you for 10 years", 0, 70, 58, "#FFFFFF", outline=INK, ow=12); cv.restore()
    elif what in ("rule1", "rule2", "rule3"):
        n = int(what[-1])
        backdrop(cv, ["", "#2E8C7E", "#3A68B8", "#B5364A"][n], t)
        cv.save(); cv.translate(640, 360); cv.scale(k, k); cv.rotate(-2)
        paper(cv, -470, -200, 940, 400)
        text(cv, f"RULE {n}", 0, -55, 100, "#C0283C")
        text(cv, ["", "NEVER HIT FIRST.", "WALK AWAY WHEN YOU CAN.", "NEVER FIGHT FOR A CAMERA."][n], 0, 90, 66, "#1B1150", maxw=860)
        cv.restore()
    elif what == "mask":
        backdrop(cv, "#2B2F45", t)
        rrect(cv, 250, 60, 780, 600, 30, "#3B3148", 10)
        shape(cv, smooth([(500, 170), (640, 120), (780, 170), (760, 360), (640, 440), (520, 360)]), chars.shaded("#9AA3B8", 500, 780), 10)
        for sx in (-1, 1):
            shape(cv, smooth([(640 + sx * 30, 260), (640 + sx * 112, 232), (640 + sx * 84, 300)]), fill("#20182E"), 7)
        shape(cv, path([(612, 320), (668, 320), (640, 420)]), fill("#F2A33A"), 8)
        rrect(cv, 320, 500, 640, 90, 24, "#4A2F22", 9); rrect(cv, 560, 480, 160, 130, 30, "#F2C14E", 9)
        text(cv, "GRAY HERON", 640, 645, 42, "#FFD861", outline=INK)
    elif what == "phones":
        backdrop(cv, "#4B2F6F", t)
        for i, x in enumerate((140, 460, 780)):
            if t < i * .25:
                continue
            cv.save(); cv.translate(x + 180, 380); cv.rotate((-7, 2, 8)[i]); cv.scale(pop((t - i * .25) / .3), pop((t - i * .25) / .3))
            phone(cv, -140, -260, 280, 520)
            text(cv, "APRON DAD", 0, -40, 40, "#C0283C"); text(cv, "GETS DESTROYED", 0, 10, 28, "#1B1150")
            shape(cv, path([(-30, 60), (40, 100), (-30, 140)]), fill("#E5484D"), 6)
            cv.restore()
    elif what == "views":
        backdrop(cv, "#1F3C6B", t)
        v = int(2_000_000 * ease(t / 1.3))
        cv.save(); cv.translate(640, 330); cv.scale(k, k)
        text(cv, f"{v:,}", 0, 0, 150, "#7BFFC0", outline=INK, ow=20); text(cv, "VIEWS", 0, 110, 70, "#FFFFFF", outline=INK, ow=12); cv.restore()
    elif what == "ring":
        backdrop(cv, "#27305C", t)
        cv.save(); cv.translate(640, 360); cv.rotate(math.sin(t * 38) * 4)
        phone(cv, -170, -310, 340, 620); text(cv, "UNKNOWN", 0, -90, 46, "#1B1150"); text(cv, "incoming call", 0, -30, 30, "#5A5480")
        oval(cv, -60, 170, 48, 48, fill("#E5484D"), 6); oval(cv, 60, 170, 48, 48, fill("#2FBF71"), 6); cv.restore()
    elif what == "pull":
        backdrop(cv, "#201B33", t)
        rrect(cv, 390, 40, 500, 700, 18, "#7A2F35", 12); rrect(cv, 790, 360, 40, 120, 18, "#E9C46A", 7)
        text(cv, "KANE ACADEMY", 640, 170, 54, "#E9C46A", outline=INK)
        cv.save(); cv.translate(640, 380); cv.scale(k, k); rrect(cv, -130, -66, 260, 132, 16, "#FFFDF4", 9); text(cv, "PULL", 0, 30, 84, "#1B1150"); cv.restore()
    elif what == "mugfall":
        backdrop(cv, "#4A3A5C", t)
        y = 90 + min(1, (t / 1.0) ** 2) * 500
        cv.save(); cv.translate(640, y); cv.rotate(t * 260); cv.scale(2.6, 2.6); chars.held(cv, "mug", (-30, 24), 0); cv.restore()
    elif what == "mugsmash":
        backdrop(cv, "#5C2F4A", t)
        rnd = random.Random(9)
        for _ in range(22):
            a, r = rnd.uniform(math.pi, 2 * math.pi), rnd.uniform(90, 420)
            p = ease(t / .45)
            cv.save(); cv.translate(640 + math.cos(a) * r * p, 560 + math.sin(a) * r * p * .7 + 200 * max(0, t - .35) ** 2); cv.rotate(rnd.uniform(0, 360) + t * 90)
            shape(cv, path([(-24, -16), (26, -8), (4, 24)]), fill("#3FC1C9"), 6); cv.restore()
    elif what == "glue":
        backdrop(cv, "#3B2F52", t)
        cv.save(); cv.translate(640, 440); cv.scale(3.4 * (1 + .02 * t), 3.4 * (1 + .02 * t)); chars.held(cv, "mug_glued", (-30, 0), 0); cv.restore()
        sleeve_hand(cv, 500, 440, 10, "#6FA8C9", "hold", 2.4)
    elif what == "nine":
        backdrop(cv, "#232048", t)
        for i in range(9):
            lit = i < 2 and t > i * .2
            rrect(cv, 420, 620 - i * 68, 440, 54, 14, "#7BFFC0" if lit else "#4A4578", 6)
            text(cv, f"LEVEL {i + 1}", 640, 660 - i * 68, 32, "#1B1150" if lit else "#C9C6F0")
        text(cv, "DAD QUIT HERE", 1060, 565, 36, "#FFD861", outline=INK)
    elif what in ("knock1", "knock2"):
        backdrop(cv, "#17132E", t)
        rrect(cv, 440, 40, 400, 700, 14, "#6B3F2A", 12); oval(cv, 790, 400, 20, 20, fill("#E9C46A"), 6)
        text(cv, "KNOCK", 640 + math.sin(t * 60) * 8 * max(0, 1 - t * 3), 330, 110 if what == "knock1" else 140, "#FFFFFF", outline=INK, ow=18)
    else:
        raise ValueError(f"unknown insert e2_{what}")
