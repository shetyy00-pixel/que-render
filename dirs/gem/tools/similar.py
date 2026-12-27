"""Parecido entre banderas: compara las 197 banderas píxel a píxel (CIELAB) y guarda el gemelo de cada una."""
import sys, json, re
import numpy as np, cv2
sys.path.insert(0, '/home/claude/qt/tools'); sys.path.insert(0, '/home/claude/gem/tools')
import countries_all as CA
D = '/home/claude/qt/data/flags/'
from PIL import Image
def lab(iso2, size=(48, 36)):
    im = Image.open(D + iso2 + '_4x3.png').convert('RGBA'); bg = Image.new('RGBA', im.size, (255, 255, 255, 255)); bg.alpha_composite(im)
    a = cv2.resize(np.asarray(bg.convert('RGB')), size, interpolation=cv2.INTER_AREA)
    return cv2.cvtColor(a.astype(np.float32) / 255, cv2.COLOR_RGB2LAB)
def sim(a, b):
    # 100 % = idénticas. Cada píxel resta según lo distinto que es su color (a partir de 60 de diferencia CIELAB cuenta como otro color)
    d = np.sqrt(((a - b) ** 2).sum(-1)); return float(100 * (1 - np.clip((d - 6) / 60, 0, 1).mean()))
if __name__ == '__main__':
    import pickle
    G = pickle.load(open('/home/claude/qt/data/geo.pkl', 'rb'))
    isos = json.load(open('/home/claude/gem/data/isos.json'))
    L = {i: lab(G[i]['iso2']) for i in isos}
    out = {}
    for i in isos:
        r = sorted(((sim(L[i], L[j]), j) for j in isos if j != i), reverse=True)[:4]
        out[i] = [(j, round(s, 1)) for s, j in r]
    json.dump(out, open('/home/claude/gem/data/twins.json', 'w'), indent=0)
