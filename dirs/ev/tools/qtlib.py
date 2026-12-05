"""Utilidades comunes del motor de ¿Qué Tiene? (extraídas de render_mb.py): mapa, banderas, caras, HUD."""
import json, math, pickle, sys, os
from functools import lru_cache
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, '/home/claude/qt/tools'); import ee
W, H, FPS = 1920, 1080, 60
D = '/home/claude/qt/data/'
MAPD = '/home/claude/qtmap/'
G = pickle.load(open(D + 'geo.pkl', 'rb'))
LV = {k: np.load(MAPD + ('map.npy' if k == 1 else f'map_{k}.npy'), mmap_mode='r') for k in (1, 2, 4, 8, 16)}
FONT = D + 'Fredoka.ttf'
OCEAN = (12, 47, 66)
def ease(u): u = min(1, max(0, u)); return u * u * u * (u * (u * 6 - 15) + 10)
def back(u):
    u = min(1, max(0, u)); c = 1.4; return 1 + (c + 1) * (u - 1) ** 3 + c * (u - 1) ** 2
@lru_cache(None)
def font(size, weight='Bold'):
    f = ImageFont.truetype(FONT, size); f.set_variation_by_name(weight); return f
@lru_cache(None)
def flag(iso2, kind='4x3'):
    p = D + f'flags/{iso2}_{kind}.png'
    try: return np.asarray(Image.open(p).convert('RGB'))
    except FileNotFoundError:
        import cairosvg, io
        w, h = (1200, 900) if kind == '4x3' else (400, 400)
        png = cairosvg.svg2png(url=f'/home/claude/gcd/node_modules/flag-icons/flags/{kind}/{iso2}.svg', output_width=w, output_height=h)
        im = Image.open(io.BytesIO(png)).convert('RGB'); im.save(p); return np.asarray(im)
@lru_cache(None)
def flag_small(iso2, w, h, rad=6):
    im = Image.fromarray(flag(iso2)).resize((w, h), Image.LANCZOS).convert('RGBA')
    m = Image.new('L', (w, h), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), rad, fill=255); im.putalpha(m); return im
def mbox(iso):
    g = G[iso]
    if iso in ('USA', 'FJI', 'KIR', 'RUS'):
        rings = g['simp'][8]; big = max(rings, key=lambda r: cv2.contourArea(r[0]))
        x, y = big[0][:, 0], big[0][:, 1]; return np.array([x.min(), y.min(), x.max(), y.max()])
    return g['mbox']
def to_scr(px, py, cam):
    cx, cy, w = cam; s = w / W; return (px - cx) / s + W / 2, (py - cy) / s + H / 2

def paste_c(base, im, x, y, alpha=1.0):
    if alpha < 0.999:
        im = im.copy(); im.putalpha(im.getchannel('A').point(lambda v: int(v * alpha)))
    base.alpha_composite(im, (int(x - im.width / 2), int(y - im.height / 2)))

