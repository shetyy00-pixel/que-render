"""¿Qué Tiene? — vídeo largo "El mundo si cada país midiera según sus aeropuertos" (motor de fb con países que crecen, encogen o desaparecen).
  python3 tools/render_kf.py video out/part.mp4 F0 F1
  python3 tools/render_kf.py still out/x.jpg T1 T2 ...
"""
import json, math, pickle, subprocess, sys, wave, os, difflib, unicodedata
from functools import lru_cache
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, '/home/claude/qt/tools'); import ee

W, H = 1920, 1080
FPS = int(os.environ.get('FPS', '60'))
P = '/home/claude/aer/'
D = '/home/claude/qt/data/'
G = pickle.load(open(D + 'geo.pkl', 'rb'))
TL = json.load(open(P + 'out/timeline.json'))
S = json.load(open(P + 'data/script.json'))
MD = D if os.path.exists(D + 'map.npy') else '/home/claude/qtmap/'
LV = {k: np.load(MD + ('map.npy' if k == 1 else f'map_{k}.npy'), mmap_mode='r') for k in (1, 2, 4, 8, 16)}
FONT = D + 'Fredoka.ttf'
OCEAN = (0, 96, 170)
GREY = (128, 134, 146)
NCO = 197
CAT = [('CRECE', (46, 170, 90), 'Más aeropuertos que tamaño'), ('ENCOGE', (124, 70, 210), 'Menos aeropuertos que tamaño'), ('DESAPARECE', (225, 60, 60), 'Ni una sola pista')]
KRED = (236, 118, 14)   # acento naranja (antes rojo KFC)
BIG = 'MHL'
CAP = 3.2
NAME_ES = {}
from countries_all import REGIONS
for _, l in REGIONS:
    for a, n, _ in l: NAME_ES[a] = n
L = {l['id']: l for l in TL['lines']}
def un(s): return ''.join(ch for ch in unicodedata.normalize('NFD', s.lower()) if unicodedata.category(ch) != 'Mn').strip('¿?¡!.,:;…"()')
def find(lid, key, after=-1.0, k=0, end=False, fail=False):
    ws = [w for w in L[lid]['words'] if w['s'] >= after - 1e-6]
    kk = un(key); hits = [w for w in ws if un(w['w']).startswith(kk)]
    if not hits and fail: return None
    if hits:
        w = hits[min(k, len(hits) - 1)]; return w['e'] if end else w['s']
    sc = [difflib.SequenceMatcher(None, kk, un(w['w'])[:len(kk) + 1]).ratio() for w in ws]
    j = int(np.argmax(sc)) if ws else -1
    if j >= 0 and sc[j] > 0.55: return ws[j]['e'] if end else ws[j]['s']
    return max(after, L[lid]['t0'])
def wt(lid, key, k=0, end=False): return find(lid, key, k=k, end=end)
def after_colon(lid):
    ws = L[lid]['words']
    for i, w in enumerate(ws):
        if w['w'].endswith(':') and i + 1 < len(ws): return ws[i + 1]['s']
    return ws[min(1, len(ws) - 1)]['s']
def word_after(lid, t, n=1):
    ws = [w for w in L[lid]['words'] if w['s'] > t + 0.01]
    return ws[min(n - 1, len(ws) - 1)]['s'] if ws else t + 0.4
def name_end(lid, t):
    """fin del nombre que empieza en t (la palabra que acaba en '.', ',' o ':')."""
    for w in L[lid]['words']:
        if w['s'] >= t - 0.01 and w['w'][-1:] in '.,:;!?…': return w['e'] - 0.05
    return t + 0.5
def linfac(f): return 0.0 if f <= 0 else min(CAP, math.sqrt(f))

ITEMS, CT, BU, GR, SPS = [], [], [], [], []
for it in S['items']:
    if it['kind'] == 'c':
        lid = it['id']; tnum = after_colon(lid)
        tper = find(lid, 'cada', after=tnum, fail=True) if it['perkey'] else (tnum + 0.9 if it['n'] else None)
        tsize = find(lid, it['sizekey'], after=tnum) if it['sizekey'] else (L[lid]['t1'] - 0.2)
        if it['iso'] == BIG: tsize = None
        tfact = find(lid, it['fact'], after=tnum, fail=True) if it.get('fact') else None
        c = dict(it, t0=L[lid]['t0'], tnum=tnum, tper=tper, tsize=tsize, tfact=tfact, talk=L.get('c_' + it['iso']), iso2=G[it['iso']]['iso2'], kind_='c', L=(5.0 if it['iso'] == BIG else linfac(it['fac'])))
        CT.append(c); ITEMS.append(c)
    elif it['kind'] == 'b':
        lid = it['id']; b = dict(it, t0=L[lid]['t0'], kind_='b'); after = L[lid]['t0']
        for m in it['mem']:
            tn = find(lid, m['key'], after=after); pill = name_end(lid, tn)
            c = dict(m, region=it['region'], t0=b['t0'], tnum=pill, tsize=pill + 0.35, talk=None, iso2=G[m['iso']]['iso2'], kind_='cb', burst=lid, L=linfac(m['fac']))
            CT.append(c); after = pill
        b['members'] = [x for x in CT if x.get('burst') == lid]
        BU.append(b); ITEMS.append(b)
    elif it['kind'] == 'g':
        g = dict(it, t0=L[it['id']]['t0'], kind_='g'); after = g['t0']; g['times'] = {}
        for iso, key in zip(it['isos'], it['keys']):
            if key is None: continue
            tn = find(it['id'], key, after=after); g['times'][iso] = tn; after = tn + 0.02
        rest = [i for i, k in zip(it['isos'], it['keys']) if k is None]
        tend = L[it['id']]['t1']
        for j, iso in enumerate(rest): g['times'][iso] = tend - 0.6 + 0.12 * j
        GR.append(g); ITEMS.append(g)
        for iso in it['isos']:
            CT.append(dict(iso=iso, name=NAME_ES.get(iso, iso), n=0, fac=0.0, cat=2, region=it['region'], t0=g['t0'], tnum=g['times'][iso], tsize=g['times'][iso], kind_='cg', L=0.0, iso2=G[iso]['iso2'] if iso in G else 'va', talk=None))
    else:
        x = dict(it, t0=L[it['id']]['t0'], kind_='s'); SPS.append(x); ITEMS.append(x)
SGP_T = None
for sp in SPS:
    if sp['type'] == 'mhl':
        SGP_T = find(sp['id'], 'crece')
        for c in CT:
            if c['iso'] == BIG: c['tsize'] = SGP_T
for c in CT:
    if c['tsize'] is None: c['tsize'] = c['tnum'] + 1
CT.sort(key=lambda c: c['tsize'])
for i, c in enumerate(CT): c['idx'] = i
ITEMS.sort(key=lambda x: x['t0'])
T_E1 = L['e1']['t0']
for k, x in enumerate(ITEMS):
    nxt = ITEMS[k + 1]['t0'] if k + 1 < len(ITEMS) else T_E1
    x['next_t0'] = nxt; x['t1'] = nxt - 0.15
for x in ITEMS:
    if x['kind_'] in ('g', 'b', 's'): x['t1'] = x['next_t0'] - 0.3
for c in CT:
    if c['kind_'] == 'c':
        nxt = c['t1']
        # si la siguiente es su escena especial, la tarjeta sigue
        nx_ = [x['t0'] for x in ITEMS if x['t0'] > c['t0'] + 0.01 and x['kind_'] != 's']
        if c['talk'] and (not nx_ or c['talk']['t0'] < nx_[0]): c['t1'] = max(c['t1'], c['talk']['t1'] + 0.4)
        elif c['talk']: c['guest'] = True   # habla más tarde, durante otro país
    elif c['kind_'] in ('cb', 'cg'): c['t1'] = c['tsize'] + 0.3
prev_reg = None
for x in ITEMS:
    x['newreg'] = x['region'] != prev_reg; prev_reg = x['region']
def at(lst, t, pre=0.5, post=0.3):
    for x in lst:
        if x['t0'] - pre <= t <= x['t1'] + post: return x
    return None
T_VAMOS = L['h4']['t1']
T_START = ITEMS[0]['t0']
T_USA = wt('h2', 'estados'); T_CINCO = wt('h2', 'cinco'); T_CHN = wt('h2', 'china'); T_TRO = wt('h2', 'trocito'); T_DIM = wt('h3', 'diminuta'); T_483 = wt('h3', 'quinientas')
MHL_LL = (171.1, 7.6)
T_PP = wt('h4', 'pais'); T_LEG = [wt('h4', 'crece'), wt('h4', 'encoge'), wt('h4', 'desaparece')]
ENV = np.load(P + 'out/vox_env.npy')   # RMS de la voz cada 10 ms
def vox_env(t):
    i = int(t * 100); return float(ENV[i]) if 0 <= i < len(ENV) else 0.0
