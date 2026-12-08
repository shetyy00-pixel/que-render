# Baja el póster (imagen principal) de cada película desde Wikipedia.
import re, json, urllib.request, urllib.error, urllib.parse, os, time
UA = {'User-Agent': 'que-render-pelis/1.0 (github actions)'}
def get(url):
    for k in range(6):
        try: return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read()
        except urllib.error.HTTPError as e:
            if e.code != 429 or k == 5: raise
            time.sleep(10 * (k + 1))
lista = json.load(open('pelis/lista.json'))
os.makedirs('/tmp/pelis', exist_ok=True); meta = {}
for key, (wiki, title) in lista.items():
    try:
        api = f'https://{wiki}.wikipedia.org/w/api.php?'
        q = urllib.parse.urlencode({'action': 'parse', 'format': 'json', 'page': title, 'prop': 'wikitext', 'section': 0, 'redirects': 1})
        wt = json.loads(get(api + q))['parse']['wikitext']['*']
        m = re.search(r'\|\s*(?:image|immagine|imagem|Bild|poster)\s*=\s*(?:\[\[)?(?:File:|Image:|Archivo:|Ficheiro:)?([^|\]\n<]+)', wt)
        fn = m.group(1).strip() if m else None
        print('INFOBOX', key, fn)
        if not fn: print('SIN IMAGEN', key, title); continue
        q = urllib.parse.urlencode({'action': 'query', 'format': 'json', 'titles': 'File:' + fn, 'prop': 'imageinfo', 'iiprop': 'url|size', 'iiurlwidth': 900})
        ii = list(json.loads(get(api + q))['query']['pages'].values())[0]['imageinfo'][0]
        u = ii.get('thumburl') or ii['url']
        ext = os.path.splitext(u.split('?')[0])[1].lower() or '.jpg'
        open(f'/tmp/pelis/{key}{ext}', 'wb').write(get(u))
        meta[key] = dict(wiki=wiki, title=title, file=fn, url=u); print('OK', key, fn)
        time.sleep(1.5)
    except Exception as e: print('ERROR', key, title, e)
json.dump(meta, open('/tmp/pelis/meta.json', 'w'), ensure_ascii=False, indent=1)
