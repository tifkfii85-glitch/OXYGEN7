// Chunked, resumable render.  node scripts/pipeline.mjs plan | render <i> | assemble | benchmark
import {execFileSync as run} from 'child_process'; import {createHash} from 'crypto';
import {readFileSync as read, writeFileSync as write, readdirSync, mkdirSync, rmSync, existsSync, statSync, appendFileSync} from 'fs';
import {film as source} from '../src/film/film.js'; import {retime, totalFrames} from '../src/timeline.js';
const env = process.env, film = retime(source), FPS = film.fps;
const TOTAL = Math.min(+env.FRAMES || Infinity, totalFrames(film)), CHUNK = +env.CHUNK_FRAMES || 600;
const CONCURRENCY = +env.CONCURRENCY || 2, SRT = '../Weak_Dad_final_voiceover_v2.srt', WORK = env.WORK || 'work/render';
const chunks = Array.from({length: Math.ceil(TOTAL / CHUNK)}, (_, i) => ({i, start: i * CHUNK, end: Math.min(TOTAL, (i + 1) * CHUNK) - 1}));
const sh = (cmd, args, o = {}) => run(cmd, args, {encoding: 'utf8', maxBuffer: 1 << 28, ...o});
const sha = data => createHash('sha256').update(data).digest('hex');
const files = d => readdirSync(d, {withFileTypes: true}).flatMap(e => (e.isDirectory() ? files(`${d}/${e.name}`) : [`${d}/${e.name}`])).sort();
// everything that can change a pixel. Audio and subtitles are added at assembly, so they are not part of it.
const inputs = [...files('src'), ...files('public').filter(f => !/\.(mp3|wav)$/.test(f)), 'package-lock.json', 'scripts/pipeline.mjs'];
const FP = sha(inputs.map(f => f + sha(read(f))).join() + `${TOTAL}/${CHUNK}`).slice(0, 16);
const name = c => `chunk-${FP}-${String(c.i).padStart(4, '0')}`, dir = c => `${WORK}/${name(c)}`;
const probe = (f, stream, entries, extra = []) => JSON.parse(sh('ffprobe', ['-v', 'error', ...extra, '-select_streams', stream, '-show_entries', entries, '-of', 'json', f]));

