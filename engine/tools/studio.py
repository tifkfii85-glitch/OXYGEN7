#!/usr/bin/env python3
"""theZia Ai story studio. One command per production step. Run from the engine folder.
  python3 tools/studio.py setup                       install what is missing
  python3 tools/studio.py new "TITLE" 16:9 20         step 2: topic, format, longest length in minutes (0.5 = 30 s)
  python3 tools/studio.py words                       step 3: script length (work/script.txt) against the limit
  python3 tools/studio.py meta                        step 7: work/meta.json -> out/Video_metadata.txt, tags inside FINAL.mp4
  python3 tools/studio.py save | load BACKUP.zip      carry a project into a new chat (voice file not included)
  python3 tools/studio.py timing VOICE.mp3 [SCRIPT.txt]   -> public/vo.wav + work/timing.json (never trims the voice)
  python3 tools/studio.py cast kobi mina grandma ...  -> out/cast_sheet.jpg
  python3 tools/studio.py look 0 12.5 40              -> out/look.jpg  (single moments, big)
  python3 tools/studio.py check [FPS]                 -> out/check_*.jpg (contact sheets of the whole film)
  python3 tools/studio.py board                       -> out/Storyboard.pdf, scene by scene with the script
  FROM=0 TO=120 before check, preview or board        only that part, in seconds (one chapter)
  python3 tools/studio.py preview                     -> out/Moving_storyboard.mp4 (12 fps, with voice)
  python3 tools/studio.py final                       -> out/FINAL.mp4 (full size, 24 fps)
  python3 tools/studio.py pack "Film Name"            -> out/Film_Name_HD_project.zip for the user's own Windows PC
Long renders stop by themselves after about 9 minutes and print MORE. Run the same command again: it continues where it stopped."""
import sys, os, json, base64, subprocess, time, glob, shutil, textwrap, hashlib, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(ROOT); os.makedirs('out', exist_ok=True); os.makedirs('work', exist_ok=True)
BUDGET = float(os.environ.get('BUDGET', 540)); T0 = time.time()
run = lambda *a, **k: subprocess.run(list(a), check=True, **k)
def chrome():
    for p in [os.environ.get('BROWSER_EXE'), '/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser', *glob.glob(os.path.expanduser('~/.cache/ms-playwright/chromium-*/chrome-linux*/chrome')), *glob.glob('/opt/pw-browsers/chromium-*/chrome-linux*/chrome')]:
        if p and os.path.exists(p): return p
    return None
def setup():
    if not os.path.exists('node_modules/three'): run('npm', 'install', '--no-audit', '--no-fund')
    need = [m for m, i in (('playwright', 'playwright'), ('numpy', 'numpy'), ('scipy', 'scipy'), ('pillow', 'PIL')) if subprocess.run([sys.executable, '-c', f'import {i}'], capture_output=True).returncode]
    if need: run(sys.executable, '-m', 'pip', 'install', '--break-system-packages', '-q', *need)
    if not chrome(): subprocess.run([sys.executable, '-m', 'playwright', 'install', 'chromium'])
    if not chrome(): sys.exit('No Chrome found and it could not be installed. Give the user the project zip (pack) and let them render on their PC.')
def bundle():
    js = f'work/page.js'; run('node_modules/.bin/esbuild', 'tools/page.js', '--bundle', '--format=iife', '--outfile=' + js, '--log-level=error'); return js, hashlib.md5(open(js, 'rb').read()).hexdigest()[:10]
class Page:
    def __init__(s, js):
        from playwright.sync_api import sync_playwright
        s.p = sync_playwright().start(); s.b = s.p.chromium.launch(executable_path=chrome(), args=['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']); s.g = s.b.new_page()
        s.g.on('pageerror', lambda e: print('ERR', str(e)[:500], flush=True)); s.g.set_content('<canvas></canvas>'); s.g.add_script_tag(path=js)
    def ev(s, x): return s.g.evaluate(x)
    def close(s): s.b.close(); s.p.stop()
