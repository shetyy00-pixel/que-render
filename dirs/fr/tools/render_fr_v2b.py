"""¿Qué Tiene? — vídeo largo "¿Qué país tiene más fronteras?" (motor de render_mb adaptado: vecinos que se iluminan y se cuentan).
  python3 tools/render_fr.py video out/part.mp4 T0 T1      (segundos; fotogramas int(T0*60) .. int(T1*60)-1)
  python3 tools/render_fr.py still out/x.jpg T1 T2 ...
"""
import json, math, subprocess, sys, wave
import numpy as np, cv2
from PIL import Image, ImageDraw
sys.path.insert(0, '/home/claude/fr/tools')
from qtlib import *
from qtlib import ee

P = '/home/claude/fr/'
S = json.load(open(P + 'data/script.json'))
TL = json.load(open(P + 'out/timeline.json'))
L = {l['id']: l for l in TL['lines']}
DUR = TL['dur']
NTOTAL = 197
YEL = (255, 206, 40); DARK = (17, 22, 30); CREAM = (255, 248, 230); INK = (28, 30, 36)
CATS = [('NINGUNO', '0 vecinos', (120, 132, 156)), ('1 A 3', 'de 1 a 3 vecinos', (64, 178, 92)),
        ('4 A 6', 'de 4 a 6 vecinos', (240, 148, 36)), ('7 O MÁS', '7 vecinos o más', (226, 52, 64))]
CAT_SHORT = ['0', '1-3', '4-6', '7+']
NBCOL = (40, 205, 235)
def catcol(n): return CATS[0 if n == 0 else 1 if n <= 3 else 2 if n <= 6 else 3][2]

# ------------------------------------------------------------------ tiempos
def st(lid, k=0): return L[lid]['segs'][k]['s']
def se(lid, k=-1): return L[lid]['segs'][k]['e']
def wt(lid, pref, k=0, end=False):
    ws = L[lid]['words']
    hits = [w for w in ws if w['w'].lower().strip('¿?¡!.,:').startswith(pref.lower())]
    if not hits: return L[lid]['t0']
    w = hits[min(k, len(hits) - 1)]; return w['e'] if end else w['s']
def script_words(lid): return L[lid]['words']

CT = []
for i, c in enumerate(S['countries']):
    c = dict(c); lid = 'n_' + c['iso']; c['iso2'] = G[c['iso']]['iso2']
    c['t0'] = L[lid]['t0']; c['pill'] = st(lid, 1); c['idx'] = i; c['kind_'] = 'c'
    nbt = []
    for j, (iso, lab, pt, word) in enumerate(c['nb']):
        tt = wt(lid, word) if word else c['pill'] + 0.2 + 0.12 * j
        nbt.append(max(tt, c['pill'] - 0.05))
    c['nbt'] = nbt
    c['talk'] = L.get('c_' + c['iso'])
    CT.append(c)
COBY = {c['iso']: c for c in CT}
SPS = []
for sp in S['specials']:
    x = dict(sp, t0=L[sp['ids'][0]]['t0'], kind_='s', tend=L[sp['ids'][-1]]['t1']); SPS.append(x)
ITEMS = sorted(CT + SPS, key=lambda x: x['t0'])
for k, x in enumerate(ITEMS):
    x['next_t0'] = ITEMS[k + 1]['t0'] if k + 1 < len(ITEMS) else DUR + 5
    x['t1'] = x['next_t0'] - (0.3 if x['kind_'] == 's' else 0.0)
SPS[-1]['t1'] = min(SPS[-1]['t1'], SPS[-1]['tend'] + 0.9)
CT[-1]['t1'] = min(CT[-1]['t1'], DUR + 5)
def sp_at(t):
    for sp in SPS:
        if sp['t0'] - 0.5 <= t <= sp['t1'] + 0.3: return sp
    return None
T_VAMOS = L['h4']['t1']
UPCOMING = [(c['iso'], c['name']) for c in CT] + [tuple(x) for x in S['next']]

import os
if not os.path.exists(P + 'out/vox_env.npy'):   # envolvente de la voz a 200 Hz (el .wav no se sube al render)
    with wave.open(P + 'out/voice.wav') as wf:
        _v = np.frombuffer(wf.readframes(wf.getnframes()), '<i2').astype(np.float32) / 32768
    _n = len(_v) // 240; np.save(P + 'out/vox_env.npy', np.sqrt(np.convolve((_v[:_n * 240] ** 2).reshape(_n, 240).mean(1), np.ones(8) / 8, 'same')).astype(np.float32))
VENV = np.load(P + 'out/vox_env.npy')
def vox_env(t):
    i = int(t * 200); return float(VENV[i]) if 0 <= i < len(VENV) else 0.0

# ------------------------------------------------------------------ cámara
def pt_px(lonlat): x, y = ee.to_px(*lonlat); return float(x), float(y)
def box_of(boxes, k=1.3, up=0.0, minw=900.0, dx=60.0):
    b = np.array(boxes, float); b = (b[:, 0].min(), b[:, 1].min(), b[:, 2].max(), b[:, 3].max())
    bw, bh = b[2] - b[0], b[3] - b[1]
    w = max(bw * k, bh * k * 16 / 9, minw); s = w / W
    return ((b[0] + b[2]) / 2 + dx * s, (b[1] + b[3]) / 2 + up * s, w)
def view_country(c):
    bx = [mbox(c['iso'])]
    cx0 = (bx[0][0] + bx[0][2]) / 2; cy0 = (bx[0][1] + bx[0][3]) / 2
    for iso, lab, pt, word in c['nb']:
        if pt is not None:
            x, y = pt_px(pt); bx.append((x - 20, y - 20, x + 20, y + 20)); continue
        b = mbox(iso); d = math.hypot((b[0] + b[2]) / 2 - cx0, (b[1] + b[3]) / 2 - cy0)
        if d > 2600: continue
        if (b[2] - b[0]) > 1500:   # vecino enorme: solo un trozo cercano
            lx, ly = G[iso]['label']; continue
        bx.append(b)
    return box_of(bx, 1.4, up=90, minw=760.0)
HOOK_CAM = (9300.0, 3900.0, 13800.0)
SEG = [(0.0, None, HOOK_CAM, 0.0025)]
for i, c in enumerate(CT):
    if i == 0: st_, du = T_VAMOS - 0.05, c['t0'] + 0.6 - (T_VAMOS - 0.05)
    else: st_, du = c['t0'] - 0.55, 1.0
    SEG.append((st_, du, view_country(c), 0.018))
