import json
import re
from pathlib import Path

SRT_PATH = Path("/home/antigravity/OXYGEN7/Weak_Dad_final_voiceover_v2.srt")
OUT_PATH = Path("/home/antigravity/OXYGEN7/engine/src/film/film.js")


def parse_ts(s: str) -> float:
    h, m, rest = s.strip().split(":")
    sec, ms = rest.split(",")
    return int(h) * 3600 + int(m) * 60 + int(sec) + int(ms) / 1000.0


def parse_srt(path: Path):
    text = path.read_text(encoding="utf-8")
    blocks = [b.strip() for b in re.split(r"\n\s*\n", text.strip()) if b.strip()]
    cues = []
    for b in blocks:
        lines = b.splitlines()
        if len(lines) < 3 or "-->" not in lines[1]:
            continue
        a, z = lines[1].split("-->")
        txt = " ".join(l.strip() for l in lines[2:]).strip()
        cues.append((parse_ts(a), parse_ts(z), txt))
    return cues


def pick_scene(t: float, txt: str):
    low = txt.lower()
    # End twist: Grandma & two knocks at home
    if t >= 570:
        return "home", "grandma_twist"
    if t >= 510:
        return "court", "finale"
    if t >= 455:
        return "court", "arena"
    if t >= 415:
        return "kitchen", "chores_return"
    if t >= 370:
        return "outside", "academy"
    if t >= 345:
        return "shop", "lunch_video"
    if t >= 295:
        return "home", "victor_home"
    if t >= 245:
        return "yard", "school_yard"
    if t >= 190:
        return "shop", "cafeteria"
    if t >= 130:
        return "kitchen", "chores_test"
    if t >= 60:
        return "kitchen", "chores_start"
    if t >= 15:
        return "court", "hook_intro"
    return "kitchen", "hook"


def esc(s: str) -> str:
    return json.dumps(s, ensure_ascii=False)


