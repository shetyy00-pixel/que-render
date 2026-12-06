"""Voz final: MP3 del narrador (ElevenLabs, de Beli) cortado por segmentos con los tiempos de Whisper, + bolitas
(MP3 de Beli si existen en eleven/bolita_<id>.wav, si no Kokoro), con las mismas pausas que voice_fm -> out/voice.wav + out/timeline.json"""
import json, re, wave, subprocess, unicodedata, difflib, os, numpy as np
P = '/home/claude/fm/'; SR = 48000
S = json.load(open(P + 'data/script.json'))
def un(s): return re.sub(r'[^a-z0-9ñ ]', '', unicodedata.normalize('NFD', s.lower()).encode('ascii', 'ignore').decode().replace('ñ', 'n'))
def load(p):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()
NA = load(P + 'eleven/narrador.mp3')
WW = json.load(open(P + 'eleven/words.json'))
# tokens del guion (solo narrador), con su segmento
toks = []; segref = []
for lid in S['order']:
    L = S['lines'][lid]
    if L['voice'] != 'em_alex': continue
    for k, seg in enumerate(L['segs']):
        for w in seg.split():
            u = un(w)
            if u: toks.append(u); segref.append((lid, k, w))
wt = [un(w['w']) for w in WW]
sm = difflib.SequenceMatcher(None, toks, wt, autojunk=False)
tm = [None] * len(toks)
for a, b, n in sm.get_matching_blocks():
    for i in range(n): tm[a + i] = (WW[b + i]['s'], WW[b + i]['e'])
# fuzzy en los huecos: emparejar por posición dentro de cada hueco
ops = sm.get_opcodes()
for tag, i1, i2, j1, j2 in ops:
    if tag == 'replace' and i2 - i1 > 0 and j2 - j1 > 0:
        for i in range(i1, i2):
            j = j1 + int((i - i1) * (j2 - j1) / (i2 - i1)); tm[i] = (WW[j]['s'], WW[j]['e'])
known = [i for i, x in enumerate(tm) if x]
print('emparejadas', len(known), 'de', len(toks))
for i in range(len(toks)):
    if tm[i] is None:
        p = max([k for k in known if k < i], default=None); n = min([k for k in known if k > i], default=None)
        if p is None: tm[i] = (tm[n][0] - 0.3, tm[n][0] - 0.05)
        elif n is None: tm[i] = (tm[p][1] + 0.05, tm[p][1] + 0.3)
        else:
            f = (i - p) / (n - p); s0 = tm[p][1] + (tm[n][0] - tm[p][1]) * f; tm[i] = (s0, s0 + 0.2)
# palabras por segmento
segw = {}
for i, (lid, k, w) in enumerate(segref): segw.setdefault((lid, k), []).append((w, tm[i][0], tm[i][1]))
keys = list(segw.keys())
env = np.sqrt(np.convolve(NA * NA, np.ones(960) / 960, 'same'))
def quiet(a, b):
    a = int(max(0, a) * SR); b = int(min(len(NA) / SR, b) * SR)
    if b <= a + 10: return (a + b) / 2 / SR
    return (a + int(np.argmin(env[a:b]))) / SR
# silencios reales del MP3 (>= 70 ms por debajo de -36 dB del pico) para cortar justo entre frases
thr = env.max() * 10 ** (-36 / 20); q = env < thr
SIL = []; i = 0; n_ = len(q)
while i < n_:
    if q[i]:
        j = i
        while j < n_ and q[j]: j += 1
        if j - i >= int(0.07 * SR): SIL.append((i / SR, j / SR))
        i = j
    else: i += 1
SC = np.array([(x + y) / 2 for x, y in SIL])
bd = []; last = 0.0
for n in range(len(keys) - 1):
    e0 = segw[keys[n]][-1][2]; s1 = segw[keys[n + 1]][0][1]; lo, hi = min(e0, s1) - 0.45, max(e0, s1) + 0.45; b = (e0 + s1) / 2
    lo = max(lo, last + 0.15)
    c = [x for x in SC if lo <= x <= hi]
    if c: v = min(c, key=lambda x: abs(x - b))
    else: v = quiet(max(lo, b - 0.3), max(lo + 0.05, b + 0.3))
    bd.append(v); last = v
