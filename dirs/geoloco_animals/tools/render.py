# GeoCrazy · Which countries have more animals than people?
# Usage:
#   python3 render.py video OUT.mp4 t0 t1     (seconds; frames int(t0*FPS) .. int(t1*FPS)-1)
#   python3 render.py still T OUT.png
#   python3 render.py sheet t0 t1 step OUT.jpg
import sys, os, json, math, functools, subprocess
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = '/home/claude/geoloco_animals'
DATA = f'{ROOT}/data'
W, H, FPS = 1920, 1080, 60
TL = json.load(open(f'{ROOT}/out/timeline.json'))
TOTAL = TL['total']
LINES = {l['id']: l for l in TL['lines']}
def LN(n): return LINES[f'N{n:02d}']

# ------------------------------------------------------------------ easing
def clamp(x, a=0.0, b=1.0): return a if x < a else (b if x > b else x)
def ease_io(x):
    x = clamp(x); return 4*x*x*x if x < .5 else 1 - (-2*x + 2)**3 / 2
def ease_out(x):
    x = clamp(x); return 1 - (1 - x)**3
def ease_back(x, s=1.70158):
    x = clamp(x); x -= 1; return x*x*((s+1)*x + s) + 1

def pop(t, t0, t1, din=0.32, dout=0.22):
    if t < t0 or t >= t1: return 0, 0
    if t < t0 + din:
        u = (t - t0) / din; return ease_back(u, 2.4) * 0.92 + 0.08 * u, min(1, u * 3)
    if t > t1 - dout:
        u = (t1 - t) / dout; return 0.8 + 0.2 * u, u
    return 1, 1

# ------------------------------------------------------------------ projection (Equal Earth) and geometry
A1, A2, A3, A4 = 1.340264, -0.081106, 0.000893, 0.003796
M_ = math.sqrt(3) / 2
def proj(lon, lat):
    lon = np.radians(np.asarray(lon, np.float64)); lat = np.radians(np.asarray(lat, np.float64))
    th = np.arcsin(M_ * np.sin(lat)); t2 = th * th; t6 = t2 ** 3
    x = 2 * math.sqrt(3) * lon * np.cos(th) / (3 * (9 * A4 * t6 * t2 + 7 * A3 * t6 + 3 * A2 * t2 + A1))
    y = th * (A1 + A2 * t2 + A3 * t6 + A4 * t6 * t2)
    return x * 1000, y * 1000

def _load_world():
    gj = json.load(open(f'{DATA}/world.json'))
    polys = []
    for f in gj['features']:
        iso = f['properties']['id']; g = f['geometry']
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
ALLP = np.concatenate([P['p'] for P in POLYS])
PB = np.array([P['bb'] for P in POLYS])

def main_polys(iso, frac=0.12):
    ps = BYISO[iso]; mx = max(p['area'] for p in ps)
    return [p for p in ps if p['area'] >= frac * mx]

@functools.lru_cache(None)
def bbox(iso):
    ps = main_polys(iso)
    if iso == 'USA':   # contiguous USA only for framing
        ps = [p for p in ps if p['bb'][0] > proj(-130, 40)[0] and p['bb'][1] > proj(0, 22)[1]]
    a = np.concatenate([p['p'] for p in ps])
    return (a[:, 0].min(), a[:, 1].min(), a[:, 0].max(), a[:, 1].max())

@functools.lru_cache(None)
def raster(iso):
    """mask of the country's main polygons in world units, for sampling points and the eye spot"""
    x0, y0, x1, y1 = bbox(iso)
    k = 400 / max(x1 - x0, y1 - y0)
    w, h = int((x1 - x0) * k) + 4, int((y1 - y0) * k) + 4
    m = np.zeros((h, w), np.uint8)
    for p in BYISO[iso]:
        q = np.c_[(p['p'][:, 0] - x0) * k + 2, (y1 - p['p'][:, 1]) * k + 2]
        cv2.fillPoly(m, [np.round(q * 8).astype(np.int32)], 255, cv2.LINE_AA, shift=3)
    return m, k, x0, y1

@functools.lru_cache(None)
def eye_point(iso):
    m, k, x0, y1 = raster(iso)
    d = cv2.distanceTransform((m > 127).astype(np.uint8), cv2.DIST_L2, 5)
    # prefer the widest spot, a bit biased to the centre of mass
    yy, xx = np.indices(d.shape)
    cy, cx = np.average(yy, weights=m + 1e-3), np.average(xx, weights=m + 1e-3)
    score = d - 0.08 * np.hypot(xx - cx, yy - cy)
    j = np.unravel_index(np.argmax(score), d.shape)
    return x0 + (j[1] - 2) / k, y1 - (j[0] - 2) / k, d[j] / k

