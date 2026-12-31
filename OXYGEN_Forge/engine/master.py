"""Applies the master character reference to the rig (import once, before drawing)."""
import json
from pathlib import Path
from engine import chars

PALETTE = json.loads((Path(__file__).resolve().parents[1] / "reference" / "master_character.json").read_text())["palette"]
chars.EYE = PALETTE["eye"]