HANS = pt_px((-66.45, 80.83)); SXM = pt_px((-63.06, 18.07)); GUF = pt_px((-53.1, 3.9)); GIB = pt_px((-5.35, 36.14))
def sp_view(sp):
    if sp['type'] == 'overseas':
        b = mbox('FRA'); return box_of([b, (GUF[0] - 300, GUF[1] - 250, GUF[0] + 300, GUF[1] + 750), (SXM[0] - 450, SXM[1] - 150, SXM[0] + 150, SXM[1] + 150)], 1.2, up=-20, dx=0)
    if sp['type'] == 'whisky':
        return (7900.0, 250.0, 2300.0)
for sp in SPS: SEG.append((sp['t0'] - 0.5, 1.5, sp_view(sp), 0.004))
SEG.sort(key=lambda x: x[0])
def cam_hold(k, t):
    t0, dur, tgt, push = SEG[k]
    if k == 0: return (tgt[0], tgt[1], tgt[2] * (1 - push * t))
    if t >= t0 + dur: return (tgt[0], tgt[1], tgt[2] * (1 - push * min(t - t0 - dur, 25)))
    return cam_at(t - 1e-6)
def cam_at(t):
    st_ = None
    for k, (t0, dur, tgt, push) in enumerate(SEG):
        if t < t0: break
        if k == 0: st_ = (tgt[0], tgt[1], tgt[2] * (1 - push * t)); continue
        prev = cam_hold(k - 1, t0); u = (t - t0) / dur
        if u >= 1: st_ = (tgt[0], tgt[1], tgt[2] * (1 - push * min(t - t0 - dur, 25)))
        else:
            e = ease(u); d = math.hypot(tgt[0] - prev[0], tgt[1] - prev[1])
            bump = 0.55 * math.log1p(d / (0.5 * (tgt[2] + prev[2])))
            lw = math.log(prev[2]) + (math.log(tgt[2]) - math.log(prev[2])) * e + bump * math.sin(math.pi * e)
            st_ = (prev[0] + (tgt[0] - prev[0]) * e, prev[1] + (tgt[1] - prev[1]) * e, math.exp(lw))
    return st_

