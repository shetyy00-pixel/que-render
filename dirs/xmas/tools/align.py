# silence-based alignment of the narrator MP3 to the 80 script lines (no ASR available offline)
import numpy as np, soundfile as sf, re, json, sys
sys.path.insert(0, 'tools')
from timeline import LINES, est_words
x, sr = sf.read('out/narr.wav'); hop = int(0.01 * sr)
e = np.sqrt(np.convolve(x ** 2, np.ones(hop) / hop, 'same')[::hop]); db = 20 * np.log10(e + 1e-9)
thr = np.percentile(db, 95) - 38; sil = db < thr
gaps = []; i = 0; n = len(sil)
while i < n:
    if sil[i]:
        j = i
        while j < n and sil[j]: j += 1
        if (j - i) >= 12 and i > 0 and j < n: gaps.append((i / 100, j / 100))
        i = j
    else: i += 1
start = np.argmax(~sil) / 100; end = (n - np.argmax(~sil[::-1])) / 100
def syl(w):
    w = re.sub(r'[^a-z]', '', w.lower()); return max(1, len(re.findall(r'[aeiouy]+', w)) - (1 if w.endswith('e') and len(w) > 3 else 0))
feat = []
for l in LINES:
    ws = l.split()
    feat.append((sum(syl(w) for w in ws), sum(1 for w in ws[:-1] if w[-1] in '.,:;?!' or w.endswith('...')), 1.0))
F = np.array(feat, float)
G = np.array(gaps); K = len(G); NL = len(LINES)
par = np.array([0.20, 0.35, 0.2])
for it in range(4):
    exp_ = F @ par
    # DP over gaps: line k spans from boundary b_{k-1} to b_k ; boundaries: start, gaps..., end
    bt = np.r_[start, (G[:, 0] + G[:, 1]) / 2, end]   # boundary times (mid of gap)
    INF = 1e18; M = len(bt)
    cost = np.full((NL + 1, M), INF); arg = np.zeros((NL + 1, M), int); cost[0, 0] = 0
    glen = np.r_[1, G[:, 1] - G[:, 0], 1]
    for k in range(1, NL + 1):
        last = k == NL
        for j in range(k, M):
            if last and j != M - 1: continue
            if not last and j == M - 1: continue
            d = bt[j] - bt[:j]
            c = cost[k - 1, :j] + ((d - exp_[k - 1]) / (0.12 * exp_[k - 1] + 0.25)) ** 2 - 3.0 * glen[j]
            a = int(np.argmin(c)); cost[k, j] = c[a]; arg[k, j] = a
    js = [M - 1]
    for k in range(NL, 0, -1): js.append(arg[k, js[-1]])
    js = js[::-1]
    dur = np.array([bt[js[k + 1]] - bt[js[k]] for k in range(NL)])
    par = np.linalg.lstsq(F, dur, rcond=None)[0]
    res = dur - F @ par
    print(it, np.round(par, 3), 'max res %.2f' % np.abs(res).max(), 'rms %.2f' % np.sqrt((res ** 2).mean()))
# precise speech start/end of each line
out = {}; nok = 0
for k in range(NL):
    a = bt[js[k]]; b = bt[js[k + 1]]
    i0 = int(a * 100); i1 = int(b * 100)
    seg = ~sil[i0:i1]
    s0 = (i0 + np.argmax(seg)) / 100; s1 = (i1 - np.argmax(seg[::-1])) / 100
    # word times: spread estimated words over the real span
    ws, d = est_words(LINES[k]); f = (s1 - s0) / d
    words = [dict(w=w['w'], t0=w['t0'] * f, t1=w['t1'] * f) for w in ws]
    # speech chunks inside the line vs punctuation chunks
    ig = [(g0 - s0, g1 - s0) for g0, g1 in gaps if s0 < g0 and g1 < s1]
    chunks = [[]]
    for w in LINES[k].split():
        chunks[-1].append(w)
        if w[-1] in '.,:;?!': chunks.append([])
    chunks = [c for c in chunks if c]
    if len(ig) == len(chunks) - 1 and ig:
        bounds = [0.0] + [x for g in ig for x in g] + [s1 - s0]
        words = []; 
        for ci, c in enumerate(chunks):
            a, b = bounds[2 * ci], bounds[2 * ci + 1]
            wl = [len(re.sub(r'[^a-z0-9]', '', w.lower())) + 2 for w in c]; tot = sum(wl); acc = 0
            for w, l in zip(c, wl):
                words.append(dict(w=w, t0=a + (b - a) * acc / tot, t1=a + (b - a) * (acc + l) / tot)); acc += l
        nok += 1
    out[str(k + 1)] = dict(src0=s0, src1=s1, words=words)
    if abs(res[k]) > 1.0: print('check line', k + 1, round(res[k], 2), LINES[k][:60])
json.dump(out, open('out/narr_align.json', 'w'))
print('chunk-matched', nok, 'lines', len(out), 'speech %.1f-%.1f' % (start, end))
