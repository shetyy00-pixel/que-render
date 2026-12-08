"""¿Qué Tiene? — vídeo largo "¿Qué futbolista es el más buscado en cada país?" (estilo clásico, mismo motor que territorio y marcas).
  python3 tools/render_fm.py video out/part.mp4 F0 F1
  python3 tools/render_fm.py still out/x.jpg T1 T2 ...
"""
import json, math, pickle, subprocess, sys, wave, os, difflib, unicodedata
from functools import lru_cache
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, '/home/claude/qt/tools'); import ee

W, H, FPS = 1920, 1080, 60
P = '/home/claude/lx/'
D = '/home/claude/qt/data/'
G = pickle.load(open(D + 'geo.pkl', 'rb'))
TL = json.load(open(P + 'out/timeline.json'))
S = json.load(open(P + 'data/script.json'))
MD = '/home/claude/qtmap/' if os.path.exists('/home/claude/qtmap/map.npy') else D
LV = {k: np.load(MD + ('map.npy' if k == 1 else f'map_{k}.npy'), mmap_mode='r') for k in (1, 2, 4, 8, 16)}
FONT = D + 'Fredoka.ttf'
OCEAN = (12, 47, 66)
GREY = (128, 134, 146)
NCO = 33
NAME_ES = {}
sys.path.insert(0, '/home/claude/qt/tools')
from countries_all import REGIONS
for _, l in REGIONS:
    for a, n, _ in l: NAME_ES[a] = n
NAME_ES['SAH'] = 'Sáhara Occidental'; NAME_ES['GIB'] = 'Gibraltar'

# ------------------------------------------------------------------ tiempos
L = {l['id']: l for l in TL['lines']}
def un(s): return ''.join(ch for ch in unicodedata.normalize('NFD', s.lower()) if unicodedata.category(ch) != 'Mn').strip('¿?¡!.,:;…"')
NUMW = {'cero': '0', 'uno': '1', 'una': '1', 'dos': '2', 'tres': '3', 'cuatro': '4', 'cinco': '5', 'seis': '6', 'siete': '7', 'ocho': '8', 'nueve': '9', 'diez': '10', 'once': '11', 'catorce': '14'}
def script_words(lid):
    ws = L[lid]['words']; toks = S['lines'][lid]['text'].replace('...', '… ').split()
    if len(toks) == len(ws): return [{'w': a, 's': b['s'], 'e': b['e']} for a, b in zip(toks, ws)]
    t0, t1 = L[lid]['t0'], L[lid]['t1']; n = sum(len(x) for x in toks); acc = 0; out = []
    for a in toks:
        out.append({'w': a, 's': t0 + (t1 - t0) * acc / n, 'e': 0}); acc += len(a)
    return out
def find(lid, key, after=-1.0, k=0, end=False, num=False, fail=False):
    ws = [w for w in L[lid]['words'] if w['s'] >= after - 1e-6]
    keys = [un(key)] + ([NUMW[un(key)]] if num and un(key) in NUMW else []) + (['una'] if num and un(key) == 'uno' else [])
    if num: hits = [w for w in ws if un(w['w']) in keys]
    else: hits = [w for w in ws if any(un(w['w']).startswith(kk) for kk in keys)]
    if not hits and fail: return None
    if hits:
        w = hits[min(k, len(hits) - 1)]; return w['e'] if end else w['s']
    sc = [difflib.SequenceMatcher(None, keys[0], un(w['w'])[:len(keys[0]) + 1]).ratio() for w in ws]
    j = int(np.argmax(sc)) if ws else -1
    if j >= 0 and sc[j] > 0.55: return ws[j]['e'] if end else ws[j]['s']
    return max(after, L[lid]['t0'])
def wt(lid, key, k=0, end=False): return find(lid, key, k=k, end=end)
# envolvente de la voz (para mover la boca de las bolitas). El .wav no se sube a GitHub: se guarda la envolvente en .npy
VSR = 48000; ENVR = 200
if os.path.exists(P + 'out/voice.wav') and (not os.path.exists(P + 'out/vox_env.npy') or os.path.getmtime(P + 'out/voice.wav') > os.path.getmtime(P + 'out/vox_env.npy')):
    with wave.open(P + 'out/voice.wav') as wf:
        _v = np.frombuffer(wf.readframes(wf.getnframes()), '<i2').astype(np.float32) / 32768
    _hop = VSR // ENVR; _n = len(_v) // _hop
    _sq = np.convolve(_v * _v, np.ones(1800) / 1800, 'same')
    np.save(P + 'out/vox_env.npy', np.sqrt(_sq[::_hop][:_n]).astype(np.float32))
VENV = np.load(P + 'out/vox_env.npy')
def vox_env(t):
    i = int(t * ENVR); return float(VENV[i]) if 0 <= i < len(VENV) else 0.0
# ------------------------------------------------------------------ utilidades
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
    if iso in ('USA', 'FJI', 'KIR', 'RUS', 'FRA', 'NOR', 'NLD'):
        rings = g['simp'][8]; big = max(rings, key=lambda r: cv2.contourArea(r[0]))
        x, y = big[0][:, 0], big[0][:, 1]; return np.array([x.min(), y.min(), x.max(), y.max()])
    return g['mbox']
def to_scr(px, py, cam):
    cx, cy, w = cam; s = w / W; return (px - cx) / s + W / 2, (py - cy) / s + H / 2

def paste_c(base, im, x, y, alpha=1.0):
    if alpha < 0.999:
        im = im.copy(); im.putalpha(im.getchannel('A').point(lambda v: int(v * alpha)))
    base.alpha_composite(im, (int(x - im.width / 2), int(y - im.height / 2)))
