"""¿Cuántos PAÍSES CABEN dentro de MÉXICO? — los países caen desde arriba y se aplastan en franjas horizontales
proporcionales a sus km² dentro de México (mapa de relieve, motor de ¿Qué Tiene?).
  python3 tools/render_mx.py video out/part.mp4 T0 T1
  python3 tools/render_mx.py still out/x.jpg T1 T2 ...
"""
import json, math, sys, os, subprocess, unicodedata, difflib
from functools import lru_cache
import numpy as np, cv2
from PIL import Image, ImageDraw
sys.path.insert(0, '/home/claude/mx/tools')
from qtlib import *
import ee

FPS = int(os.environ.get('FPS', '60'))
P = '/home/claude/mx/'
TL = json.load(open(P + 'out/timeline.json'))
TOTAL = TL['total']
L = {l['id']: l for l in TL['lines']}
AR = json.load(open(P + 'data/areas.json'))
KM = {k: v['km2'] for k, v in AR.items()}
REG = {k: v['reg'] for k, v in AR.items()}
NAME = {k: v['es'] for k, v in AR.items()}
NAME.update({'VAT': 'Ciudad del Vaticano', 'COD': 'R. D. del Congo', 'DOM': 'República Dominicana', 'BIH': 'Bosnia y Herzegovina',
             'ARE': 'Emiratos Árabes Unidos', 'KOS': 'Kósovo', 'GBR': 'Reino Unido', 'USA': 'Estados Unidos', 'SAU': 'Arabia Saudí'})
MEXKM = 1964375.0
ENV = np.load(P + 'out/vox_env.npy')
def vox(t):
    i = int(t * 100); return float(ENV[i]) if 0 <= i < len(ENV) else 0.0
DARK = (17, 22, 30); CREAM = (255, 248, 230); INK = (28, 30, 36); YEL = (255, 206, 40)
RED = (232, 56, 56); GREEN = (46, 170, 90)
def fmt(n): return f'{int(round(n)):,}'.replace(',', '.')
def fio(t, a, b, fi=0.3, fo=0.3): return ease((t - a) / fi) * (1 - ease((t - b) / fo))

# ------------------------------------------------------------------ palabras
def un(s): return ''.join(ch for ch in unicodedata.normalize('NFD', s.lower()) if unicodedata.category(ch) != 'Mn').strip('¿?¡!.,:;…"()')
def words(ids): return [w for i in ids for w in L[i]['words']]
def wfind(ids, key, after=-1.0, end=False):
    ws = [w for w in words(ids) if w['s'] >= after - 1e-6]
    kk = un(key)
    for w in ws:
        if un(w['w']).startswith(kk): return w['e'] if end else w['s']
    sc = [difflib.SequenceMatcher(None, kk, un(w['w'])[:len(kk) + 1]).ratio() for w in ws]
    if ws and max(sc) > 0.6:
        w = ws[int(np.argmax(sc))]; return w['e'] if end else w['s']
    print('NO ENCUENTRO', key, ids[0], file=sys.stderr)
    return max(after, L[ids[0]]['t0'])
def wt(lid, key, after=-1.0, end=False): return wfind([lid], key, after, end)
def T0(lid): return L[lid]['t0']
def T1(lid): return L[lid]['t1']

# ------------------------------------------------------------------ México en pantalla
CAM_M = (4733.0, 2807.0, 3800.0)
MPOL = poly_screen('MEX', CAM_M)
MMASK = mask_of(MPOL)
ys, xs = np.nonzero(MMASK > 127)
YTOP, YBOT, XMIN, XMAX = int(ys.min()), int(ys.max()), int(xs.min()), int(xs.max())
MW = XMAX - XMIN
# peso de cada fila en km² (la proyección aplanada no es de igual área: se corrige con la latitud)
s_ = CAM_M[2] / W
rowpx = (MMASK.astype(np.float32) / 255).sum(1)
def km2_per_px(y):
    py = CAM_M[1] + (y - H / 2) * s_; px = CAM_M[0]
    lo0, la0 = ee.from_px(px - 0.5, py - 0.5); lo1, la1 = ee.from_px(px + 0.5, py + 0.5)
    R_ = 6371.0; lat = math.radians((la0 + la1) / 2)
    return abs(math.radians(lo1 - lo0)) * R_ * math.cos(lat) * abs(math.radians(la1 - la0)) * R_ * s_ * s_
wrow = np.array([rowpx[y] * km2_per_px(y) if rowpx[y] > 0 else 0.0 for y in range(H)])
wrow *= MEXKM / wrow.sum()
CUMB = np.cumsum(wrow[::-1])[::-1]        # km² desde la fila y hasta abajo
def level_y(f):
    """fila (float) del borde superior cuando México está lleno en la fracción f (puede salir por arriba)."""
    k = f * MEXKM
    if k <= 0: return YBOT + 1.0
    if k >= MEXKM: return YTOP - (k - MEXKM) / MEXKM * (YBOT - YTOP)
    # CUMB decrece con y
    yy = np.arange(H)[::-1]; cc = CUMB[::-1]
    return float(np.interp(k, cc, yy))
MEX_ANCH = to_scr(*G['MEX']['label'], CAM_M)
MEXBALL = (max(110, XMIN - 10), YBOT - 150)

# ------------------------------------------------------------------ rondas
def ev(iso, t_drop, t_land=None, km=None, rej=None, name=None):
    return dict(iso=iso, km=km or KM[iso], td=t_drop, tl=t_land if t_land else t_drop + 0.55, rej=rej, name=name or NAME[iso])
def seq(ids, pairs, start=None):
    out, after = [], start if start is not None else T0(ids[0]) - 1.0
    for iso, key in pairs:
        t = wfind(ids, key, after); out.append((iso, t)); after = t + 0.05
    return out
