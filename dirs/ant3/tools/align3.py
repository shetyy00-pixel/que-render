"""Alinea el guion con la transcripción (Parakeet) y corta cada frase en el silencio correcto.
Genera out/timeline.json (real), out/voice.wav y out/env.npy."""
import sys, json, re, difflib, unicodedata, subprocess, os
import numpy as np, soundfile as sf
sys.path.insert(0, '/home/claude/ant/tools'); from cuts import silences, best_cut, trim
sys.path.insert(0, '/home/claude/ant3/tools'); from timeline3 import pause_after, L, P
SR = 48000

U = 'cero uno dos tres cuatro cinco seis siete ocho nueve diez once doce trece catorce quince dieciséis diecisiete dieciocho diecinueve veinte'.split()
DEC = {20: 'veinte', 30: 'treinta', 40: 'cuarenta', 50: 'cincuenta', 60: 'sesenta', 70: 'setenta', 80: 'ochenta', 90: 'noventa'}
V2 = {21: 'veintiuno', 22: 'veintidós', 23: 'veintitrés', 24: 'veinticuatro', 25: 'veinticinco', 26: 'veintiséis', 27: 'veintisiete', 28: 'veintiocho', 29: 'veintinueve'}
CEN = {100: 'cien', 200: 'doscientos', 300: 'trescientos', 400: 'cuatrocientos', 500: 'quinientos', 600: 'seiscientos', 700: 'setecientos', 800: 'ochocientos', 900: 'novecientos'}
def n2w(n):
    if n <= 20: return U[n]
    if n < 30: return V2[n]
    if n < 100: return DEC[n // 10 * 10] + ('' if n % 10 == 0 else ' y ' + U[n % 10])
    if n < 1000:
        c = n // 100 * 100; r = n % 100
        return (CEN[c] if r == 0 else ('ciento' if c == 100 else CEN[c]) + ' ' + n2w(r))
    if n < 1000000:
        m = n // 1000; r = n % 1000
        return ('mil' if m == 1 else n2w(m) + ' mil') + ('' if r == 0 else ' ' + n2w(r))
    return str(n)

def norm(w):
    w = unicodedata.normalize('NFD', w.lower())
    return re.sub(r'[^a-z0-9ñ]', '', ''.join(c for c in w if unicodedata.category(c) != 'Mn'))

def asr_tokens(words):
    out = []
    for t, w in words:
        m = re.match(r'^(\d+)(%?)', w.replace('.', '') if re.match(r'^\d{1,3}(\.\d{3})+', w) else w)
        if m:
            ws = n2w(int(m.group(1))).split() + (['por', 'ciento'] if m.group(2) else [])
            for x in ws: out.append((t, norm(x)))
        else:
            n = norm(w)
            if n: out.append((t, n))
    return out

def align(asr_json, lines):
    A = asr_tokens(json.load(open(asr_json)))
    S = [(li, norm(w)) for li, l in enumerate(lines) for w in l['say'].split() if norm(w)]
    sm = difflib.SequenceMatcher(None, [s[1] for s in S], [a[1] for a in A], autojunk=False)
    tt = [None] * len(S)
    for a, b, n in sm.get_matching_blocks():
        for k in range(n): tt[a + k] = A[b + k][0]
    # interpolar huecos
    known = [i for i, v in enumerate(tt) if v is not None]
    for i in range(len(tt)):
        if tt[i] is None:
            lo = max([k for k in known if k < i], default=None); hi = min([k for k in known if k > i], default=None)
            if lo is None: tt[i] = tt[hi] - 0.3 * (hi - i)
            elif hi is None: tt[i] = tt[lo] + 0.3 * (i - lo)
            else: tt[i] = tt[lo] + (tt[hi] - tt[lo]) * (i - lo) / (hi - lo)
    per = {}
    for (li, w), t in zip(S, tt): per.setdefault(li, []).append(t)
    miss = sum(1 for v in [None] if False)
    return per, len(known) / len(S)

def cut_lines(audio_path, asr_json, lines, tag):
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', audio_path, '-ar', str(SR), '-ac', '1', f'/tmp/{tag}48.wav'], check=True)
    A, _ = sf.read(f'/tmp/{tag}48.wav')
    per, cov = align(asr_json, lines)
    print(f'{tag}: {cov * 100:.0f}% de palabras casadas')
    runs = silences(A, SR, th_db=-50, min_ms=60)
    starts = [per[i][0] for i in range(len(lines))]
    cuts = [max(0, starts[0] - 0.25)]
    for i in range(1, len(lines)):
        lo = per[i - 1][-1] + 0.15; tg = starts[i]
        r = best_cut(runs, lo, tg + 0.08, tg)
        if r is None:
            print('   SIN SILENCIO', lines[i]['id'], round(tg, 2)); cuts.append(tg - 0.06)
        else: cuts.append((r[0] + min(r[1], tg + 0.08)) / 2)
    cuts.append(len(A) / SR)
    segs = {}
    for i, l in enumerate(lines):
        a, b = cuts[i], cuts[i + 1]
        seg, s0 = trim(A[int(a * SR):int(b * SR)], SR, -46, 0.04, 0.12)
        t0 = a + s0 / SR
        ws = l['say'].split(); wt = per[i]
        dur = len(seg) / SR
        words = []
        for j, w in enumerate(ws):
            s = max(0, (wt[j] if j < len(wt) else wt[-1]) - t0)
            e = (wt[j + 1] - t0) if j + 1 < len(wt) else dur
            words.append(dict(w=w, n=norm(w), s=round(min(s, dur), 3), e=round(min(max(e, s + 0.05), dur), 3)))
        segs[l['id']] = (seg, words)
        if dur < 0.4 or dur > len(l['say']) / 6 + 2: print('   DURACIÓN RARA', l['id'], round(dur, 2))
    return segs

if __name__ == '__main__':
    narr = [l for l in L if l['sp'] == 'N']
    SEG = cut_lines(P + 'voz/narr_v3.wav', P + 'out/asr_narr.json', narr, 'narr')
    GAIN = {'GBR': 1.035, 'ARG': 1.023, 'CHL': 0.822, 'NOR': 1.349, 'AUS': 1.622, 'NZL': 0.507, 'FRA': 0.955, 'RUS': 0.822, 'TRA': 0.776, 'USA': 1.603}
    for c in GAIN:
        ls = [l for l in L if l['sp'] == c]
        s = cut_lines(P + f'voz/Bolita_{c}.mp3', P + f'out/asr_{c}.json', ls, c)
        for k, (seg, w) in s.items(): SEG[k] = (seg * GAIN[c], w)
    # nivel: igualar el narrador
    t = 0.0; chunks = []; out = []
    for i, l in enumerate(L):
        seg, ws = SEG[l['id']]
        d = len(seg) / SR
        words = [dict(w=x['w'], n=x['n'], s=round(t + x['s'], 3), e=round(t + x['e'], 3)) for x in ws]
        out.append(dict(n=l['n'], id=l['id'], sp=l['sp'], text=l['text'], say=l['say'], s=round(t, 3), e=round(t + d, 3), words=words))
        p = pause_after(i)
        chunks.append(seg); chunks.append(np.zeros(int(p * SR))); t += d + p
    voice = np.concatenate(chunks)
    sf.write(P + 'out/voice.wav', voice, SR)
    hop = SR // 60; env = np.sqrt(np.convolve(voice ** 2, np.ones(hop) / hop, 'same')[::hop])
    env = np.clip(env / (np.percentile(env[env > 0.005], 90) + 1e-9), 0, 1)
    np.save(P + 'out/env.npy', env.astype(np.float32))
    json.dump(dict(total=round(len(voice) / SR, 3), lines=out), open(P + 'out/timeline.json', 'w'), ensure_ascii=False, indent=0)
    print('TOTAL %.1f s (%d:%02d)' % (len(voice) / SR, len(voice) / SR // 60, len(voice) / SR % 60))
