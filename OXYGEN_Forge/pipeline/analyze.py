"""Stage 01: deterministic script + SRT analysis (scene headers, VISUAL/SFX/VO, keywords).
It drafts facts only; shot direction lives in projects/<p>/direction/scene_XX.json."""
import re, zipfile, html

LEX = {
    "places": {"cafe": ["cafe", "café", "الكافيه"], "office": ["office", "المكتب"], "bus": ["bus", "أتوبيس"], "home": ["home", "bedroom", "البيت"]},
    "props": {"cup": ["cup", "coffee", "latte", "القهوة"], "phone": ["phone", "هاتف"], "card": ["card", "بطاقت"], "car_keys": ["keys", "مفاتيح"]},
    "actions": {"serve": ["pouring", "serve", "تقدم"], "shocked": ["shock", "مصدوم", "freeze"], "walk": ["walk", "يمشي", "يدخل"], "point": ["point"], "raise_hand": ["raise my hand"]},
    "emotions": {"shocked": ["shock", "مصدوم"], "happy": ["smile", "laugh"], "angry": ["angry"], "scared": ["scared", "fear"]}}

def read_script(path):
    if path.lower().endswith(".docx"):
        xml = zipfile.ZipFile(path).read("word/document.xml").decode("utf-8")
        xml = re.sub(r"<w:br/>|</w:p>", "\n", xml)
        return html.unescape(re.sub(r"<[^>]+>", "", xml))
    return open(path, encoding="utf-8-sig").read()

def _t(s):
    m, sec = s.split(":")
    return int(m) * 60 + int(sec)

def analyze(text, cast):
    parts = re.split(r"^\s*SCENE\s+(\d+)\s*[—\-–]\s*(.*)$", text, flags=re.M)
    scenes = []
    for n, title, body in zip(parts[1::3], parts[2::3], parts[3::3]):
        tm = re.search(r"(\d\d:\d\d)\s*[–\-]\s*(\d\d:\d\d)", body)
        sec = {}
        for key, val in re.findall(r"^(VISUAL|SFX|VO|ON-SCREEN TEXT):\s*\n(.*?)(?=^(?:VISUAL|SFX|VO|ON-SCREEN TEXT):|\Z)", body, re.M | re.S):
            sec[key] = " ".join(val.split())
        low = " ".join(sec.values()).lower()
        item = {"scene": int(n), "title": title.strip(), "start": _t(tm[1]) if tm else None, "end": _t(tm[2]) if tm else None,
                "sections": sec, "characters": [k for k, c in cast.items() if any(a.lower() in low for a in c.get("aliases", [k]))]}
        for group, table in LEX.items():
            item[group] = [k for k, words in table.items() if any(w in low for w in words)]
        scenes.append(item)
    return scenes
