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
LN.update({l['id']: l for l in TL['lines']})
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
    if t >= RESET_T[0]: return own, None, 0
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


# ---------------------------------------------------------------- relieve (mapa físico, skill videos-pais-por-pais-es)
import cv2
RLV = None
def _rlv():
    global RLV
    if RLV is None:
        RLV = []
        for name, ppd, rmax in (('L0', 6, 185), ('L1', 16, 70), ('L2', 48, 40)):
            im = np.asarray(Image.open(D + f'relief_{name}.jpg').convert('RGB')).astype(np.float32)
            RLV.append((im, ppd, rmax))
    return RLV
OUTER = np.array((0, 96, 170), np.float32)
def relief_bg(cam):
    """muestrea el relieve polar para la cámara (mezcla de niveles, sin teselas borrosas)"""
    xs = (np.arange(W, dtype=np.float32) + 0.5 - W / 2) / cam[2] + cam[0]
    ys = (np.arange(H, dtype=np.float32) + 0.5 - H / 2) / cam[2] + cam[1]
    MX, MY = np.meshgrid(xs, ys)
    r = np.hypot(MX, MY)
    out = None
    for im, ppd, rmax in _rlv():
        if out is not None and cam[2] < ppd * 0.55: break
        mapx = (MX + rmax) * ppd - 0.5; mapy = (MY + rmax) * ppd - 0.5
        smp = cv2.remap(im, mapx, mapy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        if out is None:
            k = np.clip((r - 178) / 6, 0, 1)[..., None]
            out = smp * (1 - k) + OUTER * k
        else:
            k = np.clip((rmax - 2 - r) / 3, 0, 1)[..., None]
            out = out * (1 - k) + smp * k
    return out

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
    edg = Image.new('L', (W * S, H * S), 0); ed = ImageDraw.Draw(edg)
    for ring in GEO_ANT + GEO_SHELF:
        pts = poly_pts(ring, cam, S)
        bd.polygon(pts, fill=255)
    for ring in GEO_ANT:
        pts = poly_pts(ring, cam, S)
        ed.line(pts + [pts[0]], fill=255, width=4, joint='curve')
    land = np.asarray(big.reduce(2), np.float32) / 255.0
    arr = relief_bg(cam)
    cx, cy = to_scr(cam, 0, 0)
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
        if iso in ('ANT', 'TRA'): _flag[iso] = ant_flag()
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
SSB = 3  # supersampling de las bolitas
def _rq(R):
    """radio de trabajo cuantizado (para cachear la textura)"""
    return max(16, int(math.ceil(R * SSB / 12.0) * 12))

def ball_tex(iso, Rw):
    k = (iso, Rw)
    if k in _ballc: return _ballc[k]
    sz = 2 * Rw
    fl = flag_img(iso).resize((int(sz * 1.34), sz), Image.LANCZOS)
    ox = (fl.width - sz) // 2
    if iso == 'GBR' or iso == 'NZL' or iso == 'AUS': ox = int(fl.width * 0.08)
    fl = fl.crop((ox, 0, ox + sz, sz))
    a = np.asarray(fl).astype(np.float32)
    yy, xx = np.mgrid[0:sz, 0:sz]
    rr = np.hypot(xx - sz / 2, yy - sz / 2) / (sz / 2)
    # volumen: luz arriba-izquierda, borde oscurecido, luz de rebote abajo
    shade = 1.12 - 0.32 * np.clip(np.hypot(xx - sz * 0.36, yy - sz * 0.3) / sz, 0, 1) - 0.22 * np.clip(rr - 0.72, 0, 1) / 0.28
    rim = np.clip((rr - 0.8) / 0.2, 0, 1) * np.clip((yy - sz * 0.55) / (sz * 0.45), 0, 1) * 55
    tex = np.clip(a * shade[..., None] + rim[..., None], 0, 255)
    # brillo especular (óvalo suave)
    g = np.clip(1 - np.hypot((xx - sz * 0.31) / (sz * 0.16), (yy - sz * 0.22) / (sz * 0.09)), 0, 1) ** 1.5
    tex = tex * (1 - 0.75 * g[..., None]) + 255 * 0.75 * g[..., None]
    tex = Image.fromarray(tex.astype(np.uint8))
    m = Image.new('L', (sz, sz), 0); ImageDraw.Draw(m).ellipse((0, 0, sz - 1, sz - 1), fill=255)
    _ballc[k] = (tex, m)
    if len(_ballc) > 300: _ballc.clear()
    return _ballc[k]

_shadow = {}
def _shadow_img(w, h):
    k = (w, h)
    if k not in _shadow:
        s = Image.new('L', (w + 40, h + 40), 0); ImageDraw.Draw(s).ellipse((20, 20, 20 + w, 20 + h), fill=110)
        _shadow[k] = s.filter(ImageFilter.GaussianBlur(8))
        if len(_shadow) > 200: _shadow.clear()
    return _shadow[k]

def draw_ball(img, x, y, R, iso, t, look=(0, 0), talk=0.0, mood='happy', iced=0.0, blink_off=0.0, sx=1.0, sy=1.0, rot=0.0, shadow=True):
    if R < 6: return
    Rw = _rq(R); S = Rw / R   # escala de trabajo
    tex, m = ball_tex(iso, Rw)
    o = int(Rw * 0.35)
    lay = Image.new('RGBA', (2 * Rw + 2 * o, 2 * Rw + 2 * o), (0, 0, 0, 0))
    lay.paste(tex, (o, o), m)
    d = ImageDraw.Draw(lay)
    lw = max(3, int(Rw * 0.075))
    d.ellipse((o, o, o + 2 * Rw, o + 2 * Rw), outline=INK + (255,), width=lw)
    R2 = Rw
    cx, cy = o + R2, o + R2
    er = R2 * 0.25
    W2 = lambda f: max(2, int(R2 * f))
    blink = ((t + blink_off) % 3.7) < 0.12 and mood not in ('shock', 'chomp_frozen')
    for sxx in (-1, 1):
        ex, ey = cx + sxx * R2 * 0.36, cy - R2 * 0.1
        if blink:
            d.line((ex - er, ey, ex + er, ey), fill=(0, 0, 0, 255), width=W2(0.06))
        else:
            ey_r = er * (1.3 if mood == 'shock' else 1.12)
            d.ellipse((ex - er, ey - ey_r, ex + er, ey + ey_r), fill=WHITE + (255,), outline=(0, 0, 0, 255), width=W2(0.045))
            pr = er * (0.38 if mood == 'shock' else 0.56)
            px, py = ex + look[0] * er * 0.42, ey + look[1] * er * 0.42
            d.ellipse((px - pr, py - pr, px + pr, py + pr), fill=(0, 0, 0, 255))
            hr = pr * 0.38
            d.ellipse((px - pr * 0.45 - hr, py - pr * 0.45 - hr, px - pr * 0.45 + hr, py - pr * 0.45 + hr), fill=WHITE + (255,))
            hr2 = pr * 0.16
            d.ellipse((px + pr * 0.4 - hr2, py + pr * 0.35 - hr2, px + pr * 0.4 + hr2, py + pr * 0.35 + hr2), fill=WHITE + (220,))
        bw = W2(0.07)
        if mood == 'angry':
            d.line((ex - sxx * er * 1.0, ey - er * 1.15, ex + sxx * er * 0.9, ey - er * 1.7), fill=(0, 0, 0, 255), width=bw)
        elif mood == 'sad':
            d.line((ex - sxx * er * 1.1, ey - er * 1.75, ex + sxx * er * 0.9, ey - er * 1.05), fill=(0, 0, 0, 255), width=bw)
        d.ellipse((ex - er * 0.9 + sxx * R2 * 0.04, ey + er * 1.45, ex + er * 0.9 + sxx * R2 * 0.04, ey + er * 2.05), fill=(255, 110, 130, 110))
    my = cy + R2 * 0.42; mw = R2 * 0.3
    if talk > 0.05:
        op = mw * (0.25 + 0.9 * clamp(talk))
        d.ellipse((cx - mw * 0.75, my - op * 0.45, cx + mw * 0.75, my + op * 0.75), fill=(90, 20, 30, 255), outline=(0, 0, 0, 255), width=W2(0.045))
        d.ellipse((cx - mw * 0.4, my + op * 0.25, cx + mw * 0.4, my + op * 0.7), fill=(220, 90, 100, 255))
    elif mood == 'shock':
        d.ellipse((cx - mw * 0.4, my - mw * 0.35, cx + mw * 0.4, my + mw * 0.55), fill=(90, 20, 30, 255), outline=(0, 0, 0, 255), width=W2(0.045))
    elif mood == 'sad':
        d.arc((cx - mw, my, cx + mw, my + mw * 1.4), 200, 340, fill=(0, 0, 0, 255), width=W2(0.06))
    elif mood == 'angry':
        d.line((cx - mw * 0.7, my + mw * 0.2, cx + mw * 0.7, my + mw * 0.1), fill=(0, 0, 0, 255), width=W2(0.06))
    elif mood in ('chomp', 'chomp_frozen'):
        op = mw * (1.5 if mood == 'chomp_frozen' else (0.3 + 1.3 * abs(math.sin(t * 9))))
        d.ellipse((cx - mw * 1.1, my - op * 0.5, cx + mw * 1.1, my + op * 0.8), fill=(90, 20, 30, 255), outline=(0, 0, 0, 255), width=W2(0.045))
        d.rectangle((cx - mw * 0.5, my - op * 0.5, cx + mw * 0.5, my - op * 0.5 + max(2, op * 0.18)), fill=WHITE + (255,))
    else:
        d.chord((cx - mw, my - mw * 0.9, cx + mw, my + mw * 0.7), 15, 165, fill=(90, 20, 30, 255), outline=(0, 0, 0, 255), width=W2(0.05))
    if iced > 0:
        ice = Image.new('RGBA', lay.size, (0, 0, 0, 0)); idd = ImageDraw.Draw(ice)
        a = int(255 * clamp(iced))
        pad = R2 * 0.26
        idd.rounded_rectangle((o - pad, o - pad, o + 2 * R2 + pad, o + 2 * R2 + pad), int(R2 * 0.35), fill=(190, 230, 255, int(a * 0.55)), outline=(255, 255, 255, a), width=W2(0.06))
        idd.line((o - pad * 0.3, o + R2 * 0.2, o + R2 * 0.5, o - pad * 0.3), fill=(255, 255, 255, int(a * 0.8)), width=W2(0.08))
        idd.line((o + R2 * 0.1, o + R2 * 0.75, o + R2 * 0.9, o - pad * 0.1), fill=(255, 255, 255, int(a * 0.5)), width=W2(0.05))
        lay = Image.alpha_composite(lay, ice)
    if abs(rot) > 0.3:
        lay = lay.rotate(rot, resample=Image.BICUBIC)
    fw, fh = max(2, int(lay.width / S * sx)), max(2, int(lay.height / S * sy))
    lay = lay.resize((fw, fh), Image.LANCZOS)
    # sombra suave en el suelo
    if shadow and R > 20:
        sw, sh = int(2 * R * 0.9 * sx), int(R * 0.32)
        sm = _shadow_img(sw, sh)
        gy = y + R * sy * 0.98
        img.paste((0, 0, 0), (int(x - sm.width / 2), int(gy - sm.height / 2)), sm)
    img.paste(lay, (int(x - fw / 2), int(y - fh / 2 + (sy - 1) * -R * 0.0)), lay)


# ---------------------------------------------------------------- countryballs v2 (estilo miniatura)
# contorno blanco tipo pegatina, ojos sin pupila con párpados según el humor,
# accesorios: casco vikingo (NOR), sombrero australiano (AUS), chistera y monóculo (GBR), boina y bigote (FRA)
import cv2 as _cv2
ACC_INK = (24, 24, 30, 255)
LIDS = {'angry': (0.30, 0.80), 'chomp': (0.22, 0.5), 'sad': (0.26, -0.5), 'shock': (-1, 0), 'chomp_frozen': (-1, 0)}

def _bez(p0, p1, p2, n=14):
    return [((1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * p1[0] + u * u * p2[0], (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * p1[1] + u * u * p2[1]) for u in np.linspace(0, 1, n)]

def _eye(lay, ex, ey, erx, ery, lidc, k, side, lw):
    """ojo blanco con contorno; recorta lo que queda por encima del párpado y dibuja el párpado grueso"""
    e = Image.new('RGBA', lay.size, (0, 0, 0, 0)); d = ImageDraw.Draw(e)
    d.ellipse((ex - erx, ey - ery, ex + erx, ey + ery), fill=(255, 255, 255, 255), outline=(0, 0, 0, 255), width=lw)
    if lidc > -0.99:
        y0 = ey - ery + lidc * 2 * ery; sl = -side * k
        X0, X1 = ex - erx * 1.6, ex + erx * 1.6
        ya, yb = y0 + sl * (X0 - ex), y0 + sl * (X1 - ex)
        d.polygon([(X0, ya), (X1, yb), (X1, ey - ery * 3), (X0, ey - ery * 3)], fill=(0, 0, 0, 0))
        xs = np.linspace(ex - erx, ex + erx, 80); ys = y0 + sl * (xs - ex)
        ins = ((xs - ex) / erx) ** 2 + ((ys - ey) / ery) ** 2 <= 1.0
        if ins.any():
            i0, i1 = np.argmax(ins), len(ins) - 1 - np.argmax(ins[::-1])
            d.line([(xs[i0] - erx * 0.08, ys[i0] - sl * erx * 0.08), (xs[i1] + erx * 0.08, ys[i1] + sl * erx * 0.08)], fill=(0, 0, 0, 255), width=int(lw * 1.9))
    lay.alpha_composite(e)

def _acc_back(d, iso, cx, cy, R, lw):
    if iso == 'NOR':   # cuernos (detrás del casco)
        for s in (-1, 1):
            base_o = (cx + s * 0.80 * R, cy - 0.62 * R); base_i = (cx + s * 0.62 * R, cy - 0.86 * R)
            tip = (cx + s * 1.30 * R, cy - 1.62 * R)
            outer = _bez(base_o, (cx + s * 1.55 * R, cy - 0.95 * R), tip)
            inner = _bez(tip, (cx + s * 1.12 * R, cy - 1.12 * R), base_i)
            d.polygon(outer + inner, fill=(246, 236, 212, 255), outline=ACC_INK, width=lw)
            # rayas del cuerno
            for u in (0.35, 0.55):
                a = outer[int(u * 13)]; b = inner[13 - int(u * 13)]
                d.line([a, b], fill=(200, 186, 160, 255), width=max(2, lw // 2))

def _acc_front(d, iso, cx, cy, R, lw, t):
    if iso == 'NOR':   # casco
        d.chord((cx - 0.98 * R, cy - 1.22 * R, cx + 0.98 * R, cy + 0.28 * R), 180, 360, fill=(128, 132, 142, 255), outline=ACC_INK, width=lw)
        d.chord((cx - 0.62 * R, cy - 1.12 * R, cx + 0.1 * R, cy - 0.2 * R), 200, 280, fill=(170, 175, 186, 255))
        d.rectangle((cx - 0.09 * R, cy - 1.2 * R, cx + 0.09 * R, cy - 0.5 * R), fill=(232, 180, 40, 255), outline=ACC_INK, width=max(2, lw // 2))
        d.rounded_rectangle((cx - 1.0 * R, cy - 0.58 * R, cx + 1.0 * R, cy - 0.40 * R), int(0.08 * R), fill=(236, 186, 44, 255), outline=ACC_INK, width=lw)
        for i in range(-4, 5):
            rx = cx + i * 0.21 * R; rr = 0.035 * R
            d.ellipse((rx - rr, cy - 0.49 * R - rr, rx + rr, cy - 0.49 * R + rr), fill=(150, 105, 20, 255))
    elif iso == 'AUS':  # sombrero de ala ancha con corchos
        d.ellipse((cx - 1.28 * R, cy - 0.84 * R, cx + 1.28 * R, cy - 0.42 * R), fill=(140, 88, 42, 255), outline=ACC_INK, width=lw)
        crown = [(cx - 0.62 * R, cy - 0.64 * R), (cx - 0.56 * R, cy - 1.22 * R), (cx - 0.2 * R, cy - 1.34 * R), (cx, cy - 1.22 * R),
                 (cx + 0.2 * R, cy - 1.34 * R), (cx + 0.56 * R, cy - 1.22 * R), (cx + 0.62 * R, cy - 0.64 * R)]
        d.polygon(crown, fill=(172, 112, 56, 255), outline=ACC_INK, width=lw)
        d.rectangle((cx - 0.61 * R, cy - 0.84 * R, cx + 0.61 * R, cy - 0.68 * R), fill=(84, 52, 24, 255), outline=ACC_INK, width=max(2, lw // 2))
        for i, s in enumerate((-1.14, -0.9, 0.9, 1.14)):   # corchos colgando que se balancean
            ax = cx + s * R; ay = cy - 0.56 * R
            sw = math.sin(t * 5 + i) * 0.06 * R
            d.line([(ax, ay), (ax + sw, ay + 0.28 * R)], fill=(60, 40, 20, 255), width=max(2, lw // 2))
            d.ellipse((ax + sw - 0.05 * R, ay + 0.24 * R, ax + sw + 0.05 * R, ay + 0.36 * R), fill=(214, 170, 110, 255), outline=ACC_INK, width=max(2, lw // 2))
    elif iso == 'GBR':  # chistera
        d.rectangle((cx - 0.5 * R, cy - 1.62 * R, cx + 0.5 * R, cy - 0.74 * R), fill=(30, 30, 36, 255), outline=ACC_INK, width=lw)
        d.rectangle((cx - 0.38 * R, cy - 1.56 * R, cx - 0.24 * R, cy - 0.8 * R), fill=(62, 62, 72, 255))
        d.rectangle((cx - 0.49 * R, cy - 0.98 * R, cx + 0.49 * R, cy - 0.84 * R), fill=(80, 80, 92, 255))
        d.ellipse((cx - 0.86 * R, cy - 0.86 * R, cx + 0.86 * R, cy - 0.6 * R), fill=(30, 30, 36, 255), outline=ACC_INK, width=lw)
    elif iso == 'FRA':  # boina
        d.ellipse((cx - 0.92 * R, cy - 1.16 * R, cx + 0.86 * R, cy - 0.52 * R), fill=(34, 34, 40, 255), outline=ACC_INK, width=lw)
        d.chord((cx - 0.7 * R, cy - 1.08 * R, cx + 0.3 * R, cy - 0.7 * R), 190, 300, fill=(64, 64, 74, 255))
        d.line([(cx + 0.05 * R, cy - 1.14 * R), (cx + 0.12 * R, cy - 1.32 * R)], fill=ACC_INK, width=int(lw * 1.6))

def _acc_face(d, iso, cx, cy, R, lw, eyes, t):
    if iso == 'GBR':   # monóculo en el ojo derecho + cadena
        ex, ey, erx, ery = eyes[1]
        rr = max(erx, ery) * 1.18
        d.ellipse((ex - rr, ey - rr, ex + rr, ey + rr), outline=(238, 190, 50, 255), width=int(lw * 1.3))
        d.arc((ex - rr * 0.7, ey - rr * 0.7, ex + rr * 0.7, ey + rr * 0.7), 200, 250, fill=(255, 255, 255, 255), width=max(2, lw // 2))
        ch = _bez((ex + rr * 0.6, ey + rr * 0.8), (ex + rr * 0.9, cy + 0.75 * R), (cx + 0.86 * R, cy + 0.45 * R), 10)
        for i, (px, py) in enumerate(ch):
            r2 = 0.03 * R
            d.ellipse((px - r2, py - r2, px + r2, py + r2), outline=(238, 190, 50, 255), width=max(2, lw // 2))
    elif iso == 'FRA':  # bigote rizado
        my = cy + 0.3 * R
        for s in (-1, 1):
            pts = _bez((cx, my - 0.03 * R), (cx + s * 0.32 * R, my - 0.16 * R), (cx + s * 0.5 * R, my - 0.02 * R), 10)
            pts += _bez((cx + s * 0.5 * R, my - 0.02 * R), (cx + s * 0.58 * R, my - 0.16 * R), (cx + s * 0.46 * R, my - 0.16 * R), 6)
            pts += _bez((cx + s * 0.46 * R, my - 0.16 * R), (cx + s * 0.52 * R, my + 0.1 * R), (cx + s * 0.24 * R, my + 0.08 * R), 8)
            pts += [(cx, my + 0.04 * R)]
            d.polygon(pts, fill=(22, 22, 26, 255))

def draw_ball(img, x, y, R, iso, t, look=(0, 0), talk=0.0, mood='happy', iced=0.0, blink_off=0.0, sx=1.0, sy=1.0, rot=0.0, shadow=True):
    if R < 6: return
    Rw = _rq(R); S = Rw / R
    tex, m = ball_tex(iso, Rw)
    o = int(Rw * 0.8)
    lay = Image.new('RGBA', (2 * Rw + 2 * o, 2 * Rw + 2 * o), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    R2 = Rw; cx, cy = o + R2, o + R2
    lw = max(3, int(Rw * 0.06))
    _acc_back(d, iso, cx, cy, R2, lw)
    lay.paste(tex, (o, o), m)
    d = ImageDraw.Draw(lay)
    d.ellipse((o, o, o + 2 * Rw, o + 2 * Rw), outline=INK + (255,), width=lw)
    # ojos
    lidc, k = LIDS.get(mood, (0.06, 0.0))
    ph = (t + blink_off) % 3.7
    if mood not in ('shock', 'chomp_frozen') and ph < 0.16:
        lidc = max(lidc, 1.02 - abs(ph - 0.08) / 0.08 * (1.02 - max(lidc, 0)))
    big = 1.15 if mood in ('shock', 'chomp_frozen') else 1.0
    erx, ery = R2 * 0.235 * big, R2 * 0.27 * big
    eyes = []
    for side in (-1, 1):
        ex, ey = cx + side * R2 * 0.33 + look[0] * R2 * 0.04, cy - R2 * 0.12 + look[1] * R2 * 0.03
        eyes.append((ex, ey, erx, ery))
        _eye(lay, ex, ey, erx, ery, lidc, k, side, max(3, int(R2 * 0.045)))
    d = ImageDraw.Draw(lay)
    W2 = lambda f: max(2, int(R2 * f))
    my = cy + R2 * 0.46; mw = R2 * 0.26
    if talk > 0.05:
        op = mw * (0.25 + 0.9 * clamp(talk))
        d.ellipse((cx - mw * 0.7, my - op * 0.45, cx + mw * 0.7, my + op * 0.75), fill=(90, 20, 30, 255), outline=(0, 0, 0, 255), width=W2(0.04))
        d.ellipse((cx - mw * 0.38, my + op * 0.25, cx + mw * 0.38, my + op * 0.7), fill=(220, 90, 100, 255))
    elif mood == 'shock':
        d.ellipse((cx - mw * 0.35, my - mw * 0.3, cx + mw * 0.35, my + mw * 0.5), fill=(90, 20, 30, 255), outline=(0, 0, 0, 255), width=W2(0.04))
    elif mood == 'sad':
        d.arc((cx - mw * 0.8, my + mw * 0.1, cx + mw * 0.8, my + mw * 1.2), 205, 335, fill=(0, 0, 0, 255), width=W2(0.05))
    elif mood in ('chomp', 'chomp_frozen'):
        op = mw * (1.5 if mood == 'chomp_frozen' else (0.3 + 1.3 * abs(math.sin(t * 9))))
        d.ellipse((cx - mw * 1.1, my - op * 0.5, cx + mw * 1.1, my + op * 0.8), fill=(90, 20, 30, 255), outline=(0, 0, 0, 255), width=W2(0.045))
        d.rectangle((cx - mw * 0.5, my - op * 0.5, cx + mw * 0.5, my - op * 0.5 + max(2, op * 0.18)), fill=WHITE + (255,))
    elif mood == 'happy':
        d.arc((cx - mw * 0.55, my - mw * 0.7, cx + mw * 0.55, my + mw * 0.25), 25, 155, fill=(0, 0, 0, 255), width=W2(0.045))
    _acc_face(d, iso, cx, cy, R2, lw, eyes, t)
    _acc_front(d, iso, cx, cy, R2, lw, t)
    # contorno blanco de pegatina alrededor de toda la silueta
    al = np.asarray(lay.getchannel('A'))
    ks = max(3, int(Rw * 0.16)) | 1
    dil = _cv2.dilate(al, _cv2.getStructuringElement(_cv2.MORPH_ELLIPSE, (ks, ks)))
    dil = _cv2.GaussianBlur(dil, (3, 3), 0)
    st = Image.new('RGBA', lay.size, (255, 255, 255, 0)); st.putalpha(Image.fromarray(dil))
    st.alpha_composite(lay); lay = st
    if iced > 0:
        ice = Image.new('RGBA', lay.size, (0, 0, 0, 0)); idd = ImageDraw.Draw(ice)
        a = int(255 * clamp(iced))
        pad = R2 * 0.26
        idd.rounded_rectangle((o - pad, o - pad, o + 2 * R2 + pad, o + 2 * R2 + pad), int(R2 * 0.35), fill=(190, 230, 255, int(a * 0.55)), outline=(255, 255, 255, a), width=W2(0.06))
        idd.line((o - pad * 0.3, o + R2 * 0.2, o + R2 * 0.5, o - pad * 0.3), fill=(255, 255, 255, int(a * 0.8)), width=W2(0.08))
        idd.line((o + R2 * 0.1, o + R2 * 0.75, o + R2 * 0.9, o - pad * 0.1), fill=(255, 255, 255, int(a * 0.5)), width=W2(0.05))
        lay = Image.alpha_composite(lay, ice)
    if abs(rot) > 0.3:
        lay = lay.rotate(rot, resample=Image.BICUBIC)
    fw, fh = max(2, int(lay.width / S * sx)), max(2, int(lay.height / S * sy))
    lay = lay.resize((fw, fh), Image.LANCZOS)
    if shadow and R > 20:
        sw, sh = int(2 * R * 0.9 * sx), int(R * 0.32)
        sm = _shadow_img(sw, sh)
        gy = y + R * sy * 1.04
        img.paste((0, 0, 0), (int(x - sm.width / 2), int(gy - sm.height / 2)), sm)
    img.paste(lay, (int(x - fw / 2), int(y - fh / 2)), lay)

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
    camkey(0.02, CAM_WORLD1, T('h3') - 0.1)
    # --- GANCHO
    el('title', T('h1'), T('h4') - 0.2, l1='¿DE QUIÉN ES', l2='LA ANTÁRTIDA?', t_l1=KW('h1', 'quién') - 0.2, t_l2=KW('h1', 'antártida') - 0.15, t_small=T('h2'))
    t2 = KW('h2', 'siete')
    ring = {}
    for iso in SEVEN:
        a, b = CLAIMS[{'AUS': 'AUS1'}.get(iso, iso)]
        lon = (a + b) / 2 if iso != 'AUS' else 90
        ring[iso] = ('m', lon, -50, 40)
    layout(t2, ring)
    ring2 = dict(ring); ring2.update({'ARG': ('m', -48, -60, 44), 'CHL': ('m', -75, -62, 44), 'GBR': ('m', -60, -55, 44)})
    tm = KW('h2', 'tres')
    layout(tm - 0.2, ring2)
    for i in ('ARG', 'CHL', 'GBR'): mood(tm, i, 'angry')
    el('pill', tm, T('h3') - 0.2, text='3 PAÍSES · EL MISMO TROZO')
    FLASH.append((tm, E('h2') + 0.3)); SLOT_SHOW.update({'ARG': tm - 0.1, 'CHL': tm - 0.1, 'GBR': tm - 0.1})
    camkey(T('h3') - 0.3, CAM_FULL, 1.2)
    layout(KW('h3', 'duelos') - 0.2, {'ARG': ('s', 620, 560, 110), 'GBR': ('s', 1300, 560, 110)})
    for i in ('ARG', 'GBR'): mood(KW('h3', 'duelos'), i, 'angry')
    el('vs', KW('h3', 'duelos'), KW('h3', 'gana') - 0.1, y=560)
    el('pill', KW('h3', 'reales'), KW('h3', 'gana') - 0.1, text='DUELOS 1 CONTRA 1 · CON HECHOS REALES')
    tg = KW('h3', 'gana')
    mood(tg, 'ARG', 'chomp'); mood(tg, 'GBR', 'shock')
    layout(KW('h3', 'come'), {'ARG': ('s', 900, 560, 150), 'GBR': ('s', 1180, 560, 60)})
    layout(KW('h3', 'pierde'), {'ARG': ('s', 960, 560, 160)})
    POPS.extend([KW('h3', 'come'), KW('h3', 'come') + 0.25])
    el('pill', KW('h3', 'come'), E('h3') + 0.2, text='¡EL QUE GANA SE COME EL TROZO DEL OTRO!')
    mood(T('h4'), 'ARG', 'happy')
    layout(T('h4'), dict(ring))
    el('pill', KW('h4', 'siete'), E('h4'), text='7 PAÍSES · 6 DUELOS · 1 CONTINENTE')
    layout(KW('h4', 'empezamos'), {})
    for i in ('ARG', 'CHL', 'GBR'): mood(KW('h4', 'empezamos'), i, 'happy')
    HIDE_AGAIN.append((E('h4'), KW('p_GBR', 'reino')))

    # --- PRESENTACIÓN
    camkey(T('p0') - 1.0, CAM_FULL, 1.4)
    ring7 = {}
    for i, iso in enumerate(SEVEN):
        a = -150 + i * 300 / 6
        ring7[iso] = ('s', 960 + 560 * math.cos(math.radians(a)), 560 + 380 * math.sin(math.radians(a)), 70)
    layout(T('p0') - 0.2, ring7)
    for iso in SEVEN: mood(T('p0') - 0.2, iso, 'happy')
    for i, iso in enumerate(SEVEN): IMP_PRE.append(dict(t=T('p0') + 0.1 + i * 0.12, kind='hop', s=0, iso=iso))
    for i, iso in enumerate(SEVEN): IMP_PRE.append(dict(t=KW('p0', 'pizza') + i * 0.08, kind='hop', s=0, iso=iso))
    el('badge', T('p0') - 0.6, T('p_rules') - 0.5, text='LOS 7 ASPIRANTES')
    el('pill', KW('p0', 'pizza') - 0.1, T('p_GBR') - 0.1, text='🍕' if False else 'CADA UNO PIDE SU PORCIÓN')
    intro = [('GBR', 'p_GBR', 'reino', '1,7 MILLONES DE KM² · DESDE 1908', 'c_GBR1'),
             ('ARG', 'p_ARG', 'argentina', 'CASI 1 MILLÓN DE KM² · DESDE 1943', 'c_ARG1'),
             ('CHL', 'p_CHL', 'chile', '1,25 MILLONES DE KM² · DESDE 1940', 'c_CHL1'),
             ('NOR', 'p_NOR', 'noruega', 'CASI 3 MILLONES DE KM² · SIN LÍMITE AL SUR', 'c_NOR1'),
             ('AUS', 'p_AUS', 'australia', '5,9 MILLONES DE KM² · EL 42 %', 'c_AUS1'),
             ('NZL', 'p_NZL', 'nueva', '450.000 KM² · MAR DE ROSS · DESDE 1923', 'c_NZL1'),
             ('FRA', 'p_FRA', 'francia', 'TIERRA ADELIA · EL TROZO MÁS PEQUEÑO', 'c_FRA1')]
    shown = {}
    order = [x[1] for x in intro]
    for k, (iso, lid, w, sub, cl) in enumerate(intro):
        tt = KW(lid, w)
        slots = ['AUS1', 'AUS2'] if iso == 'AUS' else [iso]
        for s in slots: SLOT_SHOW[s] = tt
        POPS.append(tt)
        lon, lat = HOME[iso]
        if lid != 'p_ARG' and lid != 'p_CHL':
            camkey(tt - 0.75, cam_m(lon, lat + 4, 24 if iso not in ('FRA',) else 30), 1.05)
        else:
            camkey(tt - 0.6, cam_m(-62, -72, 28), 1.0)
        shown = {kk: ('m', HOME[kk][0], HOME[kk][1], 40 if kk != 'FRA' else 32) for kk in shown}
        shown[iso] = ('m', lon, lat, 72)
        layout(tt, dict(shown))
        tend = T(order[k + 1]) - 0.2 if k + 1 < len(order) else E(cl) + 0.2
        if iso == 'CHL': tend = T('p_over') - 0.2
        el('card', tt, tend, iso=iso, name=NAME[iso], sub=sub)
        el('mtag', tt, E('p_FRA') + 0.6, text=NAME[iso], lon=LABP[iso][0], lat=LABP[iso][1])
    mood(T('c_CHL1'), 'CHL', 'angry'); mood(T('c_CHL1'), 'ARG', 'angry')
    # península
    camkey(KW('p_over', 'península') - 0.45, CAM_PEN, 1.2)
    b = dict(shown); b.update({'ARG': ('m', -48, -66, 60), 'CHL': ('m', -78, -68, 60), 'GBR': ('m', -62, -72, 60)})
    layout(KW('p_over', 'pisan') - 0.3, b)
    for i in ('ARG', 'CHL', 'GBR'): mood(KW('p_over', 'pisan'), i, 'angry')
    FLASH.append((KW('p_over', 'pisan'), E('p_over') + 0.3))
    
    el('pill', KW('p_over', 'argentina'), E('p_over') + 0.3, text='¡3 PAÍSES RECLAMAN LO MISMO!')
    base7 = {kk: ('m', HOME[kk][0], HOME[kk][1], 40 if kk != 'FRA' else 32) for kk in SEVEN}
    layout(T('p_NOR') - 0.2, {kk: v for kk, v in base7.items() if kk in ('GBR', 'ARG', 'CHL', 'NOR')} | {'NOR': ('m', HOME['NOR'][0], HOME['NOR'][1], 72)})
    for i in ('ARG', 'CHL', 'GBR'): mood(T('p_NOR'), i, 'happy')
    camkey(KW('p_MBL', 'trozo') - 0.45, CAM_MBL, 1.2)
    SLOT_SHOW['MBL'] = KW('p_MBL', 'trozo')
    layout(T('p_MBL') - 0.2, dict(base7))
    el('mtag', KW('p_MBL', 'marie'), E('p_MBL') + 0.4, text='TIERRA DE MARIE BYRD · SIN DUEÑO', lon=-120, lat=-80)
    el('pill', KW('p_MBL', 'tierra', 1), E('p_MBL') + 0.3, text='LA TIERRA SIN DUEÑO MÁS GRANDE DEL PLANETA')
    camkey(T('p_rules') - 0.6, CAM_TOUR, 1.3)
    el('ladder', T('p_rules'), 1e9)
    el('rules', KW('p_rules', 'reglas'), E('p_rules') + 0.6)

    # --- DUELOS
    D = [
        dict(n=1, a='FRA', b='NZL', win='NZL', lose='FRA', title='DUELO 1 · LOS PEQUEÑOS', intro=['c_FRA2', 'c_NZL2'],
             asaltos=[('d1a1', '¿QUIÉN LLEGÓ ANTES?', 'FRA', 'd1a1b', 'asalto'),
                      ('d1a2', '¿QUIÉN LA RECLAMÓ ANTES?', 'NZL', 'd1a2', 'asalto'),
                      ('d1a3', 'LA MAYOR HAZAÑA', 'NZL', 'd1r', 'dos')],
             stats=[('d1a1', 'francés', 'FRA', '1840 · TIERRA ADELIA'), ('d1a2', 'zelanda', 'NZL', '1923'), ('d1a2', 'francia', 'FRA', '1924'),
                    ('d1a3', 'tractores', 'NZL', 'EVEREST + POLO SUR')],
             photos=[('d1a1', 'durv', 'durville', 'DUMONT D\'URVILLE · 1840'), ('d1a1b', 'pingüinos', 'penguin', 'PINGÜINO ADELIA'),
                     ('d1a3', 'jílari', 'hillary', 'EDMUND HILLARY'), ('d1a3', 'tractores', 'tractores', 'AL POLO EN TRACTOR · 1958')],
             cameo=[], end='d1r'),
        dict(n=2, a='NZL', b='AUS', win='AUS', lose='NZL', title='DUELO 2 · LOS VECINOS', intro=['c_AUS2'],
             asaltos=[('d2a1', '¿QUIÉN PIDE MÁS?', 'AUS', 'd2a1', 'asalto'),
                      ('d2a2', '¿QUIÉN ES LA PUERTA DE ENTRADA?', 'NZL', 'd2a2', 'asalto'),
                      ('d2a3', 'LA HISTORIA MÁS DURA', 'AUS', 'd2a3b', 'asalto')],
             stats=[('d2a1', 'australia', 'AUS', '5,9 M KM²'), ('d2a1', 'zelanda', 'NZL', '0,45 M KM²'),
                    ('d2a2', 'christchurch', 'NZL', 'CHRISTCHURCH'), ('d2a3', 'ciento', 'AUS', '+150 KM SOLO')],
             photos=[('d2a2', 'christchurch', 'christchurch', 'AEROPUERTO DE CHRISTCHURCH'), ('d2a3', 'móson', 'mawson', 'DOUGLAS MAWSON · 1912'),
                     ('d2a3b', 'base', 'mawson_base', 'BASE MAWSON · DESDE 1954')],
             cameo=[], end='d2r'),
        dict(n=3, a='AUS', b='NOR', win='NOR', lose='AUS', title='DUELO 3 · EL GIGANTE CONTRA EL VIKINGO', intro=['c_NOR2'],
             asaltos=[('d3a1', '¿QUIÉN LA RECLAMÓ ANTES?', 'AUS', 'd3a1b', 'asalto'),
                      ('d3a2', '¿QUIÉN LA PISÓ PRIMERO?', 'NOR', 'd3a2', 'asalto'),
                      ('d3a3', '¿QUIÉN LLEGÓ PRIMERO AL POLO?', 'NOR', 'd3r', 'asalto')],
             stats=[('d3a1', 'australia', 'AUS', '1933'), ('d3a1', 'noruega', 'NOR', '1939'), ('d3a1', 'cinco', 'NOR', '5 DÍAS ANTES QUE LOS NAZIS'),
                    ('d3a2', 'noventa', 'NOR', 'CABO ADARE · 1895'), ('d3a3', 'catorce', 'NOR', '14/12/1911')],
             photos=[('d3a3', 'ámundsen', 'amundsen_polo', 'AMUNDSEN EN EL POLO · 1911'), ('d3a3b', 'scot', 'scott_polo', 'SCOTT, 34 DÍAS DESPUÉS')],
             cameo=[('c_GBR2', 'GBR')], end='d3r'),
        dict(n=4, a='NOR', b='GBR', win='GBR', lose='NOR', title='DUELO 4 · LA REVANCHA DE 1911', intro=['c_GBR3'],
             asaltos=[('d4a1', '¿QUIÉN LA VIO PRIMERO?', 'GBR', 'd4a1c', 'asalto'),
                      ('d4a2', '¿QUIÉN TIENE MÁS?', 'NOR', 'd4a2', 'asalto'),
                      ('d4a3', '¿QUIÉN LA RECLAMÓ PRIMERO DE TODOS?', 'GBR', 'd4a3', 'asalto')],
             stats=[('d4a1', 'británico', 'GBR', '30/01/1820'), ('d4a2', 'mitad', 'NOR', '+50 % DEL CONTINENTE'), ('d4a3', 'ocho', 'GBR', '1908')],
             photos=[('d4a1b', 'ruso', 'bellingshausen', 'BELLINGSHAUSEN · 27/01/1820')],
             cameo=[('c_RUS1', 'RUS')], end='d4r'),
        dict(n=5, a='GBR', b='CHL', win='CHL', lose='GBR', title='DUELO 5 · EL IMPERIO CONTRA EL VECINO', intro=['c_CHL2'],
             asaltos=[('d5a1', '¿QUIÉN ESTÁ MÁS CERCA?', 'CHL', 'd5a1', 'asalto'),
                      ('d5a2', 'EL DESCUBRIMIENTO MÁS IMPORTANTE', 'GBR', 'd5a2b', 'asalto'),
                      ('d5a3', '¿QUIÉN SALVÓ A QUIÉN?', 'CHL', 'd5r', 'asalto')],
             stats=[('d5a1', 'trece', 'GBR', '13.000 KM'), ('d5a1', 'ochocientos', 'CHL', '800 KM'),
                    ('d5a2', 'ozono', 'GBR', 'AGUJERO DE OZONO · 1985'), ('d5a3b', 'veintidós', 'CHL', '22 DE 22 VIVOS')],
             photos=[('d5a2', 'halley', 'halley', 'BASE HALLEY'), ('d5a3', 'sháckleton', 'endurance', 'EL ENDURANCE DE SHACKLETON'),
                     ('d5a3b', 'pardo', 'pardo', 'PILOTO LUIS PARDO · 1916')],
             cameo=[], end='d5r'),
    ]
    out = set()
    for dd in D:
        duel(dd, out)
        out.add(dd['lose'])
    final(out)

HIDE_AGAIN = []
DUELAB = []
DUELS = []       # periodos en modo duelo: (t_in, t_out)
BENCH = []       # (t, iso) entra a la grada
SHOUT = []
LADDER = []      # (t, campeón, eliminado)
RESET_T = [1e9]
LABP = {'GBR': (-38, -64), 'NZL': (185, -70), 'FRA': (139, -64), 'AUS': (95, -66), 'NOR': (12, -66), 'CHL': (-85, -66), 'ARG': (-52, -64)}
NAME = {'ARG': 'ARGENTINA', 'GBR': 'REINO UNIDO', 'CHL': 'CHILE', 'NOR': 'NORUEGA', 'FRA': 'FRANCIA', 'NZL': 'NUEVA ZELANDA', 'AUS': 'AUSTRALIA', 'USA': 'EE. UU.', 'RUS': 'RUSIA', 'TRA': 'TRATADO'}
OWNED = {k: ([k] if k != 'AUS' else ['AUS1', 'AUS2']) for k in ['ARG', 'GBR', 'CHL', 'NOR', 'FRA', 'NZL', 'AUS']}

def tour_dict(out):
    return {k: ('m', HOME[k][0], HOME[k][1], 40 if k != 'FRA' else 32) for k in SEVEN if k not in out}

def duel(dd, out):
    a, b = dd['a'], dd['b']
    first = 'd%d' % dd['n']
    tin = T(first) - 0.35
    tout = KW(dd['end'], 'come') - 0.05
    DUELS.append((tin, tout)); DUELAB.append((tin, tout, a, b))
    L = {}
    L[a] = ('s', 380, 600, 140); L[b] = ('s', 1540, 600, 140)
    layout(tin, dict(L))
    for i in (a, b): mood(tin, i, 'angry')
    el('badge', tin, T(dd['asaltos'][0][0]) - 0.1, text=dd['title'])
    el('mtagS', tin + 0.2, tout - 0.1, text=NAME[a], x=380, y=420); el('mtagS', tin + 0.2, tout - 0.1, text=NAME[b], x=1540, y=420)
    el('vs', tin, T(dd['asaltos'][0][0]) - 0.1, y=430)
    # asaltos
    pts = []; sa = sb = 0
    for i, (lid, q, w, vid, vw) in enumerate(dd['asaltos']):
        t0 = T(lid)
        t1 = T(dd['asaltos'][i + 1][0]) - 0.1 if i + 1 < len(dd['asaltos']) else tout
        el('badge', t0, t1, text=f'ASALTO {i + 1}: {q}', small=True)
        if w == a: sa += 1
        else: sb += 1
        tv = (KW(vid, vw, -1) if vw == 'asalto' else KW(vid, vw)) if vw else E(vid) - 0.4
        if vid == dd['end']: tv = KW(vid, 'gana') if 'gana' in LN[vid]['say'].lower() else T(vid)
        pts.append((tv, sa, sb))
        mood(tv, w, 'happy'); mood(tv, b if w == a else a, 'sad')
        if i + 1 < len(dd['asaltos']):
            mood(t1 + 0.1, a, 'angry'); mood(t1 + 0.1, b, 'angry')
    el('score', T(dd['asaltos'][0][0]), tout, pts=pts, a=a, b=b)
    add_stats([(KW(lid, w), side, txt) for lid, w, side, txt in dd['stats']], a, tout - 0.1)
    ph = dd['photos']
    for i, (lid, w, key, cap) in enumerate(ph):
        tt = KW(lid, w)
        nxt = KW(ph[i + 1][0], ph[i + 1][1]) - 0.15 if i + 1 < len(ph) else None
        # la foto se queda hasta la siguiente foto o el final de su asalto
        lim = None
        for j, (al, *_r) in enumerate(dd['asaltos']):
            if T(al) > tt + 0.3: lim = T(al) - 0.15; break
        t1 = min([x for x in (nxt, lim, tout - 0.1) if x])
        el('photo', tt, t1, key=key, cap=cap)
    for lid, iso in dd['cameo']:
        L2 = dict(L); L2[iso] = ('s', 960, 905, 85)
        layout(T(lid) - 0.3, L2); layout(E(lid) + 0.3, dict(L))
        mood(T(lid), iso, 'sad' if iso == 'GBR' else 'happy')
    win, lose = dd['win'], dd['lose']
    el('banner', KW(dd['end'], 'gana') if 'gana' in LN[dd['end']]['say'].lower() else T(dd['end']), tout, text=f"¡GANA {NAME[win]}!")
    # vuelta al mapa: se come el trozo
    camkey(tout - 0.3, CAM_TOUR, 0.6)
    lon, lat = HOME[lose]
    L2 = tour_dict(out | {lose})
    L2[win] = ('m', lon, lat - 2, 110)
    layout(tout, L2)
    mood(tout, win, 'chomp'); mood(tout + 2.2, win, 'happy')
    layout(tout + 2.3, tour_dict(out | {lose}))
    slots = []
    for k, v in OWNED.items():
        if k == lose: slots = list(v)
    OWNED[win] = OWNED[win] + slots; OWNED[lose] = []
    for s in slots: CONQ.append((tout + 0.35, 1.5, s, win))
    POPS.extend([tout + 0.4, tout + 0.9, tout + 1.4])
    LADDER.append((tout + 0.3, win, lose))
    BENCH.append((tout, lose))

def add_stats(st, a, tend):
    st = sorted(st)
    for i, (tt, side, txt) in enumerate(st):
        nx = [x[0] for x in st[i + 1:] if x[1] == side]
        el('stat', tt, (nx[0] - 0.2) if nx else tend, iso=side, text=txt, x=380 if side == a else 1540)

def final(out):
    a, b = 'CHL', 'ARG'
    tin = T('d6') - 0.35; tout = T('c_TRA') - 0.1
    DUELS.append((tin, tout)); DUELAB.append((tin, tout, a, b))
    L = {a: ('s', 380, 600, 140), b: ('s', 1540, 600, 140)}
    layout(tin, dict(L))
    for i in (a, b): mood(tin, i, 'angry')
    el('badge', tin, T('d6a1') - 0.1, text='GRAN FINAL · CHILE VS ARGENTINA')
    el('mtagS', tin + 0.2, T('f1') + 0.2, text=NAME[a], x=380, y=420); el('mtagS', tin + 0.2, T('f1') + 0.2, text=NAME[b], x=1540, y=420)
    el('vs', tin, T('d6a1') - 0.1, y=430)
    el('pill', KW('d6', 'cuatro'), T('d6a1') - 0.1, text='LA FINAL, A 4 ASALTOS')
    A = [('d6a1', '¿QUIÉN LLEVA MÁS TIEMPO ALLÍ?', 'd6a1b', 'asalto', 0, 1),
         ('d6a2', '¿QUIÉN LA RECLAMÓ ANTES?', 'd6a2', 'asalto', 1, 1),
         ('d6a3', '¿QUIÉN HA NACIDO ALLÍ?', 'd6a3b', 'asalto', 1, 2),
         ('d6a4', '¿QUIÉN LLEVÓ ANTES A SU PRESIDENTE?', 'c_CHL6', None, 2, 2)]
    pts = []
    for i, (lid, q, vid, vw, sa, sb) in enumerate(A):
        t1 = T(A[i + 1][0]) - 0.1 if i + 1 < len(A) else T('f1') - 0.1
        el('badge', T(lid), t1, text=f'ASALTO {i + 1}: {q}', small=True)
        tv = (KW(vid, vw, -1) if vw == 'asalto' else KW(vid, vw)) if vw else T(vid)
        pts.append((tv, sa, sb))
    el('badge', T('f1'), tout, text='¡EMPATE EN LA FINAL!')
    el('score', T('d6a1'), tout, pts=pts, a=a, b=b)
    mood(pts[0][0], b, 'happy'); mood(pts[0][0], a, 'sad')
    mood(T('d6a2'), a, 'angry'); mood(T('d6a2'), b, 'angry')
    mood(pts[1][0], a, 'happy'); mood(pts[2][0], b, 'happy'); mood(pts[2][0], a, 'sad')
    mood(KW('d6a4', 'gabriel'), a, 'happy'); mood(KW('d6a4', 'gabriel'), b, 'sad'); mood(T('f1'), a, 'angry'); mood(T('f1'), b, 'angry')
    add_stats([(KW(lid, w), side, txt) for lid, w, side, txt in [('d6a1', 'veintidós', b, 'ORCADAS · DESDE 1904'), ('d6a2', 'chile', a, '1940'), ('d6a2', 'argentina', b, '1943'),
                              ('d6a3', 'emilio', b, 'EMILIO PALMA · 1978'), ('d6a3b', 'ocho', b, '8 DE 11 BEBÉS'), ('d6a3b', 'tres', a, '3 DE 11 BEBÉS'),
                              ('d6a4', 'gabriel', a, '1948 · PRIMER PRESIDENTE')]], a, T('f1') - 0.1)
    for lid, w, key, cap, t1 in [('d6a1', 'orcadas', 'orcadas', 'BASE ORCADAS', T('d6a2') - 0.15),
                                 ('d6a3', 'esperanza', 'esperanza', 'BASE ESPERANZA', T('d6a4') - 0.15),
                                 ('d6a4', 'gabriel', 'gvidela', 'GONZÁLEZ VIDELA · 1948', T('f1') - 0.15)]:
        el('photo', KW(lid, w), t1, key=key, cap=cap)
    # se acercan, abren la boca...
    layout(T('f1') + 0.3, {a: ('s', 640, 600, 165), b: ('s', 1280, 600, 165)})
    layout(T('f2'), {a: ('s', 800, 600, 180), b: ('s', 1120, 600, 180)})
    mood(KW('f2', 'boca'), a, 'chomp'); mood(KW('f2', 'boca'), b, 'chomp')
    el('pill', KW('f2', 'aparece'), tout, text='...')
    # el Tratado
    tt = T('c_TRA')
    camkey(tt - 0.2, CAM_FULL, 0.8)
    L3 = {k: ('m', HOME[k][0], HOME[k][1], 44 if k != 'FRA' else 36) for k in SEVEN}
    L3['TRA'] = ('s', 1560, 520, 175)
    layout(tt - 0.15, dict(L3))
    for k in SEVEN: mood(tt, k, 'shock')
    mood(tt, 'TRA', 'angry')
    POPS.append(tt - 0.15)
    BENCH.append((tt - 0.15, 'CLEAR'))
    LADDER.append((tt - 0.15, 'HIDE', None))
    RESET_T[0] = KW('f3', 'tratado') + 0.2
    el('treaty', KW('f3', 'uno'), E('f5') + 0.4, rows=[(KW('f3', 'doce'), '12', 'PAÍSES FIRMANTES · 1959'), (KW('f4', 'cuatro'), '4', 'ARTÍCULO 4: TODO CONGELADO'),
                                                     (KW('f5', 'ejércitos'), '0', 'EJÉRCITOS Y BOMBAS'), (KW('f5', 'minas'), '0', 'MINAS (DESDE 1991)')])
    L4 = dict(L3); L4.pop('TRA')
    layout(T('f3') + 0.2, dict(L4))
    for k in SEVEN: mood(T('f3') + 0.2, k, 'sad')
    FROST.append((KW('f4', 'congeladas'), E('f4') + 0.8)); POPS.append(KW('f4', 'congeladas'))
    L5 = dict(L4); L5['USA'] = ('s', 1450, 560, 90)
    layout(T('c_USA1') - 0.2, dict(L5)); L5['RUS'] = ('s', 1700, 600, 90); layout(T('c_RUS2') - 0.2, dict(L5))
    layout(E('c_RUS2') + 0.4, dict(L4))
    el('pill', KW('f6', 'cincuenta'), E('f6') + 0.3, text='HOY: 58 PAÍSES')
    tf = KW('f7', 'congelados')
    FREEZE_T[0] = tf; POPS.append(tf)
    for k in SEVEN: mood(tf, k, 'chomp_frozen')
    layout(tf - 0.6, {k: ('m', HOME[k][0], HOME[k][1], 62 if k != 'FRA' else 50) for k in SEVEN})
    el('pill', KW('f7', 'dos', 0) if 'dos' in LN['f7']['say'].lower() else tf + 2, E('f7') + 0.3, text='2048: SE PODRÁ REVISAR LA MINERÍA')
    el('endcard', T('e1') - 0.2, 1e9, t_box=KW('e2', 'nadie'), t_duel=KW('e2', 'seis'), t_tie=KW('e2', 'final'))
    el('cta', KW('e3', 'quién') - 0.2, 1e9)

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
    dq = duel_now(t)
    if dk > 0 and dq:
        duel_bg(img, t, dk, dq[0], dq[1], dq[2])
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
        pass
        if e['kind'] == 'wheel' and e['t0'] <= t <= e['t1'] + 0.4:
            wheel(img, t, e)
        if e['kind'] == 'vs' and e['t0'] <= t <= e['t1'] + 0.3:
            k = pop_k(t, e['t0'], e['t1'])
            fn, w, h = text_box('VS', 90, YEL, INK, pad=(30, 6), r=30)
            scaled(img, 960, e.get('y', 430), k, fn, w, h)
        pass
        if e['kind'] == 'argflag' and t >= e['t0']:
            argflag(img, t, e, cam)
    # bolitas
    pos = balls_at(t, cam)
    talker, line = iso_talking(t)
    tpos = pos.get(talker) if talker else None
    bench = bench_list(t)
    bset = {iso for _, iso in bench}
    shout_iso = [s for s in SHOUT if s[0] <= t <= s[1]]
    mpos = {}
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
        iced = ease((t - FREEZE_T[0]) / 0.5) if (t >= FREEZE_T[0] and iso not in ('ANT', 'TRA', 'USA', 'RUS')) else 0
        mdx, mdy, msx, msy, mrot = ball_motion(iso, t, R, talk) if iced <= 0 else (0, 0, 1, 1, 0)
        mpos[iso] = (x + mdx, y + mdy, R)
        draw_ball(img, x + mdx, y + mdy, R, iso, t, look=look, talk=talk, mood=mood_at(iso, t), iced=iced, blink_off=hash(iso) % 37 / 10, sx=msx, sy=msy, rot=mrot)
    bursts(img, t, mpos)
    img = apply_cam(img, t)
    # grada
    if bench:
        draw_bench(img, t, bench, talker)
    for e in EL:
        if e['kind'] == 'ladder' and t >= e['t0']:
            ladder(img, t, 1 - dk)
        if e['kind'] == 'score' and e['t0'] <= t <= e['t1'] + 0.3:
            score(img, t, e)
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
        elif k == 'photo': photo(img, t, e)
        elif k == 'endcard': endcard(img, t, e)
    # bocadillo
    if talker and line:
        if talker in pos or talker in bset:
            bx, by, bR = pos.get(talker, (0, 0, 0))
            for s0, s1, iso in shout_iso:
                if iso == talker: bx, by, bR = bench_pos(t, talker, bench)
            if bR > 8: bubble(img, t, line, bx, by, bR)
    wipe(img, t)
    flash(img, t)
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
        shadow_rr(lay, (10, 10, 590, 560), CREAM, r=24, border=INK, bw=5)
        d = ImageDraw.Draw(lay)
        d.rounded_rectangle((10, 10, 590, 110), 24, fill=DARK)
        d.rectangle((10, 80, 590, 110), fill=DARK)
        d.text((300, 50), 'TRATADO ANTÁRTICO', font=font(42), fill=YEL, anchor='mm')
        d.text((300, 92), '1 DE DICIEMBRE DE 1959 · WASHINGTON', font=font(22, 'SemiBold'), fill=WHITE, anchor='mm')
        for i, (tt, n, txt) in enumerate(e['rows']):
            if t < tt: continue
            kk = back((t - tt) / 0.35)
            y = 170 + i * 105
            x = 40 - (1 - kk) * 60
            d.ellipse((x, y - 34, x + 68, y + 34), fill=YEL, outline=INK, width=4)
            d.text((x + 34, y), n, font=font(40), fill=INK, anchor='mm')
            d.text((x + 90, y), txt, font=font(29), fill=INK, anchor='lm')
    scaled(img, 1580, 600, k, fn, 610, 580)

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
    rows = ['DUELOS 1 CONTRA 1', '3 ASALTOS: GANA EL QUE SUME 2', 'EL GANADOR SE COME EL TROZO']
    def fn(lay):
        shadow_rr(lay, (10, 10, 700, 250), DARK, r=22, border=WHITE, bw=4)
        d = ImageDraw.Draw(lay)
        for i, r in enumerate(rows):
            d.text((40, 60 + i * 70), f'{i + 1}. {r}', font=font(32), fill=YEL if i == 1 else WHITE, anchor='lm')
    scaled(img, 560, 900, k, fn, 720, 270)

# --- escalera "rey de la pista"
LORDER = ['FRA', 'NZL', 'AUS', 'NOR', 'GBR', 'CHL', 'ARG']
def ladder_state(t):
    champ = None; out = []; hide = 1e9
    for tt, w, l in LADDER:
        if w == 'HIDE': hide = min(hide, tt); continue
        if tt > t: break
        champ = w; out.append(l)
    return champ, out, hide

def ladder(img, t, vis):
    e0 = [e for e in EL if e['kind'] == 'ladder'][0]
    champ, out, hide = ladder_state(t)
    k = pop_k(t, e0['t0'], hide, 0.5, 0.4) * vis
    if k <= 0.01: return
    lay = Image.new('RGBA', (460, 640), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    shadow_rr(lay, (10, 10, 440, 620), CREAM, r=26, border=INK, bw=5)
    d.text((225, 52), 'REY DE LA PISTA', font=font(34), fill=INK, anchor='mm')
    d.text((225, 88), 'EL QUE GANA SE QUEDA', font=font(20, 'SemiBold'), fill=(110, 110, 120), anchor='mm')
    nxt = None
    for iso in LORDER:
        if iso not in out and iso != champ and nxt is None and champ is not None: nxt = iso
    for i, iso in enumerate(LORDER):
        y = 135 + i * 68
        x = 50 + i * 14
        fl = flag_img(iso).resize((72, 54), Image.LANCZOS)
        if iso in out: fl = Image.blend(fl, Image.new('RGB', fl.size, (200, 200, 200)), 0.65)
        rowc = YEL if iso == champ else ((235, 235, 225) if iso not in out else (215, 215, 215))
        d.rounded_rectangle((x - 8, y - 4, 420, y + 58), 14, fill=rowc, outline=INK, width=3)
        lay.paste(fl, (x, y))
        d.rectangle((x, y, x + 72, y + 54), outline=INK, width=2)
        col = (140, 140, 140) if iso in out else INK
        d.text((x + 88, y + 27), NAME[iso], font=font(26 if len(NAME[iso]) < 12 else 22), fill=col, anchor='lm')
        if iso in out:
            d.line((x + 84, y + 28, 405, y + 28), fill=(200, 50, 50), width=4)
        if iso == champ:
            cx = 395; cy = y + 27
            d.polygon([(cx - 20, cy + 12), (cx - 20, cy - 8), (cx - 10, cy + 2), (cx, cy - 14), (cx + 10, cy + 2), (cx + 20, cy - 8), (cx + 20, cy + 12)], fill=(255, 180, 0), outline=INK)
    sc = k * 0.92
    lay = lay.resize((int(lay.width * sc), int(lay.height * sc)), Image.BILINEAR)
    img.paste(lay, (int(1900 - lay.width), int(150)), lay)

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
        shadow_rr(lay, (10, 10, 470, 150), DARK, r=26, border=WHITE, bw=5)
        dd = ImageDraw.Draw(lay)
        f1 = flag_img(e['a']).resize((84, 63), Image.LANCZOS); f2 = flag_img(e['b']).resize((84, 63), Image.LANCZOS)
        lay.paste(f1, (36, 48)); lay.paste(f2, (360, 48))
        dd.rectangle((36, 48, 120, 111), outline=WHITE, width=3); dd.rectangle((360, 48, 444, 111), outline=WHITE, width=3)
        dd.text((240, 82), f'{a} - {b}', font=font(96), fill=YEL, anchor='mm')
    scaled(img, 960, 215, k * bump, fn, 490, 170)

_photo = {}
def photo_img(key):
    if key not in _photo:
        import glob
        f = (glob.glob(D + f'fotos/{key}.*') or [None])[0]
        _photo[key] = Image.open(f).convert('RGB') if f else None
    return _photo[key]

def photo(img, t, e):
    if t < e['t0'] or t > e['t1'] + 0.35: return
    im = photo_img(e['key'])
    if im is None: return
    mw, mh = 560, 400
    s = min(mw / im.width, mh / im.height)
    pw, ph = int(im.width * s), int(im.height * s)
    # Ken Burns: acercamiento lento dentro del marco
    z = 1 + 0.12 * ease((t - e['t0']) / max(2.0, e['t1'] - e['t0'] + 0.3))
    cw, ch = im.width / z, im.height / z
    ofx = (im.width - cw) * (0.5 + 0.3 * math.sin(hash(e['key']) % 5)); ofy = (im.height - ch) * 0.4
    pim = im.resize((pw, ph), Image.BILINEAR, box=(ofx, ofy, ofx + cw, ofy + ch))
    W2, H2 = pw + 40, ph + 100
    lay = Image.new('RGBA', (W2 + 40, H2 + 40), (0, 0, 0, 0))
    shadow_rr(lay, (10, 10, 10 + W2, 10 + H2), WHITE, r=14, border=INK, bw=4)
    lay.paste(pim, (30, 30))
    dd = ImageDraw.Draw(lay)
    f = font(28)
    while f.getlength(e['cap']) > W2 - 30 and f.size > 16: f = font(f.size - 1)
    dd.text((10 + W2 / 2, 30 + ph + 36), e['cap'], font=f, fill=INK, anchor='mm')
    # entrada: sube girando desde abajo; salida: cae
    ki = eout((t - e['t0']) / 0.45); bi = back((t - e['t0']) / 0.45)
    ko = ease((t - e['t1']) / 0.35) if t > e['t1'] else 0
    tilt = math.sin(hash(e['key']) % 7) * 3 + (1 - ki) * 14 - ko * 10 + 1.2 * math.sin(t * 1.1)
    sc = (0.6 + 0.4 * bi) * (1 - 0.3 * ko)
    lay = lay.rotate(tilt, expand=True, resample=Image.BICUBIC)
    lay = lay.resize((max(1, int(lay.width * sc)), max(1, int(lay.height * sc))), Image.BILINEAR)
    cy = 560 + (1 - ki) * 600 + ko * 700
    img.paste(lay, (int(960 - lay.width / 2), int(cy - lay.height / 2)), lay)

def endcard(img, t, e):
    k = clamp((t - e['t0']) / 0.4)
    ov = Image.new('RGBA', (W, H), (8, 12, 20, int(200 * k))); img.paste(ov, (0, 0), ov)
    d = ImageDraw.Draw(img)
    kk = back((t - e['t0']) / 0.45)
    if kk > 0.02:
        def fn(lay):
            ImageDraw.Draw(lay).text((lay.width / 2, lay.height / 2), 'RESULTADO FINAL', font=font(92), fill=YEL, anchor='mm', stroke_width=9, stroke_fill=DARK)
        scaled(img, 960, 190, kk, fn, 1200, 160)
    boxes = [(e['t_duel'], '6', 'DUELOS'), (e['t_tie'], '2-2', 'FINAL EMPATADA')]
    for i, (tt, big, lab) in enumerate(boxes):
        if t < tt: continue
        kb = back((t - tt) / 0.4)
        def fb(lay, big=big, lab=lab):
            shadow_rr(lay, (10, 10, 330, 250), CREAM, r=26, border=INK, bw=6)
            dd = ImageDraw.Draw(lay)
            dd.text((170, 110), big, font=font(110), fill=INK, anchor='mm')
            dd.text((170, 205), lab, font=font(26), fill=(90, 90, 100), anchor='mm')
        scaled(img, 600 + i * 360, 450, kb, fb, 360, 280)
    if t >= e['t_box']:
        kb = back((t - e['t_box']) / 0.45)
        def fi(lay):
            shadow_rr(lay, (10, 10, 400, 250), (200, 235, 255), r=26, border=WHITE, bw=6)
            dd = ImageDraw.Draw(lay)
            dd.text((205, 95), 'GANA', font=font(54), fill=INK, anchor='mm')
            dd.text((205, 175), 'EL HIELO', font=font(70), fill=(20, 90, 160), anchor='mm')
        scaled(img, 1320, 450, kb, fi, 430, 280)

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
        d.text((560, 66), '¿A QUIÉN LE DARÍAS LA ANTÁRTIDA?', font=font(54), fill=WHITE, anchor='mm')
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

# ---------------------------------------------------------------- efectos (dinamismo)
DCOL = dict(COL); DCOL['NZL'] = (52, 52, 64)
IMP_PRE = []
IMP = []   # impactos: dict(t, kind, s, iso, other, x, y)
WIPES = [] # (t_mid, colA, colB)

def build_fx():
    for tin, tout, a, b in DUELAB:
        WIPES.append((tin + 0.15, DCOL[a], DCOL[b]))
        WIPES.append((tout - 0.1, DCOL[a], DCOL[b]))
    for e in EL:
        k = e['kind']
        if k == 'score':
            pa = pb = 0
            for tv, sa, sb in e['pts']:
                if (sa, sb) == (pa, pb): continue
                w, l = (e['a'], e['b']) if sa > pa else (e['b'], e['a'])
                IMP.append(dict(t=tv, kind='point', s=1.0, iso=w, other=l)); pa, pb = sa, sb
        elif k == 'banner': IMP.append(dict(t=e['t0'], kind='win', s=1.3, iso=e['text']))
        elif k == 'vs': IMP.append(dict(t=e['t0'], kind='vs', s=0.8))
        elif k == 'photo': IMP.append(dict(t=e['t0'], kind='photo', s=0.35))
        elif k == 'badge' and e.get('small'): IMP.append(dict(t=e['t0'], kind='clash', s=0.6))
        elif k in ('card', 'pill', 'rules'): IMP.append(dict(t=e['t0'], kind='soft', s=0.3))
        elif k == 'stat': IMP.append(dict(t=e['t0'], kind='hop', s=0, iso=e['iso'])); IMP.append(dict(t=e['t0'], kind='soft', s=0.2))
        elif k == 'treaty': IMP.extend(dict(t=r[0], kind='soft', s=0.35) for r in e['rows'])
        elif k == 'title': IMP.extend([dict(t=e['t_l1'], kind='soft', s=0.5), dict(t=e['t_l2'], kind='vs', s=0.9)])
    for t0, dur, s, o in CONQ: IMP.append(dict(t=t0, kind='conq', s=0.5, iso=o))
    # saltito cuando el narrador nombra a un país
    KEYS = {'FRA': ('franc',), 'NZL': ('zeland', 'neozel'), 'AUS': ('australia',), 'NOR': ('norueg', 'amundsen'),
            'GBR': ('reino', 'britanic', 'scot'), 'CHL': ('chile', 'pardo'), 'ARG': ('argentin',), 'RUS': ('rusia', 'ruso'), 'USA': ('estados',)}
    lasth = {}
    for l in TL['lines']:
        if l['sp'] != 'N': continue
        for w in l['words']:
            for iso, ks in KEYS.items():
                if any(w['n'].startswith(k) for k in ks) and w['s'] - lasth.get(iso, -9) > 1.2:
                    IMP.append(dict(t=w['s'], kind='hop', s=0, iso=iso)); lasth[iso] = w['s']
    IMP.append(dict(t=T('c_TRA') - 0.15, kind='slam', s=2.0))
    IMP.append(dict(t=FREEZE_T[0], kind='freeze', s=1.4))
    for f0, f1 in FROST: IMP.append(dict(t=f0, kind='freeze', s=0.9))
    for p in POPS: IMP.append(dict(t=p, kind='soft', s=0.25))
    IMP.extend(IMP_PRE)
    IMP.sort(key=lambda d: d['t'])

def duel_now(t):
    for tin, tout, a, b in DUELAB:
        if tin - 0.01 <= t <= tout + 0.5: return a, b, tin, tout
    return None

def cam_fx(t):
    """zoom y desplazamiento global de la 'cámara de mano'"""
    z = 1.0 + 0.022 * (0.5 - 0.5 * math.cos(t * 0.42))
    dq = duel_now(t)
    if dq:   # empuje lento dentro de cada asalto
        last = dq[2]
        for e in IMP:
            if e['kind'] == 'clash' and dq[2] <= e['t'] <= t: last = e['t']
        z += 0.035 * ease((t - last) / 9.0)
    ox = 6 * math.sin(t * 0.31) ; oy = 4 * math.sin(t * 0.23 + 1)
    for e in IMP:
        dt = t - e['t']
        if dt < 0: break
        if dt > 0.9: continue
        s = e['s']
        z += 0.045 * s * math.sin(math.pi * clamp(dt / 0.35)) * (1 if dt < 0.35 else 0)
        if e['kind'] in ('point', 'win', 'vs', 'slam', 'freeze', 'conq', 'clash'):
            a = 16 * s * math.exp(-dt / 0.13)
            ox += a * math.sin(dt * 71 + e['t']); oy += a * math.cos(dt * 57 + e['t'] * 2)
    return min(z, 1.12), ox, oy

def apply_cam(img, t):
    z, ox, oy = cam_fx(t)
    if abs(z - 1) < 0.002 and abs(ox) < 0.5 and abs(oy) < 0.5: return img
    # margen para el desplazamiento
    z = max(z, 1 + (max(abs(ox), abs(oy)) * 2 + 2) / H)
    a = 1 / z
    return img.transform((W, H), Image.AFFINE, (a, 0, W / 2 - W / 2 * a - ox * a, 0, a, H / 2 - H / 2 * a - oy * a), resample=Image.BILINEAR)

# fondo animado de duelo: mitad con el color de cada país, rayos que giran y líneas de velocidad
_DG = None
def _dgrid():
    global _DG
    if _DG is None:
        w, h = 480, 270
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        ang = np.arctan2(yy - h * 0.55, xx - w / 2)
        rad = np.hypot(xx - w / 2, yy - h * 0.55) / (w / 2)
        side = (xx - w / 2) + (yy - h / 2) * 0.18   # divisoria inclinada
        _DG = (xx, yy, ang, rad, side)
    return _DG

def duel_bg(img, t, dk, a, b, tin):
    xx, yy, ang, rad, side = _dgrid()
    ca = np.array(DCOL[a], np.float32); cb = np.array(DCOL[b], np.float32)
    dark = np.array((10, 14, 22), np.float32)
    left = np.clip(0.5 - side / 3.0, 0, 1)[..., None]
    base = (ca * 0.5 + dark * 0.5) * left + (cb * 0.5 + dark * 0.5) * (1 - left)
    rays = (np.sin(ang * 14 + t * 0.5) > 0.35).astype(np.float32) * np.clip(rad * 1.2, 0, 1)
    stripes = ((xx * 0.7 + yy * 0.7 - t * 160) % 46 < 5).astype(np.float32) * 0.5
    lift = (rays * 0.22 + stripes * 0.08)[..., None]
    arr = base * (1 - lift) + (base * 1.9 + 25) * lift
    vign = np.clip(1.05 - 0.45 * rad, 0.4, 1)[..., None]
    arr = arr * vign
    # filo blanco de la divisoria
    edge = np.exp(-(side ** 2) / 6.0)[..., None] * clamp((t - tin) / 0.5)
    arr = arr * (1 - edge) + 255 * edge
    bg = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)
    if dk >= 0.999: img.paste(bg)
    else: img.paste(Image.blend(img, bg, dk))

def wipe(img, t):
    for tm, ca, cb in WIPES:
        dt = t - tm
        if abs(dt) > 0.3: continue
        k0 = ease((dt + 0.3) / 0.3); k1 = ease(dt / 0.3) if dt > 0 else 0
        sl = 380
        x_front = lerp(-sl, W + sl, k0); x_back = lerp(-sl, W + sl, k1)
        d = ImageDraw.Draw(img)
        for f0, f1, col in ((0, 0.42, ca), (0.42, 0.5, WHITE), (0.5, 0.58, YEL), (0.58, 1, cb)):
            xa = lerp(x_back, x_front, f0); xb = lerp(x_back, x_front, f1)
            d.polygon([(xa + sl / 2, 0), (xb + sl / 2, 0), (xb - sl / 2, H), (xa - sl / 2, H)], fill=col)

def flash(img, t):
    a = 0.0; col = WHITE
    for e in IMP:
        dt = t - e['t']
        if dt < 0: break
        if dt > 0.35: continue
        if e['kind'] in ('point', 'win', 'slam', 'freeze', 'vs'):
            s = {'point': 0.28, 'win': 0.4, 'slam': 0.75, 'freeze': 0.55, 'vs': 0.25}[e['kind']] * min(1, e['s'])
            v = s * (1 - eout(dt / 0.3))
            if v > a: a = v; col = (210, 240, 255) if e['kind'] == 'freeze' else WHITE
    if a > 0.01:
        img.paste(Image.blend(img, Image.new('RGB', (W, H), col), a))

def _star(cx, cy, r, rot):
    pts = []
    for i in range(10):
        rr = r if i % 2 == 0 else r * 0.45
        a = rot + i * math.pi / 5
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return pts

def bursts(img, t, pos):
    d = ImageDraw.Draw(img)
    for e in IMP:
        dt = t - e['t']
        if dt < 0: break
        if dt > 1.3 or e['kind'] not in ('point', 'win', 'clash', 'slam'): continue
        rnd = random.Random(int(e['t'] * 1000))
        if e['kind'] == 'clash':
            cx, cy = 960, 600; n = 14; cols = [YEL, WHITE, (255, 150, 40)]
        elif e['kind'] == 'slam':
            cx, cy = 1560, 520; n = 30; cols = [WHITE, (200, 230, 255), YEL]
        else:
            iso = e.get('iso')
            if e['kind'] == 'win':
                iso = next((k for k, v in NAME.items() if v in e['iso']), None)
            if iso not in pos: continue
            cx, cy = pos[iso][0], pos[iso][1]
            n = 22 if e['kind'] == 'point' else 46
            fl = DCOL.get(iso, YEL)
            cols = [YEL, WHITE, tuple(min(255, int(c * 1.3) + 30) for c in fl)]
        for i in range(n):
            ang = rnd.uniform(0, 2 * math.pi); sp = rnd.uniform(450, 1150) * (1.3 if e['kind'] == 'win' else 1)
            life = rnd.uniform(0.7, 1.25)
            if dt > life: continue
            x = cx + math.cos(ang) * sp * dt * (1 - dt / (2 * life)); y = cy + math.sin(ang) * sp * dt * (1 - dt / (2 * life)) + 700 * dt * dt
            r = rnd.uniform(9, 20) * (1 - dt / life)
            col = cols[i % len(cols)]
            if i % 3 == 0:
                d.polygon(_star(x, y, r * 1.4, dt * 6 + i), fill=col, outline=INK)
            elif i % 3 == 1:
                a2 = dt * 9 + i; c, s_ = math.cos(a2) * r, math.sin(a2) * r * 0.5
                d.polygon([(x - c, y - s_), (x + s_, y - c * 0.5), (x + c, y + s_), (x - s_, y + c * 0.5)], fill=col)
            else:
                d.ellipse((x - r * 0.6, y - r * 0.6, x + r * 0.6, y + r * 0.6), fill=col)
        if e['kind'] == 'clash' and dt < 0.4:   # destello de choque
            k = dt / 0.4; rr = 40 + 200 * eout(k)
            for j in range(16):
                a = j * math.pi / 8 + 0.2
                r0, r1 = rr * 0.55, rr * (1.0 + 0.35 * (j % 2))
                d.line((cx + r0 * math.cos(a), cy + r0 * math.sin(a), cx + r1 * math.cos(a), cy + r1 * math.sin(a)), fill=YEL if j % 2 else WHITE, width=max(1, int(12 * (1 - k))))
            cr = 70 * (1 - k)
            if cr > 2: d.ellipse((cx - cr, cy - cr, cx + cr, cy + cr), fill=WHITE)

def ball_motion(iso, t, R, talk):
    """(dx, dy, sx, sy, rot) para dar vida a cada bolita"""
    ph = (hash(iso) % 97) / 15.0
    bob = math.sin(t * 2.6 + ph)
    dx = 0.0; dy = -abs(bob) * R * 0.05; sx = 1 + 0.025 * bob; sy = 1 - 0.025 * bob; rot = 4 * math.sin(t * 1.3 + ph)
    if talk > 0:
        sy += 0.08 * talk; sx -= 0.05 * talk; dy -= R * 0.07 * talk
    dq = duel_now(t)
    for e in IMP:
        dt = t - e['t']
        if dt < -0.1: break
        if dt > 1.2: continue
        k = e['kind']
        if k == 'point' and e['iso'] == iso and dt < 0.75:
            q = dt / 0.75; h = math.sin(math.pi * min(1, q / 0.8)) if q < 0.8 else 0
            dy -= R * 0.75 * h
            if q < 0.8: sy *= 1 + 0.12 * h; sx *= 1 - 0.08 * h
            else: s_ = math.sin(math.pi * (q - 0.8) / 0.2); sy *= 1 - 0.18 * s_; sx *= 1 + 0.16 * s_
            rot += 360 * ease(q / 0.8) if q < 0.8 else 0
        elif k == 'point' and e.get('other') == iso and dt < 0.7:
            q = dt / 0.7; dx += math.sin(dt * 55) * R * 0.12 * (1 - q); rot += 10 * math.sin(dt * 40) * (1 - q)
            sy *= 1 - 0.1 * math.sin(math.pi * q)
        elif k == 'clash' and dq and iso in dq[:2] and -0.1 <= dt < 0.45:
            q = clamp((dt + 0.1) / 0.55); side = 1 if iso == dq[0] else -1
            dx += side * 230 * math.sin(math.pi * q) ** 2
            rot += side * 14 * math.sin(math.pi * q)
        elif k == 'vs' and dq and iso in dq[:2] and 0 <= dt < 0.6:
            q = dt / 0.6; s_ = math.sin(math.pi * q); sy *= 1 - 0.15 * s_; sx *= 1 + 0.15 * s_
        elif k == 'win' and NAME.get(iso, '#') in e['iso'] and dt < 1.0:
            q = dt / 1.0; dy -= R * 0.9 * math.sin(math.pi * q); rot += 720 * ease(q); sx *= 1 + 0.15 * math.sin(math.pi * q); sy = sx
        elif k == 'hop' and e['iso'] == iso and dt < 0.42:
            q = dt / 0.42; h = math.sin(math.pi * q)
            dy -= R * 0.28 * h; sy *= 1 + 0.07 * h; sx *= 1 - 0.05 * h
        elif k == 'conq' and e.get('iso') == iso and dt < 0.4:
            s_ = math.sin(math.pi * dt / 0.4); sx *= 1 + 0.15 * s_; sy *= 1 - 0.12 * s_
    return dx, dy, sx, sy, rot

# ---------------------------------------------------------------- ajustes tras construir
build()
# ocultar porciones de la península entre el gancho y la tarta
def _fix_show():
    pass
build_fx()
LAY.sort(key=lambda x: x[0]); MOOD.sort(key=lambda x: x[0]); CAMK.sort(key=lambda x: x[0]); LADDER.sort(key=lambda x: x[0])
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
        if e['kind'] in ('pill', 'big', 'card', 'stat', 'banner', 'mtag', 'treaty', 'penguin', 'badge', 'cta', 'rules', 'mtagS', 'photo'):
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
        json.dump(dict(wipes=[w[0] for w in WIPES], hits=[[e['t'], e['kind']] for e in IMP if e['kind'] in ('point', 'win', 'slam', 'clash', 'vs')], pops=all_pops(), ticks=wheel_ticks(), freeze=FREEZE_T[0], total=TOTAL), open(sys.argv[2], 'w'))
        print('ok')

if __name__ == '__main__':
    main()
