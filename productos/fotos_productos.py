# cand: baja candidatas (foto de Wikipedia + búsquedas en Commons) de cada animal.
# cut:  recorta el fondo de las elegidas (elegidas.json: clave -> nombre de archivo de Commons) con rembg.
import json, sys, urllib.request, urllib.error, urllib.parse, os, re, time
UA = {'User-Agent': 'que-render-fotos/1.0 (github actions)'}
T0 = time.time()
def get(url):
    print(f'{time.time()-T0:6.1f}s GET', url[:150], flush=True)
    for k in range(6):
        try: return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90).read()
        except urllib.error.HTTPError as e:
            print('  HTTP', e.code, e.headers.get('retry-after'), flush=True)
            if e.code not in (429, 503) or k == 5: raise
            time.sleep(int(e.headers.get('retry-after') or 10) + 2)
def api(host, **p):
    p.update(format='json'); return json.loads(get(f'https://{host}/w/api.php?' + urllib.parse.urlencode(p)))
def info(fn, w):
    pg = list(api('commons.wikimedia.org', action='query', titles='File:' + fn, prop='imageinfo', iiprop='url|extmetadata|size', iiurlwidth=w)['query']['pages'].values())[0]
    ii = pg['imageinfo'][0]; em = ii.get('extmetadata', {})
    clean = lambda k: re.sub('<[^>]+>', '', em.get(k, {}).get('value', '')).strip()
    return ii, dict(file=fn, author=clean('Artist')[:120], license=clean('LicenseShortName'), url=ii['descriptionurl'], w=ii.get('width'), h=ii.get('height'))
OUT = '/tmp/res'; os.makedirs(OUT, exist_ok=True)
mode = sys.argv[1]
meta = {}
if mode in ('cand', 'toro'):
    L = json.load(open(os.environ.get('LISTA', 'productos/lista.json')))
    SH, NS = int(os.environ.get('SHARD', '0')), int(os.environ.get('NSHARD', '1'))
    L = {k: v for j, (k, v) in enumerate(L.items()) if j % NS == SH}
    for key, (title, q) in L.items():
        files = []
        try:
            pg = list(api('en.wikipedia.org', action='query', titles=title, prop='pageimages', piprop='name', redirects=1)['query']['pages'].values())[0]
            if pg.get('pageimage'): files.append(pg['pageimage'])
        except Exception as e: print('ERR wiki', key, e)
        qs = q if isinstance(q, list) else [f'{q} incategory:Featured_pictures_on_Wikimedia_Commons', f'{q} incategory:Quality_images', f'{q} filetype:bitmap']
        for qq in qs:
            try:
                r = api('commons.wikimedia.org', action='query', list='search', srsearch=qq, srnamespace=6, srlimit=4)
                for s in r['query']['search']:
                    fn = s['title'][5:]
                    if fn.lower().endswith(('.jpg', '.jpeg', '.png')) and fn not in files: files.append(fn)
            except Exception as e: print('ERR search', key, e)
            time.sleep(1)
        n = 0
        for fn in files[:int(os.environ.get('MAXC', '6'))]:
            try:
                ii, m = info(fn, 500)
                ext = os.path.splitext(ii['thumburl'].split('?')[0])[1].lower() or '.jpg'
                name = f'{key}_{n}{ext}'
                open(f'{OUT}/{name}', 'wb').write(get(ii['thumburl'])); meta[name] = m; n += 1
                print('OK', name, fn, m['license']); time.sleep(0.5)
            except Exception as e: print('ERR', key, fn, e)
else:
    from rembg import remove, new_session
    from PIL import Image
    import io
    sess = new_session(os.environ.get('MODEL', 'birefnet-general'))
    E = json.load(open('productos/elegidas.json'))
    SH, NS = int(os.environ.get('SHARD', '0')), int(os.environ.get('NSHARD', '1'))
    E = {k: v for j, (k, v) in enumerate(E.items()) if j % NS == SH}
    for key, fn in E.items():
        try:
            ii, m = info(fn, 1280)
            src = Image.open(io.BytesIO(get(ii['thumburl']))).convert('RGB')
            src.save(f'{OUT}/{key}_orig.jpg', quality=95)
            cut = remove(src, session=sess)
            cut.save(f'{OUT}/{key}.png'); meta[key] = m; print('OK', key, fn, cut.size)
            time.sleep(1)
        except Exception as e: print('ERR', key, fn, e)
json.dump(meta, open(f'{OUT}/meta_{os.environ.get("SHARD", "0")}.json', 'w'), ensure_ascii=False, indent=1)
