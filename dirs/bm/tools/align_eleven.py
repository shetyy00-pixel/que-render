"""Alinea el MP3 del narrador (sin ASR) con el guion: DP de trozos de texto contra silencios."""
import json, re, numpy as np, subprocess, sys
P = '/home/claude/bm/'
S = json.load(open(P + 'data/script.json'))
WAV = sys.argv[1]
raw = open(P + 'eleven/sil.txt').read().split('\n')
st = [float(x.split()[1]) for x in raw if 'start' in x]; en = [float(x.split()[1]) for x in raw if 'end' in x]
dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', WAV], capture_output=True, text=True).stdout)
sil = [(a, b) for a, b in zip(st, en) if a > 0.05]          # silencios internos
lead = en[0] if st and st[0] < 0.05 else 0.0
tail = st[-1] if len(st) > len(en) else dur
# trozos de texto
chunks = []   # (line_id, text)
for lid in S['order']:
    L = S['lines'][lid]
    if L['kind'] == 'c': continue
    for c in re.findall(r'[^.,:;!?…]+[.,:;!?…]*', L['say'].replace('...', '…')):
        if c.strip(): chunks.append((lid, c.strip()))
n = len(chunks); m = len(sil)
w = np.array([len(c[1]) + 4 for c in chunks], float)
speech = (tail - lead) - sum(b - a for a, b in sil)
rate = speech / w.sum()
print('chunks', n, 'silences', m, 'rate s/char', round(rate, 4))
# DP: f[i][j] = coste mínimo con el trozo i terminando en el silencio j (j = m -> final)
pts = [lead] + [None] * 0
ends = [a for a, b in sil] + [tail]; starts_after = [b for a, b in sil]
INF = 1e18
cw = np.concatenate([[0], np.cumsum(w)])
def bonus(i, j):
    if j == m: return 0
    sd = sil[j][1] - sil[j][0]; c = chunks[i][1][-1]; newline = i + 1 < n and chunks[i + 1][0] != chunks[i][0]
    want = 0.55 if newline else 0.38 if c in '.!?…' else 0.22
    pen = 0 if c in '.,:;!?…' else 1.5
    return 0.6 * abs(sd - want) + pen
# f[i][j]: los primeros i trozos terminan justo en el silencio j
f = np.full((n + 1, m + 1), INF); bk = {}
for j in range(m + 1):
    for g in range(1, 6):
        if g > n: break
        e = (cw[g]) * rate; d = ends[j] - lead
        v = (d - e) ** 2 / (e + 0.3) + bonus(g - 1, j) + 0.15 * (g - 1)
        if v < f[g][j]: f[g][j] = v; bk[(g, j)] = (0, -1)
for i in range(1, n):
    for k in range(m):
        if f[i][k] >= INF: continue
        t0 = starts_after[k]
        for j in range(k + 1, min(m + 1, k + 12)):
            d = ends[j] - t0
            for g in range(1, 6):
                if i + g > n: break
                e = (cw[i + g] - cw[i]) * rate
                v = f[i][k] + (d - e) ** 2 / (e + 0.3) + bonus(i + g - 1, j) + 0.15 * (g - 1) + 0.05 * (j - k - 1)
                if v < f[i + g][j]: f[i + g][j] = v; bk[(i + g, j)] = (i, k)
# reconstrucción
i, j = n, m; groups = []
while i > 0:
    pi, pk = bk[(i, j)]
    t0 = lead if pk < 0 else starts_after[pk]
    groups.append((pi, i, t0, ends[j])); i, j = pi, pk
groups = groups[::-1]
times = [None] * n
for a_, b_, t0, t1 in groups:
    tot = cw[b_] - cw[a_]
    for q in range(a_, b_):
        times[q] = (t0 + (t1 - t0) * (cw[q] - cw[a_]) / tot, t0 + (t1 - t0) * (cw[q + 1] - cw[a_]) / tot)
dev = [abs((t1 - t0) - w[i] * rate) / (w[i] * rate) for i, (t0, t1) in enumerate(times)]
print('desvío medio', round(float(np.mean(dev)), 3), 'peores', sorted(range(n), key=lambda i: -dev[i])[:5])
lines = {}
for (lid, txt_), (t0, t1) in zip(chunks, times):
    toks = txt_.split(); tot = sum(len(x) + 1 for x in toks); acc = 0; L = lines.setdefault(lid, {'id': lid, 't0': t0, 't1': t1, 'words': []}); L['t1'] = t1
    for tk in toks:
        s = t0 + (t1 - t0) * acc / tot; acc += len(tk) + 1
        L['words'].append({'w': tk, 's': round(s, 3), 'e': round(t0 + (t1 - t0) * acc / tot, 3)})
json.dump({'src_dur': dur, 'lines': [lines[k] for k in S['order'] if k in lines]}, open(P + 'eleven/align.json', 'w'), ensure_ascii=False)
for k in ('h1', 'h4', 'n_ESP', 'n_CHN', 'sp_rank', 'e3'): print(k, round(lines[k]['t0'], 2), round(lines[k]['t1'], 2))
