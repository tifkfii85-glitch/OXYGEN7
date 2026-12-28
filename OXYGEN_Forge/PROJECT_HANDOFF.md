# OXYGEN Forge - Handoff

Read this, `.handoff/status.json` and `QUALITY_FIX_TASKS.md`. Do not rebuild. Do not touch `main`.

## State
- Branch `forge/quality-critical-fixes`, engine commit `5439af7`
- NOT on GitHub: access returned 403 "Your account was suspended". Last pushed work: `cc1fdfe` on `forge/full-production-recovery`
- Local render: 17030 frames, 1280x720, 30 fps, 567.67 s, validation PASSED
- GitHub Actions render of this work: not run

## Next exact action
1. Restore GitHub access.
2. `git push -u origin forge/quality-critical-fixes`. The changed `.production-request` should trigger `render_production` (8 chunks + assemble).
3. Confirm the run succeeded and download artifact `episode_001-final-720p30`.

## Engine rules added
`engine/contact.py` (seats), `engine/staging.py` (spacing, framing), check with `python3 tests/test_quality.py`.
New seat types: add `s.seats.append(contact.seat(kind, x, z))` in the set. MC colours: `MC_OUTFIT` in `engine/cast.py`.

## Open
Overlaps in shots 215, 216, 225, 229, 241, 242, 243. No group pose variety. Palette not compared with the reference image (never received). Stills checked only; motion and audio not reviewed.
