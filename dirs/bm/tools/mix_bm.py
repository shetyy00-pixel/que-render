import subprocess, wave, numpy as np, sys
sys.argv = ['x']; sys.path.insert(0, '/home/claude/bm/tools')
SR = 48000; P = '/home/claude/bm/'
def rd(p):
    with wave.open(p) as w:
        sr = w.getframerate(); a = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(np.float32) / 32768
        if w.getnchannels() > 1: a = a.reshape(-1, w.getnchannels()).mean(1)
    return a, sr
v, sr = rd(P + 'out/voice.wav')
if sr != SR:
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', P + 'out/voice.wav', '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout
    v = np.frombuffer(raw, np.float32).copy()
N = len(v)
raw = subprocess.run(['ffmpeg', '-v', 'error', '-stream_loop', '-1', '-i', P + 'assets/music_bed.m4a', '-t', str(N / SR + 1), '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout
m = np.frombuffer(raw, np.float32)[:N].copy()
if len(m) < N: m = np.pad(m, (0, N - len(m)))
fi, fo = int(1.0 * SR), int(2.5 * SR); m[:fi] *= np.linspace(0, 1, fi); m[-fo:] *= np.linspace(1, 0, fo)
rms = lambda a: np.sqrt(np.mean(a[np.abs(a) > 1e-4] ** 2))
m *= (rms(v) / rms(m)) * 10 ** (-17 / 20)
env = np.convolve(np.abs(v), np.ones(4800) / 4800, 'same'); act = np.clip(env / (env.max() * 0.08), 0, 1)
act = np.convolve(act, np.ones(9600) / 9600, 'same'); m *= 1 - 0.45 * act
import render_bm as R
ev = [c['pill'] for c in R.CT]
for g in R.GR: ev += sorted(g['times'].values())[::5 if g['type'] == 'rafaga' else 1]
for sp in R.SPS:
    if sp['type'] == 'india': ev += [R.find(sp['id'], 'jornada'), R.find(sp['id'], 'big')]
    if sp['type'] == 'rank': ev += [R.rank_t(sp['id'], k) for _, k in R.RANK]
    if sp['type'] == 'africa': ev += [R.find(sp['id'], k) for _, k in R.AFR4]
ev += [R.T_SUEL, R.T_TRAB, R.T_MAS - 0.05, R.T_ANOS] + [R.T_PAIS3 + 0.45 + 0.18 * j for j in range(5)]
ev += [R.find('e2', k, k=j) for k, j in [('diecisiete', 0), ('veintitres', 0), ('treinta', 0), ('catorce', 0)]]
ev = sorted(set(round(e, 2) for e in ev if e is not None and e > 0))
ev2 = []
for e in ev:
    if not ev2 or e - ev2[-1] >= 0.12: ev2.append(e)
t = np.arange(int(0.09 * SR)) / SR
f = 950 - 2600 * t; pop = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 55) * 0.5
pop += np.random.default_rng(1).normal(0, 1, len(t)) * np.exp(-t * 160) * 0.08
s = np.zeros(N, np.float32)
for e in ev2:
    i = int(e * SR)
    if 0 <= i < N - len(pop): s[i:i + len(pop)] += pop * rms(v) / 0.12 * 0.3
y = v + m + s
y = y / np.abs(y).max() * 0.95
with wave.open(P + 'out/audio_raw.wav', 'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((y * 32767).astype('<i2').tobytes())
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', P + 'out/audio_raw.wav', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11', '-ar', '48000', '-ac', '2', '-c:a', 'pcm_s16le', P + 'out/audio.wav'], check=True)
print('ok', len(ev2), N / SR)
