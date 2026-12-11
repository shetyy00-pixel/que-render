"""¿Qué Tiene? — "Si un ESTADO de EE. UU. es más GRANDE que tu país, DESAPARECE" (motor del canal, mapa de relieve).
  python3 tools/render_est.py video out/part.mp4 T0 T1
  python3 tools/render_est.py still out/x.jpg T1 T2 ...
"""
import json, math, pickle, subprocess, sys, os, difflib, unicodedata
from functools import lru_cache
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, '/home/claude/qt/tools'); import ee

W, H = 1920, 1080
FPS = int(os.environ.get('FPS', '60'))
P = '/home/claude/est/'
D = '/home/claude/qt/data/'
G = pickle.load(open(D + 'geo.pkl', 'rb'))
for k, v in pickle.load(open(P + 'data/states.pkl', 'rb')).items(): G['US-' + k] = v
TL = json.load(open(P + 'out/timeline.json'))
S = json.load(open(P + 'data/script.json'))
MD = D if os.path.exists(D + 'map.npy') else '/home/claude/qtmap/'
LV = {k: np.load(MD + ('map.npy' if k == 1 else f'map_{k}.npy'), mmap_mode='r') for k in (1, 2, 4, 8, 16)}
FONT = D + 'Fredoka.ttf'
OCEAN = (0, 96, 170)
DARK = (17, 22, 30); CREAM = (255, 248, 230); INK = (28, 30, 36); YEL = (255, 206, 40)
GREY = (120, 126, 138); GREEN = (46, 170, 90); RED = (225, 60, 60)
NAME = S['name']; STN = S['st_es']; POP = S['pop']; AREA = S['area']
LN = [l for l in TL['lines'] if l['kind'] == 'n']
L = {l['i']: l for l in LN}
TALK = {l['i']: l for l in TL['lines'] if l['kind'] == 'c'}
ALL_C = sorted(AREA)   # 196 países en juego
NCO = len(ALL_C)
def un(s): return ''.join(ch for ch in unicodedata.normalize('NFD', s.lower()) if unicodedata.category(ch) != 'Mn').strip('¿?¡!.,:;…"()')
def find(i, key, after=-1.0, k=0, end=False, fail=False):
    ws = [w for w in L[i]['words'] if w['s'] >= after - 1e-6]
    kk = un(key); hits = [w for w in ws if un(w['w']).startswith(kk)]
    if hits:
        w = hits[min(k, len(hits) - 1)]; return w['e'] if end else w['s']
    if fail: return None
    sc = [difflib.SequenceMatcher(None, kk, un(w['w'])[:len(kk) + 1]).ratio() for w in ws]
    j = int(np.argmax(sc)) if ws else -1
    if j >= 0 and sc[j] > 0.55: return ws[j]['e'] if end else ws[j]['s']
    return max(after, L[i]['t0'])
def t0(i): return L[i]['t0']
def t1(i): return L[i]['t1']
def after_colon(i, n=0):
    ws = L[i]['words']; c = [k for k, w in enumerate(ws) if w['w'].endswith(':')]
    if len(c) > n and c[n] + 1 < len(ws): return ws[c[n] + 1]['s']
    return ws[min(1, len(ws) - 1)]['s']
ENV = np.load(P + 'out/vox_env.npy')
def vox_env(t):
    i = int(t * 100); return float(ENV[i]) if 0 <= i < len(ENV) else 0.0

# ------------------------------------------------------------------ utilidades
def ease(u): u = min(1, max(0, u)); return u * u * u * (u * (u * 6 - 15) + 10)
def back(u):
    u = min(1, max(0, u)); c = 1.4; return 1 + (c + 1) * (u - 1) ** 3 + c * (u - 1) ** 2
def fio(t, a, b, fi=0.3, fo=0.3): return ease((t - a) / fi) * (1 - ease((t - b) / fo))
@lru_cache(None)
def font(size, weight='Bold'):
    f = ImageFont.truetype(FONT, max(1, int(size))); f.set_variation_by_name(weight); return f
