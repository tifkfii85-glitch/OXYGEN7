# Current production: episode_002 (2026-12-31)
Source files (from `main`, copied to `projects/episode_002/input/`): script.docx, voiceover.mp3 (592.54 s), voiceover.srt.
Timeline: 346 shots, 17,926 frames, 597.53 s, 1280x720 30 fps. Direction: `projects/episode_002/direction.py`.
CI renders episode_002 (`FORGE_PROJECT` in render_production.yml); artifact `episode_002-final-720p30`.
Tests: contact/staging 0 head overlaps; one frame of every shot drawn and reviewed. Audio mix measured -16.0 LUFS, -1.7 dBTP, 48 kHz stereo (not listened to).
Known issues: the SRT differs from the script in a few lines ("Look." for "Lucky.", extra "Nothing.", "Thank you.", "Sir."); the SRT is shipped untouched.
The sections below describe episode_001.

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
