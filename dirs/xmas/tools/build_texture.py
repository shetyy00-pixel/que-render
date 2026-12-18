# GeoCrazy relief world texture (Equal Earth) from NE1 HR shaded relief, graded like the Antarctica video
import sys, json, numpy as np, cv2, tifffile
sys.path.insert(0, '/home/claude/xmas/tools'); import geo as G
SRC, GJ = sys.argv[1], sys.argv[2]; OUT = '/home/claude/xmas/data'
ne = tifffile.imread(SRC); HH, WW = ne.shape[:2]; print(ne.shape, ne.dtype)
UPP = 0.34
w = int(2 * G.XM / UPP); h = int(2 * G.YM / UPP); print(w, h)
# land mask (Natural Earth 10m)
g = json.load(open(GJ)); m = np.zeros((h, w), np.uint8)
def topx(a):
    x, y = G.proj(a[:, 0], a[:, 1]); return np.round(np.c_[(x + G.XM) / UPP, (G.YM - y) / UPP] * 4).astype(np.int32)
for f in g['features']:
    geom = f['geometry']; polys = geom['coordinates'] if geom['type'] == 'MultiPolygon' else [geom['coordinates']]
    for P in polys:
        cv2.fillPoly(m, [topx(np.asarray(P[0]))], 255, cv2.LINE_AA, shift=2)
small = cv2.resize(m, (w // 8, h // 8), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
glow = cv2.GaussianBlur(small, (0, 0), 30 / UPP / 8)
glow2 = cv2.GaussianBlur(small, (0, 0), 7 / UPP / 8)
# valid ellipse (outside the Equal Earth outline -> deep ocean)
res = np.empty((h, w, 3), np.uint8)
OCEAN = np.array([18, 52, 92], np.float32)
for i in range(0, h, 400):
    i1 = min(h, i + 400)
    ys = G.YM - (np.arange(i, i1) + 0.5) * UPP; xs = -G.XM + (np.arange(w) + 0.5) * UPP
    X, Y = np.meshgrid(xs, ys); lon, lat = G.inv(X, Y)
    valid = (np.abs(lon) <= 180)
    lonc = np.clip(lon, -180, 180)
    mx = ((lonc + 180) / 360 * WW - 0.5).astype(np.float32); my = ((90 - lat) / 180 * HH - 0.5).astype(np.float32)
    src = cv2.remap(ne, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    hsv = cv2.cvtColor(src, cv2.COLOR_RGB2HSV).astype(np.float32); hsv[..., 1] *= 1.5; hsv[..., 2] *= 0.88
    land = cv2.cvtColor(np.clip(hsv, 0, 255).astype(np.uint8), cv2.COLOR_HSV2RGB).astype(np.float32)
    gl = cv2.resize(glow, (w, h // 8 * 8 // 8), interpolation=cv2.INTER_LINEAR) if False else None
    gy0, gy1 = i / 8, i1 / 8
    rows = np.clip(((np.arange(i, i1) + 0.5) / 8 - 0.5), 0, glow.shape[0] - 1)
    cols = np.clip(((np.arange(w) + 0.5) / 8 - 0.5), 0, glow.shape[1] - 1)
    RR, CC = np.meshgrid(rows.astype(np.float32), cols.astype(np.float32), indexing='ij')
    g1 = cv2.remap(glow, CC, RR, cv2.INTER_LINEAR); g2 = cv2.remap(glow2, CC, RR, cv2.INTER_LINEAR)
    osrc = src.astype(np.float32).mean(2, keepdims=True)
    ocean = OCEAN * (0.82 + 0.35 * (osrc / 255)) + g1[..., None] * np.array([22, 42, 56], np.float32) + g2[..., None] * np.array([10, 22, 26], np.float32)
    ocean[~valid] = OCEAN * 0.9
    a = (m[i:i1].astype(np.float32) / 255)[..., None] * valid[..., None]
    res[i:i1] = np.clip(land * a + ocean * (1 - a), 0, 255).astype(np.uint8)
    print(i, end=' ', flush=True)
del ne
cv2.imwrite(f'{OUT}/tex_near.jpg', res[:, :, ::-1], [cv2.IMWRITE_JPEG_QUALITY, 90])
mid = cv2.resize(res, (w // 2, h // 2), interpolation=cv2.INTER_AREA)
cv2.imwrite(f'{OUT}/tex_mid.jpg', mid[:, :, ::-1], [cv2.IMWRITE_JPEG_QUALITY, 92])
far = cv2.resize(mid, (w // 4, h // 4), interpolation=cv2.INTER_AREA)
cv2.imwrite(f'{OUT}/tex_far.jpg', far[:, :, ::-1], [cv2.IMWRITE_JPEG_QUALITY, 94])
print('\n', res.shape)
