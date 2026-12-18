# Procedural Christmas bed: "Jingle Bells" (J. Pierpont, 1857, public domain) arranged with synth glock, pizzicato bass, sleigh bells
import numpy as np, soundfile as sf, sys, json
from scipy.signal import butter, sosfilt
SR = 48000; BPM = 148; B = 60 / BPM
TOTAL = json.load(open('out/timeline.json'))['total'] + 2
rng = np.random.default_rng(1)
def f(n): return 440 * 2 ** ((n - 69) / 12)
N = {'C': 60, 'D': 62, 'E': 64, 'F': 65, 'G': 67, 'A': 69, 'B': 71}
mel = "E1 E1 E2 E1 E1 E2 E1 G1 C1.5 D.5 E4 F1 F1 F1.5 F.5 F1 E1 E1 E.5 E.5 E1 D1 D1 E1 D2 G2 E1 E1 E2 E1 E1 E2 E1 G1 C1.5 D.5 E4 F1 F1 F1.5 F.5 F1 E1 E1 E.5 E.5 G1 G1 F1 D1 C4"
MEL = []
for tok in mel.split():
    n = N[tok[0]] + 12; d = float(tok[1:]); MEL.append((n, d))
CH = ['C', 'C', 'C', 'C', 'F', 'C', 'D7', 'G', 'C', 'C', 'C', 'C', 'F', 'C', 'G', 'C']
CHN = {'C': [48, 52, 55], 'F': [53, 57, 60], 'G': [43, 47, 50], 'D7': [50, 54, 57]}
n = int(TOTAL * SR); out = np.zeros((n, 2), np.float32)
def put(sig, t, g, pan=0.0):
    i = int(t * SR)
    if i >= n: return
    s = sig[:n - i] * g; out[i:i + len(s), 0] += s * (1 - pan * 0.6); out[i:i + len(s), 1] += s * (1 + pan * 0.6)
def glock(fr, d=0.9):
    t = np.arange(int(d * SR)) / SR
    return (np.sin(2 * np.pi * fr * t) + 0.35 * np.sin(2 * np.pi * fr * 2.76 * t) * np.exp(-t * 9) + 0.15 * np.sin(2 * np.pi * fr * 5.4 * t) * np.exp(-t * 16)) * np.exp(-t * 3.2) * np.minimum(1, t / 0.002)
def pluck(fr, d=0.5):
    t = np.arange(int(d * SR)) / SR
    s = sum(np.sin(2 * np.pi * fr * k * t) / k * np.exp(-t * (5 + 3 * k)) for k in range(1, 6))
    return s * np.minimum(1, t / 0.003)
def bass(fr, d=0.45):
    t = np.arange(int(d * SR)) / SR
    return (np.sin(2 * np.pi * fr * t) + 0.3 * np.sin(4 * np.pi * fr * t)) * np.exp(-t * 6) * np.minimum(1, t / 0.004)
def bell():
    m = int(0.12 * SR); x = rng.normal(0, 1, m)
    x = sosfilt(butter(2, [6000, 12000], 'band', fs=SR, output='sos'), x)
    return x * np.exp(-np.arange(m) / SR * 40)
BELL = [bell() for _ in range(4)]
loop = 16 * 4 * B
k = 0; t0 = 0.0
while t0 < TOTAL:
    v = k % 4
    # bells: 8ths, accent on beats
    for j in range(32 * 4 // 2 * 2):
        tt = t0 + j * B / 2
        put(BELL[j % 4], tt, 0.10 if j % 2 == 0 else 0.06, pan=0.4 * (-1) ** j)
    for bar, ch in enumerate(CH):
        root, third, fifth = CHN[ch]
        for beat in range(4):
            tt = t0 + (bar * 4 + beat) * B
            put(bass(f(root - 12 if beat % 2 == 0 else fifth - 12)), tt, 0.32)
            if beat % 2 == 1:
                for q in (third, fifth, root + 12): put(pluck(f(q), 0.3), tt, 0.06, pan=-0.3)
            if v == 3:
                put(pluck(f([root, third, fifth, third][beat] + 12), 0.4), tt + B / 2, 0.07, pan=0.5)
    if v in (0, 2):
        tt = t0
        for nn, d in MEL:
            if v == 0: put(glock(f(nn + 12)), tt, 0.20, pan=0.2)
            else: put(pluck(f(nn), 0.6), tt, 0.22, pan=0.1)
            tt += d * B
    t0 += loop; k += 1
out = out / np.abs(out).max() * 0.8
sf.write('out/music.wav', out, SR)
print('music', TOTAL)
