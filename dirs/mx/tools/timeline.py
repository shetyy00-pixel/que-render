"""Monta la pista de voz: líneas del narrador (cortadas del MP3) + bolitas, con pausas.
Salida: out/timeline.json, out/voice.wav, out/vox_env.npy"""
import json, sys, os
import numpy as np, soundfile as sf
sys.path.insert(0, '/home/claude/mx/tools')
from cuts import silences, trim
P = '/home/claude/mx/'
SR = 44100
AL = json.load(open(P + 'out/align.json'))
x, _ = sf.read(P + 'audio/narr.wav', dtype='float32')
runs = silences(x, SR, th_db=-46, min_ms=40)

def cut_point(t_end_prev, t_start_next):
    """mejor punto de corte entre dos líneas: el silencio más largo cerca del límite."""
    lo, hi = t_end_prev - 0.25, t_start_next + 0.05
    c = [(s, e) for s, e in runs if e > lo and s < hi]
    if not c: return (t_end_prev + t_start_next) / 2, (t_end_prev + t_start_next) / 2
    s, e = max(c, key=lambda r: min(r[1], hi) - max(r[0], lo))
    return max(s, lo), min(e, hi)

# límites de cada línea del narrador
bounds = []
for i, l in enumerate(AL):
    a = 0.0 if i == 0 else cut_point(AL[i - 1]['t1'], l['t0'])[1]
    b = len(x) / SR if i == len(AL) - 1 else cut_point(l['t1'], AL[i + 1]['t0'])[0]
    bounds.append((a, b))

# bolitas: (id, archivo, ini, fin, texto, iso3)
MEX = [(0.0, 2.28), (2.5, 4.32), (4.62, 6.67), (7.02, 9.2), (9.48, 11.77), (11.95, None)]
MEXT = ['¡Órale! ¿Y tú adónde vas, güey?', '¡No hay espacio, compadre!', 'Uf... por los pelos.', '¿Ya entraron? No siento nada.', 'Bueno... esto empieza a apretar.', '¡Ya no cabe ni un alfiler, güey!']
B = {
    'c_MEX1': ('MEX', *MEX[0], MEXT[0]), 'c_USA': ('USA', 0, None, 'Hey, neighbor! Make some room!'),
    'c_MEX2': ('MEX', *MEX[1], MEXT[1]), 'c_ARG': ('ARG', 0, None, 'Che, ¿y si me doblo un poquito?'),
    'c_MEX3': ('MEX', *MEX[2], MEXT[2]), 'c_CUB': ('CUB', 0, None, '¡Asere, qué calor hace aquí dentro!'),
    'c_COL': ('COL', 0, None, '¡Qué chimba, parce, cupimos todos!'), 'c_ESP': ('ESP', 0, None, '¡Anda, si esto ya lo conocía yo!'),
    'c_ITA': ('ITA', 0, None, 'Mamma mia, ¡qué apretados!'), 'c_GBR': ('GBR', 0, None, "That's... rather embarrassing."),
    'c_LIE': ('LIE', 0, None, '¿En serio? ¿Por ciento doce kilómetros?'),
    'c_MEX4': ('MEX', *MEX[3], MEXT[3]), 'c_MEX5': ('MEX', *MEX[4], MEXT[4]),
    'c_ARE': ('ARE', 0, None, 'Habibi, aquí aún cabe un rascacielos más.'), 'c_MEX6': ('MEX', *MEX[5], MEXT[5]),
    'c_AUT': ('AUT', 0, None, 'Ach, nein... ¿y ahora adónde voy?'),
}
AFTER = {'L05': ['c_MEX1'], 'L07': ['c_USA', 'c_MEX2'], 'L10': ['c_ARG'], 'L17': ['c_MEX3'], 'L24': ['c_CUB'], 'L27': ['c_COL'],
         'L31': ['c_ESP'], 'L34': ['c_ITA'], 'L35': ['c_GBR'], 'L40': ['c_LIE'], 'L45': ['c_MEX4'], 'L56': ['c_MEX5'],
         'L66': ['c_ARE', 'c_MEX6'], 'L68': ['c_AUT']}
# pausas después de cada línea (por defecto 0,32 s)
PAUSE = {'L00': 0.3, 'L01': 0.4, 'L02': 0.4, 'L03': 1.2,
         'L04': 0.7, 'L18': 1.2, 'L19': 0.6, 'L29': 1.2, 'L30': 0.7, 'L40': 1.0, 'L41': 0.4, 'L42': 0.8,
         'L05': 0.5, 'L16': 0.8, 'L26': 0.8, 'L36': 0.4, 'L65': 0.9, 'L67': 0.8, 'L68': 0.8, 'L69': 0.4, 'L70': 0.5, 'L71': 1.0, 'L77': 0.5}
LEAD = 0.25
out = []; pieces = []; t = LEAD
def add(seg, rec):
    global t
    rec['t0'] = t; rec['t1'] = t + len(seg) / SR; pieces.append((t, seg)); out.append(rec); t = rec['t1']
for i, l in enumerate(AL):
    a, b = bounds[i]
    seg = x[int(a * SR):int(b * SR)].copy()
    seg, s0 = trim(seg, SR, th_db=-48, pre=0.03, post=0.08)
    off = a + s0 / SR
    t_line = t
    ws = [{'w': w['w'], 's': round(t_line + max(0.0, w['s'] - off), 3), 'e': round(t_line + max(0.0, w['e'] - off), 3)} for w in l['words']]
    add(seg, {'id': l['id'], 'kind': 'n', 'text': l['text'], 'words': ws})
    for w in ws: w['e'] = min(w['e'], out[-1]['t1'])
    for cid in AFTER.get(l['id'], []):
        iso, ca, cb, text = B[cid]
        f = P + f'audio/bol/{iso}.wav'
        t += 0.22
        if not os.path.exists(f):
            print('FALTA', cid); dur = 2.6; seg2 = np.zeros(int(dur * SR), np.float32)
        else:
            y, _ = sf.read(f, dtype='float32'); y = y[int(ca * SR):(int(cb * SR) if cb else len(y))]
            seg2, _ = trim(y, SR, th_db=-46, pre=0.02, post=0.06)
        toks = text.split(); d = len(seg2) / SR; tot = sum(len(k) + 1 for k in toks); acc = 0; ws2 = []
        for k in toks:
            s = t + d * acc / tot; acc += len(k) + 1; ws2.append({'w': k, 's': round(s, 3), 'e': round(t + d * acc / tot, 3)})
        add(seg2 * 0.92, {'id': cid, 'kind': 'c', 'iso': iso, 'text': text, 'words': ws2})
        t += 0.25
    t += PAUSE.get(l['id'], 0.32)
TOTAL = t + 0.9
voice = np.zeros(int(TOTAL * SR) + 1, np.float32)
for t0, seg in pieces:
    i = int(t0 * SR); voice[i:i + len(seg)] += seg
sf.write(P + 'out/voice.wav', voice, SR)
hop = SR // 100
env = np.sqrt(np.convolve(voice ** 2, np.ones(hop) / hop, 'same')[::hop])
np.save(P + 'out/vox_env.npy', env.astype(np.float32))
json.dump({'total': TOTAL, 'lines': out}, open(P + 'out/timeline.json', 'w'), ensure_ascii=False)
print('total', round(TOTAL, 2), 's =', f'{int(TOTAL // 60)}:{TOTAL % 60:04.1f}')