# ------------------------------------------------------------------ gancho
HOOK_FL = [('ISL', '0'), ('PRT', '1'), ('ESP', '5'), ('DEU', '9'), ('BRA', '10'), ('RUS', '?'), ('CHN', '?')]
HOOK_OFF = {'PRT': (-150, 30), 'ESP': (70, 45), 'DEU': (80, -35), 'BRA': (-330, 0), 'ISL': (0, -20)}
HOOK_N = {'ISL': 0, 'PRT': 1, 'ESP': 5, 'DEU': 9, 'BRA': 10}
T_FLY = st('h2', 1) - 0.2
T_LEG = [st('h3', k) for k in range(4)]
TEASE = [(st('h4', 0), ['ru', 'cn'], '¿QUIÉN GANARÁ?'), (st('h4', 1), ['fr', 'br'], '¿FRANCIA CON BRASIL?'), (st('h4', 2), ['dk', 'ca'], '¿UNA GUERRA DE WHISKY?')]
def num_chip(iso2, num, h=72, col=YEL):
    f = font(int(h * 0.62)); tw = max(h * 0.9, f.getlength(num) + h * 0.5)
    w = int(h * 1.25 + tw + 18)
    im = Image.new('RGBA', (w + 8, h + 10), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((3, 7, w + 3, h + 7), int(h * 0.25), fill=(0, 0, 0, 90))
    d.rounded_rectangle((0, 0, w, h), int(h * 0.25), fill=DARK + (255,), outline=(255, 255, 255, 255), width=3)
    fl = flag_small(iso2, int(h * 1.0), int(h * 0.75), 5); im.alpha_composite(fl, (int(h * 0.14), int(h * 0.125)))
    x0 = int(h * 1.25); d.rounded_rectangle((x0, int(h * 0.14), x0 + tw, int(h * 0.86)), int(h * 0.2), fill=col + (255,))
    txt(d, (x0 + tw / 2, h / 2 + 1), num, f, INK, 'mm')
    return im
def hook_pos(i, t, cam, x_row):
    u = ease((t - T_FLY - 0.2 * i) / 0.95)
    x1, y1 = label_scr(HOOK_FL[i][0], cam); ox_, oy_ = HOOK_OFF.get(HOOK_FL[i][0], (0, 0)); x1 += ox_; y1 += oy_
    x = x_row + (x1 - x_row) * u; y = 190 + (y1 - 190) * u - math.sin(math.pi * u) * 150
    return x, y, u

# ------------------------------------------------------------------ HUD
def hud(t, base, cam, cur):
    a_in = 1 - ease((t - T_VAMOS + 0.1) / 0.45)
    if a_in > 0.01:
        lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
        chips = [num_chip(G[iso]['iso2'], n, 78, (YEL if n == '?' else catcol(int(n)))) for iso, n in HOOK_FL]
        tot = sum(c.width for c in chips) + 22 * (len(chips) - 1); x = 960 - tot / 2
        for i, im in enumerate(chips):
            ap = back((t - 0.2 - 0.12 * i) / 0.4)
            if ap > 0:
                px, py, u = hook_pos(i, t, cam, x + im.width / 2)
                bob = math.sin(t * 2.2 + i * 1.1) * 6 * (1 - u)
                land = math.sin(math.pi * min(1, max(0, (t - T_FLY - 0.2 * i - 0.95) / 0.3))) * 0.2
                sc = max(0.01, ap) * (1 - 0.3 * u) * (1 + land)
                im2 = im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.LANCZOS)
                if u > 0.85 and HOOK_FL[i][0] in HOOK_OFF:
                    cx_, cy_ = label_scr(HOOK_FL[i][0], cam)
                    dl.line((cx_, cy_, px, py), fill=(255, 255, 255, 230), width=3)
                    dl.ellipse((cx_ - 6, cy_ - 6, cx_ + 6, cy_ + 6), fill=YEL + (255,), outline=(255, 255, 255, 255), width=2)
                paste_c(lay, im2, px, py + bob)
            x += im.width + 22
        y1 = 600
        txt(dl, (960, y1), '¿QUÉ PAÍS TIENE', font(96), (255, 255, 255), 'mm', 9, (14, 18, 26))
        txt(dl, (960, y1 + 125), 'MÁS FRONTERAS?', font(124), YEL, 'mm', 11, (14, 18, 26))
        a_leg = 1 - ease((t - TEASE[0][0] + 0.4) / 0.35)
        for i, (nm, ex, col) in enumerate(CATS):
            ap = back((t - T_LEG[i]) / 0.38) * a_leg
            if ap <= 0.01: continue
            x = 960 + (i - 1.5) * 390
            def lg(l, ox, oy, nm=nm, col=col, ex=ex):
                dd = ImageDraw.Draw(l); dk = tuple(int(c * 0.45) for c in col)
                dd.rounded_rectangle((ox, oy + 5, ox + 360, oy + 91), 16, fill=(0, 0, 0, 80))
                dd.rounded_rectangle((ox, oy, ox + 360, oy + 86), 16, fill=col + (255,), outline=(255, 255, 255), width=3)
                txt(dd, (ox + 180, oy + 32), nm, font(36), (255, 255, 255), 'mm', 3, dk)
                txt(dd, (ox + 180, oy + 66), ex.upper(), font(20, 'SemiBold'), (255, 255, 255), 'mm', 2, dk)
            scaled_layer(lay, lg, (x - 180, 850, x + 180, 936), max(0.01, ap) * 1.04)
        for j, (tt, fls, q) in enumerate(TEASE):
            ap = back((t - tt) / 0.4)
            if ap <= 0: continue
            def tz(l, ox, oy, fls=fls, q=q):
                dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 560, 100, DARK, YEL, 4, 20)
                for k, f2 in enumerate(fls): l.alpha_composite(flag_small(f2, 60, 45, 5), (ox + 18 + k * 50, oy + 18 + k * 16))
                fs = 31
                while font(fs).getlength(q) > 400: fs -= 1
                txt(dd, (ox + 540, oy + 50), q, font(fs), (255, 255, 255), 'rm')
            panel(lay, (960 + (j - 1) * 600 - 280, 850, 960 + (j - 1) * 600 + 280, 950), tz, ap)
        if a_in < 1: lay.putalpha(lay.getchannel('A').point(lambda v: int(v * a_in)))
        base.alpha_composite(lay)
    a_h = ease((t - CT[0]['t0'] + 0.45) / 0.45)
    if a_h <= 0.01: return
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
    c = cur if cur is not None else CT[0]; idx = c['idx']
    shadow_box(lay, (540, 22, 1380, 86), 16, DARK, 235, (255, 255, 255, 50), 2)
    # icono: dos países con frontera
    dl.rounded_rectangle((578, 38, 600, 66), 4, fill=(255, 255, 255)); dl.rounded_rectangle((604, 38, 626, 66), 4, outline=(255, 255, 255), width=3)
    txt(dl, (644, 50), '¿QUÉ PAÍS TIENE MÁS FRONTERAS?', font(29), (255, 255, 255), 'lm')
    txt(dl, (1362, 50), f'/ {NTOTAL}', font(21, 'SemiBold'), (200, 205, 215), 'rm')
    txt(dl, (1302, 50), str(idx + 1), font(31), YEL, 'rm')
    prog = (idx + ease((t - c['t0']) / 0.5)) / NTOTAL
    dl.rounded_rectangle((644, 72, 1362, 77), 3, fill=(255, 255, 255, 40))
    dl.rounded_rectangle((644, 72, 644 + max(6, 718 * min(1, prog)), 77), 3, fill=YEL + (255,))
    lay_main, dl_main = lay, dl
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
    sl = ease((t - c['t0'] + 0.2) / 0.4)
    for j in range(-1, 7):
        k = idx + j
        if k < 0 or k >= len(UPCOMING): continue
        y = 112 + (j + (1 - sl)) * 50
        if y < 90 or y > 112 + 6 * 50: continue
        al = 1.0 if j >= 0 else max(0.0, 1 - sl)
        if j == 6: al = sl
        cur_row = (j == 0); fill = CREAM if cur_row else DARK
        dl.rounded_rectangle((1620, y, 1890, y + 42), 10, fill=fill + (int((245 if cur_row else 215) * al),), outline=(255, 255, 255, int(60 * al)), width=2)
        fl = flag_small(G[UPCOMING[k][0]]['iso2'] if UPCOMING[k][0] in G else 'va', 38, 28, 4)
        if al < 1: fl = fl.copy(); fl.putalpha(fl.getchannel('A').point(lambda v: int(v * al)))
        lay.alpha_composite(fl, (1632, int(y + 7)))
        nm = UPCOMING[k][1].upper(); fsz = 21
        while fsz > 12 and font(fsz).getlength(nm) > 175: fsz -= 1
        txt(dl, (1680, y + 21), nm, font(fsz), (INK if cur_row else (255, 255, 255)) + (int(255 * al),), 'lm')
        if cur_row: dl.ellipse((1862, y + 13, 1878, y + 29), fill=(70, 190, 90, 255), outline=(255, 255, 255, 255), width=2)
    counts = [0] * 4; pops = [-9.0] * 4
    for x in CT:
        if t >= x['pill']: counts[x['cat']] += 1; pops[x['cat']] = x['pill']
    for i, (nm, ex, col) in enumerate(CATS):
        x0 = 18 + i * 92; y0 = 958
        sc = 1 + 0.25 * math.sin(math.pi * min(1, max(0, (t - pops[i]) / 0.35)))
        def box(l, ox, oy, i=i, col=col):
            dd = ImageDraw.Draw(l)
            dd.rounded_rectangle((ox, oy + 5, ox + 84, oy + 101), 14, fill=(0, 0, 0, 80))
            dd.rounded_rectangle((ox, oy, ox + 84, oy + 96), 14, fill=CREAM + (255,), outline=col + (255,), width=4)
            txt(dd, (ox + 42, oy + 40), str(counts[i]), font(44), tuple(int(v * 0.85) for v in col), 'mm', 2, (40, 30, 20))
            txt(dd, (ox + 42, oy + 79), CAT_SHORT[i] + (' VEC.' if i else ' VEC.'), font(14), (70, 70, 80), 'mm')
        scaled_layer(lay, box, (x0, y0, x0 + 84, y0 + 96), sc)
    pc = back((t - c['t0'] + 0.05) / 0.35)
    def card(l, ox, oy, c=c):
        dd = ImageDraw.Draw(l)
        dd.rounded_rectangle((ox, oy + 6, ox + 900, oy + 98), 18, fill=(0, 0, 0, 90))
        dd.rounded_rectangle((ox, oy, ox + 900, oy + 92), 18, fill=CREAM + (255,), outline=(255, 255, 255, 255), width=3)
        dd.rounded_rectangle((ox + 16, oy + 12, ox + 106, oy + 81), 8, fill=(255, 255, 255, 255), outline=(30, 30, 36, 255), width=2)
        l.alpha_composite(flag_small(c['iso2'], 84, 63, 6), (ox + 19, oy + 15))
        nm = c['name'].upper(); fsz = 38
        while fsz > 22 and font(fsz).getlength(nm) > 400: fsz -= 1
        txt(dd, (ox + 124, oy + 34), nm, font(fsz), INK, 'lm')
        if t >= c['pill']:
            nm_, ex, col = CATS[c['cat']]
            n = c['n'] if not (c.get('n_total') and t >= wt('spAd', 'once')) else c['n_total']
            lab = ('PAÍS VECINO' if n == 1 else 'PAÍSES VECINOS') if n else 'SIN VECINOS POR TIERRA'
            txt(dd, (ox + 126, oy + 70), lab, font(23, 'SemiBold'), tuple(int(v * 0.8) for v in col), 'lm')
            ap = back((t - c['pill'] + 0.05) / 0.3)
            def big(l2, ox2, oy2):
                d2 = ImageDraw.Draw(l2); d2.rounded_rectangle((ox2, oy2, ox2 + 150, oy2 + 70), 18, fill=col + (255,), outline=(255, 255, 255, 255), width=4)
                txt(d2, (ox2 + 75, oy2 + 36), str(n), font(52), (255, 255, 255), 'mm', 3, tuple(int(v * 0.45) for v in col))
            scaled_layer(l, big, (ox + 720, oy + 11, ox + 870, oy + 81), max(0.01, ap))
        else:
            txt(dd, (ox + 126, oy + 70), 'VECINOS POR TIERRA…', font(22, 'SemiBold'), (140, 140, 150), 'lm')
            dd.rounded_rectangle((ox + 770, oy + 26, ox + 840, oy + 66), 12, fill=(225, 220, 205, 255), outline=(150, 145, 135, 255), width=2)
            for q in range(3):
                ph = (t * 3 + q * 0.33) % 1
                dd.ellipse((ox + 786 + q * 16 - 4, oy + 46 - 4 - 3 * math.sin(ph * math.pi), ox + 786 + q * 16 + 4, oy + 46 + 4 - 3 * math.sin(ph * math.pi)), fill=(90, 90, 100, 255))
    scaled_layer(lay, card, (530, 966, 1430, 1058), 0.85 + 0.15 * min(1, pc) if pc < 1 else 1.0)
    sp = sp_at(t); a_sp = 0.0
    if sp: a_sp = ease((t - sp['t0'] + 0.3) / 0.35) * (1 - ease((t - sp['t1']) / 0.35))
    if a_sp > 0.01: lay.putalpha(lay.getchannel('A').point(lambda v: int(v * (1 - a_sp))))
    lay_main.alpha_composite(lay); lay = lay_main
    x = CT[0]
    if x['t0'] - 1.0 <= t <= x['t0'] + 2.2:
        ap = back((t - x['t0'] + 0.6) / 0.4) * (1 - ease((t - x['t0'] - 1.8) / 0.4))
        if ap > 0.01:
            def rg(l, ox, oy, nm=x['region']):
                dd = ImageDraw.Draw(l); fw = font(46).getlength(nm) + 80; ox2 = ox + (600 - fw) / 2
                dd.rounded_rectangle((ox2, oy + 6, ox2 + fw, oy + 82), 22, fill=(0, 0, 0, 90))
                dd.rounded_rectangle((ox2, oy, ox2 + fw, oy + 76), 22, fill=YEL + (255,), outline=(255, 255, 255, 255), width=4)
                txt(dd, (ox2 + fw / 2, oy + 38), nm, font(46), INK, 'mm')
            scaled_layer(lay, rg, (660, 110, 1260, 186), ap)
    if a_h < 1: lay.putalpha(lay.getchannel('A').point(lambda v: int(v * a_h)))
    base.alpha_composite(lay)