@lru_cache(None)
def flag(iso2, kind='4x3'):
    for p in (P + f'data/sflags/{iso2}_4x3.png', D + f'flags/{iso2}_{kind}.png', D + f'flags/{iso2}_4x3.png'):
        if os.path.exists(p):
            im = Image.open(p)
            if im.mode in ('RGBA', 'LA', 'P'):
                im = im.convert('RGBA'); bg = Image.new('RGBA', im.size, (255, 255, 255, 255)); bg.alpha_composite(im); im = bg
            im = im.convert('RGB')
            if kind == '1x1' and im.width != im.height:
                s = min(im.size); im = im.crop(((im.width - s) // 2, (im.height - s) // 2, (im.width + s) // 2, (im.height + s) // 2))
            return np.asarray(im)
    return np.full((300, 400, 3), 200, np.uint8)
@lru_cache(None)
def flag_small(iso2, w, h, rad=6):
    im = Image.fromarray(flag(iso2)).resize((w, h), Image.LANCZOS).convert('RGBA')
    m = Image.new('L', (w, h), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), rad, fill=255); im.putalpha(m); return im
def i2(iso): return G[iso]['iso2'] if iso in G else iso.lower()
def mbox(iso):
    g = G[iso]
    if iso in ('USA', 'FJI', 'KIR', 'RUS', 'FRA', 'NOR', 'NLD', 'NZL', 'CHL', 'ECU', 'ESP', 'PRT', 'GNQ', 'YEM'):
        rings = g['simp'][8] or g['simp'][2]; big = max(rings, key=lambda r: cv2.contourArea(r[0]))
        x, y = big[0][:, 0], big[0][:, 1]; return np.array([x.min(), y.min(), x.max(), y.max()])
    return g['mbox']
def to_scr(px, py, cam):
    cx, cy, w = cam; s = w / W; return (px - cx) / s + W / 2, (py - cy) / s + H / 2
def paste_c(base, im, x, y, alpha=1.0):
    if alpha < 0.999:
        im = im.copy(); im.putalpha(im.getchannel('A').point(lambda v: int(v * alpha)))
    base.alpha_composite(im, (int(x - im.width / 2), int(y - im.height / 2)))
def alpha_mul(im, a):
    if a < 0.999: im.putalpha(im.getchannel('A').point(lambda v: int(v * a)))
    return im
def map_frame(cx, cy, w):
    s = w / W; k = 1
    for kk in (2, 4, 8, 16):
        if s / kk >= 0.9: k = kk
    A = LV[k]; sk = s / k
    x0 = (cx - W / 2 * s) / k; y0 = (cy - H / 2 * s) / k
    ix0, iy0 = int(math.floor(x0)) - 2, int(math.floor(y0)) - 2
    ix1, iy1 = int(math.ceil(x0 + W * sk)) + 3, int(math.ceil(y0 + H * sk)) + 3
    cy0, cy1 = max(0, iy0), min(A.shape[0], iy1)
    if ix0 < 0 or ix1 > A.shape[1]: crop = np.ascontiguousarray(A[cy0:cy1][:, np.arange(ix0, ix1) % A.shape[1]])
    else: crop = np.ascontiguousarray(A[cy0:cy1, ix0:ix1])
    M = np.array([[sk, 0, x0 - ix0], [0, sk, y0 - cy0]], np.float64)
    return cv2.warpAffine(crop, M, (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_CONSTANT, borderValue=OCEAN)
def tol_for(s, Ls=1.0):
    tol = 0.5
    for t_ in (1, 2, 4, 8, 16, 32):
        if t_ <= 0.7 * s / max(Ls, 0.05): tol = t_
    return tol
def poly_screen(iso, cam):
    cx, cy, w = cam; s = w / W; x0, y0 = cx - W / 2 * s, cy - H / 2 * s
    return [[((r - (x0, y0)) / s * 8).round().astype(np.int32) for r in rings] for rings in G[iso]['simp'][tol_for(s)]]
def on_screen(iso, cam, pad=200):
    cx, cy, w = cam; s = w / W; b = G[iso]['bbox']
    return not (b[2] < cx - (W / 2 + pad) * s or b[0] > cx + (W / 2 + pad) * s or b[3] < cy - (H / 2 + pad) * s or b[1] > cy + (H / 2 + pad) * s)
def stroke(img, flat, color, th, alpha=1.0, glow=0.0):
    if not flat: return
    lay = np.zeros((H, W), np.uint8)
    cv2.polylines(lay, flat, True, 255, max(1, int(round(th))), lineType=cv2.LINE_AA, shift=3)
    a = lay.astype(np.float32)[..., None] / 255 * alpha
    if glow:
        g = cv2.GaussianBlur(lay, (0, 0), 5).astype(np.float32)[..., None] / 255 * glow
        img[:] = img * (1 - g) + np.array(color, np.float32) * g
    img[:] = img * (1 - a) + np.array(color, np.float32) * a
def flat_of(isos, cam):
    out = []
    for iso in isos:
        if on_screen(iso, cam): out += [r for p_ in poly_screen(iso, cam) for r in p_]
    return out
def fill_flat(img, flat, color, alpha):
    if not flat or alpha <= 0.005: return
    Mk = np.zeros((H, W), np.uint8); cv2.fillPoly(Mk, flat, 255, lineType=cv2.LINE_AA, shift=3)
    M = Mk.astype(np.float32)[..., None] / 255 * alpha
    img[:] = img * (1 - M) + np.array(color, np.float32) * M

# ------------------------------------------------------------------ caras y HUD (contrato visual del canal)
def face(img_pil, x, y, R, t, talk=0.0, look=(0.0, 0.0), blink_seed=0.0, mood='ok'):
    if R < 2.5: return
    S3 = 3; pw = int(R * 6.4); ph = int(R * 5.0)
    lay = Image.new('RGBA', (pw * S3, ph * S3), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    cxp, cyp = pw * S3 / 2, ph * S3 * 0.42; r = R * S3
    bl = ((t + blink_seed) % 3.7)
    lid = 1.0 if bl > 0.12 else abs(bl - 0.06) / 0.06
    for sx in (-1, 1):
        ex = cxp + sx * r * 1.12
        d.ellipse((ex - r, cyp - r * 1.08, ex + r, cyp + r * 1.08), fill=(255, 255, 255, 255), outline=(15, 15, 18, 255), width=int(r * 0.14))
        if lid > 0.15:
            pr = r * (0.36 if mood == 'shock' else 0.52); px = ex + look[0] * r * 0.32; py = cyp + look[1] * r * 0.3
            d.ellipse((px - pr, py - pr * lid, px + pr, py + pr * lid), fill=(12, 12, 14, 255))
            d.ellipse((px - pr * 0.62, py - pr * 0.72 * lid, px - pr * 0.12, py - pr * 0.22 * lid), fill=(255, 255, 255, 255))
        else:
            d.line((ex - r * 0.8, cyp, ex + r * 0.8, cyp), fill=(15, 15, 18, 255), width=int(r * 0.16))
        d.ellipse((ex - r * 0.75 + sx * r * 0.35, cyp + r * 1.15, ex + r * 0.45 + sx * r * 0.35, cyp + r * 1.55), fill=(255, 120, 140, 110))
        if mood in ('sad', 'angry'):
            q = -1 if mood == 'angry' else 1
            d.line((ex - r * 0.7, cyp - r * 1.25 - q * sx * r * 0.2, ex + r * 0.7, cyp - r * 1.25 + q * sx * r * 0.2), fill=(15, 15, 18, 255), width=int(r * 0.16))
    my = cyp + r * 1.55
    if talk > 0.05 or mood == 'shock':
        o = r * (0.12 + 0.55 * min(1, max(talk, 0.7 if mood == 'shock' else 0)))
        d.rounded_rectangle((cxp - r * 0.42, my - o * 0.3, cxp + r * 0.42, my + o), radius=int(r * 0.3), fill=(90, 20, 30, 255), outline=(15, 15, 18, 255), width=int(r * 0.1))
        d.ellipse((cxp - r * 0.25, my + o * 0.35, cxp + r * 0.25, my + o * 0.95), fill=(230, 90, 110, 255))
    elif mood == 'sad':
        d.arc((cxp - r * 0.4, my, cxp + r * 0.4, my + r * 0.6), 200, 340, fill=(15, 15, 18, 255), width=int(r * 0.13))
    else:
        d.arc((cxp - r * 0.4, my - r * 0.35, cxp + r * 0.4, my + r * 0.25), 20, 160, fill=(15, 15, 18, 255), width=int(r * 0.13))
    lay = lay.resize((pw, ph), Image.LANCZOS)
    img_pil.alpha_composite(lay, (int(x - pw / 2), int(y - ph * 0.42)))
def txt(d, xy, s, f, fill, anchor='la', stroke_w=0, stroke_fill=(0, 0, 0)):
    d.text(xy, s, font=f, fill=fill, anchor=anchor, stroke_width=stroke_w, stroke_fill=stroke_fill)
def scaled_layer(base, draw_fn, box, sc, alpha=1.0):
    x0, y0, x1, y1 = [int(v) for v in box]
    lay = Image.new('RGBA', (x1 - x0 + 40, y1 - y0 + 40), (0, 0, 0, 0)); draw_fn(lay, 20, 20)
    if sc != 1:
        nw, nh = max(1, int(lay.width * sc)), max(1, int(lay.height * sc)); lay = lay.resize((nw, nh), Image.LANCZOS)
    if alpha < 1: lay.putalpha(lay.getchannel('A').point(lambda v: int(v * max(0, alpha))))
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    base.alpha_composite(lay, (int(cx - lay.width / 2), int(cy - lay.height / 2)))
def card_bg(dd, ox, oy, w, h, fill=CREAM, outline=(255, 255, 255), ow=4, rad=24):
    dd.rounded_rectangle((ox, oy + 8, ox + w, oy + h + 8), rad, fill=(0, 0, 0, 90))
    dd.rounded_rectangle((ox, oy, ox + w, oy + h), rad, fill=fill + (255,) if len(fill) == 3 else fill, outline=outline + (255,) if len(outline) == 3 else outline, width=ow)
@lru_cache(None)
def countryball(iso2, R, grey=False):
    S3 = 3; r = R * S3
    im = Image.new('RGBA', (2 * r + 12 * S3, 2 * r + 12 * S3), (0, 0, 0, 0))
    fl = Image.fromarray(flag(iso2, '1x1')).resize((2 * r, 2 * r), Image.LANCZOS).convert('RGBA')
    if grey: fl = Image.blend(fl.convert('L').convert('RGBA'), Image.new('RGBA', fl.size, GREY + (255,)), 0.55)
    m = Image.new('L', (2 * r, 2 * r), 0); ImageDraw.Draw(m).ellipse((0, 0, 2 * r - 1, 2 * r - 1), fill=255); fl.putalpha(m)
    d = ImageDraw.Draw(im); o = 6 * S3
    d.ellipse((o - 3 * S3, o - 3 * S3, o + 2 * r + 3 * S3, o + 2 * r + 3 * S3), fill=(255, 255, 255, 255))
    im.alpha_composite(fl, (o, o))
    d.ellipse((o, o, o + 2 * r, o + 2 * r), outline=(15, 15, 18, 255), width=int(1.6 * S3))
    return im.resize((im.width // S3, im.height // S3), Image.LANCZOS)
def badge(lay, t, ta, label, y=104):
    ap = back((t - ta + 0.3) / 0.4)
    def b(l, ox, oy):
        dd = ImageDraw.Draw(l); fw = max(420, font(40).getlength(label) + 70); ox2 = ox + (1000 - fw) / 2
        dd.rounded_rectangle((ox2, oy + 6, ox2 + fw, oy + 72), 22, fill=(0, 0, 0, 90))
        dd.rounded_rectangle((ox2, oy, ox2 + fw, oy + 66), 22, fill=YEL + (255,), outline=(255, 255, 255, 255), width=4)
        txt(dd, (ox2 + fw / 2, oy + 33), label, font(40), INK, 'mm')
    scaled_layer(lay, b, (460, y, 1460, y + 66), max(0.01, ap))
def bubble(base, words, t, anchor):
    shown = [w for w in words if t >= w['s'] - 0.05]
    if not shown: return
    f = font(34); lines, cur = [], ''
    for wd in [w['w'] for w in words]:
        if f.getlength((cur + ' ' + wd).strip()) > 470: lines.append(cur); cur = wd
        else: cur = (cur + ' ' + wd).strip()
    lines.append(cur)
    bw = int(max(f.getlength(x) for x in lines)) + 48; bh = 50 * len(lines) + 26
    ax, ay = anchor; side = 1 if ax + 70 + bw < W - 330 else -1
    bx = ax + 70 if side > 0 else ax - 70 - bw; by = ay - bh - 60
    below = by < 105
    if below: by = ay + 80
    bx = min(max(20, bx), W - 320 - bw); by = max(105, by)
    d = ImageDraw.Draw(base)
    d.rounded_rectangle((bx + 4, by + 7, bx + bw + 4, by + bh + 7), 20, fill=(0, 0, 0, 70))
    tx = min(max(bx + 40, ax), bx + bw - 40)
    ey = by + 3 if below else by + bh - 3; py = ay + 18 if below else ay - 18
    d.polygon([(tx - 18, ey), (tx + 18, ey), (ax, py)], fill=(255, 255, 255, 255), outline=(20, 20, 24, 255))
    d.rounded_rectangle((bx, by, bx + bw, by + bh), 20, fill=(255, 255, 255, 255), outline=(20, 20, 24, 255), width=4)
    ey2 = by + 6 if below else by + bh - 6; py2 = ay + 22 if below else ay - 22
    d.polygon([(tx - 15, ey2), (tx + 15, ey2), (ax + (tx - ax) * 0.1, py2)], fill=(255, 255, 255, 255))
    n = len(shown); k = 0
    for i, ln in enumerate(lines):
        ws = ln.split(); vis = ' '.join(ws[:max(0, n - k)]); k += len(ws)
        if vis: txt(d, (bx + 24, by + 18 + i * 50), vis, f, INK)
def arrow(d, p0, p1, col, w=6, curve=0.25, u=1.0):
    (x0, y0), (x1, y1) = p0, p1
    mx, my = (x0 + x1) / 2 - (y1 - y0) * curve, (y0 + y1) / 2 + (x1 - x0) * curve
    pts = []
    for k in range(41):
        q = k / 40 * u
        pts.append(((1 - q) ** 2 * x0 + 2 * (1 - q) * q * mx + q * q * x1, (1 - q) ** 2 * y0 + 2 * (1 - q) * q * my + q * q * y1))
    d.line(pts, fill=(15, 18, 24, 200), width=w + 4, joint='curve'); d.line(pts, fill=col + (255,), width=w, joint='curve')
    if u > 0.95:
        (ax, ay), (bx, by) = pts[-3], pts[-1]; ang = math.atan2(by - ay, bx - ax)
        L_ = 26; tri = [(bx, by), (bx - L_ * math.cos(ang - 0.45), by - L_ * math.sin(ang - 0.45)), (bx - L_ * math.cos(ang + 0.45), by - L_ * math.sin(ang + 0.45))]
        d.polygon(tri, fill=col + (255,), outline=(15, 18, 24, 255))
ANCH = {}
def anchor(iso):
    if iso not in ANCH:
        b = mbox(iso); lx, ly = G[iso]['label']
        ANCH[iso] = (0.5 * lx + 0.25 * (b[0] + b[2]), 0.5 * ly + 0.25 * (b[1] + b[3]))
    return ANCH[iso]
def country_screen(iso, cam):
    b = mbox(iso); a = to_scr(b[0], b[1], cam); c = to_scr(b[2], b[3], cam); return (a[0], a[1], c[0], c[1])
def tiny(iso, cam):
    x0, y0, x1, y1 = country_screen(iso, cam); return max(x1 - x0, y1 - y0) < 60
# --- dibujo de un territorio con su bandera (y versión trasladada: "fantasma" del estado sobre otro país)
def draw_flagged(img, iso, cam, alpha=1.0, outline=True, dark=False, shade=True, shift=None, kx=1.0, edge_col=(255, 255, 255), fl_iso=None):
    """shift=(dx, dy) en px de mapa; kx = estiramiento horizontal (corrección de latitud)."""
    if alpha <= 0.01: return
    cx, cy, w = cam; s = w / W; x0, y0 = cx - W / 2 * s, cy - H / 2 * s
    ax, ay = anchor(iso); dx, dy = shift or (0, 0)
    def tr(r): q = r.astype(np.float64).copy(); q[:, 0] = (q[:, 0] - ax) * kx + ax + dx; q[:, 1] = q[:, 1] + dy; return q
    b = mbox(iso); bb = np.array([(b[0] - ax) * kx + ax + dx, b[1] + dy, (b[2] - ax) * kx + ax + dx, b[3] + dy])
    X0, Y0 = to_scr(bb[0], bb[1], cam); X1, Y1 = to_scr(bb[2], bb[3], cam)
    rings = G[iso]['simp'][tol_for(s)]
    flat = [((tr(r) - (x0, y0)) / s * 8).round().astype(np.int32) for p in rings for r in p]
    pts = np.concatenate([f.reshape(-1, 2) for f in flat]) / 8 if flat else None
    if pts is None: return
    rx0, ry0 = max(0, int(pts[:, 0].min()) - 6), max(0, int(pts[:, 1].min()) - 6); rx1, ry1 = min(W, int(pts[:, 0].max()) + 7), min(H, int(pts[:, 1].max()) + 7)
    if rx1 - rx0 < 2 or ry1 - ry0 < 2: return
    flat = [f - np.array([rx0 * 8, ry0 * 8], np.int32) for f in flat]
    rw, rh = rx1 - rx0, ry1 - ry0
    m = np.zeros((rh, rw), np.uint8); cv2.fillPoly(m, flat, 255, lineType=cv2.LINE_AA, shift=3)
    fl = flag(i2(fl_iso or iso)); fh, fw = fl.shape[:2]
    bw_, bh_ = max(1.0, (X1 - X0) * 1.04), max(1.0, (Y1 - Y0) * 1.04)
    kx_, ky_ = bw_ / fw, bh_ / fh; ky_ = min(max(ky_, kx_ / 2.6), kx_ * 2.6)
    ccx, ccy = (X0 + X1) / 2, (Y0 + Y1) / 2
    A = np.array([[kx_, 0, ccx - fw / 2 * kx_ - rx0], [0, ky_, ccy - fh / 2 * ky_ - ry0]])
    f = cv2.warpAffine(fl, A, (rw, rh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
    roi = img[ry0:ry1, rx0:rx1]
    if shade:
        lum = cv2.cvtColor(np.clip(roi, 0, 255).astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32)
        hp = lum - cv2.GaussianBlur(lum, (0, 0), 5)
        f = np.clip(f * np.clip(0.86 + 0.25 * lum / 255 + hp / 80, 0.6, 1.25)[..., None], 0, 255)
    a = m.astype(np.float32)[..., None] / 255 * alpha
    sh = cv2.GaussianBlur(m, (0, 0), 4).astype(np.float32)[..., None] / 255 * 0.35 * alpha
    roi[:] = roi * (1 - sh * (1 - a))
    roi[:] = roi * (1 - a) + f * a
    if outline:
        if dark:
            lay = np.zeros((rh, rw), np.uint8); cv2.polylines(lay, flat, True, 255, 5, lineType=cv2.LINE_AA, shift=3)
            a2 = lay.astype(np.float32)[..., None] / 255 * 0.55 * alpha; roi[:] = roi * (1 - a2) + np.array((15, 18, 24), np.float32) * a2
        lay = np.zeros((rh, rw), np.uint8); cv2.polylines(lay, flat, True, 255, 2 if edge_col == (255, 255, 255) else 4, lineType=cv2.LINE_AA, shift=3)
        a2 = lay.astype(np.float32)[..., None] / 255 * 0.95 * alpha; roi[:] = roi * (1 - a2) + np.array(edge_col, np.float32) * a2
def kstretch(lat):
    """estiramiento horizontal local del mapa aplanado respecto a Equal Earth (para comparar tamaños en otra latitud)."""
    th = math.asin(ee.M * math.sin(math.radians(lat))); t2 = th * th; t6 = t2 ** 3
    return (ee.A1 + 3 * ee.A2 * t2 + t6 * (7 * ee.A3 + 9 * ee.A4 * t2)) / (ee.A1 * math.cos(th))
def lat_of(iso): return float(ee.from_px(np.array([anchor(iso)[0]]), np.array([anchor(iso)[1]]))[1][0])

# ------------------------------------------------------------------ eventos
NUMW = set('cero uno un una dos tres cuatro cinco seis siete ocho nueve diez once doce trece catorce quince dieciseis diecisiete dieciocho diecinueve veinte veintiuno veintidos veintitres veinticuatro veinticinco veintiseis veintisiete veintiocho veintinueve treinta cuarenta cincuenta sesenta setenta ochenta noventa cien ciento doscientos trescientos cuatrocientos quinientos seiscientos setecientos ochocientos novecientos mil millon quinientas'.split())
SAVES = {int(k): v for k, v in S['saves'].items()}; CHIPS = {int(k): v for k, v in S['chips'].items()}; BANNERS = {int(k): v for k, v in S['banners'].items()}
COMBO = {int(k): v for k, v in S['combo'].items()}
STATES = S['states']
R1 = [s for s in STATES if s['rnd'] == 1]; R2 = [s for s in STATES if s['rnd'] == 2]
def state_times(R):
    # estados narrados
    used = {}
    for s in R:
        if s['line'] is None: continue
        i = s['line']; after = used.get(i, t0(i) - 0.01)
        ti = find(i, s['skey'], after=after); used[i] = ti + 0.05
        s['t_in'] = ti
        ws = [w for w in L[i]['words'] if w['s'] > ti + 0.01]
        nxt = ws[0] if ws else None
        if L[i]['words'][[w['s'] for w in L[i]['words']].index(ti)]['w'].endswith(':') and nxt is None: s['t_val'] = ti + 0.6
        # primera palabra numérica justo después del nombre (hasta 3 palabras)
        s['t_val'] = ti + 0.65
        for w in ws[:4]:
            if un(w['w']) in NUMW: s['t_val'] = w['s']; break
    # silenciosos (solo ronda 2): se reparten en el hueco entre dos narrados
    k = 0
    while k < len(R):
        if R[k]['line'] is not None: k += 1; continue
        j = k
        while j < len(R) and R[j]['line'] is None: j += 1
        prev = R[k - 1]; nx = R[j] if j < len(R) else None
        lastv = max([prev['line']] + prev['vlines']); a = t1(lastv) - 0.9
        b = (nx['t_in'] - 0.55) if nx else a + 2.0
        if b - a < 0.3 * (j - k): a = b - 0.3 * (j - k)
        for q in range(k, j):
            u = (q - k) / max(1, j - k); R[q]['t_in'] = a + (b - a) * u; R[q]['t_val'] = R[q]['t_in'] + 0.05; R[q]['silent'] = True
        k = j
    for s in R:
        named = {iso: find(li, kk, after=t0(li)) for iso, (li, kk) in s['keys'].items()}
        if s.get('silent'):
            s['vt'] = {iso: s['t_in'] + 0.12 + 0.05 * n for n, iso in enumerate(s['vic'])}; continue
        rest = [v for v in s['vic'] if v not in named]
        vt = dict(named)
        if rest:
            lv = s['vlines'][-1]; a = min(named.values()) if named else s['t_val'] + 0.5; b = t1(lv) - 0.2
            if s['st'] == 'RI': a = find(10, 'golpe') + 0.3; b = find(10, 'caribe') + 1.6
            for n, iso in enumerate(rest): vt[iso] = a + (b - a) * (n + 0.5) / len(rest)
        s['vt'] = vt
    for a, b in zip(R, R[1:]): a['t_out'] = b['t_in'] - 0.2
state_times(R1); state_times(R2)
R1[-1]['t_out'] = t1(63) + 0.2
R2[-1]['t_out'] = t1(95) + 0.2
T_RESET = find(73, 'volvemos')
T_R2 = t0(72)
T_CHN_BACK = find(70, 'salva')
ER1, ER2, EC = {}, {}, {}
for s in R1:
    for iso, tt in s['vt'].items(): ER1[iso] = tt
for s in R2:
    for iso, tt in s['vt'].items(): ER2[iso] = tt
CK = {}
for li, (sts, key, vics, val) in COMBO.items():
    for n, iso in enumerate(vics): EC[iso] = find(li, {'MEX': 'mexico', 'SAU': 'arabia', 'COD': 'congo', 'DZA': 'argelia', 'LBY': 'libia', 'SDN': 'sudan', 'IDN': 'indonesia', 'KAZ': 'kazajistan', 'ARG': 'argentina',
                                                     'IND': 'india', 'AUS': 'australia', 'BRA': 'brasil', 'CHN': 'china'}[iso], after=t0(li))
    CK[li] = find(li, key, after=t0(li))
COMBO[96] = ('ALL', 'trescientos', [], sum(x['val'] for x in S['states'] if x['rnd'] == 2))
CK[96] = find(96, 'trescientos', after=t0(96))
_t97 = find(97, 'todos', after=t0(97))
_left = [c for c in sorted(POP) if c not in ER2 and c not in ('CHN', 'IND')]
_left.sort(key=lambda c: G[c]['label'][0] if c in G else 0)
EC2 = {c: _t97 + 0.05 + 1.3 * j / max(1, len(_left) - 1) for j, c in enumerate(_left)}
ALL_POP = {k: v for k, v in POP.items()}
def erased_at(iso, t):
    """momento en que se borró (vigente en t) o None."""
    if t < T_RESET + 0.01:
        e = ER1.get(iso)
        if e is None: e = EC.get(iso)
        if iso == 'CHN' and t >= T_CHN_BACK: return None
        return e if e is not None and t >= e else None
    e = ER2.get(iso)
    if e is None: e = EC2.get(iso)
    return e if e is not None and t >= e else None
def alive_count(t):
    return sum(1 for c in ALL_C if erased_at(c, t) is None)
def cur_state(t):
    R = R1 if t < T_RESET else R2
    c = None
    for s in R:
        if t >= s['t_in'] - 0.15: c = s
    return c
SAVE_T = {}
SKEY = {8: 'salvan', 12: 'aguanta', 16: 'salva', 25: 'salva', 29: 'salva', 42: 'aguanta', 43: 'salva', 57: 'salva', 63: 'salva', 76: 'cae', 87: 'salva', 91: 'salva', 95: 'salva'}
for li, (iso, st, rnd, lab) in SAVES.items():
    ts = find(li, SKEY[li], after=t0(li))
    ta = t0(li) if li in (8, 12, 16, 57, 63, 76, 91, 95) else ts - 0.7
    SAVE_T[li] = dict(iso=iso, st=st, rnd=rnd, lab=lab, ta=ta, ts=ts, te=t1(li) + 0.5)

# ------------------------------------------------------------------ cámara
def view_box(isos, k=1.35, up=0.0, minw=900.0, maxw=19000.0):
    bs = np.array([mbox(i) for i in isos]); b = (bs[:, 0].min(), bs[:, 1].min(), bs[:, 2].max(), bs[:, 3].max())
    bw, bh = b[2] - b[0], b[3] - b[1]
    w = min(maxw, max(bw * k, bh * k * 16 / 9, minw)); s = w / W
    return ((b[0] + b[2]) / 2 + 60 * s, (b[1] + b[3]) / 2 + up * s, w)
def view_pt(lon, lat, w, dx=0, dy=60):
    x, y = ee.to_px(lon, lat); s = w / W; return (float(x) + dx * s, float(y) + dy * s, w)
def cluster(isos):
    """evita cruzar la línea de cambio de fecha: si hay países a los dos extremos, usa el grupo más grande."""
    xs = {i: anchor(i)[0] for i in isos}
    if any(x > 0.82 * ee.W for x in xs.values()) and any(x < 0.18 * ee.W for x in xs.values()):
        a = [i for i in isos if xs[i] > 0.5 * ee.W]; b = [i for i in isos if xs[i] <= 0.5 * ee.W]
        return a if len(a) >= len(b) else b
    return isos
WORLD = (10000.0, 4450.0, 17600.0)
def v_state(sts, minw=1100.0): return view_box(['US-' + s for s in sts], 1.9, up=40, minw=minw)
def v_vics(vics, minw=1300.0):
    vs = cluster(vics)
    big = [v for v in vs if (mbox(v)[2] - mbox(v)[0]) > 4] or vs
    return view_box(big, 1.3, up=50, minw=minw)
SEG = [(0.0, None, WORLD, 0.0012)]
def seg(t, du, tgt, push=0.004): SEG.append((t, du, tgt, push))
# gancho
seg(find(0, 'estados') - 0.5, 1.4, view_box(['USA'], 1.25, up=40), 0.006)
seg(find(1, 'estado') - 0.5, 1.3, v_state(['RI'], 700.0), 0.01)
seg(find(1, 'veintitres') - 0.3, 1.2, view_box(['LUX', 'MLT', 'SGP', 'BRB', 'BHR', 'MDV'], 1.1, minw=3000, up=40), 0.004)
seg(find(2, 'pais') - 0.5, 1.3, view_pt(171.0, 7.5, 1500, 0, 40), 0.006)
seg(t0(3) - 0.3, 1.3, WORLD, 0.002)
# estados
def is_multi(s, R): return sum(1 for x in R if x['line'] == s['line']) > 1
for R, mw in ((R1, 900.0), (R2, 1500.0)):
    done_lines = set()
    for s in R:
        if s.get('silent'): continue
        if is_multi(s, R):
            if s['line'] in done_lines: continue
            done_lines.add(s['line']); sts = [x['st'] for x in R if x['line'] == s['line']]
            seg(t0(s['line']) - 0.6, 1.1, v_state(sts, 1600.0), 0.004)
        else:
            seg(s['t_in'] - 0.75, 1.05, v_state([s['st']], mw), 0.01)
        if s['vt'] and not is_multi(s, R):
            tv = min(s['vt'].values())
            seg(tv - 0.45, 1.0, v_vics(s['vic']), 0.004)
for li, sv in SAVE_T.items():
    if sv['iso'] in ('CAN',): tg = view_box(['CAN', 'US-CA'], 1.2, up=40, minw=4000)
    elif sv['iso'] == 'MHL': tg = view_pt(171.0, 7.5, 1400, 0, 0)
    else: tg = view_box([sv['iso']], 2.2, up=-60, minw=1100.0)
    seg(sv['ta'] - 0.45, 1.0, tg, 0.004)
SURV_V = view_box(['RUS', 'CAN', 'AUS', 'ARG', 'IDN', 'BRA'], 1.05, up=30, minw=15000)
seg(t0(64) - 0.4, 1.2, SURV_V, 0.0015)
seg(t0(66) - 0.4, 1.2, view_box(['USA'], 1.2, up=60), 0.003)
seg(CK[67] - 0.6, 1.0, view_box(['US-AK', 'US-TX'], 1.2, up=40, minw=3000), 0.004)
seg(EC['LBY'] - 0.5, 1.1, view_box(['LBY', 'DZA', 'IDN', 'MEX', 'COD'], 1.1, up=40, minw=4000), 0.002)
seg(t0(68) - 0.4, 1.0, view_box(['US-AK', 'US-TX', 'US-CA'], 1.2, up=40, minw=3000), 0.004)
seg(EC['KAZ'] - 0.5, 1.1, view_box(['KAZ', 'ARG'], 1.05, up=40, minw=4000), 0.002)
seg(t0(69) - 0.4, 1.2, WORLD, 0.0015)
seg(T_CHN_BACK - 1.2, 1.1, view_box(['CHN'], 1.5, up=40), 0.004)
seg(t0(71) - 0.3, 1.2, view_box(['CAN', 'RUS'], 1.05, up=60, minw=15000), 0.0015)
seg(t0(72) - 0.4, 1.2, WORLD, 0.0012)
seg(t0(96) - 0.4, 1.2, WORLD, 0.0012)
seg(t0(97) + 0.3, 1.2, view_box(['CHN', 'IND'], 1.4, up=40), 0.003)
seg(t0(98) - 0.4, 1.3, WORLD, 0.001)
SEG.sort(key=lambda x: x[0])
def cam_at(t):
    st = None
    for k, (t0_, dur, tgt, push) in enumerate(SEG):
        if t < t0_: break
        if k == 0: st = (tgt[0], tgt[1], tgt[2] * (1 - push * t)); continue
        prev = _hold(k - 1, t0_)
        u = (t - t0_) / dur
        if u >= 1: st = (tgt[0], tgt[1], tgt[2] * (1 - push * min(t - t0_ - dur, 25)))
        else:
            e = ease(u); d = math.hypot(tgt[0] - prev[0], tgt[1] - prev[1])
            bump = 0.55 * math.log1p(d / (0.5 * (tgt[2] + prev[2])))
            lw = math.log(prev[2]) + (math.log(tgt[2]) - math.log(prev[2])) * e + bump * math.sin(math.pi * e)
            st = (prev[0] + (tgt[0] - prev[0]) * e, prev[1] + (tgt[1] - prev[1]) * e, math.exp(lw))
    return st
@lru_cache(8192)
def _hold(k, tq):
    t0_, dur, tgt, push = SEG[k]
    if k == 0: return (tgt[0], tgt[1], tgt[2] * (1 - push * tq))
    if tq >= t0_ + dur: return (tgt[0], tgt[1], tgt[2] * (1 - push * min(tq - t0_ - dur, 25)))
    return cam_at(tq - 1e-6)
def clamp_cam(c):
    x, y, w = c; w = min(w, ee.W * 1.0, ee.H * 16 / 9 * 0.995); h = w * 9 / 16
    if w > 7000: x = min(max(x, w / 2), ee.W - w / 2)
    y = min(max(y, h / 2), ee.H - h / 2)
    return (x, y, w)

# ------------------------------------------------------------------ mapa por fotograma
US_ST = ['US-' + s['st'] for s in R1]
def played_states(t):
    R = R1 if t < T_RESET else R2
    if t < T_R2 and t > t1(65) + 0.5: return [x['st'] for x in R1]
    return [s['st'] for s in R if t >= s['t_in']]
def draw_map(t, cam):
    img = map_frame(*cam).astype(np.float32)
    s = cam[2] / W
    # 1) borrados en gris (con destello blanco al borrarse)
    gflat, flash = [], []
    for c in ALL_C:
        if not on_screen(c, cam): continue
        e = erased_at(c, t)
        if e is None:
            if T_RESET <= t <= T_RESET + 1.6:   # la ronda 2 devuelve el color con un barrido
                e1 = ER1.get(c) or EC.get(c)
                if e1 is not None:
                    u = (t - T_RESET) / 1.2 - anchor(c)[0] / ee.W * 0.5
                    if u < 0.5: gflat.append((poly_screen(c, cam), 1 - ease(u / 0.5)))
            continue
        a = ease((t - e) / 0.35)
        gflat.append((poly_screen(c, cam), a))
        if t - e < 0.45: flash.append((poly_screen(c, cam), 1 - (t - e) / 0.45))
    if gflat:
        m = np.zeros((H, W), np.uint8)
        full = [r for polys, a in gflat if a >= 0.999 for p in polys for r in p]
        if full: cv2.fillPoly(m, full, 255, lineType=cv2.LINE_AA, shift=3)
        Mk = m.astype(np.float32) / 255
        for polys, a in gflat:
            if a >= 0.999: continue
            m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [r for p in polys for r in p], 255, lineType=cv2.LINE_AA, shift=3)
            Mk = np.maximum(Mk, m.astype(np.float32) / 255 * a)
        lum = cv2.cvtColor(np.clip(img, 0, 255).astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32)[..., None]
        grey = np.clip(np.array(GREY, np.float32) * (0.75 + 0.45 * lum / 255), 0, 255)
        M = Mk[..., None] * 0.9
        img = img * (1 - M) + grey * M
        flat = [r for polys, a in gflat if a > 0.5 for p in polys for r in p]
        stroke(img, flat, (235, 238, 242), 1.2, 0.55)
    for polys, a in flash:
        fill_flat(img, [r for p in polys for r in p], (255, 255, 255), 0.75 * a)
    # 2) estados de EE. UU.: borde fino siempre; los ya jugados, teñidos de amarillo suave
    if on_screen('USA', cam, 400):
        pl = played_states(t)
        fl = [r for st in pl if on_screen('US-' + st, cam) for p in poly_screen('US-' + st, cam) for r in p]
        fill_flat(img, fl, YEL, 0.22)
        stroke(img, flat_of(US_ST, cam), (255, 255, 255), 1.0 if s > 3 else 1.6, 0.55)
    return img

def ghost(img, st, vic, cam, a):
    """silueta del estado (con su bandera) colocada sobre el país más grande que borra."""
    if a <= 0.01: return
    k = kstretch(lat_of(vic)) / kstretch(lat_of('US-' + st))
    ax, ay = anchor('US-' + st); bx, by = anchor(vic)
    draw_flagged(img, 'US-' + st, cam, 0.62 * a, outline=True, shade=False, shift=(bx - ax, by - ay), kx=k, edge_col=YEL)

# ------------------------------------------------------------------ HUD
def shadow_box(base, box, rad, fill, alpha=255, outline=None, ow=0):
    x0, y0, x1, y1 = [int(v) for v in box]
    m = Image.new('RGBA', base.size, (0, 0, 0, 0)); dm = ImageDraw.Draw(m)
    dm.rounded_rectangle((x0 + 3, y0 + 6, x1 + 3, y1 + 6), rad, fill=(0, 0, 0, 90))
    base.alpha_composite(m.filter(ImageFilter.GaussianBlur(6)))
    ImageDraw.Draw(base).rounded_rectangle((x0, y0, x1, y1), rad, fill=fill + (alpha,), outline=outline, width=ow)
T_HUD0 = t0(6) - 0.4
T_FINAL = t0(98)
def hud_alpha(t):
    a = ease((t - T_HUD0) / 0.45) * (1 - ease((t - T_FINAL + 0.2) / 0.5))
    return a
def fmt(n): return f"{int(n):,}".replace(',', '.')
def val_s(s): return fmt(s['val']) + (' KM²' if s['rnd'] == 1 else ' HAB.')
def header(t, lay):
    dl = ImageDraw.Draw(lay)
    shadow_box(lay, (520, 22, 1400, 86), 16, DARK, 235, (255, 255, 255, 50), 2)
    lay.alpha_composite(flag_small('us', 44, 30, 4), (540, 39))
    rnd2 = t >= T_RESET - 0.5
    txt(dl, (600, 50), 'ESTADOS CONTRA PAÍSES' + (' · GENTE' if rnd2 else ' · TAMAÑO'), font(27), (255, 255, 255), 'lm')
    n = alive_count(t)
    txt(dl, (1382, 50), f'/ {NCO}', font(21, 'SemiBold'), (200, 205, 215), 'rm')
    txt(dl, (1322, 50), str(n), font(31), YEL, 'rm')
    txt(dl, (1270, 51), 'VIVOS', font(18, 'SemiBold'), (200, 205, 215), 'rm')
    dl.rounded_rectangle((600, 72, 1382, 77), 3, fill=(255, 255, 255, 40))
    dl.rounded_rectangle((600, 72, 600 + max(6, 782 * n / NCO), 77), 3, fill=YEL + (255,))
def counters(t, lay):
    R = R1 if t < T_RESET else R2
    n = alive_count(t); cs = cur_state(t); k = (cs['k'] + 1) if cs and t >= cs['t_in'] else 0
    last = max([e for c in ALL_C for e in [erased_at(c, t)] if e is not None], default=-9)
    boxes = [('VIVOS', GREEN, str(n), last), ('BORRADOS', GREY, str(NCO - n), last), ('ESTADO', (230, 160, 20), f'{k}', cs['t_in'] if cs else -9)]
    for i, (lab, col, val, tp) in enumerate(boxes):
        x0 = 18 + i * 120; y0 = 958
        sc = 1 + 0.22 * math.sin(math.pi * min(1, max(0, (t - tp) / 0.3)))
        def box(l, ox, oy, col=col, lab=lab, val=val, i=i):
            dd = ImageDraw.Draw(l)
            dd.rounded_rectangle((ox, oy + 5, ox + 110, oy + 101), 14, fill=(0, 0, 0, 80))
            dd.rounded_rectangle((ox, oy, ox + 110, oy + 96), 14, fill=CREAM + (255,), outline=col + (255,), width=4)
            fz = 44 if len(val) <= 3 else 34
            txt(dd, (ox + 55, oy + 40), val, font(fz), tuple(int(v * 0.85) for v in col), 'mm', 2, (40, 30, 20))
            txt(dd, (ox + 55, oy + 79), lab + (' /51' if i == 2 else ''), font(14), (70, 70, 80), 'mm')
        scaled_layer(lay, box, (x0, y0, x0 + 110, y0 + 96), sc)
def state_list(t, lay, a_sp):
    R = R1 if t < T_RESET else R2
    cs = cur_state(t)
    if cs is None: k0 = -1; sl = 1.0
    else:
        k0 = cs['k']; sl = ease((t - cs['t_in'] + 0.2) / 0.35)
    dl = ImageDraw.Draw(lay)
    for j in range(-1, 7):
        k = k0 + j
        if k < 0 or k >= len(R): continue
        y = 112 + (j + (1 - sl)) * 50
        if y < 90 or y > 112 + 6 * 50: continue
        al = 1.0 if j >= 0 else max(0.0, 1 - sl)
        if j == 6: al = sl
        al *= (1 - a_sp)
        if al <= 0.01: continue
        s = R[k]; cur_row = (j == 0)
        fill = CREAM if cur_row else DARK
        dl.rounded_rectangle((1620, y, 1890, y + 42), 10, fill=fill + (int((245 if cur_row else 215) * al),), outline=(255, 255, 255, int(60 * al)), width=2)
        fl = alpha_mul(flag_small('us-' + s['st'].lower(), 38, 28, 4).copy(), al)
        lay.alpha_composite(fl, (1632, int(y + 7)))
        nm = s['name'].upper(); fsz = 21
        while fsz > 11 and font(fsz).getlength(nm) > 175: fsz -= 1
        txt(dl, (1680, y + 21), nm, font(fsz), (INK if cur_row else (255, 255, 255)) + (int(255 * al),), 'lm')
def state_card(t, lay, a_sp):
    cs = cur_state(t)
    if cs is None or t > cs['t_out'] + 0.4: return
    if t0(66) - 0.3 < t < t0(74) - 0.5 or t > T_FINAL - 0.3: return
    c = cs; pc = back((t - c['t_in'] + 0.05) / 0.35)
    nb = sum(1 for v in c['vt'].values() if t >= v)
    def card(l, ox, oy):
        dd = ImageDraw.Draw(l)
        dd.rounded_rectangle((ox, oy + 6, ox + 900, oy + 98), 18, fill=(0, 0, 0, 90))
        dd.rounded_rectangle((ox, oy, ox + 900, oy + 92), 18, fill=CREAM + (255,), outline=(255, 255, 255, 255), width=3)
        dd.rounded_rectangle((ox + 16, oy + 12, ox + 106, oy + 81), 8, fill=(255, 255, 255, 255), outline=(30, 30, 36, 255), width=2)
        l.alpha_composite(flag_small('us-' + c['st'].lower(), 84, 63, 6), (ox + 19, oy + 15))
        nm = c['name'].upper(); fsz = 36
        while fsz > 20 and font(fsz).getlength(nm) > 480: fsz -= 1
        txt(dd, (ox + 124, oy + 30), nm, font(fsz), INK, 'lm')
        end = t > (max(c['vt'].values()) + 0.3 if c['vt'] else c['t_val'] + 0.8)
        if nb > 0: sub, col = f'BORRA A {nb} PAÍS' + ('ES' if nb > 1 else ''), RED
        elif end: sub, col = 'NO BORRA A NADIE', (110, 110, 120)
        else: sub, col = f'ESTADO N.º {c["k"] + 1} DE 51', (140, 140, 150)
        txt(dd, (ox + 126, oy + 68), sub, font(23, 'SemiBold'), col, 'lm')
        if t >= c['t_val'] - 0.05:
            u = back((t - c['t_val'] + 0.05) / 0.3); s = val_s(c)
            def pill(l2, ox2, oy2):
                d2 = ImageDraw.Draw(l2); fz = 34
                while fz > 20 and font(fz).getlength(s) > 260: fz -= 1
                d2.rounded_rectangle((ox2, oy2, ox2 + 290, oy2 + 74), 16, fill=(230, 160, 20, 255), outline=(255, 255, 255, 255), width=3)
                txt(d2, (ox2 + 145, oy2 + 38), s, font(fz), (255, 255, 255), 'mm', 3, (110, 70, 0))
            scaled_layer(l, pill, (ox + 596, oy + 9, ox + 886, oy + 83), max(0.01, u))
        else:
            dd.rounded_rectangle((ox + 790, oy + 26, ox + 860, oy + 66), 12, fill=(225, 220, 205, 255), outline=(150, 145, 135, 255), width=2)
            for q in range(3):
                ph = (t * 3 + q * 0.33) % 1
                dd.ellipse((ox + 806 + q * 16 - 4, oy + 46 - 4 - 3 * math.sin(ph * math.pi), ox + 806 + q * 16 + 4, oy + 46 + 4 - 3 * math.sin(ph * math.pi)), fill=(90, 90, 100, 255))
    ap_out = (1 - ease((t - c['t_out'] - 0.1) / 0.3)) * (1 - a_sp)
    scaled_layer(lay, card, (530, 966, 1430, 1058), (0.85 + 0.15 * min(1, pc) if pc < 1 else 1.0), ap_out)
def chip(lay, t, ta, s2, y=886, a=1.0):
    u = back((t - ta + 0.05) / 0.35)
    if u <= 0: return
    f2 = font(30); w2 = f2.getlength(s2) + 60
    def ch(l, ox, oy):
        dd = ImageDraw.Draw(l)
        dd.rounded_rectangle((ox, oy + 5, ox + w2, oy + 61), 20, fill=(0, 0, 0, 90))
        dd.rounded_rectangle((ox, oy, ox + w2, oy + 56), 20, fill=YEL + (255,), outline=(255, 255, 255, 255), width=4)
        txt(dd, (ox + w2 / 2, oy + 29), s2, f2, INK, 'mm')
    scaled_layer(lay, ch, (960 - w2 / 2, y, 960 + w2 / 2, y + 56), max(0.01, u), a)
def save_panel(t, lay):
    for li, sv in SAVE_T.items():
        if not (sv['ta'] - 0.3 <= t <= sv['te'] + 0.4): continue
        a = fio(t, sv['ta'] - 0.3, sv['te'], 0.35, 0.4)
        iso = sv['iso']; st = sv['st']
        cv = AREA[iso] if sv['rnd'] == 1 else POP[iso]
        stv = next(s['val'] for s in (R1 if sv['rnd'] == 1 else R2) if s['st'] == st)
        unit = ' km²' if sv['rnd'] == 1 else ''
        def pn(l, ox, oy):
            dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 760, 230)
            txt(dd, (ox + 380, oy + 34), 'POR LOS PELOS…', font(32), INK, 'mm')
            mx = max(cv, stv)
            for r_, (fl, nm, v, col) in enumerate([(i2(iso), NAME[iso].upper(), cv, GREEN if sv['lab'].startswith('SE') else RED), ('us-' + st.lower(), STN[st].upper(), stv, (230, 160, 20))]):
                y = oy + 70 + r_ * 62
                l.alpha_composite(flag_small(fl, 54, 40, 5), (ox + 26, y + 4))
                fz = 24
                while fz > 14 and font(fz).getlength(nm) > 200: fz -= 1
                txt(dd, (ox + 92, y + 24), nm, font(fz), INK, 'lm')
                u = ease((t - sv['ta'] - 0.2 - 0.3 * r_) / 0.6); bw = 270 * v / mx * u
                dd.rounded_rectangle((ox + 300, y + 8, ox + 300 + max(10, bw), y + 40), 10, fill=col + (255,))
                txt(dd, (ox + 740, y + 24), fmt(v) + unit, font(24), INK, 'rm')
            if t >= sv['ts'] - 0.05:
                u = back((t - sv['ts'] + 0.05) / 0.35); s2 = sv['lab']; w2 = font(26).getlength(s2) + 40
                col = GREEN if s2.startswith('SE') else RED
                dd.rounded_rectangle((ox + 380 - w2 / 2, oy + 190 - 24 * min(1, u), ox + 380 + w2 / 2, oy + 190 + 24 * min(1, u)), 16, fill=col + (255,), outline=(255, 255, 255, 255), width=3)
                if u > 0.5: txt(dd, (ox + 380, oy + 191), s2, font(26), (255, 255, 255), 'mm')
        scaled_layer(lay, pn, (580, 112, 1340, 342), max(0.01, back((t - sv['ta'] + 0.3) / 0.4)), a)
def survivors_panel(t, lay, li, isos, title, tk):
    if not (t0(li) - 0.2 <= t <= t1(li) + 1.0): return
    a = fio(t, t0(li) - 0.2, t1(li) + 0.6, 0.3, 0.4)
    n = len(isos); per = min(n, 8); rows = (n + per - 1) // per; hh = 80 + rows * 62
    def pn(l, ox, oy):
        dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 1000, hh)
        txt(dd, (ox + 500, oy + 38), title, font(36), INK, 'mm')
        for j, iso in enumerate(isos):
            tj = find(li, {'COD': 'congo', 'SAU': 'arabia'}.get(iso, un(NAME[iso]).split()[0]), after=t0(li)) if tk else t0(li) + 0.3 + 0.08 * j
            ap = min(1, max(0, (t - tj + 0.1) / 0.25))
            if ap <= 0: continue
            r_, c_ = divmod(j, per); rowc = per if r_ < rows - 1 else n - per * (rows - 1)
            x = ox + 500 - rowc * 118 / 2 + c_ * 118
            fl = alpha_mul(flag_small(i2(iso), 70, 52, 6).copy(), ap); l.alpha_composite(fl, (int(x + 24), int(oy + 72 + r_ * 62)))
    scaled_layer(lay, pn, (460, 1050 - hh, 1460, 1050), max(0.01, back((t - t0(li) + 0.2) / 0.4)), a)
def combo_panel(t, lay):
    for li in (67, 68, 69, 96):
        if not (t0(li) - 0.2 <= t <= t1(li) + 0.5): continue
        sts, key, vics, val = COMBO[li]
        a = fio(t, t0(li) - 0.2, t1(li) + 0.2, 0.3, 0.35)
        sts = ['AK', 'TX', 'CA'] if sts == 'ALL' else sts
        def pn(l, ox, oy):
            dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 1000, 120)
            x = ox + 30
            if li in (69, 96):
                l.alpha_composite(flag_small('us', 84, 56, 6), (x, oy + 32)); txt(dd, (x + 100, oy + 60), 'TODO EE. UU.', font(36), INK, 'lm'); x += 360
            else:
                fz = 28 if len(sts) < 3 else 22
                for j, st in enumerate(sts):
                    l.alpha_composite(flag_small('us-' + st.lower(), 60, 42, 6), (int(x), oy + 39)); x += 68
                    txt(dd, (x, oy + 60), STN[st].upper(), font(fz), INK, 'lm'); x += font(fz).getlength(STN[st].upper()) + 10
                    if j < len(sts) - 1: txt(dd, (x, oy + 60), '+', font(36), (230, 160, 20), 'lm'); x += 34
            u = back((t - CK[li] - 0.4) / 0.35)
            if u > 0:
                s = '= ' + fmt(val) + (' PERSONAS' if li == 96 else ' KM²')
                txt(dd, (ox + 975, oy + 60), s, font(int((38 if len(sts) < 3 else 32) * min(1.1, u))), (200, 120, 0), 'rm', 2, (255, 255, 255))
        scaled_layer(lay, pn, (460, 930, 1460, 1050), max(0.01, back((t - t0(li) + 0.2) / 0.4)), a)
def final_table(t, lay):
    if t < t0(98) - 0.2: return
    a = ease((t - t0(98) + 0.2) / 0.4) * (1 - ease((t - t0(104) + 0.2) / 0.4))
    rows = [(99, 'MHL', 'DC', '4 km²'), (100, 'CPV', 'RI', '32 km²'), (101, 'BGR', 'VA', '92 km²'), (102, 'KGZ', 'SD', '220 km²'), (103, 'TCD', 'NY', '29.175 personas')]
    def pn(l, ox, oy):
        dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 1100, 520)
        txt(dd, (ox + 550, oy + 48), 'SE SALVARON POR MENOS', font(44), INK, 'mm')
        for j, (li, iso, st, m) in enumerate(rows):
            u = ease((t - t0(li) + 0.1) / 0.35)
            if u <= 0: continue
            y = oy + 100 + j * 82; xo = (1 - u) * 60
            dd.rounded_rectangle((ox + 30 + xo, y, ox + 1070, y + 70), 14, fill=(255, 255, 255, int(255 * u)), outline=(225, 220, 205, 255), width=2)
            txt(dd, (ox + 62 + xo, y + 35), str(j + 1), font(34), (150, 150, 160), 'mm')
            l.alpha_composite(alpha_mul(flag_small(i2(iso), 62, 46, 5).copy(), u), (int(ox + 92 + xo), y + 12))
            txt(dd, (ox + 170 + xo, y + 35), NAME[iso].upper(), font(30), INK, 'lm')
            txt(dd, (ox + 560, y + 35), 'frente a ' + STN[st], font(24, 'SemiBold'), (120, 120, 130), 'lm')
            txt(dd, (ox + 1050, y + 35), m, font(30), GREEN, 'rm')
    scaled_layer(lay, pn, (410, 140, 1510, 660), max(0.01, back((t - t0(98)) / 0.45)), a)
def cta(t, lay):
    if t < t0(104) - 0.3: return
    ap = back((t - t0(104) + 0.1) / 0.45)
    def c(l, ox, oy):
        dd = ImageDraw.Draw(l)
        dd.rounded_rectangle((ox, oy + 8, ox + 1100, oy + 158), 30, fill=(0, 0, 0, 90))
        dd.rounded_rectangle((ox, oy, ox + 1100, oy + 150), 30, fill=DARK + (240,), outline=(255, 255, 255, 120), width=3)
        txt(dd, (ox + 550, oy + 55), '¿QUÉ ESTADO BORRÓ A TU PAÍS?', font(54), (255, 255, 255), 'mm')
        txt(dd, (ox + 550, oy + 115), 'Te leo en los comentarios', font(32, 'SemiBold'), YEL, 'mm')
    scaled_layer(lay, c, (410, 420, 1510, 570), max(0.01, ap))
# ------------------------------------------------------------------ gancho
def hook_hud(t, lay, cam):
    if t > T_HUD0 + 0.3: return
    d = ImageDraw.Draw(lay)
    ws = L[0]['words']; shrink = ease((t - t0(1) + 0.1) / 0.6); gone = ease((t - find(1, 'estado') + 0.2) / 0.4)
    if gone < 1:
        for li_, (s, w0, col, sz) in enumerate([('SI UN ESTADO ES MÁS', 0, (255, 255, 255), 92), ('GRANDE QUE TU PAÍS…', 7, (255, 255, 255), 92), ('DESAPARECE', 12, YEL, 124)]):
            tw = ws[min(w0, len(ws) - 1)]['s']; u = back((t - tw + 0.15) / 0.4)
            if u <= 0: continue
            sc = (1 - 0.4 * shrink) * (0.6 + 0.4 * min(1.2, u)); y = (330 - 200 * shrink) + li_ * 118 * (1 - 0.4 * shrink)
            def tl(l, ox, oy, s=s, col=col, sz=sz): txt(ImageDraw.Draw(l), (ox + 720, oy + 75), s, font(sz), col, 'mm', 9, (14, 18, 26))
            scaled_layer(lay, tl, (960 - 720, y - 75, 960 + 720, y + 75), max(0.01, sc), 1 - gone)
    # 23 de golpe
    tv = find(1, 'veintitres')
    if tv - 0.2 <= t <= t1(1) + 0.5:
        a = fio(t, tv - 0.2, t1(1) + 0.2)
        def q(l, ox, oy):
            dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 520, 190, DARK, YEL, 5)
            txt(dd, (ox + 260, oy + 80), '23', font(110), YEL, 'mm', 5, (14, 18, 26)); txt(dd, (ox + 260, oy + 160), 'PAÍSES BORRADOS', font(30), (255, 255, 255), 'mm')
        scaled_layer(lay, q, (700, 700, 1220, 890), max(0.01, back((t - tv) / 0.4)), a)
    # 4 km²
    tc = find(2, 'cuatro')
    if t0(2) <= t <= t1(2) + 0.4:
        a = fio(t, t0(2), t1(2) + 0.1); x, y = to_scr(*anchor('MHL'), cam)
        rr = 30 + 7 * math.sin(t * 5); d.ellipse((x - rr, y - rr, x + rr, y + rr), outline=(255, 255, 255, int(255 * a)), width=5)
        ub = back((t - find(2, 'pais') - 0.1) / 0.4)
        if ub > 0:
            R0 = max(8, int(60 * min(1.1, ub))); ball = countryball('mh', R0)
            bl = Image.new('RGBA', (W, H), (0, 0, 0, 0)); bl.alpha_composite(ball, (int(x - 260 - ball.width / 2), int(y + 60 - ball.height / 2)))
            face(bl, x - 260, y + 60 - R0 * 0.05, R0 * 0.36, t, look=(0.5, -0.2), blink_seed=2.0, mood='shock' if t > tc else 'ok')
            lay.alpha_composite(alpha_mul(bl, a))
        u = back((t - tc + 0.1) / 0.35)
        if u > 0:
            def q(l, ox, oy):
                dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 300, 200, DARK, YEL, 5)
                txt(dd, (ox + 150, oy + 85), '4 KM²', font(80), YEL, 'mm'); txt(dd, (ox + 150, oy + 165), '¿QUIÉN?', font(30), (255, 255, 255), 'mm')
            scaled_layer(lay, q, (x + 90, y - 250, x + 390, y - 50), u, a)
            arrow(ImageDraw.Draw(lay), (x + 160, y - 50), (x + 34, y - 14), YEL, 6, 0.2, a)
    # apúntalo
    if t0(3) - 0.2 <= t <= t1(3) + 0.4:
        a = fio(t, t0(3) - 0.2, t1(3) + 0.1)
        def q(l, ox, oy):
            dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 900, 170)
            txt(dd, (ox + 450, oy + 50), '¿CUÁNTOS PAÍSES SOBREVIVEN?', font(44), INK, 'mm')
            txt(dd, (ox + 450, oy + 105), 'APÚNTALO EN LOS COMENTARIOS', font(32), (50, 110, 200), 'mm')
            txt(dd, (ox + 450, oy + 145), 'AL FINAL LO COMPROBAMOS', font(22, 'SemiBold'), GREEN, 'mm')
        scaled_layer(lay, q, (510, 380, 1410, 550), max(0.01, back((t - t0(3) + 0.1) / 0.4)), a)
    # reglas: leyenda
    if t0(4) - 0.2 <= t <= T_HUD0 + 0.3:
        a = fio(t, t0(4) - 0.2, T_HUD0)
        tg = find(4, 'gris'); tv = find(5, 'ciento')
        def lg(l, ox, oy, lab, sub, col, ic):
            dd = ImageDraw.Draw(l)
            dd.rounded_rectangle((ox, oy + 5, ox + 380, oy + 95), 18, fill=(0, 0, 0, 80))
            dd.rounded_rectangle((ox, oy, ox + 380, oy + 90), 18, fill=col + (255,), outline=(255, 255, 255), width=3)
            l.alpha_composite(ic, (ox + 18, oy + 22))
            txt(dd, (ox + 110, oy + 32), lab, font(32), (255, 255, 255), 'lm', 3, tuple(int(c * 0.45) for c in col))
            txt(dd, (ox + 110, oy + 66), sub, font(19, 'SemiBold'), (255, 255, 255), 'lm', 2, tuple(int(c * 0.45) for c in col))
        u1 = back((t - find(4, 'estados') + 0.1) / 0.4); u2 = back((t - tg + 0.1) / 0.4)
        if u1 > 0: scaled_layer(lay, lambda l, ox, oy: lg(l, ox, oy, 'ESTADO', 'del más pequeño al más grande', (230, 160, 20), flag_small('us-ri', 72, 48, 6)), (260, 820, 640, 910), max(0.01, u1), a)
        if u2 > 0: scaled_layer(lay, lambda l, ox, oy: lg(l, ox, oy, 'BORRADO', 'si el estado es más grande', GREY, countryball('lu', 24, True)), (1280, 820, 1660, 910), max(0.01, u2), a)
        if t > tv - 0.1:
            u = back((t - tv) / 0.4)
            def q(l, ox, oy):
                dd = ImageDraw.Draw(l); txt(dd, (ox + 500, oy + 70), '196', font(150), YEL, 'mm', 10, (14, 18, 26)); txt(dd, (ox + 500, oy + 175), 'PAÍSES VIVOS', font(54), (255, 255, 255), 'mm', 7, (14, 18, 26))
            scaled_layer(lay, q, (460, 330, 1460, 560), max(0.01, u), a)

