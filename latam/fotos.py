# Candidatas de Wikimedia Commons por búsqueda (hasta 4 por clave), con autor y licencia. Salida /tmp/fotos
import json, urllib.request, urllib.parse, os, re, time
UA = {'User-Agent': 'que-render-fotos/1.0 (github actions)'}
def get(url):
    for k in range(6):
        try: return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=25).read()
        except Exception as e:
            if k == 5: raise
            time.sleep(int(getattr(e, 'headers', None) and e.headers.get('Retry-After') or 3) + 2 * k)
Q = json.load(open('latam/fotos.json')); os.makedirs('/tmp/fotos', exist_ok=True); meta = {}
for key, q in Q.items():
    p = urllib.parse.urlencode({'action':'query','format':'json','generator':'search','gsrsearch':'filetype:bitmap '+q,'gsrnamespace':6,'gsrlimit':4,'prop':'imageinfo','iiprop':'url|extmetadata|mime','iiurlwidth':960})
    try: pages = json.loads(get('https://commons.wikimedia.org/w/api.php?'+p)).get('query',{}).get('pages',{})
    except Exception as e: print('ERR', key, e); continue
    for pg in sorted(pages.values(), key=lambda x: x.get('index', 0)):
        ii = pg['imageinfo'][0]; em = ii.get('extmetadata', {}); cl = lambda k: re.sub('<[^>]+>','',em.get(k,{}).get('value','')).strip()
        n = f"{key}_{pg.get('index',0)}"
        try: open(f'/tmp/fotos/{n}.jpg','wb').write(get(ii['thumburl']))
        except Exception as e: print('ERR', n, e); continue
        meta[n] = dict(file=pg['title'], author=cl('Artist')[:120], license=cl('LicenseShortName'), url=ii['descriptionurl']); print('OK', n, pg['title'], flush=True)
        time.sleep(.7)
json.dump(meta, open('/tmp/fotos/meta.json','w'), ensure_ascii=False, indent=1)
