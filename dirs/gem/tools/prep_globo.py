"""data/globo.jpg: mapa equirrectangular con cada país pintado con su bandera."""
import sys; sys.path.insert(0, '/home/claude/gem/tools')
from base import *
import countries_all as CA
TW, TH = 6144, 3072; NAME = {c[0] for r in CA.REGIONS for c in r[1]}
im = np.empty((TH, TW, 3), np.uint8); u = np.linspace(0, 1, TH)[:, None, None]; im[:] = (np.array((92, 186, 238)) * (1 - u) + np.array((52, 134, 206)) * u).astype(np.uint8)
def pr(r):
    lo, la = ee.from_px(r[:, 0], r[:, 1]); return np.stack([(lo + 180) / 360 * TW, (90 - la) / 180 * TH], 1)
PL = {i: [[pr(r) for r in p] for p in G[i]['simp'][2]] for i in G}; allr = [i8(r) for i in PL for p in PL[i] for r in p]
cv2.polylines(im, allr, True, (128, 208, 245), 16, cv2.LINE_AA, 3); cv2.polylines(im, allr, True, COAST, 6, cv2.LINE_AA, 3)
for i, ps in PL.items():
    f = [i8(r) for p in ps for r in p]
    if not f: continue
    m = np.zeros((TH, TW), np.uint8); cv2.fillPoly(m, f, 255, cv2.LINE_AA, 3)
    if i in NAME or i == 'PRI':
        big = max(ps, key=lambda p: cv2.contourArea(p[0].astype(np.float32)))[0]; x0, y0 = big.min(0); x1, y1 = big.max(0); a = flag(G[i]['iso2']); w, h = x1 - x0, y1 - y0; h2 = min(max(h, w / 2.6), w * 2.6)
        A = np.array([[w * 1.04 / a.shape[1], 0, x0 - w * .02], [0, h2 * 1.04 / a.shape[0], (y0 + y1) / 2 - h2 * .52]]); k = max(.02, min(1, A[0, 0] * 1.2)); s = cv2.resize(a, None, fx=k, fy=k, interpolation=cv2.INTER_AREA); A[0, 0] = w * 1.04 / s.shape[1]; A[1, 1] = h2 * 1.04 / s.shape[0]
        blend(im, cv2.warpAffine(s, A, (TW, TH), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE), m)
    else: blend(im, LAND, m)
cv2.polylines(im, allr, True, (255, 255, 255), 3, cv2.LINE_AA, 3); Image.fromarray(im).save(D + 'globo.jpg', quality=92)
x = np.zeros((1080, 1920, 3), np.uint8); sunburst(x, (255, 140, 26), 1); globo(x, 960, 540, 430, -80, 5); g = ground((6000., 5200., 5000.), W, H, 1.); 
for k, mo in enumerate(('ok', 'feliz', 'shock', 'preocupado', 'enojo', 'picaro')): paint_face(g, 200 + 300 * k, 300, 50, .5, 0, 0, mo)
paint_face(g, 960, 700, 90, .5, .8); slab(x, flag('mx').astype(np.uint8) if False else np.dstack([cv2.resize(flag('mx'), (480, 360)), np.full((360, 480), 255, np.uint8)]), 400, 500, 1, 35, 10, 5)
cv2.imwrite('/tmp/b.jpg', cv2.cvtColor(np.hstack([x, g]), cv2.COLOR_RGB2BGR))
