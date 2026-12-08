"""Une la voz de Beli (un MP3 con todo el narrador + un MP3 por bolita) en out/voice.wav con las pausas de la skill,
y saca out/timeline.json con el tiempo de cada palabra del guion (Whisper medium, alineado con el texto).
  python3 tools/timeline_lx.py NARRADOR.mp3 DIR_BOLITAS
"""
import json, sys, os, subprocess, difflib, re
import numpy as np
sys.path.insert(0, '/home/claude/lx/tools'); from guion import LINES
from fake_tl import pause
SR = 48000
MODEL = os.environ.get('WHISPER', '/home/claude/whisper-medium')
def load(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', str(SR), '-f', 's16le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768
def norm(w): return re.sub(r'[^a-záéíóúüñ0-9]', '', w.lower())
_model = None
def whisper(a):
    global _model
    from faster_whisper import WhisperModel
    if _model is None: _model = WhisperModel(MODEL, device='cpu', compute_type='int8')
    import scipy.signal as ss
    a16 = ss.resample_poly(a, 1, 3).astype(np.float32)
    segs, _ = _model.transcribe(a16, language='es', word_timestamps=True, beam_size=5, vad_filter=False,
                                initial_prompt='¿Qué exporta Latinoamérica? México, Guatemala, cardamomo, Itaipú, Kazajistán.')
    return [dict(w=w.word.strip(), s=w.start, e=w.end) for s in segs for w in s.words]
def trim(a, db=-45):
    thr = 10 ** (db / 20); env = np.convolve(np.abs(a), np.ones(480) / 480, 'same'); idx = np.where(env > thr)[0]
    if not len(idx): return a, 0
    i0 = max(0, idx[0] - 960); i1 = min(len(a), idx[-1] + 2400); return a[i0:i1], i0 / SR

narr_path, bdir = sys.argv[1], sys.argv[2]
A = load(narr_path)
ww = json.load(open('/tmp/lx_ww.json')) if os.path.exists('/tmp/lx_ww.json') and os.environ.get('REUSE') else whisper(A)
json.dump(ww, open('/tmp/lx_ww.json', 'w'), ensure_ascii=False)
narr = [(i, t) for i, t in LINES if not i.startswith('c_')]
toks = [(i, w) for i, t in narr for w in t.replace('...', '… ').split()]
sa = [norm(w) for _, w in toks]; sb = [norm(x['w']) for x in ww]
sm = difflib.SequenceMatcher(None, sa, sb, autojunk=False)
tm = [None] * len(toks)
for a0, b0, n in sm.get_matching_blocks():
    for k in range(n): tm[a0 + k] = (ww[b0 + k]['s'], ww[b0 + k]['e'])
# fuzzy para los no casados: misma posición relativa entre vecinos casados
for op, i1, i2, j1, j2 in sm.get_opcodes():
    if op == 'replace' and i2 - i1 == j2 - j1:
        for k in range(i2 - i1): tm[i1 + k] = (ww[j1 + k]['s'], ww[j1 + k]['e'])
miss = sum(1 for x in tm if x is None); print('palabras sin casar', miss, 'de', len(tm))
print('SIN CASAR:', [toks[k] for k,x in enumerate(tm) if x is None])
known = [k for k, x in enumerate(tm) if x]
for k in range(len(tm)):
    if tm[k] is None:
        prv = max([j for j in known if j < k], default=None); nxt = min([j for j in known if j > k], default=None)
        s0 = tm[prv][1] if prv is not None else 0.0; s1 = tm[nxt][0] if nxt is not None else len(A) / SR
        na = (nxt if nxt is not None else len(tm)) - (prv if prv is not None else -1)
        pos = k - (prv if prv is not None else -1); s = s0 + (s1 - s0) * (pos - 0.5) / na; tm[k] = (s, s + 0.2)
# montaje: cada línea del narrador se corta de su sitio; las bolitas se insertan; pausas de la skill
out = []; lines = []; t = 0.0; prev = None; k = 0
byline = {}
for (lid, w), x in zip(toks, tm): byline.setdefault(lid, []).append((w, x))
for lid, text in LINES:
    t += pause(prev, lid); prev = lid
    if lid.startswith('c_'):
        a, _ = trim(load(os.path.join(bdir, lid[2:] + '.mp3')))
        bw = whisper(a); toks_b = text.split(); words = []
        if len(bw) >= 1:
            # reparto proporcional de las palabras del guion sobre lo que oye Whisper
            s0, s1 = bw[0]['s'], bw[-1]['e']
        else: s0, s1 = 0.05, len(a) / SR - 0.05
        n = sum(len(x) for x in toks_b); acc = 0
        for x in toks_b:
            words.append({'w': x, 's': round(t + s0 + (s1 - s0) * acc / n, 3), 'e': round(t + s0 + (s1 - s0) * (acc + len(x)) / n, 3)}); acc += len(x)
        seg = a
    else:
        ws = byline[lid]; st = max(0.0, ws[0][1][0] - 0.06); en = ws[-1][1][1] + 0.18
        nxt_l = [l for l, _ in narr if l != lid]
        ni = [i for i, (l, _) in enumerate(narr) if l == lid][0]
        if ni + 1 < len(narr):
            ns = byline[narr[ni + 1][0]][0][1][0]
            if en > ns - 0.03: print('JUNTAS', lid, round(en, 2), round(ns, 2)); en = max(ws[-1][1][1] + 0.02, (ws[-1][1][1] + ns) / 2)
        # que no se coma la siguiente línea
        seg = A[int(st * SR): int(en * SR)]
        fade = int(0.012 * SR); seg = seg.copy(); seg[:fade] *= np.linspace(0, 1, fade); seg[-fade:] *= np.linspace(1, 0, fade)
        words = [{'w': w, 's': round(t + x[0] - st, 3), 'e': round(t + x[1] - st, 3)} for w, x in ws]
    out.append((t, seg)); lines.append({'id': lid, 't0': round(t + (words[0]['s'] - t), 3), 't1': words[-1]['e'], 'words': words})
    t += len(seg) / SR
T = t + 0.8
V = np.zeros(int(T * SR) + SR, np.float32)
for t0, seg in out: i = int(t0 * SR); V[i:i + len(seg)] += seg
V = V[:int(T * SR)]
import wave
with wave.open('/home/claude/lx/out/voice.wav', 'w') as f:
    f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR); f.writeframes((np.clip(V, -1, 1) * 32767).astype(np.int16).tobytes())
json.dump({'lines': lines, 'total': T}, open('/home/claude/lx/out/timeline.json', 'w'), ensure_ascii=False)
print('total', round(T, 2))
