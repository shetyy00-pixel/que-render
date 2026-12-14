# Mapa de fondo en proyección acimutal polar sur (Lambert equivalente) con el relieve de Natural Earth.
import json, pickle, numpy as np, cv2, sys
sys.path.insert(0, '/home/claude/geoloco_ant/tools')
from common import *
from shapely.geometry import shape
R = 6371.0072
NE1 = np.load('/home/claude/geo/dl/ne1.npy', mmap_mode='r')
GJ = json.load(open('/home/claude/geo/dl/ne10_gh.geojson'))
HH, WW = NE1.shape[:2]
# máscara de tierra (sin la Antártida) en lon/lat a la resolución del ráster
mask = np.zeros((HH, WW), np.uint8)
def rings(g):
    ps = [g] if g.geom_type == 'Polygon' else list(g.geoms)
    for p in ps:
        yield np.asarray(p.exterior.coords), [np.asarray(i.coords) for i in p.interiors]
for f in GJ['features']:
    if f['properties']['ADM0_A3'] == 'ATA': continue
    g = shape(f['geometry'])
    for ext, ints in rings(g):
        pts = np.c_[(ext[:, 0] + 180) / 360 * WW, (90 - ext[:, 1]) / 180 * HH]
        cv2.fillPoly(mask, [np.round(pts * 8).astype(np.int32)], 255, cv2.LINE_AA, shift=3)
        for it in ints:
            pts = np.c_[(it[:, 0] + 180) / 360 * WW, (90 - it[:, 1]) / 180 * HH]
            cv2.fillPoly(mask, [np.round(pts * 8).astype(np.int32)], 0, cv2.LINE_AA, shift=3)
print('máscara lista')

SAT, VAL = 1.55, 0.86
def grade(rgb):
    # tonos algo más apagados que el relieve original para que las banderas destaquen
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV).astype(np.float32)
    hsv[..., 1] *= SAT
    hsv[..., 2] = hsv[..., 2] * VAL
    out = cv2.cvtColor(np.clip(hsv, 0, 255).astype(np.uint8), cv2.COLOR_HSV2RGB)
    return out

def build(half, kmpx, scale_ant=1.0, only_ant=False):
    n = int(round(2 * half / kmpx))
    xs = (np.arange(n) + 0.5) * kmpx - half
    X, Y = np.meshgrid(xs, -xs)
    X = X / scale_ant; Y = Y / scale_ant
    rho = np.sqrt(X * X + Y * Y)
    inside = rho < 2 * R * 0.9999
    c = 2 * np.arcsin(np.clip(rho / (2 * R), 0, 1))
    lat = np.degrees(c) - 90
    lon = np.degrees(np.arctan2(X, Y))
    mx = ((lon + 180) / 360 * WW - 0.5).astype(np.float32)
    my = ((90 - lat) / 180 * HH - 0.5).astype(np.float32)
    # el ráster se reduce primero si el píxel de salida es mucho mayor que el de origen
    img = np.empty((n, n, 3), np.uint8); m = np.empty((n, n), np.uint8)
    step = 1024
    for i in range(0, n, step):
        img[i:i + step] = cv2.remap(np.asarray(NE1), mx[i:i + step], my[i:i + step], cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
        m[i:i + step] = cv2.remap(mask, mx[i:i + step], my[i:i + step], cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    return img, m, inside, rho

OCEAN_C = np.array([22, 62, 104], np.float32)   # centro (claro)
OCEAN_E = np.array([12, 38, 68], np.float32)    # bordes

def compose(half, kmpx, name):
    img, m, inside, rho = build(half, kmpx)
    land = grade(img)
    n = img.shape[0]
    t = np.clip(rho / 9000.0, 0, 1)[..., None]
    ocean = OCEAN_C * (1 - t) + OCEAN_E * t
    # brillo suave junto a las costas
    mm = m.astype(np.float32) / 255
    k = int(60 / kmpx) | 1
    glow = cv2.GaussianBlur(mm, (0, 0), 40 / kmpx)
    ocean = ocean + glow[..., None] * np.array([28, 40, 48], np.float32)
    a = mm[..., None]
    out = land.astype(np.float32) * a + ocean * (1 - a)
    out[~inside] = OCEAN_E
    out = np.clip(out, 0, 255).astype(np.uint8)
    cv2.imwrite(f'{ROOT}/data/{name}.png', out[:, :, ::-1], [cv2.IMWRITE_PNG_COMPRESSION, 6])
    print(name, out.shape)

compose(8000, 3.2, 'fondo_cerca')
compose(13000, 8.0, 'fondo_lejos')
# textura de hielo para la Antártida (forma escalada al área oficial)
f = geo()['ant_scale']
img, m, inside, rho = build(3400, 2.0, scale_ant=f)
n = img.shape[0]
msk = np.zeros((n, n), np.uint8)
A = geo()['ant_s']
for p in ([A] if A.geom_type == 'Polygon' else list(A.geoms)):
    a = np.asarray(p.exterior.coords)
    pts = np.c_[(a[:, 0] + 3400) / 2.0, (3400 - a[:, 1]) / 2.0]
    cv2.fillPoly(msk, [np.round(pts * 8).astype(np.int32)], 255, cv2.LINE_AA, shift=3)
dist = cv2.distanceTransform((msk > 127).astype(np.uint8), cv2.DIST_L2, 5) * 2.0   # km a la costa
t = np.clip(dist / 420.0, 0, 1)[..., None] ** 0.7
lum = img.astype(np.float32).mean(axis=2, keepdims=True)
detail = (lum - cv2.GaussianBlur(lum, (0, 0), 25)[..., None]) * 1.8
c_coast = np.array([150, 190, 230], np.float32); c_in = np.array([238, 245, 252], np.float32)
tex = c_coast * (1 - t) + c_in * t + detail
tex = np.clip(tex, 0, 255).astype(np.uint8)
tex = np.dstack([tex, msk])
cv2.imwrite(f'{ROOT}/data/hielo.png', cv2.cvtColor(tex, cv2.COLOR_RGBA2BGRA))
print('hielo', tex.shape)
# fronteras terrestres (líneas) proyectadas
BL = json.load(open('/home/claude/geo/dl/bl.geojson'))
def laea(lon, lat):
    lon = np.radians(lon); lat = np.radians(lat)
    k = np.sqrt(2 / (1 - np.sin(lat)))
    return R * k * np.cos(lat) * np.sin(lon), R * k * np.cos(lat) * np.cos(lon)
lines = []
for ft in BL['features']:
    g = shape(ft['geometry'])
    gs = [g] if g.geom_type == 'LineString' else list(g.geoms)
    for l in gs:
        a = np.asarray(l.coords)
        if a[:, 1].min() > 30: continue
        x, y = laea(a[:, 0], a[:, 1])
        lines.append(np.c_[x, y].astype(np.float32))
pickle.dump(lines, open(f'{ROOT}/data/fronteras.pkl', 'wb'))
print('fronteras', len(lines))
