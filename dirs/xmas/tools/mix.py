# Audio mix: narrator lines (if out/narr.wav + aligned) + country clips + SFX (+ music if out/music.wav) -> out/audio.wav
import sys, os, json, math, subprocess
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt
sys.argv = ['render.py', 'none']
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render as R
ROOT = R.ROOT; SR = 48000
N = int(math.ceil(R.TOTAL * SR))
L = np.zeros(N, np.float32); Rr = np.zeros(N, np.float32); VO = np.zeros(N, np.float32)
rng = np.random.default_rng(5)

def add(sig, t, gain=1.0, pan=0.0, buf=None):
    i = int(t * SR)
    if i >= N: return
    if i < 0: sig = sig[-i:]; i = 0
    sig = sig[:N - i] * gain
    if buf is not None: buf[i:i + len(sig)] += sig; return
    L[i:i + len(sig)] += sig * min(1, 1 - pan); Rr[i:i + len(sig)] += sig * min(1, 1 + pan)
def tt(d): return np.arange(int(d * SR)) / SR
def env(n, a=0.004, d=0.1):
    t = np.arange(n) / SR; return np.minimum(1, t / a) * np.exp(-t / d)
def bp(x, lo, hi, o=2): return sosfilt(butter(o, [lo, hi], 'band', fs=SR, output='sos'), x)
def lp(x, f, o=2): return sosfilt(butter(o, f, 'low', fs=SR, output='sos'), x)
def hp(x, f, o=2): return sosfilt(butter(o, f, 'high', fs=SR, output='sos'), x)
def norm(x, p=1.0): return (x / (np.abs(x).max() + 1e-9) * p).astype(np.float32)
def sweep(f0, f1, d):
    t = tt(d); f = f0 * (f1 / f0) ** (t / d); return np.sin(2 * np.pi * np.cumsum(f) / SR)
def pop(f0=900, f1=320, d=0.09): return norm(sweep(f0, f1, d) * env(int(d * SR), 0.002, d / 3))
def bloop(f0=500, f1=1100, d=0.12): return norm(sweep(f0, f1, d) * env(int(d * SR), 0.003, d / 2.5))
def whoosh(d=0.5, lo=300, hi=3500):
    n = int(d * SR); x = rng.normal(0, 1, n); a = bp(x, lo, lo * 4); b = bp(x, hi / 3, hi)
    u = np.linspace(0, 1, n); return norm((a * (1 - u) + b * u) * np.sin(np.pi * u) ** 1.5)
def boom(d=0.9, f=55):
    t = tt(d); fr = f * (1 + 1.8 * np.exp(-t * 18))
    s = np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-t * 4.5)
    return norm(np.tanh((s + hp(rng.normal(0, 1, len(t)), 1500) * np.exp(-t * 60) * 0.5) * 1.6))
def ding(f=1320, d=0.9):
    t = tt(d); s = np.sin(2 * np.pi * f * t) + 0.45 * np.sin(2 * np.pi * f * 2 * t) * np.exp(-t * 6)
    return norm(s * env(len(t), 0.002, 0.28))
def bells(d=0.5):
    out = np.zeros(int(d * SR))
    for k in range(6):
        i = int(rng.uniform(0, 0.25) * SR); g = norm(hp(rng.normal(0, 1, int(0.3 * SR)), 5000) * env(int(0.3 * SR), 0.001, 0.03))
        s = ding(rng.choice([2637, 3136, 3520]), 0.3) * 0.5 + g * 0.5; out[i:i + len(s)] += s[:len(out) - i]
    return norm(out)
def tick():
    n = int(0.018 * SR); return norm(hp(rng.normal(0, 1, n), 2500) * env(n, 0.0005, 0.003) + np.sin(2 * np.pi * 2200 * np.arange(n) / SR) * env(n, 0.0005, 0.004))
def stamp():
    t = tt(0.35); s = np.sin(2 * np.pi * 85 * t) * np.exp(-t * 22) + lp(rng.normal(0, 1, len(t)), 2500) * np.exp(-t * 35) * 0.9
    return norm(np.tanh(s * 2))

POP = [pop(700 + 90 * k, 260 + 30 * k) for k in range(8)]
# camera moves
for i, (t0, dur, v) in enumerate(R.KEYS[1:], 1):
    if dur >= 0.3: add(whoosh(dur + 0.15), t0 - 0.03, 0.20 if dur > 0.5 else 0.11, pan=0.3 * (-1) ** i)
