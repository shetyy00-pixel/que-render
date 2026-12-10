# Reproyecta el mapa de relieve (equirectangular, de make_map.py) a la proyección Natural Earth I
# del motor NumMap (x = X*1000+2736, y = -Y*1000+1340) y lo corta en teselas por nivel de zoom.
#   L0: 1 px por unidad de mapa (imagen única)   L1: 2 px/unidad   L2: 4 px/unidad (teselas 1024)
import sys, os, json, math
import numpy as np
from PIL import Image
from scipy import ndimage

Image.MAX_IMAGE_PIXELS = None
OUT = sys.argv[1]
X0, X1, Y0, Y1 = -420, 5892, -300, 2980          # caja del mundo en unidades del mapa
PPU = 4                                       # px por unidad en el nivel máximo
TILE = 1024
BG = np.array([0, 96, 170], np.float32)       # fuera del globo

rgb = np.load('/home/user/data/eq_rgb.npy', mmap_mode='r')
land = np.load('/home/user/data/eq_land.npy', mmap_mode='r')
SH, SW = land.shape

def Yf(p):
    p2 = p * p; p4 = p2 * p2
    return p * (1.007226 + 0.015085 * p2 - 0.044475 * p4 * p2 + 0.028874 * p4 * p4 - 0.005916 * p4 * p4 * p2)
def Xf(p):
    p2 = p * p; p4 = p2 * p2
    return 0.8707 - 0.131979 * p2 - 0.013791 * p4 + 0.003971 * p4 * p4 * p2 - 0.001529 * p4 * p4 * p4
pt = np.linspace(-np.pi / 2, np.pi / 2, 200001); yt = Yf(pt)

W, H = (X1 - X0) * PPU, (Y1 - Y0) * PPU
print('L2 size', W, H)
img = np.empty((H, W, 3), np.uint8)
msk = np.zeros((H, W), bool)
xs = X0 + (np.arange(W) + .5) / PPU
for r0 in range(0, H, 512):
    r1 = min(H, r0 + 512)
    ys = Y0 + (np.arange(r0, r1) + .5) / PPU
    Yv = -(ys - 1340) / 1000
    inside_y = (Yv <= yt[-1]) & (Yv >= yt[0])
    lat = np.interp(np.clip(Yv, yt[0], yt[-1]), yt, pt)
    lon = ((xs[None, :] - 2736) / 1000) / Xf(lat)[:, None]
    ok = inside_y[:, None] & (np.abs(lon) <= np.pi)
    sr = np.broadcast_to(((np.pi / 2 - lat) / np.pi * SH - .5)[:, None], lon.shape)
    lonw = (lon + np.pi) % (2 * np.pi) - np.pi                 # fuera del óvalo: océano envuelto
    sc = (lonw + np.pi) / (2 * np.pi) * SW - .5
    sc = np.clip(sc, 0, SW - 1); srr = np.clip(sr, 0, SH - 1)
    rmin, rmax = int(srr.min()), min(SH, int(srr.max()) + 2)
    blk = np.asarray(rgb[rmin:rmax]); lb = np.asarray(land[rmin:rmax])
    co = [srr - rmin, sc]
    out = np.stack([ndimage.map_coordinates(blk[..., c], co, order=1, mode='nearest') for c in range(3)], -1).astype(np.float32)
    m = ndimage.map_coordinates(lb, co, order=1, mode='nearest') > 127
    # fuera del globo: el océano continúa (sin tierras repetidas) y se oscurece poco a poco
    dy = np.maximum(np.maximum(yt[0] - Yv, Yv - yt[-1]), 0) * 1000          # unidades fuera de los polos
    far = np.maximum(np.clip((np.abs(lon) - np.pi) / 0.35, 0, 1), np.clip(dy / 120, 0, 1)[:, None])[..., None] ** 0.7
    out = np.where((~ok & m)[..., None], np.array([0, 118, 190], np.float32), out)
    out = np.where((~ok)[..., None], out * (1 - far) + BG * far, out)
    img[r0:r1] = np.clip(out, 0, 255).astype(np.uint8)
    msk[r0:r1] = m & ok
    print('rows', r1, '/', H, flush=True)

print('coast')
# halo claro en el agua junto a la costa + borde fino oscuro en la costa
for r0 in range(0, H, 2048):
    a0, a1 = max(0, r0 - 64), min(H, r0 + 2048 + 64)
    m = msk[a0:a1]
    halo = ndimage.distance_transform_edt(~m)
    hb = np.clip(1 - (halo - 1) / 22, 0, 1) * (~m)
    edge = m & ~ndimage.binary_erosion(m, iterations=2)
    s0, s1 = r0 - a0, r0 - a0 + min(2048, H - r0)
    blk = img[r0:r0 + (s1 - s0)].astype(np.float32)
    hb = hb[s0:s1, :, None] ** 1.6 * 0.22
    blk = blk * (1 - hb) + np.array([150, 235, 245], np.float32) * hb
    e = edge[s0:s1]
    blk[e] = blk[e] * 0.45 + np.array([22, 60, 52], np.float32) * 0.55
    img[r0:r0 + (s1 - s0)] = np.clip(blk, 0, 255).astype(np.uint8)

os.makedirs(OUT, exist_ok=True)
L2 = Image.fromarray(img); del img, msk
L1 = L2.resize((W // 2, H // 2), Image.LANCZOS)
L0 = L2.resize((W // 4, H // 4), Image.LANCZOS)
L0.save(f'{OUT}/world.jpg', quality=90)
L0.resize((W // 16, H // 16), Image.LANCZOS).save(f'{OUT}/preview.jpg', quality=88)
for lv, im in ((1, L1), (2, L2)):
    d = f'{OUT}/{lv}'; os.makedirs(d, exist_ok=True)
    nx, ny = math.ceil(im.width / TILE), math.ceil(im.height / TILE)
    for ty in range(ny):
        for tx in range(nx):
            t = im.crop((tx * TILE, ty * TILE, min(im.width, (tx + 1) * TILE), min(im.height, (ty + 1) * TILE)))
            t.save(f'{d}/{tx}_{ty}.jpg', quality=86)
    print('level', lv, nx, ny)
json.dump({'x0': X0, 'y0': Y0, 'x1': X1, 'y1': Y1, 'tile': TILE, 'levels': {'0': 1, '1': 2, '2': 4},
           'bg': '#0060aa', 'proj': 'Natural Earth I, x=X*1000+2736, y=-Y*1000+1340 (igual que mcd/geo.py)'},
          open(f'{OUT}/meta.json', 'w'), indent=1)
print('done')
