"""Mezcla: voz + música (Kevin MacLeod, CC BY) + pops + tic de ruleta + hielo -> out/audio.wav (loudnorm -14)"""
import json, subprocess, numpy as np, soundfile as sf
P = '/home/user/ant/'; SR = 48000
v, sr = sf.read(P + 'out/voice.wav'); assert sr == SR
ev = json.load(open(P + 'out/events.json'))
N = len(v)
voice = np.zeros(N); voice[:len(v)] = v
# música en bucle
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-stream_loop', '-1', '-i', '/tmp/mus/musica/f1', '-t', str(N / SR), '-ar', str(SR), '-ac', '1', '/tmp/_mus.wav'], check=True)
m, _ = sf.read('/tmp/_mus.wav'); mus = np.zeros(N); mus[:min(N, len(m))] = m[:N]
def rms(x): return np.sqrt(np.mean(x ** 2) + 1e-12)
vr = rms(v[np.abs(v) > 0.01]) if np.any(np.abs(v) > 0.01) else 0.1
mus *= vr / rms(mus) * 10 ** (-17 / 20)
# ducking 45 % con la envolvente de la voz
hop = SR // 50
env = np.sqrt(np.convolve(voice ** 2, np.ones(hop) / hop, 'same'))
act = np.clip(env / (vr * 0.5), 0, 1)
k = int(0.3 * SR); act = np.convolve(act, np.ones(k) / k, 'same')
mus *= 1 - 0.45 * act
fi, fo = int(1 * SR), int(2.5 * SR)
mus[:fi] *= np.linspace(0, 1, fi); mus[-fo:] *= np.linspace(1, 0, fo)
sfx = np.zeros(N)
def add(t, s, g):
    i = int(t * SR)
    if i < 0 or i >= N: return
    j = min(N, i + len(s)); sfx[i:j] += s[:j - i] * g
tt = np.arange(int(0.09 * SR)) / SR
pop = np.sin(2 * np.pi * (950 - 4000 * tt) * tt) * np.exp(-tt * 45)
for t in ev['pops']: add(t, pop, vr * 0.9)
tt2 = np.arange(int(0.03 * SR)) / SR
tick = np.sin(2 * np.pi * 2200 * tt2) * np.exp(-tt2 * 160)
for t in ev['ticks']: add(t, tick, vr * 0.7)
# hielo: ruido filtrado con crujidos
rng = np.random.default_rng(1); L = int(1.2 * SR)
ice = rng.standard_normal(L) * np.exp(-np.arange(L) / SR * 4)
ice = np.diff(ice, prepend=0)
for c in range(12):
    i = rng.integers(0, L - 2000); ice[i:i + 400] += rng.standard_normal(400) * 3 * np.exp(-np.arange(400) / 80)
add(ev['freeze'], ice / np.max(np.abs(ice)), vr * 1.6)
mix = voice + mus + sfx
sf.write('/tmp/_mix.wav', mix / max(1, np.max(np.abs(mix))), SR)
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', '/tmp/_mix.wav', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11,volume=1.4dB,alimiter=limit=0.84:level=false', '-ar', str(SR), P + 'out/audio.wav'], check=True)
print('audio', N / SR)