ROUNDS = []
# Ronda 1
r1 = []
r1.append(ev('RUS', wt('L05', 'Rusia'), rej=T1('L06') - 0.2))
for iso, t in seq(['L07'], [('CAN', 'Canadá'), ('CHN', 'China'), ('USA', 'Estados')]): r1.append(ev(iso, t))
for iso, t in seq(['L08'], [('BRA', 'Brasil'), ('AUS', 'Australia')]): r1.append(ev(iso, t))
r1.append(ev('IND', wt('L09', 'India'))); r1.append(ev('ARG', wt('L10', 'Argentina'), rej=L['c_ARG']['t1'] + 0.1))
r1.append(ev('KAZ', wt('L11', 'Kazaj'))); r1.append(ev('DZA', wt('L12', 'Argelia'))); r1.append(ev('COD', wt('L13', 'República')))
r1.append(ev('SAU', wt('L14', 'Arabia'), rej=T1('L14') - 0.1))
r1.append(ev('IDN', wt('L16', 'Indonesia'), t_land=wt('L17', 'aplasta')))
ROUNDS.append(dict(n=1, title='LOS GIGANTES', t0=T0('L04'), t1=T0('L19') - 0.2, ev=r1))
# Ronda 2
r2 = [ev('GTM', wt('L20', 'Guatemala')), ev('BLZ', wt('L21', 'Belice'))]
for iso, t in seq(['L22'], [('HND', 'Honduras'), ('SLV', 'Salvador'), ('NIC', 'Nicaragua'), ('CRI', 'Costa'), ('PAN', 'Panamá')]): r2.append(ev(iso, t))
for iso, t in seq(['L24'], [('CUB', 'Cuba'), ('DOM', 'República'), ('HTI', 'Haití'), ('JAM', 'Jamaica'), ('BHS', 'Bahamas'), ('TTO', 'Trinidad')]): r2.append(ev(iso, t))
ti = wt('L24', 'islitas')
for k, iso in enumerate(['BRB', 'LCA', 'GRD', 'VCT', 'ATG', 'DMA', 'KNA']): r2.append(ev(iso, ti + 0.16 * k))
r2.append(ev('COL', wt('L26', 'Colombia'), t_land=wt('L27', 'aprieta')))
r2.append(ev('ECU', wt('L29', 'Ecuador'), rej=T1('L29') + 0.4))
ROUNDS.append(dict(n=2, title='LOS VECINOS', t0=T0('L19'), t1=T0('L30') - 0.2, ev=r2))
# Ronda 3
r3 = [ev('ESP', wt('L31', 'España')), ev('FRA', wt('L32', 'Francia'), km=551500, name='Francia (sin islas)'), ev('DEU', wt('L33', 'Alemania')),
      ev('ITA', wt('L34', 'Italia')), ev('GBR', wt('L35', 'Reino'))]
r3.append(ev('LUX', wt('L37', 'Luxemburgo')))
for iso, t in seq(['L38'], [('AND', 'Andorra'), ('MLT', 'Malta'), ('SMR', 'Marino'), ('MCO', 'Mónaco'), ('VAT', 'Vaticano')]): r3.append(ev(iso, t))
r3.append(ev('LIE', wt('L40', 'Liechtenstein'), rej=L['c_LIE']['t1'] + 0.1))
ROUNDS.append(dict(n=3, title='LAS POTENCIAS DE EUROPA', t0=T0('L30'), t1=wt('L42', 'Vaciamos') - 0.1, ev=r3))
# Ronda 4: del más pequeño al más grande
ORD = sorted(KM, key=lambda k: KM[k])[:86]
KEY = {'VAT': 'Vaticano', 'SMR': 'Marino', 'MHL': 'Marshall', 'KNA': 'Cristóbal', 'VCT': 'Vicente', 'ATG': 'Antigua', 'LCA': 'Lucía', 'STP': 'Tomé',
       'TTO': 'Trinidad', 'TLS': 'Timor', 'SLV': 'Salvador', 'MKD': 'Macedonia', 'GNQ': 'Ecuatorial', 'SLB': 'Salomón', 'GNB': 'Guinea-B',
       'NLD': 'Países', 'DOM': 'Dominicana', 'CRI': 'Costa', 'BIH': 'Bosnia', 'LKA': 'Sri', 'SLE': 'Sierra', 'CZE': 'Chequia', 'ARE': 'Emiratos',
       'PLW': 'Palaos', 'BHR': 'Baréin', 'FJI': 'Fiyi', 'KOS': 'Kósovo', 'SWZ': 'Esuatini', 'GMB': 'Gambia', 'DJI': 'Yibuti', 'RWA': 'Ruanda',
       'BRN': 'Brunéi', 'QAT': 'Catar', 'LSO': 'Lesoto', 'TWN': 'Taiwán', 'BTN': 'Bután', 'CHE': 'Suiza', 'DNK': 'Dinamarca', 'BEL': 'Bélgica',
       'MDA': 'Moldavia', 'SVK': 'Eslovaquia', 'HRV': 'Croacia', 'LVA': 'Letonia', 'LTU': 'Lituania', 'GEO': 'Georgia', 'IRL': 'Irlanda',
       'SRB': 'Serbia', 'CPV': 'Cabo', 'MUS': 'Mauricio', 'COM': 'Comoras', 'KIR': 'Kiribati', 'DMA': 'Dominica', 'TON': 'Tonga', 'SGP': 'Singapur',
       'FSM': 'Micronesia', 'AND': 'Andorra', 'SYC': 'Seychelles', 'BRB': 'Barbados', 'GRD': 'Granada', 'MLT': 'Malta', 'MDV': 'Maldivas',
       'LIE': 'Liechtenstein', 'TUV': 'Tuvalu', 'NRU': 'Nauru', 'MCO': 'Mónaco', 'LUX': 'Luxemburgo', 'WSM': 'Samoa', 'PSE': 'Palestina',
       'CYP': 'Chipre', 'LBN': 'Líbano', 'JAM': 'Jamaica', 'VUT': 'Vanuatu', 'BHS': 'Bahamas', 'MNE': 'Montenegro', 'KWT': 'Kuwait', 'SVN': 'Eslovenia',
       'ISR': 'Israel', 'BLZ': 'Belice', 'HTI': 'Haití', 'BDI': 'Burundi', 'ALB': 'Albania', 'ARM': 'Armenia', 'MNE_': '', 'TGO': 'Togo', 'PAN': 'Panamá'}
R4IDS = [f'L{i:02d}' for i in range(43, 66)]
r4 = []; after = T0('L43')
for iso in ORD[:85]:
    t = wfind(R4IDS, KEY.get(iso, NAME[iso].split()[0]), after); after = t + 0.05
    r4.append(ev(iso, t))
r4[-1]['tl'] = wt('L66', 'aplasta')     # Emiratos
r4.append(ev('AUT', wt('L67', 'Austria'), rej=L['c_AUT']['t1'] + 0.2))
ROUNDS.append(dict(n=4, title='DEL MÁS PEQUEÑO AL MÁS GRANDE', t0=T0('L41'), t1=TOTAL + 1, fill_from=wt('L42', 'Vaciamos'), ev=r4))
SQ = 0.5
for R in ROUNDS:
    f = 0.0; evs = R['ev']
    for k, e in enumerate(evs):
        e['frac'] = e['km'] / MEXKM; e['f0'] = f
        e['fits'] = f + e['frac'] <= 1.0 + 1e-9
        if not e['fits'] and e['rej'] is None:
            nxt = evs[k + 1]['td'] if k + 1 < len(evs) else e['tl'] + 2.5
            e['rej'] = max(nxt - 0.08, e['tl'] + SQ + 0.6)
        if e['fits']: f += e['frac']
        e['over'] = (f + e['frac'] - 1.0) * MEXKM if not e['fits'] else 0
    R['fill_end'] = f
def round_at(t):
    for R in ROUNDS:
        if R['t0'] - 0.5 <= t < R['t1']: return R
    return None

# ------------------------------------------------------------------ cámara
WORLD = (10200.0, 4300.0, 17500.0)
def cam_at(t):
    a = T0('L00') + 0.6; b = a + 3.2
    if t < b:
        u = ease((t - a) / (b - a))
        lw = math.log(WORLD[2]) + (math.log(CAM_M[2]) - math.log(WORLD[2])) * u
        return (WORLD[0] + (CAM_M[0] - WORLD[0]) * u, WORLD[1] + (CAM_M[1] - WORLD[1]) * u, math.exp(lw))
    return CAM_M

