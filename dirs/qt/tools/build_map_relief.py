"""Mapa base con el estilo de relieve de la skill (océano turquesa con batimetría, tierras verdes y desiertos,
hielo blanco) en la proyección Equal Earth del motor de ¿Qué Tiene?. Fuente: Natural Earth HYP_HR_SR_OB_DR (dominio público).
Guarda data/map.npy + pirámide map_2/4/8/16.npy (mismo formato que build_map.py).
  python3 build_map_relief.py [ruta HYP_HR_SR_OB_DR.tif]"""
import json, sys, numpy as np, cv2
from PIL import Image
sys.path.insert(0, '/home/claude/qt/tools'); import ee
Image.MAX_IMAGE_PIXELS = None
D = '/home/claude/qt/data/'
SRC = sys.argv[1] if len(sys.argv) > 1 else D + 'HYP_HR_SR_OB_DR.tif'
NE = '/home/claude/gcd/data/ne/'
src = np.asarray(Image.open(SRC).convert('RGB')); SH, SW = src.shape[:2]; print('hyp', src.shape, flush=True)

def rings(path):
    g = json.load(open(path)); out = []
    for f in g['features']:
        geo = f['geometry']; polys = geo['coordinates'] if geo['type'] == 'MultiPolygon' else [geo['coordinates']]
        for p in polys:
            for r in p: out.append(np.array(r, float))
    return out
def eq_mask(paths_vals, w, h):
    m = np.zeros((h, w), np.uint8)
    for path, v in paths_vals:
        pts = [np.stack([(r[:, 0] + 180) / 360 * w * 4, (90 - r[:, 1]) / 180 * h * 4], 1).round().astype(np.int32) for r in rings(path)]
        cv2.fillPoly(m, pts, v, lineType=cv2.LINE_AA, shift=2)
    return m
land = eq_mask([(NE + 'ne_10m_land.geojson', 255), (NE + 'ne_10m_lakes.geojson', 0)], SW, SH); print('mask', flush=True)

def lerp_stops(t, stops):
    t = np.clip(t, 0, 1); xs = [s[0] for s in stops]
    return np.stack([np.interp(t, xs, [s[1][c] for s in stops]) for c in range(3)], -1)
