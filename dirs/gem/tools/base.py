"""Base V2: mapa vectorial plano (crema y azul, como la referencia), dibujo 3D de láminas, caras de dibujo animado y globo terráqueo."""
import json, math, pickle, os, sys
from functools import lru_cache
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, '/home/claude/gem/tools'); import ee
W, H = 1920, 1080
D = '/home/claude/gem/data/'
G = pickle.load(open(D + 'geo.pkl', 'rb'))
DARK = (22, 30, 44); CREAM = (255, 250, 226); INK = (22, 30, 44); YEL = (255, 206, 40); WHITE = (255, 255, 255); RED = (222, 38, 64); GRN = (38, 166, 91)
def ease(u): u = min(1, max(0, u)); return u * u * u * (u * (u * 6 - 15) + 10)
def out3(u): u = min(1, max(0, u)); return 1 - (1 - u) ** 3
def back(u, c=1.7):
    u = min(1, max(0, u)); return 1 + (c + 1) * (u - 1) ** 3 + c * (u - 1) ** 2
@lru_cache(None)
def font(size, weight='Bold'): return ImageFont.truetype(D + 'Lilita.ttf', max(1, int(size)))
@lru_cache(None)
def flag(iso2, kind='4x3'):
    im = Image.open(D + f'flags/{iso2}_{kind}.png')
    if im.mode in ('RGBA', 'LA', 'P'):
        im = im.convert('RGBA'); bg = Image.new('RGBA', im.size, (255, 255, 255, 255)); bg.alpha_composite(im); im = bg
    return np.asarray(im.convert('RGB'))
def np4(im): return np.asarray(im.convert('RGBA'))
def rgba(wd, h): return Image.new('RGBA', (int(wd), int(h)), (0, 0, 0, 0))

