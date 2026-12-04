# Baja la foto principal de Wikipedia (Wikimedia Commons) de cada futbolista, con autor y licencia.
import json, sys, urllib.request, urllib.error, urllib.parse, os, re
UA = {'User-Agent': 'que-render-fotos/1.0 (github actions)'}
import time
def get(url):
    for k in range(6):
        try: return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read()
        except urllib.error.HTTPError as e:
            if e.code != 429 or k == 5: raise
            time.sleep(10 * (k + 1))
names = json.load(open('fotos/lista.json'))
os.makedirs('/tmp/fotos', exist_ok=True); meta = {}
for code, title in names.items():
    try:
        q = urllib.parse.urlencode({'action': 'query', 'format': 'json', 'titles': title, 'prop': 'pageimages', 'piprop': 'name', 'redirects': 1})
        pg = list(json.loads(get('https://en.wikipedia.org/w/api.php?' + q))['query']['pages'].values())[0]
        fn = pg.get('pageimage')
        if not fn: print('SIN FOTO', code, title); continue
        q = urllib.parse.urlencode({'action': 'query', 'format': 'json', 'titles': 'File:' + fn, 'prop': 'imageinfo', 'iiprop': 'url|extmetadata', 'iiurlwidth': 960})
        ii = list(json.loads(get('https://commons.wikimedia.org/w/api.php?' + q))['query']['pages'].values())[0]['imageinfo'][0]
        em = ii.get('extmetadata', {}); clean = lambda k: re.sub('<[^>]+>', '', em.get(k, {}).get('value', '')).strip()
        ext = os.path.splitext(ii['thumburl'].split('?')[0])[1].lower() or '.jpg'
        open(f'/tmp/fotos/{code}{ext}', 'wb').write(get(ii['thumburl']))
        meta[code] = dict(title=title, file=fn, ext=ext, author=clean('Artist'), license=clean('LicenseShortName'), url=ii['descriptionurl'])
        time.sleep(3); print('OK', code, fn, meta[code]['license'])
    except Exception as e: print('ERROR', code, title, e)
json.dump(meta, open('/tmp/fotos/meta.json', 'w'), ensure_ascii=False, indent=1)