# ------------------------------------------------------------------ dibujo de países
@lru_cache(None)
def flag_arr(iso): return flag(G[iso]['iso2'] if iso in G else 'va')
def sil_polys(iso, k, cx, cy):
    """polígonos del país a escala k (px de pantalla por px de mapa), centrados en (cx, cy); en 1/8 px."""
    b = mbox(iso); mx, my = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
    tol = 0.5
    for t_ in (1, 2, 4, 8, 16, 32):
        if t_ <= 0.7 / max(k, 1e-3): tol = t_
    return [[(((r - (mx, my)) * k + (cx, cy)) * 8).round().astype(np.int32) for r in rings] for rings in G[iso]['simp'][tol]]
def disp_k(iso):
    b = mbox(iso); s = CAM_M[2] / W; dim = max(b[2] - b[0], b[3] - b[1]) / s
    return (1 / s) * min(1.0, 760 / max(dim, 1))
def draw_sil(img, iso, cx, cy, k, alpha=1.0):
    b = mbox(iso); bw, bh = (b[2] - b[0]) * k, (b[3] - b[1]) * k
    polys = sil_polys(iso, k, cx, cy); flat = [r for p in polys for r in p]
    x0, y0 = int(cx - bw / 2) - 6, int(cy - bh / 2) - 6; x1, y1 = int(cx + bw / 2) + 7, int(cy + bh / 2) + 7
    rx0, ry0, rx1, ry1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
    if rx1 - rx0 < 2 or ry1 - ry0 < 2: return
    rw, rh = rx1 - rx0, ry1 - ry0
    m = np.zeros((rh, rw), np.uint8); fl8 = [r - np.array([rx0 * 8, ry0 * 8], np.int32) for r in flat]
    cv2.fillPoly(m, fl8, 255, lineType=cv2.LINE_AA, shift=3)
    fa = flag_arr(iso); fh, fw = fa.shape[:2]
    kx, ky = max(1.0, bw * 1.04) / fw, max(1.0, bh * 1.04) / fh; ky = min(max(ky, kx / 2.6), kx * 2.6)
    A = np.array([[kx, 0, cx - fw / 2 * kx - rx0], [0, ky, cy - fh / 2 * ky - ry0]])
    f = cv2.warpAffine(fa, A, (rw, rh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
    roi = img[ry0:ry1, rx0:rx1]
    sh = cv2.GaussianBlur(m, (0, 0), 6).astype(np.float32)[..., None] / 255 * 0.45 * alpha
    roi[:] = roi * (1 - sh)
    a = m.astype(np.float32)[..., None] / 255 * alpha
    roi[:] = roi * (1 - a) + f * a
    lay = np.zeros((rh, rw), np.uint8); cv2.polylines(lay, fl8, True, 255, 5, lineType=cv2.LINE_AA, shift=3)
    a2 = lay.astype(np.float32)[..., None] / 255 * 0.6 * alpha; roi[:] = roi * (1 - a2) + np.array(DARK, np.float32) * a2
    lay = np.zeros((rh, rw), np.uint8); cv2.polylines(lay, fl8, True, 255, 2, lineType=cv2.LINE_AA, shift=3)
    a2 = lay.astype(np.float32)[..., None] / 255 * alpha; roi[:] = roi * (1 - a2) + 255 * a2

def flag_rect(iso, x0, y0, x1, y1):
    """bandera estirada al rectángulo (enteros) → array (h, w, 3) float."""
    w_, h_ = max(1, x1 - x0), max(1, y1 - y0)
    fa = flag_arr(iso)
    if h_ < 3:   # franja finísima: color medio de la bandera
        return np.broadcast_to(fa.reshape(-1, 3).mean(0).astype(np.float32), (h_, w_, 3)).copy()
    return cv2.resize(fa, (w_, h_), interpolation=cv2.INTER_AREA if h_ < fa.shape[0] else cv2.INTER_LINEAR).astype(np.float32)

CONT = {'EUROPA': (60, 120, 230), 'ASIA': (240, 180, 30), 'ÁFRICA': (236, 118, 14), 'AMÉRICA': (46, 170, 90), 'OCEANÍA': (160, 80, 210)}
def cont_of(iso):
    r = REG[iso].upper()
    if 'EUROPA' in r: return 'EUROPA'
    if 'ASIA' in r or 'ORIENTE' in r: return 'ASIA'
    if 'ÁFRICA' in r or 'AFRICA' in r: return 'ÁFRICA'
    if 'OCEAN' in r: return 'OCEANÍA'
    return 'AMÉRICA'

OVER_BOX = [None]
_colany = MMASK > 127
@lru_cache(None)
def row_ext(y0, y1):
    a, b = max(YTOP, y0), min(YBOT + 1, y1)
    if b <= a: return XMIN, XMAX + 1
    xs_ = np.nonzero(_colany[a:b].any(0))[0]
    return (int(xs_.min()), int(xs_.max()) + 1) if len(xs_) else (XMIN, XMAX + 1)
def draw_fill(img, t, R):
    OVER_BOX[0] = None
    """franjas dentro de México + el país que entra."""
    if R is None: return None
    fade = ease((t - R['t0'] + 0.4) / 0.4) * (1 - ease((t - R['t1'] + 0.5) / 0.5))
    t_from = R.get('fill_from', R['t0'])
    if t < t_from - 0.6: return None
    bandsL = np.zeros((H, W, 3), np.float32); bandA = np.zeros((H, W), np.float32)
    lines_ = []; labels = []
    active = None; over_draw = None
    level = 0.0
    for e in R['ev']:
        if t < e['td']: break
        f0, f1 = e['f0'], e['f0'] + e['frac']
        if t < e['tl']:          # cayendo
            active = ('fall', e); continue
        u = (t - e['tl']) / SQ
        if e['fits']:
            yb = level_y(f0); yt_fin = level_y(f1)
            if u < 1:
                yt = YTOP + (yt_fin - YTOP) * back(u) if u > 0 else YTOP
                active = ('squash', e)
            else: yt = yt_fin
            y0, y1 = int(math.floor(min(yt, yb))), int(math.ceil(yb))
            y0 = max(y0, YTOP - 2)
            if y1 - y0 >= 1:
                bx0, bx1 = row_ext(y0, y1)
                bandsL[y0:y1, bx0:bx1] = flag_rect(e['iso'], bx0, y0, bx1, y1)
                if CONT_T and t >= CONT_T.get(cont_of(e['iso']), 1e9):
                    k_ = ease((t - CONT_T[cont_of(e['iso'])]) / 0.4); c_ = np.array(CONT[cont_of(e['iso'])], np.float32)
                    bandsL[y0:y1, bx0:bx1] = bandsL[y0:y1, bx0:bx1] * (1 - 0.85 * k_) + c_ * 0.85 * k_
                bandA[y0:y1] = 1.0
                if yb - yt > 3: lines_.append(int(round(yt)))
                if yb - yt >= 24 and u >= 1: labels.append((e, (yt + yb) / 2, yb - yt))
            level = f1 if u >= 1 else f0 + e['frac'] * min(1, max(0, back(u)))
        else:
            if t >= e['rej'] + 0.6: continue
            yb = level_y(f0); yt_fin = max(112.0, level_y(f1))
            yt = YTOP + (yt_fin - YTOP) * back(min(1, u)) if u > 0 else YTOP
            fly = ease((t - e['rej']) / 0.6) if t >= e['rej'] else 0
            over_draw = (e, yt - fly * 900, yb - fly * 900, 1 - fly)
            active = ('over', e)
    R['_level'] = level
    m = MMASK.astype(np.float32) / 255 * bandA * 0.96 * fade
    # relieve debajo: sombreado suave para que no quede plano
    lum = cv2.cvtColor(np.clip(img, 0, 255).astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32)
    hp = lum - cv2.GaussianBlur(lum, (0, 0), 6)
    bandsL = np.clip(bandsL * np.clip(0.92 + hp / 90, 0.75, 1.15)[..., None], 0, 255)
    img[:] = img * (1 - m[..., None]) + bandsL * m[..., None]
    # separadores blancos
    if lines_:
        sep = np.zeros((H, W), np.float32)
        for y in lines_:
            if 0 <= y < H: sep[max(0, y - 1):y + 2] = 1.0
        sa = sep * (MMASK.astype(np.float32) / 255) * 0.9 * fade
        img[:] = img * (1 - sa[..., None]) + 255 * sa[..., None]
    # el que no cabe: bloque que sobresale por arriba
    if over_draw:
        e, yt, yb, al = over_draw
        y0, y1 = int(max(-400, yt)), int(yb)
        if y1 > y0 and al > 0.01:
            blk = flag_rect(e['iso'], XMIN, y0, XMAX + 1, y1)
            yy0, yy1 = max(0, y0), min(H, y1)
            if yy1 > yy0:
                sub = blk[yy0 - y0:yy1 - y0]
                inside = MMASK[yy0:yy1, XMIN:XMAX + 1].astype(np.float32) / 255
                above = np.zeros_like(inside); topm = max(0, min(YTOP + 8, yy1) - yy0)
                # por encima de México: rectángulo entero (sobresale)
                above[:topm] = 1.0
                for r_ in range(topm):
                    yrow = yy0 + r_
                    if yrow >= YTOP: above[r_] = inside[r_]
                a = np.maximum(inside, above) * al
                pulse = 0.5 + 0.5 * math.sin(t * 14)
                tint = sub * (1 - 0.25 * pulse) + np.array(RED, np.float32) * 0.25 * pulse
                reg = img[yy0:yy1, XMIN:XMAX + 1]
                reg[:] = reg * (1 - a[..., None]) + tint * a[..., None]
                # borde rojo del bloque de fuera
                if y0 < YTOP:
                    hy0, hy1 = max(0, y0), YTOP
                    yy_, xx_ = np.mgrid[hy0:hy1, XMIN:XMAX + 1]
                    hat = (((xx_ + yy_ + int(t * 60)) % 46) < 16).astype(np.float32) * 0.45 * al
                    reg2 = img[hy0:hy1, XMIN:XMAX + 1]
                    reg2[:] = reg2 * (1 - hat[..., None]) + np.array(RED, np.float32) * hat[..., None]
                    cv2.rectangle(img, (XMIN, hy0), (XMAX, YTOP), RED, 7, cv2.LINE_AA)
                    OVER_BOX[0] = (XMIN, hy0, XMAX, YTOP, e, al)
    # contorno de México
    stroke(img, MPOL, (255, 255, 255), 4, 0.95, 0.5)
    return active, labels, fade

# ------------------------------------------------------------------ HUD
def round_chip(base, t, R):
    a = ease((t - R['t0']) / 0.4) * (1 - ease((t - R['t1'] + 0.4) / 0.4))
    if a <= 0.01: return
    d = ImageDraw.Draw(base); f1 = font(26); f2 = font(30)
    lab = f'RONDA {R["n"]}'; tit = R['title']
    w1 = f1.getlength(lab) + 30; w2 = f2.getlength(tit) + 36
    x, y = 28, 24
    shadow_box(base, (x, y, x + w1 + w2 + 8, y + 58), 16, DARK, int(235 * a), outline=(255, 255, 255, int(120 * a)), ow=2, sh=4)
    d.rounded_rectangle((x + 6, y + 6, x + 6 + w1, y + 52), 12, fill=YEL + (int(255 * a),))
    txt(d, (x + 6 + w1 / 2, y + 29), lab, f1, INK + (int(255 * a),), 'mm')
    txt(d, (x + 8 + w1 + w2 / 2, y + 29), tit, f2, (255, 255, 255, int(255 * a)), 'mm')

def counter(base, t, R):
    a = ease((t - R['t0'] - 0.2) / 0.4) * (1 - ease((t - R['t1'] + 0.4) / 0.4))
    if a <= 0.01: return
    n = sum(1 for e in R['ev'] if e['fits'] and t >= e['tl'] + SQ * 0.6)
    lv = R.get('_level', 0.0)
    ov = None
    for e in R['ev']:
        if not e['fits'] and e['tl'] <= t < e['rej']: ov = e
    x0, y0, x1, y1 = 1480, 22, 1892, 158
    shadow_box(base, (x0, y0, x1, y1), 22, CREAM, int(255 * a), outline=(255, 255, 255, int(255 * a)), ow=4)
    d = ImageDraw.Draw(base)
    txt(d, (x0 + 22, y0 + 18), 'DENTRO DE MÉXICO', font(26), INK + (int(255 * a),))
    txt(d, (x1 - 22, y0 + 6), str(n), font(64), INK + (int(255 * a),), 'ra')
    txt(d, (x1 - 22, y0 + 72), 'países' if n != 1 else 'país', font(20, 'SemiBold'), (110, 110, 120, int(255 * a)), 'ra')
    bx0, by0, bx1, by1 = x0 + 22, y0 + 62, x1 - 110, y0 + 98
    d.rounded_rectangle((bx0, by0, bx1, by1), 14, fill=(225, 220, 205, int(255 * a)))
    if ov:
        col = RED; frac = 1.0; lab = '¡NO CABE!'
    else:
        frac = min(1.0, lv); col = GREEN if lv < 0.9 else (245, 150, 20)
        lab = (f'{lv * 100:.2f}' if lv < 0.01 else f'{lv * 100:.1f}' if lv < 0.995 else f'{lv * 100:.1f}').replace('.', ',') + ' % LLENO'
    if frac > 0.003: d.rounded_rectangle((bx0, by0, bx0 + max(28, (bx1 - bx0) * frac), by1), 14, fill=col + (int(255 * a),))
    txt(d, ((bx0 + bx1) / 2, (by0 + by1) / 2 + 1), lab, font(22), INK + (int(255 * a),) if not ov else (255, 255, 255, int(255 * a)), 'mm', 2 if not ov else 0, (255, 255, 255))
    if not ov and 0.002 < lv:
        txt(d, (x0 + 22, by1 + 8), f'Quedan {fmt(max(0, (1 - lv) * MEXKM))} km² libres', font(19, 'SemiBold'), (90, 90, 100, int(255 * a)))

def country_card(base, t, e, a):
    if a <= 0.01: return
    x0, y0, w_, h_ = 1440, 950, 452, 104
    def dr(l, ox, oy):
        dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, w_, h_)
        fl = flag_small(G[e['iso']]['iso2'], 96, 72, 8)
        dd.rounded_rectangle((ox + 14, oy + 14, ox + 14 + 104, oy + 14 + 80), 10, fill=(255, 255, 255, 255), outline=(30, 30, 36, 255), width=2)
        l.alpha_composite(fl, (ox + 18, oy + 18))
        nm = e['name'].upper(); sz = 34
        while font(sz).getlength(nm) > w_ - 150 and sz > 18: sz -= 1
        txt(dd, (ox + 134, oy + 18), nm, font(sz), INK)
        txt(dd, (ox + 134, oy + 62), f"{fmt(e['km'])} km²", font(28, 'SemiBold'), (90, 90, 100))
    panel(base, (x0, y0, x0 + w_, y0 + h_), dr, back((t - e['td'] + 0.05) / 0.35) * a)

MSGS = []
def msg(t0, t1, title, sub=None, col=YEL, y=None, big=False): MSGS.append(dict(t0=t0, t1=t1, title=title, sub=sub, col=col, y=y, big=big))
def draw_msgs(base, t):
    for m in MSGS:
        if not (m['t0'] - 0.1 <= t <= m['t1'] + 0.35): continue
        ap = back((t - m['t0']) / 0.4) * (1 - ease((t - m['t1']) / 0.3))
        if ap <= 0.01: continue
        f1 = font(64 if m['big'] else 46); f2 = font(30, 'SemiBold')
        w_ = max(f1.getlength(m['title']), f2.getlength(m['sub']) if m['sub'] else 0) + 70
        h_ = (92 if m['big'] else 74) + (46 if m['sub'] else 0)
        cx = 820; cy = m['y'] or 205
        def dr(l, ox, oy):
            dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, w_, h_, fill=CREAM)
            dd.rounded_rectangle((ox + 10, oy + 10, ox + w_ - 10, oy + (82 if m['big'] else 64)), 16, fill=m['col'] + (255,))
            tc = INK if m['col'] == YEL else (255, 255, 255)
            txt(dd, (ox + w_ / 2, oy + (46 if m['big'] else 37)), m['title'], f1, tc, 'mm')
            if m['sub']: txt(dd, (ox + w_ / 2, oy + h_ - 30), m['sub'], f2, INK, 'mm')
        panel(base, (cx - w_ / 2, cy - h_ / 2, cx + w_ / 2, cy + h_ / 2), dr, ap)