# ------------------------------------------------------------------ utilidades
def ease(u): u = min(1, max(0, u)); return u * u * u * (u * (u * 6 - 15) + 10)
def back(u):
    u = min(1, max(0, u)); c = 1.4; return 1 + (c + 1) * (u - 1) ** 3 + c * (u - 1) ** 2
@lru_cache(None)
def font(size, weight='Bold'):
    f = ImageFont.truetype(FONT, max(1, int(size))); f.set_variation_by_name(weight); return f
@lru_cache(None)
def flag(iso2, kind='4x3'):
    p = D + f'flags/{iso2}_{kind}.png'
    try:
        im = Image.open(p)
        if im.mode in ('RGBA', 'LA', 'P'):
            im = im.convert('RGBA'); bg = Image.new('RGBA', im.size, (255, 255, 255, 255)); bg.alpha_composite(im); im = bg
        return np.asarray(im.convert('RGB'))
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
    cy0, cy1 = max(0, iy0), min(A.shape[0], iy1)
    if ix0 < 0 or ix1 > A.shape[1]:   # mapa aplanado: da la vuelta por la línea de cambio de fecha
        cx0 = ix0; crop = np.ascontiguousarray(A[cy0:cy1][:, np.arange(ix0, ix1) % A.shape[1]])
    else:
        cx0 = ix0; crop = np.ascontiguousarray(A[cy0:cy1, ix0:ix1])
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

# ------------------------------------------------------------------ países redimensionados
ANCH = {}
def anchor(iso):
    if iso not in ANCH:
        b = mbox(iso); lx, ly = G[iso]['label']
        ANCH[iso] = (0.5 * lx + 0.25 * (b[0] + b[2]), 0.5 * ly + 0.25 * (b[1] + b[3]))
    return ANCH[iso]
def poly_scaled(iso, cam, Ls):
    cx, cy, w = cam; s = w / W
    tol = 0.5
    for t_ in (1, 2, 4, 8, 16, 32):
        if t_ <= 0.7 * s / max(Ls, 0.05): tol = t_
    ax, ay = anchor(iso); x0, y0 = cx - W / 2 * s, cy - H / 2 * s
    out = []
    for rings in G[iso]['simp'][tol]:
        out.append([((((r - (ax, ay)) * Ls + (ax, ay)) - (x0, y0)) / s * 8).round().astype(np.int32) for r in rings])
    return out
def sbox(iso, cam, Ls):
    b = mbox(iso); ax, ay = anchor(iso)
    bb = ((b[0] - ax) * Ls + ax, (b[1] - ay) * Ls + ay, (b[2] - ax) * Ls + ax, (b[3] - ay) * Ls + ay)
    return (to_scr(bb[0], bb[1], cam) + to_scr(bb[2], bb[3], cam))
def visible_scaled(iso, cam, Ls, pad=60):
    x0, y0, x1, y1 = sbox(iso, cam, max(Ls, 0.01)); b = G[iso]['bbox']; m = mbox(iso)
    # la caja grande (bbox) puede ser mayor que mbox: usamos bbox escalada para no recortar islas
    ax, ay = anchor(iso); s = cam[2] / W
    X0, Y0 = to_scr((b[0] - ax) * Ls + ax, (b[1] - ay) * Ls + ay, cam); X1, Y1 = to_scr((b[2] - ax) * Ls + ax, (b[3] - ay) * Ls + ay, cam)
    return not (X1 < -pad or X0 > W + pad or Y1 < -pad or Y0 > H + pad), (X0, Y0, X1, Y1)
