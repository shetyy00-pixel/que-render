# Render: "What were the odds of being born in your country?" (GeoLoco)
#   python3 render.py video OUT.mp4 t0 t1
#   python3 render.py still T OUT.png
#   python3 render.py sheet t0 t1 step OUT.jpg
import sys, os, json, math, subprocess, functools, hashlib
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
from shapely.geometry import Polygon, MultiPolygon

ROOT = '/home/claude/nacer'
DATA = f'{ROOT}/data'
W, H, FPS = 1920, 1080, 60
TL = json.load(open(f'{ROOT}/out/timeline.json'))
WORLD = TL['world']
BIRTHS = TL['births']; LIGHT = TL['light']; NAMES = TL['names']

# ------------------------------------------------------------------ helpers
def clamp(x, a=0.0, b=1.0): return a if x < a else (b if x > b else x)
def ease_io(x):
    x = clamp(x); return 4*x*x*x if x < .5 else 1 - (-2*x + 2)**3 / 2
def ease_out(x):
    x = clamp(x); return 1 - (1 - x)**3
def ease_back(x, s=1.70158):
    x = clamp(x); x -= 1; return x*x*((s+1)*x + s) + 1
def hsh(s):
    return int(hashlib.md5(s.encode()).hexdigest()[:8], 16)
def fmt_int(n): return f'{int(round(n)):,}'

# ------------------------------------------------------------------ projection (Equal Earth)
A1, A2, A3, A4 = 1.340264, -0.081106, 0.000893, 0.003796
M_ = math.sqrt(3) / 2
def ee(lon, lat):
    lon = np.radians(np.asarray(lon, np.float64)); lat = np.radians(np.asarray(lat, np.float64))
    p = np.arcsin(M_ * np.sin(lat)); p2 = p * p; p6 = p2 * p2 * p2
    x = lon * np.cos(p) / (M_ * (A1 + 3 * A2 * p2 + p6 * (7 * A3 + 9 * A4 * p2)))
    y = p * (A1 + A2 * p2 + p6 * (A3 + A4 * p2))
    return x, y

# ------------------------------------------------------------------ geometry
CJ = {e['iso']: e for e in json.load(open(f'{DATA}/countries.json'))}
FLAG2 = {k: v['iso2'].lower() for k, v in CJ.items()}
FLAG2.update({'HKG': 'hk', 'GRL': 'gl', 'NIU': 'nu', 'FLK': 'fk', 'TKL': 'tk', 'SDS': 'ss', 'PSX': 'ps', 'SOL': 'so', 'ALD': 'fi'})
EXTRA_PTS = {'TKL': (-171.85, -9.2)}

class C: pass
COUNTRIES = {}
_wj = json.load(open(f'{DATA}/world.json'))
for f in _wj['features']:
    iso = f['properties']['id']
    if iso == 'ATA': continue
    g = f['geometry']; cs = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
    parts = []
    for poly in cs:
        rings = []
        for ring in poly:
            a = np.asarray(ring, np.float64)
            x, y = ee(a[:, 0], a[:, 1]); rings.append(np.c_[x, y])
        parts.append(rings)
    c = C(); c.iso = iso; c.parts = parts
    allp = np.vstack([r for p in parts for r in p])
    c.bbox = (allp[:, 0].min(), allp[:, 1].min(), allp[:, 0].max(), allp[:, 1].max())
    shp = [Polygon(p[0], p[1:]).buffer(0) for p in parts]
    areas = [s.area for s in shp]
    c.area = sum(areas)
    big = int(np.argmax(areas)); c.big = big
    bp = shp[big]
    rp = bp.representative_point(); ce = bp.centroid
    c.eye = (ce.x, ce.y) if bp.buffer(-0.002).contains(ce) else (rp.x, rp.y)
    pb = [np.asarray(p[0]) for p in parts]
    c.pbox = [(q[:, 0].min(), q[:, 1].min(), q[:, 0].max(), q[:, 1].max()) for q in pb]
    c.parea = areas
    COUNTRIES[iso] = c
for iso, (lo, la) in EXTRA_PTS.items():
    x, y = ee(lo, la); c = C(); c.iso = iso; c.parts = []; c.bbox = (x, y, x, y); c.area = 0; c.eye = (float(x), float(y))
    c.pbox = []; c.parea = []; c.big = 0
    COUNTRIES[iso] = c

REG = {}
for iso, e in CJ.items():
    r = e['region']; s = e.get('sub', '')
    REG.setdefault(r, []).append(iso)
    if s in ('South America', 'Central America', 'Caribbean') or iso == 'MEX': REG.setdefault('LatAm', []).append(iso)
REG['Europe'] = [i for i in REG.get('Europe', [])]
REGION_BOX = {'Europe': (-25, 34, 45, 71), 'LatAm': (-118, -56, -34, 32), 'Africa': (-20, -36, 52, 38),
              'Asia': (25, -10, 150, 60), 'World': (-180, -60, 180, 84)}
def region_bbox(r):
    lo0, la0, lo1, la1 = REGION_BOX[r]
    xs, ys = ee(np.linspace(lo0, lo1, 20)[:, None].repeat(20, 1).ravel(), np.linspace(la0, la1, 20)[None, :].repeat(20, 0).ravel())
    return (xs.min(), ys.min(), xs.max(), ys.max())

# ------------------------------------------------------------------ resources
FONT_T = f'{DATA}/fonts/LilitaOne-Regular.ttf'; FONT_B = f'{DATA}/fonts/Nunito.ttf'
@functools.lru_cache(None)
def fnt(kind, size):
    if kind == 'T': return ImageFont.truetype(FONT_T, size)
    f = ImageFont.truetype(FONT_B, size)
    try: f.set_variation_by_axes([900 if kind == 'B' else 700])
    except Exception: pass
    return f

