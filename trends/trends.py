"""Futbolista más buscado por país en Google Trends (dic 2025 - nov 2026). Salida: trends/out_<k>.json"""
import json, sys, time, random
from pytrends.request import TrendReq
K, N = int(sys.argv[1]), int(sys.argv[2])
GEOS = json.load(open('trends/geos.json'))[K::N]
A = ['Cristiano Ronaldo', 'Lionel Messi', 'Lamine Yamal', 'Kylian Mbappé', 'Erling Haaland']
B = ['Neymar', 'Mohamed Salah', 'Vinícius Júnior', 'Harry Kane']
LOCAL = json.load(open('trends/local.json'))
TF = '2025-12-01 2026-11-30'
pt = TrendReq(hl='es-ES', tz=0, timeout=(10, 30), retries=3, backoff_factor=2)
mids = {}
def mid(name):
    if name in mids: return mids[name]
    for i in range(5):
        try:
            sug = pt.suggestions(name); break
        except Exception as e: print('sug err', name, e, flush=True); time.sleep(20 + 20 * i)
    else: sug = []
    m = next((s['mid'] for s in sug if any(k in s.get('type', '').lower() for k in ('foot', 'fútbol', 'futbol', 'soccer'))), None)
    mids[name] = m or name; print('mid', name, mids[name], flush=True); return mids[name]
def comp(names, geo):
    kw = [mid(n) for n in names]
    for i in range(6):
        try:
            pt.build_payload(kw, timeframe=TF, geo=geo); df = pt.interest_over_time()
            if df is None or df.empty: return {n: 0 for n in names}
            return {n: float(df[k].sum()) for n, k in zip(names, kw)}
        except Exception as e:
            print('err', geo, e, flush=True); time.sleep(30 + 30 * i + random.random() * 10)
    return None
out = {}
for g in GEOS:
    a = comp(A, g); time.sleep(8)
    if not a: out[g] = None; continue
    wa = max(a, key=a.get)
    bn = [wa] + B + ([LOCAL[g]] if g in LOCAL and LOCAL[g] not in B + A else [])
    bn = bn[:5]
    b = comp(bn, g); time.sleep(8)
    out[g] = {'A': a, 'B': b}
    print(g, a, b, flush=True)
    json.dump(out, open(f'trends/out_{K}.json', 'w'), ensure_ascii=False, indent=1)
json.dump(out, open(f'trends/out_{K}.json', 'w'), ensure_ascii=False, indent=1)
