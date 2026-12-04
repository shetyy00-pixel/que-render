"""Voz de prueba con Kokoro (segmento a segmento) + tiempos por palabra estimados -> out/timeline.json + out/voice.wav"""
import json, re, wave, numpy as np
from kokoro_onnx import Kokoro
SR = 24000; OSR = 48000
S = json.load(open('/home/claude/ev/data/script.json'))
K = Kokoro('/home/claude/models/kokoro-v1.0.onnx', '/home/claude/models/voices-v1.0.bin')
def trim(a):
    env = np.convolve(np.abs(a), np.ones(240) / 240, 'same'); idx = np.where(env > 10 ** (-42 / 20))[0]
    if not len(idx): return a
    return a[max(0, idx[0] - int(0.02 * SR)): min(len(a), idx[-1] + int(0.05 * SR))]
def wlen(w): return max(1, len(re.sub(r'[^a-záéíóúüñ]', '', w.lower())) + 1.5)
def gap_after(seg):
    s = seg.rstrip()
    if s.endswith('...'): return 0.3
    if s.endswith((':',)): return 0.2
    if s.endswith(('.', '!', '?')): return 0.3
    if s.endswith(','): return 0.12
    return 0.05
REG = {}
for c in S['countries']: REG.setdefault(c['lid'], c['cat'])
for b in S['blocks']: REG[b['id'] + '_0'] = REG.get(b['id'] + '_0', REG.get('x_' + b['members'][0]))
_last = {'r': None}
def line_gap(prev, i):
    r = REG.get(i)
    if r is not None:
        ch = _last['r'] is not None and r != _last['r']; _last['r'] = r
        if ch: return 1.3
    if prev is None: return 0.3
    if i in ('fa', 'e1'): return 1.0
    if i.startswith('n_') and prev.startswith('c_'): return 0.5
    if i.startswith('f') or i.startswith('e'): return 0.45
    if i.startswith('h') and prev.startswith('h'): return 0.35
    if prev == 'h4': return 0.7
    if i.startswith('c_'): return 0.2
    if i.startswith('x_') or i.startswith('b_'): return 0.7 if i.endswith('_0') else 0.35
    if i.startswith('sp'): return 0.45 if prev.startswith('sp') else 0.8
    if i.startswith('n_') and prev.startswith('sp'): return 0.8
    return 0.5
out, t, chunks, prev = [], 0.3, [np.zeros(int(0.3 * SR), np.float32)], None
for lid in S['order']:
    L = S['lines'][lid]; g = line_gap(prev, lid) if prev else 0.0
    if g: chunks.append(np.zeros(int(g * SR), np.float32)); t += g
    t0 = t; words = []; segs = []
    for k, seg in enumerate(L['segs']):
        a, sr = K.create(seg.strip(), voice=L['voice'], speed=1.15 if L['voice'] == 'em_alex' else 1.0, lang='es'); a = trim(a.astype(np.float32))
        ws = seg.split(); tot = sum(wlen(w) for w in ws); acc = 0.0; d = len(a) / SR
        for w in ws:
            s0 = t + d * acc / tot; acc += wlen(w); words.append({'w': w, 's': round(s0, 3), 'e': round(t + d * acc / tot, 3)})
        segs.append({'s': round(t, 3), 'e': round(t + d, 3), 'text': seg})
        chunks.append(a); t += d
        if k < len(L['segs']) - 1:
            gg = gap_after(seg); chunks.append(np.zeros(int(gg * SR), np.float32)); t += gg
    out.append({'id': lid, 't0': round(t0, 3), 't1': round(t, 3), 'words': words, 'segs': segs})
    print(lid, round(t0, 2), round(t, 2)); prev = lid
y = np.concatenate(chunks + [np.zeros(int(2.0 * SR), np.float32)])
y = np.interp(np.arange(0, len(y), SR / OSR), np.arange(len(y)), y).astype(np.float32)
y = y / np.abs(y).max() * 0.89
with wave.open('/home/claude/ev/out/voice.wav', 'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(OSR); w.writeframes((y * 32767).astype('<i2').tobytes())
json.dump({'dur': round(len(y) / OSR, 3), 'lines': out}, open('/home/claude/ev/out/timeline.json', 'w'), ensure_ascii=False, indent=1)
print('dur', len(y) / OSR)
