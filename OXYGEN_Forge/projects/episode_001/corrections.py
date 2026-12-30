"""Targeted fixes to the approved render, by shot id. Applied after the timeline is built; they never carry into later shots.
"cast": patch actors (x, z, action, vx)   "w": replace tags   "mouth": "quoted" or "none"   "tag_scale": smaller stacked tags"""
FIXES = {}
def fix(ids, why, **change):
    for i in ([ids] if isinstance(ids, int) else ids):
        entry = FIXES.setdefault(i, {"why": []})
        entry["why"].append(why)
        for k, v in change.items():
            if k == "cast":
                for c, patch in v.items():
                    entry.setdefault("cast", {}).setdefault(c, {}).update(patch)
            else:
                entry[k] = v

fix(8, "MC covers Maya", cast={"mc": {"x": -1.85}, "x1": {"x": -4.5}})
fix(48, "MC covers Maya", cast={"mc": {"x": -1.15}})
fix(54, "MC covers Maya", cast={"mc": {"x": -1.6}})
fix(56, "MC covers Maya", cast={"mc": {"x": -1.3}})
fix(60, "MC's raised hand covers Maya's face", cast={"mc": {"x": -.8, "action": "stand"}})
fix(61, "MC's raised hand covers Maya's face", cast={"mc": {"x": -1.15, "action": "stand"}})
fix(62, "MC covers Maya", cast={"mc": {"x": -1.6}, "x2": {"x": -4.5}})
fix(65, "MC covers Maya", cast={"mc": {"x": -1.1}})
fix([68, 69, 70, 71, 72], "lamp post crosses Mr. Minus's face", cast={"minus": {"z": -2.3}})
fix(87, "Hargrove walks through MC", cast={"hargrove": {"x": -2.3, "vx": .2}})
fix(88, "MC and Hargrove intersect", cast={"mc": {"x": -1.15}})
fix(92, "MC and Hargrove intersect", cast={"hargrove": {"x": .3}})
fix([98, 99, 100, 101, 102], "Hargrove, Dalton and MC intersect", cast={"hargrove": {"x": 1.55, "z": -.6}, "dalton": {"x": .4}, "priya": {"x": -1.8}})
fix(130, "Jess runs through the old man", cast={"oldman": {"x": 3.1}})
fix([13, 33, 214], "net-worth tags cover faces", tag_scale=.62)
fix(129, "tag showed Jess as minus $40M; her number only flashes red", w={"jess": "red:40004500"})
fix([46, 202], "mouth keeps moving during narration", mouth="quoted")
fix([49, 99, 101, 102, 104, 138], "mouth moves while only the narrator speaks", mouth="none")
fix(147, "portrait cuts off the father's head")
fix(152, "debt chart fell while the voice says debt is drowning him")

def apply(shots, quote_spans, fps):
    for i, f in FIXES.items():
        s = shots[i]
        if "cast" in f:
            s["cast"] = {c: dict(a) for c, a in s["cast"].items()}
            for c, patch in f["cast"].items():
                s["cast"][c].update(patch)
        for k in ("w", "tag_scale"):
            if k in f:
                s[k] = f[k]
        if "mouth" in f:
            s["mouth"] = [] if f["mouth"] == "none" else [[round(a * fps), round(b * fps)] for a, b in quote_spans
                                                          if b * fps > s["f0"] and a * fps < s["f1"]]

# Props attached to hands (quality pass)
fix([1, 2, 6, 7, 8, 65], "offered cup was missing from the hand", cast={"maya": {"prop": "cup"}})

fix([242, 243], "seated director head overlapped Maya", cast={"maya": {"x": -.7}})