# ------------------------------------------------------------------ vecinos
def nb_anchor(iso, pt, cam):
    if pt is not None: return to_scr(*pt_px(pt), cam)
    return label_scr(iso, cam)
def nb_chip(d, base, x, y, num, name, ap):
    if ap <= 0.01: return
    r = 21 * ap
    f = font(max(8, int(22 * ap))); tw = f.getlength(name) + 22
    bx0 = x + r * 0.6; by0 = y - 15 * ap
    if bx0 + tw + r > W - 320: bx0 = x - r * 0.6 - tw - r
    d.rounded_rectangle((bx0, by0, bx0 + tw + r, by0 + 30 * ap), 9, fill=DARK + (235,), outline=(255, 255, 255, 120), width=2)
    txt(d, (bx0 + (r if bx0 > x else 8) + tw / 2 - 4, by0 + 15 * ap), name, f, (255, 255, 255), 'mm')
    d.ellipse((x - r - 3, y - r + 4, x + r + 3, y + r + 7), fill=(0, 0, 0, 90))
    d.ellipse((x - r, y - r, x + r, y + r), fill=YEL + (255,), outline=INK + (255,), width=3)
    txt(d, (x, y + 1), str(num), font(max(8, int(26 * ap))), INK, 'mm')

# ------------------------------------------------------------------ escenas especiales
def badge2(lay, t, t0, label):
    ap = back((t - t0 + 0.3) / 0.4)
    def b(l, ox, oy):
        dd = ImageDraw.Draw(l); fw = max(420, font(40).getlength(label) + 70); ox2 = ox + (1000 - fw) / 2
        dd.rounded_rectangle((ox2, oy + 6, ox2 + fw, oy + 72), 22, fill=(0, 0, 0, 90))
        dd.rounded_rectangle((ox2, oy, ox2 + fw, oy + 66), 22, fill=YEL + (255,), outline=(255, 255, 255, 255), width=4)
        txt(dd, (ox2 + fw / 2, oy + 33), label, font(40), INK, 'mm')
    panel(lay, (460, 104, 1460, 170), b, ap)
def sp_faces_times(sp):
    if sp['type'] == 'overseas': return {'BRA': wt('spAb', 'brasil'), 'SUR': st('spAb', 1)}
    if sp['type'] == 'whisky': return {'GRL': wt('spBa', 'groenl'), 'CAN': wt('spBa', 'canad', k=1)}
    return {}
