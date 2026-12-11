import os
"""Alinea el guion con la voz de Cartesia (transcripción Parakeet) y corta cada frase en su silencio.
Genera out/voice.wav, out/timeline.json y out/vox_env.npy.   python3 align_aer.py voz/narrador.wav out/asr_narr.json"""
import sys, json, re, difflib, unicodedata, subprocess, os
import numpy as np, soundfile as sf
sys.path.insert(0, '/home/claude/aer/tools'); from cuts import silences, best_cut, trim
P = '/home/claude/aer/'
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


S = json.load(open(P + 'data/script.json'))
REG = {}
for it in S['items']: REG[it['id']] = it['region']
LINES = [dict(id=k, say=S['lines'][k]['say'], kind=S['lines'][k]['kind']) for k in S['order']]
def pause_after(i):
    if i + 1 >= len(LINES): return 0.8
    a, b = LINES[i], LINES[i + 1]
    if b['kind'] == 'h': return 0.28
    if a['kind'] == 'h': return 0.75
    if b['kind'] == 's': return 0.4
    if b['id'] == 'e1': return 1.0
    if b['kind'] == 'e': return 0.38
    ra = REG.get(a['id']); rb = REG.get(b['id'])
    return 1.2 if (rb and ra and rb != ra) else 0.8
TALK = {'c_GBR': 'n_GBR', 'c_USA': 's_USA', 'c_MEX': 'n_MEX', 'c_BRA': 'n_BRA', 'c_ARG': 'n_CHL'}
TALK_TXT = {'c_GBR': '¿Una pista en la playa? Muy británico: antes de despegar, miramos la marea.',
            'c_USA': '¿Uno de cada tres? Easy. Aquí tenemos aeropuerto hasta para ir a por pan.',
            'c_MEX': '¡Más que Canadá, güey! ¡Órale!',
            'c_BRA': '¡Oi! En la selva, la avioneta es el autobús.',
            'c_ARG': '¿Que yo encojo y Chile crece? ¡Che, esto es una injusticia!'}
def load_talk(path, ref):
    import subprocess
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.float32).astype(np.float64)
    nz = np.where(np.abs(x) > 10 ** (-45 / 20))[0]
    if len(nz): x = x[max(0, nz[0] - int(0.03 * SR)): nz[-1] + int(0.08 * SR)]
    rms = lambda v: np.sqrt(np.mean(v[np.abs(v) > 0.01] ** 2)) if np.any(np.abs(v) > 0.01) else 1e-3
    return x * (rms(ref) / rms(x))
if __name__ == '__main__':
    SEG = cut_lines(sys.argv[1], sys.argv[2], LINES, 'narr')
    t = 0.0; chunks = []; out = []
    for i, l in enumerate(LINES):
        seg, ws = SEG[l['id']]; d = len(seg) / SR
        out.append(dict(id=l['id'], t0=round(t, 3), t1=round(t + d, 3), words=[dict(w=x['w'], s=round(t + x['s'], 3), e=round(t + x['e'], 3)) for x in ws]))
        p = pause_after(i); chunks.append(seg)
        for cid in [k for k, v in TALK.items() if v == l['id'] and os.path.exists(P + 'voz/%s.wav' % k)]:
            cs = load_talk(P + 'voz/%s.wav' % cid, seg); t += d + 0.18; chunks.append(np.zeros(int(0.18 * SR))); d = len(cs) / SR
            txt = TALK_TXT[cid].split(); tot = sum(len(w) + 1 for w in txt); acc = 0.0; ws = []
            for w in txt:
                s0 = acc / tot * d * 0.94 + 0.05; acc += len(w) + 1; ws.append(dict(w=w, s=round(t + s0, 3), e=round(t + acc / tot * d * 0.94, 3)))
            out.append(dict(id=cid, t0=round(t, 3), t1=round(t + d, 3), words=ws)); chunks.append(cs)
            print('bolita', cid, '%.2f s' % d)
        chunks.append(np.zeros(int(p * SR))); t += d + p
    voice = np.concatenate(chunks); voice = voice / max(1e-6, np.abs(voice).max()) * 0.95
    sf.write(P + 'out/voice.wav', voice, SR, subtype='PCM_16')
    hop = SR // 100; env = np.sqrt(np.convolve(voice ** 2, np.ones(hop) / hop, 'same')[::hop])
    np.save(P + 'out/vox_env.npy', env.astype(np.float32))
    json.dump(dict(dur=round(len(voice) / SR, 3), lines=out), open(P + 'out/timeline.json', 'w'), ensure_ascii=False)
    print('TOTAL %.1f s (%d:%02d)' % (len(voice) / SR, len(voice) / SR // 60, len(voice) / SR % 60))
