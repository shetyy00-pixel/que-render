# Visitas de Wikipedia DESDE cada país (top-per-country de Wikimedia), dic 2025 - nov 2026, para los futbolistas candidatos.
import json, urllib.request, urllib.parse, time
UA = {'User-Agent': 'que-render-pv/1.0 (https://github.com/shetyy00-pixel/que-render)'}
def get(u):
    for k in range(4):
        try: return json.loads(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60).read())
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            time.sleep(5 * (k + 1))
        except Exception: time.sleep(5 * (k + 1))
    return None
CAND = json.load(open('fotos/lista.json'))       # código -> título en inglés
# títulos en todos los idiomas
T = {}
for code, name in CAND.items():
    q = urllib.parse.urlencode({'action': 'query', 'format': 'json', 'titles': name, 'prop': 'langlinks', 'lllimit': 'max', 'redirects': 1})
    r = get('https://en.wikipedia.org/w/api.php?' + q)
    pg = list(r['query']['pages'].values())[0] if r else {}
    T[('en.wikipedia', pg.get('title', name).replace(' ', '_'))] = code
    for l in pg.get('langlinks', []): T[(l['lang'] + '.wikipedia', l['*'].replace(' ', '_'))] = code
    time.sleep(0.5)
print('títulos', len(T), flush=True)
GEOS = json.load(open('trends/geos.json'))
MONTHS = [(2025, 12)] + [(2026, m) for m in range(1, 12)]
out = {}
for g in GEOS:
    tot = {}; seen = 0
    for y, m in MONTHS:
        r = get(f'https://wikimedia.org/api/rest_v1/metrics/pageviews/top-per-country/{g}/all-access/{y}/{m:02d}/all-days')
        time.sleep(0.15)
        if not r: continue
        seen += 1
        for a in r['items'][0]['articles']:
            c = T.get((a['project'], a['article']))
            if c: tot[c] = tot.get(c, 0) + (a.get('views_ceil') or a.get('views') or 0)
    out[g] = {'months': seen, 'views': dict(sorted(tot.items(), key=lambda x: -x[1]))}
    print(g, seen, list(out[g]['views'].items())[:4], flush=True)
json.dump(out, open('/tmp/pc.json', 'w'), ensure_ascii=False, indent=1)
