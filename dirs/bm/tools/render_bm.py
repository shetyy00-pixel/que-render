"""¿Qué Tiene? — vídeo largo "¿Cuántas horas tienes que trabajar en cada país para comprar un Big Mac?" (motor fb).
  python3 tools/render_bm.py video out/part.mp4 T0 T1   (segundos)
  python3 tools/render_fb.py still out/x.jpg T1 T2 ...
"""
import json, math, pickle, subprocess, sys, wave, os, difflib, unicodedata
from functools import lru_cache
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, '/home/claude/qt/tools'); import ee

W, H, FPS = 1920, 1080, 60
P = '/home/claude/bm/'
D = '/home/claude/qt/data/'
G = pickle.load(open(D + 'geo.pkl', 'rb'))
TL = json.load(open(P + 'out/timeline.json'))
S = json.load(open(P + 'data/script.json'))
import os
MD = D if os.path.exists(D + 'map.npy') else '/home/claude/qtmap/'
LV = {k: np.load(MD + ('map.npy' if k == 1 else f'map_{k}.npy'), mmap_mode='r') for k in (1, 2, 4, 8, 16)}
FONT = D + 'Fredoka.ttf'
OCEAN = (12, 47, 66)
GREY = (128, 134, 146)
NCO = 197
CAT = [('-30 MIN', (46, 170, 90), 'Menos de media hora'), ('30-60 MIN', (40, 120, 225), 'De media hora a 1 hora'), ('1-3 H', (240, 140, 30), 'De 1 a 3 horas'), ('+3 H', (225, 60, 60), 'Más de 3 horas')]
GCAT = ("SIN McDONALD'S", GREY)
def cat_of(n): return 0 if n < 30 else 1 if n < 60 else 2 if n <= 180 else 3
def tsplit(n):
    if n >= 100000: return '+2', 'AÑOS'
    if n >= 6000: return f'+{n // 60}', 'H'
    if n < 60: return str(n), 'MIN'
    return f'{n // 60}:{n % 60:02d}', 'H'
def tshort(n):
    if n >= 100000: return '2A'
    if n >= 6000: return f"{n // 60}h"
    return f"{n}'" if n < 60 else f"{n // 60}h{n % 60:02d}"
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

ITEMS, CT, BU, GR, SPS = [], [], [], [], []
def next_word(lid, i):
    ws = L[lid]['words']; return ws[min(i, len(ws) - 1)]['s'] if ws else L[lid]['t0']
for it in S['items']:
    if it['kind'] == 'c':
        lid = it['id']; tnum = next_word(lid, it['ntok'])
        tfact = find(lid, it['fact'], after=tnum + 0.1) if it.get('fact') else None
        c = dict(it, t0=L[lid]['t0'], tnum=tnum, pill=tnum, nbs=[], tfact=tfact, talk=L.get('c_' + it['iso']), iso2=G[it['iso']]['iso2'], kind_='c')
        CT.append(c); ITEMS.append(c)
    elif it['kind'] == 'b':
        lid = it['id']; b = dict(it, t0=L[lid]['t0'], kind_='b'); after = L[lid]['t0']
        ws = L[lid]['words']
        for m in it['mem']:
            tn = find(lid, m['key'], after=after)
            nx = [w for w in ws if w['s'] > tn + 0.01]
            pill = (nx[0]['s'] if nx else tn + 0.5) + 0.05
            c = dict(iso=m['iso'], name=m['name'], n=m['n'], cat=m['cat'], nbs=[], region=it['region'], t0=b['t0'], pill=pill,
                     tnum=pill, talk=None, iso2=G[m['iso']]['iso2'], kind_='cb', burst=lid, tfact=None, chip=None)
            CT.append(c); after = pill
        b['members'] = [x for x in CT if x.get('burst') == lid]
        BU.append(b); ITEMS.append(b)
    elif it['kind'] == 'g':
        g = dict(it, t0=L[it['id']]['t0'], kind_='g'); after = g['t0']; g['times'] = {}
        if it['type'] == 'rafaga':
            a0 = g['t0'] + 0.3; a1 = min(max(a0 + 2.5, L[it['id']]['t1']), a0 + 4.0); nI = len(it['isos'])
            for j, iso in enumerate(it['isos']): g['times'][iso] = a0 + (a1 - a0) * j / max(1, nI - 1)
        for iso, key in ([] if it['type'] == 'rafaga' else zip(it['isos'], it['keys'])):
            tn = find(it['id'], key, after=after) if key else max(after + 0.35, L[it['id']]['t1'] - 0.6)
            g['times'][iso] = tn; after = tn + 0.02
        GR.append(g); ITEMS.append(g)
    else:
        x = dict(it, t0=L[it['id']]['t0'], kind_='s'); SPS.append(x); ITEMS.append(x)
CT.sort(key=lambda c: c['pill'])
for i, c in enumerate(CT): c['idx'] = i
ITEMS.sort(key=lambda x: x['t0'])
T_E1 = L['e1']['t0']
for k, x in enumerate(ITEMS):
    nxt = ITEMS[k + 1]['t0'] if k + 1 < len(ITEMS) else T_E1
    x['next_t0'] = nxt; x['t1'] = nxt - 0.15
for x in ITEMS:
    if x['kind_'] in ('g', 'b', 's'): x['t1'] = x['next_t0'] - 0.3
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
T_VAMOS = L['h4']['t1']
T_START = ITEMS[0]['t0']
T_AUS = wt('h2', 'australia'); T_20 = wt('h2', 'veinte'); T_IND = wt('h2', 'india'); T_10 = find('h2', 'diez', after=T_IND)
T_PAIS3 = wt('h3', 'pais'); T_ANOS = wt('h3', 'anos'); T_SUEL = wt('h3', 'sueldo'); T_TRAB = wt('h3', 'trabajar'); T_MAS = wt('h3', 'mas')
T_PP = wt('h4', 'pais'); T_LEG = [T_PP - 0.2 + 0.22 * i for i in range(4)]
VRMS = np.load(P + 'data/vox_rms.npy')
def vox_env(t):
    k = int(round(t * 1000))
    return float(VRMS[k]) if 0 <= k < len(VRMS) else 0.0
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
def burger(d, x, y, k=1.0, a=255):
    """hamburguesa simple centrada en (x, y); k = escala (1 = 36 px de ancho)"""
    w = 18 * k
    d.chord((x - w, y - 17 * k, x + w, y + 3 * k), 180, 360, fill=(232, 160, 60, a), outline=(60, 35, 15, a), width=max(1, int(2 * k)))
    for q in (-0.5, 0.2, 0.8): d.ellipse((x + q * w * 0.8 - 1.5 * k, y - 11 * k, x + q * w * 0.8 + 1.5 * k, y - 8 * k), fill=(255, 240, 200, a))
    d.rounded_rectangle((x - w - 1 * k, y - 4 * k, x + w + 1 * k, y + 1 * k), int(2 * k), fill=(110, 190, 60, a))
    d.rounded_rectangle((x - w, y + 1 * k, x + w, y + 7 * k), int(3 * k), fill=(110, 55, 30, a))
    d.rounded_rectangle((x - w, y + 7 * k, x + w, y + 14 * k), int(4 * k), fill=(232, 160, 60, a), outline=(60, 35, 15, a), width=max(1, int(2 * k)))
