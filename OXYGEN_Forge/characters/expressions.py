"""Face: 14 expressions + mouth visemes. Eyes come from the approved base character."""
from character import eye
# brow inner dy, brow outer dy, brow lift, eye open, mouth
EXPRESSIONS = {
    "neutral": (0, 0, 0, 1, "small"), "happy": (-2, 0, 6, 1, "smile"), "sad": (-11, 6, 0, .85, "frown"),
    "angry": (12, -7, -4, .8, "frown"), "scared": (-13, 3, 10, 1.1, "wavy"), "surprised": (-4, -4, 15, 1.18, "o"),
    "confused": (-8, 4, 2, .9, "side"), "thinking": (0, 0, 2, .7, "side"), "laughing": (-2, 0, 10, 0, "open"),
    "crying": (-13, 8, 0, .5, "wavy"), "shocked": (-6, -6, 22, 1.25, "gape"), "suspicious": (9, -2, -5, .5, "side"),
    "excited": (-3, -3, 14, 1.12, "open"), "tired": (-3, 5, -6, .38, "small")}
VISEMES = {"A": (18, 16), "E": (23, 8), "O": (12, 15), "U": (9, 9), "M": (16, 2), "F": (18, 5)}
SHAPES = {"small": [(-13, 0), (0, 5), (13, 0)], "smile": [(-24, -4), (-12, 8), (0, 11), (12, 8), (24, -4)],
          "frown": [(-17, 8), (0, 0), (17, 8)], "wavy": [(-20, 5), (-10, 0), (0, 5), (10, 0), (20, 5)],
          "side": [(-8, 5), (8, 4), (19, -2)]}

def draw_face(c, st, expression, viseme="rest", blink=False, turn=0.0):
    bi, bo, lift, open_, mouth = EXPRESSIONS[expression]
    fx = turn * 48
    for s in (-1, 1):
        sx = 1 - max(0, s * turn) * .35
        ex, ey = fx + s * 43 * (1 - abs(turn) * .2), 10
        o = 0 if blink else open_
        if o < .15:
            curve = -9 if expression == "laughing" else 5
            c.stroke([(ex - 17 * sx, ey), (ex, ey + curve), (ex + 17 * sx, ey)], 8, st.eye_color)
        else:
            eye(c, ex, ey, st, o, sx)
        top = ey - st.eye_size * st.eye_shape * max(o, .5) - 18 - lift
        if expression in ("confused", "suspicious") and s > 0:
            top -= 11
        c.stroke([(ex - s * 22 * sx, top + bi), (ex, top + (bi + bo) / 2 - st.brow_shape), (ex + s * 22 * sx, top + bo)],
                 st.brow_thickness, st.brow_color)
        if expression == "crying":
            c.oval(ex, ey + 38, 8, 14, "#7FD0FF", st.line, 3)
    my = 62
    if viseme in VISEMES:
        w, h = VISEMES[viseme]
        c.oval(fx, my + 5, w, h, "#3A1050", st.line)
        if h > 10:
            c.oval(fx, my + 5 + h * .45, w * .55, h * .3, "#E0607A")
    elif mouth in ("o", "gape", "open"):
        w, h = {"o": (10, 14), "gape": (17, 24), "open": (22, 17)}[mouth]
        c.oval(fx, my + 8, w, h, "#3A1050", st.line)
    else:
        c.stroke([(fx + x, my + y) for x, y in SHAPES[mouth]], 6, st.line)
