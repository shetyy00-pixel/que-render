"""Mezcla: voz + música (-17 dB, baja un 45 % cuando se habla) + «pop» en cada elemento que aparece; -14 LUFS."""
import sys, subprocess, wave, numpy as np
sys.argv = ['x']; sys.path.insert(0, '/home/claude/gem/tools')
from scipy.ndimage import uniform_filter1d
import render_gem as R
P, SR = R.P, 48000
with wave.open(P + 'out/voice.wav') as w: v = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(np.float32) / 32768
N = int(np.ceil(R.TOTAL * 60) / 60 * SR); v = np.pad(v, (0, max(0, N - len(v))))[:N]
m = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', P + 'musica/wholesome.mp3', '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout, np.float32)
x = 4 * SR; r = np.linspace(0, 1, x, dtype=np.float32); out = m.copy()      # la pista se repite con fundido cruzado
while len(out) < N: out = np.concatenate([out[:-x], out[-x:] * np.sqrt(1 - r) + m[:x] * np.sqrt(r), m[x:]])
m = out[:N].copy(); m[:SR] *= np.linspace(0, 1, SR); fo = int(2.5 * SR); m[-fo:] *= np.linspace(1, 0, fo)
rms = lambda a: np.sqrt(np.mean(a[np.abs(a) > 1e-4] ** 2)); rv = rms(v)
m *= rv / rms(m) * 10 ** (-17 / 20); env = uniform_filter1d(np.abs(v), 4800); m *= 1 - .45 * uniform_filter1d(np.clip(env / (env.max() * .08), 0, 1), 9600)
t = np.arange(int(.09 * SR)) / SR; pop = np.sin(2 * np.pi * np.cumsum(950 - 2600 * t) / SR) * np.exp(-t * 55) * .5 + np.random.default_rng(1).normal(0, 1, len(t)) * np.exp(-t * 160) * .08
ev = []
for e in sorted(R.POPS):
    if not ev or e - ev[-1] > .07: ev.append(e)
s = np.zeros(N, np.float32); rej = (R.t0('z1'), R.t0('e1'))
for e in ev:
    i = int(e * SR); g = .16 if rej[0] < e < rej[1] else .35
    if 0 <= i < N - len(pop): s[i:i + len(pop)] += (pop * rv / .12 * g).astype(np.float32)
y = v + m + s; y *= .95 / np.abs(y).max()
with wave.open('/tmp/gem_raw.wav', 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((y * 32767).astype('<i2').tobytes())
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', '/tmp/gem_raw.wav', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11,volume=1.8dB,alimiter=limit=0.84:level=false', '-ar', '48000', '-ac', '2', P + 'out/audio.wav'], check=True)
print('pops', len(ev), 'fotogramas', int(np.ceil(R.TOTAL * 60)), 'segundos', N / SR)