def tpill(lay, cx, cy, n, sc=1.0, a=1.0):
    """píldora de tiempo (color de la categoría) centrada en (cx, cy)"""
    if sc <= 0.02: return
    col = CAT[cat_of(n)][1]; big, unit = tsplit(n)
    def pl(l, ox, oy):
        d2 = ImageDraw.Draw(l)
        d2.rounded_rectangle((ox, oy + 5, ox + 170, oy + 69), 16, fill=(0, 0, 0, 80))
        d2.rounded_rectangle((ox, oy, ox + 170, oy + 64), 16, fill=col + (255,), outline=(255, 255, 255, 255), width=3)
        fb = 44
        while fb > 26 and font(fb).getlength(big) > 100: fb -= 2
        txt(d2, (ox + 62, oy + 33), big, font(fb), (255, 255, 255), 'mm', 3, tuple(int(v * 0.5) for v in col))
        txt(d2, (ox + 138, oy + 34), unit, font(17 if len(unit) < 4 else 14), (255, 255, 255), 'mm')
    scaled_layer(lay, pl, (cx - 85, cy - 32, cx + 85, cy + 32), sc, a)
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
def view_country(c):
    iso = c['iso']; b = mbox(iso); size = max(b[2] - b[0], b[3] - b[1])
    cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
    near = [iso]
    for nb in c['nbs']:
        g = nb['geo']
        if g not in G: continue
        bb = mbox(g); d = math.hypot((bb[0] + bb[2]) / 2 - cx, (bb[1] + bb[3]) / 2 - cy)
        if d < 1.6 * size + 200 and max(bb[2] - bb[0], bb[3] - bb[1]) < 3.5 * size: near.append(g)
    if iso in ('RUS', 'CHN', 'USA', 'CAN', 'BRA', 'KAZ', 'IND'): near = [iso]
    v = view_box(near, 1.18, up=70, minw=760.0)
    if iso in ('RUS',): v = view_box([iso], 1.15, up=60)
    return v
CAMS = {
    'ESP': [('t0', lambda c: view_box(['ESP', 'PRT'], 1.55, up=90))],
    'USA': [('t0', lambda c: view_box(['USA'], 1.15, up=60))],
    'NZL': [('t0', lambda c: view_box(['NZL'], 1.6, up=60, minw=1400))],
    'CHL': [('t0', lambda c: view_box(['CHL', 'ARG'], 1.1, up=60))],
    'GBR': [('t0', lambda c: view_box(['GBR', 'IRL'], 1.6, up=60))],
}
SEG = [(0.0, None, (10550.0, 4380.0, 15800.0), 0.0015)]
SEG.append((T_AUS - 0.6, 1.0, view_box(['AUS', 'NZL'], 1.25, up=-60), 0.004))
SEG.append((T_IND - 0.6, 1.0, view_box(['IND'], 1.7, up=-60), 0.004))
SEG.append((T_PAIS3 - 0.6, 1.3, view_box(['VEN', 'COL', 'GUY', 'ECU'], 1.25, up=-70, extra=[(-36.0, 2.0)]), 0.014))
SEG.append((T_PP - 0.5, 1.2, (10450.0, 4500.0, 15400.0), 0.004))
for x in ITEMS:
    if x['kind_'] == 'c':
        c = x; aft = c['tnum']
        for j, (key, fn) in enumerate(CAMS.get(c['iso'], [('t0', view_country)])):
            if key == 't0': st = c['t0'] - (1.25 if c['newreg'] else 0.75); du = 1.6 if c['newreg'] else 1.05
            else: tk_ = find(c['id'], key, after=aft); aft = tk_; st = tk_ - 0.45; du = 1.2
            SEG.append((st, du, fn(c), 0.012 if key == 't0' else 0.004))
    elif x['kind_'] == 'b':
        isos = [m['iso'] for m in x['members']]
        n = len(isos); cols = n if n <= 5 else (n + 1) // 2; rows = (n + cols - 1) // cols
        top = 1050 - rows * 176 - 16; avail = top - 110
        bs = np.array([mbox(i) for i in isos]); b = (bs[:, 0].min(), bs[:, 1].min(), bs[:, 2].max(), bs[:, 3].max())
        w = max((b[2] - b[0]) * W / 1450, (b[3] - b[1]) * W / (avail * 0.85), 900.0); s_ = w / W
        cyc = (b[1] + b[3]) / 2 - ((110 + top) / 2 - H / 2) * s_
        SEG.append((x['t0'] - 0.6, 1.25, ((b[0] + b[2]) / 2 - 60 * s_, cyc, w), 0.003))
    elif x['kind_'] == 'g':
        isos = [i for i in x['isos'] if i not in ('KIR', 'TUV', 'FJI', 'WSM', 'TON', 'MDV', 'SYC', 'MUS', 'COM', 'CPV', 'STP', 'BHR')] or x['isos']
        SEG.append((x['t0'] - 0.6, 1.3, view_box(isos, 1.35, up=-60, minw=1500.0), 0.004))
    elif x['type'] == 'suiza': SEG.append((x['t0'] - 0.5, 1.2, view_box(['CHE'], 2.4, up=-80, minw=900), 0.004))
    elif x['type'] == 'india': SEG.append((x['t0'] - 0.5, 1.2, view_box(['IND'], 2.0, up=-120), 0.003))
    elif x['type'] == 'ven': SEG.append((x['t0'] - 0.5, 1.2, view_box(['VEN'], 2.2, up=-120), 0.003))
    elif x['type'] == 'africa': SEG.append((x['t0'] - 0.5, 1.4, view_box(['EGY', 'ZAF', 'MAR', 'SOM', 'SEN'], 1.15, up=-40), 0.003))
    elif x['type'] == 'rank': SEG.append((x['t0'] - 0.5, 1.6, (10450.0, 4500.0, 15400.0), 0.003))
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
def cam_eval_hold(k, t):
    t0, dur, tgt, push = SEG[k]
    if k == 0: return (tgt[0], tgt[1], tgt[2] * (1 - push * t))
    if t >= t0 + dur: return (tgt[0], tgt[1], tgt[2] * (1 - push * min(t - t0 - dur, 25)))
    return cam_at(t - 1e-6)

# ------------------------------------------------------------------ fronteras
POINTS = {'NLD': (-63.06, 18.07), 'GIB': (-5.35, 36.14), 'MCO': (7.42, 43.74), 'AND': (1.55, 42.55), 'VAT': (12.45, 41.90), 'SMR': (12.46, 43.94), 'LIE': (9.55, 47.14)}
def pt_scr(lon, lat, cam):
    x, y = ee.to_px(lon, lat); return to_scr(float(x), float(y), cam)
def nb_anchor(geo, cam):
    if geo in POINTS and (geo == 'NLD' or tiny(geo, cam)): return pt_scr(*POINTS[geo], cam), True
    return label_scr(geo, cam), False