# ------------------------------------------------------------------ fotograma
def biggest(vics):
    vs = [v for v in vics if v in AREA]
    return max(vs, key=lambda v: AREA[v]) if vs else None
def multi_states(s, R): return [x for x in R if x['line'] == s['line'] and x['line'] is not None]
def frame(t):
    cam = clamp_cam(cam_at(t)); s_ = cam[2] / W
    img = draw_map(t, cam)
    R = R1 if t < T_RESET else R2
    cs = cur_state(t)
    showing = []   # (iso, alpha, mood, t_appear)
    # gancho: EE. UU. con su bandera y Rhode Island
    if t < T_HUD0:
        a = fio(t, find(0, 'estados') - 0.3, find(1, 'estado'), 0.4, 0.4)
        if a > 0.01: draw_flagged(img, 'USA', cam, a, dark=True); showing.append(('USA', a, 'ok', find(0, 'estados')))
        a = fio(t, find(1, 'estado') - 0.2, t1(1) + 0.2, 0.3, 0.4)
        if a > 0.01: draw_flagged(img, 'US-RI', cam, a, dark=True); showing.append(('US-RI', a, 'ok', find(1, 'estado')))
    # estado actual (o los de una ráfaga)
    if cs and t0(66) - 0.3 > t or (cs and t > t0(74) - 0.5):
        group = multi_states(cs, R) if cs['line'] is not None and len(multi_states(cs, R)) > 1 else [cs]
        for x in group:
            if t < x['t_in'] - 0.2: continue
            a = ease((t - x['t_in'] + 0.2) / 0.35) * (1 - ease((t - x['t_out'] - 0.1) / 0.3))
            if a > 0.01 and on_screen('US-' + x['st'], cam, 400):
                draw_flagged(img, 'US-' + x['st'], cam, a, dark=True); showing.append(('US-' + x['st'], a, 'ok', x['t_in']))
        # silueta del estado sobre su víctima más grande (ronda 1)
        if cs['rnd'] == 1 and cs['vt'] and len(group) == 1:
            bv = biggest(cluster(list(cs['vt'])))
            if bv:
                tv = min(cs['vt'].values()); te_ = min([cs['t_out'] - 0.2] + [sv['ta'] - 0.3 for sv in SAVE_T.values() if sv['ta'] > tv]); a = fio(t, tv - 0.1, te_, 0.4, 0.3)
                if a > 0.01 and on_screen(bv, cam): ghost(img, cs['st'], bv, cam, a)
    # combinaciones
    for li in (67, 68):
        if t0(li) - 0.3 <= t <= t1(li) + 0.4:
            sts = COMBO[li][0]; a = fio(t, t0(li) - 0.3, t1(li) + 0.2)
            for st in sts:
                if on_screen('US-' + st, cam, 300): draw_flagged(img, 'US-' + st, cam, a, dark=True); showing.append(('US-' + st, a, 'angry', t0(li)))
    if t0(69) - 0.3 <= t <= t1(69) + 0.3:
        a = fio(t, t0(69) - 0.3, t1(69)); draw_flagged(img, 'USA', cam, a * 0.9, dark=True); showing.append(('USA', a, 'angry', t0(69)))
    if find(96, 'todo') - 0.3 <= t <= t1(97) + 0.3:
        a = fio(t, find(96, 'todo') - 0.3, t1(97)); draw_flagged(img, 'USA', cam, a * 0.9, dark=True); showing.append(('USA', a, 'angry', find(96, 'todo')))
    # salvados por los pelos
    for li, sv in SAVE_T.items():
        if sv['ta'] - 0.3 <= t <= sv['te']:
            a = fio(t, sv['ta'] - 0.3, sv['te'] - 0.3)
            if on_screen(sv['iso'], cam) and not tiny(sv['iso'], cam):
                if erased_at(sv['iso'], t) is None: draw_flagged(img, sv['iso'], cam, a, dark=True)
                showing.append((sv['iso'], a, 'shock' if sv['lab'].startswith('CAE') else 'ok', sv['ta']))
    # supervivientes
    for li, isos in ((64, S['surv1']), (71, ['CAN', 'RUS', 'CHN']), (97, ['CHN', 'IND'])):
        if t0(li) - 0.2 <= t <= t1(li) + 1.0:
            a = fio(t, t0(li) - 0.2, t1(li) + 0.6)
            for iso in isos:
                if on_screen(iso, cam) and erased_at(iso, t) is None: draw_flagged(img, iso, cam, a * 0.92, dark=False); showing.append((iso, a, 'ok', t0(li)))
    if T_CHN_BACK - 0.3 <= t <= t1(70) + 0.3:
        a = fio(t, T_CHN_BACK - 0.1, t1(70) + 0.1); draw_flagged(img, 'CHN', cam, a, dark=True); showing.append(('CHN', a, 'ok', T_CHN_BACK))
    base = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert('RGBA')
    d = ImageDraw.Draw(base)
    # víctimas recién borradas: cara de susto o bolita gris + etiqueta
    for c in ALL_C:
        e = erased_at(c, t)
        if e is None or t - e > 1.5 or not on_screen(c, cam, 20): continue
        a = fio(t, e - 0.05, e + 1.2, 0.2, 0.3)
        x, y = to_scr(*anchor(c), cam)
        if not (-40 < x < W + 40 and 60 < y < H + 40): continue
        if tiny(c, cam):
            R0 = int(22 * min(1.1, back((t - e) / 0.35)))
            if R0 > 3:
                b = countryball(i2(c), R0, True); paste_c(base, b, x, y, a)
                fl = Image.new('RGBA', (W, H), (0, 0, 0, 0)); face(fl, x, y - R0 * 0.05, R0 * 0.36, t, mood='shock', blink_seed=len(c)); base.alpha_composite(alpha_mul(fl, a))
        else:
            X0, Y0, X1, Y1 = country_screen(c, cam); Rf = max(10, min(40, 0.09 * min(X1 - X0, Y1 - Y0)))
            fl = Image.new('RGBA', (W, H), (0, 0, 0, 0)); face(fl, x, y, Rf * min(1, back((t - e) / 0.35)), t, mood='shock', blink_seed=len(c)); base.alpha_composite(alpha_mul(fl, a))
        if s_ < 9 or len([1 for k in ALL_C if (erased_at(k, t) or -9) > t - 1.5]) < 8:
            f = font(19); nm = NAME[c].upper(); tw = f.getlength(nm) + 22; ly = y + (30 if tiny(c, cam) else 26)
            d.rounded_rectangle((x - tw / 2, ly, x + tw / 2, ly + 30), 9, fill=(70, 74, 84, int(235 * a)), outline=(255, 255, 255, int(110 * a)), width=2)
            txt(d, (x, ly + 15), nm, f, (255, 255, 255, int(255 * a)), 'mm')
    # caras de los que se muestran (estado actual, salvados, supervivientes)
    for iso, a, mood, ta in showing:
        if not on_screen(iso, cam): continue
        x, y = to_scr(*anchor(iso), cam); X0, Y0, X1, Y1 = country_screen(iso, cam)
        tk = next((tl for tl in TALK.values() if tl['who'] in (iso, iso.replace('US-', ''), iso + '2') and tl['t0'] - 0.1 <= t <= tl['t1'] + 0.1), None)
        talk = min(1.0, vox_env(t) * 9) if tk else 0
        if max(X1 - X0, Y1 - Y0) < 60:
            rr = 24 + 6 * math.sin(t * 4); d.ellipse((x - rr, y - rr, x + rr, y + rr), outline=(255, 255, 255, int(255 * a)), width=4)
            bx, by = x + 150, y - 120
            if bx > 1450: bx = x - 150
            if by < 200: by = y + 130
            d.line((x + (bx - x) * 0.2, y + (by - y) * 0.2, bx - (bx - x) * 0.35, by - (by - y) * 0.35), fill=(255, 255, 255, int(255 * a)), width=4)
            R0 = int(56 * max(0.01, min(1, back((t - ta + 0.1) / 0.45))))
            if R0 > 4:
                ball = countryball(i2(iso) if not iso.startswith('US-') else iso.lower(), R0); paste_c(base, ball, bx, by, a)
                fl = Image.new('RGBA', (W, H), (0, 0, 0, 0)); face(fl, bx, by - R0 * 0.05, R0 * 0.36, t, talk=talk, look=(0.25 * math.sin(t * 0.9), 0.1), blink_seed=len(iso), mood=mood); base.alpha_composite(alpha_mul(fl, a))
            hx, hy, top = bx, by, by - R0 - 10
        else:
            Rf = max(18 if iso.startswith('US-') else 14, min(46, 0.09 * min(X1 - X0, Y1 - Y0)))
            fl = Image.new('RGBA', (W, H), (0, 0, 0, 0)); face(fl, x, y, Rf * max(0.01, min(1.1, back((t - ta + 0.1) / 0.45))), t, talk=talk, look=(0.25 * math.sin(t * 0.9), 0.1), blink_seed=len(iso), mood=mood)
            base.alpha_composite(alpha_mul(fl, a)); hx, hy, top = x, y, Y0
        if iso.startswith('US-') and a > 0.05 and 0 < hx < W and 0 < hy < H:
            f = font(24); nm = STN[iso[3:]].upper(); tw = f.getlength(nm) + 30
            lx0 = min(max(20, hx - tw / 2), 1600 - tw); ly0 = min(max(100, top - 50), 860)
            d.rounded_rectangle((lx0, ly0, lx0 + tw, ly0 + 38), 10, fill=DARK + (int(235 * a),), outline=(255, 255, 255, int(90 * a)), width=2)
            txt(d, (lx0 + tw / 2, ly0 + 19), nm, f, (255, 255, 255, int(255 * a)), 'mm')
        if tk: bubble(base, tk['words'], t, (hx + 40, hy - 30))
    # bolitas que hablan sin estar en pantalla: aparecen abajo a la izquierda
    for tl in TALK.values():
        if not (tl['t0'] - 0.3 <= t <= tl['t1'] + 0.6): continue
        who = tl['who'].rstrip('2'); iso = 'US-' + who if len(who) == 2 else who
        if any(x[0] == iso and on_screen(iso, cam) for x in showing): continue
        a = fio(t, tl['t0'] - 0.3, tl['t1'] + 0.3); bx, by = 250, 760
        if iso in G and on_screen(iso, cam, -80):
            x, y = to_scr(*(tuple(float(v) for v in ee.to_px(75, 60)) if iso == 'RUS' else anchor(iso)), cam)
            if -100 < x < 2020 and -100 < y < 1180: bx, by = min(max(x, 120), 1250), min(max(y, 175 if iso == 'RUS' else 260), 860)
        R0 = int(64 * min(1.1, back((t - tl['t0'] + 0.3) / 0.4)))
        if R0 > 4:
            ball = countryball(i2(iso) if not iso.startswith('US-') else iso.lower(), R0); paste_c(base, ball, bx, by, a)
            fl = Image.new('RGBA', (W, H), (0, 0, 0, 0)); face(fl, bx, by - R0 * 0.05, R0 * 0.36, t, talk=min(1.0, vox_env(t) * 9), look=(0.3, -0.1), blink_seed=3, mood='ok'); base.alpha_composite(alpha_mul(fl, a))
        bubble(base, tl['words'], t, (bx + 40, by - 40))
    # HUD
    ha = hud_alpha(t)
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    hook_hud(t, lay, cam)
    if ha > 0.01:
        hl = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        header(t, hl); counters(t, hl)
        a_sp = 0.0
        for li in (64, 66, 67, 68, 69, 70, 71, 72, 73, 96, 97):
            if t0(li) - 0.3 <= t <= t1(li) + 0.3: a_sp = 1.0
        state_list(t, hl, a_sp); state_card(t, hl, a_sp)
        lay.alpha_composite(alpha_mul(hl, ha))
    for li, (key, lab) in CHIPS.items():
        if t0(li) - 0.2 <= t <= t1(li) + 0.5: chip(lay, t, find(li, key, after=t0(li)), lab, 886 if li not in (22, 55, 89) else 860, fio(t, t0(li), t1(li) + 0.3))
    for li, lab in BANNERS.items():
        if t0(li) - 0.3 <= t <= (t1(li) + 1.2 if li != 98 else t0(98) - 0.1): badge(lay, t, t0(li), lab)
    save_panel(t, lay)
    survivors_panel(t, lay, 64, S['surv1'], 'SOLO SOBREVIVEN 15', True)
    survivors_panel(t, lay, 71, ['CAN', 'RUS'], 'AGUANTAN CANADÁ Y RUSIA', False)
    survivors_panel(t, lay, 97, ['CHN', 'IND'], 'POR POBLACIÓN, SOLO AGUANTAN 2', False)
    combo_panel(t, lay)
    if t0(65) - 0.2 <= t <= t1(65) + 0.4:
        a = fio(t, t0(65) - 0.2, t1(65) + 0.2)
        def q(l, ox, oy):
            dd = ImageDraw.Draw(l); txt(dd, (ox + 500, oy + 70), '181', font(150), (200, 205, 215), 'mm', 10, (14, 18, 26)); txt(dd, (ox + 500, oy + 175), 'PAÍSES BORRADOS', font(54), (255, 255, 255), 'mm', 7, (14, 18, 26))
        scaled_layer(lay, q, (460, 330, 1460, 560), max(0.01, back((t - t0(65)) / 0.4)), a)
    if t >= T_FINAL - 0.3:
        a = ease((t - T_FINAL + 0.3) / 0.5); base.alpha_composite(Image.new('RGBA', (W, H), (8, 16, 24, int(110 * a))))
    final_table(t, lay); cta(t, lay)
    base.alpha_composite(lay)
    return np.asarray(base.convert('RGB'))

if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'still':
        ims = [frame(float(x)) for x in sys.argv[3:]]
        cols = 2 if len(ims) > 1 else 1; rows = (len(ims) + cols - 1) // cols
        sheet = Image.new('RGB', (cols * 960, rows * 540))
        for i, im in enumerate(ims): sheet.paste(Image.fromarray(im).resize((960, 540), Image.LANCZOS), ((i % cols) * 960, (i // cols) * 540))
        sheet.save(sys.argv[2], quality=90)
    elif mode == 'full':
        Image.fromarray(frame(float(sys.argv[3]))).save(sys.argv[2], quality=92)
    else:
        out = sys.argv[2]; a3, a4 = sys.argv[3], sys.argv[4]
        f0, f1 = (int(float(a3) * FPS), int(float(a4) * FPS)) if ('.' in a3 or '.' in a4) else (int(a3), int(a4))
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', out], stdin=subprocess.PIPE)
        import time; tt0 = time.time()
        for fr in range(f0, f1):
            p.stdin.write(frame(fr / FPS).tobytes())
            if (fr - f0) % 300 == 0: print(fr, f'{(time.time() - tt0) / max(1, fr - f0 + 1):.3f} s/f', flush=True)
        p.stdin.close(); p.wait()
