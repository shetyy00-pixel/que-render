# GeoCrazy · Can ANY European country fill ALASKA?  (vertical Short, 1080x1920, 60 fps, no narration)
# Usage:
#   python3 render.py video OUT.mp4 t0 t1     (frames int(t0*FPS) .. int(t1*FPS)-1)
#   python3 render.py still T OUT.png
#   python3 render.py sheet OUT.jpg t1 t2 ...
import sys, os, math, functools, pickle, subprocess, json
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
cv2.setNumThreads(2)

ROOT = '/home/claude/fill'; DATA = f'{ROOT}/data'
W, H, FPS = 1080, 1920, 60
TOTAL = 25.90
G = pickle.load(open(f'{DATA}/geo.pkl', 'rb'))

NAVY = (20, 34, 58); INK = (24, 32, 48); WHITE = (255, 255, 255)
BLUE = (38, 120, 226); YEL = (255, 203, 46); RED = (230, 57, 70); GREEN = (40, 170, 84)
FONT_T = f'{DATA}/fonts/LilitaOne-Regular.ttf'; FONT_B = f'{DATA}/fonts/Nunito.ttf'

# ------------------------------------------------------------------ data (total areas, km², Wikipedia / US Census)
AK_AREA = 1_723_337
ATT = [  # iso, flag, name, area, label area, t_in, reaction, reaction colour, fly-from
    ('DEU', 'de', 'GERMANY', 357_596, '357,596 km²', 0.00, 'NOPE.', 'red', (-1.0, -1.0)),
    ('GBR', 'gb', 'UK', 242_495, '242,495 km²', 1.70, 'LOL.', 'red', (1.0, -1.0)),
    ('ESP', 'es', 'SPAIN', 505_990, '505,990 km²', 3.40, 'GETTING WARMER...', 'yel', (-1.0, 0.0)),
    ('FRA', 'fr', 'FRANCE', 551_695, '551,695 km²', 5.10, 'OOOH...', 'yel', (1.0, 0.0)),
    ('UKR', 'ua', 'UKRAINE', 603_550, '603,550 km²', 6.90, 'NOT EVEN HALF!', 'red', (0.0, -1.0)),
]
for i, a in enumerate(ATT):
    ATT[i] = a + (round(100 * a[3] / AK_AREA),)
T_END_ATT = 9.30
RUS_AREA = 17_098_246; CAN_AREA = 9_984_670; L48_AREA = 8_080_464; RUS_EU_AREA = 3_995_200
CAN_FR = 1.0; L48_FR = (RUS_AREA - AK_AREA - CAN_AREA) / L48_AREA      # 0.667
N_ALASKAS = RUS_AREA / AK_AREA                                          # 9.92

# ------------------------------------------------------------------ easing
def clamp(x, a=0.0, b=1.0): return a if x < a else (b if x > b else x)
def lerp(a, b, u): return a + (b - a) * u
def ease_io(x):
    x = clamp(x); return 4 * x * x * x if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
def ease_out(x): x = clamp(x); return 1 - (1 - x) ** 3
def ease_in(x): x = clamp(x); return x * x * x
def ease_back(x, s=1.70158):
    x = clamp(x); x -= 1; return x * x * ((s + 1) * x + s) + 1
def popin(t, t0, d=0.28):
    """scale/alpha of a pop-in that starts at t0"""
    if t < t0: return 0.0, 0.0
    u = (t - t0) / d
    if u >= 1: return 1.0, 1.0
    return ease_back(u, 2.6) * 0.9 + 0.1 * u, min(1, u * 3)
def window(t, t0, t1, din=0.28, dout=0.18):
    if t < t0 or t >= t1: return 0.0, 0.0
    s, a = popin(t, t0, din)
    if t > t1 - dout:
        u = (t1 - t) / dout; return s * (0.85 + 0.15 * u), a * u
    return s, a

# ------------------------------------------------------------------ textures / camera
def _tex(name):
    im = cv2.imread(f'{DATA}/{name}.jpg', cv2.IMREAD_COLOR)[:, :, ::-1].copy(); return im
TEX = [  # (image, x0, y1, km per px)
    (_tex('tex_near'), -5600, 3800, 1.2), (_tex('tex_mid'), -6500, 3600, 2.6), (_tex('tex_far'), -11000, 11000, 7.0)]
def background(cam):
    cx, cy, k = cam
    for im, x0, y1, kt in TEX:
        h, w = im.shape[:2]
        vx0, vx1 = cx - W / 2 * k, cx + W / 2 * k; vy0, vy1 = cy - H / 2 * k, cy + H / 2 * k
        if kt <= k * 1.05 and vx0 >= x0 and vx1 <= x0 + w * kt and vy1 <= y1 and vy0 >= y1 - h * kt:
            break
    s = k / kt
    M = np.float32([[s, 0, (cx - W / 2 * k - x0) / kt], [0, s, (y1 - cy - H / 2 * k) / kt]])
    return cv2.warpAffine(im, M, (W, H), flags=cv2.WARP_INVERSE_MAP | cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(6, 10, 20))
def w2s(x, y, cam):
    cx, cy, k = cam
    return 540 + (np.asarray(x) - cx) / k, 960 - (np.asarray(y) - cy) / k
def rings_s(rings, cam):
    out = []
    for r in rings:
        sx, sy = w2s(r[:, 0], r[:, 1], cam); out.append(np.round(np.c_[sx, sy] * 8).astype(np.int32))
    return out

AK = G['AK']
_ar = [0.5 * abs(np.dot(r[:-1, 0], r[1:, 1]) - np.dot(r[1:, 0], r[:-1, 1])) for r in AK]
AK_MAIN = AK[int(np.argmax(_ar))]
AKX0, AKY0 = AK_MAIN.min(0); AKX1, AKY1 = AK_MAIN.max(0)
AKY0_ALL = min(r[:, 1].min() for r in AK)
K_AK = (AKX1 - AKX0) / 950
CAM_AK = ((AKX0 + AKX1) / 2 - 20 * K_AK, (AKY0 + AKY1) / 2 + 170 * K_AK, K_AK)      # state centred a bit low (y≈1030)
CAM_GLOBE = (-900.0, 900.0, 12.5)
CAM_MID = ((AKX0 + AKX1) / 2, (AKY0 + AKY1) / 2 - 300, 5.6)
CAM_NA = (650.0, 250.0, 7.1)

# fill level: world y such that the AK area below it is a given fraction
@functools.lru_cache(None)
def ak_levels():
    k = 2.0; x0, y0 = AK[0][:, 0].min(), AKY0_ALL
    xs = np.concatenate(AK); X0, Y0 = xs.min(0) - 5; X1, Y1 = xs.max(0) + 5
    w, h = int((X1 - X0) / k) + 1, int((Y1 - Y0) / k) + 1
    m = np.zeros((h, w), np.uint8)
    cv2.fillPoly(m, [np.round(np.c_[(r[:, 0] - X0) / k, (Y1 - r[:, 1]) / k] * 8).astype(np.int32) for r in AK], 1, cv2.LINE_AA, shift=3)
    rows = m.sum(1).astype(np.float64)[::-1]           # bottom → top
    cum = np.cumsum(rows) / rows.sum()
    ys = Y0 + (np.arange(h) + 1) * k
    return cum, ys
