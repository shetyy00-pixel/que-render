"""Mezcla: voz + música (archivo de Beli si existe, si no, base procedural) + efectos. Salida out/audio.wav a -14 LUFS."""
import subprocess, json, sys, os, numpy as np, soundfile as sf
P = '/home/claude/ant3/'
SR = 48000
v, sr = sf.read(P + 'out/voice.wav')
if v.ndim > 1: v = v.mean(1)
if sr != SR:
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', P + 'out/voice.wav', '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout
    v = np.frombuffer(raw, np.float32).astype(np.float64)
ev = json.load(open('/tmp/ev3.json'))
N = int(np.ceil(ev['total'] * 60) / 60 * SR)
v = np.pad(v, (0, max(0, N - len(v))))[:N]
rng = np.random.default_rng(7)
rms = lambda a: np.sqrt(np.mean(a[np.abs(a) > 1e-4] ** 2))
g = rms(v)

# ---------------------------------------------------------------- música
MUS = sys.argv[1] if len(sys.argv) > 1 else None
def music_file(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-stream_loop', '-1', '-i', path, '-t', str(N / SR + 1), '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout
    return np.frombuffer(raw, np.float32)[:N].astype(np.float64)

def music_proc():
    """base suave y con pulso: pads + arpegio + bombo/charles, cambia de sección en cada escena"""
    bpm = 112; beat = 60 / bpm; t = np.arange(N) / SR
    prog = [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]]        # Am F C G
    prog2 = [[50, 53, 57], [53, 57, 60], [55, 58, 62], [52, 55, 59]]       # Dm F Gm Em (tensión)
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)
    out = np.zeros(N)
    bar = 4 * beat
    scenes = ev['scenes']
    def sec_kind(tt):
        k = 'map'
        for s in scenes:
            if s[0] <= tt: k = s[1]
        return k
    nb = int(N / SR / bar) + 1
    for b in range(nb):
        t0 = b * bar; i0 = int(t0 * SR); i1 = min(N, int((t0 + bar) * SR))
        if i0 >= N: break
        kind = sec_kind(t0 + 0.01)
        ch = (prog2 if kind in ('game', 'vs') else prog)[b % 4]
        tt = t[i0:i1] - t0
        env = np.minimum(1, tt / 0.4) * np.minimum(1, (bar - tt) / 0.5)
        for m in ch:
            f = hz(m - 12)
            out[i0:i1] += 0.10 * env * (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * 2 * f * tt + 0.3) + 0.12 * np.sin(2 * np.pi * 3.01 * f * tt))
        # bajo
        fb = hz(ch[0] - 24)
        for q in range(4):
            a = q * beat; j0 = i0 + int(a * SR); j1 = min(i1, j0 + int(beat * 0.9 * SR))
            if j0 >= N: break
            u = np.arange(j1 - j0) / SR
            out[j0:j1] += 0.22 * np.exp(-u * 3) * np.sin(2 * np.pi * fb * u)
        # arpegio (más denso en los juegos)
        step = beat / (4 if kind in ('game', 'eat') else 2)
        notes = ch + [ch[1] + 12, ch[2] + 12]
        nst = int(bar / step)
        for q in range(nst):
            a = q * step; j0 = i0 + int(a * SR); j1 = min(N, j0 + int(0.35 * SR))
            if j0 >= N: break
            u = np.arange(j1 - j0) / SR; f = hz(notes[(q * 3) % len(notes)] + 12)
            out[j0:j1] += 0.05 * np.exp(-u * 9) * (np.sin(2 * np.pi * f * u) + 0.4 * np.sin(4 * np.pi * f * u))
        # percusión
        if kind in ('game', 'vs', 'eat'):
            for q in range(4):
                j0 = i0 + int(q * beat * SR); u = np.arange(int(0.25 * SR)) / SR
                k = 0.5 * np.sin(2 * np.pi * (55 + 90 * np.exp(-u * 30)) * u) * np.exp(-u * 14)
                j1 = min(N, j0 + len(u)); out[j0:j1] += k[:j1 - j0]
            for q in range(8):
                j0 = i0 + int((q + 0.5) * beat / 2 * SR); u = np.arange(int(0.05 * SR)) / SR
                hh = rng.normal(0, 1, len(u)) * np.exp(-u * 90) * 0.05
                hh = hh - np.convolve(hh, np.ones(4) / 4, 'same')
                j1 = min(N, j0 + len(u)); out[j0:j1] += hh[:j1 - j0]
    # silencio para el golpe del Tratado y tramo congelado más suave
    tra = int(ev['tra'] * SR); out[tra - int(0.25 * SR):tra + int(1.3 * SR)] *= 0.0
    fr = int(ev['freeze'] * SR); out[fr:] *= np.linspace(1, 0.45, N - fr)
    return out