def jpg(d, path):
    if d.startswith('ERR'): print('PROBLEM', d, flush=True); return False
    open(path + '.tmp', 'wb').write(base64.b64decode(d.split(',')[1])); os.replace(path + '.tmp', path); return True
def info(js):
    p = Page(js); i = p.ev('info()'); p.close(); return i
def worker(js, folder, w, h, ss, budget, times):   # times: "name:time,name:time"
    p = Page(js); p.ev(f'go({w},{h},{ss})'); t0 = time.time(); n = 0
    for q in open(times).read().split(','):
        name, t = q.split(':'); f = f'{folder}/{name}.jpg'
        if os.path.exists(f): continue
        if time.time() - t0 > float(budget): break
        jpg(p.ev(f'fr({t},.94)'), f); n += 1
    p.close(); print(f'  {n} frames, {(time.time()-t0)/max(1,n):.2f} s each', flush=True)
def frames(js, folder, w, h, ss, items):   # returns True when every frame exists
    os.makedirs(folder, exist_ok=True); todo = [i for i in items if not os.path.exists(f'{folder}/{i[0]}.jpg')]
    if todo:
        k = min(max(1, min(4, (os.cpu_count() or 2))), len(todo)); size = (len(todo) + k - 1) // k; ps = []
        for j in range(k):
            part = todo[j * size:(j + 1) * size]
            if not part: continue
            f = f'work/part{j}.txt'; open(f, 'w').write(','.join(f'{a}:{b}' for a, b in part)); ps.append(subprocess.Popen([sys.executable, __file__, '_worker', js, folder, str(w), str(h), str(ss), str(BUDGET - (time.time() - T0)), f]))
        for q in ps: q.wait()
    left = [i for i in items if not os.path.exists(f'{folder}/{i[0]}.jpg')]
    if left: print(f'MORE: {len(items)-len(left)} of {len(items)} frames done. Run the same command again to continue.')
    return not left
def font(n, bold=1):
    from PIL import ImageFont
    for f in ([f'/usr/share/fonts/truetype/dejavu/DejaVuSans{"-Bold" if bold else ""}.ttf', f'/usr/share/fonts/truetype/liberation/LiberationSans-{"Bold" if bold else "Regular"}.ttf']):
        if os.path.exists(f): return ImageFont.truetype(f, n)
    return ImageFont.load_default(n)
INK, BG = '#2c0c72', '#fff8ec'
def small(i, w): r = i['H'] / i['W']; return w, int(round(w * r / 2) * 2)
BRAND = json.load(open('src/brand.json', encoding='utf-8'))
def project(): return json.load(open('work/project.json', encoding='utf-8')) if os.path.exists('work/project.json') else {}
def span(dur): a = float(os.environ.get('FROM', 0)); return a, max(a, min(dur, float(os.environ.get('TO', dur))))
def mmss(s): s = int(round(s)); return f'{s//60}:{s%60:02d}'
def limit(sec): return f'Up to {round(sec)} sec' if sec < 60 else f'Up to {sec/60:g} min'
def new(title, fmt, minutes):
    if fmt not in ('16:9', '9:16'): sys.exit('Format must be 16:9 or 9:16')
    sec = float(minutes) * 60; top = int(sec * 2.6)
    json.dump({'topic': title, 'format': fmt, 'max_seconds': sec, 'words': [int(top * .9), top]}, open('work/project.json', 'w', encoding='utf-8'), indent=1)
    print(f'{title} | {fmt} | {limit(sec)} | script: {int(top*.9)}-{top} words')
def words():
    pj = project(); n = len(re.findall(r"[A-Za-z0-9']+", open('work/script.txt', encoding='utf-8').read())); lo, hi = pj.get('words', [0, 10**9])
    print(f'{n} words, about {mmss(n/2.6)}. Target {lo}-{hi}:', 'OK' if lo <= n <= hi else 'TOO SHORT' if n < lo else 'TOO LONG')