def special_map(t, sp, img, cam):
    fade = ease((t - sp['t0'] + 0.3) / 0.4) * (1 - ease((t - sp['t1']) / 0.4)); faces = []
    if sp['type'] == 'overseas':
        a = fade * ease((t - sp['t0']) / 0.5)
        fill_many(img, ['FRA'], cam, (0, 85, 190), 0.62 * a, edge=a)
    for iso, tt in sp_faces_times(sp).items():
        a = fade * ease((t - tt) / 0.4)
        if a <= 0.01 or not on_screen(iso, cam): continue
        P_ = poly_screen(iso, cam); M = mask_of(P_)
        if iso == 'GRL':
            flag_fill_as(img, 'GRL', 'dk', cam, a, M)
        else: flag_fill(img, iso, cam, a, M)
        stroke(img, P_, (15, 18, 24), 5, 0.55 * a); stroke(img, P_, (255, 230, 80), 3.0, a, 0.9 * a)
        faces.append((iso, a, tt))
    return faces
def flag_fill_as(img, iso, iso2, cam, alpha, mask):
    old = G[iso]['iso2']; G[iso]['iso2'] = iso2
    try: flag_fill(img, iso, cam, alpha, mask)
    finally: G[iso]['iso2'] = old
def ring(d, x, y, t, col=(255, 255, 255), r0=24):
    rr = r0 + 6 * math.sin(t * 5)
    d.ellipse((x - rr - 3, y - rr - 3, x + rr + 3, y + rr + 3), outline=(15, 18, 24, 170), width=3)
    d.ellipse((x - rr, y - rr, x + rr, y + rr), outline=col + (255,), width=5)
    d.ellipse((x - 7, y - 7, x + 7, y + 7), fill=YEL + (255,), outline=INK + (255,), width=2)
def bottle(l, cx, cy, h, col, label_col):
    d = ImageDraw.Draw(l); w = h * 0.36
    d.rounded_rectangle((cx - w / 2, cy - h * 0.18, cx + w / 2, cy + h / 2), int(w * 0.25), fill=col + (255,), outline=INK + (255,), width=4)
    d.rectangle((cx - w * 0.17, cy - h / 2, cx + w * 0.17, cy - h * 0.12), fill=col + (255,), outline=INK + (255,), width=4)
    d.rectangle((cx - w * 0.2, cy - h / 2 - 10, cx + w * 0.2, cy - h / 2 + 8), fill=(60, 40, 30, 255), outline=INK + (255,), width=3)
    d.rounded_rectangle((cx - w * 0.42, cy + h * 0.02, cx + w * 0.42, cy + h * 0.3), 6, fill=label_col + (255,), outline=INK + (255,), width=3)
    d.line((cx - w * 0.3, cy - h * 0.1, cx - w * 0.3, cy + h * 0.42), fill=(255, 255, 255, 110), width=5)
