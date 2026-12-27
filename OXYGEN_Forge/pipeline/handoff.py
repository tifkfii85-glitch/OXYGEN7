#!/usr/bin/env python3
"""Writes .handoff/status.json and the AUTO block of PROJECT_HANDOFF.md from work/ on disk.
Run: python pipeline/handoff.py   (forge.py also calls it after every run)."""
import glob, json, os, re, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STAGES = ["01_analysis_complete", "02_characters_complete", "03_environment_complete", "04_animation_complete",
          "05_camera_complete", "06_audio_complete", "07_render_complete", "08_composite_complete", "09_final_complete"]

def _load(p, default=None):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default

def inspect(work):
    project, run = work.split(os.sep)[-2:]
    scene, quality, fps = run.rsplit("-", 2)
    reached = [s for s in STAGES if os.path.exists(f"{work}/checkpoints/{s}.json")]
    frames = _load(f"{work}/frames.json", [])
    wanted = [f["i"] for f in frames if f["src"] == f["i"]]
    done = {i for i in wanted if os.path.exists(f"{work}/render/{i:05d}.json")}
    nxt = next((i for i in wanted if i not in done), None)
    last = max([i for i in done if nxt is None or i < nxt], default=None)
    cmd = f"python pipeline/forge.py projects/{project} --scene {scene} --quality {quality} --fps {fps.replace('fps', '')}"
    errors = sorted(glob.glob(f"{work}/errors/*.json"))
    final = "09_final_complete" in reached and nxt is None
    step = ("Review reports/contact.png and the MP4, then continue with the task in PROJECT_HANDOFF.md" if final else
            f"Render from frame {nxt}: {cmd} --stage all" if nxt is not None else f"Assemble and validate: {cmd} --stage finish")
    return {"status": "final_complete" if final else "in_progress", "project": project, "scene": scene, "quality": quality,
            "fps": fps, "phase": reached[-1] if reached else "not_started", "last_checkpoint": reached[-1] if reached else None,
            "frames_done": len(done), "frames_total": len(wanted), "last_completed_frame": last, "next_frame": nxt,
            "next_task": step, "last_error": _load(errors[-1]) if errors and not final else None}

def update():
    runs = sorted(glob.glob(f"{ROOT}/work/*/*/checkpoints"), key=os.path.getmtime)
    if not runs:
        return None   # nothing on this machine: keep the committed status
    status = inspect(os.path.dirname(runs[-1]))
    status["updated"] = time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime())
    os.makedirs(f"{ROOT}/.handoff", exist_ok=True)
    with open(f"{ROOT}/.handoff/status.json", "w", encoding="utf-8") as f:
        json.dump(status, f, ensure_ascii=False, indent=1)
    md = f"{ROOT}/PROJECT_HANDOFF.md"
    if os.path.exists(md):
        with open(md, encoding="utf-8") as f:
            text = f.read()
        block = "<!-- AUTO -->\n" + "\n".join(f"- {k}: {v}" for k, v in status.items()) + "\n<!-- /AUTO -->"
        with open(md, "w", encoding="utf-8") as f:
            f.write(re.sub(r"<!-- AUTO -->.*<!-- /AUTO -->", lambda _: block, text, flags=re.S))
    return status

if __name__ == "__main__":
    print(json.dumps(update(), ensure_ascii=False, indent=1))