# mensajes del guion
msg(wt('L06', 'revés'), T1('L06') + 0.1, 'MÉXICO CABE 8,7 VECES EN RUSIA', '17.098.246 km² ÷ 1.964.375 km²')
msg(T0('L15'), T1('L15'), '12 PAÍSES MÁS GRANDES QUE MÉXICO', 'NINGUNO CABE', RED)
msg(wt('L17', 'cabe'), T1('L17'), '¡CABE! · 97 % LLENO', 'SOBRAN 59.806 km²', GREEN)
msg(T0('L18'), T1('L18') + 0.5, 'RONDA 1: ENTRA 1 DE 13', None, YEL, big=True)
msg(wt('L23', 'Siete'), T1('L23'), '7 PAÍSES · 27 % LLENO', 'TODA CENTROAMÉRICA')
msg(T0('L25'), T1('L25'), '20 PAÍSES · 38 % LLENO', 'CENTROAMÉRICA + EL CARIBE')
msg(wt('L27', 'cabe'), T1('L27'), '¡CABE! · 95,7 % LLENO', 'SOBRAN 83.669 km²', GREEN)
msg(T0('L28'), T1('L28') + 0.3, '21 PAÍSES DENTRO DE MÉXICO', 'CENTROAMÉRICA + EL CARIBE + COLOMBIA')
msg(wt('L32', 'mitad'), T1('L32'), 'MÁS DE LA MITAD · 54 %')
msg(wt('L36', 'caben'), T1('L36'), '¡CABEN! · 99,8 % LLENO', 'SOBRAN 3.480 km²', GREEN)
msg(T0('L39'), T1('L39') + 0.2, '11 PAÍSES · SOBRAN 48 km²', 'UN CUADRADITO DE 7 × 7 km', GREEN)
for lid, a_, b_ in [('L45', '10 PAÍSES', '0,07 % LLENO'), ('L49', '30 PAÍSES', '1,2 % LLENO'), ('L51', '40 PAÍSES', '6 % LLENO'), ('L53', '50 PAÍSES', '15 % LLENO'),
                    ('L56', '60 PAÍSES', '29 % LLENO'), ('L58', '70 PAÍSES', 'CASI MEDIO LLENO'), ('L60', '80 PAÍSES', '80 % LLENO')]:
    msg(T0(lid), T1(lid) + 0.2, a_ + ' · ' + b_)
