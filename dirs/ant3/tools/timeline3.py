"""Línea de tiempo del vídeo v3 (6 pruebas).
Si existe out/narr_words.json (id -> [[t, palabra], ...] en el WAV del narrador) y out/voice.wav, usa los tiempos reales.
Si no, genera una línea de tiempo PROVISIONAL a partir de la longitud del texto (15,7 caracteres/s)
y de la duración de cada frase de bolita del vídeo anterior."""
import json, os, re, unicodedata
P = '/home/claude/ant3/'
L = json.load(open(P + 'lines.json'))

def norm(w):
    w = unicodedata.normalize('NFD', w.lower())
    return re.sub(r'[^a-z0-9ñ]', '', ''.join(c for c in w if unicodedata.category(c) != 'Mn'))

OLD = {l['id']: l['e'] - l['s'] for l in json.load(open('/home/claude/ant/out/timeline.json'))['lines'] if l['sp'] != 'N'}

def pause_after(i):
    a = L[i]; b = L[i + 1] if i + 1 < len(L) else None
    if b is None: return 1.2
    ia, ib = a['id'], b['id']
    if ia in ('I1', 'I2'): return 0.45
    if ia == 'I3': return 0.6
    if ia == 'I4': return 0.5
    if ia == 'P_MBL': return 0.5
    if ia == 'R1': return 0.9                      # entra el primer duelo
    if re.match(r'D\dr$', ia): return 1.9          # se come el trozo
    if ib in ('D2', 'D3', 'D4', 'D5', 'D6'): return 1.4
    if ia == 'D2d': return 0.9                     # chapuzón
    if ia == 'D4d': return 0.9                     # cae a la grieta
    if ia == 'D3c': return 0.7                     # bandera en el Polo
    if ia == 'D1c': return 0.5
    if ib == 'c_TRA': return 0.7
    if ia == 'c_TRA': return 0.8
    if ia == 'F6': return 0.6
    if b['sp'] != 'N': return 0.18
    if a['sp'] != 'N': return 0.28
    if ia.startswith('D') and ib.startswith('D'): return 0.45   # entre empujones
    return 0.32

def provisional():
    t = 0.0; out = []
    for i, l in enumerate(L):
        if l['sp'] == 'N':
            d = len(l['say']) / 15.7 + 0.25
        else:
            d = OLD[l['id']]
        ws = l['say'].split(); tot = sum(len(x) + 1 for x in ws); acc = 0; words = []
        for x in ws:
            s0 = t + d * acc / tot; acc += len(x) + 1
            words.append(dict(w=x, n=norm(x), s=round(s0, 3), e=round(t + d * acc / tot, 3)))
        out.append(dict(n=l['n'], id=l['id'], sp=l['sp'], text=l['text'], say=l['say'], s=round(t, 3), e=round(t + d, 3), words=words, ph=True))
        t += d + pause_after(i)
    return dict(total=round(t, 3), lines=out, provisional=True)

if __name__ == '__main__':
    if os.path.exists(P + 'out/timeline_real.json'):
        print('ya hay línea de tiempo real (out/timeline_real.json); usa mix3.py')
    tl = provisional()
    json.dump(tl, open(P + 'out/timeline.json', 'w'), ensure_ascii=False, indent=0)
    print('PROVISIONAL total %.1f s (%d:%02d)' % (tl['total'], tl['total'] // 60, tl['total'] % 60))
