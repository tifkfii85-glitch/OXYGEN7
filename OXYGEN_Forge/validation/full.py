"""Final checks on the assembled production video."""
import json, re, subprocess
import numpy as np
from engine import render

FPS = 30

def probe(path):
    return json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-count_frames", "-show_streams", "-show_format", "-of", "json", str(path)]))

def character_errors(stats, shot_id=""):
    """A visible character whose rasterised drawing never changes is frozen."""
    out = []
    for cid, c in stats["characters"].items():
        need = max(2, c["seen"] // 15)          # at least a new drawing every half second
        if not stats["freeze"] and c["seen"] >= 30 and c["distinct"] < need:
            out.append(f"shot {shot_id}: {cid} frozen ({c['distinct']} drawings in {c['seen']} frames)")
    return out

def run(r):
    errors, warnings = [], []
    appear = {}
    for x in r.shots:
        mp4, meta = render.seg_paths(r.seg, x)
        if not render.segment_ok(r.seg, x, r.keys[x["id"]]):
            errors.append(f"shot {x['id']} missing or stale"); continue
        st = json.loads(meta.read_text())
        n = x["f1"] - x["f0"]
        if render.count_frames(mp4) != n:
            errors.append(f"shot {x['id']}: wrong frame count")
        errors += character_errors(st, x["id"])
        if st["static_run"] > FPS and not x["ins"]:
            errors.append(f"shot {x['id']} ({x['phrase']}): picture static for {st['static_run']} frames")
        dark = st["dark_frames"] - (x["f1"] - x.get("black_from", x["f1"]))
        if dark > 0:
            errors.append(f"shot {x['id']}: {dark} unplanned black frames")
        if not x["ins"]:
            for c in x["cam"].split(":")[1].split("+"):
                if c not in render.CARS and c not in st["characters"]:
                    errors.append(f"shot {x['id']} ({x['phrase']}): camera subject {c} never in view")
            for c in (x["w"] or {}):
                if c not in st["characters"]:
                    warnings.append(f"shot {x['id']} ({x['phrase']}): net-worth owner {c} off screen")
    info = probe(r.final)
    v = next(s for s in info["streams"] if s["codec_type"] == "video")
    a = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
    if (v["width"], v["height"]) != (1280, 720):
        errors.append(f"resolution {v['width']}x{v['height']}")
    if v["r_frame_rate"] != "30/1":
        errors.append(f"fps {v['r_frame_rate']}")
    if int(v["nb_read_frames"]) != r.total:
        errors.append(f"frames {v['nb_read_frames']} != {r.total}")
    want = r.total / FPS
    for name, st in (("video", v), ("audio", a)):
        if st is None or abs(float(st["duration"]) - want) > .08:
            errors.append(f"{name} duration {st and st['duration']} != {want:.3f}")
    if a is not None:                              # the delivered file itself, not the mixer settings
        if a.get("channels") != 2 or a.get("sample_rate") != "48000":
            errors.append(f"audio must be stereo 48 kHz, got {a.get('channels')} ch {a.get('sample_rate')}")
        log = subprocess.run(["ffmpeg", "-nostats", "-i", str(r.final), "-vn", "-af", "ebur128=peak=true,silencedetect=n=-55dB:d=1.5", "-f", "null", "-"],
                             capture_output=True, text=True).stderr
        lufs = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", log)[-1])
        peak = float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS", log)[-1])
        r.loudness = dict(integrated_lufs=lufs, true_peak_dbtp=peak, silences=re.findall(r"silence_start: ([\d.]+)", log))
        if not -17.5 <= lufs <= -14.5:
            errors.append(f"loudness {lufs} LUFS (target -16)")
        if peak > -1.0:
            errors.append(f"true peak {peak} dBTP")
        pcm = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(r.final), "-f", "f32le", "-ac", "2", "-ar", "8000", "-"])
        lr = np.frombuffer(pcm, np.float32).reshape(-1, 2)
        side = float(np.sqrt(np.mean((lr[:, 0] - lr[:, 1]) ** 2)))
        r.loudness["stereo_difference_rms"] = side
        if side < 1e-3:
            errors.append("audio is dual mono")
        r.log(f"audio check: {r.loudness}")
    dec = subprocess.run(["ffmpeg", "-v", "error", "-i", str(r.final), "-f", "null", "-"], capture_output=True, text=True)
    if dec.returncode or dec.stderr.strip():
        errors.append("decode errors: " + dec.stderr[:300])
    # A/V sync: the voice in the final file must line up with the source voice-over
    def pcm(p, start):
        raw = subprocess.check_output(["ffmpeg", "-v", "error", "-ss", str(start), "-t", "12", "-i", str(p), "-f", "f32le", "-ac", "1", "-ar", "8000", "-"])
        return np.frombuffer(raw, np.float32)
    offsets = []
    for start in (5, r.voice_seconds / 2, r.voice_seconds - 20):
        x, y = pcm(r.files["voiceover"], start), pcm(r.final, start)
        n = min(len(x), len(y)); size = 1 << (2 * n).bit_length()
        c = np.fft.irfft(np.fft.rfft(y[:n], size) * np.conj(np.fft.rfft(x[:n], size)), size)
        lag = int(np.argmax(c)); lag = lag if lag < size // 2 else lag - size
        offsets.append(round(lag / 8000 * 1000, 2))
    if max(map(abs, offsets)) > 40:
        errors.append(f"voice out of sync: {offsets} ms")
    # shot cuts must sit at their SRT-derived times
    for c in r.cues:
        if not any(s["f0"] / FPS <= c["start"] + .05 < s["f1"] / FPS for s in r.shots):
            errors.append(f"subtitle at {c['start']} has no shot")
    return dict(passed=not errors, errors=errors, warnings=warnings, frames=int(v["nb_read_frames"]), seconds=float(info["format"]["duration"]),
                voice_seconds=r.voice_seconds, resolution=f"{v['width']}x{v['height']}", fps=v["r_frame_rate"], voice_offset_ms=offsets,
                shots=len(r.shots), size_bytes=int(info["format"]["size"]))