def timing(vo, script=None):
    script = script or ('work/script.txt' if os.path.exists('work/script.txt') else None)
    run('ffmpeg', '-y', '-v', 'error', '-i', vo, '-af', 'apad=pad_dur=1.0', '-ar', '48000', 'public/vo.wav'); run('ffmpeg', '-y', '-v', 'error', '-i', vo, '-ac', '1', '-ar', '16000', 'work/vo16.wav')
    out = []
    try:
        from faster_whisper import WhisperModel
        m = WhisperModel('small.en', compute_type='int8'); seg, _ = m.transcribe('work/vo16.wav', word_timestamps=True, vad_filter=False)
        for s in seg:
            cur = []
            for w in s.words:
                cur.append(w)
                if re.search(r'[.?!,:;]["\']?$', w.word.strip()): out.append([round(cur[0].start, 2), round(cur[-1].end, 2), ''.join(x.word for x in cur).strip()]); cur = []
            if cur: out.append([round(cur[0].start, 2), round(cur[-1].end, 2), ''.join(x.word for x in cur).strip()])
    except Exception as e:
        print('faster-whisper not usable here (', str(e)[:90], '), using sherpa-onnx from GitHub'); out = sherpa()
    json.dump(out, open('work/timing.json', 'w'), indent=0)
    for a, b, s in out: print(f'{a:7.2f} {b:7.2f}  {s}')
    if script:
        norm = lambda s: re.findall(r"[a-z0-9']+", s.lower()); have = set(norm(' '.join(x[2] for x in out))); print('\nLines of the script that may be missing or changed in the voice-over:'); bad = 0
        for l in open(script, encoding='utf-8').read().split('\n'):
            w = norm(l)
            if len(w) > 2 and sum(q in have for q in w) / len(w) < .6: print('  ?', l.strip()); bad += 1
        if not bad: print('  none')
def sherpa():
    try: import sherpa_onnx
    except ImportError: run(sys.executable, '-m', 'pip', 'install', '--break-system-packages', '-q', 'sherpa-onnx')
    import sherpa_onnx, numpy as np, wave
    d = os.environ.get('SHERPA_DIR') or 'work/sherpa-onnx-whisper-small.en'
    if not os.path.exists(d):
        n = 'sherpa-onnx-whisper-small.en.tar.bz2'; run('curl', '-sSLf', '-o', 'work/' + n, 'https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/' + n); run('tar', 'xjf', 'work/' + n, '-C', 'work')
    f = lambda k: sorted(glob.glob(f'{d}/*{k}'))[0]; r = sherpa_onnx.OfflineRecognizer.from_whisper(encoder=f('encoder.int8.onnx'), decoder=f('decoder.int8.onnx'), tokens=f('tokens.txt'), language='en', num_threads=2)
    w = wave.open('work/vo16.wav'); sr = 16000; a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768; h = 160; e = np.array([np.sqrt((a[i:i + 400] ** 2).mean()) for i in range(0, len(a) - 400, h)]); v = e > max(.006, np.percentile(e, 95) * .05); S = []; i = 0
    while i < len(v):
        if v[i]:
            j = i; g = 0
            while j < len(v) and g < 22: g = 0 if v[j] else g + 1; j += 1
            S.append((i * h / sr, (j - g) * h / sr + .02)); i = j
        else: i += 1
    O = []
    for s, t in S:
        if t - s < .1: continue
        st = r.create_stream(); q = a[int(max(0, s - .08) * sr):int((t + .1) * sr)]; st.accept_waveform(sr, np.concatenate([np.zeros(3200, np.float32), q, np.zeros(4800, np.float32)])); r.decode_stream(st); O.append([round(s, 2), round(t, 2), st.result.text.strip()])
    return O

