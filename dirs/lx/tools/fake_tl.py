# Timeline de prueba (sin voz): 2,4 palabras/s + pausas de la skill. Solo para fotogramas de prueba.
import json, sys, wave, numpy as np
sys.path.insert(0, '/home/claude/lx/tools'); from guion import LINES
def pause(prev, cur):
    if prev is None: return 0.0
    if prev[0] == 'h' and cur[0] == 'h': return 0.28
    if prev == 'h4': return 0.75
    if cur.startswith('c_'): return 0.18
    if cur in ('n_CUB', 'n_COL'): return 1.3
    if cur.startswith(('n_', 'r_')) or cur in ('rk',): return 0.85
    if cur == 'e1': return 1.0
    if cur.startswith('e'): return 0.38
    if cur.startswith('sp'): return 0.4
    return 0.35
if __name__ == '__main__':
    t = 0.0; out = []; prev = None
    for i, txt in LINES:
        t += pause(prev, i); ws = txt.replace('...', '… ').split(); words = []
        for w in ws:
            d = 0.18 + 0.055 * len(w); words.append({'w': w, 's': round(t, 3), 'e': round(t + d, 3)}); t += d + 0.06
            if w[-1] in '.,:?!…': t += 0.18
        out.append({'id': i, 't0': words[0]['s'], 't1': words[-1]['e'], 'words': words}); prev = i
    T = t + 0.8
    json.dump({'lines': out, 'total': T}, open('/home/claude/lx/out/timeline.json', 'w'), ensure_ascii=False)
    with wave.open('/home/claude/lx/out/voice.wav', 'w') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(48000); w.writeframes(np.zeros(int(T * 48000), np.int16).tobytes())
    print('total', round(T, 1))
