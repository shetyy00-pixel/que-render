"""Alarga pausas sin regenerar la voz: +HOLD tras cada frase terminada en punto (países y escenas) y +PRE antes de cada país.
Lee out/timeline_raw.json + out/voice_raw.wav, escribe out/timeline.json + out/voice.wav"""
import json, wave, numpy as np
P = '/home/claude/lx/out/'; HOLD, PRE = 0.3, 0.3
T = json.load(open(P + 'timeline_raw.json'))
with wave.open(P + 'voice_raw.wav') as w: SR = w.getframerate(); y = np.frombuffer(w.readframes(w.getnframes()), '<i2')
ins = []  # (tiempo original, segundos añadidos)
for L in T['lines']:
    i = L['id']
    if i.startswith('n_') or i.startswith('g_') or i.startswith('r_'): ins.append((L['t0'] - 0.01, PRE))
    if i[:2] in ('n_', 'sp', 'g_', 'r_'):
        for sg in L['segs'][:-1]:
            if sg['text'].rstrip().endswith(('.', '?', '!', ':')): ins.append((sg['e'] + 0.02, HOLD))
    if i.startswith('sp_') and i != 'sp_rank': ins.append((L['t1'] + 0.02, 1.2 if i == 'sp_clientes' else 0.7))
ins.sort()
def sh(t): return t + sum(d for ti, d in ins if ti <= t)
parts, last = [], 0
for ti, d in ins:
    k = int(ti * SR); parts += [y[last:k], np.zeros(int(d * SR), '<i2')]; last = k
parts.append(y[last:]); y2 = np.concatenate(parts)
for L in T['lines']:
    L['t0'] = round(sh(L['t0']), 3); L['t1'] = round(sh(L['t1'] - 1e-4), 3)
    for w in L['words']: w['s'] = round(sh(w['s']), 3); w['e'] = round(sh(w['e'] - 1e-4), 3)
    for s in L['segs']: s['s'] = round(sh(s['s']), 3); s['e'] = round(sh(s['e'] - 1e-4), 3)
T['dur'] = round(len(y2) / SR, 3)
with wave.open(P + 'voice.wav', 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(y2.tobytes())
json.dump(T, open(P + 'timeline.json', 'w'), ensure_ascii=False, indent=1)
print('pausas', len(ins), 'dur', T['dur'])
