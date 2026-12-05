import json, re, wave, numpy as np, subprocess
src = open('/home/claude/ev/tools/voice_ev.py').read()
pre = src.split("out, t, chunks, prev")[0].replace("from kokoro_onnx import Kokoro", "").replace("K = Kokoro(", "K = None and (")
exec(pre)
SRX = 48000
def load(p, sr=SRX):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-ac', '1', '-ar', str(sr), '-f', 's16le', '-'], capture_output=True, check=True)
    return np.frombuffer(r.stdout, '<i2').astype(np.float32) / 32768
T = json.load(open('/home/claude/ev/out/timeline_kokoro.json')); TL = {l['id']: l for l in T['lines']}
fj = np.load('/home/claude/ev/align/map.npy'); segmap = {s[0]: s for s in json.load(open('/home/claude/ev/align/segmap.json'))}
narr = load('/home/claude/ev/voz/narr.mp3')
fr = narr[: len(narr) // 480 * 480].reshape(-1, 480); en = 10 * np.log10((fr ** 2).mean(1) + 1e-10)   # 100 fps
SIL = -55.0
def mp(t, lid):
    _, pos, a0, ln = segmap[lid]; return float(np.interp((pos + t - a0) * 100, np.arange(len(fj)), fj) / 100)
def snap_on(t):   # inicio de voz más cercano
    i = int(round(t * 100)); best = None
    for d in range(0, 30):
        for k in (i - d, i + d):
            if 1 <= k < len(en) and en[k] > SIL and en[k - 1] <= SIL: return k / 100
    return t
def snap_off(t):
    i = int(round(t * 100))
    for d in range(0, 30):
        for k in (i + d, i - d):
            if 1 <= k < len(en) - 1 and en[k] > SIL and en[k + 1] <= SIL: return (k + 1) / 100
    return t
# segmentos del narrador en tiempo del mp3
NS = []
for lid in S['order']:
    if S['lines'][lid]['voice'] != 'em_alex': continue
    for k, sg in enumerate(TL[lid]['segs']):
        s, e = snap_on(mp(sg['s'], lid)), snap_off(mp(sg['e'], lid))
        NS.append(dict(lid=lid, k=k, text=sg['text'], s=s, e=max(e, s + 0.15), ks=sg['s'], ke=sg['e']))
for a, b in zip(NS, NS[1:]):   # sin solapes
    if b['s'] < a['e']: m = (a['e'] + b['s']) / 2; a['e'] = b['s'] = m
# bolitas
BOL = {}
for lid in S['order']:
    L = S['lines'][lid]
    if L['voice'] == 'em_alex': continue
    y = load(f"/home/claude/ev/voz/{L['who']}.mp3")
    env = np.convolve(np.abs(y), np.ones(480) / 480, 'same'); idx = np.where(env > 10 ** (-45 / 20))[0]
    y = y[max(0, idx[0] - 960): idx[-1] + 2400]
    BOL[lid] = y
# nivel: bolitas al mismo RMS que el narrador
def rms(y): v = y[np.abs(y) > 0.01]; return np.sqrt((v ** 2).mean())
rn = rms(narr)
for k in BOL: BOL[k] = BOL[k] * (rn / rms(BOL[k]))
# construir
out = []; tl = {}; t = 0.3; chunks = [np.zeros(int(0.3 * SRX), np.float32)]
order = S['order']; prev = None; cur = 0.0  # cur: posición en el mp3 ya copiada
ni = 0
def add_line(lid, t0):
    tl[lid] = {'id': lid, 't0': round(t0, 3), 'segs': [], 'words': []}
for lid in order:
    L = S['lines'][lid]; g = line_gap(prev, lid) if prev else 0.0
    if L['voice'] != 'em_alex':
        y = BOL[lid]; t += g; chunks.append(np.zeros(int(g * SRX), np.float32))
        d = len(y) / SRX; tl[lid] = {'id': lid, 't0': round(t, 3), 't1': round(t + d, 3), 'segs': [{'s': round(t, 3), 'e': round(t + d - 0.05, 3), 'text': L['text']}], 'words': []}
        ws = L['text'].split(); tot = sum(wlen(w) for w in ws); acc = 0.0
        for w in ws:
            s0 = t + (d - 0.05) * acc / tot; acc += wlen(w); tl[lid]['words'].append({'w': w, 's': round(s0, 3), 'e': round(t + (d - 0.05) * acc / tot, 3)})
        chunks.append(y.astype(np.float32)); t += d; prev = lid; continue
    segs = [x for x in NS if x['lid'] == lid]
    tl[lid] = {'id': lid, 'segs': [], 'words': []}
    for k, sg in enumerate(segs):
        want = g if k == 0 else gap_after(segs[k - 1]['text'])
        if k == 0 and prev is None: want = 0.0
        # hueco real hasta este segmento desde el final del anterior
        pe = cur
        nat = sg['s'] - pe
        if nat < want:
            chunks.append(narr[int(pe * SRX): int(sg['s'] * SRX)]); t += nat
            pad = (want - nat) if want > 0.06 else 0.0; chunks.append(np.zeros(int(pad * SRX), np.float32)); t += pad
        else:
            # mantener el hueco natural pero no más de want + 0.35
            keep = min(nat, want + 0.35)
            chunks.append(np.zeros(int((keep) * SRX), np.float32)); t += keep
        s_out = t
        chunks.append(narr[int(sg['s'] * SRX): int(sg['e'] * SRX)]); d = int(sg['e'] * SRX) / SRX - int(sg['s'] * SRX) / SRX; t += d
        cur = sg['e']
        if k == 0: tl[lid]['t0'] = round(s_out, 3)
        tl[lid]['segs'].append({'s': round(s_out, 3), 'e': round(t, 3), 'text': sg['text']})
        # palabras: tiempos de Kokoro reescalados al segmento
        kw = [w for w in TL[lid]['words'] if sg['ks'] - 1e-3 <= w['s'] < sg['ke'] - 1e-3]
        for w in kw:
            f0 = (w['s'] - sg['ks']) / max(1e-3, sg['ke'] - sg['ks']); f1 = (w['e'] - sg['ks']) / max(1e-3, sg['ke'] - sg['ks'])
            tl[lid]['words'].append({'w': w['w'], 's': round(s_out + f0 * d, 3), 'e': round(s_out + min(1, f1) * d, 3)})
    tl[lid]['t1'] = round(t, 3); prev = lid
chunks.append(np.zeros(int(2.0 * SRX), np.float32))
y = np.concatenate(chunks); y = y / np.abs(y).max() * 0.89
with wave.open('/home/claude/ev/out/voice.wav', 'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SRX); w.writeframes((y * 32767).astype('<i2').tobytes())
lines = [tl[l] for l in order]
json.dump({'dur': round(len(y) / SRX, 3), 'lines': lines}, open('/home/claude/ev/out/timeline.json', 'w'), ensure_ascii=False, indent=1)
print('dur', len(y) / SRX, 'segs', len(NS))
