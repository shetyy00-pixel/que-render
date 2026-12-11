"""Mezcla: voz + música (Kevin MacLeod, CC BY) + pops en cada aterrizaje/mensaje + golpe grave en cada «no cabe». Salida out/audio.wav a -14 LUFS."""
import re, subprocess, json, sys, numpy as np, soundfile as sf
sys.argv = ['x', 'info0']; sys.path.insert(0, '/home/claude/mx/tools')
P = '/home/claude/mx/'; SR = 48000
v, sr = sf.read(P + 'out/voice.wav')
if v.ndim > 1: v = v.mean(1)
if sr != SR:
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', P + 'out/voice.wav', '-ac', '1', '-ar', str(SR), '-f', 'f64le', '-'], capture_output=True).stdout
    v = np.frombuffer(raw, np.float64).copy()
import render_mx as R
N = int(np.ceil(R.TOTAL * 60) / 60 * SR); v = np.pad(v, (0, max(0, N - len(v))))[:N]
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
tb = np.arange(int(0.35 * SR)) / SR
thud = np.sin(2 * np.pi * np.cumsum(160 - 220 * tb) / SR) * np.exp(-tb * 9) * 0.8          # aplastón
buzz = (np.sign(np.sin(2 * np.pi * 110 * tb)) * 0.25 + np.sin(2 * np.pi * 55 * tb) * 0.5) * np.exp(-tb * 5)  # no cabe
ev = []
for Rd in R.ROUNDS:
    for e in Rd['ev']:
        ev.append(e['td'])
        if e['fits']:
            if e['km'] > 100000: add((e['tl'] + R.SQ * 0.55) * SR, thud, g / 0.12 * 0.35)
        else: add((e['tl'] + R.SQ * 0.7) * SR, buzz, g / 0.12 * 0.22)
ev += [mm['t0'] for mm in R.MSGS] + [x[0] for x in R.RULES] + [x[1] for x in R.EU5] + [x[2] for x in R.VT] + list(R.CONT_T.values())
ev += [R.T_RESP, R.T_CTA, R.T_KM, R.T_13, R.T_CABEN]
last = -1
for e in sorted(set(round(x, 2) for x in ev)):
    if e - last < 0.09: continue
    add(e * SR, pop, g / 0.12 * 0.3); last = e
y = v + m + s; y = y / np.abs(y).max() * 0.95
sf.write(P + 'out/audio_raw.wav', y, SR)
o = subprocess.run(['ffmpeg', '-hide_banner', '-i', P + 'out/audio_raw.wav', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr
js = json.loads(o[o.rindex('{'):o.rindex('}') + 1])
def chain(g): return f'acompressor=threshold=-20dB:ratio=2.5:attack=6:release=120,volume={g:.2f}dB,alimiter=limit=0.84:attack=3:release=60:level=false'
def meas(g):
    o = subprocess.run(['ffmpeg', '-hide_banner', '-i', P + 'out/audio_raw.wav', '-af', chain(g) + ',ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
    return float(re.findall(r'I:\s+(-?[\d.]+) LUFS', o)[-1])
g = -14.0 - float(js['input_i'])
for _ in range(5):
    i_ = meas(g); print('loud', round(g, 2), i_)
    if abs(i_ + 14) < 0.25: break
    g += (-14 - i_) * 1.15
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', P + 'out/audio_raw.wav', '-af', chain(g), '-ar', '48000', '-ac', '2', P + 'out/audio.wav'], check=True)
print('ok', round(N / SR, 2), len(ev))