def special_hud(t, base, cam):
    sp = sp_at(t)
    if not sp: return
    fade = ease((t - sp['t0'] + 0.3) / 0.4) * (1 - ease((t - sp['t1']) / 0.4))
    if fade <= 0.01: return
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
    if sp['type'] == 'overseas':
        badge2(lay, t, sp['t0'], '¿SABÍAS QUE...?')
        pf = label_scr('FRA', cam); pg = to_scr(*GUF, cam); ps = to_scr(*SXM, cam)
        ta = st('spAb', 1) - 0.2
        if t >= ta: arrow(dl, pf, pg, YEL, 7, 0.22, ease((t - ta) / 1.0))
        if t >= ta + 0.6:
            def gf(l, ox, oy):
                dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 360, 58, DARK, YEL, 3, 14)
                l.alpha_composite(flag_small('fr', 44, 33, 4), (ox + 14, oy + 12)); txt(dd, (ox + 70, oy + 29), 'GUAYANA FRANCESA', font(25), (255, 255, 255), 'lm')
            panel(lay, (pg[0] + 30, pg[1] - 140, pg[0] + 390, pg[1] - 82), gf, back((t - ta - 0.6) / 0.4))
        tc = st('spAc', 0)
        if t >= tc - 0.3:
            arrow(dl, pf, ps, YEL, 6, -0.25, ease((t - tc + 0.3) / 0.9))
            if t >= tc + 0.5: ring(dl, ps[0], ps[1], t)
            tsm = st('spAc', 1)
            if t >= st('spAc', 1) - 0.2:
                def sm(l, ox, oy):
                    dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 380, 104, CREAM, YEL, 4, 16)
                    txt(dd, (ox + 190, oy + 26), 'ISLA DE SAN MARTÍN', font(26), INK, 'mm')
                    l.alpha_composite(flag_small('fr', 64, 48, 5), (ox + 90, oy + 46))
                    if t >= st('spAc', 2) - 0.1: l.alpha_composite(flag_small('nl', 64, 48, 5), (ox + 226, oy + 46))
                    dd.line((ox + 190, oy + 44, ox + 190, oy + 98), fill=INK + (255,), width=4)
                panel(lay, (ps[0] + 45, ps[1] - 120, ps[0] + 425, ps[1] - 16), sm, back((t - st('spAc', 1) + 0.2) / 0.4))
        td = st('spAd', 1) - 0.15
        if t >= st('spAd', 0):
            def cnt(l, ox, oy):
                dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 640, 150, CREAM, YEL, 6, 26)
                l.alpha_composite(flag_small('fr', 96, 72, 6), (ox + 26, oy + 39))
                txt(dd, (ox + 150, oy + 46), 'FRANCIA', font(40), INK, 'lm')
                old = ease((t - td) / 0.3)
                txt(dd, (ox + 150, oy + 108), 'VECINOS:', font(32, 'SemiBold'), (110, 110, 120), 'lm')
                txt(dd, (ox + 330, oy + 108), '8', font(56), (170, 165, 150) if old > 0.5 else INK, 'mm')
                if old > 0:
                    dd.line((ox + 305, oy + 120, ox + 355, oy + 92), fill=(226, 52, 64, int(255 * old)), width=6)
                    ax = ox + 400; ay = oy + 106
                    dd.polygon([(ax - 26, ay - 7), (ax + 4, ay - 7), (ax + 4, ay - 18), (ax + 26, ay), (ax + 4, ay + 18), (ax + 4, ay + 7), (ax - 26, ay + 7)], fill=INK + (255,))
                    sc = back((t - td) / 0.4)
                    txt(dd, (ox + 490, oy + 104), '11', font(max(8, int(84 * sc))), (226, 52, 64), 'mm', 4, (255, 255, 255))
            panel(lay, (1220, 640, 1860, 790), cnt, back((t - st('spAd', 0)) / 0.4))
        tb = st('spAd', 3) - 0.1
        if t >= tb:
            def lb(l, ox, oy):
                dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 560, 74, DARK, YEL, 4, 18)
                l.alpha_composite(flag_small('br', 56, 42, 5), (ox + 16, oy + 16))
                txt(dd, (ox + 88, oy + 37), 'FRONTERA MÁS LARGA: 730 KM', font(30), (255, 255, 255), 'lm')
            panel(lay, (1260, 820, 1820, 894), lb, back((t - tb) / 0.4))
    elif sp['type'] == 'whisky':
        badge2(lay, t, sp['t0'], 'LA GUERRA DEL WHISKY')
        ph = to_scr(*HANS, cam); th = st('spBa', 3) - 0.1
        if t >= th:
            ring(dl, ph[0], ph[1], t, r0=28)
            def hn(l, ox, oy):
                dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 330, 84, DARK, YEL, 4, 16)
                txt(dd, (ox + 165, oy + 30), 'ISLA HANS', font(32), YEL, 'mm'); txt(dd, (ox + 165, oy + 62), '1,3 KM²', font(24, 'SemiBold'), (255, 255, 255), 'mm')
            panel(lay, (ph[0] + 60, ph[1] + 30, ph[0] + 390, ph[1] + 114), hn, back((t - th) / 0.4))
        # bandera clavada en la isla: canadiense y luego danesa
        tfc = st('spBb', 2); tfd = st('spBc', 1)
        if t >= tfc - 0.1:
            iso2 = 'dk' if t >= tfd else 'ca'
            u = back((t - (tfd if t >= tfd else tfc)) / 0.45)
            hgt = 120 * max(0.01, min(1.2, u)); x0, y0 = ph[0] - 4, ph[1]
            dl.rectangle((x0 - 3, y0 - hgt, x0 + 3, y0), fill=(240, 240, 240, 255), outline=INK + (255,))
            if hgt > 40:
                fl = flag_small(iso2, 84, 56, 4); wav = math.sin(t * 6) * 3
                lay.alpha_composite(fl, (int(x0 + 3), int(y0 - hgt + wav)))
            if t >= tfd and t < tfd + 0.6:   # la canadiense sale volando
                v = (t - tfd) / 0.6; fl = flag_small('ca', 84, 56, 4).rotate(-200 * v, expand=True)
                fl.putalpha(fl.getchannel('A').point(lambda q: int(q * (1 - v))))
                lay.alpha_composite(fl, (int(x0 + 60 + 260 * v), int(y0 - 120 + 200 * v * v)))
        if t >= st('spBb', 1) - 0.1:
            def yr(l, ox, oy):
                dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 200, 64, DARK, YEL, 3, 14); txt(dd, (ox + 100, oy + 32), '1984', font(40), YEL, 'mm')
            panel(lay, (1000, 205, 1200, 269), yr, back((t - st('spBb', 1) + 0.1) / 0.4) * (1 - ease((t - st('spBd', 2) + 0.3) / 0.3)))
        def bt_panel(x0, iso2, lab, col, lc, tt, hi=0.0):
            def bt(l, ox, oy):
                dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 330, 330, CREAM, YEL, 5 + int(4 * hi), 22)
                bottle(l, ox + 165, oy + 150, 200, col, lc)
                l.alpha_composite(flag_small(iso2, 44, 33, 4), (ox + 143, oy + 156))
                fs = 28
                while font(fs).getlength(lab) > 300: fs -= 1
                txt(dd, (ox + 165, oy + 296), lab, font(fs), INK, 'mm')
            panel(lay, (x0, 560, x0 + 330, 890), bt, back((t - tt) / 0.4) * (1 + 0.08 * hi))
        tw_ = st('spBb', 3) - 0.1; tl_ = st('spBc', 2) - 0.1
        pp = st('spBd', 0); ppe = st('spBd', 2)
        hiA = hiB = 0.0
        if pp <= t <= ppe:   # se pasan las botellas: rebote alterno
            ph_ = (t - pp) * 2.2; hiA = max(0, math.sin(ph_ * math.pi)); hiB = max(0, -math.sin(ph_ * math.pi))
        if t >= tw_: bt_panel(110, 'ca', 'WHISKY CANADIENSE', (170, 100, 40), (230, 40, 50), tw_, hiA)
        if t >= tl_: bt_panel(1480, 'dk', 'LICOR DANÉS', (60, 120, 70), (240, 240, 235), tl_, hiB)
        if pp - 0.2 <= t <= ppe + 0.2:
            u = ease((t - pp + 0.2) / 0.6)
            arrow(dl, (460, 640), (1470, 640), YEL, 7, -0.12, u); arrow(dl, (1470, 820), (460, 820), YEL, 7, -0.12, u)
            def yy(l, ox, oy):
                dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 420, 70, DARK, YEL, 4, 16); txt(dd, (ox + 210, oy + 35), '1984 → 2022'.replace('→', '-'), font(40), (255, 255, 255), 'mm')
            panel(lay, (750, 695, 1170, 765), yy, back((t - st('spBd', 1)) / 0.4) * (1 - ease((t - ppe) / 0.3)))
        tn = st('spBc', 3) - 0.1
        if tn <= t <= pp + 0.2:
            def note(l, ox, oy):
                dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 640, 120, (255, 252, 225), INK, 3, 10)
                txt(dd, (ox + 320, oy + 40), '«BIENVENIDOS A LA', font(38), INK, 'mm'); txt(dd, (ox + 320, oy + 86), 'ISLA DANESA»', font(38), (200, 30, 45), 'mm')
            panel(lay, (640, 700, 1280, 820), note, back((t - tn) / 0.4) * (1 - ease((t - pp) / 0.3)))
        tc = st('spBd', 2)
        if t >= tc - 0.1:
            def isl(l, ox, oy):
                dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 620, 300, CREAM, YEL, 6, 26)
                txt(dd, (ox + 310, oy + 38), '2022', font(46), (226, 52, 64), 'mm')
                cx, cy = ox + 310, oy + 165
                blob = [(cx - 190, cy + 10), (cx - 150, cy - 55), (cx - 40, cy - 80), (cx + 80, cy - 70), (cx + 180, cy - 30), (cx + 195, cy + 30), (cx + 120, cy + 75), (cx - 20, cy + 82), (cx - 140, cy + 60)]
                u = ease((t - st('spBd', 3)) / 0.8)
                if u <= 0: dd.polygon(blob, fill=(200, 190, 170, 255), outline=INK + (255,), width=4)
                else:
                    m = Image.new('L', l.size, 0); ImageDraw.Draw(m).polygon(blob, fill=255)
                    fa = Image.fromarray(flag('ca')).resize((400, 180)).convert('RGBA'); fb = Image.fromarray(flag('dk')).resize((400, 180)).convert('RGBA')
                    tmp = Image.new('RGBA', l.size, (0, 0, 0, 0)); tmp.alpha_composite(fa, (cx - 400, cy - 90)); tmp.alpha_composite(fb, (cx, cy - 90))
                    al = m.point(lambda v: int(v * u)); tmp.putalpha(Image.composite(tmp.getchannel('A'), Image.new('L', l.size, 0), al))
                    dd.polygon(blob, fill=(200, 190, 170, 255)); l.alpha_composite(tmp); dd.polygon(blob, outline=INK + (255,), width=4)
                    yl = cy - 95 + 190 * u
                    dd.line((cx, cy - 95, cx, yl), fill=(255, 255, 255, 255), width=7); dd.line((cx, cy - 95, cx, yl), fill=INK + (255,), width=3)
                if t >= st('spBd', 3) + 0.9:
                    a2 = back((t - st('spBd', 3) - 0.9) / 0.4)
                    txt(dd, (ox + 310, oy + 272), 'NUEVA FRONTERA: 1,2 KM', font(max(8, int(32 * a2))), INK, 'mm')
            panel(lay, (650, 700, 1270, 1000), isl, back((t - tc + 0.1) / 0.4))
    if fade < 1: lay.putalpha(lay.getchannel('A').point(lambda v: int(v * fade)))
    base.alpha_composite(lay)

