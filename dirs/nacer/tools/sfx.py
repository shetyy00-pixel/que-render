# Efectos de sonido sintetizados (sin música ni voz) -> out/audio.wav
import json, numpy as np, soundfile as sf, sys

ROOT = '/home/claude/nacer'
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
S['pop'] = np.sin(2 * np.pi * (500 + 900 * np.exp(-t / 0.02)) * t) * env(len(t), 0.002, 0.04)
S['click'] = bandpass(noise(0.03), 2000, 8000) * env(int(0.03 * SR), 0.0005, 0.006) * 1.5
d = 0.45; n = int(d * SR); w = sweep_noise(d, 400, 2500); w *= np.sin(np.pi * np.arange(n) / n) ** 2; S['whoosh'] = w * 0.8
d = 0.9; n = int(d * SR); w = sweep_noise(d, 200, 3000, 0.7); w *= np.sin(np.pi * np.arange(n) / n) ** 1.5; S['whoosh_big'] = w
d = 1.6; n = int(d * SR); w = sweep_noise(d, 3000, 300); w *= np.sin(np.pi * np.arange(n) / n); S['zoom'] = w * 0.8
S['ding'] = tone(1318.5, 0.6, 0.18, harm=(1, .25, .08)) + 0.6 * np.pad(tone(1760, 0.5, 0.16, harm=(1, .2)), (int(0.06 * SR), int(0.04 * SR)))[:int(0.6 * SR)]
t = np.arange(int(0.55 * SR)) / SR
S['buzz'] = (np.sign(np.sin(2 * np.pi * 110 * t)) * 0.5 + np.sin(2 * np.pi * 116 * t) * 0.5) * env(len(t), 0.01, 0.25) * 0.6
d = 1.0; parts = np.zeros(int(d * SR))
for k, f in enumerate([1568, 2093, 2637, 3136, 2349, 2794]):
    o = int(k * 0.09 * SR); tt = tone(f, 0.5, 0.12, harm=(1, .1)); parts[o:o + len(tt)] += tt[:len(parts) - o] * 0.5
S['sparkle'] = parts; S['shimmer'] = parts * 0.8
d = 0.8; n = int(d * SR); w = sweep_noise(d, 3500, 600); w *= np.sin(np.pi * np.arange(n) / n); S['sweep'] = w * 0.7
t = np.arange(int(0.9 * SR)) / SR
S['impact'] = (np.sin(2 * np.pi * (55 + 60 * np.exp(-t / 0.05)) * t) * env(len(t), 0.002, 0.35) * 1.2
               + bandpass(noise(0.9), 100, 4000) * env(len(t), 0.001, 0.05) * 0.5)
for k in S: S[k] = S[k] / (np.abs(S[k]).max() + 1e-9)
for e in TL['sfx']:
    x = S[e['kind']] * e['vol'] * 0.5
    i = int(e['t'] * SR); j = min(N, i + len(x))
    pan = 0.0
    mix[i:j, 0] += x[:j - i] * (1 - pan * 0.5); mix[i:j, 1] += x[:j - i] * (1 + pan * 0.5)
mix = mix[:int(TL['frames'] / TL['fps'] * SR)] * 0.55
v, vsr = sf.read(f'{ROOT}/out/voice.wav', dtype='float32')
assert vsr == SR
n = min(len(v), len(mix)); mix[:n, 0] += v[:n]; mix[:n, 1] += v[:n]
pk = np.abs(mix).max(); mix *= 0.95 / max(pk, 1e-9) if pk > 0.95 else 1
sf.write(f'{ROOT}/out/audio.wav', mix, SR, subtype='PCM_16')
print('audio', mix.shape[0] / SR, 's')