# ------------------------------------------------------------------ HUD
DARK = (17, 22, 30); CREAM = (255, 248, 230); INK = (28, 30, 36); YEL = (255, 206, 40)
def name_tag(d, base, x, y, name, iso2, a, u=1.0, fs=20):
    f = font(fs); tw = f.getlength(name) + 60
    x0 = min(max(14, x - tw / 2), 1600 - tw); y0 = min(max(100, y), 930)
    if u < 1: tw2 = tw * max(0.05, u)
    else: tw2 = tw
    d.rounded_rectangle((x0, y0, x0 + tw2, y0 + 36), 10, fill=DARK + (int(235 * a),), outline=(255, 214, 40, int(220 * a)), width=2)
    if u > 0.7:
        im = flag_small(iso2, 32, 24, 4); paste_c(base, im, x0 + 24, y0 + 18, a)
        txt(d, (x0 + 46, y0 + 18), name, f, (255, 255, 255, int(255 * a)), 'lm')
@lru_cache(2048)
def num_badge(n, R):
    R = max(6, int(R)); S3 = 3; r = R * S3; col = CAT[cat_of(n)][1]; lab = tshort(n)
    fs = int(r * (0.95 if len(lab) <= 3 else 0.62 if len(lab) <= 4 else 0.52))
    im = Image.new('RGBA', (2 * r + 10 * S3, 2 * r + 12 * S3), (0, 0, 0, 0)); d = ImageDraw.Draw(im); o = 5 * S3
    d.ellipse((o + 2 * S3, o + 4 * S3, o + 2 * r + 2 * S3, o + 2 * r + 4 * S3), fill=(0, 0, 0, 80))
    d.ellipse((o, o, o + 2 * r, o + 2 * r), fill=(255, 255, 255, 255), outline=col + (255,), width=max(2, int(r * 0.16)))
    txt(d, (o + r, o + r + S3), lab, font(fs), tuple(int(v * 0.85) for v in col), 'mm')
    return im.resize((im.width // S3, im.height // S3), Image.LANCZOS)
COBY = {c['iso']: c for c in CT}
def cur_item(t):
    c = None
    for x in ITEMS:
        if t >= x['t0'] - 0.12: c = x
    return c
def hud(t, base, cam):
    a_h = ease((t - T_START + 0.45) / 0.45) * (1 - ease((t - T_END) / 0.5))
    if a_h <= 0.01: return
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
    done = sum(1 for c in CT if t >= c['pill']) + sum(sum(1 for i in g['isos'] if t >= g['times'][i]) for g in GR)
    shadow_box(lay, (560, 22, 1360, 86), 16, DARK, 235, (255, 255, 255, 50), 2)
    burger(dl, 615, 52, 1.0)
    txt(dl, (650, 50), '¿CUÁNTO TRABAJAS POR UN BIG MAC?', font(28), (255, 255, 255), 'lm')
    txt(dl, (1342, 50), f'/ {NCO}', font(21, 'SemiBold'), (200, 205, 215), 'rm')
    txt(dl, (1284, 50), str(done), font(31), YEL, 'rm')
    dl.rounded_rectangle((650, 72, 1342, 77), 3, fill=(255, 255, 255, 40))
    dl.rounded_rectangle((650, 72, 650 + max(6, 692 * done / NCO), 77), 3, fill=YEL + (255,))
    main, dm = lay, dl
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
    # lista de los próximos (solo países con frase propia y ráfagas)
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
        x = seq[k]; cur_row = (j == 0)
        fill = CREAM if cur_row else DARK
        dl.rounded_rectangle((1620, y, 1890, y + 42), 10, fill=fill + (int((245 if cur_row else 215) * al),), outline=(255, 255, 255, int(60 * al)), width=2)
        if x['kind_'] == 'c':
            fl = flag_small(x['iso2'], 38, 28, 4); nm = x['name'].upper()
        else:
            fl = flag_small(G[(x['members'][0]['iso'] if x['kind_'] == 'b' else x['isos'][0])]['iso2'], 38, 28, 4)
            nm = x['title']
        if al < 1: fl = fl.copy(); fl.putalpha(fl.getchannel('A').point(lambda v: int(v * al)))
        lay.alpha_composite(fl, (1632, int(y + 7)))
        fsz = 21
        while fsz > 11 and font(fsz).getlength(nm) > 175: fsz -= 1
        txt(dl, (1680, y + 21), nm, font(fsz), (INK if cur_row else (255, 255, 255)) + (int(255 * al),), 'lm')
    # contadores por categoría
    counts = [0] * 5; pops = [-9.0] * 5
    for c in CT:
        if t >= c['pill']: counts[c['cat']] += 1; pops[c['cat']] = max(pops[c['cat']], c['pill'])
    for g in GR:
        for i in g['isos']:
            if t >= g['times'][i]: counts[4] += 1; pops[4] = max(pops[4], g['times'][i])
    for i, (lab, col, _) in enumerate(CAT + [(GCAT[0], GCAT[1], '')]):
        x0 = 18 + i * 92; y0 = 958
        sc = 1 + 0.25 * math.sin(math.pi * min(1, max(0, (t - pops[i]) / 0.35)))
        def box(l, ox, oy, i=i, col=col, lab=lab):
            dd = ImageDraw.Draw(l)
            dd.rounded_rectangle((ox, oy + 5, ox + 84, oy + 101), 14, fill=(0, 0, 0, 80))
            dd.rounded_rectangle((ox, oy, ox + 84, oy + 96), 14, fill=CREAM + (255,), outline=col + (255,), width=4)
            txt(dd, (ox + 42, oy + 40), str(counts[i]), font(44), tuple(int(v * 0.85) for v in col), 'mm', 2, (40, 30, 20))
            fs = 14 if len(lab) < 8 else 12
            while fs > 8 and font(fs).getlength(lab) > 76: fs -= 1
            txt(dd, (ox + 42, oy + 79), lab, font(fs), (70, 70, 80), 'mm')
        scaled_layer(lay, box, (x0, y0, x0 + 84, y0 + 96), sc)
    # tarjeta del país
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
            while fsz > 20 and font(fsz).getlength(nm) > 520: fsz -= 1
            txt(dd, (ox + 124, oy + 30), nm, font(fsz), INK, 'lm')
            sb = c['sub']; fs2 = 22
            while fs2 > 14 and font(fs2, 'SemiBold').getlength(sb) > 570: fs2 -= 1
            txt(dd, (ox + 126, oy + 68), sb, font(fs2, 'SemiBold'), (120, 120, 130), 'lm')
            if t >= c['tnum'] - 0.05:
                col = CAT[c['cat']][1]; u = back((t - c['tnum'] + 0.05) / 0.3)
                big, unit = tsplit(c['n'])
                def pill(l2, ox2, oy2):
                    d2 = ImageDraw.Draw(l2)
                    d2.rounded_rectangle((ox2, oy2, ox2 + 170, oy2 + 74), 16, fill=col + (255,), outline=(255, 255, 255, 255), width=3)
                    fb = 52
                    while fb > 30 and font(fb).getlength(big) > 104: fb -= 2
                    txt(d2, (ox2 + 62, oy2 + 38), big, font(fb), (255, 255, 255), 'mm', 3, tuple(int(v * 0.5) for v in col))
                    txt(d2, (ox2 + 140, oy2 + 39), unit, font(18 if len(unit) < 4 else 15), (255, 255, 255), 'mm')
                scaled_layer(l, pill, (ox + 715, oy + 9, ox + 885, oy + 83), max(0.01, u))
            else:
                dd.rounded_rectangle((ox + 790, oy + 26, ox + 860, oy + 66), 12, fill=(225, 220, 205, 255), outline=(150, 145, 135, 255), width=2)
                for q in range(3):
                    ph = (t * 3 + q * 0.33) % 1
                    dd.ellipse((ox + 806 + q * 16 - 4, oy + 46 - 4 - 3 * math.sin(ph * math.pi), ox + 806 + q * 16 + 4, oy + 46 + 4 - 3 * math.sin(ph * math.pi)), fill=(90, 90, 100, 255))
        ap_out = 1 - ease((t - c['t1'] + 0.25) / 0.25)
        scaled_layer(lay, card, (530, 966, 1430, 1058), (0.85 + 0.15 * min(1, pc) if pc < 1 else 1.0), ap_out)
        if c['tfact'] and t >= c['tfact'] - 0.05 and c.get('chip'):
            u = back((t - c['tfact'] + 0.05) / 0.35)
            s2 = c['chip']; f2 = font(30); w2 = f2.getlength(s2) + 60
            def ch(l, ox, oy):
                dd = ImageDraw.Draw(l)
                dd.rounded_rectangle((ox, oy + 5, ox + w2, oy + 61), 20, fill=(0, 0, 0, 90))
                dd.rounded_rectangle((ox, oy, ox + w2, oy + 56), 20, fill=YEL + (255,), outline=(255, 255, 255, 255), width=4)
                txt(dd, (ox + w2 / 2, oy + 29), s2, f2, INK, 'mm')
            scaled_layer(lay, ch, (960 - w2 / 2, 886, 960 + w2 / 2, 942), max(0.01, u), ap_out)
    # se oculta en ráfagas, grupos y escenas especiales
    a_sp = 0.0
    for x in (at(SPS, t), at(GR, t), at(BU, t)):
        if x: a_sp = max(a_sp, ease((t - x['t0'] + 0.3) / 0.35) * (1 - ease((t - x['t1']) / 0.35)))
    if a_sp > 0.01:
        # los contadores se quedan; el resto (lista, tarjeta) se esconde
        pass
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
def burst_hud(t, base, cam):
    b = at(BU, t)
    if not b: return
    fade = ease((t - b['t0'] + 0.3) / 0.4) * (1 - ease((t - b['t1']) / 0.4))
    if fade <= 0.01: return
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    badge(lay, t, b['t0'], b['title'])
    mem = b['members']; n = len(mem)
    cols = n if n <= 5 else (n + 1) // 2; rows = (n + cols - 1) // cols
    cw, ch = (300, 176) if cols <= 4 else (214, 176)
    CXB = 1000 if cols <= 4 else 1045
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
        if t < c['pill']:
            txt(d0, (cx, cy + 14), '?', font(54), (120, 125, 140), 'mm')
        else:
            u = back((t - c['pill']) / 0.3); tpill(lay, cx, cy + 16, c['n'], max(0.02, u))
    if fade < 1: lay.putalpha(lay.getchannel('A').point(lambda v: int(v * fade)))
    base.alpha_composite(lay)
def group_hud(t, base):
    g = at(GR, t)
    if not g: return
    fade = ease((t - g['t0'] + 0.3) / 0.4) * (1 - ease((t - g['t1']) / 0.4))
    if fade <= 0.01: return
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    badge(lay, t, g['t0'], g['title'])
    isos = g['isos']; n = len(isos); per = min(n, 13); rows = (n + per - 1) // per
    def pn(l, ox, oy):
        dd = ImageDraw.Draw(l); hh = 70 + rows * 50
        card_bg(dd, ox, oy, 1000, hh)
        txt(dd, (ox + 30, oy + 36), f'{n} PAÍS' + ('ES' if n > 1 else ''), font(34), INK, 'lm')
        txt(dd, (ox + 970, oy + 36), g['region'], font(24), (120, 120, 130), 'rm')
        for j, iso in enumerate(isos):
            ap = min(1, max(0, (t - g['times'][iso] + 0.1) / 0.25))
            if ap <= 0: continue
            r_, c_ = divmod(j, per)
            fl = flag_small(G[iso]['iso2'], 56, 42, 5)
            if ap < 1: fl = fl.copy(); fl.putalpha(fl.getchannel('A').point(lambda v: int(v * ap)))
            l.alpha_composite(fl, (ox + 30 + c_ * 72, oy + 64 + r_ * 50))
    hh = 70 + rows * 50
    panel(lay, (495, 1040 - hh, 1495, 1040), pn, ease((t - g['t0'] + 0.2) / 0.35))
    if fade < 1: lay.putalpha(lay.getchannel('A').point(lambda v: int(v * fade)))
    base.alpha_composite(lay)

# ------------------------------------------------------------------ escenas especiales
RANK = [('AUS', 'australia'), ('DNK', 'dinamarca'), ('CHE', 'suiza'), ('NZL', 'nueva'), ('NOR', 'noruega'), ('LUX', 'luxemburgo'), ('TWN', 'taiwan'), ('NLD', 'paises'), ('GBR', 'reino'), ('IRL', 'irlanda')]
MINS = {c['iso']: c['n'] for c in CT}
HVEN = MINS['VEN'] // 60
def rank_t(lid, key): return find(lid, key, k=1 if key == 'paises' else 0)
AFR4 = [('EGY', 'egipto'), ('MAR', 'marruecos'), ('ZAF', 'sudafrica'), ('MUS', 'mauricio')]
def special_map(t, sp, img, cam):
    fade = ease((t - sp['t0'] + 0.3) / 0.4) * (1 - ease((t - sp['t1']) / 0.4)); faces = []
    one = {'suiza': 'CHE', 'india': 'IND', 'ven': 'VEN'}.get(sp['type'])
    if one and on_screen(one, cam):
        P_ = poly_screen(one, cam); flag_fill(img, one, cam, fade, mask_of(P_)); stroke(img, P_, (15, 18, 24), 5, 0.55 * fade); stroke(img, P_, (255, 214, 40), 3, fade, 0.9 * fade)
        faces.append((one, fade, sp['t0']))
    if sp['type'] == 'africa':
        for iso, key in AFR4:
            tt = find(sp['id'], key, after=sp['t0'] + 1.0); a = fade * ease((t - tt) / 0.4)
            if a > 0.01 and on_screen(iso, cam):
                P_ = poly_screen(iso, cam); flag_fill(img, iso, cam, a, mask_of(P_)); stroke(img, P_, (255, 214, 40), 3, a, 0.9 * a)
                if iso != 'MUS': faces.append((iso, a, tt))
    if sp['type'] == 'rank':
        for iso, key in RANK:
            tt = rank_t(sp['id'], key); a = fade * ease((t - tt) / 0.4)
            if a > 0.01 and on_screen(iso, cam):
                P_ = poly_screen(iso, cam); flag_fill(img, iso, cam, a, mask_of(P_)); stroke(img, P_, (255, 214, 40), 3, a, 0.9 * a)
                if iso in ('AUS', 'CAN'): faces.append((iso, a, tt))
    return faces
def special_hud(t, base, cam):
    sp = at(SPS, t)
    if not sp: return
    fade = ease((t - sp['t0'] + 0.3) / 0.4) * (1 - ease((t - sp['t1']) / 0.4))
    if fade <= 0.01: return
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
    badge(lay, t, sp['t0'], sp['title'])
    if sp['type'] == 'suiza':
        tk = find(sp['id'], 'caro')
        def pn(l, ox, oy):
            dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 700, 220)
            l.alpha_composite(flag_small('ch', 96, 96, 10), (ox + 34, oy + 34))
            burger(dd, ox + 82, oy + 178, 1.6)
            txt(dd, (ox + 170, oy + 60), 'EL BIG MAC MÁS CARO', font(38), INK, 'lm')
            txt(dd, (ox + 170, oy + 102), 'DEL MUNDO', font(38), INK, 'lm')
            txt(dd, (ox + 170, oy + 170), '9,04 $', font(72), (225, 60, 60), 'lm', 4, (255, 255, 255))
            txt(dd, (ox + 420, oy + 176), '(7,30 FRANCOS)', font(24, 'SemiBold'), (120, 120, 130), 'lm')
        panel(lay, (610, 760, 1310, 980), pn, back((t - tk + 0.2) / 0.4))
    if sp['type'] == 'india':
        tj = find(sp['id'], 'jornada'); tb = find(sp['id'], 'big'); tn = find(sp['id'], 'da', after=tb)
        def pn(l, ox, oy):
            dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 860, 250)
            u1 = ease((t - tj) / 0.6); u2 = ease((t - tb) / 0.6)
            txt(dd, (ox + 40, oy + 62), '1 DÍA DE TRABAJO (8 H)', font(30), INK, 'lm')
            dd.rounded_rectangle((ox + 400, oy + 40, ox + 400 + 230 * 178 / 236 * u1, oy + 86), 12, fill=(240, 140, 30, 255))
            if u1 > 0.5: txt(dd, (ox + 410 + 230 * 178 / 236 * u1, oy + 63), '178 RUPIAS', font(32), (200, 100, 20), 'lm')
            burger(dd, ox + 64, oy + 150, 1.3)
            txt(dd, (ox + 100, oy + 150), '1 BIG MAC', font(30), INK, 'lm')
            if u2 > 0:
                dd.rounded_rectangle((ox + 400, oy + 128, ox + 400 + 230 * u2, oy + 174), 12, fill=(225, 60, 60, 255))
                if u2 > 0.5: txt(dd, (ox + 410 + 230 * u2, oy + 151), '236 RUPIAS', font(32), (190, 40, 40), 'lm')
            if t >= tn:
                ap = back((t - tn) / 0.35)
                if ap > 0.05: txt(dd, (ox + 400, oy + 216), '¡NO LLEGA!', font(int(40 * min(1.2, ap))), (225, 60, 60), 'lm', 3, (255, 255, 255))
        panel(lay, (530, 740, 1390, 990), pn, back((t - sp['t0'] - 0.2) / 0.4))
    if sp['type'] == 'ven':
        tb = find(sp['id'], 'bonos'); ts = find(sp['id'], 'sueldo')
        def pn(l, ox, oy):
            dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 820, 220)
            l.alpha_composite(flag_small('ve', 84, 63, 8), (ox + 30, oy + 30))
            txt(dd, (ox + 136, oy + 62), 'SUELDO MÍNIMO OFICIAL', font(30), INK, 'lm')
            dd.rounded_rectangle((ox + 136, oy + 92, ox + 150, oy + 122), 6, fill=(225, 60, 60, 255))
            txt(dd, (ox + 164, oy + 107), '130 Bs al mes', font(26, 'SemiBold'), (120, 120, 130), 'lm')
            u = ease((t - tb) / 0.7)
            if u > 0:
                txt(dd, (ox + 136, oy + 160), '+ BONOS', font(30), INK, 'lm')
                dd.rounded_rectangle((ox + 300, oy + 140, ox + 300 + 470 * u, oy + 182), 12, fill=(46, 170, 90, 255))
                if t >= ts: txt(dd, (ox + 310, oy + 161), 'MUCHO MÁS QUE EL SUELDO', font(24), (255, 255, 255), 'lm')
        panel(lay, (550, 760, 1370, 980), pn, back((t - sp['t0'] - 0.2) / 0.4))
    if sp['type'] == 'africa':
        t54 = find(sp['id'], 'cincuenta'); t4 = find(sp['id'], 'cuatro', after=t54 + 0.3)
        def pn(l, ox, oy):
            dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 560, 330)
            if t >= t54 - 0.1: txt(dd, (ox + 280, oy + 56), '54 PAÍSES EN ÁFRICA', font(38), INK, 'mm')
            if t >= t4 - 0.1:
                txt(dd, (ox + 280, oy + 120), "SOLO 4 CON McDONALD'S", font(36), (225, 60, 60), 'mm')
            for j, (iso, key) in enumerate(AFR4):
                tt = find(sp['id'], key, after=sp['t0'] + 1.0); ap = back((t - tt) / 0.3)
                if ap <= 0.02: continue
                x = ox + 70 + j * 140
                fl = flag_small(G[iso]['iso2'], max(2, int(96 * ap)), max(2, int(72 * ap)), 8); paste_c(l, fl, x + 20, oy + 210)
                txt(dd, (x + 20, oy + 280), NAME_ES[iso].upper(), font(20), INK, 'mm')
        panel(lay, (60, 330, 620, 660), pn, back((t - sp['t0'] - 0.2) / 0.4))
    if sp['type'] == 'rank':
        def pn(l, ox, oy):
            dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 760, 520)
            for j, (iso, key) in enumerate(RANK):
                tt = rank_t(sp['id'], key); u = ease((t - tt) / 0.5)
                if u <= 0: continue
                n = MINS[iso]; y = oy + 22 + j * 49
                txt(dd, (ox + 36, y + 22), f'{j + 1}', font(28), (120, 120, 130), 'mm')
                l.alpha_composite(flag_small(G[iso]['iso2'], 48, 36, 5), (ox + 66, y + 4))
                txt(dd, (ox + 128, y + 22), NAME_ES[iso].upper(), font(24), INK, 'lm')
                bw = 250 * n / 30 * u; col = CAT[cat_of(n)][1]
                dd.rounded_rectangle((ox + 400, y + 6, ox + 400 + bw, y + 38), 10, fill=col + (255,))
                txt(dd, (ox + 410 + bw, y + 22), f'{n} MIN', font(26), tuple(int(v * 0.8) for v in col), 'lm')
        panel(lay, (40, 220, 800, 740), pn, back((t - sp['t0'] - 0.3) / 0.4))
    if fade < 1: lay.putalpha(lay.getchannel('A').point(lambda v: int(v * fade)))
    base.alpha_composite(lay)

