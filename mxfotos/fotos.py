# Candidatas de Wikimedia Commons por búsqueda (4 por clave) + recorte con rembg. Salida /tmp/fotos
import json, urllib.request, urllib.parse, os, re, time
UA = {'User-Agent': 'que-render-fotos/1.0 (github actions)'}
def get(url):
    for k in range(6):
        try: return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=25).read()
        except Exception as e:
            if k == 2: raise
            time.sleep(3)
Q = json.load(open('mxfotos/fotos.json')); os.makedirs('/tmp/fotos/raw', exist_ok=True); meta = {}
for key, q in Q.items():
    p = urllib.parse.urlencode({'action':'query','format':'json','generator':'search','gsrsearch':'filetype:bitmap '+q,'gsrnamespace':6,'gsrlimit':5,'prop':'imageinfo','iiprop':'url|extmetadata','iiurlwidth':1000})
    try: pages = json.loads(get('https://commons.wikimedia.org/w/api.php?'+p)).get('query',{}).get('pages',{})
    except Exception as e: print('ERR', key, e); continue
    for pg in sorted(pages.values(), key=lambda x: x.get('index', 0)):
        ii = pg['imageinfo'][0]; em = ii.get('extmetadata', {}); cl = lambda k: re.sub('<[^>]+>','',em.get(k,{}).get('value','')).strip()
        n = f"{key}_{pg.get('index',0)}"
        try: open(f'/tmp/fotos/raw/{n}.jpg','wb').write(get(ii['thumburl']))
        except Exception as e: print('ERR', n, e); continue
        meta[n] = dict(file=pg['title'], author=cl('Artist')[:120], license=cl('LicenseShortName'), url=ii['descriptionurl']); print('OK', n, pg['title'], flush=True)
        time.sleep(1)
json.dump(meta, open('/tmp/fotos/meta.json','w'), ensure_ascii=False, indent=1)
from rembg import remove, new_session
from PIL import Image
s = new_session('isnet-general-use'); os.makedirs('/tmp/fotos/cut', exist_ok=True)
for f in sorted(os.listdir('/tmp/fotos/raw')):
    try:
        im = Image.open('/tmp/fotos/raw/'+f).convert('RGB'); out = remove(im, session=s)
        bb = out.getbbox(); out = out.crop(bb) if bb else out
        out.save('/tmp/fotos/cut/'+f[:-4]+'.png')
    except Exception as e: print('ERRCUT', f, e)
