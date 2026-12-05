import subprocess, wave, numpy as np, sys
sys.argv = ['x']; sys.path.insert(0, '/home/claude/ev/tools')
SR = 48000
def rd(p):
    with wave.open(p) as w: return np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(np.float32) / 32768
v = rd('/home/claude/ev/out/voice.wav'); N = len(v)
raw = subprocess.run(['ffmpeg', '-v', 'error', '-stream_loop', '-1', '-i', '/home/claude/qt/out/music.wav', '-t', str(N / SR + 1), '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout
m = np.frombuffer(raw, np.float32)[:N].copy()
if len(m) < N: m = np.pad(m, (0, N - len(m)))
fi, fo = int(1.0 * SR), int(2.0 * SR); m[:fi] *= np.linspace(0, 1, fi); m[-fo:] *= np.linspace(1, 0, fo)
rms = lambda a: np.sqrt(np.mean(a[np.abs(a) > 1e-4] ** 2))
m *= (rms(v) / rms(m)) * 10 ** (-17 / 20)
env = np.convolve(np.abs(v), np.ones(4800) / 4800, 'same'); act = np.clip(env / (env.max() * 0.08), 0, 1)
act = np.convolve(act, np.ones(9600) / 9600, 'same'); m *= 1 - 0.45 * act
import render_ev as R
ev = [c['pill'] for c in R.CT] + R.T_LEG + [x[0] for x in R.TEASE]
ev += [R.st('spAa', 1), R.st('spBa', 1), R.st('spCa', 1) - 0.2, R.st('spCa', 2), R.wt('spDa', 'mujeres'), R.wt('spDa', 'hombres'), R.wt('spDa', 'doce'),
       R.L['spEa']['t0'] + 0.1, R.wt('spEa', 'estados'), R.st('spEa', 1), R.st('spGa', 1), R.st('spGa', 2), R.L['spHa']['t0'] + 0.3, R.st('spHa', 1)] + [R.st('spFa', k) for k in range(1, 6)]
ev += [R.L['fa']['t0'], R.st('fa', 0) + 0.4, R.st('fa', 1)] + [R.st('e2', k) for k in (1, 3, 5, 7)] + [R.L['e3']['t0']]
ev += [R.T_FLY + 0.2 * i + 0.95 for i in range(len(R.HOOK_FL))]
t = np.arange(int(0.09 * SR)) / SR
f = 950 - 2600 * t; pop = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 55) * 0.5
pop += np.random.default_rng(1).normal(0, 1, len(t)) * np.exp(-t * 160) * 0.08
s = np.zeros(N, np.float32)
for e in ev:
    i = int(e * SR)
    if 0 <= i < N - len(pop): s[i:i + len(pop)] += pop * rms(v) / 0.12 * 0.3
y = v + m + s; y = y / np.abs(y).max() * 0.95
with wave.open('/home/claude/ev/out/audio_raw.wav', 'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((y * 32767).astype('<i2').tobytes())
print('ok', len(ev))
