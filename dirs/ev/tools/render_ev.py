"""¿Qué Tiene? — vídeo largo "¿Qué país tiene más fronteras?" (motor de render_mb adaptado: vecinos que se iluminan y se cuentan).
  python3 tools/render_fr.py video out/part.mp4 T0 T1      (segundos; fotogramas int(T0*60) .. int(T1*60)-1)
  python3 tools/render_fr.py still out/x.jpg T1 T2 ...
"""
import json, math, subprocess, sys, wave
import numpy as np, cv2
from PIL import Image, ImageDraw
sys.path.insert(0, '/home/claude/ev/tools')
from qtlib import *
from qtlib import ee

P = '/home/claude/ev/'
S = json.load(open(P + 'data/script.json'))
TL = json.load(open(P + 'out/timeline.json'))
L = {l['id']: l for l in TL['lines']}
DUR = TL['dur']
NTOTAL = 197
YEL = (255, 206, 40); DARK = (17, 22, 30); CREAM = (255, 248, 230); INK = (28, 30, 36)
CATS = [('MENOS DE 65', 'menos de 65 años', (226, 52, 64)), ('DE 65 A 74', 'de 65 a 74 años', (240, 148, 36)),
        ('DE 75 A 79', 'de 75 a 79 años', (64, 178, 92)), ('80 O MÁS', '80 años o más', (40, 140, 225))]
CAT_SHORT = ['<65', '65-74', '75-79', '80+']
NBCOL = (40, 205, 235)
def catv(v): return 0 if v < 65 else 1 if v < 75 else 2 if v < 80 else 3
def catcol(v): return CATS[catv(v)][2]
CAT_BANNER = ['', '¡YA PASAMOS DE 65 AÑOS!', '¡YA PASAMOS DE 75 AÑOS!', '¡YA ESTAMOS EN 80 O MÁS!']

# ------------------------------------------------------------------ tiempos
def st(lid, k=0): return L[lid]['segs'][k]['s']
def se(lid, k=-1): return L[lid]['segs'][k]['e']
def wt(lid, pref, k=0, end=False):
    ws = L[lid]['words']
    hits = [w for w in ws if w['w'].lower().strip('¿?¡!.,:').startswith(pref.lower())]
    if not hits: return L[lid]['t0']
    w = hits[min(k, len(hits) - 1)]; return w['e'] if end else w['s']
def script_words(lid): return L[lid]['words']

GRP = {b['id']: b['members'] for b in S['blocks']}
BLK = {b['id']: b for b in S['blocks']}
def nb4(nb): return [tuple(x) + (None,) * (4 - len(x)) for x in nb]
CT = []
for i, c in enumerate(S['countries']):
    c = dict(c); c['iso2'] = G[c['iso']]['iso2'] if c['iso'] in G else 'va'; c['idx'] = i; c['kind_'] = 'c'; c['nb'] = []
    lid = c['lid']; c['nbt'] = []
    if c.get('blk'):
        c['grp'] = c['blk']; c['t0'] = st(lid, c['seg']) - (0.05 if c['seg'] else 0.0); c['pill'] = c['t0'] + 0.12
    else: c['t0'] = L[lid]['t0']; c['pill'] = st(lid, 1)
    c['talk'] = L.get('c_' + c['iso'])
    CT.append(c)
prevr = None
for c in CT: c['newreg'] = prevr is not None and c['cat'] != prevr; prevr = c['cat']
COBY = {c['iso']: c for c in CT}
SPS = []
for sp in S['specials'] + [{'id': 'fin', 'type': 'final', 'badge': 'LA GRAN DIFERENCIA', 'ids': ['fa']},
                           {'id': 'end', 'type': 'end', 'ids': ['e1', 'e2', 'e3']}]:
    x = dict(sp, t0=L[sp['ids'][0]]['t0'], kind_='s', tend=L[sp['ids'][-1]]['t1']); SPS.append(x)
SPBY = {x['id']: x for x in SPS}
ITEMS = sorted(CT + SPS, key=lambda x: x['t0'])
for k, x in enumerate(ITEMS):
    x['next_t0'] = ITEMS[k + 1]['t0'] if k + 1 < len(ITEMS) else DUR + 5
    x['t1'] = x['next_t0'] - (0.3 if x['kind_'] == 's' else 0.0)
for g, mem in GRP.items():   # los de un grupo se quedan activos hasta que acaba el grupo
    te = max(COBY[m]['t1'] for m in mem)
    for m in mem: COBY[m]['t1'] = te
    COBY[mem[0]]['gstart'] = True
GSPAN = {g: (L[g + '_0']['t0'], max(COBY[m]['t1'] for m in mem)) for g, mem in GRP.items()}
_gs = sorted(GSPAN.items(), key=lambda x: x[1][0])
for (g, (a0, a1)), nxt in zip(_gs, _gs[1:] + [(None, (1e9, 0))]):
    te = min(a1, nxt[1][0] - 0.15); GSPAN[g] = (a0, te)
    for m in GRP[g]: COBY[m]['t1'] = te
