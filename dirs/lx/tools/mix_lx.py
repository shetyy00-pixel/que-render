"""Mezcla: voz + música (Kevin MacLeod, CC BY) a -17 dB con ducking 45 % + pops en cada píldora/leyenda/caja; loudnorm -14 → out/audio.m4a"""
import json, subprocess, wave, numpy as np, sys
SR = 48000; P = '/home/claude/lx/'
def rd(p):
    with wave.open(p) as w: return np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(np.float32) / 32768
v = rd(P + 'out/voice.wav'); N = len(v)
raw = subprocess.run(['ffmpeg', '-v', 'error', '-stream_loop', '-1', '-i', '/home/claude/lx/assets/music_bed.mp3', '-t', str(N / SR + 1),
                      '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout
m = np.frombuffer(raw, np.float32)[:N].copy()
if len(m) < N: m = np.pad(m, (0, N - len(m)))
fi, fo = int(1.0 * SR), int(2.5 * SR); m[:fi] *= np.linspace(0, 1, fi); m[-fo:] *= np.linspace(1, 0, fo)
def ma(a, k):
    c = np.cumsum(np.concatenate([[0.0], a.astype(np.float64)])); i = np.arange(len(a)); lo = np.clip(i - k // 2, 0, len(a)); hi = np.clip(i + k - k // 2, 0, len(a))
    return ((c[hi] - c[lo]) / k).astype(np.float32)
rms = lambda a: np.sqrt(np.mean(a[np.abs(a) > 1e-4] ** 2))
m *= (rms(v) / rms(m)) * 10 ** (-17 / 20)
env = ma(np.abs(v), 4800); act = np.clip(env / (env.max() * 0.08), 0, 1)
act = ma(act, 9600); m *= 1 - 0.45 * act
sys.argv = ['x']; sys.path.insert(0, P + 'tools')
import render_lx as R
ev = [c['pill'] for c in R.CT] + list(R.T_LEG) + list(R.T_H2) + [R.find('e2', k) for k in ('campo', 'mineria', 'petroleo', 'fabricas', 'turismo')]
ev += [c['tfact'] for c in R.CT if c.get('tfact')]
for c in R.CT:
    ev += [c['tp2']] if c.get('p2') else []
    ev += [x[0] for x in c.get('ext', [])]
    ev += [td for g_ in c.get('groups', []) for _, td in g_['d']]
for sp in R.SPS:
    if sp['type'] == 'rank': ev += [x[3] for x in R.RANKT]
    if sp['type'] == 'puros': ev += [R.find(sp['id'], 'cuba', k=1), R.find(sp['id'], 'republica', k=1)]
    if sp['type'] == 'brasil': ev += [R.find(sp['id'], k) for k in ('cafe', 'azucar', 'naranja', 'carne', 'pollo', 'aviones')]
    ev += [x[2] for x in R.SPA.get(sp['id'], [])] + [x[1] for x in R.SPA.get(sp['id'] + '_big', [])]
    if sp['type'] == 'litio': ev += [R.find(sp['id'], 'mitad')]
t = np.arange(int(0.09 * SR)) / SR
f = 950 - 2600 * t; pop = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 55) * 0.5
pop += np.random.default_rng(1).normal(0, 1, len(t)) * np.exp(-t * 160) * 0.08
s = np.zeros(N, np.float32)
for e in ev:
    i = int(e * SR)
    if 0 <= i < N - len(pop): s[i:i + len(pop)] += pop * rms(v) / 0.12 * 0.35
y = v + m + s; y = y / np.abs(y).max() * 0.95
with wave.open(P + 'out/audio_raw.wav', 'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((y * 32767).astype('<i2').tobytes())
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', P + 'out/audio_raw.wav', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11', '-ar', '48000', '-ac', '2', '-c:a', 'aac', '-b:a', '256k', P + 'out/audio.m4a'], check=True)
print('ok', len(ev))
