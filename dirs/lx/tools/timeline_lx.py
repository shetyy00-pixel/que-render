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
# cortes en los silencios reales (no en los tiempos de Whisper, que llegan tarde o temprano)
_h = 480; _E = 20 * np.log10(np.sqrt(np.convolve(A ** 2, np.ones(_h) / _h, 'same')[::_h]) + 1e-9)  # dB cada 10 ms
def _quiet(t0, t1, thr=-55):
    """tramo silencioso más largo entre t0 y t1 -> (ini, fin) en s, o None"""
    i0, i1 = max(0, int(t0 * 100)), min(len(_E), int(t1 * 100)); best = None; k = i0
    while k < i1:
        if _E[k] < thr:
            j = k
            while j < i1 and _E[j] < thr: j += 1
            if best is None or j - k > best[1] - best[0]: best = (k, j)
            k = j
        else: k += 1
    return (best[0] / 100, best[1] / 100) if best else None
byl = {}
for (lid, w), x in zip(toks, tm): byl.setdefault(lid, []).append(x)
order = [l for l, _ in narr]; CUT = {}
bounds = []
for i in range(len(order) - 1):
    pe = byl[order[i]][-1][1]; ns = byl[order[i + 1]][0][0]
    lo, hi = min(pe, ns) - 0.35, max(pe, ns) + 0.25
    q = None
    for thr in (-60, -50, -42, -36):
        q = _quiet(lo, hi, thr)
        if q and q[1] - q[0] >= 0.04: break
    if q and q[1] - q[0] >= 0.04:
        g = q[1] - q[0]; bounds.append((min(q[0] + min(0.12, g * 0.6), q[1]), max(q[1] - min(0.06, g * 0.4), q[0])))
    else:
        i0, i1 = int(lo * 100), int(hi * 100); c = (i0 + int(np.argmin(_E[i0:i1]))) / 100
        print('SIN SILENCIO', order[i], order[i + 1], c); bounds.append((c, c))
first = _quiet(0, byl[order[0]][0][0] + 0.2); fst = first[1] - 0.05 if first else 0.0
lq = _quiet(byl[order[-1]][-1][1] - 0.2, len(A) / SR); lend = lq[0] + 0.25 if lq else len(A) / SR
for i, l in enumerate(order):
    st = fst if i == 0 else bounds[i - 1][1]
    en = lend if i == len(order) - 1 else bounds[i][0]
    CUT[l] = (max(0.0, st), en)
json.dump(CUT, open('/tmp/lx_cut.json', 'w'))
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
        ws = byline[lid]; st, en = CUT[lid]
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
