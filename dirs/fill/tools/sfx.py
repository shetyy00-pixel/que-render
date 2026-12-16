# Sound design for the Alaska Short: synthesized SFX on the render timeline + background music
# (Silent Partner - Spring In My Step, YouTube Audio Library, no attribution required).
import sys, math, subprocess, numpy as np, soundfile as sf
sys.argv = sys.argv[:1]; sys.path.insert(0, '/home/claude/fill/tools')
import render as R
SR = 48000; T = R.TOTAL
rng = np.random.default_rng(1)
def t_(d): return np.arange(int(d * SR)) / SR
def env(n, a=0.004, r=None, d=None):
    e = np.ones(n); na = max(1, int(a * SR)); e[:na] = np.linspace(0, 1, na)
    if d: e *= np.exp(-np.arange(n) / SR / d)
    return e
def bp(x, lo, hi):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); X[(f < lo) | (f > hi)] = 0; return np.fft.irfft(X, len(x))
def lp(x, hi): return bp(x, 0, hi)
def norm(x, p=1.0): m = np.abs(x).max(); return x / m * p if m > 0 else x
def sweep_noise(d, f0, f1, q=0.5):
    """noise through a moving band: built from short overlapping filtered grains"""
    n = int(d * SR); out = np.zeros(n); g = 1024; hop = 512; w = np.hanning(g)
    src = rng.normal(0, 1, n + g)
    for i in range(0, n, hop):
        u = i / n; fc = f0 * (f1 / f0) ** u
        seg = bp(src[i:i + g] * w, fc * (1 - q), fc * (1 + q))
        out[i:i + g] += seg[:max(0, min(g, n - i))] if i + g <= n else seg[:n - i]
    return out
def whoosh(d=0.34, up=True):
    x = sweep_noise(d, 300, 3500) if up else sweep_noise(d, 2500, 250)
    e = np.sin(np.linspace(0, math.pi, len(x))) ** 1.5
    return norm(x * e, 0.55)
def thud(f0=90, f1=42, d=0.32, p=0.9):
    t = t_(d); ph = 2 * math.pi * np.cumsum(f0 * (f1 / f0) ** (t / d)) / SR
    x = np.sin(ph) * np.exp(-t / (d / 3.5)); c = lp(rng.normal(0, 1, len(t)), 2500) * np.exp(-t / 0.012)
    return norm(x + 0.5 * norm(c), p)
def pop(f=900, d=0.07, p=0.5):
    t = t_(d); ph = 2 * math.pi * np.cumsum(f * (1 + 1.2 * t / d)) / SR
    return norm(np.sin(ph) * np.exp(-t / 0.018), p)
def bubble(f=500):
    d = 0.045; t = t_(d); ph = 2 * math.pi * np.cumsum(f * np.exp(t / d * 0.9)) / SR
    return np.sin(ph) * np.sin(np.linspace(0, math.pi, len(t))) ** 0.5 * np.exp(-t / 0.02)
