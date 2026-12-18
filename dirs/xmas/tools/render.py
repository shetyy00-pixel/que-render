# GeoCrazy · Where is Christmas banned?  (16:9, 1920x1080 @60)
# Usage:
#   python3 render.py video OUT.mp4 [t0 t1]   (frames int(t0*FPS) .. int(t1*FPS)-1)
#   python3 render.py still T OUT.png
#   python3 render.py sheet OUT.jpg t1 t2 ...
import sys, os, json, math, functools, subprocess, re, zlib
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import story as S

ROOT = '/home/claude/xmas'
DATA = f'{ROOT}/data'
W, H, FPS = 1920, 1080, 60
TL = json.load(open(f'{ROOT}/out/timeline.json'))
TOTAL = TL['total']
VIS = TL['visits']; BEATS = TL['beats']; LINES = TL['lines']; CLIPS = TL['clips']
cv2.setNumThreads(2)

def norm(w): return re.sub(r"[^a-z0-9']", '', w.lower())
def wt(n, key, occ=1):
    k = 0
    for w in LINES[str(n)]['words']:
        if norm(w['w']).startswith(key):
            k += 1
            if k == occ: return w['t0']
    raise KeyError((n, key))
def LT0(n): return LINES[str(n)]['t0']
def LT1(n): return LINES[str(n)]['t1']

# ------------------------------------------------------------------ easing
def clamp(x, a=0.0, b=1.0): return a if x < a else (b if x > b else x)
def ease_io(x):
    x = clamp(x); return 4 * x * x * x if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
def ease_out(x):
    x = clamp(x); return 1 - (1 - x) ** 3
def ease_in(x):
    x = clamp(x); return x * x * x
def ease_back(x, s=1.70158):
    x = clamp(x); x -= 1; return x * x * ((s + 1) * x + s) + 1
def lerp(a, b, u): return a + (b - a) * u
def popk(t, t0, din=0.24, s=2.4):
    if t < t0: return 0.0
    return ease_back((t - t0) / din, s)
def fade(t, a, b, fin=0.2, fout=0.2):
    if t < a or t > b + fout: return 0.0
    return min(clamp((t - a) / fin), 1 - clamp((t - b) / fout))

# ------------------------------------------------------------------ projection & geometry
A1, A2, A3, A4 = 1.340264, -0.081106, 0.000893, 0.003796
M_ = math.sqrt(3) / 2
def proj(lon, lat):
    lon = np.radians(np.asarray(lon, np.float64)); lat = np.radians(np.asarray(lat, np.float64))
    th = np.arcsin(M_ * np.sin(lat)); t2 = th * th; t6 = t2 ** 3
    x = 2 * math.sqrt(3) * lon * np.cos(th) / (3 * (9 * A4 * t6 * t2 + 7 * A3 * t6 + 3 * A2 * t2 + A1))
    y = th * (A1 + A2 * t2 + A3 * t6 + A4 * t6 * t2)
    return x * 1000, y * 1000
TXM, TYM = 2712.0, 1320.0

ALIAS = {'SDS': 'SSD', 'PSX': 'PSE', 'SOL': 'SOM', 'CYN': 'CYP'}
def _load_world():
    gj = json.load(open(f'{DATA}/world.json'))
    polys = []
    for f in gj['features']:
        iso = f['properties']['id']; iso = ALIAS.get(iso, iso); g = f['geometry']
        rings = [g['coordinates'][0]] if g['type'] == 'Polygon' else [p[0] for p in g['coordinates']]
        for r in rings:
            a = np.asarray(r, np.float64)
            if len(a) < 3: continue
            x, y = proj(a[:, 0], a[:, 1])
            p = np.c_[x, y]
            area = 0.5 * abs(np.dot(p[:-1, 0], p[1:, 1]) - np.dot(p[1:, 0], p[:-1, 1]))
            polys.append(dict(iso=iso, p=p, bb=(p[:, 0].min(), p[:, 1].min(), p[:, 0].max(), p[:, 1].max()), area=area))
    return polys
POLYS = _load_world()
BYISO = {}
for P in POLYS: BYISO.setdefault(P['iso'], []).append(P)
PB = np.array([P['bb'] for P in POLYS])
CTRY = {c['iso']: c for c in json.load(open(f'{DATA}/countries.json'))}
ISO2 = {k: v['iso2'].lower() for k, v in CTRY.items()}
ISOS = list(CTRY)
CAT = {i: S.category(i) for i in ISOS}

def _bbc(P): return ((P['bb'][0] + P['bb'][2]) / 2, (P['bb'][1] + P['bb'][3]) / 2)
@functools.lru_cache(None)
def main_polys(iso):
    ps = BYISO[iso]
    if iso == 'RUS': ps = [p for p in ps if p['bb'][0] > proj(25, 50)[0] and p['bb'][2] < proj(179, 50)[0] + 1]
    if iso == 'NOR': ps = [p for p in ps if p['bb'][3] < proj(0, 72)[1]]
    big = max(ps, key=lambda p: p['area']); bc = _bbc(big)
    lim = 1100 if iso in ('IDN', 'PHL', 'JPN', 'CHL', 'MYS', 'USA', 'CAN') else 700
    out = [p for p in ps if p['area'] >= 0.10 * big['area'] and math.hypot(_bbc(p)[0] - bc[0], _bbc(p)[1] - bc[1]) < lim]
    if iso in ('MDV', 'TUV', 'KIR', 'MHL', 'FSM', 'PLW', 'TON', 'BHS', 'SYC', 'CPV', 'STP', 'COM', 'VUT', 'SLB', 'FJI', 'WSM', 'NRU'):
        out = [p for p in ps if math.hypot(_bbc(p)[0] - bc[0], _bbc(p)[1] - bc[1]) < 260]
    return out

@functools.lru_cache(None)
def bbox(iso):
    ps = main_polys(iso)
    if iso == 'USA': ps = [p for p in ps if p['bb'][0] > proj(-130, 40)[0] and p['bb'][1] > proj(0, 22)[1]]
    a = np.concatenate([p['p'] for p in ps])
    x0, y0, x1, y1 = a[:, 0].min(), a[:, 1].min(), a[:, 0].max(), a[:, 1].max()
    if x1 - x0 < 8: x0 -= 4; x1 += 4
    if y1 - y0 < 8: y0 -= 4; y1 += 4
    return (x0, y0, x1, y1)

@functools.lru_cache(None)
def raster(iso):
    x0, y0, x1, y1 = bbox(iso)
    k = 300 / max(x1 - x0, y1 - y0)
    w, h = int((x1 - x0) * k) + 4, int((y1 - y0) * k) + 4
    m = np.zeros((h, w), np.uint8)
    for p in main_polys(iso):
        q = np.c_[(p['p'][:, 0] - x0) * k + 2, (y1 - p['p'][:, 1]) * k + 2]
        cv2.fillPoly(m, [np.round(q * 8).astype(np.int32)], 255, cv2.LINE_AA, shift=3)
    return m, k, x0, y1

@functools.lru_cache(None)
def label_info(iso):
    """(x, y, inscribed radius) in world units"""
    m, k, x0, y1 = raster(iso)
    d = cv2.distanceTransform((m > 127).astype(np.uint8), cv2.DIST_L2, 5)
    yy, xx = np.indices(d.shape)
    cy, cx = np.average(yy, weights=m + 1e-3), np.average(xx, weights=m + 1e-3)
    score = d - 0.10 * np.hypot(xx - cx, yy - cy)
    j = np.unravel_index(np.argmax(score), d.shape)
    if d.max() == 0: j = (int(cy), int(cx))
    return x0 + (j[1] - 2) / k, y1 - (j[0] - 2) / k, max(d[j], 1.0) / k
LABEL_FIX = {'USA': (-98, 39), 'CAN': (-102, 57), 'RUS': (95, 62), 'NOR': (9, 61), 'CHL': (-71, -33), 'FRA': (2.5, 46.5),
             'GBR': (-1.8, 53), 'IDN': (113, -1.5), 'MYS': (102, 4), 'JPN': (138.5, 36.5), 'PHL': (122.5, 12.5), 'VNM': (106, 15),
             'ITA': (12.5, 42.8), 'HRV': (16, 45.6), 'NZL': (172.5, -42), 'GRC': (22, 39.5)}
@functools.lru_cache(None)
def label_point(iso):
    if iso in LABEL_FIX:
        x, y = proj(*LABEL_FIX[iso]); return float(x), float(y)
    x, y, _ = label_info(iso); return x, y
@functools.lru_cache(None)
def inr(iso):
    r = label_info(iso)[2]
    if iso in ('USA', 'CAN', 'RUS', 'CHN', 'BRA', 'AUS'): r *= 0.8
    if iso in ('CHL', 'NOR', 'VNM', 'ITA', 'JPN', 'MWI'): r *= 1.6
    return r

# ------------------------------------------------------------------ resources
FONT_T = f'{DATA}/fonts/LilitaOne-Regular.ttf'; FONT_B = f'{DATA}/fonts/Nunito.ttf'; FONT_E = f'{DATA}/fonts/NotoColorEmoji.ttf'
@functools.lru_cache(None)
def fnt(kind, size):
    if kind == 'T': return ImageFont.truetype(FONT_T, size)
    f = ImageFont.truetype(FONT_B, size)
    try: f.set_variation_by_axes([900 if kind == 'B' else 700])
    except Exception: pass
    return f
