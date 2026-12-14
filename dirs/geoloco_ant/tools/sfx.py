# Efectos de sonido sintetizados (sin música ni voz) -> out/audio.wav
import json, numpy as np, soundfile as sf, sys
sys.path.insert(0, '/home/claude/geoloco_ant/tools')
from common import ROOT
SR = 48000
TL = json.load(open(f'{ROOT}/out/timeline.json'))
N = int(TL['frames'] / TL['fps'] * SR) + SR
mix = np.zeros((N, 2), np.float32)
rng = np.random.default_rng(3)
def env(n, a=0.005, d=0.2):
    t = np.arange(n) / SR
    return np.minimum(1, t / a) * np.exp(-t / d)
def tone(f, dur, d=0.15, a=0.004, harm=(1, .3, .1)):
    t = np.arange(int(dur * SR)) / SR
    s = sum(h * np.sin(2 * np.pi * f * (k + 1) * t) for k, h in enumerate(harm))
    return s * env(len(t), a, d)
def noise(dur): return rng.normal(0, 1, int(dur * SR))
def bandpass(x, f0, f1):
    X = np.fft.rfft(x); fr = np.fft.rfftfreq(len(x), 1 / SR)
    X[(fr < f0) | (fr > f1)] = 0; return np.fft.irfft(X, len(x))
def sweep_noise(dur, f0, f1, curve=1.0):
    n = int(dur * SR); x = noise(dur); out = np.zeros(n)
    seg = 2048
    for i in range(0, n, seg):
        u = (i / n) ** curve; fc = f0 + (f1 - f0) * u
        out[i:i + seg] = bandpass(x[i:i + seg + 0], fc * 0.6, fc * 1.6)[:len(out[i:i + seg])]
    return out
S = {}
t = np.arange(int(0.12 * SR)) / SR
S['pop'] = np.sin(2 * np.pi * (380 + 420 * np.exp(-t / 0.025)) * t) * env(len(t), 0.004, 0.035)
S['click'] = bandpass(noise(0.03), 2000, 8000) * env(int(0.03 * SR), 0.0005, 0.006) * 1.5
d = 0.45; n = int(d * SR); w = sweep_noise(d, 300, 1400); w *= np.sin(np.pi * np.arange(n) / n) ** 2; S['whoosh'] = w * 0.8
d = 0.9; n = int(d * SR); w = sweep_noise(d, 200, 1600, 0.7); w *= np.sin(np.pi * np.arange(n) / n) ** 1.5; S['whoosh_big'] = w
d = 1.6; n = int(d * SR); w = sweep_noise(d, 1600, 250); w *= np.sin(np.pi * np.arange(n) / n); S['zoom'] = w * 0.8
S['ding'] = tone(1046.5, 0.6, 0.14, harm=(1, .12)) + 0.45 * np.pad(tone(1568, 0.5, 0.12, harm=(1, .1)), (int(0.06 * SR), int(0.04 * SR)))[:int(0.6 * SR)]
t = np.arange(int(0.55 * SR)) / SR
f = 330 * np.exp(-t / 0.35)
S['buzz'] = (np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.3 * np.sin(4 * np.pi * np.cumsum(f) / SR)) * env(len(t), 0.01, 0.22)
d = 1.0; parts = np.zeros(int(d * SR))
for k, f in enumerate([1568, 2093, 2637, 3136, 2349, 2794]):
    o = int(k * 0.09 * SR); tt = tone(f, 0.5, 0.12, harm=(1, .1)); parts[o:o + len(tt)] += tt[:len(parts) - o] * 0.5
S['sparkle'] = parts; S['shimmer'] = parts * 0.8
d = 0.8; n = int(d * SR); w = sweep_noise(d, 1800, 400); w *= np.sin(np.pi * np.arange(n) / n); S['sweep'] = w * 0.7
t = np.arange(int(0.9 * SR)) / SR
S['impact'] = (np.sin(2 * np.pi * (55 + 60 * np.exp(-t / 0.05)) * t) * env(len(t), 0.002, 0.35) * 1.2
               + bandpass(noise(0.9), 100, 4000) * env(len(t), 0.001, 0.05) * 0.5)
for k in S: S[k] = S[k] / (np.abs(S[k]).max() + 1e-9)
GAIN = dict(pop=0.55, click=0.5, whoosh=0.35, whoosh_big=0.4, zoom=0.35, ding=0.45, buzz=0.5, sparkle=0.35, shimmer=0.3, sweep=0.3, impact=0.5)
for e in TL['sfx']:
    x = S[e['kind']] * e['vol'] * 0.5 * GAIN[e['kind']]
    i = int(e['t'] * SR); j = min(N, i + len(x))
    pan = 0.0
    mix[i:j, 0] += x[:j - i] * (1 - pan * 0.5); mix[i:j, 1] += x[:j - i] * (1 + pan * 0.5)
mix = mix[:int(TL['frames'] / TL['fps'] * SR)]
pk = np.abs(mix).max(); mix *= 0.45 / max(pk, 1e-9) if pk > 0.45 else 1
sf.write(f'{ROOT}/out/audio.wav', mix, SR, subtype='PCM_16')
print('audio', mix.shape[0] / SR, 's')