function checkVideo(f, frames) {
  const s = probe(f, 'v:0', 'stream=codec_name,width,height,r_frame_rate').streams[0];
  if (s.codec_name !== 'h264' || s.width !== 1920 || s.height !== 1080 || s.r_frame_rate !== `${FPS}/1`) throw new Error(`${f}: wrong format ${JSON.stringify(s)}`);
  const pts = probe(f, 'v:0', 'packet=pts_time').packets.map(p => +p.pts_time).sort((a, b) => a - b);
  if (pts.length !== frames) throw new Error(`${f}: ${pts.length} frames, expected ${frames}`);
  pts.forEach((t, k) => { if (Math.abs(t - pts[0] - k / FPS) > 0.002) throw new Error(`${f}: missing or duplicated frame at ${k}`); });
}
function valid(c) {
  try {
    const m = JSON.parse(read(`${dir(c)}/manifest.json`)), f = `${dir(c)}/chunk.mp4`;
    if (m.fp !== FP || m.start !== c.start || m.end !== c.end || m.sha256 !== sha(read(f))) return false;
    checkVideo(f, c.end - c.start + 1); return true;
  } catch { return false; }
}
// artifacts of earlier runs. Only ones made by this repository itself are trusted (not by forks).
function findArtifact(c) {
  if (!env.GITHUB_REPOSITORY || !env.GH_TOKEN) return null;
  const list = JSON.parse(sh('gh', ['api', `repos/${env.GITHUB_REPOSITORY}/actions/artifacts?name=${name(c)}&per_page=100`])).artifacts;
  return list.find(a => !a.expired && a.workflow_run?.head_repository_id === +env.GITHUB_REPOSITORY_ID) || null;
}
function restore(c) {
  if (valid(c)) return true;
  const a = findArtifact(c); if (!a) return false;
  mkdirSync(dir(c), {recursive: true});
  write(`${dir(c)}.zip`, run('gh', ['api', `repos/${env.GITHUB_REPOSITORY}/actions/artifacts/${a.id}/zip`], {maxBuffer: 1 << 30}));
  sh('unzip', ['-o', '-q', `${dir(c)}.zip`, '-d', dir(c)]); rmSync(`${dir(c)}.zip`);
  return valid(c);
}
const GL = env.GL || 'swangle';
const remotion = (args, o) => sh('npx', ['remotion', ...args], {stdio: 'inherit', ...o});
const browser = env.BROWSER_EXE ? [`--browser-executable=${env.BROWSER_EXE}`] : [];
function bundle() { const dir = env.BUNDLE_DIR || `${WORK}/bundle-${FP}`; if (!existsSync(`${dir}/index.html`)) remotion(['bundle', 'src/index.js', `--out-dir=${dir}`]); return dir; }
function renderRange(start, end, out) {
  console.log(`renderRange ${start}-${end} -> ${out} (gl=${GL}, concurrency=${CONCURRENCY})`);
  remotion(['render', bundle(), 'Film', out, `--frames=${start}-${end}`, '--muted', '--codec=h264', `--gl=${GL}`, `--concurrency=${CONCURRENCY}`, '--timeout=300000', ...browser]);
}
function render(c) {
  if (restore(c)) { console.log(`chunk ${c.i}: already complete, skipped`); return false; }
  mkdirSync(dir(c), {recursive: true});
  for (let attempt = 1; ; attempt++) {
    try {
      const t0 = Date.now(), f = `${dir(c)}/chunk.mp4`;
      console.log(`chunk ${c.i + 1}/${chunks.length}: frames ${c.start}-${c.end}, attempt ${attempt}`);
      renderRange(c.start, c.end, f); checkVideo(f, c.end - c.start + 1);
      write(`${dir(c)}/manifest.json`, JSON.stringify({fp: FP, ...c, sha256: sha(read(f)), seconds: (Date.now() - t0) / 1000}));
      return true;
    } catch (e) { console.error(`chunk ${c.i} failed: ${e.message}`); if (attempt === 3) throw e; }
  }
}
const cues = text => [...text.matchAll(/(\d\d:\d\d:\d\d,\d{3}) --> (\d\d:\d\d:\d\d,\d{3})/g)].map(m => m.slice(1).map(s => { const [h, mi, sec] = s.replace(',', '.').split(':'); return h * 3600 + mi * 60 + +sec; }));
function assemble(out = env.OUT || 'out/FINAL.mp4') {
  const missing = chunks.filter(c => !restore(c)).map(c => c.i);
  if (missing.length) throw new Error(`missing or invalid chunks: ${missing.join(', ')}`);
  mkdirSync('out', {recursive: true});
  write(`${WORK}/list.txt`, chunks.map(c => `file '${name(c)}/chunk.mp4'`).join('\n'));
  const video = `${WORK}/video.mp4`, seconds = TOTAL / FPS;
  sh('ffmpeg', ['-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', `${WORK}/list.txt`, '-c', 'copy', video]);
  checkVideo(video, TOTAL);
  // audio is encoded exactly once, here
  const tracks = [film.audio, film.sfx].filter(Boolean), st = (i, vol) => `[${i}:a]pan=stereo|c0=c0|c1=c${film.audioChannels === 2 ? 1 : 0},volume=${vol},aresample=48000`;
  const graph = tracks.length === 2 ? `${st(1, 1)}[v];${st(2, film.sfxVolume)}[s];[v][s]amix=2:normalize=0,apad[a]` : `${st(1, 1)},apad[a]`;
  sh('ffmpeg', ['-y', '-v', 'error', '-i', video, ...tracks.flatMap(t => ['-i', `public/${t}`]), '-i', SRT, '-filter_complex', graph,
    '-map', '0:v', '-map', '[a]', '-map', `${tracks.length + 1}:s`, '-c:v', 'copy', '-c:a', 'aac', '-b:a', '320k', '-c:s', 'mov_text', '-metadata:s:s:0', 'language=eng', '-t', seconds.toFixed(6), '-movflags', '+faststart', out]);
  checkVideo(out, TOTAL);
  const audio = +probe(out, 'a:0', 'stream=duration').streams[0].duration;
  if (Math.abs(audio - seconds) > 0.05) throw new Error(`audio is ${audio}s, picture ${seconds}s`);
  const got = cues(sh('ffmpeg', ['-v', 'error', '-i', out, '-map', '0:s:0', '-f', 'srt', '-'])), want = cues(read(SRT, 'utf8')).filter(q => q[0] < seconds);
  if (got.length !== want.length || got.some((q, k) => Math.abs(q[0] - want[k][0]) > 0.002 || (want[k][1] <= seconds && Math.abs(q[1] - want[k][1]) > 0.002))) throw new Error('subtitle timestamps differ from the SRT file');
  const report = {out, frames: TOTAL, fps: FPS, seconds, audioSeconds: audio, subtitles: got.length, bytes: statSync(out).size};
  console.log(JSON.stringify(report)); return report;
}
// interrupted render -> resume -> assemble, then compare with one single-pass render of the same frames
function benchmark() {
  if (!env.FRAMES) throw new Error('set FRAMES for a benchmark');
  rmSync(WORK, {recursive: true, force: true}); mkdirSync(WORK, {recursive: true});
  const t0 = Date.now(); bundle(); render(chunks[0]);
  const c = chunks[1]; mkdirSync(dir(c), {recursive: true}); write(`${dir(c)}/chunk.mp4`, read(`${dir(chunks[0])}/chunk.mp4`).subarray(0, 5000)); // a half-written chunk
  const before = statSync(`${dir(chunks[0])}/chunk.mp4`).mtimeMs, rendered = chunks.map(render);
  if (rendered[0] || !rendered[1] || statSync(`${dir(chunks[0])}/chunk.mp4`).mtimeMs !== before) throw new Error('resume test failed');
  const report = {...assemble('out/BENCHMARK.mp4'), chunkedSeconds: (Date.now() - t0) / 1000, concurrency: CONCURRENCY};
  const t1 = Date.now(), single = `${WORK}/single.mp4`; renderRange(0, TOTAL - 1, single); report.singlePassSeconds = (Date.now() - t1) / 1000;
  sh('ffmpeg', ['-v', 'error', '-i', 'out/BENCHMARK.mp4', '-i', single, '-lavfi', `[0:v][1:v]psnr=stats_file=${WORK}/psnr.txt`, '-f', 'null', '-']);
  const psnr = read(`${WORK}/psnr.txt`, 'utf8').trim().split('\n').map(l => { const v = l.match(/psnr_avg:(\S+)/)[1]; return v === 'inf' ? 999 : +v; });
  report.minPsnrVsSinglePass = Math.min(...psnr);
  if (psnr.length !== TOTAL || report.minPsnrVsSinglePass < 40) throw new Error(`chunked and single-pass pictures differ: ${report.minPsnrVsSinglePass} dB over ${psnr.length} frames`);
  report.resume = 'passed';
  write('out/benchmark.json', JSON.stringify(report, null, 2)); console.log(JSON.stringify(report, null, 2));
}
const [cmd, arg] = process.argv.slice(2);
if (cmd === 'plan') {
  const todo = chunks.filter(c => !findArtifact(c)).map(c => c.i);
  console.log(`fingerprint ${FP}: ${TOTAL} frames, ${chunks.length} chunks, ${chunks.length - todo.length} already complete, ${todo.length} to render`);
  if (env.GITHUB_OUTPUT) appendFileSync(env.GITHUB_OUTPUT, `todo=${JSON.stringify(todo)}\nfingerprint=${FP}\n`);
} else if (cmd === 'render') { render(chunks[+arg]); appendFileSync(env.GITHUB_OUTPUT || '/dev/null', `name=${name(chunks[+arg])}\ndir=engine/${dir(chunks[+arg])}\n`); }
else if (cmd === 'assemble') assemble();
else if (cmd === 'benchmark') benchmark();
else throw new Error('usage: pipeline.mjs plan | render <i> | assemble | benchmark');
