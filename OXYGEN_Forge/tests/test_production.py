"""1) kill a render mid-shot, resume, finished shots are not redone  2) frozen-character detector negative control."""
import json, os, signal, subprocess, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from validation.full import character_errors

SEG = ROOT / "work/episode_001/full/segments"
cmd = [sys.executable, str(ROOT / "pipeline/produce.py"), "--stage", "render", "--shots", "0-7"]

def done():
    return {p.stem: p.stat().st_mtime_ns for p in SEG.glob("shot_000[0-7].json")}

for p in SEG.glob("shot_000[0-7].*"):
    p.unlink()
proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
while len(done()) < 3:
    time.sleep(.2)
os.killpg(proc.pid, signal.SIGKILL); proc.wait()
before = done()
assert 3 <= len(before) < 8, before
state = json.loads((SEG.parent / "state.json").read_text())
subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
after = done()
assert len(after) == 8 and all(after[k] == v for k, v in before.items()), "resume redid finished shots"
print(f"resume ok: killed after {len(before)} shots (next frame was {state['next_frame']}), finished shots untouched, 8/8 complete")

frozen = dict(freeze=False, characters={"mc": dict(seen=90, distinct=1)})
moving = dict(freeze=False, characters={"mc": dict(seen=90, distinct=70)})
assert character_errors(frozen) and not character_errors(moving)
print("freeze detector ok: catches a frozen character, passes a moving one")
for p in sorted(SEG.glob("shot_000[0-7].json")):
    print(p.stem, json.loads(p.read_text())["characters"])