# ------------------------------------------------------------------ gancho
def hook_map(t, img, cam):
    faces = []
    for iso, a0_, a1_ in (('AUS', T_AUS - 0.15, T_IND - 0.3), ('IND', T_IND - 0.15, L['h3']['t0'] + 0.6)):
        if a0_ <= t <= a1_ + 0.4:
            a = fio(t, a0_, a1_, 0.3, 0.35)
            P_ = poly_screen(iso, cam); flag_fill(img, iso, cam, a, mask_of(P_))
            stroke(img, P_, (15, 18, 24), 5, 0.55 * a); stroke(img, P_, (255, 214, 40), 3, a, 0.9 * a)
            faces.append((iso, a, a0_ + 0.15))
    return faces
def fio(t, a, b, fi=0.3, fo=0.3): return ease((t - a) / fi) * (1 - ease((t - b) / fo))
def hook_hud(t, base, cam, faces):
    if t > T_START + 0.5: return
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    ws = L['h1']['words']
    shrink = ease((t - L['h2']['t0'] + 0.1) / 0.7); gone = ease((t - T_AUS + 0.35) / 0.4)
    if gone < 1:
        for li, (s_, w0, col, sz) in enumerate([('¿CUÁNTO TRABAJAS', 0, (255, 255, 255), 96), ('POR UN BIG MAC?', 9, YEL, 112)]):
            tw = ws[min(w0, len(ws) - 1)]['s'] if ws else 0
            u = back((t - tw + 0.15) / 0.4)
            if u <= 0: continue
            sc = (1 - 0.45 * shrink) * (0.6 + 0.4 * min(1.2, u))
            y = (520 - 360 * shrink) + li * 125 * (1 - 0.45 * shrink)
            def tl(l, ox, oy, s_=s_, col=col, sz=sz): txt(ImageDraw.Draw(l), (ox + 700, oy + 70), s_, font(sz), col, 'mm', 9, (14, 18, 26))
            scaled_layer(lay, tl, (960 - 700, y - 70, 960 + 700, y + 70), max(0.01, sc), (1 - gone))
    for iso, a, tt in faces:
        x, y = label_scr(iso, cam)
        fl = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        face(fl, x, y, 32 * max(0.01, back((t - tt) / 0.4)), t, look=(0.3, -0.1), blink_seed=len(iso), mood='shock' if iso == 'IND' else 'ok')
        if a < 1: fl.putalpha(fl.getchannel('A').point(lambda v: int(v * a)))
        lay.alpha_composite(fl)
        tp = T_20 if iso == 'AUS' else T_10
        u = back((t - tp + 0.05) / 0.35)
        if u > 0: tpill(lay, x, y + 120, 19 if iso == 'AUS' else 637, max(0.02, u * 1.2), a)
    if T_PAIS3 - 0.2 <= t <= T_PP:
        a = fio(t, T_PAIS3 - 0.2, T_PP - 0.3, 0.3, 0.3)
        p1 = label_scr('VEN', cam)
        shock = t >= T_MAS
        # vecinos curiosos mirando a Venezuela; con «más de dos años» se asustan
        for j, iso in enumerate(('COL', 'GUY', 'BRA', 'ECU', 'PER')):
            tt = T_PAIS3 + 0.25 + 0.18 * j; u = back((t - tt) / 0.35)
            if u <= 0: continue
            x, y = label_scr(iso, cam)
            if not (-50 < x < W + 50 and 40 < y < H - 40): continue
            dx, dy = p1[0] - x, p1[1] - y; nn = max(1.0, (dx * dx + dy * dy) ** 0.5)
            jy = -10 * abs(np.sin((t - T_MAS) * 18)) * (1 - ease((t - T_MAS) / 0.8)) if shock else 0
            fl = Image.new('RGBA', (W, H), (0, 0, 0, 0))
            face(fl, x, y + jy, 22 * max(0.01, u), t, look=(dx / nn, dy / nn), blink_seed=j * 0.7, mood='shock' if shock else 'ok')
            if a < 1: fl.putalpha(fl.getchannel('A').point(lambda v: int(v * a)))
            lay.alpha_composite(fl)
            ch = '!' if shock else '?'; ub = back((t - (T_MAS + 0.06 * j if shock else tt + 0.2)) / 0.3)
            if ub > 0:
                def bb(l, ox, oy, ch=ch):
                    dd = ImageDraw.Draw(l); dd.ellipse((ox, oy, ox + 56, oy + 56), fill=(255, 255, 255, 255), outline=(20, 20, 24, 255), width=3)
                    dd.polygon([(ox + 14, oy + 48), (ox + 8, oy + 66), (ox + 28, oy + 54)], fill=(255, 255, 255, 255))
                    txt(dd, (ox + 28, oy + 29), ch, font(38), (225, 60, 60) if ch == '!' else INK, 'mm')
                scaled_layer(lay, bb, (x + 18, y - 98 + jy, x + 74, y - 42 + jy), max(0.02, ub), a)
        # caja «¿DÓNDE?» que late
        u = back((t - T_PAIS3) / 0.35)
        if u > 0:
            def q(l, ox, oy):
                dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 200, 200, DARK, YEL, 5)
                txt(dd, (ox + 100, oy + 88), '?', font(130), YEL, 'mm'); txt(dd, (ox + 100, oy + 168), '¿DÓNDE?', font(26), (255, 255, 255), 'mm')
            pul = 1 + 0.05 * np.sin((t - T_PAIS3) * 6.5); bob = 8 * np.sin((t - T_PAIS3) * 3.2)
            scaled_layer(lay, q, (p1[0] - 100, p1[1] - 100 + bob, p1[0] + 100, p1[1] + 100 + bob), u * pul, a)
        u2 = back((t - T_ANOS + 0.1) / 0.35)
        if u2 > 0:
            sh = 7 * np.sin((t - T_ANOS) * 40) * (1 - ease((t - T_ANOS) / 0.6))
            tpill(lay, p1[0] + sh, p1[1] + 150, 999999, max(0.02, u2 * 1.25), a)
        # tarjeta: sueldo mínimo -> horas de trabajo -> 1 Big Mac
        uc = back((t - T_SUEL + 0.05) / 0.4)
        if uc > 0:
            def card(l, ox, oy):
                dd = ImageDraw.Draw(l); hh = 130 + 100 * ease((t - T_TRAB + 0.1) / 0.35) + 100 * ease((t - T_MAS + 0.05) / 0.35); card_bg(dd, ox, oy, 560, hh)
                # billete
                bx, by = ox + 34, oy + 34
                dd.rounded_rectangle((bx, by, bx + 92, by + 52), 8, fill=(120, 190, 110, 255), outline=(40, 100, 50, 255), width=3)
                dd.ellipse((bx + 32, by + 12, bx + 60, by + 40), outline=(40, 100, 50, 255), width=3)
                txt(dd, (bx + 46, by + 26), '$', font(22), (40, 100, 50), 'mm')
                txt(dd, (ox + 150, oy + 60), 'SUELDO MÍNIMO', font(34), INK, 'lm')
                txt(dd, (ox + 150, oy + 94), 'OFICIAL', font(24, 'SemiBold'), (120, 120, 130), 'lm')
                ur = ease((t - T_TRAB + 0.1) / 0.35)
                if ur > 0:
                    cx_, cy_ = ox + 80, oy + 178; ang = (t - T_TRAB) * 9.0
                    dd.ellipse((cx_ - 34, cy_ - 34, cx_ + 34, cy_ + 34), fill=(255, 255, 255, 255), outline=INK, width=5)
                    dd.line((cx_, cy_, cx_ + 24 * np.sin(ang), cy_ - 24 * np.cos(ang)), fill=(225, 60, 60), width=4)
                    dd.line((cx_, cy_, cx_ + 15 * np.sin(ang / 12), cy_ - 15 * np.cos(ang / 12)), fill=INK, width=5)
                    hrs = int(HVEN * ease((t - T_TRAB) / max(0.4, T_ANOS + 0.3 - T_TRAB)))
                    txt(dd, (ox + 150, oy + 166), f'{hrs:,}'.replace(',', '.') + ' H', font(54), (225, 60, 60), 'lm')
                    txt(dd, (ox + 152, oy + 206), 'DE TRABAJO', font(24, 'SemiBold'), (120, 120, 130), 'lm')
                ub2 = ease((t - T_MAS + 0.05) / 0.35)
                if ub2 > 0:
                    burger(dd, ox + 80, oy + 272, 1.6)
                    txt(dd, (ox + 150, oy + 272), 'POR 1 BIG MAC', font(36), INK, 'lm')
            scaled_layer(lay, card, (1250, 330, 1810, 660), max(0.02, uc), a)  # crece hacia abajo
    for i, (lab, col, ex) in enumerate(CAT):
        ap = back((t - T_LEG[i]) / 0.38) * (1 - ease((t - T_VAMOS + 0.2) / 0.35))
        if ap <= 0.01: continue
        x = 960 + (i - 1.5) * 345
        def lg(l, ox, oy, lab=lab, col=col, ex=ex):
            dd = ImageDraw.Draw(l)
            dd.rounded_rectangle((ox, oy + 5, ox + 320, oy + 85), 16, fill=(0, 0, 0, 80))
            dd.rounded_rectangle((ox, oy, ox + 320, oy + 80), 16, fill=col + (255,), outline=(255, 255, 255), width=3)
            txt(dd, (ox + 160, oy + 30), lab, font(32), (255, 255, 255), 'mm', 3, tuple(int(c * 0.45) for c in col))
            txt(dd, (ox + 160, oy + 61), ex, font(19, 'SemiBold'), (255, 255, 255), 'mm', 2, tuple(int(c * 0.45) for c in col))
        scaled_layer(lay, lg, (x - 160, 850, x + 160, 930), max(0.01, ap) * 1.05)
    if T_PP - 0.3 <= t <= T_VAMOS:
        a = fio(t, T_PP - 0.3, T_VAMOS - 0.3, 0.3, 0.3)
        txt(d, (960, 470), 'PAÍS POR PAÍS', font(110), YEL + (int(255 * a),), 'mm', 10, (14, 18, 26, int(255 * a)))
    base.alpha_composite(lay)

