#!/usr/bin/env python3
"""OXYGEN Forge CLI:  python pipeline/forge.py <project_dir> [--stage prepare|render|finish|all]
Work, checkpoints, logs, errors and reports live in work/<project>/ ."""
import argparse, hashlib, json, os, signal, subprocess, sys, time, traceback
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from subtitles import srt
from pipeline.analyze import read_script, analyze

def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)

def save(p, data):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + ".tmp", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    os.replace(p + ".tmp", p)

def digest(*items):
    h = hashlib.sha256()
    for x in items:
        if isinstance(x, str) and os.path.isfile(x):
            with open(x, "rb") as f:
                h.update(f.read())
        else:
            h.update(json.dumps(x, sort_keys=True).encode())
    return h.hexdigest()[:16]

class Run:
    def __init__(s, a):
        s.a = a
        s.pdir = os.path.abspath(a.project)
        s.cfg = load(f"{s.pdir}/config.json")
        s.name = os.path.basename(s.pdir)
        s.direction = load(f"{s.pdir}/direction/{a.scene}.json")
        s.work = f"{ROOT}/work/{s.name}/{a.scene}-{a.quality}-{a.fps}fps"
        for k in ("script", "srt", "voiceover"):
            v = getattr(a, k) or s.cfg[k]
            setattr(s, k, os.path.abspath(os.path.join(s.pdir, v)))
        skip = ("work", "validation", "tests")
        code = [f"{d}/{f}" for d, _, fs in os.walk(ROOT) if os.path.relpath(d, ROOT).split(os.sep)[0] not in skip
                for f in sorted(fs) if f.endswith(".py") and f != "handoff.py"]
        s.hash = digest(s.cfg, s.direction, s.script, s.srt, s.voiceover, a.quality, a.fps, *sorted(code))

    def log(s, msg):
        os.makedirs(f"{s.work}/logs", exist_ok=True)
        line = f"{time.strftime('%H:%M:%S')} {msg}"
        print(line, flush=True)
        with open(f"{s.work}/logs/run.log", "a") as f:
            f.write(line + "\n")

    def done(s, stage, outputs=()):
        p = f"{s.work}/checkpoints/{stage}.json"
        return os.path.exists(p) and load(p)["hash"] == s.hash and all(os.path.exists(o) for o in outputs)

    def mark(s, stage, **extra):
        save(f"{s.work}/checkpoints/{stage}.json", {"hash": s.hash, "time": time.time(), **extra})
        s.log(f"checkpoint {stage}")

def prepare(r):
    w, d, cast = r.work, r.direction, r.cfg["cast"]
    start, dur = d["start"], d["duration"]
    scene_cues = lambda cues: [{**c, "start": round(c["start"] - start, 3), "end": round(c["end"] - start, 3)}
                               for c in cues if c["end"] > start and c["start"] < start + dur]
    if not r.done("01_analysis_complete", [f"{w}/analysis.json", f"{w}/cues.json"]):
        scenes = analyze(read_script(r.script), cast)
        if not scenes:
            r.log("WARNING: no 'SCENE n' headers found in script")
        cues = srt.parse(r.srt)
        save(f"{w}/analysis.json", {"scenes": scenes, "cues": len(cues)})
        save(f"{w}/cues.json", scene_cues(srt.align(cues, srt.silences(r.voiceover))))
        r.mark("01_analysis_complete")
    cues = load(f"{w}/cues.json")
    from characters.generator import draw_character
    from animation.actions import pose_at
    if not r.done("02_characters_complete"):
        os.makedirs(f"{w}/characters", exist_ok=True)
        for cid in d["actors"]:
            draw_character(cast[cid], pose_at([(0, "idle")], 0)).save(f"{w}/characters/{cid}.png")
        r.mark("02_characters_complete")
    if not r.done("03_environment_complete"):
        if not os.path.exists(f"{ROOT}/environments/{d['environment']}.py"):
            raise FileNotFoundError(f"environment '{d['environment']}' has no builder in environments/")
        r.mark("03_environment_complete")
    from audio import mix
    from scenes import timeline
    vo = mix.load(r.voiceover, start, dur)
    if not r.done("05_camera_complete", [f"{w}/frames.json"]):
        timeline.check(d, cast)
        frames = timeline.build(d, cues, mix.envelope(vo, r.a.fps), r.a.fps)
        save(f"{w}/frames.json", frames)
        r.mark("04_animation_complete")
        r.mark("05_camera_complete")
    if not r.done("06_audio_complete", [f"{w}/mix.wav"]):
        mix.mix(vo, d["audio"], f"{w}/mix.wav")
        r.mark("06_audio_complete")

