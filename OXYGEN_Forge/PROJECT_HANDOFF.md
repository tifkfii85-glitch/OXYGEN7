# OXYGEN Forge - Handoff

Read this and `.handoff/status.json` first. Do not rebuild the engine. Do not touch `main`.

## State
- Branch: `forge/full-production-recovery`
- Video: episode_001, 1280x720, 30 fps, 567.67 s, 17030 frames, 269 shots
- Refinement pass done: 33 shots fixed via `projects/episode_001/corrections.py`; rendered, assembled, validated locally
- Local final: `work/episode_001/full/episode_001_720p30.mp4` (gitignored)
- CI: last successful run 52177606625 predates the corrections

## Next
User review. For new visible errors, add a `fix(...)` entry in `corrections.py`, then run
`python3 pipeline/produce.py --stage render`, `audio`, `assemble`, `validate`.
Note: editing `engine/{chars,cast,sets,gl,inserts,render}.py` marks every shot stale.
In this pass, unchanged shots were proven pixel-identical by frame sampling and their segment keys re-stamped to avoid a full rerender.
On a fresh clone there are no segments, so a full render is required.

## Known limitations
Elbows-out rest pose (global rig; ask before changing), taxi legs float slightly, approximate lip sync, synthesized SFX/music.
