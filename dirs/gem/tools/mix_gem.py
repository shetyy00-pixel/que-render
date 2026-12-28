"""Mezcla final: voz + 4 canciones (una por nivel, con fundido) + muy pocos efectos suaves; -14 LUFS."""
import sys, subprocess, wave, numpy as np
sys.argv = ['x']; sys.path.insert(0, '/home/claude/gem/tools')
from scipy.ndimage import uniform_filter1d
from scipy.signal import butter, sosfilt
import render_gem as R
P, SR = R.P, 48000
def lee(f): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32).reshape(-1, 2)
v = lee(P + 'out/voice.wav')[:, 0] * 1.0; N = int(np.ceil(R.TOTAL * 60) / 60 * SR); v = np.pad(v, (0, max(0, N - len(v))))[:N]
rms = lambda a: float(np.sqrt(np.mean(a[np.abs(a) > 1e-4] ** 2))); rv = rms(v)
# una canción por tramo; se cambia en la cortinilla de cada nivel
PLAN = [(0, 'monkeys'), (R.t0('s3'), 'carefree'), (R.t0('s2'), 'sneaky'), (R.t0('s1'), 'duck'), (R.t0('s5'), 'monkeys'), (R.TOTAL, None)]
m = np.zeros((N, 2), np.float32); X = int(1.2 * SR)
for (a, n), (b, _) in zip(PLAN, PLAN[1:]):
    s = lee(P + f'musica/{n}.ogg'); nz = np.flatnonzero(np.abs(s).max(1) > .01); s = s[nz[0]:nz[-1]]; s = s / rms(s)
    i0 = max(0, int((a - .6) * SR)); i1 = min(N, int((b + .6) * SR)); L = i1 - i0; o = s.copy(); x = 2 * SR; r = np.linspace(0, 1, x, dtype=np.float32)[:, None]
    while len(o) < L: o = np.concatenate([o[:-x], o[-x:] * np.sqrt(1 - r) + s[:x] * np.sqrt(r), s[x:]])
    o = o[:L].copy(); w = np.linspace(0, 1, X, dtype=np.float32)[:, None]
    if a: o[:X] *= np.sqrt(w)
    if b < R.TOTAL: o[-X:] *= np.sqrt(1 - w)
    m[i0:i1] += o
f = int(.4 * SR); m[:f] *= np.linspace(0, 1, f)[:, None]; f = int(2.5 * SR); m[-f:] *= np.linspace(1, 0, f)[:, None]
env = uniform_filter1d(np.abs(v), 4800); habla = uniform_filter1d(np.clip(env / (env.max() * .08), 0, 1), 14400)
m *= rv * 10 ** (-14.5 / 20) * (1 - .45 * habla)[:, None]
# efectos: solo cortinillas de nivel (aire suave) y aciertos de los retos (toque grave y corto)
rng = np.random.default_rng(1); s = np.zeros(N, np.float32)
def pon(t, x, g):
    i = max(0, int(t * SR)); x = x[:N - i]; s[i:i + len(x)] += (x / np.abs(x).max() * rv * g).astype(np.float32)
n = int(.7 * SR); t = np.arange(n) / n; aire = sosfilt(butter(2, [300, 2200], 'band', fs=SR, output='sos'), rng.normal(0, 1, n)) * np.sin(np.pi * t) ** 2
t = np.arange(int(.22 * SR)) / SR; toque = np.sin(2 * np.pi * (420 * t - 300 * t * t)) * np.exp(-t * 22) * np.clip(t / .004, 0, 1)
niv = ['s4', 's3', 's2', 's1', 's5', 'z0', 'e1']; aci = ['q6', 'q4', 'q8', 'q2', 'q10', 'p3', 'f4']
for k in niv: pon(R.t0(k) - .45, aire, .5)
for k in aci: pon(R.t0(k) - .05, toque, .55)
y = v[:, None] + m + s[:, None]; y *= .95 / np.abs(y).max()
with wave.open('/tmp/gem_raw.wav', 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((y * 32767).astype('<i2').tobytes())
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', '/tmp/gem_raw.wav', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11,volume=0.8dB,alimiter=limit=0.84:level=false', '-ar', '48000', '-ac', '2', P + 'out/audio.wav'], check=True)
print('efectos', len(niv) + len(aci), 'de', len(R.POPS), 'fotogramas', int(np.ceil(R.TOTAL * 60)), 'segundos', N / SR)
