"""¿De quién es la Antártida? El Gran Torneo. Motor de render (1920x1080, 60 fps).
Uso:
  python3 render_ant.py still out.jpg T1 [T2 ...]
  python3 render_ant.py sheet out.jpg [paso]
  python3 render_ant.py video out.mp4 [t0 t1]
  python3 render_ant.py events out/events.json
"""
import json, math, sys, os, subprocess, unicodedata, re, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

P = '/home/claude/ant/' if os.path.isdir('/home/claude/ant') else '/home/user/ant/'
D = P + 'data/'
W, H, FPS = 1920, 1080, 60
OCEAN = (12, 47, 66); DARK = (17, 22, 30); CREAM = (255, 248, 230); INK = (28, 30, 36); YEL = (255, 206, 40)
WHITE = (255, 255, 255); RED = (225, 45, 45)

# ---------------------------------------------------------------- utilidades
_fc = {}
def font(sz, w='Bold'):
    k = (int(sz), w)
    if k not in _fc:
        f = ImageFont.truetype(D + 'Fredoka.ttf', int(sz))
        try: f.set_variation_by_name(w)
        except Exception: pass
        _fc[k] = f
    return _fc[k]

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(x): x = clamp(x); return x * x * x * (x * (x * 6 - 15) + 10)
def eout(x): x = clamp(x); return 1 - (1 - x) ** 3
def back(x):
    x = clamp(x); c1 = 1.70158 * 1.2; c3 = c1 + 1
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2
def lerp(a, b, k): return a + (b - a) * k
def norm(w):
    w = unicodedata.normalize('NFD', w.lower())
    return re.sub(r'[^a-z0-9ñ]', '', ''.join(c for c in w if unicodedata.category(c) != 'Mn'))

# ---------------------------------------------------------------- timeline
TL = json.load(open(P + 'out/timeline.json'))
TOTAL = TL['total']
LN = {l['n']: l for l in TL['lines']}
def T(n): return LN[n]['s']
def E(n): return LN[n]['e']
def KW(n, word, k=0):
    """tiempo de inicio de la k-ésima palabra de la línea n que empieza por `word`"""
    l = LN[n]; w0 = norm(word); hits = [w for w in l['words'] if w['n'].startswith(w0)]
    if len(hits) > k: return hits[k]['s']
    # reserva: posición proporcional en el texto
    say = norm_text = l['say'].lower()
    idx = [m.start() for m in re.finditer(re.escape(word.lower()), say)]
    pos = idx[k] if len(idx) > k else (idx[0] if idx else 0)
    return l['s'] + (l['e'] - l['s']) * pos / max(1, len(say))
def KWE(n, word, k=0):
    l = LN[n]; w0 = norm(word); hits = [w for w in l['words'] if w['n'].startswith(w0)]
    return hits[k]['e'] if len(hits) > k else KW(n, word, k) + 0.4

# envolvente de la voz para las bocas
ENV = None
def env_at(t):
    global ENV
    if ENV is None:
        try: ENV = np.load(P + 'out/env.npy')
        except Exception:
            ENV = np.zeros(int(TOTAL * FPS) + 10)
    i = int(t * FPS)
    return float(ENV[i]) if 0 <= i < len(ENV) else 0.0

def speaker_at(t):
    for l in TL['lines']:
        if l['s'] - 0.02 <= t <= l['e'] + 0.05: return l
    return None

# ---------------------------------------------------------------- geografía
def lonlat_to_m(lon, lat):
    r = 90 + lat; a = math.radians(lon)
    return (r * math.sin(a), -r * math.cos(a))

def _rings(feat):
    g = feat['geometry']
    polys = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
    for p in polys: yield p[0]

def _proj_ring(ring):
    a = np.array(ring, float)
    r = 90 + a[:, 1]; ang = np.radians(a[:, 0])
    return np.stack([r * np.sin(ang), -r * np.cos(ang)], 1)

GEO_ANT, GEO_OTH, GEO_SHELF = [], [], []
_g = json.load(open(D + 'countries50.geojson'))
for f in _g['features']:
    iso = f['properties'].get('ADM0_A3')
    for ring in _rings(f):
        lats = [p[1] for p in ring]
        if min(lats) > 20: continue
        (GEO_ANT if iso == 'ATA' else GEO_OTH).append(_proj_ring(ring))
for f in json.load(open(D + 'shelves.geojson'))['features']:
    for ring in _rings(f): GEO_SHELF.append(_proj_ring(ring))

# ---------------------------------------------------------------- cámara
def cam_m(lon, lat, s):
    x, y = lonlat_to_m(lon, lat); return (x, y, s)
CAM_WORLD0 = (0, 0, 5.2)
CAM_WORLD1 = (0, 0, 6.1)
CAM_FULL = (10.0, -2.8, 15.6)
CAM_PEN = cam_m(-62, -69, 40)
CAM_EAST = cam_m(135, -73, 24)
CAM_POLE = (0, 0, 30)
CAM_MBL = cam_m(-120, -80, 26)
CAM_TOUR = (30.0, -1.5, 13.0)

CAMK = []  # (t0, dur, cam)
def camkey(t, cam, dur=1.05): CAMK.append((t, dur, cam))

def cam_at(t):
    cur = CAMK[0][2]
    for t0, dur, cam in CAMK:
        if t < t0: break
        k = ease((t - t0) / dur)
        if k >= 1: cur = cam; continue
        # interpolación en log del zoom + látigo
        x = lerp(cur[0], cam[0], k); y = lerp(cur[1], cam[1], k)
        s = math.exp(lerp(math.log(cur[2]), math.log(cam[2]), k))
        dist = math.hypot(cam[0] - cur[0], cam[1] - cur[1]) * min(cur[2], cam[2]) / W
        s /= 1 + 0.55 * math.log1p(dist) * math.sin(math.pi * k)
        cur = (x, y, s); break
    # empuje lento
    return cur

def push(t, cam):
    return cam

def to_scr(cam, mx, my):
    return ((mx - cam[0]) * cam[2] + W / 2, (my - cam[1]) * cam[2] + H / 2)

# ---------------------------------------------------------------- sectores
CLAIMS = {  # slot: (lon0, lon1)
    'NOR': (-20, 44.63), 'AUS1': (44.63, 136), 'FRA': (136, 142), 'AUS2': (142, 160),
    'NZL': (160, 210), 'GBR': (-80, -20), 'CHL': (-90, -53), 'ARG': (-74, -25), 'MBL': (210, 270),
}
COL = {'NOR': (196, 30, 58), 'AUS': (0, 150, 75), 'FRA': (40, 90, 200), 'NZL': (25, 25, 30),
       'GBR': (20, 45, 130), 'CHL': (220, 50, 40), 'ARG': (110, 175, 230), 'USA': (60, 59, 110), 'RUS': (0, 57, 166)}
SLOT_OWNER0 = {'NOR': 'NOR', 'AUS1': 'AUS', 'FRA': 'FRA', 'AUS2': 'AUS', 'NZL': 'NZL', 'GBR': 'GBR', 'CHL': 'CHL', 'ARG': 'ARG', 'MBL': None}
SLOT_SHOW = {}     # slot -> t de aparición
CONQ = []          # (t0, dur, slot, new_owner)
FLASH = []         # (t0, t1) parpadeo de solapes
FROST = []         # (t0, t1) escarcha
FREEZE_T = [1e9]   # congelación final

def slot_state(slot, t):
    own = SLOT_OWNER0[slot]; new = None; prog = 0
    for t0, dur, s, o in CONQ:
        if s != slot or t < t0: continue
        if t >= t0 + dur: own = o
        else: new = o; prog = (t - t0) / dur
    return own, new, prog

def norm_lon(a): return (a + 180) % 360 - 180