for sp in SPS:   # una escena especial termina cuando empieza la intro del bloque siguiente
    for g0, g1 in GSPAN.values():
        if sp['t0'] < g0 < sp['t1'] + 0.3: sp['t1'] = min(sp['t1'], g0 - 0.35)
def sp_at(t):
    for sp in SPS:
        if sp['t0'] - 0.5 <= t <= sp['t1'] + 0.3: return sp
    return None
T_FIN = L['fa']['t0']
T_VAMOS = L['h4']['t1']
UPCOMING = [(c['iso'], c['name']) for c in CT]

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
    return box_of([mbox(c['iso'])], 2.6, up=90, minw=1700.0)
HOOK_CAM = (10400.0, 4450.0, 13400.0)
WORLD = HOOK_CAM
def group_view(g):
    v = box_of([mbox(m) for m in GRP[g] if m not in ('FJI', 'KIR', 'TUV')] or [mbox(GRP[g][0])], 1.75, up=-40, minw=3000.0, dx=420)
    return v if v[2] < 7000 else WORLD
def ll_box(lo0, la0, lo1, la1):
    x0, y0 = pt_px((lo0, la1)); x1, y1 = pt_px((lo1, la0)); return (x0, y0, x1, y1)
SEG = [(0.0, None, HOOK_CAM, 0.0025)]
prevr = None
for i, c in enumerate(CT):
    v = box_of([mbox(c['iso'])], 2.6, up=60, minw=2200.0, dx=330) if c.get('grp') else view_country(c)
    if i == 0: st_, du = T_VAMOS - 0.05, c['t0'] + 0.6 - (T_VAMOS - 0.05)
    elif c.get('gstart') and GSPAN[c['grp']][0] < c['t0'] - 1.0: st_ = GSPAN[c['grp']][0] + 0.1; du = c['t0'] + 0.25 - st_
    elif c.get('grp'): st_, du = c['t0'] - 0.45, 0.7
    elif c['newreg']: st_, du = c['t0'] - 1.05, 1.6
    else: st_, du = c['t0'] - 0.55, 1.0
    SEG.append((st_, du, v, 0.018 if not c.get('grp') else 0.01))
BLUE = [('OKINAWA', 'JAPÓN', 'jp', (127.8, 26.4)), ('CERDEÑA', 'ITALIA', 'it', (9.0, 40.1)), ('ICARIA', 'GRECIA', 'gr', (26.15, 37.6)),
        ('NICOYA', 'COSTA RICA', 'cr', (-85.45, 10.15)), ('LOMA LINDA', 'EE. UU.', 'us', (-117.26, 34.05))]
