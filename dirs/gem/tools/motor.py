"""Motor de «banderas gemelas»: mapa y caras del motor de ¿Qué Tiene? (qtlib) + objetos animados (banderas que ondean, fotos, chips, bolitas)."""
import types, sys, json, math, os, difflib, re
sys.path.insert(0, '/home/claude/gem/tools'); sys.path.insert(0, '/home/claude/qt/tools')
from qtlib import *
import countries_all as CA
P = '/home/claude/gem/'
NAME = {c[0]: c[1] for r in CA.REGIONS for c in r[1]}
ISO2 = {i: G[i]['iso2'] for i in NAME}
CATS = {'c': ('CLONES', (238, 82, 83)), 'e': ('ESPEJOS', (46, 134, 222)), 'h': ('HERMANAS', (38, 166, 91)), 'p': ('PARECIDAS', (255, 140, 26)), 'u': ('ÚNICAS', (155, 81, 224))}
WHITE = (255, 255, 255); RED = (222, 48, 48); GRN = (38, 166, 91)

# ------------------------------------------------------------------ tiempos
TL = json.load(open(P + 'out/timeline.json')); LN = {l['id']: l for l in TL['lines']}; TOTAL = TL['total']
VENV = np.load(P + 'out/vox_env.npy')
def vox(t): i = int(t * 1000); return float(VENV[i]) if 0 <= i < len(VENV) else 0.0
def norm(s): return s.lower().strip('¿?¡!.,:;…"\'')
def w(lid, pref, k=0, end=False):
    h = [x for x in LN[lid]['words'] if norm(x['w']).startswith(norm(pref))]
    if not h: raise SystemExit(f'palabra no encontrada: {lid} {pref}')
    x = h[min(k, len(h) - 1)]; return x['e'] if end else x['s']
def t0(l): return LN[l]['t0']
def t1(l): return LN[l]['t1']

