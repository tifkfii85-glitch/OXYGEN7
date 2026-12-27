# OXYGEN Forge — Handoff

New session: read this file, `.handoff/status.json`, `git log`, and the latest run of `render_video`. Then do **NEXT EXACT TASK**. Do not rebuild finished work.

## Where we are
- Branch: `forge/pipeline-v1` (do not touch `main`). Delivered as a git bundle: the GitHub connector got 403 on branch creation, so Claude could not push.
- Render on GitHub Actions: never run yet
- Video: episode_001, scene 01 (cold open, 0–22 s), characters `mc` and `maya`, environment `cafe`
- Done: local preview 480x270 12 fps (251 rendered + 13 freeze frames), validation passed, resume tested, freeze detector tested with a negative control
- Not done: verified higher quality render on GitHub Actions; scenes 2+

## NEXT EXACT TASK
0. Make sure `forge/pipeline-v1` is on GitHub (pushing it starts the draft 24 fps render through `.render-request.json`).
1. Open the latest `render_video` run. When it ends, `git fetch` the branch `renders/run-<id>-<attempt>`.
2. Check `validation.json`, view `contact.png`, watch the MP4 with sound. Only then call the render successful.
3. If a chunk failed, re-run failed jobs (cached frames are reused). To start a new run, edit `.render-request.json` and push.
4. After approval: automate shot/action direction (first KNOWN LIMITATION), then scene 02.

## Commands (inside OXYGEN_Forge/)
    pip install -r requirements.txt        # Python 3.13 + ffmpeg
    python pipeline/forge.py projects/episode_001 --quality preview --fps 12
    python tests/test_freeze.py work/episode_001/scene_01-preview-12fps
    python pipeline/handoff.py

## KNOWN LIMITATIONS
- **Shot and action direction is NOT automatic.** `analyze.py` only extracts scenes, characters and keywords. `projects/episode_001/direction/scene_01.json` was written by hand (by Claude).
- Only the cafe environment exists. Characters have no side or back view. No over-the-shoulder shot.
- Lip sync is approximate (SRT letters gated by audio volume). SRT alignment only snaps to pauses.
- SFX, rain and music are simple synthesized sounds.
- Elbows and knees exist as two-segment limbs; fingers use fixed hand shapes.
- No reference videos are in the repo, so style match is unverified.
- `work/` is not in git: another machine re-renders, or uses the Actions cache/artifacts.
- `workflow_dispatch` works only after the workflow reaches `main`; until then use `.render-request.json`.

## Errors already fixed
- Cycles cached sprite textures by file name, freezing characters. Fixed with unique names; `validation/freeze.py` catches it.
- Counter hid Maya and her cup. Counter lowered, Maya raised.

## Do not delete
`characters/base_character/` (approved design), the root script/SRT/MP3, legacy root `.py` files and `render.yml`.

## Editing note
Changing `characters/`, `props/`, the environment file or `render/render3d.py` re-renders all frames. Validation, handoff and docs do not.

## Auto status (local run)
<!-- AUTO -->
- status: final_complete
- project: episode_001
- scene: scene_01
- quality: preview
- fps: 12fps
- phase: 09_final_complete
- last_checkpoint: 09_final_complete
- frames_done: 251
- frames_total: 251
- last_completed_frame: 250
- next_frame: None
- next_task: Review reports/contact.png and the MP4, then continue with the task in PROJECT_HANDOFF.md
- last_error: None
- updated: 2026-12-27 14:51 UTC
<!-- /AUTO -->