def pour(d=0.7, dens=22, p=0.45):
    n = int(d * SR); x = np.zeros(n + SR // 10)
    for k in range(int(d * dens)):
        s = int(rng.uniform(0, d) * SR); b = bubble(rng.uniform(280, 900)) * rng.uniform(0.4, 1)
        x[s:s + len(b)] += b
    nz = lp(rng.normal(0, 1, len(x)), 1200) * 0.25
    e = np.minimum(1, np.arange(len(x)) / (0.05 * SR)) * np.clip((n + SR // 20 - np.arange(len(x))) / (0.15 * SR), 0, 1)
    return norm((x + nz) * e, p)
def tick(f=1800, p=0.22):
    t = t_(0.025); return norm(np.sin(2 * math.pi * f * t) * np.exp(-t / 0.005), p)
def ding(f=1318.5, d=0.9, p=0.4):
    t = t_(d); x = np.sin(2 * math.pi * f * t) + 0.45 * np.sin(2 * math.pi * 2 * f * t) + 0.2 * np.sin(2 * math.pi * 3.01 * f * t)
    return norm(x * np.exp(-t / 0.22) * env(len(t)), p)
def buzzer(d=0.38, p=0.35):
    t = t_(d); x = np.sign(np.sin(2 * math.pi * 130 * t)) + np.sign(np.sin(2 * math.pi * 137 * t))
    return norm(lp(x, 2500) * env(len(t), 0.005) * np.clip((d - t) / 0.05, 0, 1), p)
def boing(d=0.45, p=0.4):
    t = t_(d); f = 220 + 260 * np.exp(-t / 0.12) + 25 * np.sin(2 * math.pi * 18 * t) * np.exp(-t / 0.2)
    return norm(np.sin(2 * math.pi * np.cumsum(f) / SR) * np.exp(-t / 0.18), p)
def trombone(p=0.42):
    notes = [(392, 0.26), (370, 0.26), (349, 0.26), (330, 0.85)]; out = []
    for i, (f, d) in enumerate(notes):
        t = t_(d); vib = 1 + (0.012 * np.sin(2 * math.pi * 6 * t) * (t / d) if i == 3 else 0)
        ph = 2 * math.pi * np.cumsum(f * vib) / SR
        x = sum(np.sin(k * ph) / k for k in range(1, 9)); x = lp(x, 2200)
        e = env(len(t), 0.02) * np.clip((d - t) / 0.06, 0, 1); out.append(x * e)
    return norm(np.concatenate(out), p)
def scratch(p=0.45):
    d = 0.35; t = t_(d); f = 1800 * np.exp(-t / 0.08) + 200
    x = bp(rng.normal(0, 1, len(t)), 300, 6000) * (0.5 + 0.5 * np.sin(2 * math.pi * np.cumsum(f) / SR))
    return norm(x * np.exp(-t / 0.12), p)
def riser(d=1.0, p=0.35):
    x = sweep_noise(d, 200, 5000, 0.35); t = t_(d)[:len(x)]
    x = x + 0.6 * norm(np.sin(2 * math.pi * np.cumsum(80 * (8 ** (t / d))) / SR))
    return norm(x * (t / d) ** 2, p)
def boom(d=1.6, p=1.0):
    t = t_(d); sub = np.sin(2 * math.pi * np.cumsum(70 * (0.6 ** (t / d))) / SR) * np.exp(-t / 0.5)
    nz = lp(rng.normal(0, 1, len(t)), 900) * np.exp(-t / 0.18); cr = bp(rng.normal(0, 1, len(t)), 1500, 9000) * np.exp(-t / 0.03)
    x = np.tanh(2.2 * (norm(sub) + 0.7 * norm(nz) + 0.35 * norm(cr)))
    return norm(x * env(len(t), 0.002), p)
def crack(p=0.4):
    d = 0.18; t = t_(d); x = bp(rng.normal(0, 1, len(t)), 2000, 12000) * np.exp(-t / 0.025)
    x += 0.5 * bp(rng.normal(0, 1, len(t)), 200, 1500) * np.exp(-t / 0.06)
    return norm(x, p)
def rush(d=1.4, p=0.4):
    t = t_(d); x = lp(np.cumsum(rng.normal(0, 1, len(t))), 700); x -= np.convolve(x, np.ones(2000) / 2000, 'same')
    x = norm(x) + 0.3 * norm(bp(rng.normal(0, 1, len(t)), 800, 3000))
    e = np.minimum(1, t / 0.15) * np.clip((d - t) / 0.3, 0, 1)
    return norm(x * e, p)
def plink(p=0.35): return ding(2637, 0.4, p)

mix = np.zeros(int((T + 2) * SR))
def at(t, x, g=1.0):
    s = int(t * SR); e = min(len(mix), s + len(x)); mix[s:e] += x[:e - s] * g

# attempts
STING = {'DEU': lambda: buzzer(), 'GBR': lambda: boing(), 'ESP': lambda: ding(1046.5), 'FRA': lambda: ding(1318.5), 'UKR': lambda: trombone()}
for i, a in enumerate(R.ATT):
    iso, t0, pct = a[0], a[5], a[9]; cd = R.count_dur(i)
    at(max(0, t0 - 0.02), whoosh(), 0.45)
    at(t0 + 0.29, thud(), 0.8); at(t0 + 0.30, pop(700), 0.6)
    at(t0 + 0.32, pour(cd + 0.1), 0.55)
    # ticks following the counter
    last = 0
    for k in range(1, 400):
        tt = t0 + 0.30 + k / 400 * cd
        v = int(pct * R.ease_out((tt - t0 - 0.30) / cd))
        if v >= last + 2: at(tt, tick(1400 + 25 * v), 0.6); last = v
    at(t0 + 0.30 + cd + 0.02, pop(1000), 0.5)                 # reaction card
    at(t0 + 0.30 + cd + 0.02, STING[iso](), 0.8)
    at(t0 + 0.30 + cd + 0.05, pop(1500, 0.05), 0.35)          # chip
    nxt = R.ATT[i + 1][5] if i + 1 < len(R.ATT) else R.T_END_ATT
    at(nxt - 0.30, whoosh(0.28, False), 0.4)                   # drain
at(9.38, pop(1000), 0.5); at(9.40, boing(0.35), 0.5)          # HA! NOBODY?
at(9.95, whoosh(0.3), 0.5); at(10.25, plink(), 0.7); at(10.27, pop(1600, 0.05), 0.4)
at(10.55, pop(1000), 0.45)
at(11.30, whoosh(0.9, False), 0.6)                             # zoom out
at(12.20, scratch(), 0.9); at(12.21, pop(800), 0.4)            # UH OH
at(12.45, whoosh(0.7), 0.7); at(12.95, pop(600), 0.45)
at(13.40, riser(1.0), 0.85)
at(14.0, thud(60, 35, 0.3), 0.6)
at(14.40, boom(), 1.0); at(14.42, pour(0.55, 40), 0.7)
for k in range(1, 60):                                         # counter ticks 1..992 %
    tt = 14.40 + k * (1.55 / 60); at(tt, tick(1200 + 30 * k, 0.18), 0.6)
for tt in (15.0, 15.25, 15.45, 15.62, 15.75, 15.85): at(tt, crack(), 0.9)
at(15.05, pop(900), 0.4)
at(15.95, boom(2.0), 1.0)
at(16.35, rush(1.3), 0.7)
at(17.62, thud(), 0.7); at(17.62, ding(1567.98), 0.7)
at(18.0, pop(900), 0.4); at(18.3, pop(1200), 0.4); at(18.6, pop(700), 0.45)
at(19.0, rush(1.85), 0.75)
at(20.85, boom(1.4, 0.9), 0.9); at(20.86, ding(2093), 0.5)
at(21.5, pop(900), 0.4); at(22.15, pop(700), 0.4); at(22.55, pop(1200), 0.45); at(22.7, pop(1500, 0.05), 0.3)
at(23.55, whoosh(0.5, False), 0.6); at(23.8, whoosh(0.28), 0.6); at(24.04, thud(), 0.9); at(24.05, ding(1318.5), 0.5)
at(24.25, pop(900), 0.4)
at(25.28, whoosh(0.45), 0.6); at(25.55, pop(1000), 0.45)

sfx = mix[:int(T * SR)]
sfx = np.stack([sfx, sfx], 1)
# music: full section from 9.3 s until 13.4 s of the video, silence, re-entry at 14.4 s from 26.8 s
mus = subprocess.run(['ffmpeg', '-v', 'error', '-i', '/home/claude/fill/audio/music.mp3', '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True).stdout
mus = np.frombuffer(mus, np.float32).reshape(-1, 2).astype(np.float64)
M = np.zeros_like(sfx)
def seg(vt0, vt1, mt0, fi=0.01, fo=0.06):
    n = int((vt1 - vt0) * SR); s = mus[int(mt0 * SR):int(mt0 * SR) + n].copy()
    e = np.ones(n); a = int(fi * SR); b = int(fo * SR); e[:a] = np.linspace(0, 1, a); e[-b:] = np.linspace(1, 0, b)
    M[int(vt0 * SR):int(vt0 * SR) + n] += s * e[:, None]
seg(0.0, 13.40, 9.30, 0.005, 0.08)
seg(14.40, T, 26.80, 0.005, 0.20)
musg = 0.45 / (np.sqrt(np.mean(M ** 2)) / 0.1)       # music bed well under the effects
out = norm(sfx, 0.85) + M * musg * 0.1
out = np.tanh(out * 1.1) / 1.1
sf.write('/home/claude/fill/out/audio_raw.wav', out.astype(np.float32), SR)
print('ok', out.shape, np.abs(out).max())