@functools.lru_cache(None)
def sample_points(iso, n, seed=0):
    m, k, x0, y1 = raster(iso)
    ex, ey, er = eye_point(iso)
    rng = np.random.default_rng(seed + n)
    inside = np.argwhere(m > 200)
    # spread points with a simple dart throw
    dmin = math.sqrt(len(inside) / max(n, 1)) * 0.7
    pts = []
    for _ in range(4000):
        j = inside[rng.integers(len(inside))]
        x = x0 + (j[1] - 2) / k; y = y1 - (j[0] - 2) / k
        if math.hypot(x - ex, y - ey) < er * 0.95: continue
        if all(math.hypot(x - a, y - b) > dmin / k for a, b in pts): pts.append((x, y))
        if len(pts) >= n: break
    while len(pts) < n:
        j = inside[rng.integers(len(inside))]; pts.append((x0 + (j[1] - 2) / k, y1 - (j[0] - 2) / k))
    pts = np.array(pts)
    return pts[np.argsort(pts[:, 0] + rng.normal(0, 1e-6, n))]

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
    return cv2.cvtColor(cv2.imread(f'{DATA}/flags/{iso2}.png', cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB)
@functools.lru_cache(None)
def emoji_pil(name):
    return Image.open(f'{DATA}/emoji/{name}.png').convert('RGBA')
@functools.lru_cache(None)
def emoji(name, size):
    im = emoji_pil(name).copy(); im.thumbnail((size, size), Image.LANCZOS)
    return np.asarray(im, np.uint8).copy()
GLOBE = Image.open(f'{DATA}/globe.png').convert('RGBA')

NAVY = (20, 34, 58); INK = (24, 32, 48); WHITE = (255, 255, 255)
BLUE = (38, 120, 226); YEL = (255, 203, 46); RED = (230, 57, 70); GREEN = (40, 170, 84); GREY = (70, 80, 100)
LAND = (243, 233, 210); BORDER = (196, 182, 156); COAST = (120, 150, 175)

# ------------------------------------------------------------------ data
CO = {
 'IND': ('in', 'India'), 'CHN': ('cn', 'China'), 'USA': ('us', 'United States'), 'BRA': ('br', 'Brazil'),
 'IDN': ('id', 'Indonesia'), 'BOL': ('bo', 'Bolivia'), 'GUY': ('gy', 'Guyana'), 'ESP': ('es', 'Spain'),
 'DNK': ('dk', 'Denmark'), 'ARG': ('ar', 'Argentina'), 'PRY': ('py', 'Paraguay'), 'URY': ('uy', 'Uruguay'),
 'IRL': ('ie', 'Ireland'), 'SDS': ('ss', 'South Sudan'), 'GBR': ('gb', 'United Kingdom'), 'AUS': ('au', 'Australia'),
 'MRT': ('mr', 'Mauritania'), 'NZL': ('nz', 'New Zealand'), 'MNG': ('mn', 'Mongolia'), 'TCD': ('td', 'Chad'),
}
ROUNDS = {1: ('CHICKENS', 'chicken'), 2: ('PIGS', 'pig'), 3: ('COWS', 'cow'), 4: ('SHEEP', 'sheep'), 5: ('GOATS', 'goat'),
          6: ('ALL FARM ANIMALS', 'trophy')}
MET = {'horse': 'HORSES', 'chicken': 'CHICKENS', 'pig': 'PIGS', 'cow': 'COWS', 'sheep': 'SHEEP', 'goat': 'GOATS', 'all': 'ANIMALS'}

# ------------------------------------------------------------------ scenes
# each scene starts at narrator line n and lasts until the next scene
SC = []
def S(n, **kw):
    kw['n'] = n; SC.append(kw)
def F(n, iso, an, animals, people, ratio, rnd, **kw):
    kw.setdefault('cam', ('fit', [iso]))
    S(n, focus=iso, an=an, animals=animals, people=people, ratio=ratio, round=rnd, banner=True, **kw)

S(1, cam=('world',), w=[('hook', 0.0)], rain='chicken')
S(2, cam=('world',), w=[('versus', 0.0)])
S(3, cam=('world',), w=[('ratio3', 0.0)])
S(4, cam=('world',), w=[('mystery', 0.2)], qmarks=True)
S(5, cam=('world',), w=[('guess', 0.0)], qmarks=True)
S(6, cam=('world',), w=[('formula', 0.0)])
S(7, cam=('world',), w=[('formula', 0.0), ('rule', 0.4)])
S(8, cam=('world',), w=[('sources', 0.0)])
S(9, cam=('world',), w=[('chips', 0.0)])
S(10, cam=('world',), round=1, w=[('roundcard', 0.0)])
F(11, 'IND', 'chicken', '853M', '1.45B', 0.6, 1)
F(13, 'CHN', 'chicken', '5.24B', '1.41B', 3.8, 1, w=[('sticker', 1.6, '1 IN 5 CHICKENS ON EARTH', 'chicken')])
F(15, 'USA', 'chicken', '1.56B', '340M', 4.7, 1)
F(16, 'BRA', 'chicken', '1.58B', '213M', 7.5, 1)
F(17, 'IDN', 'chicken', '3.71B', '284M', 14.0, 1)
F(18, 'BOL', 'chicken', '234M', '11.3M', 20.7, 1)
S(19, cam=('fitmany', ['BRA', 'ARG', 'COL', 'VEN', 'GUY', 'PER']), round=1, w=[('sticker', 0.3, 'WHO IS NUMBER 1?', 'question')], qmarks=True)
F(20, 'GUY', 'chicken', None, '0.83M', 53.0, 1)
F(21, 'GUY', 'chicken', None, '0.83M', 53.0, 1, cont=True, w=[('lifecycle', 0.2)])
S(22, cam=('world',), round=2, w=[('roundcard', 0.0)])
S(23, cam=('world',), round=2, w=[('bigcount', 0.1, 'ABOUT 1 BILLION PIGS', 'pig')])
F(24, 'ESP', 'pig', '~34M', '49M', 0.7, 2)
S(25, cam=('fitmany', ['DNK', 'DEU', 'POL', 'NLD']), round=2, w=[('sticker', 0.1, 'AND THE CHAMPION IS...', 'eyes')])
F(26, 'DNK', 'pig', '11.9M', '6.0M', 2.0, 2)
F(28, 'DNK', 'pig', '11.9M', '6.0M', 2.0, 2, cont=True, cam=('fitmany', ['DNK', 'GBR', 'POL']), export=True)
S(29, cam=('fit', ['MNG']), w=[('teaser', 0.1)], dark=True)
S(30, cam=('world',), w=[('subscribe', 0.0)])
S(31, cam=('world',), round=3, w=[('roundcard', 0.0)])
S(32, cam=('fitmany', ['BRA', 'ARG', 'COL', 'PER', 'CHL']), round=3, w=[('bigcount', 0.1, 'ABOUT 1.5 BILLION CATTLE', 'cow')])
F(33, 'BRA', 'cow', '238M', '213M', 1.1, 3)
F(36, 'ARG', 'cow', '52.8M', '47M', 1.1, 3, w=[('sticker', 0.2, 'THE LAND OF THE STEAK', 'steak')])
F(38, 'PRY', 'cow', '13.6M', '6.4M', 2.1, 3)
S(39, cam=('fitmany', ['URY', 'PRY', 'ARG']), round=3, w=[('sticker', 0.1, 'THE COW CHAMPION...', 'crown')])
F(40, 'URY', 'cow', '11.6M', '3.44M', 3.4, 3)
F(42, 'URY', 'cow', '11.6M', '3.44M', 3.4, 3, cont=True, w=[('eartag', 0.2)])
F(43, 'IRL', 'cow', '6.9M', '5.46M', 1.3, 3)
F(45, 'IRL', 'cow', '6.9M', '5.46M', 1.3, 3, cont=True, rain='rain', w=[('sticker', 0.2, 'GREENEST GRASS IN EUROPE', 'grass')])
F(46, 'SDS', 'cow', '14.3M', '~12M', 1.2, 3)
F(48, 'SDS', 'cow', '14.3M', '~12M', 1.2, 3, cont=True, w=[('triple', 0.2)])
F(49, 'SDS', 'cow', '14.3M', '~12M', 1.2, 3, cont=True, w=[('sticker', 0.2, 'NAMED AFTER HIS FAVOURITE BULL', 'ox')])
S(50, cam=('world',), round=4, w=[('roundcard', 0.0)])
F(51, 'GBR', 'sheep', '31M', '69M', 0.45, 4)
F(53, 'AUS', 'sheep', '65.8M', '27.6M', 2.4, 4)
F(54, 'AUS', 'sheep', '65.8M', '27.6M', 2.4, 4, cont=True, w=[('past', 0.1, 'AUSTRALIA', 'au', '1970', 180, 14, '2025', 65.8, 2.4)])
F(55, 'MRT', 'sheep', '11.2M', '5.2M', 2.2, 4, w=[('sticker', 1.6, 'ONE OF THE DRIEST COUNTRIES ON EARTH', 'desert')])
F(56, 'NZL', 'sheep', '23.4M', '5.3M', 4.4, 4)
F(58, 'NZL', 'sheep', '23.4M', '5.3M', 4.4, 4, cont=True, w=[('past', 0.1, 'NEW ZEALAND', 'nz', '1982', 70, 22, '2025', 23.4, 4.4)])
F(60, 'NZL', 'sheep', '23.4M', '5.3M', 4.4, 4, cont=True, w=[('sticker2', 0.2, 'MANY SHEEP FARMS BECAME DAIRY FARMS & FORESTS', 'milk', 'tree')])
S(61, cam=('world',), round=4, w=[('sticker', 0.1, 'MOST SHEEP PER PERSON TODAY?', 'question')], qmarks=True)
F(62, 'MNG', 'sheep', '23.9M', '3.5M', 6.8, 4)
S(64, cam=('world',), round=5, w=[('roundcard', 0.0)])
F(65, 'TCD', 'goat', '49.3M', '~20M', 2.5, 5, w=[('sticker', 1.0, 'FAO ESTIMATE', 'goat')])
F(67, 'MNG', 'goat', '23.2M', '3.5M', 6.6, 5)
F(68, 'MNG', 'goat', '23.2M', '3.5M', 6.6, 5, cont=True, w=[('sticker', 0.2, 'GOAT WOOL = CASHMERE', 'yarn')])
S(69, cam=('world',), round=5, w=[('sticker', 0.1, 'ZOOM OUT: WHOLE REGIONS', 'globe')])
S(70, cam=('fitmany', ['BRA', 'ARG', 'PRY', 'URY']), hl=['BRA', 'ARG', 'PRY', 'URY'],
  w=[('region', 0.3, ['br', 'ar', 'py', 'uy'], 'cow', '316M COWS', '270M PEOPLE')])
S(71, cam=('fitmany', ['AUS', 'NZL']), hl=['AUS', 'NZL'], w=[('region', 0.3, ['au', 'nz'], 'sheep', '89M SHEEP', '33M PEOPLE')])
S(72, cam=('world',), round=6, w=[('roundcard', 0.0), ('rank', 1.2)])
RANK = [('AUS', 'au', 'Australia', 3.5), ('URY', 'uy', 'Uruguay', 4.8), ('NZL', 'nz', 'New Zealand', 6.2),
        ('TCD', 'td', 'Chad', 6.6), ('MNG', 'mn', 'Mongolia', 15.0)]
F(73, 'AUS', 'all', '~98M', '27.6M', 3.5, 6, rank=1)
F(74, 'URY', 'all', '16.4M', '3.44M', 4.8, 6, rank=2)
F(75, 'NZL', 'all', '33M', '5.3M', 6.2, 6, rank=3)
F(76, 'TCD', 'all', '134M', '~20M', 6.6, 6, rank=4)
F(77, 'TCD', 'all', '134M', '~20M', 6.6, 6, rank=4, cont=True, w=[('triple2', 0.2)])
S(78, cam=('world',), round=6, rank=4, w=[('sticker', 0.1, 'AND NUMBER 1 IS...', 'eyes')], qmarks=True)
F(79, 'MNG', 'all', '52.5M', '3.5M', 15.0, 6, rank=5, confetti=True)
F(81, 'MNG', 'horse', '5.1M', '3.5M', 1.5, 6, cont=True, rank=5, w=[('horses', 0.3)])
F(82, 'MNG', 'all', '58.1M', '3.5M', 16.6, 6, cont=True, rank=5, w=[('five', 0.2)])
F(83, 'MNG', 'all', '58.1M', '3.5M', 16.6, 6, cont=True, rank=5, w=[('census', 0.2)])
F(84, 'MNG', 'all', '58.1M', '3.5M', 16.6, 6, cont=True, rank=5, rain='snow', w=[('dzud', 0.2)])
S(85, cam=('world',), w=[('sticker', 0.1, 'THE BIGGEST TWIST', 'scale')])
S(86, cam=('world',), w=[('biomass', 0.0)], bio=86)
S(89, cam=('world',), w=[('biomass', 0.0), ('sticker', 0.6, "THEY DON'T JUST OUTNUMBER US... THEY OUTWEIGH US", 'muscle')], bio=89)
S(90, cam=('world',), w=[('outro', 0.0)], outro=True)

for i, sc in enumerate(SC):
    sc['t0'] = LN(sc['n'])['t0'] if i else 0.0
    sc['t1'] = LN(SC[i + 1]['n'])['t0'] if i + 1 < len(SC) else TOTAL + 1
    sc['i'] = i
# rounds persist across scenes
cur = None
for sc in SC:
    if 'round' in sc: cur = sc['round']
    elif sc['n'] >= 85: cur = None
    sc['rnd'] = cur
# reveal time of the banner = start of scene, or the first scene of a continued country
for i, sc in enumerate(SC):
    if sc.get('cont'):
        j = i
        while SC[j].get('cont'): j -= 1
        sc['tb'] = SC[j]['t0']
    else:
        sc['tb'] = sc['t0']
RC_END = {}
for sc in SC:
    if any(w[0] == 'roundcard' for w in sc.get('w', [])): RC_END[sc['n']] = sc['t0'] + 2.7
for sc in SC:
    for n, te in RC_END.items():
        if sc['n'] != n and sc['t0'] < te and sc['t0'] > te - 4: sc['tb'] = max(sc['tb'], te - 0.15)
# speech lines (country voices) live inside scenes
PL = [l for l in TL['lines'] if l['kind'] == 'P']

def scene_at(t):
    for sc in SC:
        if sc['t0'] <= t < sc['t1']: return sc
    return SC[-1]

# ------------------------------------------------------------------ camera
WORLD = (0.0, 120.0, 5700 / W)
def cam_for(sc):
    c = sc['cam']
    if c[0] == 'world': return WORLD
    if ui_at(sc, 'past'):
        cx, cy, s = cam_for({**sc, 'w': []})
        return (cx + 330 * s, cy, s)
    isos = c[1]
    bbs = np.array([bbox(i) for i in isos])
    x0, y0 = bbs[:, 0].min(), bbs[:, 1].min(); x1, y1 = bbs[:, 2].max(), bbs[:, 3].max()
    fw, fh = (0.46, 0.50) if c[0] == 'fit' else (0.62, 0.62)
    s = max((x1 - x0) / (W * fw), (y1 - y0) / (H * fh))
    s = max(s, 0.05)
    # leave room for the top banner: content centred slightly low
    return ((x0 + x1) / 2, (y0 + y1) / 2 + 40 * s, s)

def drift(base, sc, t):
    u = clamp((t - sc['t0']) / max(1.0, sc['t1'] - sc['t0']))
    cx, cy, s = base
    k = 1 - 0.06 * u                 # slow push-in, never static
    return (cx + s * 18 * math.sin(0.35 * t), cy + s * 10 * math.cos(0.29 * t), s * k)

def camera(t):
    sc = scene_at(t); i = sc['i']
    tgt = drift(cam_for(sc), sc, t)
    if i == 0: return tgt
    prev = SC[i - 1]
    if cam_for(prev) == cam_for(sc): return tgt
    dur = 1.1
    u = (t - sc['t0']) / dur
    if u >= 1: return tgt
    a = drift(cam_for(prev), prev, sc['t0'])
    e = ease_io(u)
    # zoom out a little mid-way for long moves (feels like a flight)
    ls = math.log(a[2]) * (1 - e) + math.log(tgt[2]) * e
    d = math.hypot(tgt[0] - a[0], tgt[1] - a[1]) / max(a[2], tgt[2]) / W
    ls += 0.35 * min(1.2, d) * math.sin(math.pi * e)
    return (a[0] * (1 - e) + tgt[0] * e, a[1] * (1 - e) + tgt[1] * e, math.exp(ls))

def w2s(x, y, cam):
    cx, cy, s = cam
    return W / 2 + (np.asarray(x) - cx) / s, H / 2 - (np.asarray(y) - cy) / s

# ------------------------------------------------------------------ map
# GeoCrazy identity: Natural Earth relief texture (Equal Earth), dark navy ocean (see build_texture.py)
TXM, TYM = 2712.0, 1320.0
OCEAN_EDGE = (22, 62, 104)
TEX = [(0.34, 'tex_near'), (0.68, 'tex_mid'), (1.36, 'tex_far')]
_TEXC = {}
def _tex(i):
    if i not in _TEXC: _TEXC[i] = cv2.cvtColor(cv2.imread(f'{DATA}/{TEX[i][1]}.jpg', cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB)
    return _TEXC[i]
def _vignette():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.hypot((xx - W / 2) / W, (yy - H / 2) / H)
    return (1.0 - 0.28 * np.clip(r / 0.72, 0, 1) ** 2)[..., None].astype(np.float32)
VIG = _vignette()
OCEAN = np.zeros((H, W, 3), np.uint8)

def draw_map(img, cam, dim=0.0):
    cx, cy, s = cam
    i = 0 if s < 0.68 else (1 if s < 1.36 else 2)
    upp = TEX[i][0]; tex = _tex(i); k = s / upp
    x0 = (cx - W / 2 * s + TXM) / upp; y0 = (TYM - (cy + H / 2 * s)) / upp
    M = np.float32([[k, 0, x0 + 0.5 * k - 0.5], [0, k, y0 + 0.5 * k - 0.5]])
    cv2.warpAffine(tex, M, (W, H), dst=img, flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP,
                   borderMode=cv2.BORDER_CONSTANT, borderValue=OCEAN_EDGE)
    vx0, vx1 = cx - W / 2 * s, cx + W / 2 * s; vy0, vy1 = cy - H / 2 * s, cy + H / 2 * s
    vis = (PB[:, 2] > vx0) & (PB[:, 0] < vx1) & (PB[:, 3] > vy0) & (PB[:, 1] < vy1)
    pl = []
    for kk in np.nonzero(vis)[0]:
        bb = POLYS[kk]['bb']
        if (bb[2] - bb[0]) / s < 6 and (bb[3] - bb[1]) / s < 6: continue
        p = POLYS[kk]['p']; n = len(p); step = 1
        if s > 1.5 and n > 200: step = 3
        elif s > 0.6 and n > 400: step = 2
        q = p[::step]
        pl.append(np.round(np.c_[W / 2 + (q[:, 0] - cx) / s, H / 2 - (q[:, 1] - cy) / s] * 8).astype(np.int32))
    if pl:
        ov = img.copy()
        cv2.polylines(ov, pl, True, (250, 246, 232), 2 if s < 1.2 else 1, cv2.LINE_AA, shift=3)
        cv2.addWeighted(ov, 0.45, img, 0.55, 0, dst=img)
    f = VIG * (1 - dim)
    add = np.array([16, 30, 52], np.float32) * dim
    img[:] = np.clip(img.astype(np.float32) * f + add, 0, 255).astype(np.uint8)

def country_screen(iso, cam, scale=1.0, anchor=None):
    pls = []
    for P in BYISO[iso]:
        x, y = w2s(P['p'][:, 0], P['p'][:, 1], cam)
        if anchor is not None and scale != 1.0:
            x = anchor[0] + (x - anchor[0]) * scale; y = anchor[1] + (y - anchor[1]) * scale
        pls.append(np.c_[x, y])
    return pls

def fill_flag(img, iso, iso2, cam, scale=1.0, anchor=None, shadow=True, outline=4, alpha=1.0):
    pls = country_screen(iso, cam, scale, anchor)
    a = np.concatenate(pls)
    X0, Y0 = int(max(0, a[:, 0].min() - 12)), int(max(0, a[:, 1].min() - 12))
    X1, Y1 = int(min(W, a[:, 0].max() + 14)), int(min(H, a[:, 1].max() + 16))
    if X1 - X0 < 2 or Y1 - Y0 < 2: return
    ipl = [np.round((p - [X0, Y0]) * 8).astype(np.int32) for p in pls]
    hw = (Y1 - Y0, X1 - X0)
    m = np.zeros(hw, np.uint8)
    cv2.fillPoly(m, ipl, 255, cv2.LINE_AA, shift=3)
    reg = img[Y0:Y1, X0:X1]
    if shadow:
        sh = np.zeros(hw, np.uint8)
        cv2.fillPoly(sh, [p + np.int32([5 * 8, 8 * 8]) for p in ipl], 255, cv2.LINE_AA, shift=3)
        sh = cv2.GaussianBlur(sh, (0, 0), 4)
        k = (sh.astype(np.float32) / 255 * 0.32 * alpha)[..., None]
        reg[:] = (reg * (1 - k)).astype(np.uint8)
    # flag stretched to the country's main box, 'cover'
    bx0, by0, bx1, by1 = bbox(iso)
    sx0, sy1 = w2s(bx0, by0, cam); sx1, sy0 = w2s(bx1, by1, cam)
    if anchor is not None and scale != 1.0:
        sx0 = anchor[0] + (sx0 - anchor[0]) * scale; sx1 = anchor[0] + (sx1 - anchor[0]) * scale
        sy0 = anchor[1] + (sy0 - anchor[1]) * scale; sy1 = anchor[1] + (sy1 - anchor[1]) * scale
    f = flag(iso2); fh, fw = f.shape[:2]
    bw, bh = max(2, sx1 - sx0), max(2, sy1 - sy0)
    sc = max(bw / fw, bh / fh)
    M = np.float32([[sc, 0, (sx0 + sx1) / 2 - fw * sc / 2 - X0], [0, sc, (sy0 + sy1) / 2 - fh * sc / 2 - Y0]])
    fl = cv2.warpAffine(f, M, (hw[1], hw[0]), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    k = (m.astype(np.float32) / 255 * alpha)[..., None]
    reg[:] = (fl * k + reg * (1 - k)).astype(np.uint8)
    if outline:
        cv2.polylines(reg, ipl, True, NAVY, outline, cv2.LINE_AA, shift=3)

# ------------------------------------------------------------------ drawing helpers
def blit(dst, rgba, x, y, alpha=1.0, scale=1.0, anchor=(0.5, 0.5), rot=0.0):
    if alpha <= 0.003 or scale <= 0.01: return
    if abs(scale - 1) > 0.002:
        h, w = rgba.shape[:2]
        nw, nh = max(1, int(round(w * scale))), max(1, int(round(h * scale)))
        rgba = cv2.resize(rgba, (nw, nh), interpolation=cv2.INTER_AREA if scale < 1 else cv2.INTER_LINEAR)
    if abs(rot) > 0.2:
        h, w = rgba.shape[:2]
        Mr = cv2.getRotationMatrix2D((w / 2, h / 2), rot, 1.0)
        rgba = cv2.warpAffine(rgba, Mr, (w, h), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0))
    h, w = rgba.shape[:2]
    x0 = int(round(x - anchor[0] * w)); y0 = int(round(y - anchor[1] * h))
    X0, Y0 = max(0, x0), max(0, y0); X1, Y1 = min(W, x0 + w), min(H, y0 + h)
    if X1 <= X0 or Y1 <= Y0: return
    src = rgba[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]
    a = src[..., 3:4].astype(np.float32) * (alpha / 255.0)
    d = dst[Y0:Y1, X0:X1]
    d[:] = (src[..., :3] * a + d * (1 - a)).astype(np.uint8)

def face(img, x, y, r, t, look=(0, 0), talk=0.0, blink=0.0):
    sc = 8
    def ell(cx, cy, ax, ay, col, th=-1, a0=0, a1=360):
        cv2.ellipse(img, (int(round(cx * sc)), int(round(cy * sc))), (max(1, int(ax * sc)), max(1, int(ay * sc))),
                    0, a0, a1, col, th, cv2.LINE_AA, shift=3)
    gap = r * 1.1; hgt = max(0.1, 1 - blink); lw = max(2, r * 0.17)
    # blush
    ov = img.copy()
    for sx in (-1, 1):
        ell(x + sx * gap * 1.45, y + r * 1.25, r * 0.42, r * 0.26, (240, 120, 130))
    cv2.addWeighted(ov, 0.45, img, 0.55, 0, img)
    for sx in (-1, 1):
        ex = x + sx * gap
        ell(ex, y, r + lw / 2, r * 1.15 * hgt + lw / 2, (25, 30, 45))
        ell(ex, y, r - lw / 2, (r * 1.15 - lw / 2) * hgt, (255, 255, 255))
        if hgt > 0.35:
            px = ex + look[0] * r * 0.36; py = y + look[1] * r * 0.36 * hgt
            ell(px, py, r * 0.5, r * 0.5 * min(1, hgt * 1.2), (20, 22, 30))
            ell(px - r * 0.18, py - r * 0.2, r * 0.17, r * 0.17, (255, 255, 255))
    my = y + r * 1.6
    if talk > 0.05:
        ell(x, my, r * 0.48, r * (0.12 + 0.42 * talk), (60, 20, 30))
        ell(x, my + r * 0.18 * talk, r * 0.26, r * 0.14 * talk, (235, 100, 110))
    else:
        ell(x, my - r * 0.1, r * 0.5, r * 0.34, (25, 30, 45), max(2, int(r * 0.15)), 15, 165)

def blink_at(t, seed=0):
    p = (t + seed * 1.37) % 3.7
    return 1 - abs(p - 0.09) / 0.09 if p < 0.18 else 0.0

# ------------------------------------------------------------------ UI widgets (PIL)
def card(w, h, fill=WHITE, out=NAVY, r=18, ow=4, shadow=7):
    im = Image.new('RGBA', (int(w + 2 * shadow + 10), int(h + 2 * shadow + 10)), (0, 0, 0, 0))
    o = shadow
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((o + 5, o + 7, o + w + 5, o + h + 7), r, fill=(10, 18, 34, 255))   # hard offset shadow
    d.rounded_rectangle((o, o, o + w, o + h), r, fill=fill, outline=out, width=ow)
    return im, (o, o)
def text(d, xy, s, font, fill=INK, anchor='la', stroke=0, sfill=NAVY):
    d.text(xy, s, font=font, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=sfill)
def tw(s, font):
    b = font.getbbox(s); return b[2] - b[0]
def np_rgba(im): return np.asarray(im, dtype=np.uint8).copy()
def paste_emoji(im, name, x, y, size, anchor='mm'):
    e = emoji_pil(name).copy(); e.thumbnail((size, size), Image.LANCZOS)
    if anchor == 'mm': x, y = x - e.width / 2, y - e.height / 2
    elif anchor == 'lm': y = y - e.height / 2
    im.alpha_composite(e, (int(x), int(y)))
def flag_img(iso2, w, h, r=6):
    f = Image.fromarray(cv2.resize(flag(iso2), (w, h), interpolation=cv2.INTER_AREA)).convert('RGBA')
    m = Image.new('L', (w, h), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), r, fill=255)
    f.putalpha(m)
    fr = Image.new('RGBA', (w + 4, h + 4), (0, 0, 0, 0))
    ImageDraw.Draw(fr).rounded_rectangle((0, 0, w + 3, h + 3), r + 2, fill=NAVY)
    fr.alpha_composite(f, (2, 2))
    return fr
def big_text(s, size, fill=WHITE, stroke=None):
    f = fnt('T', size); st = stroke or max(6, size // 9)
    w = tw(s, f) + 4 * st + 20; h = int(size * 1.45) + 2 * st
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.text((w / 2 + 5, h / 2 + 7), s, font=f, fill=(10, 18, 34), anchor='mm', stroke_width=st, stroke_fill=(10, 18, 34))
    d.text((w / 2, h / 2), s, font=f, fill=fill, anchor='mm', stroke_width=st, stroke_fill=(10, 18, 34))
    return im

def fmt_ratio(v):
    if v < 1: return f'{v:.2f}'.rstrip('0')
    return f'{v:.1f}' if v < 10 else (f'{v:.1f}' if v < 20 and abs(v - round(v)) > 0.05 else f'{v:.0f}')

@functools.lru_cache(maxsize=64)
def ui_round_pill(num):
    title, em = ROUNDS[num]
    lab = 'FINAL ROUND' if num == 6 else f'ROUND {num}'
    f1 = fnt('T', 30)
    w = tw(lab, f1) + tw(title, f1) + 120
    im, (o, _) = card(w, 62)
    d = ImageDraw.Draw(im)
    lw = tw(lab, f1) + 28
    d.rounded_rectangle((o + 9, o + 9, o + 9 + lw, o + 53), 12, fill=BLUE)
    text(d, (o + 9 + lw / 2, o + 32), lab, f1, WHITE, 'mm')
    text(d, (o + 9 + lw + 16, o + 32), title, f1, INK, 'lm')
    paste_emoji(im, em, o + w - 34, o + 31, 42)
    return np_rgba(im)

@functools.lru_cache(maxsize=512)
def ui_counter(metric, val100, maxv10):
    val = val100 / 100; mx = maxv10 / 10
    w, h = 430, 156
    im, (o, _) = card(w, h)
    d = ImageDraw.Draw(im)
    em = {'all': 'trophy'}.get(metric, metric)
    paste_emoji(im, em, o + 40, o + 46, 50)
    text(d, (o + 74, o + 32), MET[metric], fnt('T', 28), (30, 110, 190), 'lm')
    text(d, (o + 74, o + 62), 'PER PERSON', fnt('T', 25), INK, 'lm')
    text(d, (o + w - 22, o + 50), fmt_ratio(round(val, 2 if val < 1 else 1)), fnt('T', 74), INK, 'rm')
    bx0, by0, bx1, by1 = o + 20, o + 98, o + w - 20, o + 126
    d.rounded_rectangle((bx0, by0, bx1, by1), 14, fill=(226, 232, 240), outline=NAVY, width=3)
    # bar: 1 animal per person marked at 1/4 of the bar on a log-ish scale
    def pos(v): return min(1.0, math.log1p(v) / math.log1p(max(mx, 2)))
    col = GREEN if val >= 1 else RED
    fw = (bx1 - bx0 - 6) * pos(val)
    if fw > 6: d.rounded_rectangle((bx0 + 3, by0 + 3, bx0 + 3 + fw, by1 - 3), 11, fill=col)
    x1 = bx0 + 3 + (bx1 - bx0 - 6) * pos(1.0)
    d.line((x1, by0 - 5, x1, by1 + 5), fill=NAVY, width=3)
    lab = 'MORE ANIMALS THAN PEOPLE' if val >= 1 else 'FEWER ANIMALS THAN PEOPLE'
    text(d, (o + w / 2, o + 143), lab, fnt('B', 17), GREEN if val >= 1 else RED, 'mm')
    return np_rgba(im)

@functools.lru_cache(maxsize=64)
def ui_country(iso2, name, people):
    f1 = fnt('T', 34 if len(name) < 14 else 28)
    w = max(320, tw(name.upper(), f1) + 120)
    im, (o, _) = card(w, 70)
    d = ImageDraw.Draw(im)
    im.alpha_composite(flag_img(iso2, 66, 46), (o + 12, o + 10))
    text(d, (o + 92, o + 26), name.upper(), f1, INK, 'lm')
    paste_emoji(im, 'person', o + 102, o + 53, 22)
    text(d, (o + 116, o + 54), f'{people} people', fnt('B', 18), GREY, 'lm')
    return np_rgba(im)

@functools.lru_cache(maxsize=64)
def ui_next(isos):
    w = 140 + len(isos) * 66
    im, (o, _) = card(w, 66)
    d = ImageDraw.Draw(im)
    text(d, (o + 18, o + 34), 'UP NEXT', fnt('T', 26), INK, 'lm')
    for k, c in enumerate(isos):
        im.alpha_composite(flag_img(c, 54, 38), (o + 126 + k * 66, o + 13))
    return np_rgba(im)

@functools.lru_cache(maxsize=2)
def ui_watermark():
    f = fnt('T', 30)
    w = 54 + tw('GeoCrazy', f) + 16
    im = Image.new('RGBA', (w + 10, 64), (0, 0, 0, 0))
    g = GLOBE.resize((50, 50), Image.LANCZOS); im.alpha_composite(g, (4, 7))
    d = ImageDraw.Draw(im)
    d.text((60, 32), 'Geo', font=f, fill=WHITE, anchor='lm', stroke_width=4, stroke_fill=(8, 14, 30))
    d.text((60 + tw('Geo', f) + 1, 32), 'Crazy', font=f, fill=(255, 196, 0), anchor='lm', stroke_width=4, stroke_fill=(8, 14, 30))
    return np_rgba(im)

def logo_big(h):
    f = fnt('T', int(h * 0.62)); gw = h
    wd = gw + 12 + tw('GeoCrazy', f) + 30
    im = Image.new('RGBA', (wd, h + 20), (0, 0, 0, 0))
    im.alpha_composite(GLOBE.resize((gw, gw), Image.LANCZOS), (0, 10))
    d = ImageDraw.Draw(im); x = gw + 14; st = max(4, h // 14)
    d.text((x, h // 2 + 10), 'Geo', font=f, fill=WHITE, anchor='lm', stroke_width=st, stroke_fill=(8, 14, 30))
    d.text((x + tw('Geo', f) + 2, h // 2 + 10), 'Crazy', font=f, fill=(255, 196, 0), anchor='lm', stroke_width=st, stroke_fill=(8, 14, 30))
    return im

@functools.lru_cache(maxsize=64)
def ui_banner(iso2, name, an, animals, people, ratio):
    f1 = fnt('T', 54)
    em = {'all': 'trophy'}.get(an, an)
    good = ratio >= 1
    title = name.upper()
    l2 = f'{animals} {MET[an]}  ·  {people} PEOPLE' if animals else f'{people} PEOPLE'
    f2 = fnt('T', 30)
    l3 = f'{fmt_ratio(ratio)} {MET[an]} PER PERSON'
    f3 = fnt('T', 40)
    w = max(tw(title, f1) + 120, tw(l2, f2) + 120, tw(l3, f3) + 150, 560)
    im, (o, _) = card(w, 190, r=22, ow=5)
    d = ImageDraw.Draw(im)
    tx = o + (w - (tw(title, f1) + 92)) / 2
    im.alpha_composite(flag_img(iso2, 74, 50), (int(tx), o + 16))
    text(d, (tx + 92, o + 42), title, f1, INK, 'lm')
    text(d, (o + w / 2, o + 100), l2, f2, GREY, 'mm')
    pw = tw(l3, f3) + 100
    d.rounded_rectangle((o + w / 2 - pw / 2, o + 124, o + w / 2 + pw / 2, o + 176), 16, fill=GREEN if good else RED, outline=NAVY, width=3)
    paste_emoji(im, em, o + w / 2 - pw / 2 + 34, o + 150, 40)
    text(d, (o + w / 2 + 18, o + 151), l3, f3, WHITE, 'mm')
    return np_rgba(im)

@functools.lru_cache(maxsize=64)
def ui_bubble(txt, flip=False):
    f = fnt('B', 30)
    w = tw(txt, f) + 46; h = 64
    im = Image.new('RGBA', (w + 30, h + 44), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    tx = 34
    d.rounded_rectangle((8, 10, w + 8, h + 10), 22, fill=(10, 18, 34, 255))
    d.polygon([(tx - 2, h - 4), (tx + 22, h - 4), (tx - 8, h + 32)], fill=WHITE, outline=NAVY)
    d.rounded_rectangle((3, 3, w + 3, h + 3), 22, fill=WHITE, outline=NAVY, width=4)
    d.polygon([(tx + 2, h - 6), (tx + 19, h - 6), (tx - 4, h + 24)], fill=WHITE)
    d.line([(tx + 21, h + 1), (tx - 7, h + 31)], fill=NAVY, width=4)
    d.line([(tx - 1, h + 1), (tx - 7, h + 31)], fill=NAVY, width=4)
    text(d, (w / 2 + 3, h / 2 + 3), txt, f, INK, 'mm')
    if flip:
        # mirror the shape, keep the text readable
        m = im.transpose(Image.FLIP_LEFT_RIGHT)
        txtl = Image.new('RGBA', im.size, (0, 0, 0, 0)); dd = ImageDraw.Draw(txtl)
        dd.rounded_rectangle((im.width - w - 3 + 6, 3 + 6, im.width - 3 - 6, h + 3 - 6), 16, fill=WHITE)
        m.alpha_composite(txtl)
        text(ImageDraw.Draw(m), (im.width - w / 2 - 3, h / 2 + 3), txt, f, INK, 'mm')
        im = m
    return np_rgba(im)

@functools.lru_cache(maxsize=16)
def ui_roundcard(num):
    title, em = ROUNDS[num]
    lab = 'FINAL ROUND' if num == 6 else f'ROUND {num}'
    f2 = fnt('T', 84 if len(title) < 12 else 60)
    w = max(560, tw(title, f2) + 120)
    im, (o, _) = card(w, 300, r=28, ow=5)
    d = ImageDraw.Draw(im)
    f1 = fnt('T', 36); lw = tw(lab, f1) + 44
    d.rounded_rectangle((o + w / 2 - lw / 2, o + 22, o + w / 2 + lw / 2, o + 72), 14, fill=BLUE)
    text(d, (o + w / 2, o + 47), lab, f1, WHITE, 'mm')
    paste_emoji(im, em, o + w / 2, o + 150, 110)
    text(d, (o + w / 2, o + 252), title, f2, INK, 'mm')
    return np_rgba(im)

@functools.lru_cache(maxsize=64)
def ui_sticker(txt, em=None, em2=None, size=44, bg=YEL, rot=-2.5):
    f = fnt('T', size)
    ex = (size + 26) if em else 0; ex2 = (size + 26) if em2 else 0
    w = tw(txt, f) + 50 + ex + ex2; h = int(size * 1.7)
    im, (o, _) = card(w, h, fill=bg, r=16)
    d = ImageDraw.Draw(im)
    if em: paste_emoji(im, em, o + 22 + size / 2 + 4, o + h / 2, int(size * 1.25))
    if em2: paste_emoji(im, em2, o + w - 22 - size / 2 - 4, o + h / 2, int(size * 1.25))
    text(d, (o + ex + (w - ex - ex2) / 2, o + h / 2 + 2), txt, f, INK, 'mm')
    im = im.rotate(rot, resample=Image.BICUBIC, expand=True)
    return np_rgba(im)

def ui_versus(u):
    w, h = 1240, 330
    im, (o, _) = card(w, h, r=30, ow=5)
    d = ImageDraw.Draw(im)
    for k, (em, val, lab, col) in enumerate([('chicken', 27.7, 'CHICKENS', (230, 120, 30)), ('person', 8.2, 'PEOPLE', BLUE)]):
        cx = o + w * (0.26 if k == 0 else 0.74)
        paste_emoji(im, em, cx, o + 90, 120)
        v = val * ease_out(u * 1.3 - k * 0.25)
        text(d, (cx, o + 210), f'{v:.1f} BILLION', fnt('T', 70), col, 'mm')
        text(d, (cx, o + 275), lab, fnt('T', 40), INK, 'mm')
    d.ellipse((o + w / 2 - 52, o + h / 2 - 52, o + w / 2 + 52, o + h / 2 + 52), fill=YEL, outline=NAVY, width=5)
    text(d, (o + w / 2, o + h / 2 + 2), 'VS', fnt('T', 46), INK, 'mm')
    return np_rgba(im)

def ui_ratio3(u):
    w, h = 1080, 280
    im, (o, _) = card(w, h, r=30, ow=5)
    d = ImageDraw.Draw(im)
    paste_emoji(im, 'person', o + 110, o + 110, 140)
    text(d, (o + 240, o + 110), '=', fnt('T', 110), INK, 'mm')
    n = int(min(3, u * 6))
    for k in range(3):
        if k < n: paste_emoji(im, 'chicken', o + 380 + k * 170, o + 110, 140)
    if u > 0.55:
        text(d, (o + 905, o + 110), '+', fnt('T', 110), GREEN, 'mm')
    text(d, (o + w / 2, o + 238), 'MORE THAN 3 CHICKENS FOR EVERY PERSON', fnt('T', 44), INK, 'mm')
    return np_rgba(im)

@functools.lru_cache(maxsize=4)
def ui_mystery():
    w, h = 900, 300
    im, (o, _) = card(w, h, fill=(24, 40, 68), out=(120, 170, 230), r=30, ow=5)
    d = ImageDraw.Draw(im)
    paste_emoji(im, 'question', o + 120, o + 150, 170)
    text(d, (o + 540, o + 92), 'ONE COUNTRY HAS', fnt('T', 50), WHITE, 'mm')
    d.text((o + 540, o + 172), '16+ ANIMALS', font=fnt('T', 92), fill=YEL, anchor='mm', stroke_width=7, stroke_fill=(10, 18, 34))
    text(d, (o + 540, o + 250), 'FOR EVERY PERSON', fnt('T', 50), WHITE, 'mm')
    return np_rgba(im)

@functools.lru_cache(maxsize=2)
def ui_guess():
    im, (o, _) = card(900, 150, fill=YEL, r=22)
    d = ImageDraw.Draw(im)
    text(d, (o + 450, o + 56), 'WHICH COUNTRY IS IT?', fnt('T', 62), INK, 'mm')
    text(d, (o + 450, o + 114), "DROP YOUR GUESS IN THE COMMENTS · WE'LL CHECK AT THE END", fnt('B', 24), INK, 'mm')
    return np_rgba(im.rotate(-2, resample=Image.BICUBIC, expand=True))

def ui_formula(u):
    w, h = 1180, 250
    im, (o, _) = card(w, h, r=30, ow=5)
    d = ImageDraw.Draw(im)
    ems = ['cow', 'sheep', 'goat', 'pig', 'chicken']
    for k, e in enumerate(ems):
        if u * 6 > k: paste_emoji(im, e, o + 90 + k * 105, o + 100, 96)
    text(d, (o + 640, o + 100), '÷', fnt('T', 120), INK, 'mm')
    if u > 0.5: paste_emoji(im, 'person', o + 780, o + 100, 110)
    text(d, (o + 900, o + 100), '=', fnt('T', 100), INK, 'mm')
    if u > 0.75: paste_emoji(im, 'question', o + 1060, o + 100, 110)
    text(d, (o + w / 2, o + 205), 'FARM ANIMALS ÷ PEOPLE', fnt('T', 44), (30, 110, 190), 'mm')
    return np_rgba(im)

@functools.lru_cache(maxsize=2)
def ui_rule():
    w, h = 1020, 110
    im, (o, _) = card(w, h, fill=GREEN, r=24, ow=5)
    d = ImageDraw.Draw(im)
    paste_emoji(im, 'check', o + 60, o + h / 2, 70)
    text(d, (o + w / 2 + 40, o + h / 2 + 2), 'BIGGER THAN 1 = MORE ANIMALS THAN PEOPLE', fnt('T', 44), WHITE, 'mm')
    return np_rgba(im)

@functools.lru_cache(maxsize=2)
def ui_sources():
    w, h = 1040, 230
    im, (o, _) = card(w, h, r=28, ow=5)
    d = ImageDraw.Draw(im)
    text(d, (o + w / 2, o + 48), 'WHERE THE NUMBERS COME FROM', fnt('T', 44), (30, 110, 190), 'mm')
    text(d, (o + w / 2, o + 112), 'UN FOOD AND AGRICULTURE ORGANIZATION (FAOSTAT)', fnt('T', 40), INK, 'mm')
    text(d, (o + w / 2, o + 168), '+ NATIONAL STATISTICS OFFICES', fnt('T', 40), INK, 'mm')
    text(d, (o + w / 2, o + 208), 'latest year available · sources in the description', fnt('B', 22), GREY, 'mm')
    return np_rgba(im)

def ui_chips(u):
    w, h = 1300, 200
    im, (o, _) = card(w, h, r=28, ow=5)
    d = ImageDraw.Draw(im)
    for k in range(5):
        title, em = ROUNDS[k + 1]
        cx = o + 140 + k * 255
        a = clamp(u * 5 - k * 0.8)
        if a <= 0: continue
        paste_emoji(im, em, cx, o + 78, int(96 * (0.6 + 0.4 * ease_back(a, 2.5))))
        text(d, (cx, o + 160), title, fnt('T', 36), INK, 'mm')
    return np_rgba(im)

def ui_bigcount(txt, em, u):
    w, h = 1000, 200
    im, (o, _) = card(w, h, r=28, ow=5)
    d = ImageDraw.Draw(im)
    for k in range(7):
        if u * 10 > k: paste_emoji(im, em, o + 120 + k * 128, o + 64, 84)
    text(d, (o + w / 2, o + 150), txt, fnt('T', 62), INK, 'mm')
    return np_rgba(im)

def arrow(d, x, y, s=1.0):
    d.polygon([(x - 34 * s, y - 9 * s), (x + 6 * s, y - 9 * s), (x + 6 * s, y - 24 * s), (x + 36 * s, y), (x + 6 * s, y + 24 * s),
               (x + 6 * s, y + 9 * s), (x - 34 * s, y + 9 * s)], fill=INK)

@functools.lru_cache(maxsize=2)
def ui_lifecycle():
    w, h = 980, 200
    im, (o, _) = card(w, h, r=28, ow=5)
    d = ImageDraw.Draw(im)
    paste_emoji(im, 'chick', o + 110, o + 80, 110); arrow(d, o + 230, o + 80)
    paste_emoji(im, 'chicken', o + 350, o + 80, 110); arrow(d, o + 470, o + 80)
    paste_emoji(im, 'plate', o + 590, o + 80, 110)
    text(d, (o + 820, o + 62), 'ONLY A', fnt('T', 44), INK, 'mm'); text(d, (o + 820, o + 112), 'FEW WEEKS', fnt('T', 50), RED, 'mm')
    text(d, (o + w / 2, o + 172), 'MILLIONS OF CHICKENS ON FARMS AT THE SAME TIME', fnt('B', 26), GREY, 'mm')
    return np_rgba(im)

@functools.lru_cache(maxsize=2)
def ui_teaser():
    w, h = 980, 230
    im, (o, _) = card(w, h, fill=(24, 40, 68), out=(120, 170, 230), r=30, ow=5)
    d = ImageDraw.Draw(im)
    pill = 'COMING UP'; f = fnt('T', 32); pw = tw(pill, f) + 40
    d.rounded_rectangle((o + w / 2 - pw / 2, o + 20, o + w / 2 + pw / 2, o + 66), 14, fill=RED)
    text(d, (o + w / 2, o + 43), pill, f, WHITE, 'mm')
    paste_emoji(im, 'horse', o + 120, o + 150, 120); paste_emoji(im, 'question', o + w - 110, o + 150, 110)
    text(d, (o + w / 2, o + 150), 'MORE HORSES THAN PEOPLE', fnt('T', 54), YEL, 'mm')
    return np_rgba(im)

@functools.lru_cache(maxsize=4)
def ui_subscribe(state):
    w, h = 760, 400
    im, (o, _) = card(w, h, fill=(24, 40, 68), out=(120, 170, 230), r=28, ow=4)
    d = ImageDraw.Draw(im)
    lg = logo_big(92); im.alpha_composite(lg, (int(o + w / 2 - lg.width / 2), o + 18))
    pill = 'ENJOYING THIS?'; f = fnt('T', 30); pw = tw(pill, f) + 40
    d.rounded_rectangle((o + w / 2 - pw / 2, o + 138, o + w / 2 + pw / 2, o + 184), 14, fill=YEL)
    text(d, (o + w / 2, o + 161), pill, f, INK, 'mm')
    text(d, (o + w / 2, o + 222), "Subscribe to GeoCrazy", fnt('B', 32), WHITE, 'mm')
    text(d, (o + w / 2, o + 260), "it's free and it helps us a lot", fnt('B', 24), (190, 210, 235), 'mm')
    bw, bh = 300, 70; bx, by = o + w / 2 - bw / 2, o + 296
    if state == 0:
        d.rounded_rectangle((bx, by, bx + bw, by + bh), 35, fill=(232, 40, 48), outline=WHITE, width=3)
        text(d, (bx + bw / 2, by + bh / 2 + 1), 'SUBSCRIBE', fnt('T', 36), WHITE, 'mm')
    else:
        d.rounded_rectangle((bx, by, bx + bw, by + bh), 35, fill=(92, 104, 124), outline=WHITE, width=3)
        text(d, (bx + bw / 2, by + bh / 2 + 1), 'SUBSCRIBED', fnt('T', 36), WHITE, 'mm')
        paste_emoji(im, 'bell', bx + bw + 50, by + bh / 2, 54)
    return np_rgba(im), (int(bx + bw / 2 - o - w / 2), int(by + bh / 2 - o - h / 2))

@functools.lru_cache(maxsize=2)
def cursor():
    im = Image.new('RGBA', (60, 70), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    p = [(4, 4), (4, 52), (17, 40), (27, 62), (36, 58), (26, 37), (44, 37)]
    d.polygon(p, fill=WHITE, outline=(0, 0, 0)); d.line(p + [p[0]], fill=(0, 0, 0), width=3)
    return np_rgba(im)

@functools.lru_cache(maxsize=2)
def ui_eartag():
    w, h = 820, 190
    im, (o, _) = card(w, h, r=26, ow=5)
    d = ImageDraw.Draw(im)
    paste_emoji(im, 'cow', o + 100, o + 95, 130); paste_emoji(im, 'tag', o + 175, o + 60, 60)
    text(d, (o + 500, o + 72), 'EVERY SINGLE COW', fnt('T', 50), INK, 'mm')
    text(d, (o + 500, o + 132), 'HAS AN ELECTRONIC EAR TAG', fnt('T', 38), (30, 110, 190), 'mm')
    return np_rgba(im)

@functools.lru_cache(maxsize=4)
def ui_triple(kind):
    items = [('money', 'WEALTH'), ('muscle', 'PRIDE'), ('ring', 'WEDDINGS')] if kind == 1 else \
            [('money', 'SAVINGS'), ('crown', 'WEALTH'), ('ring', 'DOWRY')]
    w, h = 900, 210
    im, (o, _) = card(w, h, r=26, ow=5)
    d = ImageDraw.Draw(im)
    for k, (em, lab) in enumerate(items):
        cx = o + 150 + k * 300
        paste_emoji(im, em, cx, o + 80, 100); text(d, (cx, o + 172), lab, fnt('T', 44), INK, 'mm')
    return np_rgba(im)

def ui_past(name, iso2, y0, v0, r0, y1, v1, r1, u):
    w, h = 700, 470
    im, (o, _) = card(w, h, r=28, ow=5)
    d = ImageDraw.Draw(im)
    im.alpha_composite(flag_img(iso2, 60, 40), (o + 30, o + 24))
    text(d, (o + 104, o + 46), f'{name}: SHEEP', fnt('T', 40), INK, 'lm')
    base = o + 370; top = o + 150; mx = max(v0, v1)
    for k, (yr, v, r) in enumerate([(y0, v0, r0), (y1, v1, r1)]):
        cx = o + 200 + k * 320
        a = ease_out(u * 1.6 - k * 0.35)
        hh = (base - top) * v / mx * a
        col = (60, 130, 230) if k == 0 else RED
        if hh > 4: d.rounded_rectangle((cx - 70, base - hh, cx + 70, base), 14, fill=col, outline=NAVY, width=3)
        text(d, (cx, base - hh - 26), f'{v * a:.0f}M' if v >= 30 else f'{v * a:.1f}M', fnt('T', 40), INK, 'mm')
        text(d, (cx, base + 32), yr, fnt('T', 38), INK, 'mm')
        if a > 0.95: text(d, (cx, base + 72), f'{fmt_ratio(r)} PER PERSON', fnt('B', 24), GREY, 'mm')
    return np_rgba(im)

def ui_region(flags, em, a_txt, p_txt, u):
    w, h = 980, 240
    im, (o, _) = card(w, h, r=28, ow=5)
    d = ImageDraw.Draw(im)
    n = len(flags); fw = 76
    x0 = o + w / 2 - (n * (fw + 16)) / 2
    for k, f in enumerate(flags):
        if u * 8 > k: im.alpha_composite(flag_img(f, fw, 52), (int(x0 + k * (fw + 16)), o + 22))
    paste_emoji(im, em, o + 120, o + 150, 80)
    text(d, (o + 190, o + 150), a_txt, fnt('T', 54), GREEN, 'lm')
    text(d, (o + w - 40, o + 150), p_txt, fnt('T', 54), INK, 'rm')
    text(d, (o + w / 2 + 60, o + 150), 'VS', fnt('T', 40), GREY, 'mm')
    text(d, (o + w / 2, o + 212), 'MORE ANIMALS THAN PEOPLE', fnt('B', 26), GREEN, 'mm')
    return np_rgba(im)

def ui_rank(shown, hi):
    w, h = 560, 470
    im, (o, _) = card(w, h, r=28, ow=5)
    d = ImageDraw.Draw(im)
    text(d, (o + w / 2, o + 40), 'FARM ANIMALS PER PERSON', fnt('T', 34), (30, 110, 190), 'mm')
    for k in range(5):
        place = 5 - k                       # rows from 1st (top) to 5th
        idx = 4 - k
        y = o + 100 + k * 74
        hl = (idx == hi)
        d.rounded_rectangle((o + 20, y - 30, o + w - 20, y + 30), 14, fill=(255, 240, 190) if hl else (238, 242, 248),
                            outline=NAVY, width=3 if hl else 2)
        medal = {1: 'medal1', 2: 'medal2', 3: 'medal3'}.get(place)
        if medal: paste_emoji(im, medal, o + 56, y, 46)
        else: text(d, (o + 56, y + 2), f'{place}', fnt('T', 38), INK, 'mm')
        if idx < shown:
            iso, iso2, name, v = RANK[idx]
            im.alpha_composite(flag_img(iso2, 54, 36), (o + 92, int(y - 20)))
            text(d, (o + 162, y + 2), name.upper(), fnt('T', 32), INK, 'lm')
            text(d, (o + w - 40, y + 2), fmt_ratio(v), fnt('T', 40), GREEN, 'rm')
        else:
            text(d, (o + 200, y + 2), '???', fnt('T', 32), (150, 160, 175), 'lm')
    return np_rgba(im)

def ui_horses(u):
    w, h = 900, 200
    im, (o, _) = card(w, h, r=26, ow=5)
    d = ImageDraw.Draw(im)
    paste_emoji(im, 'horse', o + 90, o + 80, 100)
    text(d, (o + 290, o + 80), f'{5.1 * ease_out(u * 1.5):.1f}M', fnt('T', 70), GREEN, 'mm')
    text(d, (o + 470, o + 80), '>', fnt('T', 90), INK, 'mm')
    paste_emoji(im, 'person', o + 590, o + 80, 100)
    text(d, (o + 760, o + 80), '3.5M', fnt('T', 70), INK, 'mm')
    text(d, (o + w / 2, o + 165), 'MORE HORSES THAN PEOPLE!', fnt('T', 42), RED, 'mm')
    return np_rgba(im)

@functools.lru_cache(maxsize=2)
def ui_census():
    w, h = 940, 200
    im, (o, _) = card(w, h, r=26, ow=5)
    d = ImageDraw.Draw(im)
    paste_emoji(im, 'calendar', o + 100, o + 100, 120)
    text(d, (o + 560, o + 70), 'EVERY DECEMBER', fnt('T', 54), INK, 'mm')
    text(d, (o + 560, o + 134), 'A NATIONWIDE LIVESTOCK CENSUS', fnt('T', 40), (30, 110, 190), 'mm')
    return np_rgba(im)

@functools.lru_cache(maxsize=2)
def ui_dzud():
    w, h = 900, 200
    im, (o, _) = card(w, h, r=26, ow=5)
    d = ImageDraw.Draw(im)
    paste_emoji(im, 'snow', o + 90, o + 100, 110); paste_emoji(im, 'down', o + w - 90, o + 100, 100)
    text(d, (o + w / 2, o + 74), 'WINTER 2024', fnt('T', 56), INK, 'mm')
    text(d, (o + w / 2, o + 138), 'HERD SHRANK ~1 IN 10', fnt('T', 46), RED, 'mm')
    return np_rgba(im)

def ui_biomass(stage, u):
    w, h = 1300, 560
    im, (o, _) = card(w, h, r=30, ow=5)
    d = ImageDraw.Draw(im)
    text(d, (o + w / 2, o + 50), 'ALL MAMMALS ON EARTH, BY WEIGHT', fnt('T', 48), INK, 'mm')
    rows = [(['cow', 'pig', 'sheep'], 'FARM ANIMALS', 60, (230, 120, 30)), (['person'], 'HUMANS', 36, BLUE),
            (['lion', 'elephant', 'whale', 'bear'], 'WILD MAMMALS', 4, GREEN)]
    for k, (ems, lab, pct, col) in enumerate(rows):
        if k > stage: break
        y = o + 150 + k * 140
        a = ease_out(u - k * 1.0) if stage == k else 1.0
        for j, e in enumerate(ems): paste_emoji(im, e, o + 60 + j * 56, y - 28, 52)
        text(d, (o + 40, y + 32), lab, fnt('T', 34), INK, 'lm')
        bx0, bx1 = o + 330, o + w - 170
        d.rounded_rectangle((bx0, y - 34, bx1, y + 34), 20, fill=(226, 232, 240), outline=NAVY, width=3)
        fw = (bx1 - bx0 - 8) * pct / 60 * a
        if fw > 10: d.rounded_rectangle((bx0 + 4, y - 30, bx0 + 4 + fw, y + 30), 17, fill=col)
        text(d, (o + w - 40, y + 2), f'~{pct * a:.0f}%', fnt('T', 60), col, 'rm')
    text(d, (o + w / 2, o + h - 28), 'Bar-On, Phillips & Milo, PNAS (2018)', fnt('B', 22), GREY, 'mm')
    return np_rgba(im)

@functools.lru_cache(maxsize=2)
def ui_five():
    w, h = 1000, 200
    im, (o, _) = card(w, h, r=26, ow=5)
    d = ImageDraw.Draw(im)
    for k, e in enumerate(['sheep', 'goat', 'cow', 'horse', 'camel']):
        paste_emoji(im, e, o + 110 + k * 195, o + 82, 110)
    text(d, (o + w / 2, o + 170), 'THE FIVE ANIMALS OF THE NOMADS', fnt('T', 42), INK, 'mm')
    return np_rgba(im)

@functools.lru_cache(maxsize=2)
def ui_outro():
    im = Image.new('RGBA', (1500, 520), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    f = fnt('T', 96)
    for y, s_, c in [(90, 'HOW MANY ANIMALS PER PERSON', WHITE), (200, 'DOES YOUR COUNTRY HAVE?', YEL)]:
        d.text((750, y), s_, font=f, fill=c, anchor='mm', stroke_width=11, stroke_fill=(10, 18, 34))
    pill = 'TELL US IN THE COMMENTS!'; f2 = fnt('T', 46); pw = tw(pill, f2) + 60
    d.rounded_rectangle((750 - pw / 2, 280, 750 + pw / 2, 346), 22, fill=RED, outline=WHITE, width=4)
    d.text((750, 313), pill, font=f2, fill=WHITE, anchor='mm')
    lg = logo_big(90); im.alpha_composite(lg, (int(750 - lg.width / 2), 380))
    return np_rgba(im)

# ------------------------------------------------------------------ particles
def rain(img, t, t0, kind):
    rng = np.random.default_rng(int(t0 * 10))
    n = 46 if kind == 'chicken' else 70
    xs = rng.uniform(0, W, n); sp = rng.uniform(260, 520, n); ph = rng.uniform(0, 3, n)
    sz = {'chicken': 64, 'rain': 48, 'snow': 40}[kind]
    for k in range(n):
        tt = t - t0 - ph[k] * 0.6
        if tt < 0: continue
        y = -80 + (tt * sp[k]) % (H + 160)
        x = xs[k] + 30 * math.sin(tt * 1.7 + k)
        blit(img, emoji(kind, sz), x, y, 0.85 if kind != 'chicken' else 1.0, rot=math.sin(tt * 3 + k) * 20 if kind == 'chicken' else 0)

def confetti(img, t, t0, x, y, cols):
    if t < t0 or t > t0 + 2.4: return
    rng = np.random.default_rng(int(t0 * 100) % 99999)
    n = 90
    ang = rng.uniform(-math.pi * 0.95, -math.pi * 0.05, n); v = rng.uniform(500, 1200, n)
    tt = t - t0
    ov = img
    for k in range(n):
        px = x + math.cos(ang[k]) * v[k] * tt; py = y + math.sin(ang[k]) * v[k] * tt + 900 * tt * tt
        if not (0 <= px < W and 0 <= py < H): continue
        c = tuple(int(c_) for c_ in cols[k % len(cols)])
        a = 1 - clamp((tt - 1.6) / 0.8)
        if a <= 0: continue
        sz = 7 + (k % 4) * 2
        rot = tt * (6 + k % 5) + k
        pts = cv2.boxPoints(((px, py), (sz * 1.8, sz * abs(math.cos(rot)) + 2), math.degrees(rot)))
        cv2.fillPoly(ov, [np.int32(pts)], c, cv2.LINE_AA)

@functools.lru_cache(None)
def flag_cols(iso2):
    f = cv2.resize(flag(iso2), (32, 20), interpolation=cv2.INTER_AREA).reshape(-1, 3)
    cols = [tuple(int(v) for v in c) for c in f[::37]]
    return cols + [(255, 203, 46), (255, 255, 255)]

# ------------------------------------------------------------------ frame
def ui_at(sc, kind):
    for w in sc.get('w', []):
        if w[0] == kind: return w
    return None

def render_frame(t):
    sc = scene_at(t)
    cam = camera(t)
    img = OCEAN.copy()
    dim = 0.0
    if sc.get('dark'): dim = 0.35 * ease_out((t - sc['t0']) / 0.5)
    if sc.get('bio') or sc.get('outro'): dim = 0.45 * ease_out((t - sc['t0']) / 0.6) if sc['n'] in (86, 90) else 0.45
    draw_map(img, cam, dim)

    # highlighted regions (flags on several countries)
    for k, iso in enumerate(sc.get('hl', [])):
        a = ease_out((t - sc['t0'] - 0.25 * k) / 0.35)
        if a > 0: fill_flag(img, iso, CO[iso][0], cam, alpha=a, outline=3)

    # question marks over the map
    if sc.get('qmarks'):
        rng = np.random.default_rng(sc['n'])
        for k in range(9):
            ph = rng.uniform(0, 2); x = rng.uniform(220, W - 220); y = rng.uniform(260, H - 160)
            tt = (t - sc['t0'] + ph) % 2.2
            sc_, al = pop(tt, 0, 2.0, 0.3, 0.4)
            blit(img, emoji('question', 70), x, y + 6 * math.sin(t * 4 + k), al * 0.9, sc_)

    # focus country with flag, face, icons
    focus = sc.get('focus')
    eye = None
    if focus:
        iso2, name = CO[focus]
        ex, ey, er = eye_point(focus)
        sx, sy = w2s(ex, ey, cam)
        tin = sc['tb']
        k = (t - tin) / 0.45
        scl = 1.0 + 0.06 * math.sin(math.pi * clamp(k)) if k < 1 else 1.0
        scl *= 1.0 + 0.012 * math.sin(t * 2.2)
        fill_flag(img, focus, iso2, cam, scale=scl, anchor=(float(sx), float(sy)))
        # icons
        an = sc['an']; ratio = sc['ratio']
        if an != 'all':
            n = int(clamp(6 + ratio * 2.2, 6, 64))
            pts = sample_points(focus, n, 3)
            a = np.concatenate([p for p in country_screen(focus, cam)])
            ext = max(a[:, 0].max() - a[:, 0].min(), a[:, 1].max() - a[:, 1].min())
            isz = int(clamp(ext * 0.075, 30, 66))
            span = min(2.6, max(1.0, (sc['t1'] - tin) * 0.5))
            for j, (px, py) in enumerate(pts):
                ts = tin + 0.7 + span * j / max(1, n - 1)
                if t < ts: continue
                qx, qy = w2s(px, py, cam)
                qx = sx + (qx - sx) * scl; qy = sy + (qy - sy) * scl
                s_ = ease_back((t - ts) / 0.3, 3.0)
                bob = 3 * math.sin(t * 5 + j)
                blit(img, emoji(an, isz), qx, qy + bob, 1.0, s_)
        er_px = er / cam[2] * scl
        r = clamp(er_px * 0.33, 12, 44)
        eye = (float(sx), float(sy), r)

    # country voice: talking face + bubble
    talking = None
    for p in PL:
        if p['t0'] - 0.1 <= t < p['t1'] + 0.5 and sc['t0'] - 0.01 <= p['t0'] < sc['t1']:
            talking = p
    if eye:
        talk = 0.0
        if talking and talking['t0'] <= t < talking['t1']:
            talk = 0.5 + 0.5 * math.sin((t - talking['t0']) * 22)
        look = (0.6, -0.3) if talking else (math.sin(t * 0.8) * 0.5, 0.15)
        face(img, eye[0], eye[1], eye[2], t, look, talk, blink_at(t, sc['n']))

    # export arcs (Denmark)
    if sc.get('export'):
        dx, dy = w2s(*eye_point('DNK')[:2], cam)
        dests = [('GBR', 0.0), ('POL', 0.3), ('DEU', 0.6), ('NOR', 0.9), ('NLD', 1.2), ('SWE', 1.5)]
        for iso, d0 in dests:
            if iso not in BYISO: continue
            qx, qy = w2s(*eye_point(iso)[:2], cam)
            tt = ((t - sc['t0'] - d0) % 2.0) / 1.4
            if tt > 1: continue
            mx_, my_ = (dx + qx) / 2, min(dy, qy) - 160
            bx_ = (1 - tt) ** 2 * dx + 2 * (1 - tt) * tt * mx_ + tt * tt * qx
            by_ = (1 - tt) ** 2 * dy + 2 * (1 - tt) * tt * my_ + tt * tt * qy
            blit(img, emoji('bacon', 58), bx_, by_, 1.0, 1.0, rot=tt * 40)
        s_, al = pop(t, sc['t0'] + 0.3, sc['t1'])
        blit(img, ui_sticker('SOLD ALL OVER THE WORLD', 'ship', None, 44), W / 2, 925, al, s_)

    # weather particles
    if sc.get('rain'): rain(img, t, sc['t0'], sc['rain'])

    # banner (country)
    if sc.get('banner'):
        tin = sc['tb']
        s_, al = pop(t, tin + 0.35, sc['t1'] + (0 if sc['i'] + 1 >= len(SC) or not SC[sc['i'] + 1].get('cont') else 9))
        an = sc['an']
        ban = ui_banner(CO[focus][0], CO[focus][1], an, sc['animals'], sc['people'], sc['ratio'])
        wd = ui_at(sc, 'past') or ui_at(sc, 'triple') or ui_at(sc, 'horses') or ui_at(sc, 'five') or ui_at(sc, 'census') \
            or ui_at(sc, 'dzud') or ui_at(sc, 'eartag') or ui_at(sc, 'lifecycle') or ui_at(sc, 'triple2')
        if (wd is None or ui_at(sc, 'past')) and t >= tin:
            blit(img, ban, W / 2 if not ui_at(sc, 'past') else 560, 168, al, s_)
        if sc.get('confetti') and sc['ratio'] >= 1:
            confetti(img, t, tin + 0.5, W / 2, 200, flag_cols(CO[focus][0]))
        elif not sc.get('cont') and sc['ratio'] >= 1:
            confetti(img, t, tin + 0.5, W / 2, 200, flag_cols(CO[focus][0])) if sc['ratio'] >= 5 else None

    # widgets
    for w in sc.get('w', []):
        kind, d0 = w[0], w[1]
        t0 = sc['t0'] + d0; t1 = sc['t1']
        if t < t0: continue
        u = (t - t0) / max(0.5, (t1 - t0) * 0.5)
        s_, al = pop(t, t0, t1)
        if kind == 'hook':
            im = big_text('MORE CHICKENS', 120, WHITE); im2 = big_text('THAN PEOPLE?', 120, YEL)
            blit(img, np_rgba(im), W / 2, 420, al, s_ * (1 + 0.02 * math.sin(t * 3)))
            s2, a2 = pop(t, t0 + 0.6, t1)
            blit(img, np_rgba(im2), W / 2, 590, a2, s2 * (1 + 0.02 * math.sin(t * 3 + 1)))
        elif kind == 'versus': blit(img, ui_versus(clamp((t - t0) / 2.2)), W / 2, H / 2 + 20, al, s_)
        elif kind == 'ratio3': blit(img, ui_ratio3(clamp((t - t0) / 1.6)), W / 2, H / 2 + 20, al, s_)
        elif kind == 'mystery': blit(img, ui_mystery(), W / 2, H / 2, al, s_ * (1 + 0.015 * math.sin(t * 4)))
        elif kind == 'guess': blit(img, ui_guess(), W / 2, H / 2, al, s_ * (1 + 0.015 * math.sin(t * 4)))
        elif kind == 'formula': blit(img, ui_formula(clamp((t - sc['t0']) / 2.0) if sc['n'] == 6 else 1.0), W / 2, 420 if sc['n'] == 7 else H / 2, 1 if sc['n'] == 7 else al, 1 if sc['n'] == 7 else s_)
        elif kind == 'rule': blit(img, ui_rule(), W / 2, 680, al, s_)
        elif kind == 'sources': blit(img, ui_sources(), W / 2, H / 2, al, s_)
        elif kind == 'chips': blit(img, ui_chips(clamp((t - t0) / 3.5)), W / 2, H / 2, al, s_)
        elif kind == 'roundcard': pass
        elif kind == 'sticker':
            yy = 925 if (sc.get('focus') or sc.get('hl')) else (150 if sc.get('bio') else H / 2)
            blit(img, ui_sticker(w[2], w[3]), W / 2, yy, al, s_ * (1 + 0.02 * math.sin(t * 3.4)))
        elif kind == 'sticker2':
            blit(img, ui_sticker(w[2], w[3], w[4]), W / 2, 930, al, s_)
        elif kind == 'bigcount': blit(img, ui_bigcount(w[2], w[3], clamp((t - t0) / 1.5)), W / 2, 220, al, s_)
        elif kind == 'lifecycle': blit(img, ui_lifecycle(), W / 2, 190, al, s_)
        elif kind == 'teaser': blit(img, ui_teaser(), W / 2, H / 2, al, s_ * (1 + 0.02 * math.sin(t * 3)))
        elif kind == 'subscribe':
            u2 = t - t0
            st = 1 if u2 > 2.4 else 0
            card_, (dx, dy) = ui_subscribe(st)
            blit(img, card_, W / 2, H / 2, al, s_)
            if 0.8 < u2 < 3.6:
                tx, ty = W / 2 + dx, H / 2 + dy
                k = ease_io((u2 - 0.8) / 1.2)
                cx_, cy_ = 1500 * (1 - k) + (tx + 20) * k, 950 * (1 - k) + (ty + 10) * k
                press = 0.85 if 2.2 < u2 < 2.5 else 1.0
                blit(img, cursor(), cx_, cy_, 1.0, press, anchor=(0.07, 0.06))
        elif kind == 'eartag': blit(img, ui_eartag(), W / 2, 170, al, s_)
        elif kind == 'triple': blit(img, ui_triple(1), W / 2, 180, al, s_)
        elif kind == 'triple2': blit(img, ui_triple(2), W / 2, 180, al, s_)
        elif kind == 'past': blit(img, ui_past(*w[2:], clamp((t - t0) / 2.5)), W - 30, 600, al, s_, anchor=(1, 0.5))
        elif kind == 'region': blit(img, ui_region(w[2], w[3], w[4], w[5], clamp((t - t0) / 1.5)), W / 2, 180, al, s_)
        elif kind == 'rank': pass
        elif kind == 'horses': blit(img, ui_horses(clamp((t - t0) / 1.5)), W / 2, 180, al, s_)
        elif kind == 'five': blit(img, ui_five(), W / 2, 180, al, s_)
        elif kind == 'census': blit(img, ui_census(), W / 2, 180, al, s_)
        elif kind == 'dzud': blit(img, ui_dzud(), W / 2, 180, al, s_)
        elif kind == 'biomass':
            stage = 0 if sc['n'] == 86 else 2
            tt = t - LN(86)['t0']
            if sc['n'] == 86:
                if t >= LN(87)['t0']: stage = 1
                if t >= LN(88)['t0']: stage = 2
                u3 = (t - [LN(86), LN(87), LN(88)][stage]['t0']) / 1.4 + stage
            else:
                u3 = 3.0
            s_, al = pop(t, sc['t0'], sc['t1']) if sc['n'] == 86 else (1, 1)
            blit(img, ui_biomass(stage, u3), W / 2, H / 2 + 40 if sc['n'] == 86 else H / 2 + 80, al, s_)
        elif kind == 'outro':
            blit(img, ui_outro(), W / 2, H / 2 - 20, al, s_ * (1 + 0.015 * math.sin(t * 3)))

    for s2 in SC:
        if s2['n'] in RC_END and s2['t0'] <= t < RC_END[s2['n']]:
            s_, al = pop(t, s2['t0'], RC_END[s2['n']])
            blit(img, ui_roundcard(s2['rnd']), W / 2, H / 2, al, s_ * (1 + 0.02 * math.sin(t * 3)))
    # ranking card in the final round
    if 'rank' in sc or ui_at(sc, 'rank'):
        shown = sc.get('rank', 0)
        t0r = LN(72)['t0'] + 1.2
        if t >= t0r:
            s_, al = pop(t, t0r, LN(85)['t0'])
            hi = shown - 1 if sc.get('focus') else -1
            blit(img, ui_rank(shown, hi), W - 330, 590, al, s_)

    # persistent UI
    rnd = sc.get('rnd')
    if rnd and not any(s2['t0'] <= t < te for s2 in SC if s2['n'] in RC_END for te in [RC_END[s2['n']]]):
        blit(img, ui_round_pill(rnd), 16, 14, 1.0, anchor=(0, 0))
    if focus and sc.get('banner') and 'rank' not in sc and t >= sc['tb']:
        tin = sc['tb']
        u = clamp((t - tin - 0.6) / 1.4)
        val = sc['ratio'] * ease_out(u)
        mx = {1: 53, 2: 2, 3: 3.4, 4: 6.8, 5: 6.6, 6: 16.6}.get(sc['round'], 10)
        blit(img, ui_counter(sc['an'], int(round(val * 100)), int(mx * 10)), W - 14, 10, 1.0, anchor=(1, 0))
        s_, al = pop(t, tin + 0.15, sc['t1'] + 9)
        blit(img, ui_country(CO[focus][0], CO[focus][1], sc['people']), 14, H - 12, al, s_, anchor=(0, 1))
        # up next: the next focus countries of this round
        nxt = []
        for s2 in SC[sc['i'] + 1:]:
            if s2.get('rnd') != rnd: break
            if s2.get('focus') and s2['focus'] != focus and CO[s2['focus']][0] not in nxt: nxt.append(CO[s2['focus']][0])
        if nxt: blit(img, ui_next(tuple(nxt[:3])), W - 14, H - 12, 1.0, anchor=(1, 1))
    pass  # no watermark (Beli)
    if eye and talking:
        s_, al = pop(t, talking['t0'] - 0.1, talking['t1'] + 0.5, 0.25, 0.25)
        by = eye[1] - eye[2] * 1.6
        right_lim = W - (620 if 'rank' in sc else (820 if ui_at(sc, 'past') else 20))
        bw = ui_bubble(talking['text'], False).shape[1]
        by = max(by, 330)
        if eye[0] + eye[2] * 2.6 + bw <= right_lim:
            blit(img, ui_bubble(talking['text'], False), eye[0] + eye[2] * 2.6, by, al, s_, anchor=(0.0, 1.0))
        elif eye[0] - eye[2] * 2.6 - bw >= 20:
            blit(img, ui_bubble(talking['text'], True), eye[0] - eye[2] * 2.6, by, al, s_, anchor=(1.0, 1.0))
        else:
            blit(img, ui_bubble(talking['text'], False), max(20, min(eye[0] - 40, right_lim - bw)), by, al, s_, anchor=(0.0, 1.0))
    return img

# ------------------------------------------------------------------ main
def main():
    mode = sys.argv[1]
    if mode == 'still':
        t = float(sys.argv[2]); Image.fromarray(render_frame(t)).save(sys.argv[3])
    elif mode == 'sheet':
        t0, t1, st, out = float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), sys.argv[5]
        ts = np.arange(t0, t1, st); ims = [Image.fromarray(render_frame(t)).resize((480, 270)) for t in ts]
        cols = 4; rows = (len(ims) + cols - 1) // cols
        sh = Image.new('RGB', (480 * cols, 270 * rows))
        for k, im in enumerate(ims):
            ImageDraw.Draw(im).text((8, 6), f'{ts[k]:.1f}', fill=(255, 0, 0))
            sh.paste(im, (480 * (k % cols), 270 * (k // cols)))
        sh.save(out, quality=85)
    elif mode == 'video':
        out = sys.argv[2]
        f0 = int(float(sys.argv[3]) * FPS) if len(sys.argv) > 3 else 0
        f1 = int(float(sys.argv[4]) * FPS) if len(sys.argv) > 4 else int(math.ceil(TOTAL * FPS))
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
                              '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '10', '-pix_fmt', 'yuv420p', out],
                             stdin=subprocess.PIPE)
        for f in range(f0, f1):
            p.stdin.write(render_frame(f / FPS).tobytes())
        p.stdin.close(); p.wait()
        if p.returncode: sys.exit(p.returncode)

if __name__ == '__main__':
    main()
