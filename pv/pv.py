# Plan B: visitas de Wikipedia (dic 2025 - nov 2026) en el idioma principal de cada país, para cada candidato.
import json, urllib.request, urllib.parse, time
UA = {'User-Agent': 'que-render-pv/1.0 (https://github.com/shetyy00-pixel/que-render)'}
def get(u):
    for k in range(5):
        try: return json.loads(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60).read())
        except Exception as e:
            if k == 4: raise
            time.sleep(5 * (k + 1))
CAND = ['Cristiano Ronaldo', 'Lionel Messi', 'Lamine Yamal', 'Kylian Mbappé', 'Erling Haaland', 'Neymar', 'Mohamed Salah', 'Vinícius Júnior', 'Harry Kane']
LANG = json.load(open('pv/lang.json'))       # ISO2 -> idioma
loc = json.load(open('trends/local.json'))
LL = {}
def title_in(name, lang):
    if lang == 'en': return name
    if name not in LL:
        try:
            q = urllib.parse.urlencode({'action': 'query', 'format': 'json', 'titles': name, 'prop': 'langlinks', 'lllimit': 'max', 'redirects': 1})
            pg = list(get('https://en.wikipedia.org/w/api.php?' + q)['query']['pages'].values())[0]
            LL[name] = {l['lang']: l['*'] for l in pg.get('langlinks', [])}
        except Exception as e: print('LL error', name, e, flush=True); LL[name] = {}
        time.sleep(1)
    return LL[name].get(lang)
def views(lang, t):
    u = f"https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/{lang}.wikipedia/all-access/user/{urllib.parse.quote(t.replace(' ', '_'), safe='')}/monthly/2025120100/2026113000"
    try: return sum(i['views'] for i in get(u)['items'])
    except Exception as e: return None
out = {}
for iso2, lang in LANG.items():
    cs = CAND + ([loc[iso2]] if iso2 in loc else [])
    r = {}
    for c in cs:
        t = title_in(c, lang)
        r[c] = views(lang, t) if t else None
        time.sleep(0.3)
    out[iso2] = {'lang': lang, 'views': r}
    best = max((v or 0, k) for k, v in r.items()); print(iso2, lang, best[1], best[0], flush=True)
json.dump(out, open('/tmp/pv.json', 'w'), ensure_ascii=False, indent=1)
