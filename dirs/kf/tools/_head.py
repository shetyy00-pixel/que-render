"""¿Qué Tiene? — vídeo largo "El mundo si cada país midiera según sus KFC" (motor de fb con países que crecen, encogen o desaparecen).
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
P = '/home/claude/kf/'
D = '/home/claude/qt/data/'
G = pickle.load(open(D + 'geo.pkl', 'rb'))
TL = json.load(open(P + 'out/timeline.json'))
S = json.load(open(P + 'data/script.json'))
MD = D if os.path.exists(D + 'map.npy') else '/home/claude/qtmap/'
LV = {k: np.load(MD + ('map.npy' if k == 1 else f'map_{k}.npy'), mmap_mode='r') for k in (1, 2, 4, 8, 16)}
FONT = D + 'Fredoka.ttf'
OCEAN = (12, 47, 66)
GREY = (128, 134, 146)
NCO = 197
CAT = [('CRECE', (46, 170, 90), 'Más KFC que tamaño'), ('ENCOGE', (40, 120, 225), 'Menos KFC que tamaño'), ('DESAPARECE', (225, 60, 60), 'Ni un solo KFC')]
KRED = (200, 16, 46)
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
def linfac(f): return 0.0 if f <= 0 else min(CAP, math.sqrt(f))

ITEMS, CT, BU, GR, SPS = [], [], [], [], []
for it in S['items']:
    if it['kind'] == 'c':
        lid = it['id']; tnum = after_colon(lid)
        tper = find(lid, 'cada', after=tnum, fail=True) if it['perkey'] else (tnum + 0.9 if it['n'] else None)
        tsize = find(lid, it['sizekey'], after=tnum) if it['sizekey'] else (L[lid]['t1'] - 0.2)
        if it['iso'] == 'SGP': tsize = None
        tfact = find(lid, it['fact'], after=tnum, fail=True) if it.get('fact') else None
        c = dict(it, t0=L[lid]['t0'], tnum=tnum, tper=tper, tsize=tsize, tfact=tfact, talk=L.get('c_' + it['iso']), iso2=G[it['iso']]['iso2'], kind_='c', L=(5.0 if it['iso'] == 'SGP' else linfac(it['fac'])))
        CT.append(c); ITEMS.append(c)
    elif it['kind'] == 'b':
        lid = it['id']; b = dict(it, t0=L[lid]['t0'], kind_='b'); after = L[lid]['t0']
        for m in it['mem']:
            tn = find(lid, m['key'], after=after); pill = word_after(lid, tn, 2 if m['iso'] in ('LKA', 'CIV', 'DOM', 'KNA', 'SLV', 'MKD') else 1)
            if m['iso'] == 'MKD': pill = word_after(lid, tn, 3)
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
    if sp['type'] == 'sgp':
        SGP_T = find(sp['id'], 'crece')
        for c in CT:
            if c['iso'] == 'SGP': c['tsize'] = SGP_T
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
        if c['talk']: c['t1'] = max(c['t1'], c['talk']['t1'] + 0.4)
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
T_CHN = wt('h2', 'china'); T_RUS = wt('h2', 'rusia'); T_DES = wt('h2', 'desaparec'); T_DIM = wt('h3', 'diminuto'); T_483 = wt('h3', 'quinientas')
T_PP = wt('h4', 'pais'); T_LEG = [wt('h4', 'crece'), wt('h4', 'encoge'), wt('h4', 'desaparece')]
ENV = np.load(P + 'out/vox_env.npy')   # RMS de la voz cada 10 ms
def vox_env(t):
    i = int(t * 100); return float(ENV[i]) if 0 <= i < len(ENV) else 0.0
# ------------------------------------------------------------------ utilidades
