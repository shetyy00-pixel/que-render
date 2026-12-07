"""Voz de prueba con Kokoro: out/voice.wav (48 kHz) + out/timeline.json con tiempos por palabra (aprox. por trozos)."""
import json, re, sys, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
P = '/home/claude/kf/'
S = json.load(open(P + 'data/script.json'))
k = Kokoro('/tmp/kok/kokoro-v1.0.onnx', '/tmp/kok/voices-v1.0.bin')
SR = 24000
VO = {'narr': 'em_alex', 'c': 'em_santa'}
def trim(a, th=0.01):
    idx = np.where(np.abs(a) > th)[0]
    if len(idx) == 0: return a[:0]
    return a[max(0, idx[0] - 240): idx[-1] + 480]
def synth_line(text, voice, speed):
    chunks = [c.strip() for c in re.findall(r'[^.,:;!?…]+[.,:;!?…]*', text.replace('...', '…')) if c.strip()]
    # unimos trozos muy cortos al siguiente para que suene natural
    merged = []
    for c in chunks:
        if merged and len(merged[-1].split()) < 2: merged[-1] += ' ' + c
        else: merged.append(c)
    out, words, t = [], [], 0.0
    for c in merged:
        a, sr = k.create(c, voice=voice, speed=speed, lang='es'); a = trim(a)
        dur = len(a) / SR; toks = c.split(); n = sum(len(w) + 1 for w in toks); acc = 0
        for w in toks:
            s = t + dur * acc / n; acc += len(w) + 1; words.append({'w': w, 's': round(s, 3), 'e': round(t + dur * acc / n, 3)})
        out.append(a); t += dur
        p = 0.32 if c.endswith(('.', '!', '?', '…')) else 0.16 if c.endswith((',', ':', ';')) else 0.08
        out.append(np.zeros(int(p * SR), np.float32)); t += p
    a = np.concatenate(out) if out else np.zeros(1, np.float32)
    return a, words, t
regions = {}
for it in S['items']:
    regions[it['id']] = it['region']
    if it['kind'] == 'c': regions['c_' + it['iso']] = it['region']
audio, lines, t, prev = [], [], 0.0, None
prev_reg = None
for lid in S['order']:
    L = S['lines'][lid]; kind = L['kind']
    if prev is not None:
        pk = S['lines'][prev]['kind']
        if kind == 'h' or (pk == 'h' and kind == 'h'): gap = 0.28
        elif pk == 'h': gap = 0.75
        elif kind == 'c': gap = 0.18
        elif kind == 's': gap = 0.4
        elif lid == 'e1': gap = 1.0
        elif kind == 'e': gap = 0.38
        else: gap = 1.3 if regions.get(lid) != prev_reg else 0.85
        audio.append(np.zeros(int(gap * SR), np.float32)); t += gap
    voice = VO['c'] if kind == 'c' else VO['narr']
    a, ws, dur = synth_line(L['say'], voice, 1.08 if kind != 'c' else 1.0)
    # quitamos el silencio final que añade synth_line
    a = trim(a); dur = len(a) / SR
    for w in ws: w['s'] = round(w['s'] + t, 3); w['e'] = round(min(w['e'], dur) + t, 3)
    lines.append({'id': lid, 't0': round(t, 3), 't1': round(t + dur, 3), 'words': ws})
    audio.append(a); t += dur; prev = lid
    if lid in regions: prev_reg = regions[lid]
    print(lid, round(t, 1), flush=True)
audio.append(np.zeros(int(0.8 * SR), np.float32)); t += 0.8
A = np.concatenate(audio)
sf.write(P + 'out/voice24.wav', A, SR, subtype='PCM_16')
json.dump({'dur': round(t, 3), 'lines': lines}, open(P + 'out/timeline.json', 'w'), ensure_ascii=False)
print('dur', t)