def render_stage(r):
    from render import render3d
    frames = load(f"{r.work}/frames.json")
    rdir = f"{r.work}/render"
    n, i = r.a.chunks, r.a.chunk
    lo, hi = len(frames) * i // n, len(frames) * (i + 1) // n
    render3d.render(frames, r.cfg["cast"], r.direction["environment"], rdir, r.a.quality, lo, hi, r.log)

def finish(r):
    from compositor.overlay import composite
    from validation import check, freeze
    from render.render3d import frame_keys, frame_ok
    w, d = r.work, r.direction
    frames, cues = load(f"{w}/frames.json"), load(f"{w}/cues.json")
    keys = frame_keys(frames, r.cfg["cast"], d["environment"], r.a.quality)
    missing = [f["i"] for f in frames if f["src"] == f["i"] and not frame_ok(f"{w}/render", f["i"], keys[f["i"]])]
    if missing:
        raise RuntimeError(f"{len(missing)} frames missing or stale, first is {missing[0]}; run --stage render")
    r.mark("07_render_complete")
    composite(frames, d, cues, f"{w}/render", f"{w}/comp", r.cfg.get("burn_subtitles", False))
    r.mark("08_composite_complete")
    final = f"{w}/{r.name}_{r.a.scene}.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(r.a.fps), "-i", f"{w}/comp/%05d.png", "-i", f"{w}/mix.wav",
                    "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", final], check=True)
    with open(final[:-4] + ".srt", "w", encoding="utf-8") as f:
        ts = lambda x: f"{int(x // 3600):02d}:{int(x % 3600 // 60):02d}:{int(x % 60):02d},{int(x * 1000 % 1000):03d}"
        for n, c in enumerate(cues, 1):
            f.write(f"{n}\n{ts(max(0, c['start']))} --> {ts(min(d['duration'], c['end']))}\n{c['text']}\n\n")
    e1, w1 = check.plan(frames, d, r.cfg["cast"])
    e2, w2 = check.outputs(frames, f"{w}/render", final, d["duration"], r.a.fps)
    e3, w3, scores = freeze.check(frames, r.cfg["cast"], f"{w}/render")
    os.makedirs(f"{w}/reports", exist_ok=True)
    step = max(1, len(frames) // 24)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", final, "-vf", f"select='not(mod(n\\,{step}))',scale=320:-1,tile=4x6",
                    "-frames:v", "1", f"{w}/reports/contact.png"], check=True)
    report = {"errors": e1 + e2 + e3, "warnings": w1 + w2 + w3, "animation_scores": scores, "manual_review": ["limb deformation", "style match to reference videos", "acting"]}
    save(f"{w}/reports/validation.json", report)
    r.log(f"validation: {json.dumps(report, ensure_ascii=False)}")
    if report["errors"]:
        raise RuntimeError("validation failed: " + "; ".join(report["errors"][:5]))
    r.mark("09_final_complete", output=final)

def main():
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))  # a killed run still writes its handoff
    p = argparse.ArgumentParser()
    p.add_argument("project")
    p.add_argument("--scene", default="scene_01")
    p.add_argument("--stage", default="all", choices=["prepare", "render", "finish", "all"])
    p.add_argument("--quality", default="draft", choices=["preview", "draft", "high"])
    p.add_argument("--fps", type=int, default=24)
    p.add_argument("--chunk", type=int, default=0)
    p.add_argument("--chunks", type=int, default=1)
    p.add_argument("--script"); p.add_argument("--srt"); p.add_argument("--voiceover")
    r = Run(p.parse_args())
    try:
        if r.a.stage in ("prepare", "render", "all"):
            prepare(r)
        if r.a.stage in ("render", "all"):
            render_stage(r)
        if r.a.stage in ("finish", "all"):
            finish(r)
    except Exception as e:
        tb = traceback.extract_tb(e.__traceback__)[-1]
        hint = {"KeyError": "check ids/names in direction JSON and config.json", "FileNotFoundError": "check paths in config.json",
                "CalledProcessError": "check ffmpeg is installed and inputs are readable"}.get(type(e).__name__, "see message; rerun resumes from checkpoints")
        save(f"{r.work}/errors/{int(time.time())}.json", {"file": tb.filename, "line": tb.lineno, "stage": r.a.stage,
                                                          "reason": repr(e), "suggestion": hint})
        r.log(f"ERROR {tb.filename}:{tb.lineno} {e!r} -> {hint}")
        sys.exit(1)
    finally:
        from pipeline import handoff
        handoff.update()

if __name__ == "__main__":
    main()