def level_y(f):
    cum, ys = ak_levels()
    if f <= 0: return ys[0] - 50
    if f >= 1: return ys[-1] + 30
    return float(np.interp(f, cum, ys))

# ------------------------------------------------------------------ flags, fonts, sprites
@functools.lru_cache(None)
def flag(c): return cv2.imread(f'{DATA}/flags/{c}.png', cv2.IMREAD_COLOR)[:, :, ::-1].copy()
@functools.lru_cache(None)
def font(path, size): return ImageFont.truetype(path, size)
def FT(s): return font(FONT_T, s)
def FB(s):
    f = font(FONT_B, s)
    try: f.set_variation_by_axes([900])
    except Exception: pass
    return f
def np_rgba(im): return np.asarray(im, dtype=np.uint8).copy()

def blit(dst, rgba, x, y, alpha=1.0, scale=1.0, anchor=(0.5, 0.5), rot=0.0):
    if alpha <= 0.003 or scale <= 0.01: return
    if abs(scale - 1) > 0.002:
        h, w = rgba.shape[:2]
        nw, nh = max(1, int(round(w * scale))), max(1, int(round(h * scale)))
        rgba = cv2.resize(rgba, (nw, nh), interpolation=cv2.INTER_AREA if scale < 1 else cv2.INTER_LINEAR)
    if abs(rot) > 0.2:
        h, w = rgba.shape[:2]; d = int(math.hypot(w, h)) + 2
        pad = np.zeros((d, d, 4), np.uint8); oy, ox = (d - h) // 2, (d - w) // 2
        pad[oy:oy + h, ox:ox + w] = rgba
        Mr = cv2.getRotationMatrix2D((d / 2, d / 2), rot, 1.0)
        rgba = cv2.warpAffine(pad, Mr, (d, d), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0))
        x += (0.5 - anchor[0]) * 0; y += 0
        anchor = (0.5, 0.5)
    h, w = rgba.shape[:2]
    x0 = int(round(x - anchor[0] * w)); y0 = int(round(y - anchor[1] * h))
    X0, Y0 = max(0, x0), max(0, y0); X1, Y1 = min(W, x0 + w), min(H, y0 + h)
    if X1 <= X0 or Y1 <= Y0: return
    src = rgba[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]
    a = src[..., 3:4].astype(np.float32) * (alpha / 255.0)
    d = dst[Y0:Y1, X0:X1]
    d[:] = (src[..., :3] * a + d * (1 - a)).astype(np.uint8)

