# Render de "¿Cuántos países caben dentro de la Antártida?" (GeoLoco)
# Uso:
#   python3 render.py video OUT.mp4 t0 t1     (segundos; fotogramas int(t0*FPS) .. int(t1*FPS)-1)
#   python3 render.py still T OUT.png
#   python3 render.py sheet t0 t1 paso OUT.jpg
import sys, os, json, math, pickle, subprocess, functools
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from common import *

TL = json.load(open(f'{ROOT}/out/timeline.json'))
G = geo()
Z = cells()
NC = len(Z['x'])
RH = float(Z['rh'])
HOST_C = tuple(TL['host_c'])
CX, CY = Z['x'], Z['y']
DATA = f'{ROOT}/data'
rng0 = np.random.default_rng(7)

# ------------------------------------------------------------------ recursos
def _load_rgb(fn):
    return cv2.cvtColor(cv2.imread(fn, cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB)
BG_LEVELS = []
_c = _load_rgb(f'{DATA}/fondo_cerca.png'); BG_LEVELS.append((3.2, 8000.0, _c))
BG_LEVELS.append((6.4, 8000.0, cv2.resize(_c, (_c.shape[1] // 2, _c.shape[0] // 2), interpolation=cv2.INTER_AREA)))
_l = _load_rgb(f'{DATA}/fondo_lejos.png'); BG_LEVELS.append((8.0, 13000.0, _l))
BG_LEVELS.append((16.0, 13000.0, cv2.resize(_l, (_l.shape[1] // 2, _l.shape[0] // 2), interpolation=cv2.INTER_AREA)))
del _c, _l
_h = cv2.imread(f'{DATA}/hielo.png', cv2.IMREAD_UNCHANGED)
ICE = cv2.cvtColor(_h, cv2.COLOR_BGRA2RGBA)          # 2 km/px, ±3400 km
ICE_KM, ICE_HALF = 2.0, 3400.0
BORDERS = pickle.load(open(f'{DATA}/fronteras.pkl', 'rb'))
OCEAN_EDGE = np.array([12, 38, 68], np.uint8)

FONT_T = f'{DATA}/fonts/LilitaOne-Regular.ttf'
FONT_B = f'{DATA}/fonts/Nunito.ttf'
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
    return _load_rgb(fn)

GLOBE = np.asarray(Image.open(f'{DATA}/globe.png').convert('RGBA'))

# colores base del hielo por celda (de la textura: más azul junto a la costa)
def ice_sample(x, y):
    px = ((np.asarray(x) + ICE_HALF) / ICE_KM).astype(int).clip(0, ICE.shape[1] - 1)
    py = ((ICE_HALF - np.asarray(y)) / ICE_KM).astype(int).clip(0, ICE.shape[0] - 1)
    return ICE[py, px, :3]
_blur_ice = cv2.GaussianBlur(ICE[..., :3], (0, 0), RH / ICE_KM * 0.6)
def _ice_cells():
    px = ((CX + ICE_HALF) / ICE_KM).astype(int); py = ((ICE_HALF - CY) / ICE_KM).astype(int)
    c = _blur_ice[py, px].astype(np.float32)
    c = c * 0.92 + np.array([245, 250, 255]) * 0.08
    c += rng0.normal(0, 3.0, (NC, 1))
    return np.clip(c, 0, 255).astype(np.uint8)
ICE_CELL = _ice_cells()

# ------------------------------------------------------------------ cámara
CAM = TL['cam']
def camera(t):
    st = CAM[0]; cur = (st['cx'], st['cy'], st['s'])
    for k in CAM[1:]:
        if t <= k['t']: break
        u = ease_io((t - k['t']) / k['dur'])
        prev = cur
        ls = math.log(prev[2]) * (1 - u) + math.log(k['s']) * u
        # interpolación en pantalla: el centro se mueve en proporción a la escala para que el zoom sea natural
        cur = (prev[0] * (1 - u) + k['cx'] * u, prev[1] * (1 - u) + k['cy'] * u, math.exp(ls))
        if u < 1: return cur
    return cur

def w2s(x, y, cam):
    cx, cy, s = cam
    return W / 2 + (np.asarray(x) - cx) / s, H / 2 - (np.asarray(y) - cy) / s

# ------------------------------------------------------------------ fondo
_bg_cache = {}
def background(cam):
    key = tuple(round(v, 4) for v in cam)
    if key in _bg_cache: return _bg_cache[key]
    cx, cy, s = cam
    lv = [L for L in BG_LEVELS if L[0] <= s * 1.001]
    km, half, img = lv[-1] if lv else BG_LEVELS[0]
    # pantalla -> ráster: u = (x + half)/km, x = cx + (px - W/2) s
    a = s / km
    M = np.array([[a, 0, (cx - (W / 2) * s + half) / km], [0, a, (half - cy - (H / 2) * s) / km]], np.float32)
    out = cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_CONSTANT,
                         borderValue=tuple(int(v) for v in OCEAN_EDGE))
    # fronteras
    ov = out.copy()
    pl = []
    for ln in BORDERS:
        x, y = w2s(ln[:, 0], ln[:, 1], cam)
        if x.max() < -10 or x.min() > W + 10 or y.max() < -10 or y.min() > H + 10: continue
        pl.append(np.round(np.c_[x, y] * 8).astype(np.int32))
    cv2.polylines(ov, pl, False, (250, 246, 232), 2 if s < 8 else 1, cv2.LINE_AA, shift=3)
    out = cv2.addWeighted(ov, 0.55, out, 0.45, 0)
    if len(_bg_cache) > 4: _bg_cache.clear()
    _bg_cache[key] = out
    return out

# ------------------------------------------------------------------ hexágonos (mapa de celdas por píxel)
QMIN, RMIN = int(Z['q'].min()), int(Z['r'].min())
LUTQR = -np.ones((int(Z['q'].max()) - QMIN + 1, int(Z['r'].max()) - RMIN + 1), np.int32)
LUTQR[Z['q'] - QMIN, Z['r'] - RMIN] = np.arange(NC)
_hex_cache = {}
def hexmap(cam):
    key = tuple(round(v, 4) for v in cam)
    if key in _hex_cache: return _hex_cache[key]
    cx, cy, s = cam
    x0, y0 = w2s(CX.min() - RH, CY.max() + RH, cam); x1, y1 = w2s(CX.max() + RH, CY.min() - RH, cam)
    X0, Y0 = max(0, int(x0) - 2), max(0, int(y0) - 2); X1, Y1 = min(W, int(x1) + 3), min(H, int(y1) + 3)
    if X1 <= X0 or Y1 <= Y0:
        res = None
    else:
        xs = cx + (np.arange(X0, X1) + 0.5 - W / 2) * s
        ys = cy - (np.arange(Y0, Y1) + 0.5 - H / 2) * s
        X, Y = np.meshgrid(xs.astype(np.float32), ys.astype(np.float32))
        qf = (2 / 3 * X) / RH; rf = (-1 / 3 * X + SQ3 / 3 * Y) / RH
        xf = qf; zf = rf; yf = -xf - zf
        rx, ry, rz = np.round(xf), np.round(yf), np.round(zf)
        dx, dy, dz = np.abs(rx - xf), np.abs(ry - yf), np.abs(rz - zf)
        m1 = (dx > dy) & (dx > dz); rx = np.where(m1, -ry - rz, rx)
        m2 = ~m1 & (dy > dz); ry = np.where(m2, -rx - rz, ry)
        rz = np.where(~m1 & ~m2, -rx - ry, rz)
        q = rx.astype(np.int32); r = rz.astype(np.int32)
        ok = (q >= QMIN) & (q < QMIN + LUTQR.shape[0]) & (r >= RMIN) & (r < RMIN + LUTQR.shape[1])
        ids = np.full(q.shape, -1, np.int32)
        ids[ok] = LUTQR[q[ok] - QMIN, r[ok] - RMIN]
        # distancia al borde del hexágono (px)
        hx = 1.5 * RH * q; hy = SQ3 * RH * (r + q / 2)
        ddx = (X - hx); ddy = (Y - hy)
        inr = RH * SQ3 / 2
        e = np.maximum(np.abs(ddy), np.maximum(np.abs(ddx * SQ3 / 2 + ddy / 2), np.abs(ddx * SQ3 / 2 - ddy / 2)))
        dpx = (inr - e) / s
        border = np.clip(1.25 - dpx, 0, 1).astype(np.float32)
        m = (ids >= 0)
        mk = m.astype(np.uint8) * 255
        # sombra y contorno exterior
        res = dict(box=(X0, Y0, X1, Y1), ids=ids, border=border, mask=m, cellx=None)
        big = np.zeros((H, W), np.uint8); big[Y0:Y1, X0:X1] = mk
        sh = cv2.GaussianBlur(big, (0, 0), 7)
        sh = np.roll(np.roll(sh, 7, axis=0), 4, axis=1)
        res['shadow'] = (sh.astype(np.float32) / 255 * 0.45)[..., None]
        dil = cv2.dilate(big, np.ones((5, 5), np.uint8))
        res['outline'] = ((dil > 0) & (big == 0))
        res['outline_soft'] = cv2.GaussianBlur((res['outline'] * 255).astype(np.uint8), (0, 0), 0.8).astype(np.float32) / 255
    if len(_hex_cache) > 3: _hex_cache.clear()
    _hex_cache[key] = res
    return res

# ------------------------------------------------------------------ estado de llenado por ronda
EVENTS = TL['events']
ROUNDS = TL['rounds']
for i, e in enumerate(EVENTS): e['i'] = i

def flag_colors_for(e):
    c0, c1 = e['c0'], e['c1']
    if c1 <= c0: return np.zeros((0, 3), np.uint8)
    xs, ys = CX[c0:c1], CY[c0:c1]
    x0, x1 = xs.min() - RH, xs.max() + RH; y0, y1 = ys.min() - RH, ys.max() + RH
    f = flag(e['iso2']); fh, fw = f.shape[:2]
    u = ((xs - x0) / (x1 - x0) * (fw - 1)).astype(int); v = ((y1 - ys) / (y1 - y0) * (fh - 1)).astype(int)
    # muestra un poco suavizada para que no salgan píxeles sueltos
    fb = cv2.GaussianBlur(f, (0, 0), 2.0)
    return fb[v.clip(0, fh - 1), u.clip(0, fw - 1)]

def particle_plan(e):
    """tiempos de salida/llegada de cada partícula (una por celda)"""
    n = e['c1'] - e['c0']; P = e['P']
    fl = min(0.62, 0.55 * P)
    k = np.arange(max(n, 1))
    launch = e['t_pour'] + (P - fl) * (k / max(1, max(n, 1) - 1)) ** 1.0
    land = launch + fl
    return launch, land, fl

for rd in ROUNDS:
    rd['land'] = np.full(NC, np.inf); rd['col'] = ICE_CELL.copy(); rd['evs'] = []
for e in EVENTS:
    rd = next(r for r in ROUNDS if r['num'] == e['round']); rd['evs'].append(e)
    if e['fits']:
        launch, land, fl = particle_plan(e)
        e['launch'], e['landt'], e['fl'] = launch, land, fl
        e['t_done'] = float(land[-1])
        n = e['c1'] - e['c0']
        if n > 0:
            rd['land'][e['c0']:e['c1']] = land[:n]
            rd['col'][e['c0']:e['c1']] = flag_colors_for(e)
ROUND_T0 = [r['t0'] for r in ROUNDS]

def round_at(t):
    r = None
    for rd in ROUNDS:
        if t >= rd['t0'] - 0.01: r = rd
    return r

def filled_now(rd, t):
    tot = 0.0; cnt = 0
    for e in rd['evs']:
        if not e['fits'] or t < e['t_pour']: continue
        if t >= e['t_done']: tot += e['area']; cnt += 1
        else:
            n = e['c1'] - e['c0']
            if n > 0: tot += e['area'] * float((e['landt'][:n] <= t).sum()) / n
    return tot, cnt

# ------------------------------------------------------------------ sprites de países
_sprite_cache = {}
def country_geom(iso):
    return G['countries'][iso]['geom']

@functools.lru_cache(None)
def eye_point(iso):
    g = country_geom(iso)
    ps = [g] if g.geom_type == 'Polygon' else list(g.geoms)
    big = max(ps, key=lambda p: p.area)
    p = big.representative_point(); c = big.centroid
    # entre el centroide y el punto representativo, si el centroide cae dentro
    if big.contains(c): return (c.x, c.y)
    return (p.x, p.y)

def sprite(iso, iso2, s, area):
    key = (iso, round(s, 3))
    if key in _sprite_cache: return _sprite_cache[key]
    g = country_geom(iso)
    minx, miny, maxx, maxy = g.bounds
    wpx, hpx = (maxx - minx) / s, (maxy - miny) / s
    pad = 26
    badge = max(wpx, hpx) < 26 or math.sqrt(area) / s < 22
    if badge:
        R_ = 17
        sz = 2 * (R_ + pad)
        rgba = np.zeros((sz, sz, 4), np.uint8)
        c = sz // 2
        f = cv2.resize(flag(iso2), (2 * R_, 2 * R_), interpolation=cv2.INTER_AREA)
        m = np.zeros((sz, sz), np.uint8); cv2.circle(m, (c * 8, c * 8), R_ * 8, 255, -1, cv2.LINE_AA, shift=3)
        body = np.zeros((sz, sz, 3), np.uint8); body[c - R_:c + R_, c - R_:c + R_] = f
        sh = cv2.GaussianBlur(np.roll(np.roll(m, 4, 0), 2, 1), (0, 0), 3)
        rgba[..., 3] = np.maximum((sh * 0.45).astype(np.uint8), 0)
        ring = np.zeros((sz, sz), np.uint8); cv2.circle(ring, (c * 8, c * 8), (R_ + 2) * 8, 255, -1, cv2.LINE_AA, shift=3)
        a_r = ring.astype(np.float32)[..., None] / 255; a_b = m.astype(np.float32)[..., None] / 255
        col = np.zeros((sz, sz, 3), np.float32)
        col = col * (1 - a_r) + np.array([255, 255, 255]) * a_r
        col = col * (1 - a_b) + body * a_b
        alpha = np.maximum(ring, rgba[..., 3])
        rgba[..., :3] = col.astype(np.uint8); rgba[..., 3] = alpha
        eyes(rgba, c, c - 1, 5.0, (0, 0), 0)
        res = (rgba, (c, c), True, R_)
    else:
        ox, oy = pad - minx / s, pad + maxy / s          # local (0,0) -> píxel (ox, oy)
        Wd, Hd = int(math.ceil(wpx)) + 2 * pad, int(math.ceil(hpx)) + 2 * pad
        m = np.zeros((Hd, Wd), np.uint8)
        polys = [g] if g.geom_type == 'Polygon' else list(g.geoms)
        ext, hol = [], []
        for p in polys:
            a = np.asarray(p.exterior.coords)
            ext.append(np.round(np.c_[ox + a[:, 0] / s, oy - a[:, 1] / s] * 8).astype(np.int32))
            for it in p.interiors:
                a = np.asarray(it.coords); hol.append(np.round(np.c_[ox + a[:, 0] / s, oy - a[:, 1] / s] * 8).astype(np.int32))
        cv2.fillPoly(m, ext, 255, cv2.LINE_AA, shift=3)
        if hol: cv2.fillPoly(m, hol, 0, cv2.LINE_AA, shift=3)
        # bandera estirada a la caja del país
        bx0, by0 = int(pad), int(pad); bw, bh = max(2, int(round(wpx))), max(2, int(round(hpx)))
        f = cv2.resize(flag(iso2), (bw, bh), interpolation=cv2.INTER_AREA if bw < 360 else cv2.INTER_LINEAR)
        body = np.zeros((Hd, Wd, 3), np.uint8); body[by0:by0 + bh, bx0:bx0 + bw] = f[:Hd - by0, :Wd - bx0]
        # contorno blanco + sombra
        ring = m.copy()
        th = 2 if max(wpx, hpx) < 120 else 3
        cv2.polylines(ring, ext + hol, True, 255, th * 2, cv2.LINE_AA, shift=3)
        sh = cv2.GaussianBlur(np.roll(np.roll(ring, 6, 0), 3, 1), (0, 0), 4)
        a_b = m.astype(np.float32)[..., None] / 255
        col = np.full((Hd, Wd, 3), 255, np.float32)
        col = col * (1 - a_b) + body * a_b
        # brillo suave arriba (volumen)
        grad = np.linspace(1.10, 0.94, Hd, dtype=np.float32)[:, None, None]
        col = np.where(a_b > 0, col * grad, col)
        alpha = np.maximum(ring, (sh * 0.5).astype(np.uint8))
        rgba = np.dstack([np.clip(col, 0, 255).astype(np.uint8), alpha])
        ex, ey = eye_point(iso)
        er = float(np.clip(math.sqrt(wpx * hpx) * 0.075, 5, 24))
        eyes(rgba, ox + ex / s, oy - ey / s, er, (0, 0), 0)
        res = (rgba, (ox, oy), False, er)
    if len(_sprite_cache) > 40: _sprite_cache.clear()
    _sprite_cache[key] = res
    return res

def sample_points(e, s):
    """puntos de salida de las partículas dentro del país (km locales)"""
    if 'src' in e: return e['src']
    n = max(1, e['c1'] - e['c0'])
    g = country_geom(e['iso'])
    from shapely import prepared
    from shapely.geometry import Point
    rng = np.random.default_rng(1000 + e['i'])
    minx, miny, maxx, maxy = g.bounds
    pg = prepared.prep(g)
    pts = []
    if (maxx - minx) / s < 26 or math.sqrt(e['area']) / s < 22:      # insignia: salen del centro
        pts = rng.normal(0, 6 * s, (n, 2)); e['src'] = pts; return pts
    tries = 0
    while len(pts) < n and tries < 60:
        k = max(64, (n - len(pts)) * 3)
        cand = np.c_[rng.uniform(minx, maxx, k), rng.uniform(miny, maxy, k)]
        for x, y in cand:
            if pg.contains(Point(x, y)):
                pts.append((x, y))
                if len(pts) >= n: break
        tries += 1
    pts = np.array(pts if pts else [(0, 0)])
    if len(pts) < n: pts = pts[rng.integers(0, len(pts), n)]
    # ordenar las salidas de izquierda a derecha, como el barrido de llegada
    pts = pts[np.argsort(pts[:, 0] + rng.normal(0, (maxx - minx) * 0.08, len(pts)))]
    e['src'] = pts
    return pts

# ------------------------------------------------------------------ dibujo básico
def blit(dst, rgba, x, y, alpha=1.0, scale=1.0, anchor=(0.5, 0.5)):
    """pega rgba (uint8 HxWx4) con su punto 'anchor' en (x, y)"""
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

def eyes(img, x, y, r, look=(0, 0), blink=0.0, wide=1.0, mouth=True):
    """ojos saltones: img puede ser RGB o RGBA"""
    sc = 8
    gap = r * 1.08
    rr = r * wide
    hgt = max(0.12, 1 - blink)
    rgba = img.shape[2] == 4
    def ell(cx, cy, ax, ay, col, th=-1):
        c = (int(round(cx * sc)), int(round(cy * sc))); ax_ = (max(1, int(ax * sc)), max(1, int(ay * sc)))
        if rgba:
            cv2.ellipse(img, c, ax_, 0, 0, 360, tuple(col) + (255,), th, cv2.LINE_AA, shift=3)
        else:
            cv2.ellipse(img, c, ax_, 0, 0, 360, tuple(col), th, cv2.LINE_AA, shift=3)
    lw = max(1, int(round(r * 0.16)))
    for sx in (-1, 1):
        ex = x + sx * gap
        ell(ex, y, rr + lw * 0.5, rr * 1.12 * hgt + lw * 0.5, (25, 30, 45))
        ell(ex, y, rr - lw * 0.5, (rr * 1.12 - lw * 0.5) * hgt, (255, 255, 255))
        if hgt > 0.35:
            px = ex + look[0] * rr * 0.38; py = y + look[1] * rr * 0.38 * hgt
            ell(px, py, rr * 0.48, rr * 0.48 * min(1, hgt * 1.2), (20, 22, 30))
            ell(px - rr * 0.17, py - rr * 0.2, rr * 0.16, rr * 0.16, (255, 255, 255))
    if mouth and r >= 6:
        my = y + rr * 1.55
        col = (25, 30, 45) + ((255,) if rgba else ())
        cv2.ellipse(img, (int(x * sc), int(my * sc)), (int(r * 0.5 * sc), int(r * 0.32 * sc)), 0, 15, 165, col,
                    max(1, int(r * 0.15)), cv2.LINE_AA, shift=3)

def hexpoly(cx, cy, r):
    ang = np.arange(6) * np.pi / 3
    return np.c_[cx + r * np.cos(ang), cy + r * np.sin(ang)]

# ------------------------------------------------------------------ UI (PIL, con caché)
NAVY = (20, 34, 58); INK = (24, 32, 48); WHITE = (255, 255, 255)
BLUE = (38, 120, 226); YEL = (255, 203, 46); RED = (230, 57, 70); GREEN = (46, 184, 92); ICEC = (126, 214, 255)

def card(w, h, fill=WHITE, out=NAVY, r=18, ow=4, shadow=7):
    im = Image.new('RGBA', (w + 2 * shadow + 8, h + 2 * shadow + 8), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    o = shadow
    d.rounded_rectangle((o + 3, o + 7, o + w + 3, o + h + 7), r, fill=(0, 0, 0, 90))
    im = im.filter(ImageFilter.GaussianBlur(4))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((o, o, o + w, o + h), r, fill=fill, outline=out, width=ow)
    return im, (o, o)

def text(d, xy, s, font, fill=INK, anchor='la', stroke=0, sfill=NAVY):
    d.text(xy, s, font=font, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=sfill)

def tw(s, font):
    b = font.getbbox(s); return b[2] - b[0]

def np_rgba(im): return np.asarray(im, dtype=np.uint8).copy()

def flag_img(iso2, w, h, r=6):
    f = Image.fromarray(cv2.resize(flag(iso2), (w, h), interpolation=cv2.INTER_AREA)).convert('RGBA')
    m = Image.new('L', (w, h), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), r, fill=255)
    f.putalpha(m)
    fr = Image.new('RGBA', (w + 4, h + 4), (0, 0, 0, 0))
    ImageDraw.Draw(fr).rounded_rectangle((0, 0, w + 3, h + 3), r + 2, fill=NAVY)
    fr.alpha_composite(f, (2, 2))
    return fr

@functools.lru_cache(maxsize=64)
def ui_round_pill(num, title):
    lab = 'FINAL ROUND' if num == 6 else f'ROUND {num}'
    f1 = fnt('T', 30); f2 = fnt('T', 30)
    w = tw(lab, f1) + tw(title, f2) + 70
    im, (o, _) = card(w, 62)
    d = ImageDraw.Draw(im)
    lw = tw(lab, f1) + 28
    d.rounded_rectangle((o + 9, o + 9, o + 9 + lw, o + 53), 12, fill=BLUE)
    text(d, (o + 9 + lw / 2, o + 32), lab, f1, WHITE, 'mm')
    text(d, (o + 9 + lw + 16, o + 32), title, f2, INK, 'lm')
    return np_rgba(im)

@functools.lru_cache(maxsize=256)
def ui_counter(count, pct10, free_k):
    w, h = 400, 150
    im, (o, _) = card(w, h)
    d = ImageDraw.Draw(im)
    text(d, (o + 22, o + 40), 'INSIDE', fnt('T', 25), INK, 'lm')
    text(d, (o + 22, o + 68), 'ANTARCTICA', fnt('T', 31), (30, 110, 190), 'lm')
    text(d, (o + w - 22, o + 56), str(count), fnt('T', 72), INK, 'rm')
    pct = pct10 / 10
    bx0, by0, bx1, by1 = o + 20, o + 92, o + w - 20, o + 122
    d.rounded_rectangle((bx0, by0, bx1, by1), 15, fill=(226, 232, 240), outline=NAVY, width=3)
    col = GREEN if pct < 60 else ((246, 166, 35) if pct < 90 else (236, 88, 58))
    fw = (bx1 - bx0 - 6) * min(1, pct / 100)
    if fw > 6: d.rounded_rectangle((bx0 + 3, by0 + 3, bx0 + 3 + fw, by1 - 3), 12, fill=col)
    text(d, ((bx0 + bx1) / 2, (by0 + by1) / 2 + 1), f'{fmt_dec(pct, 1)}% FULL', fnt('B', 19), INK, 'mm')
    text(d, (o + 22, o + 138), f'{fmt_int(free_k * 1000)} km² free', fnt('B', 17), (70, 80, 100), 'lm')
    return np_rgba(im)

@functools.lru_cache(maxsize=4)
def ui_hexchip():
    im, (o, _) = card(150, 66)
    d = ImageDraw.Draw(im)
    p = hexpoly(o + 28, o + 23, 11)
    d.polygon([tuple(v) for v in p], fill=(200, 230, 250), outline=NAVY)
    text(d, (o + 46, o + 23), '1 HEX', fnt('T', 24), INK, 'lm')
    text(d, (o + 16, o + 49), '= 5,000 km²', fnt('B', 18), (60, 70, 90), 'lm')
    return np_rgba(im)

@functools.lru_cache(maxsize=256)
def ui_country(iso2, name, area, status):
    f1 = fnt('T', 34 if len(name) < 16 else (28 if len(name) < 22 else 24))
    w = max(330, tw(name, f1) + 170)
    im, (o, _) = card(w, 66)
    d = ImageDraw.Draw(im)
    im.alpha_composite(flag_img(iso2, 64, 44), (o + 12, o + 10))
    text(d, (o + 90, o + 25), name.upper(), f1, INK, 'lm')
    a = fmt_dec(area, 2) if area < 1 else fmt_int(area)
    text(d, (o + 92, o + 50), f'{a} km²', fnt('B', 18), (70, 80, 100), 'lm')
    if status:
        cx, cy = o + w - 30, o + 33
        d.ellipse((cx - 17, cy - 17, cx + 17, cy + 17), fill=GREEN if status == 'ok' else RED, outline=NAVY, width=3)
        if status == 'ok':
            d.line((cx - 8, cy + 1, cx - 2, cy + 7, cx + 9, cy - 6), fill=WHITE, width=5, joint='curve')
        else:
            d.line((cx - 7, cy - 7, cx + 7, cy + 7), fill=WHITE, width=5); d.line((cx - 7, cy + 7, cx + 7, cy - 7), fill=WHITE, width=5)
    return np_rgba(im)

@functools.lru_cache(maxsize=256)
def ui_next(isos):
    n = len(isos)
    w = 120 + n * 66
    im, (o, _) = card(w, 66)
    d = ImageDraw.Draw(im)
    text(d, (o + 18, o + 34), 'UP NEXT', fnt('T', 26), INK, 'lm')
    for k, c in enumerate(isos):
        im.alpha_composite(flag_img(c, 54, 38), (o + 116 + k * 66, o + 13))
    return np_rgba(im)

@functools.lru_cache(maxsize=2)
def ui_watermark():
    f = fnt('T', 30)
    w = 54 + tw('GeoLoco', f) + 16
    im = Image.new('RGBA', (w + 10, 64), (0, 0, 0, 0))
    g = Image.fromarray(GLOBE).resize((50, 50), Image.LANCZOS)
    im.alpha_composite(g, (4, 7))
    d = ImageDraw.Draw(im)
    x = 60
    d.text((x, 32), 'Geo', font=f, fill=WHITE, anchor='lm', stroke_width=4, stroke_fill=(8, 14, 30))
    d.text((x + tw('Geo', f) + 1, 32), 'Loco', font=f, fill=(255, 196, 0), anchor='lm', stroke_width=4, stroke_fill=(8, 14, 30))
    return np_rgba(im)

def logo_big(h):
    """globo + palabra GeoLoco"""
    f = fnt('T', int(h * 0.62))
    gw = h
    wd = gw + 12 + tw('GeoLoco', f) + 30
    im = Image.new('RGBA', (wd, h + 20), (0, 0, 0, 0))
    g = Image.fromarray(GLOBE).resize((gw, gw), Image.LANCZOS)
    im.alpha_composite(g, (0, 10))
    d = ImageDraw.Draw(im)
    x = gw + 14; st = max(4, h // 14)
    d.text((x, h // 2 + 10), 'Geo', font=f, fill=WHITE, anchor='lm', stroke_width=st, stroke_fill=(8, 14, 30))
    d.text((x + tw('Geo', f) + 2, h // 2 + 10), 'Loco', font=f, fill=(255, 196, 0), anchor='lm', stroke_width=st, stroke_fill=(8, 14, 30))
    return im

@functools.lru_cache(maxsize=32)
def ui_banner(iso2, name, sobran, free, mult):
    f1 = fnt('T', 46)
    title = f"{name.upper()} DOESN'T FIT"
    w = max(560, tw(title, f1) + 150)
    im, (o, _) = card(w, 150)
    d = ImageDraw.Draw(im)
    tx = o + (w - (tw(title, f1) + 80)) / 2
    im.alpha_composite(flag_img(iso2, 62, 42), (int(tx), o + 16))
    text(d, (tx + 80, o + 38), title, f1, RED, 'lm', stroke=0)
    text(d, (o + w / 2, o + 86), f'{fmt_int(sobran)} km² TOO BIG', fnt('T', 32), INK, 'mm')
    sub = mult if mult else f'only {fmt_int(free)} km² were free'
    text(d, (o + w / 2, o + 122), sub, fnt('B', 22), (30, 150, 80), 'mm')
    return np_rgba(im)

@functools.lru_cache(maxsize=64)
def ui_bubble(txt, tail='left'):
    f = fnt('B', 30)
    w = tw(txt, f) + 44; h = 64
    im = Image.new('RGBA', (w + 30, h + 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((7, 9, w + 7, h + 9), 22, fill=(0, 0, 0, 70))
    im = im.filter(ImageFilter.GaussianBlur(3)); d = ImageDraw.Draw(im)
    tx = 30 if tail == 'left' else w - 30
    d.polygon([(tx - 2, h - 4), (tx + 22, h - 4), (tx - 8, h + 30)], fill=WHITE, outline=NAVY)
    d.rounded_rectangle((3, 3, w + 3, h + 3), 22, fill=WHITE, outline=NAVY, width=4)
    d.polygon([(tx + 2, h - 6), (tx + 19, h - 6), (tx - 4, h + 22)], fill=WHITE)
    d.line([(tx + 21, h + 1), (tx - 7, h + 29)], fill=NAVY, width=4)
    d.line([(tx - 1, h + 1), (tx - 7, h + 29)], fill=NAVY, width=4)
    text(d, (w / 2 + 3, h / 2 + 3), txt, f, INK, 'mm')
    return np_rgba(im)

@functools.lru_cache(maxsize=8)
def ui_round_card(num, title):
    lab = 'FINAL ROUND' if num == 6 else f'ROUND {num}'
    f2 = fnt('T', 64 if len(title) < 16 else 46)
    w = max(420, tw(title, f2) + 90)
    im, (o, _) = card(w, 170, r=26, ow=5)
    d = ImageDraw.Draw(im)
    f1 = fnt('T', 32)
    lw = tw(lab, f1) + 40
    d.rounded_rectangle((o + w / 2 - lw / 2, o + 22, o + w / 2 + lw / 2, o + 66), 14, fill=BLUE)
    text(d, (o + w / 2, o + 44), lab, f1, WHITE, 'mm')
    text(d, (o + w / 2, o + 118), title, f2, INK, 'mm')
    return np_rgba(im)

@functools.lru_cache(maxsize=2)
def ui_title():
    out = []
    f = fnt('T', 104)
    for line, parts in [(0, [('HOW MANY COUNTRIES', WHITE)]), (1, [('FIT INSIDE ', YEL), ('ANTARCTICA', ICEC), ('?', YEL)])]:
        wd = sum(tw(p, f) for p, _ in parts) + 60
        im = Image.new('RGBA', (wd, 150), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        x = 30
        sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); ds = ImageDraw.Draw(sh)
        for p, c in parts:
            ds.text((x + 4, 84), p, font=f, fill=(0, 0, 0, 150), anchor='ls', stroke_width=12, stroke_fill=(0, 0, 0, 150))
            x += tw(p, f)
        sh = sh.filter(ImageFilter.GaussianBlur(5))
        im.alpha_composite(sh, (0, 6))
        x = 30
        for p, c in parts:
            d.text((x, 84), p, font=f, fill=c, anchor='ls', stroke_width=10, stroke_fill=(10, 18, 34))
            x += tw(p, f)
        out.append(np_rgba(im))
    return out

@functools.lru_cache(maxsize=2)
def ui_info():
    im, (o, _) = card(600, 104)
    d = ImageDraw.Draw(im)
    text(d, (o + 300, o + 38), 'ANTARCTICA · 14,200,000 km²', fnt('T', 40), INK, 'mm')
    text(d, (o + 300, o + 78), '1 HEX = 5,000 km² · 2,840 HEXAGONS', fnt('B', 22), (30, 110, 190), 'mm')
    return np_rgba(im)

@functools.lru_cache(maxsize=8)
def ui_sticker(txt, size=34, bg=YEL, rot=-3):
    f = fnt('T', size)
    w = tw(txt, f) + 40; h = int(size * 1.55)
    im, (o, _) = card(w, h, fill=bg, r=14)
    d = ImageDraw.Draw(im)
    text(d, (o + w / 2, o + h / 2 + 1), txt, f, INK, 'mm')
    im = im.rotate(rot, resample=Image.BICUBIC, expand=True)
    return np_rgba(im)

@functools.lru_cache(maxsize=2)
def ui_guess():
    im, (o, _) = card(760, 130, fill=YEL, r=20)
    d = ImageDraw.Draw(im)
    text(d, (o + 380, o + 46), 'HOW MANY WILL FIT?', fnt('T', 52), INK, 'mm')
    text(d, (o + 380, o + 96), "DROP YOUR GUESS IN THE COMMENTS, WE'LL CHECK AT THE END", fnt('B', 20), INK, 'mm')
    im = im.rotate(-2, resample=Image.BICUBIC, expand=True)
    return np_rgba(im)

@functools.lru_cache(maxsize=4)
def ui_subscribe(state):
    w, h = 760, 400
    im, (o, _) = card(w, h, fill=(24, 40, 68), out=(120, 170, 230), r=28, ow=4)
    d = ImageDraw.Draw(im)
    lg = logo_big(92)
    im.alpha_composite(lg, (int(o + w / 2 - lg.width / 2), o + 18))
    pill = 'ENJOYING THE VIDEO?'
    f = fnt('T', 30); pw = tw(pill, f) + 40
    d.rounded_rectangle((o + w / 2 - pw / 2, o + 138, o + w / 2 + pw / 2, o + 184), 14, fill=YEL)
    text(d, (o + w / 2, o + 161), pill, f, INK, 'mm')
    text(d, (o + w / 2, o + 222), 'Every video takes us A TON of work', fnt('B', 30), WHITE, 'mm')
    text(d, (o + w / 2, o + 260), "If you like it, subscribe: it's free and helps us a lot", fnt('B', 22), (190, 210, 235), 'mm')
    bw, bh = 300, 70; bx, by = o + w / 2 - bw / 2, o + 296
    if state == 0:
        d.rounded_rectangle((bx, by, bx + bw, by + bh), 35, fill=(232, 40, 48), outline=WHITE, width=3)
        text(d, (bx + bw / 2, by + bh / 2 + 1), 'SUBSCRIBE', fnt('T', 36), WHITE, 'mm')
    else:
        d.rounded_rectangle((bx, by, bx + bw, by + bh), 35, fill=(92, 104, 124), outline=WHITE, width=3)
        text(d, (bx + bw / 2, by + bh / 2 + 1), 'SUBSCRIBED', fnt('T', 36), WHITE, 'mm')
        # campana
        cx, cy = bx + bw + 52, by + bh / 2
        d.pieslice((cx - 22, cy - 26, cx + 22, cy + 18), 180, 360, fill=YEL)
        d.rectangle((cx - 22, cy - 4, cx + 22, cy + 12), fill=YEL)
        d.ellipse((cx - 7, cy + 12, cx + 7, cy + 24), fill=YEL)
    return np_rgba(im), (int(bx + bw / 2), int(by + bh / 2))

@functools.lru_cache(maxsize=2)
def cursor():
    im = Image.new('RGBA', (60, 70), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    p = [(4, 4), (4, 52), (17, 40), (27, 62), (36, 58), (26, 37), (44, 37)]
    d.polygon(p, fill=WHITE, outline=(0, 0, 0)); d.line(p + [p[0]], fill=(0, 0, 0), width=3)
    return np_rgba(im)

@functools.lru_cache(maxsize=200)
def ui_answer(n):
    w, h = 900, 270
    im, (o, _) = card(w, h, r=30, ow=5)
    d = ImageDraw.Draw(im)
    text(d, (o + w / 2, o + 52), 'THE ANSWER', fnt('T', 40), (30, 110, 190), 'mm')
    d.text((o + w / 2, o + 140), f'{n} COUNTRIES', font=fnt('T', 112), fill=YEL, anchor='mm', stroke_width=9, stroke_fill=(10, 18, 34))
    text(d, (o + w / 2, o + 228), 'FIT INSIDE ANTARCTICA', fnt('T', 38), INK, 'mm')
    return np_rgba(im)

def ui_regions(regs, n, prog):
    w, h = 640, 110 + 62 * len(regs)
    im, (o, _) = card(w, h, r=26)
    d = ImageDraw.Draw(im)
    text(d, (o + w / 2, o + 52), f'WHERE ARE THE {n} FROM?', fnt('T', 40), INK, 'mm')
    mx = max(c for _, c in regs)
    cols = [(60, 130, 230), (236, 72, 72), (246, 166, 35), (46, 184, 92), (150, 90, 220)]
    for k, (rg, c) in enumerate(regs):
        y = o + 112 + k * 62
        text(d, (o + 30, y), rg, fnt('T', 32), INK, 'lm')
        bx0 = o + 210; bx1 = o + w - 100
        d.rounded_rectangle((bx0, y - 17, bx1, y + 17), 17, fill=(226, 232, 240), outline=NAVY, width=3)
        u = ease_out(np.clip(prog * 1.6 - k * 0.15, 0, 1))
        fw = (bx1 - bx0 - 6) * c / mx * u
        if fw > 8: d.rounded_rectangle((bx0 + 3, y - 14, bx0 + 3 + fw, y + 14), 14, fill=cols[k % 5])
        text(d, (o + w - 30, y), str(int(round(c * u))), fnt('T', 36), INK, 'rm')
    return np_rgba(im)

def ui_veces(rows, shown):
    w, h = 700, 110 + 58 * len(rows)
    im, (o, _) = card(w, h, r=26)
    d = ImageDraw.Draw(im)
    text(d, (o + w / 2, o + 38), 'HOW MANY TIMES DOES YOUR', fnt('T', 36), INK, 'mm')
    text(d, (o + w / 2, o + 76), 'COUNTRY FIT IN ANTARCTICA?', fnt('T', 36), (30, 110, 190), 'mm')
    for k, (name, iso2, v) in enumerate(rows):
        if k >= shown: break
        y = o + 128 + k * 58
        im.alpha_composite(flag_img(iso2, 54, 38), (o + 30, int(y - 21)))
        text(d, (o + 104, y), name.upper(), fnt('T', 32), INK, 'lm')
        text(d, (o + w - 32, y), f'×{fmt_dec(v, 1)}', fnt('T', 38), GREEN, 'rm')
    return np_rgba(im)

@functools.lru_cache(maxsize=2)
def ui_outro():
    f = fnt('T', 110)
    im = Image.new('RGBA', (1300, 470), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for y, s_, c in [(110, 'WHICH COUNTRY', WHITE), (230, 'SHOULD WE FILL NEXT?', YEL)]:
        d.text((650, y), s_, font=f, fill=c, anchor='mm', stroke_width=11, stroke_fill=(10, 18, 34))
    pill = 'COMMENT!'
    f2 = fnt('T', 44); pw = tw(pill, f2) + 50
    d.rounded_rectangle((650 - pw / 2, 300, 650 + pw / 2, 362), 20, fill=RED, outline=WHITE, width=4)
    d.text((650, 331), pill, font=f2, fill=WHITE, anchor='mm')
    lg = logo_big(80)
    im.alpha_composite(lg, (int(650 - lg.width / 2), 375))
    return np_rgba(im)

# ------------------------------------------------------------------ escena
def ui_events(kind, t):
    return [u for u in TL['ui'] if u['kind'] == kind and u['t0'] <= t < u['t1']]

def pop(t, t0, t1, din=0.3, dout=0.22):
    """(escala, alfa) para un elemento que entra con rebote y sale encogiendo"""
    if t < t0 or t >= t1: return 0, 0
    if t < t0 + din:
        u = (t - t0) / din; return ease_back(u, 2.2) * 0.9 + 0.1 * u, min(1, u * 3)
    if t > t1 - dout:
        u = (t1 - t) / dout; return 0.85 + 0.15 * u, u
    return 1, 1

def sprite_state(e, t, cam):
    """posición (mundo), escala, alfa del país en t; None si no se ve"""
    if t < e['t_in']: return None
    ax, ay = e['ax'], e['ay']
    sc = ease_back((t - e['t_in']) / 0.38, 2.0) if t < e['t_in'] + 0.38 else 1.0
    al = 1.0
    x, y = ax, ay
    if e['fits']:
        if t >= e['t_done'] + 0.25: return None
        if t > e['t_pour']:
            n = max(1, e['c1'] - e['c0'])
            fr = float((e['launch'][:n] <= t).sum()) / n
            al = 1 - 0.75 * fr
            if t > e['t_done']: al *= 1 - (t - e['t_done']) / 0.25
    else:
        if t >= e['t_out']: return None
        fx, fy = e['fx'], e['fy']
        if t >= e['t_move']:
            u = ease_io((t - e['t_move']) / 0.6)
            x, y = ax + (fx - ax) * u, ay + (fy - ay) * u
            if e['t_ban'] <= t < e['t_ban'] + 0.5:
                k = (t - e['t_ban']) / 0.5
                x += math.sin(k * 6 * math.pi) * (1 - k) * 14 * cam[2]
        if t >= e['t_leave']:
            u = ease_in((t - e['t_leave']) / 0.55)
            x, y = fx + (ax - fx) * u - u * 400 * cam[2], fy + (ay - fy) * u
            al = 1 - u
    return x, y, sc, al

def render_frame(t):
    cam = camera(t)
    cx, cy, s = cam
    frame = background(cam).copy()
    rd = round_at(t)
    evs = rd['evs'] if rd else []
    # oscurecer el fondo cuando un país no cabe
    dim = 0.0
    for e in evs:
        if not e['fits'] and 't_ban' in e:
            a0, a1 = e['t_ban'] - 0.2, e['t_leave'] + 0.3
            if a0 <= t < a1: dim = max(dim, min(1, (t - a0) / 0.25, (a1 - t) / 0.3))
    if dim > 0:
        frame = (frame.astype(np.float32) * (1 - 0.45 * dim) + np.array([10, 20, 40]) * 0.45 * dim * 0.3).astype(np.uint8)

    # ---------------- Antártida
    hx_ev = ui_events('hexify', t)
    hexify_t0 = [u for u in TL['ui'] if u['kind'] == 'hexify'][0]
    if t < hexify_t0['t0']:
        hexfront = -1e9
    elif t < hexify_t0['t1']:
        u = ease_io((t - hexify_t0['t0']) / (hexify_t0['t1'] - hexify_t0['t0']))
        hexfront = CX.min() - RH + (CX.max() - CX.min() + 2 * RH) * u
    else:
        hexfront = 1e9
    if hexfront < CX.max() + RH:
        # hielo liso (textura)
        a = s / ICE_KM
        M = np.array([[a, 0, (cx - (W / 2) * s + ICE_HALF) / ICE_KM], [0, a, (ICE_HALF - cy - (H / 2) * s) / ICE_KM]], np.float32)
        ice = cv2.warpAffine(ICE, M, (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderValue=(0, 0, 0, 0))
        al = ice[..., 3:4].astype(np.float32) / 255
        sh = cv2.GaussianBlur(np.roll(np.roll(ice[..., 3], 7, 0), 4, 1), (0, 0), 7).astype(np.float32)[..., None] / 255
        f32 = frame.astype(np.float32) * (1 - 0.4 * sh)
        if hexfront > -1e8:
            # zona ya hexagonal: se dibuja encima después; aquí recortamos el hielo liso
            xs = cx + (np.arange(W) + 0.5 - W / 2) * s
            al = al * (xs[None, :, None] >= hexfront)
        frame = (ice[..., :3] * al + f32 * (1 - al)).astype(np.uint8)
    if hexfront > -1e8:
        hm = hexmap(cam)
        if hm is not None:
            X0, Y0, X1, Y1 = hm['box']
            ids = hm['ids']; m = hm['mask']
            # colores por celda
            lut = ICE_CELL.astype(np.float32).copy()
            flash = np.zeros(NC, np.float32)
            if rd is not None:
                land = rd['land']
                done = land <= t
                lut[done] = rd['col'][done]
                fl = np.clip(1 - (t - land) / 0.3, 0, 1) * done
                flash = fl
                tc = rd.get('t_clear', 1e9)
                if t >= tc:
                    u = ease_io((t - tc) / 0.75)
                    front = CX.max() + RH - (CX.max() - CX.min() + 2 * RH) * u
                    back = CX >= front
                    lut[back] = ICE_CELL[back]
                    flash = np.where(back, np.clip(1 - np.abs(CX - front) / (RH * 6), 0, 1) * 0.6, flash * (~back))
            # avance del final (gancho): el mosaico de banderas aparece y se va
            for u in ui_events('teaser', t):
                k = (t - u['t0']) / (u['t1'] - u['t0'])
                span = CX.max() - CX.min() + 2 * RH
                fin_r = ROUNDS[-1]
                fin_ok = np.isfinite(fin_r['land'])
                fin_in = CX.min() - RH + span * ease_io(min(1, k / 0.35))
                fin_out = CX.max() + RH - span * ease_io(max(0, (k - 0.72) / 0.28))
                show = fin_ok & (CX <= fin_in) & (CX <= fin_out)
                lut[show] = fin_r['col'][show]
                flash = np.maximum(flash, np.clip(1 - np.abs(CX - fin_in) / (RH * 5), 0, 1) * 0.7 * (k < 0.4))
                flash = np.maximum(flash, np.clip(1 - np.abs(CX - fin_out) / (RH * 5), 0, 1) * 0.7 * (k > 0.7))
            # pulso de presentación de los hexágonos
            for u in ui_events('hexpulse', t):
                k = (t - u['t0']) / (u['t1'] - u['t0'])
                front = CX.min() + (CX.max() - CX.min()) * k
                flash = np.maximum(flash, np.clip(1 - np.abs(CX - front) / (RH * 5), 0, 1) * 0.7)
            # brillo de la ola de hexagonado
            if hexfront < 1e8:
                flash = np.maximum(flash, np.clip(1 - np.abs(CX - hexfront) / (RH * 5), 0, 1) * 0.8)
            lut = lut + flash[:, None] * (255 - lut) * 0.55
            filled = np.zeros(NC, bool)
            if rd is not None: filled = (rd['land'] <= t)
            bcol = np.where(filled[:, None], lut * 0.62, lut * 0.80 + np.array([10, 30, 60]) * 0.2)
            lutb = np.vstack([lut, [[0, 0, 0]]]).astype(np.float32)
            bcolb = np.vstack([bcol, [[0, 0, 0]]]).astype(np.float32)
            idx = np.where(ids >= 0, ids, NC)
            visible = m.copy()
            if hexfront < 1e8:
                visible &= (CX[np.clip(ids, 0, NC - 1)] < hexfront)
            b = hm['border'][..., None]
            col = lutb[idx] * (1 - b) + bcolb[idx] * b
            sub = frame[Y0:Y1, X0:X1].astype(np.float32)
            if hexfront >= 1e8:
                shd = hm['shadow'][Y0:Y1, X0:X1]
                sub = sub * (1 - shd)
                # sombra fuera de la caja
                frame_f = frame.astype(np.float32) * (1 - hm['shadow'])
                frame = frame_f.astype(np.uint8)
                sub = frame[Y0:Y1, X0:X1].astype(np.float32)
            vm = visible[..., None].astype(np.float32)
            sub = col * vm + sub * (1 - vm)
            frame[Y0:Y1, X0:X1] = np.clip(sub, 0, 255).astype(np.uint8)
            if hexfront >= 1e8:
                ol = hm['outline_soft'][..., None]
                frame = (frame.astype(np.float32) * (1 - ol * 0.85) + np.array([236, 246, 255]) * ol * 0.85).astype(np.uint8)

    # ---------------- ojos de la Antártida
    he = [u for u in TL['ui'] if u['kind'] == 'host_eyes'][0]
    if t >= he['t0']:
        ex, ey = HOST_EYES
        sx, sy = w2s(ex, ey, cam)
        r = 190 / s
        sc_e = ease_back((t - he['t0']) / 0.4, 2.5) if t < he['t0'] + 0.4 else 1
        # mirar al país activo
        look = (0.0, 0.0)
        act = [e for e in evs if e['t_in'] <= t and (sprite_state(e, t, cam) is not None)]
        if act:
            st_ = sprite_state(act[-1], t, cam)
            px, py = w2s(st_[0], st_[1], cam)
            dx, dy = px - sx, py - sy; dd = math.hypot(dx, dy) + 1e-6
            look = (dx / dd, dy / dd)
        bl = blink_amount(t)
        wide = 1.0
        if dim > 0.5: wide = 1.12
        eyes(frame, sx, sy, r * sc_e, look, bl, wide)

    # ---------------- partículas
    for e in evs:
        if not e['fits'] or t < e['t_pour'] or t > e['t_done'] + 0.01: continue
        n = e['c1'] - e['c0']
        src = sample_points(e, s)
        cols = rd['col'][e['c0']:e['c1']] if n > 0 else flag(e['iso2'])[135:136, 180]
        launch, landt = e['launch'], e['landt']
        act = np.nonzero((launch <= t) & (landt > t))[0]
        if len(act) == 0: continue
        u = (t - launch[act]) / e['fl']
        ue = np.array([ease_io(v) for v in u])
        sx0, sy0 = e['ax'] + src[act % len(src), 0], e['ay'] + src[act % len(src), 1]
        if n > 0:
            dx1, dy1 = CX[e['c0'] + act], CY[e['c0'] + act]
        else:
            ci = min(e['c0'], NC - 1); dx1, dy1 = np.full(len(act), CX[ci]), np.full(len(act), CY[ci])
        mx, my = (sx0 + dx1) / 2, (sy0 + dy1) / 2
        dist = np.hypot(dx1 - sx0, dy1 - sy0)
        jit = ((act * 7919) % 100 / 100.0 - 0.5)
        cxp, cyp = mx + jit * 0.25 * dist * 0.5, my + 0.22 * dist + jit * 0.2 * dist
        px = (1 - ue) ** 2 * sx0 + 2 * (1 - ue) * ue * cxp + ue ** 2 * dx1
        py = (1 - ue) ** 2 * sy0 + 2 * (1 - ue) * ue * cyp + ue ** 2 * dy1
        X, Y = w2s(px, py, cam)
        rr = RH / s * (0.95 + 0.35 * np.sin(np.pi * ue))
        for k in range(len(act)):
            c = cols[act[k]] if n > 0 else cols[0]
            p = hexpoly(X[k], Y[k], rr[k])
            pts = np.round(p * 8).astype(np.int32)
            cv2.fillPoly(frame, [pts], (int(c[0] * 0.7), int(c[1] * 0.7), int(c[2] * 0.7)), cv2.LINE_AA, shift=3)
            p2 = hexpoly(X[k], Y[k], rr[k] * 0.78)
            cv2.fillPoly(frame, [np.round(p2 * 8).astype(np.int32)], tuple(int(v) for v in c), cv2.LINE_AA, shift=3)

    # ---------------- países (sprites)
    for e in evs:
        stt = sprite_state(e, t, cam)
        if stt is None: continue
        x, y, sc, al = stt
        rgba, (ox, oy), badge, er = sprite(e['iso'], e['iso2'], s, e['area'])
        X, Y = w2s(x, y, cam)
        h_, w_ = rgba.shape[:2]
        blit(frame, rgba, X, Y, al, sc, anchor=(ox / w_, oy / h_))

    # ---------------- bocadillos
    for e in evs:
        b = e.get('bubble')
        if not b or not (b['t0'] <= t < b['t1']): continue
        stt = sprite_state(e, t, cam)
        if stt is None: stt = (e['ax'], e['ay'], 1, 1)
        rgba_s, (ox, oy), badge, er = sprite(e['iso'], e['iso2'], s, e['area'])
        if badge: ex_, ey_ = 0.0, 0.0
        else: ex_, ey_ = eye_point(e['iso'])
        X, Y = w2s(stt[0] + ex_, stt[1] + ey_, cam)
        bub = ui_bubble(b['text'])
        sc_, al_ = pop(t, b['t0'], b['t1'], 0.25, 0.18)
        bx = X + er * 1.2; by = Y - er * 1.9
        bw_, bh_ = bub.shape[1], bub.shape[0]
        bx = min(max(bx, 30), W - bw_ - 30)
        by = max(by, 215 + bh_)
        blit(frame, bub, bx, by, al_, sc_, anchor=(0.06, 1.0))
    for u in ui_events('bubble_host', t):
        ex, ey = HOST_EYES; sx, sy = w2s(ex, ey, cam)
        bub = ui_bubble(u['text'])
        sc_, al_ = pop(t, u['t0'], u['t1'], 0.25, 0.18)
        bx = min(sx - 60, W - bub.shape[1] - 30)
        blit(frame, bub, bx, sy - 190 / s * 1.6, al_, sc_, anchor=(0.06, 1.0))

    draw_ui(frame, t, cam, rd, dim)
    return frame

HOST_EYES = None
def _host_eyes():
    global HOST_EYES
    from shapely.geometry import Point
    A = G['ant_s']
    x0, y0, x1, y1 = A.bounds
    cand = (x0 + (x1 - x0) * 0.70, y0 + (y1 - y0) * 0.52)
    HOST_EYES = cand
_host_eyes()

def blink_amount(t):
    per = 3.7
    k = (t % per) / per
    d = (t % per)
    if d < 0.16: return math.sin(d / 0.16 * math.pi)
    return 0.0

# ------------------------------------------------------------------ interfaz
def draw_ui(frame, t, cam, rd, dim):
    # título
    for u in ui_events('title', t):
        lines = ui_title()
        for k, im in enumerate(lines):
            sc, al = pop(t, u['t0'] + 0.12 * k, u['t1'], 0.4, 0.3)
            blit(frame, im, W / 2, 150 + k * 125, al, sc)
    for u in ui_events('info', t):
        sc, al = pop(t, u['t0'], u['t1'])
        blit(frame, ui_info(), W / 2, 90, al, sc)
    for u in ui_events('rule', t):
        sc, al = pop(t, u['t0'], u['t1'])
        blit(frame, ui_sticker('IT FITS IF ITS AREA FITS IN THE FREE SPACE', 34, YEL, 2), W / 2 + 120, 930, al, sc)
    for u in ui_events('guess', t):
        sc, al = pop(t, u['t0'], u['t1'])
        blit(frame, ui_guess(), 480, 560, al, sc)
    # HUD de ronda
    hud_on = rd is not None and t >= rd.get('t_hud', 1e9) - 0.0
    first = ROUNDS[0]
    if t >= first['t_hud']:
        ha = min(1, (t - first['t_hud']) / 0.4)
        r_ = rd
        blit(frame, ui_round_pill(r_['num'], r_['title']), 24, 22, ha, 1, anchor=(0, 0))
        filled, cnt = filled_now(r_, t)
        if t >= r_.get('t_clear', 1e9):
            filled, cnt = filled, cnt   # se mantiene el marcador hasta la nueva ronda
        pct = 100 * filled / ANT_AREA
        # rebote del contador al sumar
        bump = 1.0
        for e in r_['evs']:
            if e['fits'] and 0 <= t - e['t_done'] < 0.25:
                bump = 1 + 0.08 * math.sin((t - e['t_done']) / 0.25 * math.pi)
        im = ui_counter(cnt, int(round(pct * 10)), int(round((ANT_AREA - filled) / 1000)))
        blit(frame, im, W - 24, 22, ha, bump, anchor=(1, 0))
        blit(frame, ui_hexchip(), 24, H - 22, ha, 1, anchor=(0, 1))
        cur = None
        for e in r_['evs']:
            if e['t_in'] <= t: cur = e
        if cur is not None:
            status = None
            if cur['fits'] and t >= cur['t_done']: status = 'ok'
            if not cur['fits'] and t >= cur['t_ban']: status = 'no'
            im = ui_country(cur['iso2'], cur['name'], cur['area'], status)
            bmp = 1.0
            if t - cur['t_in'] < 0.25: bmp = 0.9 + 0.1 * ease_back((t - cur['t_in']) / 0.25)
            blit(frame, im, 186, H - 22, ha, bmp, anchor=(0, 1))
        nxt = tuple(e['iso2'] for e in r_['evs'] if e['t_in'] > t)[:3]
        if nxt and t < r_.get('t_clear', 1e9):
            blit(frame, ui_next(nxt), W - 24, H - 22, ha, 1, anchor=(1, 1))
    if t >= 1.0:
        pass  # sin marca de agua (pedido de Beli)
        # blit(frame, ui_watermark(), W / 2, H - 50, 0.9 * min(1, (t - 1.0) / 0.5), 1)
    for u in ui_events('round_card', t):
        sc, al = pop(t, u['t0'], u['t1'], 0.35, 0.25)
        blit(frame, ui_round_card(u['num'], u['title']), 470, 540, al, sc)
    for e in (rd['evs'] if rd else []):
        if not e['fits'] and 't_ban' in e and e['t_ban'] <= t < e['t_leave'] + 0.2:
            sc, al = pop(t, e['t_ban'], e['t_leave'] + 0.2, 0.3, 0.2)
            mult = None
            if e['free_before'] >= ANT_AREA - 1:
                mult = f'{fmt_dec(e["area"] / ANT_AREA, 1)} times the size of Antarctica'
            im = ui_banner(e['iso2'], e['name'], int(round(e['sobran'])), int(round(e['free_before'])), mult)
            blit(frame, im, W / 2 + 40, 112, al, sc, anchor=(0.5, 0))
    for u in ui_events('tag', t):
        sc, al = pop(t, u['t0'], u['t1'])
        blit(frame, ui_sticker(u['text'], 40, YEL, -4), 1010, 210, al, sc)
    for u in ui_events('subscribe', t):
        a_ = min(1, (t - u['t0']) / 0.3, (u['t1'] - t) / 0.3)
        frame[:] = (frame.astype(np.float32) * (1 - 0.55 * a_)).astype(np.uint8)
        state = 1 if t >= u['click'] + 0.12 else 0
        im, (bx, by) = ui_subscribe(state)
        sc, al = pop(t, u['t0'], u['t1'], 0.35, 0.25)
        if u['click'] <= t < u['click'] + 0.15: sc *= 0.97
        h_, w_ = im.shape[:2]
        x0, y0 = W / 2 - w_ / 2, H / 2 - h_ / 2
        blit(frame, im, W / 2, H / 2, al, sc)
        # cursor
        tx, ty = x0 + bx, y0 + by
        c0 = u['click'] - 1.2
        if t >= c0 - 0.4:
            k = ease_io((t - c0) / 1.1)
            cx_, cy_ = W * 0.82 + (tx - W * 0.82) * k, H * 0.92 + (ty + 8 - H * 0.92) * k
            csc = 0.85 if u['click'] <= t < u['click'] + 0.15 else 1.0
            blit(frame, cursor(), cx_, cy_, al, csc, anchor=(0.07, 0.06))
    for u in ui_events('answer', t):
        a_ = min(1, (t - u['t0']) / 0.3)
        frame[:] = (frame.astype(np.float32) * (1 - 0.35 * a_)).astype(np.uint8)
        k = ease_out((t - u['t0'] - 0.2) / 1.4)
        sc, al = pop(t, u['t0'], u['t1'], 0.4, 0.25)
        blit(frame, ui_answer(int(round(u['n'] * k))), W / 2, H / 2, al, sc)
    for u in ui_events('regions', t):
        frame[:] = (frame.astype(np.float32) * 0.65).astype(np.uint8)
        sc, al = pop(t, u['t0'], u['t1'], 0.35, 0.25)
        prog = (t - u['t0'] - 0.3) / 1.6
        blit(frame, ui_regions(tuple(map(tuple, u['regs'])), u['n'], prog), W / 2, H / 2, al, sc)
    for u in ui_events('veces', t):
        frame[:] = (frame.astype(np.float32) * 0.65).astype(np.uint8)
        sc, al = pop(t, u['t0'], u['t1'], 0.35, 0.25)
        n = len(u['rows'])
        shown = int(np.clip((t - u['t0'] - 0.4) / ((u['t1'] - u['t0'] - 2.5) / n), 0, n)) + (1 if t - u['t0'] > 0.4 else 0)
        rows = tuple((r[0], r[1], r[2]) for r in u['rows'])
        blit(frame, ui_veces(rows, min(n, shown)), W / 2, H / 2, al, sc)
    for u in ui_events('outro', t):
        a_ = min(1, (t - u['t0']) / 0.4)
        frame[:] = (frame.astype(np.float32) * (1 - 0.5 * a_)).astype(np.uint8)
        sc, al = pop(t, u['t0'], u['t1'] + 1, 0.45, 0.2)
        blit(frame, ui_outro(), W / 2, H / 2, al, sc)

# ------------------------------------------------------------------ salida
def main():
    mode = sys.argv[1]
    if mode == 'still':
        t = float(sys.argv[2]); fr = render_frame(t)
        cv2.imwrite(sys.argv[3], fr[:, :, ::-1])
    elif mode == 'sheet':
        t0, t1, st, out = float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), sys.argv[5]
        ts = np.arange(t0, t1, st); ims = []
        for t in ts:
            f = cv2.resize(render_frame(float(t)), (640, 360), interpolation=cv2.INTER_AREA)
            cv2.putText(f, f'{t:.2f}', (6, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
            ims.append(f)
        cols = 4
        while len(ims) % cols: ims.append(np.zeros_like(ims[0]))
        rows = [np.hstack(ims[i:i + cols]) for i in range(0, len(ims), cols)]
        cv2.imwrite(out, np.vstack(rows)[:, :, ::-1], [cv2.IMWRITE_JPEG_QUALITY, 85])
    elif mode == 'video':
        out, t0, t1 = sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
        f0, f1 = int(t0 * FPS), int(t1 * FPS)
        f1 = min(f1, TL['frames'])
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                              '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '10',
                              '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
        for f in range(f0, f1):
            p.stdin.write(render_frame(f / FPS).tobytes())
        p.stdin.close(); p.wait()
        if p.returncode: sys.exit(p.returncode)

if __name__ == '__main__':
    main()