def map_frame(cx, cy, w):
    s = w / W
    k = 1
    for kk in (2, 4, 8, 16):
        if s / kk >= 0.9: k = kk
    A = LV[k]; sk = s / k
    x0 = (cx - W / 2 * s) / k; y0 = (cy - H / 2 * s) / k
    ix0, iy0 = int(math.floor(x0)) - 2, int(math.floor(y0)) - 2
    ix1, iy1 = int(math.ceil(x0 + W * sk)) + 3, int(math.ceil(y0 + H * sk)) + 3
    cx0, cy0 = max(0, ix0), max(0, iy0); cx1, cy1 = min(A.shape[1], ix1), min(A.shape[0], iy1)
    crop = np.ascontiguousarray(A[cy0:cy1, cx0:cx1])
    M = np.array([[sk, 0, x0 - cx0], [0, sk, y0 - cy0]], np.float64)
    out = cv2.warpAffine(crop, M, (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_CONSTANT, borderValue=OCEAN)
    bg = (out[..., 0] <= 12) & (out[..., 1] < 47) & (out[..., 2] < 66)   # fuera del mapa: océano, sin borde oscuro
    out[bg] = OCEAN
    return out
def poly_screen(iso, cam):
    cx, cy, w = cam; s = w / W
    tol = 0.5
    for t in (1, 2, 4, 8, 16, 32):
        if t <= 0.7 * s: tol = t
    x0, y0 = cx - W / 2 * s, cy - H / 2 * s
    return [[((r - (x0, y0)) / s * 8).round().astype(np.int32) for r in rings] for rings in G[iso]['simp'][tol]]
def on_screen(iso, cam, pad=200):
    cx, cy, w = cam; s = w / W; b = G[iso]['bbox']
    return not (b[2] < cx - (W / 2 + pad) * s or b[0] > cx + (W / 2 + pad) * s or b[3] < cy - (H / 2 + pad) * s or b[1] > cy + (H / 2 + pad) * s)
def mask_of(polys):
    m = np.zeros((H, W), np.uint8)
    flat = [r for p in polys for r in p]
    if flat: cv2.fillPoly(m, flat, 255, lineType=cv2.LINE_AA, shift=3)
    return m
def stroke(img, polys, color, th, alpha=1.0, glow=0.0):
    flat = [r for p in polys for r in p]
    if not flat: return
    lay = np.zeros((H, W), np.uint8)
    cv2.polylines(lay, flat, True, 255, max(1, int(round(th))), lineType=cv2.LINE_AA, shift=3)
    a = lay.astype(np.float32)[..., None] / 255 * alpha
    if glow:
        g = cv2.GaussianBlur(lay, (0, 0), 5).astype(np.float32)[..., None] / 255 * glow
        img[:] = img * (1 - g) + np.array(color, np.float32) * g
    img[:] = img * (1 - a) + np.array(color, np.float32) * a
def flag_fill(img, iso, cam, alpha, mask):
    if alpha <= 0.003: return
    cx, cy, w = cam; s = w / W; x0, y0 = cx - W / 2 * s, cy - H / 2 * s
    b = mbox(iso); fl = flag(G[iso]['iso2'])
    fh, fw = fl.shape[:2]
    sx_ = (b[2] - b[0]) / fw * 1.04; sy_ = (b[3] - b[1]) / fh * 1.04
    sy_ = min(max(sy_, sx_ / 2.6), sx_ * 2.6)
    ccx, ccy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
    A = np.array([[sx_ / s, 0, (ccx - x0 - fw / 2 * sx_) / s], [0, sy_ / s, (ccy - y0 - fh / 2 * sy_) / s]])
    if max(fw * sx_, fh * sy_) / s < 6: return
    f = cv2.warpAffine(fl, A, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT if sx_ / s < 8 else cv2.BORDER_REPLICATE).astype(np.float32)
    lum = cv2.cvtColor(img.astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32)
    hp = lum - cv2.GaussianBlur(lum, (0, 0), 5)
    shade = np.clip(0.80 + 0.38 * lum / 255 + hp / 70, 0.55, 1.3)[..., None]
    f = np.clip(f * shade, 0, 255)
    a = mask.astype(np.float32)[..., None] / 255 * alpha
    img[:] = img * (1 - a) + f * a
def fill_many(img, isos, cam, color, alpha, edge=0.0):
    flat = []
    for iso in isos:
        if on_screen(iso, cam): flat += [r for p_ in poly_screen(iso, cam) for r in p_]
    if not flat or alpha <= 0.005: return
    Mk = np.zeros((H, W), np.uint8); cv2.fillPoly(Mk, flat, 255, lineType=cv2.LINE_AA, shift=3)
    M = Mk.astype(np.float32)[..., None] / 255 * alpha
    img[:] = img * (1 - M) + np.array(color, np.float32) * M
    if edge: stroke(img, [flat], (255, 255, 255), 1.8, edge, 0.3 * edge)

# ------------------------------------------------------------------ caras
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
        if mood == 'sad':
            d.line((ex - r * 0.7, cyp - r * 1.25 - sx * r * 0.2, ex + r * 0.7, cyp - r * 1.25 + sx * r * 0.2), fill=(15, 15, 18, 255), width=int(r * 0.16))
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

DARK = (17, 22, 30); CREAM = (255, 248, 230); INK = (28, 30, 36); YEL = (255, 206, 40)
def txt(d, xy, s, f, fill, anchor='la', stroke_w=0, stroke_fill=(0, 0, 0)):
    d.text(xy, s, font=f, fill=fill, anchor=anchor, stroke_width=stroke_w, stroke_fill=stroke_fill, features=['-kern'])
def shadow_box(base, box, rad, fill, alpha=255, outline=None, ow=0, sh=8):
    x0, y0, x1, y1 = [int(v) for v in box]
    m = Image.new('RGBA', base.size, (0, 0, 0, 0)); dm = ImageDraw.Draw(m)
    dm.rounded_rectangle((x0 + 3, y0 + 6, x1 + 3, y1 + 6), rad, fill=(0, 0, 0, 90))
    m = m.filter(ImageFilter.GaussianBlur(sh)) if sh else m
    base.alpha_composite(m)
    ImageDraw.Draw(base).rounded_rectangle((x0, y0, x1, y1), rad, fill=fill + (alpha,), outline=outline, width=ow)
def scaled_layer(base, draw_fn, box, sc, alpha=1.0):
    x0, y0, x1, y1 = [int(v) for v in box]
    lay = Image.new('RGBA', (x1 - x0 + 40, y1 - y0 + 40), (0, 0, 0, 0)); draw_fn(lay, 20, 20)
    if sc != 1:
        nw, nh = max(1, int(lay.width * sc)), max(1, int(lay.height * sc)); lay = lay.resize((nw, nh), Image.LANCZOS)
    if alpha < 1: lay.putalpha(lay.getchannel('A').point(lambda v: int(v * alpha)))
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    base.alpha_composite(lay, (int(cx - lay.width / 2), int(cy - lay.height / 2)))
def panel(base, box, draw, ap): scaled_layer(base, draw, box, max(0.01, ap))
def card_bg(dd, ox, oy, w, h, fill=CREAM, outline=(255, 255, 255), ow=4, rad=24):
    dd.rounded_rectangle((ox, oy + 8, ox + w, oy + h + 8), rad, fill=(0, 0, 0, 90))
    dd.rounded_rectangle((ox, oy, ox + w, oy + h), rad, fill=fill + (255,) if len(fill) == 3 else fill, outline=outline + (255,) if len(outline) == 3 else outline, width=ow)
@lru_cache(None)
def countryball(iso2, R):
    S3 = 3; r = R * S3
    im = Image.new('RGBA', (2 * r + 12 * S3, 2 * r + 12 * S3), (0, 0, 0, 0))
    fl = Image.fromarray(flag(iso2, '1x1')).resize((2 * r, 2 * r), Image.LANCZOS).convert('RGBA')
    m = Image.new('L', (2 * r, 2 * r), 0); ImageDraw.Draw(m).ellipse((0, 0, 2 * r - 1, 2 * r - 1), fill=255); fl.putalpha(m)
    d = ImageDraw.Draw(im); o = 6 * S3
    d.ellipse((o - 3 * S3, o - 3 * S3, o + 2 * r + 3 * S3, o + 2 * r + 3 * S3), fill=(255, 255, 255, 255))
    im.alpha_composite(fl, (o, o))
    d.ellipse((o, o, o + 2 * r, o + 2 * r), outline=(15, 15, 18, 255), width=int(1.6 * S3))
    return im.resize((im.width // S3, im.height // S3), Image.LANCZOS)
def badge(lay, t, t0, label):
    ap = back((t - t0 + 0.3) / 0.4)
    def b(l, ox, oy):
        dd = ImageDraw.Draw(l); fw = max(420, font(40).getlength(label) + 70)
        ox2 = ox + (1000 - fw) / 2
        dd.rounded_rectangle((ox2, oy + 6, ox2 + fw, oy + 72), 22, fill=(0, 0, 0, 90))
        dd.rounded_rectangle((ox2, oy, ox2 + fw, oy + 66), 22, fill=YEL + (255,), outline=(255, 255, 255, 255), width=4)
        txt(dd, (ox2 + fw / 2, oy + 33), label, font(40), INK, 'mm')
    panel(lay, (460, 104, 1460, 170), b, ap)

def country_screen(iso, cam):
    cx, cy, w = cam; s = w / W; b = mbox(iso)
    return ((b[0] - cx) / s + W / 2, (b[1] - cy) / s + H / 2, (b[2] - cx) / s + W / 2, (b[3] - cy) / s + H / 2)
def bubble(base, text_words, t, anchor, side=1, maxx=None, avoid=None):
    maxx = maxx or (W - 320)
    shown = [w['w'] for w in text_words if t >= w['s'] - 0.05]
    if not shown: return
    f = font(34)
    full = ' '.join(w['w'] for w in text_words)
    lines, cur = [], ''
    for wd in full.split():
        if f.getlength((cur + ' ' + wd).strip()) > 470: lines.append(cur); cur = wd
        else: cur = (cur + ' ' + wd).strip()
    lines.append(cur)
    bw = int(max(f.getlength(x) for x in lines)) + 48; bh = 50 * len(lines) + 26
    ax, ay = anchor
    if ax + 70 + bw > maxx - 10: side = -1
    bx = ax + 70 if side > 0 else ax - 70 - bw; by = ay - bh - 60
    bx = min(max(20, bx), maxx - bw); by = max(105, by)
    if avoid:
        lx0_, ly0_, lx1_, ly1_ = avoid
        if bx < lx1_ + 8 and bx + bw > lx0_ - 8 and by < ly1_ + 8 and by + bh > ly0_ - 8:
            if ly0_ - bh - 14 >= 100: by = ly0_ - bh - 14
            elif side < 0 and lx0_ - bw - 12 >= 20: bx = lx0_ - bw - 12
            else: bx = min(lx1_ + 12, maxx - bw)
    d = ImageDraw.Draw(base)
    d.rounded_rectangle((bx + 4, by + 7, bx + bw + 4, by + bh + 7), 20, fill=(0, 0, 0, 70))
    tx = bx + (40 if side > 0 else bw - 40)
    d.polygon([(tx - 18, by + bh - 3), (tx + 18, by + bh - 3), (ax, ay - 18)], fill=(255, 255, 255, 255), outline=(20, 20, 24, 255))
    d.rounded_rectangle((bx, by, bx + bw, by + bh), 20, fill=(255, 255, 255, 255), outline=(20, 20, 24, 255), width=4)
    d.polygon([(tx - 15, by + bh - 6), (tx + 15, by + bh - 6), (ax + (tx - ax) * 0.1, ay - 22)], fill=(255, 255, 255, 255))
    n = len(shown); k = 0
    for i, ln in enumerate(lines):
        ws = ln.split(); vis = ' '.join(ws[:max(0, n - k)]); k += len(ws)
        if vis: txt(d, (bx + 24, by + 18 + i * 50), vis, f, INK)

def tiny(iso, cam):
    x0, y0, x1, y1 = country_screen(iso, cam)
    return max(x1 - x0, y1 - y0) < 90
def label_scr(iso, cam):
    lx, ly = G[iso]['label']; return to_scr(lx, ly, cam)
ALLISO = [k for k in G if k in G and G[k].get('simp')]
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
