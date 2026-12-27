"""Stage 09 checks. Returns (errors, warnings)."""
import json, math, subprocess
from PIL import Image, ImageStat

def plan(frames, direction, cast):
    errors, warnings = [], []
    ids = list(direction["actors"])
    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            if math.dist(direction["actors"][a]["pos"][:2], direction["actors"][b]["pos"][:2]) < .55:
                errors.append(f"characters {a} and {b} intersect")
    for s in direction.get("speech", []):
        fs = [f for f in frames if s["start"] <= f["t"] < s["end"]]
        if fs and not any(f["actors"][s["who"]]["viseme"] != "rest" for f in fs):
            warnings.append(f"no mouth movement for {s['who']} at {s['start']}s")
    return errors, warnings

def outputs(frames, rdir, final, duration, fps):
    errors, warnings = [], []
    seen = {}
    for f in frames:
        if f["src"] != f["i"]:
            continue
        p = f"{rdir}/{f['i']:05d}.png"
        try:
            im = Image.open(p).convert("L"); im.load()
            if ImageStat.Stat(im).mean[0] < 12:
                errors.append(f"black frame {f['i']}")
            for cid, (x, y) in json.load(open(p[:-3] + "json"))["anchors"].items():
                seen.setdefault((f["shot"], cid), []).append(0 <= x <= 1 and -.15 <= y <= 1)
        except Exception as e:
            errors.append(f"bad frame {f['i']}: {e}")
    for (shot, cid), v in seen.items():
        if not any(v):
            warnings.append(f"{cid} is out of view in shot '{shot}' (check it is intended)")
    r = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", final],
                                  capture_output=True, text=True, check=True).stdout)
    kinds = {s["codec_type"] for s in r["streams"]}
    if kinds != {"video", "audio"}:
        errors.append(f"final video streams are {kinds}")
    if abs(float(r["format"]["duration"]) - duration) > 2 / fps + .1:
        errors.append(f"duration {r['format']['duration']} != {duration}")
    return errors, warnings
