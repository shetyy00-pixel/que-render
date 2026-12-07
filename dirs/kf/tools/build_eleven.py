"""Monta out/voice.wav + out/timeline.json con el narrador de Eleven (alineado) y las bolitas (MP3 de Eleven si existen; si no, Kokoro)."""
import json, os, subprocess, numpy as np, wave
P = '/home/claude/kf/'; SR = 48000
S = json.load(open(P + 'data/script.json'))
A = {l['id']: l for l in json.load(open(P + 'eleven/align.json'))['lines']}
def rd(p):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout
    return np.frombuffer(raw, np.float32).copy()
TEMPO = float(os.environ.get('TEMPO', '1.0')); MAXSIL = float(os.environ.get('MAXSIL', '9'))
narr = rd(P + 'eleven/narr.wav')
if TEMPO != 1.0:
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', P + 'eleven/narr.wav', '-af', f'atempo={TEMPO}', '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout
    narr = np.frombuffer(raw, np.float32).copy()
for l in A.values():
    l['t0'] /= TEMPO; l['t1'] /= TEMPO
    for w in l['words']: w['s'] /= TEMPO; w['e'] /= TEMPO
_r = open(P + 'eleven/sil.txt').read().split('\n')
SIL = [(a / TEMPO, b / TEMPO) for a, b in zip([float(x.split()[1]) for x in _r if 'start' in x], [float(x.split()[1]) for x in _r if 'end' in x])]
def cut(t0, t1):
    """trozo [t0,t1] con los silencios internos acortados a MAXSIL; devuelve audio y función de remapeo de tiempos."""
    segs = []; cur = t0; rem = []
    for a, b in SIL:
        if a > t0 and b < t1 and b - a > MAXSIL:
            keep_a = a + MAXSIL / 2; keep_b = b - MAXSIL / 2
            segs.append((cur, keep_a)); rem.append((keep_a, keep_b)); cur = keep_b
    segs.append((cur, t1))
    au = np.concatenate([narr[int(x * SR): int(y * SR)] for x, y in segs])
    def mp(x):
        sh = 0.0
        for a, b in rem:
            if x >= b: sh += b - a
            elif x > a: sh += x - a
        return x - t0 - sh
    return au, mp
def trim(a, th=0.008):
    idx = np.where(np.abs(a) > th)[0]
    return a[max(0, idx[0] - 480): idx[-1] + 960] if len(idx) else a[:0]
KOK = json.load(open(P + 'out2/timeline.json'))['lines']; KOK = {l['id']: l for l in KOK}
kv = rd(P + 'out2/voice24.wav')
regions = {}
for it in S['items']:
    regions[it['id']] = it['region']
    if it['kind'] == 'c': regions['c_' + it['iso']] = it['region']
out, lines, t, prev, prev_reg = [], [], 0.0, None, None
for lid in S['order']:
    L = S['lines'][lid]; kind = L['kind']
    if prev is not None:
        pk = S['lines'][prev]['kind']
        if kind == 'h': gap = 0.28
        elif pk == 'h': gap = 0.75
        elif kind == 'c': gap = 0.18
        elif kind == 's': gap = 0.4
        elif lid == 'e1': gap = 1.0
        elif kind == 'e': gap = 0.38
        else: gap = 1.2 if regions.get(lid) != prev_reg else 0.8
        out.append(np.zeros(int(gap * SR), np.float32)); t += gap
    if kind == 'c':
        f = P + f"eleven/{L['who']}.mp3"
        if os.path.exists(f): a = trim(rd(f)); src = 'eleven'
        else:
            k = KOK[lid]; a = trim(kv[int(k['t0'] * SR): int(k['t1'] * SR) + 2400]); src = 'kokoro'
        SLOT = 3.6   # hueco fijo: así las bolitas de Eleven entran sin mover el vídeo
        if len(a) / SR > SLOT - 0.1:
            raw = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af', f'atempo={len(a) / SR / (SLOT - 0.1):.4f}', '-f', 'f32le', '-'], input=a.tobytes(), capture_output=True).stdout
            a = np.frombuffer(raw, np.float32).copy()
        spoken = len(a) / SR; a = np.concatenate([a, np.zeros(int(SLOT * SR) - len(a), np.float32)]); d = SLOT
        print(lid, src, round(spoken, 2)); toks = L['say'].split(); tot = sum(len(x) + 1 for x in toks); acc = 0; ws = []
        for tk in toks:
            s = t + spoken * acc / tot; acc += len(tk) + 1; ws.append({'w': tk, 's': round(s, 3), 'e': round(t + spoken * acc / tot, 3)})
    else:
        al = A[lid]; a, mp = cut(max(0, al['t0'] - 0.04), al['t1'] + 0.06); d = len(a) / SR
        ws = [{'w': w['w'], 's': round(t + mp(w['s']), 3), 'e': round(t + mp(w['e']), 3)} for w in al['words']]
    fade = min(len(a) // 4, 240)
    if fade: a[:fade] *= np.linspace(0, 1, fade); a[-fade:] *= np.linspace(1, 0, fade)
    lines.append({'id': lid, 't0': round(t, 3), 't1': round(t + d, 3), 'words': ws})
    out.append(a); t += d; prev = lid
    if lid in regions: prev_reg = regions[lid]
out.append(np.zeros(int(0.8 * SR), np.float32)); t += 0.8
y = np.concatenate(out); y = y / max(1e-6, np.abs(y).max()) * 0.95
with wave.open(P + 'out/voice.wav', 'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((y * 32767).astype('<i2').tobytes())
env = np.array([np.sqrt(np.mean(y[i:i + 960] ** 2)) for i in range(0, len(y) - 960, 480)], np.float32)
np.save(P + 'out/vox_env.npy', env)
json.dump({'dur': round(t, 3), 'lines': lines}, open(P + 'out/timeline.json', 'w'), ensure_ascii=False)
print('dur', round(t, 1), 'bolitas', [l for l in S['order'] if S['lines'][l]['kind'] == 'c'])