msg(wt('L64', 'Quedan'), T1('L64'), 'QUEDAN 87.039 km²', 'EL SIGUIENTE OCUPA 83.600 km²', (245, 150, 20))
msg(wt('L66', 'cabe'), T1('L66') + 0.2, '¡CABE! · 99,8 % LLENO', 'EMIRATOS, EL PAÍS N.º 85', GREEN)
msg(T0('L67'), wt('L67', 'Austria') - 0.1, 'QUEDAN 3.439 km²', None, (245, 150, 20))
REJ_T = {}

# escenas del final
T_RESP = T0('L69'); T_CONT0 = T0('L70'); T_VECES = T0('L72'); T_CTA = T0('L78')
CONT_T = {'EUROPA': wt('L70', 'Europa'), 'AMÉRICA': wt('L70', 'América'), 'ÁFRICA': wt('L70', 'África'), 'ASIA': wt('L70', 'Asia'), 'OCEANÍA': wt('L70', 'Oceanía')}
CONT_N = {'EUROPA': 29, 'AMÉRICA': 16, 'ÁFRICA': 15, 'ASIA': 14, 'OCEANÍA': 11}
VECES = [('ESP', 'España', '×3,9', 'L73'), ('COL', 'Colombia', '×1,7', 'L74'), ('PER', 'Perú', '×1,5', 'L74'), ('VEN', 'Venezuela', '×2,2', 'L74'),
         ('CHL', 'Chile', '×2,6', 'L74'), ('ECU', 'Ecuador', '×6,9', 'L75'), ('PRY', 'Paraguay', '×4,8', 'L75'), ('URY', 'Uruguay', '×11', 'L75'),
         ('CUB', 'Cuba', '×18', 'L76'), ('GTM', 'Guatemala', '×18', 'L76'), ('CRI', 'Costa', '×38', 'L76'), ('SLV', 'Salvador', '×93', 'L76'),
         ('ARG', 'Argentina', 'NO CABE', 'L77')]