def cast(keys):
    from PIL import Image
    js, _ = bundle(); p = Page(js); keys = keys or p.ev('cast()'); im = []
    for k in keys:
        if jpg(p.ev(f'sheet({json.dumps(k)})'), f'work/sheet_{k}.jpg'): im.append(Image.open(f'work/sheet_{k}.jpg'))
    p.close(); n = len(im); C = 1 if n < 2 else 2; R = (n + C - 1) // C; W, H = 1500, 833; o = Image.new('RGB', (C * (W + 20) + 20, R * (H + 20) + 20), BG)
    for i, m in enumerate(im): o.paste(m.resize((W, H), Image.LANCZOS), (20 + i % C * (W + 20), 20 + i // C * (H + 20)))
    o.save('out/cast_sheet.jpg', quality=90); print('out/cast_sheet.jpg', o.size)
def look(ts):
    from PIL import Image, ImageDraw
    js, _ = bundle(); i = info(js); w, h = small(i, 960 if i['W'] >= i['H'] else 540); p = Page(js); p.ev(f'go({w},{h},1)'); C = 2 if w > h else 4; R = (len(ts) + C - 1) // C; o = Image.new('RGB', (C * w, R * h))
    for k, t in enumerate(ts):
        if jpg(p.ev(f'fr({float(t)},.94)'), 'work/look.jpg'): m = Image.open('work/look.jpg'); ImageDraw.Draw(m).text((10, h - 40), f'{float(t):.2f}s', fill='white', stroke_width=3, stroke_fill='black', font=font(26)); o.paste(m, (k % C * w, k // C * h))
    p.close(); o.save('out/look.jpg', quality=90); print('out/look.jpg')
def check(fps=2):
    from PIL import Image, ImageDraw
    js, v = bundle(); i = info(js); land = i['W'] >= i['H']; w, h = small(i, 480 if land else 270); fd = f'work/c_{v}'; lo, hi = span(i['dur']); it = [(f'{k:05d}', round((k + .5) / fps, 4)) for k in range(int(lo * fps), int(hi * fps))]
    if not frames(js, fd, w, h, 1, it): return
    C = 8 if land else 14; tw = 300 if land else 172; th = tw * h // w; N = C * (12 if land else 7)
    for f in glob.glob('out/check_*.jpg'): os.remove(f)
    for pg in range((len(it) + N - 1) // N):
        a = it[pg * N:pg * N + N]; o = Image.new('RGB', (C * tw, th * ((len(a) + C - 1) // C)))
        for k, (n, t) in enumerate(a): m = Image.open(f'{fd}/{n}.jpg').resize((tw, th)); ImageDraw.Draw(m).text((4, th - 18), f'{t:.2f}', fill='white', stroke_width=2, stroke_fill='black', font=font(13)); o.paste(m, (k % C * tw, k // C * th))
        o.save(f'out/check_{pg}.jpg', quality=88); print(f'out/check_{pg}.jpg')
def scenes(i):
    """One scene = one paragraph of work/script.txt, placed in time by matching its words to the voice-over."""
    import difflib
    norm = lambda t: re.findall(r"[a-z0-9']+", t.lower())
    heard = json.load(open('work/timing.json')) if os.path.exists('work/timing.json') else [[s['t'], s['t'] + s['dur'], s['line']] for s in i['shots']]
    hw, ht = [], []
    for a, b, text in heard:
        w = norm(text)
        for k, x in enumerate(w): hw.append(x); ht.append(a + (b - a) * k / len(w))
    if os.path.exists('work/script.txt'):
        paras = [' '.join(p.split()) for p in re.split(r'\n\s*\n', open('work/script.txt', encoding='utf-8').read()) if p.strip()]
    else:   # no script file: a new scene at every change of place
        paras = []; last = None
        for s in i['shots']:
            if s['set'] != last: paras.append(s['line']); last = s['set']
            else: paras[-1] += ' ' + s['line']
    sw, own = [], []
    for n, p in enumerate(paras):
        for x in norm(p): sw.append(x); own.append(n)
    start = [None] * len(paras)
    for m in difflib.SequenceMatcher(None, sw, hw, autojunk=False).get_matching_blocks():
        for k in range(m.size):
            n = own[m.a + k]
            if start[n] is None and (m.size > 1 or len(paras) == 1): start[n] = ht[m.b + k]
    if paras: start[0] = 0.0
    unsure = [n + 1 for n, t in enumerate(start) if t is None]
    for n in range(1, len(paras)):   # a paragraph that was not found sits between its neighbours
        if start[n] is None:
            nxt = next((t for t in start[n + 1:] if t is not None), ht[-1] if ht else i['dur']); start[n] = (start[n - 1] + nxt) / 2
        start[n] = max(start[n], start[n - 1])
    if unsure: print('CHECK: could not place scene(s) in the voice-over, time is estimated:', unsure)
    return [{'n': n + 1, 'a': start[n], 'b': min(i['dur'], start[n + 1] if n + 1 < len(paras) else i['dur']), 'text': p} for n, p in enumerate(paras)]
def wrap(d, text, f, width):
    out, line = [], ''
    for w in text.split():
        t = (line + ' ' + w).strip()
        if d.textlength(t, font=f) > width and line: out.append(line); line = w
        else: line = t
    return out + [line] if line else out
def board():
    from PIL import Image, ImageDraw
    js, v = bundle(); i = info(js); pj = project(); land = i['W'] >= i['H']; w, h = small(i, 960 if land else 540)
    lo, hi = span(i['dur']); S = [x for x in scenes(i) if x['b'] > x['a'] and x['b'] > lo and x['a'] < hi]
    per = 3 if land else 5; need = {}
    for x in S:
        ks = [k for k, s in enumerate(i['shots']) if x['a'] <= s['t'] + s['dur'] / 2 < x['b']]
        if not ks: ks = [max([k for k, s in enumerate(i['shots']) if s['t'] <= x['a'] + .01] or [0])]
        x['shots'] = len(ks); x['pick'] = ks if len(ks) <= per else [ks[round(j * (len(ks) - 1) / (per - 1))] for j in range(per)]
        for k in x['pick']: s = i['shots'][k]; need[k] = (f'{k:04d}', round(s['t'] + s['dur'] * s['still'], 4))
    if not frames(js, f'work/b_{v}', w, h, 1, list(need.values())): return
    W, H, M = 1240, 1754, 60; inner = W - 2 * M; cw = (inner - (per - 1) * 14) // per; ch = cw * h // w
    title = pj.get('topic') or i['title'] or 'Storyboard'; probe = ImageDraw.Draw(Image.new('RGB', (10, 10))); ft = font(26, 0)
    head = wrap(probe, title, font(40), inner - 260); TOP = 190 + 48 * len(head)
    for x in S: x['lines'] = wrap(probe, x['text'], ft, inner - 30); x['h'] = 56 + ch + 58 + 36 * len(x['lines']) + 34
    pages, y = [], H
    def page():
        o = Image.new('RGB', (W, H), 'white'); d = ImageDraw.Draw(o); d.rectangle((0, 0, W, 14), fill=INK)
        d.text((M, 46), BRAND['name'], font=font(34), fill='#d23a24'); d.text((W - M, 56), 'STORYBOARD', font=font(24), fill=INK, anchor='ra')
        for j, l in enumerate(head): d.text((M, 100 + j * 48), ('Topic: ' if j == 0 else '') + l, font=font(40), fill=INK)
        yy = 112 + 48 * len(head)
        total = mmss(i['dur']) + (f"  (limit: {limit(pj['max_seconds']).lower()})" if pj.get('max_seconds') else '')
        d.text((M, yy), f"Duration: {total}   |   Format: {'16:9' if land else '9:16'}   |   Scenes: {len(S)}", font=font(24, 0), fill='#5c4a78'); d.line((M, yy + 48, W - M, yy + 48), fill=INK, width=3)
        pages.append(o); return o, d
    for x in S:
        if y + min(x['h'], H - TOP - 90) > H - 70: o, d = page(); y = TOP
        d.rounded_rectangle((M, y, W - M, y + 44), 8, fill=INK)
        d.text((M + 16, y + 22), f"Scene {x['n']}", font=font(26), fill='white', anchor='lm')
        d.text((W - M - 16, y + 22), f"{mmss(x['a'])} - {mmss(x['b'])}   |   {x['b']-x['a']:.0f} sec   |   {x['shots']} shot{'s' if x['shots'] > 1 else ''}", font=font(22, 0), fill='white', anchor='rm')
        y += 56
        for j, k in enumerate(x['pick']):
            px = M + j * (cw + 14); o.paste(Image.open(f'work/b_{v}/{k:04d}.jpg').resize((cw, ch), Image.LANCZOS), (px, y)); d.rectangle((px, y, px + cw, y + ch), outline=INK, width=2)
            d.text((px, y + ch + 6), mmss(i['shots'][k]['t']), font=font(19, 0), fill='#d23a24')
        y += ch + 38; d.text((M, y), 'Script', font=font(22), fill='#d23a24'); y += 32
        for l in x['lines']:
            if y > H - 100: o, d = page(); y = TOP
            d.text((M + 15, y), l, font=ft, fill='#1c1430'); y += 36
        y += 22
    if not pages: sys.exit('No scenes in this range.')
    for n, o in enumerate(pages): d = ImageDraw.Draw(o); d.text((M, H - 46), BRAND['url'], font=font(19, 0), fill='#8a7ca8'); d.text((W - M, H - 46), f'Page {n+1} of {len(pages)}', font=font(19, 0), fill='#8a7ca8', anchor='ra')
    for f in glob.glob('out/board_*.jpg'): os.remove(f)
    for n, o in enumerate(pages): o.save(f'out/board_{n}.jpg', quality=90)
    pages[0].save('out/Storyboard.pdf', save_all=True, append_images=pages[1:], resolution=150, quality=90); print(f'out/Storyboard.pdf  {len(pages)} pages, {len(S)} scenes')
def encode(i, fd, fps, out, extra, lo=0, hi=None):
    a = []; f = []; hi = i['dur'] if hi is None else hi; seek = ['-ss', f'{lo:.3f}'] if lo else []
    if i['audio']: a += [*seek, '-i', 'public/' + i['audio']]; f.append('[1:a]aresample=48000,aformat=channel_layouts=stereo[v]')
    if i['sfx'] and os.path.exists('public/' + i['sfx']): n = a.count('-i') + 1; a += [*seek, '-i', 'public/' + i['sfx']]; f.append(f"[{n}:a]aresample=48000,aformat=channel_layouts=stereo,volume={i['sfxVolume']}[s]")
    m = (['-filter_complex', ';'.join(f) + (';[v][s]amix=2:normalize=0,alimiter=limit=.97:level=0[o]' if len(f) == 2 else ''), '-map', '0:v', '-map', '[o]' if len(f) == 2 else ('[v]' if i['audio'] else '[s]'), '-c:a', 'aac', '-b:a', '192k'] if f else [])
    run('ffmpeg', '-y', '-v', 'error', '-framerate', str(fps), '-start_number', str(int(round(lo * fps))), '-i', f'{fd}/%05d.jpg', *a, *m, '-c:v', 'libx264', '-pix_fmt', 'yuv420p', *extra, '-t', f"{hi - lo:.3f}", '-movflags', '+faststart', out); print(out, f'{os.path.getsize(out)/1e6:.0f} MB')
def video(final):
    js, v = bundle(); i = info(js); land = i['W'] >= i['H']; fps = i['fps'] if final else 12; w, h = (i['W'], i['H']) if final else small(i, 960 if land else 540); ss = float(os.environ.get('SS', 1)); fd = f'work/{"f" if final else "p"}_{v}'
    lo, hi = (0, i['dur']) if final else span(i['dur']); k0 = int(round(lo * fps)); k1 = int(round(hi * fps))
    if frames(js, fd, w, h, ss, [(f'{k:05d}', round(k / fps, 5)) for k in range(k0, k1)]):
        encode(i, fd, fps, 'out/FINAL.mp4' if final else 'out/Moving_storyboard.mp4', ['-crf', '16', '-preset', 'medium'] if final else ['-b:v', '1800k'], k0 / fps, k1 / fps)
        if final and os.path.exists('work/meta.json'): meta()
def tags_of(m):   # the fields written inside the mp4 file
    return {'title': m['title'], 'artist': BRAND['name'], 'album_artist': BRAND['name'], 'comment': m['description'], 'description': m['description'], 'keywords': ', '.join(m['tags']), 'copyright': BRAND['name']}
def read_meta():
    m = json.load(open('work/meta.json', encoding='utf-8'))
    for k in ('title', 'description', 'tags', 'hashtags'):
        if not m.get(k): sys.exit(f'work/meta.json needs "{k}"')
    if BRAND['name'].lower() not in m['description'].lower(): m['description'] += f"\n\n{BRAND['name']}: {BRAND['url']}"
    if BRAND['name'].lower() not in [t.lower() for t in m['tags']]: m['tags'] = [BRAND['name']] + m['tags']
    return m
def meta():
    m = read_meta(); tags = ', '.join(m['tags']); hashes = ' '.join('#' + h.lstrip('#') for h in m['hashtags'])
    for bad, why in ((len(m['title']) > 100, 'title is over 100 characters'), (len(m['description'] + hashes) > 4900, 'description is too long'), (len(tags) > 500, 'tags are over 500 characters')):
        if bad: print('PROBLEM (YouTube limit):', why)
    open('out/Video_metadata.txt', 'w', encoding='utf-8').write(f"{BRAND['name']}\n\nTITLE\n{m['title']}\n\nDESCRIPTION\n{m['description']}\n\n{hashes}\n\nTAGS\n{tags}\n")
    print('out/Video_metadata.txt')
    if os.path.exists('out/FINAL.mp4'):
        extra = []
        for k, val in tags_of(m).items(): extra += ['-metadata', f'{k}={val}']
        run('ffmpeg', '-y', '-v', 'error', '-i', 'out/FINAL.mp4', '-map', '0', '-c', 'copy', '-movflags', '+faststart', *extra, 'out/tagged.mp4'); os.replace('out/tagged.mp4', 'out/FINAL.mp4'); print('tags written inside out/FINAL.mp4')
KEEP = ['work/project.json', 'work/script.txt', 'work/timing.json', 'work/meta.json', 'work/my_sfx.py', 'src/film', 'src/engine', 'src/brand.json']
def save():
    import zipfile
    with zipfile.ZipFile('out/Project_backup.zip', 'w', zipfile.ZIP_DEFLATED) as z:
        for k in KEEP:
            for f in ([k] if os.path.isfile(k) else [os.path.join(r, n) for r, _, ns in os.walk(k) for n in ns]):
                if os.path.exists(f) and '/examples/' not in f: z.write(f)
    print('out/Project_backup.zip  (keep your voice file too)')
def load(path):
    import zipfile
    with zipfile.ZipFile(path) as z:
        ok = [n for n in z.namelist() if (n in KEEP or n.startswith(('src/film/', 'src/engine/'))) and '..' not in n.split('/')]
        z.extractall(members=ok)
    print(f'{len(ok)} files restored. Run timing again with the voice file.')
def pack(name):
    js, _ = bundle(); i = info(js); n = re.sub(r'[^A-Za-z0-9]+', '_', name).strip('_'); d = f'work/{n}_HD_project'; shutil.rmtree(d, ignore_errors=True); os.makedirs(d + '/public')
    for f in ('package.json', 'package-lock.json'): shutil.copy(f, d)
    shutil.copytree('src', d + '/src', ignore=shutil.ignore_patterns('examples')); shutil.copytree('scripts', d + '/scripts')
    for f in (i['audio'], i['sfx']):
        if f: shutil.copy('public/' + f, d + '/public')
    a = min(int(i['dur'] / 3 * i['fps']), max(0, int((i['dur'] - 10) * i['fps']))); b = min(int(i['dur'] * i['fps']) - 1, a + 10 * i['fps']); head = '@echo off\ncd /d "%~dp0"\nwhere node >nul 2>nul || (echo Install Node.js LTS from nodejs.org first & pause & exit /b 1)\nif not exist node_modules call npm install || (pause & exit /b 1)\nif not exist out mkdir out\n'
    B = {'1_TEST_10_SECONDS.bat': head + f'call npx remotion render src/index.js Film out/test_10_seconds.mp4 --frames={a}-{b} --scale=0.6667 --gl=angle --concurrency=2 --crf=18 --timeout=300000\nif errorlevel 1 (echo Test failed. Send a photo of this window to your AI assistant.) else (echo Done & start "" out)\npause\n', '2_RENDER_FULL_VIDEO.bat': head + f'call npx remotion render src/index.js Film out/{n}_HD.mp4 --gl=angle --concurrency=2 --crf=16 --timeout=300000\nif errorlevel 1 (echo Render failed. Send a photo of this window to your AI assistant.) else (echo Done: out\\{n}_HD.mp4 & start "" out)\npause\n', '3_PREVIEW_IN_BROWSER.bat': head + 'call npx remotion studio src/index.js\npause\n',
         'README.txt': f"{BRAND['name']}\n{name}\n{i['W']}x{i['H']}, {i['fps']} fps, {int(i['dur']//60)} min {int(i['dur']%60)} s\n\n1. Install Node.js LTS from nodejs.org (only once).\n2. Unzip this folder. Do not run it from inside the zip.\n3. Double-click 1_TEST_10_SECONDS.bat. Keep the internet on the first time.\n4. If the test looks right, double-click 2_RENDER_FULL_VIDEO.bat.\n5. The video appears in the out folder: {n}_HD.mp4\n\nSound effects louder or softer: src/film/film.js, sfxVolume (0.7 softer, 1.3 louder, 0 off).\nSlow PC: src/Film.jsx, change 1.5 to 1 in the SS line.\n"}
    if os.path.exists('work/meta.json'):   # tag the video after the PC render, using the ffmpeg that comes with Remotion
        m = read_meta(); os.makedirs(d + '/tools')
        open(d + '/tools/tag.mjs', 'w', encoding='utf-8').write("import {spawnSync} from 'child_process'; import {renameSync} from 'fs';\nconst file = process.argv[2], tags = " + json.dumps(tags_of(m)) + ";\nconst args = ['remotion', 'ffmpeg', '-y', '-i', file, '-map', '0', '-c', 'copy', ...Object.entries(tags).flatMap(([k, v]) => ['-metadata', k + '=' + v]), 'out/tagged.mp4'];\nconst r = spawnSync(process.execPath, ['node_modules/@remotion/cli/remotion-cli.js', ...args.slice(1)], {stdio: 'inherit'});\nif (r.status === 0) renameSync('out/tagged.mp4', file); else console.log('Video is fine, only the tags were not written.');\n")
        B['2_RENDER_FULL_VIDEO.bat'] = B['2_RENDER_FULL_VIDEO.bat'].replace('(echo Done: ', f'(node tools/tag.mjs out/{n}_HD.mp4 & echo Done: ')
        if os.path.exists('out/Video_metadata.txt'): shutil.copy('out/Video_metadata.txt', d)
    for f, t in B.items(): open(f'{d}/{f}', 'w', newline='').write(t.replace('\n', '\r\n'))
    z = f'out/{n}_HD_project'; shutil.make_archive(z, 'zip', 'work', os.path.basename(d)); print(z + '.zip', f'{os.path.getsize(z + ".zip")/1e6:.0f} MB')
if __name__ == '__main__':
    a = sys.argv[1:] or ['help']; c = a[0]
    if c == '_worker': worker(*a[1:]); sys.exit()
    if c in ('help', '-h', '--help'): print(__doc__); sys.exit()
    if c not in ('timing', 'new', 'words', 'meta', 'save', 'load'): setup()
    {'setup': lambda: print('ready, browser:', chrome()), 'timing': lambda: timing(*a[1:]), 'cast': lambda: cast(a[1:]), 'look': lambda: look(a[1:]), 'check': lambda: check(float(a[1]) if len(a) > 1 else 2), 'board': board, 'new': lambda: new(*a[1:4]), 'words': words, 'meta': meta, 'save': save, 'load': lambda: load(a[1]), 'preview': lambda: video(False), 'final': lambda: video(True), 'pack': lambda: pack(a[1])}[c]()
