"""Hair library. spec["hair"] = {"style", "color", "volume"}; "none" draws nothing (main character)."""
import math
STYLES = ("none", "bald", "short", "long", "straight", "wavy", "curly", "spiky", "ponytail", "bun", "elderly")
LINE = "#24105C"

def draw_hair(c, spec, head, ry, back):
    h = spec.get("hair", {})
    style, col, vol = h.get("style", "none"), h.get("color", "#5A2D1E"), h.get("volume", 1.0)
    if style in ("none", "bald"):
        return
    cx, cy = head
    r = ry * 1.04
    at = lambda deg, k=1.0: (cx + math.cos(math.radians(deg)) * r * k * 1.02, cy - math.sin(math.radians(deg)) * r * k)
    if back:
        if style in ("long", "straight", "wavy"):
            wav = 12 if style == "wavy" else 0
            side = lambda s: [(cx + s * (r * 1.14 * vol + wav * math.sin(i * 1.9)), cy + i * r * .27) for i in range(7)]
            c.poly([at(150, 1.05), *side(-1), *side(1)[::-1], at(30, 1.05)], col, LINE)
        elif style == "ponytail":
            c.limb([at(35, 1.0), (cx + r * 1.45, cy - r * .2), (cx + r * 1.25, cy + r * .95)], 46 * vol, col, LINE)
        elif style == "bun":
            c.oval(cx, cy - r * 1.18, r * .42 * vol, r * .36 * vol, col, LINE)
        return
    if style == "curly":
        for d in range(5, 181, 22):
            c.oval(*at(d, 1.02), r * .24 * vol, r * .24 * vol, col, LINE)
        for d in range(30, 160, 24):
            c.oval(*at(d, .82), r * .2, r * .2, col)
        return
    if style == "elderly":
        for s in (-1, 1):
            for dy in (-.25, .05, .32):
                c.oval(cx + s * r * .98, cy + dy * r, r * .2 * vol, r * .2 * vol, col, LINE)
        return
    top = [at(d, 1.06 + .03 * vol) for d in range(8, 173, 8)]
    if style == "spiky":
        top = [at(d, 1.38 * vol if i % 2 else 1.04) for i, d in enumerate(range(8, 173, 11))]
    fringe = [at(168, .9), (cx - r * .5, cy - r * .52), (cx + r * .05, cy - r * .68), (cx + r * .55, cy - r * .45), at(12, .9)]
    c.poly(top + fringe, col, LINE)
    c.stroke([at(125, .9), at(95, .93)], 7, "#FFFFFF" if style == "straight" else LINE)