VT = []; after = T_VECES
for iso, key, lab, lid in VECES:
    tq = wt(lid, key, after); VT.append((iso, lab, tq)); after = tq + 0.05
T_SONORA = wt('L75', 'Sonora')
ST = json.load(open(P + 'data/states.json'))
def state_polys(name, cam):
    out = []
    for ring in ST[name]:
        a = np.array(ring, float); x, y = ee.to_px(a[:, 0], a[:, 1])
        sx, sy = to_scr(x, y, cam); out.append((np.stack([sx, sy], 1) * 8).round().astype(np.int32))
    return [out]
T_CHI = wt('L35', 'Chihuahua')

def ending(base, t):
    d = ImageDraw.Draw(base)
    if T_RESP - 0.1 <= t < T_VECES:
        ap = back((t - T_RESP) / 0.45) * (1 - ease((t - T_VECES + 0.4) / 0.3))
        def dr(l, ox, oy):
            dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 560, 250)
            txt(dd, (ox + 280, oy + 40), 'LA RESPUESTA', font(34), (46, 140, 80), 'mm')
            txt(dd, (ox + 280, oy + 120), '85 PAÍSES', font(104), GREEN, 'mm', 5, (255, 255, 255))
            txt(dd, (ox + 280, oy + 205), 'CABEN DENTRO DE MÉXICO', font(34), INK, 'mm')
        panel(base, (1340, 200, 1900, 450), dr, ap)
        # reparto por continentes
        if t >= T_CONT0 - 0.2:
            rows = [(k, CONT_T[k]) for k in ('EUROPA', 'AMÉRICA', 'ÁFRICA', 'ASIA', 'OCEANÍA')]
            a2 = ease((t - T_CONT0 + 0.2) / 0.3) * (1 - ease((t - T_VECES + 0.4) / 0.3))
            def dr2(l, ox, oy):
                dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 560, 330)
                for i, (k, tk) in enumerate(rows):
                    if t < tk - 0.05: continue
                    u = ease((t - tk) / 0.5); y = oy + 22 + i * 60
                    txt(dd, (ox + 24, y + 26), k, font(30), INK, 'lm')
                    bw = 250 * CONT_N[k] / 29 * u
                    dd.rounded_rectangle((ox + 200, y + 8, ox + 200 + max(20, bw), y + 46), 12, fill=CONT[k] + (255,))
                    txt(dd, (ox + 200 + max(20, bw) + 14, y + 27), str(CONT_N[k]), font(32), INK, 'lm')
            panel(base, (1340, 480, 1900, 810), dr2, a2)
    if T0('L71') <= t < T_VECES:
        ap = back((t - T0('L71')) / 0.4) * (1 - ease((t - T_VECES + 0.3) / 0.3))
        def dr3(l, ox, oy):
            dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 640, 110, fill=DARK, outline=(255, 255, 255))
            txt(dd, (ox + 320, oy + 38), '¿HABÍAS ACERTADO?', font(44), (255, 255, 255), 'mm')
            txt(dd, (ox + 320, oy + 84), 'Dímelo en los comentarios', font(28), YEL, 'mm')
        panel(base, (500, 940, 1140, 1050), dr3, ap)
    if T_VECES - 0.1 <= t < T_CTA + 0.1:
        ap = back((t - T_VECES) / 0.45) * (1 - ease((t - T_CTA) / 0.3))
        def dr4(l, ox, oy):
            dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 560, 66, fill=YEL)
            txt(dd, (ox + 280, oy + 34), '¿CUÁNTAS VECES CABE TU PAÍS?', font(36), INK, 'mm')
        panel(base, (1335, 24, 1895, 90), dr4, ap)
        vis = [(iso, lab, tq) for iso, lab, tq in VT if t >= tq - 0.05]
        if vis:
            n = len(vis); rh = 64
            def dr5(l, ox, oy):
                dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 560, 20 + rh * n)
                for i, (iso, lab, tq) in enumerate(VT):
                    if t < tq - 0.05: continue
                    u = back((t - tq) / 0.35); y = oy + 12 + i * rh
                    l.alpha_composite(flag_small(G[iso]['iso2'], 56, 42, 6), (ox + 20, y + 10))
                    txt(dd, (ox + 92, y + 31), NAME[iso].upper(), font(30), INK, 'lm')
                    col = RED if lab == 'NO CABE' else (46, 140, 80)
                    txt(dd, (ox + 540, y + 31), lab, font(int(36 * max(0.3, min(1.2, u)))), col, 'rm')
            panel(base, (1335, 110, 1895, 110 + 20 + rh * n), dr5, ap)
    if t >= T_CTA - 0.1:
        ap = back((t - T_CTA) / 0.45)
        def dr6(l, ox, oy):
            dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 1000, 150, fill=DARK, outline=(255, 255, 255))
            txt(dd, (ox + 500, oy + 55), '¿QUÉ PAÍS RELLENAMOS AHORA?', font(56), (255, 255, 255), 'mm')
            txt(dd, (ox + 500, oy + 115), 'Te leo en los comentarios', font(34), YEL, 'mm')
        panel(base, (460, 860, 1460, 1010), dr6, ap)

