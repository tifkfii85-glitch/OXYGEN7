"""Stage 08: floating numbers above heads, freeze-frame and flash, optional burnt subtitles."""
import json, os
from PIL import Image, ImageDraw, ImageEnhance, ImageFont

COLORS = {"gold": "#FFD23F", "green": "#4CE06E", "red": "#FF4D5E", "white": "#FFFFFF"}

def _text(d, xy, s, size, color):
    d.text(xy, s, font=ImageFont.load_default(size=size), fill=color, anchor="mm", stroke_width=max(2, size // 10), stroke_fill="#24105C")

def composite(frames, direction, cues, src, dst, burn_subtitles=False):
    os.makedirs(dst, exist_ok=True)
    for f in frames:
        s, t = f["src"], f["t"]
        im = Image.open(f"{src}/{s:05d}.png").convert("RGB")
        anchors = json.load(open(f"{src}/{s:05d}.json"))["anchors"]
        W, H = im.size
        if f["i"] != s:  # frozen
            im = ImageEnhance.Color(im).enhance(.45)
            flash = max(0, 1 - (f["i"] - s) / 6)
            im = Image.blend(im, Image.new("RGB", im.size, "white"), flash * .7)
        d = ImageDraw.Draw(im)
        for o in direction.get("overlays", []):
            if o["start"] <= t < o["end"]:
                x, y = anchors[o["over"]]
                pop = min(1, (t - o["start"]) / .2)
                size = int(H * .085 * (.5 + .5 * pop))
                half = d.textlength(o["text"], font=ImageFont.load_default(size=size)) / 2 + 8
                _text(d, (min(max(x * W, half), W - half), max(size, y * H - H * .07)), o["text"], size, COLORS[o["color"]])
        if burn_subtitles:
            for c in cues:
                if c["start"] <= t < c["end"]:
                    _text(d, (W / 2, H * .92), c["text"], int(H * .042), "#FFFFFF")
        im.save(f"{dst}/{f['i']:05d}.png", compress_level=1)
