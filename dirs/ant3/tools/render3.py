"""Director v3 de «¿De quién es la Antártida?».
  python3 render3.py still out.jpg T1 [T2 ...]
  python3 render3.py sheet out.jpg [paso] [t0] [t1]
  python3 render3.py video out.mp4 [t0 t1]
  python3 render3.py events out.json
"""
import sys, os, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from games3 import *
from base3 import _star

# ================================================================ guion de duelos
DUELS = [('FRA', 'NZL', 'NZL', 'CARRERA EN TRINEO', 'CADA FECHA, UN AVANCE'),
         ('NZL', 'AUS', 'AUS', 'SUMO EN UN TÉMPANO', 'EL QUE CAE AL AGUA, PIERDE'),
         ('AUS', 'NOR', 'NOR', 'CARRERA AL POLO SUR', 'EL PRIMERO EN EL POLO'),
         ('NOR', 'GBR', 'GBR', 'TIRA Y AFLOJA', 'UNA GRIETA SIN FONDO'),
         ('GBR', 'CHL', 'CHL', 'CARRERA POR EL DRAKE', 'EL MAR MÁS BRAVO DEL MUNDO'),
         ('CHL', 'ARG', None, 'SUMO EN EL ÚLTIMO ICEBERG', 'SE DERRITE EN CADA ASALTO')]
GAMES = []
for n in range(1, 7):
    g0 = T(f'D{n}a') - 0.4
    g1 = KW(f'D{n}r', 'come') if n < 6 else T('c_TRA')
    GAMES.append(GAMES_CLS[n - 1](g0, g1))
EAT = [KW(f'D{n}r', 'come') for n in range(1, 6)]

# ---------------------------------------------------------------- estado del mapa
SHOW.update({'GBR': KW('I2', 'tres') - 0.1, 'ARG': KW('I2', 'tres') + 0.1, 'CHL': KW('I2', 'tres') + 0.3,
             'NOR': T('P_NOR') + 0.35, 'AUS1': T('P_AUS') + 0.35, 'AUS2': T('P_AUS') + 0.6,
             'NZL': T('P_NZL') + 0.35, 'FRA': T('P_FRA') + 0.35, 'MBL': T('P_MBL') + 1.2})
FLASH.append((KW('I2', 'mismo') - 0.2, T('I3') - 0.3, {'GBR', 'ARG', 'CHL'}))
owner = dict(OWNER0)
ELIM = []
for n, te in enumerate(EAT):
    a, b, w = DUELS[n][:3]; lo = b if w == a else a
    slots = [s for s, o in owner.items() if o == lo]
    for i, s in enumerate(slots):
        CONQ.append((te + 0.55 + i * 0.12, 1.3, s, w)); owner[s] = w
    ELIM.append((te + 0.75, lo, w, slots))
RESET[0] = KW('F4', 'congela')
FREEZE[0] = KW('F6', 'congelados')
ALL7 = ['GBR', 'ARG', 'CHL', 'NOR', 'AUS', 'NZL', 'FRA']

def alive(iso, t):
    if t >= RESET[0]: return True
    return not any(t >= te and lo == iso for te, lo, _, _ in ELIM)

# ---------------------------------------------------------------- impactos (cámara y sonido)
IMP = []        # (t, fuerza, tipo)
WIPES = []      # transiciones (whoosh)
POPS = []
for g in GAMES:
    for tt, w in g.beats: IMP.append((tt, 1.0, 'hit'))
for te in EAT: IMP.append((te + 0.6, 1.4, 'chomp'))
IMP += [(T('c_TRA'), 2.0, 'slam'), (RESET[0], 1.0, 'hit'), (FREEZE[0], 1.2, 'freeze')]
for n in range(6): IMP.append((KW(f'D{n + 1}', 'contra'), 1.2, 'vs'))

def shake_at(t):
    ox = oy = 0.0
    for t0, a, _ in IMP:
        dt = t - t0
        if 0 <= dt < 0.6:
            e = a * math.exp(-dt * 8) * 22
            ox += e * math.sin(dt * 71 + t0); oy += e * math.cos(dt * 57 + t0 * 2)
    return ox, oy

# ================================================================ utilidades
def unwrap(prev, a):
    while a - prev > 180: a -= 360
    while a - prev < -180: a += 360
    return a

def lon_span(slots):
    """(centro, ancho) de varias porciones contiguas"""
    segs = sorted(((CLAIMS[s][0]) % 360, (CLAIMS[s][1] - CLAIMS[s][0]) % 360 or 360) for s in slots)
    if len(segs) == 1: a, w = segs[0]; return a + w / 2, w
    # el hueco más grande fuera de la unión
    pts = []
    for a, w in segs: pts.append((a, a + w))
    best = None
    for i in range(len(pts)):
        end = pts[i][1]; nxt = pts[(i + 1) % len(pts)][0] + (360 if i + 1 == len(pts) else 0)
        gap = nxt - end
        if best is None or gap > best[0]: best = (gap, end, nxt)
    gap, end, nxt = best
    start = nxt % 360; width = 360 - gap
    return start + width / 2, width

def sec_cam(slots, r=14, extra=1.0):
    mid, w = lon_span(slots)
    s = clamp(32 - w * 0.08, 14, 27) * extra
    rr = r if w < 200 else 4
    x, y = lonlat_to_m(mid, -90 + rr)
    return (x, y, s, -mid)

VIG = None
def vignette(img):
    global VIG
    if VIG is None:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        r = np.hypot((xx - W / 2) / (W / 2), (yy - H / 2) / (H / 2))
        VIG = (1 - 0.28 * np.clip(r - 0.55, 0, 1) ** 1.6)[..., None]
    return Image.fromarray((np.asarray(img, np.float32) * VIG).astype(np.uint8))

def ball(img, iso, x, y, R, t, mood=None, **kw):
    talk = env_at(t) if talker_at(t)[0] == iso else 0.0
    bob = math.sin(t * 3.1 + (hash(iso) % 7))
    sx = kw.pop('sx', 1.0); sy = kw.pop('sy', 1.0)
    if talk: sy *= 1 + 0.07 * talk; sx *= 1 - 0.05 * talk
    draw_ball(img, x, y - abs(bob) * R * 0.04, R, iso, t, talk=talk, mood=mood or 'happy', blink_off=(hash(iso) % 37) / 10,
              sx=sx * (1 + 0.02 * bob), sy=sy * (1 - 0.02 * bob), **kw)

# ================================================================ ESCENA: MAPA (intro + presentación + reglas)
PRES = [('GBR', ['GBR'], 'P_GBR', 'Reclama desde 1908'), ('ARG', ['ARG'], 'P_ARG', 'Reclama desde 1943'),
        ('CHL', ['CHL'], 'P_CHL', 'Reclama desde 1940'), ('NOR', ['NOR'], 'P_NOR', 'Reclama desde 1939'),
        ('AUS', ['AUS1', 'AUS2'], 'P_AUS', 'El 42 % del continente'), ('NZL', ['NZL'], 'P_NZL', 'Reclama desde 1923'),
        ('FRA', ['FRA'], 'P_FRA', 'Tierra Adelia · desde 1924')]