# ------------------------------------------------------------------ fotograma
def frame(t):
    cam = cam_at(t); s = cam[2] / W
    img = map_frame(*cam).astype(np.float32)
    cur = None
    for c in CT:
        if t >= c['t0'] - 0.12: cur = c
    sp = sp_at(t)
    colL = np.zeros((H, W, 3), np.uint8); mskL = np.zeros((H, W), np.uint8); edges = []; fading = []
    for c in CT:
        if t < c['t1'] - 0.35 or not on_screen(c['iso'], cam): continue
        a_cat = ease((t - c['t1'] + 0.35) / 0.45); P_ = poly_screen(c['iso'], cam)
        if a_cat < 0.999: fading.append((c, P_, a_cat)); continue
        flat = [r for p_ in P_ for r in p_]
        if flat:
            cv2.fillPoly(colL, flat, CATS[c['cat']][2], lineType=cv2.LINE_8, shift=3)
            cv2.fillPoly(mskL, flat, 255, lineType=cv2.LINE_AA, shift=3); edges += flat
    if edges:
        colL = cv2.dilate(colL, np.ones((3, 3), np.uint8))
        m = mskL.astype(np.float32)[..., None] / 255 * 0.58
        img = img * (1 - m) + colL.astype(np.float32) * m
        lay = np.zeros((H, W), np.uint8); cv2.polylines(lay, edges, True, 255, 1, lineType=cv2.LINE_AA, shift=3)
        g_ = cv2.GaussianBlur(lay, (0, 0), 4).astype(np.float32)[..., None] / 255 * 0.22
        a = lay.astype(np.float32)[..., None] / 255 * 0.8
        img = img * (1 - g_) + 255 * g_; img = img * (1 - a) + 255 * a
    for c, P_, a_cat in fading:
        M = mask_of(P_); m = M.astype(np.float32)[..., None] / 255 * 0.58 * a_cat
        img = img * (1 - m) + np.array(CATS[c['cat']][2], np.float32) * m
        stroke(img, P_, (255, 255, 255), 1.6, 0.85 * a_cat, 0.25 * a_cat)
    if t < T_VAMOS + 0.6:   # gancho: los países se pintan al aterrizar su bandera
        a_out = 1 - ease((t - T_VAMOS + 0.1) / 0.5)
        for i, (iso, n) in enumerate(HOOK_FL):
            a = ease((t - T_FLY - 0.2 * i - 0.8) / 0.35) * a_out
            col = (150, 150, 160) if n == '?' else CATS[0 if HOOK_N[iso] == 0 else 1 if HOOK_N[iso] <= 3 else 2 if HOOK_N[iso] <= 6 else 3][2]
            if a > 0.01: fill_many(img, [iso], cam, col, 0.62 * a, edge=a)
    act = None; nbs = []
    for c in CT:
        if t < c['t0'] - 0.25 or t > c['t1'] + 0.2 or not on_screen(c['iso'], cam, 400): continue
        a_flag = ease((t - c['t0'] + 0.2) / 0.35) * (1 - ease((t - c['t1'] + 0.35) / 0.45))
        if a_flag <= 0.01: continue
        for j, (iso, lab, pt, word) in enumerate(c['nb']):   # vecinos: se iluminan en amarillo
            a = ease((t - c['nbt'][j] + 0.05) / 0.3) * a_flag
            if a <= 0.01: continue
            nbs.append((j, iso, lab, pt, a, c['nbt'][j]))
            if pt is None and on_screen(iso, cam):
                P_ = poly_screen(iso, cam); M = mask_of(P_); mm = M.astype(np.float32)[..., None] / 255 * 0.5 * a
                img = img * (1 - mm) + np.array(NBCOL, np.float32) * mm
                stroke(img, P_, NBCOL, 3.0, a, 0.8 * a)
        P_ = poly_screen(c['iso'], cam); M = mask_of(P_)
        flag_fill(img, c['iso'], cam, a_flag, M)
        stroke(img, P_, (15, 18, 24), 5, 0.55 * a_flag); stroke(img, P_, (255, 255, 255), 2.2, a_flag, 0.6 * a_flag)
        act = (c, a_flag, P_)
    sp_faces = special_map(t, sp, img, cam) if sp else []
    base = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert('RGBA')
    d0 = ImageDraw.Draw(base)
    # números de los países ya vistos
    hs = min(40, max(16, 80 / s))
    for c in CT:
        if c['t1'] > t or (act and act[0] is c) or not on_screen(c['iso'], cam, 50): continue
        x, y = label_scr(c['iso'], cam); u = ease((t - c['t1'] + 0.1) / 0.4)
        r = (hs if u >= 1 else 34 + (hs - 34) * u) / 2
        n = c.get('n_total', c['n']) if t >= wt('spAd', 'once') else c['n']
        col = CATS[c['cat']][2]
        d0.ellipse((x - r - 1, y - r + 2, x + r + 1, y + r + 3), fill=(0, 0, 0, 80))
        d0.ellipse((x - r, y - r, x + r, y + r), fill=DARK + (235,), outline=col + (255,), width=max(2, int(r * 0.18)))
        txt(d0, (x, y + 1), str(n), font(max(8, int(r * 1.15))), (255, 255, 255), 'mm')
    for j, iso, lab, pt, a, tt in nbs:
        x, y = nb_anchor(iso, pt, cam)
        if pt is not None: ring(d0, x, y, t, NBCOL, 14)
        nb_chip(d0, base, x, y, j + 1, lab.upper(), back((t - tt + 0.05) / 0.35) * min(1, a * 1.5))
    if act:
        c, a, P_ = act
        x0, y0, x1, y1 = country_screen(c['iso'], cam); fx, fy = label_scr(c['iso'], cam)
        talk = 0.0; tk = c['talk']
        if tk and tk['t0'] <= t <= tk['t1']: talk = min(1.0, vox_env(t) * 9)
        elif L['n_' + c['iso']]['t0'] <= t <= L['n_' + c['iso']]['segs'][0]['e']: talk = 0.0
        lk = (0.6, -0.2) if (tk and tk['t0'] - 0.3 <= t <= tk['t1'] + 0.5) else (0.25 * math.sin(t * 0.9), 0.1)
        fl = Image.new('RGBA', (W, H), (0, 0, 0, 0)); pa = back((t - c['t0'] + 0.1) / 0.45)
        mood = 'sad' if c['n'] == 0 and t >= c['pill'] else 'ok'
        if tiny(c['iso'], cam):
            dfl = ImageDraw.Draw(fl); rr = 26 + 6 * math.sin(t * 4)
            dfl.ellipse((fx - rr, fy - rr, fx + rr, fy + rr), outline=(255, 255, 255, 255), width=4)
            dfl.ellipse((fx - rr - 4, fy - rr - 4, fx + rr + 4, fy + rr + 4), outline=(15, 18, 24, 160), width=2)
            bx, by = fx + 160, fy - 170
            if bx > 1450: bx = fx - 160
            if by < 200: by = fy + 150
            dfl.line((fx + (bx - fx) * 0.2, fy + (by - fy) * 0.2, bx - (bx - fx) * 0.35, by - (by - fy) * 0.35), fill=(255, 255, 255, 255), width=4)
            R0 = 62 * max(0.01, pa); ball = countryball(c['iso2'], max(4, int(R0)))
            fl.alpha_composite(ball, (int(bx - ball.width / 2), int(by - ball.height / 2)))
            face(fl, bx, by - R0 * 0.05, R0 * 0.36, t, talk=talk, look=lk, blink_seed=c['idx'] * 1.3, mood=mood)
            fx, fy, R, y0, x0, x1 = bx, by, R0 * 0.5, by - R0 - 10, bx - R0, bx + R0
        else:
            R = max(14, min(46, 0.09 * min(x1 - x0, y1 - y0)))
            face(fl, fx, fy, R * max(0.01, pa), t, talk=talk, look=lk, blink_seed=c['idx'] * 1.3, mood=mood)
        if a < 1: fl.putalpha(fl.getchannel('A').point(lambda v: int(v * a)))
        base.alpha_composite(fl)
        d = ImageDraw.Draw(base); f = font(24); tw = f.getlength(c['name'].upper()) + 30
        lx0 = min(max(20, (x0 + x1) / 2 - tw / 2), 1600 - tw); ly0 = max(100, y0 - 50)
        d.rounded_rectangle((lx0, ly0, lx0 + tw, ly0 + 38), 10, fill=DARK + (int(235 * a),), outline=(255, 255, 255, int(90 * a)), width=2)
        txt(d, (lx0 + tw / 2, ly0 + 19), c['name'].upper(), f, (255, 255, 255, int(255 * a)), 'mm')
        if c['n'] == 0 and t >= c['pill']:   # isla sin vecinos: cartel "0"
            ap = back((t - c['pill']) / 0.4) * a
            def zz(l, ox, oy):
                dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 300, 64, DARK, CATS[0][2], 4, 16)
                txt(dd, (ox + 150, oy + 32), '0 VECINOS', font(34), (255, 255, 255), 'mm')
            panel(base, (fx - 150, fy + R * 2.2 + 10, fx + 150, fy + R * 2.2 + 74), zz, ap)
        if tk and tk['t0'] - 0.05 <= t <= min(tk['t1'] + 0.7, c['t1'] - 0.5):
            bubble(base, script_words(tk['id']), t, (fx + R * 1.2, fy - R * 0.9))
    for iso, a, tt in sp_faces:
        x0, y0, x1, y1 = country_screen(iso, cam); fx, fy = label_scr(iso, cam)
        if iso == 'CAN': fx, fy = to_scr(*pt_px((-80.0, 77.0)), cam)
        if iso == 'BRA': fx, fy = to_scr(*pt_px((-56.0, -4.0)), cam)
        if iso == 'GRL': fx, fy = to_scr(*pt_px((-40.0, 74.0)), cam)
        R_ = max(14, min(40, 0.09 * min(x1 - x0, y1 - y0)))
        fl = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        face(fl, fx, fy, R_ * max(0.01, back((t - tt) / 0.45)), t, look=(0.3 * math.sin(t), 0.1), blink_seed=len(iso) + ord(iso[0]), mood='ok')
        if a < 1: fl.putalpha(fl.getchannel('A').point(lambda v: int(v * a)))
        base.alpha_composite(fl)
    hud(t, base, cam, cur)
    special_hud(t, base, cam)
    return np.asarray(base.convert('RGB'))

if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'still':
        ims = [frame(float(x)) for x in sys.argv[3:]]
        cols = 2 if len(ims) > 1 else 1; rows = (len(ims) + cols - 1) // cols
        sheet = Image.new('RGB', (cols * 960, rows * 540))
        for i, im in enumerate(ims): sheet.paste(Image.fromarray(im).resize((960, 540), Image.LANCZOS), ((i % cols) * 960, (i // cols) * 540))
        sheet.save(sys.argv[2], quality=90)
        if len(ims) == 1: Image.fromarray(ims[0]).save(sys.argv[2].replace('.jpg', '_full.jpg'), quality=92)
    else:
        out = sys.argv[2]; f0, f1 = int(float(sys.argv[3]) * FPS), int(float(sys.argv[4]) * FPS)
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-crf', '10', '-preset', 'fast', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', out], stdin=subprocess.PIPE)
        import time; t0 = time.time()
        for fr in range(f0, f1):
            p.stdin.write(frame(fr / FPS).tobytes())
            if (fr - f0) % 300 == 0: print(fr, f'{(time.time() - t0) / max(1, fr - f0 + 1):.3f} s/f', flush=True)
        p.stdin.close(); p.wait()
