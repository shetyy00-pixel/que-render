"""Voz final (ElevenLabs): corta las tomas elegidas por frase, recorta silencios largos y escribe out/voice.wav, out/timeline.json y out/vox_env.npy."""
import sys, json, re, io, contextlib, numpy as np, soundfile as sf
sys.path[:0] = ['/home/claude/gem/tools', '/tmp']
import toma
from guion import L
from voz import E2
P = '/home/claude/gem/'; SR = 48000
ELEGIDAS = {'j3cj', 'EZ0L', 'lF99', 'sYLv', 'KLvg', 'V6V2', 'o8ot', 'qxKq', 'VEs8', 'bMWn', 'muiH', 'p1nh', 'mDKP', 'eQDm', 'X23n', 'uSvo', 'cS0P', 'fqiJ'}
VEL = 1.055
_o = {}
def audio(k):
    if k not in _o:
        import subprocess
        _o[k] = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', toma.D + k + '.mp3', '-ac', '1', '-ar', '48000', '-af', f'atempo={VEL}', '-f', 'f32le', '-'], capture_output=True).stdout, np.float32)
    return _o[k]
with contextlib.redirect_stdout(io.StringIO()): R = toma.tomas()
def voz_de(l):
    c = [(k, W) for k, W in R[l] if k[:4] in ELEGIDAS]; assert len(c) == 1, (l, [k[:4] for k, _ in R[l]]); return c[0]
def env(a): return np.sqrt(np.convolve(a.astype(np.float64) ** 2, np.ones(480) / 480, 'same'))
def rms(a): e = env(a); s = e > .02; return float(np.sqrt(np.mean(e[s] ** 2)))
G = {}
def linea(l, text):
    k, W = voz_de(l); a = audio(k); T_ = toma.limpio(toma.idx[k]['words']); n0 = next(i for i, w in enumerate(T_) if w is W[0]); ant = T_[n0 - 1]['end'] / VEL if n0 else 0; sig = T_[n0 + len(W)]['start'] / VEL if n0 + len(W) < len(T_) else 1e9; W = [dict(w, start=w['start'] / VEL, end=w['end'] / VEL) for w in W]
    if k not in G: G[k] = .11 / rms(a)
    a = a * G[k]; e = env(a); th = 10 ** (-43 / 20)
    i0 = max(0, int((W[0]['start'] - .16) * SR)); i1 = min(len(a), int((W[-1]['end'] + .30) * SR))
    # no invadir la frase vecina: buscar el valle de silencio más cercano al borde
    s = int(W[0]['start'] * SR); j = s
    if sig < 1e8: p0, p1 = int((sig - .22) * SR), int((sig + .04) * SR); i1 = min(i1, p0 + int(np.argmin(e[p0:p1])))
    if ant: p0, p1 = int((W[0]['start'] - .22) * SR), int((W[0]['start'] + .04) * SR); i0 = max(i0, p0 + int(np.argmin(e[p0:p1])))
    while j > i0 and e[j] > th: j -= 48
    x0 = max(i0, j - int(.02 * SR))
    if e[s] <= th:                          # la palabra empieza algo después de lo que dice el alineado
        x0 = s
        while x0 < s + int(.25 * SR) and e[x0] <= th: x0 += 48
        x0 = max(i0, x0 - int(.02 * SR))
    j = min(int(W[-1]['end'] * SR), len(a) - 1, i1)
    lim = min(len(a) - 1, i1)
    while j < lim and e[j] > th: j += 48
    while j > s and e[j] <= th: j -= 48
    x1 = min(i1, j + int(.07 * SR))
    seg = a[x0:x1].copy(); es = e[x0:x1]; f = int(.006 * SR); seg[:f] *= np.linspace(0, 1, f); f = int(.03 * SR); seg[-f:] *= np.linspace(1, 0, f)
    ws = [[(w['start'] * SR - x0) / SR, (w['end'] * SR - x0) / SR] for w in W]; ws[0][0] = max(0, ws[0][0])
    # recortar silencios internos
    q = es <= th; ed = np.flatnonzero(np.diff(np.concatenate([[0], q.astype(int), [0]]))); keep = np.ones(len(seg), bool); cut = []
    for p, r in zip(ed[::2], ed[1::2]):
        mx = int(.25 * SR)
        if r - p > mx and p > 0 and r < len(seg): c = r - p - mx; m = (p + r) // 2; keep[m - c // 2:m - c // 2 + c] = False; cut.append((m - c // 2, c))
    out = []
    pos = 0
    for m, c in cut:
        b = seg[pos:m].copy()
        if len(out): b[:96] *= np.linspace(0, 1, 96)
        b[-96:] *= np.linspace(1, 0, 96); out.append(b); pos = m + c
    b = seg[pos:].copy()
    if out: b[:96] *= np.linspace(0, 1, 96)
    out.append(b); y = np.concatenate(out)
    def mv(t):
        i = t * SR; return (i - sum(min(c, max(0, i - m)) for m, c in cut)) / SR
    ws = [[mv(s_), mv(e_)] for s_, e_ in ws]
    A = text.split(); B = [w['text'] for w in W]
    if len(A) == len(B): sp = [(w, *t) for w, t in zip(A, ws)]
    else:                                   # cifras: alinear por trozos iguales
        import difflib; n = toma.n; sp = []
        for o, a0, a1, b0, b1 in difflib.SequenceMatcher(None, [n(w) for w in A], [n(w) for w in B], False).get_opcodes():
            if o == 'equal': sp += [(A[a0 + i], *ws[b0 + i]) for i in range(a1 - a0)]
            else:
                s_, e_ = ws[b0][0], ws[b1 - 1][1]; m = a1 - a0; sp += [(A[a0 + i], s_ + (e_ - s_) * i / m, s_ + (e_ - s_) * (i + 1) / m) for i in range(m)]
        assert len(sp) == len(A), (l, A, B)
    return y, [dict(w=w, s=max(0, s_), e=min(len(y) / SR, e_)) for w, s_, e_ in sp]
