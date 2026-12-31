"""The film: every shot is anchored to words of the real SRT. Coordinates are metres on the set floor.

Actor string: "id x y expr [pose|left/right] [flags]"   flags: t=turn  apron  item=bowl  back  walk=vx  sit  to=x (walk target)
Camera: "kind:focus[+focus]" kind = wide full med close xclose high low two   move: push pull left right still"""
import re
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
SRT = ROOT / "Weak_Dad_final_voiceover_v2.srt"
VOICE = ROOT / "Weak_Dad_final_voiceover_v2 (1).mp3"
FPS = 30

SHOTS = []
def S(at, set_, cam, move, *actors, **kw):
    SHOTS.append(dict(at=at, set=set_, cam=cam, move=move, actors=list(actors), **kw))

HERO = "mc -.45 .2 {e} hold apron item=bowl"
# ---- cold open (the fight that pays off later)
S("A fist explodes", "arena", "med:victor+mc", "push", "mc -.45 .2 calm hold apron item=bowl", "victor .98 .1 angry punch/guard t=-.6 lean=-.1", sfx="whoosh", shake=1, flash=1)
S("toward your face", "arena", "xclose:mc", "push", "mc -.45 .2 calm hold apron item=bowl", "victor .8 -.05 angry punch/guard t=-.6 lean=-.15", sfx="whoosh", shake=1)
S("You're not even", "arena", "close:mc", "push", "mc -.45 .2 calm hold apron item=bowl t=-.15", sfx="")
S("watching it", "arena", "high:mc", "left", "mc -.45 .2 focus hold apron item=bowl", "victor .95 .1 surprised punch/guard t=-.6")
S("You're staring at", "arena", "med:mc", "push", "mc -.45 .2 focus hold apron item=bowl tilt=6")
S("a soup bowl", "arena", "insert:mc", "push", "mc -.45 .2 focus hold apron item=bowl tilt=6", sfx="ding")
S("in your hand", "arena", "close:mc", "push", "mc -.45 .2 warm hold apron item=bowl tilt=-5")
S("wearing a ridiculous", "arena", "wide:mc", "pull", "mc -.45 .2 calm hold apron item=bowl", "gary -1.9 .9 calm behind t=.3", "x0 1.9 1.3 joy face t=-.3", "x1 2.6 1.1 shock cheer t=-.3", sfx="pop")
S("pink apron", "arena", "low:mc", "push", "mc -.45 .2 smirk hold apron item=bowl", "x0 1.2 1.5 joy face t=-.3", sfx="giggle")
S("The fist misses", "arena", "two:mc+victor", "push", "mc -1.3 .25 calm hold apron item=bowl lean=-.2", "victor .3 .05 angry punch/guard t=-.8 lean=-.2", sfx="whoosh", shake=1)
S("The bowl doesn't", "arena", "insert:mc", "push", "mc -1.3 .25 calm hold apron item=bowl lean=-.1", sfx="chime")
S("spill", "arena", "close:mc", "push", "mc -1.3 .25 smirk hold apron item=bowl")
S("Look", "arena", "close:victor", "push", "victor .55 .1 surprised guard t=-.35", say="victor", sfx="")
S("Don't move yet", "arena", "med:gary", "push", "gary -1.6 .3 calm rest/point t=.35 ", say="gary")
# ---- who dad is
S("Your dad looks", "living", "wide:gary", "push", "gary -.1 .2 warm behind", sfx="soft")
S("like the weakest", "living", "med:gary", "push", "gary -.1 .2 fear chest/chin t=.1", sfx="")
S("He cries at", "living", "close:gary", "push", "gary -.1 .2 cry chest/face tilt=8", sfx="drip")
S("dog commercials", "living", "high:gary", "pull", "gary -.1 .2 cry face/face", sfx="")
S("apologizes to", "living", "full:gary", "right", "gary 1.0 1.2 sad chest/offer t=.5 lean=.1", sfx="")
S("furniture", "living", "close:gary", "push", "gary 1.0 1.2 sad chest t=.4 tilt=10")
S("and wears a pink", "kitchen", "full:gary", "pull", "gary 0 .3 happy hips", sfx="sparkle")
S("One", "kitchen", "close:gary", "push", "gary 0 .3 calm chin/rest", say="gary", sfx="tick")
S("two", "kitchen", "xclose:gary", "push", "gary 0 .3 focus chin/rest", say="gary", sfx="tick")
S("breathe", "kitchen", "med:gary", "pull", "gary 0 .3 joy chest/chest", say="gary", sfx="breath")
S("What you don't", "kitchen", "low:gary", "push", "gary 0 .3 focus behind", sfx="low")
S("is that Gary", "kitchen", "close:gary", "push", "gary 0 .3 smirk behind t=-.15")
S("training you for", "kitchen", "two:mc+gary", "push", "mc -.65 .2 doubt hold item=bowl t=.3", "gary .65 .15 focus behind t=-.3", sfx="rewind", cap="10 YEARS OF TRAINING")
# ---- back to the noise
S("Around you", "arena", "wide:mc", "right", "mc -.3 .2 calm hold apron item=bowl", "gary -1.8 .7 calm behind t=.3", "x0 1.5 1.2 shock cheer t=-.3", "x1 2.3 .9 joy cheer t=-.3", "x2 -2.6 1.3 shock face t=.3", "x3 .8 1.7 happy cheer", sfx="crowd")
S("everyone is screaming", "arena", "med:x0+x1", "push", "x0 1.5 1.2 shock cheer t=-.2", "x1 2.3 .9 joy cheer t=-.2", "x4 .7 1.6 shock face", sfx="crowd")
S("Your dad looks at", "arena", "med:gary", "push", "gary -1.8 .7 focus behind t=.45")
S("the bowl like", "arena", "insert:mc", "push", "mc -.3 .2 focus hold apron item=bowl", sfx="low")
S("the only thing", "arena", "close:gary", "push", "gary -1.8 .7 warm chin/rest t=.45")
S("that matters", "arena", "two:gary+mc", "pull", "mc -.3 .2 focus hold apron item=bowl", "gary -1.5 .5 warm behind t=.35")
# ---- training
S("It starts in", "kitchen", "wide:mc+gary", "right", "mc -.7 .2 doubt hold item=bowl t=.2", "gary .8 .2 happy hips t=-.3", cap="10 YEARS EARLIER", sfx="rewind")
S("with soup", "kitchen", "insert:mc", "push", "mc -.7 .2 doubt hold item=bowl", sfx="ding")
S("eggs", "kitchen", "med:gary", "push", "gary .8 .2 happy raise/offer t=-.2 item=egg", sfx="pop")
S("fitted sheets", "kitchen", "med:mc", "push", "mc -.7 .2 tired hold item=sheet", sfx="whoosh")
S("and a broom", "kitchen", "full:gary", "push", "gary .8 .2 joy hips/offer t=-.2 item=broom", sfx="pop")