def ending(t, base):
    if t < T_E1 - 0.3: return
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    a = ease((t - T_E1 + 0.3) / 0.5)
    txt(d, (960, 200), 'RESULTADO FINAL', font(92), YEL, 'mm', 8, (14, 18, 26))
    counts = S['cat']; keys = [('diecisiete', 0), ('veintitres', 0), ('treinta', 0), ('catorce', 0)]
    for j, (lab, col, ex) in enumerate(CAT):
        kk, k = keys[j]; tt = find('e2', kk, k=k) - 0.05
        ap = back((t - tt) / 0.4)
        if ap <= 0: continue
        x = 960 + (j - 1.5) * 330
        def box(l, ox, oy, lab=lab, col=col, j=j, ex=ex):
            dd = ImageDraw.Draw(l)
            dd.rounded_rectangle((ox, oy + 8, ox + 300, oy + 268), 26, fill=(0, 0, 0, 90))
            dd.rounded_rectangle((ox, oy, ox + 300, oy + 260), 26, fill=CREAM + (255,), outline=col + (255,), width=8)
            txt(dd, (ox + 150, oy + 105), str(counts[j]), font(130), tuple(int(v * 0.85) for v in col), 'mm', 4, (40, 30, 20))
            txt(dd, (ox + 150, oy + 200), lab, font(34), INK, 'mm')
            txt(dd, (ox + 150, oy + 236), 'países', font(20, 'SemiBold'), (100, 100, 110), 'mm')
        scaled_layer(lay, box, (x - 150, 330, x + 150, 590), max(0.01, ap))
    ap = back((t - L['e3']['t0']) / 0.45)
    if ap > 0:
        def cta(l, ox, oy):
            dd = ImageDraw.Draw(l)
            dd.rounded_rectangle((ox, oy + 8, ox + 1100, oy + 138), 30, fill=(0, 0, 0, 90))
            dd.rounded_rectangle((ox, oy, ox + 1100, oy + 130), 30, fill=DARK + (240,), outline=(255, 255, 255, 120), width=3)
            txt(dd, (ox + 550, oy + 48), '¿CUÁNTO TRABAJAS TÚ POR UN BIG MAC?', font(48), (255, 255, 255), 'mm')
            txt(dd, (ox + 550, oy + 100), 'Te leo en los comentarios', font(30, 'SemiBold'), YEL, 'mm')
        scaled_layer(lay, cta, (410, 680, 1510, 810), max(0.01, ap))
    if a < 1: lay.putalpha(lay.getchannel('A').point(lambda v: int(v * a)))
    veil = Image.new('RGBA', (W, H), (8, 16, 24, int(95 * a)))
    base.alpha_composite(veil); base.alpha_composite(lay)

