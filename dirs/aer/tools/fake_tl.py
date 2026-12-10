"""timeline de prueba (sin voz): duración estimada por caracteres, para revisar fotogramas antes de tener el audio."""
import json, numpy as np
P = '/home/claude/aer/'
S = json.load(open(P + 'data/script.json'))
reg = {}
for it in S['items']: reg[it['id']] = it['region']
t = 0.0; out = []; prev = None; pr = None
for lid in S['order']:
    Lx = S['lines'][lid]; k = Lx['kind']
    if prev:
        pk = S['lines'][prev]['kind']
        gap = 0.28 if k == 'h' else 0.75 if pk == 'h' else 0.4 if k == 's' else 1.0 if lid == 'e1' else 0.38 if k == 'e' else (1.2 if reg.get(lid) != pr else 0.8)
        t += gap
    toks = Lx['say'].split(); d = len(Lx['say']) * 0.066; tot = sum(len(x) + 1 for x in toks); acc = 0; ws = []
    for tk in toks:
        s = t + d * acc / tot; acc += len(tk) + 1; ws.append({'w': tk, 's': round(s, 3), 'e': round(t + d * acc / tot, 3)})
    out.append({'id': lid, 't0': round(t, 3), 't1': round(t + d, 3), 'words': ws}); t += d; prev = lid
    if lid in reg: pr = reg[lid]
t += 0.8
json.dump({'dur': t, 'lines': out}, open(P + 'out/timeline.json', 'w'), ensure_ascii=False)
np.save(P + 'out/vox_env.npy', np.zeros(int(t * 100) + 10, np.float32))
print('dur', round(t, 1))
