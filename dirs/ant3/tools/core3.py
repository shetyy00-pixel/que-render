"""Núcleo del motor v3: utilidades, relieve polar, bolitas (estilo miniatura) y cajas de texto."""
import json, math, os, random, re, unicodedata, glob
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import cv2 as _cv2
P = '/home/claude/ant3/'
D = P + 'data/'
W, H, FPS = 1920, 1080, 60
OCEAN = (12, 47, 66); DARK = (17, 22, 30); CREAM = (255, 248, 230); INK = (28, 30, 36); YEL = (255, 206, 40)
WHITE = (255, 255, 255); RED = (225, 45, 45)
_fc = {}; _ballc = {}; _shadow = {}; _photo = {}
RLV = None
OUTER = np.array((0, 96, 170), np.float32)
SSB = 3
ACC_INK = (24, 24, 30, 255)
LIDS = {'angry': (0.30, 0.80), 'chomp': (0.22, 0.5), 'sad': (0.26, -0.5), 'shock': (-1, 0), 'chomp_frozen': (-1, 0)}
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

def norm_lon(a): return (a + 180) % 360 - 180

def _rlv():
    global RLV
    if RLV is None:
        RLV = []
        for name, ppd, rmax in (('L0', 6, 185), ('L1', 16, 70), ('L2', 48, 40)):
            im = np.asarray(Image.open(D + f'relief_{name}.jpg').convert('RGB')).astype(np.float32)
            RLV.append((im, ppd, rmax))
    return RLV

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

def _shadow_img(w, h):
    k = (w, h)
    if k not in _shadow:
        s = Image.new('L', (w + 40, h + 40), 0); ImageDraw.Draw(s).ellipse((20, 20, 20 + w, 20 + h), fill=110)
        _shadow[k] = s.filter(ImageFilter.GaussianBlur(8))
        if len(_shadow) > 200: _shadow.clear()
    return _shadow[k]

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

def photo_img(key):
    if key not in _photo:
        import glob
        f = (glob.glob(D + f'fotos/{key}.*') or [None])[0]
        _photo[key] = Image.open(f).convert('RGB') if f else None
    return _photo[key]

def wrap(text, f, maxw):
    words = text.split(); lines = []; cur = ''
    for w in words:
        tst = (cur + ' ' + w).strip()
        if f.getlength(tst) <= maxw or not cur: cur = tst
        else: lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines

def _star(cx, cy, r, rot):
    pts = []
    for i in range(10):
        rr = r if i % 2 == 0 else r * 0.45
        a = rot + i * math.pi / 5
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return pts

GEO_ANT, GEO_SHELF = [], []
for _f in json.load(open(D + 'countries50.geojson'))['features']:
    if _f['properties'].get('ADM0_A3') == 'ATA':
        for _r in _rings(_f): GEO_ANT.append(_proj_ring(_r))
for _f in json.load(open(D + 'shelves.geojson'))['features']:
    for _r in _rings(_f): GEO_SHELF.append(_proj_ring(_r))
FLAGS = {'ARG': 'ar', 'CHL': 'cl', 'GBR': 'gb', 'AUS': 'au', 'NZL': 'nz', 'FRA': 'fr', 'NOR': 'no', 'USA': 'us', 'RUS': 'ru'}
_flag = {}