# ------------------------------------------------------------------ mapa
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
    return cv2.warpAffine(crop, M, (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_CONSTANT, borderValue=OCEAN)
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

# ------------------------------------------------------------------ HUD
DARK = (17, 22, 30); CREAM = (255, 248, 230); INK = (28, 30, 36); YEL = (255, 206, 40)
def txt(d, xy, s, f, fill, anchor='la', stroke_w=0, stroke_fill=(0, 0, 0)):
    d.text(xy, s, font=f, fill=fill, anchor=anchor, stroke_width=stroke_w, stroke_fill=stroke_fill)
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
def bubble(base, text_words, t, anchor, side=1):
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
    if ax + 70 + bw > W - 330: side = -1
    bx = ax + 70 if side > 0 else ax - 70 - bw; by = ay - bh - 60
    bx = min(max(20, bx), W - 320 - bw); by = max(105, by)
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

# ------------------------------------------------------------------ fotograma
def tiny(iso, cam):
    x0, y0, x1, y1 = country_screen(iso, cam)
    return max(x1 - x0, y1 - y0) < 90
def label_scr(iso, cam):
    lx, ly = G[iso]['label']; return to_scr(lx, ly, cam)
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

# ------------------------------------------------------------------ cámara

# ================================================================== EXPORTACIONES
CCOL = [(60, 170, 80), (235, 140, 35), (120, 80, 195), (55, 125, 220), (235, 80, 125)]
CAT = [(lab, CCOL[i], ex) for i, (lab, ex) in enumerate(S['catdef'])]
PLY = S['players']
def pcat(code): return PLY[code][2]
def k1(s): return un(s.split()[0])
def fmt_m(v):
    if v is None: return ''
    return f'{v:,}'.replace(',', '.') + ' M$'
ITEMS, CT, BU, SPS = [], [], [], []
for it in S['items']:
    lid = it['id']
    if it['kind'] == 'c':
        tn = L[lid]['t0']; tp = find(lid, k1(it['key']), after=tn + 0.2)
        tf = find(lid, it['fact'], after=tp + 0.1) if it.get('fact') else None
        tp2 = find(lid, k1(it['key2']), after=tp + 0.05) if it.get('key2') else None
        ext = [(find(lid, w, after=tp + 0.1), code) for w, code in it.get('extra', {}).items()]
        groups = []; aft = tp + 0.05
        for w, ds in it.get('dests', []):
            ta = find(lid, w, after=aft); dd_ = []; a2 = ta - 0.05
            for iso_, key_ in ds:
                td = find(lid, key_, after=a2); dd_.append((iso_, td)); a2 = td
            groups.append({'ta': ta, 't0': min(x[1] for x in dd_) - 0.15, 'd': dd_}); aft = ta + 0.1
        for k_, g_ in enumerate(groups): g_['t1'] = groups[k_ + 1]['t0'] if k_ + 1 < len(groups) else 1e9
        c = dict(it, t0=L[lid]['t0'], pill=tp, tnum=tp, tp2=tp2, ext=ext, groups=groups, tfact=tf, talk=L.get('c_' + it['iso']), iso2=G[it['iso']]['iso2'], cat=pcat(it['p']), kind_='c')
        CT.append(c); ITEMS.append(c)
    elif it['kind'] in ('b', 'g'):
        b = dict(it, t0=L[lid]['t0'], kind_=it['kind']); after = L[lid]['t0'] + 0.3
        if it['kind'] == 'g': after = find(lid, 'turismo', after=after) + 0.2
        for m in it['mem']:
            tn = find(lid, k1(m['key']), after=after)
            tp = find(lid, k1(m['pkey']), after=tn + 0.05) if it['kind'] == 'b' else tn
            p = m.get('p', it.get('p'))
            c = dict(iso=m['iso'], name=m['name'], p=p, v=m.get('v'), region=it['region'], t0=b['t0'], pill=tp + 0.05, tnum=tp, talk=None,
                     iso2=G[m['iso']]['iso2'], cat=pcat(p), kind_='cb', burst=lid, tfact=None)
            CT.append(c); after = tp + 0.05
        b['members'] = [x for x in CT if x.get('burst') == lid]
        BU.append(b); ITEMS.append(b)
    else:
        x = dict(it, t0=L[lid]['t0'], kind_='s'); SPS.append(x); ITEMS.append(x)
CT.sort(key=lambda c: c['pill'])
for i, c in enumerate(CT): c['idx'] = i
ITEMS.sort(key=lambda x: x['t0'])
T_E1 = L['e1']['t0']
for k, x in enumerate(ITEMS):
    nxt = ITEMS[k + 1]['t0'] if k + 1 < len(ITEMS) else T_E1
    x['next_t0'] = nxt; x['t1'] = nxt - 0.15
for x in ITEMS:
    if x['kind_'] in ('b', 'g', 's'): x['t1'] = x['next_t0'] - 0.3
for c in CT:
    if c['kind_'] == 'cb': c['t1'] = c['pill'] + 0.3
    if c['kind_'] == 'c' and c['talk']: c['t1'] = max(c['t1'], c['talk']['t1'] + 0.4)
prev_reg = None
for x in ITEMS:
    x['newreg'] = x['region'] != prev_reg; prev_reg = x['region']
def at(lst, t, pre=0.5, post=0.3):
    for x in lst:
        if x['t0'] - pre <= t <= x['t1'] + post: return x
    return None
T_START = ITEMS[0]['t0']; T_VAMOS = L['h4']['t1']
T_RANK = next(sp for sp in SPS if sp['type'] == 'rank')['t0']; T_END = T_RANK - 0.3
HOOKP = [('cafe', 'cafe', ['BRA', 'COL']), ('cobre', 'cobre', ['CHL', 'PER']), ('coche', 'coche', ['MEX'])]
T_H2 = [find('h2', k) for _, k, _ in HOOKP]
T_COL = find('h3', 'puros'); T_NO = find('h3', 'no', after=find('h3', 'mundo')); HISO = 'CUB'
T_PP = wt('h4', 'pais'); T_LEG = [T_PP - 0.2 + 0.22 * i for i in range(5)]
PISOS = {}
for c in CT: PISOS.setdefault(c['p'], []).append(c['iso'])

# ------------------------------------------------------------------ iconos de producto (Fluent Emoji 3D, MIT)
FOTO = P + 'fotos/'
@lru_cache(None)
@lru_cache(128)
def icon_src(code):
    """Recorte PNG sin fondo, ajustado a un cuadrado (centrado, sin márgenes vacíos)."""
    im = Image.open(FOTO + code + '.png').convert('RGBA'); bb = im.getchannel('A').point(lambda v: 255 if v > 20 else 0).getbbox()
    if bb: im = im.crop(bb)
    S_ = max(im.size); sq = Image.new('RGBA', (S_, S_), (0, 0, 0, 0)); sq.alpha_composite(im, ((S_ - im.width) // 2, (S_ - im.height) // 2))
    return sq
@lru_cache(64)
def cutout(code, D):
    """Foto recortada grande, sin círculo, con sombra suave y contorno blanco (gancho)."""
    ic = icon_src(code).resize((D, D), Image.LANCZOS); pad = D // 8
    im = Image.new('RGBA', (D + 2 * pad, D + 2 * pad), (0, 0, 0, 0))
    a = ic.getchannel('A'); big = Image.new('L', im.size, 0); big.paste(a, (pad, pad))
    edge = big.filter(ImageFilter.MaxFilter(9)); sh = big.filter(ImageFilter.GaussianBlur(D / 30))
    im.paste((0, 0, 0, 0), (0, 0) + im.size)
    shadow = Image.new('RGBA', im.size, (0, 0, 0, 0)); shadow.putalpha(sh.point(lambda v: int(v * 0.55)))
    im.alpha_composite(shadow, (8, 12))
    wh = Image.new('RGBA', im.size, (255, 255, 255, 0)); wh.putalpha(edge); im.alpha_composite(wh)
    im.alpha_composite(ic, (pad, pad)); return im
@lru_cache(256)
def photo(code, D, ring=True):
    """Icono del producto sobre círculo blanco, con aro del color de la categoría."""
    D = max(8, int(D)); S3 = 3; d3 = D * S3; col = CAT[pcat(code)][1]
    im = Image.new('RGBA', (d3, d3), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse((0, 0, d3 - 1, d3 - 1), fill=(255, 255, 255, 255))
    ic = icon_src(code); k = int(d3 * 0.78); ic = ic.resize((k, k), Image.LANCZOS)
    im.alpha_composite(ic, ((d3 - k) // 2, (d3 - k) // 2))
    if ring:
        w1 = max(2, int(d3 * 0.06)); w2 = max(2, int(d3 * 0.03))
        d.ellipse((0, 0, d3 - 1, d3 - 1), outline=col + (255,), width=w1)
        d.ellipse((w1, w1, d3 - 1 - w1, d3 - 1 - w1), outline=(255, 255, 255, 255), width=w2)
    return im.resize((D, D), Image.LANCZOS)
@lru_cache(512)
def chip(code, h=56, a255=255):
    """Píldora del producto: icono en círculo a la izquierda + nombre."""
    nm, _, cat = PLY[code]; col = CAT[cat][1]; S3 = 2
    D = int(h * 1.32); f = font(int(h * 0.5))
    w = int(D + h * 0.2 + f.getlength(nm) + h * 0.45)
    im = Image.new('RGBA', ((w + 8) * S3, (D + 8) * S3), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    oy = (D - h) // 2; r = int(h * 0.3) * S3; x0 = int(D * 0.5)
    d.rounded_rectangle(((x0 + 2) * S3, (oy + 6) * S3, (w + 2) * S3, (oy + h + 6) * S3), r, fill=(0, 0, 0, 90))
    d.rounded_rectangle((x0 * S3, oy * S3, w * S3, (oy + h) * S3), r, fill=col + (255,), outline=(255, 255, 255, 255), width=max(2, int(h * 0.06)) * S3)
    tx = int(D + h * 0.18)
    txt(d, (tx * S3, (oy + h // 2) * S3 + S3), nm, font(int(h * 0.5) * S3), (255, 255, 255), 'lm', max(1, int(h * 0.05)) * S3, tuple(int(v * 0.45) for v in col))
    im.alpha_composite(photo(code, D * S3), (0, 0))
    return im.resize((im.width // S3, im.height // S3), Image.LANCZOS)
@lru_cache(2048)
def ini_badge(code, R): return photo(code, max(12, int(2 * R)))
@lru_cache(64)
def big_player(code, D):
    """Icono grande en círculo con el nombre debajo (gancho, final)."""
    nm = PLY[code][0]; col = CAT[pcat(code)][1]; f = font(int(D * 0.17))
    pw = int(max(D * 0.9, f.getlength(nm) + D * 0.2)); ph = int(D * 0.26); W2 = max(D, pw) + 10
    im = Image.new('RGBA', (W2, D + ph // 2 + 12), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    co = cutout(code, int(D * 1.0)); im.alpha_composite(co, ((W2 - co.width) // 2, -int(D * 0.06)))
    x0 = (W2 - pw) // 2; y0 = D - ph // 2
    d.rounded_rectangle((x0, y0, x0 + pw, y0 + ph), ph // 2, fill=col + (255,), outline=(255, 255, 255, 255), width=4)
    txt(d, (W2 / 2, y0 + ph / 2 + 1), nm, f, (255, 255, 255), 'mm', 3, tuple(int(v * 0.45) for v in col))
    return im
def chip_at(base, code, x, y, u, h=56, alpha=1.0):
    if u <= 0.01: return
    im = chip(code, h)
    if u != 1: im = im.resize((max(1, int(im.width * u)), max(1, int(im.height * u))), Image.LANCZOS)
    paste_c(base, im, x, y, alpha)

# ------------------------------------------------------------------ cámara
def view_box(isos, k=1.35, up=0.0, minw=900.0, extra=()):
    bs = [mbox(i) for i in isos]
    for lon, lat in extra:
        x, y = ee.to_px(lon, lat); bs.append(np.array([x, y, x, y]))
    bs = np.array(bs); b = (bs[:, 0].min(), bs[:, 1].min(), bs[:, 2].max(), bs[:, 3].max())
    bw, bh = b[2] - b[0], b[3] - b[1]
    w = max(bw * k, bh * k * 16 / 9, minw); s = w / W
    return ((b[0] + b[2]) / 2 + 60 * s, (b[1] + b[3]) / 2 + up * s, w)
def view_pt(lon, lat, w, dx=0, dy=60):
    x, y = ee.to_px(lon, lat); s = w / W; return (float(x) + dx * s, float(y) + dy * s, w)
LATAM = ['MEX', 'BRA', 'ARG', 'CHL', 'COL', 'PER', 'VEN', 'CUB']
WORLD = view_box(LATAM, 1.12, up=-40)
HOOK0 = view_box(LATAM + ['USA'], 1.05, up=-20)
BIGV = {'BRA': 1.25, 'MEX': 1.45, 'ARG': 1.25, 'CHL': 1.2}
CAMS = {'CHL': lambda c: view_box(['CHL', 'ARG'], 1.3, up=-30), 'TTO': lambda c: view_box(['TTO'], 3.0, up=80, minw=700.0),
        'SUR': lambda c: view_box(['SUR', 'GUY'], 1.5, up=80), 'PAN': lambda c: view_box(['PAN', 'CRI'], 1.4, up=80, minw=800.0),
        'CUB': lambda c: view_box(['CUB'], 1.35, up=80), 'DOM': lambda c: view_box(['DOM', 'HTI'], 1.5, up=80)}
def view_country(c):
    iso = c['iso']
    if iso in CAMS: return CAMS[iso](c)
    if iso in BIGV: return view_box([iso], BIGV[iso], up=70)
    return view_box([iso], 1.8, up=80, minw=800.0)
SEG = [(0.0, None, HOOK0, 0.0015)]
for k, (code, key, isos) in enumerate(HOOKP):
    SEG.append((T_H2[k] - 0.45, 1.0, view_box(isos, 1.6 if len(isos) > 1 else 1.9, up=40), 0.006))
SEG.append((L['h2']['segs'][-1]['s'] - 0.3, 1.2, WORLD, 0.004))
SEG.append((T_COL - 0.6, 1.2, view_box(['CUB', 'DOM'], 1.6, up=60), 0.006))
SEG.append((T_PP - 0.5, 1.2, WORLD, 0.004))
for x in ITEMS:
    if x['kind_'] == 'c':
        st = x['t0'] - (1.25 if x['newreg'] else 0.75); du = 1.6 if x['newreg'] else 1.05
        SEG.append((st, du, view_country(x), 0.012))
        for g_ in x['groups']:
            isos_ = [x['iso']] + [d_[0] for d_ in g_['d']]
            v_ = view_box(isos_, 1.42, up=30, minw=1500.0)
            SEG.append((g_['t0'] - 0.35, 1.25, (v_[0] + 150 * v_[2] * 1.06 / W, v_[1], v_[2] * 1.06), 0.004))
    elif x['kind_'] == 'b':
        isos = [m['iso'] for m in x['members']]
        n = len(isos); cols = n if n <= 5 else (n + 1) // 2; rows = (n + cols - 1) // cols
        top = 1050 - rows * 176 - 16; avail = top - 110
        bs = np.array([mbox(i) for i in isos]); b = (bs[:, 0].min(), bs[:, 1].min(), bs[:, 2].max(), bs[:, 3].max())
        w = max((b[2] - b[0]) * W / 1450, (b[3] - b[1]) * W / (avail * 0.85), 900.0); s_ = w / W
        cyc = (b[1] + b[3]) / 2 - ((110 + top) / 2 - H / 2) * s_
        SEG.append((x['t0'] - 0.6, 1.25, ((b[0] + b[2]) / 2 - 60 * s_, cyc, w), 0.003))
    elif x['kind_'] == 'g':
        SEG.append((x['t0'] - 0.6, 1.3, view_box([m['iso'] for m in x['members']], 1.25, up=110, minw=1000.0), 0.003))
    elif x['type'] == 'puros': SEG.append((x['t0'] - 0.5, 1.3, view_box(['CUB', 'DOM', 'HTI', 'JAM'], 1.3, up=170), 0.003))
    elif x['type'] == 'litio': SEG.append((x['t0'] - 0.5, 1.3, view_box(['CHL', 'ARG', 'BOL'], 1.25, up=-90, extra=[(-38.0, -30.0)]), 0.003))
    elif x['type'] == 'brasil':
        SEG.append((x['t0'] - 0.5, 1.2, view_box(['BRA'], 1.25, up=0, extra=[(-15.0, -10.0)]), 0.003))
        tc_ = find('sp_brasil', 'cafe', k=1)
        SEG.append((tc_ - 0.9, 1.2, view_box(['BRA', 'USA', 'DEU', 'ITA', 'BEL'], 1.12, up=-30, extra=[(25.0, -30.0)]), 0.002))
    elif x['type'] == 'clientes': SEG.append((x['t0'] - 0.5, 1.4, view_box(['CHN', 'USA', 'BRA', 'CHL', 'ARG'], 1.2, up=-20), 0.002))
    elif x['type'] == 'rank': SEG.append((x['t0'] - 0.5, 1.6, view_box(LATAM, 1.12, up=0, extra=[(-5.0, 0.0)]), 0.002))
SEG.sort(key=lambda x: x[0])
# ---- que nunca se vean los bordes vacíos del mapa (esquinas fuera de la proyección)
_LT = np.linspace(0, 90, 400); _XS = np.array([ee.to_px(180, l)[0] for l in _LT]); _YS = np.array([ee.to_px(180, l)[1] for l in _LT])
def _xext(y):
    yy = min(max(y, 0.0), ee.H - y); return float(np.interp(yy, _YS[::-1], _XS[::-1]))
def _fits(cx, cy, w):
    h = w * 9 / 32
    if cy - h < 0 or cy + h > ee.H: return False
    r = min(_xext(cy - h), _xext(cy + h)); return cx + w / 2 <= r - 8 and cx - w / 2 >= ee.W - r + 8
def clamp_cam(st):
    cx, cy, w = st
    if _fits(cx, cy, w): return st
    h = w * 9 / 32
    if 2 * h < ee.H - 2: cy = min(max(cy, h + 1), ee.H - h - 1)
    r = _xext(cy - h) if cy - h < ee.H - cy - h else _xext(cy + h); r = min(_xext(cy - h), _xext(cy + h))
    if w < 2 * r - ee.W - 20: cx = min(max(cx, ee.W - r + 9 + w / 2), r - 9 - w / 2)
    if _fits(cx, cy, w): return (cx, cy, w)
    lo, hi = 500.0, w
    for _ in range(30):
        m = (lo + hi) / 2
        if _fits(cx, cy, m): lo = m
        else: hi = m
    return (cx, cy, lo)
def cam_at(t): return clamp_cam(_cam_at(t))
def _cam_at(t):
    st = None
    for k, (t0, dur, tgt, push) in enumerate(SEG):
        if t < t0: break
        if k == 0: st = (tgt[0], tgt[1], tgt[2] * (1 - push * t)); continue
        prev = cam_eval_hold(k - 1, t0)
        u = (t - t0) / dur
        if u >= 1: st = (tgt[0], tgt[1], tgt[2] * (1 - push * min(t - t0 - dur, 25)))
        else:
            e = ease(u); d = math.hypot(tgt[0] - prev[0], tgt[1] - prev[1])
            bump = 0.55 * math.log1p(d / (0.5 * (tgt[2] + prev[2])))
            lw = math.log(prev[2]) + (math.log(tgt[2]) - math.log(prev[2])) * e + bump * math.sin(math.pi * e)
            st = (prev[0] + (tgt[0] - prev[0]) * e, prev[1] + (tgt[1] - prev[1]) * e, math.exp(lw))
    return st
def cam_eval_hold(k, t):
    t0, dur, tgt, push = SEG[k]
    if k == 0: return (tgt[0], tgt[1], tgt[2] * (1 - push * t))
    if t >= t0 + dur: return (tgt[0], tgt[1], tgt[2] * (1 - push * min(t - t0 - dur, 25)))
    return _cam_at(t - 1e-6)
def pt_scr(lon, lat, cam):
    x, y = ee.to_px(lon, lat); return to_scr(float(x), float(y), cam)
def fio(t, a, b, fi=0.3, fo=0.3): return ease((t - a) / fi) * (1 - ease((t - b) / fo))

# ------------------------------------------------------------------ HUD
def hud(t, base, cam):
    a_h = ease((t - T_START + 0.45) / 0.45) * (1 - ease((t - T_END) / 0.5))
    if a_h <= 0.01: return
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
    done = sum(1 for c in CT if t >= c['pill'])
    shadow_box(lay, (560, 22, 1360, 86), 16, DARK, 235, (255, 255, 255, 50), 2)
    dl.ellipse((594, 36, 626, 68), fill=(255, 255, 255)); dl.polygon([(610, 44), (618, 50), (615, 60), (605, 60), (602, 50)], fill=INK)
    txt(dl, (642, 50), '¿QUÉ EXPORTA CADA PAÍS?', font(28), (255, 255, 255), 'lm')
    txt(dl, (1342, 50), f'/ {NCO}', font(21, 'SemiBold'), (200, 205, 215), 'rm')
    txt(dl, (1284, 50), str(done), font(31), YEL, 'rm')
    dl.rounded_rectangle((642, 72, 1342, 77), 3, fill=(255, 255, 255, 40))
    dl.rounded_rectangle((642, 72, 642 + max(6, 700 * done / NCO), 77), 3, fill=YEL + (255,))
    # lista de próximos
    seq = [x for x in ITEMS if x['kind_'] in ('c', 'b', 'g')]
    k0 = 0
    for k, x in enumerate(seq):
        if t >= x['t0'] - 0.12: k0 = k
    sl = ease((t - seq[k0]['t0'] + 0.2) / 0.4)
    lst_a = 1 - ease((t - seq[-1]['t1'] - 0.1) / 0.4)
    for j in (range(-1, 7) if lst_a > 0.01 else []):
        k = k0 + j
        if k < 0 or k >= len(seq): continue
        y = 112 + (j + (1 - sl)) * 50
        if y < 90 or y > 112 + 6 * 50: continue
        al = 1.0 if j >= 0 else max(0.0, 1 - sl)
        if j == 6: al = sl
        al *= lst_a
        x = seq[k]; cur_row = (j == 0)
        fill = CREAM if cur_row else DARK
        dl.rounded_rectangle((1620, y, 1890, y + 42), 10, fill=fill + (int((245 if cur_row else 215) * al),), outline=(255, 255, 255, int(60 * al)), width=2)
        if x['kind_'] == 'c': fl = flag_small(x['iso2'], 38, 28, 4); nm = x['name'].upper()
        else: fl = flag_small(G[x['members'][0]['iso']]['iso2'], 38, 28, 4); nm = x['title']
        if al < 1: fl = fl.copy(); fl.putalpha(fl.getchannel('A').point(lambda v: int(v * al)))
        lay.alpha_composite(fl, (1632, int(y + 7)))
        fsz = 21
        while fsz > 11 and font(fsz).getlength(nm) > 175: fsz -= 1
        txt(dl, (1680, y + 21), nm, font(fsz), (INK if cur_row else (255, 255, 255)) + (int(255 * al),), 'lm')
    # contadores
    counts = [0] * 5; pops = [-9.0] * 5
    for c in CT:
        if t >= c['pill']: counts[c['cat']] += 1; pops[c['cat']] = max(pops[c['cat']], c['pill'])
    for i, (lab, col, _) in enumerate(CAT):
        x0 = 18 + i * 92; y0 = 958
        sc = 1 + 0.25 * math.sin(math.pi * min(1, max(0, (t - pops[i]) / 0.35)))
        def box(l, ox, oy, i=i, col=col, lab=lab):
            dd = ImageDraw.Draw(l)
            dd.rounded_rectangle((ox, oy + 5, ox + 84, oy + 101), 14, fill=(0, 0, 0, 80))
            dd.rounded_rectangle((ox, oy, ox + 84, oy + 96), 14, fill=CREAM + (255,), outline=col + (255,), width=4)
            txt(dd, (ox + 42, oy + 40), str(counts[i]), font(44), tuple(int(v * 0.85) for v in col), 'mm', 2, (40, 30, 20))
            fs = 14
            while fs > 9 and font(fs).getlength(lab) > 76: fs -= 1
            txt(dd, (ox + 42, oy + 79), lab, font(fs), (70, 70, 80), 'mm')
        scaled_layer(lay, box, (x0, y0, x0 + 84, y0 + 96), sc)
    # tarjeta
    cur = None
    for c in CT:
        if c['kind_'] == 'c' and c['t0'] - 0.12 <= t <= c['t1']: cur = c
    if cur:
        c = cur; pc = back((t - c['t0'] + 0.05) / 0.35)
        def card(l, ox, oy, c=c):
            dd = ImageDraw.Draw(l)
            dd.rounded_rectangle((ox, oy + 6, ox + 900, oy + 98), 18, fill=(0, 0, 0, 90))
            dd.rounded_rectangle((ox, oy, ox + 900, oy + 92), 18, fill=CREAM + (255,), outline=(255, 255, 255, 255), width=3)
            dd.rounded_rectangle((ox + 16, oy + 12, ox + 106, oy + 81), 8, fill=(255, 255, 255, 255), outline=(30, 30, 36, 255), width=2)
            l.alpha_composite(flag_small(c['iso2'], 84, 63, 6), (ox + 19, oy + 15))
            nm = c['name'].upper(); fsz = 36
            while fsz > 20 and font(fsz).getlength(nm) > 400: fsz -= 1
            txt(dd, (ox + 124, oy + 32), nm, font(fsz), INK, 'lm')
            sub = ('SU PRODUCTO ESTRELLA' + (' · Y ' + PLY[c['p2']][0] if c.get('p2') and t >= c['tp2'] - 0.05 else '')) if t >= c['tnum'] else '¿QUÉ ES LO QUE MÁS VENDE?'
            txt(dd, (ox + 126, oy + 68), sub, font(18, 'SemiBold'), (130, 130, 140), 'lm')
            if t >= c['tnum'] - 0.05:
                u = back((t - c['tnum'] + 0.05) / 0.3); im = chip(c['p'], 62)
                if u < 1: im = im.resize((max(1, int(im.width * max(0.05, u))), max(1, int(im.height * max(0.05, u)))), Image.LANCZOS)
                paste_c(l, im, ox + 885 - chip(c['p'], 62).width / 2, oy + 46)
            else:
                dd.rounded_rectangle((ox + 790, oy + 26, ox + 860, oy + 66), 12, fill=(225, 220, 205, 255), outline=(150, 145, 135, 255), width=2)
                for q in range(3):
                    ph = (t * 3 + q * 0.33) % 1
                    dd.ellipse((ox + 806 + q * 16 - 4, oy + 46 - 4 - 3 * math.sin(ph * math.pi), ox + 806 + q * 16 + 4, oy + 46 + 4 - 3 * math.sin(ph * math.pi)), fill=(90, 90, 100, 255))
        ap_out = 1 - ease((t - c['t1'] + 0.25) / 0.25)
        scaled_layer(lay, card, (530, 966, 1430, 1058), (0.85 + 0.15 * min(1, pc) if pc < 1 else 1.0), ap_out)
        if c.get('tfact') and t >= c['tfact'] - 0.05 and c.get('chip'):
            u = back((t - c['tfact'] + 0.05) / 0.35)
            s2 = c['chip']; f2 = font(30); w2 = f2.getlength(s2) + 60
            def ch(l, ox, oy):
                dd = ImageDraw.Draw(l)
                dd.rounded_rectangle((ox, oy + 5, ox + w2, oy + 61), 20, fill=(0, 0, 0, 90))
                dd.rounded_rectangle((ox, oy, ox + w2, oy + 56), 20, fill=YEL + (255,), outline=(255, 255, 255, 255), width=4)
                txt(dd, (ox + w2 / 2, oy + 29), s2, f2, INK, 'mm')
            scaled_layer(lay, ch, (960 - w2 / 2, 886, 960 + w2 / 2, 942), max(0.01, u), ap_out)
    for x in ITEMS:
        if x['newreg'] and x is not ITEMS[0] and x['t0'] - 1.0 <= t <= x['t0'] + 1.8:
            ap = back((t - x['t0'] + 1.0) / 0.4) * (1 - ease((t - x['t0'] - 1.4) / 0.4))
            if ap > 0.01:
                def rg(l, ox, oy, nm=x['region']):
                    dd = ImageDraw.Draw(l); fw = font(46).getlength(nm) + 80; ox2 = ox + (700 - fw) / 2
                    dd.rounded_rectangle((ox2, oy + 6, ox2 + fw, oy + 82), 22, fill=(0, 0, 0, 90))
                    dd.rounded_rectangle((ox2, oy, ox2 + fw, oy + 76), 22, fill=YEL + (255,), outline=(255, 255, 255, 255), width=4)
                    txt(dd, (ox2 + fw / 2, oy + 38), nm, font(46), INK, 'mm')
                scaled_layer(lay, rg, (610, 110, 1310, 186), ap)
    if a_h < 1: lay.putalpha(lay.getchannel('A').point(lambda v: int(v * a_h)))
    base.alpha_composite(lay)

def group_panel(lay, t, g):
    mem = g['members']; n = len(mem); per = 4; rows = (n + per - 1) // per
    tt = find(g['id'], 'turismo')
    def pn(l, ox, oy):
        dd = ImageDraw.Draw(l); hh = 96 + rows * 64
        card_bg(dd, ox, oy, 1000, hh)
        txt(dd, (ox + 30, oy + 44), f'{n} ISLAS', font(38), INK, 'lm')
        if t >= tt - 0.05:
            u = back((t - tt + 0.05) / 0.35); im = chip(g['p'], 50)
            if u < 1: im = im.resize((max(1, int(im.width * max(0.05, u))), max(1, int(im.height * max(0.05, u)))), Image.LANCZOS)
            paste_c(l, im, ox + 960 - chip(g['p'], 50).width / 2, oy + 44)
        for j, c in enumerate(mem):
            ap = min(1, max(0, (t - c['pill'] + 0.1) / 0.25))
            if ap <= 0: continue
            r_, c_ = divmod(j, per); x = ox + 30 + c_ * 240; y = oy + 92 + r_ * 64
            fl = flag_small(c['iso2'], 56, 42, 5)
            if ap < 1: fl = fl.copy(); fl.putalpha(fl.getchannel('A').point(lambda v: int(v * ap)))
            l.alpha_composite(fl, (x, y))
            nm = c['name'].upper(); fs = 20
            while fs > 11 and font(fs).getlength(nm) > 160: fs -= 1
            txt(dd, (x + 66, y + 21), nm, font(fs), INK + (int(255 * ap),), 'lm')
    hh = 96 + rows * 64
    panel(lay, (460, 1050 - hh, 1460, 1050), pn, ease((t - g['t0'] + 0.2) / 0.35))

def burst_hud(t, base, cam):
    b = at(BU, t)
    if not b: return
    fade = ease((t - b['t0'] + 0.3) / 0.4) * (1 - ease((t - b['t1']) / 0.4))
    if fade <= 0.01: return
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    badge(lay, t, b['t0'], b['title'])
    if b['kind_'] == 'g':
        group_panel(lay, t, b)
        if fade < 1: lay.putalpha(lay.getchannel('A').point(lambda v: int(v * fade)))
        base.alpha_composite(lay); return
    mem = b['members']; n = len(mem)
    cols = n if n <= 5 else (n + 1) // 2; rows = (n + cols - 1) // cols
    cw, ch = min(300, 1160 // cols), 176
    CXB = 1075
    y0 = 1050 - rows * ch
    d0 = ImageDraw.Draw(lay)
    d0.rounded_rectangle((CXB - cols * cw / 2 - 20, y0 - 16, CXB + cols * cw / 2 + 20, 1062), 30, fill=(17, 22, 30, 238), outline=(255, 255, 255, 60), width=2)
    for j, c in enumerate(mem):
        r_, k_ = divmod(j, cols)
        rowc = cols if r_ < rows - 1 else n - cols * (rows - 1)
        cx = CXB - rowc * cw / 2 + cw * (k_ + 0.5); cy = y0 + ch * r_ + 80
        ap = back((t - b['t0'] - 0.2 - 0.06 * j) / 0.35)
        if ap <= 0: continue
        lay.alpha_composite(flag_small(c['iso2'], 44, 32, 4), (int(cx - cw / 2 + 18), int(cy - 66)))
        nm = c['name'].upper(); fs = 22
        while fs > 11 and font(fs).getlength(nm) > cw - 90: fs -= 1
        txt(d0, (cx - cw / 2 + 72, cy - 50), nm, font(fs), (255, 255, 255), 'lm')
        if t < c['pill']: txt(d0, (cx, cy + 14), '?', font(54), (120, 125, 140), 'mm')
        else:
            u = back((t - c['pill']) / 0.3); hh = 46
            while chip(c['p'], hh).width > cw - 24 and hh > 26: hh -= 2
            chip_at(lay, c['p'], cx, cy + 16, u, hh)
    if fade < 1: lay.putalpha(lay.getchannel('A').point(lambda v: int(v * fade)))
    base.alpha_composite(lay)

# ------------------------------------------------------------------ escenas especiales
def special_map(t, sp, img, cam):
    fade = ease((t - sp['t0'] + 0.3) / 0.4) * (1 - ease((t - sp['t1']) / 0.4)); faces = []; lid = sp['id']
    def lit(iso, tt, face_=True, edge=(255, 255, 255)):
        a = fade * ease((t - tt) / 0.4)
        if a > 0.01 and on_screen(iso, cam):
            P_ = poly_screen(iso, cam); flag_fill(img, iso, cam, a, mask_of(P_)); stroke(img, P_, (15, 18, 24), 5, 0.55 * a); stroke(img, P_, edge, 2.6, a, 0.7 * a)
            if face_: faces.append((iso, a, tt))
    if sp['type'] == 'puros':
        lit('CUB', find(lid, 'cuba')); lit('DOM', find(lid, 'republica'))
    if sp['type'] == 'litio':
        ta = find(lid, 'chile'); lit('CHL', ta, edge=YEL); lit('ARG', find(lid, 'argentina', after=ta), edge=YEL); lit('BOL', find(lid, 'bolivia', after=ta), edge=YEL)
    if sp['type'] == 'brasil': lit('BRA', sp['t0'])
    for fr, to, tt, code, te in SPA.get(lid, []):
        a_ = fade * ease((t - tt - 0.2) / 0.4) * (1 - ease((t - te) / 0.35))
        if a_ > 0.01 and on_screen(to, cam):
            P_ = poly_screen(to, cam); flag_fill(img, to, cam, a_ * 0.85, mask_of(P_)); stroke(img, P_, YEL, 2.6, a_, 0.8 * a_)
        if sp['type'] == 'clientes':
            a_ = fade * ease((t - tt + 0.1) / 0.4)
            if a_ > 0.01 and on_screen(fr, cam):
                P_ = poly_screen(fr, cam); flag_fill(img, fr, cam, a_ * 0.8, mask_of(P_)); stroke(img, P_, (255, 255, 255), 2.0, a_, 0.6 * a_)
    if sp['type'] == 'rank':
        for iso, p, v, tt in RANKT:
            a = fade * ease((t - tt) / 0.4)
            if a > 0.01 and on_screen(iso, cam):
                P_ = poly_screen(iso, cam); flag_fill(img, iso, cam, a, mask_of(P_)); stroke(img, P_, YEL, 3, a, 0.9 * a)
    return faces
def _rank_times():
    out = []; lid = 'sp_rank'; after = L[lid]['t0'] + 1.0
    for iso, p, v in reversed(S['rank']):
        key = {'CRI': 'costa', 'DOM': 'republica'}.get(iso, un(NAME_ES[iso]).split()[0])
        tt = find(lid, key, after=after); out.append((iso, p, v, tt)); after = tt + 0.1
    return list(reversed(out))
RANKT = _rank_times()
def _sp_arrows():
    out = {}
    lid = 'sp_brasil'
    if lid in L:
        tc = find(lid, 'cafe', k=1); tz = find(lid, 'zumo', k=1); tav = find(lid, 'aviones')
        A = []
        for iso, key in [('USA', 'estados'), ('DEU', 'alemania'), ('ITA', 'italia')]:
            A.append(('BRA', iso, find(lid, key, after=tc), 'cafe', tz - 0.2))
        for iso, key in [('USA', 'estados'), ('BEL', 'belgica')]:
            A.append(('BRA', iso, find(lid, key, after=tz), 'zumo', tav - 0.2))
        out[lid] = A
    lid = 'sp_clientes'
    if lid in L:
        tch = find(lid, 'china'); tu = find(lid, 'unidos'); A = []
        for iso, key, code in [('CHL', 'chile', 'cobre'), ('PER', 'peru', 'cobre'), ('BRA', 'brasil', 'soja'), ('ECU', 'ecuador', 'camaron'), ('URY', 'uruguay', 'carne')]:
            A.append((iso, 'CHN', find(lid, key), code, L[lid]['t1'] + 1))
        tm = find(lid, 'mexico'); tca = find(lid, 'centroamerica'); tcb = find(lid, 'caribe')
        for iso, tt, code in [('MEX', tm, 'coche'), ('GTM', tca, 'platano'), ('HND', tca + 0.15, 'cafe'), ('CRI', tca + 0.3, 'medico'), ('DOM', tcb, 'puro'), ('TTO', tcb + 0.15, 'amoniaco')]:
            A.append((iso, 'USA', tt, code, L[lid]['t1'] + 1))
        out[lid] = A
        out[lid + '_big'] = [('CHN', tch), ('USA', tu)]
    return out
SPA = _sp_arrows()
def crown(d, x, y, s, col=YEL):
    pts = [(x - s, y + s * 0.6), (x - s, y - s * 0.4), (x - s * 0.5, y + s * 0.05), (x, y - s * 0.7), (x + s * 0.5, y + s * 0.05), (x + s, y - s * 0.4), (x + s, y + s * 0.6)]
    d.polygon(pts, fill=col + (255,), outline=(60, 40, 0, 255)); d.line(pts + [pts[0]], fill=(60, 40, 0, 255), width=3)
def special_hud(t, base, cam):
    sp = at(SPS, t)
    if not sp: return
    fade = ease((t - sp['t0'] + 0.3) / 0.4) * (1 - ease((t - sp['t1']) / 0.4))
    if fade <= 0.01: return
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); lid = sp['id']
    badge(lay, t, sp['t0'], sp['title'])
    if sp['type'] == 'puros':
        tc = find(lid, 'cuba', k=1); tr = find(lid, 'republica', k=1); t3 = find(lid, 'tres', after=tr + 0.5)
        rows = [('cu', 'CUBA', 370, tc), ('do', 'REP. DOMINICANA', 1154, tr)]
        def pn(l, ox, oy):
            dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 980, 290)
            l.alpha_composite(photo('puro', 84), (ox + 24, oy + 18)); txt(dd, (ox + 124, oy + 60), 'EXPORTACIÓN DE PUROS (2023)', font(32), INK, 'lm')
            for j, (iso2, nm, v, tt) in enumerate(rows):
                y = oy + 128 + j * 76
                l.alpha_composite(flag_small(iso2, 64, 48, 6), (ox + 30, y))
                txt(dd, (ox + 108, y + 24), nm, font(28), INK, 'lm')
                u = ease((t - tt + 0.1) / 0.8)
                if u > 0:
                    bw = 470 * v / 1154 * u; col = (150, 95, 50)
                    dd.rounded_rectangle((ox + 400, y + 4, ox + 400 + bw, y + 46), 12, fill=col + (255,), outline=(255, 255, 255, 255), width=3)
                    txt(dd, (ox + 412 + bw, y + 25), fmt_m(int(round(v * u))), font(28), INK, 'lm')
            if t >= t3 - 0.05:
                u = back((t - t3 + 0.05) / 0.35)
                if u > 0.05: txt(dd, (ox + 880, oy + 220), '×3', font(int(64 * min(1.2, u))), (225, 60, 60), 'mm', 4, (255, 255, 255))
        panel(lay, (470, 740, 1450, 1030), pn, back((t - sp['t0'] - 0.2) / 0.4))
    if sp['type'] == 'litio':
        tm = find(lid, 'mitad'); tb = find(lid, 'baterias')
        u = ease((t - tm + 0.2) / 0.9)
        if u > 0:
            pts = [pt_scr(-67.5, -20.2, cam), pt_scr(-66.9, -25.4, cam), pt_scr(-68.4, -23.6, cam)]
            if u > 0.9:
                d.polygon(pts, fill=YEL + (int(110 * (u - 0.9) / 0.1),))
            seq = pts + [pts[0]]; tot = 3 * u
            for k in range(3):
                q = min(1, max(0, tot - k))
                if q <= 0: continue
                (x0, y0), (x1, y1) = seq[k], seq[k + 1]
                d.line([(x0, y0), (x0 + (x1 - x0) * q, y0 + (y1 - y0) * q)], fill=(15, 18, 24, 200), width=12)
                d.line([(x0, y0), (x0 + (x1 - x0) * q, y0 + (y1 - y0) * q)], fill=YEL + (255,), width=7)
        def pn(l, ox, oy):
            dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 560, 360)
            l.alpha_composite(photo('litio', 120), (ox + 220, oy + 20))
            if t >= tm - 0.1:
                txt(dd, (ox + 280, oy + 190), 'CASI 50 %', font(80), CAT[1][1], 'mm', 4, (60, 40, 10))
                txt(dd, (ox + 280, oy + 252), 'DEL LITIO CONOCIDO DEL MUNDO', font(26), INK, 'mm')
            if t >= tb - 0.1: txt(dd, (ox + 280, oy + 312), 'BATERÍAS DE MÓVILES Y COCHES', font(24, 'SemiBold'), (110, 110, 120), 'mm')
        panel(lay, (1240, 340, 1800, 700), pn, back((t - sp['t0'] - 0.2) / 0.4))
    if sp['type'] == 'brasil':
        top = [('cafe', 'cafe'), ('azucar', 'azucar'), ('zumo', 'naranja'), ('carne', 'carne'), ('pollo', 'pollo')]
        tc2 = find(lid, 'cafe', k=1); tav = find(lid, 'aviones'); te = find(lid, 'embraer')
        def pn(l, ox, oy):
            dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 760, 400)
            txt(dd, (ox + 380, oy + 46), 'Nº 1 DEL MUNDO EN:', font(36), INK, 'mm')
            after = sp['t0']
            for j, (code, key) in enumerate(top):
                tt = find(lid, key, after=after); after = tt
                if t < tt - 0.1: continue
                u = back((t - tt + 0.1) / 0.3); im = chip(code, 52)
                if u < 1: im = im.resize((max(1, int(im.width * max(0.05, u))), max(1, int(im.height * max(0.05, u)))), Image.LANCZOS)
                cx = ox + (200 if j % 2 == 0 else 560); cy = oy + 128 + (j // 2) * 96
                if j == 4: cx = ox + 380
                paste_c(l, im, cx, cy)
        panel(lay, (1110, 190, 1870, 590), pn, back((t - sp['t0'] - 0.2) / 0.4) * (1 - ease((t - tc2 + 0.4) / 0.35)))
        def pe(l, ox, oy):
            dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 640, 230)
            l.alpha_composite(photo('avion', 150), (ox + 20, oy + 40))
            if t >= te - 0.1:
                txt(dd, (ox + 405, oy + 62), 'EMBRAER', font(52), CAT[3][1], 'mm', 3, (20, 40, 80))
                txt(dd, (ox + 405, oy + 124), '3er FABRICANTE', font(30), INK, 'mm')
                txt(dd, (ox + 405, oy + 164), 'DE AVIONES COMERCIALES', font(26), INK, 'mm')
        if t >= tav - 0.15: panel(lay, (1220, 700, 1860, 930), pe, back((t - tav + 0.15) / 0.4))
    if sp['type'] == 'rank':
        t4 = find(lid, 'cuatro', after=RANKT[0][3] + 0.3)
        def pn(l, ox, oy):
            dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 880, 860)
            for j, (iso, p, v, tt) in enumerate(RANKT):
                y = oy + 22 + j * 82
                txt(dd, (ox + 40, y + 34), f'{j + 1}', font(34), (120, 120, 130), 'mm')
                if t < tt - 0.1:
                    txt(dd, (ox + 200, y + 34), '?', font(44), (180, 175, 165), 'mm'); continue
                u = ease((t - tt + 0.1) / 0.6)
                l.alpha_composite(flag_small(G[iso]['iso2'], 56, 42, 5), (ox + 74, y + 13))
                nm = NAME_ES[iso].upper(); fs = 26
                while fs > 14 and font(fs).getlength(nm) > 210: fs -= 1
                txt(dd, (ox + 142, y + 34), nm, font(fs), INK, 'lm')
                l.alpha_composite(photo(p, 60), (ox + 360, y + 4))
                col = CAT[pcat(p)][1]; bw = 300 * v / RANKT[0][2] * u
                dd.rounded_rectangle((ox + 432, y + 14, ox + 432 + max(8, bw), y + 54), 12, fill=col + (255,), outline=(255, 255, 255, 255), width=3)
                txt(dd, (ox + 444 + bw, y + 34), f'{v / 1000:.1f}'.replace('.', ',') + ' MIL M$', font(24), INK, 'lm')
        panel(lay, (1010, 180, 1890, 1040), pn, back((t - sp['t0'] - 0.3) / 0.4))
        if t >= t4 - 0.1:
            u = back((t - t4 + 0.1) / 0.4); s2 = '4 DE LAS 10 SON PETRÓLEO'; f2 = font(44); w2 = f2.getlength(s2) + 90; PCOL = CAT[2][1]
            def ch(l, ox, oy):
                dd = ImageDraw.Draw(l)
                dd.rounded_rectangle((ox, oy + 6, ox + w2, oy + 86), 24, fill=(0, 0, 0, 90))
                dd.rounded_rectangle((ox, oy, ox + w2, oy + 80), 24, fill=PCOL + (255,), outline=(255, 255, 255, 255), width=5)
                txt(dd, (ox + w2 / 2, oy + 40), s2, f2, (255, 255, 255), 'mm', 3, (40, 20, 70))
            scaled_layer(lay, ch, (500 - w2 / 2, 880, 500 + w2 / 2, 960), max(0.01, u))
    if lid in SPA:
        tags = {}
        for j, (fr, to, tt, code, te) in enumerate(SPA[lid]):
            if t < tt - 0.15: continue
            ag = 1 - ease((t - te) / 0.35)
            if ag <= 0.01: continue
            u = ease((t - tt + 0.15) / 0.6); (ox_, oy_), (dx, dy) = label_scr(fr, cam), label_scr(to, cam)
            al = Image.new('RGBA', (W, H), (0, 0, 0, 0)); da = ImageDraw.Draw(al)
            cv = 0.18 if dx > ox_ else -0.18
            arrow(da, (ox_, oy_), (dx, dy), YEL, 6, cv, u)
            ua = back((t - tt + 0.15) / 0.35)
            if sp['type'] == 'clientes' and ua > 0.05:
                im = photo(code, int(58 * min(1.15, ua))); paste_c(al, im, ox_, oy_)
            if ag < 1: al.putalpha(al.getchannel('A').point(lambda v: int(v * ag)))
            lay.alpha_composite(al)
            if u > 0.8 and sp['type'] == 'brasil': tags[to] = (dx, dy, tt, ag)
        for to, (dx, dy, tt, ag) in tags.items():
            nm = NAME_ES.get(to, to).upper(); f_ = font(22); tw_ = f_.getlength(nm) + 70
            bx_ = min(max(10, dx - tw_ / 2), W - 10 - tw_); by_ = min(max(100, dy - 62), 900)
            tl = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dt = ImageDraw.Draw(tl)
            dt.rounded_rectangle((bx_, by_, bx_ + tw_, by_ + 38), 10, fill=DARK + (235,), outline=YEL + (255,), width=2)
            tl.alpha_composite(flag_small(G[to]['iso2'], 36, 26, 4), (int(bx_ + 8), int(by_ + 6)))
            txt(dt, (bx_ + 52, by_ + 19), nm, f_, (255, 255, 255), 'lm')
            if ag < 1: tl.putalpha(tl.getchannel('A').point(lambda v: int(v * ag)))
            lay.alpha_composite(tl)
        for iso, tt in SPA.get(lid + '_big', []):
            if t < tt - 0.1: continue
            u = back((t - tt + 0.1) / 0.4); x_, y_ = label_scr(iso, cam); nm = NAME_ES[iso].upper()
            def bg(l, ox, oy, nm=nm, iso=iso):
                dd = ImageDraw.Draw(l); f_ = font(46); w_ = f_.getlength(nm) + 140
                dd.rounded_rectangle((ox, oy + 6, ox + w_, oy + 86), 24, fill=(0, 0, 0, 90))
                dd.rounded_rectangle((ox, oy, ox + w_, oy + 80), 24, fill=YEL + (255,), outline=(255, 255, 255, 255), width=5)
                l.alpha_composite(flag_small(G[iso]['iso2'], 72, 54, 6), (int(ox + 16), int(oy + 13)))
                txt(dd, (ox + 104, oy + 40), nm, f_, INK, 'lm')
            w_ = font(46).getlength(nm) + 140
            x_ = min(max(x_, w_ / 2 + 12), W - 12 - w_ / 2); y_ = max(y_, 250)
            scaled_layer(lay, bg, (x_ - w_ / 2, y_ - 150, x_ + w_ / 2, y_ - 70), max(0.01, u))
    if fade < 1: lay.putalpha(lay.getchannel('A').point(lambda v: int(v * fade)))
    base.alpha_composite(lay)
PLY_OF = {c['iso']: c['p'] for c in CT}

# ------------------------------------------------------------------ gancho
def fio(t, a, b, fi=0.3, fo=0.3): return ease((t - a) / fi) * (1 - ease((t - b) / fo))
def hook_map(t, img, cam):
    faces = []
    for k, (code, key, isos) in enumerate(HOOKP):
        a = fio(t, T_H2[k] - 0.1, T_COL - 0.4, 0.35, 0.4)
        nxt = T_H2[k + 1] - 0.1 if k + 1 < len(HOOKP) else T_COL - 0.4
        for iso in isos:
            if a > 0.01 and on_screen(iso, cam):
                P_ = poly_screen(iso, cam); flag_fill(img, iso, cam, a, mask_of(P_)); stroke(img, P_, (255, 255, 255), 2.2, a, 0.6 * a)
                af = a * (1 - ease((t - nxt) / 0.3))
                if af > 0.01: faces.append((iso, af, T_H2[k]))
    if T_COL - 0.15 <= t <= T_PP - 0.1:
        a = fio(t, T_COL - 0.15, T_PP - 0.4, 0.3, 0.3)
        P_ = poly_screen(HISO, cam); flag_fill(img, HISO, cam, a, mask_of(P_)); stroke(img, P_, (255, 255, 255), 2.2, a, 0.6 * a)
        faces.append((HISO, a, T_COL))
    return faces
def hook_hud(t, base, cam, faces):
    if t > T_START + 0.5: return
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    ws = L['h1']['words']
    shrink = ease((t - L['h2']['t0'] + 0.1) / 0.7); gone = ease((t - T_COL + 0.6) / 0.4)
    if gone < 1:
        for li, (s, w0, col, sz) in enumerate([('¿QUÉ EXPORTA CADA PAÍS', 0, (255, 255, 255), 96), ('DE LATINOAMÉRICA?', 4, YEL, 112)]):
            tw = ws[min(w0, len(ws) - 1)]['s'] if ws else 0
            u = back((t - tw + 0.15) / 0.4)
            if u <= 0: continue
            sc = (1 - 0.45 * shrink) * (0.6 + 0.4 * min(1.2, u))
            y = (470 - 330 * shrink) + li * 124 * (1 - 0.45 * shrink)
            def tl(l, ox, oy, s=s, col=col, sz=sz): txt(ImageDraw.Draw(l), (ox + 760, oy + 70), s, font(sz), col, 'mm', 9, (14, 18, 26))
            scaled_layer(lay, tl, (960 - 760, y - 70, 960 + 760, y + 70), max(0.01, sc), (1 - gone))
    for k, (code, key, isos) in enumerate(HOOKP):
        a = fio(t, T_H2[k] - 0.1, T_COL - 0.3, 0.3, 0.3)
        if a > 0.01:
            u = back((t - T_H2[k] + 0.1) / 0.35)
            if u > 0.01:
                im = big_player(code, 210)
                if u != 1: im = im.resize((max(1, int(im.width * u)), max(1, int(im.height * u))), Image.LANCZOS)
                paste_c(lay, im, 960 + (k - 1) * 420, 800, a)
    for iso, a, tt in faces:
        x, y = label_scr(iso, cam); fl = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        x0, y0, x1, y1 = country_screen(iso, cam); R_ = max(14, min(40, 0.09 * min(x1 - x0, y1 - y0)))
        face(fl, x, y, R_ * max(0.01, back((t - tt) / 0.4)), t, look=(0.3, -0.1), blink_seed=len(iso) * 0.7)
        if a < 1: fl.putalpha(fl.getchannel('A').point(lambda v: int(v * a)))
        lay.alpha_composite(fl)
    if T_NO - 0.2 <= t <= T_PP:
        a = fio(t, T_NO - 0.2, T_PP - 0.3, 0.3, 0.3)
        p0 = label_scr(HISO, cam); p1 = (p0[0] + 520, p0[1] + 220)
        chip_at(lay, 'puro', p0[0] + 10, p0[1] + 150, back((t - T_NO + 0.2) / 0.35), 64, a)
        if t > T_NO:
            u = back((t - T_NO - 0.1) / 0.3) * a
            d.line([(p0[0] - 110, p0[1] + 120), (p0[0] + 130, p0[1] + 180)], fill=(220, 40, 40, int(255 * a)), width=int(12 * u) + 1)
        def q(l, ox, oy):
            dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 220, 220, DARK, YEL, 5)
            txt(dd, (ox + 110, oy + 95), '?', font(140), YEL, 'mm'); txt(dd, (ox + 110, oy + 185), '¿QUÉ ES?', font(28), (255, 255, 255), 'mm')
        sc = back((t - T_NO - 0.3) / 0.35) * (1 + 0.05 * math.sin(t * 6))
        scaled_layer(lay, q, (p1[0] - 110, p1[1] - 110, p1[0] + 110, p1[1] + 110), max(0.01, sc), a)
        if t > T_NO + 0.3: arrow(d, (p0[0] + 60, p0[1] - 20), (p1[0] - 120, p1[1]), YEL, 7, -0.25, min(1, ease((t - T_NO - 0.3) / 0.5)))
    for i, (lab, col, ex) in enumerate(CAT):
        ap = back((t - T_LEG[i]) / 0.38) * (1 - ease((t - T_VAMOS + 0.2) / 0.35))
        if ap <= 0.01: continue
        x = 960 + (i - 2) * 350
        def lg(l, ox, oy, lab=lab, col=col, ex=ex):
            dd = ImageDraw.Draw(l)
            dd.rounded_rectangle((ox, oy + 5, ox + 330, oy + 85), 16, fill=(0, 0, 0, 80))
            dd.rounded_rectangle((ox, oy, ox + 330, oy + 80), 16, fill=col + (255,), outline=(255, 255, 255), width=3)
            fs = 32
            while fs > 18 and font(fs).getlength(lab) > 300: fs -= 1
            txt(dd, (ox + 165, oy + 30), lab, font(fs), (255, 255, 255), 'mm', 3, tuple(int(c * 0.45) for c in col))
            fs = 19
            while fs > 12 and font(fs, 'SemiBold').getlength(ex) > 300: fs -= 1
            txt(dd, (ox + 165, oy + 61), ex, font(fs, 'SemiBold'), (255, 255, 255), 'mm', 2, tuple(int(c * 0.45) for c in col))
        scaled_layer(lay, lg, (x - 165, 850, x + 165, 930), max(0.01, ap) * 1.05)
    if T_PP - 0.3 <= t <= T_VAMOS:
        a = fio(t, T_PP - 0.3, T_VAMOS - 0.3, 0.3, 0.3)
        txt(d, (960, 470), 'PAÍS POR PAÍS', font(110), YEL + (int(255 * a),), 'mm', 10, (14, 18, 26, int(255 * a)))
    base.alpha_composite(lay)

def ending(t, base):
    if t < T_E1 - 0.3: return
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    a = ease((t - T_E1 + 0.3) / 0.5)
    txt(d, (960, 150), 'RESULTADO FINAL', font(92), YEL, 'mm', 8, (14, 18, 26))
    counts = S['cat']; keys = ['campo', 'mineria', 'petroleo', 'fabricas', 'turismo']; icons = ['soja', 'cobre', 'petroleo', 'camiseta', 'playa']
    labs = ['CAMPO', 'MINERÍA', 'PETRÓLEO', 'FÁBRICAS', 'TURISMO']
    for j, (lab, col, ex) in enumerate(CAT):
        tt = find('e2', keys[j]) - 0.05; ap = back((t - tt) / 0.4)
        if ap <= 0: continue
        x = 960 + (j - 2) * 340
        def box(l, ox, oy, col=col, j=j):
            dd = ImageDraw.Draw(l)
            dd.rounded_rectangle((ox, oy + 8, ox + 300, oy + 268), 26, fill=(0, 0, 0, 90))
            dd.rounded_rectangle((ox, oy, ox + 300, oy + 260), 26, fill=CREAM + (255,), outline=col + (255,), width=8)
            txt(dd, (ox + 150, oy + 115), str(counts[j]), font(130), tuple(int(v * 0.85) for v in col), 'mm', 4, (40, 30, 20))
            txt(dd, (ox + 150, oy + 205), labs[j], font(34), INK, 'mm')
            txt(dd, (ox + 150, oy + 238), 'países', font(20, 'SemiBold'), (100, 100, 110), 'mm')
        scaled_layer(lay, box, (x - 150, 330, x + 150, 590), max(0.01, ap))
        if ap > 0.01:
            im = photo(icons[j], int(120 * min(1.1, ap))); lay.alpha_composite(im, (int(x - im.width / 2), int(300 - im.height / 2)))
    ap = back((t - L['e3']['t0']) / 0.45)
    if ap > 0:
        def cta(l, ox, oy):
            dd = ImageDraw.Draw(l)
            dd.rounded_rectangle((ox, oy + 8, ox + 1000, oy + 138), 30, fill=(0, 0, 0, 90))
            dd.rounded_rectangle((ox, oy, ox + 1000, oy + 130), 30, fill=DARK + (240,), outline=(255, 255, 255, 120), width=3)
            txt(dd, (ox + 500, oy + 48), '¿A DÓNDE VAN LOS DE TU PAÍS?', font(50), (255, 255, 255), 'mm')
            txt(dd, (ox + 500, oy + 100), 'Te leo en los comentarios', font(30, 'SemiBold'), YEL, 'mm')
        scaled_layer(lay, cta, (460, 680, 1460, 810), max(0.01, ap))
    if a < 1: lay.putalpha(lay.getchannel('A').point(lambda v: int(v * a)))
    veil = Image.new('RGBA', (W, H), (8, 16, 24, int(95 * a)))
    base.alpha_composite(veil); base.alpha_composite(lay)

# ------------------------------------------------------------------ fotograma
def frame(t):
    cam = cam_at(t); s = cam[2] / W
    img = map_frame(*cam).astype(np.float32)
    sp = at(SPS, t); bu = at(BU, t)
    colL = np.zeros((H, W, 3), np.uint8); mskL = np.zeros((H, W), np.uint8); edges = []; fading = []
    for c in CT:
        if t < c['t1'] - 0.35 or not on_screen(c['iso'], cam): continue
        a_cat = ease((t - c['t1'] + 0.35) / 0.45); P_ = poly_screen(c['iso'], cam)
        if a_cat < 0.999: fading.append((CAT[c['cat']][1], P_, a_cat)); continue
        flat = [r for p_ in P_ for r in p_]
        if flat:
            cv2.fillPoly(colL, flat, CAT[c['cat']][1], lineType=cv2.LINE_8, shift=3); cv2.fillPoly(mskL, flat, 255, lineType=cv2.LINE_AA, shift=3); edges += flat
    if edges:
        colL = cv2.dilate(colL, np.ones((3, 3), np.uint8))
        m = mskL.astype(np.float32)[..., None] / 255 * 0.58
        img = img * (1 - m) + colL.astype(np.float32) * m
        lay = np.zeros((H, W), np.uint8); cv2.polylines(lay, edges, True, 255, 1, lineType=cv2.LINE_AA, shift=3)
        g_ = cv2.GaussianBlur(lay, (0, 0), 4).astype(np.float32)[..., None] / 255 * 0.22
        a = lay.astype(np.float32)[..., None] / 255 * 0.8
        img = img * (1 - g_) + 255 * g_; img = img * (1 - a) + 255 * a
    for col, P_, a_cat in fading:
        M = mask_of(P_); m = M.astype(np.float32)[..., None] / 255 * 0.58 * a_cat
        img = img * (1 - m) + np.array(col, np.float32) * m
        stroke(img, P_, (255, 255, 255), 1.6, 0.85 * a_cat, 0.25 * a_cat)
    faces = hook_map(t, img, cam) if t < T_START + 0.5 else []
    if sp: faces += special_map(t, sp, img, cam)
    if bu:
        for c in bu['members']:
            if not on_screen(c['iso'], cam): continue
            a = ease((t - bu['t0'] - 0.2) / 0.4) * (1 - ease((t - c['pill'] - 0.1) / 0.3))
            if a > 0.01:
                P_ = poly_screen(c['iso'], cam); flag_fill(img, c['iso'], cam, a, mask_of(P_)); stroke(img, P_, (255, 255, 255), 1.8, a, 0.4 * a)
    act = None
    for c in CT:
        if c['kind_'] != 'c' or t < c['t0'] - 0.3 or t > c['t1'] + 0.2: continue
        a = ease((t - c['t0'] + 0.25) / 0.35) * (1 - ease((t - c['t1'] + 0.35) / 0.4))
        if a <= 0.01: continue
        if on_screen(c['iso'], cam):
            P_ = poly_screen(c['iso'], cam); M = mask_of(P_)
            flag_fill(img, c['iso'], cam, a, M); stroke(img, P_, (15, 18, 24), 5, 0.55 * a); stroke(img, P_, (255, 255, 255), 2.2, a, 0.6 * a)
        act = (c, a)
    if act:
        for g_ in act[0]['groups']:
            ag = act[1] * (1 - ease((t - g_['t1'] + 0.1) / 0.35))
            if t < g_['t0'] or ag <= 0.01: continue
            for iso_, td in g_['d']:
                a_ = ag * ease((t - td + 0.05) / 0.4)
                if a_ > 0.01 and iso_ in G and on_screen(iso_, cam):
                    P_ = poly_screen(iso_, cam); flag_fill(img, iso_, cam, 0.62 * a_, mask_of(P_)); stroke(img, P_, YEL, 2.6, a_, 0.8 * a_)
    base = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert('RGBA')
    hs = min(24, max(9, 40 / s))
    for c in CT:
        if c['t1'] > t or (act and act[0] is c) or not on_screen(c['iso'], cam, 50) or t > T_END + 0.5: continue
        x, y = label_scr(c['iso'], cam); u = ease((t - c['t1'] + 0.05) / 0.35)
        paste_c(base, ini_badge(c['p'], hs * (1 + 0.8 * (1 - u))), x, y)
    if act:
        c, a = act
        d = ImageDraw.Draw(base)
        x0, y0, x1, y1 = country_screen(c['iso'], cam); fx, fy = label_scr(c['iso'], cam)
        tk = c['talk']; lk = (0.25 * math.sin(t * 0.9), 0.1)
        fl = Image.new('RGBA', (W, H), (0, 0, 0, 0)); pa = back((t - c['t0'] + 0.1) / 0.45)
        talk = min(1.0, vox_env(t) * 9) if tk and tk['t0'] <= t <= tk['t1'] else 0.0
        R = max(14, min(46, 0.09 * min(x1 - x0, y1 - y0)))
        if tiny(c['iso'], cam):
            dfl = ImageDraw.Draw(fl); rr = 26 + 6 * math.sin(t * 4)
            dfl.ellipse((fx - rr, fy - rr, fx + rr, fy + rr), outline=(255, 255, 255, 255), width=4)
            bx, by = fx + 150, fy - 120
            if bx > 1450: bx = fx - 150
            if by < 200: by = fy + 120
            dfl.line((fx + (bx - fx) * 0.2, fy + (by - fy) * 0.2, bx - (bx - fx) * 0.35, by - (by - fy) * 0.35), fill=(255, 255, 255, 255), width=4)
            R0 = 62 * max(0.01, pa); ball = countryball(c['iso2'], max(4, int(R0)))
            fl.alpha_composite(ball, (int(bx - ball.width / 2), int(by - ball.height / 2)))
            face(fl, bx, by - R0 * 0.05, R0 * 0.36, t, talk=talk, look=lk, blink_seed=c['idx'] * 1.3)
            fx, fy, R = bx, by, R0 * 0.36; y0, x0, x1 = by - R0 - 10, bx - R0, bx + R0
        elif -100 < fx < W + 100 and -100 < fy < H + 100:
            face(fl, fx, fy, R * max(0.01, pa), t, talk=talk, look=lk, blink_seed=c['idx'] * 1.3)
        if a < 1: fl.putalpha(fl.getchannel('A').point(lambda v: int(v * a)))
        base.alpha_composite(fl)
        # flechas hacia los compradores
        ox_, oy_ = label_scr(c['iso'], cam)
        for g_ in c['groups']:
            ag = a * (1 - ease((t - g_['t1'] + 0.1) / 0.35))
            if t < g_['t0'] or ag <= 0.01: continue
            lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay); tags = []
            for j, (iso_, td) in enumerate(g_['d']):
                if iso_ not in G or t < td - 0.15: continue
                u = ease((t - td + 0.15) / 0.55); dx, dy = label_scr(iso_, cam)
                if math.hypot(dx - ox_, dy - oy_) < 30: continue
                cv = 0.22 if (dx - ox_) * (1 if j % 2 == 0 else -1) >= 0 else -0.22
                arrow(dl, (ox_, oy_), (dx, dy), YEL, 7, cv, u)
                if u > 0.8: tags.append((iso_, dx, dy, td))
            seen_ = set()
            for iso_, dx, dy, td in tags:
                if iso_ in seen_: continue
                seen_.add(iso_); ua = min(1, back((t - td - 0.3) / 0.3))
                nm = NAME_ES.get(iso_, iso_).upper(); f_ = font(22); tw_ = f_.getlength(nm) + 70
                bx_ = min(max(10, dx - tw_ / 2), W - 330 - tw_); by_ = min(max(100, dy - 62), 900)
                if ua > 0.05:
                    dl.rounded_rectangle((bx_, by_, bx_ + tw_, by_ + 38), 10, fill=DARK + (235,), outline=YEL + (255,), width=2)
                    lay.alpha_composite(flag_small(G[iso_]['iso2'], 36, 26, 4), (int(bx_ + 8), int(by_ + 6)))
                    txt(dl, (bx_ + 52, by_ + 19), nm, f_, (255, 255, 255), 'lm')
            if ag < 1: lay.putalpha(lay.getchannel('A').point(lambda v: int(v * ag)))
            base.alpha_composite(lay)
        chips_ = ([(c['tp2'], c['p2'])] if c.get('p2') else []) + list(c.get('ext', []))
        if chips_:
            cx_ = min(max(fx, 260), 1450); cy0_ = min(fy + R * 2.6 + 40, 830 - (len(chips_) - 1) * 74)
            for j, (tc_, code_) in enumerate(chips_):
                if t >= tc_ - 0.05:
                    u = back((t - tc_ + 0.05) / 0.35)
                    chip_at(base, code_, cx_, cy0_ + j * 74, u, 54, a)
        if tk and tk['t0'] - 0.05 <= t <= min(tk['t1'] + 0.7, c['t1'] - 0.3):
            bubble(base, script_words(tk['id']), t, (fx + 40, fy - 30))
        f = font(24); tw = f.getlength(c['name'].upper()) + 30
        lx0 = min(max(20, (x0 + x1) / 2 - tw / 2), 1600 - tw); ly0 = min(max(100, y0 - 50), 860)
        if x1 > 0 and x0 < W and y1 > 0 and y0 < H:
            d.rounded_rectangle((lx0, ly0, lx0 + tw, ly0 + 38), 10, fill=DARK + (int(235 * a),), outline=(255, 255, 255, int(90 * a)), width=2)
            txt(d, (lx0 + tw / 2, ly0 + 19), c['name'].upper(), f, (255, 255, 255, int(255 * a)), 'mm')
    hook_hud(t, base, cam, [f_ for f_ in faces if t < T_START + 0.5])
    for iso, a, tt in faces:
        if t < T_START + 0.5: continue
        fl = Image.new('RGBA', (W, H), (0, 0, 0, 0)); x, y = label_scr(iso, cam)
        x0, y0, x1, y1 = country_screen(iso, cam); R_ = max(14, min(40, 0.09 * min(x1 - x0, y1 - y0)))
        face(fl, x, y, R_ * max(0.01, back((t - tt) / 0.45)), t, look=(0.3 * math.sin(t), 0.1), blink_seed=len(iso))
        if a < 1: fl.putalpha(fl.getchannel('A').point(lambda v: int(v * a)))
        base.alpha_composite(fl)
    hud(t, base, cam)
    burst_hud(t, base, cam)
    special_hud(t, base, cam)
    ending(t, base)
    return np.asarray(base.convert('RGB'))
if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'still':
        ims = [frame(float(x)) for x in sys.argv[3:]]
        cols = 2 if len(ims) > 1 else 1; rows = (len(ims) + cols - 1) // cols
        sheet = Image.new('RGB', (cols * 960, rows * 540))
        for i, im in enumerate(ims): sheet.paste(Image.fromarray(im).resize((960, 540), Image.LANCZOS), ((i % cols) * 960, (i // cols) * 540))
        sheet.save(sys.argv[2], quality=90)
    else:
        out, f0, f1 = sys.argv[2], int(float(sys.argv[3]) * FPS), int(float(sys.argv[4]) * FPS)
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-crf', '16', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', out], stdin=subprocess.PIPE)
        import time; t0 = time.time()
        for fr in range(f0, f1):
            p.stdin.write(frame(fr / FPS).tobytes())
            if (fr - f0) % 300 == 0: print(fr, f'{(time.time() - t0) / max(1, fr - f0 + 1):.3f} s/f', flush=True)
        p.stdin.close(); p.wait()
