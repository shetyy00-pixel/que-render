"""Alinea el guion con la transcripción (Whisper), corta la voz en frases y monta out/voice.wav + out/timeline.json.
Las bolitas (voz/bolitas/<n>.wav|mp3) se insertan detrás de su frase si existen.   python3 tools/align.py"""
import sys, json, re, difflib, unicodedata, subprocess, os, glob
import numpy as np, soundfile as sf
sys.path.insert(0, '/home/claude/aer/tools'); sys.path.insert(0, '/home/claude/est/tools')
from num_es import n2w
P = '/home/claude/est/'; SR = 48000
def norm(w):
    w = unicodedata.normalize('NFD', w.lower())
    return re.sub(r'[^a-z0-9ñ]', '', ''.join(c for c in w if unicodedata.category(c) != 'Mn'))
def asr_tokens(words):
    out = []
    for s, e, w in words:
        w2 = w.replace('.', '') if re.match(r'^\d{1,3}(\.\d{3})+', w) else w
        m = re.match(r'^(\d+)', w2)
        if m:
            ws = n2w(int(m.group(1))).split()
            for k, x in enumerate(ws): out.append((s + (e - s) * k / len(ws), e, norm(x)))
        else:
            n = norm(w)
            if n: out.append((s, e, n))
    return out
S = json.load(open(P + 'data/script.json'))
lines = S['lines']
A = asr_tokens(json.load(open(P + 'out/asr.json')))
T = [(li, w, norm(w)) for li, l in enumerate(lines) for w in l['say'].split() if norm(w)]
sm = difflib.SequenceMatcher(None, [t[2] for t in T], [a[2] for a in A], autojunk=False)
ts = [None] * len(T); te = [None] * len(T)
for a, b, n in sm.get_matching_blocks():
    for k in range(n): ts[a + k] = A[b + k][0]; te[a + k] = A[b + k][1]
known = [i for i, v in enumerate(ts) if v is not None]
print('alineado', round(len(known) / len(T) * 100, 1), '%')
for i in range(len(T)):
    if ts[i] is None:
        lo = max([k for k in known if k < i], default=None); hi = min([k for k in known if k > i], default=None)
        if lo is None: ts[i] = ts[hi] - 0.3 * (hi - i)
        elif hi is None: ts[i] = te[lo] + 0.3 * (i - lo)
        else: ts[i] = te[lo] + (ts[hi] - te[lo]) * (i - lo) / (hi - lo + 0.0)
        te[i] = ts[i] + 0.25
per = {}
for (li, w, _), s, e in zip(T, ts, te): per.setdefault(li, []).append([w, s, e])
# voz original
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', P + 'voz/narrador.mp3', '-ac', '1', '-ar', str(SR), '/tmp/narr48.wav'], check=True)
x, _ = sf.read('/tmp/narr48.wav'); N = len(x)
hop = SR // 100; env = np.sqrt(np.convolve(x ** 2, np.ones(hop) / hop, 'same')[::hop] + 1e-12); db = 20 * np.log10(env)
def quiet_cut(a, b):
    """punto más silencioso entre a y b (s)"""
    i0, i1 = int(a * 100), max(int(a * 100) + 1, int(b * 100))
    return (i0 + int(np.argmin(db[i0:i1]))) / 100
cuts = [0.0]
for li in range(1, len(lines)):
    a = per[li - 1][-1][2]; b = per[li][0][1]
    if b <= a: b = a + 0.05
    cuts.append(quiet_cut(a - 0.05, b + 0.02))
cuts.append(N / SR)
# bolitas
BOL = json.load(open(P + 'data/bolitas.json'))   # {"línea": [iso, archivo, texto]}
segs, tl, cur = [], [], 0.0
for li, l in enumerate(lines):
    a, b = cuts[li], cuts[li + 1]
    seg = x[int(a * SR):int(b * SR)]
    off = cur - a
    words = [dict(w=w, s=round(s + off, 3), e=round(e + off, 3)) for w, s, e in per[li]]
    tl.append(dict(id=l['id'], i=li, kind='n', t0=round(words[0]['s'], 3), t1=round(words[-1]['e'], 3), words=words, say=l['say']))
    segs.append(seg); cur += len(seg) / SR
    bo = BOL.get(str(li))
    if bo:
        fs = glob.glob(P + f'voz/bolitas/{bo[1]}.*')
        if fs:
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', fs[0], '-ac', '1', '-ar', str(SR), '-af', 'silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse', '/tmp/b.wav'], check=True)
            y, _ = sf.read('/tmp/b.wav'); g = np.zeros(int(0.12 * SR)); gap2 = np.zeros(int(0.35 * SR))
            t0 = cur + 0.12; segs += [g, y, gap2]; cur += (len(g) + len(y) + len(gap2)) / SR
            n = len(bo[2].split()); d = len(y) / SR
            ws = [dict(w=w, s=round(t0 + d * k / n, 3), e=round(t0 + d * (k + 1) / n, 3)) for k, w in enumerate(bo[2].split())]
            tl.append(dict(id=f'c{li:03d}', i=li, kind='c', who=bo[0], t0=round(t0, 3), t1=round(t0 + d, 3), words=ws, say=bo[2]))
v = np.concatenate(segs + [np.zeros(int(0.9 * SR))])
sf.write(P + 'out/voice.wav', v, SR)
hop = SR // 100; e = np.sqrt(np.convolve(v ** 2, np.ones(hop) / hop, 'same')[::hop]); np.save(P + 'out/vox_env.npy', (e / e.max()).astype(np.float32))
json.dump(dict(dur=round(len(v) / SR, 3), lines=tl), open(P + 'out/timeline.json', 'w'), ensure_ascii=False)
print('dur', round(len(v) / SR, 2), 'bolitas', sum(1 for t in tl if t['kind'] == 'c'))
