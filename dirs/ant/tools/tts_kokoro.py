"""Voz de PRUEBA con Kokoro (nunca ElevenLabs). Genera out/v/NNN.wav por frase."""
import json, sys, os, subprocess
import numpy as np, soundfile as sf
from kokoro_onnx import Kokoro

P = '/home/user/ant/'
k = Kokoro('/tmp/kk/kokoro/f1', '/tmp/kk/kokoro/f2')
# personaje -> (voz, velocidad, semitonos)
VOX = {
    'N': ('em_alex', 1.08, 0), 'ARG': ('em_santa', 1.12, 2), 'CHL': ('em_santa', 1.15, 4),
    'GBR': ('bm_george', 1.0, 0), 'AUS': ('am_puck', 1.08, 0), 'NZL': ('bm_lewis', 1.0, 1),
    'FRA': ('ff_siwis', 1.05, 0), 'NOR': ('em_alex', 1.0, -3), 'USA': ('am_michael', 1.05, 0),
    'RUS': ('em_alex', 0.95, -5), 'ANT': ('ef_dora', 0.92, -1),
}
L = json.load(open(P + 'lines.json'))
only = set(int(a) for a in sys.argv[1:])
for l in L:
    if only and l['n'] not in only: continue
    v, sp, st = VOX[l['sp']]
    s, sr = k.create(l['say'], voice=v, speed=sp, lang='es')
    out = P + f"out/v/{l['n']:03d}.wav"
    tmp = '/tmp/_k.wav'; sf.write(tmp, s, sr)
    af = []
    if st:
        f = 2 ** (st / 12)
        af.append(f'asetrate={int(sr*f)},aresample={sr},atempo={1/f:.4f}')
    af.append('silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse')
    if l['sp'] == 'ANT': af.append('aecho=0.8:0.6:60:0.25')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', tmp, '-af', ','.join(af), '-ar', '24000', '-ac', '1', out], check=True)
    print(l['n'], l['sp'], round(sf.info(out).duration, 2), flush=True)