def main():
    cues = parse_srt(SRT_PATH)
    end_t = round(cues[-1][1] + 0.5, 2)

    # Group adjacent short cues into clean shots of ~2.5s to 4.5s for lively pacing
    shots = []
    i = 0
    while i < len(cues):
        start_t, stop_t, txt = cues[i]
        texts = [txt]
        j = i + 1
        while j < len(cues) and (cues[j][1] - start_t) < 3.6 and (cues[j][0] - stop_t) < 1.2:
            texts.append(cues[j][2])
            stop_t = cues[j][1]
            j += 1
        shots.append((round(start_t, 2), round(stop_t, 2), " ".join(texts)))
        i = j

    # Ensure every shot lasts at least 1.2s (check.mjs rejects shots too short to read)
    merged = []
    for s in shots:
        if merged and (s[0] - merged[-1][0]) < 1.2:
            prev = merged.pop()
            merged.append((prev[0], s[1], f"{prev[2]} {s[2]}"))
        else:
            merged.append(s)
    shots = merged

    lines = [
        "// Generated from Weak_Dad_final_voiceover_v2.srt (single source of truth for timing & dialogue).",
        "import {F, P, act, ramp, ease, HD, sin, abs, PI, fc, say, fist, open, who, me, walk, gab, cam, day, director, makeFilm} from '../engine/kit.js';",
        "export const FORMAT = '16:9';",
        "const {L, S} = director();",
        "",
    ]

    for idx, (t0, t1, txt) in enumerate(shots):
        set_name, beat = pick_scene(t0, txt)
        dur = max(0.8, round(t1 - t0, 2))
        mid = round(t0 + dur * 0.5, 2)

        # Alternate camera angles smoothly per shot
        angle = idx % 4
        if angle == 0:
            cam_code = f"cam([-.3, 1.55, 4.4], [.1, 1.15, -.2], 40, [.4, 1.5, 3.8], [.2, 1.15, -.4])"
        elif angle == 1:
            cam_code = f"cam([1.2, 1.45, 3.6], [0, 1.15, 0], 36, [.8, 1.4, 3.2], [-.1, 1.15, 0])"
        elif angle == 2:
            cam_code = f"cam([-1.1, 1.5, 3.9], [.15, 1.1, -.1], 38, [-.6, 1.45, 3.3], [.15, 1.1, -.2])"
        else:
            cam_code = f"cam([0, 1.75, 5.2], [0, 1.15, -.3], 42, [0, 1.6, 4.3], [0, 1.15, -.3])"

        low = txt.lower()
        # Character selection & simple expressive acting based on the beat/dialogue
        label_code = ""
        if idx == 0:
            label_code = "label: day('10 Years'), "
        elif beat == "grandma_twist" and "knock" in low:
            label_code = "label: day('Knock... Knock...'), "

        if beat in ("hook", "chores_start", "chores_test", "chores_return"):
            chars = (
                f"const m = say(T, [{t0}, {t1}]); "
                f"return ["
                f"me([-.55, 0, .5], PI / 2, fc(F.deadpan, t, .5)), "
                f"who('baba', [.65, 0, .4], -PI / 2, fc(F.happy, t, 1, m), "
                f"{{hands: HD('baba', T, [[{t0}, [open(-160, -450, {{rot: 2.5}}), {{}}]], [{mid}, [{{}}, {{}}]]]).map((h, i) => gab(h, T, i ? 0 : m, i))}})"
                f"];"
            )
        elif beat in ("hook_intro", "arena", "finale"):
            face = "F.wide" if ("fist" in low or "explode" in low or "attack" in low or "charge" in low) else "F.deadpan"
            chars = (
                f"const m = say(T, [{t0}, {t1}]); "
                f"return ["
                f"walk('kobi', T, [[{t0}, [-1.1, 0, .7]], [{t1}, [-.35, 0, .45]]], {{end: PI / 2}}, fc({face}, t, .6)), "
                f"who('brakk', [.85, 0, .4], -PI / 2, fc(F.annoyed, t, .8, m), "
                f"{{hands: HD('brakk', T, [[{t0}, [fist(-190, -500, null, {{rot: -.4}}), {{}}]], [{mid}, [{{}}, {{}}]]])}}), "
                f"who('baba', [0, 0, -.9], 0, fc(F.sleepy, t, 1))"
                f"];"
            )
        elif beat in ("victor_home", "grandma_twist"):
            guest = "grandma" if beat == "grandma_twist" else "brakk"
            guest_face = "F.deadpan" if beat == "grandma_twist" else "F.annoyed"
            chars = (
                f"const m = say(T, [{t0}, {t1}]); "
                f"return ["
                f"me([-.9, 0, .6], PI / 3, fc(F.deadpan, t, .6)), "
                f"who('baba', [0, 0, .2], 0, fc(F.deadpan, t, .8)), "
                f"who('{guest}', [.95, 0, .55], -PI / 2, fc({guest_face}, t, 1, m))"
                f"];"
            )
        elif beat in ("cafeteria", "lunch_video"):
            chars = (
                f"const m = say(T, [{t0}, {t1}]); "
                f"return ["
                f"me([-.7, 0, .7], PI / 2, fc(F.deadpan, t, .6)), "
                f"who('brakk', [.65, 0, .65], -PI / 2, fc(F.annoyed, t, .9, m)), "
                f"who('mina', [.1, 0, -.6], 0, fc(F.wide, t, 1))"
                f"];"
            )
        else:
            # school_yard, academy
            chars = (
                f"const m = say(T, [{t0}, {t1}]); "
                f"return ["
                f"walk('kobi', T, [[{t0}, [-1.2, 0, .9]], [{t1}, [.2, 0, .5]]], {{end: PI / 2}}, fc(F.deadpan, t, .5)), "
                f"who('baba', [.95, 0, .5], -PI / 2, fc(F.deadpan, t, 1, m))"
                f"];"
            )

        lines.append(
            f"S({t0}, {esc(txt)}, {{set: '{set_name}', {label_code}cam: {cam_code}, C: (t, T) => {{ {chars} }}}});"
        )

    lines.append("")
    lines.append(
        f"export const film = makeFilm(L, {{format: FORMAT, end: {end_t}, ss: 1, audio: 'vo.mp3', sfx: null, title: 'Your Weak Dad Trained You for 10 Years'}});"
    )
    lines.append("")

    OUT_PATH.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {OUT_PATH} with {len(shots)} shots covering 0..{end_t}s")


if __name__ == "__main__":
    main()