# country arrivals
for v in R.VIS:
    add(POP[(hash(v['iso']) % 5) + 1], v['ta'] - 0.02, 0.20 if v['hero'] else 0.13)
    add(tick(), v['ta'] + 0.16, 0.08)
    if v['hero']: add(bloop(600, 1300, 0.08), v['ta'] + 0.1, 0.10)
# stamps
for iso, t in R.STAMPS.items():
    add(whoosh(0.2, 900, 7000), t - 0.05, 0.25); add(stamp(), t + 0.17, 0.55); add(boom(0.6, 60), t + 0.17, 0.30)
# fact icons, bubbles
for e in R.ICON_EV: add(POP[6], e['t'], 0.14)
for iso, c in R.CLIPS.items(): add(bloop(500, 1200, 0.09), c['t0'] - 0.1, 0.14)
# intro
for b in R.BEATS:
    if b['kind'] == 'tease': add(boom(0.8, 50), b['t0'] + 0.25, 0.35); add(POP[3], b['t0'] + 0.65, 0.2)
    if b['kind'] == 'title':
        for j in range(3): add(POP[2 + j], b['t0'] + 0.35 + 0.42 * j, 0.24)
        add(bells(0.6), b['t0'] + 1.6, 0.18)
    if b['kind'] == 'round': add(whoosh(0.4, 200, 2500), b['t0'], 0.2); add(boom(0.7, 55), b['t0'] + 0.15, 0.32); add(bells(0.5), b['t0'] + 0.4, 0.12)
    if b['kind'] == 'subscribe': add(POP[4], b['t0'] + 0.3, 0.2); add(tick(), b['t0'] + 1.9, 0.4); add(ding(1568, 0.7), b['t0'] + 1.95, 0.15)
for b in R.BEATS:
    if b['kind'] == 'legend':
        for w in ('green', 'grey'): add(POP[4], R.wt(5, w) - 0.08, 0.2)
        for w in ('orange', 'red', 'purple'): add(POP[4], R.wt(6, w) - 0.08, 0.2)
# country clips
for iso, c in R.CLIPS.items():
    x, sr = sf.read(f"{ROOT}/clips/{c['file']}", dtype='float32')
    if x.ndim > 1: x = x.mean(1)
    add(x / (np.abs(x).max() + 1e-6) * 0.75, c['t0'], buf=VO)
# narrator
if os.path.exists(f'{ROOT}/out/narr.wav') and R.TL.get('aligned'):
    nv, sr = sf.read(f'{ROOT}/out/narr.wav', dtype='float32')
    if nv.ndim > 1: nv = nv.mean(1)
    nv = nv / (np.abs(nv).max() + 1e-6) * 0.8
    for k, ln in R.LINES.items():
        a = int((ln['src0'] - 0.04) * SR); b = int((ln['src0'] + ln['t1'] - ln['t0'] + 0.12) * SR)
        seg = nv[max(0, a):b].copy(); f = int(0.01 * SR); seg[:f] *= np.linspace(0, 1, f); seg[-f:] *= np.linspace(1, 0, f)
        add(seg, ln['t0'] - 0.04, buf=VO)
out = VO[:, None] + np.stack([L, Rr], 1) * 0.9
if os.path.exists(f'{ROOT}/out/music.wav'):
    m = subprocess.run(['ffmpeg', '-v', 'error', '-stream_loop', '-1', '-i', f'{ROOT}/out/music.wav', '-t', str(R.TOTAL), '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'],
                       capture_output=True, check=True).stdout
    mus = np.frombuffer(m, np.float32).reshape(-1, 2)[:N].copy(); mus = np.pad(mus, ((0, N - len(mus)), (0, 0)))
    vr = np.sqrt(np.mean(VO[np.abs(VO) > 0.02] ** 2)) if (np.abs(VO) > 0.02).any() else 0.2
    mus *= vr * 10 ** (-18 / 20) / (np.sqrt(np.mean(mus ** 2)) + 1e-9)
    venv = np.convolve(np.abs(VO), np.ones(int(0.12 * SR)) / int(0.12 * SR), 'same')
    duck = 1 - 0.35 * np.clip(venv / 0.05, 0, 1); duck = np.convolve(duck, np.ones(int(0.1 * SR)) / int(0.1 * SR), 'same')
    mus *= duck[:, None]; fo = int(1.5 * SR); mus[-fo:] *= np.linspace(1, 0, fo)[:, None]
    out = out + mus
out = np.tanh(out * 1.1) / 1.1
sf.write(f'{ROOT}/out/audio_raw.wav', out.astype(np.float32), SR)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{ROOT}/out/audio_raw.wav', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11', '-ar', str(SR), f'{ROOT}/out/audio.wav'], check=True)
print('audio ok', R.TOTAL)
