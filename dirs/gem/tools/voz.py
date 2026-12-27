"""Voz de prueba con Kokoro + tiempos por palabra. Genera out/voice.wav, out/timeline.json y out/vox_env.npy.
Las frases se cortan por la puntuación y cada trozo se sintetiza aparte: así cada palabra clave cae en su sitio."""
import json, re, sys, os, hashlib
import numpy as np, soundfile as sf, scipy.signal as ss
sys.path.insert(0, '/home/claude/gem/tools')
from guion import L; from gemelos import T
from collections import Counter
P = '/home/claude/gem/'; SR = 48000
N = Counter(c for b, c in T.values())
NUM = {15: 'quince', 16: 'dieciséis', 14: 'catorce', 18: 'dieciocho', 64: 'sesenta y cuatro', 85: 'ochenta y cinco'}
E2 = (f"{N['c']} clones. {N['e']} espejos. {N['h']} hermanas. {N['p']} parecidas. Y {N['u']}... que no tienen gemelo.",
      f"{NUM[N['c']]} clones. {NUM[N['e']]} espejos. {NUM[N['h']]} hermanas. {NUM[N['p']]} parecidas. Y {NUM[N['u']]}... que no tienen gemelo.")
VO = {'N': ('em_alex', 1.11, 1.0), 'TCD': ('em_santa', 1.1, 1.08), 'ROU': ('em_alex', 1.12, 1.2), 'AUS': ('em_santa', 1.12, 1.14), 'NZL': ('ef_dora', 1.12, 1.12), 'MEX': ('em_alex', 1.12, 1.16), 'CHL': ('em_santa', 1.14, 1.12), 'COL': ('em_alex', 1.1, 1.1), 'ARG': ('em_santa', 1.1, 1.05)}
_k = None
def tts(text, voice, speed):
    global _k
    h = '/tmp/kcache/' + hashlib.md5(f'{text}|{voice}|{speed}|419'.encode()).hexdigest() + '.npy'; os.makedirs('/tmp/kcache', exist_ok=True)
    if os.path.exists(h): return np.load(h)
    if _k is None:
        from kokoro_onnx import Kokoro
        _k = Kokoro('/home/claude/kok/kokoro-v1.0.onnx', '/home/claude/kok/voices-v1.0.bin')
    a, sr = _k.create(text, voice=voice, speed=speed, lang='es-419', trim=True)
    a = ss.resample_poly(a, 2, 1).astype(np.float32); e = np.convolve(np.abs(a), np.ones(480) / 480, 'same'); i = np.where(e > 10 ** (-42 / 20))[0]
    a = a[max(0, i[0] - 700):i[-1] + 1800]; np.save(h, a); return a
GAP = {'...': .24, '.': .22, ':': .17, ',': .10, ';': .17, '?': .24, '!': .22}
def weight(w): return max(1.2, len(re.sub(r'[^\wáéíóúñü]', '', w))) + .6
def line(who, text, say):
    v, sp, pit = VO[who]; say = say or text
    # trozos: cortar en puntuación fuerte y en comas con al menos 3 palabras a cada lado
    def cut(s, com=None):
        ws = s.split(); out = [[]]; use = []; n = -1
        for i, w in enumerate(ws):
            out[-1].append(w); n += w.endswith(',')
            if i == len(ws) - 1: break
            c = w.endswith(',') and ((n in com) if com is not None else (len(out[-1]) >= 3 and len(ws) - i - 1 >= 2))
            if c: use.append(n)
            if c or re.search(r'(\.\.\.|[.:;?!])$', w): out.append([])
        return out, use
    A, use = cut(text); B, _ = cut(say, use); assert len(A) == len(B), (text, say, len(A), len(B))
    au = []; words = []; t = 0.0
    for k, (a, b) in enumerate(zip(A, B)):
        s = tts(' '.join(b), v, sp)
        if pit != 1: s = ss.resample(s, int(len(s) / pit)).astype(np.float32)
        d = len(s) / SR; wt = np.array([weight(w) for w in b]); c = np.concatenate([[0], np.cumsum(wt)]) / wt.sum() * (d - .05) + .015
        if len(a) == len(b): sp_ = [(w, c[i], c[i + 1]) for i, w in enumerate(a)]
        else:   # cifras: repartir por posición alineando extremos iguales
            i0 = 0
            while i0 < min(len(a), len(b)) and a[i0] == b[i0]: i0 += 1
            j0 = 0
            while j0 < min(len(a), len(b)) - i0 and a[-1 - j0] == b[-1 - j0]: j0 += 1
            sp_ = [(a[i], c[i], c[i + 1]) for i in range(i0)]
            mid = a[i0:len(a) - j0]; x0, x1 = c[i0], c[len(b) - j0]
            sp_ += [(w, x0 + (x1 - x0) * i / len(mid), x0 + (x1 - x0) * (i + 1) / len(mid)) for i, w in enumerate(mid)]
            sp_ += [(a[len(a) - j0 + i], c[len(b) - j0 + i], c[len(b) - j0 + i + 1]) for i in range(j0)]
        words += [dict(w=w, s=t + x, e=t + y) for w, x, y in sp_]
        au.append(s); t += d
        if k < len(A) - 1:
            m = re.search(r'(\.\.\.|[.:;,?!])$', a[-1]); g = GAP[m.group(1)] if m else .1
            au.append(np.zeros(int(g * SR), np.float32)); t += int(g * SR) / SR
    return np.concatenate(au), words
if __name__ == '__main__':
    out = []; aud = []; t = 0.12; aud.append(np.zeros(int(t * SR), np.float32))
    for lid, who, text, say, gap in L:
        if lid == 'e2': text, say = E2
        a, ws = line(who, text, say)
        a = a * (0.11 / max(1e-6, np.sqrt(np.mean(a[np.abs(a) > .003] ** 2))))
        t = sum(map(len, aud)) / SR; d = len(a) / SR
        out.append(dict(id=lid, who=who, text=text, t0=round(t, 3), t1=round(t + d, 3), words=[dict(w=w['w'], s=round(t + w['s'], 3), e=round(t + w['e'], 3)) for w in ws]))
        aud += [a, np.zeros(int(gap * SR), np.float32)]
    v = np.concatenate(aud); v = np.clip(v, -1, 1); total = len(v) / SR; total = int(np.ceil(total * 60)) / 60
    v = np.pad(v, (0, int(total * SR) - len(v)))
    sf.write(P + 'out/voice.wav', v, SR, subtype='PCM_16')
    json.dump(dict(total=total, lines=out), open(P + 'out/timeline.json', 'w'), ensure_ascii=False)
    c = np.concatenate([[0], np.cumsum(v.astype(np.float64) ** 2)]); i = (np.arange(0, total, .001) * SR).astype(int); a_, b_ = np.clip(i - 900, 0, len(v)), np.clip(i + 900, 0, len(v))
    np.save(P + 'out/vox_env.npy', np.sqrt((c[b_] - c[a_]) / np.maximum(b_ - a_, 1)).astype(np.float32))
    print('total', total, 'palabras', sum(len(x['words']) for x in out))
    for x in out: print(f"{x['t0']:7.2f} {x['t1']:7.2f} {x['id']:6s} {x['text'][:90]}")
