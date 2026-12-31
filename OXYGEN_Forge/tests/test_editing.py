"""python tests/test_editing.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine import editing, master, chars

words = [(w, i * .5, i * .5 + .4, w) for i, w in enumerate("he looks at the bowl. nobody moves at all today".split())]
cast = dict(mc=dict(x=0, z=0, vx=0, vz=0), gary=dict(x=1, z=0, vx=0, vz=0))
base = dict(t=0.0, cam="M:mc:push", cast=cast, ins=None, fly=None, phrase="he", cap="x", sfx=["pop"], fx=None)

out = editing.refine([base], words, 5.0)
assert len(out) == 2 and out[1]["cam"] == "M:gary:push", out
assert .7 <= out[1]["t"] <= 4.3 and out[1]["sfx"] is None and out[1]["cap"] is None
assert len(editing.refine([base], words, 3.0)) == 1          # short shots are left alone
assert len(editing.refine([dict(base, ins="title")], words, 5.0)) == 1
assert chars.EYE == "#10026D"
print("PASS")