# ------------------------------------------------------------------ mezcla rápida en recorte
def blit(img, spr, cx, cy, a=1.0):
    if a <= 0.004: return
    h, wd = spr.shape[:2]; x0, y0 = int(round(cx - wd / 2)), int(round(cy - h / 2))
    X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(W, x0 + wd), min(H, y0 + h)
    if X0 >= X1 or Y0 >= Y1: return
    s = spr[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]; r = img[Y0:Y1, X0:X1]
    al = s[..., 3].astype(np.uint16) * int(a * 256) >> 8; al = al[..., None]
    r[:] = ((s[..., :3].astype(np.uint16) * al + r.astype(np.uint16) * (255 - al) + 127) // 255).astype(np.uint8)
def xform(spr, sc=1.0, rot=0.0, flip=1.0):
    """escala, giro (grados, antihorario) y volteo horizontal (1 → -1, como una carta)"""
    h, wd = spr.shape[:2]; sx = sc * (flip if abs(flip) > 0.02 else 0.02); sy = sc
    if rot % 360 == 0 and flip > 0:
        nw, nh = max(1, int(round(wd * sx))), max(1, int(round(h * sy)))
        if (nw, nh) == (wd, h): return spr
        return cv2.resize(spr, (nw, nh), interpolation=cv2.INTER_AREA if sc < .7 else cv2.INTER_LINEAR)
    r = math.radians(rot); c, s = math.cos(r), math.sin(r)
    nw = int(abs(wd * sx * c) + abs(h * sy * s)) + 2; nh = int(abs(wd * sx * s) + abs(h * sy * c)) + 2
    A = np.array([[c * sx, s * sy, 0], [-s * sx, c * sy, 0]]); A[:, 2] = np.array([nw / 2, nh / 2]) - A[:, :2] @ np.array([wd / 2, h / 2])
    return cv2.warpAffine(spr, A, (nw, nh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
def np4(im): return np.asarray(im.convert('RGBA'))
def rgba(wd, h): return Image.new('RGBA', (int(wd), int(h)), (0, 0, 0, 0))

# ------------------------------------------------------------------ banderas
def _svg(path, wd=1200, h=900):
    import cairosvg, io
    return np.asarray(Image.open(io.BytesIO(cairosvg.svg2png(url=path, output_width=wd, output_height=h))).convert('RGB'))
@lru_cache(None)
def fl(key):
    """bandera RGB 1200×900: iso2 o una especial (tx, ro65, li36, siam...)"""
    p = P + f'data/banderas/{key}.png'
    if os.path.exists(p): return np.asarray(Image.open(p).convert('RGB'))
    return flag(key)
@lru_cache(64)
def fl_native(key, wd, h, bord, rad):
    a = cv2.resize(fl(key), (wd, h), interpolation=cv2.INTER_AREA); S2 = 2
    im = rgba(wd + 2 * bord, h + 2 * bord); m = Image.new('L', ((wd + 2 * bord) * S2, (h + 2 * bord) * S2), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, m.width - 1, m.height - 1), (rad + bord) * S2, fill=255); m = m.resize(im.size, Image.LANCZOS)
    im.paste((255, 255, 255), (0, 0, *im.size)); im.paste(Image.fromarray(a), (bord, bord)); im.putalpha(m)
    if key == 'np':   # Nepal: el blanco de fuera es transparente
        im = rgba(wd + 2 * bord, h + 2 * bord); q = Image.open(P + 'data/banderas/np_cut.png').resize((wd, h), Image.LANCZOS); im.alpha_composite(q, (bord, bord))
    return np.asarray(im)
@lru_cache(64)
def _grid(wd, h): return np.meshgrid(np.arange(wd, dtype=np.float32), np.arange(h, dtype=np.float32))
def flagspr(key, wd, t, ph=0.0, asp=0.75, wave=1.0, bord=None):
    wd = int(wd) // 2 * 2; h = int(wd * asp) // 2 * 2; b = max(2, int(wd * .013)) if bord is None else bord
    s = fl_native(key, wd, h, b, max(3, int(wd * .018)))
    A = wd * .017 * wave
    if A < .6: return s
    hh, ww = s.shape[:2]; pad = int(A * 1.6) + 2
    gx, gy = _grid(ww, hh + 2 * pad); u = gx[0] / ww; q = 2 * math.pi * (1.25 * u) - 3.0 * t + ph; env = .35 + .65 * u
    dy = A * env * np.sin(q); o = cv2.remap(s, gx, gy - pad - dy[None], cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    sh = (1 + .13 * wave * env * np.cos(q))[None, :, None].astype(np.float32)
    o = o.astype(np.float32); o[..., :3] = np.minimum(o[..., :3] * sh, 255); return o.astype(np.uint8)

# ------------------------------------------------------------------ rótulos en caché
_SIM = lru_cache(None)(lambda size: ImageFont.truetype(P + 'data/DejaVuSans-Bold.ttf', size))
def fnt(s, size): return _SIM(size) if any(c in '≈↔' for c in s) else font(size)
def _pill(s, size, fg, bg, padx, pady, rad, outline, ow, wt='Bold'):
    f = font(size, wt); tw = f.getlength(s); hh = size * 1.16 + 2 * pady; im = rgba(tw + 2 * padx + 8, hh + 14); d = ImageDraw.Draw(im); x1, y1 = tw + 2 * padx + 2, hh + 2
    d.rounded_rectangle((4, 9, x1 + 2, y1 + 7), rad, fill=(0, 0, 0, 90)); d.rounded_rectangle((2, 2, x1, y1), rad, fill=bg + (255,), outline=(outline + (255,)) if outline else None, width=ow)
    d.text((padx + 2, 2 + hh / 2), s, font=f, fill=fg, anchor='lm'); return np.asarray(im)
@lru_cache(512)
def pill(s, size=30, fg=INK, bg=YEL, outline=WHITE, ow=3): return _pill(s, size, fg, bg, size * .75, size * .3, int(size * .6), outline, ow)
@lru_cache(512)
def text(s, size, fg=WHITE, sw=0, sc=(14, 18, 26)):
    f = fnt(s, size); tw = f.getlength(s); im = rgba(tw + 2 * sw + 12, size * 1.5 + 2 * sw); d = ImageDraw.Draw(im)
    d.text((im.width / 2, im.height / 2), s, font=f, fill=fg, anchor='mm', stroke_width=sw, stroke_fill=sc); return np.asarray(im)
@lru_cache(64)
def photo(key, wd, h, cap):
    im = Image.open(P + f'fotos/{key}.jpg').convert('RGB'); r = max(wd / im.width, h / im.height); im = im.resize((int(im.width * r + 1), int(im.height * r + 1)), Image.LANCZOS)
    fy = FOCO.get(key, .5); x = (im.width - wd) // 2; y = int((im.height - h) * fy); im = im.crop((x, y, x + wd, y + h))
    b = 12; bb = 54 if cap else 12; o = rgba(wd + 2 * b + 14, h + b + bb + 16); d = ImageDraw.Draw(o)
    d.rounded_rectangle((8, 10, wd + 2 * b + 8, h + b + bb + 10), 14, fill=(0, 0, 0, 95)); d.rounded_rectangle((0, 0, wd + 2 * b, h + b + bb), 14, fill=(255, 253, 247, 255)); o.paste(im, (b, b))
    if cap:
        fs = 30
        while font(fs).getlength(cap) > wd - 10: fs -= 1
        d.text((b + wd / 2, h + b + bb / 2 - 1), cap, font=font(fs), fill=INK, anchor='mm')
    return np.asarray(o)
FOCO = {}
@lru_cache(None)
def ballspr(iso2, R): return np4(countryball(iso2, R))

# ------------------------------------------------------------------ objetos
OBJ = []
class O:
    def __init__(s, kind, a, b, x, y, moves=(), z=5, out='pop', **p):
        s.kind, s.a, s.b, s.p, s.z, s.out = kind, a, b, p, z, out
        s.base = dict(x=x, y=y, sc=p.pop('sc', 1.0), rot=p.pop('rot', 0.0), flip=p.pop('flip', 1.0), al=p.pop('al', 1.0), asp=p.get('asp', .75)); s.moves = sorted(moves, key=lambda m: m[0]); s.ph = (a * 1.7) % 6.28; OBJ.append(s)
    def mv(s, t, d, **k): s.moves.append((t, d, k)); s.moves.sort(key=lambda m: m[0]); return s
    def st(s, t):
        q = dict(s.base)
        for tt, d, k in s.moves:
            if t <= tt: continue
            e = ease((t - tt) / d) if d > 0 else 1
            for n, v in k.items():
                q[n] = q[n] + (v - q[n]) * e
        return q
    def draw(s, img, t, cam):
        if not (s.a - .02 <= t < s.b + .3): return
        tl0 = max(0, t - s.a); ap = back(tl0 / .38); ou = ease((t - s.b) / .28); q = s.st(t); al = q['al'] * (1 - ou) * min(1, max(0, (t - s.a) / .1 + .1)); sc = q['sc'] * max(.02, ap) * (1 - .25 * ou)
        x, y = q['x'], q['y']; k = s.kind; p = s.p; tl = tl0
        if s.out == 'up': y -= 500 * ou * ou
        bob = p.get('bob', 6); y += bob * math.sin(tl * 1.9 + s.ph); rot = q['rot'] + p.get('sway', 0) * math.sin(tl * 1.5 + s.ph)
        if 'geo' in p:
            gx, gy = to_scr(*p['geo'], cam); x += gx; y += gy
        if k == 'flag':
            wd = p['w']; key = p['key']
            for tt, kk in p.get('swap', ()):
                if t >= tt: key = kk
            sp = flagspr(key, wd, t, s.ph, q['asp'], p.get('wave', 1.0))
            if 'glow' in p and p['glow'][0] <= t < p['glow'][1]:
                g = .5 + .5 * math.sin((t - p['glow'][0]) * 9); gb = glowbox(int(sp.shape[1] * sc), int(sp.shape[0] * sc), p.get('gcol', YEL)); blit(img, gb, x, y, al * (.5 + .5 * g))
            if key != 'np': shd = shadow_of(sp.shape[1], sp.shape[0]); blit(img, xform(shd, sc, rot, abs(q['flip'])), x + 8 * sc, y + 14 * sc, al * .8)
            blit(img, xform(sp, sc, rot, q['flip']), x, y, al)
            if p.get('face') and abs(q['flip']) > .5:
                paint_face(img, x, y + (.02 * wd) * sc, wd * .085 * sc, t, 0, s.ph, p.get('mood', 'ok'))
            nm = p.get('name')
            if nm and t > p.get('tn', s.a) :
                n_ = pill(nm, p.get('ns', 34), WHITE, DARK, WHITE, 3); blit(img, xform(n_, max(.05, back((t - p.get('tn', s.a)) / .3)) * min(1, sc * 1.05)), x, y + (wd * q['asp'] / 2 + p.get('ny', 38)) * sc, al)
        elif k in ('pill', 'text', 'img'):
            sp = p['spr']; f = 1 + (.03 * math.sin(tl * 5) if p.get('pulse') else 0); blit(img, xform(sp, sc * f, rot, q['flip']), x, y, al)
        elif k == 'photo':
            zoom = 1 + .012 * tl; blit(img, xform(photo(p['key'], p['w'], p['h'], p.get('cap')), sc * zoom, rot + p.get('tilt', -3) + .8 * math.sin(tl * 1.3)), x, y, al)
        elif k == 'fn': p['f'](img, t, tl, x, y, sc, al, cam)
@lru_cache(64)
def shadow_of(wd, h):
    m = np.zeros((h + 40, wd + 40, 4), np.uint8); cv2.rectangle(m, (24, 24), (wd + 16, h + 16), (0, 0, 0, 120), -1)
    a = cv2.resize(m[..., 3], None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA); a = cv2.GaussianBlur(a, (0, 0), 3); m[..., 3] = cv2.resize(a, (wd + 40, h + 40)); return m
@lru_cache(64)
def glowbox(wd, h, col):
    m = np.zeros((h + 80, wd + 80, 4), np.uint8); m[..., :3] = col; a = np.zeros((h + 80, wd + 80), np.uint8); cv2.rectangle(a, (28, 28), (wd + 52, h + 52), 255, -1)
    m[..., 3] = cv2.resize(cv2.GaussianBlur(cv2.resize(a, None, fx=.25, fy=.25), (0, 0), 3), (wd + 80, h + 80)); return m
def paint_face(img, x, y, R, t, talk=0, seed=0, mood='ok', look=None):
    R = max(3, R); look = look or (.6 * math.sin(t * .9 + seed), .35 * math.cos(t * .7 + seed)); pw = int(R * 8); ph = int(R * 7); lay = rgba(pw, ph)
    face(lay, pw / 2, ph * .4, R, t, talk, look, seed, mood); blit(img, np.asarray(lay), x, y + ph * .1)

# atajos
def Fl(key, a, b, x, y, wd=480, name=None, **k): return O('flag', a, b, x, y, key=key, w=wd, name=name, **k)
def Pi(s, a, b, x, y, size=34, fg=INK, bg=YEL, **k): return O('pill', a, b, x, y, spr=pill(s, size, fg, bg), z=k.pop('z', 8), bob=k.pop('bob', 3), **k)
def Tx(s, a, b, x, y, size=90, fg=WHITE, sw=9, **k): return O('text', a, b, x, y, spr=text(s, size, fg, sw), z=k.pop('z', 8), **k)
def Ph(key, a, b, x, y, wd=460, h=320, cap=None, tilt=-3, **k):
    if not os.path.exists(P + f'fotos/{key}.jpg'): return Pi(cap, a, b, x, y, 46 if wd > 400 else 36)   # sin foto: rótulo
    return O('photo', a, b, x, y, key=key, w=wd, h=h, cap=cap, tilt=tilt, z=k.pop('z', 6), **k)
def fija(f):
    """congela las variables globales de la escena (los nombres t, a, b... se reutilizan más abajo)"""
    return types.FunctionType(f.__code__, dict(f.__globals__), f.__name__, f.__defaults__, f.__closure__)
def Fn(f, a, b, x=0, y=0, z=7, **k): f = fija(f); return O('fn', a, b, x, y, f=f, z=z, bob=k.pop('bob', 0), **k)
def Ball(iso, a, b, x, y, R=105, line=None, say=None, mood='ok'):
    """bolita grande con cara, boca con la voz y bocadillo que se escribe palabra a palabra"""
    def f(img, t, tl, x, y, sc, al, cam):
        tk = min(1, vox(t) * 7) if line and t0(line) <= t <= t1(line) + .1 else 0; hop = abs(math.sin(tl * 6)) * 12 * (1 if tk else .25)
        blit(img, xform(ballspr(ISO2[iso], R), sc, 4 * math.sin(tl * 5)), x, y - hop, al)
        if al > .5: paint_face(img, x, y - hop, R * .27 * sc, t, tk, R, mood, (-.5 if x > W / 2 else .5, -.1))
        if line and t > t0(line) - .1 and al > .5:
            ws = LN[line]['words']; n = sum(t >= q['s'] - .05 for q in ws)
            if n: blit(img, xform(bubble_spr(' '.join(q['w'] for q in ws), n), max(.05, back((t - t0(line)) / .25))), x, y - R - 78, al)
    return Fn(f, a, b, x, y, z=9)
@lru_cache(128)
def bubble_spr(full, n):
    f = font(42); wd = f.getlength(full) + 56; im = rgba(wd + 8, 112); d = ImageDraw.Draw(im)
    d.rounded_rectangle((4, 9, wd + 4, 85), 24, fill=(0, 0, 0, 80)); d.polygon([(wd / 2 - 18, 72), (wd / 2 + 18, 72), (wd / 2, 108)], fill=WHITE, outline=INK); d.rounded_rectangle((2, 2, wd, 78), 24, fill=WHITE, outline=(20, 20, 24), width=4)
    d.polygon([(wd / 2 - 14, 70), (wd / 2 + 14, 70), (wd / 2, 100)], fill=WHITE); d.text((29, 40), ' '.join(full.split()[:n]), font=f, fill=INK, anchor='lm'); return np.asarray(im)

# ------------------------------------------------------------------ mapa: países activos y contados (en recortes, uint8)
def cbox(iso, cam):
    b = mbox(iso); x0, y0 = to_scr(b[0], b[1], cam); x1, y1 = to_scr(b[2], b[3], cam); return x0, y0, x1, y1
def _roi(polys, pad):
    al = np.concatenate([r for p in polys for r in p]) / 8; x0, y0 = al.min(0) - pad; x1, y1 = al.max(0) + pad
    return max(0, int(x0)), max(0, int(y0)), min(W, int(x1) + 1), min(H, int(y1) + 1)
def fill_done(img, groups, cam):
    """groups: [(color, alfa, [isos])]"""
    edge = np.zeros((H, W), np.uint8); any_ = False
    for col, al, isos in groups:
        flat = [r for i in isos if on_screen(i, cam, 20) for p in poly_screen(i, cam) for r in p]
        if not flat: continue
        any_ = True; m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, flat, int(255 * al), lineType=cv2.LINE_AA, shift=3); cv2.polylines(edge, flat, True, 190, 1, cv2.LINE_AA, 3)
        lay = np.empty_like(img); lay[:] = col; blend(img, lay, m)
    if any_: lay = np.full_like(img, 255); blend(img, lay, edge)
def blend(dst, src, m):
    x, y, ww, hh = cv2.boundingRect(m)
    if ww == 0: return
    s = np.s_[y:y + hh, x:x + ww]; a = m[s][..., None].astype(np.uint16); dst[s] = ((src[s].astype(np.uint16) * a + dst[s].astype(np.uint16) * (255 - a) + 127) // 255).astype(np.uint8)
def active(img, iso, cam, al, t, talk=0, label=True, key=None, mood='ok', al2=None):
    if al <= .01 or not on_screen(iso, cam, 60): return
    x0, y0, x1, y1 = cbox(iso, cam); big = max(x1 - x0, y1 - y0); lx, ly = to_scr(*G[iso]['label'], cam); R = 14
    if big >= 26:
        polys = poly_screen(iso, cam)
        if polys:
            m = mask_of(polys); X0, Y0, X1, Y1 = _roi(polys, 24)
            if X1 > X0 and Y1 > Y0:
                f = fl(key or ISO2[iso]); fh, fw = f.shape[:2]; sx = max(x1 - x0, 8) * 1.04 / fw; sy = max(y1 - y0, 8) * 1.04 / fh; sy = min(max(sy, sx / 2.6), sx * 2.6)
                A = np.array([[sx, 0, (x0 + x1) / 2 - fw / 2 * sx - X0], [0, sy, (y0 + y1) / 2 - fh / 2 * sy - Y0]]); src = f
                if sx < .5: r = max(.1, sx); src = cv2.resize(f, None, fx=r, fy=r, interpolation=cv2.INTER_AREA); A[0, 0] = sx * fw / src.shape[1]; A[1, 1] = sy * fh / src.shape[0]
                q = cv2.warpAffine(src, A, (X1 - X0, Y1 - Y0), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
                reg = img[Y0:Y1, X0:X1]; lum = cv2.cvtColor(reg, cv2.COLOR_RGB2GRAY).astype(np.float32)
                q = np.clip(q * np.clip(.84 + .32 * lum / 255, .6, 1.25)[..., None], 0, 255).astype(np.uint8)
                mm = (m[Y0:Y1, X0:X1].astype(np.uint16) * int(al * 256) >> 8).astype(np.uint8); blend(reg, q, mm)
                flat = [((r / 8 - (X0, Y0)) * 8).round().astype(np.int32) for p in polys for r in p]
                for th, col, aa in ((7, (14, 18, 26), .75), (3, WHITE, 1.0)):
                    e = np.zeros(reg.shape[:2], np.uint8); cv2.polylines(e, flat, True, int(255 * aa * al), th, cv2.LINE_AA, 3); lay = np.empty_like(reg); lay[:] = col; blend(reg, lay, e)
        R = min(46, max(14, .09 * min(x1 - x0, y1 - y0)))
        if al > .4 and 0 < lx < W and 0 < ly < H: paint_face(img, lx, ly, R * al, t, talk, lx % 3, mood)
    if big < 90 and al > .3:
        pr = 20 + 10 * (t * 1.2 % 1); cv2.circle(img, (int(lx), int(ly)), int(pr), WHITE, 3, cv2.LINE_AA)
        if big < 26 or big < 60: blit(img, xform(ballspr(key if key and len(key) == 2 else ISO2[iso], 46), al), lx, ly - 92, al); cv2.line(img, (int(lx), int(ly - 44)), (int(lx), int(ly - pr)), WHITE, 3, cv2.LINE_AA); paint_face(img, lx, ly - 92, 13, t, talk, 1, mood)
        top = ly - 160
    else: top = min(ly - R * 3.0, max(y0 + 6, ly - R * 6))
    if label:
        n = pill(NAME[iso].upper(), 26 if big < 400 else 30, WHITE, DARK, WHITE, 2); blit(img, xform(n, max(.05, back(al))), lx, max(130, top), al)

def bez(p0, p1, bend=.25):
    mx, my = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2; dx, dy = p1[0] - p0[0], p1[1] - p0[1]; nx, ny = -dy, dx
    if ny > 0: nx, ny = -nx, -ny
    c = (mx + nx * bend, my + ny * bend); return lambda u: ((1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * c[0] + u * u * p1[0], (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * c[1] + u * u * p1[1])
def arc(img, p0, p1, u, t, col=YEL, th=7, bend=.25, dash=True):
    if u <= .01: return
    B = bez(p0, p1, bend); pts = np.array([B(u * i / 50) for i in range(51)]); ip = (pts * 8).round().astype(np.int32)
    cv2.polylines(img, [ip], False, (14, 18, 26), th + 6, cv2.LINE_AA, 3)
    if dash:
        L_ = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(pts, axis=0).T))]); off = t * 90 % 44
        for s in np.arange(-44 + off, L_[-1], 44):
            a, b = max(0, s), min(L_[-1], s + 27)
            if b > a: q = np.stack([np.interp(np.linspace(a, b, 5), L_, pts[:, j]) for j in (0, 1)], 1); cv2.polylines(img, [(q * 8).round().astype(np.int32)], False, col, th, cv2.LINE_AA, 3)
    else: cv2.polylines(img, [ip], False, col, th, cv2.LINE_AA, 3)
    if u > .9:
        a = math.atan2(*(pts[-1] - pts[-4])[::-1]); q = [pts[-1] + 10 * np.array([math.cos(a), math.sin(a)])] + [pts[-1] - 26 * np.array([math.cos(a + d), math.sin(a + d)]) for d in (.5, -.5)]
        cv2.fillPoly(img, [(np.array(q) * 8).round().astype(np.int32)], (14, 18, 26), cv2.LINE_AA, 3); q = [pts[-1] + 3 * np.array([math.cos(a), math.sin(a)])] + [pts[-1] - 19 * np.array([math.cos(a + d), math.sin(a + d)]) for d in (.47, -.47)]; cv2.fillPoly(img, [(np.array(q) * 8).round().astype(np.int32)], col, cv2.LINE_AA, 3)
_SP = [YEL, WHITE, (255, 120, 60), (90, 200, 255), (120, 230, 120)]
def sparkle(img, x, y, tl, rad=180, n=14):
    if not 0 <= tl < .8: return
    u = ease(tl / .8); a = 1 - ease((tl - .35) / .45)
    for i in range(n):
        an = i * 6.283 / n + .3 * (i % 3); r = rad * (.5 + .6 * u) * (1 + .25 * (i % 2)); z = (15 if i % 2 else 10) * a
        if z < 1.5: continue
        cx, cy = x + math.cos(an) * r, y + math.sin(an) * r * .85; q = [(cx + math.cos(an + k * .785) * z * (1.5 if k % 2 == 0 else .5), cy + math.sin(an + k * .785) * z * (1.5 if k % 2 == 0 else .5)) for k in range(8)]
        cv2.fillPoly(img, [(np.array(q) * 8).round().astype(np.int32)], _SP[i % 5], cv2.LINE_AA, 3)

# ------------------------------------------------------------------ cámara (la de la skill, con deriva suave)
WMAX = min(ee.W, ee.H * W / H) * .985
SEG = []
def cam_to(t, v, d=1.15, push=.010): SEG.append([t, d, v, push])
def V(isos, k=1.5, minw=1500., up=0., dx=0.):
    """encuadre de uno o varios países; up/dx mueven el centro (en px de pantalla)"""
    if isinstance(isos, str): isos = [isos]
    bs = np.array([mbox(i) for i in isos]); x0, y0 = bs[:, :2].min(0); x1, y1 = bs[:, 2:].max(0); wd = min(WMAX, max((x1 - x0) * k, (y1 - y0) * k * 16 / 9, minw)); s = wd / W
    return ((x0 + x1) / 2 + dx * s, (y0 + y1) / 2 + up * s, wd)
def LL(lon, lat, wd=3000., up=0.): x, y = ee.to_px(lon, lat); return (float(x), float(y) + up * wd / W, wd)
WORLD = (10250., 4500., 15200.)
def _hold(k, t):
    a, d, g, pu = SEG[k]
    if t >= a + d or k == 0: return (g[0], g[1], g[2] * (1 - pu * min(max(0, t - a - (d if k else 0)), 20)))
    return _raw(t - 1e-6)
def _raw(t):
    st = _hold(0, t)
    for k in range(1, len(SEG)):
        a, d, g, pu = SEG[k]
        if t < a: break
        u = (t - a) / d
        if u >= 1: st = _hold(k, t); continue
        pv = _hold(k - 1, a) if a >= SEG[k - 1][0] + SEG[k - 1][1] or k == 1 else SEG[k - 1][2]
        e = ease(u); ds = math.hypot(g[0] - pv[0], g[1] - pv[1]); bu = .5 * math.log1p(ds / (.5 * (g[2] + pv[2])))
        lw = math.log(pv[2]) + (math.log(g[2]) - math.log(pv[2])) * e + bu * math.sin(math.pi * e); st = (pv[0] + (g[0] - pv[0]) * e, pv[1] + (g[1] - pv[1]) * e, math.exp(lw))
    return st
def _cl(x, y, wd): wd = min(wd, WMAX); h = wd * H / W; return min(max(x, wd / 2), ee.W - wd / 2), min(max(y, h / 2), ee.H - h / 2), wd
CAM = None
def build_cam():
    global CAM
    SEG.sort(key=lambda s: s[0])
    for k in range(1, len(SEG)):   # viajes más largos = más tiempo; nunca se pisa el siguiente
        pv, g = SEG[k - 1][2], SEG[k][2]; ds = math.hypot(g[0] - pv[0], g[1] - pv[1]) / min(g[2], pv[2]) + abs(math.log(g[2] / pv[2])); nd = max(SEG[k][1], .85 + .42 * math.log1p(ds)); SEG[k][0] -= (nd - SEG[k][1]) * .5; SEG[k][1] = nd
    for k in range(1, len(SEG) - 1): SEG[k][1] = max(.45, min(SEG[k][1], SEG[k + 1][0] - SEG[k][0]))
    n = int(TOTAL * 60) + 120; raw = np.array([_cl(*_raw(i / 60)) for i in range(n)]); raw[:, 2] = np.log(raw[:, 2]); tt = np.arange(n) / 60
    r = 26; ker = np.exp(-.5 * (np.arange(-r, r + 1) / 9.) ** 2); ker /= ker.sum(); sm = np.stack([np.convolve(np.pad(raw[:, j], r, mode='edge'), ker, 'valid') for j in range(3)], 1); wd = np.exp(sm[:, 2])
    sm[:, 0] += wd * (.018 * np.sin(tt * .55) + .006 * np.sin(tt * 1.3)); sm[:, 1] += wd * (.012 * np.cos(tt * .47) + .004 * np.sin(tt * 1.1)); CAM = np.array([_cl(a, b, math.exp(c)) for a, b, c in sm])
def cam_at(t):
    f = min(max(t * 60, 0), len(CAM) - 1.001); i = int(f); return tuple(CAM[i] + (CAM[i + 1] - CAM[i]) * (f - i))