def norm(s):
    return re.findall(r"[a-z0-9]+", s.lower().replace("'", "").replace("\u2019", ""))

def cues():
    out = []
    for block in re.split(r"\n\s*\n", SRT.read_text(encoding="utf-8-sig").replace("\r", "").strip()):
        lines = block.split("\n")
        a, b = [sum(float(v.replace(",", ".")) * m for v, m in zip(t.split(":"), (3600, 60, 1))) for t in lines[1].split(" --> ")]
        out.append((a, b, " ".join(lines[2:])))
    return out

def words():
    out = []
    for a, b, text in cues():
        ws = text.split()
        weight = [len(w) + 1.5 + (4 if w[-1] in ".?!," else 0) for w in ws]
        t = a
        for w, k in zip(ws, weight):
            d = (b - a) * k / sum(weight)
            for tok in norm(w.replace("-", " ")): out.append((tok, t, t + d))
            t += d
    return out

def timeline(end):
    """Shots with frame ranges, up to `end` seconds."""
    ws = words(); toks = [w[0] for w in ws]; pos = 0; out = []
    for sh in SHOTS:
        key = norm(sh["at"].replace("-", " "))
        for i in range(pos, len(toks) - len(key) + 1):
            if toks[i:i + len(key)] == key: break
        else:
            raise SystemExit(f"phrase not in SRT: {sh['at']!r}")
        pos = i + 1
        out.append(dict(sh, t0=max(0.0, ws[i][1] - .08), id=len(out)))
    out[0]["t0"] = 0.0
    for i in range(1, len(out)): out[i]["t0"] = max(out[i]["t0"], out[i - 1]["t0"] + .45)
    for i, s in enumerate(out):
        s["t1"] = out[i + 1]["t0"] if i + 1 < len(out) else end
        s["f0"], s["f1"] = round(s["t0"] * FPS), round(s["t1"] * FPS)
    return out
