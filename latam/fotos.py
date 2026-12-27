# Candidatas de Wikimedia Commons por búsqueda (hasta 4 por clave), con autor y licencia. Salida /tmp/fotos
import json, urllib.request, urllib.parse, os, re, time
UA = {'User-Agent': 'que-render-fotos/1.0 (github actions)'}
def get(url):
    for k in range(14):
        try: return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=25).read()
        except Exception as e:
            if k == 13: raise
            time.sleep(int(getattr(e, 'headers', None) and e.headers.get('Retry-After') or 3) + 20 + 4 * k)
Q = json.load(open('latam/fotos.json')); os.makedirs('/tmp/fotos', exist_ok=True); meta = json.load(open('fotos_raw/meta.json')) if os.path.exists('fotos_raw/meta.json') else {}
for key, q in Q.items():
    if key + '_1' in meta: continue
    p = urllib.parse.urlencode({'action':'query','format':'json','generator':'search','gsrsearch':'filetype:bitmap '+q,'gsrnamespace':6,'gsrlimit':2,'prop':'imageinfo','iiprop':'url|extmetadata|mime','iiurlwidth':960})
    try:
        raw = json.loads(get('https://commons.wikimedia.org/w/api.php?'+p)); pages = raw.get('query',{}).get('pages',{})
        if not pages: print('SIN RESULTADO', key, str(raw)[:400], flush=True); time.sleep(20)
    except Exception as e: print('ERR', key, e); continue
    for pg in sorted(pages.values(), key=lambda x: x.get('index', 0)):
        ii = pg['imageinfo'][0]; em = ii.get('extmetadata', {}); cl = lambda k: re.sub('<[^>]+>','',em.get(k,{}).get('value','')).strip()
        n = f"{key}_{pg.get('index',0)}"
        try: open(f'/tmp/fotos/{n}.jpg','wb').write(get(ii['thumburl']))
        except Exception as e: print('ERR', n, e); continue
        meta[n] = dict(file=pg['title'], author=cl('Artist')[:120], license=cl('LicenseShortName'), url=ii['descriptionurl']); print('OK', n, pg['title'], flush=True)
        time.sleep(25)
json.dump(meta, open('/tmp/fotos/meta.json','w'), ensure_ascii=False, indent=1)
