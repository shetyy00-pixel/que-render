# Mezcla final: voz ElevenLabs (segmentos) + efectos + música de fondo suave con ducking
import json, numpy as np, soundfile as sf, subprocess
SR = 48000
TL = json.load(open('out/timeline.json')); total = TL['total']
n = int(round(total * SR))
voz = np.zeros(n, np.float32)
for l in TL['lines']:
    a, sr = sf.read(f"/home/claude/voz_el/seg/{l['id']}.wav", dtype='float32'); assert sr == SR
    j = int(l['t0'] * SR); a = a[:max(0, n - j)]
    g = 1.0 if l['who'] == 'N' else 0.9
    voz[j:j + len(a)] += a * g
# normaliza voz a pico -1 dB aprox por RMS de voz
pk = np.percentile(np.abs(voz[voz != 0]), 99.9); voz *= 0.85 / max(pk, 1e-6)
sfx, sr = sf.read('out/audio.wav', dtype='float32')
if sfx.ndim > 1: sfx = sfx.mean(1)
sfx = np.pad(sfx, (0, max(0, n - len(sfx))))[:n]
# música en bucle con fundido cruzado
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', '/home/claude/voz_el/musica.mp3', '-ar', str(SR), '-ac', '1', '/tmp/mus.wav'])
m, _ = sf.read('/tmp/mus.wav', dtype='float32')
xf = int(2.0 * SR); out = m.copy()
while len(out) < n:
    r = np.linspace(0, 1, xf, dtype=np.float32)
    out = np.concatenate([out[:-xf], out[-xf:] * (1 - r) + m[:xf] * r, m[xf:]])
mus = out[:n]; mus /= max(np.abs(mus).max(), 1e-6)
# ducking: envolvente de la voz
env = np.abs(voz); k = int(0.25 * SR)
env = np.convolve(env, np.ones(k, np.float32) / k, mode='same')
duck = np.where(env > 0.01, 0.55, 1.0).astype(np.float32)
k2 = int(0.4 * SR); duck = np.convolve(duck, np.ones(k2, np.float32) / k2, mode='same')
fade = np.ones(n, np.float32); fi = int(1.5 * SR); fo = int(4 * SR)
fade[:fi] = np.linspace(0, 1, fi); fade[-fo:] = np.linspace(1, 0, fo)
MUS = 0.11
mix = voz + sfx * 0.8 + mus * MUS * duck * fade
mix /= max(1.0, np.abs(mix).max() / 0.97)
sf.write('out/audio_final.wav', np.stack([mix, mix], 1), SR)
print('ok', n / SR, 'pico', float(np.abs(mix).max()))