# ------------------------------------------------------------------ gancho
T_H = T0('L00'); T_H1 = T0('L01'); T_H2 = T0('L02'); T_H3 = T0('L03'); T_R1 = T0('L04')
EU5 = [(iso, wt('L01', k)) for iso, k in [('ESP', 'España'), ('FRA', 'Francia'), ('DEU', 'Alemania'), ('ITA', 'Italia'), ('GBR', 'Reino')]]
T_CABEN = wt('L01', 'caben'); T_KM = wt('L00', 'millones'); T_13 = wt('L00', 'trece')
RULES = [(wt('L03', 'arriba'), '1', 'CADA PAÍS ENTRA POR ARRIBA'), (wt('L03', 'franja'), '2', 'OCUPA UNA FRANJA SEGÚN SUS km²'), (wt('L03', 'borde'), '3', 'SI SE PASA DEL BORDE, NO CABE')]
def hook(base, t):
    if t >= T_R1 + 0.3: return
    d = ImageDraw.Draw(base)
    # título
    if t < T_H2:
        ap = back((t - T_H - 0.1) / 0.5) * (1 - ease((t - T_H2 + 0.4) / 0.4))
        sc = 1 - 0.25 * ease((t - T_H1) / 0.5)
        def dr(l, ox, oy):
            dd = ImageDraw.Draw(l)
            txt(dd, (ox + 700, oy + 60), '¿CUÁNTOS PAÍSES CABEN', font(84), (255, 255, 255), 'mm', 9, (17, 22, 30))
            txt(dd, (ox + 700, oy + 165), 'DENTRO DE MÉXICO?', font(108), YEL, 'mm', 9, (17, 22, 30))
        cy = 175 - 60 * ease((t - T_H1) / 0.5)
        scaled_layer(base, dr, (260, cy - 110, 1660, cy + 110), max(0.01, ap * sc))
    # cifras de México
    for tq, s, y in ((T_KM, '1.964.375 km²', 900), (T_13, 'EL N.º 13 DEL MUNDO', 970)):
        if tq - 0.05 <= t < T_H2:
            ap = back((t - tq) / 0.4) * (1 - ease((t - T_H2 + 0.3) / 0.3)); f = font(40); w_ = f.getlength(s) + 60
            def drp(l, ox, oy, s=s, w_=w_):
                dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, w_, 64, fill=CREAM); txt(dd, (ox + w_ / 2, oy + 33), s, f, INK, 'mm')
            panel(base, (820 - w_ / 2, y - 32, 820 + w_ / 2, y + 32), drp, ap)
    # las 5 de Europa
    if T_H1 <= t < T_H2:
        a_out = 1 - ease((t - T_H2 + 0.35) / 0.3)
        for i, (iso, tq) in enumerate(EU5):
            u = back((t - tq) / 0.4)
            if u <= 0.01: continue
            x = 1480 + (i % 3) * 140 - (0 if i < 3 else -70); y = 420 + (i // 3) * 150
            R_ = int(52 * min(1.2, u)); b = countryball(G[iso]['iso2'], max(4, R_))
            paste_c(base, b, x, y, a_out)
            fl = Image.new('RGBA', (W, H), (0, 0, 0, 0)); face(fl, x, y - R_ * 0.05, R_ * 0.36, t, look=(-0.6, 0.1), blink_seed=i)
            if a_out < 1: fl.putalpha(fl.getchannel('A').point(lambda v: int(v * a_out)))
            base.alpha_composite(fl)
        if t >= T_CABEN - 0.05:
            ap = back((t - T_CABEN) / 0.4) * a_out
            def drc(l, ox, oy):
                dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 360, 80, fill=GREEN); txt(dd, (ox + 180, oy + 41), '¡CABEN!', font(54), (255, 255, 255), 'mm')
            panel(base, (1440, 700, 1800, 780), drc, ap)
    # apúntalo
    if T_H2 <= t < T_H3 + 0.2:
        ap = back((t - T_H2) / 0.45) * (1 - ease((t - T_H3) / 0.3))
        def dra(l, ox, oy):
            dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 900, 200, fill=CREAM)
            txt(dd, (ox + 450, oy + 55), '¿CUÁNTOS PAÍSES CABEN?', font(58), INK, 'mm')
            txt(dd, (ox + 450, oy + 118), 'APÚNTALO EN LOS COMENTARIOS', font(42), (40, 110, 220), 'mm')
            txt(dd, (ox + 450, oy + 168), 'AL FINAL LO COMPROBAMOS', font(30), (46, 140, 80), 'mm')
        panel(base, (370, 150, 1270, 350), dra, ap)
    # reglas
    if T_H3 <= t < T_R1 + 0.3:
        for i, (tq, n, s) in enumerate(RULES):
            ap = back((t - tq) / 0.4) * (1 - ease((t - T_R1) / 0.3))
            if ap <= 0.01: continue
            f = font(32); w_ = f.getlength(s) + 110
            def drr(l, ox, oy, n=n, s=s, w_=w_):
                dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, w_, 70, fill=CREAM)
                dd.ellipse((ox + 12, oy + 10, ox + 62, oy + 60), fill=YEL + (255,), outline=(30, 30, 36, 255), width=3)
                txt(dd, (ox + 37, oy + 36), n, font(32), INK, 'mm'); txt(dd, (ox + 80, oy + 36), s, f, INK, 'lm')
            panel(base, (1880 - w_, 300 + i * 95, 1880, 370 + i * 95), drr, ap)

# ------------------------------------------------------------------ bolitas
BALL_XY = {'default': (1250, 730)}
def talkers(base, t, mex_mood):
    out = None
    for l in TL['lines']:
        if l['kind'] != 'c' or l['iso'] == 'MEX': continue
        if not (l['t0'] - 0.5 <= t <= l['t1'] + 0.8): continue
        u = back((t - l['t0'] + 0.5) / 0.4) * (1 - ease((t - l['t1'] - 0.5) / 0.3))
        if u <= 0.01: continue
        x, y = BALL_XY.get(l['iso'], BALL_XY['default'])
        R_ = int(64 * min(1.1, u)); b = countryball(G[l['iso']]['iso2'], max(4, R_))
        paste_c(base, b, x, y)
        fl = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        talk = min(1.0, vox(t) * 9) if l['t0'] <= t <= l['t1'] else 0
        face(fl, x, y - R_ * 0.05, R_ * 0.36, t, talk=talk, look=(-0.7, 0.2), blink_seed=len(l['iso']), mood='sad' if l['iso'] in ('AUT', 'LIE', 'ARG', 'GBR') else 'ok')
        base.alpha_composite(fl)
        if t >= l['t0'] - 0.05: bubble(base, l['words'], t, (x + 30, y - 50))
    return out
def mex_talk(t):
    for l in TL['lines']:
        if l['kind'] == 'c' and l['iso'] == 'MEX' and l['t0'] - 0.05 <= t <= l['t1'] + 0.7: return l
    return None

