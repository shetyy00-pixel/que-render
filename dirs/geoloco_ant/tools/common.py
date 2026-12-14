import os, pickle, json, numpy as np
ROOT = '/home/claude/geoloco_ant'
W, H, FPS = 1920, 1080, 60
ANT_AREA = 14_200_000.0
HEX_AREA = 5_000.0
NCELLS = int(round(ANT_AREA / HEX_AREA))  # 2840
S_MAIN = 6.4          # km por píxel en las rondas normales
S_GIANT = 10.0        # ronda de los gigantes
HOST_SCREEN = (1190, 560)
SQ3 = np.sqrt(3.0)

_geo = None
def geo():
    global _geo
    if _geo is None:
        _geo = pickle.load(open(f'{ROOT}/data/geo.pkl', 'rb'))
        from shapely import affinity
        ant = _geo['ant']
        f = np.sqrt(ANT_AREA / ant.area)          # la forma de Natural Earth se escala al área oficial
        _geo['ant_scale'] = f
        _geo['ant_s'] = affinity.scale(ant, f, f, origin=(0, 0))
    return _geo

def cells():
    """Celdas hexagonales (flat-top) dentro de la Antártida, ordenadas de oeste a este."""
    fn = f'{ROOT}/data/cells.npz'
    if os.path.exists(fn):
        z = np.load(fn); return dict(z)
    from shapely import prepared
    from shapely.geometry import Point
    G = geo(); poly = G['ant_s']; pp = prepared.prep(poly)
    def build(rh):
        minx, miny, maxx, maxy = poly.bounds
        qs = np.arange(int(minx / (1.5 * rh)) - 2, int(maxx / (1.5 * rh)) + 3)
        out = []
        for q in qs:
            x = 1.5 * rh * q
            r0 = int((miny - x * 0) / (SQ3 * rh)) - 3
            for rr in range(int(miny / (SQ3 * rh)) - 3 - abs(q), int(maxy / (SQ3 * rh)) + 4 + abs(q)):
                # axial -> cartesiano (flat-top): x = 1.5 q, y = sqrt3 (r + q/2)
                y = SQ3 * rh * (rr + q / 2)
                if y < miny - rh or y > maxy + rh: continue
                if pp.contains(Point(x, y)): out.append((q, rr, x, y))
        return np.array(out)
    rh = np.sqrt(2 * HEX_AREA / (3 * SQ3))
    lo, hi = rh * 0.9, rh * 1.1
    for _ in range(40):
        c = build(rh)
        if len(c) == NCELLS: break
        if len(c) > NCELLS: lo = rh
        else: hi = rh
        rh = (lo + hi) / 2
    c = build(rh)
    print('celdas', len(c), 'radio km', rh, 'objetivo', NCELLS)
    # ajustar a NCELLS exactas quitando/añadiendo por el borde (no debería hacer falta casi)
    if len(c) > NCELLS:
        d = np.array([poly.exterior.distance(Point(x, y)) for _, _, x, y in c])
        c = c[np.sort(np.argsort(-d)[:NCELLS])]
    # orden de llenado: columnas de oeste a este, de arriba abajo, en zigzag
    q = c[:, 0].astype(int); y = c[:, 3]
    key = np.lexsort((np.where(q % 2 == 0, -y, y), q))
    c = c[key]
    z = dict(q=c[:, 0].astype(np.int32), r=c[:, 1].astype(np.int32), x=c[:, 2], y=c[:, 3], rh=np.float64(rh))
    np.savez(fn, **z)
    return z

LANG = 'en'
def fmt_int(n):
    s = f'{int(round(n)):,}'
    return s if LANG == 'en' else s.replace(',', '.')
def fmt_dec(x, d=1):
    s = f'{x:,.{d}f}'
    return s if LANG == 'en' else s.replace(',', 'X').replace('.', ',').replace('X', '.')

def ease_io(x):
    x = min(1, max(0, x)); return 4*x*x*x if x < .5 else 1 - (-2*x + 2)**3 / 2
def ease_out(x):
    x = min(1, max(0, x)); return 1 - (1 - x)**3
def ease_in(x):
    x = min(1, max(0, x)); return x*x*x
def ease_back(x, s=1.70158):
    x = min(1, max(0, x)); x -= 1; return x*x*((s+1)*x + s) + 1
