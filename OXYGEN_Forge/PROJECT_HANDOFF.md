# OXYGEN Forge - Handoff

Read this, `.handoff/status.json` and `QUALITY_FIX_TASKS.md`. Do not rebuild. Do not touch `main`.

## State
- Repository `tifkfii85-glitch/OXYGEN7`, branch `forge/quality-critical-fixes` (main holds the original uploads; do not modify)
- Final render runs in GitHub Actions `render_production` (artifact `episode_001-final-720p30`); it starts when `OXYGEN_Forge/.production-request` changes on a `forge/**` branch

## Next exact action
Check the run for the head commit, download the artifact, watch it with sound, then fix what is visible or audible.

## Engine rules added
`engine/contact.py` (seats), `engine/staging.py` (spacing, framing), check with `python3 tests/test_quality.py`.
New seat types: add `s.seats.append(contact.seat(kind, x, z))` in the set. MC colours: `MC_OUTFIT` in `engine/cast.py`.

## Open
Overlaps in shots 215, 216, 225, 229, 241, 242, 243. No group pose variety. Palette not compared with the reference image (never received). Stills checked only; motion and audio not reviewed.
