import json, subprocess, wave, numpy as np, sys
sys.argv = ['x']; sys.path.insert(0, '/home/claude/lx/tools')
SR = 48000
def rd(p):
    with wave.open(p) as w: return np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(np.float32) / 32768
v = rd('/home/claude/lx/out/voice.wav'); N = len(v)
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', '/home/claude/qt/out/music.wav', '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout
m = np.frombuffer(raw, np.float32)[:N].copy()
if len(m) < N: m = np.pad(m, (0, N - len(m)))
fi, fo = int(1.0 * SR), int(2.5 * SR); m[:fi] *= np.linspace(0, 1, fi); m[-fo:] *= np.linspace(1, 0, fo)
rms = lambda a: np.sqrt(np.mean(a[np.abs(a) > 1e-4] ** 2))
m *= (rms(v) / rms(m)) * 10 ** (-17 / 20)
env = np.convolve(np.abs(v), np.ones(4800) / 4800, 'same'); act = np.clip(env / (env.max() * 0.08), 0, 1)
act = np.convolve(act, np.ones(9600) / 9600, 'same'); m *= 1 - 0.45 * act
import render_lx as R
ev = [c['pill'] for c in R.CT] + [s['t'] for s in R.STARS] + [a['t'] + 0.55 for a in R.ARROWS]
ev += [R.HOOK['pais'] + 0.22 * (i + 1) for i in range(4)] + [R.wt('e2', *k) for k in (('Seis', 0), ('Seis', 1), ('Cinco', 0), ('tres', 0))] + R.RANK_T
ev += [r['t'] for b in R.SPEC_BARS for r in b['rows']]
t = np.arange(int(0.09 * SR)) / SR
f = 950 - 2600 * t; pop = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 55) * 0.5
pop += np.random.default_rng(1).normal(0, 1, len(t)) * np.exp(-t * 160) * 0.08
s = np.zeros(N, np.float32)
for e in ev:
    i = int(e * SR)
    if 0 <= i < N - len(pop): s[i:i + len(pop)] += pop * rms(v) / 0.12 * 0.35
y = v + m + s
y = y / np.abs(y).max() * 0.95
with wave.open('/home/claude/lx/out/audio_raw.wav', 'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((y * 32767).astype('<i2').tobytes())
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', '/home/claude/lx/out/audio_raw.wav', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11', '-ar', '48000', '-ac', '2', '/home/claude/lx/out/audio.wav'], check=True)
print('ok', len(ev))
