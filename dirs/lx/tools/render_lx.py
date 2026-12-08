"""¿Qué Tiene? — vídeo largo "¿Qué exporta Latinoamérica al mundo?" (motor mb adaptado: fotos reales + flechas a compradores).
  python3 tools/render_lx.py video out/part.mp4 F0 F1
  python3 tools/render_lx.py still out/x.jpg T1 T2 ...
"""
import difflib
sys_path = '/home/claude/lx/tools'
import sys; sys.path.insert(0, sys_path)
from lxbase import *
import spec

TL = json.load(open(P + 'out/timeline.json'))
L = {l['id']: l for l in TL['lines']}
TOTAL = TL['total']
CAT = {k: (nm, col, ex) for k, nm, col, ex in spec.CATS}
CAT_ORDER = [k for k, *_ in spec.CATS]
GREY = (128, 134, 146)
NCO = len(spec.C)
for i, l in enumerate(TL['lines']): l['i'] = i
LINE_ORDER = [l['id'] for l in TL['lines']]

# ------------------------------------------------------------------ tiempos
def norm(s): return s.lower().strip('¿?¡!.,:;…"\'')
def wt(lid, pref, k=0, end=False):
    ws = L[lid]['words']; p = norm(pref)
    hits = [w for w in ws if norm(w['w']).startswith(p)]
    if hits:
        w = hits[min(k, len(hits) - 1)]; return w['e'] if end else w['s']
    sc = [difflib.SequenceMatcher(None, p, norm(w['w'])[:len(p) + 1]).ratio() for w in ws]
    j = int(np.argmax(sc)) if ws else -1
    if j >= 0 and sc[j] > 0.5: return ws[j]['e'] if end else ws[j]['s']
    print('AVISO palabra no encontrada', lid, pref, file=sys.stderr); return L[lid]['t0']
def words_of(lid): return L[lid]['words']

# envolvente de la voz precalculada (la voz no se sube al repo)
_EP = P + 'out/vox_env.npy'
if not os.path.exists(_EP):
    with wave.open(P + 'out/voice.wav') as wf:
        _sr = wf.getframerate(); _v = np.frombuffer(wf.readframes(wf.getnframes()), '<i2').astype(np.float32) / 32768
    _c = np.concatenate([[0.0], np.cumsum(_v.astype(np.float64) ** 2)])
    _t = np.arange(0, len(_v) / _sr, 0.001)
    _i = (_t * _sr).astype(int); _a = np.clip(_i - 900, 0, len(_v)); _b = np.clip(_i + 900, 0, len(_v))
    np.save(_EP, np.sqrt((_c[_b] - _c[_a]) / np.maximum(_b - _a, 1)).astype(np.float32))
VENV = np.load(_EP)
def vox_env(t):
    i = int(t * 1000)
    return float(VENV[i]) if 0 <= i < len(VENV) else 0.0

