"""Parametric 2.5D character generator built on the approved base character (RGBA sprites)."""
import math, os, sys
from PIL import Image
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "base_character"))
from character import Canvas, Style, shade, hand, eye, soft_head  # approved design, unchanged
from .hair import draw_hair
from .expressions import EXPRESSIONS, VISEMES, draw_face

# head radius (y), leg length, torso length, limb width multiplier, hunch
AGES = {"child": (92, 100, 105, .85, 0), "teen": (100, 160, 145, .9, 0), "young_adult": (108, 205, 170, .95, 0),
        "adult": (108, 210, 185, 1.0, 0), "elderly": (105, 175, 170, .95, 22)}
BUILD = {"slim": .86, "average": 1.0, "heavy": 1.25}
W, H, FOOT, UNIT = 800, 900, 850, 760  # sprite canvas, feet line, rig units == height_m 1.9

def age_group(age):
    return "child" if age < 13 else "teen" if age < 20 else "young_adult" if age < 30 else "adult" if age < 60 else "elderly"

def _pt(p, ang, length, side):
    a = math.radians(ang)
    return (p[0] + side * math.sin(a) * length, p[1] + math.cos(a) * length)

def draw_character(spec, pose, expression="neutral", viseme="rest", blink=False, turn=0.0, ss=2):
    """pose = {"arm_l": (shoulder_deg, elbow_deg), "arm_r":..., "leg_l": (hip, knee), "leg_r":...,
    "bob": px, "tilt": px, "hands": (l, r), "prop": (side, name)}; angles are measured from straight down."""
    ry, leg, torso, thin, hunch = AGES[age_group(spec["age"])]
    bw = BUILD[spec.get("body_type", "average")]
    skin = spec.get("skin_color", "#EAF5F8")
    st = Style(skin=skin, skin_shade="#%02X%02X%02X" % shade(skin, .91))
    cloth = spec["clothes"]
    top, bottom = cloth["top_color"], cloth.get("bottom_color", "#25204A")
    dark = shade(top, .72)
    L = st.line
    im = Image.new("RGBA", (W * ss, H * ss), (0, 0, 0, 0))
    c = Canvas(im, W / 2 * ss, 0, ss)
    bob = pose.get("bob", 0)
    hip_y = FOOT - leg - 18 + bob
    sh_y = hip_y - torso
    head_c = (pose.get("tilt", 0) + turn * 8, sh_y - ry * .93 + hunch)
    sw, hw = 74 * bw * thin, 62 * bw * thin
    draw_hair(c, spec, head_c, ry, back=True)
    kind = cloth.get("bottom", "pants")
    for side, key in ((-1, "leg_l"), (1, "leg_r")):
        hip, knee = pose.get(key, (3, 0))
        h = (side * hw * .48, hip_y)
        k = _pt(h, hip, leg * .5, side)
        a = _pt(k, hip - knee, leg * .5, side)
        bare = kind in ("shorts", "skirt", "dress")
        c.limb([h, k, a], 34 * thin * bw, st.skin if bare else bottom, L)
        if kind == "shorts":
            c.limb([h, k], 42 * thin * bw, bottom, L)
        c.oval(a[0] + side * 8 + turn * 10, a[1] + 6, 34 * thin, 19 * thin, cloth.get("shoe_color", "#F4F3FF"), L)
    c.limb([(head_c[0] * .4, sh_y - 20), (0, sh_y + 8)], 38 * thin, st.skin_shade, L)
    long_top = 26 if cloth.get("top") in ("coat", "jacket") else 0
    if cloth.get("top") == "coat":
        long_top = leg * .42
    c.poly([(-38, sh_y - 6), (-sw, sh_y + 12), (-sw - 6, sh_y + torso * .3), (-hw, hip_y + long_top),
            (hw, hip_y + long_top), (sw + 6, sh_y + torso * .3), (sw, sh_y + 12), (38, sh_y - 6), (0, sh_y + 14)], top, L)
    if kind in ("skirt", "dress"):
        c.poly([(-hw, hip_y - 14), (hw, hip_y - 14), (hw * 1.5, hip_y + leg * .42), (-hw * 1.5, hip_y + leg * .42)],
               top if kind == "dress" else bottom, L)
    style = cloth.get("top", "tshirt")
    if style == "hoodie":
        c.stroke([(-36, sh_y + torso * .62), (36, sh_y + torso * .62)], 5, dark)
        for s in (-1, 1):
            c.limb([(s * 15, sh_y + 16), (s * 19, sh_y + 72)], 6, cloth.get("accent", "#4FE3F5"), L)
    elif style in ("shirt", "jacket", "coat", "uniform"):
        c.stroke([(0, sh_y + 16), (0, hip_y - 8)], 4, L)
        for s in (-1, 1):
            c.poly([(s * 34, sh_y - 8), (s * 6, sh_y + 30), (0, sh_y + 10)], cloth.get("accent", "#FFFFFF"), L)
    if "apron" in spec.get("accessories", []):
        ap = cloth.get("accent", "#2F6B57")
        for s in (-1, 1):
            c.stroke([(s * 26, sh_y + 2), (s * 36, sh_y + torso * .42)], 9, ap)
        c.poly([(-42, sh_y + torso * .4), (42, sh_y + torso * .4), (hw * .95, hip_y + leg * .3), (-hw * .95, hip_y + leg * .3)], ap, L)
        c.oval(22, sh_y + torso * .55, 12, 7, "#FFF4C2", L)
    anchors = {}
    for side, key, hi in ((-1, "arm_l", 0), (1, "arm_r", 1)):
        sa, ea = pose.get(key, (14, 6))
        s0 = (side * (sw - 12), sh_y + 24)
        length = torso * .56 + 18
        el = _pt(s0, sa, length, side)
        wr = _pt(el, sa + ea, length * .92, side)
        sleeveless = style in ("tshirt", "dress")
        c.limb([s0, el, wr], 36 * thin * bw, st.skin if sleeveless else top, L)
        if sleeveless:
            c.limb([s0, (s0[0] + (el[0] - s0[0]) * .65, s0[1] + (el[1] - s0[1]) * .65)], 42 * thin * bw, top, L)
        else:
            c.limb([(wr[0] + (el[0] - wr[0]) * .16, wr[1] + (el[1] - wr[1]) * .16), wr], 39 * thin, dark, L)
        screen = math.degrees(math.atan2(wr[1] - el[1], wr[0] - el[0]))
        hand(c, wr, screen, st, pose.get("hands", ("relaxed", "relaxed"))[hi], side)
        anchors["hand_l" if side < 0 else "hand_r"] = wr
    prop = pose.get("prop")
    if prop:
        from props.held import draw_prop
        draw_prop(c, prop[1], anchors["hand_l" if prop[0] == "l" else "hand_r"])
    k = ry / 114
    hc = Canvas(im, (W / 2 + head_c[0]) * ss, head_c[1] * ss, ss * k)
    soft_head(hc, 0, 0, st)
    draw_face(hc, st, expression, viseme, blink, turn)
    draw_hair(c, spec, head_c, ry, back=False)
    if "glasses" in spec.get("accessories", []):
        for s in (-1, 1):
            hc.oval(s * 43 + turn * 48, 10, 30, 32, None, L, 6)
        hc.stroke([(-13 + turn * 48, 4), (13 + turn * 48, 4)], 6, L)
    return im.resize((W, H), Image.LANCZOS)