def draw_scaled(img, iso, cam, Ls, alpha=1.0, outline=True, dark=False, shade=False):
    if Ls <= 0.004 or alpha <= 0.01: return
    vis, bb = visible_scaled(iso, cam, Ls)
    if not vis: return
    X0, Y0, X1, Y1 = bb
    if max(X1 - X0, Y1 - Y0) < 1.5: return
    rx0, ry0 = max(0, int(X0) - 4), max(0, int(Y0) - 4); rx1, ry1 = min(W, int(X1) + 5), min(H, int(Y1) + 5)
    if rx1 - rx0 < 2 or ry1 - ry0 < 2: return
    P_ = poly_scaled(iso, cam, Ls); flat = [r - np.array([rx0 * 8, ry0 * 8], np.int32) for p in P_ for r in p]
    rw, rh = rx1 - rx0, ry1 - ry0
    m = np.zeros((rh, rw), np.uint8); cv2.fillPoly(m, flat, 255, lineType=cv2.LINE_AA, shift=3)
    # bandera estirada a su caja (distorsión máx. 2,6)
    sx0, sy0, sx1, sy1 = sbox(iso, cam, Ls)
    fl = flag(G[iso]['iso2'] if iso in G else 'va'); fh, fw = fl.shape[:2]
    bw_, bh_ = max(1.0, (sx1 - sx0) * 1.04), max(1.0, (sy1 - sy0) * 1.04)
    kx, ky = bw_ / fw, bh_ / fh; ky = min(max(ky, kx / 2.6), kx * 2.6)
    ccx, ccy = (sx0 + sx1) / 2, (sy0 + sy1) / 2
    A = np.array([[kx, 0, ccx - fw / 2 * kx - rx0], [0, ky, ccy - fh / 2 * ky - ry0]])
    f = cv2.warpAffine(fl, A, (rw, rh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
    roi = img[ry0:ry1, rx0:rx1]
    if shade:
        lum = cv2.cvtColor(np.clip(roi, 0, 255).astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32)
        hp = lum - cv2.GaussianBlur(lum, (0, 0), 5)
        f = np.clip(f * np.clip(0.86 + 0.25 * lum / 255 + hp / 80, 0.6, 1.25)[..., None], 0, 255)
    a = m.astype(np.float32)[..., None] / 255 * alpha
    # sombra suave
    sh = cv2.GaussianBlur(m, (0, 0), 4).astype(np.float32)[..., None] / 255 * 0.35 * alpha
    roi[:] = roi * (1 - sh * (1 - a))
    roi[:] = roi * (1 - a) + f * a
    if outline:
        lay = np.zeros((rh, rw), np.uint8); cv2.polylines(lay, flat, True, 255, 2 if not dark else 5, lineType=cv2.LINE_AA, shift=3)
        if dark:
            a2 = lay.astype(np.float32)[..., None] / 255 * 0.55 * alpha; roi[:] = roi * (1 - a2) + np.array((15, 18, 24), np.float32) * a2
            lay = np.zeros((rh, rw), np.uint8); cv2.polylines(lay, flat, True, 255, 2, lineType=cv2.LINE_AA, shift=3)
        a2 = lay.astype(np.float32)[..., None] / 255 * 0.9 * alpha; roi[:] = roi * (1 - a2) + 255 * a2
def scale_at(c, t):
    """factor lineal de dibujo del país en el instante t."""
    if t < c['tsize']: return 1.0
    u = (t - c['tsize']) / (0.85 if c['L'] >= 1 else 0.6)
    if c['L'] == 0: return max(0.0, 1 - ease(u) * 1.0) if u < 1 else 0.0
    if c['L'] >= 1: return 1 + (c['L'] - 1) * back(u)
    return 1 + (c['L'] - 1) * ease(u)
def fac_label(f):
    if f <= 0: return '×0'
    return '×' + (f"{f:.2f}" if f < 0.1 else f"{f:.1f}" if f < 10 else f"{f:.0f}").replace('.', ',')
@lru_cache(512)
def fac_badge(label, cat, R):
    col = CAT[cat][1]; S3 = 3; f = font(int(R * S3)); tw = f.getlength(label)
    w_ = int(tw + R * S3 * 0.9); h_ = int(R * S3 * 1.45)
    im = Image.new('RGBA', (w_ + 20, h_ + 20 + int(R * S3 * 0.9)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    txt(d, (10 + w_ / 2, 10 + h_ / 2), label, f, (255, 255, 255), 'mm', int(R * 0.5), (14, 18, 26))
    lab = CAT[cat][0]; f2 = font(int(R * S3 * 0.42)); lw = f2.getlength(lab) + R * S3 * 0.6
    x0 = 10 + w_ / 2 - lw / 2; y0 = 10 + h_ - 4
    d.rounded_rectangle((x0, y0, x0 + lw, y0 + R * S3 * 0.62), int(R), fill=col + (255,), outline=(255, 255, 255, 255), width=S3 * 2)
    txt(d, (x0 + lw / 2, y0 + R * S3 * 0.31), lab, f2, (255, 255, 255), 'mm')
    return im.resize((im.width // S3, im.height // S3), Image.LANCZOS)
@lru_cache(None)
def gone_x(R):
    S3 = 3; r = R * S3; im = Image.new('RGBA', (2 * r + 8, 2 * r + 8), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse((4, 4, 4 + 2 * r, 4 + 2 * r), fill=CAT[2][1] + (255,), outline=(255, 255, 255, 255), width=S3 * 2)
    q = r * 0.45; c_ = 4 + r
    d.line((c_ - q, c_ - q, c_ + q, c_ + q), fill=(255, 255, 255, 255), width=int(r * 0.28)); d.line((c_ - q, c_ + q, c_ + q, c_ - q), fill=(255, 255, 255, 255), width=int(r * 0.28))
    return im.resize((im.width // S3, im.height // S3), Image.LANCZOS)

# ------------------------------------------------------------------ cámara
def view_box(isos, k=1.35, up=0.0, minw=900.0, extra=(), Ls=None):
    bs = []
    for i in isos:
        b = mbox(i)
        if Ls and i in Ls:
            ax, ay = anchor(i); l_ = Ls[i]; b = np.array([(b[0] - ax) * l_ + ax, (b[1] - ay) * l_ + ay, (b[2] - ax) * l_ + ax, (b[3] - ay) * l_ + ay])
        bs.append(b)
    for lon, lat in extra:
        x, y = ee.to_px(lon, lat); bs.append(np.array([x, y, x, y]))
    bs = np.array(bs); b = (bs[:, 0].min(), bs[:, 1].min(), bs[:, 2].max(), bs[:, 3].max())
    bw, bh = b[2] - b[0], b[3] - b[1]
    w = max(bw * k, bh * k * 16 / 9, minw); s = w / W
    return ((b[0] + b[2]) / 2 + 60 * s, (b[1] + b[3]) / 2 + up * s, w)
def view_pt(lon, lat, w, dx=0, dy=60):
    x, y = ee.to_px(lon, lat); s = w / W; return (float(x) + dx * s, float(y) + dy * s, w)
GIANT = ('RUS', 'CHN', 'USA', 'CAN', 'BRA', 'KAZ', 'IND', 'AUS')
def view_country(c, grown=False):
    iso = c['iso']; Lg = max(1.0, c['L']) if grown else 1.0
    v = view_box([iso], 1.5 if iso not in GIANT else 1.25, up=70, minw=760.0 if not grown else 900.0, Ls={iso: Lg})
    return v
CAMS = {
    'USA': [('t0', lambda c: view_box(['USA'], 1.35, up=60))],
    'RUS': [('t0', lambda c: view_box(['RUS'], 1.15, up=60))],
    'CHN': [('t0', lambda c: view_box(['CHN'], 1.5, up=60))],
    'MHL': [('t0', lambda c: view_pt(*MHL_LL, 1300, 0, 40))],
}
SEG = [(0.0, None, (10550.0, 4380.0, 15800.0), 0.0015)]
SEG.append((T_USA - 0.6, 1.0, view_box(['USA'], 1.25, up=-60, Ls={'USA': 2.2}), 0.006))
SEG.append((T_CHN - 0.5, 1.0, view_box(['CHN'], 1.5, up=-60), 0.006))
SEG.append((T_DIM - 0.4, 1.3, view_pt(*MHL_LL, 2600, 0, 40), 0.006))
SEG.append((T_PP - 0.5, 1.2, (10450.0, 4500.0, 15400.0), 0.004))
SP_CAM = {'sau': lambda: view_pt(50.15, 26.3, 330, 0, -30), 'usa': lambda: view_box(['USA'], 1.2, up=-100, Ls={'USA': 1.22}),
          'mhl': lambda: view_pt(*MHL_LL, 1500, 0, -60), 'rank': lambda: (10900.0, 4560.0, 17200.0)}
for x in ITEMS:
    if x['kind_'] == 'c':
        c = x; st = c['t0'] - (1.25 if c['newreg'] else 0.75); du = 1.6 if c['newreg'] else 1.05
        SEG.append((st, du, (CAMS[c['iso']][0][1](c) if c['iso'] in CAMS else view_country(c)), 0.012))
        if c['L'] > 1.25 and c['iso'] != BIG:
            SEG.append((c['tsize'] - 0.2, 1.1, view_country(c, grown=True), 0.004))
    elif x['kind_'] == 'b':
        isos = [m['iso'] for m in x['members']]
        n = len(isos)
        if any(G[i]['label'][0] > 0.8 * ee.W for i in isos) and any(G[i]['label'][0] < 0.2 * ee.W for i in isos):
            isos = [i for i in isos if G[i]['label'][0] > 0.5 * ee.W]   # no cruzar la línea de cambio de fecha
        cols = n if n <= 5 else (n + 1) // 2; rows = (n + cols - 1) // cols
        top = 1050 - rows * 176 - 16; avail = top - 110
        bs = np.array([mbox(i) for i in isos]); b = (bs[:, 0].min(), bs[:, 1].min(), bs[:, 2].max(), bs[:, 3].max())
        w = max((b[2] - b[0]) * W / 1450, (b[3] - b[1]) * W / (avail * 0.85), 900.0); s_ = w / W
        cyc = (b[1] + b[3]) / 2 - ((110 + top) / 2 - H / 2) * s_
        tgt = ((b[0] + b[2]) / 2 - 60 * s_, cyc, w)
        if x['id'] == 'r_POL': tgt = view_pt(170.0, -2.0, 3000, 0, 250)
        SEG.append((x['t0'] - 0.6, 1.25, tgt, 0.003))
    elif x['kind_'] == 'g':
        isos = [i for i in x['isos'] if i not in ('KIR', 'TUV', 'FJI', 'WSM', 'TON', 'MDV', 'SYC', 'MUS', 'COM', 'CPV', 'STP', 'BHR', 'PLW', 'MHL', 'FSM', 'NRU')] or x['isos']
        SEG.append((x['t0'] - 0.6, 1.3, view_box(isos, 1.35, up=-60, minw=1500.0 if x['id'] != 'g_OCE' else 3800.0), 0.004))
    elif x['kind_'] == 's':
        SEG.append((x['t0'] - 0.5, 1.4, SP_CAM[x['type']](), 0.003))
T_END = next(sp for sp in SPS if sp['type'] == 'rank')['t0'] - 0.3
SEG.sort(key=lambda x: x[0])
def cam_at(t):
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
@lru_cache(4096)
def _hold(k, tq):
    t0, dur, tgt, push = SEG[k]
    if k == 0: return (tgt[0], tgt[1], tgt[2] * (1 - push * tq))
    if tq >= t0 + dur: return (tgt[0], tgt[1], tgt[2] * (1 - push * min(tq - t0 - dur, 25)))
    return cam_at(tq - 1e-6)
def cam_eval_hold(k, t): return _hold(k, t)
def clamp_cam(c):
    """mapa aplanado: nunca enseñar fuera del rectángulo del mapa al alejar."""
    x, y, w = c; w = min(w, ee.W * 1.0, ee.H * 16 / 9 * 0.995); h = w * 9 / 16
    if w > 7000: x = min(max(x, w / 2), ee.W - w / 2)
    y = min(max(y, h / 2), ee.H - h / 2)
    return (x, y, w)

def pt_scr(lon, lat, cam):
    x, y = ee.to_px(lon, lat); return to_scr(float(x), float(y), cam)
DARK = (17, 22, 30); CREAM = (255, 248, 230); INK = (28, 30, 36); YEL = (255, 206, 40)
@lru_cache(2048)
def num_badge(n, R, col=KRED):
    R = max(6, int(R)); S3 = 3; r = R * S3
    im = Image.new('RGBA', (2 * r + 10 * S3, 2 * r + 12 * S3), (0, 0, 0, 0)); d = ImageDraw.Draw(im); o = 5 * S3
    d.ellipse((o + 2 * S3, o + 4 * S3, o + 2 * r + 2 * S3, o + 2 * r + 4 * S3), fill=(0, 0, 0, 80))
    d.ellipse((o, o, o + 2 * r, o + 2 * r), fill=(255, 255, 255, 255), outline=col + (255,), width=max(2, int(r * 0.16)))
    s = f"{n:,}".replace(',', '.')
    fs = int(r * (1.15 if n < 10 else 0.95 if n < 100 else 0.72 if n < 1000 else 0.5))
    txt(d, (o + r, o + r + S3), s, font(fs), tuple(int(v * 0.85) for v in col), 'mm')
    return im.resize((im.width // S3, im.height // S3), Image.LANCZOS)
def plane(d, x, y, sc=1.0, col=(255, 255, 255), ang=0.7):
    """avión visto desde arriba."""
    P_ = [(0, -20), (2.6, -16), (3, -5), (18, 3), (18, 7), (3, 2), (2.4, 12), (7, 16), (7, 19), (0, 17), (-7, 19), (-7, 16), (-2.4, 12), (-3, 2), (-18, 7), (-18, 3), (-3, -5), (-2.6, -16)]
    ca, sa = math.cos(ang), math.sin(ang)
    pts = [(x + sc * (px * ca - py * sa), y + sc * (px * sa + py * ca)) for px, py in P_]
    d.polygon(pts, fill=col + (255,) if len(col) == 3 else col)
def bucket(d, x, y, sc=1.0):
    """cubo de pollo sencillo (rayas rojas y blancas)."""
    w0, w1, h = 16 * sc, 11 * sc, 26 * sc
    pts = [(x - w0, y - h / 2), (x + w0, y - h / 2), (x + w1, y + h / 2), (x - w1, y + h / 2)]
    d.polygon(pts, fill=(255, 255, 255, 255))
    for k in range(-2, 3, 2):
        xa = x + k * w0 / 3.2; xb = x + k * w1 / 3.2; ww = 3.2 * sc
        d.polygon([(xa - ww, y - h / 2), (xa + ww, y - h / 2), (xb + ww * 0.7, y + h / 2), (xb - ww * 0.7, y + h / 2)], fill=KRED + (255,))
    d.ellipse((x - w0 + 2, y - h / 2 - 9 * sc, x - 2 * sc, y - h / 2 + 3 * sc), fill=(214, 150, 70, 255)); d.ellipse((x - 4 * sc, y - h / 2 - 11 * sc, x + w0 - 2, y - h / 2 + 2 * sc), fill=(196, 128, 52, 255))

def cur_item(t):
    c = None
    for x in ITEMS:
        if t >= x['t0'] - 0.12: c = x
    return c
def hud(t, base, cam):
    a_h = ease((t - T_START + 0.45) / 0.45) * (1 - ease((t - T_END) / 0.5))
    if a_h <= 0.01: return
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
    done = sum(1 for c in CT if t >= c['tsize'])
    shadow_box(lay, (560, 22, 1360, 86), 16, DARK, 235, (255, 255, 255, 50), 2)
    plane(dl, 614, 52, 0.95)
    txt(dl, (650, 50), 'EL MUNDO SEGÚN SUS AEROPUERTOS', font(28), (255, 255, 255), 'lm')
    txt(dl, (1342, 50), f'/ {NCO}', font(21, 'SemiBold'), (200, 205, 215), 'rm')
    txt(dl, (1284, 50), str(done), font(31), YEL, 'rm')
    dl.rounded_rectangle((650, 72, 1342, 77), 3, fill=(255, 255, 255, 40))
    dl.rounded_rectangle((650, 72, 650 + max(6, 692 * done / NCO), 77), 3, fill=YEL + (255,))
    main, dm = lay, dl
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
    a_sp = 0.0
    for x in (at(SPS, t), at(GR, t), at(BU, t)):
        if x: a_sp = max(a_sp, ease((t - x['t0'] + 0.3) / 0.35) * (1 - ease((t - x['t1']) / 0.35)))
    seq = [x for x in ITEMS if x['kind_'] in ('c', 'b', 'g')]
    k0 = 0
    for k, x in enumerate(seq):
        if t >= x['t0'] - 0.12: k0 = k
    sl = ease((t - seq[k0]['t0'] + 0.2) / 0.4)
    for j in range(-1, 7):
        k = k0 + j
        if k < 0 or k >= len(seq): continue
        y = 112 + (j + (1 - sl)) * 50
        if y < 90 or y > 112 + 6 * 50: continue
        al = 1.0 if j >= 0 else max(0.0, 1 - sl)
        if j == 6: al = sl
        al *= (1 - a_sp)
        if al <= 0.01: continue
        x = seq[k]; cur_row = (j == 0)
        fill = CREAM if cur_row else DARK
        dl.rounded_rectangle((1620, y, 1890, y + 42), 10, fill=fill + (int((245 if cur_row else 215) * al),), outline=(255, 255, 255, int(60 * al)), width=2)
        if x['kind_'] == 'c':
            fl = flag_small(x['iso2'], 38, 28, 4); nm = x['name'].upper()
        else:
            fl = flag_small(G[(x['members'][0]['iso'] if x['kind_'] == 'b' else x['isos'][0])]['iso2'], 38, 28, 4)
            nm = (x['title'] if x['kind_'] == 'b' else 'DESAPARECEN')
        if al < 1: fl = fl.copy(); fl.putalpha(fl.getchannel('A').point(lambda v: int(v * al)))
        lay.alpha_composite(fl, (1632, int(y + 7)))
        fsz = 21
        while fsz > 11 and font(fsz).getlength(nm) > 175: fsz -= 1
        txt(dl, (1680, y + 21), nm, font(fsz), (INK if cur_row else (255, 255, 255)) + (int(255 * al),), 'lm')
    counts = [0] * 3; pops = [-9.0] * 3
    for c in CT:
        if t >= c['tsize']: counts[c['cat']] += 1; pops[c['cat']] = max(pops[c['cat']], c['tsize'])
    for i, (lab, col, _) in enumerate(CAT):
        x0 = 18 + i * 120; y0 = 958
        sc = 1 + 0.25 * math.sin(math.pi * min(1, max(0, (t - pops[i]) / 0.35)))
        def box(l, ox, oy, i=i, col=col, lab=lab):
            dd = ImageDraw.Draw(l)
            dd.rounded_rectangle((ox, oy + 5, ox + 110, oy + 101), 14, fill=(0, 0, 0, 80))
            dd.rounded_rectangle((ox, oy, ox + 110, oy + 96), 14, fill=CREAM + (255,), outline=col + (255,), width=4)
            txt(dd, (ox + 55, oy + 40), str(counts[i]), font(44), tuple(int(v * 0.85) for v in col), 'mm', 2, (40, 30, 20))
            txt(dd, (ox + 55, oy + 79), lab, font(15), (70, 70, 80), 'mm')
        scaled_layer(lay, box, (x0, y0, x0 + 110, y0 + 96), sc)
    cur = None
    for c in CT:
        if c['kind_'] == 'c' and c['t0'] - 0.12 <= t <= c['t1']: cur = c
    if cur and a_sp < 0.99:
        c = cur; pc = back((t - c['t0'] + 0.05) / 0.35)
        def card(l, ox, oy, c=c):
            dd = ImageDraw.Draw(l)
            dd.rounded_rectangle((ox, oy + 6, ox + 900, oy + 98), 18, fill=(0, 0, 0, 90))
            dd.rounded_rectangle((ox, oy, ox + 900, oy + 92), 18, fill=CREAM + (255,), outline=(255, 255, 255, 255), width=3)
            dd.rounded_rectangle((ox + 16, oy + 12, ox + 106, oy + 81), 8, fill=(255, 255, 255, 255), outline=(30, 30, 36, 255), width=2)
            l.alpha_composite(flag_small(c['iso2'], 84, 63, 6), (ox + 19, oy + 15))
            nm = c['name'].upper(); fsz = 36
            while fsz > 20 and font(fsz).getlength(nm) > 520: fsz -= 1
            txt(dd, (ox + 124, oy + 30), nm, font(fsz), INK, 'lm')
            if c['n'] == 0:
                sub = 'NI UNA SOLA PISTA' if t >= c['tnum'] else 'AEROPUERTOS…'
                txt(dd, (ox + 126, oy + 68), sub, font(22, 'SemiBold'), (CAT[2][1] if t >= c['tnum'] else (140, 140, 150)), 'lm')
            elif c['tper'] and t >= c['tper'] - 0.05:
                u = ease((t - c['tper'] + 0.05) / 0.3)
                s1 = '1 AEROPUERTO CADA '; s2 = c['per'] + ' KM²'
                f1 = font(23, 'SemiBold'); f2 = font(23)
                txt(dd, (ox + 126, oy + 68), s1, f1, (110, 110, 120, int(255 * u)), 'lm')
                txt(dd, (ox + 126 + f1.getlength(s1), oy + 68), s2, f2, KRED + (int(255 * u),), 'lm')
            else:
                txt(dd, (ox + 126, oy + 68), '1 AEROPUERTO CADA…', font(22, 'SemiBold'), (140, 140, 150), 'lm')
            if t >= c['tnum'] - 0.05:
                col = KRED if c['n'] else CAT[2][1]; u = back((t - c['tnum'] + 0.05) / 0.3)
                def pill(l2, ox2, oy2):
                    d2 = ImageDraw.Draw(l2)
                    d2.rounded_rectangle((ox2, oy2, ox2 + 180, oy2 + 74), 16, fill=col + (255,), outline=(255, 255, 255, 255), width=3)
                    s = f"{c['n']:,}".replace(',', '.'); fz = 52 if len(s) <= 3 else 40 if len(s) <= 5 else 34
                    txt(d2, (ox2 + 74, oy2 + 38), s, font(fz), (255, 255, 255), 'mm', 3, tuple(int(v * 0.5) for v in col))
                    plane(d2, ox2 + 152, oy2 + 38, 1.05)
                scaled_layer(l, pill, (ox + 705, oy + 9, ox + 885, oy + 83), max(0.01, u))
            else:
                dd.rounded_rectangle((ox + 790, oy + 26, ox + 860, oy + 66), 12, fill=(225, 220, 205, 255), outline=(150, 145, 135, 255), width=2)
                for q in range(3):
                    ph = (t * 3 + q * 0.33) % 1
                    dd.ellipse((ox + 806 + q * 16 - 4, oy + 46 - 4 - 3 * math.sin(ph * math.pi), ox + 806 + q * 16 + 4, oy + 46 + 4 - 3 * math.sin(ph * math.pi)), fill=(90, 90, 100, 255))
        ap_out = (1 - ease((t - c['t1'] + 0.25) / 0.25)) * (1 - a_sp)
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
    main.alpha_composite(lay); lay, dl = main, dm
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

# ------------------------------------------------------------------ ráfagas y grupos
def mini_fac(c):
    col = CAT[c['cat']][1]; s = fac_label(c['fac']) if c['n'] else 'NO HAY'
    f = font(20); w_ = f.getlength(s) + 22
    im = Image.new('RGBA', (int(w_) + 6, 34), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((2, 2, 2 + w_, 32), 10, fill=col + (255,), outline=(255, 255, 255, 255), width=2)
    txt(d, (2 + w_ / 2, 17), s, f, (255, 255, 255), 'mm'); return im
def burst_hud(t, base, cam):
    b = at(BU, t)
    if not b: return
    fade = ease((t - b['t0'] + 0.3) / 0.4) * (1 - ease((t - b['t1']) / 0.4))
    if fade <= 0.01: return
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    badge(lay, t, b['t0'], b['title'])
    mem = b['members']; n = len(mem)
    for j, c in enumerate(mem):   # países diminutos: bolita con su bandera sobre el mapa al nombrarlos
        if t < c['tnum'] - 0.35 or not tiny(c['iso'], cam): continue
        x, y = to_scr(*anchor(c['iso']), cam)
        if not (40 < x < W - 40 and 120 < y < H - 60): continue
        if y < 215 and 430 < x < 1490: continue   # no tapar la insignia de la ráfaga
        u = back((t - c['tnum'] + 0.35) / 0.4); R0 = max(4, int(24 * min(1.15, u)))
        ball = countryball(c['iso2'], R0); lay.alpha_composite(ball, (int(x - ball.width / 2), int(y - ball.height / 2)))
        face(lay, x, y - R0 * 0.05, R0 * 0.36, t, look=(0.3 * math.sin(t + j), 0.1), blink_seed=j * 0.7)
    cols = n if n <= 5 else (n + 1) // 2; rows = (n + cols - 1) // cols
    cw, ch = (300, 176) if cols <= 4 else (232, 176)
    CXB = 960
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
        if t < c['tnum']:
            txt(d0, (cx, cy + 14), '?', font(54), (120, 125, 140), 'mm')
        else:
            u = back((t - c['tnum']) / 0.3)
            s = f"{c['n']:,}".replace(',', '.')
            txt(d0, (cx - 30, cy + 8), s, font(int(46 * max(0.05, u))), (255, 255, 255), 'mm', 3, (14, 18, 26))
            plane(d0, cx + 32 + font(46).getlength(s) / 2 - 30, cy + 10, 0.75, (200, 205, 215))
            if t >= c['tsize'] - 0.05:
                uq = back((t - c['tsize'] + 0.05) / 0.3); im = mini_fac(c)
                if uq < 1: im = im.resize((max(1, int(im.width * max(0.05, uq))), max(1, int(im.height * max(0.05, uq)))), Image.LANCZOS)
                paste_c(lay, im, cx, cy + 56)
    if fade < 1: lay.putalpha(lay.getchannel('A').point(lambda v: int(v * fade)))
    base.alpha_composite(lay)
def group_hud(t, base):
    g = at(GR, t)
    if not g: return
    fade = ease((t - g['t0'] + 0.3) / 0.4) * (1 - ease((t - g['t1']) / 0.4))
    if fade <= 0.01: return
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    badge(lay, t, g['t0'], 'DESAPARECEN')
    isos = g['isos']; n = len(isos); per = min(n, 13); rows = (n + per - 1) // per
    def pn(l, ox, oy):
        dd = ImageDraw.Draw(l); hh = 70 + rows * 50
        card_bg(dd, ox, oy, 1000, hh)
        txt(dd, (ox + 30, oy + 36), f'{n} PAÍS{"ES" if n > 1 else ""} · 0 AEROPUERTOS', font(34), INK, 'lm')
        txt(dd, (ox + 970, oy + 36), g['region'], font(24), (120, 120, 130), 'rm')
        for j, iso in enumerate(isos):
            ap = min(1, max(0, (t - g['times'][iso] + 0.1) / 0.25))
            if ap <= 0: continue
            r_, c_ = divmod(j, per)
            fl = flag_small(G[iso]['iso2'] if iso in G else 'va', 56, 42, 5)
            if ap < 1: fl = fl.copy(); fl.putalpha(fl.getchannel('A').point(lambda v: int(v * ap)))
            l.alpha_composite(fl, (ox + 30 + c_ * 72, oy + 64 + r_ * 50))
    hh = 70 + rows * 50
    panel(lay, (460, 1040 - hh, 1460, 1040), pn, ease((t - g['t0'] + 0.2) / 0.35))
    if fade < 1: lay.putalpha(lay.getchannel('A').point(lambda v: int(v * fade)))
    base.alpha_composite(lay)

# ------------------------------------------------------------------ escenas especiales
def text_panel(lay, box, rows, ap, fill=CREAM, ink=INK):
    x0, y0, x1, y1 = box
    def pn(l, ox, oy):
        dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, x1 - x0, y1 - y0, fill)
        for (s, fs, col, yy, a_) in rows:
            if a_ <= 0: continue
            txt(dd, (ox + (x1 - x0) / 2, oy + yy), s, font(fs), col + (int(255 * min(1, a_)),), 'mm')
    panel(lay, box, pn, ap)
KFAHD = (49.80, 26.47); KFAHD_KM = 776 ** 0.5
def km_square(lon, lat, km, cam):
    dl = km / 2 / 111.2; dlo = dl / math.cos(math.radians(lat))
    return [pt_scr(lon - dlo, lat + dl, cam), pt_scr(lon + dlo, lat + dl, cam), pt_scr(lon + dlo, lat - dl, cam), pt_scr(lon - dlo, lat - dl, cam)]
def special_map(t, sp, img, cam):
    fade = ease((t - sp['t0'] + 0.3) / 0.4) * (1 - ease((t - sp['t1']) / 0.4)); faces = []
    if sp['type'] == 'sau':
        tb = find(sp['id'], 'barein'); a = fio(t, tb - 0.2, sp['t1'], 0.35, 0.4)
        if a > 0: draw_scaled(img, 'BHR', cam, 1.0, 0.9 * a, dark=True, shade=True); faces.append(('BHR', a, tb, 'shock'))
    if sp['type'] == 'usa':
        faces.append(('USA', fade, sp['t0'], 'ok'))
    return faces
def special_hud(t, base, cam):
    sp = at(SPS, t)
    if not sp: return
    fade = ease((t - sp['t0'] + 0.3) / 0.4) * (1 - ease((t - sp['t1']) / 0.4))
    if fade <= 0.01: return
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
    badge(lay, t, sp['t0'], sp['title'])
    id_ = sp['id']; ty = sp['type']
    def ka(key, k=0, d=0.35): return back((t - find(id_, key, k=k)) / d)
    if ty == 'sau':
        tk = find(id_, 'fahd'); u = ease((t - tk + 0.1) / 0.9)
        if u > 0:
            q = km_square(*KFAHD, KFAHD_KM * (0.3 + 0.7 * u), cam)
            lay2 = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d2 = ImageDraw.Draw(lay2)
            d2.polygon(q, fill=KRED + (150,), outline=(255, 255, 255, 255), width=4)
            cx_ = sum(p_[0] for p_ in q) / 4; cy_ = sum(p_[1] for p_ in q) / 4
            plane(d2, cx_, cy_, 2.2 * (0.6 + 0.4 * u), (255, 255, 255), 0.7 + 0.3 * math.sin(t * 1.3))
            lay.alpha_composite(lay2)
            tq = find(id_, 'setecientos')
            if t > tq - 0.1:
                def pn(l, ox, oy):
                    dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 520, 170)
                    txt(dd, (ox + 260, oy + 48), 'AEROPUERTO REY FAHD', font(32), INK, 'mm')
                    txt(dd, (ox + 260, oy + 112), '776 KM²', font(int(62 * min(1.1, back((t - tq) / 0.4)))), KRED, 'mm', 3, (255, 255, 255))
                scaled_layer(lay, pn, (cx_ - 560, cy_ - 85, cx_ - 40, cy_ + 85), max(0.01, back((t - tq) / 0.4)))
                arrow(dl, (cx_ - 130, cy_ + 90), (cx_ - 20, cy_ + 20), YEL, 6, 0.25, min(1, ease((t - tq) / 0.5)))
            tb = find(id_, 'barein')
            if t > tb:
                xb, yb = to_scr(*anchor('BHR'), cam)
                def pb(l, ox, oy):
                    dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 360, 110, DARK, YEL, 4)
                    txt(dd, (ox + 180, oy + 38), 'TODO BARÉIN', font(30), (255, 255, 255), 'mm'); txt(dd, (ox + 180, oy + 80), '≈ 780 KM²', font(30), YEL, 'mm')
                scaled_layer(lay, pb, (xb + 90, yb - 55, xb + 450, yb + 55), max(0.01, back((t - tb) / 0.4)))
    if ty == 'usa':
        u1 = ka('tres'); pct = 34 * min(1, max(0, (t - find(id_, 'tres')) / 1.0)) if t > find(id_, 'tres') else 0
        def pn(l, ox, oy):
            dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 1000, 200)
            txt(dd, (ox + 40, oy + 46), 'DE TODOS LOS AEROPUERTOS DEL MUNDO', font(28), INK, 'lm')
            dd.rounded_rectangle((ox + 40, oy + 80, ox + 960, oy + 150), 18, fill=(225, 220, 205, 255))
            for k_ in range(1, 3): dd.line((ox + 40 + 920 * k_ / 3, oy + 80, ox + 40 + 920 * k_ / 3, oy + 150), fill=(190, 185, 170, 255), width=3)
            if u1 > 0:
                bw = 920 * pct / 100
                dd.rounded_rectangle((ox + 40, oy + 80, ox + 40 + max(40, bw), oy + 150), 18, fill=KRED + (255,))
                l.alpha_composite(flag_small('us', 60, 45, 6), (int(ox + 52), int(oy + 92)))
                txt(dd, (ox + 60 + max(70, bw), oy + 115), f'{pct:.0f} %', font(46), KRED, 'lm', 2, (255, 255, 255))
                if pct > 33: txt(dd, (ox + 960, oy + 46), '1 DE CADA 3', font(30), (46, 140, 80), 'rm')
        tk = find(id_, 'atlanta')
        panel(lay, (460, 790, 1460, 990), pn, back((t - sp['t0'] - 0.3) / 0.4) * (1 - ease((t - tk + 0.4) / 0.4)))
        u = ease((t - tk + 0.2) / 0.8); p1 = pt_scr(-84.43, 33.64, cam)
        if u > 0:
            rr = 20 + 6 * math.sin(t * 5); dl.ellipse((p1[0] - rr, p1[1] - rr, p1[0] + rr, p1[1] + rr), outline=YEL + (255,), width=5)
            def q(l, ox, oy):
                dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 460, 150, CREAM)
                txt(dd, (ox + 230, oy + 50), 'ATLANTA', font(40), INK, 'mm'); txt(dd, (ox + 230, oy + 105), '+100 MILLONES DE PASAJEROS', font(25), KRED, 'mm')
            scaled_layer(lay, q, (p1[0] + 40, p1[1] + 100, p1[0] + 500, p1[1] + 250), max(0.01, back((t - tk) / 0.4)))
            arrow(dl, (p1[0] + 120, p1[1] + 100), (p1[0] + 10, p1[1] + 18), YEL, 6, 0.2, min(1, u))
            for k_ in range(3):
                ph = (t * 0.35 + k_ / 3) % 1; ang = k_ * 2.1 + t * 0.2
                xx = p1[0] + math.cos(ang) * 260 * ph; yy = p1[1] + math.sin(ang) * 160 * ph
                plane(dl, xx, yy, 1.1, (255, 255, 255, int(255 * min(1, (1 - ph) * 3) * u)), ang + math.pi / 2)
    if ty == 'mhl':
        tt = find(id_, 'quinientas'); u = min(1, max(0, (t - tt + 0.3) / 1.4))
        bx, by = pt_scr(*MHL_LL, cam); by -= 60
        R0 = int(58 + 150 * back(u) if u > 0 else 58 + 4 * math.sin(t * 3))
        ball = countryball('mh', max(8, R0)); lay.alpha_composite(ball, (int(bx - ball.width / 2), int(by - ball.height / 2)))
        face(lay, bx, by - R0 * 0.05, R0 * 0.36, t, look=(0.2 * math.sin(t), 0.1), blink_seed=3.0, mood='shock' if 0 < u < 1 else 'ok')
        if u > 0.3:
            for k_ in range(10):
                ang = k_ * 0.63 + t * 0.6; rr_ = R0 + 40 + 25 * math.sin(t * 3 + k_)
                plane(dl, bx + math.cos(ang) * rr_, by + math.sin(ang) * rr_ * 0.8, 1.0, (255, 255, 255, int(230 * min(1, (u - 0.3) * 3))), ang + math.pi)
        val = 518 if u >= 0.97 else 1 + (518 - 1) * ease(u)
        def pn(l, ox, oy):
            dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 700, 220, DARK, YEL, 5)
            txt(dd, (ox + 350, oy + 100), f'×{val:.0f}', font(120), YEL, 'mm', 5, (14, 18, 26))
            txt(dd, (ox + 350, oy + 185), 'EL QUE MÁS CRECE DEL MUNDO' if u >= 1 else 'ISLAS MARSHALL · 181 KM²', font(30), (255, 255, 255), 'mm')
        panel(lay, (610, 760, 1310, 980), pn, back((t - sp['t0'] - 0.1) / 0.4))
    if ty == 'rank':
        rows = [('us', 'ESTADOS UNIDOS', 16116, 'estados'), ('br', 'BRASIL', 5297, 'brasil'), ('au', 'AUSTRALIA', 2257, 'australia'), ('mx', 'MÉXICO', 1580, 'mexico'), ('ca', 'CANADÁ', 1459, 'canada'),
                ('fr', 'FRANCIA', 1218, 'francia'), ('gb', 'REINO UNIDO', 1057, 'reino'), ('ru', 'RUSIA', 905, 'rusia'), ('de', 'ALEMANIA', 840, 'alemania'), ('ar', 'ARGENTINA', 764, 'argentina')]
        def pn(l, ox, oy):
            dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 700, 640)
            for j, (iso2, nm, n, key) in enumerate(rows):
                tt = find(id_, key); u = ease((t - tt) / 0.5)
                if u <= 0: continue
                y = oy + 22 + j * 61
                txt(dd, (ox + 36, y + 26), f'{j + 1}', font(30), (120, 120, 130), 'mm')
                l.alpha_composite(flag_small(iso2, 54, 40, 5), (ox + 64, y + 6))
                txt(dd, (ox + 132, y + 26), nm, font(25), INK, 'lm')
                bw = 220 * (n / 16116) ** 0.5 * u
                dd.rounded_rectangle((ox + 345, y + 10, ox + 345 + max(8, bw), y + 42), 10, fill=KRED + (255,))
                txt(dd, (ox + 355 + max(8, bw), y + 26), f"{int(n * min(1, u * 1.2)):,}".replace(',', '.'), font(27), KRED, 'lm')
        panel(lay, (1170, 180, 1870, 820), pn, back((t - sp['t0'] - 0.3) / 0.4))
    if fade < 1: lay.putalpha(lay.getchannel('A').point(lambda v: int(v * fade)))
    base.alpha_composite(lay)

# ------------------------------------------------------------------ gancho
def fio(t, a, b, fi=0.3, fo=0.3): return ease((t - a) / fi) * (1 - ease((t - b) / fo))
def hook_map(t, img, cam):
    faces = []
    if T_USA - 0.15 <= t <= T_CHN + 0.3:
        a = fio(t, T_USA - 0.15, T_CHN, 0.3, 0.35); Lu = 1 + 1.2 * back((t - T_CINCO) / 0.8)
        draw_scaled(img, 'USA', cam, Lu, a, dark=True, shade=True); faces.append(('USA', a, T_USA, 'ok', Lu))
    if T_CHN - 0.15 <= t <= L['h3']['t0'] + 0.3:
        a = fio(t, T_CHN - 0.15, L['h3']['t0'], 0.3, 0.35); Lc = 1 - 0.6 * ease((t - T_TRO) / 0.7)
        draw_scaled(img, 'CHN', cam, Lc, a, dark=True, shade=True); faces.append(('CHN', a, T_CHN, 'sad' if t > T_TRO else 'ok', Lc))
    return faces
def hook_hud(t, base, cam, faces):
    if t > T_START + 0.5: return
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    ws = L['h1']['words']
    shrink = ease((t - L['h2']['t0'] + 0.1) / 0.7); gone = ease((t - T_USA + 0.35) / 0.4)
    if gone < 1:
        for li, (s, w0, col, sz) in enumerate([('¿Y SI CADA PAÍS MIDIERA', 0, (255, 255, 255), 92), ('SEGÚN SUS AEROPUERTOS?', 6, YEL, 112)]):
            tw = ws[min(w0, len(ws) - 1)]['s'] if ws else 0
            u = back((t - tw + 0.15) / 0.4)
            if u <= 0: continue
            sc = (1 - 0.45 * shrink) * (0.6 + 0.4 * min(1.2, u))
            y = (500 - 340 * shrink) + li * 125 * (1 - 0.45 * shrink)
            def tl(l, ox, oy, s=s, col=col, sz=sz): txt(ImageDraw.Draw(l), (ox + 720, oy + 70), s, font(sz), col, 'mm', 9, (14, 18, 26))
            scaled_layer(lay, tl, (960 - 720, y - 70, 960 + 720, y + 70), max(0.01, sc), (1 - gone))
    for iso, a, tt, mood, Ls in faces:
        x, y = to_scr(*anchor(iso), cam)
        fl = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        face(fl, x, y, 34 * max(0.01, back((t - tt) / 0.4)) * (0.6 + 0.4 * Ls), t, look=(0.3, -0.1), blink_seed=len(iso), mood=mood)
        if a < 1: fl.putalpha(fl.getchannel('A').point(lambda v: int(v * a)))
        lay.alpha_composite(fl)
        if iso == 'USA':
            u = back((t - T_CINCO - 0.2) / 0.35)
            if u > 0: paste_c(lay, fac_badge('×4,9', 0, 56), x + 10, y + 150, a * min(1, u))
        if iso == 'CHN':
            u = back((t - T_TRO - 0.2) / 0.35)
            if u > 0: paste_c(lay, fac_badge('×0,16', 1, 56), x + 10, y + 120, a * min(1, u))
    if T_DIM - 0.2 <= t <= T_PP:
        a = fio(t, T_DIM - 0.2, T_PP - 0.3); x, y = pt_scr(*MHL_LL, cam)
        rr = 26 + 7 * math.sin(t * 5); d.ellipse((x - rr, y - rr, x + rr, y + rr), outline=(255, 255, 255, int(255 * a)), width=5)
        ub = back((t - T_DIM - 0.1) / 0.4)
        if ub > 0:
            R0 = max(8, int(52 * min(1.1, ub) * (1 + 0.6 * ease((t - T_483) / 0.6)))); ball = countryball('mh', R0)
            bl = Image.new('RGBA', (W, H), (0, 0, 0, 0)); bl.alpha_composite(ball, (int(x - 230 - ball.width / 2), int(y + 40 - ball.height / 2)))
            face(bl, x - 230, y + 40 - R0 * 0.05, R0 * 0.36, t, look=(0.5, -0.2), blink_seed=2.0, mood='shock' if t > T_483 else 'ok')
            if a < 1: bl.putalpha(bl.getchannel('A').point(lambda v: int(v * a)))
            lay.alpha_composite(bl); d = ImageDraw.Draw(lay)
        u = back((t - T_483 + 0.1) / 0.35)
        if u > 0:
            def q(l, ox, oy):
                dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 260, 200, DARK, YEL, 5)
                txt(dd, (ox + 130, oy + 85), '×518', font(84), YEL, 'mm'); txt(dd, (ox + 130, oy + 165), '¿QUIÉN?', font(28), (255, 255, 255), 'mm')
            scaled_layer(lay, q, (x + 90, y - 240, x + 350, y - 40), u, a)
            arrow(d, (x + 150, y - 40), (x + 30, y - 12), YEL, 6, 0.2, a)
    for i, (lab, col, ex) in enumerate(CAT):
        ap = back((t - T_LEG[i] + 0.1) / 0.38) * (1 - ease((t - T_VAMOS + 0.2) / 0.35))
        if ap <= 0.01: continue
        x = 960 + (i - 1) * 380
        def lg(l, ox, oy, lab=lab, col=col, ex=ex):
            dd = ImageDraw.Draw(l)
            dd.rounded_rectangle((ox, oy + 5, ox + 340, oy + 85), 16, fill=(0, 0, 0, 80))
            dd.rounded_rectangle((ox, oy, ox + 340, oy + 80), 16, fill=col + (255,), outline=(255, 255, 255), width=3)
            txt(dd, (ox + 170, oy + 30), lab, font(32), (255, 255, 255), 'mm', 3, tuple(int(c * 0.45) for c in col))
            txt(dd, (ox + 170, oy + 61), ex, font(19, 'SemiBold'), (255, 255, 255), 'mm', 2, tuple(int(c * 0.45) for c in col))
        scaled_layer(lay, lg, (x - 170, 850, x + 170, 930), max(0.01, ap) * 1.05)
    if T_PP - 0.3 <= t <= T_VAMOS:
        a = fio(t, T_PP - 0.3, T_VAMOS - 0.3, 0.3, 0.3)
        txt(d, (960, 470), 'PAÍS POR PAÍS', font(110), YEL + (int(255 * a),), 'mm', 10, (14, 18, 26, int(255 * a)))
    base.alpha_composite(lay)

def ending(t, base):
    if t < T_E1 - 0.3: return
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    a = ease((t - T_E1 + 0.3) / 0.5)
    txt(d, (960, 190), 'EL MUNDO SEGÚN SUS AEROPUERTOS', font(80), YEL, 'mm', 8, (14, 18, 26))
    counts = S['cat']; keys = ['ciento', 'noventa', 'cuatro']
    for j, (lab, col, ex) in enumerate(CAT):
        tt = find('e2', keys[j]) - 0.05
        ap = back((t - tt) / 0.4)
        if ap <= 0: continue
        x = 960 + (j - 1) * 340
        def box(l, ox, oy, lab=lab, col=col, j=j):
            dd = ImageDraw.Draw(l)
            dd.rounded_rectangle((ox, oy + 8, ox + 300, oy + 268), 26, fill=(0, 0, 0, 90))
            dd.rounded_rectangle((ox, oy, ox + 300, oy + 260), 26, fill=CREAM + (255,), outline=col + (255,), width=8)
            txt(dd, (ox + 150, oy + 105), str(counts[j]), font(130), tuple(int(v * 0.85) for v in col), 'mm', 4, (40, 30, 20))
            txt(dd, (ox + 150, oy + 200), lab, font(34), INK, 'mm')
            txt(dd, (ox + 150, oy + 236), 'países', font(20, 'SemiBold'), (100, 100, 110), 'mm')
        scaled_layer(lay, box, (x - 150, 320, x + 150, 580), max(0.01, ap))
    ap = back((t - L['e3']['t0']) / 0.45)
    if ap > 0:
        def cta(l, ox, oy):
            dd = ImageDraw.Draw(l)
            dd.rounded_rectangle((ox, oy + 8, ox + 1000, oy + 138), 30, fill=(0, 0, 0, 90))
            dd.rounded_rectangle((ox, oy, ox + 1000, oy + 130), 30, fill=DARK + (240,), outline=(255, 255, 255, 120), width=3)
            txt(dd, (ox + 500, oy + 48), '¿CUÁNTOS AEROPUERTOS TIENE TU PAÍS?', font(50), (255, 255, 255), 'mm')
            txt(dd, (ox + 500, oy + 100), 'Te leo en los comentarios', font(30, 'SemiBold'), YEL, 'mm')
        scaled_layer(lay, cta, (460, 680, 1460, 810), max(0.01, ap))
    if a < 1: lay.putalpha(lay.getchannel('A').point(lambda v: int(v * a)))
    veil = Image.new('RGBA', (W, H), (8, 16, 24, int(80 * a)))
    base.alpha_composite(veil); base.alpha_composite(lay)

# ------------------------------------------------------------------ fotograma
def bubble_words(lid): return [{'w': w['w'], 's': w['s'], 'e': w['e']} for w in L[lid]['words']]
def frame(t):
    cam = clamp_cam(cam_at(t)); s = cam[2] / W
    img = map_frame(*cam).astype(np.float32)
    sp = at(SPS, t); gr = at(GR, t); bu = at(BU, t)
    act = None
    for c in CT:
        if c['kind_'] == 'c' and c['t0'] - 0.3 <= t <= c['t1'] + 0.2: act = c
    # 1) huella original de los ya contados, teñida con el color de su categoría
    colL = np.zeros((H, W, 3), np.uint8); mskL = np.zeros((H, W), np.uint8)
    for c in CT:
        if t < c['tsize'] or not on_screen(c['iso'], cam): continue
        a_ = ease((t - c['tsize']) / 0.5); flat = [r for p_ in poly_screen(c['iso'], cam) for r in p_]
        if flat:
            cv2.fillPoly(colL, flat, CAT[c['cat']][1], lineType=cv2.LINE_8, shift=3); cv2.fillPoly(mskL, flat, int(255 * a_), lineType=cv2.LINE_AA, shift=3)
    m = mskL.astype(np.float32)[..., None] / 255 * 0.42
    img = img * (1 - m) + colL.astype(np.float32) * m
    # 2) banderas redimensionadas (las grandes debajo, las pequeñas encima)
    done = [c for c in CT if t >= c['tsize'] and c['L'] > 0 and c is not act]
    done.sort(key=lambda c: -c['L'] * max(mbox(c['iso'])[2] - mbox(c['iso'])[0], 1))
    for c in done: draw_scaled(img, c['iso'], cam, scale_at(c, t), 0.93)
    # que desaparecen (animación)
    for c in CT:
        if c['L'] == 0 and c['tsize'] <= t <= c['tsize'] + 0.7 and c is not act:
            draw_scaled(img, c['iso'], cam, scale_at(c, t), 1.0, dark=True)
    faces = hook_map(t, img, cam) if t < T_START + 0.5 else []
    if gr:
        fade = ease((t - gr['t0'] + 0.3) / 0.4) * (1 - ease((t - gr['t1']) / 0.4))
        for iso in gr['isos']:
            if t < gr['times'][iso] and on_screen(iso, cam): draw_scaled(img, iso, cam, 1.0, fade, shade=True)
    if sp: faces += special_map(t, sp, img, cam)
    if bu:
        for c in bu['members']:
            if t >= c['tsize']: continue
            a = ease((t - bu['t0'] - 0.2) / 0.4)
            if a > 0.01: draw_scaled(img, c['iso'], cam, 1.0, a, shade=True)
    if act:
        c = act; a = ease((t - c['t0'] + 0.25) / 0.35) * (1 - ease((t - c['t1'] + 0.35) / 0.4))
        a = max(a, 1.0 if t >= c['tsize'] else 0.0) if c['L'] > 0 else a
        Ls = scale_at(c, t)
        draw_scaled(img, c['iso'], cam, Ls, max(a, 0.01), dark=True, shade=True)
    base = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert('RGBA')
    d = ImageDraw.Draw(base)
    # ✕ rojo en los que desaparecen
    for c in CT:
        if c['L'] == 0 and c['tsize'] <= t and (c is not act) and on_screen(c['iso'], cam, 30):
            u = back((t - c['tsize'] - 0.3) / 0.3)
            if u > 0:
                x, y = to_scr(*anchor(c['iso']), cam); paste_c(base, gone_x(max(5, int(min(14, 30 / s ** 0.25) * min(1.2, u)))), x, y)
    if act:
        c = act; Ls = scale_at(c, t); a = ease((t - c['t0'] + 0.25) / 0.35) * (1 - ease((t - c['t1'] + 0.35) / 0.4))
        fx, fy = to_scr(*anchor(c['iso']), cam)
        X0, Y0, X1, Y1 = sbox(c['iso'], cam, max(Ls, 0.05))
        lk = (0.25 * math.sin(t * 0.9), 0.1); tk = c['talk']
        fl = Image.new('RGBA', (W, H), (0, 0, 0, 0)); pa = back((t - c['t0'] + 0.1) / 0.45)
        small = max(X1 - X0, Y1 - Y0) < 90
        talk = min(1.0, vox_env(t) * 9) if tk and tk['t0'] <= t <= tk['t1'] else 0
        mood = 'shock' if c['L'] == 0 and t >= c['tsize'] else ('sad' if c['L'] < 1 and t >= c['tsize'] else 'ok')
        if small:
            dfl = ImageDraw.Draw(fl); rr = 26 + 6 * math.sin(t * 4)
            dfl.ellipse((fx - rr, fy - rr, fx + rr, fy + rr), outline=(255, 255, 255, 255), width=4)
            bx, by = fx + 150, fy - 120
            if bx > 1450: bx = fx - 150
            if by < 200: by = fy + 120
            dfl.line((fx + (bx - fx) * 0.2, fy + (by - fy) * 0.2, bx - (bx - fx) * 0.35, by - (by - fy) * 0.35), fill=(255, 255, 255, 255), width=4)
            R0 = 62 * max(0.01, pa) * (max(0.35, min(1.6, Ls ** 0.5)) if c['L'] > 0 else max(0.0, Ls)); ball = countryball(c['iso2'], max(4, int(R0)))
            if R0 > 3:
                fl.alpha_composite(ball, (int(bx - ball.width / 2), int(by - ball.height / 2)))
                face(fl, bx, by - R0 * 0.05, R0 * 0.36, t, talk=talk, look=lk, blink_seed=c['idx'] * 1.3, mood=mood)
            hx, hy, top = bx, by, by - R0 - 10
        else:
            R = max(14, min(46, 0.09 * min(X1 - X0, Y1 - Y0)))
            if Ls > 0.02: face(fl, fx, fy, R * max(0.01, pa), t, talk=talk, look=lk, blink_seed=c['idx'] * 1.3, mood=mood)
            hx, hy, top = fx, fy, Y0
        if a < 1: fl.putalpha(fl.getchannel('A').point(lambda v: int(v * a)))
        base.alpha_composite(fl)
        if tk and tk['t0'] - 0.05 <= t <= min(tk['t1'] + 0.7, c['t1'] - 0.3):
            bubble(base, bubble_words(tk['id']), t, (hx + 40, hy - 30))
        for g in CT:   # país invitado: habla durante el turno de otro (ARG en Chile)
            gk = g.get('talk') if g.get('guest') else None
            if not gk or not (gk['t0'] - 0.3 <= t <= gk['t1'] + 0.7): continue
            gx, gy = to_scr(*anchor(g['iso']), cam); gy += 70; ug = back((t - gk['t0'] + 0.3) / 0.4) * (1 - ease((t - gk['t1'] - 0.4) / 0.3))
            if ug <= 0.01: continue
            gl = Image.new('RGBA', (W, H), (0, 0, 0, 0))
            face(gl, gx, gy, 34 * ug, t, talk=(min(1.0, vox_env(t) * 9) if gk['t0'] <= t <= gk['t1'] else 0), look=(-0.4, -0.1), blink_seed=g['idx'] * 1.3, mood='sad')
            base.alpha_composite(gl)
            if gk['t0'] - 0.05 <= t <= gk['t1'] + 0.7: bubble(base, bubble_words(gk['id']), t, (gx + 40, gy - 30))
        # ×N sobre el país
        if t >= c['tsize']:
            u = back((t - c['tsize'] - 0.25) / 0.35)
            if u > 0:
                if c['L'] == 0:
                    def g_(l, ox, oy): txt(ImageDraw.Draw(l), (ox + 260, oy + 50), '¡DESAPARECE!', font(64), CAT[2][1], 'mm', 6, (255, 255, 255))
                    scaled_layer(base, g_, (hx - 260, hy - 50 + 70, hx + 260, hy + 50 + 70), max(0.01, u), a)
                else:
                    bx_ = min(max(160, hx), 1450); by_ = min(max(170, hy + (90 if not small else 95)), 860)
                    paste_c(base, fac_badge(fac_label(c['fac']), c['cat'], 52), bx_, by_, a * min(1, u))
        f = font(24); nm = c['name'].upper(); tw = f.getlength(nm) + 30
        lx0 = min(max(20, (X0 + X1) / 2 - tw / 2 if not small else hx - tw / 2), 1600 - tw); ly0 = min(max(100, (top if small else Y0) - 50), 860)
        d.rounded_rectangle((lx0, ly0, lx0 + tw, ly0 + 38), 10, fill=DARK + (int(235 * a),), outline=(255, 255, 255, int(90 * a)), width=2)
        txt(d, (lx0 + tw / 2, ly0 + 19), nm, f, (255, 255, 255, int(255 * a)), 'mm')
    hook_hud(t, base, cam, [f_ for f_ in faces if t < T_START + 0.5])
    for f_ in faces:
        if t < T_START + 0.5: continue
        iso, a, tt, mood = f_[:4]
        if act and act['iso'] == iso: continue
        fl = Image.new('RGBA', (W, H), (0, 0, 0, 0)); x, y = to_scr(*anchor(iso), cam)
        x0, y0, x1, y1 = country_screen(iso, cam); R_ = max(14, min(40, 0.09 * min(x1 - x0, y1 - y0)))
        face(fl, x, y, R_ * max(0.01, back((t - tt) / 0.45)), t, look=(0.3 * math.sin(t), 0.1), blink_seed=len(iso), mood=mood)
        if a < 1: fl.putalpha(fl.getchannel('A').point(lambda v: int(v * a)))
        base.alpha_composite(fl)
    hud(t, base, cam)
    burst_hud(t, base, cam)
    group_hud(t, base)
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
        out = sys.argv[2]
        a3, a4 = sys.argv[3], sys.argv[4]
        f0, f1 = (int(float(a3) * FPS), int(float(a4) * FPS)) if ('.' in a3 or '.' in a4) else (int(a3), int(a4))
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', out], stdin=subprocess.PIPE)
        import time; t0 = time.time()
        for fr in range(f0, f1):
            p.stdin.write(frame(fr / FPS).tobytes())
            if (fr - f0) % 300 == 0: print(fr, f'{(time.time() - t0) / max(1, fr - f0 + 1):.3f} s/f', flush=True)
        p.stdin.close(); p.wait()
