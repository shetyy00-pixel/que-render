"""Mezcla: voz + música (Kevin MacLeod "Wholesome", CC BY) a -17 dB con ducking + pops. Salida out/audio.wav a -14 LUFS."""
import re, subprocess, json, sys, numpy as np, soundfile as sf
sys.argv = ['x']; sys.path.insert(0, '/home/claude/est/tools')
P = '/home/claude/est/'; SR = 48000
v, sr = sf.read(P + 'out/voice.wav')
if v.ndim > 1: v = v.mean(1)
import render_est as R
N = int(np.ceil(R.TL['dur'] * 60) / 60 * SR); v = np.pad(v, (0, max(0, N - len(v))))[:N]
raw = subprocess.run(['ffmpeg', '-v', 'error', '-stream_loop', '-1', '-i', P + 'musica/f1.mp3', '-t', str(N / SR + 1), '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout
m = np.frombuffer(raw, np.float32)[:N].astype(np.float64)
if len(m) < N: m = np.pad(m, (0, N - len(m)))
fi, fo = int(1.0 * SR), int(2.5 * SR); m[:fi] *= np.linspace(0, 1, fi); m[-fo:] *= np.linspace(1, 0, fo)
rms = lambda a: np.sqrt(np.mean(a[np.abs(a) > 1e-4] ** 2))
g = rms(v); m *= (g / rms(m)) * 10 ** (-17 / 20)
env = np.convolve(np.abs(v), np.ones(4800) / 4800, 'same'); act = np.clip(env / (env.max() * 0.08), 0, 1)
act = np.convolve(act, np.ones(9600) / 9600, 'same'); m *= 1 - 0.45 * act
rng = np.random.default_rng(1); s = np.zeros(N)
def add(i, x, a):
    i = int(i)
    if 0 <= i < N: j = min(N, i + len(x)); s[i:j] += x[:j - i] * a
t = np.arange(int(0.09 * SR)) / SR
pop = np.sin(2 * np.pi * np.cumsum(950 - 2600 * t) / SR) * np.exp(-t * 55) * 0.5 + rng.normal(0, 1, len(t)) * np.exp(-t * 160) * 0.08
td = np.arange(int(0.16 * SR)) / SR   # "borrado": golpe grave suave
thud = np.sin(2 * np.pi * np.cumsum(260 - 900 * td) / SR) * np.exp(-td * 28) * 0.55
ev = [x['t_val'] for x in R.R1 + R.R2 if not x.get('silent')]
ev += [sv['ts'] for sv in R.SAVE_T.values()] + [R.t0(i) for i in range(99, 104)]
ev += [R.find(4, 'estados'), R.find(4, 'gris'), R.find(5, 'ciento'), R.find(1, 'veintitres'), R.find(2, 'cuatro')]
ev += [R.CK[k] + 0.4 for k in R.CK]
last = -1
for e in sorted(set(round(x, 2) for x in ev)):
    if e - last < 0.07: continue
    add(e * SR, pop, g / 0.12 * 0.3); last = e
er = sorted(list(R.ER1.values()) + list(R.ER2.values()) + list(R.EC.values()) + list(R.EC2.values())); last = -1
for e in er:
    if e - last < 0.11: continue
    add(e * SR, thud, g / 0.12 * 0.22); last = e
tw = np.arange(int(0.55 * SR)) / SR
wh = np.convolve(rng.normal(0, 1, len(tw)), np.ones(8) / 8, 'same') * np.sin(np.pi * tw / 0.55) ** 2 * 0.4
for li in list(R.BANNERS) + [64, 69, 73]: add((R.t0(li) - 0.45) * SR, wh, g / 0.12 * 0.28)
y = v + m + s; y = y / np.abs(y).max() * 0.95
sf.write(P + 'out/audio_raw.wav', y, SR)
def chain(g): return f'acompressor=threshold=-20dB:ratio=2.5:attack=6:release=120,volume={g:.2f}dB,alimiter=limit=0.84:attack=3:release=60:level=false'
def meas(g):
    o = subprocess.run(['ffmpeg', '-hide_banner', '-i', P + 'out/audio_raw.wav', '-af', chain(g) + ',ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
    return float(re.findall(r'I:\s+(-?[\d.]+) LUFS', o)[-1])
o = subprocess.run(['ffmpeg', '-hide_banner', '-i', P + 'out/audio_raw.wav', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr
js = json.loads(o[o.rindex('{'):o.rindex('}') + 1]); g = -14.0 - float(js['input_i'])
for _ in range(5):
    i_ = meas(g); print('loud', round(g, 2), i_)
    if abs(i_ + 14) < 0.25: break
    g += (-14 - i_) * 1.15
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', P + 'out/audio_raw.wav', '-af', chain(g), '-ar', '48000', '-ac', '2', P + 'out/audio.wav'], check=True)
print('ok', round(N / SR, 2))
