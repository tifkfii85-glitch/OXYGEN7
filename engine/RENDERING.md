# Rendering pipeline (1920x1080, 30 FPS)

**Required before merging:** copy `engine/ci/render-video.yml` over `.github/workflows/render-video.yml`. Without it, the old single-job workflow renders 25% more frames and may pass the 6-hour job limit.

## Architecture
- `src/timeline.js` re-times the built 24 FPS film to 30 FPS. Cuts snap to the 30 FPS grid, and the first shot now starts at 0 s, so picture time equals voice-over time. Art, camera and animation code is unchanged.
- `scripts/pipeline.mjs` plans, renders, validates and assembles.
- Workflow jobs: `benchmark` (gate) -> `plan` -> `render` (one runner per chunk) -> `assemble`. A pull request runs only the benchmark.

## Chunks
The film is 17790 frames, split into 600-frame chunks. Chunks are rendered muted with `--frames=a-b` and saved as artifacts named `chunk-<fingerprint>-<index>`, each with a manifest (range, SHA-256).
The fingerprint covers `src/`, non-audio files in `public/`, `package-lock.json`, `pipeline.mjs`, frame count and chunk size.

## Resume an interrupted render
Start the workflow again (**Run workflow**), or use **Re-run failed jobs**. `plan` lists existing chunk artifacts from earlier runs and renders only the missing ones.
Artifacts expire after 30 days. Any change to fingerprinted files starts a fresh render, on purpose. A chunk interrupted halfway is rendered again from its first frame.

## Retry failed chunks
Each chunk is tried 3 times. One failure does not cancel the others. **Re-run failed jobs** retries only those.
If an artifact is corrupt, `assemble` names the chunk: delete that artifact and run the workflow again.

## Assembly
Every chunk is restored and checked (hash, H.264, 1920x1080, 30 FPS, exact frame count, even timestamps). Video is joined without re-encoding. The voice-over is encoded once, here, and the SRT is added as a soft track (timestamps in seconds, so unchanged by FPS). The result is checked for frame count, audio length and subtitle times before upload.

## Performance settings
Workflow inputs: `chunk_frames`, `max_parallel`, `concurrency` (keep 2 unless a benchmark shows better). GitHub runners have no GPU, so `--gl=swangle` is kept. Parallel runners shorten waiting time but use the same or more total Actions minutes.

## Local use (from `engine/`)
    node scripts/pipeline.mjs render 0
    node scripts/pipeline.mjs assemble
    FRAMES=300 CHUNK_FRAMES=100 node scripts/pipeline.mjs benchmark
Set `BROWSER_EXE` to use your own Chrome. `cp "../Weak_Dad_final_voiceover_v2 (1).mp3" public/vo.mp3` first if the voice-over changed.
