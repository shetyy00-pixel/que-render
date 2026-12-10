import sys, json, math
import numpy as np
from PIL import Image, ImageDraw
import shapefile
from scipy import ndimage

Image.MAX_IMAGE_PIXELS = None
SRC = '/home/user/data/hyp/HYP_HR_SR_OB_DR.tif'
NE = '/home/user/data/ne/'
OUT = sys.argv[1]
W, H = 15360, 8640          # 16K master, 16:9
LAT_TOP, LAT_BOT = 85.0, -60.0

print('load'); src = np.asarray(Image.open(SRC).convert('RGB'))
SH, SW = src.shape[:2]

def rings(path):
    r = shapefile.Reader(path)
    for s in r.iterShapes():
        pts = s.points; parts = list(s.parts) + [len(pts)]
        for i in range(len(parts) - 1):
            yield pts[parts[i]:parts[i + 1]]

def area(ring):
    a = 0
    for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]): a += x1 * y2 - x2 * y1
    return a / 2

def rasterize(paths, w, h):
    im = Image.new('L', (w, h), 0); d = ImageDraw.Draw(im)
    outer, holes = [], []
    for p in paths:
        for rg in rings(p):
            (outer if area(rg) < 0 else holes).append(rg)  # shapefile: outer rings clockwise
    for lst, v in ((outer, 255), (holes, 0)):
        for rg in lst:
            d.polygon([((x + 180) / 360 * w, (90 - y) / 180 * h) for x, y in rg], fill=v)
    return np.asarray(im)

print('mask')
land = rasterize([NE + 'ne_10m_land/ne_10m_land.shp', NE + 'ne_10m_minor_islands/ne_10m_minor_islands.shp'], SW, SH)
lakes = rasterize([NE + 'ne_10m_lakes/ne_10m_lakes.shp'], SW, SH)
land = np.where(lakes > 0, 0, land)

# ---- colour work in equirectangular, by strips ----
def lerp_stops(t, stops):
    t = np.clip(t, 0, 1)
    xs = [s[0] for s in stops]
    return np.stack([np.interp(t, xs, [s[1][c] for s in stops]) for c in range(3)], -1)

OCEAN = [(0.0, (0, 116, 188)), (0.3, (0, 148, 206)), (0.55, (6, 168, 216)),
         (0.8, (38, 198, 230)), (1.0, (96, 224, 240))]

