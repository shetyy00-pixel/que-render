import subprocess, wave, numpy as np, sys
sys.argv = ['x']; sys.path.insert(0, '/home/claude/kf/tools')
SR = 48000
def rd(p):
    with wave.open(p) as w: return np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(np.float32) / 32768
v = rd('/home/claude/kf/out/voice.wav'); N = len(v)
raw = subprocess.run(['ffmpeg', '-v', 'error', '-stream_loop', '-1', '-i', '/home/user/alexazoo07/claude-render/qtpy/assets/music_bed.m4a', '-t', str(N / SR + 1), '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout
m = np.frombuffer(raw, np.float32)[:N].copy()
if len(m) < N: m = np.pad(m, (0, N - len(m)))
fi, fo = int(1.0 * SR), int(2.5 * SR); m[:fi] *= np.linspace(0, 1, fi); m[-fo:] *= np.linspace(1, 0, fo)
rms = lambda a: np.sqrt(np.mean(a[np.abs(a) > 1e-4] ** 2))
m *= (rms(v) / rms(m)) * 10 ** (-17 / 20)
env = np.convolve(np.abs(v), np.ones(4800) / 4800, 'same'); act = np.clip(env / (env.max() * 0.08), 0, 1)
act = np.convolve(act, np.ones(9600) / 9600, 'same'); m *= 1 - 0.45 * act
import render_kf as R
ev = [c['tnum'] for c in R.CT if c['kind_'] != 'cg'] + [c['tsize'] for c in R.CT] + list(R.T_LEG) + [R.wt('e2', k) for k in ('setenta', 'sesenta', 'cincuenta')]
ev = sorted(set(round(e, 2) for e in ev))
t = np.arange(int(0.09 * SR)) / SR
f = 950 - 2600 * t; pop = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 55) * 0.5
pop += np.random.default_rng(1).normal(0, 1, len(t)) * np.exp(-t * 160) * 0.08
s = np.zeros(N, np.float32)
for e in ev:
    i = int(e * SR)
    if 0 <= i < N - len(pop): s[i:i + len(pop)] += pop * rms(v) / 0.12 * 0.3
y = v + m + s
y = y / np.abs(y).max() * 0.95
with wave.open('/home/claude/kf/out/audio_raw.wav', 'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((y * 32767).astype('<i2').tobytes())
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', '/home/claude/kf/out/audio_raw.wav', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11', '-ar', '48000', '-c:a', 'aac', '-b:a', '192k', '/home/claude/kf/out/audio.m4a'], check=True)
print('ok', len(ev))
