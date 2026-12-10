"""Base del motor v3: línea de tiempo, mapa de relieve con sectores (con rotación), HUD y transiciones."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from core3 import *
from core3 import _rlv, _star, _bez, _shadow_img

# ---------------------------------------------------------------- línea de tiempo
TL = json.load(open(P + 'out/timeline.json'))
TOTAL = TL['total']
LN = {l['id']: l for l in TL['lines']}
def T(i): return LN[i]['s']
def E(i): return LN[i]['e']
def KW(i, word, k=0):
    l = LN[i]; w0 = norm(word); hits = [w for w in l['words'] if w['n'].startswith(w0)]
    if len(hits) > k: return hits[k]['s']
    if hits: return hits[-1]['s']
    raise KeyError(f'{i}: "{word}" no está en «{l["say"]}»')
def KWE(i, word, k=0):
    l = LN[i]; w0 = norm(word); hits = [w for w in l['words'] if w['n'].startswith(w0)]
    return hits[min(k, len(hits) - 1)]['e']

ENV = None
def env_at(t):
    """envolvente de voz (bocas). Con la mezcla real se lee de out/env.npy; si no, se simula."""
    global ENV
    if ENV is None:
        ENV = np.load(P + 'out/env.npy') if os.path.exists(P + 'out/env.npy') else False
    if ENV is not False:
        i = int(t * FPS); return float(ENV[i]) if 0 <= i < len(ENV) else 0.0
    l = line_at(t)
    if not l: return 0.0
    return clamp(0.55 + 0.45 * math.sin(t * 23) * math.sin(t * 7.3 + 1))

def line_at(t):
    for l in TL['lines']:
        if l['s'] - 0.02 <= t <= l['e'] + 0.05: return l
    return None

def talker_at(t):
    l = line_at(t)
    if l and l['sp'] != 'N': return l['sp'], l
    return None, None

def smooth_keys(t, keys, v0=0.0):
    """keys = [(t_ini, valor, dur)]: va de un valor al siguiente con ease. Devuelve el valor en t."""
    v = v0
    for t0, val, dur in keys:
        if t < t0: break
        k = ease((t - t0) / dur) if dur > 0 else 1
        v = v + (val - v) * k
        if k < 1: break
    return v

def back_keys(t, keys, v0=0.0):
    v = v0
    for t0, val, dur in keys:
        if t < t0: break
        k = back((t - t0) / dur) if dur > 0 else 1
        v = v + (val - v) * k
        if (t - t0) < dur: break
    return v

# ---------------------------------------------------------------- países
NAME = {'ARG': 'ARGENTINA', 'GBR': 'REINO UNIDO', 'CHL': 'CHILE', 'NOR': 'NORUEGA', 'FRA': 'FRANCIA', 'NZL': 'NUEVA ZELANDA',
        'AUS': 'AUSTRALIA', 'USA': 'EE. UU.', 'RUS': 'RUSIA', 'TRA': 'TRATADO ANTÁRTICO'}
COL = {'NOR': (196, 30, 58), 'AUS': (0, 150, 75), 'FRA': (40, 90, 200), 'NZL': (35, 35, 48),
       'GBR': (20, 45, 130), 'CHL': (220, 50, 40), 'ARG': (110, 175, 230), 'USA': (60, 59, 110), 'RUS': (0, 57, 166)}
LIGHT = {k: tuple(min(255, int(c * 0.6 + 110)) for c in v) for k, v in COL.items()}
SEVEN = ['GBR', 'ARG', 'CHL', 'NOR', 'AUS', 'NZL', 'FRA']
HOME = {'NOR': (12, -76), 'AUS': (95, -74), 'FRA': (139, -69.5), 'NZL': (175, -83), 'GBR': (-40, -80),
        'ARG': (-52, -70.5), 'CHL': (-80, -76), 'USA': (200, -52), 'RUS': (60, -50)}
CLAIMS = {'NOR': (-20, 44.63), 'AUS1': (44.63, 136), 'FRA': (136, 142), 'AUS2': (142, 160),
          'NZL': (160, 210), 'GBR': (-80, -20), 'CHL': (-90, -53), 'ARG': (-74, -25), 'MBL': (210, 270)}
OWNER0 = {'NOR': 'NOR', 'AUS1': 'AUS', 'FRA': 'FRA', 'AUS2': 'AUS', 'NZL': 'NZL', 'GBR': 'GBR', 'CHL': 'CHL', 'ARG': 'ARG', 'MBL': None}
SLOTS_OF = {'NOR': ['NOR'], 'AUS': ['AUS1', 'AUS2'], 'FRA': ['FRA'], 'NZL': ['NZL'], 'GBR': ['GBR'], 'CHL': ['CHL'], 'ARG': ['ARG']}

# ---------------------------------------------------------------- cámara del mapa: (x, y, escala, giro°)
def lonlat_to_m(lon, lat):
    r = 90 + lat; a = math.radians(lon)
    return (r * math.sin(a), -r * math.cos(a))

def cam_m(lon, lat, s, rot=0.0):
    x, y = lonlat_to_m(lon, lat); return (x, y, s, rot)

def to_scr(cam, mx, my):
    a = math.radians(cam[3]); c, s_ = math.cos(a), math.sin(a)
    dx, dy = mx - cam[0], my - cam[1]
    rx, ry = dx * c - dy * s_, dx * s_ + dy * c
    return (rx * cam[2] + W / 2, ry * cam[2] + H / 2)

def ll_scr(cam, lon, lat): return to_scr(cam, *lonlat_to_m(lon, lat))

def cam_lerp(a, b, k):
    s = math.exp(lerp(math.log(a[2]), math.log(b[2]), k))
    return (lerp(a[0], b[0], k), lerp(a[1], b[1], k), s, lerp(a[3], b[3], k))

def cam_path(t, keys):
    """keys = [(t, cam, dur)] con látigo (se aleja un poco a mitad de un viaje largo)"""
    cur = keys[0][1]
    for t0, cam, dur in keys:
        if t < t0: break
        k = ease((t - t0) / dur) if dur > 0 else 1.0
        if k >= 1: cur = cam; continue
        c = cam_lerp(cur, cam, k)
        dist = math.hypot(cam[0] - cur[0], cam[1] - cur[1]) * min(cur[2], cam[2]) / W
        c = (c[0], c[1], c[2] / (1 + 0.5 * math.log1p(dist) * math.sin(math.pi * k)), c[3])
        return c
    return cur

def drift(cam, t, amt=1.0):
    """movimiento de cámara de mano: nunca está quieta"""
    return (cam[0] + amt * 0.6 * math.sin(t * 0.37) / cam[2] * 20, cam[1] + amt * 0.5 * math.sin(t * 0.29 + 1) / cam[2] * 20,
            cam[2] * (1 + 0.018 * amt * math.sin(t * 0.21)), cam[3] + amt * 0.6 * math.sin(t * 0.17))

def relief_rot(cam):
    xs = (np.arange(W, dtype=np.float32) + 0.5 - W / 2) / cam[2]
    ys = (np.arange(H, dtype=np.float32) + 0.5 - H / 2) / cam[2]
    RX, RY = np.meshgrid(xs, ys)
    a = math.radians(cam[3]); c, s_ = math.cos(a), math.sin(a)
    MX = RX * c + RY * s_ + cam[0]; MY = -RX * s_ + RY * c + cam[1]
    r = np.hypot(MX, MY)
    out = None
    for im, ppd, rmax in _rlv():
        if out is not None and cam[2] < ppd * 0.55: break
        smp = cv2.remap(im, ((MX + rmax) * ppd - 0.5).astype(np.float32), ((MY + rmax) * ppd - 0.5).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        if out is None:
            k = np.clip((r - 178) / 6, 0, 1)[..., None]; out = smp * (1 - k) + OUTER * k
        else:
            k = np.clip((rmax - 2 - r) / 3, 0, 1)[..., None]; out = out * (1 - k) + smp * k
    return out, MX, MY

# ---------------------------------------------------------------- estado de los sectores
SHOW = {}      # slot -> t en que se revela (barrido)
CONQ = []      # (t0, dur, slot, nuevo dueño)
FLASH = []     # (t0, t1, slots) parpadeo
RESET = [1e9]  # el Tratado devuelve las reclamaciones originales
FREEZE = [1e9]
def slot_state(slot, t):
    own = OWNER0[slot]; new = None; prog = 0.0
    if t >= RESET[0]: return own, None, 0.0
    for t0, dur, s, o in CONQ:
        if s != slot or t < t0: continue
        if t >= t0 + dur: own = o
        else: new = o; prog = ease((t - t0) / dur)
    return own, new, prog

def owner_of(slot, t): return slot_state(slot, t)[0]

def draw_map(t, cam, dim=0.0, sat=1.0):
    """mapa de relieve + sectores + costa. Devuelve PIL RGB"""
    arr, MX, MY = relief_rot(cam)
    # tierra (Antártida) en baja resolución para la opacidad de los sectores
    S = 2
    big = Image.new('L', (W // S, H // S), 0); bd = ImageDraw.Draw(big)
    for ring in GEO_ANT + GEO_SHELF:
        pts = [to_scr(cam, x, y) for x, y in ring[::2].tolist()]
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
        if max(xs) < -50 or min(xs) > W + 50 or max(ys) < -50 or min(ys) > H + 50: continue
        bd.polygon([(p[0] / S, p[1] / S) for p in pts], fill=255)
    land = cv2.resize(np.asarray(big, np.float32) / 255, (W, H), interpolation=cv2.INTER_LINEAR)
    rad = np.hypot(MX, MY); lon = np.degrees(np.arctan2(MX, -MY))
    inside = rad <= 30
    if inside.any():
        ys, xs = np.where(inside)
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        sub = arr[y0:y1, x0:x1]; L_ = lon[y0:y1, x0:x1]; la = land[y0:y1, x0:x1]; ins = inside[y0:y1, x0:x1]
        yy, xx = np.mgrid[y0:y1, x0:x1]
        stripe = ((xx + yy) // 20).astype(np.int16)
        members = []
        for slot, (a, b) in CLAIMS.items():
            ts = SHOW.get(slot, 1e9)
            if t < ts: continue
            a2, b2 = norm_lon(a), norm_lon(b)
            m = (((L_ >= a2) & (L_ < b2)) if a2 < b2 else ((L_ >= a2) | (L_ < b2))) & ins
            frac = ((L_ - a2) % 360) / ((b2 - a2) % 360 or 360)
            rev = ease((t - ts) / 0.7)     # barrido de aparición
            m = m & (frac <= rev * 1.001)
            own, new, prog = slot_state(slot, t)
            members.append((slot, m, own, new, prog, frac))
        if members:
            cnt = sum(m[1].astype(np.int16) for m in members)
            pick = np.where(cnt > 0, stripe % np.maximum(cnt, 1), 0)
            seen = np.zeros(cnt.shape, np.int16)
            for slot, m, own, new, prog, frac in members:
                sel = m & (seen == pick); seen += m.astype(np.int16)
                if not sel.any(): continue
                if slot == 'MBL' and not own and not new:
                    h = sel & (stripe % 2 == 0)
                    a_ = (0.12 + 0.43 * la[h])[:, None]
                    sub[h] = sub[h] * (1 - a_) + np.array((175, 180, 190)) * a_
                    continue
                col = np.array(COL[own] if own else (150, 160, 172), np.float32)
                cols = np.broadcast_to(col, sub[sel].shape).copy()
                if new:
                    sw = frac[sel] < prog
                    cols[sw] = COL[new]
                al = 0.20 + 0.58 * la[sel]
                fl = 0.0
                for f0, f1, fs in FLASH:
                    if f0 <= t <= f1 and slot in fs: fl = 0.5 + 0.5 * math.sin((t - f0) * 10)
                al = al * (1 + 0.35 * fl)
                sub[sel] = sub[sel] * (1 - al[:, None]) + cols * al[:, None]
    if t >= FREEZE[0] - 0.01:
        fk = ease((t - FREEZE[0]) / 0.8)
        g = arr.mean(2, keepdims=True)
        arr = arr * (1 - 0.5 * fk) + (g * 0.45 + np.array((205, 232, 252), np.float32) * 0.55) * 0.5 * fk
    if dim > 0: arr = arr * (1 - dim)
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    cx, cy = to_scr(cam, 0, 0)
    for slot, (a, b) in CLAIMS.items():
        ts = SHOW.get(slot, 1e9)
        if t < ts: continue
        k = ease((t - ts) / 0.5)
        for lon_ in (a, b):
            x, y = ll_scr(cam, lon_, -90 + 30 * k)
            d.line([(cx, cy), (x, y)], fill=(255, 255, 255), width=max(2, int(cam[2] / 9)))
    # costa
    lw = max(2, int(min(4, cam[2] / 7)))
    for ring in GEO_ANT:
        pts = [to_scr(cam, x, y) for x, y in ring.tolist()]
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
        if max(xs) < 0 or min(xs) > W or max(ys) < 0 or min(ys) > H: continue
        d.line(pts + [pts[0]], fill=(255, 255, 255), width=lw, joint='curve')
    return img

# ---------------------------------------------------------------- textos con contorno
def stroke_text(img, x, y, text, sz, fill=WHITE, stroke=INK, sw=None, anchor='mm', k=1.0, rot=0.0, shadow=True):
    if k <= 0.02: return
    f = font(int(sz))
    sw = sw if sw is not None else max(3, int(sz * 0.09))
    bb = f.getbbox(text, stroke_width=sw)
    w, h = bb[2] - bb[0] + 30, bb[3] - bb[1] + 30
    lay = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    if shadow:
        d.text((15 - bb[0] + sz * 0.05, 15 - bb[1] + sz * 0.07), text, font=f, fill=(0, 0, 0, 110), stroke_width=sw, stroke_fill=(0, 0, 0, 110))
    d.text((15 - bb[0], 15 - bb[1]), text, font=f, fill=fill, stroke_width=sw, stroke_fill=stroke)
    if abs(rot) > 0.2: lay = lay.rotate(rot, expand=True, resample=Image.BICUBIC)
    if abs(k - 1) > 0.01: lay = lay.resize((max(1, int(lay.width * k)), max(1, int(lay.height * k))), Image.BILINEAR)
    ax = {'m': 0.5, 'l': 0.0, 'r': 1.0}[anchor[0]]
    img.paste(lay, (int(x - lay.width * ax), int(y - lay.height / 2)), lay)

def caption(img, t, t0, t1, text, x=960, y=230, sz=120, fill=YEL, rot=-3, parts=None):
    """texto cinético: entra de golpe con rebote, respira y sale encogiéndose"""
    if t < t0 or t > t1 + 0.3: return
    kin = back((t - t0) / 0.32); kout = 1 - ease((t - t1) / 0.3) if t > t1 else 1
    k = kin * kout * (1 + 0.025 * math.sin((t - t0) * 5))
    r = rot * (1 - kin) * 3 + rot + 1.2 * math.sin((t - t0) * 2.3)
    if parts:   # [(texto, color), ...] en una línea
        f = font(sz); ws = [f.getlength(p) for p, _ in parts]; gap = sz * 0.35
        tot = sum(ws) + gap * (len(parts) - 1); xx = x - tot / 2 * k
        for (p, c), w_ in zip(parts, ws):
            stroke_text(img, xx + w_ / 2 * k, y, p, sz, fill=c, k=k, rot=r)
            xx += (w_ + gap) * k
    else:
        stroke_text(img, x, y, text, sz, fill=fill, k=k, rot=r)

def bubble(img, t, line, x, y, R, side=None):
    words = line['text'].split(); ww = line['words']
    done = sum(1 for w in ww if w['s'] <= t) if ww else len(words)
    n = max(1, min(len(words), math.ceil(len(words) * done / max(1, len(ww)))))
    f = font(36)
    full = wrap(line['text'], f, 560); shown = wrap(' '.join(words[:n]), f, 560)
    bw = max(f.getlength(l) for l in full) + 56; bh = len(full) * 46 + 36
    k = back((t - line['s'] + 0.05) / 0.3) * (1 - ease((t - line['e']) / 0.2))
    if k <= 0.02: return
    above = y - R * 1.25 - 30 - bh > 20
    bx = clamp(x - bw / 2, 20, W - 20 - bw)
    by = y - R * 1.25 - 30 - bh if above else y + R + 30
    if not above and by + bh > H - 10: by = H - 10 - bh
    lay = Image.new('RGBA', (int(bw + 30), int(bh + 80)), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    ox, oy = 10, 10 if above else 55
    tx = clamp(x - bx, 44, bw - 44) + ox
    tail = [(tx - 22, oy + bh - 4), (tx + 22, oy + bh - 4), (tx + 6, oy + bh + 36)] if above else [(tx - 22, oy + 4), (tx + 22, oy + 4), (tx + 6, oy - 36)]
    d.rounded_rectangle((ox + 6, oy + 8, ox + bw + 6, oy + bh + 8), 30, fill=(0, 0, 0, 90))
    d.polygon(tail, fill=WHITE, outline=INK)
    d.rounded_rectangle((ox, oy, ox + bw, oy + bh), 30, fill=WHITE, outline=INK, width=4)
    d.polygon([(p[0], p[1] + (-4 if above else 4)) for p in tail[:2]] + [tail[2]], fill=WHITE)
    for i, l in enumerate(shown):
        d.text((ox + 28, oy + 18 + i * 46 + 23), l, font=f, fill=INK, anchor='lm')
    if k < 0.999: lay = lay.resize((max(1, int(lay.width * k)), max(1, int(lay.height * k))), Image.BILINEAR)
    img.paste(lay, (int(bx - ox + (bw + 30) * (1 - k) / 2), int(by - oy + (bh + 80) * (1 - k) * (1 if above else 0))), lay)

def flag_disc(iso, r):
    """bandera en círculo con aro blanco (para marcadores)"""
    s = 2 * r
    fl = flag_img(iso).resize((int(s * 1.5), s), Image.LANCZOS)
    ox = int(s * 0.05) if iso in ('GBR', 'NZL', 'AUS') else int(s * 0.25)
    fl = fl.crop((ox, 0, ox + s, s))
    lay = Image.new('RGBA', (s + 12, s + 12), (0, 0, 0, 0)); m = Image.new('L', (s, s), 0); ImageDraw.Draw(m).ellipse((0, 0, s - 1, s - 1), fill=255)
    d = ImageDraw.Draw(lay); d.ellipse((0, 0, s + 11, s + 11), fill=WHITE + (255,))
    lay.paste(fl, (6, 6), m)
    ImageDraw.Draw(lay).ellipse((0, 0, s + 11, s + 11), outline=INK + (255,), width=3)
    return lay

def paste_c(img, lay, x, y, k=1.0):
    if k <= 0.02: return
    if abs(k - 1) > 0.01: lay = lay.resize((max(1, int(lay.width * k)), max(1, int(lay.height * k))), Image.BILINEAR)
    img.paste(lay, (int(x - lay.width / 2), int(y - lay.height / 2)), lay)

def lower_third(img, t, t0, t1, iso, title, sub):
    """rótulo inferior que entra deslizando con la bandera"""
    if t < t0 or t > t1 + 0.4: return
    ki = eout((t - t0) / 0.45); ko = ease((t - t1) / 0.35) if t > t1 else 0
    x = lerp(-700, 90, ki) - ko * 900; y = 930
    f1, f2 = font(54), font(28, 'SemiBold')
    w = int(max(f1.getlength(title), f2.getlength(sub)) + 210)
    lay = Image.new('RGBA', (w + 30, 150), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle((14, 18, w + 14, 136), 26, fill=(0, 0, 0, 90))
    d.rounded_rectangle((6, 8, w + 6, 126), 26, fill=(250, 248, 240, 255), outline=INK + (255,), width=4)
    d.rounded_rectangle((6, 8, 26, 126), 8, fill=COL.get(iso, INK) + (255,))
    disc = flag_disc(iso, 40); lay.paste(disc, (40, 22), disc)
    d.text((140, 52), title, font=f1, fill=INK, anchor='lm')
    d.text((142, 100), sub, font=f2, fill=(90, 92, 104), anchor='lm')
    img.paste(lay, (int(x), int(y - 75)), lay)

def evidence(img, t, t0, t1, key, cap, side='r', y=330):
    """foto tipo polaroid con cinta, entra de lado girando"""
    if t < t0 or t > t1 + 0.4: return
    im = photo_img(key)
    if im is None: return
    mw, mh = 400, 290
    s = min(mw / im.width, mh / im.height); pw, ph = int(im.width * s), int(im.height * s)
    z = 1 + 0.1 * ease((t - t0) / max(2.0, t1 - t0 + 0.4))
    cw, ch = im.width / z, im.height / z
    pim = im.resize((pw, ph), Image.BILINEAR, box=((im.width - cw) / 2, (im.height - ch) * 0.4, (im.width - cw) / 2 + cw, (im.height - ch) * 0.4 + ch))
    W2, H2 = pw + 34, ph + 84
    lay = Image.new('RGBA', (W2 + 40, H2 + 60), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rectangle((26, 36, 26 + W2, 36 + H2), fill=(0, 0, 0, 80))
    d.rectangle((18, 28, 18 + W2, 28 + H2), fill=(252, 250, 244, 255), outline=(40, 40, 46, 255), width=3)
    lay.paste(pim, (35, 45))
    f = font(26)
    while f.getlength(cap) > W2 - 26 and f.size > 15: f = font(f.size - 1)
    d.text((18 + W2 / 2, 45 + ph + 33), cap, font=f, fill=INK, anchor='mm')
    d.polygon([(18 + W2 / 2 - 60, 14), (18 + W2 / 2 + 60, 22), (18 + W2 / 2 + 56, 50), (18 + W2 / 2 - 64, 42)], fill=(255, 230, 140, 200))
    ki = eout((t - t0) / 0.4); bi = back((t - t0) / 0.45); ko = ease((t - t1) / 0.35) if t > t1 else 0
    sgn = 1 if side == 'r' else -1
    tilt = sgn * (-5 + (1 - ki) * 25) + 1.5 * math.sin(t * 1.3) - ko * sgn * 12
    lay = lay.rotate(tilt, expand=True, resample=Image.BICUBIC)
    sc = (0.7 + 0.3 * bi) * (1 - 0.3 * ko)
    lay = lay.resize((max(1, int(lay.width * sc)), max(1, int(lay.height * sc))), Image.BILINEAR)
    x0 = 1600 if side == 'r' else 320
    x = x0 + sgn * ((1 - ki) * 700 + ko * 800)
    img.paste(lay, (int(x - lay.width / 2), int(y - lay.height / 2)), lay)

# ---------------------------------------------------------------- partículas
def burst(img, t, t0, x, y, cols, n=24, spd=1.0, seed=0, grav=700, size=1.0):
    dt = t - t0
    if dt < 0 or dt > 1.4: return
    d = ImageDraw.Draw(img); rnd = random.Random(int(t0 * 1000) + seed)
    for i in range(n):
        ang = rnd.uniform(0, 2 * math.pi); sp = rnd.uniform(400, 1100) * spd; life = rnd.uniform(0.6, 1.3)
        if dt > life: continue
        px = x + math.cos(ang) * sp * dt * (1 - dt / (2 * life)); py = y + math.sin(ang) * sp * dt * (1 - dt / (2 * life)) + grav * dt * dt
        r = rnd.uniform(8, 18) * (1 - dt / life) * size; col = cols[i % len(cols)]
        if i % 3 == 0: d.polygon(_star(px, py, r * 1.4, dt * 6 + i), fill=col, outline=INK)
        elif i % 3 == 1:
            a2 = dt * 9 + i; c, s_ = math.cos(a2) * r, math.sin(a2) * r * 0.5
            d.polygon([(px - c, py - s_), (px + s_, py - c * 0.5), (px + c, py + s_), (px - s_, py + c * 0.5)], fill=col)
        else: d.ellipse((px - r * 0.6, py - r * 0.6, px + r * 0.6, py + r * 0.6), fill=col)

def shock_ring(img, t, t0, x, y, rmax=260, col=WHITE, dur=0.45, w=14):
    dt = t - t0
    if dt < 0 or dt > dur: return
    k = eout(dt / dur); r = 30 + rmax * k
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.ellipse((x - r, y - r, x + r, y + r), outline=col + (int(255 * (1 - k)),), width=max(2, int(w * (1 - k))))
    img.paste(lay, (0, 0), lay)

def speed_lines(img, t, x, y, dirx, amt, col=WHITE, n=10, length=260, seed=1):
    if amt <= 0.02: return
    d = ImageDraw.Draw(img); rnd = random.Random(seed + int(t * 20))
    for i in range(n):
        oy = rnd.uniform(-90, 90); ox = rnd.uniform(40, 220)
        L_ = length * amt * rnd.uniform(0.5, 1.2)
        x0 = x - dirx * ox; d.line([(x0, y + oy), (x0 - dirx * L_, y + oy)], fill=col, width=rnd.choice([3, 4, 6]))

# ---------------------------------------------------------------- transiciones
def whip(a, b, k, dirx=1):
    """barrido con desenfoque de movimiento de a hacia b (k 0..1)"""
    off = int(W * ease(k)) * dirx
    can = Image.new('RGB', (W, H))
    can.paste(a, (-off, 0)); can.paste(b, (W * dirx - off, 0))
    blur = math.sin(math.pi * k)
    if blur > 0.05:
        arr = np.asarray(can).astype(np.float32); acc = arr.copy(); n = 5
        for i in range(1, n):
            acc += np.roll(arr, int(dirx * 46 * blur * i), axis=1)
        can = Image.fromarray((acc / n).astype(np.uint8))
    return can

def zoom_through(a, b, k):
    """a se acerca y se desvanece; b aparece desde un poco más grande"""
    ka = ease(k)
    za = 1 + 0.6 * ka; zb = 1.25 - 0.25 * ka
    def zm(im, z):
        if abs(z - 1) < 0.002: return im
        w, h = int(W / z), int(H / z)
        return im.crop(((W - w) // 2, (H - h) // 2, (W - w) // 2 + w, (H - h) // 2 + h)).resize((W, H), Image.BILINEAR)
    return Image.blend(zm(a, za), zm(b, zb), ka)

def slash(a, b, k, cols):
    """barrido diagonal con franjas de colores"""
    can = a.copy()
    x = lerp(-900, W + 900, ease(k))
    m = Image.new('L', (W, H), 0); d = ImageDraw.Draw(m)
    d.polygon([(x - 2000, 0), (x, 0), (x - 500, H), (x - 2500, H)], fill=255)
    can.paste(b, (0, 0), m)
    d2 = ImageDraw.Draw(can)
    for i, c in enumerate(cols):
        o = 40 + i * 70
        d2.polygon([(x + o - 60, 0), (x + o, 0), (x + o - 500, H), (x + o - 560, H)], fill=c)
    return can

def flash_img(img, a, col=WHITE):
    if a > 0.01: return Image.blend(img, Image.new('RGB', (W, H), col), clamp(a))
    return img

def shake_cam(img, z, ox, oy):
    if abs(z - 1) < 0.002 and abs(ox) < 0.5 and abs(oy) < 0.5: return img
    z = max(z, 1 + (max(abs(ox), abs(oy)) * 2 + 2) / H); a = 1 / z
    return img.transform((W, H), Image.AFFINE, (a, 0, W / 2 - W / 2 * a - ox * a, 0, a, H / 2 - H / 2 * a - oy * a), resample=Image.BILINEAR)
