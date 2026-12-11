"""Alinea el guion (una línea por frase) con el ASR del MP3 del narrador.
Salida: out/align.json = [{id, text, t0, t1, words:[{w,s,e}]}] en tiempos del MP3 original."""
import json, re, sys, unicodedata, difflib
import numpy as np, soundfile as sf
sys.path.insert(0, '/home/claude/mx/tools')
from num_es import say
from cuts import silences
P = '/home/claude/mx/'
lines = [l.strip() for l in open(P + 'data/narrador_mexico.txt') if l.strip()]
asr = json.load(open(P + 'out/asr_narr.json'))
x, SR = sf.read(P + 'audio/narr.wav', dtype='float32')
DUR = len(x) / SR
def norm(s):
    s = ''.join(ch for ch in unicodedata.normalize('NFD', s.lower()) if unicodedata.category(ch) != 'Mn')
    return re.sub(r'[^a-z0-9ñ ]', ' ', s).split()
# tokens del guion
S = []   # (line, word_index_in_line, token)
LW = []
for li, l in enumerate(lines):
    ws = l.split(); LW.append(ws)
    for wi, w in enumerate(ws):
        for tk in norm(w): S.append((li, wi, tk))
# tokens del ASR (números a letra)
A = []
for k, (t, w) in enumerate(asr):
    tn = asr[k + 1][0] if k + 1 < len(asr) else t + 0.5
    w2 = w.replace('%', ' por ciento')
    toks = norm(say(w2))
    for j, tk in enumerate(toks): A.append((t + (tn - t) * j / max(1, len(toks)), tk))
sm = difflib.SequenceMatcher(None, [s[2] for s in S], [a[1] for a in A], autojunk=False)
tt = [None] * len(S)
for a, b, n in sm.get_matching_blocks():
    for q in range(n): tt[a + q] = A[b + q][0]
known = [i for i, v in enumerate(tt) if v is not None]
print('emparejados', len(known), 'de', len(S))
idx = np.arange(len(S)); tt = np.interp(idx, known, [tt[i] for i in known])
runs = silences(x, SR, th_db=-45, min_ms=120)
def sil_after(t):
    for s, e in runs:
        if s >= t - 0.05: return s
    return DUR
out = []
for li, l in enumerate(lines):
    ids = [i for i, s in enumerate(S) if s[0] == li]
    ws = []
    for wi, w in enumerate(LW[li]):
        ii = [i for i in ids if S[i][1] == wi]
        ws.append({'w': w, 's': float(tt[ii[0]]) if ii else None})
    for k, w in enumerate(ws):
        if w['s'] is None: w['s'] = ws[k - 1]['s'] + 0.2
    t0 = ws[0]['s']
    t1 = sil_after(ws[-1]['s'] + 0.15)
    nxt = float(tt[ids[-1] + 1]) if ids[-1] + 1 < len(S) else DUR
    t1 = min(t1, nxt - 0.02)
    for k, w in enumerate(ws): w['e'] = ws[k + 1]['s'] if k + 1 < len(ws) else t1
    out.append({'id': f'L{li:02d}', 'text': l, 't0': t0, 't1': t1, 'words': ws})
json.dump(out, open(P + 'out/align.json', 'w'), ensure_ascii=False, indent=0)
for o in out: print(o['id'], round(o['t0'], 2), round(o['t1'], 2), o['text'][:50])
