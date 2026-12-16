# Builds out/timeline.json (line timings in the final video) and out/audio.wav (narrator + country voices + sfx)
# Usage: python3 timeline.py            (needs ffmpeg and the mp3s in data/)
import json, subprocess, os, sys, re
import numpy as np
ROOT = '/home/claude/geoloco_animals'
SR = 48000
REF = '/mnt/project-files/geoloco/animales-personas/guion_voz_EN_elevenlabs.txt'

def load_mp3(fn):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', fn, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()

# order of lines (narrator Nxx / country Pxx) from the reference block
ref = open(REF).read().split('REFERENCE (do not paste)')[1]
order = []
for l in ref.split('\n'):
    m = re.match(r'\[(N|P)(\d+)\] ([^:]+): (.*)', l)
    if m: order.append((m.group(1), int(m.group(2)), m.group(3).strip(), m.group(4).strip()))

tim = json.load(open(f'{ROOT}/data/tiempos_narrador.json'))
nar = load_mp3(f'{ROOT}/data/narrador_EN.mp3')
# Beli: remove the two places where the narrator says the old channel name
# ("Subscribe to GeoLoco." inside N30, and "...and see you in the next GeoLoco video!" at the end of N90)
def _cut(x, a, b, fade=0.015):
    ia, ib, nf = int(a * SR), int(b * SR), int(fade * SR)
    head, tail = x[:ia].copy(), x[ib:].copy()
    head[-nf:] *= np.linspace(1, 0, nf, dtype=np.float32); tail[:nf] *= np.linspace(0, 1, nf, dtype=np.float32)
    return np.concatenate([head, tail])
C0, C1 = 136.093, 137.513; DL = C1 - C0
nar = _cut(nar, C0, C1)
for k in range(29, len(tim)):
    if k > 29: tim[k]['start'] -= DL
    tim[k]['end'] -= DL
END90 = 460.539 - DL
tim[89]['end'] = END90
ie = int((END90 + 0.05) * SR); nf = int(0.04 * SR)
nar = nar[:ie].copy(); nar[-nf:] *= np.linspace(1, 0, nf, dtype=np.float32)
nar = np.concatenate([nar, np.zeros(int(0.3 * SR), np.float32)])
T_N = len(nar) / SR
# cut points: middle of the silence between line i and i+1
cuts = [0.0]
for i in range(len(tim) - 1):
    cuts.append((tim[i]['end'] + tim[i + 1]['start']) / 2)
cuts.append(T_N)

vf = sorted(os.listdir(f'{ROOT}/data/voices'))
voices = {int(f[1:3]): f for f in vf}

out = []; pieces = []; t = 0.35          # small lead-in
pieces.append(np.zeros(int(0.35 * SR), np.float32))
for kind, num, who, txt in order:
    if kind == 'N':
        a, b = cuts[num - 1], cuts[num]
        seg = nar[int(a * SR):int(b * SR)]
        s0 = t + (tim[num - 1]['start'] - a); s1 = t + (tim[num - 1]['end'] - a)
        out.append(dict(id=f'N{num:02d}', kind='N', n=num, text=txt, t0=round(t, 3), t1=round(t + len(seg) / SR, 3),
                        s0=round(s0, 3), s1=round(s1, 3)))
        pieces.append(seg); t += len(seg) / SR
    else:
        v = load_mp3(f'{ROOT}/data/voices/{voices[num]}')
        # trim leading/trailing silence
        idx = np.where(np.abs(v) > 0.01)[0]
        if len(idx): v = v[max(0, idx[0] - int(0.03 * SR)):idx[-1] + int(0.08 * SR)]
        g0 = np.zeros(int(0.12 * SR), np.float32); g1 = np.zeros(int(0.30 * SR), np.float32)
        pieces.append(g0); t += len(g0) / SR
        out.append(dict(id=f'P{num:02d}', kind='P', n=num, who=who, text=txt, t0=round(t, 3), t1=round(t + len(v) / SR, 3),
                        s0=round(t, 3), s1=round(t + len(v) / SR, 3)))
        pieces.append(v * 0.95); t += len(v) / SR
        pieces.append(g1); t += len(g1) / SR
tail = np.zeros(int(2.2 * SR), np.float32); pieces.append(tail); t += len(tail) / SR
voice = np.concatenate(pieces)
TOTAL = len(voice) / SR
json.dump(dict(total=TOTAL, lines=out), open(f'{ROOT}/out/timeline.json', 'w'), indent=1)
np.save('/home/claude/aux/voice.npy', voice)
print('total', round(TOTAL, 2), 's', len(out), 'lines')