# ------------------------------------------------------------------ fotograma
def frame(t):
    cam = cam_at(t); s = cam[2] / W
    img = map_frame(*cam).astype(np.float32)
    sp = at(SPS, t); gr = at(GR, t); bu = at(BU, t)
    # ya contados: color de su categoría
    colL = np.zeros((H, W, 3), np.uint8); mskL = np.zeros((H, W), np.uint8); edges = []; fading = []
    for c in CT:
        if t < c['t1'] - 0.35 or not on_screen(c['iso'], cam): continue
        a_cat = ease((t - c['t1'] + 0.35) / 0.45); P_ = poly_screen(c['iso'], cam)
        if a_cat < 0.999: fading.append((CAT[c['cat']][1], P_, a_cat)); continue
        flat = [r for p_ in P_ for r in p_]
        if flat:
            cv2.fillPoly(colL, flat, CAT[c['cat']][1], lineType=cv2.LINE_8, shift=3); cv2.fillPoly(mskL, flat, 255, lineType=cv2.LINE_AA, shift=3); edges += flat
    for g in GR:
        for iso in g['isos']:
            tt = g['times'][iso]
            if t < tt or not on_screen(iso, cam): continue
            a_g = ease((t - tt) / 0.4); flat = [r for p_ in poly_screen(iso, cam) for r in p_]
            if flat:
                cv2.fillPoly(colL, flat, GREY, lineType=cv2.LINE_8, shift=3); cv2.fillPoly(mskL, flat, int(255 * a_g), lineType=cv2.LINE_AA, shift=3); edges += flat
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
    if gr:
        fade = ease((t - gr['t0'] + 0.3) / 0.4) * (1 - ease((t - gr['t1']) / 0.4))
        fill_many(img, gr['isos'], cam, (255, 255, 255), (0.14 + 0.06 * math.sin(t * 5)) * fade, edge=fade)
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
        for nb in c['nbs']:
            g = nb['geo']
            if t < nb['t'] - 0.05 or g not in G or g in ('NLD',) and c['iso'] == 'FRA': continue
            an = ease((t - nb['t'] + 0.05) / 0.3) * a
            if on_screen(g, cam):
                P_ = poly_screen(g, cam); flag_fill(img, g, cam, 0.6 * an, mask_of(P_)); stroke(img, P_, (255, 255, 255), 1.8, an, 0.3 * an)
        if on_screen(c['iso'], cam):
            P_ = poly_screen(c['iso'], cam); M = mask_of(P_)
            flag_fill(img, c['iso'], cam, a, M); stroke(img, P_, (15, 18, 24), 5, 0.55 * a); stroke(img, P_, (255, 255, 255), 2.2, a, 0.6 * a)
        for nb in c['nbs']:
            if t >= nb['t'] - 0.05: draw_border(img, c['iso'] if nb['geo'] not in ('GIB',) else 'ESP', nb['geo'] if nb['geo'] != 'GIB' else 'GBR', cam, ease((t - nb['t'] + 0.05) / 0.7), a)
        act = (c, a)
    base = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert('RGBA')
    # números de los ya contados sobre el mapa
    hs = min(26, max(10, 46 / s))
    for c in CT:
        if c['t1'] > t or (act and act[0] is c) or not on_screen(c['iso'], cam, 50): continue
        x, y = label_scr(c['iso'], cam); u = ease((t - c['t1'] + 0.05) / 0.35)
        paste_c(base, num_badge(c['n'], hs * (1 + 0.8 * (1 - u))), x, y)
    if act:
        c, a = act
        d = ImageDraw.Draw(base)
        for nb in c['nbs']:
            if t < nb['t'] - 0.05 or t - nb['t'] > 2.2 and nb['iso'] not in ('BRA', 'SUR', 'NLD'): continue
            g = nb['geo']; u = back((t - nb['t'] + 0.05) / 0.35)
            (x, y), isp = nb_anchor(g, cam)
            if not (-50 < x < W + 50 and -50 < y < H + 50): continue
            nm = NAME_ES.get(nb['iso'], nb['iso']).upper() + (' (SAN MARTÍN)' if g == 'NLD' and c['iso'] == 'FRA' else ' (GIBRALTAR)' if g == 'GIB' and nb['iso'] == 'GBR' else '')
            if isp:
                rr = 16 + 5 * math.sin(t * 5); d.ellipse((x - rr, y - rr, x + rr, y + rr), outline=(255, 214, 40, int(255 * a)), width=4)
                name_tag(d, base, x, y + 26, nm, G[nb['iso'] if nb['iso'] != 'SAH' else 'SAH']['iso2'] or 'un', a, u)
            else:
                name_tag(d, base, x, y - 18, nm, G[nb['iso'] if nb['iso'] in G else g]['iso2'] or 'un', a, u)
        x0, y0, x1, y1 = country_screen(c['iso'], cam); fx, fy = label_scr(c['iso'], cam)
        talk = 0.0; tk = c['talk']
        lk = (0.25 * math.sin(t * 0.9), 0.1)
        fl = Image.new('RGBA', (W, H), (0, 0, 0, 0)); pa = back((t - c['t0'] + 0.1) / 0.45)
        if tiny(c['iso'], cam):
            dfl = ImageDraw.Draw(fl); rr = 26 + 6 * math.sin(t * 4)
            dfl.ellipse((fx - rr, fy - rr, fx + rr, fy + rr), outline=(255, 255, 255, 255), width=4)
            dfl.ellipse((fx - rr - 4, fy - rr - 4, fx + rr + 4, fy + rr + 4), outline=(15, 18, 24, 160), width=2)
            bx, by = fx + 150, fy - 120
            if bx > 1450: bx = fx - 150
            if by < 200: by = fy + 120
            dfl.line((fx + (bx - fx) * 0.2, fy + (by - fy) * 0.2, bx - (bx - fx) * 0.35, by - (by - fy) * 0.35), fill=(255, 255, 255, 255), width=4)
            R0 = 62 * max(0.01, pa); ball = countryball(c['iso2'], max(4, int(R0)))
            fl.alpha_composite(ball, (int(bx - ball.width / 2), int(by - ball.height / 2)))
            face(fl, bx, by - R0 * 0.05, R0 * 0.36, t, look=lk, blink_seed=c['idx'] * 1.3)
            y0, x0, x1 = by - R0 - 10, bx - R0, bx + R0
        elif -100 < fx < W + 100 and -100 < fy < H + 100:
            R = max(14, min(46, 0.09 * min(x1 - x0, y1 - y0)))
            face(fl, fx, fy, R * max(0.01, pa), t, look=lk, blink_seed=c['idx'] * 1.3)
        if tk and tk['t0'] - 0.3 <= t <= tk['t1'] + 0.6:   # habla una bolita
            who = S['lines'][tk['id']]['who']
            if who == c['iso']: bx, by = (fx, fy)
            elif who == 'BRA': bx, by = pt_scr(-52.6, 1.2, cam)
            else: bx, by = label_scr(who, cam)
            talk = min(1.0, vox_env(t) * 9) if tk['t0'] <= t <= tk['t1'] else 0
            if who != c['iso']: face(fl, bx, by, 34, t, talk=talk, look=(0.5, -0.3), blink_seed=3.3)
        if a < 1: fl.putalpha(fl.getchannel('A').point(lambda v: int(v * a)))
        base.alpha_composite(fl)
        if tk and tk['t0'] - 0.3 <= t <= tk['t1'] + 0.6 and who == c['iso']:
            fl2 = Image.new('RGBA', (W, H), (0, 0, 0, 0))
            R = max(14, min(46, 0.09 * min(x1 - x0, y1 - y0)))
            face(fl2, fx, fy, R, t, talk=talk, look=(0.6, -0.2), blink_seed=c['idx'] * 1.3); base.alpha_composite(fl2)
        if tk and tk['t0'] - 0.05 <= t <= min(tk['t1'] + 0.7, c['t1'] - 0.3):
            bubble(base, script_words(tk['id']), t, (bx + 40, by - 30))
        if c['iso'] == 'ESP' and c['tfact'] and t >= c['tfact'] - 0.1:
            a2 = fio(t, c['tfact'] - 0.1, c['t1'] - 0.3, 0.3, 0.3); x, y = pt_scr(-4.30, 35.17, cam)
            rr = 22 + 6 * math.sin(t * 5); d.ellipse((x - rr, y - rr, x + rr, y + rr), outline=(255, 214, 40, int(255 * a2)), width=5)
            name_tag(d, base, x, y + 34, 'PEÑÓN DE VÉLEZ DE LA GOMERA', 'es', a2)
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
        out, f0, f1 = sys.argv[2], int(float(sys.argv[3]) * FPS), int(float(sys.argv[4]) * FPS)
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-crf', '16', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', out], stdin=subprocess.PIPE)
        import time; t0 = time.time()
        for fr in range(f0, f1):
            p.stdin.write(frame(fr / FPS).tobytes())
            if (fr - f0) % 300 == 0: print(fr, f'{(time.time() - t0) / max(1, fr - f0 + 1):.3f} s/f', flush=True)
        p.stdin.close(); p.wait()
