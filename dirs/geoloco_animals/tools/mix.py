# Final audio: voice (out/voice.npy from timeline.py) + synthetic sfx synced with the render events -> out/audio.wav
import sys, os, math, wave
import numpy as np
sys.argv = ['render.py', 'none']
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render as R
SR = 48000
voice = np.load('/home/claude/aux/voice.npy')
N = int(math.ceil(R.TOTAL * SR)) + SR
L = np.zeros(N, np.float32); Rt = np.zeros(N, np.float32)
L[:len(voice)] += voice; Rt[:len(voice)] += voice
rng = np.random.default_rng(1)

def add(sig, t, gain=1.0, pan=0.0):
    i = int(t * SR)
    if i < 0 or i >= N: return
    sig = sig[:N - i] * gain
    L[i:i + len(sig)] += sig * (1 - max(0, pan)); Rt[i:i + len(sig)] += sig * (1 + min(0, pan))

def env(n, a=0.005, d=0.1):
    t = np.arange(n) / SR
    return np.minimum(1, t / a) * np.exp(-t / d)
def pop(f0=900, f1=300, dur=0.09):
    n = int(dur * SR); t = np.arange(n) / SR
    f = f0 * (f1 / f0) ** (t / dur); ph = 2 * np.pi * np.cumsum(f) / SR
    return (np.sin(ph) * env(n, 0.002, dur / 3)).astype(np.float32)
def whoosh(dur=0.9):
    n = int(dur * SR); x = rng.normal(0, 1, n).astype(np.float32)
    # moving band-pass via simple one-pole filters
    y = np.zeros(n, np.float32); lp = 0.0; hp = 0.0; prev = 0.0
    for i in range(0, n):
        u = i / n; a = 0.02 + 0.25 * math.sin(math.pi * u)
        lp += a * (x[i] - lp); y[i] = lp
    y = y - np.convolve(y, np.ones(64) / 64, 'same')
    w = np.sin(np.pi * np.linspace(0, 1, n)) ** 2
    return (y * w / (np.abs(y).max() + 1e-6)).astype(np.float32)
def ding(f=1320, dur=0.7):
    n = int(dur * SR); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * f * 2.01 * t) + 0.25 * np.sin(2 * np.pi * f * 3.02 * t)
    return (s * env(n, 0.003, 0.22) / 1.75).astype(np.float32)
def chord(fs, dur=1.2):
    n = int(dur * SR); t = np.arange(n) / SR
    s = sum(np.sin(2 * np.pi * f * t) for f in fs) / len(fs)
    return (s * env(n, 0.01, 0.45)).astype(np.float32)
def click():
    n = int(0.03 * SR); return (rng.normal(0, 1, n) * env(n, 0.0005, 0.004)).astype(np.float32)

WH = whoosh(); POP = [pop(700 + 80 * k, 260 + 20 * k) for k in range(6)]
DING = ding(); WIN = chord([523.25, 659.25, 783.99, 1046.5]); LOSE = chord([392, 370, 349.2], 0.9)

for i, sc in enumerate(R.SC):
    if i and R.cam_for(R.SC[i - 1]) != R.cam_for(sc): add(WH, sc['t0'] - 0.05, 0.18)
    if sc.get('banner') and not sc.get('cont'):
        add(DING, sc['tb'] + 0.35, 0.16)
        add(WIN if sc['ratio'] >= 1 else LOSE, sc['tb'] + 1.9, 0.10)
        if sc['an'] != 'all':
            n = int(R.clamp(6 + sc['ratio'] * 2.2, 6, 64)); span = min(2.6, max(1.0, (sc['t1'] - sc['tb']) * 0.5))
            k_ = min(n, 14)
            for j in range(k_):
                jj = int(j * (n - 1) / max(1, k_ - 1))
                add(POP[j % 6], sc['tb'] + 0.7 + span * jj / max(1, n - 1), 0.09, pan=(j % 3 - 1) * 0.4)
    for w in sc.get('w', []):
        if w[0] in ('roundcard',):
            add(WIN, sc['t0'] + 0.05, 0.12)
        elif w[0] in ('sticker', 'sticker2', 'versus', 'ratio3', 'mystery', 'guess', 'formula', 'rule', 'sources', 'chips', 'bigcount',
                      'lifecycle', 'teaser', 'eartag', 'triple', 'triple2', 'past', 'region', 'horses', 'five', 'census', 'dzud', 'biomass', 'outro', 'hook'):
            add(POP[2], sc['t0'] + w[1], 0.12)
        if w[0] == 'subscribe':
            add(click(), sc['t0'] + 2.25, 0.5); add(DING, sc['t0'] + 2.4, 0.14)
    if sc.get('confetti'): add(WIN, sc['tb'] + 0.5, 0.16)
for p in R.PL: add(POP[4], p['t0'] - 0.1, 0.07)
for n in (87, 88): add(POP[3], R.LN(n)['t0'], 0.1)

st = np.stack([L, Rt], 1)
st = st[:int(math.ceil(R.TOTAL * SR))]
pk = np.abs(st).max(); st = st / max(1.0, pk / 0.97)
with wave.open(f'{R.ROOT}/out/audio.wav', 'wb') as wf:
    wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
    wf.writeframes((st * 32767).astype(np.int16).tobytes())
print('audio', st.shape[0] / SR, 'peak', pk)