# ------------------------------------------------------------------ fotos
FOTO_META = json.load(open(P + 'fotos/meta.json')) if os.path.exists(P + 'fotos/meta.json') else {}
@lru_cache(None)
def foto_src(key):
    p = P + f'fotos/{key}.png'
    if os.path.exists(p):
        im = Image.open(p).convert('RGBA'); s_ = 700 / max(im.size)
        if s_ < 1: im = im.resize((int(im.width * s_), int(im.height * s_)), Image.LANCZOS)
        pad = 24; out = Image.new('RGBA', (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0))
        sh = Image.new('RGBA', out.size, (0, 0, 0, 0)); sh.putalpha(0)
        a_ = Image.new('L', out.size, 0); a_.paste(im.getchannel('A'), (pad + 4, pad + 8)); a_ = a_.filter(ImageFilter.GaussianBlur(8)).point(lambda v: int(v * 0.45))
        sh = Image.new('RGBA', out.size, (20, 20, 30, 255)); sh.putalpha(a_); out.alpha_composite(sh); out.alpha_composite(im, (pad, pad)); return out
    im = Image.new('RGBA', (400, 400), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse((20, 20, 380, 380), fill=(200, 200, 205, 255)); txt(d, (200, 200), key.upper()[:9], font(54), INK, 'mm'); return im
@lru_cache(2048)
def foto_fit(key, w, h):
    src = foto_src(key); w, h = max(1, int(w)), max(1, int(h))
    r = min(w / src.width, h / src.height); im = src.resize((max(1, int(src.width * r)), max(1, int(src.height * r))), Image.LANCZOS)
    out = Image.new('RGBA', (w, h), (0, 0, 0, 0)); out.alpha_composite(im, ((w - im.width) // 2, (h - im.height) // 2)); return out
@lru_cache(2048)
def foto_disc(key, R):
    """foto en círculo blanco con borde (para la tarjeta, las flechas y el ranking)"""
    R = max(6, int(R)); S2 = 2; r = R * S2
    im = Image.new('RGBA', (2 * r + 8 * S2, 2 * r + 10 * S2), (0, 0, 0, 0)); d = ImageDraw.Draw(im); o = 4 * S2
    d.ellipse((o + 2 * S2, o + 5 * S2, o + 2 * r + 2 * S2, o + 2 * r + 5 * S2), fill=(0, 0, 0, 80))
    d.ellipse((o, o, o + 2 * r, o + 2 * r), fill=(255, 255, 255, 255), outline=(25, 25, 30, 255), width=max(2, int(r * 0.06)))
    ph = foto_fit(key, int(r * 1.45), int(r * 1.45)); im.alpha_composite(ph, (o + r - ph.width // 2, o + r - ph.height // 2))
    return im.resize((im.width // S2, im.height // S2), Image.LANCZOS)

# ------------------------------------------------------------------ elementos
CT = []
for i, c in enumerate(spec.C):
    c = dict(c); c['idx'] = i; c['iso2'] = G[c['iso']]['iso2']
    c['pill'] = wt(c['top'][3], c['top'][4], end=True) + 0.05
    c['lines'] = [l for l in LINE_ORDER if l.endswith('_' + c['iso'])] if not c.get('burst') else [c['burst']]
    if c.get('special'): c['lines'] += [l for l in LINE_ORDER if l.startswith(c['special'])]
    c['t0'] = L[c['lines'][0]]['t0']
    c['talk'] = L.get('c_' + c['iso'])
    c['stars'] = [dict(key=s[0], name=s[1], chip=s[2], line=s[3], t=wt(s[3], s[4], s[5]) - 0.05) for s in c.get('stars', [])]
    c['arrows'] = [dict(src=c['iso'], dst=a[0], key=a[1], lab=a[2], line=a[3], t=wt(a[3], a[4], a[5]) - 0.1, k=0) for a in c.get('arrows', [])]
    CT.append(c)
BURST = [c for c in CT if c.get('burst')]
for c in BURST: c['pill'] = wt('r_CAM', c['top'][4], end=True) + 0.1
ORDER = []   # elementos de la cámara (países y ráfaga)
for c in CT:
    if c.get('burst'):
        if c is BURST[0]: ORDER.append(dict(kind='b', t0=L['r_CAM']['t0'], members=BURST, iso=None))
        continue
    ORDER.append(dict(kind='c', t0=c['t0'], c=c, iso=c['iso']))
T_RK = L['rk']['t0']; T_E1 = L['e1']['t0']
for k, x in enumerate(ORDER):
    x['t1'] = ORDER[k + 1]['t0'] if k + 1 < len(ORDER) else T_RK - 0.3
for x in ORDER:
    if x['kind'] == 'c': x['c']['t1'] = x['t1']
    else:
        for c in x['members']: c['t1'] = x['t1']
BU = next(x for x in ORDER if x['kind'] == 'b')
for i, c in enumerate(CT): c['newreg'] = i == 0 or c['reg'] != CT[i - 1]['reg']

# escenas especiales: eventos extra (fotos, flechas, barras, rutas)
SPX = {
 'spP': dict(badge=[('spPa', 'EL CANAL DE PANAMÁ'), ('spPb', '¿Y SIN EL CANAL?')],
             stars=[('canal', 'CANAL DE PANAMÁ', '3-5 % DEL COMERCIO MARÍTIMO', 'spPa', 'tres', 0), ('barco', '170 PAÍSES', 'BARCOS DE TODO EL MUNDO', 'spPa', 'ciento', 0)]),
 'spB': dict(badge=[('spBa', '¿NUECES DE BRASIL?'), ('spBb', 'LA PLATA')],
             stars=[('nuez', 'NUECES DE BRASIL', 'N.º 1: BOLIVIA', 'spBa', 'nueces', 0), ('plata', 'PLATA', 'N.º 2 DEL MUNDO · 23,8 %', 'spBb', 'plata', 0)],
             bars=[('spBa', [('bo', 'BOLIVIA', 51.5, 'Bolivia', 0), ('br', 'BRASIL', 9.3, 'Brasil', 1)]),
                   ('spBb', [('pe', 'PERÚ', 32.5, 'Perú', 0), ('bo', 'BOLIVIA', 23.8, 'Bolivia', 0), ('ar', 'ARGENTINA', 9.8, 'Argentina', 0)])],
             arrows=[('BOL', 'CHN', 'plata', '537 M$', 'spBb', 'China', 0)], chips=[('spBb', 'juntos', 'JUNTOS: 66 % DEL MUNDO')]),
 'spL': dict(badge=[('spLa', 'EL TRIÁNGULO DEL LITIO'), ('spLb', 'EL TRIÁNGULO DEL LITIO'), ('spLc', 'MÁS RÉCORDS DE CHILE')],
             stars=[('litio', 'CARBONATO DE LITIO', 'N.º 1 DEL MUNDO · 73,3 %', 'spLa', 'litio', 0), ('bateria', 'BATERÍAS', 'COCHES ELÉCTRICOS Y MÓVILES', 'spLb', 'baterías', 0),
                    ('cereza', 'CEREZAS', 'N.º 1 DEL MUNDO · 57,1 %', 'spLc', 'cerezas', 0), ('yodo', 'YODO', 'N.º 1 DEL MUNDO · 65,0 %', 'spLc', 'yodo', 0)],
             bars=[('spLa', [('cl', 'CHILE', 73.3, 'Chile', 0), ('ar', 'ARGENTINA', 18.8, 'Argentina', 0)])],
             arrows=[('CHL', 'CHN', 'litio', '2.027 M$', 'spLb', 'China', 0), ('CHL', 'KOR', 'litio', '319 M$', 'spLb', 'Corea', 0),
                     ('CHL', 'CHN', 'cereza', 'CEREZAS · 2.989 M$', 'spLc', 'China', 0)]),
}
SPEC_BARS = []; SPEC_CHIPS = []; BADGES = []
for c in CT:
    sx = SPX.get(c.get('special'))
    if not sx: continue
    c['stars'] += [dict(key=s[0], name=s[1], chip=s[2], line=s[3], t=wt(s[3], s[4], s[5]) - 0.05) for s in sx.get('stars', [])]
    c['arrows'] += [dict(src=a[0], dst=a[1], key=a[2], lab=a[3], line=a[4], t=wt(a[4], a[5], a[6]) - 0.1, k=0) for a in sx.get('arrows', [])]
    for lid, rows in sx.get('bars', []):
        SPEC_BARS.append(dict(line=lid, t0=L[lid]['t0'], t1=L[lid]['t1'] + 0.6, rows=[dict(iso2=r[0], name=r[1], v=r[2], t=wt(lid, r[3], r[4])) for r in rows]))
    for lid, w_, s_ in sx.get('chips', []): SPEC_CHIPS.append(dict(t=wt(lid, w_), t1=L[lid]['t1'] + 0.5, text=s_))
    for lid, s_ in sx['badge']: BADGES.append(dict(t0=L[lid]['t0'], t1=L[lid]['t1'] + 0.3, text=s_))
for c in CT:
    c['stars'].sort(key=lambda s: s['t']); c['arrows'].sort(key=lambda a: a['t'])
    seen = {}
    for a in c['arrows']:
        seen[(a['src'], a['dst'])] = seen.get((a['src'], a['dst']), -1) + 1; a['k'] = seen[(a['src'], a['dst'])]
    sp_t = min([L[l]['t0'] for l in c['lines'] if l.startswith('sp')], default=9e9)
    for s in c['stars']: s['t1'] = c['t1'] - 0.3
    for j, s in enumerate(c['stars'][:-1]): s['t1'] = c['stars'][j + 1]['t']
    for s in c['stars']:
        na = [a['t'] for a in c['arrows'] if a['t'] > s['t'] + 0.3]
        if na: s['t1'] = min(s['t1'], na[0] - 0.1)
        if s['t'] < sp_t: s['t1'] = min(s['t1'], sp_t - 0.2)
        li = LINE_ORDER.index(s['line']); nx = [L[l]['t0'] for l in LINE_ORDER[li + 2:]]
        if nx: s['t1'] = min(s['t1'], nx[0] - 0.2)
        if s['line'].startswith('sp'): s['t1'] = min(s['t1'], L[s['line']]['t1'] + 0.4)
    # las flechas de una línea viven hasta que empieza la siguiente línea con flechas (o se acaba el país)
    lines_a = []
    for a in c['arrows']:
        if a['line'] not in lines_a: lines_a.append(a['line'])
    for a in c['arrows']:
        j = lines_a.index(a['line'])
        a['t1'] = (min(x['t'] for x in c['arrows'] if x['line'] == lines_a[j + 1]) - 0.2) if j + 1 < len(lines_a) else c['t1'] - 0.3
        li = LINE_ORDER.index(a['line'])
        a['t1'] = min(a['t1'], max(L[a['line']]['t1'] + 1.2, a['t'] + 3.0))   # vive su línea y un poco más
        nsp = [L[l]['t0'] for l in LINE_ORDER[li + 1:] if l in c['lines'] and l.startswith('sp') and not a['line'].startswith('sp')]
        if nsp: a['t1'] = min(a['t1'], nsp[0] - 0.2)
ARROWS = [a for c in CT for a in c['arrows']]
STARS = [s for c in CT for s in c['stars']]
T_VAMOS = L['h4']['t1']
HOOK = {'mx': wt('h2', 'México'), 'cl': wt('h2', 'Chile'), 'nuez': wt('h3', 'nueces'), 'pais': wt('h4', 'país')}

# ------------------------------------------------------------------ cámara
LATAM = [c['iso'] for c in CT]
def pts_view(pts, k=1.25, minw=1500.0, up=60.0):
    # zona libre: x 0-1600 (a la derecha va la lista), y 110-930 (cabecera y tarjeta)
    pts = np.array(pts, float); x0, y0 = pts.min(0); x1, y1 = pts.max(0)
    w = max((x1 - x0) * k * W / 1600, (y1 - y0) * k * W / 820, minw)
    w = min(w, 15800.0); s = w / W
    cx = min((x0 + x1) / 2 + 160 * s, x0 + (W / 2 - 170) * s)   # el país de origen (izquierda) siempre dentro
    return (cx, (y0 + y1) / 2 + 20 * s, w)
def iso_pts(iso, full=True):
    if full:
        b = mbox(iso); return [(b[0], b[1]), (b[2], b[3])]
    x, y = G[iso]['label']; return [(x - 250, y - 250), (x + 250, y + 250)]
def view_country(iso):
    v = view_for(iso)
    if iso in ('BRA', 'ARG', 'MEX'): return v
    return (v[0], v[1], max(v[2], 1500.0))
WORLD_V = (10250.0, 4650.0, 15800.0)
SEG = [(0.0, None, WORLD_V, 0.0015)]
SEG.append((HOOK['mx'] - 0.5, 1.2, view_box(['MEX'], 1.6, minw=3200), 0.01))
SEG.append((HOOK['cl'] - 0.5, 1.2, view_box(['CHL', 'ARG'], 1.3, minw=3200), 0.01))
SEG.append((HOOK['nuez'] - 0.5, 1.2, view_box(['BRA', 'BOL'], 1.3, minw=3600), 0.01))
SEG.append((L['h4']['t0'] - 0.2, 1.4, view_box(LATAM, 1.12, minw=3000, up=-40), 0.006))
for x in ORDER:
    if x['kind'] == 'b':
        SEG.append((x['t0'] - 0.75, 1.05, view_box([c['iso'] for c in x['members']], 1.3, up=-150, minw=1500.0), 0.004)); continue
    c = x['c']
    st, du = (c['t0'] - 1.25, 1.6) if c['newreg'] else (c['t0'] - 0.75, 1.05)
    SEG.append((st, du, view_country(c['iso']), 0.012))
    # flechas: plano que encuadra origen + destinos de cada línea
    done = set()
    for a in c['arrows']:
        if a['line'] in done: continue
        done.add(a['line']); grp = [b for b in c['arrows'] if b['line'] == a['line']]
        # sub-planos: si una flecha llega 2 s o más después, el plano se abre entonces (acumulando destinos)
        cl = [[grp[0]]]
        for b_ in grp[1:]:
            if b_['t'] - cl[-1][-1]['t'] >= 2.0: cl.append([b_])
            else: cl[-1].append(b_)
        acc = []
        for cc in cl:
            acc += cc
            pts = iso_pts(a['src']) + [p for x in acc for p in iso_pts(x['dst'], False)]
            SEG.append((cc[0]['t'] - 0.55, 1.1, pts_view(pts, 1.3, 1700.0, 70.0), 0.004))
        # vuelta al país si la línea siguiente tiene fotos y no flechas
        nxt = [s for s in c['stars'] if s['t'] > grp[-1]['t'] + 0.5 and s['line'] != a['line']]
        if nxt and not any(b['line'] == nxt[0]['line'] for b in c['arrows']):
            SEG.append((nxt[0]['t'] - 0.6, 1.0, view_country(c['iso']), 0.008))
# escenas especiales con plano propio
SEG.append((L['spPa']['t0'] - 0.5, 1.2, (lambda p: (p[0] + 120, p[1] - 40, 1100.0))(ee.to_px(-79.7, 9.1)), 0.01))
SEG.append((L['spPb']['t0'] - 0.5, 1.4, pts_view([ee.to_px(-165, 55), ee.to_px(-60, -58), ee.to_px(-35, 55)], 1.05, 3000.0, 40.0), 0.003))
SEG.append((L['spBa']['t0'] - 0.5, 1.1, view_box(['BOL', 'BRA'], 1.25, minw=2600, up=30), 0.005))
SEG.append((L['spLa']['t0'] - 0.5, 1.1, view_box(['CHL', 'ARG', 'BOL'], 1.4, minw=2200, up=30), 0.005))
SEG.append((L['spLc']['t0'] - 0.5, 1.1, view_country('CHL'), 0.006))
SEG.append((T_RK - 0.6, 1.8, view_box(LATAM, 1.12, minw=3000, up=-40), 0.002))
SEG.sort(key=lambda x: x[0])
# transiciones más largas cuanto más lejos (sin latigazos) y empuje mínimo para que nunca esté quieto
_S2 = [SEG[0]]
for k in range(1, len(SEG)):
    t0, du, tg, pu = SEG[k]; pv = SEG[k - 1][2]
    d = math.hypot(tg[0] - pv[0], tg[1] - pv[1]) / min(tg[2], pv[2]) + abs(math.log(tg[2] / pv[2]))
    nd = max(du, 0.9 + 0.55 * math.log1p(d))
    _S2.append((t0 - (nd - du) * 0.6, nd, tg, max(pu, 0.006)))
SEG = sorted(_S2, key=lambda x: x[0])
# re-encuadres de flechas que caen dentro de escenas especiales con plano propio: ya ordenados por tiempo
def cam_eval_hold(k, t):
    t0, dur, tgt, push = SEG[k]
    if k == 0: return (tgt[0], tgt[1], tgt[2] * (1 - push * t))
    if t >= t0 + dur: return (tgt[0], tgt[1], tgt[2] * (1 - push * min(t - t0 - dur, 25)))
    return cam_raw(t - 1e-6)
# cámara: nunca más grande que el mapa (sin bordes ni bandas), siempre dentro, suavizada (sin tirones)
WMAX = min(ee.W, ee.H * W / H) * 0.985
def _clamp(cx, cy, w):
    w = min(w, WMAX); h = w * H / W
    return (min(max(cx, w / 2), ee.W - w / 2), min(max(cy, h / 2), ee.H - h / 2), w)
_CF = 60
def _build_cam():
    n = int(TOTAL * _CF) + 2 * _CF
    raw = np.array([_clamp(*cam_raw(i / _CF)) for i in range(n)])
    raw[:, 2] = np.log(raw[:, 2])
    # deriva suave para que el mapa nunca esté quieto
    tt = np.arange(n) / _CF
    sm = np.empty_like(raw)
    sig = 0.16 * _CF; r = int(sig * 3); ker = np.exp(-0.5 * (np.arange(-r, r + 1) / sig) ** 2); ker /= ker.sum()
    for j in range(3):
        sm[:, j] = np.convolve(np.pad(raw[:, j], r, mode='edge'), ker, 'valid')
    w = np.exp(sm[:, 2])
    sm[:, 0] += w * (0.03 * np.sin(tt * 0.37 * 2 * math.pi / 3) + 0.012 * np.sin(tt * 0.23 * 2 * math.pi))
    sm[:, 1] += w * (0.02 * np.cos(tt * 0.29 * 2 * math.pi / 3) + 0.008 * np.sin(tt * 0.17 * 2 * math.pi))
    out = np.array([_clamp(x, y, math.exp(lw)) for x, y, lw in sm])
    return out
_CAM = None
def cam_at(t):
    global _CAM
    if _CAM is None: _CAM = _build_cam()
    f = min(max(t * _CF, 0), len(_CAM) - 1.001); i = int(f); u = f - i
    a, b = _CAM[i], _CAM[i + 1]
    return (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, math.exp(math.log(a[2]) + (math.log(b[2]) - math.log(a[2])) * u))
def cam_raw(t):
    st = None
    for k, (t0, dur, tgt, push) in enumerate(SEG):
        if t < t0: break
        if k == 0:
            st = (tgt[0], tgt[1], tgt[2] * (1 - push * t)); continue
        prev = cam_eval_hold(k - 1, t0)
        u = (t - t0) / dur
        if u >= 1:
            st = (tgt[0], tgt[1], tgt[2] * (1 - push * min(t - t0 - dur, 25)))
        else:
            e = ease(u)
            d = math.hypot(tgt[0] - prev[0], tgt[1] - prev[1])
            bump = 0.55 * math.log1p(d / (0.5 * (tgt[2] + prev[2])))
            lw = math.log(prev[2]) + (math.log(tgt[2]) - math.log(prev[2])) * e + bump * math.sin(math.pi * e)
            st = (prev[0] + (tgt[0] - prev[0]) * e, prev[1] + (tgt[1] - prev[1]) * e, math.exp(lw))
    return st

# ------------------------------------------------------------------ dibujo: flechas
def bez(p0, p1, bend):
    mx, my = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2; dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    n = math.hypot(dx, dy) or 1; nx, ny = -dy / n, dx / n
    if ny > 0: nx, ny = -nx, -ny   # curva hacia arriba
    c = (mx + nx * n * bend, my + ny * n * bend)
    return lambda u: ((1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * c[0] + u * u * p1[0], (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * c[1] + u * u * p1[1])
def arrow_pts(a, cam):
    p0 = label_scr(a['src'], cam); p1 = label_scr(a['dst'], cam)
    return p0, p1, bez(p0, p1, 0.22 + 0.12 * a['k'])
def draw_arrow(base, a, t, cam):
    u = ease((t - a['t'] + 0.05) / 0.75)
    fade = 1 - ease((t - a['t1']) / 0.35)
    if u <= 0 or fade <= 0.01: return None
    p0, p1, B = arrow_pts(a, cam)
    n = 48; pts = [B(min(u, 0.93) * i / n) for i in range(n + 1)]
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.line(pts, fill=(14, 18, 26, 200), width=13, joint='curve')
    d.line(pts, fill=YEL + (255,), width=7, joint='curve')
    # punta
    tip = B(min(u, 1.0)); bk = B(max(0, min(u, 1.0) - 0.06))
    ang = math.atan2(tip[1] - bk[1], tip[0] - bk[0]); s = 24
    tri = [tip, (tip[0] - s * math.cos(ang - 0.5), tip[1] - s * math.sin(ang - 0.5)), (tip[0] - s * math.cos(ang + 0.5), tip[1] - s * math.sin(ang + 0.5))]
    d.polygon(tri, fill=YEL + (255,), outline=(14, 18, 26, 255), width=3)
    d.ellipse((p0[0] - 9, p0[1] - 9, p0[0] + 9, p0[1] + 9), fill=YEL + (255,), outline=(14, 18, 26, 255), width=3)
    # carga que viaja por la flecha
    if u >= 1:
        for q in range(2):
            v = ((t - a['t'] - 0.8) * 0.45 + q * 0.5) % 1
            x, y = B(0.08 + 0.8 * v); im = foto_disc(a['key'], 22)
            paste_c(lay, im, x, y)
    if fade < 1: lay.putalpha(lay.getchannel('A').point(lambda v: int(v * fade)))
    base.alpha_composite(lay)
    return p1, fade, u
PLACED = []
def dest_label(base, a, t, cam, p1, fade):
    ap = back((t - a['t'] - 0.55) / 0.35) * fade
    if ap <= 0.01: return
    iso2 = G[a['dst']]['iso2']; nm = G[a['dst']]['name_es'].upper().replace('ESTADOS UNIDOS', 'EE. UU.').replace('EMIRATOS ÁRABES UNIDOS', 'EMIRATOS')
    nm = {'CHINA': 'CHINA'}.get(nm, nm)
    def lb(l, ox, oy):
        dd = ImageDraw.Draw(l); f1 = font(26); f2 = font(24)
        w1 = f1.getlength(nm); w2 = f2.getlength(a['lab']); bw = 64 + max(w1, w2) + 24
        dd.rounded_rectangle((ox, oy + 5, ox + bw, oy + 80), 14, fill=(0, 0, 0, 90))
        dd.rounded_rectangle((ox, oy, ox + bw, oy + 75), 14, fill=DARK + (238,), outline=(255, 255, 255, 140), width=2)
        l.alpha_composite(flag_small(iso2, 42, 31, 5), (ox + 12, oy + 10))
        txt(dd, (ox + 64, oy + 24), nm, f1, (255, 255, 255), 'lm')
        txt(dd, (ox + 64, oy + 55), a['lab'], f2, YEL, 'lm')
    bw = 64 + max(font(26).getlength(nm), font(24).getlength(a['lab'])) + 24
    p0 = label_scr(a['src'], cam)
    x = min(max(p1[0] - bw / 2, 16), 1600 - bw)
    y = p1[1] - 110 - 30 * a['k'] if p0[1] > p1[1] - 40 else p1[1] + 30 + 30 * a['k']
    if y > 860: y = p1[1] - 110
    if y < 180: y = p1[1] + 30 + 30 * a['k']
    y = min(max(180, y), 860)
    for _ in range(8):   # que no se pisen las etiquetas
        hit = next((r for r in PLACED if not (x + bw < r[0] or x > r[2] or y + 75 < r[1] or y > r[3])), None)
        if not hit: break
        y = hit[3] + 6 if y >= hit[1] else hit[1] - 81
    PLACED.append((x, y, x + bw, y + 75))
    if fade > 0.9: sparkle(base, p1[0], p1[1], t - a['t'] - 0.5, 85, 10)
    scaled_layer(base, lb, (x, y, x + bw, y + 75), max(0.01, ap))

# ------------------------------------------------------------------ dibujo: foto estrella
# chispas de colores al aparecer algo (dopamina)
_SPK = [(0.0, (255, 214, 0)), (0.9, (255, 255, 255)), (1.7, (255, 120, 60)), (2.6, (90, 200, 255)), (3.4, (255, 214, 0)), (4.3, (120, 230, 120)), (5.2, (255, 255, 255))]
def sparkle(base, cx, cy, tl, rad=200, n=14):
    if not (0 <= tl <= 0.9): return
    u = ease(tl / 0.9); a = 1 - ease((tl - 0.45) / 0.45)
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for i in range(n):
        ang = i * 6.283 / n + 0.35 * (i % 3); c = _SPK[i % len(_SPK)][1]
        r = rad * (0.55 + 0.45 * u) * (1 + 0.25 * (i % 2)); x = cx + math.cos(ang) * r; y = cy + math.sin(ang) * r * 0.85
        sz = (11 if i % 2 else 7) * (1 - 0.5 * u)
        pts = [(x + math.cos(ang + k * 1.5708) * sz * (2.2 if k % 2 == 0 else 0.7), y + math.sin(ang + k * 1.5708) * sz * (2.2 if k % 2 == 0 else 0.7)) for k in range(4)]
        star = []
        for k in range(4):
            star.append(pts[k]); m = ang + k * 1.5708 + 0.785; star.append((x + math.cos(m) * sz * 0.45, y + math.sin(m) * sz * 0.45))
        d.polygon(star, fill=c + (int(255 * a),))
    base.alpha_composite(lay)
def star_card(base, s, t, side, low=False):
    ap = back((t - s['t']) / 0.4); out = ease((t - s['t1'] + 0.05) / 0.22)
    if ap <= 0.01 or out >= 0.99: return
    def sc(l, ox, oy):
        dd = ImageDraw.Draw(l)
        card_bg(dd, ox, oy, 380, 430, CREAM, (255, 255, 255), 4, 28)
        ph = foto_fit(s['key'], 330, 285); l.alpha_composite(ph, (ox + 25, oy + 18))
        nm = s['name']; fs = 40
        while fs > 22 and font(fs).getlength(nm) > 350: fs -= 1
        txt(dd, (ox + 190, oy + 335), nm, font(fs), INK, 'mm')
        ch = s['chip']; fc = 24
        while fc > 15 and font(fc).getlength(ch) > 330: fc -= 1
        cw = font(fc).getlength(ch) + 34
        dd.rounded_rectangle((ox + 190 - cw / 2, oy + 368, ox + 190 + cw / 2, oy + 414), 16, fill=YEL + (255,), outline=(30, 30, 36, 255), width=3)
        txt(dd, (ox + 190, oy + 391), ch, font(fc), INK, 'mm')
    x0 = 40 if side < 0 else 1210
    y0 = 420 if low else 300
    dx = (-1 if side < 0 else 1) * 500 * out
    ph = (s['t'] * 1.7) % 6.28; tl = t - s['t']
    bob = 9 * math.sin(tl * 2.4 + ph); br = 1 + 0.022 * math.sin(tl * 3.1 + ph)
    scaled_layer(base, sc, (x0 + dx, y0 + bob, x0 + 380 + dx, y0 + 430 + bob), max(0.01, ap) * (1 - 0.15 * out) * br, 1 - out)
    sparkle(base, x0 + 190, y0 + 215, tl, 260)

# ------------------------------------------------------------------ barras de las escenas especiales
def bars_panel(base, b, t):
    a = ease((t - b['t0'] + 0.1) / 0.35) * (1 - ease((t - b['t1']) / 0.35))
    if a <= 0.01: return
    n = len(b['rows']); hgt = 40 + 78 * n
    def bp(l, ox, oy):
        dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 640, hgt, CREAM, (255, 255, 255), 4, 24)
        for j, r in enumerate(b['rows']):
            y = oy + 24 + 78 * j
            u = ease((t - r['t']) / 0.7)
            l.alpha_composite(flag_small(r['iso2'], 56, 42, 6), (ox + 20, int(y + 8)))
            txt(dd, (ox + 92, y + 29), r['name'], font(28), INK, 'lm')
            bx0 = ox + 300; bw = 250 * r['v'] / 75 * u
            dd.rounded_rectangle((bx0, y + 12, bx0 + 250, y + 46), 10, fill=(225, 220, 205, 255))
            if u > 0: dd.rounded_rectangle((bx0, y + 12, bx0 + max(14, bw), y + 46), 10, fill=(220, 60, 60, 255))
            if u > 0.05: txt(dd, (ox + 625, y + 29), f"{r['v'] * u:.1f} %".replace('.', ','), font(28), INK, 'rm')
    scaled_layer(base, bp, (1240, 560, 1880, 560 + hgt), 1.0, a)

# ------------------------------------------------------------------ HUD
def hud(t, base, cam, cur):
    # ---------- gancho
    a_in = 1 - ease((t - T_VAMOS + 0.1) / 0.45)
    if a_in > 0.01:
        lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
        u2 = ease((t - L['h2']['t0'] + 0.2) / 0.5)
        y1 = 470 - 300 * u2; sc1 = 1 - 0.42 * u2
        a1 = back((t - 0.1) / 0.4); a2 = back((t - wt('h1', 'Latino') + 0.1) / 0.4)
        if a1 > 0.01:
            def t1(l, ox, oy):
                d_ = ImageDraw.Draw(l); txt(d_, (ox + 700, oy + 60), '¿QUÉ EXPORTA', font(96), (255, 255, 255), 'mm', 9, (14, 18, 26))
            scaled_layer(lay, t1, (260, y1 - 60, 1660, y1 + 60), max(0.01, a1) * sc1)
        if a2 > 0.01:
            def t2(l, ox, oy):
                d_ = ImageDraw.Draw(l); txt(d_, (ox + 700, oy + 70), 'LATINOAMÉRICA?', font(112), YEL, 'mm', 9, (14, 18, 26))
            yy = y1 + 125 * sc1
            scaled_layer(lay, t2, (260, yy - 70, 1660, yy + 70), max(0.01, a2) * sc1)
        # h2/h3: fotos que vuelan a su país
        for key, iso, tt, t_out, lab in (('aguacate', 'MEX', HOOK['mx'], HOOK['cl'] - 0.4, 'GUACAMOLE'), ('bateria', 'CHL', HOOK['cl'], HOOK['nuez'] - 0.4, 'BATERÍA'),
                                         ('nuez', 'BOL', HOOK['nuez'], L['h4']['t0'] - 0.1, '¿DE BRASIL?')):
            ap = back((t - tt - 0.1) / 0.45) * (1 - ease((t - t_out) / 0.35))
            if ap <= 0.01: continue
            x, y = label_scr(iso, cam); x = min(max(x + 260, 300), 1500); y = min(max(y - 40, 330), 820)
            im = foto_disc(key, int(95 * max(0.01, ap))); paste_c(lay, im, x, y + math.sin(t * 2.3) * 6)
            fs = font(34); tw = fs.getlength(lab) + 36
            dl.rounded_rectangle((x - tw / 2, y + 100, x + tw / 2, y + 150), 16, fill=YEL + (int(255 * min(1, ap)),), outline=(30, 30, 36, 255), width=3)
            txt(dl, (x, y + 125), lab, fs, INK + (int(255 * min(1, ap)),), 'mm')
        # h4: país por país + leyenda
        ap = back((t - HOOK['pais'] + 0.1) / 0.45)
        if ap > 0.01:
            def pp(l, ox, oy):
                d_ = ImageDraw.Draw(l); txt(d_, (ox + 600, oy + 60), 'PAÍS POR PAÍS', font(110), YEL, 'mm', 9, (14, 18, 26))
            scaled_layer(lay, pp, (360, 560, 1560, 680), max(0.01, ap))
        for i, k in enumerate(CAT_ORDER):
            ap = back((t - HOOK['pais'] - 0.22 * (i + 1)) / 0.38)
            if ap <= 0.01: continue
            name, col, ex = CAT[k]; x = 960 + (i - 1.5) * 345
            def lg(l, ox, oy, name=name, col=col, ex=ex):
                dd = ImageDraw.Draw(l)
                dd.rounded_rectangle((ox, oy + 5, ox + 320, oy + 85), 16, fill=(0, 0, 0, 80))
                dd.rounded_rectangle((ox, oy, ox + 320, oy + 80), 16, fill=col + (255,), outline=(255, 255, 255), width=3)
                txt(dd, (ox + 160, oy + 30), name, font(30), (255, 255, 255), 'mm', 3, tuple(int(c * 0.45) for c in col))
                txt(dd, (ox + 160, oy + 61), ex, font(19, 'SemiBold'), (255, 255, 255), 'mm', 2, tuple(int(c * 0.45) for c in col))
            scaled_layer(lay, lg, (x - 160, 760, x + 160, 840), max(0.01, ap) * 1.05)
        if a_in < 1: lay.putalpha(lay.getchannel('A').point(lambda v: int(v * a_in)))
        base.alpha_composite(lay)
    # ---------- HUD de países
    a_h = ease((t - CT[0]['t0'] + 0.45) / 0.45) * (1 - ease((t - T_RK + 0.3) / 0.5))
    if a_h <= 0.01: return
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
    c = cur if cur is not None else CT[0]
    idx = c['idx']
    shadow_box(lay, (560, 22, 1360, 86), 16, DARK, 235, (255, 255, 255, 50), 2)
    # icono: barco de carga
    dl.polygon([(594, 54), (636, 54), (630, 66), (600, 66)], fill=(255, 255, 255)); dl.rectangle((604, 42, 614, 53), fill=(255, 255, 255)); dl.rectangle((617, 46, 627, 53), fill=(255, 255, 255))
    txt(dl, (650, 50), '¿QUÉ EXPORTA LATINOAMÉRICA?', font(29), (255, 255, 255), 'lm')
    txt(dl, (1342, 50), f'/ {NCO}', font(21, 'SemiBold'), (200, 205, 215), 'rm')
    txt(dl, (1290, 50), str(idx + 1), font(31), YEL, 'rm')
    prog = (idx + ease((t - c['t0']) / 0.5)) / NCO
    dl.rounded_rectangle((650, 72, 1342, 77), 3, fill=(255, 255, 255, 40))
    dl.rounded_rectangle((650, 72, 650 + max(6, 692 * min(1, prog)), 77), 3, fill=YEL + (255,))
    lay_main, dl_main = lay, dl
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
    sl = ease((t - c['t0'] + 0.2) / 0.4)
    for j in range(-1, 7):
        k = idx + j
        if k < 0 or k >= NCO: continue
        y = 112 + (j + (1 - sl)) * 50
        if y < 90 or y > 112 + 6 * 50: continue
        al = 1.0 if j >= 0 else max(0.0, 1 - sl)
        if j == 6: al = sl
        cur_row = (j == 0)
        fill = CREAM if cur_row else DARK
        a8 = int(245 * al) if cur_row else int(215 * al)
        dl.rounded_rectangle((1620, y, 1890, y + 42), 10, fill=fill + (a8,), outline=(255, 255, 255, int(60 * al)), width=2)
        fl = flag_small(CT[k]['iso2'], 38, 28, 4)
        if al < 1: fl = fl.copy(); fl.putalpha(fl.getchannel('A').point(lambda v: int(v * al)))
        lay.alpha_composite(fl, (1632, int(y + 7)))
        nm = CT[k]['name'].upper().replace('REPÚBLICA DOMINICANA', 'REP. DOMINICANA'); fsz = 21
        while fsz > 12 and font(fsz).getlength(nm) > 175: fsz -= 1
        txt(dl, (1680, y + 21), nm, font(fsz), (INK if cur_row else (255, 255, 255)) + (int(255 * al),), 'lm')
        if cur_row: dl.ellipse((1862, y + 13, 1878, y + 29), fill=(70, 190, 90, 255), outline=(255, 255, 255, 255), width=2)
    counts = {k: 0 for k in CAT_ORDER}; pops = {k: -9.0 for k in CAT_ORDER}
    for x in CT:
        if t >= x['pill']: counts[x['cat']] += 1; pops[x['cat']] = x['pill']
    for i, k in enumerate(CAT_ORDER):
        name, col, ex = CAT[k]
        x0 = 18 + i * 92; y0 = 958
        sc = 1 + 0.25 * math.sin(math.pi * min(1, max(0, (t - pops[k]) / 0.35)))
        def box(l, ox, oy, k=k, col=col, name=name):
            dd = ImageDraw.Draw(l)
            dd.rounded_rectangle((ox, oy + 5, ox + 84, oy + 101), 14, fill=(0, 0, 0, 80))
            dd.rounded_rectangle((ox, oy, ox + 84, oy + 96), 14, fill=CREAM + (255,), outline=col + (255,), width=4)
            txt(dd, (ox + 42, oy + 40), str(counts[k]), font(44), tuple(int(v * 0.85) for v in col), 'mm', 2, (40, 30, 20))
            short = {'CAM': 'CAMPO', 'FAB': 'FÁBRICAS', 'ENE': 'ENERGÍA', 'MIN': 'MINAS'}[k]
            txt(dd, (ox + 42, oy + 79), short, font(14), (70, 70, 80), 'mm')
        scaled_layer(lay, box, (x0, y0, x0 + 84, y0 + 96), sc)
    pc = back((t - c['t0'] + 0.05) / 0.35)
    def card(l, ox, oy, c=c):
        dd = ImageDraw.Draw(l)
        dd.rounded_rectangle((ox, oy + 6, ox + 900, oy + 98), 18, fill=(0, 0, 0, 90))
        dd.rounded_rectangle((ox, oy, ox + 900, oy + 92), 18, fill=CREAM + (255,), outline=(255, 255, 255, 255), width=3)
        fl = flag_small(c['iso2'], 84, 63, 6)
        dd.rounded_rectangle((ox + 16, oy + 12, ox + 106, oy + 81), 8, fill=(255, 255, 255, 255), outline=(30, 30, 36, 255), width=2)
        l.alpha_composite(fl, (ox + 19, oy + 15))
        nm = c['name'].upper(); fsz = 38
        while fsz > 22 and font(fsz).getlength(nm) > 400: fsz -= 1
        txt(dd, (ox + 124, oy + 34), nm, font(fsz), INK, 'lm')
        if t >= c['pill']:
            name, col, ex = CAT[c['cat']]
            lab = f"{c['top'][1]} · {c['top'][2]}"
            fs_ = 24
            while fs_ > 15 and font(fs_, 'SemiBold').getlength(lab) > 470: fs_ -= 1
            txt(dd, (ox + 126, oy + 70), lab, font(fs_, 'SemiBold'), tuple(int(v * 0.8) for v in col), 'lm')
            ap = back((t - c['pill'] + 0.05) / 0.3)
            # píldora de la categoría con la foto
            pw = 230; px0 = ox + 900 - pw - 14
            sc_ = max(0.01, ap)
            def pill(l2, ox2, oy2):
                d2 = ImageDraw.Draw(l2)
                d2.rounded_rectangle((ox2, oy2, ox2 + pw, oy2 + 74), 20, fill=col + (255,), outline=(255, 255, 255, 255), width=3)
                im = foto_disc(c['top'][0], 30); l2.alpha_composite(im, (ox2 + 6, oy2 + 3))
                txt(d2, (ox2 + 152, oy2 + 37), name, font(23 if len(name) < 10 else 20), (255, 255, 255), 'mm', 2, tuple(int(v * 0.45) for v in col))
            scaled_layer(l, pill, (px0, oy + 9, px0 + pw, oy + 83), sc_)
        else:
            txt(dd, (ox + 126, oy + 70), 'LO QUE MÁS EXPORTA…', font(22, 'SemiBold'), (140, 140, 150), 'lm')
            dd.rounded_rectangle((ox + 790, oy + 26, ox + 860, oy + 66), 12, fill=(225, 220, 205, 255), outline=(150, 145, 135, 255), width=2)
            for q in range(3):
                ph = (t * 3 + q * 0.33) % 1
                dd.ellipse((ox + 806 + q * 16 - 4, oy + 46 - 4 - 3 * math.sin(ph * math.pi), ox + 806 + q * 16 + 4, oy + 46 + 4 - 3 * math.sin(ph * math.pi)), fill=(90, 90, 100, 255))
    scaled_layer(lay, card, (530, 966, 1430, 1058), 0.85 + 0.15 * min(1, pc) if pc < 1 else 1.0)
    # tarjeta y lista se ocultan en la ráfaga
    a_sp = ease((t - BU['t0'] + 0.3) / 0.35) * (1 - ease((t - BU['t1']) / 0.35)) if BU['t0'] - 0.5 <= t <= BU['t1'] + 0.5 else 0.0
    if a_sp > 0.01:
        keep = lay.crop((0, 940, 400, 1080)); lay.putalpha(lay.getchannel('A').point(lambda v: int(v * (1 - a_sp)))); lay.paste(keep, (0, 940))
    lay_main.alpha_composite(lay); lay, dl = lay_main, dl_main
    for x in CT:
        if x['newreg'] and x['t0'] - 1.0 <= t <= x['t0'] + 1.8:
            ap = back((t - x['t0'] + 1.0) / 0.4) * (1 - ease((t - x['t0'] - 1.4) / 0.4))
            if ap > 0.01:
                def rg(l, ox, oy, nm=spec.REGION[x['reg']]):
                    dd = ImageDraw.Draw(l); fw = font(46).getlength(nm) + 80
                    ox2 = ox + (700 - fw) / 2
                    dd.rounded_rectangle((ox2, oy + 6, ox2 + fw, oy + 82), 22, fill=(0, 0, 0, 90))
                    dd.rounded_rectangle((ox2, oy, ox2 + fw, oy + 76), 22, fill=YEL + (255,), outline=(255, 255, 255, 255), width=4)
                    txt(dd, (ox2 + fw / 2, oy + 38), nm, font(46), INK, 'mm')
                scaled_layer(lay, rg, (610, 110, 1310, 186), ap)
    if a_h < 1: lay.putalpha(lay.getchannel('A').point(lambda v: int(v * a_h)))
    base.alpha_composite(lay)

def burst_hud(t, base, cam):
    b = BU
    if not (b['t0'] - 0.5 <= t <= b['t1'] + 0.4): return
    a = ease((t - b['t0'] + 0.3) / 0.35) * (1 - ease((t - b['t1']) / 0.35))
    if a <= 0.01: return
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    badge(lay, t, b['t0'], 'RÁFAGA CENTROAMERICANA')
    n = len(b['members']); cw = 330; gap = 24; x0 = 960 - (n * cw + (n - 1) * gap) / 2
    def pnl(l, ox, oy):
        dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, n * cw + (n - 1) * gap + 40, 300, DARK, (255, 255, 255), 3, 24)
        for j, c in enumerate(b['members']):
            cx = ox + 20 + j * (cw + gap)
            dd.rounded_rectangle((cx, oy + 18, cx + cw, oy + 282), 18, fill=CREAM + (255,), outline=(255, 255, 255, 255), width=3)
            l.alpha_composite(flag_small(c['iso2'], 56, 42, 6), (cx + 14, oy + 32))
            txt(dd, (cx + 82, oy + 53), c['name'].upper(), font(28), INK, 'lm')
            if t >= c['pill'] - 0.25:
                ap = back((t - c['pill'] + 0.25) / 0.35)
                ph = foto_fit(c['top'][0], int(150 * max(0.05, ap)), int(130 * max(0.05, ap)))
                l.alpha_composite(ph, (int(cx + cw / 2 - ph.width / 2), int(oy + 155 - ph.height / 2)))
                col = CAT[c['cat']][1]
                txt(dd, (cx + cw / 2, oy + 238), c['top'][1], font(28), tuple(int(v * 0.8) for v in col), 'mm')
                if c.get('sub') and (not c.get('sub_w') or t >= wt('r_CAM', *c['sub_w'])):
                    txt(dd, (cx + cw / 2, oy + 266), c['sub'], font(19, 'SemiBold'), (90, 90, 100), 'mm')
            else:
                txt(dd, (cx + cw / 2, oy + 160), '?', font(110), (170, 170, 180), 'mm')
    scaled_layer(lay, pnl, (x0 - 20, 700, x0 + n * cw + (n - 1) * gap + 20, 1000), 1.0)
    if a < 1: lay.putalpha(lay.getchannel('A').point(lambda v: int(v * a)))
    base.alpha_composite(lay)

# ------------------------------------------------------------------ escenas: rutas del canal
PAN_PT = ee.to_px(-79.7, 9.1)
ROUTE_CANAL = [ee.to_px(-160, 32), ee.to_px(-120, 15), PAN_PT, ee.to_px(-76, 20), ee.to_px(-74, 40.6)]
ROUTE_HORN = [ee.to_px(-160, 32), ee.to_px(-100, -10), ee.to_px(-80, -40), ee.to_px(-67.5, -57.5), ee.to_px(-50, -45), ee.to_px(-34, -8), ee.to_px(-45, 15), ee.to_px(-74, 40.6)]
def smooth_route(pts, n=80):
    pts = np.array(pts, float); d = np.r_[0, np.cumsum(np.hypot(*np.diff(pts, axis=0).T))]; s = np.linspace(0, d[-1], n)
    return np.stack([np.interp(s, d, pts[:, 0]), np.interp(s, d, pts[:, 1])], 1)
RC, RH = smooth_route(ROUTE_CANAL), smooth_route(ROUTE_HORN)
def canal_scene(base, t, cam):
    lid = 'spPb'
    if not (L[lid]['t0'] - 0.3 <= t <= L[lid]['t1'] + 1.0): return
    fade = 1 - ease((t - L[lid]['t1'] - 0.5) / 0.4)
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for R, tt, col, lab, dash in ((RC, wt(lid, 'Asia'), (70, 200, 100), 'CON CANAL', False), (RH, wt(lid, 'bajar'), (230, 70, 70), 'SIN CANAL: ¡TODO EL CONTINENTE!', True)):
        u = ease((t - tt) / 1.6)
        if u <= 0: continue
        pts = [to_scr(x, y, cam) for x, y in R[:max(2, int(len(R) * u))]]
        if dash:
            for i in range(0, len(pts) - 1, 2): d.line(pts[i:i + 2], fill=(14, 18, 26, 220), width=12); d.line(pts[i:i + 2], fill=col + (255,), width=7)
        else:
            d.line(pts, fill=(14, 18, 26, 220), width=12, joint='curve'); d.line(pts, fill=col + (255,), width=7, joint='curve')
        x, y = pts[-1]; im = foto_disc('barco', 30); paste_c(lay, im, x, y)
        if u > 0.6:
            mx, my = pts[len(pts) // 2] if not dash else pts[int(len(pts) * 0.45)]
            f = font(30); tw = f.getlength(lab) + 34
            d.rounded_rectangle((mx - tw / 2 + (180 if dash else -60), my - 22, mx + tw / 2 + (180 if dash else -60), my + 24), 14, fill=col + (255,), outline=(255, 255, 255, 255), width=3)
            txt(d, (mx + (180 if dash else -60), my + 1), lab, f, (255, 255, 255), 'mm', 2, (30, 30, 30))
    for nm, (px, py) in (('DESDE ASIA', ee.to_px(-160, 32)), ('NUEVA YORK', ee.to_px(-74, 40.6))):
        x, y = to_scr(px, py, cam); f = font(28); tw = f.getlength(nm) + 30
        x = min(max(x, tw / 2 + 20), 1580 - tw / 2)
        d.rounded_rectangle((x - tw / 2, y - 60, x + tw / 2, y - 20), 12, fill=DARK + (235,), outline=(255, 255, 255, 120), width=2)
        txt(d, (x, y - 40), nm, f, (255, 255, 255), 'mm'); d.ellipse((x - 8, y - 8, x + 8, y + 8), fill=YEL + (255,), outline=(14, 18, 26, 255), width=3)
    if fade < 1: lay.putalpha(lay.getchannel('A').point(lambda v: int(v * fade)))
    base.alpha_composite(lay)

# ------------------------------------------------------------------ ranking y final
RANK_T = [L['rk']['t0'] + 1.2 + 0.75 * i for i in range(10)]
def rank_hud(t, base):
    if t < T_RK - 0.3 or t > T_E1 + 0.2: return
    a = ease((t - T_RK + 0.3) / 0.4) * (1 - ease((t - T_E1 + 0.3) / 0.4))
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    badge(lay, t, T_RK, 'TOP 10 RÉCORDS DE LATINOAMÉRICA')
    def pn(l, ox, oy):
        dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 1100, 830, CREAM, (255, 255, 255), 4, 26)
        txt(dd, (ox + 550, oy + 34), 'UN SOLO PAÍS VENDE MÁS DE LA MITAD DEL MUNDO', font(28), (90, 90, 100), 'mm')
        for i, (key, nm, iso2, v) in enumerate(spec.RANK):
            y = oy + 66 + 75 * i; u = ease((t - RANK_T[i]) / 0.6)
            txt(dd, (ox + 40, y + 34), str(i + 1), font(34), INK, 'mm')
            if u <= 0:
                txt(dd, (ox + 120, y + 34), '?', font(40), (170, 170, 180), 'mm'); continue
            im = foto_disc(key, 30); l.alpha_composite(im, (ox + 84, int(y + 1)))
            l.alpha_composite(flag_small(iso2, 52, 39, 5), (ox + 160, int(y + 15)))
            txt(dd, (ox + 228, y + 34), nm, font(30), INK, 'lm')
            bx = ox + 620; bw = 340 * v / 75 * u
            dd.rounded_rectangle((bx, y + 18, bx + 340, y + 52), 10, fill=(225, 220, 205, 255))
            dd.rounded_rectangle((bx, y + 18, bx + max(14, bw), y + 52), 10, fill=(220, 60, 60, 255))
            txt(dd, (ox + 1080, y + 35), f'{v * u:.1f} %'.replace('.', ','), font(30), INK, 'rm')
    scaled_layer(lay, pn, (410, 205, 1510, 1035), 1.0)
    if a < 1: lay.putalpha(lay.getchannel('A').point(lambda v: int(v * a)))
    base.alpha_composite(lay)
def ending(t, base):
    if t < T_E1 - 0.3: return
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    a = ease((t - T_E1 + 0.3) / 0.5)
    txt(d, (960, 200), 'RESULTADO FINAL', font(92), YEL, 'mm', 8, (14, 18, 26))
    counts = {k: sum(1 for c in CT if c['cat'] == k) for k in CAT_ORDER}
    keys = [('Seis', 0), ('Seis', 1), ('Cinco', 0), ('tres', 0)]
    for j, k in enumerate(CAT_ORDER):
        tt = wt('e2', *keys[j]) - 0.05
        ap = back((t - tt) / 0.4)
        if ap <= 0: continue
        name, col, ex = CAT[k]
        x = 960 + (j - 1.5) * 330
        def box(l, ox, oy, name=name, col=col, k=k, ex=ex):
            dd = ImageDraw.Draw(l)
            dd.rounded_rectangle((ox, oy + 8, ox + 300, oy + 268), 26, fill=(0, 0, 0, 90))
            dd.rounded_rectangle((ox, oy, ox + 300, oy + 260), 26, fill=CREAM + (255,), outline=col + (255,), width=8)
            txt(dd, (ox + 150, oy + 105), str(counts[k]), font(130), tuple(int(v * 0.85) for v in col), 'mm', 4, (40, 30, 20))
            txt(dd, (ox + 150, oy + 200), name, font(32), INK, 'mm')
            txt(dd, (ox + 150, oy + 236), ex, font(18, 'SemiBold'), (100, 100, 110), 'mm')
        scaled_layer(lay, box, (x - 150, 330, x + 150, 590), max(0.01, ap))
    ap = back((t - L['e3']['t0']) / 0.45)
    if ap > 0:
        def cta(l, ox, oy):
            dd = ImageDraw.Draw(l)
            dd.rounded_rectangle((ox, oy + 8, ox + 1000, oy + 138), 30, fill=(0, 0, 0, 90))
            dd.rounded_rectangle((ox, oy, ox + 1000, oy + 130), 30, fill=DARK + (240,), outline=(255, 255, 255, 120), width=3)
            txt(dd, (ox + 500, oy + 48), '¿QUÉ EXPORTA TU PAÍS?', font(50), (255, 255, 255), 'mm')
            txt(dd, (ox + 500, oy + 100), 'Te leo en los comentarios', font(30, 'SemiBold'), YEL, 'mm')
        scaled_layer(lay, cta, (460, 680, 1460, 810), max(0.01, ap))
    if a < 1: lay.putalpha(lay.getchannel('A').point(lambda v: int(v * a)))
    veil = Image.new('RGBA', (W, H), (8, 16, 24, int(95 * a)))
    base.alpha_composite(veil); base.alpha_composite(lay)

# ------------------------------------------------------------------ fotograma
def cur_country(t):
    cur = None
    for c in CT:
        if t >= c['t0'] - 0.12: cur = c
    if cur and cur.get('burst'):
        for c in BURST:
            if t >= c['pill'] - 0.3: cur = c
    return cur
def frame(t):
    cam = cam_at(round(t, 4)); s = cam[2] / W
    img = map_frame(*cam).astype(np.float32)
    cur = cur_country(t)
    # países ya contados: color de su categoría
    colL = np.zeros((H, W, 3), np.uint8); mskL = np.zeros((H, W), np.uint8); edges = []; fading = []
    for c in CT:
        if t < c['t1'] - 0.35 or not on_screen(c['iso'], cam): continue
        a_cat = ease((t - c['t1'] + 0.35) / 0.45)
        Pp = poly_screen(c['iso'], cam)
        if a_cat < 0.999: fading.append((c, Pp, a_cat)); continue
        flat = [r for p_ in Pp for r in p_]
        if flat:
            cv2.fillPoly(colL, flat, CAT[c['cat']][1], lineType=cv2.LINE_8, shift=3)
            cv2.fillPoly(mskL, flat, 255, lineType=cv2.LINE_AA, shift=3); edges += flat
    if edges:
        colL = cv2.dilate(colL, np.ones((3, 3), np.uint8))
        m = mskL.astype(np.float32)[..., None] / 255 * 0.58
        img = img * (1 - m) + colL.astype(np.float32) * m
        lay = np.zeros((H, W), np.uint8); cv2.polylines(lay, edges, True, 255, 1, lineType=cv2.LINE_AA, shift=3)
        g_ = cv2.GaussianBlur(lay, (0, 0), 4).astype(np.float32)[..., None] / 255 * 0.22
        a = lay.astype(np.float32)[..., None] / 255 * 0.8
        img = img * (1 - g_) + 255 * g_; img = img * (1 - a) + 255 * a
    for c, Pp, a_cat in fading:
        M = mask_of(Pp); m = M.astype(np.float32)[..., None] / 255 * 0.58 * a_cat
        img = img * (1 - m) + np.array(CAT[c['cat']][1], np.float32) * m
        stroke(img, Pp, (255, 255, 255), 1.6, 0.85 * a_cat, 0.25 * a_cat)
    if t < T_VAMOS + 0.6:   # gancho: Latinoamérica se ilumina con "país por país"
        a = ease((t - HOOK['pais'] + 0.2) / 0.6) * (1 - ease((t - T_VAMOS + 0.1) / 0.5))
        if a > 0.01: fill_many(img, LATAM, cam, (255, 206, 40), 0.35 * a, edge=a)
        for iso, tt in (('MEX', HOOK['mx']), ('CHL', HOOK['cl']), ('BOL', HOOK['nuez'])):
            a = ease((t - tt) / 0.4) * (1 - ease((t - T_VAMOS + 0.6) / 0.4))
            if a > 0.01 and on_screen(iso, cam):
                Pp = poly_screen(iso, cam); flag_fill(img, iso, cam, a, mask_of(Pp)); stroke(img, Pp, (255, 255, 255), 2.2, a, 0.5 * a)
    # destinos de flechas: bandera al 60 %
    for a in ARROWS:
        u = ease((t - a['t'] - 0.45) / 0.35) * (1 - ease((t - a['t1']) / 0.35))
        if u > 0.01 and on_screen(a['dst'], cam) and a['dst'] not in ('MAC', 'HKG'):
            Pp = poly_screen(a['dst'], cam); flag_fill(img, a['dst'], cam, 0.6 * u, mask_of(Pp)); stroke(img, Pp, (255, 255, 255), 2.0, u, 0.4 * u)
    # especiales: países resaltados
    for lid, isos in (('spLa', ['CHL', 'ARG']), ('spBa', ['BOL'])):
        a = ease((t - L[lid]['t0']) / 0.5) * (1 - ease((t - L[lid]['t1'] - 0.4) / 0.4))
        for iso in isos:
            if a > 0.01 and on_screen(iso, cam) and not (cur and cur['iso'] == iso and t < cur['t1']):
                Pp = poly_screen(iso, cam); flag_fill(img, iso, cam, 0.8 * a, mask_of(Pp)); stroke(img, Pp, (255, 255, 255), 2.2, a, 0.5 * a)
    # ráfaga: banderas de sus países
    if BU['t0'] - 0.5 <= t <= BU['t1'] + 0.3:
        for c in BU['members']:
            if not on_screen(c['iso'], cam): continue
            a = ease((t - BU['t0'] - 0.2) / 0.4) * (1 - ease((t - c['pill'] - 0.6) / 0.4))
            if a > 0.01:
                Pp = poly_screen(c['iso'], cam); flag_fill(img, c['iso'], cam, a, mask_of(Pp)); stroke(img, Pp, (255, 255, 255), 1.8, a, 0.4 * a)
    act = None
    for c in CT:
        if c.get('burst') or t < c['t0'] - 0.25 or t > c['t1'] + 0.2 or not on_screen(c['iso'], cam): continue
        a_flag = ease((t - c['t0'] + 0.2) / 0.35) * (1 - ease((t - c['t1'] + 0.35) / 0.45))
        if a_flag > 0.01:
            Pp = poly_screen(c['iso'], cam); M = mask_of(Pp)
            flag_fill(img, c['iso'], cam, a_flag, M)
            stroke(img, Pp, (15, 18, 24), 5, 0.55 * a_flag)
            stroke(img, Pp, (255, 255, 255), 2.2, a_flag, 0.6 * a_flag)
            act = (c, a_flag, Pp)
    base = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert('RGBA')
    # pegatinas con la foto de lo que más exporta en los países ya contados
    hs = min(30, max(11, 60 / s))
    for c in CT:
        if c['t1'] > t or (act and act[0] is c) or not on_screen(c['iso'], cam, 50): continue
        if t > T_E1 - 0.3: continue
        x, y = label_scr(c['iso'], cam); u = ease((t - c['t1'] + 0.1) / 0.4)
        R = hs if u >= 1 else 60 + (hs - 60) * u
        paste_c(base, foto_disc(c['top'][0], int(R)), x, y)
    canal_scene(base, t, cam)
    # flechas
    labs = []
    for a in ARROWS:
        if a['t'] - 0.1 <= t <= a['t1'] + 0.4:
            r = draw_arrow(base, a, t, cam)
            if r: labs.append((a, r))
    if act:
        c, a, Pp = act
        x0, y0, x1, y1 = country_screen(c['iso'], cam)
        fx, fy = label_scr(c['iso'], cam)
        talk = 0.0; tk = c['talk']
        if tk and tk['t0'] <= t <= tk['t1']: talk = min(1.0, vox_env(t) * 9)
        lk = (0.6, -0.2) if (tk and tk['t0'] - 0.3 <= t <= tk['t1'] + 0.5) else (0.25 * math.sin(t * 0.9), 0.1)
        fl = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        pa = back((t - c['t0'] + 0.1) / 0.45)
        R = 20
        if tiny(c['iso'], cam):
            dfl = ImageDraw.Draw(fl)
            rr = 26 + 6 * math.sin(t * 4)
            dfl.ellipse((fx - rr, fy - rr, fx + rr, fy + rr), outline=(255, 255, 255, 255), width=4)
            bx, by = fx + 150, fy - 120
            if bx > 1450: bx = fx - 150
            if by < 200: by = fy + 120
            dfl.line((fx + (bx - fx) * 0.2, fy + (by - fy) * 0.2, bx - (bx - fx) * 0.35, by - (by - fy) * 0.35), fill=(255, 255, 255, 255), width=4)
            R0 = 62 * max(0.01, pa)
            ball = countryball(c['iso2'], max(4, int(R0)))
            fl.alpha_composite(ball, (int(bx - ball.width / 2), int(by - ball.height / 2)))
            face(fl, bx, by - R0 * 0.05, R0 * 0.36, t, talk=talk, look=lk, blink_seed=c['idx'] * 1.3)
            fx, fy, R, y0, x0, x1 = bx, by, R0 * 0.5, by - R0 - 10, bx - R0, bx + R0
        else:
            R = max(14, min(46, 0.09 * min(x1 - x0, y1 - y0)))
            face(fl, fx, fy, R * max(0.01, pa), t, talk=talk, look=lk, blink_seed=c['idx'] * 1.3)
        if a < 1: fl.putalpha(fl.getchannel('A').point(lambda v: int(v * a)))
        base.alpha_composite(fl)
        d = ImageDraw.Draw(base)
        f = font(24); nm = c['name'].upper(); tw = f.getlength(nm) + 30
        lx0 = min(max(20, (x0 + x1) / 2 - tw / 2), 1600 - tw); ly0 = max(100, y0 - 50)
        d.rounded_rectangle((lx0, ly0, lx0 + tw, ly0 + 38), 10, fill=DARK + (int(235 * a),), outline=(255, 255, 255, int(90 * a)), width=2)
        txt(d, (lx0 + tw / 2, ly0 + 19), nm, f, (255, 255, 255, int(255 * a)), 'mm')
        if tk and tk['t0'] - 0.05 <= t <= min(tk['t1'] + 0.7, c['t1'] - 0.5):
            bubble(base, words_of(tk['id']), t, (fx + R * 1.2, fy - R * 0.9))
    PLACED.clear()
    for a, (p1, fade, u) in labs: dest_label(base, a, t, cam, p1, fade)
    # foto estrella: al lado contrario del país
    for s_ in STARS:
        if s_['t'] - 0.1 <= t <= s_['t1'] + 0.4:
            side = -1
            if cur:
                cx_ = label_scr(cur['iso'], cam)[0]; side = 1 if cx_ < 760 else -1
            if any(b['t0'] - 0.2 <= t <= b['t1'] for b in SPEC_BARS): side = -1
            star_card(base, s_, t, side, low=bool(labs))
    for b in SPEC_BARS:
        if b['t0'] - 0.3 <= t <= b['t1'] + 0.4: bars_panel(base, b, t)
    for ch in SPEC_CHIPS:
        ap = back((t - ch['t']) / 0.35) * (1 - ease((t - ch['t1']) / 0.3))
        if ap > 0.01:
            def cp(l, ox, oy, s_=ch['text']):
                dd = ImageDraw.Draw(l); dd.rounded_rectangle((ox, oy, ox + 640, oy + 64), 20, fill=YEL + (255,), outline=(30, 30, 36, 255), width=4)
                txt(dd, (ox + 320, oy + 32), s_, font(34), INK, 'mm')
            scaled_layer(base, cp, (1240, 640, 1880, 704), max(0.01, ap))
    for bd in BADGES:
        if bd['t0'] - 0.4 <= t <= bd['t1'] + 0.4:
            a = 1 - ease((t - bd['t1']) / 0.35)
            lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); badge(lay, t, bd['t0'], bd['text'])
            if a < 1: lay.putalpha(lay.getchannel('A').point(lambda v: int(v * a)))
            base.alpha_composite(lay)
    hud(t, base, cam, cur)
    burst_hud(t, base, cam)
    rank_hud(t, base)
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
        if len(ims) == 1: Image.fromarray(ims[0]).save(sys.argv[2].replace('.jpg', '_full.jpg'), quality=92)
    else:
        out, a0, a1 = sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
        f0, f1 = int(a0 * FPS), int(a1 * FPS)
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-crf', '10', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
        import time; t0 = time.time()
        for fr in range(f0, f1):
            p.stdin.write(frame(fr / FPS).tobytes())
            if (fr - f0) % 300 == 0: print(fr, f'{(time.time() - t0) / max(1, fr - f0 + 1):.3f} s/f', flush=True)
        p.stdin.close(); p.wait()