# ------------------------------------------------------------------ fotograma
def frame(t):
    cam = cam_at(t)
    img = map_frame(*cam).astype(np.float32)
    hooking = t < T_R1
    if hooking:
        # México con su bandera durante el gancho
        a = ease((t - T_H - 0.6) / 0.6) * (1 - ease((t - T_R1 + 0.5) / 0.5))
        polys = poly_screen('MEX', cam); mk = mask_of(polys)
        flag_fill(img, 'MEX', cam, 0.85 * a, mk)
        stroke(img, polys, (255, 255, 255), 4, 0.6 + 0.4 * a, 0.4)
    R = round_at(t)
    st = draw_fill(img, t, R) if (R and not hooking) else None
    if not hooking and st is None and R is not None:
        stroke(img, MPOL, (255, 255, 255), 4, 0.95, 0.5)
    if t >= T_R1 and R is None:
        stroke(img, MPOL, (255, 255, 255), 4, 0.95, 0.5)
    # Chihuahua / Sonora
    for nm, tq, t_end in (('Chihuahua', T_CHI, T1('L35') + 0.3), ('Sonora', T_SONORA, T1('L75') + 0.3)):
        if tq - 0.1 <= t <= t_end + 0.3:
            a = fio(t, tq, t_end); pp = state_polys(nm, cam)
            fill_mask = mask_of(pp).astype(np.float32)[..., None] / 255 * 0.45 * a
            img[:] = img * (1 - fill_mask) + np.array(YEL, np.float32) * fill_mask
            stroke(img, pp, YEL, 6, a, 0.6 * a)
    # país que cae
    act = st[0] if st else None
    if act and act[0] == 'fall':
        e = act[1]; k = disp_k(e['iso']); b = mbox(e['iso']); bh = (b[3] - b[1]) * k
        u = min(1.0, (t - e['td']) / max(0.2, min(0.6, e['tl'] - e['td'])))
        cy_end = YTOP + bh * 0.15; cy_start = -bh / 2 - 60
        cy = cy_start + (cy_end - cy_start) * u * u
        cx = (XMIN + XMAX) / 2
        if max((b[2] - b[0]) * k, bh) < 26: pass
        else: draw_sil(img, e['iso'], cx, cy, k)
    base = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert('RGBA')
    d = ImageDraw.Draw(base)
    # bolitas de los países diminutos que caen
    if act and act[0] == 'fall':
        e = act[1]; k = disp_k(e['iso']); b = mbox(e['iso'])
        if max((b[2] - b[0]) * k, (b[3] - b[1]) * k) < 26:
            u = min(1.0, (t - e['td']) / max(0.2, min(0.6, e['tl'] - e['td'])))
            cy = -60 + (YTOP + 20 + 60) * u * u; ball = countryball(G[e['iso']]['iso2'], 30)
            paste_c(base, ball, (XMIN + XMAX) / 2, cy)
    # etiquetas en las franjas gordas
    if st:
        for e, yc, hh in st[1]:
            nm = NAME[e['iso']].upper(); sz = int(min(40, hh * 0.68))
            if sz < 15: continue
            f = font(sz)
            row = MMASK[int(yc)] if 0 <= int(yc) < H else None
            if row is None or row.max() == 0: continue
            r_ = (row > 127).astype(np.int8); dd_ = np.diff(np.concatenate([[0], r_, [0]]))
            st_, en_ = np.nonzero(dd_ == 1)[0], np.nonzero(dd_ == -1)[0]
            k_ = int(np.argmax(en_ - st_)); cx = (st_[k_] + en_[k_]) / 2
            if en_[k_] - st_[k_] < f.getlength(nm) + 16: continue
            txt(d, (cx, yc), nm, f, (255, 255, 255, int(235 * st[2])), 'mm', max(2, sz // 9), (17, 22, 30))
    if OVER_BOX[0]:
        x0_, y0_, x1_, y1_, e_, al_ = OVER_BOX[0]
        if y1_ - y0_ > 50:
            fs = int(min(44, (y1_ - y0_) * 0.4))
            txt(d, ((x0_ + x1_) / 2, (y0_ + y1_) / 2), f"SOBRAN {fmt(e_['over'])} km²", font(fs), (255, 255, 255, int(255 * al_)), 'mm', 5, RED)
    # cara de México
    if t >= T_H + 0.8:
        mt = mex_talk(t); lvl = R.get('_level', 0) if R else 0
        ov = R and any((not e['fits']) and e['tl'] <= t < e['rej'] for e in R['ev'])
        mood = 'shock' if ov else ('sad' if lvl > 0.9 else 'ok')
        if hooking:
            fx, fy = to_scr(*G['MEX']['label'], cam); Rf = 40 * ease((t - T_H - 0.8) / 0.5)
        else:
            fx, fy = MEXBALL; ub = back((t - T_R1 + 0.2) / 0.45); Rb = int(72 * max(0.05, min(1.15, ub)))
            paste_c(base, countryball('mx', Rb), fx, fy); Rf = Rb * 0.36; fy = fy - Rb * 0.05
        fl = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        face(fl, fx, fy, Rf, t, talk=(min(1.0, vox(t) * 9) if mt and mt['t0'] <= t <= mt['t1'] else 0), look=(0.0, -0.6) if act else (0.3 * math.sin(t * 0.8), 0.1), blink_seed=2.0, mood=mood)
        base.alpha_composite(fl)
        if mt and t >= mt['t0'] - 0.05: bubble(base, mt['words'], t, (fx + 40, fy - 70))
    talkers(base, t, None)
    if R and not hooking and t < T_RESP - 0.2:
        round_chip(base, t, R); counter(base, t, R)
        # tarjeta del país activo
        cur = None
        for e in R['ev']:
            if e['td'] - 0.05 <= t: cur = e
        if cur:
            nxt = [e['td'] for e in R['ev'] if e['td'] > cur['td']]
            tend = min(nxt[0] if nxt else 1e9, (cur['rej'] + 0.5) if not cur['fits'] else cur['tl'] + 3.0)
            a = 1 - ease((t - tend) / 0.25) if t > tend else 1.0
            if t < R['t1'] - 0.4 and t < T_RESP - 0.3: country_card(base, t, cur, a)
            # NO CABE
            if not cur['fits'] and cur['tl'] + SQ * 0.7 <= t < cur['rej'] + 0.3:
                ap = back((t - cur['tl'] - SQ * 0.7) / 0.35) * (1 - ease((t - cur['rej']) / 0.3))
                def drn(l, ox, oy, cur=cur):
                    dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 560, 150, fill=CREAM)
                    dd.rounded_rectangle((ox + 10, oy + 10, ox + 550, oy + 86), 16, fill=RED + (255,))
                    txt(dd, (ox + 280, oy + 48), '¡NO CABE!', font(62), (255, 255, 255), 'mm')
                    txt(dd, (ox + 280, oy + 118), f"SE PASA POR {fmt(cur['over'])} km²", font(32), INK, 'mm')
                panel(base, (1335, 420, 1895, 570), drn, ap)
    if not hooking and R is None and t < T_R1 + 1: pass
    draw_msgs(base, t)
    hook(base, t)
    ending(base, t)
    return np.asarray(base.convert('RGB'))

if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'still':
        ims = [frame(float(x)) for x in sys.argv[3:]]
        cols = 2 if len(ims) > 1 else 1; rows = (len(ims) + cols - 1) // cols
        sheet = Image.new('RGB', (cols * 960, rows * 540))
        for i, im in enumerate(ims): sheet.paste(Image.fromarray(im).resize((960, 540), Image.LANCZOS), ((i % cols) * 960, (i // cols) * 540))
        sheet.save(sys.argv[2], quality=90)
    elif mode == 'full':
        Image.fromarray(frame(float(sys.argv[3]))).save(sys.argv[2], quality=92)
    elif mode == 'info':
        for R in ROUNDS:
            print('RONDA', R['n'], round(R['t0'], 2), round(R['t1'], 2), 'llenado', round(R['fill_end'] * 100, 2))
            for e in R['ev']: print('  ', e['iso'], round(e['td'], 2), round(e['tl'], 2), 'cabe' if e['fits'] else f"NO ({fmt(e['over'])})", round(e['f0'] * 100, 2))
    else:
        out = sys.argv[2]; a3, a4 = sys.argv[3], sys.argv[4]
        f0, f1 = (int(float(a3) * FPS), int(float(a4) * FPS)) if ('.' in a3 or '.' in a4) else (int(a3), int(a4))
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', out], stdin=subprocess.PIPE)
        import time; t0 = time.time()
        for fr in range(f0, f1):
            p.stdin.write(frame(fr / FPS).tobytes())
            if (fr - f0) % 300 == 0: print(fr, f'{(time.time() - t0) / max(1, fr - f0 + 1):.3f} s/f', flush=True)
        p.stdin.close(); p.wait()
