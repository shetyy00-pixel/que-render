import subprocess, numpy as np, soundfile as sf, sys, json
SR = 48000
v, _ = sf.read('/home/user/ant/out/voice.wav'); N = len(v)
raw = subprocess.run(['ffmpeg', '-v', 'error', '-stream_loop', '-1', '-i', '/home/user/mus/f1', '-t', str(N / SR + 1), '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout
m = np.frombuffer(raw, np.float32)[:N].astype(np.float64).copy()
fi, fo = int(1.0 * SR), int(2.5 * SR); m[:fi] *= np.linspace(0, 1, fi); m[-fo:] *= np.linspace(1, 0, fo)
rms = lambda a: np.sqrt(np.mean(a[np.abs(a) > 1e-4] ** 2))
m *= (rms(v) / rms(m)) * 10 ** (-17 / 20)
env = np.convolve(np.abs(v), np.ones(4800) / 4800, 'same'); act = np.clip(env / (env.max() * 0.08), 0, 1)
act = np.convolve(act, np.ones(9600) / 9600, 'same'); m *= 1 - 0.45 * act
ev = json.load(open('/tmp/ev.json'))
t = np.arange(int(0.09 * SR)) / SR
f = 950 - 2600 * t; pop = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 55) * 0.5
pop += np.random.default_rng(1).normal(0, 1, len(t)) * np.exp(-t * 160) * 0.08
s = np.zeros(N)
for e in ev['pops']:
    i = int(e * SR)
    if 0 <= i < N - len(pop): s[i:i + len(pop)] += pop * rms(v) / 0.12 * 0.3
# golpe grave en el Tratado y crujido de hielo al congelar
fr = ev['freeze']
tt = np.arange(int(1.2 * SR)) / SR
crack = np.random.default_rng(2).normal(0, 1, len(tt)) * np.exp(-tt * 4) * 0.12 * (np.sin(2 * np.pi * 3 * tt) > 0)
i = int(fr * SR); s[i:i + len(crack)] += crack[:max(0, N - i)] * rms(v) / 0.12 * 0.3
y = v + m + s
y = y / np.abs(y).max() * 0.95
sf.write('/home/user/ant/out/audio_raw.wav', y, SR)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', '/home/user/ant/out/audio_raw.wav', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11', '-ar', '48000', '-ac', '2', '/home/user/ant/out/audio.wav'], check=True)
print('ok', len(ev['pops']), N / SR)
