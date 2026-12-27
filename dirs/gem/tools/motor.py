"""Motor V2 de «banderas gemelas»: objetos animados en 3D (banderas, países recortados, fotos, rótulos, bolitas), cámara y mapa inclinado."""
import types, difflib, re
from base import *
import countries_all as CA
P = '/home/claude/gem/'
NAME = {c[0]: c[1] for r in CA.REGIONS for c in r[1]}
ISO2 = {i: G[i]['iso2'] for i in NAME}
CATS = {'p': ('SE PARECEN', (255, 140, 26)), 'h': ('HERMANAS', (38, 176, 98)), 'e': ('ESPEJO', (56, 128, 232)), 'c': ('CLONES', (232, 58, 84)), 'u': ('ÚNICAS', (150, 84, 224))}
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
    im.paste((255, 255, 255), (0, 0, *im.size)); ImageDraw.Draw(im).rounded_rectangle((0, 0, im.width - 1, im.height - 1), rad + bord, outline=INK, width=max(1, bord // 3)); im.paste(Image.fromarray(a), (bord, bord)); im.putalpha(m)
    if key == 'np':   # Nepal: el blanco de fuera es transparente
        im = rgba(wd + 2 * bord, h + 2 * bord); q = Image.open(P + 'data/banderas/np_cut.png').resize((wd, h), Image.LANCZOS); im.alpha_composite(q, (bord, bord))
    return np.asarray(im)
@lru_cache(64)
def _grid(wd, h): return np.meshgrid(np.arange(wd, dtype=np.float32), np.arange(h, dtype=np.float32))
def flagspr(key, wd, t, ph=0.0, asp=0.75, wave=1.0, bord=None):
    wd = int(wd) // 2 * 2; h = int(wd * asp) // 2 * 2; b = max(3, int(wd * .017)) if bord is None else bord
    s = fl_native(key, wd, h, b, max(3, int(wd * .018)))
    A = wd * .017 * wave
    if A < .6: return s
    hh, ww = s.shape[:2]; pad = int(A * 1.6) + 2
    gx, gy = _grid(ww, hh + 2 * pad); u = gx[0] / ww; q = 2 * math.pi * (1.25 * u) - 3.0 * t + ph; env = .35 + .65 * u
    dy = A * env * np.sin(q); o = cv2.remap(s, gx, gy - pad - dy[None], cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    sh = (1 + .13 * wave * env * np.cos(q))[None, :, None].astype(np.float32)
    o = o.astype(np.float32); o[..., :3] = np.minimum(o[..., :3] * sh, 255); return o.astype(np.uint8)


def blit(img, spr, cx, cy, a=1.0): blit3(img, spr, cx, cy, al=a)
# ------------------------------------------------------------------ rótulos en caché
_SIM = lru_cache(None)(lambda size: ImageFont.truetype(D + 'DejaVuSans-Bold.ttf', size))
def fnt(s, size): return _SIM(size) if any(c in '≈↔' for c in s) else font(size)
@lru_cache(512)
def pill(s, size=30, fg=INK, bg=YEL, outline=INK, ow=4):
    """tarjeta de la referencia: esquinas redondeadas, borde de tinta y sombra dura"""
    outline = INK if bg != DARK else WHITE; f = font(size); tw = f.getlength(s); padx, hh = size * .55, size * 1.5; im = rgba(tw + 2 * padx + 12, hh + 16); d = ImageDraw.Draw(im); x1, y1 = tw + 2 * padx + 4, hh + 4; rad = int(size * .36)
    d.rounded_rectangle((7, 11, x1 + 4, y1 + 8), rad, fill=(14, 22, 40, 110)); d.rounded_rectangle((3, 3, x1, y1), rad, fill=bg + (255,), outline=outline + (255,), width=ow); d.text((padx + 4, 3 + hh / 2), s, font=f, fill=fg, anchor='lm'); return np.asarray(im)
@lru_cache(512)
def text(s, size, fg=WHITE, sw=0, sc=INK):
    """título: relleno con degradado, contorno grueso de tinta y sombra"""
    f = fnt(s, size); sw = max(sw, int(size * .105)) if sw else 0; tw = f.getlength(s); im = rgba(tw + 2 * sw + 20, size * 1.45 + 2 * sw + 10); d = ImageDraw.Draw(im); c = (im.width / 2, im.height / 2 - 3)
    if sw: d.text((c[0] + 2, c[1] + size * .07), s, font=f, fill=INK, anchor='mm', stroke_width=sw, stroke_fill=INK); d.text(c, s, font=f, fill=INK, anchor='mm', stroke_width=sw, stroke_fill=INK)
    m = Image.new('L', im.size, 0); ImageDraw.Draw(m).text(c, s, font=f, fill=255, anchor='mm'); a, b = ((255, 222, 84), (250, 158, 28)) if fg == YEL else ((255, 255, 255), (214, 226, 244)) if fg == WHITE else (fg, fg)
    u = np.clip((np.arange(im.height) - c[1] + size * .38) / (size * .76), 0, 1)[:, None, None]; g = np.broadcast_to(np.array(a) * (1 - u) + np.array(b) * u, (im.height, im.width, 3)).astype(np.uint8); im.paste(Image.fromarray(g), (0, 0), m); return np.asarray(im)
@lru_cache(64)
def photo(key, wd, h, cap):
    im = Image.open(P + f'fotos/{key}.jpg').convert('RGB'); r = max(wd / im.width, h / im.height); im = im.resize((int(im.width * r + 1), int(im.height * r + 1)), Image.LANCZOS)
    fy = FOCO.get(key, .5); x = (im.width - wd) // 2; y = int((im.height - h) * fy); im = im.crop((x, y, x + wd, y + h)); b = 14; bb = 60 if cap else 14; o = rgba(wd + 2 * b + 14, h + b + bb + 16); d = ImageDraw.Draw(o)
    d.rounded_rectangle((8, 12, wd + 2 * b + 8, h + b + bb + 12), 16, fill=(14, 22, 40, 110)); d.rounded_rectangle((0, 0, wd + 2 * b, h + b + bb), 16, fill=(255, 255, 255, 255), outline=INK, width=5); o.paste(im, (b, b))
    if cap:
        fs = 36
        while font(fs).getlength(cap) > wd - 10: fs -= 1
        d.text((b + wd / 2, h + b + bb / 2 - 1), cap, font=font(fs), fill=INK, anchor='mm')
    return np.asarray(o)
FOCO = {}
@lru_cache(64)
def ballspr(iso2, R):
    S = 3; r = R * S; o = 8 * S; im = rgba(2 * r + 2 * o, 2 * r + 2 * o); a = flag(iso2, '1x1') if os.path.exists(D + f'flags/{iso2}_1x1.png') else fl(iso2)[:, 150:1050]; f = Image.fromarray(a).resize((2 * r, 2 * r), Image.LANCZOS).convert('RGBA'); m = Image.new('L', f.size, 0); ImageDraw.Draw(m).ellipse((0, 0, 2 * r - 1, 2 * r - 1), fill=255)
    y, x = np.mgrid[-1:1:2 * r * 1j, -1:1:2 * r * 1j]; z = np.sqrt(np.clip(1 - x * x - y * y, 0, 1)); l = np.clip(.62 + .45 * (-.4 * x - .5 * y + .76 * z), .5, 1.06)[..., None]; hi = (np.clip(-.36 * x - .5 * y + .79 * z, 0, 1) ** 26 * 90)[..., None]
    f = Image.fromarray(np.clip(np.asarray(f)[..., :3] * l + hi, 0, 255).astype(np.uint8)).convert('RGBA'); f.putalpha(m); d = ImageDraw.Draw(im); d.ellipse((o - 7 * S, o - 7 * S, o + 2 * r + 7 * S, o + 2 * r + 7 * S), fill=(255, 255, 255, 255)); im.alpha_composite(f, (o, o)); d.ellipse((o - S, o - S, o + 2 * r + S, o + 2 * r + S), outline=INK + (255,), width=4 * S); return np.asarray(im.resize((im.width // S, im.height // S), Image.LANCZOS))

# ------------------------------------------------------------------ país recortado (pegatina con su bandera)
ESPECIAL = ('USA', 'FJI', 'KIR', 'RUS', 'FRA', 'NOR', 'NLD', 'CHL', 'ECU', 'ESP', 'PRT')
@lru_cache(None)
def caja_de(iso):
    """caja del país entero sin islas remotas (para recortarlo)"""
    if iso in ESPECIAL: return mbox(iso)
    ps = [p[0] for p in G[iso]['simp'][1]]; ar = [cv2.contourArea(p.astype(np.float32)) for p in ps]; q = np.concatenate([p for p, a in zip(ps, ar) if a > .02 * max(ar)]); return np.array([*q.min(0), *q.max(0)])
@lru_cache(96)
def cutspr(iso, size, key=None):
    """devuelve (sprite RGBA, centro de la cara relativo al centro, radio del ojo)"""
    ps = G[iso]['simp'][.5 if size > 500 else 1]; big = max(ps, key=lambda p: cv2.contourArea(p[0].astype(np.float32)))[0]; b = caja_de(iso); x0, y0, x1, y1 = [float(v) for v in b]; k = size / max(x1 - x0, y1 - y0); pad = 22; w, h = int((x1 - x0) * k) + 2 * pad, int((y1 - y0) * k) + 2 * pad; S = 2
    F = [((r - (x0, y0)) * k + pad) * S for p in ps for r in p]; F = [i8(r) for r in F if r[:, 0].max() > 0 and r[:, 1].max() > 0 and r[:, 0].min() < w * S and r[:, 1].min() < h * S]; m = np.zeros((h * S, w * S), np.uint8); cv2.fillPoly(m, F, 255, cv2.LINE_AA, 3); wb = m.copy(); cv2.polylines(wb, F, True, 255, 22 * S // 2, cv2.LINE_AA, 3); ib = m.copy(); cv2.polylines(ib, F, True, 255, 34 * S // 2, cv2.LINE_AA, 3)
    a = fl(key or ISO2[iso]); fw, fh = (w - 2 * pad) * S * 1.04, (h - 2 * pad) * S * 1.04; fh2 = min(max(fh, fw / 2.4), fw * 2.4); fw = max(fw, fh2 / 2.4); A = np.array([[fw / a.shape[1], 0, w * S / 2 - fw / 2], [0, fh2 / a.shape[0], h * S / 2 - fh2 / 2]]); q = cv2.warpAffine(a, A, (w * S, h * S), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE)
    o = np.zeros((h * S, w * S, 4), np.uint8); o[..., :3] = INK; o[..., 3] = ib; blend3 = lambda c, mk: o.__setitem__(np.s_[..., :3], (np.asarray(c, float) * (mk[..., None] / 255.) + o[..., :3] * (1 - mk[..., None] / 255.)).astype(np.uint8)); blend3(WHITE, wb); g = np.linspace(1.07, .9, h * S)[:, None, None]; blend3(np.clip(q * g, 0, 255), m); cv2.polylines(o, F, True, INK + (255,), 2 * S, cv2.LINE_AA, 3)
    lx, ly = G[iso]['label']; lx, ly = (lx - x0) * k + pad, (ly - y0) * k + pad; d_ = cv2.distanceTransform((m > 127).astype(np.uint8), cv2.DIST_L2, 5); in_ = d_[min(h * S - 1, max(0, int(ly * S))), min(w * S - 1, max(0, int(lx * S)))] / S; R = min(48, max(size * .062, in_ * .36)); return cv2.resize(o, (w, h), interpolation=cv2.INTER_AREA), (lx - w / 2, ly - h / 2 - R * .3), R
def cut3(img, iso, x, y, size, t, sc=1., yaw=0., pitch=0., roll=0., al=1., mood='ok', talk=0., seed=None, look=None, key=None, cara=True):
    spr, (fx, fy), R = cutspr(iso, size, key); s = spr
    if cara and sc > .2: s = spr.copy(); q = max(14, int(R * 1.05)); over(s, face_spr(q, t, talk, seed if seed is not None else semilla(iso), mood, look), fx + s.shape[1] / 2, fy + s.shape[0] / 2, R / q); s[..., 3] = np.maximum(spr[..., 3], 0)
    sh = shape_shadow(iso, size, key); blit3(img, sh, x + 12 * sc, y + 20 * sc, sc, yaw, pitch, roll, al * .8); slab(img, s, x, y, sc, yaw, pitch, roll, al, 20)
@lru_cache(64)
def shape_shadow(iso, size, key=None):
    a = cutspr(iso, size, key)[0][..., 3]; a = cv2.copyMakeBorder(a, 24, 24, 24, 24, cv2.BORDER_CONSTANT); b = cv2.GaussianBlur(cv2.resize(a, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA), (0, 0), 2.2); o = np.zeros(a.shape + (4,), np.uint8); o[..., :3] = (14, 26, 50); o[..., 3] = cv2.resize(b, (a.shape[1], a.shape[0])) * .38; return o
def semilla(iso): return (sum(ord(c) * (i * 7 + 3) for i, c in enumerate(iso)) % 97) / 9.7

# ------------------------------------------------------------------ objetos
OBJ = []
class O:
    def __init__(s, kind, a, b, x, y, moves=(), z=5, out='pop', **p):
        s.kind, s.a, s.b, s.p, s.z, s.out = kind, a, b, p, z, out
        s.base = dict(x=x, y=y, sc=p.pop('sc', 1.0), rot=p.pop('rot', 0.0), flip=p.pop('flip', 1.0), al=p.pop('al', 1.0), asp=p.get('asp', .75), yaw=p.pop('yaw', 0.), pitch=p.pop('pitch', 0.)); s.moves = sorted(moves, key=lambda m: m[0]); s.ph = (a * 1.7) % 6.28; OBJ.append(s)
    def mv(s, t, d, **k): s.moves.append((t, d, k)); s.moves.sort(key=lambda m: m[0]); return s
    def st(s, t):
        q = dict(s.base)
        for tt, d, k in s.moves:
            if t <= tt: continue
            e = ease((t - tt) / d) if d > 0 else 1
            for n, v in k.items(): q[n] = q[n] + (v - q[n]) * e
        return q
    def draw(s, img, t, cam):
        if not (s.a - .02 <= t < s.b + .24): return
        tl = max(0, t - s.a); k = s.kind; p = s.p; big = k in ('flag', 'photo', 'cut'); ap = back(tl / (.46 if big else .32), 1.5); ou = ease((t - s.b) / .24); q = s.st(t); al = q['al'] * (1 - ou) * min(1, tl / .08 + .15); sc = q['sc'] * max(.02, ap) * (1 - .35 * ou)
        x, y = q['x'], q['y']; bob = p.get('bob', 6); y += bob * math.sin(tl * 1.7 + s.ph); rot = q['rot'] + p.get('sway', 0) * math.sin(tl * 1.3 + s.ph); de = p.get('de')
        if 'geo' in p: gx, gy = to_scr(*p['geo'], cam); x += gx; y += gy
        yaw = q['yaw'] + math.degrees(math.pi * (1 - q['flip']) / 2); pitch = q['pitch']
        if big:   # entra girando, se mece despacio y sale girando
            e_ = math.exp(-tl * 5.2) * math.cos(tl * 7.5); sg = p.get('sg', 1 if x >= 960 else -1); yaw += sg * 78 * e_ + p.get('meneo', 9) * math.sin(tl * 1.05 + s.ph) - sg * 62 * ou; pitch += 4 * math.sin(tl * .8 + s.ph * 1.7)
            if de and tl < .6:   # sale volando desde su país en el mapa
                u = back(tl / .5, .9); gx, gy = to_scr(*(G[de]['label'] if isinstance(de, str) else de), cam); gx = min(max(gx, -200), W + 200); gy = min(max(gy, -200), H + 200); x = gx + (x - gx) * u; y = gy + (y - gy) * u - 90 * math.sin(math.pi * min(1, u))
        if s.out == 'up': y -= 500 * ou * ou
        if k == 'flag':
            wd = p['w']; key = p['key']
            for tt, kk in p.get('swap', ()):
                if t >= tt: key = kk
            sp = flagspr(key, wd, t, s.ph, q['asp'], p.get('wave', .8), p.get('bord'))
            if 'glow' in p and p['glow'][0] <= t < p['glow'][1]: blit(img, glowbox(int(sp.shape[1] * sc), int(sp.shape[0] * sc), p.get('gcol', YEL)), x, y, al * (.6 + .4 * math.sin((t - p['glow'][0]) * 7)))
            if key != 'np': blit3(img, shadow_of(sp.shape[1], sp.shape[0]), x + 12 * sc, y + 22 * sc, sc, yaw, pitch, rot, al * .8)
            slab(img, sp, x, y, sc, yaw, pitch, rot, al, 14)
            nm = p.get('name')
            if nm and t > p.get('tn', s.a): n_ = text(nm, int(p.get('ns', 40) * 1.18), WHITE, 6); blit3(img, n_, x, y + (wd * q['asp'] / 2 + p.get('ny', 44)) * sc, max(.05, back((t - p.get('tn', s.a) - .12) / .3)) * min(1, sc * 1.05), al=al)
        elif k == 'cut':
            tk = 0; ln = p.get('line')
            if ln and t0(ln) <= t <= t1(ln) + .1: tk = min(1, vox(t) * 7)
            hop = abs(math.sin(tl * 5.2)) * p.get('hop', 5); mood = p.get('mood', 'ok')
            for tt, mm in p.get('moods', ()):
                if t >= tt: mood = mm
            cut3(img, p['iso'], x, y - hop, p['size'], t, sc, yaw * .8, pitch, rot, al, mood, tk, look=p.get('look'), key=p.get('key'))
            if ln and t > t0(ln) - .1 and al > .5: bocadillo(img, ln, t, x + p.get('bx', 0), y - p['size'] * p.get('by', .42) - 60, al)
        elif k in ('pill', 'text', 'img'):
            f = 1 + (.035 * math.sin(tl * 5) if p.get('pulse') else 0); r0 = p.get('ti', 0); blit3(img, p['spr'], x, y, sc * f, yaw, pitch, rot + r0 + 14 * math.exp(-tl * 7) * math.cos(tl * 9) * (1 if r0 else 0), al)
        elif k == 'photo': slab(img, photo(p['key'], p['w'], p['h'], p.get('cap')), x, y, sc * (1 + .010 * tl), yaw, pitch, rot + p.get('tilt', -3) + .8 * math.sin(tl * 1.1), al, 12)
        elif k == 'fn':
            if ou > 0: tmp = img.copy(); p['f'](tmp, t, tl, x, y, q['sc'], 1., cam); cv2.addWeighted(tmp, 1 - ou, img, ou, 0, dst=img)   # sale con fundido aunque la función no use la opacidad
            else: p['f'](img, t, tl, x, y, q['sc'] * max(.02, ap), al, cam)
@lru_cache(64)
def shadow_of(wd, h):
    a = np.zeros((h // 4 + 12, wd // 4 + 12), np.uint8); cv2.rectangle(a, (7, 7), (wd // 4 + 4, h // 4 + 4), 105, -1); m = np.zeros((h + 48, wd + 48, 4), np.uint8); m[..., :3] = (14, 26, 50); m[..., 3] = cv2.resize(cv2.GaussianBlur(a, (0, 0), 2.6), (wd + 48, h + 48)); return m
@lru_cache(64)
def glowbox(wd, h, col):
    m = np.zeros((h + 80, wd + 80, 4), np.uint8); m[..., :3] = col; a = np.zeros((h + 80, wd + 80), np.uint8); cv2.rectangle(a, (28, 28), (wd + 52, h + 52), 255, -1)
    m[..., 3] = cv2.resize(cv2.GaussianBlur(cv2.resize(a, None, fx=.25, fy=.25), (0, 0), 3), (wd + 80, h + 80)); return m

# atajos
def Fl(key, a, b, x, y, wd=480, name=None, **k): return O('flag', a, b, x, y, key=key, w=wd, name=name, **k)
def Cut(iso, a, b, x, y, size=260, **k): return O('cut', a, b, x, y, iso=iso, size=size, z=k.pop('z', 6), **k)
def Pi(s, a, b, x, y, size=34, fg=INK, bg=YEL, **k): return O('pill', a, b, x, y, spr=pill(s, int(size * 1.08), fg, bg), z=k.pop('z', 8), bob=k.pop('bob', 3), ti=k.pop('ti', -2.2 if len(s) % 2 else 1.8), **k)
def Tx(s, a, b, x, y, size=90, fg=WHITE, sw=9, **k): return O('text', a, b, x, y, spr=text(s, int(size * 1.08), fg, sw), z=k.pop('z', 8), ti=k.pop('ti', 0), **k)
def Ph(key, a, b, x, y, wd=460, h=320, cap=None, tilt=-3, **k):
    if not os.path.exists(P + f'fotos/{key}.jpg'): return Pi(cap, a, b, x, y, 46 if wd > 400 else 36)   # sin foto: rótulo
    return O('photo', a, b, x, y, key=key, w=wd, h=h, cap=cap, tilt=tilt, z=k.pop('z', 6), **k)
def fija(f):
    """congela las variables globales de la escena (los nombres t, a, b... se reutilizan más abajo)"""
    g = types.FunctionType(f.__code__, dict(f.__globals__), f.__name__, f.__defaults__, f.__closure__); g.__kwdefaults__ = f.__kwdefaults__; return g
def Fn(f, a, b, x=0, y=0, z=7, **k): f = fija(f); return O('fn', a, b, x, y, f=f, z=z, bob=k.pop('bob', 0), **k)
def bocadillo(img, line, t, x, y, al=1.):
    ws = LN[line]['words']; n = sum(t >= q['s'] - .05 for q in ws)
    if n: s = bubble_spr(' '.join(q['w'] for q in ws), n); h2 = s.shape[1] / 2 + 14; blit3(img, s, min(max(x, h2), W - h2), max(y, 190), max(.05, back((t - t0(line)) / .25)), al=al)
def Ball(iso, a, b, x, y, R=105, line=None, say=None, mood='ok'):
    """bolita con cara, manos y bocadillo que se escribe con la voz"""
    def f(img, t, tl, x, y, sc, al, cam):
        tk = min(1, vox(t) * 7) if line and t0(line) <= t <= t1(line) + .1 else 0; hop = abs(math.sin(tl * 5.5)) * (13 if tk else 4); ro = 4 * math.sin(tl * 3.4); y -= hop
        cv2.ellipse(img, (int(x), int(y + hop + R * sc * 1.12)), (int(R * .8 * sc), int(R * .13 * sc)), 0, 0, 360, (60, 100, 150), -1, cv2.LINE_AA) if al > .9 else None
        for s in (-1, 1): cv2.circle(img, (int(8 * (x + s * R * 1.16 * sc)), int(8 * (y + R * sc * (.3 - (.55 if tk else .1) * math.sin(tl * 7 + s))))), int(8 * R * .2 * sc), INK, -1, cv2.LINE_AA, 3) if al > .9 else None; cv2.circle(img, (int(8 * (x + s * R * 1.16 * sc)), int(8 * (y + R * sc * (.3 - (.55 if tk else .1) * math.sin(tl * 7 + s))))), int(8 * R * .155 * sc), WHITE, -1, cv2.LINE_AA, 3) if al > .9 else None
        blit3(img, ballspr(ISO2[iso], R), x, y, sc, roll=ro, al=al); paint_face(img, x, y - R * .1 * sc, R * .31 * sc, t, tk, semilla(iso), mood, None if mood == 'ok' and not tk else (-.4 if x > W / 2 else .4, -.1), al=al)
        if line and t > t0(line) - .1 and al > .5: bocadillo(img, line, t, x, y - R - 84, al)
    return Fn(f, a, b, x, y, z=9)
@lru_cache(128)
def bubble_spr(full, n):
    f = font(46); wd = f.getlength(full) + 64; im = rgba(wd + 10, 124); d = ImageDraw.Draw(im); c = wd / 2
    d.rounded_rectangle((7, 12, wd + 6, 96), 22, fill=(14, 22, 40, 100)); d.rounded_rectangle((3, 3, wd, 86), 22, fill=WHITE, outline=INK, width=5); d.polygon([(c - 20, 82), (c + 20, 82), (c, 116)], fill=INK); d.polygon([(c - 13, 80), (c + 13, 80), (c, 106)], fill=WHITE); d.text((32, 44), ' '.join(full.split()[:n]), font=f, fill=INK, anchor='lm'); return np.asarray(im)

# ------------------------------------------------------------------ mapa inclinado: el suelo se dibuja en un lienzo mayor y se proyecta
CW, CH = 2432, 1408; FT = 2100.; HOM = np.eye(3); GCAM = None; SUELO = [None]
def tilt_of(cam): return 24 * ease((9500 - cam[2]) / 5500)
def set_hom(cam):
    global HOM, GCAM
    a = math.radians(tilt_of(cam)); c, s = math.cos(a), math.sin(a); GCAM = cam; HOM = np.array([[FT, 0, 0], [0, FT * c, 0], [0, s * -1. * -1. * -1., FT]]) if False else np.array([[FT, 0, 0], [0, FT * c, 0], [0, -s, FT]]); HOM = np.array([[1, 0, W / 2], [0, 1, H / 2], [0, 0, 1.]]) @ HOM @ np.array([[1, 0, -W / 2], [0, 1, -H / 2], [0, 0, 1.]]); return a
def hom(x, y): q = HOM @ (x, y, 1.); return q[0] / q[2], q[1] / q[2]
def to_scr(px, py, cam): cx, cy, w = cam; s = w / W; return hom((px - cx) / s + W / 2, (py - cy) / s + H / 2)
def project(g): M = HOM @ np.array([[1, 0, -(CW - W) / 2], [0, 1, -(CH - H) / 2], [0, 0, 1.]]); return cv2.warpPerspective(g, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
def map_frame(*cam): return SUELO[0]
def fill_done(img, groups, cam):
    for col, al, isos in groups:
        flat = [i8(r) for i in isos if visible(i, cam, CW, CH) for p in polys(i, cam, CW, CH) for r in p]
        if not flat: continue
        m = np.zeros(img.shape[:2], np.uint8); cv2.fillPoly(m, flat, int(255 * al), cv2.LINE_AA, 3); blend(img, col, m); m = np.zeros(img.shape[:2], np.uint8); cv2.polylines(m, flat, True, int(230 * min(1, al + .2)), 3, cv2.LINE_AA, 3); blend(img, WHITE, m)
@lru_cache(None)
def flag_lod(key, k): return cv2.resize(fl(key), None, fx=1 / k, fy=1 / k, interpolation=cv2.INTER_AREA) if k > 1 else fl(key)
def box_can(iso, cam):
    b = mbox(iso); cx, cy, w = cam; s = w / W; return ((b[0] - cx) / s + CW / 2, (b[1] - cy) / s + CH / 2, (b[2] - cx) / s + CW / 2, (b[3] - cy) / s + CH / 2)
def alto(iso, cam, al): x0, y0, x1, y1 = box_can(iso, cam); return min(24, max(5, .06 * max(x1 - x0, y1 - y0))) * al
def active(img, iso, cam, al, t, key=None):
    """país activo: bloque levantado del mapa, con laterales, sombra y su bandera"""
    if al <= .02 or not visible(iso, cam, CW, CH): return
    x0, y0, x1, y1 = box_can(iso, cam)
    if max(x1 - x0, y1 - y0) < 26: return
    F = [r for p in polys(iso, cam, CW, CH) for r in p]
    if not F: return
    h = alto(iso, cam, back(al)); A_ = np.concatenate(F); pad = 46; X0, Y0 = np.maximum(A_.min(0) - pad, 0).astype(int); X1, Y1 = np.minimum(A_.max(0) + pad, (CW, CH)).astype(int)
    if X1 - X0 < 4 or Y1 - Y0 < 4: return
    reg = img[Y0:Y1, X0:X1]; fl_ = lambda dx, dy: [i8(r - (X0 - dx, Y0 - dy)) for r in F]; m = np.zeros(reg.shape[:2], np.uint8); cv2.fillPoly(m, fl_(h * .9, h * .7 + 6), 255, cv2.LINE_AA, 3)
    sm = cv2.resize(cv2.GaussianBlur(cv2.resize(m, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA), (0, 0), 2.6), (reg.shape[1], reg.shape[0])); blend(reg, (20, 40, 76), (sm * (.42 * al)).astype(np.uint8))
    key = key or ISO2[iso]; n = max(2, int(h / 3) + 1); side = np.zeros(reg.shape[:2], np.uint8)
    for i in range(n): cv2.fillPoly(side, fl_(0, -h * i / (n - 1)), 255, cv2.LINE_AA, 3); cv2.polylines(side, fl_(0, -h * i / (n - 1)), True, 255, 13, cv2.LINE_AA, 3)
    av = tuple(float(v) * .66 for v in flag_lod(key, 8).reshape(-1, 3).mean(0)); blend(reg, INK, side); s2 = cv2.erode(side, np.ones((5, 5), np.uint8)); blend(reg, av, s2)
    top = fl_(0, -h); e = np.zeros(reg.shape[:2], np.uint8); cv2.fillPoly(e, top, 255, cv2.LINE_AA, 3); full = e.copy(); cv2.polylines(e, top, True, 255, 9, cv2.LINE_AA, 3); blend(reg, WHITE, e)
    bw, bh = max(x1 - x0, 8) * 1.04, max(y1 - y0, 8) * 1.04; bh = min(max(bh, bw / 2.4), bw * 2.4); bw = max(bw, bh / 2.4); k = 1
    while k < 8 and bw * 1.6 < 1200 / k: k *= 2
    a = flag_lod(key, k); A = np.array([[bw / a.shape[1], 0, (x0 + x1) / 2 - bw / 2 - X0], [0, bh / a.shape[0], (y0 + y1) / 2 - bh / 2 - Y0 - h]]); q = cv2.warpAffine(a, A, (reg.shape[1], reg.shape[0]), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); blend(reg, q, full); cv2.polylines(reg, top, True, INK, 2, cv2.LINE_AA, 3)
def active_face(img, iso, cam, al, t, talk=0, label=True, key=None, mood='ok', look=None):
    if al <= .02 or not visible(iso, cam, CW, CH): return
    x0, y0, x1, y1 = box_can(iso, cam); big = max(x1 - x0, y1 - y0); lx, ly = to_scr(*G[iso]['label'], cam); R = 0; b = G[iso]['label']; h = alto(iso, cam, back(al)) if big >= 26 else 0; ly -= h
    if not (-60 < lx < W + 60 and -60 < ly < H + 60): return
    if big >= 90: R = min(50, max(11, .085 * min(x1 - x0, y1 - y0) + .012 * big)); paint_face(img, lx, ly, R * al, t, talk, semilla(iso), mood, look); top = ly - R * 2.9
    else:   # país diminuto: anillo + bolita
        pr = 20 + 10 * (t * 1.1 % 1); c = (int(lx * 8), int(ly * 8)); cv2.circle(img, c, int(pr * 8), INK, 7, cv2.LINE_AA, 3); cv2.circle(img, c, int(pr * 8), WHITE, 4, cv2.LINE_AA, 3); cv2.line(img, (int(lx), int(ly - 44)), (int(lx), int(ly - pr)), INK, 6, cv2.LINE_AA); by = ly - 96 + 4 * math.sin(t * 2 + semilla(iso)); blit3(img, ballspr(key if key and len(key) == 2 else ISO2[iso], 52), lx, by, back(al), al=min(1, al * 2)); paint_face(img, lx, by - 4, 15 * al, t, talk, semilla(iso), mood, look); top = by - 62
    if label: n = text(NAME[iso].upper(), 34 if big < 400 else 42, WHITE, 5); blit3(img, n, lx, max(140, top - 18), max(.05, back(al)), al=al)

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

# ------------------------------------------------------------------ cámara: látigos rápidos, vuelo con arco y avance continuo
WMAX = min(ee.W, ee.H * W / H) * .94
SEG = []; CORTES = []
def cam_to(t, v, d=1.15, push=.014): SEG.append([t, d, v, push])
def V(isos, k=1.5, minw=1500., up=0., dx=0.):
    """encuadre de uno o varios países; up/dx mueven el centro (en px de pantalla)"""
    if isinstance(isos, str): isos = [isos]
    bs = np.array([mbox(i) for i in isos]); x0, y0 = bs[:, :2].min(0); x1, y1 = bs[:, 2:].max(0); wd = min(WMAX, max((x1 - x0) * k, (y1 - y0) * k * 16 / 9, minw)); s = wd / W
    return (float((x0 + x1) / 2 + dx * s), float((y0 + y1) / 2 + up * s), float(wd))
def LL(lon, lat, wd=3000., up=0.): x, y = ee.to_px(lon, lat); return (float(x), float(y) + up * wd / W, wd)
WORLD = (10250., 4500., 15200.)
CAM = None
def build_cam():
    """muelle críticamente amortiguado hacia el objetivo de cada momento: arranca rápido, frena suave y nunca salta"""
    global CAM
    SEG.sort(key=lambda s: s[0]); fps = 240; n = int(TOTAL * fps) + 480; out = np.empty((n // 4 + 1, 3)); g0 = SEG[0][2]; p = np.array([g0[0], g0[1], math.log(g0[2])]); v = np.zeros(3); k = 0; T0 = SEG[0][0]; bump = 0.; cut_ = sorted(CORTES)
    for i in range(n):
        t = i / fps
        while k + 1 < len(SEG) and SEG[k + 1][0] <= t:
            k += 1; T0 = t
        a, d, g, pu = SEG[k]
        while cut_ and cut_[0] <= t: cut_.pop(0); p = np.array([g[0], g[1], math.log(g[2])]); v[:] = 0
        tg = np.array([g[0], g[1], math.log(g[2]) + math.log(1 - pu * min(max(0, t - a), 14))]); lv = math.log(max(1, math.hypot(g[0] - p[0], g[1] - p[1]) / (1.15 * math.exp(p[2])))); tg[2] = max(tg[2], min(math.log(WMAX), tg[2] + 1.05 * max(0, lv)))   # lejos: sube para ver el viaje
        om = 7.4 / max(.75, min(d, 1.5)); wz = om * 1.05; o_ = np.array([om, om, wz]); ac = o_ * o_ * (tg - p) - 2 * o_ * v; v += ac / fps; p += v / fps
        if i % 4 == 0: out[i // 4] = p
    tt = np.arange(len(out)) / 60; wd = np.exp(out[:, 2]); q = out.copy(); q[:, 0] += wd * (.012 * np.sin(tt * .55) + .004 * np.sin(tt * 1.3)); q[:, 1] += wd * (.008 * np.cos(tt * .47) + .003 * np.sin(tt * 1.1)); CAM = np.stack(_cl(q[:, 0], q[:, 1], wd), 1)
def _cl(x, y, wd): wd = np.minimum(wd, WMAX); h = wd * H / W; return np.clip(x, wd / 2, ee.W - wd / 2), np.clip(y, h / 2, ee.H - h / 2), wd
def cam_at(t): f = min(max(t * 60, 0), len(CAM) - 1.001); i = int(f); return tuple(CAM[i] + (CAM[i + 1] - CAM[i]) * (f - i))
def barrido(img, t):
    """desenfoque de movimiento en la dirección de la cámara"""
    a, b = cam_at(t - 1 / 120), cam_at(t + 1 / 120); s = a[2] / W; dx, dy = (b[0] - a[0]) / s, (b[1] - a[1]) / s; v = math.hypot(dx, dy)
    if v < 9: return img
    n = int(min(56, v * .62)) // 2 | 1
    if n < 3: return img
    k = np.zeros((n, n), np.float32); c = n // 2; ux, uy = dx / v, dy / v; cv2.line(k, (int(round((c - ux * c) * 16)), int(round((c - uy * c) * 16))), (int(round((c + ux * c) * 16)), int(round((c + uy * c) * 16))), 1., 1, cv2.LINE_AA, 4); k /= k.sum()
    q = cv2.filter2D(cv2.resize(img, (W // 2, H // 2), interpolation=cv2.INTER_AREA), -1, k); return cv2.addWeighted(cv2.resize(q, (W, H), interpolation=cv2.INTER_LINEAR), min(1, (v - 9) / 14), img, 1 - min(1, (v - 9) / 14), 0)