def build_map_keys():
    keys = [(0.0, (0, 0, 2.4, 70), 0)]
    keys.append((0.15, (0, 2, 15.5, 0), 4.6))
    keys.append((KW('I1', 'Europa') - 0.4, (0, 3, 13.0, -8), 1.4))
    keys.append((KW('I2', 'tres') - 0.7, (*lonlat_to_m(-58, -72), 30, 55), 1.2))
    keys.append((T('I3') - 0.2, (0, 0, 15.0, 25), 1.4))
    rot = 25
    for iso, slots, lid, _ in PRES:
        c = sec_cam(slots); rot = unwrap(rot, c[3]); keys.append((T(lid) - 0.55, (c[0], c[1], c[2], rot), 1.1))
    c = sec_cam(['MBL']); rot = unwrap(rot, c[3]); keys.append((T('P_MBL') - 0.4, (c[0], c[1], c[2] * 0.9, rot), 1.3))
    rot = unwrap(rot, 0) - 360 if unwrap(rot, 0) > rot - 200 else unwrap(rot, 0)
    keys.append((T('R1') - 0.4, (0, 2, 15.0, rot), 2.2))
    return keys
MAP_KEYS = build_map_keys()

def map_balls(img, cam, t, s_bal=1.0, focus=None, skip=(), moods=None, pops=None):
    """bolitas en su casa del mapa. Devuelve pos"""
    pos = {}
    R0 = clamp(cam[2] * 3.0, 30, 82) * s_bal
    order = sorted(ALL7, key=lambda i: ll_scr(cam, *HOME[i])[1])
    for iso in order:
        if iso in skip or not alive(iso, t): continue
        t_in = pops.get(iso, 0) if pops else 0
        if t < t_in: continue
        k = back((t - t_in) / 0.45)
        x, y = ll_scr(cam, *HOME[iso])
        if x < -150 or x > W + 150 or y < -150 or y > H + 200: continue
        R = R0 * k
        if focus == iso: R *= 1.0 + 0.45 * ease((t - focus_t0[0]) / 0.4)
        if talker_at(t)[0] == iso: R *= 1.12
        mood = (moods or {}).get(iso)
        ball(img, iso, x, y - R * 0.6, R, t, mood=mood)
        pos[iso] = (x, y - R * 0.6, R)
    return pos
focus_t0 = [0]

def europe_layer(cam, t, k):
    """silueta de Europa a escala real sobre el continente"""
    if k <= 0.01: return None
    from shapely.geometry import shape, box
    global EUR
    if 'EUR' not in globals():
        g = json.load(open(D + 'countries50.geojson')); polys = []
        clip = box(-25, 34, 60, 72)
        for f in g['features']:
            if f['properties'].get('CONTINENT') != 'Europe': continue
            geo = shape(f['geometry']).intersection(clip)
            if geo.is_empty: continue
            for p in getattr(geo, 'geoms', [geo]):
                if p.geom_type != 'Polygon' or p.area < 0.3: continue
                xy = np.array(p.exterior.coords)
                X = (xy[:, 0] - 18) * 111.3 * np.cos(np.radians(xy[:, 1])) / 111.3
                Y = -(xy[:, 1] - 53) * 111.3 / 111.3
                polys.append(np.stack([X, Y], 1))
        EUR = polys
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for p in EUR:
        pts = [to_scr(cam, x * (0.6 + 0.4 * k), y * (0.6 + 0.4 * k)) for x, y in p.tolist()]
        d.polygon(pts, fill=(255, 206, 40, int(150 * k)), outline=(255, 255, 255, int(255 * k)))
    return lay

def counter_text(t, t0, t1, v0, v1):
    k = ease((t - t0) / max(0.01, t1 - t0)); v = int(round(lerp(v0, v1, k)))
    return f'{v:,}'.replace(',', '.')

CARD_NAMES = ['TRINEO', 'SUMO', 'POLO SUR', 'LA CUERDA', 'BARCOS', 'ICEBERG']
CARD_COL = [(40, 90, 200), (0, 150, 75), (196, 30, 58), (230, 140, 20), (20, 45, 130), (110, 175, 230)]

def draw_card_icon(d, i, cx, cy, s):
    INKc = INK
    if i == 0:   # trineo
        d.rounded_rectangle((cx - 50 * s, cy - 6 * s, cx + 40 * s, cy + 14 * s), 6, fill=WHITE, outline=INKc, width=3)
        d.arc((cx + 20 * s, cy - 6 * s, cx + 62 * s, cy + 30 * s), 270, 90, fill=INKc, width=4)
        d.line([(cx - 55 * s, cy + 26 * s), (cx + 44 * s, cy + 26 * s)], fill=INKc, width=5)
    elif i == 1:  # sumo / témpano
        d.polygon([(cx - 60 * s, cy + 10 * s), (cx + 60 * s, cy + 10 * s), (cx + 48 * s, cy + 30 * s), (cx - 50 * s, cy + 30 * s)], fill=(220, 240, 255), outline=INKc)
        d.ellipse((cx - 44 * s, cy - 34 * s, cx - 4 * s, cy + 8 * s), fill=WHITE, outline=INKc, width=3)
        d.ellipse((cx + 4 * s, cy - 34 * s, cx + 44 * s, cy + 8 * s), fill=WHITE, outline=INKc, width=3)
    elif i == 2:  # poste del polo
        for j in range(5): d.rectangle((cx - 7 * s, cy - 40 * s + j * 14 * s, cx + 7 * s, cy - 26 * s + j * 14 * s), fill=RED if j % 2 == 0 else WHITE, outline=INKc)
        d.ellipse((cx - 12 * s, cy - 56 * s, cx + 12 * s, cy - 34 * s), fill=(220, 220, 228), outline=INKc, width=3)
    elif i == 3:  # cuerda y grieta
        d.polygon([(cx - 18 * s, cy + 8 * s), (cx + 18 * s, cy + 8 * s), (cx, cy + 40 * s)], fill=(20, 60, 110))
        d.line([(cx - 60 * s, cy), (cx + 60 * s, cy)], fill=(210, 170, 110), width=int(8 * s)); d.polygon([(cx, cy), (cx - 8 * s, cy + 16 * s), (cx + 8 * s, cy + 16 * s)], fill=RED)
    elif i == 4:  # barco
        d.polygon([(cx - 55 * s, cy), (cx + 55 * s, cy), (cx + 40 * s, cy + 22 * s), (cx - 45 * s, cy + 22 * s)], fill=WHITE, outline=INKc)
        d.rectangle((cx - 15 * s, cy - 22 * s, cx + 15 * s, cy), fill=RED, outline=INKc)
        d.rectangle((cx + 20 * s, cy - 36 * s, cx + 32 * s, cy), fill=INKc)
    else:         # iceberg
        d.polygon([(cx - 40 * s, cy + 18 * s), (cx - 16 * s, cy - 36 * s), (cx + 8 * s, cy - 18 * s), (cx + 22 * s, cy - 40 * s), (cx + 46 * s, cy + 18 * s)], fill=(230, 245, 255), outline=INKc)
        d.line([(cx - 60 * s, cy + 18 * s), (cx + 60 * s, cy + 18 * s)], fill=(40, 120, 200), width=5)