@functools.lru_cache(None)
def stroke_text(s, size, fill=WHITE, stroke=NAVY, sw=None, shadow=True, path=FONT_T):
    f = font(path, size); sw = sw if sw is not None else max(3, size // 9)
    b = f.getbbox(s, stroke_width=sw); w, h = b[2] - b[0] + 24, b[3] - b[1] + 30
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    ox, oy = 12 - b[0], 10 - b[1]
    if shadow:
        d.text((ox + 3, oy + size * 0.07), s, font=f, fill=(8, 14, 28, 255), stroke_width=sw, stroke_fill=(8, 14, 28, 255))
    d.text((ox, oy), s, font=f, fill=fill, stroke_width=sw, stroke_fill=stroke)
    return np_rgba(im)

@functools.lru_cache(None)
def rich_line(parts, size):
    """parts: tuple of (text, colour) — one title line"""
    f = FT(size); sw = max(4, size // 8)
    ws = [f.getbbox(p, stroke_width=sw)[2] - f.getbbox(p, stroke_width=sw)[0] for p, _ in parts]
    sp = f.getlength(' ')
    w = int(sum(ws) + sp * (len(parts) - 1)) + 40; b = f.getbbox('AQ', stroke_width=sw); h = b[3] - b[1] + 34
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for dx, dy, col in ((4, 7, (8, 14, 28, 255)), (0, 0, None)):
        x = 20
        for (p, c), pw in zip(parts, ws):
            pb = f.getbbox(p, stroke_width=sw)
            d.text((x - pb[0] + dx, 10 - b[1] + dy), p, font=f, fill=col or c, stroke_width=sw, stroke_fill=col or NAVY)
            x += pw + sp
    return np_rgba(im)

@functools.lru_cache(None)
def tag_card(s, style, size=58):
    """reaction card: rounded, hard navy shadow (GeoCrazy UI)"""
    bg, fg = {'red': (RED, WHITE), 'yel': (YEL, NAVY), 'white': (WHITE, NAVY), 'navy': (NAVY, WHITE), 'green': (GREEN, WHITE)}[style]
    f = FT(size); b = f.getbbox(s); tw_, th = b[2] - b[0], b[3] - b[1]
    pw, ph = 34, 20; w, h = tw_ + 2 * pw, th + 2 * ph + 6
    im = Image.new('RGBA', (w + 24, h + 24), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((8, 12, 8 + w, 12 + h), 22, fill=(8, 14, 28, 255))
    d.rounded_rectangle((4, 4, 4 + w, 4 + h), 22, fill=bg, outline=NAVY, width=5)
    d.text((4 + pw - b[0], 4 + ph - b[1] + 3), s, font=f, fill=fg)
    return np_rgba(im)

@functools.lru_cache(None)
def flag_rgba(c, w, h, r=8):
    f = Image.fromarray(cv2.resize(flag(c), (w, h), interpolation=cv2.INTER_AREA)).convert('RGBA')
    m = Image.new('L', (w, h), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), r, fill=255); f.putalpha(m)
    fr = Image.new('RGBA', (w + 6, h + 6), (0, 0, 0, 0))
    ImageDraw.Draw(fr).rounded_rectangle((0, 0, w + 5, h + 5), r + 3, fill=NAVY); fr.alpha_composite(f, (3, 3))
    return fr

@functools.lru_cache(None)
def name_card(c, name, area):
    fl = flag_rgba(c, 108, 76, 10)
    f1 = FT(64); f2 = FB(32)
    tw_ = max(f1.getlength(name), f2.getlength(area))
    w, h = int(150 + tw_ + 40), 120
    im = Image.new('RGBA', (w + 20, h + 20), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((8, 12, 8 + w, 12 + h), 26, fill=(8, 14, 28, 255))
    d.rounded_rectangle((2, 2, 2 + w, 2 + h), 26, fill=WHITE, outline=NAVY, width=5)
    im.alpha_composite(fl, (24, 2 + (h - fl.height) // 2))
    d.text((150, 14), name, font=f1, fill=NAVY)
    d.text((152, 80), area, font=f2, fill=(90, 100, 120))
    return np_rgba(im)

CH_W, CH_H = 140, 64
@functools.lru_cache(None)
def chip(c, pct, state):
    """attempt slot: state 'empty' | 'q' | 'done'"""
    im = Image.new('RGBA', (CH_W + 12, CH_H + 12), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if state == 'empty':
        d.rounded_rectangle((3, 3, 3 + CH_W, 3 + CH_H), 16, fill=(20, 34, 58, 150), outline=(255, 255, 255, 200), width=3)
    elif state == 'q':
        d.rounded_rectangle((7, 9, 7 + CH_W, 9 + CH_H), 16, fill=(8, 14, 28, 255))
        d.rounded_rectangle((3, 3, 3 + CH_W, 3 + CH_H), 16, fill=YEL, outline=NAVY, width=4)
        f = FT(46); d.text((3 + CH_W / 2, 3 + CH_H / 2 + 2), '?', font=f, fill=NAVY, anchor='mm')
    else:
        d.rounded_rectangle((7, 9, 7 + CH_W, 9 + CH_H), 16, fill=(8, 14, 28, 255))
        d.rounded_rectangle((3, 3, 3 + CH_W, 3 + CH_H), 16, fill=WHITE, outline=NAVY, width=4)
        im.alpha_composite(flag_rgba(c, 44, 32, 5), (14, 3 + (CH_H - 38) // 2))
        f = FT(36); d.text((116, 3 + CH_H / 2 + 2), f'{pct}%', font=f, fill=NAVY, anchor='mm')
    return np_rgba(im)

# ------------------------------------------------------------------ shapes (own equal-area projections, km)
def own(iso):
    if iso == 'VAT': return None
    return G['own'][iso]
@functools.lru_cache(None)
def shape_info(iso):
    rs = own(iso); a = np.concatenate(rs); c = (a.min(0) + a.max(0)) / 2
    rs = [r - c for r in rs]; a = np.concatenate(rs)
    # biggest inscribed spot for the eyes
    k = 400 / max(np.ptp(a[:, 0]), np.ptp(a[:, 1]))
    w, h = int(np.ptp(a[:, 0]) * k) + 8, int(np.ptp(a[:, 1]) * k) + 8
    m = np.zeros((h, w), np.uint8); x0, y1 = a[:, 0].min(), a[:, 1].max()
    cv2.fillPoly(m, [np.round(np.c_[(r[:, 0] - x0) * k + 4, (y1 - r[:, 1]) * k + 4]).astype(np.int32) for r in rs], 1)
    dt = cv2.distanceTransform(m, cv2.DIST_L2, 5)
    yy, xx = np.indices(dt.shape); cy, cx = h / 2, w / 2
    sc = dt - 0.06 * np.hypot(xx - cx, yy - cy); j = np.unravel_index(np.argmax(sc), dt.shape)
    eye = (x0 + (j[1] - 4) / k, y1 - (j[0] - 4) / k, dt[j] / k)
    return rs, a.min(0), a.max(0), eye

def face(img, x, y, r, look=(0, 0), blink=0.0):
    sc = 8
    def ell(cx, cy, ax, ay, col, th=-1, a0=0, a1=360):
        cv2.ellipse(img, (int(round(cx * sc)), int(round(cy * sc))), (max(1, int(ax * sc)), max(1, int(ay * sc))), 0, a0, a1, col, th, cv2.LINE_AA, shift=3)
    gap = r * 1.1; hgt = max(0.1, 1 - blink); lw = max(2, r * 0.17)
    for sx in (-1, 1):
        ex = x + sx * gap
        ell(ex, y, r + lw / 2, r * 1.15 * hgt + lw / 2, (25, 30, 45))
        ell(ex, y, r - lw / 2, (r * 1.15 - lw / 2) * hgt, (255, 255, 255))
        if hgt > 0.35:
            px = ex + look[0] * r * 0.36; py = y + look[1] * r * 0.36 * hgt
            ell(px, py, r * 0.5, r * 0.5 * min(1, hgt * 1.2), (20, 22, 30))
            ell(px - r * 0.18, py - r * 0.2, r * 0.17, r * 0.17, (255, 255, 255))

def draw_shape(img, iso, fl, x, y, kpp, scale=1.0, alpha=1.0, eyes=True, look=(0, 0), rot=0.0, blink=0.0):
    """country shape filled with its flag, white outline, hard shadow; centred at screen (x,y)"""
    if alpha <= 0.01: return
    rs, mn, mx, eye = shape_info(iso)
    s = scale / kpp
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    def tr(px, py):
        return x + (px * ca - py * sa) * s, y - (px * sa + py * ca) * s
    pts = [np.c_[tr(r[:, 0], r[:, 1])] for r in rs]
    allp = np.concatenate(pts); bx0, by0 = np.floor(allp.min(0)).astype(int) - 14; bx1, by1 = np.ceil(allp.max(0)).astype(int) + 22
    X0, Y0, X1, Y1 = max(0, bx0), max(0, by0), min(W, bx1), min(H, by1)
    if X1 <= X0 or Y1 <= Y0: return
    w, h = X1 - X0, Y1 - Y0
    pl = [np.round((p - [X0, Y0]) * 8).astype(np.int32) for p in pts]
    m = np.zeros((h, w), np.uint8); cv2.fillPoly(m, pl, 255, cv2.LINE_AA, shift=3)
    sh = np.zeros((h, w), np.uint8); cv2.fillPoly(sh, [q + [56, 80] for q in pl], 255, cv2.LINE_AA, shift=3)
    sh = cv2.GaussianBlur(sh, (0, 0), 3)
    reg = img[Y0:Y1, X0:X1].astype(np.float32)
    a = (sh.astype(np.float32) / 255 * 0.55 * alpha)[..., None]
    reg = reg * (1 - a) + np.array([8, 14, 28], np.float32) * a
    # flag stretched over the (unrotated) bbox
    fx0, fy0 = tr(mn[0], mx[1]); fw, fh = (mx[0] - mn[0]) * s, (mx[1] - mn[1]) * s
    F = flag(fl); Mf = cv2.getRotationMatrix2D((0, 0), rot, 1.0)
    A = np.float32([[fw / F.shape[1] * ca, fh / F.shape[0] * sa, fx0 - X0], [-fw / F.shape[1] * sa, fh / F.shape[0] * ca, fy0 - Y0]])
    ft = cv2.warpAffine(F, A, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
    ma = (m.astype(np.float32) / 255 * alpha)[..., None]
    reg = reg * (1 - ma) + ft * ma
    out = reg.astype(np.uint8)
    lw = max(2, int(round(5 * min(1.6, max(0.5, scale)))))
    ol = out.copy(); cv2.polylines(ol, pl, True, (255, 255, 255), lw, cv2.LINE_AA, shift=3)
    out = cv2.addWeighted(ol, alpha, out, 1 - alpha, 0) if alpha < 1 else ol
    img[Y0:Y1, X0:X1] = out
    if eyes and alpha > 0.5:
        ex, ey = tr(eye[0], eye[1]); r = min(34, max(7, eye[2] * s * 0.3))
        face(img, ex, ey, r, look, blink)

# ------------------------------------------------------------------ the state, liquid
def ak_mask(cam):
    m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, rings_s(AK, cam), 255, cv2.LINE_AA, shift=3); return m
def draw_state_base(img, cam, alpha=1.0, label=True):
    m = ak_mask(cam)
    # soft drop shadow (quarter res)
    q = cv2.resize(m, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    q = cv2.GaussianBlur(q, (0, 0), 3); sh = cv2.resize(q, (W, H))
    sh = np.roll(np.roll(sh, 14, 0), 8, 1)
    a = (sh.astype(np.float32) / 255 * 0.55 * alpha)[..., None]
    out = img.astype(np.float32) * (1 - a) + np.array([6, 10, 20], np.float32) * a
    a2 = (m.astype(np.float32) / 255 * 0.86 * alpha)[..., None]
    out = out * (1 - a2) + np.array([34, 40, 54], np.float32) * a2
    img[:] = out.astype(np.uint8)
    if label:
        sx, sy = w2s((AKX0 + AKX1) / 2 + 150, (AKY0 + AKY1) / 2 + 380, cam)
        blit(img, stroke_text('ALASKA', int(118 * K_AK / cam[2]), (60, 68, 86), (60, 68, 86), 0, False), float(sx), float(sy), 0.85 * alpha)
    return m
def draw_state_outline(img, cam, alpha=1.0, lw=6):
    ol = img.copy(); cv2.polylines(ol, rings_s(AK, cam), True, (255, 255, 255), lw, cv2.LINE_AA, shift=3)
    if alpha >= 1: img[:] = ol
    else: cv2.addWeighted(ol, alpha, img, 1 - alpha, 0, img)

def draw_liquid(img, cam, m, frac, fl, t, wave=1.0, bubbles=0.0, seed=0):
    if frac <= 0.0005: return
    cx, cy, k = cam
    ly = level_y(frac)
    _, sy = w2s(0, ly, cam); sy = float(sy)
    xs = np.arange(W, dtype=np.float32)
    amp = (10 + 6 * math.sin(t * 3.1)) * wave * (1 - clamp((frac - 0.97) / 0.03))
    surf = sy + amp * np.sin(xs / 85 + t * 7.0) + amp * 0.5 * np.sin(xs / 37 - t * 11.0 + seed)
    yy = np.arange(H, dtype=np.float32)[:, None]
    lm = np.clip((yy - surf[None, :]) / 2.0, 0, 1) * (m.astype(np.float32) / 255)
    # flag mapped to the filled part of the state (mainland width, surface → bottom)
    fx0, _ = w2s(AKX0, 0, cam); fx1, _ = w2s(AKX1, 0, cam); _, fyb = w2s(0, AKY0, cam)
    _, fyb = w2s(0, level_y(0.08), cam)
    top = sy - 12; bot = max(float(fyb), top + 40)
    F = flag(fl)
    A = np.float32([[(fx1 - fx0) / F.shape[1], 0, fx0], [0, (bot - top) / F.shape[0], top]])
    y0 = max(0, int(top - 40)); ft = cv2.warpAffine(F, A, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    a = lm[..., None]
    reg = img[y0:].astype(np.float32) * (1 - a[y0:]) + ft[y0:].astype(np.float32) * a[y0:]
    # depth shading + surface foam line
    shade = np.clip((yy[y0:] - surf[None, :]) / 60.0, 0, 1)[..., None]
    reg = reg * (1 - 0.10 * (1 - shade) * a[y0:]) + 255 * (0.10 * (1 - shade)) * a[y0:]
    img[y0:] = reg.astype(np.uint8)
    if frac < 0.995:
        pts = np.c_[xs[::4], surf[::4]]; ok = m[np.clip(surf[::4].astype(int), 0, H - 1), xs[::4].astype(int)] > 0
        ol = img.copy()
        segs = []; cur = []
        for p, o in zip(pts, ok):
            if o: cur.append(p)
            elif cur: segs.append(np.array(cur)); cur = []
        if cur: segs.append(np.array(cur))
        cv2.polylines(ol, [np.round(s_ * 8).astype(np.int32) for s_ in segs if len(s_) > 1], False, (255, 255, 255), 4, cv2.LINE_AA, shift=3)
        cv2.addWeighted(ol, 0.85, img, 0.15, 0, img)
    if bubbles > 0:
        rng = np.random.default_rng(seed)
        for i in range(26):
            bx = rng.uniform(fx0, fx1); ph = rng.uniform(0, 1); sp = rng.uniform(0.7, 1.4)
            u = (t * sp * 0.9 + ph) % 1.0
            by = lerp(float(fyb), sy - 30, u)
            r = rng.uniform(4, 11) * (0.6 + 0.6 * u)
            bxi, byi = int(bx + 8 * math.sin(t * 6 + i)), int(by)
            if 0 <= bxi < W and 0 <= byi < H and (m[byi, bxi] > 0 or byi < sy):
                al = bubbles * (0.75 if byi > sy else 0.6 * (1 - (sy - byi) / 30))
                ov = img.copy(); cv2.circle(ov, (bxi, byi), int(r), (255, 255, 255), 2, cv2.LINE_AA)
                cv2.addWeighted(ov, al, img, 1 - al, 0, img)

def burst(img, x, y, u, size=260, col=(255, 236, 150), n=10, seed=0):
    """star burst for impacts, u in 0..1"""
    if u <= 0 or u >= 1: return
    s = size * (0.35 + 0.9 * ease_out(u)); al = min(1.0, 1.6 * (1 - u) ** 1.8)
    rng = np.random.default_rng(seed); pts = []
    for i in range(2 * n):
        ang = i * math.pi / n + rng.uniform(-0.1, 0.1)
        r = s if i % 2 == 0 else s * 0.42
        pts.append((x + r * math.cos(ang), y + r * math.sin(ang)))
    x0_, y0_ = max(0, int(x - s - 2)), max(0, int(y - s - 2)); x1_, y1_ = min(W, int(x + s + 2)), min(H, int(y + s + 2))
    if x1_ > x0_ and y1_ > y0_:
        mk = np.zeros((y1_ - y0_, x1_ - x0_), np.uint8)
        P = np.array(pts) - [x0_, y0_]
        cv2.fillPoly(mk, [np.round(P * 8).astype(np.int32)], 150, cv2.LINE_AA, shift=3)
        cv2.fillPoly(mk, [np.round((P - [x - x0_, y - y0_]) * 0.55 * 8 + np.array([x - x0_, y - y0_]) * 8).astype(np.int32)], 255, cv2.LINE_AA, shift=3)
        reg = img[y0_:y1_, x0_:x1_].astype(np.float32); k_ = (mk.astype(np.float32) / 255 * al)[..., None]
        tint = np.array((255, 214, 60), np.float32)
        k_ = np.minimum(1, k_ * 1.7)
        reg = reg * (1 - k_) + np.where(mk[..., None] > 200, np.array((255, 250, 225), np.float32), tint) * k_
        img[y0_:y1_, x0_:x1_] = reg.astype(np.uint8)
    for i in range(12):   # sparks
        ang = rng.uniform(0, 2 * math.pi); d0 = s * (0.8 + 0.9 * u) * rng.uniform(0.8, 1.3)
        p0 = (x + math.cos(ang) * d0, y + math.sin(ang) * d0); p1 = (x + math.cos(ang) * (d0 + 40), y + math.sin(ang) * (d0 + 40))
        ov = img.copy(); cv2.line(ov, (int(p0[0]), int(p0[1])), (int(p1[0]), int(p1[1])), (255, 255, 255), 6, cv2.LINE_AA)
        cv2.addWeighted(ov, al, img, 1 - al, 0, img)

# ------------------------------------------------------------------ flood (Russia spilling over Canada and the Lower 48)
NA_K = 6.0; NA_X0, NA_Y1 = -3700.0, 3400.0; NA_W, NA_H = 1430, 1110
def _na_mask(rings):
    m = np.zeros((NA_H, NA_W), np.uint8)
    cv2.fillPoly(m, [np.round(np.c_[(r[:, 0] - NA_X0) / NA_K, (NA_Y1 - r[:, 1]) / NA_K] * 8).astype(np.int32) for r in rings], 1, cv2.LINE_AA, shift=3)
    return m
@functools.lru_cache(None)
def flood_fields():
    ak = _na_mask(AK); can = _na_mask(G['CAN']) * (1 - ak); l48 = _na_mask([r for v in G['L48'].values() for r in v]) * (1 - ak) * (1 - can)
    rng = np.random.default_rng(3)
    nz = cv2.GaussianBlur(rng.normal(0, 1, (NA_H, NA_W)).astype(np.float32), (0, 0), 18); nz /= nz.std()
    O = np.full((NA_H, NA_W), 99, np.float32)
    O[ak > 0] = -1
    d = cv2.distanceTransform((1 - ak).astype(np.uint8), cv2.DIST_L2, 5) + nz * 22
    idx = np.where(can > 0); r = np.argsort(np.argsort(d[idx])); O[idx] = (r + 1) / len(r)
    d2 = cv2.distanceTransform((1 - np.maximum(can, ak)).astype(np.uint8), cv2.DIST_L2, 5) + nz * 14
    idx = np.where(l48 > 0); r = np.argsort(np.argsort(d2[idx])); O[idx] = 1 + (r + 1) / len(r)
    # Russian flag over each region's bbox (AK = the mainland bbox, like the liquid)
    tex = np.zeros((NA_H, NA_W, 3), np.uint8); F = flag('ru')
    def put(x0, y0, x1, y1, msk):
        X0, X1 = (x0 - NA_X0) / NA_K, (x1 - NA_X0) / NA_K; Y0, Y1 = (NA_Y1 - y1) / NA_K, (NA_Y1 - y0) / NA_K
        A = np.float32([[(X1 - X0) / F.shape[1], 0, X0], [0, (Y1 - Y0) / F.shape[0], Y0]])
        ft = cv2.warpAffine(F, A, (NA_W, NA_H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        tex[msk > 0] = ft[msk > 0]
    put(AKX0, AKY0, AKX1, AKY1, cv2.dilate(ak, np.ones((5, 5), np.uint8)))
    a = np.concatenate(G['CAN']); put(a[:, 0].min(), a[:, 1].min(), a[:, 0].max(), a[:, 1].max(), cv2.dilate(can, np.ones((3, 3), np.uint8)))
    a = np.concatenate([r for v in G['L48'].values() for r in v]); put(a[:, 0].min(), a[:, 1].min(), a[:, 0].max(), a[:, 1].max(), cv2.dilate(l48, np.ones((3, 3), np.uint8)))
    return O, tex
def draw_flood(img, cam, P, alpha=1.0):
    O, tex = flood_fields(); cx, cy, k = cam
    s = NA_K / k
    A = np.float32([[s, 0, 540 + (NA_X0 - cx) / k], [0, s, 960 - (NA_Y1 - cy) / k]])
    o = cv2.warpAffine(O, A, (W, H), flags=cv2.INTER_LINEAR, borderValue=99)
    tx = cv2.warpAffine(tex, A, (W, H), flags=cv2.INTER_LINEAR)
    soft = 0.012
    a = np.clip((P - o) / soft, 0, 1) * (o < 50)
    front = np.clip(1 - np.abs(P - o - 0.012) / 0.012, 0, 1) * (o >= 0) * (o < 50) * (P > 0)
    a3 = (a * alpha)[..., None]
    out = img.astype(np.float32) * (1 - a3) + tx.astype(np.float32) * a3
    out += (front * 110 * alpha)[..., None]
    img[:] = np.clip(out, 0, 255).astype(np.uint8)
def draw_na_borders(img, cam, alpha):
    if alpha <= 0.01: return
    ol = img.copy()
    cv2.polylines(ol, rings_s([r for v in G['L48'].values() for r in v], cam), True, (255, 255, 255), 1, cv2.LINE_AA, shift=3)
    cv2.polylines(ol, rings_s(G['CAN'], cam), True, (255, 255, 255), 2, cv2.LINE_AA, shift=3)
    cv2.polylines(ol, rings_s(AK, cam), True, (255, 255, 255), 3, cv2.LINE_AA, shift=3)
    cv2.addWeighted(ol, 0.75 * alpha, img, 1 - 0.75 * alpha, 0, img)

@functools.lru_cache(None)
def cracks():
    rng = np.random.default_rng(11); out = []
    cx, cy = (AKX0 + AKX1) / 2, (AKY0 + AKY1) / 2
    for i in range(9):
        ang = i / 9 * 2 * math.pi + rng.uniform(-0.3, 0.3); p = [(cx + rng.normal(0, 60), cy + rng.normal(0, 60))]
        for j in range(10):
            ang += rng.uniform(-0.6, 0.6); L = rng.uniform(80, 150)
            p.append((p[-1][0] + L * math.cos(ang), p[-1][1] + L * math.sin(ang)))
        out.append(np.array(p))
    return out
def draw_cracks(img, cam, m, u):
    if u <= 0: return
    ol = img.copy()
    for c in cracks():
        n = max(2, int(len(c) * clamp(u)))
        sx, sy = w2s(c[:n, 0], c[:n, 1], cam)
        pts = np.round(np.c_[sx, sy] * 8).astype(np.int32)
        cv2.polylines(ol, [pts], False, (30, 20, 25), 9, cv2.LINE_AA, shift=3)
        cv2.polylines(ol, [pts], False, (255, 255, 255), 4, cv2.LINE_AA, shift=3)
    a = (m.astype(np.float32) / 255)[..., None]
    img[:] = (ol * a + img * (1 - a)).astype(np.uint8)

# ------------------------------------------------------------------ timeline helpers
def att_at(t):
    for i, a in enumerate(ATT):
        nxt = ATT[i + 1][5] if i + 1 < len(ATT) else T_END_ATT
        if a[5] <= t < nxt: return i, a, nxt
    return None, None, None
def count_dur(i): return 1.05 if ATT[i][0] == 'UKR' else 0.62

def cam_at(t):
    if t < 11.30: z = 1 + 0.012 * (t % 1.7); return (CAM_AK[0], CAM_AK[1], CAM_AK[2] / z)
    if t < 12.30:
        u = ease_io((t - 11.30) / 1.0)
        return (lerp(CAM_AK[0], CAM_GLOBE[0], u), lerp(CAM_AK[1], CAM_GLOBE[1], u), math.exp(lerp(math.log(CAM_AK[2]), math.log(CAM_GLOBE[2]), u)))
    if t < 14.40:
        z = 1 + 0.035 * (t - 12.30); return (CAM_GLOBE[0], CAM_GLOBE[1], CAM_GLOBE[2] / z)
    if t < 14.95:
        u = ease_io((t - 14.40) / 0.55)
        return (lerp(CAM_MID[0], CAM_AK[0], u), lerp(CAM_MID[1], CAM_AK[1], u), math.exp(lerp(math.log(CAM_MID[2]), math.log(CAM_AK[2]), u)))
    if t < 15.95: return CAM_AK
    if t < 16.55:
        u = ease_io((t - 15.95) / 0.6)
        return (lerp(CAM_AK[0], CAM_NA[0], u), lerp(CAM_AK[1], CAM_NA[1], u), math.exp(lerp(math.log(CAM_AK[2]), math.log(CAM_NA[2]), u)))
    if t < 23.55: z = 1 + 0.008 * (t - 16.55); return (CAM_NA[0], CAM_NA[1], CAM_NA[2] / z)
    if t < 24.05:
        u = ease_io((t - 23.55) / 0.5); z = 1 + 0.008 * 7.0
        c0 = (CAM_NA[0], CAM_NA[1], CAM_NA[2] / z)
        return (lerp(c0[0], CAM_AK[0], u), lerp(c0[1], CAM_AK[1] - 260, u), math.exp(lerp(math.log(c0[2]), math.log(CAM_AK[2] * 1.45), u)))
    if t < 25.30: return (CAM_AK[0], CAM_AK[1] - 260, CAM_AK[2] * 1.45)
    u = ease_io((t - 25.30) / 0.5)
    return (CAM_AK[0], lerp(CAM_AK[1] - 260, CAM_AK[1], u), math.exp(lerp(math.log(CAM_AK[2] * 1.45), math.log(CAM_AK[2]), u)))

SHAKES = [(0.30, 6), (2.00, 6), (3.70, 6), (5.40, 6), (7.20, 7), (14.40, 26), (15.95, 30), (20.85, 18), (24.05, 14)]
def shake(t):
    dx = dy = 0.0
    for t0, a in SHAKES:
        if t0 <= t < t0 + 0.35:
            u = (t - t0) / 0.35; e = a * (1 - u) ** 2
            dx += e * math.sin(t * 93 + t0); dy += e * math.cos(t * 71 + t0 * 3)
    if 14.95 <= t < 15.95: e = 2 + 10 * ((t - 14.95) / 1.0) ** 2; dx += e * math.sin(t * 120); dy += e * math.cos(t * 97)
    return dx, dy

def big_number(img, s, x, y, size, col=WHITE, scale=1.0, alpha=1.0):
    blit(img, stroke_text(s, size, col, NAVY, max(8, size // 8)), x, y, alpha, scale)

def fmt_pct(p):
    return f'{int(round(p))}%'

TITLE = [(('CAN', WHITE), ('ANY', YEL), ('EUROPEAN', WHITE)), (('COUNTRY', WHITE), ('FILL', WHITE), ('ALASKA?', YEL))]

# ------------------------------------------------------------------ frame
def frame(t):
    cam = cam_at(t); dx, dy = shake(t); cam = (cam[0] - dx * cam[2], cam[1] + dy * cam[2], cam[2])
    img = background(cam)
    ak_view = t < 11.30 or 14.40 <= t < 15.95 or t >= 23.55
    na_view = 15.95 <= t < 24.05
    stx, sty = w2s((AKX0 + AKX1) / 2, (AKY0 + AKY1) / 2, cam); stx, sty = float(stx), float(sty)
    pcx, pcy = stx + 60, sty + 120           # where the big % sits
    ui_alpha = 1.0 if t < 11.30 else (1 - clamp((t - 11.30) / 0.3)) if t < 12 else (clamp((t - 25.30) / 0.4) if t >= 25.30 else 0.0)

    # ---------- state + liquid
    if t < 16.55 or t >= 23.55:
        sa = 1.0
        if 15.95 <= t < 16.55: sa = 1 - clamp((t - 15.95) / 0.5)
        if 23.55 <= t < 24.05: sa = clamp((t - 23.55) / 0.4)
        m = draw_state_base(img, cam, sa, label=(t < 12.3 or t >= 23.55))
    else:
        m = ak_mask(cam)

    if t < T_END_ATT:
        i, a, nxt = att_at(t)
        iso, fl, name, area, alab, t0, react, rcol, frm, pct = a
        lt = t - t0
        cd = count_dur(i)
        cnt = pct * ease_out((lt - 0.30) / cd) if lt > 0.30 else 0
        if t > nxt - 0.30: cnt = pct * (1 - ease_in((t - (nxt - 0.30)) / 0.28)) if t < nxt - 0.02 else 0
        if (i == len(ATT) - 1) and t > T_END_ATT - 0.30: pass
        draw_liquid(img, cam, m, cnt / 100, fl, t, 1.0, 1.0 if 0.3 < lt < 0.3 + cd + 0.3 else 0.3, seed=i)
    elif t < 11.30:
        pass
    elif 14.40 <= t < 15.95:
        f = ease_out((t - 14.42) / 0.5)
        draw_liquid(img, cam, m, min(1.0, f * 1.02), 'ru', t, 1.6, 1.0, seed=7)
        if t >= 14.95: draw_cracks(img, cam, m, (t - 14.95) / 0.95)
    if 15.95 <= t < 24.05:
        P = 0.0
        if t >= 16.35: P = CAN_FR * ease_io((t - 16.35) / 1.25)
        if t >= 19.00: P = 1 + L48_FR * ease_io((t - 19.00) / 1.80)
        fa = 1.0 if t < 23.55 else 1 - clamp((t - 23.55) / 0.35)
        draw_na_borders(img, cam, clamp((t - 15.95) / 0.5) * fa)
        draw_flood(img, cam, max(P, 0.0) + 1e-4, fa)
    if t < 16.55 or t >= 23.55:
        oa = 1.0 if not (15.95 <= t < 16.55) else 1 - clamp((t - 15.95) / 0.5)
        if 23.55 <= t < 24.05: oa = clamp((t - 23.55) / 0.4)
        draw_state_outline(img, cam, oa)

    # ---------- flying country shapes
    if t < T_END_ATT:
        i, a, nxt = att_at(t); iso, fl = a[0], a[1]; lt = t - a[5]; frm = a[8]
        if lt < 0.46:
            u = ease_out(lt / 0.30)
            sx = lerp(pcx + frm[0] * 900, stx, u); sy_ = lerp(sty + frm[1] * 1100 - (300 if frm[1] == 0 else 0), sty, u)
            sc = 1.0 + 0.10 * math.sin(clamp(lt / 0.30) * math.pi)
            al = 1.0 if lt < 0.30 else 1 - (lt - 0.30) / 0.16
            sc2 = sc if lt < 0.30 else 1 - 0.12 * (lt - 0.30) / 0.16
            draw_shape(img, iso, fl, sx, sy_, cam[2], sc2, al, True, (-frm[0], -frm[1]), rot=-frm[0] * 14 * (1 - u))
        burst(img, stx, sty, (lt - 0.28) / 0.32, 230, seed=i)
        # outgoing shape: the drained liquid "slides out" — shown as a quick ghost leaving
    # Vatican
    if 9.95 <= t < 11.30:
        lt = t - 9.95; u = ease_out(lt / 0.3)
        vy = lerp(sty - 900, sty + 40, u)
        if lt < 0.30:
            blit(img, np_rgba(flag_rgba('va', 64, 64, 8)), stx, vy, 1.0, 1.0)
        else:
            cv2.circle(img, (int(stx), int(sty + 40)), 4, (255, 236, 120), -1, cv2.LINE_AA)
            pr = (lt - 0.30) / 0.5
            if pr < 1:
                ov = img.copy(); cv2.circle(ov, (int(stx), int(sty + 40)), int(14 + 120 * ease_out(pr)), (255, 255, 255), 4, cv2.LINE_AA)
                cv2.addWeighted(ov, 1 - pr, img, pr, 0, img)
    # Russia on the globe and the slam
    if 12.45 <= t < 14.40:
        u = ease_out((t - 12.45) / 0.75)
        rx, ry = 380 + lerp(-900, 0, u), 690 + lerp(-250, 0, u)
        wob = 0.02 * math.sin(t * 5)
        draw_shape(img, 'RUS', 'ru', rx, ry, cam[2], 1.0 + wob, 1.0, True, (1, 0.3), rot=lerp(-12, 0, u), blink=(1.0 if 13.6 < t < 13.7 else 0.0))
    if 14.40 <= t < 14.72:
        u = (t - 14.40) / 0.32
        draw_shape(img, 'RUS', 'ru', stx + 20, sty - 20, cam[2], 0.6 * (1.0 - 0.7 * ease_in(u)), 1 - ease_in(u) ** 2, True, (0, 1))
    burst(img, stx, sty, (t - 14.40) / 0.40, 380, (255, 236, 150), 12, 5)
    burst(img, stx, sty, (t - 15.95) / 0.50, 560, (255, 200, 90), 14, 6)
    burst(img, 540, 700, (t - 20.85) / 0.45, 420, (255, 200, 90), 12, 8)
    # European Russia only
    if 23.80 <= t < 25.85:
        lt = t - 23.80; u = ease_out(lt / 0.25)
        out = ease_in((t - 25.30) / 0.35) if t >= 25.30 else 0
        draw_shape(img, 'RUS_EU', 'ru', lerp(stx + 700, stx - 10, u) - out * 1500, lerp(sty - 700, sty - 30, u) - out * 900,
                   cam[2], 1.0 + 0.08 * math.sin(clamp(lt / 0.25) * math.pi), 1.0, True, (-1 if t < 24.4 else 0.4, 0.4), rot=-out * 20)
        burst(img, stx, sty, (lt - 0.24) / 0.30, 300, seed=9)

    # white flashes
    for tf, d, amp in ((14.0, 0.12, 0.35), (14.40, 0.12, 0.5), (15.95, 0.16, 0.7), (20.85, 0.14, 0.4)):
        if tf <= t < tf + d:
            a_ = amp * (1 - (t - tf) / d); img[:] = (img * (1 - a_) + 255 * a_).astype(np.uint8)
    if 13.40 <= t < 14.40:   # tension vignette while the music is out
        v = 0.35 * clamp((t - 13.4) / 0.3)
        vig = vignette(); img[:] = (img.astype(np.float32) * (1 - v * vig[..., None])).astype(np.uint8)

    # ---------- UI ----------
    # title (always)
    blit(img, rich_line(TITLE[0], 86), 540, 175)
    blit(img, rich_line(TITLE[1], 86), 540, 275)

    # big percentage during attempts
    if t < T_END_ATT:
        i, a, nxt = att_at(t); pct = a[9]; lt = t - a[5]; cd = count_dur(i)
        if 0.30 < lt and t < nxt - 0.12:
            cnt = pct * ease_out((lt - 0.30) / cd)
            k_ = int(round(cnt)); ph = (lt - 0.30) * 30
            pulse = 1 + 0.05 * abs(math.sin(ph)) * (1 - clamp((lt - 0.30) / cd))
            if lt > 0.30 + cd: pulse = 1 + 0.12 * max(0, 1 - (lt - 0.30 - cd) / 0.18)
            al = 1 if t < nxt - 0.26 else (nxt - 0.12 - t) / 0.14
            big_number(img, f'{max(1, k_)}%', pcx, pcy, 190, WHITE, pulse, al)
        # reaction
        rt0 = a[5] + 0.30 + cd + 0.02
        s_, al_ = window(t, rt0, nxt - 0.05)
        if al_ > 0: blit(img, tag_card(a[6], a[7], 60), 540, 452, al_, s_, rot=-3)
        # name card + chips
        s_, al_ = window(t, a[5] + 0.10, nxt + 0.02, 0.22, 0.10)
        blit(img, name_card(a[1], a[2], a[4]), 540, 1462, al_ * ui_alpha, 1.25 * (0.94 + 0.06 * s_))
    if 9.30 <= t < 11.30:
        if t < 9.95: s_, al_ = window(t, 9.38, 9.95); blit(img, tag_card('HA! NOBODY?', 'white', 60), 540, 452, al_, s_, rot=-3)
        if t >= 9.95:
            s_, al_ = window(t, 9.97, 11.40, 0.22, 0.10)
            blit(img, name_card('va', 'VATICAN CITY', '0.49 km²'), 540, 1462, al_ * ui_alpha, 1.25 * (0.94 + 0.06 * s_))
        if 10.27 <= t < 11.25:
            s_, al_ = popin(t, 10.27, 0.22); al_ *= 1 if t < 11.1 else (11.25 - t) / 0.15
            big_number(img, '0.00003%', pcx, pcy, 150, WHITE, s_, al_)
        if 10.55 <= t < 11.25:
            s_, al_ = window(t, 10.55, 11.25); blit(img, tag_card('BLESS YOUR HEART.', 'white', 58), 540, 452, al_, s_, rot=-3)
    # chips row
    ca = ui_alpha if t < 16 else ui_alpha
    if ca > 0.01:
        n = 6; gx = 150; x0 = 540 - gx * (n - 1) / 2
        for j in range(n):
            if j == 5: st = 'q'
            elif t < 25 and j < len(ATT) and t >= ATT[j][5] + 0.30 + count_dur(j) + 0.05: st = 'done'
            else: st = 'empty'
            if t >= 25: st = 'empty' if j < 5 else 'q'
            if st == 'done':
                s_, _ = popin(t, ATT[j][5] + 0.30 + count_dur(j) + 0.05, 0.25)
                blit(img, chip(ATT[j][1], ATT[j][9], 'done'), x0 + j * gx, 1572, ca, s_)
            else:
                blit(img, chip(None, 0, st), x0 + j * gx, 1572, ca)

    # globe / uh oh
    if 12.20 <= t < 14.40:
        s_, al_ = window(t, 12.20, 14.40); blit(img, tag_card('...UH OH.', 'white', 64), 600, 1290, al_, s_, rot=3)
    if 12.95 <= t < 14.40:
        s_, al_ = popin(t, 12.95, 0.3); blit(img, stroke_text('RUSSIA?!', 120, WHITE, NAVY, 14), 540, 1490, al_, s_)
    # Russia filling Alaska
    if 14.40 <= t < 15.95:
        lt = t - 14.40
        if lt < 0.55: v = lerp(1, 100, ease_out(lt / 0.55))
        else: v = 100 + (992 - 100) * ease_in(min(1, (lt - 0.55) / 0.95)) ** 0.8
        col = WHITE if v < 100 else (255, 214, 0) if v < 400 else (255, 70, 70)
        big_number(img, f'{int(round(v))}%', 540, 470, 230 if v < 1000 else 230, col, 1 + 0.06 * abs(math.sin(lt * 26)) * (v > 100))
        s_, al_ = popin(t, 14.42, 0.25); blit(img, stroke_text('RUSSIA!!', 120, WHITE, NAVY, 14), 540, 1490, al_, s_)
        s_, al_ = window(t, 15.05, 15.95, 0.25, 0.12)
        blit(img, tag_card('ALASKA WAS RUSSIAN UNTIL 1867', 'white', 46), 540, 1330, al_, s_, rot=-2)
    # Alaska counter during the flood
    if 15.95 <= t < 23.55:
        P = 0.0; v = 1.0
        if t >= 16.35: v = 1 + (CAN_AREA / AK_AREA) * ease_io((t - 16.35) / 1.25)
        if t >= 19.00: v = 1 + CAN_AREA / AK_AREA + (N_ALASKAS - 1 - CAN_AREA / AK_AREA) * ease_io((t - 19.00) / 1.80)
        s_, al_ = popin(t, 15.97, 0.3)
        txt = f'{v:.1f} ALASKAS' if t < 20.85 else f'{N_ALASKAS:.2f} ALASKAS!'
        pul = 1 + (0.18 * max(0, 1 - (t - 20.85) / 0.25) if t >= 20.85 else 0)
        big_number(img, txt, 540, 405, 104, YEL if t >= 20.85 else WHITE, s_ * pul, al_)
        # region progress label
        if 16.35 <= t < 17.62:
            p = ease_io((t - 16.35) / 1.25); big_number(img, f'CANADA: {int(round(100 * p))}%', 540, 1480, 84, WHITE)
        if 17.62 <= t < 19.0:
            s_, al_ = window(t, 17.62, 19.0, 0.25, 0.12); blit(img, tag_card('ALL OF CANADA: FULL!', 'red', 60), 540, 1480, al_, s_, rot=-2)
        if 18.0 <= t < 18.6:
            s_, al_ = window(t, 18.0, 18.6, 0.22, 0.08); blit(img, tag_card('PHEW.', 'white', 52), 700, 1060, al_, s_, rot=3)
        if 18.6 <= t < 19.6:
            s_, al_ = window(t, 18.6, 19.6, 0.18, 0.12); blit(img, tag_card('OH NO NO NO', 'white', 52), 700, 1060, al_, s_, rot=-3)
        if 18.30 <= t < 19.0:
            s_, al_ = window(t, 18.30, 19.0, 0.22, 0.1); blit(img, tag_card('STILL 32% LEFT!', 'yel', 50), 540, 1600, al_, s_, rot=2)
        if 19.0 <= t < 20.85:
            p = L48_FR * ease_io((t - 19.0) / 1.8); big_number(img, f'LOWER 48: {int(round(100 * p))}%', 540, 1480, 84, WHITE)
        if 20.85 <= t < 23.55:
            s_, al_ = window(t, 20.85, 22.55, 0.25, 0.12)
            blit(img, tag_card('CANADA + 67% OF THE LOWER 48!', 'red', 46), 540, 1480, al_, s_, rot=-2)
            s_, al_ = window(t, 21.50, 23.55, 0.25, 0.15); blit(img, tag_card("THAT'S NOT EVEN EUROPE!", 'white', 50), 470, 1250, al_, s_, rot=-3)
            s_, al_ = window(t, 22.15, 23.55, 0.25, 0.15); blit(img, tag_card('PARTLY, IT IS.', 'navy', 50), 700, 1360, al_, s_, rot=3)
            s_, al_ = window(t, 22.55, 23.55, 0.25, 0.15); blit(img, tag_card('IS RUSSIA IN EUROPE? ↓' if False else 'IS RUSSIA IN EUROPE?', 'yel', 52), 540, 1530, al_, s_, rot=-1)
            if t >= 22.55:
                a_ = popin(t, 22.70, 0.25)[1]; blit(img, arrow(), 540, 1655 + 12 * math.sin(t * 9), a_)
    if 24.00 <= t < 25.50:
        s_, al_ = window(t, 24.02, 25.45, 0.3, 0.15)
        big_number(img, '2.3 ALASKAS!', 540, 405, 116, YEL, s_, al_)
        s_, al_ = window(t, 24.25, 25.45, 0.25, 0.15); blit(img, tag_card('ONLY THE EUROPEAN PART OF RUSSIA', 'white', 50), 540, 1480, al_, s_, rot=-2)
    if t >= 25.50:
        s_, al_ = popin(t, 25.55, 0.25); blit(img, tag_card('TRY ME, EUROPE.', 'white', 60), 540, 452, al_, s_, rot=-3)
    if t < 0.30:   # loop start: tag already on screen
        blit(img, tag_card('TRY ME, EUROPE.', 'white', 60), 540, 452, 1 - clamp(t / 0.3), 1.0, rot=-3)
    return img

@functools.lru_cache(None)
def arrow():
    im = Image.new('RGBA', (120, 130), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    p = [(42, 8), (78, 8), (78, 60), (108, 60), (60, 118), (12, 60), (42, 60)]
    d.polygon([(x + 4, y + 7) for x, y in p], fill=(8, 14, 28, 255)); d.polygon(p, fill=YEL, outline=NAVY, width=6)
    return np_rgba(im)
@functools.lru_cache(None)
def vignette():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.hypot((xx - W / 2) / (W / 2), (yy - H / 2) / (H / 2)) / 1.2
    return np.clip(d ** 2, 0, 1)

# ------------------------------------------------------------------ CLI
def main():
    mode = sys.argv[1]
    if mode == 'still':
        t = float(sys.argv[2]); cv2.imwrite(sys.argv[3], frame(t)[:, :, ::-1])
    elif mode == 'sheet':
        out = sys.argv[2]; ts = [float(x) for x in sys.argv[3:]]
        ims = [cv2.resize(frame(t), (360, 640), interpolation=cv2.INTER_AREA) for t in ts]
        for im, t in zip(ims, ts): cv2.putText(im, f'{t:.2f}', (8, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255, 255, 0), 2)
        cols = min(6, len(ims)); rows = (len(ims) + cols - 1) // cols
        sheet = np.zeros((rows * 640, cols * 360, 3), np.uint8)
        for j, im in enumerate(ims): sheet[(j // cols) * 640:(j // cols + 1) * 640, (j % cols) * 360:(j % cols + 1) * 360] = im
        cv2.imwrite(out, sheet[:, :, ::-1], [cv2.IMWRITE_JPEG_QUALITY, 88])
    elif mode == 'video':
        out = sys.argv[2]
        t0 = float(sys.argv[3]) if len(sys.argv) > 3 else 0; t1 = float(sys.argv[4]) if len(sys.argv) > 4 else TOTAL
        f0, f1 = int(t0 * FPS), min(int(t1 * FPS), int(math.ceil(TOTAL * FPS)))
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', 'medium', '-crf', '10', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
        for fi in range(f0, f1):
            p.stdin.write(frame(fi / FPS).tobytes())
        p.stdin.close(); p.wait()
if __name__ == '__main__':
    main()