m = music_file(MUS) if MUS else music_proc()
fi, fo = int(0.6 * SR), int(3.0 * SR); m[:fi] *= np.linspace(0, 1, fi); m[-fo:] *= np.linspace(1, 0, fo)
m *= (g / rms(m)) * 10 ** (-15 / 20)
env = np.convolve(np.abs(v), np.ones(4800) / 4800, 'same'); act = np.clip(env / (env.max() * 0.08), 0, 1)
act = np.convolve(act, np.ones(9600) / 9600, 'same'); m *= 1 - 0.5 * act

# ---------------------------------------------------------------- efectos
s = np.zeros(N)
def add(i, x, a):
    i = int(i)
    if i < 0 or i >= N: return
    j = min(N, i + len(x)); s[i:j] += x[:j - i] * a
tp = np.arange(int(0.09 * SR)) / SR
pop = np.sin(2 * np.pi * np.cumsum(900 - 2400 * tp) / SR) * np.exp(-tp * 50) * 0.5
pop += rng.normal(0, 1, len(tp)) * np.exp(-tp * 160) * 0.06
last = -1
for e in ev['pops']:
    if e - last < 0.07: continue
    add(e * SR, pop, g / 0.12 * 0.22); last = e
tw = np.arange(int(0.55 * SR)) / SR
nz = np.convolve(rng.normal(0, 1, len(tw)), np.ones(8) / 8, 'same')
wh = nz * np.sin(np.pi * tw / 0.55) ** 2 * 0.4
for w0 in ev['wipes']: add((w0 - 0.3) * SR, wh, g / 0.12 * 0.35)
tb = np.arange(int(0.45 * SR)) / SR
boom = np.sin(2 * np.pi * (95 - 50 * tb) * tb) * np.exp(-tb * 9) * 0.9 + rng.normal(0, 1, len(tb)) * np.exp(-tb * 40) * 0.12
for t0, a, kind in ev['imp']:
    if kind == 'freeze':
        tt = np.arange(int(1.4 * SR)) / SR
        crack = rng.normal(0, 1, len(tt)) * np.exp(-tt * 3.5) * 0.14 * (np.sin(2 * np.pi * 7 * tt) > -0.2)
        shimmer = sum(np.sin(2 * np.pi * f * tt) for f in (1760, 2217, 2637, 3520)) * np.exp(-tt * 2.5) * 0.03
        add(t0 * SR, crack + shimmer, g / 0.12 * 0.4)
    else:
        add(t0 * SR, boom, g / 0.12 * 0.3 * {'slam': 2.0, 'chomp': 1.2, 'vs': 1.1}.get(kind, 0.8))
    if kind == 'chomp':
        tc = np.arange(int(0.12 * SR)) / SR
        ch = rng.normal(0, 1, len(tc)) * np.exp(-tc * 40) * 0.3
        for k in range(3): add((t0 - 0.35 + k * 0.17) * SR, ch, g / 0.12 * 0.25)
y = v + m + s
y = y / np.abs(y).max() * 0.95
sf.write(P + 'out/audio_raw0.wav', y, SR)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', P + 'out/audio_raw0.wav', '-af', 'volume=6dB,alimiter=limit=0.6:attack=3:release=60:level=disabled', P + 'out/audio_raw.wav'], check=True)
# -14 LUFS en dos pasadas
o = subprocess.run(['ffmpeg', '-hide_banner', '-i', P + 'out/audio_raw.wav', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr
js = json.loads(o[o.rindex('{'):o.rindex('}') + 1])
af = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={js['input_i']}:measured_TP={js['input_tp']}:measured_LRA={js['input_lra']}:"
      f"measured_thresh={js['input_thresh']}:offset={js['target_offset']}:linear=true")
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', P + 'out/audio_raw.wav', '-af', af, '-ar', '48000', '-ac', '2', P + 'out/audio.wav'], check=True)
print('ok', N / SR)
