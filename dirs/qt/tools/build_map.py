"""Mapa base estilo ¿Qué Tiene? en Equal Earth: tierra de Natural Earth NE1 (relieve + cobertura),
océano azul petróleo con batimetría (a partir de earth_8k), lagos del mismo azul. Guarda data/map.npy + pirámide."""
import json, sys, numpy as np, cv2, tifffile
sys.path.insert(0, '/home/claude/qt/tools'); import ee
D = '/home/claude/qt/data/'
ne1 = tifffile.imread(D + 'ne1.tif')[..., :3]; print('ne1', ne1.shape, flush=True)
SH, SW = ne1.shape[:2]
oc = cv2.imread('/home/claude/gcd/public/tex/earth_8k.jpg')[..., ::-1]; OH, OW = oc.shape[:2]
oc_l = cv2.cvtColor(oc, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255.
def rings(path):
    g = json.load(open(path)); out = []
    for f in g['features']:
        geo = f['geometry']; polys = geo['coordinates'] if geo['type'] == 'MultiPolygon' else [geo['coordinates']]
        for p in polys:
            for r in p: out.append(np.array(r, float))
    return out
mask = np.zeros((ee.H, ee.W), np.uint8)
def fill(rs, val):
    pts = []
    for r in rs:
        x, y = ee.to_px(r[:, 0], r[:, 1]); pts.append(np.stack([x * 4, y * 4], 1).round().astype(np.int32))
    cv2.fillPoly(mask, pts, val, lineType=cv2.LINE_AA, shift=2)
fill(rings(D + '../../gcd/data/ne/ne_10m_land.geojson'), 255)
fill(rings(D + '../../gcd/data/ne/ne_10m_lakes.geojson'), 0)
print('mask ok', flush=True)
out = np.lib.format.open_memmap(D + 'map.npy', 'w+', np.uint8, (ee.H, ee.W, 3))
# rampa del océano (profundo -> plataforma)
deep = np.array([12, 47, 66], np.float32); mid = np.array([22, 80, 98], np.float32); shelf = np.array([58, 134, 142], np.float32)
xs = np.arange(ee.W) + 0.5
for y0 in range(0, ee.H, 256):
    y1 = min(ee.H, y0 + 256)
    px, py = np.meshgrid(xs, np.arange(y0, y1) + 0.5)
    lon, lat = ee.from_px(px, py)
    valid = np.isfinite(lon) & (np.abs(lon) <= 180.0001)
    lon = np.nan_to_num(lon); lat = np.nan_to_num(lat)
    sx = ((lon + 180) / 360 * SW - 0.5).astype(np.float32); sy = ((90 - lat) / 180 * SH - 0.5).astype(np.float32)
    land = cv2.remap(ne1, sx, sy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP).astype(np.float32)
    ox = ((lon + 180) / 360 * OW - 0.5).astype(np.float32); oy = ((90 - lat) / 180 * OH - 0.5).astype(np.float32)
    d = cv2.remap(oc_l, ox, oy, cv2.INTER_CUBIC, borderMode=cv2.BORDER_WRAP)
    d = np.clip((d - 0.05) / 0.32, 0, 1)[..., None]
    ocean = np.where(d < 0.5, deep + (mid - deep) * (d / 0.5), mid + (shelf - mid) * ((d - 0.5) / 0.5))
    m = mask[y0:y1].astype(np.float32)[..., None] / 255.
    # tierra algo más saturada y con contraste (look satélite de los shorts)
    g = land.mean(-1, keepdims=True); land = np.clip(g + (land - g) * 1.55, 0, 255); land = 255 * (np.clip(land / 255, 0, 1) ** 1.25) * 0.92
    img = land * m + ocean * (1 - m)
    img[~valid] = (10, 30, 40)
    out[y0:y1] = img.astype(np.uint8)
    if y0 % 2048 == 0: print(y0, flush=True)
out.flush(); del out
m = np.load(D + 'map.npy', mmap_mode='r')
cur = np.asarray(m)
for k in (2, 4, 8, 16):
    cur = cv2.resize(cur, (cur.shape[1] // 2, cur.shape[0] // 2), interpolation=cv2.INTER_AREA)
    np.save(D + f'map_{k}.npy', cur); print('nivel', k, cur.shape, flush=True)
cv2.imwrite(D + 'preview.jpg', cv2.resize(np.load(D + 'map_8.npy')[..., ::-1], (2500, 1217)))
