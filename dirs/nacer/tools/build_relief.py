# World relief texture (Natural Earth I, shaded relief + land cover) in Equal Earth -> data/relief.jpg
import json, math, numpy as np, cv2
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
ROOT = '/home/claude/nacer'
A1, A2, A3, A4 = 1.340264, -0.081106, 0.000893, 0.003796; M = math.sqrt(3) / 2
XM = math.pi / (M * A1); YM = 1.3173627
TW = 9216; S = TW / (2 * XM); TH = int(math.ceil(2 * YM * S))
print('texture', TW, TH, 'px/unit', S)
NE = cv2.imread('/home/claude/geo/ne1.jpg', cv2.IMREAD_COLOR)[:, :, ::-1].copy()
HH, WW = NE.shape[:2]
def inv(x, y):
    p = y.copy()
    for _ in range(8):
        p2 = p * p; p6 = p2 * p2 * p2
        f = p * (A1 + A2 * p2 + p6 * (A3 + A4 * p2)) - y
        fp = A1 + 3 * A2 * p2 + p6 * (7 * A3 + 9 * A4 * p2)
        p -= f / fp
    p2 = p * p; p6 = p2 * p2 * p2
    lon = x * M * (A1 + 3 * A2 * p2 + p6 * (7 * A3 + 9 * A4 * p2)) / np.cos(p)
    lat = np.arcsin(np.clip(np.sin(p) / M, -1, 1))
    return np.degrees(lon), np.degrees(lat)
img = np.zeros((TH, TW, 3), np.uint8)
xs = (np.arange(TW) + 0.5) / S - XM
for r0 in range(0, TH, 512):
    r1 = min(TH, r0 + 512)
    ys = YM - (np.arange(r0, r1) + 0.5) / S
    X, Y = np.meshgrid(xs, ys)
    lon, lat = inv(X, Y)
    mx = ((lon + 180) / 360 * WW - 0.5).astype(np.float32); my = ((90 - lat) / 180 * HH - 0.5).astype(np.float32)
    img[r0:r1] = cv2.remap(NE, mx, my, cv2.INTER_AREA if False else cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
del NE
# land mask from the same outlines as the map
def ee(lon, lat):
    lon = np.radians(lon); lat = np.radians(lat)
    p = np.arcsin(M * np.sin(lat)); p2 = p * p; p6 = p2 * p2 * p2
    x = lon * np.cos(p) / (M * (A1 + 3 * A2 * p2 + p6 * (7 * A3 + 9 * A4 * p2)))
    y = p * (A1 + A2 * p2 + p6 * (A3 + A4 * p2)); return x, y
mask = np.zeros((TH, TW), np.uint8)
for f in json.load(open(f'{ROOT}/data/world.json'))['features']:
    g = f['geometry']; cs = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
    for poly in cs:
        for k, ring in enumerate(poly):
            a = np.asarray(ring, np.float64); x, y = ee(a[:, 0], np.clip(a[:, 1], -89.9, 89.9))
            pts = np.c_[(x + XM) * S, (YM - y) * S]
            cv2.fillPoly(mask, [np.round(pts * 8).astype(np.int32)], 255 if k == 0 else 0, cv2.LINE_AA, shift=3)
# grade like the Antarctica video
hsv = cv2.cvtColor(img, cv2.COLOR_RGB2HSV).astype(np.float32)
hsv[..., 1] *= 1.55; hsv[..., 2] *= 0.86
land = cv2.cvtColor(np.clip(hsv, 0, 255).astype(np.uint8), cv2.COLOR_HSV2RGB).astype(np.float32)
mm = mask.astype(np.float32) / 255
ocean = np.empty((TH, TW, 3), np.float32); ocean[:] = (22, 62, 104)
km = S / 6371.0
glow = cv2.GaussianBlur(mm, (0, 0), 40 * km)
ocean += glow[..., None] * np.array([28, 40, 48], np.float32)
# outside the world outline
X, Y = np.meshgrid(xs, YM - (np.arange(TH) + 0.5) / S)
out = land * mm[..., None] + ocean * (1 - mm[..., None])
out = np.clip(out, 0, 255).astype(np.uint8)
cv2.imwrite(f'{ROOT}/data/relief.jpg', out[:, :, ::-1], [cv2.IMWRITE_JPEG_QUALITY, 92])
print('ok')