@functools.lru_cache(None)
def flag_full(iso2):
    return cv2.cvtColor(cv2.imread(f'{DATA}/flags/{iso2}.png', cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB)
@functools.lru_cache(None)
def flag_lod(iso2, w):
    f = flag_full(iso2); h = max(2, int(round(f.shape[0] * w / f.shape[1])))
    return cv2.resize(f, (w, h), interpolation=cv2.INTER_AREA)
def flag_for(iso2, need_w):
    for w in (48, 128, 320, 800):
        if w >= need_w * 1.1: return flag_lod(iso2, w)
    return flag_full(iso2)

NAVY = (20, 34, 58); INK = (24, 32, 48); WHITE = (255, 255, 255); SHADOW = (10, 18, 34)
YEL = (255, 203, 46); SKY = (64, 160, 255)
CCOL = {S.BAN: (232, 44, 56), S.RES: (255, 138, 22), S.PAST: (150, 84, 236), S.NOH: (128, 138, 158), S.HOL: (40, 182, 88)}
CDARK = {S.BAN: (196, 26, 40), S.RES: (222, 104, 0), S.PAST: (120, 56, 206), S.NOH: (92, 102, 122), S.HOL: (22, 146, 64)}
CATS = [S.BAN, S.RES, S.PAST, S.NOH, S.HOL]
HUDLAB = {S.BAN: 'BANNED', S.RES: 'RESTRICTED', S.PAST: 'BANNED BEFORE', S.NOH: 'NOT A HOLIDAY', S.HOL: 'HOLIDAY'}

def name_of(iso): return S.NAME.get(iso, CTRY[iso]['en'].upper())

# ------------------------------------------------------------------ visits & timing
for i, v in enumerate(VIS):
    bt1 = BEATS[v['beat']]['t1']
    nxt = VIS[i + 1]['t0'] if i + 1 < len(VIS) else bt1
    v['t1'] = min(nxt, bt1) if VIS[i + 1 if i + 1 < len(VIS) else i]['beat'] != v['beat'] else nxt
    gap = v['t1'] - v['t0']
    v['tr'] = min(0.62 if v['hero'] else 0.34, max(0.22, 0.55 * gap))
    v['ta'] = v['t0'] + v['tr']
VBY = {v['iso']: v for v in VIS}
FILL_T = {v['iso']: v['ta'] - 0.04 for v in VIS}
COUNT_T = sorted((v['ta'] + 0.16, v['cat']) for v in VIS)
STAMPS = {e['iso']: e['t'] for e in TL['events'] if e['type'] == 'stamp'}
BEAT_BY_KIND = {}
for b in BEATS: BEAT_BY_KIND.setdefault(b['kind'], []).append(b)
RECAP = BEAT_BY_KIND['recap'][0]
LEGEND = BEAT_BY_KIND['legend'][0]; TITLEB = BEAT_BY_KIND['title'][0]; PEW = BEAT_BY_KIND['pew'][0]
HUD_T = LEGEND['t1'] - 0.55
TINT_T0 = RECAP['t0'] + 0.5          # flags -> category colours

def current_visit(t):
    for v in VIS:
        if v['t0'] <= t < v['t1'] + 1e-6: return v
    return None

# ------------------------------------------------------------------ camera
def fitv(isos, fx=0.86, fy=0.72, cx_px=W / 2, cy_px=H / 2 + 40):
    bbs = np.array([bbox(i) for i in isos])
    x0, y0 = bbs[:, 0].min(), bbs[:, 1].min(); x1, y1 = bbs[:, 2].max(), bbs[:, 3].max()
    s = max((x1 - x0) / (W * fx), (y1 - y0) / (H * fy))
    return ((x0 + x1) / 2 - (cx_px - W / 2) * s, (y0 + y1) / 2 + (cy_px - H / 2) * s, s)
def atv(lon, lat, s, cx_px=W / 2, cy_px=H / 2):
    x, y = proj(lon, lat)
    return (float(x) - (cx_px - W / 2) * s, float(y) + (cy_px - H / 2) * s, s)

V = {}
V['world'] = atv(12, 8, 2.72, cy_px=H / 2 + 30)
V['world2'] = atv(12, 10, 2.62, cy_px=H / 2 + 50)
V['amer'] = fitv(['CAN', 'USA', 'MEX', 'BRA', 'ARG', 'CHL'], 0.80, 0.80, cy_px=600)
V['eur'] = fitv(['PRT', 'ISL', 'FIN', 'GRC', 'UKR', 'TUR'], 0.80, 0.78, cy_px=600)
V['afr'] = fitv(['MAR', 'EGY', 'ZAF', 'SOM', 'SEN'], 0.80, 0.78, cy_px=600)
V['mea'] = fitv(['EGY', 'TUR', 'IRN', 'YEM', 'OMN'], 0.80, 0.78, cy_px=600)
V['asia'] = fitv(['IND', 'JPN', 'IDN', 'KAZ', 'PAK'], 0.80, 0.78, cy_px=600)
V['fin'] = fitv(['BRN', 'PRK', 'PHL', 'CHN'], 0.80, 0.78, cy_px=600)

FOC = (700, 600)          # where the visited country's centre goes
def visit_view(iso, hero):
    x0, y0, x1, y1 = bbox(iso)
    bw, bh = x1 - x0, y1 - y0
    if hero: s = max(bw / 720, bh / 600); s = clamp(s, 0.24, 3.0)
    else: s = max(bw / 640, bh / 520); s = clamp(s, 0.80, 3.0)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    if iso in ('USA', 'CAN', 'RUS', 'NOR', 'CHL', 'IDN', 'KIR', 'FJI'):
        cx, cy = label_point(iso)
    return (cx - (FOC[0] - W / 2) * s, cy + (FOC[1] - H / 2) * s, s)
def tease_view(iso):
    x0, y0, x1, y1 = bbox(iso)
    s = clamp(max((x1 - x0) / 560, (y1 - y0) / 460), 0.21, 3.0)
    lx, ly = label_point(iso)
    return (lx, ly - 40 * s, s)   # country centred

KEYS = []   # (t0, dur, view)
for b in BEATS:
    k = b['kind']
    if k == 'tease': KEYS.append((b['t0'] - (0 if b['t0'] == 0 else 0.15), 0.0 if b['t0'] == 0 else 0.7, tease_view(b['tease'])))
    elif k == 'title': KEYS.append((b['t0'] - 0.1, 1.25, V['world']))
    elif k == 'round': KEYS.append((b['t0'], 1.0, V[b['view']]))
    elif k == 'recap': KEYS.append((b['t0'], 1.4, V['world2']))
for v in VIS: KEYS.append((v['t0'], v['tr'], visit_view(v['iso'], v['hero'])))
KEYS.sort(key=lambda k: k[0])
KT = [k[0] for k in KEYS]
KRATE = []
for _i, (_t0, _d, _v) in enumerate(KEYS):
    hold = (KEYS[_i + 1][0] if _i + 1 < len(KEYS) else TOTAL) - _t0 - _d
    KRATE.append(min(0.022, 0.12 / max(hold, 1.0)))

def _drift(view, u, rate=0.022):
    cx, cy, s = view
    return (cx, cy, s * math.exp(-rate * max(0.0, u)))

def _key_state(i, t, start):
    t0, dur, v = KEYS[i]
    tgt = _drift(v, t - t0 - dur, KRATE[i])
    if start is None or t >= t0 + dur or dur <= 0: return tgt
    a = start
    e = ease_io((t - t0) / dur)
    ls = math.log(a[2]) * (1 - e) + math.log(tgt[2]) * e
    d = math.hypot(tgt[0] - a[0], tgt[1] - a[1]) / max(a[2], tgt[2]) / W
    ls += 0.42 * min(1.3, d) * math.sin(math.pi * e)
    ep = ease_io(clamp(((t - t0) / dur - 0.04) / 0.92))
    return (a[0] * (1 - ep) + tgt[0] * ep, a[1] * (1 - ep) + tgt[1] * ep, math.exp(ls))
KSTART = [None]
for _i in range(1, len(KEYS)):
    KSTART.append(_key_state(_i - 1, KEYS[_i][0], KSTART[_i - 1]))
def cam_raw(t):
    import bisect
    i = max(0, bisect.bisect_right(KT, t) - 1)
    return _key_state(i, t, KSTART[i])

SHAKES = [(t + 0.17, 16) for t in STAMPS.values()]
def camera(t):
    cx, cy, s = cam_raw(round(t, 5))
    dx = dy = 0.0
    for ts, amp in SHAKES:
        u = t - ts
        if 0 <= u < 0.35:
            k = amp * math.exp(-u * 10)
            dx += k * math.sin(u * 83); dy += k * math.cos(u * 71)
    return (cx - dx * s, cy + dy * s, s)
def w2s(x, y, cam):
    cx, cy, s = cam
    return W / 2 + (np.asarray(x) - cx) / s, H / 2 - (np.asarray(y) - cy) / s

# ------------------------------------------------------------------ map base
OCEAN_EDGE = (18, 53, 95)
TEX = [(0.34, 'tex_near'), (0.68, 'tex_mid'), (1.36, 'tex_far')]
_TEXC = {}
def _tex(i):
    if i not in _TEXC:
        t = cv2.cvtColor(cv2.imread(f'{DATA}/{TEX[i][1]}.jpg', cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB)
        upp = TEX[i][0]; h, w = t.shape[:2]
        lat = np.linspace(-90, 90, 2001); xm, ym = proj(np.full_like(lat, 180.0), lat)
        ys = TYM - (np.arange(h) + 0.5) * upp
        xmax = np.interp(ys, ym, xm)
        for r in range(h):
            k = int((TXM - xmax[r]) / upp) + 2
            if k > 0:
                t[r, :k] = OCEAN_EDGE; t[r, w - k:] = OCEAN_EDGE
        _TEXC[i] = t
    return _TEXC[i]
@functools.lru_cache(None)
def _far_small():
    t = _tex(2); return cv2.resize(t, (t.shape[1] // 2, t.shape[0] // 2), interpolation=cv2.INTER_AREA)
def _vignette():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.hypot((xx - W / 2) / W, (yy - H / 2) / H * 0.75)
    return (256 * (1.0 - 0.32 * np.clip(r / 0.62, 0, 1) ** 2)).astype(np.uint16)[..., None]
VIG = _vignette()

def draw_map(img, cam):
    cx, cy, s = cam
    i = 0 if s < 0.68 else (1 if s < 1.36 else 2)
    upp = TEX[i][0]; tex = _tex(i)
    if s > 2.72: upp, tex = 2.72, _far_small()
    k = s / upp
    x0 = (cx - W / 2 * s + TXM) / upp; y0 = (TYM - (cy + H / 2 * s)) / upp
    M = np.float32([[k, 0, x0 + 0.5 * k - 0.5], [0, k, y0 + 0.5 * k - 0.5]])
    cv2.warpAffine(tex, M, (W, H), dst=img, flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP,
                   borderMode=cv2.BORDER_CONSTANT, borderValue=OCEAN_EDGE)

def visible_polys(cam, pad=40):
    cx, cy, s = cam
    vx0, vx1 = cx - (W / 2 + pad) * s, cx + (W / 2 + pad) * s; vy0, vy1 = cy - (H / 2 + pad) * s, cy + (H / 2 + pad) * s
    vis = (PB[:, 2] > vx0) & (PB[:, 0] < vx1) & (PB[:, 3] > vy0) & (PB[:, 1] < vy1)
    return np.nonzero(vis)[0]

def spoly(P, cam):
    cx, cy, s = cam
    p = P['p']; n = len(p); step = 1
    if s > 2 and n > 120: step = 4
    elif s > 0.9 and n > 300: step = 2
    q = p[::step]
    return np.round(np.c_[W / 2 + (q[:, 0] - cx) / s, H / 2 - (q[:, 1] - cy) / s] * 8).astype(np.int32)

def borders(img, cam, idx):
    pl = []; s = cam[2]
    for kk in idx:
        bb = POLYS[kk]['bb']
        if (bb[2] - bb[0]) / s < 3 and (bb[3] - bb[1]) / s < 3: continue
        pl.append(spoly(POLYS[kk], cam))
    if pl:
        ov = img.copy()
        cv2.polylines(ov, pl, True, (250, 246, 232), 2 if s < 1.0 else 1, cv2.LINE_AA, shift=3)
        cv2.addWeighted(ov, 0.38, img, 0.62, 0, dst=img)

def _stripes(h, w, ox, oy, period=26, width=10):
    yy, xx = np.mgrid[0:h, 0:w]
    return (((xx + yy + ox + oy) % period) < width).astype(np.float32)

def fill_country(img, iso, cam, alpha=1.0, flash=0.0, glow=None, scale=1.0, tint=None, hatch=None, white=0.0):
    """flag fill (cover), optional tint (rgb, amount), hatch colour, glow (rgb, width, strength)"""
    polys = BYISO[iso]
    pls = [spoly(P, cam) for P in polys]
    lx, ly = w2s(*label_point(iso), cam)
    if scale != 1.0:
        c8 = np.array([lx * 8, ly * 8])
        pls = [np.round(c8 + (p - c8) * scale).astype(np.int32) for p in pls]
    a = np.concatenate(pls) / 8
    X0, Y0 = int(max(0, a[:, 0].min() - 16)), int(max(0, a[:, 1].min() - 16))
    X1, Y1 = int(min(W, a[:, 0].max() + 18)), int(min(H, a[:, 1].max() + 20))
    if X1 - X0 < 2 or Y1 - Y0 < 2: return
    ipl = [p - np.int32([X0 * 8, Y0 * 8]) for p in pls]
    hw = (Y1 - Y0, X1 - X0)
    m = np.zeros(hw, np.uint8)
    cv2.fillPoly(m, ipl, 255, cv2.LINE_AA, shift=3)
    reg = img[Y0:Y1, X0:X1]
    big = (X1 - X0) > 70 or (Y1 - Y0) > 70
    if big and alpha > 0.05:
        sh = np.zeros(hw, np.uint8)
        cv2.fillPoly(sh, [p + np.int32([4 * 8, 7 * 8]) for p in ipl], 255, cv2.LINE_AA, shift=3)
        sh = cv2.GaussianBlur(sh, (0, 0), 4)
        k = (sh.astype(np.float32) * (0.32 * alpha / 255))[..., None]
        reg[:] = (reg * (1 - k)).astype(np.uint8)
    if white > 0:
        fl = np.full(hw + (3,), 255, np.float32)
    else:
        bx0, by0, bx1, by1 = bbox(iso)
        sx0, sy1 = w2s(bx0, by0, cam); sx1, sy0 = w2s(bx1, by1, cam)
        if scale != 1.0:
            sx0 = lx + (sx0 - lx) * scale; sx1 = lx + (sx1 - lx) * scale; sy0 = ly + (sy0 - ly) * scale; sy1 = ly + (sy1 - ly) * scale
        bw, bh = max(2.0, sx1 - sx0), max(2.0, sy1 - sy0)
        f0 = flag_full(ISO2[iso]); asp = f0.shape[0] / f0.shape[1]
        need = max(bw, bh / asp)
        f = flag_for(ISO2[iso], need); fh, fw = f.shape[:2]
        sc = max(bw / fw, bh / fh)
        M = np.float32([[sc, 0, (sx0 + sx1) / 2 - fw * sc / 2 - X0], [0, sc, (sy0 + sy1) / 2 - fh * sc / 2 - Y0]])
        fl = cv2.warpAffine(f, M, (hw[1], hw[0]), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
        if big:
            fl *= np.linspace(1.06, 0.90, hw[0], dtype=np.float32)[:, None, None]
        if tint is not None:
            col, amt = tint
            base = reg.astype(np.float32) * 0.42 + np.float32(col) * 0.58 * 1.15
            fl = fl * (1 - amt) + np.clip(base, 0, 255) * amt
    if hatch is not None:
        st = _stripes(hw[0], hw[1], X0, Y0)[..., None] * 0.42
        fl = fl * (1 - st) + np.float32(hatch) * st
    if flash > 0: fl = fl * (1 - flash) + 255 * flash
    k = (m.astype(np.float32) * (alpha / 255))[..., None]
    if white > 0: k *= white
    reg[:] = np.clip(fl * k + reg * (1 - k), 0, 255).astype(np.uint8)
    if alpha > 0.3 and white == 0:
        cv2.polylines(reg, ipl, True, NAVY, 3 if big else 1, cv2.LINE_AA, shift=3)
    if glow is not None:
        col, wdt, g = glow
        if g > 0.02:
            ov = reg.copy()
            cv2.polylines(ov, ipl, True, col, wdt + 8, cv2.LINE_AA, shift=3)
            ov = cv2.GaussianBlur(ov, (0, 0), 5)
            cv2.addWeighted(ov, 0.75 * g, reg, 1 - 0.75 * g, 0, dst=reg)
            ov = reg.copy()
            cv2.polylines(ov, ipl, True, col, wdt, cv2.LINE_AA, shift=3)
            cv2.addWeighted(ov, g, reg, 1 - g, 0, dst=reg)

# ------------------------------------------------------------------ clouds
def _cloud_sprite(seed):
    rng = np.random.default_rng(seed)
    w, h = 440, 220
    m = np.zeros((h, w), np.float32)
    n = rng.integers(6, 10)
    for k in range(n):
        x = rng.uniform(90, w - 90); r = rng.uniform(42, 78) * (1.0 - abs(x - w / 2) / w)
        y = h * 0.62 - rng.uniform(0, 1) * r * 0.8
        cv2.circle(m, (int(x), int(y)), int(r), 1.0, -1, cv2.LINE_AA)
    cv2.rectangle(m, (70, int(h * 0.55)), (w - 70, int(h * 0.70)), 1.0, -1)
    m = cv2.GaussianBlur(m, (0, 0), 3)
    shade = np.linspace(1.0, 0.80, h, dtype=np.float32)[:, None]
    rgb = np.dstack([235 * shade, 242 * shade, 250 * shade])
    sh = cv2.GaussianBlur(np.roll(np.roll(m, 14, 0), 10, 1), (0, 0), 10) * 0.35
    a = np.clip(np.maximum(m * 0.92, sh), 0, 1)
    rgb = (rgb * m[..., None] + np.float32([10, 24, 48]) * (sh * (1 - m))[..., None]) / np.maximum(a, 1e-3)[..., None]
    return np.dstack([np.clip(rgb, 0, 255), a * 255]).astype(np.uint8)
CLOUD_SPR = [_cloud_sprite(s) for s in range(5)]
def _cloud_places():
    far = _tex(2); rng = np.random.default_rng(11); out = []
    while len(out) < 28:
        lon, lat = rng.uniform(-175, 178), rng.uniform(-58, 70)
        x, y = proj(lon, lat)
        px, py = int((x + TXM) / 1.36), int((TYM - y) / 1.36)
        p = far[max(0, py - 60):py + 60, max(0, px - 130):px + 130].reshape(-1, 3).astype(int)
        if len(p) > 100 and (p[:, 2] > p[:, 0] + 35).mean() > 0.985:
            out.append((float(x), float(y), int(rng.integers(5)), rng.uniform(0.55, 1.0)))
    return out
CLOUDS = _cloud_places()
def draw_clouds(img, cam, t):
    cx, cy, s = cam
    a0 = 0.55 * clamp((s - 0.45) / 0.9)
    if a0 <= 0.02: return
    for x, y, k, sz in CLOUDS:
        xx = x + 9 * t
        sx, sy = w2s(xx, y, cam)
        scl = sz * 0.42 * (2.7 / s) ** 0.45
        if -300 < sx < W + 300 and -200 < sy < H + 200:
            blit(img, CLOUD_SPR[k], sx, sy, alpha=a0, scale=scl)

# ------------------------------------------------------------------ eyes, badges
def eye_r_for(iso, s):
    return clamp(inr(iso) / s * 0.30, 5.0, 30.0)
def blink(iso, t):
    ph = (zlib.crc32(iso.encode()) % 997) / 997 * 4.0
    u = (t + ph) % 4.3
    return 1 - 0.9 * max(0.0, 1 - abs(u - 0.08) / 0.08) if u < 0.16 else 1.0
def draw_eyes(img, x, y, r, look=(0.0, 0.0), k=1.0, bl=1.0, mouth=0.0):
    if k <= 0.02: return
    r = r * k; sep = r * 1.12
    lw = max(1, int(round(r * 0.18)))
    for sgn in (-1, 1):
        ex, ey = x + sgn * sep, y
        ax, ay = r, r * 1.16 * bl
        c = (int(ex * 4), int(ey * 4))
        cv2.ellipse(img, (int((ex + 1.5) * 4), int((ey + 2.5) * 4)), (int(ax * 4), int(max(1, ay) * 4)), 0, 0, 360, SHADOW, -1, cv2.LINE_AA, shift=2)
        cv2.ellipse(img, c, (int(ax * 4), int(max(1, ay) * 4)), 0, 0, 360, WHITE, -1, cv2.LINE_AA, shift=2)
        cv2.ellipse(img, c, (int(ax * 4), int(max(1, ay) * 4)), 0, 0, 360, NAVY, lw, cv2.LINE_AA, shift=2)
        if bl > 0.35:
            px, py = ex + look[0] * r * 0.32, ey + look[1] * r * 0.32
            pr = r * 0.56
            cv2.circle(img, (int(px * 4), int(py * 4)), int(pr * 4 * min(1, bl)), NAVY, -1, cv2.LINE_AA, shift=2)
            cv2.circle(img, (int((px - pr * 0.35) * 4), int((py - pr * 0.38) * 4)), int(max(1, pr * 0.32) * 4), WHITE, -1, cv2.LINE_AA, shift=2)
    if mouth > 0.03:
        mw, mh = r * 0.75, r * 0.9 * mouth
        c = (int(x * 4), int((y + r * 1.75) * 4))
        cv2.ellipse(img, c, (int(mw * 4), int(max(1, mh) * 4)), 0, 0, 360, (60, 16, 24), -1, cv2.LINE_AA, shift=2)
        cv2.ellipse(img, c, (int(mw * 4), int(max(1, mh) * 4)), 0, 0, 360, NAVY, lw, cv2.LINE_AA, shift=2)

def _icon_pil(cat, size):
    S4 = size * 4
    im = Image.new('RGBA', (S4, S4), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse((0, 0, S4 - 1, S4 - 1), fill=NAVY)
    d.ellipse((S4 * 0.07, S4 * 0.07, S4 * 0.93, S4 * 0.93), fill=CCOL[cat])
    c = S4 / 2; u = S4 / 100; Wt = (255, 255, 255, 255)
    if cat == S.BAN:
        d.line((c - 18 * u, c - 18 * u, c + 18 * u, c + 18 * u), fill=Wt, width=int(11 * u))
        d.line((c - 18 * u, c + 18 * u, c + 18 * u, c - 18 * u), fill=Wt, width=int(11 * u))
    elif cat == S.RES:
        d.rounded_rectangle((c - 6 * u, c - 28 * u, c + 6 * u, c + 8 * u), int(5 * u), fill=Wt)
        d.ellipse((c - 7 * u, c + 15 * u, c + 7 * u, c + 29 * u), fill=Wt)
    elif cat == S.PAST:
        d.ellipse((c - 27 * u, c - 27 * u, c + 27 * u, c + 27 * u), outline=Wt, width=int(8 * u))
        d.line((c, c, c, c - 17 * u), fill=Wt, width=int(8 * u)); d.line((c, c, c + 13 * u, c + 6 * u), fill=Wt, width=int(8 * u))
    elif cat == S.NOH:
        d.rounded_rectangle((c - 26 * u, c - 20 * u, c + 26 * u, c + 26 * u), int(6 * u), outline=Wt, width=int(7 * u))
        d.rectangle((c - 26 * u, c - 20 * u, c + 26 * u, c - 6 * u), fill=Wt)
        d.line((c - 13 * u, c - 30 * u, c - 13 * u, c - 16 * u), fill=Wt, width=int(7 * u)); d.line((c + 13 * u, c - 30 * u, c + 13 * u, c - 16 * u), fill=Wt, width=int(7 * u))
        for gx in (-12, 0, 12):
            for gy in (5, 16): d.rectangle((c + (gx - 3) * u, c + (gy - 3) * u, c + (gx + 3) * u, c + (gy + 3) * u), fill=Wt)
    else:
        for (yy, ww) in ((-30, 14), (-14, 22), (2, 30)):
            d.polygon([(c, c + (yy - 2) * u), (c - ww * u, c + (yy + 18) * u), (c + ww * u, c + (yy + 18) * u)], fill=Wt)
        d.rectangle((c - 5 * u, c + 20 * u, c + 5 * u, c + 31 * u), fill=Wt)
    return im.resize((size, size), Image.LANCZOS)
@functools.lru_cache(maxsize=256)
def icon_img(cat, size):
    return np.asarray(_icon_pil(cat, int(size))).copy()

# ------------------------------------------------------------------ sprites / UI helpers
def tw(s, font):
    b = font.getbbox(s); return b[2] - b[0]
def np_rgba(im): return np.asarray(im, dtype=np.uint8).copy()

def blit(dst, rgba, x, y, alpha=1.0, scale=1.0, anchor=(0.5, 0.5), rot=0.0, sx=1.0):
    if alpha <= 0.003 or scale <= 0.01: return
    if abs(scale - 1) > 0.002 or abs(sx - 1) > 0.002:
        h, w = rgba.shape[:2]
        nw, nh = max(1, int(round(w * scale * sx))), max(1, int(round(h * scale)))
        rgba = cv2.resize(rgba, (nw, nh), interpolation=cv2.INTER_AREA if scale < 1 else cv2.INTER_LINEAR)
    if abs(rot) > 0.2:
        h, w = rgba.shape[:2]
        d = int(math.hypot(w, h)) + 2
        pad = np.zeros((d, d, 4), np.uint8); pad[(d - h) // 2:(d - h) // 2 + h, (d - w) // 2:(d - w) // 2 + w] = rgba
        Mr = cv2.getRotationMatrix2D((d / 2, d / 2), rot, 1.0)
        rgba = cv2.warpAffine(pad, Mr, (d, d), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0))
    h, w = rgba.shape[:2]
    x0 = int(round(x - anchor[0] * w)); y0 = int(round(y - anchor[1] * h))
    X0, Y0 = max(0, x0), max(0, y0); X1, Y1 = min(dst.shape[1], x0 + w), min(dst.shape[0], y0 + h)
    if X1 <= X0 or Y1 <= Y0: return
    src = rgba[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]
    a = src[..., 3:4].astype(np.float32) * (alpha / 255.0)
    d = dst[Y0:Y1, X0:X1]
    d[:] = (src[..., :3] * a + d * (1 - a)).astype(np.uint8)

def soft(rgba, k):
    """blurred copy of a sprite (for blur-in / blur-out)"""
    if k < 0.5: return rgba
    r = int(k) * 2 + 1
    return cv2.GaussianBlur(rgba, (r, r), 0)

def panel(w, h, out=NAVY, r=20, ow=4, shadow=(5, 7), fill=WHITE):
    """our card style: white, outline, hard offset shadow"""
    pad = 14
    im = Image.new('RGBA', (int(w + 2 * pad + shadow[0]), int(h + 2 * pad + shadow[1])), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((pad + shadow[0], pad + shadow[1], pad + w + shadow[0], pad + h + shadow[1]), r, fill=SHADOW + (255,))
    d.rounded_rectangle((pad, pad, pad + w, pad + h), r, fill=fill, outline=out, width=ow)
    return im, pad

def flag_pil(iso2, w, h, r=8, border=3):
    f = Image.fromarray(cv2.resize(flag_full(iso2), (w, h), interpolation=cv2.INTER_AREA)).convert('RGBA')
    m = Image.new('L', (w, h), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), r, fill=255)
    f.putalpha(m)
    fr = Image.new('RGBA', (w + 2 * border, h + 2 * border), (0, 0, 0, 0))
    ImageDraw.Draw(fr).rounded_rectangle((0, 0, w + 2 * border - 1, h + 2 * border - 1), r + border, fill=NAVY)
    fr.alpha_composite(f, (border, border))
    return fr

@functools.lru_cache(maxsize=256)
def outlined_text(txt, size, col=WHITE, kind='T', stroke=None, shadow=True, maxw=1700):
    f = fnt(kind, size)
    while tw(txt, f) > maxw and size > 20:
        size -= 2; f = fnt(kind, size)
    st = stroke if stroke is not None else max(3, size // 9)
    b = f.getbbox(txt)
    w = b[2] - b[0] + 2 * st + 16; h = int(size * 1.35) + 2 * st + 14
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    x = w / 2; y = h / 2
    if shadow:
        d.text((x + max(3, size // 16), y + max(4, size // 11)), txt, font=f, fill=SHADOW, anchor='mm', stroke_width=st, stroke_fill=SHADOW)
    d.text((x, y), txt, font=f, fill=col, anchor='mm', stroke_width=st, stroke_fill=NAVY)
    return np_rgba(im)

@functools.lru_cache(maxsize=4)
def calendar_img(size, mon='DEC', day='24'):
    im = Image.new('RGBA', (220, 230), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((14, 22, 214, 226), 26, fill=SHADOW)
    d.rounded_rectangle((6, 12, 206, 216), 26, fill=WHITE, outline=NAVY, width=6)
    d.rounded_rectangle((6, 12, 206, 80), 26, fill=(232, 44, 56), outline=NAVY, width=6)
    d.rectangle((12, 56, 200, 80), fill=(232, 44, 56)); d.line((8, 80, 204, 80), fill=NAVY, width=6)
    d.text((106, 48), mon, font=fnt('T', 50), fill=WHITE, anchor='mm')
    d.text((106, 150), day, font=fnt('T', 108), fill=INK, anchor='mm')
    for x in (56, 156): d.rounded_rectangle((x - 9, 0, x + 9, 34), 8, fill=NAVY)
    k = size / 230
    return np_rgba(im.resize((int(220 * k), int(230 * k)), Image.LANCZOS))

@functools.lru_cache(maxsize=64)
def emoji_img(e, size=96):
    if e.startswith('CAL:DEC:24'): _, m, dd = e.split(':'); return calendar_img(size, m, dd)
    f = ImageFont.truetype(FONT_E, 109)
    im = Image.new('RGBA', (180, 180), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.text((90, 90), e, font=f, embedded_color=True, anchor='mm')
    im = im.crop(im.getbbox())
    k = size / max(im.size)
    im = im.resize((max(1, int(im.size[0] * k)), max(1, int(im.size[1] * k))), Image.LANCZOS)
    # white sticker outline
    pad = 10
    base = Image.new('RGBA', (im.size[0] + 2 * pad, im.size[1] + 2 * pad), (0, 0, 0, 0))
    a = np.zeros((base.size[1], base.size[0]), np.uint8); a[pad:pad + im.size[1], pad:pad + im.size[0]] = np.asarray(im)[..., 3]
    a = cv2.dilate(a, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13)))
    sh = np.roll(np.roll(a, 4, 0), 3, 1)
    out = np.zeros((base.size[1], base.size[0], 4), np.uint8)
    out[..., :3] = SHADOW; out[..., 3] = (sh > 128) * 255
    wl = a > 100
    out[wl, :3] = 255; out[wl, 3] = 255
    o = Image.fromarray(out); o.alpha_composite(im, (pad, pad))
    return np_rgba(o)

# ------------------------------------------------------------------ HUD
HUD_W, HUD_H = 1480, 80
HUD_X, HUD_Y = (W - HUD_W) / 2, 22
SEG_W = 232
def seg_x(i): return HUD_X + 22 + i * SEG_W
@functools.lru_cache(None)
def hud_base():
    im, pad = panel(HUD_W, HUD_H, r=24)
    d = ImageDraw.Draw(im)
    for i, c in enumerate(CATS):
        x = 22 + i * SEG_W + pad
        im.alpha_composite(Image.fromarray(icon_img(c, 48)), (int(x), int(pad + HUD_H / 2 - 24)))
        d.text((x + 58, pad + 13), HUDLAB[c], font=fnt('B', 17), fill=CDARK[c], anchor='lt')
        if i < 4: d.line((x + SEG_W - 14, pad + 16, x + SEG_W - 14, pad + HUD_H - 16), fill=(222, 226, 234), width=2)
    xr = pad + 22 + 5 * SEG_W + 8
    d.rounded_rectangle((xr, pad + 12, pad + HUD_W - 18, pad + HUD_H - 12), 16, fill=(236, 240, 246))
    return np_rgba(im), pad
@functools.lru_cache(maxsize=1024)
def num_img(n, size=34, col=INK):
    f = fnt('T', size)
    im = Image.new('RGBA', (tw(str(n), f) + 12, int(size * 1.3)), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((6, size * 0.65), str(n), font=f, fill=col, anchor='lm')
    return np_rgba(im)
@functools.lru_cache(maxsize=512)
def total_img(n):
    f = fnt('T', 34); f2 = fnt('B', 16)
    s1 = f'{n}'; s2 = '/195'
    im = Image.new('RGBA', (260, 60), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    w1 = tw(s1, f)
    d.text((10, 26), s1, font=f, fill=INK, anchor='lm')
    d.text((14 + w1, 32), s2, font=fnt('T', 22), fill=(110, 120, 140), anchor='lm')
    d.text((10, 52), 'COUNTRIES', font=f2, fill=(110, 120, 140), anchor='lm')
    return np_rgba(im)

def counts_at(t):
    c = {k: 0 for k in CATS}; last = {k: -9 for k in CATS}; n = 0
    for tt_, cat in COUNT_T:
        if tt_ <= t: c[cat] += 1; last[cat] = tt_; n += 1
        else: break
    return c, last, n

def draw_hud(img, t, a=1.0, yoff=0.0):
    base, pad = hud_base()
    blit(img, base, HUD_X - pad, HUD_Y - pad + yoff, alpha=a, anchor=(0, 0))
    c, last, n = counts_at(t)
    for i, cat in enumerate(CATS):
        u = t - last[cat]
        bump = 1 + 0.45 * math.exp(-u * 9) * (u >= 0) if u < 0.6 else 1.0
        x = seg_x(i) + 58; y = HUD_Y + HUD_H / 2 + 12 + yoff
        blit(img, num_img(c[cat]), x - 6, y, alpha=a, scale=bump, anchor=(0, 0.5))
        if u < 0.35:
            # flash ring around the icon
            rr = int(24 + 40 * u)
            ov = img.copy(); cv2.circle(ov, (int(seg_x(i) + 24), int(HUD_Y + HUD_H / 2 + yoff)), rr, CCOL[cat], 4, cv2.LINE_AA)
            k = (1 - u / 0.35) * a; cv2.addWeighted(ov, k, img, 1 - k, 0, dst=img)
    xr = HUD_X + 22 + 5 * SEG_W + 16
    blit(img, total_img(n), xr, HUD_Y + 9 + yoff, alpha=a, anchor=(0, 0))
    # progress bar under the counter (segmented by category in visit order)
    bx0, bx1 = HUD_X + 26, HUD_X + HUD_W - 26; by = HUD_Y + HUD_H - 4 + yoff
    if a > 0.05:
        ov = img.copy()
        cv2.rectangle(ov, (int(bx0), int(by - 3)), (int(bx1), int(by + 3)), (220, 226, 236), -1)
        x = bx0; step = (bx1 - bx0) / 195
        for tt_, cat in COUNT_T[:n]:
            cv2.rectangle(ov, (int(x), int(by - 3)), (int(x + step + 1), int(by + 3)), CCOL[cat], -1); x += step
        cv2.addWeighted(ov, a, img, 1 - a, 0, dst=img)

# ------------------------------------------------------------------ country card
CARD_X = 1110
@functools.lru_cache(maxsize=256)
def card_parts(iso, tease=False):
    cat = CAT[iso]
    head, bullets = S.card_lines(iso)
    w = 600
    f_name = fnt('T', 50)
    name = '???' if tease else name_of(iso)
    while tw(name, f_name) > w - 190 and f_name.size > 26: f_name = fnt('T', f_name.size - 2)
    h = 128 + (46 if head and not tease else 0) + (len(bullets) * 38 if not tease else 0) + 12
    if tease: h = 128
    col = (255, 255, 255) if tease else CCOL[cat]
    im, pad = panel(w, h, out=NAVY, r=22, ow=4)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((pad + 4, pad + 4, pad + w - 4, pad + h - 4), 18, outline=col, width=5)
    if tease:
        q = Image.new('RGBA', (122, 82), (0, 0, 0, 0)); dq = ImageDraw.Draw(q)
        dq.rounded_rectangle((0, 0, 121, 81), 10, fill=NAVY); dq.rounded_rectangle((3, 3, 118, 78), 8, fill=(60, 74, 104))
        dq.text((61, 42), '?', font=fnt('T', 60), fill=WHITE, anchor='mm')
        im.alpha_composite(q, (pad + 22, pad + 22))
    else:
        im.alpha_composite(flag_pil(ISO2[iso], 116, 78), (pad + 22, pad + 22))
    d.text((pad + 162, pad + 46), name, font=f_name, fill=INK, anchor='lm')
    return np_rgba(im), pad, w, h, head, bullets

@functools.lru_cache(maxsize=16)
def pill_img(cat, tease=False):
    txt = 'TOP SECRET' if tease else S.PILL[cat]
    f = fnt('T', 26)
    w = tw(txt, f) + 64; h = 40
    im = Image.new('RGBA', (w + 8, h + 8), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    col = NAVY if tease else CCOL[cat]
    d.rounded_rectangle((3, 5, w + 3, h + 5), 20, fill=SHADOW)
    d.rounded_rectangle((0, 0, w, h), 20, fill=col, outline=NAVY, width=3)
    if not tease: im.alpha_composite(Image.fromarray(icon_img(cat, 30)), (6, 5))
    d.text((44 if not tease else 30, h / 2 + 1), txt, font=f, fill=WHITE, anchor='lm')
    return np_rgba(im)

@functools.lru_cache(maxsize=2048)
def text_img(txt, size, col, kind='B'):
    f = fnt(kind, size)
    im = Image.new('RGBA', (max(4, tw(txt, f) + 14), int(size * 1.45)), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((4, size * 0.72), txt, font=f, fill=col, anchor='lm')
    return np_rgba(im)

def draw_card(img, iso, t, ta, t1, tease=False, cy=None):
    base, pad, w, h, head, bullets = card_parts(iso, tease)
    tin = t - ta + 0.06
    if tin < 0: return
    tout = t - t1
    a = ease_out(tin / 0.22) * (1 - clamp(tout / 0.20))
    if a <= 0.01: return
    dx = 70 * (1 - ease_out(tin / 0.26)) - 50 * clamp(tout / 0.2)
    y0 = (cy if cy is not None else 600) - h / 2
    y0 = clamp(y0, 150, H - h - 40)
    blur = 6 * clamp(tout / 0.2) + 5 * (1 - clamp(tin / 0.16))
    spr = base
    # assemble dynamic parts on a copy when needed
    cat = CAT[iso]
    spr = spr.copy()
    pk = popk(t, ta + 0.10, 0.25)
    pill = pill_img(cat, tease)
    if pk > 0:
        ph, pw = pill.shape[:2]
        p2 = cv2.resize(pill, (max(1, int(pw * pk)), max(1, int(ph * pk))), interpolation=cv2.INTER_LINEAR)
        _paste(spr, p2, pad + 162 + (pw - p2.shape[1]) * 0.0, pad + 82 + (ph - p2.shape[0]) / 2)
    if not tease:
        y = pad + 128
        speed = 50.0 if VBY.get(iso, {}).get('hero') else 120.0
        tt0 = ta + 0.28
        if head:
            n = int(clamp((t - tt0) * speed / len(head)) * len(head))
            if n > 0: _paste(spr, text_img(head[:n], 32, CDARK[cat], 'T'), pad + 22, y - 4)
            tt0 += len(head) / speed + 0.05; y += 46
        for b in bullets:
            n = int(clamp((t - tt0) * speed / len(b)) * len(b))
            if n > 0:
                _paste(spr, text_img('•', 26, CCOL[cat]), pad + 24, y)
                _paste(spr, text_img(b[:n], 26, INK), pad + 46, y)
            tt0 += len(b) / speed + 0.05; y += 38
    if blur > 0.5: spr = soft(spr, blur)
    blit(img, spr, CARD_X - pad + dx, y0 - pad, alpha=a, anchor=(0, 0))
    return (CARD_X + dx, y0 + h / 2)

def _paste(dst, src, x, y):
    x, y = int(round(x)), int(round(y))
    h, w = src.shape[:2]
    X1, Y1 = min(dst.shape[1], x + w), min(dst.shape[0], y + h)
    if X1 <= x or Y1 <= y: return
    s = src[:Y1 - y, :X1 - x].astype(np.float32); d = dst[y:Y1, x:X1].astype(np.float32)
    a = s[..., 3:4] / 255
    out = np.empty_like(d)
    out[..., :3] = s[..., :3] * a + d[..., :3] * (1 - a)
    out[..., 3:4] = s[..., 3:4] + d[..., 3:4] * (1 - a)
    dst[y:Y1, x:X1] = out.astype(np.uint8)

# ------------------------------------------------------------------ stamps, bubbles, banners
@functools.lru_cache(maxsize=8)
def stamp_img(txt, cat):
    col = CCOL[cat]
    f = fnt('T', 74)
    w = tw(txt, f) + 64; h = 112
    im = Image.new('RGBA', (w + 24, h + 24), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((12, 12, 12 + w, 12 + h), 22, fill=(255, 255, 255, 215), outline=col, width=10)
    d.rounded_rectangle((25, 25, w - 1, h - 1), 14, outline=col, width=3)
    d.text((12 + w / 2, 12 + h / 2 + 3), txt, font=f, fill=col, anchor='mm', stroke_width=2, stroke_fill=CDARK[cat])
    a = np.asarray(im).copy(); rng = np.random.default_rng(3)
    for _ in range(320):
        x, y = rng.integers(0, a.shape[1]), rng.integers(0, a.shape[0]); r = rng.integers(1, 4)
        cv2.circle(a, (int(x), int(y)), int(r), (0, 0, 0, 0), -1)
    return a

@functools.lru_cache(maxsize=32)
def bubble_img(txt, tail='left'):
    f = fnt('B', 40)
    words = txt.split(); lines = ['']
    for w_ in words:
        tst = (lines[-1] + ' ' + w_).strip()
        if tw(tst, f) > 560 and lines[-1]: lines.append(w_)
        else: lines[-1] = tst
    w = max(tw(l, f) for l in lines) + 70; h = 60 * len(lines) + 34
    im = Image.new('RGBA', (w + 40, h + 80), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    o = 10
    tx = o + 70 if tail == 'left' else o + w - 70
    for dx, dy, fill, out in ((6, 8, SHADOW, SHADOW), (0, 0, WHITE, NAVY)):
        d.rounded_rectangle((o + dx, o + dy, o + w + dx, o + h + dy), 34, fill=fill, outline=out, width=5)
        d.polygon([(tx - 24 + dx, o + h - 4 + dy), (tx + 20 + dx, o + h - 4 + dy), (tx - 34 + dx, o + h + 52 + dy)], fill=fill, outline=out)
    d.rounded_rectangle((o + 3, o + 3, o + w - 3, o + h - 3), 32, fill=WHITE)
    d.polygon([(tx - 21, o + h - 8), (tx + 16, o + h - 8), (tx - 31, o + h + 44)], fill=WHITE)
    d.line([(tx - 24, o + h - 2), (tx - 34, o + h + 52)], fill=NAVY, width=5)
    d.line([(tx + 20, o + h - 2), (tx - 34, o + h + 52)], fill=NAVY, width=5)
    for i, l in enumerate(lines):
        d.text((o + w / 2, o + 17 + 30 + 60 * i), l, font=f, fill=INK, anchor='mm')
    return np_rgba(im)

@functools.lru_cache(maxsize=16)
def round_pill(txt):
    f = fnt('T', 30)
    w = tw(txt, f) + 46; h = 52
    im, pad = panel(w, h, r=26, fill=YEL)
    ImageDraw.Draw(im).text((pad + w / 2, pad + h / 2 + 1), txt, font=f, fill=INK, anchor='mm')
    return np_rgba(im)

@functools.lru_cache(maxsize=8)
def comment_pill():
    f = fnt('T', 34)
    txt = 'Comment your country below'
    w = tw(txt, f) + 120; h = 66
    im, pad = panel(w, h, r=33)
    d = ImageDraw.Draw(im)
    d.text((pad + 28, pad + h / 2 + 1), txt, font=f, fill=INK, anchor='lm')
    e = Image.fromarray(emoji_img('👇', 50)); im.alpha_composite(e, (int(pad + w - 84), int(pad + h / 2 - e.size[1] / 2)))
    return np_rgba(im)

@functools.lru_cache(maxsize=4)
def sub_button(state):
    f = fnt('T', 54)
    txt = 'SUBSCRIBED' if state else 'SUBSCRIBE'
    w = tw(txt, f) + 150; h = 104
    im, pad = panel(w, h, r=52, fill=(150, 156, 170) if state else (230, 33, 42), ow=5)
    d = ImageDraw.Draw(im)
    d.text((pad + 112, pad + h / 2 + 2), txt, font=f, fill=WHITE, anchor='lm', stroke_width=3, stroke_fill=NAVY)
    e = Image.fromarray(emoji_img('🔔', 62)); im.alpha_composite(e, (int(pad + 22), int(pad + h / 2 - e.size[1] / 2)))
    return np_rgba(im)

@functools.lru_cache(maxsize=4)
def cursor_img():
    im = Image.new('RGBA', (70, 90), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    pts = [(8, 6), (8, 70), (24, 56), (36, 82), (48, 76), (36, 52), (58, 52)]
    d.polygon([(x + 3, y + 4) for x, y in pts], fill=SHADOW); d.polygon(pts, fill=WHITE, outline=NAVY, width=4)
    return np_rgba(im)

@functools.lru_cache(maxsize=32)
def chip_img(cat, big=True):
    f = fnt('T', 40 if big else 28)
    txt = S.PILL[cat]
    ic = 56 if big else 38
    w = tw(txt, f) + ic + 46; h = 80 if big else 56
    im, pad = panel(w, h, r=h // 2, out=NAVY)
    d = ImageDraw.Draw(im)
    im.alpha_composite(Image.fromarray(icon_img(cat, ic)), (int(pad + 12), int(pad + (h - ic) / 2)))
    d.text((pad + ic + 24, pad + h / 2 + 1), txt, font=f, fill=CDARK[cat], anchor='lm')
    return np_rgba(im)

@functools.lru_cache(maxsize=32)
def year_card(y0, y1, place):
    f = fnt('T', 46); f2 = fnt('B', 20)
    w = max(tw(y0, f) + tw(y1, fnt('T', 26)) + 50, tw(place, f2) + 40); h = 92
    im, pad = panel(w, h, r=16, out=CCOL[S.PAST], ow=5)
    d = ImageDraw.Draw(im)
    d.text((pad + 18, pad + 34), y0, font=f, fill=INK, anchor='lm')
    if y1: d.text((pad + 26 + tw(y0, f), pad + 40), y1, font=fnt('T', 26), fill=CDARK[S.PAST], anchor='lm')
    d.text((pad + 18, pad + 72), place, font=f2, fill=(90, 100, 120), anchor='lm')
    return np_rgba(im)

@functools.lru_cache(maxsize=256)
def summary_card(vals):
    w, h = 470, 330
    im, pad = panel(w, h, r=22)
    d = ImageDraw.Draw(im)
    d.text((pad + w / 2, pad + 34), 'CHRISTMAS AROUND THE WORLD', font=fnt('T', 28), fill=INK, anchor='mm')
    for i, (cat, n) in enumerate(zip(CATS, vals)):
        y = pad + 78 + i * 52
        im.alpha_composite(Image.fromarray(icon_img(cat, 40)), (int(pad + 22), int(y - 20)))
        d.text((pad + 76, y + 1), S.PILL[cat], font=fnt('T', 28), fill=CDARK[cat], anchor='lm')
        d.text((pad + w - 26, y + 1), str(n), font=fnt('T', 38), fill=INK, anchor='rm')
    return np_rgba(im)

# ------------------------------------------------------------------ teaser / title / legend specifics
TEASE_TXT = {'BRN': ('A SANTA HAT', 'UP TO 5 YEARS IN PRISON', '🎅'), 'CUB': ('NO CHRISTMAS', 'FOR ALMOST 30 YEARS', '🌾'),
             'PRK': ('DECEMBER 24', "BELONGS TO SOMEONE ELSE", 'CAL:DEC:24')}

def draw_glow_ring(img, x, y, r, a):
    if a <= 0.01 or r < 2: return
    ov = img.copy()
    cv2.circle(ov, (int(x * 4), int(y * 4)), int(r * 4), (255, 255, 255), -1, cv2.LINE_AA, shift=2)
    cv2.addWeighted(ov, 0.07 * a, img, 1 - 0.07 * a, 0, dst=img)
    ov = img.copy()
    cv2.circle(ov, (int(x * 4), int(y * 4)), int(r * 4), (255, 255, 255), 3, cv2.LINE_AA, shift=2)
    cv2.addWeighted(ov, 0.8 * a, img, 1 - 0.8 * a, 0, dst=img)

def dashed(img, p0, p1, a, dash=12, gap=9, col=WHITE, th=3):
    if a <= 0.01: return
    x0, y0 = p0; x1, y1 = p1
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 2: return
    ov = img.copy()
    n = int(L // (dash + gap)) + 1
    for k in range(n):
        u0 = k * (dash + gap) / L; u1 = min(1, (k * (dash + gap) + dash) / L)
        if u0 >= 1: break
        cv2.line(ov, (int((x0 + (x1 - x0) * u0) * 4), int((y0 + (y1 - y0) * u0) * 4)),
                 (int((x0 + (x1 - x0) * u1) * 4), int((y0 + (y1 - y0) * u1) * 4)), col, th, cv2.LINE_AA, shift=2)
    cv2.addWeighted(ov, a, img, 1 - a, 0, dst=img)

def clip_env(iso, t):
    c = CLIPS.get(iso)
    if not c or not (c['t0'] <= t < c['t1']): return 0.0
    env = c.get('env')
    if not env: return 0.5 + 0.5 * math.sin((t - c['t0']) * 22)
    i = int((t - c['t0']) * 60)
    return env[min(i, len(env) - 1)]

ICON_EV = TL['icons']

# ------------------------------------------------------------------ frame
def look_dir(iso, t, target):
    if target is None or target == iso: return (math.sin(t * 0.7 + len(iso)) * 0.3, 0.1)
    ax, ay = label_point(iso); bx, by = label_point(target)
    dx, dy = bx - ax, -(by - ay); d = math.hypot(dx, dy) + 1e-6
    return (dx / d, dy / d)

def render_frame(t):
    cam = camera(t)
    cx, cy, s = cam
    img = np.empty((H, W, 3), np.uint8)
    draw_map(img, cam)
    np.copyto(img, ((img.astype(np.uint16) * VIG) >> 8).astype(np.uint8))
    idx = visible_polys(cam)
    vis_isos = sorted({POLYS[k]['iso'] for k in idx})
    borders(img, cam, idx)
    cur = current_visit(t)
    cur_iso = cur['iso'] if cur else None
    beat = next((b for b in BEATS if b['t0'] <= t < b['t1']), BEATS[-1])

    # pew beat: holiday countries light up green in a wave
    pew_a = 0.0
    if PEW['t0'] <= t < PEW['t1'] + 0.6:
        pew_a = fade(t, PEW['t0'] + 0.3, PEW['t1'] - 0.2, 0.4, 0.6)

    # ---- country fills
    rec_u = clamp((t - TINT_T0) / 1.2)
    for iso in vis_isos:
        if iso not in CAT: continue
        ft = FILL_T.get(iso, 1e9)
        cat = CAT[iso]
        if t >= ft:
            u = t - ft
            flash = 0.85 * max(0.0, 1 - u / 0.32)
            scl = 0.82 + 0.18 * ease_back(u / 0.30, 2.0) if u < 0.30 else 1.0
            glow = None
            if cat in (S.BAN, S.RES, S.PAST) and iso in STAMPS and t >= STAMPS[iso]:
                g = 0.55 + 0.35 * math.sin((t - STAMPS[iso]) * 5.0)
                glow = (CCOL[cat], 4, g * clamp((t - STAMPS[iso]) / 0.3))
            elif cat in (S.BAN, S.RES, S.PAST) and iso not in STAMPS:
                glow = (CCOL[cat], 3, 0.55 + 0.3 * math.sin(t * 5))
            if iso == cur_iso and u < 0.9:
                gk = max(0.0, 1 - u / 0.9)
                glow = (WHITE, 5, gk) if glow is None or gk > 0.5 else glow
            tint = None
            if rec_u > 0:
                wave = clamp(rec_u * 1.6 - (label_point(iso)[0] + TXM) / (2 * TXM) * 0.6)
                tint = (CCOL[cat], ease_io(wave))
            hatch = CCOL[cat] if cat in (S.BAN, S.RES) and rec_u < 0.5 else None
            fill_country(img, iso, cam, alpha=1.0, flash=flash, glow=glow, scale=scl, tint=tint, hatch=hatch)
        elif pew_a > 0 and cat == S.HOL:
            k = (zlib.crc32(iso.encode()) % 1000) / 1000
            prog = clamp((t - PEW['t0'] - 0.4) / max(0.5, (PEW['t1'] - PEW['t0']) * 0.55))
            if k < prog:
                fill_country(img, iso, cam, alpha=0.62 * pew_a, white=0, tint=(CCOL[S.HOL], 1.0))
    # teaser silhouettes
    if beat['kind'] == 'tease':
        iso = beat['tease']
        g = 0.5 + 0.35 * math.sin(t * 6)
        fill_country(img, iso, cam, alpha=1.0, white=0.45 + 0.2 * math.sin(t * 6), glow=(WHITE, 6, g))
        lx, ly = w2s(*label_point(iso), cam)
        ui = t - beat['t0']
        draw_glow_ring(img, lx, ly, 150 + 12 * math.sin(t * 4) + 120 * (1 - ease_out(ui / 0.5)), ease_out(ui / 0.4) * 0.9)

    # ---- focus ring + connector
    card_anchor = None
    if cur is not None:
        lx, ly = w2s(*label_point(cur_iso), cam)
        x0, y0, x1, y1 = bbox(cur_iso)
        rr = clamp(0.62 * max(x1 - x0, y1 - y0) / s, 52, 230)
        if cur_iso in ('USA', 'CAN', 'RUS', 'CHN', 'BRA', 'AUS', 'IDN'): rr = 230
        ui = t - cur['ta']
        a_ring = ease_out((ui + 0.1) / 0.3) * (1 - clamp((t - cur['t1'] + 0.12) / 0.12))
        draw_glow_ring(img, lx, ly, rr * (1 + 0.5 * (1 - ease_out((ui + 0.1) / 0.35))), a_ring * 0.9)
        cy_card = clamp(ly, 300, 780)
        if a_ring > 0.05 and lx < CARD_X - rr - 10:
            ang = math.atan2(cy_card - ly, CARD_X - lx)
            p0 = (lx + rr * math.cos(ang), ly + rr * math.sin(ang))
            u = ease_out(ui / 0.25)
            p1 = (p0[0] + (CARD_X - p0[0]) * u, p0[1] + (cy_card - p0[1]) * u)
            dashed(img, p0, p1, 0.85 * a_ring)
        card_anchor = cy_card

    # ---- eyes + badges
    for iso in vis_isos:
        if iso not in FILL_T or t < FILL_T[iso] + 0.08: continue
        r = eye_r_for(iso, s)
        if iso == cur_iso: r = max(r, 17 if cur['hero'] else 11)
        if r < 5.5 and iso != cur_iso: continue
        x, y = w2s(*label_point(iso), cam)
        if not (-60 < x < W + 60 and -60 < y < H + 60): continue
        u = t - FILL_T[iso] - 0.08
        k = ease_back(u / 0.28, 2.8)
        talk = clip_env(iso, t)
        bounce = 1 + 0.10 * talk
        draw_eyes(img, x, y - r * 0.3, r * bounce, look_dir(iso, t, cur_iso), k, blink(iso, t), mouth=talk if r >= 9 else 0)
        if r >= 9.5 and rec_u < 0.5:
            bk = popk(t, FILL_T[iso] + 0.22, 0.25)
            if bk > 0:
                bs = int(clamp(r * 1.6, 18, 46))
                blit(img, icon_img(CAT[iso], bs), x, y - r * 0.3 - r * 1.25 - bs * 0.55, scale=bk)

    draw_clouds(img, cam, t)

    # ---- motion blur on the map layer (whips)
    c0 = camera(t - 1 / FPS)
    dxp, dyp = (cx - c0[0]) / s, -(cy - c0[1]) / s
    zr = math.log(s / c0[2])
    sp = math.hypot(dxp, dyp)
    if sp > 4 or abs(zr) > 0.015:
        L = min(sp * 1.0, 90)
        n = int(clamp(max(L, abs(zr) * 900) / 3, 6, 26))
        sm = cv2.resize(img, (W // 2, H // 2), interpolation=cv2.INTER_AREA)
        acc = sm.astype(np.uint16)
        for j in range(1, n):
            f = j / (n - 1)
            zk = math.exp(-zr * f)
            M = np.float32([[zk, 0, (1 - zk) * W / 4 + dxp * f / 2], [0, zk, (1 - zk) * H / 4 + dyp * f / 2]])
            acc += cv2.warpAffine(sm, M, (W // 2, H // 2), borderMode=cv2.BORDER_REFLECT)
        bl = cv2.resize((acc // n).astype(np.uint8), (W, H), interpolation=cv2.INTER_LINEAR)
        k = clamp((max(sp, abs(zr) * 600) - 4) / 14)
        img = cv2.addWeighted(bl, k, img, 1 - k, 0) if k < 1 else bl

    # ================= UI layer
    # emoji fact icons around hero countries
    if cur is not None:
        evs = [e for e in ICON_EV if e['iso'] == cur_iso and e['t'] <= t]
        lx, ly = w2s(*label_point(cur_iso), cam)
        x0, y0, x1, y1 = bbox(cur_iso)
        rr = clamp(0.62 * max(x1 - x0, y1 - y0) / s, 52, 230)
        if cur_iso in ('USA', 'CAN', 'RUS', 'CHN', 'BRA', 'AUS', 'IDN'): rr = 230
        angs = [-50, 205, 150, -100, 30]
        for j, e in enumerate(evs):
            a = math.radians(angs[j % len(angs)])
            ex, ey = lx + (rr + 30) * math.cos(a), ly + (rr + 30) * math.sin(a)
            ex = clamp(ex, 90, CARD_X - 70); ey = clamp(ey, 150, H - 90)
            k = popk(t, e['t'], 0.3, 2.8)
            bob = 6 * math.sin((t - e['t']) * 3 + j)
            al = 1 - clamp((t - cur['t1'] + 0.15) / 0.15)
            blit(img, emoji_img(e['emoji'], 104), ex, ey + bob, alpha=al, scale=k, rot=8 * math.sin(j * 2.1))

    # stamp
    if cur is not None and cur_iso in STAMPS and t >= STAMPS[cur_iso]:
        ts = STAMPS[cur_iso]; u = t - ts
        cat = CAT[cur_iso]
        lx, ly = w2s(*label_point(cur_iso), cam)
        sc = 2.6 - 1.6 * ease_in(u / 0.17) if u < 0.17 else 1.0 + 0.05 * math.exp(-(u - 0.17) * 9) * math.sin((u - 0.17) * 40)
        al = clamp(u / 0.1) * (1 - clamp((t - cur['t1'] + 0.15) / 0.15))
        sx_ = clamp(lx, 300, CARD_X - 300)
        sy_ = clamp(ly + 80, 230, H - 120)
        blit(img, stamp_img(S.STAMP[cat], cat), sx_, sy_, alpha=al, scale=sc * 0.95, rot=11)
        if u < 0.3:
            fl = 0.30 * (1 - u / 0.3) * (u > 0.17)
            if fl > 0: img = cv2.addWeighted(img, 1 - fl, np.full_like(img, 255), fl, 0)

    # card
    if cur is not None:
        draw_card(img, cur_iso, t, cur['ta'], cur['t1'], cy=card_anchor)
    # previous card blurring out (overlap)
    prv = next((v for v in VIS if v['t1'] <= t < v['t1'] + 0.22 and v is not cur), None)
    if prv is not None:
        draw_card(img, prv['iso'], t, prv['ta'], prv['t1'], cy=clamp(w2s(*label_point(prv['iso']), camera(prv['t1']))[1], 300, 780))

    # speech bubble for country clips
    for iso, c in CLIPS.items():
        if c['t0'] - 0.1 <= t < c['t1'] + 0.6 and iso in FILL_T:
            lx, ly = w2s(*label_point(iso), cam)
            r = max(eye_r_for(iso, s), 11)
            k = popk(t, c['t0'] - 0.1, 0.26, 2.6) * (1 - clamp((t - c['t1'] - 0.4) / 0.2))
            b = bubble_img(c['text'])
            bx = clamp(lx + 40, 40, CARD_X - b.shape[1] - 30)
            by = clamp(ly - r * 2.2 - b.shape[0], 140, H - b.shape[0] - 20)
            blit(img, b, bx, by + b.shape[0], alpha=min(1, k * 1.5), scale=k, anchor=(0, 1))

    # teaser overlays
    if beat['kind'] == 'tease':
        iso = beat['tease']; l1, l2, em = TEASE_TXT[iso]
        u = t - beat['t0']
        k1 = popk(t, beat['t0'] + 0.25, 0.3, 2.6); k2 = popk(t, beat['t0'] + 0.65, 0.3, 2.6)
        out = 1 - clamp((t - beat['t1'] + 0.18) / 0.18)
        blit(img, outlined_text(l1, 64, YEL), W / 2, 150, alpha=out, scale=k1)
        blit(img, outlined_text(l2, 92, WHITE), W / 2, 245, alpha=out, scale=k2)
        lx, ly = w2s(*label_point(iso), cam)
        ke = popk(t, beat['t0'] + 1.0, 0.3, 2.8)
        blit(img, emoji_img(em, 150), lx - 300, ly - 60 + 8 * math.sin(u * 3), alpha=out, scale=ke, rot=-8)
        draw_card(img, iso, t, beat['t0'] + 0.55, beat['t1'] - 0.1, tease=True, cy=clamp(ly + 120, 360, 820))

    # title
    tb = TITLEB
    if tb['t0'] <= t < LEGEND['t0'] + 0.6:
        out = 1 - clamp((t - LEGEND['t0'] - 0.2) / 0.35)
        up = -260 * ease_in(clamp((t - LEGEND['t0'] - 0.2) / 0.35))
        parts = [('WHERE IS', 70, WHITE, 330), ('CHRISTMAS', 168, (238, 46, 56), 465), ('BANNED?', 120, YEL, 610)]
        for j, (txt, sz, col, y) in enumerate(parts):
            k = popk(t, tb['t0'] + 0.35 + 0.42 * j, 0.32, 2.8)
            blit(img, outlined_text(txt, sz, col), W / 2, y + up, alpha=out, scale=k)
        kp = popk(t, tb['t0'] + 1.7, 0.3)
        blit(img, round_pill('2026 MAP · EVERY COUNTRY IN THE WORLD'), W / 2, 720 + up, alpha=out, scale=kp)

    # legend chips
    lg = LEGEND
    if lg['t0'] <= t < lg['t1'] + 0.1:
        keys = [(S.HOL, wt(5, 'green')), (S.NOH, wt(5, 'grey')), (S.RES, wt(6, 'orange')), (S.BAN, wt(6, 'red')), (S.PAST, wt(6, 'purple'))]
        fly = ease_io(clamp((t - (lg['t1'] - 0.7)) / 0.55))
        hud_i = {c: i for i, c in enumerate(CATS)}
        for j, (cat, tk) in enumerate(keys):
            k = popk(t, tk - 0.08, 0.28, 2.8)
            if k <= 0: continue
            chip = chip_img(cat)
            x0_, y0_ = W / 2, 300 + j * 118
            x1_, y1_ = seg_x(hud_i[cat]) + 110, HUD_Y + HUD_H / 2
            x = lerp(x0_, x1_, fly); y = lerp(y0_, y1_, fly) - 80 * math.sin(math.pi * fly)
            blit(img, chip, x, y, alpha=1 - clamp((fly - 0.75) / 0.25), scale=k * lerp(1.0, 0.35, fly))

    # pew counter
    if PEW['t0'] <= t < PEW['t1'] + 0.3:
        u = t - PEW['t0']
        out = 1 - clamp((t - PEW['t1'] + 0.1) / 0.3)
        n = int(154 * ease_out(clamp((u - 0.4) / 2.6)))
        bump = 1 + 0.12 * math.exp(-(u - 3.0) * 6) if u > 3.0 else 1.0
        k = popk(t, PEW['t0'] + 0.3, 0.3)
        blit(img, outlined_text(str(n), 230, (70, 220, 120)), W / 2, 430, alpha=out, scale=k * bump)
        blit(img, outlined_text('COUNTRIES WITH A CHRISTMAS HOLIDAY', 54, WHITE), W / 2, 590, alpha=out, scale=popk(t, PEW['t0'] + 0.7, 0.3))
        blit(img, text_img('Source: Pew Research Center, 2026', 24, (235, 240, 250)), W / 2, 660, alpha=out * popk(t, PEW['t0'] + 1.0, 0.3))

    # HUD
    if t >= HUD_T:
        a = ease_out((t - HUD_T) / 0.4)
        draw_hud(img, t, a=a, yoff=-30 * (1 - a))

    # round banners + pill
    rb = [b for b in BEATS if b['kind'] == 'round' and b['t0'] <= t]
    if rb and t < RECAP['t0'] + 0.3:
        b = rb[-1]
        u = t - b['t0']
        r1, r2 = b['round']
        dur = b['t1'] - b['t0']
        if u < dur + 0.5:
            out = clamp((dur + 0.3 - u) / 0.35)
            k1 = popk(t, b['t0'] + 0.15, 0.3, 3.0); k2 = popk(t, b['t0'] + 0.35, 0.3, 3.0)
            blit(img, outlined_text(r1, 70, YEL), W / 2, 420, alpha=out, scale=k1 * (1 + 0.6 * (1 - out)))
            blit(img, outlined_text(r2, 150, WHITE), W / 2, 545, alpha=out, scale=k2 * (1 + 0.6 * (1 - out)))
        pa = clamp((u - dur + 0.1) / 0.3) * (1 - clamp((t - RECAP['t0']) / 0.3))
        blit(img, round_pill(f'{r1} · {r2}'), 40, 132, alpha=pa, anchor=(0, 0), scale=0.8 + 0.2 * ease_back(clamp((u - dur + 0.1) / 0.3)))

    # subscribe
    for b in BEAT_BY_KIND.get('subscribe', []):
        if b['t0'] <= t < b['t1'] + 0.4:
            u = t - b['t0']
            out = 1 - clamp((t - b['t1']) / 0.3)
            k = popk(t, b['t0'] + 0.3, 0.32, 2.8)
            clicked = u > 1.9
            bx, by = 520, 860
            sc = 1 - 0.08 * math.exp(-(u - 1.9) * 12) if clicked else 1
            blit(img, sub_button(clicked), bx, by, alpha=out, scale=k * sc)
            cu = clamp((u - 0.9) / 0.9)
            blit(img, cursor_img(), lerp(bx + 340, bx + 60, ease_io(cu)), lerp(by + 200, by + 10, ease_io(cu)), alpha=out * clamp((u - 0.8) / 0.2), anchor=(0.1, 0.05))

    # comment pill moments
    for (ta_, tb_) in COMMENT_T:
        if ta_ <= t < tb_ + 0.3:
            k = popk(t, ta_, 0.3) * (1 - clamp((t - tb_) / 0.3))
            blit(img, comment_pill(), W / 2, 170, alpha=min(1, k * 1.5), scale=k)

    # recap
    if t >= RECAP['t0']:
        draw_recap(img, t, cam)
    return img

def _comment_times():
    out = []
    long_sweeps = [b for b in BEATS if b['kind'] == 'visit' and not b['lines'] and b['t1'] - b['t0'] > 9]
    for b in long_sweeps[:3]:
        out.append((b['t0'] + 2.0, b['t0'] + 6.0))
    out.append((LT0(80) + 0.2, TOTAL))
    return out
COMMENT_T = _comment_times()

YEARS = [('USA', '1659', '-1681', 'MASSACHUSETTS', (-71.5, 42.3), ('w', 78, 'boston')),
         ('GBR', '1647', '-1660', 'ENGLAND', (-1.5, 52.5), ('w', 78, 'england')),
         ('GBR', '1640', '', 'SCOTLAND', (-4.2, 56.8), ('w', 78, 'scotland')),
         ('RUS', '1929', '', 'SOVIET UNION', (45, 58), ('w', 78, 'soviet')),
         ('ALB', '1967', '-1990', 'ALBANIA', (20, 41), ('w', 78, 'albania')),
         ('CUB', '1969', '-1997', 'CUBA', (-79, 21.5), ('w', 78, 'cuba'))]
YEAR_OFF = {'MASSACHUSETTS': (-150, 40), 'ENGLAND': (-210, 30), 'SCOTLAND': (-240, -50), 'SOVIET UNION': (60, -60),
            'ALBANIA': (60, 70), 'CUBA': (-150, 80)}
def draw_recap(img, t, cam):
    u = t - RECAP['t0']
    # banned / restricted name tags
    for iso_list, n in ((('SOM', 'BRN', 'PRK'), 76), (('SAU', 'MDV', 'TJK', 'CHN'), 77)):
        t0 = LT0(n); t1 = LT0(78) + 0.2
        for j, iso in enumerate(iso_list):
            key = {'SOM': 'somalia', 'BRN': 'brunei', 'PRK': 'north', 'SAU': 'saudi', 'MDV': 'maldives', 'TJK': 'tajikistan', 'CHN': 'china'}[iso]
            try: tk = wt(n, key)
            except KeyError: tk = t0 + 0.6 * j
            if not (tk - 0.1 <= t < t1 + 0.3): continue
            k = popk(t, tk - 0.1, 0.28, 2.8) * (1 - clamp((t - t1) / 0.3))
            x, y = w2s(*label_point(iso), cam)
            blit(img, chip_tag(iso), x, y - 34, alpha=min(1, 1.5 * k), scale=k, anchor=(0.5, 1))
    # years
    t1y = LT0(79) + 0.2
    if LT0(78) - 0.3 <= t < t1y + 0.4:
        out = 1 - clamp((t - t1y) / 0.35)
        kt = popk(t, LT0(78) - 0.2, 0.3)
        blit(img, outlined_text('WHEN CHRISTMAS WAS BANNED', 64, (196, 160, 255)), W / 2, 160, alpha=out, scale=kt)
        for iso, y0, y1, place, ll, (_, n, key) in YEARS:
            try: tk = wt(n, key)
            except KeyError: continue
            k = popk(t, tk - 0.05, 0.28, 2.8)
            if k <= 0: continue
            x, y = w2s(*proj(*ll), cam)
            ox, oy = YEAR_OFF[place]
            card = year_card(y0, y1, place)
            dashed(img, (x, y), (x + ox, y + oy), 0.9 * out * clamp(k))
            cv2.circle(img, (int(x), int(y)), 6, WHITE, -1, cv2.LINE_AA)
            blit(img, card, x + ox, y + oy, alpha=out, scale=k)
    # summary card
    if t >= LT0(79) - 0.1:
        k = popk(t, LT0(79) - 0.1, 0.3)
        p = ease_out(clamp((t - LT0(79)) / 2.2))
        final = [3, 4, 5, 27, 156]
        vals = tuple(int(round(v * p)) for v in final)
        blit(img, summary_card(vals), W - 40, H - 40, alpha=min(1, 1.5 * k), scale=k, anchor=(1, 1))
    # end fade
    if t > TOTAL - 0.8:
        f = clamp((t - (TOTAL - 0.8)) / 0.8)
        img[:] = (img * (1 - f)).astype(np.uint8)

@functools.lru_cache(maxsize=16)
def chip_tag(iso):
    cat = CAT[iso]
    f = fnt('T', 30)
    nm = name_of(iso)
    w = tw(nm, f) + 96; h = 54
    im, pad = panel(w, h, r=27, out=CCOL[cat], ow=4)
    im.alpha_composite(flag_pil(ISO2[iso], 48, 32, r=5, border=2), (pad + 12, int(pad + h / 2 - 18)))
    ImageDraw.Draw(im).text((pad + 74, pad + h / 2 + 1), nm, font=f, fill=INK, anchor='lm')
    return np_rgba(im)

# ------------------------------------------------------------------ CLI
def main():
    mode = sys.argv[1]
    if mode == 'still':
        t = float(sys.argv[2]); im = render_frame(t)
        Image.fromarray(im).save(sys.argv[3]); return
    if mode == 'sheet':
        out = sys.argv[2]; ts = [float(x) for x in sys.argv[3:]]
        ims = [cv2.resize(render_frame(t), (640, 360), interpolation=cv2.INTER_AREA) for t in ts]
        cols = 3 if len(ims) > 4 else 2
        rows = (len(ims) + cols - 1) // cols
        sheet = np.zeros((rows * 360, cols * 640, 3), np.uint8)
        for i, im in enumerate(ims):
            r, c = divmod(i, cols); sheet[r * 360:(r + 1) * 360, c * 640:(c + 1) * 640] = im
            cv2.putText(sheet, f'{ts[i]:.2f}', (c * 640 + 8, r * 360 + 350), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
        Image.fromarray(sheet).save(out, quality=88); return
    if mode == 'video':
        out = sys.argv[2]
        t0 = float(sys.argv[3]) if len(sys.argv) > 3 else 0.0
        t1 = float(sys.argv[4]) if len(sys.argv) > 4 else TOTAL
        f0, f1 = int(t0 * FPS), int(t1 * FPS)
        crf = os.environ.get('CRF', '10'); preset = os.environ.get('PRESET', 'veryfast')
        scale = os.environ.get('SCALE')
        vf = ['-vf', f'scale={scale}'] if scale else []
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
                              '-i', '-', *vf, '-c:v', 'libx264', '-preset', preset, '-crf', crf, '-pix_fmt', 'yuv420p', out],
                             stdin=subprocess.PIPE)
        for f in range(f0, f1):
            p.stdin.write(render_frame(f / FPS).tobytes())
        p.stdin.close(); p.wait()
        if p.returncode: sys.exit(p.returncode)

if __name__ == '__main__':
    main()