def badge_row(img, t):
    t0 = KW('I3', 'seis'); t1 = E('I3') + 0.15
    if t < t0 - 0.1 or t > t1 + 0.5: return
    ko = ease((t - t1) / 0.4)
    for i in range(6):
        ti = t0 + i * 0.16
        if t < ti: continue
        k = back((t - ti) / 0.4)
        x = 960 + (i - 2.5) * 290; y = 560 + 14 * math.sin(t * 2.4 + i) + ko * 900
        lay = Image.new('RGBA', (250, 290), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        d.rounded_rectangle((12, 16, 244, 284), 30, fill=(0, 0, 0, 90))
        d.rounded_rectangle((4, 6, 236, 274), 30, fill=CREAM, outline=INK, width=5)
        d.rounded_rectangle((4, 6, 236, 66), 30, fill=CARD_COL[i], outline=INK, width=5)
        d.rectangle((9, 40, 231, 66), fill=CARD_COL[i]); d.line([(4, 66), (236, 66)], fill=INK, width=5)
        d.text((120, 37), f'PRUEBA {i + 1}', font=font(30), fill=WHITE, anchor='mm', stroke_width=3, stroke_fill=INK)
        draw_card_icon(d, i, 120, 160, 1.15)
        d.text((120, 240), CARD_NAMES[i], font=font(34), fill=INK, anchor='mm')
        lay = lay.rotate((1 - k) * 25 * (1 if i % 2 else -1) + 3 * math.sin(t * 1.7 + i), expand=True, resample=Image.BICUBIC)
        paste_c(img, lay, x, y, k)

def ladder(img, t):
    """reglas: escalera rey de la pista"""
    t0 = KW('R1', 'uno'); t1 = E('R1') + 0.1
    if t < t0 - 0.1 or t > t1 + 0.5: return
    ko = ease((t - t1) / 0.4)
    order = ['FRA', 'NZL', 'AUS', 'NOR', 'GBR', 'CHL', 'ARG']
    pts = [(300 + i * 220, 820 - i * 70 + ko * 700) for i in range(7)]
    d = ImageDraw.Draw(img)
    for i in range(6):
        ti = t0 + 0.2 + i * 0.22
        if t < ti: continue
        k = ease((t - ti) / 0.35)
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        d.line([(x0, y0), (lerp(x0, x1, k), lerp(y0, y1, k))], fill=WHITE, width=10)
    for i, iso in enumerate(order):
        ti = t0 + i * 0.22
        if t < ti: continue
        k = back((t - ti) / 0.4)
        x, y = pts[i]
        paste_c(img, flag_disc(iso, 52), x, y + 6 * math.sin(t * 3 + i), k)
        if i: stroke_text(img, (pts[i - 1][0] + x) / 2, (pts[i - 1][1] + y) / 2 - 46, 'VS', 34, fill=YEL, k=k)

def scene_map(t):
    cam = drift(cam_path(t, MAP_KEYS), t, 0.8)
    dim = 0.35 * ease((t - KW('I3', 'seis') + 0.3) / 0.4) * (1 - ease((t - E('I3') - 0.1) / 0.4))
    dim = max(dim, 0.3 * ease((t - KW('R1', 'uno') + 0.3) / 0.4))
    img = draw_map(t, cam, dim=dim)
    # Europa
    te = KW('I1', 'Europa')
    ek = ease((t - te + 0.15) / 0.5) * (1 - ease((t - T('I2') + 0.4) / 0.5))
    lay = europe_layer(cam, t, ek)
    if lay is not None:
        img.paste(lay, (0, 0), lay)
        cx, cy = to_scr(cam, 0, 0)
        stroke_text(img, cx, cy, 'EUROPA', 70, fill=WHITE, k=back((t - te) / 0.4) * ek)
    # bolitas: caen en «siete»
    ts = KW('I1', 'siete')
    pops = {iso: ts + i * 0.09 for i, iso in enumerate(ALL7)}
    focus = None
    for iso, slots, lid, _ in PRES:
        if T(lid) - 0.3 <= t < (T(PRES[PRES.index((iso, slots, lid, _)) + 1][2]) - 0.3 if PRES.index((iso, slots, lid, _)) < 6 else T('P_MBL') - 0.3):
            focus = iso; focus_t0[0] = T(lid) - 0.3
    moods = {}
    if KW('I2', 'tres') - 0.2 <= t < T('I3'):
        for iso in ('GBR', 'ARG', 'CHL'): moods[iso] = 'angry'
    s_bal = 1.0 - 0.3 * (dim > 0.05)
    pos = map_balls(img, cam, t, s_bal=s_bal, focus=focus, moods=moods, pops=pops)
    for i, iso in enumerate(ALL7):
        if abs(t - pops[iso]) < 0.02 or (pops[iso] <= t < pops[iso] + 0.5): pass
    # textos de la intro
    t_c = KW('I1', 'catorce')
    if t_c - 0.1 <= t < KW('I1', 'hielo') + 0.6:
        caption(img, t, t_c, KW('I1', 'hielo') + 0.3, None, y=200, sz=110,
                parts=[(counter_text(t, t_c, KW('I1', 'kilómetros') + 0.2, 0, 14000000), YEL), ('KM²', WHITE)])
    caption(img, t, KW('I1', 'siete'), E('I1') + 0.2, '7 PAÍSES', y=190, sz=120, fill=WHITE)
    caption(img, t, KW('I2', 'mismo') - 0.1, E('I2') + 0.2, '¡EL MISMO TROZO!', y=180, sz=110, fill=YEL, rot=3)
    if KW('I2', 'tres') - 0.2 <= t < T('I3'):
        for iso in ('GBR', 'ARG', 'CHL'):
            if iso in pos:
                x, y, R = pos[iso]; burst(img, t, KW('I2', 'tres'), x, y, [COL[iso], WHITE], n=10, seed=hash(iso) % 9, size=0.7)
    badge_row(img, t)
    caption(img, t, KW('I3', 'seis'), KW('I3', 'pruebas') + 0.6, None, y=250, sz=96,
            parts=[('6 DUELOS', WHITE), ('·', YEL), ('6 PRUEBAS', WHITE)])
    caption(img, t, KW('I3', 'come') - 0.15, E('I3') + 0.25, '¡SE COME SU TROZO!', y=880, sz=96, fill=YEL, rot=-2)
    caption(img, t, KW('I4', 'aspirantes') - 0.1, E('I4') + 0.25, 'LOS ASPIRANTES', y=180, sz=110, fill=WHITE)
    # presentación
    for iso, slots, lid, sub in PRES:
        nxt = {'GBR': 'P_ARG', 'ARG': 'P_CHL', 'CHL': 'P_NOR', 'NOR': 'P_AUS', 'AUS': 'P_NZL', 'NZL': 'P_FRA', 'FRA': 'P_MBL'}[iso]
        lower_third(img, t, T(lid) + 0.05, T(nxt) - 0.6, iso, NAME[iso], sub)
    caption(img, t, KW('P_AUS', 'cuarenta') - 0.05, E('P_AUS') + 0.2, '42 %', x=1500, y=260, sz=150, fill=YEL)
    caption(img, t, KW('P_FRA', 'finísima'), E('P_FRA') + 0.2, 'LA MÁS PEQUEÑA', x=1380, y=230, sz=84, fill=WHITE, rot=4)
    # Marie Byrd
    tm = T('P_MBL')
    if tm - 0.2 <= t < T('R1') - 0.2:
        c = ll_scr(cam, 240, -78)
        k = back((t - KW('P_MBL', 'Tierra') ) / 0.5) * (1 - ease((t - T('R1') + 0.5) / 0.3))
        stroke_text(img, c[0], c[1] - 20 + 8 * math.sin(t * 3), '?', 220, fill=WHITE, k=k, rot=8 * math.sin(t * 2))
        caption(img, t, KW('P_MBL', 'nadie'), KW('P_MBL', 'Tierra') - 0.2, 'NADIE LA PIDE', y=200, sz=100, fill=WHITE)
        lower_third(img, t, KW('P_MBL', 'Tierra'), E('P_MBL') + 0.2, 'TRA', 'TIERRA DE MARIE BYRD', 'La mayor tierra sin dueño del planeta')
    # reglas
    ladder(img, t)
    caption(img, t, KW('R1', 'uno'), KW('R1', 'Vamos') - 0.1, '1 CONTRA 1', y=200, sz=120, fill=WHITE)
    caption(img, t, KW('R1', 'Vamos'), E('R1') + 0.4, '¡VAMOS ALLÁ!', y=200, sz=140, fill=YEL, rot=-4)
    return img, pos

# ================================================================ ESCENA: VS (presentación de cada duelo)
def scene_vs(t, n):
    a, b, _, prueba, regla = DUELS[n]
    t0 = T(f'D{n + 1}') - 0.3; tvs = KW(f'D{n + 1}', 'contra'); tpr = KW(f'D{n + 1}', ['prueba', 'Sumo', 'prueba', 'cuerda', 'carrera', 'Sumo'][n])
    ca, cb = COL[a], COL[b]
    # fondo: dos colores en diagonal con franjas que se mueven
    img = Image.new('RGB', (W, H), ca); d = ImageDraw.Draw(img)
    sl = 120 * math.sin((t - t0) * 0.8)
    d.polygon([(W / 2 + 160 + sl, 0), (W, 0), (W, H), (W / 2 - 160 + sl, H)], fill=cb)
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
    off = (t * 90) % 160
    for i in range(-14, 16):
        x = i * 160 + off
        ld.polygon([(x, 0), (x + 60, 0), (x - 300, H), (x - 360, H)], fill=(255, 255, 255, 22))
    img.paste(lay, (0, 0), lay); d = ImageDraw.Draw(img)
    d.line([(W / 2 + 160 + sl, 0), (W / 2 - 160 + sl, H)], fill=WHITE, width=16)
    d.line([(W / 2 + 160 + sl, 0), (W / 2 - 160 + sl, H)], fill=INK, width=5)
    # banderas grandes de fondo
    for iso, x0, sgn in ((a, 420, -1), (b, 1500, 1)):
        fl = flag_img(iso).resize((560, 373)).convert('RGBA'); fl.putalpha(60)
        fl = fl.rotate(sgn * 8, expand=True, resample=Image.BICUBIC)
        img.paste(fl, (int(x0 - fl.width / 2 + sgn * 30 * math.sin(t * 0.6)), int(330 - fl.height / 2)), fl)
    ki = ease((t - t0) / 0.7)
    pos = {}
    for iso, side in ((a, -1), (b, 1)):
        x = W / 2 + side * lerp(1300, 520, eout((t - t0) / 0.8)) + side * 18 * math.sin(t * 1.3)
        y = 600 + 10 * math.sin(t * 2.2 + side)
        lean = 0.0
        if t > tvs: lean = back_keys(t, [(tvs, 1, 0.25), (tvs + 0.25, 0, 0.5)])
        x -= side * lean * 80
        R = 210
        mood = 'angry' if talker_at(t)[0] != iso else 'happy'
        ball(img, iso, x, y, R, t, mood=mood, rot=-side * lean * 10)
        pos[iso] = (x, y, R)
        stroke_text(img, x, 900, NAME[iso], 64, fill=WHITE, k=ki)
    # DUELO n
    caption(img, t, t0 + 0.15, KW(f'D{n + 1}', 'contra') - 0.05 if n < 5 else tvs - 0.05, 'LA GRAN FINAL' if n == 5 else f'DUELO {n + 1}', y=130, sz=110, fill=WHITE)
    # VS
    if t >= tvs - 0.05:
        k = back((t - tvs + 0.05) / 0.35)
        stroke_text(img, W / 2 + sl * 0.0, 520, 'VS', 230, fill=YEL, k=k * (1 + 0.04 * math.sin(t * 6)), rot=-6)
        burst(img, t, tvs, W / 2, 520, [YEL, WHITE, ca, cb], n=30)
        shock_ring(img, t, tvs, W / 2, 520, 420)
    # prueba
    if t >= tpr - 0.1:
        k = back((t - tpr + 0.1) / 0.4)
        lay = Image.new('RGBA', (1180, 200), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
        ld.rounded_rectangle((14, 18, 1174, 194), 34, fill=(0, 0, 0, 100))
        ld.rounded_rectangle((4, 6, 1164, 182), 34, fill=CREAM, outline=INK, width=6)
        ld.text((584, 62), f'PRUEBA {n + 1}', font=font(40), fill=CARD_COL[n], anchor='mm')
        f = font(76)
        while f.getlength(prueba) > 1100: f = font(f.size - 2)
        ld.text((584, 128), prueba, font=f, fill=INK, anchor='mm')
        lay = lay.rotate(2 * math.sin(t * 1.5), expand=True, resample=Image.BICUBIC)
        paste_c(img, lay, W / 2, 210, k)
        caption(img, t, tpr + 1.2, T(f'D{n + 1}a') + 1, regla, y=1010, sz=54, fill=WHITE, rot=0)
    return img, pos

# ================================================================ ESCENA: juego + HUD
FACTS = {}   # n -> [(t0, t1, texto, color, x, y)]
EVID = {}    # n -> [(t0, t1, foto, pie, lado)]
def _kw(i, w, k=0, d=None):
    try: return KW(i, w, k)
    except KeyError: return d if d is not None else T(i)
FACTS[0] = [(_kw('D1c', 'Everest') - 0.1, E('D1c'), 'EL DEL EVEREST', WHITE, 960, 300)]
EVID[0] = [(_kw('D1a', 'Dumón', d=T('D1a') + 2), _kw('D1a', 'pingüinos') - 0.2, 'durville', 'Dumont d\'Urville, 1840', 'r'),
           (_kw('D1a', 'pingüinos') - 0.1, E('c_FRA3'), 'penguin', 'Pingüino Adelia', 'r'),
           (_kw('D1c', 'Jílari', d=T('D1c') + 3), E('D1c') - 0.2, 'hillary', 'Edmund Hillary', 'l'),
           (_kw('D1c', 'tractores') - 0.2, E('c_NZL3'), 'tractores', 'Al Polo en tractor, 1958', 'r')]
FACTS[1] = [(_kw('D2a', 'diez') - 0.1, _kw('D2a', 'Pum'), '×10', YEL, 960, 300),
            (_kw('D2c', 'ciento') - 0.1, _kw('D2d', 'Otro') - 0.2, '150 KM A SOLAS', WHITE, 960, 300)]
EVID[1] = [(_kw('D2b', 'Christchurch') - 0.1, E('c_NZL4'), 'christchurch', 'Christchurch → Antártida', 'l'),
           (_kw('D2c', 'Douglas'), E('D2c'), 'mawson', 'Douglas Mawson, 1912', 'r'),
           (_kw('D2d', 'base') - 0.1, _kw('D2d', 'Nueva') - 0.2, 'mawson_base', 'Base Mawson', 'r')]
FACTS[2] = [(_kw('D3a', 'cinco') - 0.1, E('D3a'), '5 DÍAS ANTES QUE LOS NAZIS', WHITE, 960, 300),
            (_kw('D3c', 'catorce') - 0.1, _kw('D3c', 'Roald') - 0.1, '14 · 12 · 1911', YEL, 960, 300),
            (_kw('D3d', 'treinta') - 0.1, E('D3d') + 0.2, '+34 DÍAS', WHITE, 960, 300)]
EVID[2] = [(_kw('D3c', 'Roald') - 0.1, E('D3c') + 0.2, 'amundsen_polo', 'Amundsen en el Polo, 1911', 'r'),
           (T('D3d') + 0.1, E('c_GBR2'), 'scott_polo', 'Scott, 34 días tarde', 'l')]
FACTS[3] = [(_kw('D4a', 'mil') - 0.1, _kw('D4a', 've') , '1820', YEL, 960, 300),
            (_kw('D4b', 'tres') - 0.1, E('D4b') + 0.1, '3 DÍAS ANTES', WHITE, 960, 300),
            (_kw('D4c', 'mitad') - 0.3, E('D4c') + 0.2, '+50 %', YEL, 960, 300),
            (_kw('D4d', 'mil') - 0.1, _kw('D4d', 'Noruega') - 0.2, '1908', YEL, 960, 300)]
EVID[3] = [(_kw('D4a', 'Bránsfild', d=T('D4a') + 1.5), E('D4a'), 'esperanza', 'La Península Antártica', 'r'),
           (_kw('D4b', 'ruso') - 0.2, T('c_RUS1') - 0.3, 'bellingshausen', 'Bellingshausen, 1820', 'l')]
FACTS[4] = [(_kw('D5a', 'trece') - 0.1, _kw('D5a', 'Ventaja') - 0.1, None, None, 960, 300),
            (_kw('D5c', 'Veintidós') - 0.1, _kw('D5c', 'británicos', 1, d=E('D5c') - 1.5), '22 HOMBRES', WHITE, 960, 300),
            (_kw('D5c', 'tres') - 0.1, E('D5c') + 0.2, '3 INTENTOS FALLIDOS', WHITE, 960, 300)]
EVID[4] = [(_kw('D5b', 'agujero') - 0.2, E('c_GBR5'), 'halley', 'Base Halley · capa de ozono, 1985', 'r'),
           (_kw('D5c', 'Sháckleton', d=T('D5c') + 3) - 0.2, _kw('D5c', 'Veintidós') - 0.2, 'endurance', 'El Endurance, 1915', 'r'),
           (_kw('D5d', 'Luis') - 0.2, E('c_GBR6'), 'pardo', 'Piloto Luis Pardo', 'l')]
FACTS[5] = [(_kw('D6a', 'mil') - 0.1, E('D6a') + 0.2, 'DESDE 1904', YEL, 960, 300),
            (_kw('D6b', 'mil') - 0.1, E('D6b') + 0.2, None, None, 960, 300),
            (_kw('D6c', 'once') - 0.1, E('D6c') + 0.2, '8 DE 11', YEL, 960, 300),
            (_kw('D6d', 'mil') - 0.1, E('D6d') + 0.2, '1948', YEL, 960, 300),
            (T('F1') - 0.05, _kw('F1', 'bocado') - 0.1, '2 - 2', YEL, 960, 320)]
EVID[5] = [(_kw('D6a', 'Orcadas') - 0.2, E('c_ARG3'), 'orcadas', 'Base Orcadas, 1904', 'r'),
           (_kw('D6c', 'ocho') - 0.2, E('c_CHL5'), 'esperanza', 'Base Esperanza', 'l'),
           (_kw('D6d', 'González') - 0.2, E('c_CHL6'), 'gvidela', 'González Videla, 1948', 'r')]

def scoreboard(img, t, g, n):
    sa, sb, last = g.score(t)
    k = eout((t - g.g0) / 0.5) * (1 - ease((t - g.g1 + 0.3) / 0.3))
    if k <= 0.02: return
    y = lerp(-120, 78, k)
    lay = Image.new('RGBA', (560, 130), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle((12, 14, 552, 118), 40, fill=(0, 0, 0, 100))
    d.rounded_rectangle((4, 6, 544, 110), 40, fill=(250, 248, 240), outline=INK, width=5)
    for iso, x in ((g.a, 58), (g.b, 490)):
        disc = flag_disc(iso, 38); lay.paste(disc, (int(x - disc.width / 2), int(58 - disc.height / 2)), disc)
    pop = 1 + 0.5 * math.exp(-max(0, t - last) * 6) if t - last < 1 else 1
    for v, x, iso in ((sa, 190, g.a), (sb, 356, g.b)):
        win = (last > 0 and t - last < 1.0 and any(abs(tt - last) < 1e-6 and w == iso for tt, w in g.beats))
        f = font(int(70 * (pop if win else 1)))
        d.text((x, 58), str(v), font=f, fill=COL[iso] if iso != 'NZL' else INK, anchor='mm', stroke_width=4, stroke_fill=WHITE)
    d.text((273, 58), '-', font=font(60), fill=INK, anchor='mm')
    img.paste(lay, (int(W / 2 - 280), int(y - 60)), lay)
    stroke_text(img, W / 2, y + 74, DUELS[n][3], 30, fill=WHITE, k=k)

def scene_game(t, n):
    g = GAMES[n]
    img, pos = g.render(t)
    for t0, t1, tx, col, x, y in FACTS[n]:
        if tx is None:
            if n == 4: caption(img, t, t0, t1, None, y=y + 20, sz=84, parts=[('GBR 13.000 KM', WHITE), ('·', YEL), ('CHL 800 KM', YEL)])
            if n == 5: caption(img, t, t0, t1, None, y=y + 20, sz=96, parts=[('1940', YEL), ('VS', WHITE), ('1943', (150, 200, 240))])
            continue
        caption(img, t, t0, t1, tx, x=x, y=y + 20, sz=100, fill=col)
    for t0, t1, key, cap, side in EVID[n]:
        evidence(img, t, t0, t1, key, cap, side=side, y=420)
    scoreboard(img, t, g, n)
    edge_marks(img, t, pos, (g.a, g.b))
    return img, pos

def edge_marks(img, t, pos, isos):
    """flecha con bandera cuando un rival se queda fuera de plano"""
    for iso in isos:
        if iso not in pos: continue
        x, y, R = pos[iso]
        if -R * 0.6 < x < W + R * 0.6: continue
        side = -1 if x < 0 else 1
        ex = 90 if side < 0 else W - 90; ey = clamp(y, 200, H - 120)
        d = ImageDraw.Draw(img)
        tip = ex + side * 70
        d.polygon([(tip, ey), (ex + side * 20, ey - 40), (ex + side * 20, ey + 40)], fill=WHITE, outline=INK)
        paste_c(img, flag_disc(iso, 40), ex, ey, 1 + 0.05 * math.sin(t * 8))
        dist = abs(x - (0 if side < 0 else W))
        stroke_text(img, ex, ey + 66, f'{int(dist / 10)} m', 30, fill=WHITE)

# ================================================================ ESCENA: se lo come
def scene_eat(t, n):
    te, lo, w, slots = ELIM[n][0] - 0.75, ELIM[n][1], ELIM[n][2], ELIM[n][3]
    c_lo = sec_cam(slots, r=12, extra=1.0)
    c_full = (0, 2, 14.5, c_lo[3])
    tend = T(f'D{n + 2}') - 0.3
    keys = [(te - 0.6, (c_lo[0], c_lo[1], c_lo[2] * 1.25, c_lo[3] + 25), 0), (te - 0.6, c_lo, 1.1),
            (te + 2.6, (c_full[0], c_full[1], c_full[2], c_full[3] - 20), max(1.0, tend - te - 2.8))]
    cam = drift(cam_path(t, keys), t, 0.7)
    img = draw_map(t, cam)
    # ganador vuela hasta el perdedor y se lo come
    mid, wid = lon_span(slots)
    tgt = lonlat_to_m(mid, -78 if wid < 200 else -84)
    hx, hy = lonlat_to_m(*HOME[w]); lx, ly = lonlat_to_m(*HOME[lo])
    go = ease((t - te + 0.25) / 0.7); back_ = ease((t - te - 1.8) / 0.9)
    mx = lerp(lerp(hx, lx, go), hx, back_); my = lerp(lerp(hy, ly, go), hy, back_)
    pos = {}
    R0 = clamp(cam[2] * 3.0, 34, 80)
    for iso in ALL7:
        if iso in (w, lo) or not alive(iso, t): continue
        x, y = ll_scr(cam, *HOME[iso]); ball(img, iso, x, y - R0 * 0.6, R0, t); pos[iso] = (x, y - R0 * 0.6, R0)
    # perdedor: tiembla, lo absorbe
    if t < te + 0.75:
        x, y = to_scr(cam, lx, ly)
        k = 1 - ease((t - te - 0.45) / 0.3)
        jit = 6 * math.sin(t * 50) if t > te - 0.3 else 0
        ball(img, lo, x + jit, y - R0 * 0.6, R0 * 1.15 * k, t, mood='shock')
        pos[lo] = (x, y - R0 * 0.6, R0 * 1.15)
    x, y = to_scr(cam, mx, my)
    hop = math.sin(math.pi * go) * 90 * (1 - back_) + math.sin(math.pi * back_) * 60
    chomp = te - 0.1 <= t < te + 1.4
    Rw = R0 * (1.25 + 0.35 * math.sin(math.pi * clamp((t - te + 0.2) / 1.6)))
    ball(img, w, x, y - R0 * 0.6 - hop, Rw, t, mood='chomp' if chomp else 'happy')
    pos[w] = (x, y - R0 * 0.6 - hop, Rw)
    burst(img, t, te + 0.6, x, y - R0, [COL[w], WHITE, YEL, COL[lo]], n=34)
    shock_ring(img, t, te + 0.6, x, y - R0, 360)
    caption(img, t, te + 0.55, te + 1.6, '¡ÑAM!', x=clamp(x, 300, W - 300), y=clamp(y - 260, 140, 500), sz=150, fill=YEL, rot=-6)
    caption(img, t, te + 1.7, tend - 0.3, None, y=170, sz=76, parts=[(NAME[w], WHITE), ('SE COME A', YEL), (NAME[lo], WHITE)])
    return img, pos

def elim_tray(img, t):
    out = [(tt, lo) for tt, lo, _, _ in ELIM if t >= tt]
    if not out or t >= RESET[0]: return
    for i, (tt, lo) in enumerate(out):
        k = back((t - tt - 0.6) / 0.4)
        if k <= 0.02: continue
        x, y = W - 70 - i * 84, 1010
        paste_c(img, flag_disc(lo, 32), x, y, k)
        d = ImageDraw.Draw(img); r = 30 * k
        d.line([(x - r, y - r), (x + r, y + r)], fill=RED, width=9); d.line([(x - r, y + r), (x + r, y - r)], fill=RED, width=9)

# ================================================================ ESCENA: el Tratado y el final
def scene_treaty(t):
    t0 = T('c_TRA')
    keys = [(t0, (0, 0, 21, -30), 0), (t0 + 0.05, (0, 1, 16.5, 0), 1.2), (T('F4') - 0.3, (0, 2, 15.5, 12), 2.5),
            (T('c_USA1') - 0.3, (0, 4, 14.5, -6), 2.0), (T('F6') - 0.4, (0, 2, 17.5, 0), 2.0), (T('E1') - 0.2, (0, 1, 14.0, 8), 4)]
    cam = drift(cam_path(t, keys), t, 0.6)
    img = draw_map(t, cam, dim=0.25 * ease((t - T('E1') + 0.2) / 0.6))
    pos = {}
    R0 = clamp(cam[2] * 3.2, 30, 70)
    frz = ease((t - FREEZE[0]) / 0.6)
    back_t = RESET[0]
    for i, iso in enumerate(ALL7):
        if iso not in ('ARG', 'CHL'):
            ti = back_t + 0.15 + i * 0.07
            if t < ti: continue
            k = back((t - ti) / 0.4)
        else: k = 1
        x, y = ll_scr(cam, *HOME[iso])
        mood = 'chomp_frozen' if t >= FREEZE[0] else ('shock' if t < T('F3') + 1.5 else 'angry')
        if iso in ('ARG', 'CHL') and t < T('F3'): mood = 'shock'
        R = R0 * k * (1.15 if iso in ('ARG', 'CHL') else 1)
        ball(img, iso, x, y - R * 0.6, R, t, mood=mood, iced=frz)
        pos[iso] = (x, y - R * 0.6, R)
    # Tratado: cae del cielo
    cx, cy = to_scr(cam, 0, 0)
    kd = eout((t - t0 + 0.25) / 0.35)
    ty = lerp(-300, cy - 40, kd)
    sq = 1 + 0.25 * math.exp(-max(0, t - t0 - 0.1) * 9) * math.sin(max(0, t - t0) * 30)
    if t < T('E1') + 0.6:
        kout = 1 - ease((t - T('E1') + 0.3) / 0.5)
        RT = 150 * (0.85 if t > T('F4') else 1) * kout
        mv = ease((t - T('F4') + 0.2) / 1.0)
        ty2 = lerp(ty, 330, mv) - 60 * math.sin(math.pi * mv); tx2 = lerp(cx, W - 300, mv)
        RT *= 1 - 0.2 * mv
        ball(img, 'TRA', tx2, ty2, RT, t, mood='angry' if t < T('F3') + 2 else 'happy', sx=sq, sy=2 - sq)
        pos['TRA'] = (tx2, ty2, RT)
    shock_ring(img, t, t0, cx, cy, 700, dur=0.6, w=24)
    burst(img, t, t0, cx, cy, [WHITE, (200, 230, 255)], n=40, spd=1.5)
    # cameos EE. UU. y Rusia
    for iso, lid, side in (('USA', 'c_USA1', -1), ('RUS', 'c_RUS2', 1)):
        ti, te_ = T(lid) - 0.35, E('c_RUS2') + 0.6
        if ti <= t < te_ + 0.6:
            k = eout((t - ti) / 0.5) * (1 - ease((t - te_) / 0.5))
            x = W / 2 + side * lerp(1150, 700, k); y = 760 + 10 * math.sin(t * 2)
            ball(img, iso, x, y, 130, t, mood='happy' if talker_at(t)[0] == iso else 'angry')
            pos[iso] = (x, y, 130)
    lower_third(img, t, T('F3') + 0.1, T('F4') - 0.4, 'TRA', 'TRATADO ANTÁRTICO', 'Washington, 1959 · Guerra Fría')
    caption(img, t, _kw('F3', 'mil') - 0.1, _kw('F3', 'doce') - 0.15, '1959', y=170, sz=140, fill=YEL)
    caption(img, t, _kw('F3', 'doce') - 0.1, _kw('F3', 'siete') - 0.2, '12 PAÍSES', y=170, sz=120, fill=WHITE)
    caption(img, t, _kw('F3', 'siete') - 0.1, E('F3') + 0.2, 'LOS 7, INCLUIDOS', y=170, sz=110, fill=YEL)
    caption(img, t, RESET[0] - 0.05, _kw('F4', 'nadie') - 0.1, '¡CONGELADO!', y=170, sz=130, fill=(200, 235, 255))
    caption(img, t, _kw('F4', 'nadie') - 0.05, _kw('F4', 'ejércitos') - 0.2, 'NI UNA RECLAMACIÓN MÁS', y=170, sz=90, fill=WHITE)
    for j, (w_, tx) in enumerate((('ejércitos', 'EJÉRCITOS'), ('bombas', 'BOMBAS'), ('minas', 'MINAS'))):
        tj = _kw('F4', w_) - 0.1
        if tj <= t < E('F4') + 0.5:
            k = back((t - tj) / 0.35) * (1 - ease((t - E('F4') - 0.2) / 0.3))
            x = 520 + j * 440; y = 930
            stroke_text(img, x, y, tx, 74, fill=WHITE, k=k, rot=-3 + j * 3)
            ks = ease((t - tj - 0.25) / 0.25) * k
            if ks > 0.02:
                d = ImageDraw.Draw(img); L_ = 200 * ks
                d.line([(x - L_, y - 40 * ks), (x + L_, y + 40 * ks)], fill=RED, width=14)
    caption(img, t, _kw('F5', 'cincuenta') - 0.1, _kw('F5', 'Antártida') - 0.2, None, y=170, sz=120,
            parts=[(counter_text(t, _kw('F5', 'cincuenta') - 0.1, _kw('F5', 'países'), 12, 58), YEL), ('PAÍSES', WHITE)])
    caption(img, t, _kw('F5', 'ciencia') - 0.4, E('F5') + 0.2, 'ES DE LA CIENCIA', y=170, sz=120, fill=WHITE)
    caption(img, t, _kw('F6', 'cuarenta') - 0.6, E('F6') + 0.2, 'HASTA 2048', y=170, sz=140, fill=YEL)
    if t >= FREEZE[0]:
        lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        k = frz
        for i in range(60):
            rnd = random.Random(i); x = rnd.uniform(0, W); y = (rnd.uniform(0, H) + t * rnd.uniform(40, 120)) % H
            r = rnd.uniform(2, 6); d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, int(200 * k)))
        img.paste(lay, (0, 0), lay)
    # llamada final
    te_ = T('E1')
    if t >= te_ - 0.2:
        k = back((t - te_ + 0.2) / 0.5)
        lay = Image.new('RGBA', (1500, 260), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        d.rounded_rectangle((16, 20, 1494, 254), 46, fill=(0, 0, 0, 110))
        d.rounded_rectangle((6, 8, 1484, 242), 46, fill=CREAM, outline=INK, width=7)
        d.text((745, 92), '¿A QUIÉN LE DARÍAS', font=font(84), fill=INK, anchor='mm')
        d.text((745, 180), 'LA ANTÁRTIDA?', font=font(92), fill=(40, 110, 200), anchor='mm')
        paste_c(img, lay.rotate(1.5 * math.sin(t * 1.4), expand=True, resample=Image.BICUBIC), W / 2, 330, k)
        for i, iso in enumerate(ALL7):
            ti = te_ + 0.4 + i * 0.12
            if t < ti: continue
            kk = back((t - ti) / 0.4)
            hop = abs(math.sin(t * 4 + i * 0.9)) * 18
            paste_c(img, flag_disc(iso, 52), W / 2 + (i - 3) * 150, 600 - hop, kk)
        caption(img, t, _kw('E1', 'leo') - 0.1, TOTAL + 1, 'TE LEO EN LOS COMENTARIOS', y=800, sz=70, fill=WHITE, rot=0)
    return img, pos

# ================================================================ montaje
def mk_scenes():
    S = [(0.0, 'map', None, 'cut')]
    for n in range(6):
        S.append((T(f'D{n + 1}') - 0.3, 'vs', n, 'slash'))
        S.append((GAMES[n].g0, 'game', n, 'zoom'))
        if n < 5: S.append((EAT[n], 'eat', n, 'whip'))
    S.append((T('c_TRA'), 'treaty', None, 'flash'))
    return S
SCENES = mk_scenes()
TDUR = {'slash': 0.5, 'zoom': 0.45, 'whip': 0.4, 'flash': 0.0, 'cut': 0.0}
for s in SCENES[1:]: WIPES.append(s[0])

def render_scene(sc, t):
    _, kind, n, _ = sc
    if kind == 'map': return scene_map(t)
    if kind == 'vs': return scene_vs(t, n)
    if kind == 'game': return scene_game(t, n)
    if kind == 'eat': return scene_eat(t, n)
    return scene_treaty(t)

def overlay_talk(img, t, pos, sc):
    who, line = talker_at(t)
    if not who: return
    if who in pos:
        x, y, R = pos[who]; bubble(img, t, line, x, y, R)
    else:   # cameo: entra por abajo
        k = eout((t - line['s'] + 0.2) / 0.35) * (1 - ease((t - line['e'] - 0.1) / 0.3))
        x = 170; y = lerp(1300, 880, k)
        mood = 'sad' if not alive(who, t) else 'happy'
        ball(img, who, x, y, 120, t, mood=mood)
        bubble(img, t, line, x, y, 120)

def frame(t):
    i = max(j for j, s in enumerate(SCENES) if s[0] <= t + 1e-9)
    sc = SCENES[i]
    img, pos = render_scene(sc, t)
    overlay_talk(img, t, pos, sc)
    # transición de entrada a esta escena
    tr = sc[3]; d_ = TDUR[tr]
    if i > 0 and d_ > 0 and t < sc[0] + d_ / 2:
        prev, ppos = render_scene(SCENES[i - 1], t); overlay_talk(prev, t, ppos, SCENES[i - 1])
        k = clamp((t - (sc[0] - d_ / 2)) / d_)
        img = transition(tr, prev, img, k, sc)
    elif i + 1 < len(SCENES) and TDUR[SCENES[i + 1][3]] > 0 and t >= SCENES[i + 1][0] - TDUR[SCENES[i + 1][3]] / 2:
        nx = SCENES[i + 1]; d_ = TDUR[nx[3]]
        nimg, npos = render_scene(nx, t); overlay_talk(nimg, t, npos, nx)
        k = clamp((t - (nx[0] - d_ / 2)) / d_)
        img = transition(nx[3], img, nimg, k, nx)
    if sc[1] in ('map', 'eat') or (sc[1] == 'treaty'): elim_tray(img, t)
    # destello al entrar el Tratado
    ft = T('c_TRA')
    if ft - 0.08 <= t < ft + 0.5: img = flash_img(img, 1 - ease((t - ft) / 0.45))
    ox, oy = shake_at(t)
    img = shake_cam(img, 1.0, ox, oy)
    return vignette(img)

def transition(tr, a, b, k, sc):
    if tr == 'slash':
        n = sc[2]; aa, bb = DUELS[n][:2]
        return slash(a, b, k, [COL[aa], WHITE, COL[bb]])
    if tr == 'zoom': return zoom_through(a, b, k)
    if tr == 'whip': return whip(a, b, k, 1)
    return b

# ================================================================ eventos para el sonido
def events():
    pops = []
    for l in TL['lines']:
        if l['sp'] != 'N': pops.append(l['s'] - 0.05)
    pops += [KW('I1', 'siete') + i * 0.09 for i in range(7)]
    pops += [KW('I3', 'seis') + i * 0.16 for i in range(6)]
    for n in range(6):
        for t0, t1, *_ in FACTS[n]: pops.append(t0)
        for t0, *_ in EVID[n]: pops.append(t0)
    return dict(wipes=WIPES, hits=[[a, b] for a, _, b in [(x[0], x[1], x[2]) for x in IMP]], imp=[[a, s, k] for a, s, k in IMP],
                pops=sorted(pops), freeze=FREEZE[0], tra=T('c_TRA'), total=TOTAL,
                scenes=[[s[0], s[1], s[2]] for s in SCENES], eat=EAT)

# ================================================================ main
def main():
    mode = sys.argv[1]
    if mode == 'still':
        out = sys.argv[2]; ts = [float(x) for x in sys.argv[3:]]
        for i, t in enumerate(ts):
            o = out if len(ts) == 1 else out.replace('.jpg', f'_{i}.jpg')
            frame(t).save(o, quality=90)
    elif mode == 'sheet':
        out = sys.argv[2]; step = float(sys.argv[3]) if len(sys.argv) > 3 else 3
        t0 = float(sys.argv[4]) if len(sys.argv) > 4 else 0; t1 = float(sys.argv[5]) if len(sys.argv) > 5 else TOTAL
        ts = list(np.arange(t0, t1, step)); cols = 4; rows = math.ceil(len(ts) / cols)
        S = Image.new('RGB', (cols * 480, rows * 270))
        for i, t in enumerate(ts):
            im = frame(t).resize((480, 270)); ImageDraw.Draw(im).text((8, 246), f'{t:.1f}', font=font(20), fill=(255, 40, 40))
            S.paste(im, ((i % cols) * 480, (i // cols) * 270))
        S.save(out, quality=85)
    elif mode == 'video':
        out = sys.argv[2]
        t0 = float(sys.argv[3]) if len(sys.argv) > 3 else 0
        t1 = float(sys.argv[4]) if len(sys.argv) > 4 else math.ceil(TOTAL * FPS) / FPS
        f0, f1 = int(t0 * FPS), int(t1 * FPS)
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', 'medium', '-crf', '10', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
        for f in range(f0, f1):
            p.stdin.write(frame(f / FPS).tobytes())
        p.stdin.close(); p.wait()
    elif mode == 'events':
        json.dump(events(), open(sys.argv[2], 'w'))

if __name__ == '__main__':
    main()