cuts = {}
for n, key in enumerate(keys):
    cuts[key] = (bd[n - 1] if n else 0.0, bd[n] if n < len(bd) else len(NA) / SR)
def trim(a):
    e = np.sqrt(np.convolve(a * a, np.ones(480) / 480, 'same')); idx = np.where(e > 10 ** (-45 / 20))[0]
    if not len(idx): return a, 0.0
    a0 = max(0, idx[0] - int(0.02 * SR)); return a[a0: min(len(a), idx[-1] + int(0.06 * SR))], a0 / SR
# bolitas
def bolita(lid, text, voice):
    f = P + f'eleven/bolita_{lid}.wav'
    if os.path.exists(f): return load(f)
    from kokoro_onnx import Kokoro
    global K
    if 'K' not in globals(): K = Kokoro('/home/claude/models/kokoro-v1.0.int8.onnx', '/home/claude/models/voices-v1.0.bin')
    a, sr = K.create(text, voice=voice, speed=1.0, lang='es')
    return np.interp(np.arange(0, len(a), sr / SR), np.arange(len(a)), a).astype(np.float32) * 0.9
exec(open(P + 'tools/voice_fm.py').read().split('REG = {}')[1].split('out, t, chunks')[0].join(['REG = {}', '']))  # line_gap y REG
def gap_after(seg):
    s = seg.rstrip()
    if s.endswith('...'): return 0.3
    if s.endswith(':'): return 0.4
    if s.endswith(('.', '!', '?')): return 0.3
    if s.endswith(','): return 0.45
    return 0.05
out, t, chunks, prev = [], 0.3, [np.zeros(int(0.3 * SR), np.float32)], None
nrms = np.sqrt(np.mean(NA[np.abs(NA) > 0.01] ** 2))
for lid in S['order']:
    L = S['lines'][lid]; g = line_gap(prev, lid) if prev else 0.0
    if g: chunks.append(np.zeros(int(g * SR), np.float32)); t += g
    t0 = t; words = []; segs = []
    if L['voice'] != 'em_alex':
        a, _ = trim(bolita(lid, L['segs'][0], L['voice'])); r = np.sqrt(np.mean(a[np.abs(a) > 0.01] ** 2)); a = a * nrms / r * 0.95
        ws = ' '.join(L['segs']).split(); d = len(a) / SR; tot = sum(len(w) + 1.5 for w in ws); acc = 0
        for w in ws:
            s0 = t + d * acc / tot; acc += len(w) + 1.5; words.append({'w': w, 's': round(s0, 3), 'e': round(t + d * acc / tot, 3)})
        segs.append({'s': round(t, 3), 'e': round(t + d, 3), 'text': L['segs'][0]}); chunks.append(a); t += d
    else:
        for k, seg in enumerate(L['segs']):
            c0, c1 = cuts[(lid, k)]; a = NA[int(c0 * SR): int(c1 * SR)].copy(); a, off = trim(a); base = c0 + off
            n = int(0.008 * SR); a[:n] *= np.linspace(0, 1, n); a[-n:] *= np.linspace(1, 0, n)
            for w, s0, e0 in segw[(lid, k)]:
                words.append({'w': w, 's': round(t + max(0, s0 - base), 3), 'e': round(t + min(len(a) / SR, e0 - base), 3)})
            segs.append({'s': round(t, 3), 'e': round(t + len(a) / SR, 3), 'text': seg})
            chunks.append(a); t += len(a) / SR
            if k < len(L['segs']) - 1:
                gg = gap_after(seg); chunks.append(np.zeros(int(gg * SR), np.float32)); t += gg
    out.append({'id': lid, 't0': round(t0, 3), 't1': round(t, 3), 'words': words, 'segs': segs}); prev = lid
y = np.concatenate(chunks + [np.zeros(int(2.0 * SR), np.float32)]); y = y / np.abs(y).max() * 0.89
with wave.open(P + 'out/voice.wav', 'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((y * 32767).astype('<i2').tobytes())
json.dump({'dur': round(len(y) / SR, 3), 'lines': out}, open(P + 'out/timeline.json', 'w'), ensure_ascii=False, indent=1)
print('dur', len(y) / SR)