SP_ISO = {'child': 'NGA', 'hiv': 'ZAF', 'then': 'IND', 'gap': 'RUS'}
def sp_view(sp):
    ty = sp['type']
    if ty in ('child', 'hiv', 'then'): return box_of([mbox(SP_ISO[ty])], 2.2, up=40, dx=300, minw=2000.0)
    if ty == 'gap': return box_of([ll_box(30, 40, 180, 74)], 1.2, up=90, dx=0)
    if ty == 'versus': return box_of([ll_box(-125, 5, -65, 50)], 1.15, up=-30, dx=0)
    if ty == 'blue': return box_of([ll_box(-125, 5, 135, 48)], 1.08, up=-80, dx=0)
    if ty == 'final': return box_of([ll_box(-18, 2, 22, 48)], 1.15, up=-40, dx=0)
    if ty == 'record': return box_of([mbox('FRA')], 2.2, up=40, dx=300, minw=2000.0)
    if ty == 'future': return box_of([mbox('ESP')], 2.2, up=40, dx=300, minw=2000.0)
    return WORLD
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
HOOK_FL = [('MCO', '86,7'), ('JPN', '85,1'), ('ESP', '84,1'), ('USA', '79,8'), ('BRA', '76,4'), ('MEX', '75,6'), ('NGA', '55,0')]
HOOK_OFF = {'MCO': (110, -70), 'ESP': (-170, 30), 'NGA': (0, -110), 'BRA': (-150, 0), 'JPN': (-150, 20), 'MEX': (90, 0), 'USA': (60, 0)}
HOOK_N = {iso: float(n.replace(',', '.')) for iso, n in HOOK_FL}
T_FLY = st('h2', 1) - 0.2
T_LEG = [st('h3', k) for k in range(4)]
TEASE = [(st('h4', 0), ['mx', 'ar'], '¿DÓNDE QUEDA TU PAÍS?'), (st('h4', 1), ['cr', 'us'], '¿MÁS QUE EE. UU.?'), (st('h4', 2) - 0.1, ['mc', 'ng'], '¡32 AÑOS DE DIFERENCIA!')]
def num_chip(iso2, num, h=72, col=YEL):
    f = font(int(h * 0.56)); tw = max(h * 0.9, f.getlength(num) + h * 0.5)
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
        chips = [num_chip(G[iso]['iso2'], n, 74, catcol(HOOK_N[iso])) for iso, n in HOOK_FL]
        tot = sum(c.width for c in chips) + 16 * (len(chips) - 1); x = 960 - tot / 2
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
            x += im.width + 16
        y1 = 600
        txt(dl, (960, y1), '¿CUÁNTO SE VIVE', font(96), (255, 255, 255), 'mm', 9, (14, 18, 26))
        txt(dl, (960, y1 + 125), 'EN CADA PAÍS?', font(124), YEL, 'mm', 11, (14, 18, 26))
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
                txt(dd, (ox + 180, oy + 66), 'AÑOS DE VIDA', font(20, 'SemiBold'), (255, 255, 255), 'mm', 2, dk)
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
    a_h = ease((t - CT[0]['t0'] + 0.45) / 0.45) * (1 - ease((t - T_FIN + 0.2) / 0.5))
    if a_h <= 0.01: return
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
    c = cur if cur is not None else CT[0]; idx = c['idx']
    shadow_box(lay, (540, 22, 1380, 86), 16, DARK, 235, (255, 255, 255, 50), 2)
    # icono: corazón
    hx, hy = 602, 52
    dl.ellipse((hx - 20, hy - 16, hx + 1, hy + 5), fill=(226, 52, 64)); dl.ellipse((hx - 1, hy - 16, hx + 20, hy + 5), fill=(226, 52, 64))
    dl.polygon([(hx - 19, hy - 1), (hx + 19, hy - 1), (hx, hy + 18)], fill=(226, 52, 64))
    txt(dl, (644, 50), '¿CUÁNTO SE VIVE EN CADA PAÍS?', font(29), (255, 255, 255), 'lm')
    txt(dl, (1362, 50), f'/ {NTOTAL}', font(21, 'SemiBold'), (200, 205, 215), 'rm')
    txt(dl, (1302, 50), str(idx + 1), font(31), YEL, 'rm')
    prog = (idx + ease((t - c['t0']) / 0.5)) / NTOTAL
    dl.rounded_rectangle((644, 72, 1362, 77), 3, fill=(255, 255, 255, 40))
    dl.rounded_rectangle((644, 72, 644 + max(6, 718 * min(1, prog)), 77), 3, fill=YEL + (255,))
    lay_main, dl_main = lay, dl
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
    sl = ease((t - c['t0'] + 0.2) / 0.4)
    a_blk = max([ease((t - g0 + 0.4) / 0.35) * (1 - ease((t - g1) / 0.35)) for g0, g1 in GSPAN.values() if g0 - 0.4 <= t <= g1 + 0.4] + [0.0])
    for j in range(-1, 7):
        k = idx + j
        if k < 0 or k >= len(UPCOMING): continue
        y = 112 + (j + (1 - sl)) * 50
        if y < 90 or y > 112 + 6 * 50: continue
        al = 1.0 if j >= 0 else max(0.0, 1 - sl)
        if j == 6: al = sl
        al *= 1 - a_blk
        if al <= 0.01: continue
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
            txt(dd, (ox + 42, oy + 79), CAT_SHORT[i] + ' AÑOS', font(14), (70, 70, 80), 'mm')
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
            txt(dd, (ox + 126, oy + 70), f"PUESTO {c['rank']} DE {NTOTAL}", font(23, 'SemiBold'), tuple(int(v * 0.8) for v in col), 'lm')
            ap = back((t - c['pill'] + 0.05) / 0.3)
            def big(l2, ox2, oy2):
                d2 = ImageDraw.Draw(l2); d2.rounded_rectangle((ox2, oy2, ox2 + 250, oy2 + 70), 18, fill=col + (255,), outline=(255, 255, 255, 255), width=4)
                txt(d2, (ox2 + 112, oy2 + 36), c['vs'], font(50), (255, 255, 255), 'rm', 3, tuple(int(v * 0.45) for v in col))
                txt(d2, (ox2 + 124, oy2 + 40), 'AÑOS', font(28), (255, 255, 255), 'lm', 3, tuple(int(v * 0.45) for v in col))
            scaled_layer(l, big, (ox + 630, oy + 11, ox + 880, oy + 81), max(0.01, ap))
        else:
            txt(dd, (ox + 126, oy + 70), 'ESPERANZA DE VIDA…', font(22, 'SemiBold'), (140, 140, 150), 'lm')
            dd.rounded_rectangle((ox + 770, oy + 26, ox + 840, oy + 66), 12, fill=(225, 220, 205, 255), outline=(150, 145, 135, 255), width=2)
            for q in range(3):
                ph = (t * 3 + q * 0.33) % 1
                dd.ellipse((ox + 786 + q * 16 - 4, oy + 46 - 4 - 3 * math.sin(ph * math.pi), ox + 786 + q * 16 + 4, oy + 46 + 4 - 3 * math.sin(ph * math.pi)), fill=(90, 90, 100, 255))
    scaled_layer(lay, card, (530, 966, 1430, 1058), 0.85 + 0.15 * min(1, pc) if pc < 1 else 1.0)
    sp = sp_at(t); a_sp = 0.0
    if sp: a_sp = ease((t - sp['t0'] + 0.3) / 0.35) * (1 - ease((t - sp['t1']) / 0.35))
    if a_sp > 0.01: lay.putalpha(lay.getchannel('A').point(lambda v: int(v * (1 - a_sp))))
    lay_main.alpha_composite(lay); lay = lay_main
    x = None
    for c2 in CT:
        if c2['newreg'] and c2['t0'] - 1.0 <= t <= c2['t0'] + 2.2: x = c2
    if x:
        ap = back((t - x['t0'] + 0.6) / 0.4) * (1 - ease((t - x['t0'] - 1.8) / 0.4))
        if ap > 0.01:
            def rg(l, ox, oy, nm=CAT_BANNER[x['cat']]):
                dd = ImageDraw.Draw(l); fw = font(46).getlength(nm) + 80; ox2 = ox + (800 - fw) / 2
                dd.rounded_rectangle((ox2, oy + 6, ox2 + fw, oy + 82), 22, fill=(0, 0, 0, 90))
                dd.rounded_rectangle((ox2, oy, ox2 + fw, oy + 76), 22, fill=YEL + (255,), outline=(255, 255, 255, 255), width=4)
                txt(dd, (ox2 + fw / 2, oy + 38), nm, font(46), INK, 'mm')
            scaled_layer(lay, rg, (560, 110, 1360, 186), ap)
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
    ty = sp['type']
    if ty in SP_ISO: return {SP_ISO[ty]: sp['t0']}
    if ty == 'versus': return {'CRI': sp['t0'], 'USA': sp['t0'] + 0.4}
    if ty == 'record': return {'FRA': sp['t0']}
    if ty == 'future': return {'ESP': sp['t0']}
    if ty == 'final': return {'MCO': sp['t0'], 'NGA': st('fa', 1) - 0.4}
    return {}
