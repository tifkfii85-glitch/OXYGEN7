"""Compares an episode's shot lengths with the reference profile.  Exit 1 when out of range."""
import argparse, os, statistics, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "pipeline")]
import produce
from engine.editing import PROFILE

run = produce.Run(argparse.Namespace(project=str(ROOT / os.environ.get("FORGE_PROJECT", "projects/episode_002"))))
shots = run.shots[:-1]                                   # without the end card
d = [(s["f1"] - s["f0"]) / 30 for s in shots]
median, p90 = statistics.median(d), statistics.quantiles(d, n=10)[-1]
long = [s["id"] for s, x in zip(shots, d) if x > PROFILE["split_above_s"]]
print(f"shots {len(d)}  median {median:.2f}s  p90 {p90:.2f}s  longest {max(d):.2f}s  over limit {len(long)}: {long}")
lo, hi = PROFILE["median_s"]
ok = lo <= median <= hi and p90 <= PROFILE["p90_max_s"]
print("PASS" if ok else "FAIL")
sys.exit(not ok)
