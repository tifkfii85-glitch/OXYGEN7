#!/usr/bin/env python3
"""OXYGEN Forge full production.   python pipeline/produce.py [--stage check|plan|render|audio|assemble|validate|all]
Resumable at shot level: rerunning skips every finished shot. State: work/<project>/full/state.json"""
import os, argparse, json, subprocess, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
from engine import timeline, render, audio
from engine.cast import CAST
from engine.sets import SETS
from subtitles import srt
from audio import mix as old

FPS = timeline.FPS

def save(p, data):
    p = Path(p); p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(f".{os.getpid()}.tmp"); tmp.write_text(json.dumps(data, indent=1, ensure_ascii=False)); os.replace(tmp, p)

class Run:
    def __init__(s, a):
        s.a = a
        s.project = ROOT / a.project
        cfg = json.loads((s.project / "config.json").read_text())["full"]
        s.cfg = cfg
        s.files = {k: (s.project / cfg[k]).resolve() for k in ("script", "srt", "voiceover")}
        for k, f in s.files.items():
            if not f.is_file():
                raise SystemExit(f"MISSING INPUT {k}: {f}")
        s.work = ROOT / "work" / s.project.name / "full"
        s.seg = s.work / "segments"; s.seg.mkdir(parents=True, exist_ok=True)
        s.voice_seconds = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(s.files["voiceover"])]))
        s.gaps = srt.silences(str(s.files["voiceover"]), db=-35, dur=.18)
        s.shots, s.cues, s.spoken, s.direction = timeline.build(s.project, str(s.files["srt"]), s.voice_seconds, s.gaps)
        f = s.project / "corrections.py"
        if f.is_file():
            ns = {}; exec(f.read_text(), ns); ns["apply"](s.shots, s.spoken, FPS)
        if os.environ.get("FORGE_ACTING") or getattr(s, "cfg", {}).get("acting"):
            for q in s.shots:
                q["acting"] = True
        from engine import inserts
        inserts.END_LINES = getattr(s.direction, "END_LINES", inserts.END_LINES)
        s.code = render.code_hash()
        s.keys = [render.shot_key(x, [s.code, x["talk"]]) for x in s.shots]
        s.total = s.shots[-1]["f1"]
        s.final = s.work / f"{s.project.name}_720p30.mp4"

    def log(s, msg):
        line = f"{time.strftime('%F %T')} {msg}"
        print(line, flush=True)
        with open(s.work / "render.log", "a") as f:
            f.write(line + "\n")

    def state(s, **kw):
        done = [render.segment_ok(s.seg, x, s.keys[x["id"]]) for x in s.shots]
        nxt = next((x for x, d in zip(s.shots, done) if not d), None)
        data = dict(updated=time.strftime("%FT%TZ", time.gmtime()), code=s.code, shots_total=len(s.shots), shots_done=sum(done),
                    frames_total=s.total, frames_done=sum(x["f1"] - x["f0"] for x, d in zip(s.shots, done) if d),
                    last_successful_frame=(nxt["f0"] - 1 if nxt else s.total - 1), next_frame=nxt["f0"] if nxt else None,
                    next_shot=nxt["id"] if nxt else None, current_scene=nxt["scene"] if nxt else None, **kw)
        save(s.work / "state.json", data)
        return data

    # ---- stages
    def check(s):
        """Pipeline validation before any long render."""
        errs = []
        if s.shots[0]["f0"] != 0 or any(a["f1"] != b["f0"] for a, b in zip(s.shots, s.shots[1:])):
            errs.append("timeline has gaps or overlaps")
        if abs(s.total / FPS - (s.voice_seconds + s.direction.END_CARD)) > .05:
            errs.append("timeline does not cover voice-over + end card")
        if abs(s.cues[-1]["end"] - s.voice_seconds) > 1:
            errs.append(f"SRT ends at {s.cues[-1]['end']} but voice is {s.voice_seconds}")
        for x in s.shots:
            if x["set"] not in SETS:
                errs.append(f"shot {x['id']}: unknown set {x['set']}")
            missing = [c for c in x["cast"] if c not in CAST] + [c for c in (x["w"] or {}) if c not in x["cast"] and not x["ins"]]
            if missing:
                errs.append(f"shot {x['id']} ({x['phrase']}): missing characters {missing}")
            if not x["ins"]:
                f = x["cam"].split(":")[1].split("+")
                errs += [f"shot {x['id']}: camera focus {c} not in cast" for c in f if c not in x["cast"] and c not in render.CARS]
        for name in {n for x in s.shots for n in (x["sfx"] or [])}:
            audio.sfx(name)
        if errs:
            raise SystemExit("CHECK FAILED\n" + "\n".join(errs))
        s.log(f"check ok: {len(s.shots)} shots, {s.total} frames, {s.total / FPS:.2f}s, voice {s.voice_seconds:.2f}s")

    def plan(s):
        timeline.breakdown(s.shots, s.direction, s.cues, s.work / "breakdown")
        save(s.work / "timeline.json", s.shots)
        s.log("plan: scene breakdown written")

    def envelope(s):
        r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(s.files["voiceover"]), "-f", "f32le", "-ac", "1", "-ar", "48000", "-"], capture_output=True, check=True)
        e = old.envelope(np.frombuffer(r.stdout, np.float32), FPS)
        return np.pad(e, (0, max(0, s.total - len(e))))

    def render(s):
        todo = [x for x in s.shots if x["id"] % s.a.chunks == s.a.chunk and not render.segment_ok(s.seg, x, s.keys[x["id"]])]
        if s.a.shots:
            a, b = map(int, s.a.shots.split("-")); todo = [x for x in todo if a <= x["id"] <= b]
        s.log(f"render: {len(todo)} shots to do (chunk {s.a.chunk}/{s.a.chunks})")
        if not todo:
            return s.state(status="rendering")
        fr, t0, n = render.Frames(s.envelope()), time.time(), 0
        for x in todo:
            if s.a.budget and time.time() - t0 > s.a.budget * 60:
                s.log("time budget reached; rerun to resume"); break
            render.render_shot(fr, x, s.seg, s.keys[x["id"]])
            n += x["f1"] - x["f0"]
            st = s.state(status="rendering")
            s.log(f"shot {x['id']:04d} scene {x['scene']:02d} frames {x['f0']}-{x['f1'] - 1} done | {st['frames_done']}/{s.total} | {n / (time.time() - t0):.1f} fps")

    def audio(s):
        info = audio.build(s.files["voiceover"], s.shots, s.direction, s.work / "mix.wav")
        save(s.work / "audio.json", info); s.log(f"audio: {info}")

    def assemble(s):
        bad = [x["id"] for x in s.shots if not render.segment_ok(s.seg, x, s.keys[x["id"]])]
        if bad:
            raise SystemExit(f"cannot assemble: {len(bad)} shots not rendered (first {bad[:5]})")
        lst = s.work / "concat.txt"
        lst.write_text("".join(f"file 'segments/shot_{x['id']:04d}.mp4'\n" for x in s.shots))
        target = "loudnorm=I=-16:TP=-1.8:LRA=11"
        probe = subprocess.run(["ffmpeg", "-nostats", "-i", str(s.work / "mix.wav"), "-af", target + ":print_format=json", "-f", "null", "-"],
                               capture_output=True, text=True, check=True).stderr
        m = json.loads(probe[probe.rindex("{"):probe.rindex("}") + 1])
        norm = (f"{target}:linear=true:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}"
                f":measured_thresh={m['input_thresh']}:offset={m['target_offset']}")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-i", str(s.work / "mix.wav"),
                        "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-af", norm, "-ar", "48000", "-ac", "2", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(s.final)], check=True)
        # sidecar subtitles = the real SRT, untouched
        (s.final.with_suffix(".srt")).write_bytes(s.files["srt"].read_bytes())
        s.log(f"assembled {s.final} ({s.final.stat().st_size / 1e6:.1f} MB)")

    def validate(s):
        from validation import full
        rep = full.run(s)
        save(s.work / "validation.json", rep)
        s.log(f"validation {'PASSED' if rep['passed'] else 'FAILED'}: {rep['errors'][:8]}")
        s.state(status="validated" if rep["passed"] else "validation_failed")
        if not rep["passed"]:
            raise SystemExit(1)

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--project", default=os.environ.get("FORGE_PROJECT", "projects/episode_002"))
    p.add_argument("--stage", default="all", choices="check plan render audio assemble validate all".split())
    p.add_argument("--chunk", type=int, default=0); p.add_argument("--chunks", type=int, default=1)
    p.add_argument("--shots", help="a-b: only these shot ids")
    p.add_argument("--budget", type=float, help="stop cleanly after N minutes")
    a = p.parse_args()
    r = Run(a)
    for stage in (["check", "plan", "render", "audio", "assemble", "validate"] if a.stage == "all" else [a.stage]):
        getattr(r, stage)()

if __name__ == "__main__":
    main()
