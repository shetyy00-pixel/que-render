import json, numpy as np, soundfile as sf, sys, importlib.util
from kokoro_onnx import Kokoro
spec = importlib.util.spec_from_file_location('g', '/home/claude/geoloco_ant/tools/guion.py')
TL = json.load(open('/home/claude/geoloco_ant/out/timeline.json'))
# mismas contracciones que el guion entregado
src = open('/home/claude/geoloco_ant/tools/guion.py').read()
CONTR = eval(src[src.index('CONTR = [') + 8: src.index(']\nfor l in L') + 1])
k = Kokoro('/home/claude/kokoro/kokoro/f1', '/home/claude/kokoro/kokoro/f2')
SR = 24000
NARR = 'am_michael'
VOX = ['bm_george', 'af_bella', 'am_puck', 'bf_emma', 'am_fenrir', 'af_nicole']
L = TL['lines']
total = TL['total']
voice = np.zeros(int((total + 2) * SR), np.float32)
rep = []
for i, l in enumerate(L):
    txt = l['text']
    if l['who'] == 'N':
        for a, b in CONTR: txt = txt.replace(a, b)
        v, sp = NARR, 1.05
    else:
        v = 'af_heart' if l['who'] == 'Antarctica' else VOX[hash(l['who']) % len(VOX)]; sp = 1.05
    a, sr = k.create(txt, voice=v, speed=sp, lang='en-us')
    nxt = L[i + 1]['t0'] if i + 1 < len(L) else total
    slot = nxt - l['t0']
    d = len(a) / sr
    rep.append((l['id'], round(d, 2), round(slot, 2)))
    j = int(l['t0'] * SR)
    voice[j:j + len(a)] += a[:len(voice) - j]
over = [r for r in rep if r[1] > r[2] + 0.05]
print('líneas', len(rep), 'se pasan de su hueco:', len(over)); print(over[:30])
sfx, ssr = sf.read('/home/claude/geoloco_ant/out/audio.wav')
import subprocess
sf.write('/tmp/voz24.wav', voice, SR)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', '/tmp/voz24.wav', '-i', '/home/claude/geoloco_ant/out/audio.wav', '-filter_complex',
                '[0:a]aresample=48000,volume=1.6[v];[1:a]volume=0.45[s];[v][s]amix=inputs=2:duration=longest:normalize=0,alimiter=limit=0.95[o]',
                '-map', '[o]', '-t', str(total), '-c:a', 'libmp3lame', '-b:a', '192k', '/mnt/project-files/geoloco/antartida/voz_prueba_kokoro_EN.mp3'])
json.dump(rep, open('/tmp/kokoro_rep.json', 'w'))