# ------------------------------------------------------------------ láminas en 3D (posición subpíxel: nada tiembla)
def _put(img, o, x0, y0, al):
    """compone un recorte RGBA premultiplicado"""
    a = o[..., 3:].astype(np.uint16); s = o[..., :3].astype(np.uint16)
    if al < .996: k = int(al * 256); a = a * k >> 8; s = s * k >> 8
    r = img[y0:y0 + o.shape[0], x0:x0 + o.shape[1]]; r[:] = np.minimum(s + (r.astype(np.uint16) * (255 - a) + 127) // 255, 255).astype(np.uint8)
def premul(s): a = s[..., 3]; return cv2.merge([cv2.multiply(s[..., i], a, scale=1 / 255.) for i in range(3)] + [a])
def blit3(img, spr, x, y, sc=1.0, yaw=0.0, pitch=0.0, roll=0.0, al=1.0, dz=0.0, F=1700., ox=0., oy=0., sx=1.0):
    """dibuja un sprite RGBA como una lámina en el espacio. yaw/pitch/roll en grados; dz = desplazamiento por detrás; ox,oy = punto del plano respecto al centro"""
    if al <= .004 or sc <= .004: return
    IH, IW = img.shape[:2]; h, w = spr.shape[:2]; k = 1
    while sc * k * 2 < 1.15 and min(h, w) // (k * 2) > 6 and k < 8 and sc < .56: k *= 2
    if k > 1: spr = cv2.resize(spr, (w // k, h // k), interpolation=cv2.INTER_AREA); h, w = spr.shape[:2]
    s = sc * k; a, b, c = math.radians(yaw), math.radians(pitch), math.radians(-roll); ca, sa, cb, sb, cc, sn = math.cos(a), math.sin(a), math.cos(b), math.sin(b), math.cos(c), math.sin(c)
    Rz = np.array([[cc, -sn, 0], [sn, cc, 0], [0, 0, 1]]); Ry = np.array([[ca, 0, sa], [0, 1, 0], [-sa, 0, ca]]); Rx = np.array([[1, 0, 0], [0, cb, -sb], [0, sb, cb]]); R = Rx @ Ry @ Rz
    t = R @ np.array([ox * sc, oy * sc, dz * sc]) + np.array([0, 0, F]); M = np.array([[F, 0, 0], [0, F, 0], [0, 0, 1.]]) @ np.stack([R[:, 0] * s * sx, R[:, 1] * s, t], 1)
    M = np.array([[1, 0, x], [0, 1, y], [0, 0, 1.]]) @ M @ np.array([[1, 0, -w / 2], [0, 1, -h / 2], [0, 0, 1.]])
    q = M @ np.array([[0, w, w, 0], [0, 0, h, h], [1, 1, 1, 1.]]); q = q[:2] / q[2]
    X0, Y0, X1, Y1 = max(0, int(math.floor(q[0].min()))), max(0, int(math.floor(q[1].min()))), min(IW, int(math.ceil(q[0].max())) + 1), min(IH, int(math.ceil(q[1].max())) + 1)
    if X1 - X0 < 1 or Y1 - Y0 < 1: return
    M = np.array([[1, 0, -X0], [0, 1, -Y0], [0, 0, 1.]]) @ M; p = premul(spr)
    if yaw == 0 and pitch == 0: o = cv2.warpAffine(p, (M / M[2, 2])[:2], (X1 - X0, Y1 - Y0), flags=cv2.INTER_LINEAR)
    else: o = cv2.warpPerspective(p, M, (X1 - X0, Y1 - Y0), flags=cv2.INTER_LINEAR)
    _put(img, o, X0, Y0, al)
def over(dst, src, x, y, sc=1.0, roll=0.0, al=1.0):
    """compone un sprite sobre otro sprite RGBA (mismo plano)"""
    rgb = np.ascontiguousarray(dst[..., :3]); blit3(rgb, src, x, y, sc, 0, 0, roll, al); dst[..., :3] = rgb
def sil(spr, col=INK): o = np.empty_like(spr); o[..., :3] = col; o[..., 3] = spr[..., 3]; return o
def slab(img, spr, x, y, sc, yaw, pitch, roll, al=1., th=16, col=INK, **k):
    """lámina con grosor: canto oscuro + cara"""
    if (yaw or pitch) and al > .5:
        s = sil(spr, col)
        for d in ((th, th * .5) if abs(yaw) + abs(pitch) > 14 else (th,)): blit3(img, s, x, y, sc, yaw, pitch, roll, al, dz=d, **k)
    blit3(img, spr, x, y, sc, yaw, pitch, roll, al, **k)

# ------------------------------------------------------------------ mapa vectorial
def mbox(iso):
    g = G[iso]
    if iso in ('USA', 'FJI', 'KIR', 'RUS', 'FRA', 'NOR', 'NLD', 'CHL', 'ECU', 'ESP', 'PRT', 'AUS', 'NZL', 'ZAF'):
        big = max(g['simp'][8], key=lambda r: cv2.contourArea(r[0])); x, y = big[0][:, 0], big[0][:, 1]; return np.array([x.min(), y.min(), x.max(), y.max()])
    return g['mbox']
def tol_of(s):
    r = .5
    for t in (1, 2, 4, 8, 16, 32):
        if t <= .75 * s: r = t
    return r
def polys(iso, cam, CW=W, CH=H, tol=None):
    cx, cy, w = cam; s = w / W
    return [[((r - (cx, cy)) / s + (CW / 2, CH / 2)) for r in rings] for rings in G[iso]['simp'][tol or tol_of(s)]]
def i8(r): return (r * 8).round().astype(np.int32)
def visible(iso, cam, CW=W, CH=H, pad=60):
    cx, cy, w = cam; s = w / W; b = G[iso]['bbox']
    return not (b[2] < cx - (CW / 2 + pad) * s or b[0] > cx + (CW / 2 + pad) * s or b[3] < cy - (CH / 2 + pad) * s or b[1] > cy + (CH / 2 + pad) * s)
LAND = (241, 233, 208); COAST = (205, 184, 143); BORD = (219, 203, 166)
@lru_cache(2)
def _ocean(CW, CH):
    u = np.linspace(0, 1, CH)[:, None, None] ** .9; a = np.array((98, 190, 238)) * (1 - u) + np.array((52, 134, 206)) * u; return np.ascontiguousarray(np.broadcast_to(a.round().astype(np.uint8), (CH, CW, 3)).copy())
def ground(cam, CW, CH, t):
    img = _ocean(CW, CH).copy(); cx, cy, w = cam; s = w / W
    # olitas fijas al mapa; la rejilla cambia por octavas con el zoom
    k = math.log2(max(s, .01)); k0 = math.floor(k)
    for kk, al in ((k0, 1 - (k - k0)), (k0 + 1, k - k0)):
        if al < .06: continue
        g = 330 * 2 ** kk; x0, x1, y0, y1 = [int(math.floor(v / g)) for v in (cx - CW / 2 * s, cx + CW / 2 * s + g, cy - CH / 2 * s, cy + CH / 2 * s + g)]; L = []
        for j in range(y0, y1 + 1):
            for i in range(x0, x1 + 1):
                h = (i * 73856093 ^ j * 19349663 ^ int(kk + 20) * 83492791) & 0xffff; px = ((i + (h & 255) / 255) * g - cx) / s + CW / 2 + 8 * math.sin(t * .9 + h); py = ((j + (h >> 8) / 255) * g - cy) / s + CH / 2; u = np.linspace(0, 1, 13); L.append(i8(np.stack([px - 24 + 48 * u, py - 5 * np.abs(np.sin(u * 2 * math.pi))], 1)))
        c = np.array((150, 212, 246)) * al * .75 + np.array((74, 160, 222)) * (1 - al * .75); cv2.polylines(img, L, False, c.tolist(), 3, cv2.LINE_AA, 3)
    flat = [i8(r) for i in G if visible(i, cam, CW, CH) for p in polys(i, cam, CW, CH) for r in p]
    if not flat: return img
    z = min(1.6, max(.7, (6000 / w) ** .35)); cv2.polylines(img, flat, True, (112, 200, 243), int(26 * z), cv2.LINE_AA, 3); sh = [f + (0, int(48 * z)) for f in flat]
    cv2.fillPoly(img, sh, (44, 116, 186), cv2.LINE_AA, 3); cv2.polylines(img, flat, True, COAST, int(6 * z) | 1, cv2.LINE_AA, 3)
    for f in flat: cv2.fillPoly(img, [f], LAND, cv2.LINE_AA, 3)
    cv2.polylines(img, flat, True, BORD, 2 if w < 9000 else 1, cv2.LINE_AA, 3); return img
def blend(dst, src, m):
    x, y, ww, hh = cv2.boundingRect(m)
    if ww == 0: return
    s = np.s_[y:y + hh, x:x + ww]; a = m[s][..., None].astype(np.uint16); src = src[s] if isinstance(src, np.ndarray) else np.array(src, np.uint16); dst[s] = ((src.astype(np.uint16) * a + dst[s].astype(np.uint16) * (255 - a) + 127) // 255).astype(np.uint8)

# ------------------------------------------------------------------ caras (estilo de la referencia): ojos grandes, cejas, ojos felices
def _smooth(u): return ease(u)
def feliz(t, seed):
    """0 = ojos abiertos, 1 = ojos felices cerrados; cambia despacio y con ritmo propio de cada país"""
    P_ = 5.2; q = (t + seed * 1.37) % P_; return max(0., min(1., min((q - 3.4) / .16, (P_ - q) / .16)))
def gaze(t, seed): return (.62 * math.sin(t * .62 + seed * 2.1) + .2 * math.sin(t * .27 + seed), .32 * math.cos(t * .47 + seed * 1.3))
def face_spr(R, t, talk=0., seed=0., mood='ok', look=None):
    """cara a tamaño fijo R (radio del ojo); devuelve RGBA con el centro entre los ojos en el centro del sprite"""
    S = 3; n = int(R * 6.4); im = Image.new('RGBA', (n * S, n * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c = n * S / 2; r = R * S; lw = max(3, int(r * .17)); look = look or gaze(t, seed)
    hap = feliz(t, seed) if mood == 'ok' else 1. if mood == 'feliz' else 0.; bl = (t + seed * .77) % 4.3; lid = 1 - (1 - abs(bl - .11) / .11 if bl < .22 else 0) * (hap < .05)
    op = max(.0, (1 - hap)) * lid
    def poly(pts, wd, col=INK):
        d.line(pts, fill=col + (255,), width=int(wd), joint='curve')
        for p in (pts[0], pts[-1]): d.ellipse((p[0] - wd / 2, p[1] - wd / 2, p[0] + wd / 2, p[1] + wd / 2), fill=col + (255,))
    for sx in (-1, 1):
        ex = c + sx * r * 1.1
        if op > .12:
            ry = r * 1.06 * op; d.ellipse((ex - r - lw * .9, c - ry - lw * .9, ex + r + lw * .9, c + ry + lw * .9), fill=(255, 255, 255, 255)); d.ellipse((ex - r, c - ry, ex + r, c + ry), fill=(255, 255, 255, 255), outline=INK + (255,), width=lw)
            pr = r * (.34 if mood == 'shock' else .54); px = ex + look[0] * r * .36; py = c + look[1] * r * .34 * op; d.ellipse((px - pr, py - pr * op, px + pr, py + pr * op), fill=INK + (255,)); hr = pr * .36; hx, hy = px - pr * .32, py - pr * .36 * op; d.ellipse((hx - hr, hy - hr * op, hx + hr, hy + hr * op), fill=(255, 255, 255, 255))
            if mood == 'picaro': d.pieslice((ex - r - lw * .5, c - r * 1.1, ex + r + lw * .5, c + r * 1.1), 200, 340, fill=INK + (255,)) if False else None
        else:
            up = [(ex + r * .72 * math.cos(a), c + r * .25 - r * .62 * math.sin(a)) for a in np.linspace(.15, math.pi - .15, 13)] if hap > .5 else [(ex - r * .75, c), (ex + r * .75, c)]; poly(up, lw * 2.6, (255, 255, 255)); poly(up, lw * 1.35)
        if mood in ('shock', 'preocupado', 'enojo', 'picaro'):
            yb = c - r * (1.62 if mood == 'shock' else 1.32); tl = {'shock': 0, 'preocupado': -.24, 'enojo': .34, 'picaro': .12 if sx > 0 else -.1}[mood] * sx; q = [(ex + r * .75 * u, yb - tl * r * u - r * .16 * (1 - u * u)) for u in np.linspace(-1, 1, 9)]; poly(q, lw * 2.6, (255, 255, 255)); poly(q, lw * 1.5)
    my = c + r * 1.62; mw = r * .42
    if talk > .06 or mood == 'shock':
        o = r * (.14 + .62 * min(1, max(talk, .62 if mood == 'shock' else 0))); d.rounded_rectangle((c - mw - lw, my - o * .4 - lw, c + mw + lw, my + o + lw), r * .34, fill=(255, 255, 255, 255)); d.rounded_rectangle((c - mw, my - o * .4, c + mw, my + o), r * .3, fill=(120, 24, 40, 255), outline=INK + (255,), width=int(lw * .9)); d.ellipse((c - mw * .6, my + o * .3, c + mw * .6, my + o * .92), fill=(238, 96, 110, 255))
    else:
        s_ = -1 if mood in ('preocupado', 'enojo') else 1; q = [(c + mw * u + (r * .1 if mood == 'picaro' else 0) * u, my + s_ * r * .2 * (1 - u * u)) for u in np.linspace(-1, 1, 11)]; poly(q, lw * 2.4, (255, 255, 255)); poly(q, lw * 1.25)
    return np.asarray(im.resize((n, n), Image.BOX if S == 2 else Image.LANCZOS))
def paint_face(img, x, y, R, t, talk=0, seed=0, mood='ok', look=None, yaw=0., pitch=0., al=1.):
    if R < 3: return
    q = 14
    while q < R and q < 60: q = int(q * 1.4)
    blit3(img, face_spr(q, t, talk, seed, mood, look), x, y, R / q, yaw, pitch, 0, al)

# ------------------------------------------------------------------ globo terráqueo
@lru_cache(1)
def tierra(): return np.asarray(Image.open(D + 'globo.jpg').convert('RGB'))
@lru_cache(1)
def _sfera(n=1000):
    v = (np.arange(n) + .5) / n * 2 - 1; x, y = np.meshgrid(v, v); r2 = x * x + y * y; z = np.sqrt(np.clip(1 - r2, 0, 1)); return x.astype(np.float32), y.astype(np.float32), z.astype(np.float32), r2
def globo(img, cx, cy, R, lon, lat, al=1.0):
    """esfera con el mapa y las banderas, luz desde arriba a la izquierda"""
    if al <= .004: return
    IH, IW = img.shape[:2]; X0, Y0, X1, Y1 = max(0, int(cx - R - 2)), max(0, int(cy - R - 2)), min(IW, int(cx + R + 3)), min(IH, int(cy + R + 3))
    if X1 <= X0 or Y1 <= Y0: return
    st = 2 if R > 620 else 1; xs = (np.arange(X0, X1, st, dtype=np.float32) - cx) / R; ys = (np.arange(Y0, Y1, st, dtype=np.float32) - cy) / R; x, y = np.meshgrid(xs, ys); r2 = x * x + y * y; z = np.sqrt(np.maximum(1 - r2, 0)); la = math.radians(lat); cl, sl = math.cos(la), math.sin(la); Y = -y
    y2 = Y * cl + z * sl; z2 = z * cl - Y * sl; T = tierra(); th, tw = T.shape[:2]
    lo = cv2.phase(z2, x) - math.pi * 2 * 0; lo = np.where(lo > math.pi, lo - 2 * math.pi, lo) + math.radians(lon); ph = np.arcsin(np.clip(y2, -1, 1)); u = ((lo / (2 * math.pi) + .5) % 1.0) * tw - .5; v = (.5 - ph / math.pi) * th - .5
    o = cv2.remap(T, u.astype(np.float32), v.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    l = np.clip(-.42 * x + .5 * Y + .76 * z, 0, 1); f = .52 + .56 * l; sp = np.clip(-.36 * x + .46 * Y + .81 * z, 0, 1) ** 40 * 60; o = np.clip(o * f[..., None] + sp[..., None], 0, 255); rim = np.clip((r2 - .8) / .2, 0, 1)[..., None] * .35; o = o * (1 - rim) + np.array((150, 215, 255), np.float32) * rim
    a = np.clip((1 - np.sqrt(r2)) * R / st + .5, 0, 1); o = o.astype(np.uint8)
    if st > 1: o = cv2.resize(o, (X1 - X0, Y1 - Y0), interpolation=cv2.INTER_LINEAR); a = cv2.resize(a, (X1 - X0, Y1 - Y0))
    blend(img[Y0:Y1, X0:X1], o, (a * 255 * al).astype(np.uint8))
def sunburst(img, col, t, al=1.):
    """fondo de rayos que giran, del color del nivel"""
    c = np.array(col, float); a, b = (c * .86), (c * .9 + np.array((255, 255, 255)) * .1); lay = np.empty_like(img); lay[:] = a.astype(np.uint8); n = 16
    for i in range(n): q = t * .22 + i * 2 * math.pi / n; cv2.fillPoly(lay, [i8(np.array([(960, 540), (960 + 1500 * math.cos(q), 540 + 1500 * math.sin(q)), (960 + 1500 * math.cos(q + math.pi / n), 540 + 1500 * math.sin(q + math.pi / n))]))], b.tolist(), cv2.LINE_AA, 3)
    img[:] = lay if al >= .996 else cv2.addWeighted(lay, al, img, 1 - al, 0)
