"""SRT parsing and alignment of cue boundaries to real pauses in the voice-over."""
import re, subprocess

def _sec(s):
    h, m, r = s.replace(",", ".").split(":")
    return int(h) * 3600 + int(m) * 60 + float(r)

def parse(path):
    text = open(path, encoding="utf-8-sig").read().replace("\r", "")
    cues = []
    for block in re.split(r"\n\s*\n", text.strip()):
        m = re.search(r"(\S+) --> (\S+)\n(.*)", block, re.S)
        if m:
            cues.append({"start": _sec(m[1]), "end": _sec(m[2]), "text": " ".join(m[3].split())})
    return cues

def silences(audio, db=-35, dur=.3):
    r = subprocess.run(["ffmpeg", "-i", audio, "-af", f"silencedetect=n={db}dB:d={dur}", "-f", "null", "-"],
                       capture_output=True, text=True, check=True).stderr
    a = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r)]
    b = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r)]
    return list(zip(a, b))

def align(cues, gaps, window=1.0):
    """Snap a boundary to a pause only where the earlier cue ends with punctuation."""
    out = [dict(c) for c in cues]
    for i in range(len(out) - 1):
        if out[i]["text"][-1:] in ".?!,":
            t = out[i]["end"]
            near = [g for g in gaps if abs((g[0] + g[1]) / 2 - t) <= window]
            if near:
                g = min(near, key=lambda g: abs((g[0] + g[1]) / 2 - t))
                m = round((g[0] + g[1]) / 2, 3)
                if out[i]["start"] < m < out[i + 1]["end"]:
                    out[i]["end"] = out[i + 1]["start"] = m
    return out