def special_map(t, sp, img, cam):
    fade = ease((t - sp['t0'] + 0.3) / 0.4) * (1 - ease((t - sp['t1']) / 0.4)); faces = []
    for iso, tt in sp_faces_times(sp).items():
        a = fade * ease((t - tt) / 0.4)
        if a <= 0.01 or not on_screen(iso, cam): continue
        P_ = poly_screen(iso, cam); M = mask_of(P_)
        flag_fill(img, iso, cam, a, M)
        stroke(img, P_, (15, 18, 24), 5, 0.55 * a); stroke(img, P_, (255, 230, 80), 3.0, a, 0.5 * a)
        faces.append((iso, a, tt))
    return faces
FACEPOS = {'spD': {'RUS': (95.0, 62.0)}, 'spE': {'USA': (-100.0, 39.0)}}
T_END = L['e1']['t0']
def ring(d, x, y, t, col=(255, 255, 255), r0=24):
    rr = r0 + 6 * math.sin(t * 5)
    d.ellipse((x - rr - 3, y - rr - 3, x + rr + 3, y + rr + 3), outline=(15, 18, 24, 170), width=3)
    d.ellipse((x - rr, y - rr, x + rr, y + rr), outline=col + (255,), width=5)
    d.ellipse((x - 7, y - 7, x + 7, y + 7), fill=YEL + (255,), outline=INK + (255,), width=2)
def special_hud(t, base, cam):
    sp = sp_at(t)
    if not sp: return
    fade = ease((t - sp['t0'] + 0.3) / 0.4) * (1 - ease((t - sp['t1']) / 0.4))
    if fade <= 0.01: return
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
    special_hud2(t, lay, dl, sp, cam)
    if fade < 1: lay.putalpha(lay.getchannel('A').point(lambda v: int(v * fade)))
    base.alpha_composite(lay)
def info_chip(lay, text, t, t_in, cx=960, cy=900, h=74, fs=36, fl=None, col=DARK, tc=(255, 255, 255), a_out=1.0):
    if t < t_in - 0.05: return
    f = font(fs); nfl = (len(fl) if isinstance(fl, list) else 1) if fl else 0; w = int(f.getlength(text) + 60 + h * 0.9 * nfl)
    def b(l, ox, oy):
        dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, w, h, col, YEL, 4, 18); x = ox + 30
        if fl:
            for k, f2 in enumerate(fl if isinstance(fl, list) else [fl]):
                l.alpha_composite(flag_small(f2, int(h * 0.8), int(h * 0.6), 5), (int(ox + 16 + k * h * 0.9), int(oy + h * 0.2)))
            x = ox + 30 + h * 0.9 * nfl
        txt(dd, (x + (w - (x - ox) - 30) / 2, oy + h / 2 + 1), text, f, tc, 'mm')
    panel(lay, (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), b, back((t - t_in) / 0.4) * a_out)
