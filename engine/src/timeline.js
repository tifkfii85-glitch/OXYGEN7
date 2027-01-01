// Re-times the built film to the output frame rate. No art, camera or animation code is changed.
export const OUTPUT_FPS = 30;
export function retime(film, fps = OUTPUT_FPS) {
  const src = film.fps, shots = film.shots;
  if (src === fps) return film;
  // end of the voice-over timeline, on the source frame grid
  const end = (Math.round(shots[0].T0 * src) + Math.round(shots.reduce((a, s) => a + s.dur, 0) * src)) / src;
  // The first shot starts at 0 (it used to start at its first cue, which put the whole picture early).
  const starts = shots.map((s, i) => (i ? Math.round(s.T0 * fps) : 0));
  shots.forEach((s, i) => { s.dur = ((i + 1 < shots.length ? starts[i + 1] : Math.round(end * fps)) - starts[i]) / fps; });
  const first = shots[0], lead = first.T0, {chars, update} = first;
  first.chars = t => chars(t - lead);
  first.update = c => update({...c, t: c.t - lead});
  film.fps = fps;
  return film;
}
export const totalFrames = film => Math.round(film.shots.reduce((a, s) => a + s.dur, 0) * film.fps);