OCEAN = [(0.0, (0, 116, 188)), (0.3, (0, 148, 206)), (0.55, (6, 168, 216)), (0.8, (38, 198, 230)), (1.0, (96, 224, 240))]
def rgb2hsv(a):
    mx = a.max(-1); mn = a.min(-1); d = mx - mn + 1e-9
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    h = np.where(mx == r, (g - b) / d % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    return h, np.where(mx > 0, (mx - mn) / (mx + 1e-9), 0), mx
def hsv2rgb(h, s, v):
    h = (h % 360) / 60; i = np.floor(h); f = h - i
    p = v * (1 - s); q = v * (1 - s * f); t = v * (1 - s * (1 - f)); i = i.astype(int) % 6
    return np.stack([np.choose(i, [v, q, p, p, t, v]), np.choose(i, [t, v, v, q, p, p]), np.choose(i, [p, p, t, v, v, q])], -1)
HX = [0, 40, 70, 100, 145, 160, 185, 240, 360]; HY = [0, 36, 62, 85, 122, 120, 114, 200, 360]
def land_color(a):
    h, s, v = rgb2hsv(a); h2 = np.interp(h, HX, HY); w = np.clip((h2 - 60) / 40, 0, 1)
    ice = np.clip((s - 0.04) / 0.08, 0, 1)
    s2 = np.minimum(s * (1 + (1.0 + 0.5 * w) * ice), 0.34 + 0.28 * w)
    h2 = np.where(w < 1, h2 + (1 - w) * 4, h2); v2 = np.clip(v * (1.07 - 0.13 * w), 0, 1)
    snow = np.clip((v - 0.80) / 0.08, 0, 1) * (h > 150) * (h < 260)
    s2 = s2 * (1 - snow) + 0.05 * snow; h2 = h2 * (1 - snow) + 210 * snow; v2 = np.clip(v2 + 0.05 * snow, 0, 1)
    wet = (a[..., 2] > a[..., 1] + 0.02) & (s > 0.12)
    h2 = np.where(wet, 100, h2); s2 = np.where(wet, 0.12, s2); v2 = np.where(wet, np.clip(v * 0.95, 0, 0.85), v2)
    return hsv2rgb(h2, s2, v2)
samp = src[::8, ::8].astype(np.float32); m = land[::8, ::8] < 128
lum = (samp[..., 0] * .3 + samp[..., 1] * .59 + samp[..., 2] * .11)[m]; lo, hi = np.percentile(lum, 1), np.percentile(lum, 99.7)
col = np.empty_like(src)
for y0 in range(0, SH, 900):
    a = src[y0:y0 + 900].astype(np.float32) / 255; lm = land[y0:y0 + 900].astype(np.float32)[..., None] / 255
    L = a[..., 0] * .3 + a[..., 1] * .59 + a[..., 2] * .11
    sea = lerp_stops(np.clip((L * 255 - lo) / (hi - lo), 0, 1) ** 1.15, OCEAN) / 255
    col[y0:y0 + 900] = ((land_color(a) * lm + sea * (1 - lm)) * 255 + .5).astype(np.uint8)
    print('color', y0, flush=True)
del src
# ---- a Equal Earth ----
mask = np.zeros((ee.H, ee.W), np.uint8)
def fill(rs, val):
    pts = []
    for r in rs:
        x, y = ee.to_px(r[:, 0], r[:, 1]); pts.append(np.stack([x * 4, y * 4], 1).round().astype(np.int32))
    cv2.fillPoly(mask, pts, val, lineType=cv2.LINE_AA, shift=2)
fill(rings(NE + 'ne_10m_land.geojson'), 255); fill(rings(NE + 'ne_10m_lakes.geojson'), 0)
out = np.lib.format.open_memmap(D + 'map.npy', 'w+', np.uint8, (ee.H, ee.W, 3))
OUTSIDE = np.array([0, 96, 170], np.float32)
xs = np.arange(ee.W) + 0.5
for y0 in range(0, ee.H, 256):
    y1 = min(ee.H, y0 + 256)
    px, py = np.meshgrid(xs, np.arange(y0, y1) + 0.5)
    lon, lat = ee.from_px(px, py)
    valid = np.isfinite(lon) & (np.abs(lon) <= 180.0001)
    lon = np.nan_to_num(lon); lat = np.nan_to_num(lat)
    sx = ((lon + 180) / 360 * SW - 0.5).astype(np.float32); sy = ((90 - lat) / 180 * SH - 0.5).astype(np.float32)
    img = cv2.remap(col, sx, sy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP).astype(np.float32)
    # costa: línea fina oscura por dentro y halo claro por fuera
    mk = mask[max(0, y0 - 8):min(ee.H, y1 + 8)]
    er = cv2.erode(mk, np.ones((3, 3), np.uint8), iterations=1); di = cv2.dilate(mk, np.ones((3, 3), np.uint8), iterations=2)
    o0 = y0 - max(0, y0 - 8); sl = slice(o0, o0 + (y1 - y0))
    edge = (mk[sl].astype(np.float32) - er[sl]) / 255; halo = (di[sl].astype(np.float32) - mk[sl]) / 255
    img = img * (1 - 0.65 * edge[..., None]) + np.array([22, 60, 52], np.float32) * 0.65 * edge[..., None]
    img = img * (1 - 0.18 * halo[..., None]) + np.array([150, 235, 245], np.float32) * 0.18 * halo[..., None]
    img[~valid] = OUTSIDE
    out[y0:y1] = np.clip(img, 0, 255).astype(np.uint8)
    if y0 % 2048 == 0: print('ee', y0, flush=True)
out.flush(); del out
cur = np.asarray(np.load(D + 'map.npy', mmap_mode='r'))
for k in (2, 4, 8, 16):
    cur = cv2.resize(cur, (cur.shape[1] // 2, cur.shape[0] // 2), interpolation=cv2.INTER_AREA)
    np.save(D + f'map_{k}.npy', cur); print('nivel', k, cur.shape, flush=True)
cv2.imwrite(D + 'preview_relief.jpg', cv2.resize(np.load(D + 'map_8.npy')[..., ::-1], (2500, 1217)))