def val_card(lay, iso2, name, val, t, t_in, box, sub='AÑOS', valcol=None, t_val=None):
    x0, y0, x1, y1 = box; w = x1 - x0; h = y1 - y0
    def b(l, ox, oy):
        dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, w, h, CREAM, YEL, 5, 22)
        if iso2: l.alpha_composite(flag_small(iso2, 112, 84, 6), (int(ox + w / 2 - 56), int(oy + 18)))
        fs = 34
        while font(fs).getlength(name) > w - 24: fs -= 1
        txt(dd, (ox + w / 2, oy + (128 if iso2 else 40)), name, font(fs), INK, 'mm')
        tv = t_in if t_val is None else t_val
        if t >= tv - 0.05:
            sc = back((t - tv + 0.05) / 0.35)
            txt(dd, (ox + w / 2, oy + h - 78), val, font(max(8, int(64 * sc))), valcol or (226, 52, 64), 'mm', 4, (255, 255, 255))
        else: txt(dd, (ox + w / 2, oy + h - 78), '?', font(60), (150, 150, 160), 'mm')
        txt(dd, (ox + w / 2, oy + h - 28), sub, font(24, 'SemiBold'), (110, 110, 120), 'mm')
    panel(lay, box, b, back((t - t_in) / 0.4))
def kid(d, x, y, s, col):
    d.ellipse((x - 0.32 * s, y - s, x + 0.32 * s, y - 0.36 * s), fill=col)
    d.rounded_rectangle((x - 0.42 * s, y - 0.28 * s, x + 0.42 * s, y + 0.62 * s), int(0.2 * s), fill=col)
