"""python tests/test_motion.py"""
import sys, math
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine import motion, chars, render

assert chars.targets is motion.targets and render.code_hash is motion.code_hash
d = lambda a, b: math.dist(a[0], b[0])
assert d(motion.targets("point", 1.0, 1, .3), motion.targets("point", 2.3, 1, .3)) <= 3.3      # held, not swaying
assert d(motion.targets("clap", 1.0, 1, 0), motion.targets("clap", 1.14, 1, 0)) > 5            # cyclic stays cyclic
for side in (-1, 1):                                                                           # no jumps between frames
    p = [motion.targets("talk", i / 30, side, .4) for i in range(600)]
    assert max(d(a, b) for a, b in zip(p, p[1:])) < 45
    assert sum(d(a, b) < 1 for a, b in zip(p, p[1:])) > 300                                    # mostly holding
assert max(motion.ease_back(i / 100) for i in range(101)) > 1.04 and motion.ease_back(1) == 1
print("PASS")
