"""Negative control: feed the detector a stale picture and make sure it fails.
Usage: python tests/test_freeze.py work/<project>/<run>  (needs rendered frames)"""
import json, os, shutil, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from validation import freeze

work = sys.argv[1]
project = os.path.basename(os.path.dirname(os.path.abspath(work)))
frames = json.load(open(f"{work}/frames.json"))
cast = json.load(open(f"{ROOT}/projects/{project}/config.json"))["cast"]
good = freeze.check(frames, cast, f"{work}/render")
assert not good[0], good
with tempfile.TemporaryDirectory() as tmp:
    real = [f["i"] for f in frames if f["src"] == f["i"]]
    for i in real:   # every frame shows the first picture, but keeps its own metadata
        shutil.copy(f"{work}/render/{real[0]:05d}.png", f"{tmp}/{i:05d}.png")
        shutil.copy(f"{work}/render/{i:05d}.json", tmp)
    bad = freeze.check(frames, cast, tmp)
assert bad[0], bad
print("good scores", good[2], "| frozen scores", bad[2], "-> detector works")