def special_hud2(t, lay, dl, sp, cam):
    ty = sp['type']
    if sp.get('badge'): badge2(lay, t, sp['t0'], sp['badge'])
    i0 = sp['ids'][0]; nseg = len(L[i0]['segs'])
    if ty == 'child':
        t1 = st('spAa', 1) - 0.1
        if t >= t1:
            def kc(l, ox, oy):
                dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 700, 300, CREAM, YEL, 6, 26)
                txt(dd, (ox + 350, oy + 50), '1 DE CADA 10 NIÑOS', font(48), INK, 'mm')
                for k in range(10):
                    a = ease((t - t1 - 0.25 - 0.07 * k) / 0.25)
                    if a <= 0: continue
                    col = (226, 52, 64, int(255 * a)) if k == 9 and t >= t1 + 1.2 else (90, 110, 140, int(255 * a))
                    kid(dd, ox + 80 + k * 60, oy + 165, 44, col)
                txt(dd, (ox + 350, oy + 255), 'NO LLEGA A LOS 5 AÑOS', font(34, 'SemiBold'), (200, 40, 55), 'mm')
            panel(lay, (1160, 400, 1860, 700), kc, back((t - t1) / 0.4))
        info_chip(lay, 'LA MEDIA BAJA MUCHO', t, st('spAa', 2), cx=1510, cy=790, fs=34)
    elif ty == 'hiv':
        def rb(l, ox, oy):
            dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 620, 300, CREAM, YEL, 6, 26)
            cx, cy = ox + 120, oy + 150
            dd.line((cx - 40, cy + 90, cx + 25, cy - 40), fill=(220, 30, 50), width=26); dd.line((cx + 40, cy + 90, cx - 25, cy - 40), fill=(220, 30, 50), width=26)
            dd.ellipse((cx - 45, cy - 95, cx + 45, cy - 5), outline=(220, 30, 50), width=24)
            l.alpha_composite(flag_small('za', 96, 72, 6), (ox + 240, oy + 40))
            txt(dd, (ox + 410, oy + 165), 'CASI 8 MILLONES', font(44), INK, 'mm')
            txt(dd, (ox + 410, oy + 225), 'CON VIH: Nº 1 DEL MUNDO', font(28, 'SemiBold'), (200, 40, 55), 'mm')
        tb = st('spBa', 1) - 0.1
        panel(lay, (1200, 400, 1820, 700), rb, back((t - tb) / 0.4))
    elif ty == 'then':
        def bars(l, ox, oy):
            dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 640, 380, CREAM, YEL, 6, 26)
            l.alpha_composite(flag_small('in', 72, 54, 5), (ox + 24, oy + 22)); txt(dd, (ox + 112, oy + 49), 'INDIA', font(40), INK, 'lm')
            for k, (yr, v, sg) in enumerate((('1960', 45.6, 0), ('2026', 72.7, 2))):
                tt = st('spCa', sg) if k else st('spCa', 1) - 0.2
                if t < tt - 0.05: continue
                u = ease((t - tt) / 0.8); y = oy + 130 + k * 120
                txt(dd, (ox + 30, y + 35), yr, font(36), INK, 'lm')
                bw = 360 * v / 86 * u; col = catcol(v)
                dd.rounded_rectangle((ox + 140, y + 5, ox + 140 + max(20, bw), y + 65), 14, fill=col + (255,), outline=(255, 255, 255, 255), width=3)
                txt(dd, (ox + 150 + max(20, bw), y + 35), f'{v * u:.1f}'.replace('.', ','), font(36), INK, 'lm')
        panel(lay, (1220, 330, 1860, 710), bars, back((t - sp['t0'] - 0.1) / 0.4))
        info_chip(lay, '+27 AÑOS', t, st('spCa', 2) + 0.8, cx=1540, cy=780, h=80, fs=46, col=YEL, tc=INK)
    elif ty == 'gap':
        val_card(lay, None, 'MUJERES', '79,5', t, sp['t0'] + 0.3, (1150, 560, 1450, 820), valcol=(200, 60, 140), t_val=wt('spDa', 'mujeres'))
        val_card(lay, None, 'HOMBRES', '67,9', t, sp['t0'] + 0.5, (1520, 560, 1820, 820), valcol=(40, 110, 200), t_val=wt('spDa', 'hombres'))
        info_chip(lay, 'CASI 12 AÑOS DE DIFERENCIA', t, wt('spDa', 'doce'), cx=1485, cy=900, fs=36, fl='ru')
        info_chip(lay, 'LA MAYOR DE EUROPA', t, st('spDa', 1), cx=1485, cy=990, fs=30, col=CREAM, tc=INK)
    elif ty == 'versus':
        val_card(lay, 'cr', 'COSTA RICA', '81,4', t, sp['t0'] + 0.1, (1160, 300, 1480, 620), valcol=CATS[3][2])
        val_card(lay, 'us', 'EE. UU.', '79,8', t, wt('spEa', 'estados'), (1540, 300, 1860, 620), valcol=CATS[2][2])
        tm = st('spEa', 1)
        if t >= tm - 0.1:
            def mn(l, ox, oy):
                dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 700, 170, DARK, YEL, 5, 22)
                txt(dd, (ox + 350, oy + 34), 'RIQUEZA POR PERSONA (2024)', font(26, 'SemiBold'), (200, 205, 215), 'mm')
                l.alpha_composite(flag_small('cr', 48, 36, 4), (ox + 40, oy + 85)); txt(dd, (ox + 100, oy + 103), '18.900 $', font(40), (255, 255, 255), 'lm')
                l.alpha_composite(flag_small('us', 48, 36, 4), (ox + 380, oy + 85)); txt(dd, (ox + 440, oy + 103), '86.200 $', font(40), YEL, 'lm')
                txt(dd, (ox + 350, oy + 148), 'CASI 5 VECES MÁS', font(22, 'SemiBold'), (255, 140, 140), 'mm')
            panel(lay, (1160, 660, 1860, 830), mn, back((t - tm + 0.1) / 0.4))
    elif ty == 'blue':
        for k, (pl, ctry, f2, ll) in enumerate(BLUE):
            tt = st('spFa', k + 1) - 0.1
            if t < tt: continue
            x, y = to_scr(*pt_px(ll), cam); ring(dl, x, y, t + k, (60, 170, 255), 20)
            def lb(l, ox, oy, pl=pl, ctry=ctry, f2=f2):
                dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 250, 80, CREAM, (60, 170, 255), 4, 16)
                l.alpha_composite(flag_small(f2, 52, 39, 4), (ox + 12, oy + 20))
                txt(dd, (ox + 76, oy + 28), pl, font(28), INK, 'lm'); txt(dd, (ox + 76, oy + 58), ctry, font(18, 'SemiBold'), (90, 90, 100), 'lm')
            dy = -110 if k % 2 == 0 else 40
            panel(lay, (x - 125, y + dy, x + 125, y + dy + 80), lb, back((t - tt) / 0.4))
    elif ty == 'record':
        val_card(lay, 'fr', 'JEANNE CALMENT', '122', t, st('spGa', 1) - 0.1, (1300, 300, 1720, 640), sub='AÑOS', valcol=CATS[3][2], t_val=st('spGa', 2))
        info_chip(lay, '1875 - 1997', t, st('spGa', 2) + 0.6, cx=1510, cy=710, fs=38)
    elif ty == 'future':
        val_card(lay, 'es', 'ESPAÑA EN 2040', '¿Nº 1?', t, sp['t0'] + 0.3, (1300, 300, 1720, 640), sub='DEL MUNDO', valcol=(226, 52, 64), t_val=st('spHa', 1))
        info_chip(lay, 'ESTUDIO: UNIV. DE WASHINGTON (2018)', t, sp['t0'] + 0.8, cx=1510, cy=710, fs=26)
    elif ty == 'final':
        val_card(lay, 'mc', 'MÓNACO', '86,7', t, sp['t0'], (120, 330, 440, 650), valcol=CATS[3][2])
        val_card(lay, 'ng', 'NIGERIA', '55,0', t, st('fa', 0) + 0.4, (1480, 330, 1800, 650), valcol=CATS[0][2])
        info_chip(lay, 'CASI 32 AÑOS DE DIFERENCIA', t, st('fa', 1), cy=985, h=90, fs=50, col=YEL, tc=INK)
    elif ty == 'end':
        a = ease((t - sp['t0'] + 0.2) / 0.6)
        veil = Image.new('RGBA', (W, H), (10, 14, 22, int(120 * a))); lay.alpha_composite(veil)
        def ttl(l, ox, oy):
            dd = ImageDraw.Draw(l); txt(dd, (ox + 500, oy + 50), 'RESULTADO FINAL', font(92), YEL, 'mm', 9, (14, 18, 26))
        panel(lay, (460, 150, 1460, 250), ttl, back((t - sp['t0']) / 0.45))
        for i, (nm, ex, col) in enumerate(CATS):
            tt = st('e2', 2 * i + 1); x = 960 + (i - 1.5) * 400
            if t < st('e2', 2 * i) - 0.1: continue
            def bx(l, ox, oy, i=i, nm=nm, col=col, tt=tt, ex=ex):
                dd = ImageDraw.Draw(l); dk = tuple(int(c * 0.45) for c in col)
                dd.rounded_rectangle((ox, oy + 8, ox + 360, oy + 288), 26, fill=(0, 0, 0, 100))
                dd.rounded_rectangle((ox, oy, ox + 360, oy + 280), 26, fill=col + (255,), outline=(255, 255, 255, 255), width=5)
                txt(dd, (ox + 180, oy + 52), ex.upper(), font(28), (255, 255, 255), 'mm', 3, dk)
                if t >= tt - 0.05:
                    sc = back((t - tt + 0.05) / 0.35); v = int(round(S['cats'][i] * min(1, ease((t - tt + 0.05) / 0.5))))
                    txt(dd, (ox + 180, oy + 160), str(v), font(max(8, int(120 * sc))), (255, 255, 255), 'mm', 6, dk)
                txt(dd, (ox + 180, oy + 248), 'PAÍSES', font(28, 'SemiBold'), (255, 255, 255), 'mm', 2, dk)
            panel(lay, (x - 180, 360, x + 180, 640), bx, back((t - st('e2', 2 * i) + 0.1) / 0.4))
        if t >= L['e3']['t0'] - 0.1:
            def cta(l, ox, oy):
                dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 1100, 190, CREAM, YEL, 6, 30)
                txt(dd, (ox + 550, oy + 70), '¿CUÁNTO SE VIVE EN TU PAÍS?', font(58), INK, 'mm')
                txt(dd, (ox + 550, oy + 140), 'TE LEO EN LOS COMENTARIOS', font(36, 'SemiBold'), (200, 60, 70), 'mm')
            panel(lay, (410, 730, 1510, 920), cta, back((t - L['e3']['t0'] + 0.1) / 0.45))