def draw_sectors(arr, land_a, cam, t):
    """colorea arr (H,W,3 float) con las porciones"""
    R30 = 30 * cam[2]
    cx, cy = to_scr(cam, 0, 0)
    x0 = int(max(0, cx - R30)); x1 = int(min(W, cx + R30 + 1)); y0 = int(max(0, cy - R30)); y1 = int(min(H, cy + R30 + 1))
    if x1 <= x0 or y1 <= y0: return
    yy, xx = np.mgrid[y0:y1, x0:x1]
    dx = (xx - cx) / cam[2]; dy = (yy - cy) / cam[2]
    rad = np.hypot(dx, dy); lon = np.degrees(np.arctan2(dx, -dy))
    inside = rad <= 30
    stripe = ((xx + yy) // 22).astype(int)
    la = land_a[y0:y1, x0:x1]
    sub = arr[y0:y1, x0:x1]
    members = []
    for slot, (a, b) in CLAIMS.items():
        if slot == 'MBL': continue
        ts = SLOT_SHOW.get(slot, 1e9)
        if t < ts: continue
        vis = ease((t - ts) / 0.5)
        a2, b2 = norm_lon(a), norm_lon(b)
        m = ((lon >= a2) & (lon < b2)) if a2 < b2 else ((lon >= a2) | (lon < b2))
        m &= inside
        own, new, prog = slot_state(slot, t)
        frac = ((lon - a2) % 360) / ((b2 - a2) % 360 or 360)
        members.append((slot, m, own, new, prog, frac, vis))
    # MBL (sin dueño) puede conquistarse al final
    own, new, prog = slot_state('MBL', t)
    a2, b2 = norm_lon(210), norm_lon(270)
    mbl = ((lon >= a2) & (lon < b2)) & inside
    if own or new:
        frac = ((lon - a2) % 360) / 60
        members.append(('MBL', mbl, own, new, prog, frac, 1.0))
    elif t >= SLOT_SHOW.get('MBL', 1e9):
        k = ease((t - SLOT_SHOW['MBL']) / 0.5)
        h = mbl & (stripe % 2 == 0) & (la > 0.5)
        sub[h] = sub[h] * (1 - 0.6 * k) + np.array((150, 160, 172)) * 0.6 * k
    if not members: return
    cnt = sum(m[1].astype(np.int16) for m in members)
    pick = np.where(cnt > 0, stripe % np.maximum(cnt, 1), 0)
    seen = np.zeros(cnt.shape, np.int16)
    fl = 0.0
    for f0, f1 in FLASH:
        if f0 <= t <= f1: fl = 0.5 + 0.5 * math.sin((t - f0) * 9)
    for slot, m, own, new, prog, frac, vis in members:
        sel = m & (seen == pick)
        seen += m.astype(np.int16)
        if not sel.any(): continue
        col = np.array(COL[own] if own else (150, 160, 172), float)
        cols = np.broadcast_to(col, sub[sel].shape).copy()
        if new:
            sw = frac[sel] < prog
            cols[sw] = COL[new]
        al = (0.22 + (0.66 if (new or own) == 'NZL' else 0.52) * la[sel]) * vis
        if fl and slot in ('ARG', 'CHL', 'GBR'):
            al = al * (0.75 + 0.45 * fl)
        sub[sel] = sub[sel] * (1 - al[:, None]) + cols * al[:, None]

# ---------------------------------------------------------------- fondo (mapa)
BG = None
def bg_grad():
    global BG
    if BG is None:
        yy, xx = np.mgrid[0:H, 0:W]
        r = np.hypot(xx - W / 2, yy - H / 2) / 1100
        BG = (np.array(OCEAN, float)[None, None] * (1.15 - 0.4 * np.clip(r, 0, 1))[..., None]).astype(np.float32)
    return BG

def poly_pts(ring, cam, S=2):
    x = (ring[:, 0] - cam[0]) * cam[2] + W / 2; y = (ring[:, 1] - cam[1]) * cam[2] + H / 2
    return list(zip((x * S).tolist(), (y * S).tolist()))

def render_map(t, cam):
    S = 2
    big = Image.new('L', (W * S, H * S), 0); bd = ImageDraw.Draw(big)
    oth = Image.new('L', (W * S, H * S), 0); od = ImageDraw.Draw(oth)
    lim = (W * S * 3)
    for ring in GEO_OTH:
        pts = poly_pts(ring, cam, S)
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
        if max(xs) < 0 or min(xs) > W * S or max(ys) < 0 or min(ys) > H * S: continue
        od.polygon(pts, fill=255)
    edg = Image.new('L', (W * S, H * S), 0); ed = ImageDraw.Draw(edg)
    for ring in GEO_ANT + GEO_SHELF:
        pts = poly_pts(ring, cam, S)
        bd.polygon(pts, fill=255)
    for ring in GEO_ANT:
        pts = poly_pts(ring, cam, S)
        ed.line(pts + [pts[0]], fill=255, width=5, joint='curve')
    land = np.asarray(big.reduce(2), np.float32) / 255.0
    othA = np.asarray(oth.reduce(2), np.float32) / 255.0
    arr = bg_grad().copy()
    # círculos de latitud
    gl = Image.new('L', (W, H), 0); gd = ImageDraw.Draw(gl)
    cx, cy = to_scr(cam, 0, 0)
    for colat in (10, 20, 30, 60, 90):
        r = colat * cam[2]
        gd.ellipse((cx - r, cy - r, cx + r, cy + r), outline=255, width=2)
    g = np.asarray(gl, np.float32)[..., None] / 255.0 * 0.22
    arr = arr * (1 - g) + np.array((90, 150, 170), np.float32) * g
    arr = arr * (1 - othA[..., None]) + np.array((96, 138, 96), np.float32) * othA[..., None]
    # hielo con un poco de relieve (sombra hacia el borde)
    ice = np.array((236, 244, 250), np.float32)
    arr = arr * (1 - land[..., None]) + ice * land[..., None]
    draw_sectors(arr, land, cam, t)
    # escarcha
    fk = 0.0
    for f0, f1 in FROST:
        if f0 <= t <= f1 + 0.6: fk = max(fk, ease((t - f0) / 0.5) * (1 - ease((t - f1) / 0.6)))
    if t >= FREEZE_T[0]: fk = max(fk, ease((t - FREEZE_T[0]) / 0.6))
    if fk > 0:
        gray = arr.mean(2, keepdims=True)
        arr = arr * (1 - 0.55 * fk) + (gray * 0.5 + np.array((200, 230, 250), np.float32) * 0.5) * 0.55 * fk
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    # bordes de sector
    for slot, (a, b) in CLAIMS.items():
        if t < SLOT_SHOW.get(slot, 1e9): continue
        for lon in (a, b):
            x, y = to_scr(cam, *lonlat_to_m(lon, -60))
            d.line([(cx, cy), (x, y)], fill=(255, 255, 255), width=3)
    # costa
    edge = edg.reduce(2)
    img.paste((255, 255, 255), mask=edge)
    if fk > 0: frost_cracks(img, fk)
    return img

def frost_cracks(img, k):
    rnd = random.Random(7)
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for i in range(26):
        x, y = rnd.uniform(0, W), rnd.uniform(0, H)
        for j in range(5):
            a = rnd.uniform(0, 2 * math.pi); L = rnd.uniform(40, 140)
            d.line([(x, y), (x + L * math.cos(a), y + L * math.sin(a))], fill=(255, 255, 255, int(110 * k)), width=2)
    # bordes helados
    v = Image.new('L', (W, H), 0); vd = ImageDraw.Draw(v)
    vd.rectangle((0, 0, W, H), outline=int(200 * k), width=60)
    v = v.filter(ImageFilter.GaussianBlur(40))
    lay.paste((220, 240, 255, 255), mask=v)
    img.paste(lay, (0, 0), lay)

# ---------------------------------------------------------------- dibujo UI
def shadow_rr(img, box, fill, r=18, border=WHITE, bw=4, off=7, alpha=1.0):
    x0, y0, x1, y1 = [int(v) for v in box]
    lay = Image.new('RGBA', (x1 - x0 + 2 * off + 20, y1 - y0 + 2 * off + 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rounded_rectangle((10 + off, 10 + off, 10 + off + x1 - x0, 10 + off + y1 - y0), r, fill=(0, 0, 0, int(90 * alpha)))
    d.rounded_rectangle((10, 10, 10 + x1 - x0, 10 + y1 - y0), r, fill=fill + (int(255 * alpha),),
                        outline=(border + (int(255 * alpha),)) if border else None, width=bw if border else 0)
    img.paste(lay, (x0 - 10, y0 - 10), lay)

def scaled(img, cx, cy, k, drawfn, w, h):
    """dibuja drawfn en una capa w×h y la pega escalada k centrada en cx,cy"""
    if k <= 0.02: return
    lay = Image.new('RGBA', (w, h), (0, 0, 0, 0)); drawfn(lay)
    if abs(k - 1) > 0.01:
        lay = lay.resize((max(1, int(w * k)), max(1, int(h * k))), Image.BILINEAR)
    img.paste(lay, (int(cx - lay.width / 2), int(cy - lay.height / 2)), lay)

def pop_k(t, t0, t1, din=0.4, dout=0.3):
    if t < t0 or t > t1 + dout: return 0
    if t < t0 + din: return back((t - t0) / din)
    if t > t1: return 1 - ease((t - t1) / dout)
    return 1

def text_box(text, sz, fill, tcol, pad=(28, 14), r=None, border=WHITE, bw=4, sub=None, subsz=None, subcol=None):
    f = font(sz); tw = f.getlength(text)
    sw = font(subsz).getlength(sub) if sub else 0
    w = int(max(tw, sw) + pad[0] * 2); h = int(sz * 1.15 + pad[1] * 2 + (subsz * 1.3 if sub else 0))
    def fn(lay):
        shadow_rr(lay, (10, 10, w + 10, h + 10), fill, r=r if r is not None else min(h // 2, 40), border=border, bw=bw)
        d = ImageDraw.Draw(lay)
        cy = 10 + pad[1] + sz * 0.6
        d.text((10 + w / 2, cy), text, font=f, fill=tcol, anchor='mm')
        if sub: d.text((10 + w / 2, cy + sz * 0.62 + subsz * 0.7), sub, font=font(subsz, 'SemiBold'), fill=subcol or tcol, anchor='mm')
    return fn, w + 40, h + 40

# ---------------------------------------------------------------- bolitas
FLAGS = {'ARG': 'ar', 'CHL': 'cl', 'GBR': 'gb', 'AUS': 'au', 'NZL': 'nz', 'FRA': 'fr', 'NOR': 'no', 'USA': 'us', 'RUS': 'ru'}
_flag = {}
def flag_img(iso):
    if iso not in _flag:
        if iso == 'ANT': _flag[iso] = ant_flag()
        else: _flag[iso] = Image.open(D + f'flags/{FLAGS[iso]}.png').convert('RGB')
    return _flag[iso]

def ant_flag():
    im = Image.new('RGB', (640, 480), (0, 114, 206)); d = ImageDraw.Draw(im)
    s = 7.2
    for ring in GEO_ANT + GEO_SHELF:
        pts = [(320 + x * s, 240 + y * s) for x, y in ring.tolist()]
        d.polygon(pts, fill=WHITE)
    return im

_ballc = {}
def ball_tex(iso, R):
    k = (iso, R)
    if k in _ballc: return _ballc[k]
    sz = 2 * R
    fl = flag_img(iso).resize((int(sz * 1.34), sz), Image.LANCZOS)
    ox = (fl.width - sz) // 2
    if iso == 'GBR' or iso == 'NZL' or iso == 'AUS': ox = int(fl.width * 0.08)
    fl = fl.crop((ox, 0, ox + sz, sz))
    a = np.asarray(fl).astype(np.float32)
    yy, xx = np.mgrid[0:sz, 0:sz]
    shade = 1.1 - 0.35 * np.clip(np.hypot(xx - sz * 0.35, yy - sz * 0.3) / sz, 0, 1)
    spec = np.clip(1 - np.hypot(xx - sz * 0.3, yy - sz * 0.25) / (sz * 0.22), 0, 1) ** 2 * 60
    tex = Image.fromarray(np.clip(a * shade[..., None] + spec[..., None], 0, 255).astype(np.uint8))
    m = Image.new('L', (sz * 4, sz * 4), 0); ImageDraw.Draw(m).ellipse((0, 0, sz * 4 - 1, sz * 4 - 1), fill=255)
    m = m.resize((sz, sz), Image.LANCZOS)
    _ballc[k] = (tex, m)
    if len(_ballc) > 400: _ballc.clear()
    return _ballc[k]

def draw_ball(img, x, y, R, iso, t, look=(0, 0), talk=0.0, mood='happy', iced=0.0, blink_off=0.0):
    R = int(R)
    if R < 6: return
    tex, m = ball_tex(iso, R)
    lay = Image.new('RGBA', (2 * R + 40, 2 * R + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    o = 20
    d.ellipse((o + R * 0.12, o + R * 0.16, o + 2 * R + R * 0.12, o + 2 * R + R * 0.16), fill=(0, 0, 0, 90))
    lay.paste(tex, (o, o), m)
    d = ImageDraw.Draw(lay)
    lw = max(2, int(R * 0.09))
    d.ellipse((o, o, o + 2 * R, o + 2 * R), outline=INK + (255,), width=lw)
    d.ellipse((o + lw, o + lw, o + 2 * R - lw, o + 2 * R - lw), outline=(255, 255, 255, 160), width=max(1, lw // 2))
    cx, cy = o + R, o + R
    er = R * 0.25
    blink = ((t + blink_off) % 3.7) < 0.12 and mood != 'shock'
    for sx in (-1, 1):
        ex, ey = cx + sx * R * 0.36, cy - R * 0.1
        if blink:
            d.line((ex - er, ey, ex + er, ey), fill=(0, 0, 0, 255), width=max(2, int(R * 0.06)))
        else:
            ey_r = er * (1.3 if mood == 'shock' else 1.12)
            d.ellipse((ex - er, ey - ey_r, ex + er, ey + ey_r), fill=WHITE + (255,), outline=(0, 0, 0, 255), width=max(2, int(R * 0.05)))
            pr = er * (0.38 if mood == 'shock' else 0.56)
            px, py = ex + look[0] * er * 0.42, ey + look[1] * er * 0.42
            d.ellipse((px - pr, py - pr, px + pr, py + pr), fill=(0, 0, 0, 255))
            hr = pr * 0.38
            d.ellipse((px - pr * 0.45 - hr, py - pr * 0.45 - hr, px - pr * 0.45 + hr, py - pr * 0.45 + hr), fill=WHITE + (255,))
        bw = max(2, int(R * 0.07))
        if mood == 'angry':
            d.line((ex - sx * er * 1.0, ey - er * 1.15, ex + sx * er * 0.9, ey - er * 1.7), fill=(0, 0, 0, 255), width=bw)
        elif mood == 'sad':
            d.line((ex - sx * er * 1.1, ey - er * 1.75, ex + sx * er * 0.9, ey - er * 1.05), fill=(0, 0, 0, 255), width=bw)
        # coloretes
        d.ellipse((ex - er * 0.9 + sx * R * 0.04, ey + er * 1.45, ex + er * 0.9 + sx * R * 0.04, ey + er * 2.05), fill=(255, 110, 130, 100))
    my = cy + R * 0.42; mw = R * 0.3
    if talk > 0.05:
        op = mw * (0.25 + 0.9 * clamp(talk))
        d.ellipse((cx - mw * 0.75, my - op * 0.45, cx + mw * 0.75, my + op * 0.75), fill=(90, 20, 30, 255), outline=(0, 0, 0, 255), width=max(2, int(R * 0.05)))
    elif mood == 'shock':
        d.ellipse((cx - mw * 0.4, my - mw * 0.35, cx + mw * 0.4, my + mw * 0.55), fill=(90, 20, 30, 255), outline=(0, 0, 0, 255), width=max(2, int(R * 0.05)))
    elif mood == 'sad':
        d.arc((cx - mw, my, cx + mw, my + mw * 1.4), 200, 340, fill=(0, 0, 0, 255), width=max(2, int(R * 0.06)))
    elif mood == 'angry':
        d.line((cx - mw * 0.7, my + mw * 0.2, cx + mw * 0.7, my + mw * 0.1), fill=(0, 0, 0, 255), width=max(2, int(R * 0.06)))
    else:
        d.arc((cx - mw, my - mw, cx + mw, my + mw * 0.6), 20, 160, fill=(0, 0, 0, 255), width=max(2, int(R * 0.06)))
    if iced > 0:
        ice = Image.new('RGBA', lay.size, (0, 0, 0, 0)); idd = ImageDraw.Draw(ice)
        a = int(255 * clamp(iced))
        pad = R * 0.28
        idd.rounded_rectangle((o - pad, o - pad, o + 2 * R + pad, o + 2 * R + pad), int(R * 0.35), fill=(190, 230, 255, int(a * 0.55)), outline=(255, 255, 255, a), width=max(2, int(R * 0.06)))
        idd.line((o - pad * 0.3, o + R * 0.2, o + R * 0.5, o - pad * 0.3), fill=(255, 255, 255, int(a * 0.8)), width=max(2, int(R * 0.08)))
        idd.line((o + R * 0.1, o + R * 0.75, o + R * 0.9, o - pad * 0.1), fill=(255, 255, 255, int(a * 0.5)), width=max(2, int(R * 0.05)))
        big = Image.new('RGBA', (lay.width + int(2 * pad) + 4, lay.height + int(2 * pad) + 4), (0, 0, 0, 0))
        big.paste(lay, (int(pad) + 2, int(pad) + 2), lay); ice2 = Image.new('RGBA', big.size, (0, 0, 0, 0)); ice2.paste(ice, (int(pad) + 2, int(pad) + 2), ice)
        lay = Image.alpha_composite(big, ice2)
    img.paste(lay, (int(x - lay.width / 2), int(y - lay.height / 2)), lay)

# ---------------------------------------------------------------- personajes y escenas
# disposición: lista de (t, {iso: (modo, a, b, R)})  modo 'm' = lon/lat en el mapa, 's' = pantalla
LAY = []
def layout(t, spec): LAY.append((t, spec))
MOOD = []  # (t, iso, mood)
def mood(t, iso, m): MOOD.append((t, iso, m))
BUBBLE_SIDE = {}

HOME = {'NOR': (12, -76), 'AUS': (95, -74), 'FRA': (139, -69.5), 'NZL': (175, -83), 'GBR': (-40, -80),
        'ARG': (-55, -70.5), 'CHL': (-86, -76), 'USA': (200, -52), 'RUS': (60, -50), 'ANT': (0, -90)}
SEVEN = ['GBR', 'NZL', 'FRA', 'AUS', 'NOR', 'CHL', 'ARG']

def spec_pos(sp, cam):
    mode, a, b, R = sp
    if mode == 'm':
        x, y = to_scr(cam, *lonlat_to_m(a, b)); return x, y, R
    return a, b, R

def balls_at(t, cam):
    """{iso: (x, y, R)} interpolando entre disposiciones (0,6 s)"""
    prev = {}; cur = {}; t0 = -1
    for tt, spec in LAY:
        if t < tt: break
        prev, cur, t0 = cur, spec, tt
    k = back((t - t0) / 0.6) if t0 >= 0 else 1
    k2 = ease((t - t0) / 0.6)
    out = {}
    for iso in set(prev) | set(cur):
        if iso in cur and iso in prev:
            x0, y0, r0 = spec_pos(prev[iso], cam); x1, y1, r1 = spec_pos(cur[iso], cam)
            out[iso] = (lerp(x0, x1, k2), lerp(y0, y1, k2), lerp(r0, r1, k2))
        elif iso in cur:
            x1, y1, r1 = spec_pos(cur[iso], cam); out[iso] = (x1, y1, r1 * k)
        else:
            x0, y0, r0 = spec_pos(prev[iso], cam); out[iso] = (x0, y0, r0 * (1 - k2))
    return out

def mood_at(iso, t):
    m = 'happy'
    for tt, i, mm in MOOD:
        if tt > t: break
        if i == iso: m = mm
    return m

# elementos (paneles, píldoras…) -> lista de dicts
EL = []
def el(kind, t0, t1, **kw):
    e = dict(kind=kind, t0=t0, t1=t1, **kw); EL.append(e); return e
POPS = []

# ---------------------------------------------------------------- guion visual
def build():
    camkey(0, CAM_WORLD0, 0.01)
    camkey(0.02, CAM_WORLD1, T(4) - 0.1)
    # --- GANCHO
    el('title', T(1), T(4) - 0.2, l1='¿DE QUIÉN ES', l2='LA ANTÁRTIDA?', t_l1=KW(1, 'continente') - 0.3, t_l2=KW(1, 'nadie') - 0.2, t_small=T(2))
    t2 = KW(2, 'siete')
    ring = {}
    for i, iso in enumerate(SEVEN):
        a, b = CLAIMS[{'AUS': 'AUS1'}.get(iso, iso)]
        lon = (a + b) / 2 if iso != 'AUS' else 90
        ring[iso] = ('m', lon, -50, 40)
    layout(t2, ring)
    ring2 = dict(ring)
    ring2.update({'ARG': ('m', -48, -60, 44), 'CHL': ('m', -75, -62, 44), 'GBR': ('m', -60, -55, 44)})
    tm = KW(2, 'mismo')
    layout(tm - 0.2, ring2)
    for i in ('ARG', 'CHL', 'GBR'): mood(tm, i, 'angry')
    el('pill', tm, T(3) - 0.2, text='3 PAÍSES · EL MISMO TROZO')
    FLASH.append((tm, E(2) + 0.3)); SLOT_SHOW.update({'ARG': tm - 0.1, 'CHL': tm - 0.1, 'GBR': tm - 0.1})
    el('big', KW(3, 'dos'), T(4) - 0.2, text='2048', sub='MARCADO EN ROJO', x=1480, y=540, col=RED)
    el('pill', KW(4, 'siete'), E(4), text='7 PAÍSES · 1 GANADOR')
    layout(KW(4, 'empezamos'), {})
    for i in ('ARG', 'CHL', 'GBR'): mood(KW(4, 'empezamos'), i, 'happy')
    # vuelve a ocultar las porciones: las pintamos en la línea 9
    for s in ('ARG', 'CHL', 'GBR'): SLOT_SHOW[s] = tm - 0.1
    HIDE_AGAIN.append((E(4), KW(9, 'reino')))

    # --- PARTE 1: ¿POR QUÉ NO ES DE NADIE?
    camkey(T(5) - 1.25, CAM_FULL, 1.6)
    el('badge', T(5) - 0.6, T(20) - 1.0, text='¿POR QUÉ NO ES DE NADIE?')
    el('pill', KW(5, 'catorce'), KW(5, 'noventa') - 0.3, text='14 MILLONES DE KM²')
    el('pill', KW(5, 'noventa'), E(5) + 0.3, text='EL 98 % ES HIELO')
    el('big', KW(6, 'mil'), E(6) + 0.2, text='1820', sub='LA PRIMERA VEZ QUE ALGUIEN LA VE', x=1560, y=500)
    layout(KW(6, 'ruso'), {'RUS': ('m', -40, -57, 40)})
    layout(KW(6, 'británico'), {'RUS': ('m', -40, -57, 40), 'GBR': ('m', -62, -57, 40)})
    layout(KW(6, 'estadounidense'), {'RUS': ('m', -40, -57, 40), 'GBR': ('m', -62, -57, 40), 'USA': ('m', -82, -58, 40)})
    for i in ('RUS', 'GBR', 'USA'): mood(KW(6, 'ruso'), i, 'shock')
    for i in ('RUS', 'GBR', 'USA'): mood(T(7), i, 'happy')
    layout(T(7), {'NOR': ('m', 0, -66, 48)})
    layout(T(7) + 0.7, {'NOR': ('m', 0, -66, 48), 'GBR': ('m', 175, -70, 40)})
    layout(KW(7, 'polo') - 0.6, {'NOR': ('m', 0, -86, 52), 'GBR': ('m', 175, -76, 40)})
    layout(E(7) - 0.7, {'NOR': ('m', 0, -86, 52), 'GBR': ('m', 175, -85, 40)})
    el('race', T(7) + 0.3, E(7) + 0.4, tpole=KW(7, 'polo'), tscott=E(7))
    el('big', KW(7, 'mil'), E(7) + 0.2, text='1911', sub='AMUNDSEN LLEGA AL POLO SUR', x=1560, y=500)
    el('pill', KW(7, 'treinta'), E(7) + 0.4, text='34 DÍAS ANTES QUE SCOTT')
    mood(KW(7, 'treinta'), 'GBR', 'sad')
    layout(E(7) + 0.4, {})
    mood(E(7) + 0.5, 'GBR', 'happy')
    # la tarta
    for slot, word in (('GBR', 'reino'), ('NZL', 'nueva'), ('FRA', 'francia'), ('AUS1', 'australia'), ('AUS2', 'australia'),
                       ('NOR', 'noruega'), ('CHL', 'chile'), ('ARG', 'argentina')):
        tt = KW(9, word); SLOT_SHOW[slot] = tt
        if slot != 'AUS2': POPS.append(tt)
    nm = {'GBR': 'REINO UNIDO · 1908', 'NZL': 'NUEVA ZELANDA', 'FRA': 'FRANCIA', 'AUS1': 'AUSTRALIA', 'NOR': 'NORUEGA', 'CHL': 'CHILE', 'ARG': 'ARGENTINA'}
    lab = {'GBR': (-38, -64), 'NZL': (185, -70), 'FRA': (139, -64), 'AUS1': (95, -66), 'NOR': (12, -66), 'CHL': (-85, -66), 'ARG': (-52, -64)}
    for slot, text in nm.items():
        tt = SLOT_SHOW[slot]
        el('mtag', tt, E(9) + 0.6, text=text, lon=lab[slot][0], lat=lab[slot][1])
    el('pill', KW(8, 'tarta') - 0.2, KW(9, 'reino') - 0.1, text='¡A REPARTIR LA TARTA!')
    # península
    camkey(KW(10, 'península') - 0.45, CAM_PEN, 1.2)
    layout(KW(10, 'argentina'), {'ARG': ('m', -48, -66, 56), 'CHL': ('m', -78, -68, 56), 'GBR': ('m', -62, -72, 56)})
    for i in ('ARG', 'CHL', 'GBR'): mood(KW(10, 'argentina'), i, 'angry')
    FLASH.append((KW(10, 'argentina'), E(10) + 0.3))
    el('pill', KW(10, 'tres'), E(10) + 0.3, text='¡3 PAÍSES RECLAMAN LO MISMO!')
    camkey(T(11) - 0.5, CAM_FULL, 1.3)
    layout(T(11) - 0.3, {})
    for i in ('ARG', 'CHL', 'GBR'): mood(T(11), i, 'happy')
    layout(KW(11, 'estados'), {'USA': ('m', 166, -77.8, 46)})
    layout(KW(11, 'unión'), {'USA': ('m', 166, -77.8, 46), 'RUS': ('m', 106, -78.5, 46)})
    el('pill', KW(11, 'bases'), E(11) + 0.3, text='BASES, AVIONES… Y GANAS DE QUEDARSE')
    layout(T(12), {})
    el('big', KW(12, 'mil'), KW(12, 'tratado') - 0.2, text='1959', sub='WASHINGTON · 12 PAÍSES', x=1560, y=480)
    el('treaty', KW(12, 'tratado'), E(15) + 0.8, rows=[(KW(13, 'uno'), '1', 'SOLO PAZ Y CIENCIA'), (KW(14, 'dos'), '2', 'INVESTIGAR DONDE SEA'),
                                                      (KW(15, 'tres'), '3', 'RECLAMACIONES CONGELADAS')])
    FROST.append((KW(15, 'congeladas'), E(15) + 0.6)); POPS.append(KW(15, 'congeladas'))
    el('pill', KW(16, 'cincuenta'), KW(16, 'mil') - 0.3, text='HOY: 58 PAÍSES')
    el('pill', KW(16, 'mil'), E(16) + 0.3, text='1991 · PROHIBIDO SACAR PETRÓLEO Y MINERALES')
    el('big', T(17), E(17) + 0.2, text='2048', sub='¿CADUCA EL TRATADO?', x=1560, y=480, col=RED, sub2=('NO CADUCA NUNCA', KW(17, 'nunca')))
    el('pill', KW(17, 'revise'), E(17) + 0.3, text='2048: SE PODRÁ REVISAR LA MINERÍA')
    camkey(KW(18, 'marie') - 0.45, CAM_MBL, 1.2)
    SLOT_SHOW['MBL'] = KW(18, 'marie')
    el('mtag', KW(18, 'marie'), E(18) + 0.4, text='TIERRA DE MARIE BYRD · SIN DUEÑO', lon=-120, lat=-80)
    el('pill', KW(18, 'territorio'), E(18) + 0.3, text='EL MAYOR TERRITORIO SIN DUEÑO DEL PLANETA')
    camkey(T(19) - 0.4, CAM_FULL, 1.2)
    el('pill', KW(19, 'fuera'), E(19) + 0.2, text='¿Y SI LO FUERA?')

    # --- PARTE 2: LOS 7 ASPIRANTES
    el('badge', T(20) - 1.0, T(37) - 1.0, text='LOS 7 ASPIRANTES')
    intro = [('GBR', 20, 'reino', 'TERRITORIO ANTÁRTICO BRITÁNICO · 1908'), ('NZL', 22, 'nueva', 'DEPENDENCIA DE ROSS · 1923'),
             ('FRA', 24, 'francia', 'TIERRA ADELIA · 1924'), ('AUS', 26, 'australia', 'EL TROZO MÁS GRANDE · 42 %'),
             ('NOR', 28, 'noruega', 'TIERRA DE LA REINA MAUD · 1939'), ('CHL', 30, 'chile', 'TERRITORIO CHILENO ANTÁRTICO · 1940'),
             ('ARG', 32, 'argentina', 'ANTÁRTIDA ARGENTINA · AÑOS 40')]
    shown = {}
    nxt = [T(n) for _, n, _, _ in intro[1:]] + [T(34)]
    for (iso, n, w, sub), tn in zip(intro, nxt):
        tt = KW(n, w)
        lon, lat = HOME[iso]
        camkey(tt - 0.75, cam_m(lon, lat + 4, 26), 1.05)
        shown = {k: ('m', HOME[k][0], HOME[k][1], 44 if k != 'FRA' else 34) for k in shown}
        shown[iso] = ('m', lon, lat, 70)
        layout(tt, dict(shown))
        el('card', tt, tn - 0.3, iso=iso, name={'GBR': 'REINO UNIDO', 'NZL': 'NUEVA ZELANDA', 'FRA': 'FRANCIA', 'AUS': 'AUSTRALIA', 'NOR': 'NORUEGA', 'CHL': 'CHILE', 'ARG': 'ARGENTINA'}[iso], sub=sub)
    camkey(T(34) - 0.6, CAM_FULL, 1.2)
    base7 = {k: ('m', HOME[k][0], HOME[k][1], 44 if k != 'FRA' else 34) for k in SEVEN}
    b = dict(base7); b['USA'] = ('s', 1700, 330, 70); layout(KW(34, 'estados'), dict(b))
    b['RUS'] = ('s', 1700, 760, 70); layout(KW(34, 'rusia'), dict(b))
    el('pill', KW(34, 'guardan'), E(36) + 0.3, text='NO RECLAMAN… PERO SE GUARDAN EL DERECHO')
    for i in ('USA', 'RUS'): mood(T(35), i, 'angry')

    # --- PARTE 3: ¡A DISCUTIR!
    el('badge', T(37) - 1.0, T(52) - 1.0, text='¡A DISCUTIR!')
    layout(T(37) - 0.8, dict(base7))
    camkey(KW(37, 'península') - 0.6, CAM_PEN, 1.2)
    b = dict(base7); b.update({'ARG': ('s', 470, 560, 100), 'GBR': ('s', 1450, 540, 100), 'CHL': ('s', 960, 780, 100)})
    layout(T(38) - 0.5, b)
    for i in ('ARG', 'CHL', 'GBR'): mood(T(38), i, 'angry')
    mood(T(42), 'GBR', 'happy')
    camkey(T(43) - 0.3, CAM_EAST, 1.3)
    b = dict(base7); b.update({'AUS': ('s', 560, 600, 115), 'FRA': ('s', 1010, 640, 72), 'NZL': ('s', 1480, 640, 95)})
    layout(T(44) - 0.5, b)
    mood(T(44), 'FRA', 'angry'); mood(T(44), 'ARG', 'happy'); mood(T(44), 'CHL', 'happy')
    camkey(T(47) - 0.5, CAM_POLE, 1.2)
    b = dict(base7); b.update({'USA': ('s', 960, 600, 100)}); layout(T(47) - 0.2, dict(b))
    b['RUS'] = ('s', 520, 560, 90); layout(T(49) - 0.2, dict(b))
    b['GBR'] = ('s', 1400, 560, 90); layout(T(50) - 0.2, dict(b))
    mood(T(50), 'GBR', 'angry'); mood(T(49), 'RUS', 'happy')
    camkey(T(51) - 0.3, CAM_FULL, 1.2)
    layout(T(51), dict(base7))
    for i in SEVEN + ['USA', 'RUS']: mood(T(51), i, 'happy')

    # --- PARTE 4: EL TORNEO
    el('badge', T(52) - 1.0, T(61) - 0.4, text='EL GRAN TORNEO DE LA ANTÁRTIDA')
    camkey(T(52) - 0.8, CAM_TOUR, 1.3)
    tour_layout(T(52) - 0.6, set())
    el('bracket', T(52), 1e9)
    el('rules', KW(53, 'duelos'), E(53) + 0.4)
    camkey(KW(54, 'marie') - 0.4, CAM_TOUR, 0.1)
    FLASH_MBL.append((KW(54, 'marie'), E(57)))
    b = tour_dict(set()); b['USA'] = ('s', 300, 820, 70); layout(T(55) - 0.1, dict(b))
    b['RUS'] = ('s', 470, 880, 70); layout(T(56) - 0.1, dict(b))
    mood(T(56), 'USA', 'angry'); mood(T(55), 'RUS', 'angry')
    b2 = dict(b); b2['USA'] = ('s', 300, -200, 70); b2['RUS'] = ('s', 470, -200, 70)
    layout(KW(57, 'fuera'), b2)
    mood(KW(57, 'fuera'), 'USA', 'shock'); mood(KW(57, 'fuera'), 'RUS', 'shock')
    b3 = dict(b2); b3['USA'] = ('s', 380, 860, 64); layout(T(58) - 0.2, b3)
    mood(T(58), 'USA', 'sad')
    layout(E(58) + 0.2, tour_dict(set()))
    BR_EVENTS.append((KW(59, 'australia'), 'AUSBYE'))
    el('pill', KW(59, 'australia'), E(60) + 0.3, text='AUSTRALIA, DIRECTA A SEMIFINALES')
    mood(T(60), 'AUS', 'happy')
    out = set()
    duels = [
        dict(a='ARG', b='GBR', first=61, ql=62, q='¿QUIÉN VIVE ALLÍ DESDE HACE MÁS TIEMPO?', seg=0, win='ARG', lose='GBR', gana=67, last=68, slots=['GBR'],
             stats=[(63, 'GBR', '1908'), (KW(64, 'orcadas'), 'ARG', 'BASE ORCADAS · 1904'), (KW(64, 'antigua'), 'ARG', 'LA BASE MÁS ANTIGUA'), (KW(66, 'cinco'), 'ARG', '5.000 PESOS')],
             br='QF1'),
        dict(a='CHL', b='NOR', first=69, ql=70, q='¿QUIÉN LLEGÓ PRIMERO AL POLO SUR?', seg=1, win='NOR', lose='CHL', gana=73, last=74, slots=['CHL'],
             stats=[(KW(72, 'amundsen'), 'NOR', 'AMUNDSEN · 14/12/1911')], br='QF2'),
        dict(a='FRA', b='NZL', first=75, ql=76, q='¿QUIÉN HA DEJADO MÁS HUELLA?', seg=2, win='FRA', lose='NZL', gana=80, last=81, slots=['NZL'],
             stats=[(KW(77, 'tractor'), 'NZL', 'HILLARY · EN TRACTOR · 1958'), (KW(78, 'pingüino'), 'FRA', 'PINGÜINO DE ADELIA')], br='QF3', penguin=KW(78, 'pingüino')),
        dict(a='ARG', b='NOR', first=82, ql=83, q='¿QUIÉN HA TENIDO BEBÉS ALLÍ?', seg=3, win='ARG', lose='NOR', gana=87, last=87, slots=['NOR', 'CHL'],
             stats=[(KW(85, 'emilio'), 'ARG', 'EMILIO PALMA · 1978'), (KW(85, 'siete'), 'ARG', '8 BEBÉS EN LA BASE ESPERANZA'), (T(84) + 0.3, 'NOR', '0 BEBÉS')], br='SF1',
             shout=[86]),
        dict(a='AUS', b='FRA', first=88, ql=89, q='¿QUIÉN TIENE EL TROZO MÁS GRANDE?', seg=4, win='AUS', lose='FRA', gana=92, last=92, slots=['FRA', 'NZL'],
             stats=[(KW(91, 'seis'), 'AUS', '5,9 MILLONES DE KM²'), (KW(91, 'seis') + 0.2, 'FRA', '351.000 KM²')], br='SF2'),
    ]
    for dd in duels:
        duel(dd, out)
        out.add(dd['lose'])
    # final
    final(out)
    twist()

HIDE_AGAIN = []
FLASH_MBL = []
BR_EVENTS = []   # (t, evento)
DUELS = []       # periodos en modo duelo: (t_in, t_out)
BENCH = []       # (t, iso) entra a la grada
SHOUT = []       # (t0, t1, iso)

def tour_dict(out, extra=None):
    b = {}
    for k in SEVEN:
        if k in out: continue
        b[k] = ('m', HOME[k][0], HOME[k][1], 40 if k != 'FRA' else 32)
    return b

def tour_layout(t, out): layout(t, tour_dict(out))

def duel(dd, out):
    a, b = dd['a'], dd['b']
    tin = T(dd['first']) - 0.35
    tout = E(dd['last']) + 0.25
    DUELS.append((tin, tout))
    L = tour_dict(out)
    L[a] = ('s', 380, 600, 140); L[b] = ('s', 1540, 600, 140)
    layout(tin, L)
    for i in (a, b): mood(tin, i, 'angry')
    spin0 = KW(dd['first'], 'ruleta') if 'ruleta' in LN[dd['first']]['say'].lower() else T(dd['first']) + 1.0
    spin1 = E(dd['first']) + 1.7
    el('wheel', tin, tout, spin0=spin0, spin1=spin1, seg=dd['seg'])
    el('vs', tin, spin0 + 0.2)
    el('badge', spin1 + 0.05, tout - 0.1, text=dd['q'], small=True)
    POPS.append(spin1 + 0.05)
    # estadísticas bajo cada bola (la última de cada lado sustituye a la anterior)
    st = sorted(dd['stats'], key=lambda s: (s[0] if isinstance(s[0], float) else T(s[0])))
    for side in (a, b):
        mine = [(s[0] if isinstance(s[0], float) else T(s[0]) + 0.3, s[2]) for s in st if s[1] == side]
        for i, (tt, txt) in enumerate(mine):
            t1 = mine[i + 1][0] - 0.25 if i + 1 < len(mine) else tout - 0.1
            el('stat', tt, t1, iso=side, text=txt, x=380 if side == a else 1540)
    if dd.get('penguin'): el('penguin', dd['penguin'], tout - 0.1, x=1150, y=640)
    tg = KW(dd['gana'], 'gana')
    mood(tg, dd['win'], 'happy'); mood(tg, dd['lose'], 'sad')
    el('banner', tg, tout - 0.1, text=f"¡GANA {NAME[dd['win']]}!")
    for s in dd.get('shout', []):
        SHOUT.append((T(s) - 0.15, E(s) + 0.25, 'CHL'))
    # vuelta al mapa: conquista + cuadro
    L2 = tour_dict(out | {dd['lose']})
    layout(tout, L2)
    mood(tout + 0.2, dd['win'], 'happy')
    for sl in dd['slots']:
        for s in ([sl] if sl != 'AUS' else ['AUS1', 'AUS2']):
            CONQ.append((tout + 0.35, 1.2, s, dd['win']))
    # los trozos que ya tenía el perdedor también pasan al ganador
    BR_EVENTS.append((tout + 0.3, dd['br']))
    BENCH.append((tout, dd['lose']))
    POPS.append(tout + 0.35)

NAME = {'ARG': 'ARGENTINA', 'GBR': 'REINO UNIDO', 'CHL': 'CHILE', 'NOR': 'NORUEGA', 'FRA': 'FRANCIA', 'NZL': 'NUEVA ZELANDA', 'AUS': 'AUSTRALIA', 'USA': 'EE. UU.', 'RUS': 'RUSIA'}

def final(out):
    a, b = 'ARG', 'AUS'
    tin = T(93) - 0.35; tout = KW(104, 'queda') - 0.1
    DUELS.append((tin, tout))
    L = tour_dict(out); L[a] = ('s', 380, 600, 140); L[b] = ('s', 1540, 600, 140)
    layout(tin, L)
    el('badge', tin, T(94) - 0.1, text='LA GRAN FINAL', small=False)
    el('badge', T(94), T(99) - 0.1, text='RONDA 1: ¿QUIÉN ESTÁ MÁS CERCA?', small=True)
    el('badge', T(99), T(101) - 0.1, text='RONDA 2: ¿QUIÉN TIENE MÁS TERRENO?', small=True)
    el('badge', T(101), tout, text='RONDA 3: ¿QUIÉN TIENE MÁS BASES?', small=True)
    el('score', KW(93, 'mejor'), tout, pts=[(KW(97, 'punto'), 1, 0), (KW(99, 'punto'), 1, 1), (KW(104, 'trece') + 0.6, 2, 1)])
    el('stat', T(95) + 0.3, T(99) - 0.1, iso=a, text='USHUAIA: 1.000 KM', x=380)
    el('stat', T(96) + 0.3, T(99) - 0.1, iso=b, text='TASMANIA: 2.500 KM', x=1540)
    el('stat', KW(99, 'arrasa'), T(101) - 0.1, iso=b, text='+6 MILLONES DE KM²', x=1540)
    el('stat', T(102) + 0.3, tout, iso=b, text='3 BASES TODO EL AÑO', x=1540)
    el('stat', T(103) + 0.3, tout, iso=a, text='13 BASES (6 + 7 DE VERANO)', x=380)
    for i in (a, b): mood(tin, i, 'angry')
    mood(KW(96, 'bueno'), b, 'sad'); mood(KW(97, 'punto'), a, 'happy')
    mood(KW(99, 'punto'), b, 'happy'); mood(KW(99, 'punto'), a, 'angry')
    SHOUT.append((T(98) - 0.15, E(98) + 0.25, 'CHL'))
    mood(KW(104, 'trece'), b, 'sad'); mood(KW(104, 'trece'), a, 'happy')
    el('banner', KW(104, 'argentina'), tout, text='¡ARGENTINA GANA EL TORNEO!')
    # se queda con todo
    for s in ('NOR', 'AUS1', 'FRA', 'AUS2', 'NZL', 'GBR', 'CHL', 'MBL'):
        CONQ.append((tout + 0.2, 1.6, s, 'ARG'))
    BR_EVENTS.append((tout + 0.2, 'FINAL'))
    BENCH.append((tout, 'AUS'))
    L2 = {'ARG': ('m', 0, -90, 130)}
    layout(tout, L2)
    el('confetti', tout + 0.2, T(106) + 0.5)
    el('pill', tout + 0.6, E(105) + 0.3, text='¡TODA LA ANTÁRTIDA PARA ARGENTINA!')
    POPS.append(tout + 0.2)

def twist():
    t0 = T(106) - 0.4
    BR_EVENTS.append((t0, 'HIDE'))
    camkey(t0, CAM_FULL, 1.4)
    L = {k: ('m', HOME[k][0], HOME[k][1], 44 if k != 'FRA' else 34) for k in SEVEN}
    L['ARG'] = ('m', 0, -90, 95)
    layout(t0, dict(L))
    for k in SEVEN: mood(t0, k, 'sad')
    mood(t0, 'ARG', 'happy')
    BENCH.append((t0, 'CLEAR'))
    el('argflag', KW(106, 'clavar'), 1e9)
    L['ANT'] = ('s', 1560, 560, 170)
    layout(T(107) - 0.25, dict(L))
    for k in SEVEN: mood(T(107), k, 'shock')
    mood(T(107), 'ANT', 'angry')
    el('mtagS', T(108) - 0.1, E(108) + 0.6, text='LA PROPIA ANTÁRTIDA', x=1560, y=330)
    tf = KW(109, 'congeladas')
    FREEZE_T[0] = tf; POPS.append(tf)
    el('pill', tf, E(110) + 0.3, text='ARTÍCULO 4: RECLAMACIONES CONGELADAS')
    mood(T(110), 'ANT', 'happy')
    camkey(T(111) - 0.2, (12.0, -2.8, 12.5), E(112) - T(111))
    el('cta', KW(112, 'quién') - 0.2, 1e9)

# ---------------------------------------------------------------- componer un fotograma
def iso_talking(t):
    l = speaker_at(t)
    if l and l['sp'] != 'N': return l['sp'], l
    return None, l

def in_duel(t):
    k = 0.0
    for a, b in DUELS:
        if a - 0.01 <= t <= b + 0.5:
            k = max(k, ease((t - a) / 0.45) * (1 - ease((t - b) / 0.45)))
    return k

def bench_list(t):
    lst = []
    for tt, iso in BENCH:
        if tt > t: break
        if iso == 'CLEAR': lst = []; continue
        lst.append((tt, iso))
    return lst

def frame(t):
    cam = cam_at(t)
    img = render_map(t, cam)
    d = ImageDraw.Draw(img)
    dk = in_duel(t)
    if dk > 0:
        ov = Image.new('RGBA', (W, H), (8, 12, 20, int(165 * dk))); img.paste(ov, (0, 0), ov)
    snow(img, t)
    # elementos de fondo
    for e in EL:
        if e['kind'] in ('mtag',) and e['t0'] - 0.01 <= t <= e['t1'] + 0.4 and dk < 0.5:
            k = pop_k(t, e['t0'], e['t1'])
            x, y = to_scr(cam, *lonlat_to_m(e['lon'], e['lat']))
            fn, w, h = text_box(e['text'], 24, DARK, WHITE, pad=(16, 8), bw=3)
            scaled(img, x, y, k, fn, w, h)
    for e in EL:
        if e['kind'] == 'race' and e['t0'] <= t <= e['t1'] + 0.3:
            race(img, t, e, cam)
        if e['kind'] == 'bracket' and t >= e['t0']:
            bracket(img, t, 1 - dk)
        if e['kind'] == 'wheel' and e['t0'] <= t <= e['t1'] + 0.4:
            wheel(img, t, e)
        if e['kind'] == 'vs' and e['t0'] <= t <= e['t1'] + 0.3:
            k = pop_k(t, e['t0'], e['t1'])
            fn, w, h = text_box('VS', 90, YEL, INK, pad=(30, 6), r=30)
            scaled(img, 960, 430, k, fn, w, h)
        if e['kind'] == 'score' and e['t0'] <= t <= e['t1'] + 0.3:
            score(img, t, e)
        if e['kind'] == 'argflag' and t >= e['t0']:
            argflag(img, t, e, cam)
    # bolitas
    pos = balls_at(t, cam)
    talker, line = iso_talking(t)
    tpos = pos.get(talker) if talker else None
    bench = bench_list(t)
    bset = {iso for _, iso in bench}
    shout_iso = [s for s in SHOUT if s[0] <= t <= s[1]]
    for iso, (x, y, R) in sorted(pos.items(), key=lambda kv: kv[1][2]):
        if iso in bset or R < 4: continue
        if dk > 0.5 and R < 60:  # en el duelo solo se ven los duelistas
            continue
        look = (0, 0)
        if tpos and iso != talker:
            dx, dy = tpos[0] - x, tpos[1] - y; n = math.hypot(dx, dy) or 1; look = (dx / n, dy / n)
        elif iso == talker:
            look = (0.2 * math.sin(t * 1.3), 0.15)
        talk = env_at(t) if iso == talker else 0
        iced = ease((t - FREEZE_T[0]) / 0.5) if (t >= FREEZE_T[0] and iso != 'ANT') else 0
        draw_ball(img, x, y, R, iso, t, look=look, talk=talk, mood=mood_at(iso, t), iced=iced, blink_off=hash(iso) % 37 / 10)
    # grada
    if bench:
        draw_bench(img, t, bench, talker)
    # elementos de primer plano
    for e in EL:
        k = e['kind']
        if not (e['t0'] - 0.01 <= t <= e['t1'] + 0.5): continue
        if k == 'title': title(img, t, e)
        elif k == 'badge': badge(img, t, e)
        elif k == 'pill':
            kk = pop_k(t, e['t0'], e['t1'])
            fn, w, h = text_box(e['text'], 32, YEL, INK, pad=(30, 9), bw=4)
            scaled(img, 960, 914 if dk < 0.5 else 960, kk, fn, w, h)
        elif k == 'big': bigcard(img, t, e)
        elif k == 'treaty': treaty(img, t, e)
        elif k == 'card': card(img, t, e)
        elif k == 'stat':
            kk = pop_k(t, e['t0'], e['t1'])
            fn, w, h = text_box(e['text'], 30, CREAM, INK, pad=(22, 8), bw=4, border=INK)
            scaled(img, e['x'], 805, kk, fn, w, h)
        elif k == 'banner':
            kk = pop_k(t, e['t0'], e['t1'], 0.45)
            fn, w, h = text_box(e['text'], 64, YEL, INK, pad=(40, 12), bw=5)
            scaled(img, 960, 930, kk, fn, w, h)
        elif k == 'penguin': penguin(img, t, e)
        elif k == 'rules': rules(img, t, e)
        elif k == 'confetti': confetti(img, t, e)
        elif k == 'mtagS':
            kk = pop_k(t, e['t0'], e['t1'])
            fn, w, h = text_box(e['text'], 30, DARK, WHITE, pad=(18, 8), bw=3)
            scaled(img, e['x'], e['y'], kk, fn, w, h)
        elif k == 'cta': cta(img, t, e)
    # bocadillo
    if talker and line:
        if talker in pos or talker in bset:
            bx, by, bR = pos.get(talker, (0, 0, 0))
            for s0, s1, iso in shout_iso:
                if iso == talker: bx, by, bR = bench_pos(t, talker, bench)
            if bR > 8: bubble(img, t, line, bx, by, bR)
    return img

def snow(img, t):
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    rnd = random.Random(3)
    for i in range(70):
        x0 = rnd.uniform(0, W); sp = rnd.uniform(25, 60); ph = rnd.uniform(0, H); r = rnd.uniform(1.5, 3.5)
        y = (ph + t * sp) % (H + 20) - 10; x = x0 + 18 * math.sin(t * 0.7 + i)
        d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, 120))
    img.paste(lay, (0, 0), lay)

def title(img, t, e):
    small = ease((t - e['t_small']) / 0.5)
    out = 1 - ease((t - e['t1']) / 0.3)
    sc = lerp(1, 0.5, small) * out
    for i, (txt, sz, col, tt, y) in enumerate(((e['l1'], 96, WHITE, e['t_l1'], 430), (e['l2'], 112, YEL, e['t_l2'], 545))):
        k = back((t - tt) / 0.4) if t >= tt else 0
        if k <= 0: continue
        f = font(sz)
        def fn(lay, txt=txt, f=f, col=col):
            ImageDraw.Draw(lay).text((lay.width / 2, lay.height / 2), txt, font=f, fill=col, anchor='mm', stroke_width=9, stroke_fill=DARK)
        yy = lerp(y, 75 + i * 62, small)
        scaled(img, 960, yy, k * sc, fn, 1500, 180)

def badge(img, t, e):
    k = pop_k(t, e['t0'], e['t1'])
    sz = 40 if e.get('small') else 48
    fn, w, h = text_box(e['text'], sz, YEL, INK, pad=(40, 10), bw=4)
    scaled(img, 960, 82, k, fn, w, h)

def bigcard(img, t, e):
    k = pop_k(t, e['t0'], e['t1'])
    col = e.get('col', INK)
    def fn(lay):
        shadow_rr(lay, (10, 10, 530, 260), CREAM, r=26, border=INK, bw=5)
        d = ImageDraw.Draw(lay)
        d.text((270, 118), e['text'], font=font(130), fill=col, anchor='mm')
        sub = e['sub']
        if e.get('sub2') and t >= e['sub2'][1]: sub = e['sub2'][0]
        f = font(26, 'SemiBold')
        while f.getlength(sub) > 480 and f.size > 14: f = font(f.size - 1, 'SemiBold')
        d.text((270, 218), sub, font=f, fill=(90, 90, 100), anchor='mm')
    scaled(img, e['x'], e['y'], k, fn, 560, 290)

def treaty(img, t, e):
    k = pop_k(t, e['t0'], e['t1'])
    def fn(lay):
        shadow_rr(lay, (10, 10, 590, 470), CREAM, r=24, border=INK, bw=5)
        d = ImageDraw.Draw(lay)
        d.rounded_rectangle((10, 10, 590, 110), 24, fill=DARK)
        d.rectangle((10, 80, 590, 110), fill=DARK)
        d.text((300, 50), 'TRATADO ANTÁRTICO', font=font(42), fill=YEL, anchor='mm')
        d.text((300, 92), '1959 · 12 PAÍSES · WASHINGTON', font=font(22, 'SemiBold'), fill=WHITE, anchor='mm')
        for i, (tt, n, txt) in enumerate(e['rows']):
            if t < tt: continue
            kk = back((t - tt) / 0.35)
            y = 170 + i * 105
            x = 40 - (1 - kk) * 60
            d.ellipse((x, y - 34, x + 68, y + 34), fill=YEL, outline=INK, width=4)
            d.text((x + 34, y), n, font=font(40), fill=INK, anchor='mm')
            d.text((x + 90, y), txt, font=font(29), fill=INK, anchor='lm')
    scaled(img, 1580, 560, k, fn, 610, 490)

def card(img, t, e):
    k = pop_k(t, e['t0'], e['t1'])
    def fn(lay):
        shadow_rr(lay, (10, 10, 1010, 112), CREAM, r=20, border=WHITE, bw=4)
        fl = flag_img(e['iso']).resize((84, 63), Image.LANCZOS)
        d = ImageDraw.Draw(lay)
        d.rectangle((26, 27, 26 + 92, 27 + 71), fill=WHITE)
        lay.paste(fl, (30, 31))
        d.text((140, 46), e['name'], font=font(38), fill=INK, anchor='lm')
        d.text((140, 88), e['sub'], font=font(25, 'SemiBold'), fill=(110, 110, 120), anchor='lm')
    scaled(img, 960, 1000, k, fn, 1030, 130)

def rules(img, t, e):
    k = pop_k(t, e['t0'], e['t1'])
    rows = ['DUELOS 1 CONTRA 1', 'LA RULETA ELIGE EL ARGUMENTO', 'EL QUE PIERDE ENTREGA SU TROZO']
    def fn(lay):
        shadow_rr(lay, (10, 10, 700, 250), DARK, r=22, border=WHITE, bw=4)
        d = ImageDraw.Draw(lay)
        for i, r in enumerate(rows):
            d.text((40, 60 + i * 70), f'{i + 1}. {r}', font=font(32), fill=YEL if i == 1 else WHITE, anchor='lm')
    scaled(img, 560, 900, k, fn, 720, 270)

# --- cuadro del torneo
BR_POS = {
    'QF': [(1240, 205), (1240, 285), (1240, 395), (1240, 475), (1240, 585), (1240, 665), (1240, 775), (1240, 855)],
    'SF': [(1450, 245), (1450, 435), (1450, 625), (1450, 815)],
    'F': [(1650, 340), (1650, 720)], 'W': [(1810, 530)],
}
def bracket_state(t):
    qf = ['ARG', 'GBR', 'CHL', 'NOR', 'FRA', 'NZL', 'AUS', None]
    sf = [None] * 4; f = [None] * 2; w = [None]
    hidden = False
    for tt, ev in BR_EVENTS:
        if tt > t: break
        if ev == 'QF1': sf[0] = 'ARG'
        elif ev == 'QF2': sf[1] = 'NOR'
        elif ev == 'QF3': sf[2] = 'FRA'
        elif ev == 'AUSBYE': sf[3] = 'AUS'
        elif ev == 'SF1': f[0] = 'ARG'
        elif ev == 'SF2': f[1] = 'AUS'
        elif ev == 'FINAL': w[0] = 'ARG'
        elif ev == 'HIDE': hidden = True
    return qf, sf, f, w, hidden

def bracket(img, t, vis):
    e0 = [e for e in EL if e['kind'] == 'bracket'][0]
    qf, sf, f, w, hidden = bracket_state(t)
    th = min([tt for tt, ev in BR_EVENTS if ev == 'HIDE'] + [1e9])
    k = pop_k(t, e0['t0'], th, 0.5, 0.4) * vis
    if k <= 0.01: return
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    shadow_rr(lay, (1160, 150, 1890, 910), CREAM, r=26, border=INK, bw=5)
    d.text((1525, 180), 'CUADRO DEL TORNEO', font=font(30), fill=INK, anchor='mm')
    def line(a, b, col):
        x0, y0 = a; x1, y1 = b; xm = (x0 + x1) / 2
        d.line([(x0 + 46, y0), (xm, y0), (xm, y1), (x1 - 46, y1)], fill=col, width=5)
    cols = {'SF': sf, 'F': f, 'W': w}
    for i in range(8): line(BR_POS['QF'][i], BR_POS['SF'][i // 2], YEL if sf[i // 2] and sf[i // 2] == qf[i] else (170, 170, 175))
    for i in range(4): line(BR_POS['SF'][i], BR_POS['F'][i // 2], YEL if f[i // 2] and f[i // 2] == sf[i] else (170, 170, 175))
    for i in range(2): line(BR_POS['F'][i], BR_POS['W'][0], YEL if w[0] and w[0] == f[i] else (170, 170, 175))
    elim = {iso for _, iso in bench_list(t)}
    def slot(p, iso, txt=None, big=False):
        x, y = p; bw, bh = (92, 69) if big else (84, 63)
        d.rounded_rectangle((x - bw / 2 - 5, y - bh / 2 - 5, x + bw / 2 + 5, y + bh / 2 + 5), 8, fill=WHITE, outline=INK, width=3)
        if iso:
            fl = flag_img(iso).resize((bw, bh), Image.LANCZOS)
            if iso in elim: fl = Image.blend(fl, Image.new('RGB', fl.size, (200, 200, 200)), 0.6)
            lay.paste(fl, (int(x - bw / 2), int(y - bh / 2)))
        else:
            d.text((x, y), txt or '?', font=font(22 if txt else 40), fill=(120, 120, 130), anchor='mm')
    for i, iso in enumerate(qf): slot(BR_POS['QF'][i], iso, 'LIBRE' if iso is None else None)
    for i, iso in enumerate(sf): slot(BR_POS['SF'][i], iso)
    for i, iso in enumerate(f): slot(BR_POS['F'][i], iso)
    slot(BR_POS['W'][0], w[0], big=True)
    d.text((BR_POS['W'][0][0], BR_POS['W'][0][1] - 75), '🏆' if False else 'CAMPEÓN', font=font(24), fill=INK, anchor='mm')
    if k < 0.999:
        lay = lay.resize((int(W * k), int(H * k)), Image.BILINEAR)
        cx, cy = 1525, 530
        img.paste(lay, (int(cx - cx * k), int(cy - cy * k)), lay)
    else:
        img.paste(lay, (0, 0), lay)

# --- grada
def bench_pos(t, iso, bench):
    i = [b[1] for b in bench].index(iso) if iso in [b[1] for b in bench] else 0
    x = 110 + i * 90; y = 1010
    for s0, s1, si in SHOUT:
        if si == iso and s0 <= t <= s1 + 0.4:
            k = back((t - s0) / 0.35) * (1 - ease((t - s1) / 0.4))
            return x + 60 * k, y - 140 * k, 34 + 46 * k
    return x, y, 34

def draw_bench(img, t, bench, talker):
    n = len(bench)
    shadow_rr(img, (40, 958, 70 + n * 90 + 10, 1062), DARK, r=20, bw=3, off=5)
    ImageDraw.Draw(img).text((60, 945), 'ELIMINADOS', font=font(22), fill=YEL, anchor='lm', stroke_width=4, stroke_fill=DARK)
    for i, (tt, iso) in enumerate(bench):
        x, y, R = bench_pos(t, iso, bench)
        k = back((t - tt) / 0.5)
        draw_ball(img, x, y, R * k, iso, t, look=(0.5, -0.4), talk=env_at(t) if iso == talker else 0,
                  mood='angry' if iso == talker else 'sad', iced=ease((t - FREEZE_T[0]) / 0.5) if t >= FREEZE_T[0] else 0, blink_off=i)

# --- ruleta
SEGS = ['MÁS TIEMPO ALLÍ', 'PRIMERO EN EL POLO', 'MÁS HUELLA', 'BEBÉS NACIDOS', 'TROZO MÁS GRANDE', 'MÁS CERCA']
SEGC = [(255, 206, 40), (110, 175, 230), (255, 248, 230), (240, 120, 90), (120, 200, 140), (190, 150, 230)]
_wheel = {}
def wheel_img(R, hl=None):
    k = (R, hl)
    if k in _wheel: return _wheel[k]
    S = 2; sz = 2 * R * S
    im = Image.new('RGBA', (sz + 8, sz + 8), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    n = len(SEGS); c = sz / 2 + 4
    for i in range(n):
        a0 = -90 - 180 / n + i * 360 / n
        col = SEGC[i] if hl is None or hl == i else tuple(int(v * 0.55) for v in SEGC[i])
        d.pieslice((4, 4, sz + 4, sz + 4), a0, a0 + 360 / n, fill=col, outline=INK, width=4 * S)
    d.ellipse((4, 4, sz + 4, sz + 4), outline=INK, width=7 * S)
    for i, txt in enumerate(SEGS):
        ang = -90 + i * 360 / n
        tl = Image.new('RGBA', (int(R * S * 0.9), 40 * S), (0, 0, 0, 0)); td = ImageDraw.Draw(tl)
        f = font(19 * S)
        words = txt.split(' ')
        if f.getlength(txt) > R * S * 0.78:
            mid = len(words) // 2
            tl = Image.new('RGBA', (int(R * S * 0.9), 56 * S), (0, 0, 0, 0)); td = ImageDraw.Draw(tl)
            f = font(17 * S)
            td.text((tl.width / 2, tl.height * 0.3), ' '.join(words[:mid]), font=f, fill=INK, anchor='mm')
            td.text((tl.width / 2, tl.height * 0.72), ' '.join(words[mid:]), font=f, fill=INK, anchor='mm')
        else:
            td.text((tl.width / 2, tl.height / 2), txt, font=f, fill=INK, anchor='mm')
        rot = tl.rotate(-(ang), expand=True, resample=Image.BICUBIC)
        rr = R * S * 0.55
        x = c + rr * math.cos(math.radians(ang)); y = c + rr * math.sin(math.radians(ang))
        # texto radial: girar para que se lea desde fuera hacia dentro
        tl2 = tl.rotate(-(ang + 180) if False else -ang, expand=True, resample=Image.BICUBIC)
        im.paste(tl2, (int(x - tl2.width / 2), int(y - tl2.height / 2)), tl2)
    d.ellipse((c - 26 * S, c - 26 * S, c + 26 * S, c + 26 * S), fill=DARK, outline=WHITE, width=4 * S)
    im = im.resize((im.width // S, im.height // S), Image.LANCZOS)
    _wheel[k] = im
    return im

def wheel_angle(t, e):
    n = len(SEGS)
    target = 360 * 5 + e['seg'] * 360 / n  # el segmento seg queda arriba (bajo el puntero)
    if t < e['spin0']: return 0.0
    k = clamp((t - e['spin0']) / (e['spin1'] - e['spin0']))
    return target * (1 - (1 - k) ** 3.2)

def wheel(img, t, e):
    k = pop_k(t, e['t0'], e['t1'], 0.45, 0.35)
    if k <= 0: return
    landed = t >= e['spin1']
    shrink = ease((t - e['spin1'] - 0.9) / 0.6)
    R = 200
    ang = wheel_angle(t, e)
    wi = wheel_img(R, e['seg'] if landed and (int((t - e['spin1']) * 6) % 2 == 0 or t > e['spin1'] + 1.0) else None)
    rot = wi.rotate(-ang if False else ang, resample=Image.BICUBIC)
    # escala y posición
    sc = k * lerp(1, 0.62, shrink)
    cy = lerp(470, 430, shrink)
    if abs(sc - 1) > 0.01: rot = rot.resize((max(1, int(rot.width * sc)), max(1, int(rot.height * sc))), Image.BILINEAR)
    img.paste(rot, (int(960 - rot.width / 2), int(cy - rot.height / 2)), rot)
    d = ImageDraw.Draw(img)
    top = cy - R * sc - 6
    d.polygon([(960 - 24 * sc, top - 30 * sc), (960 + 24 * sc, top - 30 * sc), (960, top + 22 * sc)], fill=RED, outline=WHITE)

def wheel_ticks():
    """momentos en que la ruleta pasa de un segmento a otro (para el sonido)"""
    out = []
    for e in EL:
        if e['kind'] != 'wheel': continue
        last = None; t = e['spin0']
        while t < e['spin1']:
            s = int((wheel_angle(t, e) + 30) // 60)
            if last is not None and s != last: out.append(round(t, 3))
            last = s; t += 1 / 240
    return out

def score(img, t, e):
    k = pop_k(t, e['t0'], e['t1'])
    a = b = 0; tb = -9
    for tt, x, y in e['pts']:
        if t >= tt: a, b, tb = x, y, tt
    bump = 1 + 0.25 * math.sin(math.pi * clamp((t - tb) / 0.35)) if t - tb < 0.35 else 1
    def fn(lay):
        shadow_rr(lay, (10, 10, 390, 170), DARK, r=26, border=WHITE, bw=5)
        dd = ImageDraw.Draw(lay)
        dd.text((200, 95), f'{a} - {b}', font=font(110), fill=YEL, anchor='mm')
    scaled(img, 960, 460, k * bump, fn, 410, 190)
    fl1 = flag_img('ARG').resize((60, 45)); fl2 = flag_img('AUS').resize((60, 45))

def penguin(img, t, e):
    k = pop_k(t, e['t0'], e['t1'])
    def fn(lay):
        d = ImageDraw.Draw(lay); cx = 110; s = 1.0
        bob = 6 * math.sin(t * 6)
        d.ellipse((40, 40 + bob, 180, 230 + bob), fill=(25, 25, 35), outline=WHITE, width=4)
        d.ellipse((65, 95 + bob, 155, 225 + bob), fill=WHITE)
        d.ellipse((55, 20 + bob, 165, 120 + bob), fill=(25, 25, 35), outline=WHITE, width=4)
        d.ellipse((72, 50 + bob, 98, 76 + bob), fill=WHITE); d.ellipse((122, 50 + bob, 148, 76 + bob), fill=WHITE)
        d.ellipse((80, 58 + bob, 92, 70 + bob), fill=INK); d.ellipse((130, 58 + bob, 142, 70 + bob), fill=INK)
        d.polygon([(98, 84 + bob), (122, 84 + bob), (110, 102 + bob)], fill=(255, 150, 30))
        d.ellipse((60, 222, 100, 240), fill=(255, 150, 30)); d.ellipse((120, 222, 160, 240), fill=(255, 150, 30))
    scaled(img, e['x'], e['y'], k, fn, 220, 260)

def race(img, t, e, cam):
    d = ImageDraw.Draw(img)
    px, py = to_scr(cam, 0, 0)
    # banderita en el polo
    if t >= e['tpole']:
        k = back((t - e['tpole']) / 0.4)
        h = 90 * k
        d.line((px, py, px, py - h), fill=WHITE, width=5)
        fl = flag_img('NOR').resize((max(1, int(60 * k)), max(1, int(44 * k))))
        img.paste(fl, (int(px + 2), int(py - h)))
        POPS.append(e['tpole']) if False else None

def argflag(img, t, e, cam):
    k = back((t - e['t0']) / 0.5)
    pos = balls_at(t, cam).get('ARG')
    if not pos: return
    x, y, R = pos
    d = ImageDraw.Draw(img)
    h = (R + 110) * k
    d.line((x + R * 0.7, y, x + R * 0.7, y - h), fill=WHITE, width=6)
    fl = flag_img('ARG').resize((max(1, int(90 * k)), max(1, int(66 * k))))
    img.paste(fl, (int(x + R * 0.7 + 3), int(y - h)))

def confetti(img, t, e):
    rnd = random.Random(11)
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    tt = t - e['t0']
    if tt < 0: return
    fade = 1 - ease((t - e['t1']) / 0.5)
    cols = [(110, 175, 230), (255, 255, 255), (255, 206, 40)]
    for i in range(160):
        x0 = rnd.uniform(0, W); v = rnd.uniform(180, 380); ph = rnd.uniform(0, 1.2); sw = rnd.uniform(1, 3)
        y = -30 + (tt - ph) * v
        if y < -30 or y > H + 30: continue
        x = x0 + 40 * math.sin(tt * sw + i)
        a = tt * 4 + i; s = 9
        c = cols[i % 3]
        d.polygon([(x + s * math.cos(a), y + s * math.sin(a) * 0.5), (x - s * math.cos(a), y - s * math.sin(a) * 0.5),
                   (x - s * 0.4, y + s * 0.8)], fill=c + (int(255 * fade),))
    img.paste(lay, (0, 0), lay)

def cta(img, t, e):
    k = pop_k(t, e['t0'], e['t1'])
    def fn(lay):
        shadow_rr(lay, (10, 10, 1110, 160), DARK, r=26, border=WHITE, bw=5)
        d = ImageDraw.Draw(lay)
        d.text((560, 66), '¿QUIÉN DEBERÍA QUEDÁRSELA?', font=font(54), fill=WHITE, anchor='mm')
        d.text((560, 125), 'Te leo en los comentarios', font=font(32), fill=YEL, anchor='mm')
    scaled(img, 960, 930, k, fn, 1130, 180)

def wrap(text, f, maxw):
    words = text.split(); lines = []; cur = ''
    for w in words:
        tst = (cur + ' ' + w).strip()
        if f.getlength(tst) <= maxw or not cur: cur = tst
        else: lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines

def bubble(img, t, line, x, y, R):
    words = line['text'].split()
    ww = line['words']
    if ww:
        done = sum(1 for w in ww if w['s'] <= t)
        n = math.ceil(len(words) * done / len(ww))
    else:
        n = math.ceil(len(words) * clamp((t - line['s']) / max(0.1, line['e'] - line['s'])))
    n = max(1, min(len(words), n))
    f = font(34)
    full = wrap(line['text'], f, 560)
    shown = wrap(' '.join(words[:n]), f, 560)
    bw = max(f.getlength(l) for l in full) + 50
    bh = len(full) * 44 + 34
    k = back((t - line['s'] + 0.05) / 0.3) * (1 - ease((t - line['e']) / 0.2))
    if k <= 0.02: return
    above = y - R - 30 - bh > 125
    bx = clamp(x - bw / 2, 20, W - 20 - bw)
    by = y - R - 30 - bh if above else y + R + 30
    if not above and by + bh > H - 10: by = H - 10 - bh
    lay = Image.new('RGBA', (int(bw + 30), int(bh + 70)), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    ox, oy = 10, 10 if above else 50
    tx = clamp(x - bx, 40, bw - 40) + ox
    if above:
        tail = [(tx - 22, oy + bh - 4), (tx + 22, oy + bh - 4), (tx + 4, oy + bh + 34)]
    else:
        tail = [(tx - 22, oy + 4), (tx + 22, oy + 4), (tx + 4, oy - 34)]
    d.rounded_rectangle((ox + 6, oy + 7, ox + bw + 6, oy + bh + 7), 28, fill=(0, 0, 0, 90))
    d.polygon(tail, fill=WHITE, outline=INK)
    d.rounded_rectangle((ox, oy, ox + bw, oy + bh), 28, fill=WHITE, outline=INK, width=3)
    d.polygon([(p[0], p[1] + (-3 if above else 3)) for p in tail[:2]] + [tail[2]], fill=WHITE)
    for i, l in enumerate(shown):
        d.text((ox + 25, oy + 17 + i * 44 + 22), l, font=f, fill=INK, anchor='lm')
    cx = bx + bw / 2; cy = by + bh / 2
    if k < 0.999:
        lay = lay.resize((max(1, int(lay.width * k)), max(1, int(lay.height * k))), Image.BILINEAR)
    img.paste(lay, (int(bx - ox + (bw + 30) * (1 - k) / 2), int(by - oy + (bh + 70) * (1 - k) / 2)), lay)

# ---------------------------------------------------------------- ajustes tras construir
build()
# ocultar porciones de la península entre el gancho y la tarta
def _fix_show():
    pass
LAY.sort(key=lambda x: x[0]); MOOD.sort(key=lambda x: x[0]); CAMK.sort(key=lambda x: x[0]); BR_EVENTS.sort(key=lambda x: x[0])
_orig_ds = draw_sectors
def draw_sectors(arr, land_a, cam, t):
    for a, b in HIDE_AGAIN:
        if a <= t < b:
            saved = dict(SLOT_SHOW)
            for s in ('ARG', 'CHL', 'GBR'): SLOT_SHOW[s] = 1e9 if t > a + 0.5 else SLOT_SHOW[s]
            # desvanecer
            _orig_ds(arr, land_a, cam, t)
            SLOT_SHOW.clear(); SLOT_SHOW.update(saved); return
    _orig_ds(arr, land_a, cam, t)
# MBL parpadea en la previa del torneo
_orig_ds2 = draw_sectors
def draw_sectors(arr, land_a, cam, t):
    _orig_ds2(arr, land_a, cam, t)

def all_pops():
    pops = list(POPS)
    for e in EL:
        if e['kind'] in ('pill', 'big', 'card', 'stat', 'banner', 'mtag', 'treaty', 'penguin', 'badge', 'cta', 'rules', 'mtagS'):
            pops.append(e['t0'])
        if e['kind'] == 'treaty': pops += [r[0] for r in e['rows']]
    for tt, spec in LAY:
        pass
    return sorted(set(round(p, 3) for p in pops if 0 <= p < TOTAL))

# ---------------------------------------------------------------- salida
def main():
    mode = sys.argv[1]
    if mode == 'still':
        out = sys.argv[2]; ts = [float(x) for x in sys.argv[3:]]
        for i, t in enumerate(ts):
            o = out if len(ts) == 1 else out.replace('.jpg', f'_{i:02d}_{t:.1f}.jpg')
            frame(t).save(o, quality=90); print(o)
    elif mode == 'sheet':
        out = sys.argv[2]; step = float(sys.argv[3]) if len(sys.argv) > 3 else 3
        ts = np.arange(0.5, TOTAL, step); cols = 8; tw, th = 320, 180
        rows = math.ceil(len(ts) / cols)
        sh = Image.new('RGB', (cols * tw, rows * (th + 22)), (0, 0, 0)); d = ImageDraw.Draw(sh)
        for i, t in enumerate(ts):
            im = frame(float(t)).resize((tw, th))
            x, y = (i % cols) * tw, (i // cols) * (th + 22)
            sh.paste(im, (x, y)); d.text((x + 4, y + th + 2), f'{t:.1f}s', fill=WHITE)
        sh.save(out, quality=85); print(out)
    elif mode == 'video':
        out = sys.argv[2]
        t0 = float(sys.argv[3]) if len(sys.argv) > 3 else 0; t1 = float(sys.argv[4]) if len(sys.argv) > 4 else math.ceil(TOTAL * FPS) / FPS
        f0, f1 = int(t0 * FPS), int(t1 * FPS)
        p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', 'medium', '-crf', '10', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
        for fi in range(f0, f1):
            p.stdin.write(frame(fi / FPS).convert('RGB').tobytes())
        p.stdin.close(); p.wait()
    elif mode == 'events':
        json.dump(dict(pops=all_pops(), ticks=wheel_ticks(), freeze=FREEZE_T[0], total=TOTAL), open(sys.argv[2], 'w'))
        print('ok')

if __name__ == '__main__':
    main()
