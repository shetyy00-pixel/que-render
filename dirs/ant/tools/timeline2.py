"""Monta out/voice.wav + out/timeline.json:
narrador = trozos del WAV de Cartesia (tiempos por palabra alineados con Parakeet),
bolitas = voces/<id>.mp3 si existen; si no, silencio provisional."""
import sys; sys.path.insert(0, '/home/user/ant/tools'); from cuts import silences, best_cut, trim
import json, os, re, unicodedata, subprocess, numpy as np, soundfile as sf
P = '/home/user/ant/'; SR = 48000
L = json.load(open(P + 'lines.json'))
NW = json.load(open('/home/user/an/out/narr_words.json'))   # id -> [[t, palabra]] (tiempos en el WAV original)
SRCW = '/home/user/an/out/narr48.wav'
if not os.path.exists(SRCW):
    subprocess.run(['ffmpeg','-y','-loglevel','error','-i','/mnt/project-files/cartesia_2026-12-08T18_30_04Z_MarcoReal_sonic-3.6_es-ES.wav','-ar',str(SR),'-ac','1',SRCW],check=True)
A, _ = sf.read(SRCW)
def norm(w):
    w = unicodedata.normalize('NFD', w.lower())
    return re.sub(r'[^a-z0-9ñ]', '', ''.join(c for c in w if unicodedata.category(c) != 'Mn'))
# energía en ventanas de 10 ms
hop = SR // 100
E = np.sqrt(np.convolve(A**2, np.ones(hop)/hop, 'same')[::hop] + 1e-12)
narr = [l for l in L if l['sp'] == 'N']
starts = [NW[l['id']][0][0] for l in narr]
RUNS = silences(A, SR)
cuts = [max(0, starts[0] - 0.15)]
for i in range(1, len(narr)):
    lo = NW[narr[i-1]['id']][-1][0] + 0.12; tg = starts[i]
    r = best_cut(RUNS, lo, tg + 0.12, tg)
    if r is None: print('SIN SILENCIO', narr[i]['id']); cuts.append(tg - 0.05)
    else: cuts.append((r[0] + min(r[1], tg + 0.12)) / 2)
cuts.append(len(A)/SR)
SEG = {}
for i, l in enumerate(narr):
    a, b = cuts[i], cuts[i+1]
    seg, s0 = trim(A[int(a*SR):int(b*SR)], SR)
    SEG[l['id']] = (seg, a + s0/SR)
def bolita(l):
    for ext in ('wav', 'mp3'):
        f = P + f'voces/{l["id"]}.{ext}'
        if os.path.exists(f):
            subprocess.run(['ffmpeg','-y','-loglevel','error','-i',f,'-ar',str(SR),'-ac','1','/tmp/_b.wav'],check=True)
            x = sf.read('/tmp/_b.wav')[0]
            return trim(x, SR, -48, 0.03, 0.1)[0] * GAIN.get(l['sp'], 1.0), False
    return np.zeros(int((0.5 + 0.065*len(l['text']))*SR)), True
GAIN = {'GBR': 1.035, 'ARG': 1.023, 'CHL': 0.822, 'NOR': 1.349, 'AUS': 1.622, 'NZL': 0.507, 'FRA': 0.955, 'RUS': 0.822, 'TRA': 0.776, 'USA': 1.603}
DUELIN = {'d1','d2','d3','d4','d5','d6'}
def pause_after(i):
    a = L[i]; b = L[i+1] if i+1 < len(L) else None
    if b is None: return 0.9
    if a['id'] in ('h1','h2','h3'): return 0.28
    if a['id'] == 'h4': return 0.8
    if re.match(r'd\dr$', a['id']): return 2.0          # animación de comerse el trozo
    if b['id'] in DUELIN: return 1.1
    if b['id'] in ('p0','p_rules','e1'): return 1.0
    if b['id'] in ('c_TRA',): return 0.9
    if a['id'] == 'c_TRA': return 0.8
    if a['id'] in ('e1','e2'): return 0.4
    if b['sp'] != 'N': return 0.16
    if a['sp'] != 'N': return 0.26
    if re.match(r'd\da\d$', b['id']) or b['id'].endswith('a1'): return 0.45
    return 0.3
t = 0.0; chunks = []; out = []
for i, l in enumerate(L):
    if l['sp'] == 'N':
        a, a0 = SEG[l['id']]; ph = False
        words = []
        nw = NW[l['id']]
        for j, (wt, w) in enumerate(nw):
            s = t + max(0, wt - a0); e = t + max(0, (nw[j+1][0] if j+1 < len(nw) else a0 + len(a)/SR) - a0)
            words.append(dict(w=w, n=norm(w), s=round(s,3), e=round(min(e, s+1.2),3)))
    else:
        a, ph = bolita(l); d = len(a)/SR; sw = l['say'].split(); tot = sum(len(x)+1 for x in sw); acc = 0; words = []
        for x in sw:
            s0 = t + d*acc/tot; acc += len(x)+1
            words.append(dict(w=x, n=norm(x), s=round(s0,3), e=round(t + d*acc/tot,3)))
    d = len(a)/SR
    out.append(dict(n=l['n'], id=l['id'], sp=l['sp'], text=l['text'], say=l['say'], s=round(t,3), e=round(t+d,3), words=words, ph=ph))
    chunks.append(a); p = pause_after(i); chunks.append(np.zeros(int(p*SR))); t += d + p
voice = np.concatenate(chunks)
os.makedirs(P+'out', exist_ok=True)
sf.write(P + 'out/voice.wav', voice, SR)
# envolvente por fotograma para las bocas
hop = SR // 60; env = np.sqrt(np.convolve(voice**2, np.ones(hop)/hop, 'same')[::hop]); env = np.clip(env / (np.percentile(env[env>0.005], 90) + 1e-9), 0, 1)
np.save(P + 'out/env.npy', env.astype(np.float32))
json.dump(dict(total=round(len(voice)/SR,3), lines=out), open(P + 'out/timeline.json','w'), ensure_ascii=False, indent=0)
print('TOTAL %.1f s  (%d:%02d)  bolitas provisionales: %d' % (t, t//60, t%60, sum(o['ph'] for o in out)))