def rgb2hsv(a):
    mx = a.max(-1); mn = a.min(-1); d = mx - mn + 1e-9
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    h = np.where(mx == r, (g - b) / d % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    return h, np.where(mx > 0, (mx - mn) / (mx + 1e-9), 0), mx

def hsv2rgb(h, s, v):
    h = (h % 360) / 60; i = np.floor(h); f = h - i
    p = v * (1 - s); q = v * (1 - s * f); t = v * (1 - s * (1 - f))
    i = i.astype(int) % 6
    r = np.choose(i, [v, q, p, p, t, v]); g = np.choose(i, [t, v, v, q, p, p]); b = np.choose(i, [p, p, t, v, v, q])
    return np.stack([r, g, b], -1)

HX = [0, 40, 70, 100, 145, 160, 185, 240, 360]
HY = [0, 36, 62, 85, 122, 120, 114, 200, 360]
def land_color(a):
    h, s, v = rgb2hsv(a)
    h2 = np.interp(h, HX, HY)
    w = np.clip((h2 - 60) / 40, 0, 1)
    ice = np.clip((s - 0.04) / 0.08, 0, 1)          # keep ice / snow / bare rock neutral
    s2 = np.minimum(s * (1 + (1.0 + 0.5 * w) * ice), 0.34 + 0.28 * w)
    h2 = np.where(w < 1, h2 + (1 - w) * 4, h2)        # deserts slightly more yellow
    v2 = np.clip(v * (1.07 - 0.13 * w), 0, 1)
    snow = np.clip((v - 0.80) / 0.08, 0, 1) * (h > 150) * (h < 260)   # ice sheets (Greenland)
    s2 = s2 * (1 - snow) + 0.05 * snow
    h2 = h2 * (1 - snow) + 210 * snow
    v2 = np.clip(v2 + 0.05 * snow, 0, 1)
    wet = (a[..., 2] > a[..., 1] + 0.02) & (s > 0.12)          # HYP water inside NE land polygons
    h2 = np.where(wet, 100, h2); s2 = np.where(wet, 0.12, s2); v2 = np.where(wet, np.clip(v * 0.95, 0, 0.85), v2)
    return hsv2rgb(h2, s2, v2)
out = np.empty_like(src)
water_l = None
# luminance stats on water
samp = src[::8, ::8].astype(np.float32); m = land[::8, ::8] == 0
lum = (samp[..., 0] * .3 + samp[..., 1] * .59 + samp[..., 2] * .11)[m]
lo, hi = np.percentile(lum, 1), np.percentile(lum, 99.7)
print('water lum', lo, hi)
for y0 in range(0, SH, 900):
    a = src[y0:y0 + 900].astype(np.float32) / 255
    lm = land[y0:y0 + 900] > 127
    L = a[..., 0] * .3 + a[..., 1] * .59 + a[..., 2] * .11
    t = (L * 255 - lo) / (hi - lo)
    t = np.clip(t, 0, 1) ** 1.15
    sea = lerp_stops(t, OCEAN) / 255
    # land: boost saturation + contrast
    g = L[..., None]
    sat = land_color(a)
    res = np.where(lm[..., None], sat, sea)
    out[y0:y0 + 900] = (res * 255 + .5).astype(np.uint8)
del src
np.save('/home/user/data/eq_rgb.npy', out); np.save('/home/user/data/eq_land.npy', land)

# ---- reprojection to stretched Miller (lon linear, lat Miller) ----
def miller(lat): return 1.25 * np.log(np.tan(np.pi / 4 + 0.4 * np.radians(lat)))
def imiller(y): return np.degrees(2.5 * np.arctan(np.exp(0.8 * y)) - 0.625 * np.pi)
yt, yb = miller(LAT_TOP), miller(LAT_BOT)
rows = imiller(yt - (np.arange(H) + .5) / H * (yt - yb))
srow = (90 - rows) / 180 * SH - .5

def reproj(arr, resample):
    im = Image.fromarray(arr)
    im = im.resize((W, SH), resample)
    a = np.asarray(im).astype(np.float32)
    r0 = np.floor(srow).astype(int); f = (srow - r0).astype(np.float32)
    r0 = np.clip(r0, 0, SH - 1); r1 = np.clip(r0 + 1, 0, SH - 1)
    if a.ndim == 3: f = f[:, None, None]
    else: f = f[:, None]
    return a[r0] * (1 - f) + a[r1] * f

print('reproject')
img = reproj(out, Image.LANCZOS); del out
mk = reproj(land, Image.BILINEAR) > 127
# coastline: thin dark line on the land edge
edge = mk & ~ndimage.binary_erosion(mk, iterations=2)
halo = ndimage.binary_dilation(mk, iterations=3) & ~mk
img[edge] = img[edge] * 0.35 + np.array([22, 60, 52]) * 0.65
img[halo] = img[halo] * 0.82 + np.array([150, 235, 245]) * 0.18
img = np.clip(img, 0, 255).astype(np.uint8)
Image.fromarray(img).save(OUT + '/mapa_mundi_16K_15360x8640.jpg', quality=93, optimize=True)
Image.fromarray(img).resize((7680, 4320), Image.LANCZOS).save(OUT + '/mapa_mundi_8K_7680x4320.png', optimize=False)
Image.fromarray(img).resize((7680, 4320), Image.LANCZOS).save(OUT + '/mapa_mundi_8K_7680x4320.jpg', quality=94)
Image.fromarray(img).resize((1920, 1080), Image.LANCZOS).save(OUT + '/preview_1080.jpg', quality=90)
json.dump({'projection': 'Miller (lon lineal), estirado a 16:9', 'lon_left': -180, 'lon_right': 180,
           'lat_top': LAT_TOP, 'lat_bottom': LAT_BOT,
           'x': '(lon+180)/360*W',
           'y': '(M(lat_top)-M(lat))/(M(lat_top)-M(lat_bottom))*H, M(lat)=1.25*ln(tan(pi/4+0.4*lat_rad))'},
          open(OUT + '/proyeccion.json', 'w'), indent=1, ensure_ascii=False)
print('done')