@functools.lru_cache(None)
def flag(iso2):
    fn = f'{DATA}/flags/{iso2}.png'
    if not os.path.exists(fn): return None
    return cv2.cvtColor(cv2.imread(fn, cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB)

@functools.lru_cache(None)
def flag_palette(iso2):
    f = flag(iso2)
    if f is None: return [(240, 200, 80), (255, 255, 255)]
    q = (f[::6, ::6].reshape(-1, 3) // 32).astype(np.int32)
    keys, cnt = np.unique(q[:, 0] * 64 + q[:, 1] * 8 + q[:, 2], return_counts=True)
    order = np.argsort(-cnt)[:4]
    out = []
    for k in order:
        m = (q[:, 0] * 64 + q[:, 1] * 8 + q[:, 2]) == keys[k]
        out.append(tuple(int(v) for v in f[::6, ::6].reshape(-1, 3)[m].mean(0)))
    return out

def fill_color(iso):
    f2 = FLAG2.get(iso)
    if f2 and flag(f2) is not None: return flag_palette(f2)[0]
    h = hsh(iso)
    return (200 + h % 40, 170 + (h >> 4) % 50, 150 + (h >> 8) % 60)

GLOBE = np.asarray(Image.open(f'{DATA}/globe.png').convert('RGBA'))

# ------------------------------------------------------------------ colours / style (shared GeoLoco UI spec)
INK = (17, 22, 34); WHITE = (255, 255, 255); BLUE = (38, 120, 226); YEL = (255, 203, 46); RED = (232, 57, 70)
GREEN = (46, 184, 92); ORANGE = (246, 146, 35); PURPLE = (140, 90, 220); SKY = (79, 163, 224)
LAND = (243, 233, 210); EDGE = (40, 48, 44)
_bg = np.zeros((H, W, 3), np.float32)
_g = np.linspace(0, 1, H)[:, None]
_bg[:] = (np.array([79, 163, 224]) * (1 - _g) + np.array([107, 184, 236]) * _g)[:, None, :].reshape(H, 1, 3)
BG = _bg.astype(np.uint8)
# world relief texture (channel identity, as in the Antarctica video)
_XM = math.pi / (M_ * A1); _YM = 1.3173627
_rel = cv2.imread(f'{DATA}/relief.jpg', cv2.IMREAD_COLOR)[:, :, ::-1].copy()
_TS = _rel.shape[1] / (2 * _XM)
RELIEF = [(1, _rel)]
for k in (2, 4, 8):
    prev = RELIEF[-1][1]
    RELIEF.append((k, cv2.resize(prev, (prev.shape[1] // 2, prev.shape[0] // 2), interpolation=cv2.INTER_AREA)))
OCEAN_EDGE = (12, 38, 68)
_yy, _xx = np.mgrid[0:H, 0:W].astype(np.float32)
_r = np.sqrt(((_xx - W / 2) / (W / 2)) ** 2 + ((_yy - H / 2) / (H / 2)) ** 2)
VIG = np.clip(1.08 - 0.28 * _r ** 2, 0.62, 1.0)[..., None].astype(np.float32)
del _yy, _xx, _r

def relief_bg(cam):
    cx, cy, s = cam
    ratio = _TS / s
    lvl = 0
    for j, (k, _) in enumerate(RELIEF):
        if ratio / k >= 0.9: lvl = j
    k, tex = RELIEF[lvl]
    S = _TS / k
    a = S / s
    bx = (cx + _XM - W / (2 * s)) * S; by = (_YM - cy - H / (2 * s)) * S
    Mx = np.array([[a, 0, bx], [0, a, by]], np.float32)
    return cv2.warpAffine(tex, Mx, (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP,
                          borderMode=cv2.BORDER_CONSTANT, borderValue=OCEAN_EDGE)

# ------------------------------------------------------------------ timeline lookups
FOCUS = TL['focus']; BEATS = TL['beats']; ROUNDS = TL['rounds']; CLIPS = TL['clips']; LINES = TL['lines']
def last_before(lst, t, key='t'):
    r = None
    for e in lst:
        if e[key] <= t: r = e
        else: break
    return r

def clip_at(t, pad=0.0):
    for c in CLIPS:
        if c['t0'] - pad <= t < c['t1'] + pad: return c
    return None

# ------------------------------------------------------------------ camera
def view_for_bbox(b, fill=0.32, minw=0.30):
    x0, y0, x1, y1 = b
    w = max(x1 - x0, 1e-4); h = max(y1 - y0, 1e-4)
    vw = max(w / fill, h / fill * W / H, minw)
    return ((x0 + x1) / 2, (y0 + y1) / 2 - 0.04 * vw * H / W, vw)

WORLD_VIEW = (0.0, 0.02, 5.75)
def union(bs):
    return (min(b[0] for b in bs), min(b[1] for b in bs), max(b[2] for b in bs), max(b[3] for b in bs))

def focus_view(e):
    isos = e['isos']
    bs = [(COUNTRIES[i].pbox[COUNTRIES[i].big] if COUNTRIES[i].pbox else COUNTRIES[i].bbox) for i in isos if i in COUNTRIES]
    if 'cam' in e: return tuple(e['cam'])
    b = union(bs)
    if isos[0] in ('NIU', 'TKL', 'TUV', 'FLK'): return view_for_bbox(b, 0.02, 1.5)
    if isos[0] in ('SMR', 'MCO', 'VAT', 'MLT', 'LUX', 'HKG'): return view_for_bbox(b, 0.02, 0.33)
    if isos[0] == 'GRL':
        ex, ey = COUNTRIES['GRL'].eye; return (ex - 0.15, ey - 0.12, 2.3)
    if len(isos) > 1 and isos[0] == 'NZL': return view_for_bbox(b, 0.85, 0.3)
    if isos[0] == 'RUS' or isos[0] == 'USA': return view_for_bbox(b, 0.55, 0.3)
    return view_for_bbox(b, 0.36, 0.24)

KEYS = [(0.0, WORLD_VIEW, 1.0)]
for e in FOCUS: KEYS.append((e['t'] - 0.15, focus_view(e), 1.1))
for b in BEATS:
    ty = b['type']
    if ty == 'worldview': KEYS.append((b['t'], WORLD_VIEW, 1.3))
    elif ty == 'region':
        bb = region_bbox(b['region']); KEYS.append((b['t'], view_for_bbox(bb, 0.80, 0.5), 1.2))
    elif ty == 'africacam': KEYS.append((b['t'], view_for_bbox(region_bbox('Africa'), 0.85, 0.5), 1.2))
    elif ty in ('drumroll', 'recap', 'outro'): KEYS.append((b['t'], WORLD_VIEW, 1.2))
    elif ty == 'timemachine': KEYS.append((b['t'], (0.0, 0.05, 5.2), 1.4))
    elif ty == 'niue': KEYS.append((b['t'], view_for_bbox(COUNTRIES['NIU'].bbox, 0.02, 0.9), 1.4))
    elif ty == 'question': KEYS.append((b['t'], (0.7, 0.2, 4.2), 1.3))
KEYS.sort(key=lambda k: k[0])

def camera(t):
    k = 0
    for j, kk in enumerate(KEYS):
        if kk[0] <= t: k = j
    tk, (cx1, cy1, w1), D = KEYS[k]
    if k == 0:
        cx, cy, vw = cx1, cy1, w1; since = t
    else:
        _, (cx0, cy0, w0), _ = KEYS[k - 1]
        # where the previous move had got to
        u = (t - tk) / D
        e = ease_io(u)
        dist = math.hypot(cx1 - cx0, cy1 - cy0)
        arc = min(1.6, dist / max(min(w0, w1), 1e-3) * 0.35) if dist > 0.25 * min(w0, w1) else 0
        cx = cx0 + (cx1 - cx0) * e; cy = cy0 + (cy1 - cy0) * e
        vw = math.exp(math.log(w0) + (math.log(w1) - math.log(w0)) * e) * (1 + arc * math.sin(math.pi * clamp(u)))
        since = max(0, t - tk - D)
        if u < 1:
            # continue the push-in from the previous key smoothly
            prev_since = max(0, tk - KEYS[k - 1][0] - KEYS[k - 1][2])
            vw *= (1 - 0.06 * (1 - math.exp(-prev_since / 5))) * (1 - e) + e
    vw *= 1 - 0.06 * (1 - math.exp(-since / 5))
    cx += 0.004 * vw * math.sin(t * 0.37); cy += 0.003 * vw * math.cos(t * 0.29)
    vh = vw * H / W
    if vw < 2 * _XM: cx = min(max(cx, -_XM + vw / 2), _XM - vw / 2)
    if vh < 2 * _YM: cy = min(max(cy, -_YM + vh / 2), _YM - vh / 2)
    # shake on round cards / impacts
    return cx, cy, W / vw

def w2s(x, y, cam):
    cx, cy, s = cam
    return (np.asarray(x) - cx) * s + W / 2, (cy - np.asarray(y)) * s + H / 2

# ------------------------------------------------------------------ map
def lit_alpha(iso, t):
    lt = LIGHT.get(iso)
    if lt is None or t < lt: return 0.0, 0.0
    u = (t - lt) / 0.45
    return clamp(u * 2.5), ease_back(u, 2.6) if u < 1 else 1.0

def poly_pts(rings, cam, scale=1.0, about=None):
    out = []
    for r in rings:
        x, y = r[:, 0], r[:, 1]
        if scale != 1.0 and about is not None:
            x = about[0] + (x - about[0]) * scale; y = about[1] + (y - about[1]) * scale
        sx, sy = w2s(x, y, cam)
        out.append(np.round(np.c_[sx, sy] * 8).astype(np.int32))
    return out

def in_view(b, cam, margin=40):
    cx, cy, s = cam
    x0, y0 = w2s(b[0], b[3], cam); x1, y1 = w2s(b[2], b[1], cam)
    return x1 > -margin and x0 < W + margin and y1 > -margin and y0 < H + margin, (x0, y0, x1, y1)

def draw_flag_country(frame, c, cam, alpha, scale, iso2):
    about = c.eye
    f = flag(iso2) if iso2 else None
    col = fill_color(c.iso)
    for pi, p in enumerate(c.parts):
        pb = c.pbox[pi]
        if scale != 1.0:
            pb = (about[0] + (pb[0] - about[0]) * scale, about[1] + (pb[1] - about[1]) * scale,
                  about[0] + (pb[2] - about[0]) * scale, about[1] + (pb[3] - about[1]) * scale)
        ok, (x0, y0, x1, y1) = in_view(pb, cam, 4)
        if not ok: continue
        pts = poly_pts(p, cam, scale, about)
        bw, bh = x1 - x0, y1 - y0
        if bw < 2.5 and bh < 2.5:
            cv2.circle(frame, (int((x0 + x1) / 2), int((y0 + y1) / 2)), 2, col, -1, cv2.LINE_AA); continue
        X0, Y0 = max(0, int(math.floor(x0)) - 1), max(0, int(math.floor(y0)) - 1)
        X1, Y1 = min(W, int(math.ceil(x1)) + 2), min(H, int(math.ceil(y1)) + 2)
        if X1 <= X0 or Y1 <= Y0: continue
        m = np.zeros((Y1 - Y0, X1 - X0), np.uint8)
        off = np.array([X0 * 8, Y0 * 8], np.int32)
        cv2.fillPoly(m, [pts[0] - off], 255, cv2.LINE_AA, shift=3)
        if len(pts) > 1: cv2.fillPoly(m, [q - off for q in pts[1:]], 0, cv2.LINE_AA, shift=3)
        reg = frame[Y0:Y1, X0:X1]
        if f is not None and (pi == c.big or c.parea[pi] > 0.15 * c.parea[c.big]) and bw > 6:
            fw, fh = max(2, int(round(bw))), max(2, int(round(bh)))
            # crop the flag to the visible part to keep resize cheap
            ff = cv2.resize(f, (fw, fh), interpolation=cv2.INTER_AREA if fw < 360 else cv2.INTER_LINEAR) if fw * fh < 9e6 else None
            body = np.empty_like(reg)
            if ff is not None:
                ox, oy = int(round(x0)), int(round(y0))
                sx0, sy0 = X0 - ox, Y0 - oy
                sub = ff[max(0, sy0):max(0, sy0) + (Y1 - Y0), max(0, sx0):max(0, sx0) + (X1 - X0)]
                body[:] = col
                dy, dx = max(0, -sy0), max(0, -sx0)
                body[dy:dy + sub.shape[0], dx:dx + sub.shape[1]] = sub[:body.shape[0] - dy, :body.shape[1] - dx]
            else:
                body[:] = col
        else:
            body = np.empty_like(reg); body[:] = col
        a = (m.astype(np.float32) * (alpha / 255.0))[..., None]
        reg[:] = (body * a + reg * (1 - a)).astype(np.uint8)

def blink_amount(t, seed):
    per = 3.0 + (seed % 100) / 40.0
    ph = (t + (seed % 997) / 97.0) % per
    return clamp(1 - abs(ph - 0.08) / 0.08) if ph < 0.16 else 0.0

def eyes(img, x, y, r, look=(0, 0), blink=0.0, wide=1.0, mouth=0.0):
    sc = 8
    gap = r * 1.08; rr = r * wide; hgt = max(0.12, 1 - blink)
    def ell(cx, cy, ax, ay, col, th=-1):
        cv2.ellipse(img, (int(round(cx * sc)), int(round(cy * sc))), (max(1, int(ax * sc)), max(1, int(ay * sc))), 0, 0, 360, col, th, cv2.LINE_AA, shift=3)
    lw = max(1, int(round(r * 0.16)))
    for sx in (-1, 1):
        ex = x + sx * gap
        ell(ex, y, rr + lw * 0.5, rr * 1.12 * hgt + lw * 0.5, (25, 30, 45))
        ell(ex, y, rr - lw * 0.5, (rr * 1.12 - lw * 0.5) * hgt, (255, 255, 255))
        if hgt > 0.35:
            px = ex + look[0] * rr * 0.38; py = y + look[1] * rr * 0.38 * hgt
            ell(px, py, rr * 0.48, rr * 0.48 * min(1, hgt * 1.2), (20, 22, 30))
            ell(px - rr * 0.17, py - rr * 0.2, rr * 0.16, rr * 0.16, (255, 255, 255))
    if r >= 5:
        my = y + rr * 1.6
        if mouth > 0.05:
            ell(x, my, r * 0.45, r * (0.12 + 0.45 * mouth), (60, 20, 30))
            ell(x, my - r * 0.05, r * 0.45 + 1, r * (0.12 + 0.45 * mouth) + 1, (25, 30, 45), max(1, int(r * 0.12)))
        else:
            cv2.ellipse(img, (int(x * sc), int(my * sc)), (int(r * 0.5 * sc), int(r * 0.32 * sc)), 0, 15, 165, (25, 30, 45),
                        max(1, int(r * 0.15)), cv2.LINE_AA, shift=3)
        # blush
        for sx in (-1, 1):
            cx_, cy_ = x + sx * gap * 1.45, y + rr * 1.25
            ov = img[int(cy_ - r * 0.3):int(cy_ + r * 0.3) + 1, int(cx_ - r * 0.45):int(cx_ + r * 0.45) + 1]
            if ov.size: ov[:] = (ov * 0.75 + np.array([255, 120, 130]) * 0.25).astype(np.uint8)

def badge_img(iso2, R):
    sz = 2 * R + 16
    im = Image.new('RGBA', (sz, sz), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    c = sz // 2
    d.ellipse((c - R + 4, c - R + 6, c + R + 4, c + R + 6), fill=(17, 22, 34, 255))
    d.ellipse((c - R - 3, c - R - 3, c + R + 3, c + R + 3), fill=WHITE + (255,), outline=INK + (255,), width=3)
    f = flag(iso2)
    if f is not None:
        fi = Image.fromarray(cv2.resize(f, (2 * R, 2 * R), interpolation=cv2.INTER_AREA)).convert('RGBA')
        m = Image.new('L', (2 * R, 2 * R), 0); ImageDraw.Draw(m).ellipse((0, 0, 2 * R - 1, 2 * R - 1), fill=255)
        fi.putalpha(m); im.alpha_composite(fi, (c - R, c - R))
    a = np.asarray(im).copy()
    return a

@functools.lru_cache(maxsize=64)
def badge_cached(iso2, R): return badge_img(iso2, R)

def blit(dst, rgba, x, y, alpha=1.0, scale=1.0, anchor=(0.5, 0.5)):
    if alpha <= 0.003 or scale <= 0.01: return
    if abs(scale - 1) > 0.002:
        h, w = rgba.shape[:2]
        nw, nh = max(1, int(round(w * scale))), max(1, int(round(h * scale)))
        rgba = cv2.resize(rgba, (nw, nh), interpolation=cv2.INTER_AREA if scale < 1 else cv2.INTER_LINEAR)
    h, w = rgba.shape[:2]
    x0 = int(round(x - anchor[0] * w)); y0 = int(round(y - anchor[1] * h))
    X0, Y0 = max(0, x0), max(0, y0); X1, Y1 = min(W, x0 + w), min(H, y0 + h)
    if X1 <= X0 or Y1 <= Y0: return
    src = rgba[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]
    a = src[..., 3:4].astype(np.float32) * (alpha / 255.0)
    d = dst[Y0:Y1, X0:X1]
    d[:] = (src[..., :3] * a + d * (1 - a)).astype(np.uint8)

# ------------------------------------------------------------------ focus state
def focus_at(t):
    return last_before(FOCUS, t)

def current_featured(t):
    e = focus_at(t)
    return e['isos'] if e else []

PING_PTS = None
def ping_points():
    global PING_PTS
    if PING_PTS is not None: return PING_PTS
    rng = np.random.default_rng(5)
    isos = [k for k in BIRTHS if k in COUNTRIES and BIRTHS[k] > 0 and COUNTRIES[k].parts]
    w = np.array([BIRTHS[k] for k in isos], np.float64); w /= w.sum()
    pts = []
    for k in rng.choice(len(isos), 900, p=w):
        c = COUNTRIES[isos[k]]
        P = Polygon(c.parts[c.big][0]).buffer(0)
        x0, y0, x1, y1 = P.bounds
        for _ in range(30):
            x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
            from shapely.geometry import Point
            if P.contains(Point(x, y)): pts.append((x, y)); break
        else: pts.append(c.eye)
    PING_PTS = np.array(pts)
    return PING_PTS

def draw_pings(frame, t, t0, t1, cam, rate=30):
    pts = ping_points()
    n0 = int(max(0, (t - 1.3 - t0)) * rate); n1 = int((min(t, t1) - t0) * rate)
    for k in range(n0, n1 + 1):
        tb = t0 + k / rate; age = t - tb
        if age < 0 or age > 1.3: continue
        x, y = pts[k % len(pts)]
        sx, sy = w2s(x, y, cam)
        u = age / 1.3
        r = 6 + 44 * ease_out(u)
        a = 1 - u
        col = (255, 255, 255) if k % 3 else (255, 214, 64)
        ov = frame.copy()
        cv2.circle(ov, (int(sx * 8), int(sy * 8)), int(r * 8), col, 5, cv2.LINE_AA, shift=3)
        cv2.circle(ov, (int(sx * 8), int(sy * 8)), int(8 * 8 * (1 - u * 0.5)), col, -1, cv2.LINE_AA, shift=3)
        x0, y0 = int(max(0, sx - r - 4)), int(max(0, sy - r - 4)); x1, y1 = int(min(W, sx + r + 5)), int(min(H, sy + r + 5))
        if x1 > x0 and y1 > y0:
            frame[y0:y1, x0:x1] = (ov[y0:y1, x0:x1] * a + frame[y0:y1, x0:x1] * (1 - a)).astype(np.uint8)

def confetti(frame, t, lt, sx, sy, iso2, n=40, power=1.0):
    age = t - lt
    if age < 0 or age > 1.3: return
    rng = np.random.default_rng(hsh(iso2 + str(lt)) % 2**32)
    pal = flag_palette(iso2) + [(255, 255, 255)]
    for k in range(n):
        ang = rng.uniform(0, 2 * math.pi); sp = rng.uniform(260, 760) * power
        vx, vy = math.cos(ang) * sp, math.sin(ang) * sp - 260 * power
        x = sx + vx * age; y = sy + vy * age + 900 * age * age
        sz = rng.uniform(6, 13); rot = rng.uniform(0, 6) + age * rng.uniform(-9, 9)
        col = pal[k % len(pal)]
        a = clamp(1.6 - age * 1.4)
        c_, s_ = math.cos(rot), math.sin(rot)
        pts = np.array([[-sz, -sz * 0.55], [sz, -sz * 0.55], [sz, sz * 0.55], [-sz, sz * 0.55]])
        pts = pts @ np.array([[c_, s_], [-s_, c_]]) + [x, y]
        if a > 0.5: cv2.fillPoly(frame, [np.round(pts * 8).astype(np.int32)], col, cv2.LINE_AA, shift=3)

def draw_map(t, cam):
    frame = relief_bg(cam)
    cx, cy, s = cam
    lw = 1 if s < 900 else 2
    unl, outl = [], []
    lit_list = []
    for iso, c in COUNTRIES.items():
        if not c.parts: continue
        ok, _ = in_view(c.bbox, cam)
        if not ok: continue
        al, sc = lit_alpha(iso, t)
        pts = None
        if al < 1.0 or sc != 1.0:
            for p in c.parts:
                pts = poly_pts(p, cam); unl.append(pts[0])
                for h in pts[1:]: unl.append(h)
        if al > 0: lit_list.append((LIGHT[iso], iso, al, sc))
        for p in c.parts:
            pts = poly_pts(p, cam); outl.extend(pts)
    # land
    # countries are drawn with their holes on top of land: re-draw holes is unnecessary (neighbours fill them)
    lit_list.sort()
    for lt, iso, al, sc in lit_list:
        draw_flag_country(frame, COUNTRIES[iso], cam, al, sc, FLAG2.get(iso))
    if outl: cv2.polylines(frame, outl, True, EDGE, lw, cv2.LINE_AA, shift=3)
    frame = (frame * VIG).astype(np.uint8)
    return frame

# ------------------------------------------------------------------ UI primitives (shared spec: white card, black 2px outline, hard shadow)
def card(w, h, fill=WHITE, out=INK, r=10, ow=3, sh=(6, 7)):
    im = Image.new('RGBA', (w + sh[0] + 6, h + sh[1] + 6), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((3 + sh[0], 3 + sh[1], 3 + sh[0] + w, 3 + sh[1] + h), r, fill=INK + (255,))
    d.rounded_rectangle((3, 3, 3 + w, 3 + h), r, fill=fill, outline=out, width=ow)
    return im, 3

def text(d, xy, s, font, fill=INK, anchor='la', stroke=0, sfill=INK):
    d.text(xy, s, font=font, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=sfill)
def tw(s, font):
    b = font.getbbox(s); return b[2] - b[0]
def np_rgba(im): return np.asarray(im, dtype=np.uint8).copy()

@functools.lru_cache(None)
def flag_pil(iso2, w, h, r=5):
    f = flag(iso2)
    fr = Image.new('RGBA', (w + 4, h + 4), (0, 0, 0, 0))
    ImageDraw.Draw(fr).rounded_rectangle((0, 0, w + 3, h + 3), r + 2, fill=INK)
    if f is None:
        ImageDraw.Draw(fr).rounded_rectangle((2, 2, w + 1, h + 1), r, fill=(200, 205, 215)); return fr
    fi = Image.fromarray(cv2.resize(f, (w, h), interpolation=cv2.INTER_AREA)).convert('RGBA')
    m = Image.new('L', (w, h), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), r, fill=255)
    fi.putalpha(m); fr.alpha_composite(fi, (2, 2))
    return fr

SPECIAL_FLAGS = {'eu': [(0, 51, 153)], 'na': [(60, 59, 110)], 'la': [(46, 184, 92)]}
def flag_any(iso2, w, h):
    if iso2 in ('eu', 'na', 'la'):
        im = Image.new('RGBA', (w + 4, h + 4), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        col = {'eu': (0, 51, 153), 'na': (60, 90, 170), 'la': (30, 150, 90)}[iso2]
        d.rounded_rectangle((0, 0, w + 3, h + 3), 7, fill=INK); d.rounded_rectangle((2, 2, w + 1, h + 1), 5, fill=col)
        lab = {'eu': 'EU', 'na': 'NA', 'la': 'LA'}[iso2]
        if iso2 == 'eu':
            for k in range(12):
                a = k * math.pi / 6; x = w / 2 + 2 + h * 0.3 * math.cos(a); y = h / 2 + 2 + h * 0.3 * math.sin(a)
                d.ellipse((x - 2.5, y - 2.5, x + 2.5, y + 2.5), fill=(255, 204, 0))
        else:
            d.text((w / 2 + 2, h / 2 + 2), lab, font=fnt('T', int(h * 0.55)), fill=WHITE, anchor='mm')
        return im
    return flag_pil(iso2, w, h)

def round_label(num): return 'FINAL ROUND' if num == 6 else f'ROUND {num}'

@functools.lru_cache(maxsize=16)
def ui_pill(num, title):
    lab = round_label(num)
    f1 = fnt('T', 30)
    w = tw(lab, f1) + tw(title, f1) + 72
    im, o = card(w, 60)
    d = ImageDraw.Draw(im)
    lw = tw(lab, f1) + 28
    d.rounded_rectangle((o + 8, o + 8, o + 8 + lw, o + 52), 9, fill=BLUE, outline=INK, width=2)
    text(d, (o + 8 + lw / 2, o + 31), lab, f1, WHITE, 'mm')
    text(d, (o + 8 + lw + 16, o + 31), title, f1, INK, 'lm')
    return np_rgba(im)

def odds_txt(o):
    if o is None: return '1 in ?'
    if o < 10: return f'1 in {o:.1f}'
    return f'1 in {fmt_int(o)}'

@functools.lru_cache(maxsize=512)
def ui_counter(odds_q, pct_q, label):
    w, h = 470, 158
    im, o = card(w, h)
    d = ImageDraw.Draw(im)
    text(d, (o + 22, o + 30), label, fnt('T', 24), BLUE, 'lm')
    odds = None if odds_q < 0 else odds_q / 10
    s = odds_txt(odds)
    f = fnt('T', 62 if len(s) < 12 else 52)
    text(d, (o + 20, o + 78), s, f, INK, 'lm')
    pct = pct_q / 100
    bx0, by0, bx1, by1 = o + 20, o + 112, o + w - 20, o + 142
    d.rounded_rectangle((bx0, by0, bx1, by1), 8, fill=(228, 232, 238), outline=INK, width=2)
    fw = (bx1 - bx0 - 6) * clamp(pct / 100)
    if fw > 5: d.rounded_rectangle((bx0 + 3, by0 + 3, bx0 + 3 + fw, by1 - 3), 6, fill=GREEN if pct < 99.95 else YEL)
    text(d, ((bx0 + bx1) / 2, (by0 + by1) / 2 + 1), f"WORLD'S BABIES COUNTED: {pct:.1f}%", fnt('B', 17), INK, 'mm')
    return np_rgba(im)

@functools.lru_cache(maxsize=2048)
def ui_ticker(n):
    w, h = 300, 74
    im, o = card(w, h)
    d = ImageDraw.Draw(im)
    # baby icon
    cx, cy = o + 36, o + 37
    d.ellipse((cx - 17, cy - 17, cx + 17, cy + 17), fill=(255, 214, 170), outline=INK, width=2)
    d.ellipse((cx - 8, cy - 4, cx - 3, cy + 1), fill=INK); d.ellipse((cx + 3, cy - 4, cx + 8, cy + 1), fill=INK)
    d.arc((cx - 7, cy + 1, cx + 7, cy + 10), 20, 160, fill=INK, width=2)
    d.pieslice((cx - 17, cy - 21, cx + 17, cy - 3), 180, 360, fill=(120, 190, 255), outline=INK, width=2)
    text(d, (o + 66, o + 24), 'BORN SINCE YOU HIT PLAY', fnt('B', 15), (70, 80, 100), 'lm')
    text(d, (o + 66, o + 52), fmt_int(n), fnt('T', 34), INK, 'lm')
    return np_rgba(im)

DISPLAY = {'COD': 'DR CONGO', 'GBR': 'UNITED KINGDOM', 'USA': 'UNITED STATES', 'VAT': 'VATICAN CITY', 'KOR': 'SOUTH KOREA',
           'FLK': 'FALKLAND ISLANDS', 'HKG': 'HONG KONG', 'NLD': 'NETHERLANDS', 'NZL': 'NEW ZEALAND'}
def disp(iso):
    if iso in DISPLAY: return DISPLAY[iso]
    if iso in CJ: return CJ[iso]['en'].upper()
    return NAMES.get(iso, iso).upper()

@functools.lru_cache(maxsize=128)
def ui_country(iso):
    name = disp(iso)
    f1 = fnt('T', 34 if len(name) < 14 else 28)
    b = BIRTHS.get(iso)
    sub = f'{fmt_int(b)} births / year' if b else 'not in the UN births ranking'
    w = max(300, tw(name, f1) + 116, tw(sub, fnt('B', 19)) + 116)
    im, o = card(w, 74)
    d = ImageDraw.Draw(im)
    im.alpha_composite(flag_pil(FLAG2.get(iso, 'xx'), 66, 48), (o + 12, o + 12))
    text(d, (o + 94, o + 27), name, f1, INK, 'lm')
    text(d, (o + 95, o + 55), sub, fnt('B', 19), (70, 80, 100), 'lm')
    return np_rgba(im)

@functools.lru_cache(maxsize=128)
def ui_next(isos):
    n = len(isos)
    w = 122 + n * 66
    im, o = card(w, 66)
    d = ImageDraw.Draw(im)
    text(d, (o + 18, o + 34), 'UP NEXT', fnt('T', 26), INK, 'lm')
    for k, c in enumerate(isos):
        im.alpha_composite(flag_pil(c, 54, 38), (o + 116 + k * 66, o + 13))
    return np_rgba(im)

@functools.lru_cache(maxsize=8)
def ui_round_card(num, title):
    lab = round_label(num)
    f2 = fnt('T', 70 if len(title) < 18 else 50)
    w = max(460, tw(title, f2) + 100)
    im, o = card(w, 180, r=14, ow=4, sh=(10, 12))
    d = ImageDraw.Draw(im)
    f1 = fnt('T', 34); lw = tw(lab, f1) + 44
    d.rounded_rectangle((o + w / 2 - lw / 2, o + 20, o + w / 2 + lw / 2, o + 70), 10, fill=BLUE, outline=INK, width=3)
    text(d, (o + w / 2, o + 45), lab, f1, WHITE, 'mm')
    text(d, (o + w / 2, o + 125), title, f2, INK, 'mm')
    return np_rgba(im)

def bubble(txt, frac):
    f = fnt('B', 30)
    full_w = tw(txt, f)
    n = max(1, int(round(len(txt) * clamp(frac))))
    s = txt[:n]
    w = full_w + 48; h = 66
    im = Image.new('RGBA', (w + 20, h + 44), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((9, 11, w + 9, h + 11), 18, fill=INK)
    tx = 40
    d.polygon([(tx - 4, h), (tx + 24, h), (tx - 12, h + 36)], fill=INK)
    d.rounded_rectangle((3, 3, w + 3, h + 3), 18, fill=WHITE, outline=INK, width=3)
    d.polygon([(tx, h - 2), (tx + 20, h - 2), (tx - 8, h + 28)], fill=WHITE)
    d.line([(tx + 21, h + 2), (tx - 9, h + 30)], fill=INK, width=3); d.line([(tx - 1, h + 2), (tx - 9, h + 30)], fill=INK, width=3)
    d.text((27, h / 2 + 3), s, font=f, fill=INK, anchor='lm')
    return np_rgba(im)

def big_text_img(lines, size=110, stroke=10, shadow=(8, 10)):
    """lines: list of list of (text, colour)"""
    f = fnt('T', size)
    widths = [sum(tw(p, f) for p, _ in ln) for ln in lines]
    wd = max(widths) + 80; ht = int(size * 1.12) * len(lines) + 60
    im = Image.new('RGBA', (wd, ht), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for k, ln in enumerate(lines):
        y = 30 + int(size * 1.12) * k + size * 0.56
        x = (wd - widths[k]) / 2
        for p, col in ln:
            d.text((x + shadow[0], y + shadow[1]), p, font=f, fill=INK, anchor='lm', stroke_width=stroke, stroke_fill=INK)
            d.text((x, y), p, font=f, fill=col, anchor='lm', stroke_width=stroke, stroke_fill=INK)
            x += tw(p, f)
    return np_rgba(im)

@functools.lru_cache(maxsize=2)
def persec_img():
    return big_text_img([[('EVERY SECOND', WHITE)], [('ABOUT ', WHITE), ('4 BABIES', YEL)], [('ARE BORN', WHITE)]], 104)

@functools.lru_cache(maxsize=8)
def title_img():
    return big_text_img([[('WHAT WERE THE ODDS', WHITE)], [('YOU WERE BORN ', YEL), ('HERE', WHITE), ('?', YEL)]], 112)

def yellow_pill(txt, size=40):
    f = fnt('T', size); w = tw(txt, f) + 60; h = int(size * 1.6)
    im = Image.new('RGBA', (w + 14, h + 14), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((7, 9, w + 7, h + 9), h // 2, fill=INK)
    d.rounded_rectangle((2, 2, w + 2, h + 2), h // 2, fill=YEL, outline=INK, width=3)
    d.text((w / 2 + 2, h / 2 + 3), txt, font=f, fill=INK, anchor='mm')
    return im

def baby_icon(d, cx, cy, r, col=(255, 214, 170), cap=(120, 190, 255)):
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=col, outline=INK, width=2)
    d.pieslice((cx - r, cy - r * 1.2, cx + r, cy - r * 0.1), 180, 360, fill=cap, outline=INK, width=2)
    e = r * 0.28
    d.ellipse((cx - r * 0.45 - e / 2, cy - e / 2, cx - r * 0.45 + e / 2, cy + e / 2), fill=INK)
    d.ellipse((cx + r * 0.45 - e / 2, cy - e / 2, cx + r * 0.45 + e / 2, cy + e / 2), fill=INK)
    d.arc((cx - r * 0.4, cy + r * 0.05, cx + r * 0.4, cy + r * 0.6), 20, 160, fill=INK, width=2)

# ------------------------------------------------------------------ panels (center), animated by local time p
def panel_rule(p):
    im = Image.new('RGBA', (1100, 330), (0, 0, 0, 0))
    yp = yellow_pill('WE COUNT BIRTHS, NOT POPULATION', 46)
    im.alpha_composite(yp, ((1100 - yp.width) // 2, 0))
    for k, (lab, ok) in enumerate([('POPULATION', False), ('BIRTHS PER YEAR', True)]):
        u = ease_back(clamp((p - 0.3 - k * 0.35) / 0.4), 2.0)
        if u <= 0: continue
        c, o = card(420, 120); d = ImageDraw.Draw(c)
        text(d, (o + 30, o + 60), lab, fnt('T', 40), INK, 'lm')
        cx_, cy_ = o + 370, o + 60
        d.ellipse((cx_ - 30, cy_ - 30, cx_ + 30, cy_ + 30), fill=GREEN if ok else RED, outline=INK, width=3)
        if ok: d.line((cx_ - 14, cy_ + 2, cx_ - 3, cy_ + 13, cx_ + 16, cy_ - 11), fill=WHITE, width=8, joint='curve')
        else:
            d.line((cx_ - 12, cy_ - 12, cx_ + 12, cy_ + 12), fill=WHITE, width=8); d.line((cx_ - 12, cy_ + 12, cx_ + 12, cy_ - 12), fill=WHITE, width=8)
        c = c.resize((max(1, int(c.width * u)), max(1, int(c.height * u))))
        im.alpha_composite(c, (int(80 + k * 520 + (440 - c.width) / 2), int(130 + (140 - c.height) / 2)))
    return im

def panel_bigstat(p, b):
    w, h = 900, 300
    im, o = card(w, h, r=16, ow=4, sh=(10, 12)); d = ImageDraw.Draw(im)
    text(d, (o + w / 2, o + 54), b['top'], fnt('T', 44), BLUE, 'mm')
    v = b['big'] * ease_out(p / 1.4)
    d.text((o + w / 2, o + 148), fmt_int(v), font=fnt('T', 120), fill=YEL, anchor='mm', stroke_width=9, stroke_fill=INK)
    text(d, (o + w / 2, o + 232), '≈ 4 babies every second', fnt('B', 34), INK, 'mm')
    text(d, (o + w / 2, o + 274), b['sub'] + ' · UN World Population Prospects 2024', fnt('B', 20), (90, 100, 120), 'mm')
    return im

LADDER = ['nu', 'tv', 'is', 'uy', 'es', 'jp', 'us', 'ng', 'cn', 'in']
def panel_ladder(p):
    w, h = 1300, 250
    im, o = card(w, h, r=16, ow=4, sh=(10, 12)); d = ImageDraw.Draw(im)
    text(d, (o + 40, o + 46), 'LEAST LIKELY', fnt('T', 40), RED, 'lm')
    text(d, (o + w - 40, o + 46), 'MOST LIKELY', fnt('T', 40), GREEN, 'rm')
    x0, x1, y = o + 60, o + w - 60, o + 150
    u = ease_io(p / 1.2)
    d.rounded_rectangle((x0, y - 8, x0 + (x1 - x0) * u, y + 8), 8, fill=INK)
    if u > 0.97: d.polygon([(x1 - 4, y - 26), (x1 + 30, y), (x1 - 4, y + 26)], fill=INK)
    for k, c in enumerate(LADDER):
        fx = x0 + (x1 - x0 - 40) * k / (len(LADDER) - 1)
        a = clamp((u - k / len(LADDER)) * 6)
        if a <= 0: continue
        sz = int(34 + 30 * k / 9)
        b = badge_cached(c, sz // 2 + 6)
        bi = Image.fromarray(b); bi = bi.resize((int(bi.width * (0.6 + 0.4 * ease_back(a))), int(bi.height * (0.6 + 0.4 * ease_back(a)))))
        im.alpha_composite(bi, (int(fx + 20 - bi.width / 2), int(y - bi.height / 2)))
    return im

def panel_comment(p):
    w, h = 780, 130
    im, o = card(w, h, r=16, ow=4, sh=(10, 12)); d = ImageDraw.Draw(im)
    cx_, cy_ = o + 70, o + 62
    d.rounded_rectangle((cx_ - 40, cy_ - 32, cx_ + 40, cy_ + 24), 14, fill=BLUE, outline=INK, width=3)
    d.polygon([(cx_ - 18, cy_ + 22), (cx_ - 26, cy_ + 44), (cx_ + 2, cy_ + 22)], fill=BLUE, outline=INK)
    for k in range(3): d.ellipse((cx_ - 22 + k * 18, cy_ - 8, cx_ - 12 + k * 18, cy_ + 2), fill=WHITE)
    text(d, (o + 140, o + 46), 'DROP YOUR COUNTRY', fnt('T', 46), INK, 'lm')
    text(d, (o + 142, o + 92), 'in the comments 👇'.replace('👇', ''), fnt('B', 30), (70, 80, 100), 'lm')
    return im

def panel_stamp(p, b):
    f = fnt('T', 54); s = b['txt']
    w = tw(s, f) + 60
    im = Image.new('RGBA', (w + 40, 150), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((20, 20, w + 20, 130), 14, outline=RED, width=8)
    d.text((w / 2 + 20, 76), s, font=f, fill=RED, anchor='mm')
    return im.rotate(-6, expand=True, resample=Image.BICUBIC)

def panel_sticker(p, b):
    f = fnt('T', 50); s = b['txt']
    yp = yellow_pill(s, 46)
    return yp.rotate(-3, expand=True, resample=Image.BICUBIC)

def panel_sofar(p):
    w, h = 760, 200
    im, o = card(w, h, r=16, ow=4, sh=(10, 12)); d = ImageDraw.Draw(im)
    text(d, (o + w / 2, o + 50), 'EVERY COUNTRY SO FAR, COMBINED', fnt('T', 38), INK, 'mm')
    d.text((o + w / 2, o + 130), 'LESS THAN 0.5%', font=fnt('T', 84), fill=YEL, anchor='mm', stroke_width=7, stroke_fill=INK)
    text(d, (o + w / 2, o + 182), "of the world's babies", fnt('B', 26), (70, 80, 100), 'mm')
    return im

def bar_rows(d, o, x0, x1, y, rows, p, vmax, fmt=lambda v: fmt_int(v), h=54, gap=82, colors=None, lab_w=200):
    for k, r in enumerate(rows):
        lab, val, f2 = r[0], r[1], r[2]
        yy = y + k * gap
        u = ease_out(clamp((p - 0.25 - k * 0.3) / 1.0))
        text(d, (x0, yy), lab, fnt('T', 38), INK, 'lm')
        bx0 = x0 + lab_w
        d.rounded_rectangle((bx0, yy - h / 2, x1, yy + h / 2), 10, fill=(232, 236, 242), outline=INK, width=2)
        fw = (x1 - bx0 - 6) * val / vmax * u
        col = colors[k] if colors else BLUE
        if fw > 8: d.rounded_rectangle((bx0 + 3, yy - h / 2 + 3, bx0 + 3 + fw, yy + h / 2 - 3), 8, fill=col)
        if u > 0.05:
            s = fmt(val * u)
            tx = bx0 + 3 + fw + 14
            if tx + tw(s, fnt('T', 34)) > x1 - 8:
                text(d, (bx0 + fw - 10, yy + 1), s, fnt('T', 34), WHITE, 'rm', stroke=3)
            else:
                text(d, (tx, yy + 1), s, fnt('T', 34), INK, 'lm')

def panel_bars(p, b):
    rows = b['rows']
    w, h = 960, 130 + 90 * len(rows)
    im, o = card(w, h, r=16, ow=4, sh=(10, 12)); d = ImageDraw.Draw(im)
    text(d, (o + w / 2, o + 48), b['title'], fnt('T', 40), INK, 'mm')
    vmax = max(r[1] for r in rows) * 1.05
    cols = [(120, 135, 160), BLUE, ORANGE, GREEN]
    lw_ = max(tw(r[0], fnt('T', 38)) for r in rows) + 30
    bar_rows(d, o, o + 40, o + w - 40, o + 118, rows, p, vmax, colors=cols, lab_w=max(150, lw_))
    if len(rows) == 2:
        ch = rows[1][1] / rows[0][1] - 1
        if p > 1.6:
            s = f'{ch * 100:+.0f}%' if abs(ch) < 3 else f'×{rows[1][1] / rows[0][1]:.1f}'
            u = ease_back(clamp((p - 1.6) / 0.4), 2.4)
            st = yellow_pill(s, 40); st = st.resize((max(1, int(st.width * u)), max(1, int(st.height * u))))
            im.alpha_composite(st, (int(o + w - 30 - st.width), int(o + 8)))
    text(d, (o + w - 24, o + h - 18), b.get('note', ''), fnt('B', 17), (110, 120, 140), 'rm')
    return im

def panel_vs(p, b):
    w, h = 1060, 330
    im, o = card(w, h, r=16, ow=4, sh=(10, 12)); d = ImageDraw.Draw(im)
    text(d, (o + w / 2, o + 46), b['title'], fnt('T', 40), INK, 'mm')
    A, B_ = b['a'], b['b']
    vmax = max(A[2], B_[2]) * 1.08
    for k, r in enumerate([A, B_]):
        yy = o + 128 + k * 120
        u = ease_out(clamp((p - 0.25 - k * 0.35) / 1.0))
        im.alpha_composite(flag_any(r[0], 74, 52), (o + 30, int(yy - 34)))
        text(d, (o + 120, yy - 12), r[1], fnt('T', 34), INK, 'lm')
        if r[3]: text(d, (o + 121, yy + 22), r[3], fnt('B', 19), (90, 100, 120), 'lm')
        bx0, bx1 = o + 430, o + w - 40
        d.rounded_rectangle((bx0, yy - 28, bx1, yy + 28), 10, fill=(232, 236, 242), outline=INK, width=2)
        fw = (bx1 - bx0 - 6) * r[2] / vmax * u
        if fw > 8: d.rounded_rectangle((bx0 + 3, yy - 25, bx0 + 3 + fw, yy + 25), 8, fill=GREEN if k == 0 else (120, 135, 160))
        if u > 0.05:
            s = fmt_int(r[2] * u)
            text(d, (bx0 + fw - 10, yy + 1), s, fnt('T', 32), WHITE, 'rm', stroke=3)
    if p > 1.5:
        u = ease_back(clamp((p - 1.5) / 0.4), 2.5)
        c = Image.new('RGBA', (110, 110), (0, 0, 0, 0)); dc = ImageDraw.Draw(c)
        dc.ellipse((6, 8, 104, 106), fill=INK); dc.ellipse((2, 2, 98, 98), fill=YEL, outline=INK, width=4)
        dc.text((50, 52), 'WIN', font=fnt('T', 34), fill=INK, anchor='mm')
        c = c.resize((max(1, int(110 * u)), max(1, int(110 * u))))
        im.alpha_composite(c, (int(o + 360 - c.width / 2), int(o + 128 - c.height / 2)))
    return im

STACK_COLS = [(60, 59, 110), (188, 0, 45), (60, 60, 60), (1, 33, 105), (0, 85, 164)]
def panel_stack(p, b):
    w, h = 1240, 380
    im, o = card(w, h, r=16, ow=4, sh=(10, 12)); d = ImageDraw.Draw(im)
    text(d, (o + w / 2, o + 44), b['title'], fnt('T', 40), INK, 'mm')
    L = b['left']; parts = b['parts']
    tot = sum(v for _, v in parts)
    vmax = max(L[2], tot) * 1.05
    bx0, bx1 = o + 330, o + w - 40
    # left row
    yy = o + 130
    im.alpha_composite(flag_any(L[0], 74, 52), (o + 30, yy - 28))
    text(d, (o + 118, yy), L[1], fnt('T', 36), INK, 'lm')
    u = ease_out(clamp((p - 0.2) / 1.0))
    d.rounded_rectangle((bx0, yy - 30, bx1, yy + 30), 10, fill=(232, 236, 242), outline=INK, width=2)
    fw = (bx1 - bx0 - 6) * L[2] / vmax * u
    if fw > 8: d.rounded_rectangle((bx0 + 3, yy - 27, bx0 + 3 + fw, yy + 27), 8, fill=GREEN)
    if u > 0.05: text(d, (bx0 + fw - 10, yy + 1), fmt_int(L[2] * u), fnt('T', 32), WHITE, 'rm', stroke=3)
    # stacked row
    yy = o + 260
    text(d, (o + 30, yy - 4), 'COMBINED', fnt('T', 36), INK, 'lm')
    d.rounded_rectangle((bx0, yy - 30, bx1, yy + 30), 10, fill=(232, 236, 242), outline=INK, width=2)
    x = bx0 + 3
    for k, (iso2, v) in enumerate(parts):
        uu = ease_out(clamp((p - 0.6 - k * 0.22) / 0.5))
        seg = (bx1 - bx0 - 6) * v / vmax * uu
        if seg > 2:
            pal = flag_palette(iso2)[0] if iso2 not in ('eu', 'na', 'la') else {'eu': (0, 51, 153), 'na': (60, 90, 170), 'la': (30, 150, 90)}[iso2]
            d.rectangle((x, yy - 27, x + seg, yy + 27), fill=pal, outline=INK, width=1)
            if seg > 60:
                fi = flag_any(iso2, 44, 30); im.alpha_composite(fi, (int(x + seg / 2 - 24), yy - 17))
        x += seg
    if p > 0.8: text(d, (min(x + 12, bx1 - 160), yy + 1), fmt_int(tot * clamp((p - 0.6) / 1.4)), fnt('T', 32), INK, 'lm')
    text(d, (o + w / 2, o + 338), b['rlabel'], fnt('B', 24), (80, 90, 110), 'mm')
    if p > 1.8:
        u = ease_back(clamp((p - 1.8) / 0.4), 2.4)
        st = yellow_pill(f'{L[1]} WINS', 34); st = st.resize((max(1, int(st.width * u)), max(1, int(st.height * u))))
        im.alpha_composite(st, (int(o + w - 30 - st.width), int(o + 6)))
    return im

def panel_region(p, b):
    w, h = 820, 220
    im, o = card(w, h, r=16, ow=4, sh=(10, 12)); d = ImageDraw.Draw(im)
    d.text((o + w / 2, o + 92), b['big'], font=fnt('T', 104), fill=YEL, anchor='mm', stroke_width=8, stroke_fill=INK)
    text(d, (o + w / 2, o + 178), b['sub'], fnt('B', 28), INK, 'mm')
    return im

def panel_bigodds(p, b):
    w, h = 860, 300
    im, o = card(w, h, r=16, ow=4, sh=(10, 12)); d = ImageDraw.Draw(im)
    im.alpha_composite(flag_pil(b['iso2'], 120, 84), (o + 30, o + 30))
    d.text((o + w / 2 + 60, o + 120), b['txt'], font=fnt('T', 150), fill=YEL, anchor='mm', stroke_width=10, stroke_fill=INK)
    text(d, (o + w / 2, o + 250), b['sub'], fnt('B', 34), INK, 'mm')
    return im

def panel_question(p, b):
    return Image.fromarray(big_text_img([[('WHY ARE THE', WHITE)], [('DIFFERENCES ', YEL), ('SO HUGE?', WHITE)]], 96))

def panel_reason(p, b):
    w, h = 1180, 420
    im, o = card(w, h, r=16, ow=4, sh=(10, 12)); d = ImageDraw.Draw(im)
    f1 = fnt('T', 30); lab = f'REASON {b["num"]}'; lw = tw(lab, f1) + 36
    d.rounded_rectangle((o + 24, o + 22, o + 24 + lw, o + 70), 10, fill=BLUE, outline=INK, width=3)
    text(d, (o + 24 + lw / 2, o + 46), lab, f1, WHITE, 'mm')
    text(d, (o + 44 + lw, o + 46), b['title'], fnt('T', 48), INK, 'lm')
    n = b['num']
    if n == 1:
        for k, (iso2, name, val, cnt) in enumerate([('kr', 'SOUTH KOREA', 'LESS THAN 1', 0.72), ('ne', 'NIGER', 'AROUND 6', 6)]):
            y = o + 160 + k * 140
            im.alpha_composite(flag_pil(iso2, 90, 64), (o + 30, y - 34))
            text(d, (o + 136, y - 16), name, fnt('T', 36), INK, 'lm')
            text(d, (o + 137, y + 22), val + ' child per woman' if k == 0 else val + ' children per woman', fnt('B', 22), (80, 90, 110), 'lm')
            full = int(math.ceil(cnt))
            for j in range(full):
                u = ease_back(clamp((p - 0.4 - k * 0.6 - j * 0.12) / 0.35), 2.2)
                if u <= 0: continue
                cx_ = o + 560 + j * 92; r = 34 * u
                if k == 0:
                    # 0.72 of a baby: draw full then cover a slice
                    baby_icon(d, cx_, y, r)
                    if u >= 1: d.rectangle((cx_ + r * 0.44, y - r * 1.3, cx_ + r + 3, y + r + 3), fill=WHITE)
                else:
                    baby_icon(d, cx_, y, r)
        text(d, (o + w - 28, o + h - 20), 'Total fertility rate. Sources: Statistics Korea; UN WPP 2024', fnt('B', 17), (110, 120, 140), 'rm')
    elif n == 2:
        for k, (lab, young) in enumerate([('YOUNG COUNTRY', True), ('OLD COUNTRY', False)]):
            cx_ = o + 300 + k * 520; base = o + 360
            u = ease_out(clamp((p - 0.3 - k * 0.5) / 0.8))
            text(d, (cx_, o + 120), lab, fnt('T', 36), GREEN if young else (120, 135, 160), 'mm')
            for j in range(8):
                ww = (200 - j * 22) if young else (110 + 12 * min(j, 5) - (0 if j < 6 else (j - 5) * 30))
                ww *= u
                y0 = base - j * 26
                col = YEL if 2 <= j <= 3 else ((120, 190, 255) if young else (200, 205, 215))
                d.rounded_rectangle((cx_ - ww, y0 - 22, cx_ + ww, y0), 5, fill=col, outline=INK, width=2)
            if young and p > 1.2:
                d.line((cx_ + 150, base - 66, cx_ + 205, base - 66), fill=INK, width=4); d.polygon([(cx_ + 140, base - 66), (cx_ + 156, base - 76), (cx_ + 156, base - 56)], fill=INK)
                text(d, (cx_ + 212, base - 66), 'parents', fnt('B', 26), INK, 'lm')
        text(d, (o + w / 2, o + h - 22), 'Illustration: more people in their 20s and 30s means more parents', fnt('B', 19), (110, 120, 140), 'mm')
    else:
        items = [('GIRLS IN SCHOOL', 'book'), ('CITIES GROW', 'city'), ('KIDS COST MORE', 'coin')]
        for k, (lab, ic) in enumerate(items):
            cx_ = o + 170 + k * 300; cy_ = o + 220
            u = ease_back(clamp((p - 0.3 - k * 0.45) / 0.4), 2.2)
            if u <= 0: continue
            r = 70 * u
            d.ellipse((cx_ - r, cy_ - r, cx_ + r, cy_ + r), fill=(232, 240, 252), outline=INK, width=3)
            if ic == 'book':
                d.rectangle((cx_ - 38 * u, cy_ - 26 * u, cx_ - 2, cy_ + 26 * u), fill=BLUE, outline=INK, width=2)
                d.rectangle((cx_ + 2, cy_ - 26 * u, cx_ + 38 * u, cy_ + 26 * u), fill=RED, outline=INK, width=2)
            elif ic == 'city':
                for j, hh in enumerate([40, 60, 32]):
                    x_ = cx_ - 40 * u + j * 27 * u
                    d.rectangle((x_, cy_ + 30 * u - hh * u, x_ + 22 * u, cy_ + 30 * u), fill=(120, 135, 160), outline=INK, width=2)
            else:
                d.ellipse((cx_ - 34 * u, cy_ - 34 * u, cx_ + 34 * u, cy_ + 34 * u), fill=YEL, outline=INK, width=3)
                d.text((cx_, cy_ + 2), '$', font=fnt('T', max(8, int(44 * u))), fill=INK, anchor='mm')
            text(d, (cx_, o + 320), lab, fnt('T', 30), INK, 'mm')
        if p > 1.8:
            u = ease_out(clamp((p - 1.8) / 0.4))
            d.line((o + w - 110, o + 220, o + w - 50, o + 220), fill=INK, width=8); d.polygon([(o + w - 40, o + 220), (o + w - 62, o + 204), (o + w - 62, o + 236)], fill=INK)
            st = yellow_pill('FEWER KIDS', 30); st = st.resize((max(1, int(st.width * u)), max(1, int(st.height * u))))
            im.alpha_composite(st, (int(o + w - 30 - st.width), int(o + 300)))
    return im

def panel_jpng(p):
    w, h = 1100, 340
    im, o = card(w, h, r=16, ow=4, sh=(10, 12)); d = ImageDraw.Draw(im)
    for k, (iso2, name, perday, tag, col) in enumerate([('jp', 'JAPAN', 2044, 'AGING', (120, 135, 160)), ('ng', 'NIGERIA', 21128, 'YOUNG', GREEN)]):
        cx_ = o + 280 + k * 540
        u = ease_back(clamp((p - 0.2 - k * 0.4) / 0.45), 2.2)
        if u <= 0: continue
        b = Image.fromarray(badge_cached(iso2, int(70)))
        b = b.resize((max(1, int(b.width * u)), max(1, int(b.height * u))))
        bb = np.asarray(b).copy(); eyes(bb[..., :3].copy(), 0, 0, 1)
        im.alpha_composite(b, (int(cx_ - b.width / 2), int(o + 110 - b.height / 2)))
        text(d, (cx_, o + 210), name, fnt('T', 44), INK, 'mm')
        text(d, (cx_, o + 256), f'~{fmt_int(perday)} births a day', fnt('B', 28), INK, 'mm')
        d.rounded_rectangle((cx_ - 70, o + 282, cx_ + 70, o + 322), 10, fill=col, outline=INK, width=2)
        text(d, (cx_, o + 302), tag, fnt('T', 26), WHITE, 'mm')
    text(d, (o + w / 2, o + 110), 'VS', fnt('T', 70), RED, 'mm')
    return im

def panel_subscribe(p):
    w, h = 760, 360
    im, o = card(w, h, r=16, ow=4, sh=(10, 12)); d = ImageDraw.Draw(im)
    g = Image.fromarray(GLOBE).resize((90, 90), Image.LANCZOS)
    im.alpha_composite(g, (int(o + w / 2 - 190), o + 22))
    f = fnt('T', 64)
    d.text((o + w / 2 - 88, o + 68), 'Geo', font=f, fill=WHITE, anchor='lm', stroke_width=6, stroke_fill=INK)
    d.text((o + w / 2 - 88 + tw('Geo', f) + 2, o + 68), 'Crazy', font=f, fill=YEL, anchor='lm', stroke_width=6, stroke_fill=INK)
    text(d, (o + w / 2, o + 160), 'ENJOYING THIS?', fnt('T', 44), INK, 'mm')
    text(d, (o + w / 2, o + 205), "Subscribe: it's free and it really helps us", fnt('B', 26), (70, 80, 100), 'mm')
    bw, bh = 320, 74; bx, by = o + w / 2 - bw / 2, o + 250
    on = p > 1.25
    d.rounded_rectangle((bx + 5, by + 6, bx + bw + 5, by + bh + 6), 37, fill=INK)
    d.rounded_rectangle((bx, by, bx + bw, by + bh), 37, fill=(92, 104, 124) if on else (232, 40, 48), outline=INK, width=3)
    text(d, (bx + bw / 2, by + bh / 2 + 1), 'SUBSCRIBED' if on else 'SUBSCRIBE', fnt('T', 38), WHITE, 'mm')
    if on:
        cx_, cy_ = bx + bw + 56, by + bh / 2
        sw = math.sin((p - 1.25) * 18) * 8 * math.exp(-(p - 1.25) * 2)
        d.pieslice((cx_ - 24 + sw, cy_ - 28, cx_ + 24 + sw, cy_ + 20), 180, 360, fill=YEL, outline=INK)
        d.rectangle((cx_ - 24 + sw, cy_ - 4, cx_ + 24 + sw, cy_ + 12), fill=YEL, outline=INK)
        d.ellipse((cx_ - 7 + sw, cy_ + 12, cx_ + 7 + sw, cy_ + 26), fill=YEL, outline=INK)
    # cursor
    if 0.4 < p < 2.6:
        u = ease_io((p - 0.4) / 0.8)
        px_ = o + w + 40 + (bx + bw / 2 - (o + w + 40)) * u; py_ = o + h + 40 + (by + bh / 2 + 10 - (o + h + 40)) * u
        cl = 0.85 if 1.2 < p < 1.35 else 1.0
        pts = [(0, 0), (0, 48), (13, 36), (23, 58), (32, 54), (22, 33), (40, 33)]
        pts = [(px_ + x * cl, py_ + y * cl) for x, y in pts]
        d.polygon(pts, fill=WHITE, outline=INK); d.line(pts + [pts[0]], fill=INK, width=3)
    return im

def panel_recap(p):
    w, h = 1320, 320
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    items = [('in', 'INDIA', '1 IN 6'), ('us', 'UNITED STATES', '1 IN 36'), ('es', 'SPAIN', '1 IN 400')]
    for k, (iso2, name, odds) in enumerate(items):
        u = ease_back(clamp((p - k * 1.6) / 0.4), 2.2)
        if u <= 0: continue
        c, o = card(400, 270, r=16, ow=4, sh=(10, 12)); d = ImageDraw.Draw(c)
        c.alpha_composite(flag_pil(iso2, 110, 76), (o + 145, o + 20))
        text(d, (o + 200, o + 140), name, fnt('T', 38), INK, 'mm')
        d.text((o + 200, o + 210), odds, font=fnt('T', 70), fill=YEL, anchor='mm', stroke_width=6, stroke_fill=INK)
        c = c.resize((max(1, int(c.width * u)), max(1, int(c.height * u))))
        im.alpha_composite(c, (int(k * 450 + 210 - c.width / 2), int(150 - c.height / 2)))
    return im

def panel_niue(p):
    w, h = 980, 300
    im, o = card(w, h, r=16, ow=4, sh=(10, 12)); d = ImageDraw.Draw(im)
    b = Image.fromarray(badge_cached('nu', 80)); im.alpha_composite(b, (o + 20, o + 50))
    text(d, (o + 230, o + 76), 'BORN IN NIUE?', fnt('T', 54), INK, 'lm')
    d.text((o + 228, o + 180), '1 IN 5,000,000', font=fnt('T', 104), fill=YEL, anchor='lm', stroke_width=8, stroke_fill=INK)
    text(d, (o + 232, o + 262), 'about 27 babies a year', fnt('B', 30), (70, 80, 100), 'lm')
    return im

def panel_outro(p):
    im = Image.fromarray(big_text_img([[('WHICH COUNTRY', WHITE)], [('SHOULD WE CHECK NEXT?', YEL)]], 100))
    out = Image.new('RGBA', (im.width, im.height + 230), (0, 0, 0, 0)); out.alpha_composite(im, (0, 0))
    d = ImageDraw.Draw(out)
    f2 = fnt('T', 46); pw = tw('COMMENT!', f2) + 60; cx_ = out.width / 2
    d.rounded_rectangle((cx_ - pw / 2 + 5, im.height - 6 + 6, cx_ + pw / 2 + 5, im.height + 60), 20, fill=INK)
    d.rounded_rectangle((cx_ - pw / 2, im.height - 6, cx_ + pw / 2, im.height + 54), 20, fill=RED, outline=INK, width=3)
    d.text((cx_, im.height + 24), 'COMMENT!', font=f2, fill=WHITE, anchor='mm')
    g = Image.fromarray(GLOBE).resize((110, 110), Image.LANCZOS)
    f = fnt('T', 80); lw = 120 + tw('GeoCrazy', f)
    x = cx_ - lw / 2
    out.alpha_composite(g, (int(x), im.height + 90))
    d.text((x + 122, im.height + 145), 'Geo', font=f, fill=WHITE, anchor='lm', stroke_width=7, stroke_fill=INK)
    d.text((x + 124 + tw('Geo', f), im.height + 145), 'Crazy', font=f, fill=YEL, anchor='lm', stroke_width=7, stroke_fill=INK)
    return out

def panel_drumroll(p):
    s = '#1 ?'
    im = Image.fromarray(big_text_img([[('AND NUMBER ONE', WHITE)], [('IS...', YEL)]], 110))
    return im

# ---- time machine
YEARS = TL['years']; TMS = TL['tm']
def year_at(t):
    k = 0
    for j, (tt, y) in enumerate(YEARS):
        if tt <= t: k = j
    if k == 0: return YEARS[0][1]
    t0, y0 = YEARS[k - 1]; t1, y1 = YEARS[k]
    u = ease_io((t - t1) / 1.0)
    return y0 + (y1 - y0) * u

def ui_year(y, proj):
    w, h = 420, 120
    im, o = card(w, h, r=14, ow=4)
    d = ImageDraw.Draw(im)
    f1 = fnt('T', 26); lab = 'TIME MACHINE'; lw = tw(lab, f1) + 30
    d.rounded_rectangle((o + w / 2 - lw / 2, o + 10, o + w / 2 + lw / 2, o + 46), 9, fill=PURPLE, outline=INK, width=2)
    text(d, (o + w / 2, o + 28), lab, f1, WHITE, 'mm')
    text(d, (o + w / 2, o + 86), str(int(round(y))), fnt('T', 64), INK, 'mm')
    if proj:
        st = yellow_pill('UN PROJECTION', 22)
        im.alpha_composite(st, (int(o + w - st.width + 30), o + h - 18))
    return im

SHARE_ROWS = {  # births (millions) by region, UN WPP 2024 via OWID
    1950: [('ASIA', 57.06), ('AFRICA', 10.88), ('EUROPE', 12.17), ('LATIN AMERICA', 7.30), ('N. AMERICA', 4.06), ('OCEANIA', 0.35)],
    2023: [('ASIA', 65.65), ('AFRICA', 46.06), ('EUROPE', 6.34), ('LATIN AMERICA', 9.35), ('N. AMERICA', 4.02), ('OCEANIA', 0.69)]}
REG_COLS = [(236, 88, 58), (246, 166, 35), (38, 120, 226), (46, 184, 92), (140, 90, 220), (90, 200, 220)]

def panel_shares(p):
    w, h = 1300, 400
    im, o = card(w, h, r=16, ow=4, sh=(10, 12)); d = ImageDraw.Draw(im)
    text(d, (o + w / 2, o + 42), "WHERE THE WORLD'S BABIES ARE BORN", fnt('T', 40), INK, 'mm')
    for k, yr in enumerate([1950, 2023]):
        yy = o + 140 + k * 140
        u = ease_out(clamp((p - 0.2 - k * 0.8) / 1.0))
        if u <= 0: continue
        text(d, (o + 30, yy), str(yr), fnt('T', 44), INK, 'lm')
        rows = SHARE_ROWS[yr]; tot = sum(v for _, v in rows)
        x = o + 170; X1 = o + w - 30
        d.rounded_rectangle((x - 3, yy - 40, X1 + 3, yy + 40), 10, fill=(232, 236, 242), outline=INK, width=2)
        for j, (lab, v) in enumerate(rows):
            seg = (X1 - (o + 170)) * v / tot * u
            if seg < 1: continue
            d.rectangle((x, yy - 37, x + seg, yy + 37), fill=REG_COLS[j], outline=INK, width=1)
            pct = v / tot * 100
            if seg > 90:
                text(d, (x + seg / 2, yy - 10), lab if seg > tw(lab, fnt('T', 22)) + 10 else lab[:3], fnt('T', 22), WHITE, 'mm', stroke=2)
                text(d, (x + seg / 2, yy + 18), f'{pct:.0f}%', fnt('T', 28), WHITE, 'mm', stroke=2)
            x += seg
    text(d, (o + w - 24, o + h - 18), 'Births per year · UN World Population Prospects 2024 (via Our World in Data)', fnt('B', 17), (110, 120, 140), 'rm')
    return im

LINE_DATA = {
    'CHINA': [(1950, 22.29), (1970, 31.46), (1990, 28.08), (2000, 17.55), (2023, 8.90)],
    'INDIA': [(1950, 15.29), (1970, 21.71), (1990, 28.17), (2000, 29.11), (2023, 23.22)],
    'WORLD': [(1950, 91.82), (1970, 124.14), (1990, 143.46), (2000, 135.76), (2012, 146.05), (2023, 132.11)]}

def panel_line(p, series, title, ymax, peak=None, cols=None, labels=None):
    w, h = 1180, 480
    im, o = card(w, h, r=16, ow=4, sh=(10, 12)); d = ImageDraw.Draw(im)
    text(d, (o + w / 2, o + 40), title, fnt('T', 40), INK, 'mm')
    X0, X1, Y0, Y1 = o + 110, o + w - 150, o + 90, o + h - 70
    for yv in np.linspace(0, ymax, 5):
        yy = Y1 - (Y1 - Y0) * yv / ymax
        d.line((X0, yy, X1, yy), fill=(225, 230, 238), width=2)
        text(d, (X0 - 12, yy), f'{yv:.0f}M', fnt('B', 20), (90, 100, 120), 'rm')
    for yr in (1950, 1970, 1990, 2010, 2023):
        xx = X0 + (X1 - X0) * (yr - 1950) / 73
        text(d, (xx, Y1 + 26), str(yr), fnt('B', 20), (90, 100, 120), 'mm')
    d.line((X0, Y1, X1, Y1), fill=INK, width=3)
    u = ease_io(clamp((p - 0.2) / 2.0))
    ycut = 1950 + 73 * u
    for k, name in enumerate(series):
        pts = LINE_DATA[name]; col = cols[k]
        P = []
        for (y0_, v0), (y1_, v1) in zip(pts[:-1], pts[1:]):
            for yy_ in np.linspace(y0_, y1_, 12):
                if yy_ > ycut: break
                v = v0 + (v1 - v0) * (yy_ - y0_) / (y1_ - y0_)
                P.append((X0 + (X1 - X0) * (yy_ - 1950) / 73, Y1 - (Y1 - Y0) * v / ymax))
        if len(P) > 1:
            d.line(P, fill=INK, width=11, joint='curve'); d.line(P, fill=col, width=7, joint='curve')
            ex, ey = P[-1]
            d.ellipse((ex - 9, ey - 9, ex + 9, ey + 9), fill=col, outline=INK, width=2)
            if u >= 1: text(d, (ex + 16, ey), labels[k] if labels else name, fnt('T', 28), col, 'lm', stroke=2, sfill=WHITE)
    if peak and ycut >= peak[0]:
        px = X0 + (X1 - X0) * (peak[0] - 1950) / 73; py = Y1 - (Y1 - Y0) * peak[1] / ymax
        st = yellow_pill(peak[2], 26)
        im.alpha_composite(st, (int(px - st.width / 2), int(py - st.height - 16)))
    text(d, (o + w - 24, o + h - 16), 'UN World Population Prospects 2024', fnt('B', 17), (110, 120, 140), 'rm')
    return im

def panel_future(p):
    im = Image.new('RGBA', (1000, 260), (0, 0, 0, 0))
    yp = yellow_pill('UN PROJECTIONS · NOT FACTS', 54)
    im.alpha_composite(yp, ((1000 - yp.width) // 2, 20))
    d = ImageDraw.Draw(im)
    d.text((500, 190), 'medium scenario, WPP 2024', font=fnt('B', 34), fill=WHITE, anchor='mm', stroke_width=4, stroke_fill=INK)
    return im

def panel_q2100(p):
    return Image.fromarray(big_text_img([[('2100', YEL), ('?', WHITE)]], 170))

def tm_panel(kind, p):
    if kind == 'shares': return panel_shares(p)
    if kind == 'eu_af':
        return panel_vs(p, dict(title='1950 · BIRTHS PER YEAR', a=['eu', 'EUROPE', 12167798, ''], b=['af', 'ALL OF AFRICA', 10878554, '']))
    if kind == 'china1950':
        return panel_bigodds(p, dict(iso2='cn', txt='1 IN 4', sub='1950: almost a quarter of all babies were Chinese'))
    if kind == 'in_cn_1990':
        return panel_bars(p, dict(title='1990 · BIRTHS PER YEAR', rows=[['INDIA', 28171520, 'in'], ['CHINA', 28079116, 'cn']], note='UN WPP 2024'))
    if kind == 'cn_collapse':
        return panel_line(p, ['INDIA', 'CHINA'], 'BIRTHS PER YEAR (MILLIONS)', 35, cols=[(255, 153, 51), (222, 41, 16)], labels=['INDIA', 'CHINA'])
    if kind == 'world_peak':
        return panel_line(p, ['WORLD'], 'WORLD BIRTHS PER YEAR (MILLIONS)', 160, peak=(2012, 146.05, 'PEAK: ~146M (2012)'), cols=[BLUE], labels=['WORLD'])
    if kind == 'jp_kr':
        return panel_bars(p, dict(title='BIRTHS PER YEAR', rows=[['JP 1950', 2461534, 'jp'], ['JP 2026', 745943, 'jp'], ['KR 1970', 987604, 'kr'], ['KR 2026', 249556, 'kr']], note='UN WPP 2024'))
    if kind == 'niger7':
        return panel_bars(p, dict(title='NIGER · BIRTHS PER YEAR', rows=[['1950', 152302, 'ne'], ['2026', 1157021, 'ne']], note='UN WPP 2024'))
    if kind == 'future': return panel_future(p)
    if kind == 'y2050':
        return panel_vs(p, dict(title='2050 · BIRTHS PER YEAR (UN PROJECTION)', a=['ng', 'NIGERIA', 8080118, ''], b=['cn', 'CHINA', 7371348, '']))
    if kind == 'y2100q': return panel_q2100(p)
    if kind == 'y2100':
        return panel_bars(p, dict(title='2100 · BIRTHS PER YEAR (UN PROJECTION)', rows=[['DR CONGO', 6813098, 'cd'], ['NIGERIA', 6624188, 'ng'], ['USA', 3914151, 'us'], ['CHINA', 3099844, 'cn']], note='UN WPP 2024, medium scenario'))
    return None

# patch: 'af' flag
_af = None
def _flag_any_patch(iso2, w, h):
    if iso2 == 'af' and False: pass
_old_flag_any = flag_any
def flag_any(iso2, w, h):
    if iso2 == 'af':
        im = Image.new('RGBA', (w + 4, h + 4), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle((0, 0, w + 3, h + 3), 7, fill=INK); d.rounded_rectangle((2, 2, w + 1, h + 1), 5, fill=ORANGE)
        d.text((w / 2 + 2, h / 2 + 2), 'AF', font=fnt('T', int(h * 0.55)), fill=WHITE, anchor='mm'); return im
    return _old_flag_any(iso2, w, h)

# ------------------------------------------------------------------ panel scheduling
def panel_for(t):
    """returns (PIL image, alpha, scale, (x, y), dim) for the active centre panel"""
    out = []
    for b in BEATS:
        if not (b['t'] <= t < b['te']): continue
        ty = b['type']; p = t - b['t']
        img = None; pos = (W / 2, H / 2 + 10); dim = 0.25
        if ty == 'persec': img = Image.fromarray(persec_img()); pos = (W / 2, H / 2 - 10); dim = 0.1
        elif ty == 'title': img = Image.fromarray(title_img()); pos = (W / 2, H / 2 - 20); dim = 0.15
        elif ty == 'rule': img = panel_rule(p)
        elif ty == 'bigstat': img = panel_bigstat(p, b)
        elif ty == 'ladder': img = panel_ladder(p)
        elif ty == 'comment': img = panel_comment(p); pos = (W / 2, H - 230); dim = 0.0
        elif ty == 'stamp': img = panel_stamp(p, b); pos = (W / 2, H / 2 + 200); dim = 0.0
        elif ty == 'sticker': img = panel_sticker(p, b); pos = (W / 2, H - 250); dim = 0.0
        elif ty == 'sofar': img = panel_sofar(p); pos = (W / 2, H / 2 + 40)
        elif ty == 'bars': img = panel_bars(p, b)
        elif ty == 'region': img = panel_region(p, b); pos = (W / 2, H - 260); dim = 0.0
        elif ty == 'subscribe': img = panel_subscribe(p)
        elif ty == 'vs': img = panel_vs(p, b); pos = (W / 2, H / 2 + 60)
        elif ty == 'stack': img = panel_stack(p, b); pos = (W / 2, H / 2 + 40)
        elif ty == 'drumroll': img = panel_drumroll(p); dim = 0.3
        elif ty == 'bigodds': img = panel_bigodds(p, b); pos = (W / 2, H / 2 + 120); dim = 0.1
        elif ty == 'question': img = panel_question(p, b); dim = 0.3
        elif ty == 'reason': img = panel_reason(p, b)
        elif ty == 'jpng': img = panel_jpng(p)
        elif ty == 'recap': img = panel_recap(p); dim = 0.3
        elif ty == 'niue': img = panel_niue(p); pos = (W / 2, H / 2 + 160); dim = 0.1
        elif ty == 'outro': img = panel_outro(p); dim = 0.35
        elif ty == 'timemachine':
            tm = last_before(TMS, t)
            if tm is None: continue
            nxt = [x for x in TMS if x['t'] > tm['t']]
            te = nxt[0]['t'] if nxt else b['te']
            img = tm_panel(tm['kind'], t - tm['t'])
            p = t - tm['t']; dim = 0.35; pos = (W / 2, H / 2 + 50)
            if img is not None: out.append((img, p, te - t, pos, dim))
            continue
        if img is not None: out.append((img, p, b['te'] - t, pos, dim))
    return out

def clip_fade(t):
    """1 when no country is speaking, 0 during a clip (panels step aside)"""
    for c in CLIPS:
        if c['t0'] - 0.35 <= t < c['t1'] + 0.3:
            a = clamp((t - (c['t0'] - 0.35)) / 0.25); b = clamp(((c['t1'] + 0.3) - t) / 0.25)
            return 1 - min(a, b)
    return 1.0

# ------------------------------------------------------------------ frame
def render_frame(t):
    cam = camera(t)
    frame = draw_map(t, cam)
    cx, cy, s = cam
    # ghost Mexico over Greenland
    for e in FOCUS:
        if e.get('ghost') and e['t'] <= t < e['t'] + 7.5:
            g = COUNTRIES[e['ghost']]; tgt = COUNTRIES[e['isos'][0]]
            u = ease_io((t - e['t'] - 0.8) / 1.6)
            dx = (tgt.eye[0] - g.eye[0]) * u; dy = (tgt.eye[1] - g.eye[1]) * u
            ov = frame.copy()
            for pr in g.parts:
                pts = poly_pts([r + [dx, dy] for r in pr[:1]], cam)
                cv2.fillPoly(ov, pts, (255, 255, 255), cv2.LINE_AA, shift=3)
                cv2.polylines(ov, pts, True, INK, 3, cv2.LINE_AA, shift=3)
            a = 0.55 * clamp((t - e['t'] - 0.4) / 0.4) * clamp((e['t'] + 7.5 - t) / 0.4)
            frame[:] = (ov * a + frame * (1 - a)).astype(np.uint8)
            sx, sy = w2s(g.eye[0] + dx, g.eye[1] + dy, cam)
            lab = Image.new('RGBA', (300, 60), (0, 0, 0, 0)); dl = ImageDraw.Draw(lab)
            dl.text((150, 30), 'MEXICO', font=fnt('T', 40), fill=WHITE, anchor='mm', stroke_width=5, stroke_fill=INK)
            blit(frame, np_rgba(lab), sx, sy + 40, a / 0.55)
    # region highlight
    for b in BEATS:
        if b['type'] == 'region' and b['t'] <= t < b['te']:
            a = clamp((t - b['t']) / 0.4) * clamp((b['te'] - t) / 0.4)
            ov = frame.copy()
            for iso in REG.get(b['region'], []):
                c = COUNTRIES.get(iso)
                if not c: continue
                for pr in c.parts:
                    pts = poly_pts(pr[:1], cam)
                    cv2.polylines(ov, pts, True, YEL, 5, cv2.LINE_AA, shift=3)
            # dim the rest
            frame[:] = (ov * a + frame * (1 - a)).astype(np.uint8)
    # intro pings
    for b in BEATS:
        if b['type'] == 'pings' and b['t'] <= t < b['te'] + 1.3:
            draw_pings(frame, t, b['t'], b['te'], cam)
    # eyes on lit countries + confetti
    spk = clip_at(t)
    foc = focus_at(t)
    fx, fy = W / 2, H / 2
    if foc and foc['isos'][0] in COUNTRIES:
        fx, fy = w2s(*COUNTRIES[foc['isos'][0]].eye, cam)
    for iso, c in COUNTRIES.items():
        al, sc = lit_alpha(iso, t)
        if al < 0.6 or not c.parts: continue
        x0, y0, x1, y1 = c.pbox[c.big]
        pw = (x1 - x0) * s; ph = (y1 - y0) * s
        size = math.sqrt(max(c.parea[c.big], 1e-9)) * s
        if size < 26: continue
        ex, ey = w2s(*c.eye, cam)
        if not (-60 < ex < W + 60 and -60 < ey < H + 60): continue
        r = clamp(size * 0.075, 4, 46)
        speaking = spk is not None and spk['iso'] == iso
        mouth = 0.0
        if speaking:
            i = int((t - spk['t0']) * FPS)
            if 0 <= i < len(spk['amp']): mouth = clamp(spk['amp'][i] * 9)
        look = (clamp((fx - ex) / 600, -1, 1), clamp((fy - ey) / 600, -1, 1))
        if foc and iso in foc['isos']: look = (0.2 * math.sin(t * 1.3), 0.15)
        eyes(frame, ex, ey, r * sc * (1.15 if speaking else 1.0), look, blink_amount(t, hsh(iso)), 1.0, mouth)
    # badges for tiny focused countries
    if foc:
        for iso in foc['isos']:
            c = COUNTRIES.get(iso)
            if not c: continue
            size = math.sqrt(max(c.area, 1e-12)) * s if c.parts else 0
            if size >= 26 and iso != 'VAT': continue
            ex, ey = w2s(*c.eye, cam)
            u = ease_back(clamp((t - foc['t'] - 0.1) / 0.45), 2.4)
            R = 46
            if u > 0:
                # pulse ring
                pr = (t - foc['t']) % 1.6 / 1.6
                cv2.circle(frame, (int(ex * 8), int(ey * 8)), int((R + 10 + 60 * pr) * 8), WHITE, 3, cv2.LINE_AA, shift=3) if pr < 0.9 else None
                b = badge_cached(FLAG2.get(iso, 'xx'), R).copy()
                bc = b.shape[0] / 2
                speaking = spk is not None and spk['iso'] == iso
                mouth = 0.0
                if speaking:
                    i = int((t - spk['t0']) * FPS)
                    if 0 <= i < len(spk['amp']): mouth = clamp(spk['amp'][i] * 9)
                tmp = b[..., :3].copy(); eyes(tmp, bc, bc - 4, 9, (0.2 * math.sin(t), 0), blink_amount(t, hsh(iso)), 1.0, mouth)
                b[..., :3] = np.where(b[..., 3:4] > 0, tmp, b[..., :3])
                blit(frame, b, ex, ey, 1.0, u)
    # confetti on featured pops
    for e in FOCUS:
        lt = e['t'] + 0.25
        if lt <= t < lt + 1.3:
            for iso in e['isos']:
                c = COUNTRIES.get(iso)
                if not c: continue
                ex, ey = w2s(*c.eye, cam)
                confetti(frame, t, lt, ex, ey, FLAG2.get(iso, 'xx'), 60 if e.get('final') else 34, 1.6 if e.get('final') else 1.0)
    # India final: everything lit sparkle
    # ---- panels
    panels = panel_for(t)
    cf = clip_fade(t)
    dimv = 0.0
    for img, p, rem, pos, dim in panels:
        a = clamp(p / 0.2) * clamp(rem / 0.22)
        dimv = max(dimv, dim * a * cf)
    if dimv > 0.01: frame[:] = (frame * (1 - dimv)).astype(np.uint8)
    # ---- HUD
    draw_hud(frame, t, cam, spk)
    for img, p, rem, pos, dim in panels:
        sc = (0.15 + 0.85 * ease_back(p / 0.35, 2.0)) if p < 0.35 else (0.85 + 0.15 * clamp(rem / 0.22))
        a = clamp(p / 0.15) * clamp(rem / 0.22) * cf
        sc *= 1 + 0.012 * math.sin(p * 2.2)
        blit(frame, np_rgba(img), pos[0], pos[1] + (1 - cf) * 40, a, sc)
    # round card
    for r in ROUNDS:
        if r['t'] - 0.1 <= t < r['t'] + 1.9:
            p = t - r['t'] + 0.1
            sc = ease_back(p / 0.35, 2.2) if p < 0.35 else 1.0
            a = clamp((r['t'] + 1.9 - t) / 0.25)
            blit(frame, ui_round_card(r['num'], r['title']), W / 2, H / 2 - 20 - (1 - a) * 200, a, sc)
    # speech bubble
    if spk:
        c = COUNTRIES.get(spk['iso'])
        u = ease_back(clamp((t - spk['t0'] + 0.15) / 0.3), 2.0)
        frac = (t - spk['t0']) / max(0.3, (spk['t1'] - spk['t0']) * 0.85)
        bimg = bubble(spk['text'], frac)
        if c:
            ex, ey = w2s(*c.eye, cam)
            size = math.sqrt(max(c.area, 1e-12)) * s if c.parts else 0
            off = 70 if size < 26 or spk['iso'] == 'VAT' else clamp(size * 0.12, 40, 120)
            bx = clamp(ex - 40, 40, W - bimg.shape[1] - 40); by = clamp(ey - off - bimg.shape[0], 120, H - 260)
        else:
            bx, by = W / 2 - bimg.shape[1] / 2, H / 2 - 200
        blit(frame, bimg, bx, by, clamp(u * 2), max(0.05, u), anchor=(0, 0))
    return frame

def counted_pct(t):
    tot = 0
    for iso, lt in LIGHT.items():
        if lt is not None and lt <= t: tot += BIRTHS.get(iso, 0)
    return tot / WORLD * 100

def odds_now(t):
    e = focus_at(t)
    if not e: return None
    iso = e['isos'][0]
    b = BIRTHS.get(iso)
    if not b: return None
    new = WORLD / b
    prev = None
    for f in FOCUS:
        if f['t'] < e['t'] and BIRTHS.get(f['isos'][0]): prev = WORLD / BIRTHS[f['isos'][0]]
    u = ease_out((t - e['t'] - 0.2) / 0.9)
    if prev is None: prev = new * 3
    return math.exp(math.log(prev) + (math.log(new) - math.log(prev)) * u)

def draw_hud(frame, t, cam, spk):
    intro_end = ROUNDS[0]['t'] - 0.3
    tm = [b for b in BEATS if b['type'] == 'timemachine'][0]
    in_tm = tm['t'] <= t < tm['te']
    hud_a = clamp((t - intro_end) / 0.4) if t < ROUNDS[0]['t'] + 2 else 1.0
    if in_tm: hud_a *= clamp((tm['t'] + 0.3 - t) / 0.3) + clamp((t - tm['te'] + 0.3) / 0.3)
    endb = [b for b in BEATS if b['type'] == 'outro'][0]
    if t > endb['t']: hud_a *= clamp((endb['t'] + 0.4 - t) / 0.4)
    # ticker (always, from the start)
    n = int(4.2 * t)
    tk = ui_ticker(n)
    blit(frame, tk, 26, H - 24, 1.0 if t > 0.5 else clamp(t / 0.5), 1.0, anchor=(0, 1))
    if hud_a <= 0.01:
        if in_tm:
            y = year_at(t)
            yi = ui_year(y, y > 2026.5)
            a = clamp((t - tm['t']) / 0.3) * clamp((tm['te'] - t) / 0.3)
            blit(frame, np_rgba(yi), W / 2, 24, a, 1.0, anchor=(0.5, 0))
        return
    r = last_before(ROUNDS, t)
    if r and t > r['t'] + 1.5:
        blit(frame, ui_pill(r['num'], r['title']), 22, 20, hud_a, 1.0, anchor=(0, 0))
    o = odds_now(t)
    pct = counted_pct(t)
    blit(frame, ui_counter(-1 if o is None else int(round(o * 10)), int(round(pct * 100)), 'YOUR ODDS OF BEING BORN HERE'),
         W - 22, 20, hud_a, 1.0, anchor=(1, 0))
    e = focus_at(t)
    if e:
        u = ease_back(clamp((t - e['t'] - 0.15) / 0.35), 2.0)
        x = 26 + tk.shape[1] + 10
        for iso in e['isos']:
            cimg = ui_country(iso)
            blit(frame, cimg, x, H - 24, hud_a, max(0.05, u), anchor=(0, 1))
            x += cimg.shape[1] + 8
    # up next
    nxt = []
    for f in FOCUS:
        if f['t'] > t:
            for iso in f['isos']:
                f2 = FLAG2.get(iso)
                if f2 and flag(f2) is not None and f2 not in nxt: nxt.append(f2)
        if len(nxt) >= 3: break
    if nxt and t > ROUNDS[0]['t']:
        blit(frame, ui_next(tuple(nxt[:3])), W - 22, H - 24, hud_a, 1.0, anchor=(1, 1))

# ------------------------------------------------------------------ main
def main():
    mode = sys.argv[1]
    if mode == 'still':
        t = float(sys.argv[2]); fr = render_frame(t)
        cv2.imwrite(sys.argv[3], fr[:, :, ::-1])
    elif mode == 'sheet':
        t0, t1, st, out = float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), sys.argv[5]
        ims = []
        for t in np.arange(t0, t1, st):
            f = cv2.resize(render_frame(float(t)), (640, 360), interpolation=cv2.INTER_AREA)
            cv2.putText(f, f'{t:.2f}', (6, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
            ims.append(f)
        cols = 3
        while len(ims) % cols: ims.append(np.zeros_like(ims[0]))
        rows = [np.hstack(ims[i:i + cols]) for i in range(0, len(ims), cols)]
        cv2.imwrite(out, np.vstack(rows)[:, :, ::-1], [cv2.IMWRITE_JPEG_QUALITY, 85])
    elif mode == 'video':
        out, t0, t1 = sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
        f0, f1 = int(t0 * FPS), min(int(t1 * FPS), TL['frames'])
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                              '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '10',
                              '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
        for f in range(f0, f1):
            p.stdin.write(render_frame(f / FPS).tobytes())
        p.stdin.close(); p.wait()
        if p.returncode: sys.exit(p.returncode)

if __name__ == '__main__':
    main()