if __name__ == '__main__':
    out = []; aud = [np.zeros(int(.12 * SR), np.float32)]; hab = 0
    for lid, who, text, say, gap in L:
        if lid == 'e2': text = E2[0]
        a, ws = linea(lid, text)
        if who != 'N': a = a * np.float32(.115 / rms(a))
        t = sum(map(len, aud)) / SR; d = len(a) / SR; hab += d
        out.append(dict(id=lid, who=who, text=text, t0=round(t, 3), t1=round(t + d, 3), words=[dict(w=w['w'], s=round(t + w['s'], 3), e=round(t + w['e'], 3)) for w in ws]))
        aud += [a.astype(np.float32), np.zeros(int(gap * SR), np.float32)]
    v = np.concatenate(aud); pk = np.abs(v).max(); v = v * np.float32(min(1, .97 / pk)); total = int(np.ceil(len(v) / SR * 60)) / 60
    v = np.pad(v, (0, int(round(total * SR)) - len(v)))
    sf.write(P + 'out/voice.wav', v, SR, subtype='PCM_16'); 
    c = np.concatenate([[0], np.cumsum(v.astype(np.float64) ** 2)]); i = (np.arange(0, total, .001) * SR).astype(int); a_, b_ = np.clip(i - 900, 0, len(v)), np.clip(i + 900, 0, len(v))
    E = np.sqrt((c[b_] - c[a_]) / np.maximum(b_ - a_, 1)).astype(np.float32); np.save(P + 'out/vox_env.npy', E)
    # afinar: tras una pausa, la palabra empieza donde de verdad arranca el sonido; el resto se adelanta 40 ms
    q = E < .007
    for l in out:
        w0 = l['words']; ini = [w['s'] for w in w0]
        for n, w in enumerate(w0):
            t = ini[n] - .04
            if n and re.search(r'[.:?!,]$', w0[n - 1]['w']):
                a, b = int(ini[n - 1] * 1000) + 60, int(ini[n] * 1000) + 260; d = np.diff(np.concatenate([[0], q[a:b].astype(int), [0]])); z = [(y - x, y) for x, y in zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1)) if y - x >= 70 and y < b - a]
                if z and abs((a + max(z)[1]) / 1000 - ini[n]) < .3: t = (a + max(z)[1]) / 1000 + .018
            w['s'] = round(max(l['t0'], t, w0[n - 1]['s'] + .02 if n else 0), 3)
        for n, w in enumerate(w0): w['e'] = max(w['s'] + .03, min(w['e'], w0[n + 1]['s'] if n + 1 < len(w0) else 1e9))
    json.dump(dict(total=total, lines=out), open(P + 'out/timeline.json', 'w'), ensure_ascii=False)
    print('total', total, 'hablado', round(hab, 1), 'pico', round(float(pk), 2))
    old = {l['id']: l for l in json.load(open('/tmp/tl_old.json'))['lines']}
    for x in out: d = x['t1'] - x['t0']; o = old[x['id']]['t1'] - old[x['id']]['t0']; print(f"{x['t0']:7.2f} {x['id']:6s} {d:5.2f} {o:5.2f} {d/o:4.2f} {x['text'][:60]}")