SHORT = {'KNA': 'S. Cristóbal', 'ATG': 'Antigua', 'VCT': 'S. Vicente', 'TTO': 'Trinidad', 'SLB': 'Salomón', 'MHL': 'Marshall', 'LCA': 'Sta. Lucía', 'STP': 'Santo Tomé', 'DMA': 'Dominica'}
def group_hud(t, base, cam):
    for g, mem in GRP.items():
        g0, g1 = GSPAN[g]
        if not (g0 - 0.4 <= t <= g1 + 0.4): continue
        sp = sp_at(t)
        if sp and sp['t0'] - 0.3 <= t: continue
        a_all = ease((t - g0 + 0.4) / 0.4) * (1 - ease((t - g1) / 0.4))
        lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
        n = len(mem); cols = 1 if n <= 7 else 2
        shown = sum(1 for m in mem if t >= COBY[m]['t0'] - 0.05); rows = max(1, (shown + cols - 1) // cols)
        cw, rh = 350, 54; w = cols * cw + 40; h = 86 + rows * rh + 16
        cur = None
        for m in mem:
            if t >= COBY[m]['t0'] - 0.05: cur = m
        def gp(l, ox, oy):
            dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, w, h, DARK, YEL, 4, 22)
            txt(dd, (ox + w / 2, oy + 42), BLK[g]['label'], font(36), YEL, 'mm')
            for k, iso in enumerate(mem):
                c = COBY[iso]; a = back((t - c['t0'] + 0.05) / 0.3)
                if a <= 0.01: continue
                col_, row = (k % cols, k // cols)
                x = ox + 20 + col_ * cw; y = oy + 80 + row * rh
                fl = ease(1 - (t - c['t0']) / 0.45) if t < c['t0'] + 0.45 else 0.0   # flash blanco al aparecer
                iscur = iso == cur
                bg = tuple(int(CREAM[j] * (1 - fl) + 255 * fl) for j in range(3)) if (iscur or fl > 0) else (36, 42, 54)
                xo = x + (1 - min(1, a)) * 60
                dd.rounded_rectangle((xo, y, xo + cw - 10, y + rh - 8), 12, fill=bg + (255,), outline=(255, 255, 255, 90), width=2)
                l.alpha_composite(flag_small(c['iso2'], 44, 33, 4), (int(xo + 10), int(y + 7)))
                nm = c['name'].upper(); fs = 22
                while fs > 12 and font(fs).getlength(nm) > 170: fs -= 1
                txt(dd, (xo + 66, y + 23), nm, font(fs), INK if (iscur or fl > 0) else (255, 255, 255), 'lm')
                colv = CATS[c['cat']][2]
                dd.rounded_rectangle((xo + cw - 112, y + 6, xo + cw - 18, y + rh - 14), 10, fill=colv + (255,), outline=(255, 255, 255, 255), width=2)
                txt(dd, (xo + cw - 65, y + 23), c['vs'], font(24), (255, 255, 255), 'mm', 2, tuple(int(v * 0.45) for v in colv))
        cx_ = 1880 - 760 / 2
        panel(lay, (cx_ - w / 2, 200, cx_ + w / 2, 200 + h), gp, 1.0)
        if cur and on_screen(cur, cam, 0):
            c = COBY[cur]; x, y = label_scr(cur, cam); ring(dl, x, y, t * 2, (255, 255, 255), 16)
            fl = 1 - ease((t - c['t0']) / 0.4)
            if fl > 0:
                r = 30 + 50 * (1 - fl); dl.ellipse((x - r, y - r, x + r, y + r), outline=(255, 255, 255, int(255 * fl)), width=6)
        if a_all < 1: lay.putalpha(lay.getchannel('A').point(lambda v: int(v * a_all)))
        base.alpha_composite(lay)

# ------------------------------------------------------------------ fotograma
def seen_col(c, t):
    return (84, 88, 104) if c.get('hide') and t < c['pill'] else CATS[c['cat']][2]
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
            cv2.fillPoly(colL, flat, seen_col(c, t), lineType=cv2.LINE_8, shift=3)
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
        img = img * (1 - m) + np.array(seen_col(c, t), np.float32) * m
        stroke(img, P_, (255, 255, 255), 1.6, 0.85 * a_cat, 0.25 * a_cat)
    if t < T_VAMOS + 0.6:   # gancho: los países se pintan al aterrizar su bandera
        a_out = 1 - ease((t - T_VAMOS + 0.1) / 0.5)
        for i, (iso, n) in enumerate(HOOK_FL):
            a = ease((t - T_FLY - 0.2 * i - 0.8) / 0.35) * a_out
            col = catcol(HOOK_N[iso])
            if a > 0.01: fill_many(img, [iso], cam, col, 0.62 * a, edge=a)
    act = None; nbs = []
    for c in CT:
        if t < c['t0'] - 0.25 or t > c['t1'] + 0.2 or not on_screen(c['iso'], cam, 400): continue
        a_flag = ease((t - c['t0'] + 0.2) / 0.35) * (1 - ease((t - c['t1'] + 0.35) / 0.45))
        if a_flag <= 0.01: continue
        for j, (iso, lab, pt, word) in enumerate([] if c.get('hide') else c['nb']):   # vecinos: se iluminan en amarillo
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
        if not c.get('grp') or c is cur or (c['talk'] and c['t0'] - 0.1 <= t <= c['talk']['t1'] + 0.5): act = (c, a_flag, P_)
    sp_faces = special_map(t, sp, img, cam) if sp else []
    SPF = sp_faces_times(sp) if sp else {}
    base = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert('RGBA')
    d0 = ImageDraw.Draw(base)
    # números de los países ya vistos
    hs = min(40, max(16, 80 / s))
    for c in CT:
        if c['t1'] > t or (act and act[0] is c) or not on_screen(c['iso'], cam, 50): continue
        if sp and c['iso'] in SPF and sp['t0'] - 0.5 <= t <= sp['t1'] + 0.3: continue
        x, y = label_scr(c['iso'], cam); u = ease((t - c['t1'] + 0.1) / 0.4)
        r = (hs if u >= 1 else 34 + (hs - 34) * u) / 2
        n = int(c['v'] + 0.5)
        col = seen_col(c, t)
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

        lk = (0.6, -0.2) if (tk and tk['t0'] - 0.3 <= t <= tk['t1'] + 0.5) else (0.25 * math.sin(t * 0.9), 0.1)
        fl = Image.new('RGBA', (W, H), (0, 0, 0, 0)); pa = back((t - c['t0'] + 0.1) / 0.45)
        mood = 'sad' if c['cat'] == 0 and t >= c['pill'] else 'ok'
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
        if tk and tk['t0'] - 0.05 <= t <= min(tk['t1'] + 0.7, c['t1'] - 0.5):
            bubble(base, script_words(tk['id']), t, (fx + R * 1.2, fy - R * 0.9), maxx=1100 if c.get('grp') else None, avoid=(lx0, ly0, lx0 + tw, ly0 + 38))
    for iso, a, tt in sp_faces:
        x0, y0, x1, y1 = country_screen(iso, cam); fx, fy = label_scr(iso, cam)
        if sp and iso in FACEPOS.get(sp['id'], {}): fx, fy = to_scr(*pt_px(FACEPOS[sp['id']][iso]), cam)
        R_ = max(14, min(40, 0.09 * min(x1 - x0, y1 - y0)))
        fl = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        face(fl, fx, fy, R_ * max(0.01, back((t - tt) / 0.45)), t, look=(0.3 * math.sin(t), 0.1), blink_seed=len(iso) + ord(iso[0]), mood='ok')
        if a < 1: fl.putalpha(fl.getchannel('A').point(lambda v: int(v * a)))
        base.alpha_composite(fl)
    group_hud(t, base, cam)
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
