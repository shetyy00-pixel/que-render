"""Construye data/script.json del vídeo KFC a partir de guion.py + data/kfc.json."""
import json, sys, unicodedata
sys.path.insert(0, '/home/claude/kf/tools'); sys.path.insert(0, '/home/claude/qt/tools')
from guion import G as LINES
from num_es import say as say_num
from countries_all import REGIONS
K = {x['a3']: x for x in json.load(open('/home/claude/kf/data/kfc.json'))}
K['VAT']['reg'] = 'EUROPA'
NAME = {a: n for _, l in REGIONS for a, n, _ in l}
def un(s): return ''.join(ch for ch in unicodedata.normalize('NFD', s.lower()) if unicodedata.category(ch) != 'Mn').strip('¿?¡!.,:;…"()')
def cat(a): return {'crece': 0, 'encoge': 1, 'desaparece': 2}[K[a]['cat']]
REG = {'EUROPA': 'EUROPA', 'ASIA': 'ASIA', 'NORTEAMÉRICA Y CENTROAMÉRICA': 'NORTEAMÉRICA', 'EL CARIBE': 'EL CARIBE', 'SUDAMÉRICA': 'SUDAMÉRICA', 'OCEANÍA': 'OCEANÍA', 'ÁFRICA': 'ÁFRICA'}
# ráfagas: id -> (título, [(a3, palabra clave)])
BURST = {
 'r_NOR': ('RÁFAGA DEL NORTE', [('IRL', 'irlanda'), ('ISL', 'islandia'), ('SWE', 'suecia'), ('FIN', 'finlandia')]),
 'r_BNL': ('ALPES Y BENELUX', [('BEL', 'belgica'), ('LUX', 'luxemburgo'), ('CHE', 'suiza'), ('AUT', 'austria')]),
 'r_BAL': ('CENTRO Y BALCANES', [('SVK', 'eslovaquia'), ('SVN', 'eslovenia'), ('HRV', 'croacia'), ('SRB', 'serbia'), ('KOS', 'kosovo'), ('MKD', 'macedonia'), ('ALB', 'albania'), ('BGR', 'bulgaria'), ('BIH', 'bosnia'), ('GRC', 'grecia')]),
 'r_BAT': ('RÁFAGA DEL ESTE', [('LTU', 'lituania'), ('LVA', 'letonia'), ('EST', 'estonia'), ('MDA', 'moldavia'), ('BLR', 'bielorrusia')]),
 'r_CAU': ('EL CÁUCASO', [('GEO', 'georgia'), ('ARM', 'armenia'), ('AZE', 'azerbaiyan')]),
 'r_CAS': ('ASIA CENTRAL', [('KAZ', 'kazajistan'), ('UZB', 'uzbekistan'), ('KGZ', 'kirguistan'), ('TJK', 'tayikistan'), ('TKM', 'turkmenistan'), ('AFG', 'afganistan')]),
 'r_ORI': ('ORIENTE PRÓXIMO', [('IRQ', 'irak'), ('SYR', 'siria'), ('LBN', 'libano'), ('ISR', 'israel'), ('PSX', 'palestina'), ('JOR', 'jordania')]),
 'r_GOL': ('EL GOLFO', [('KWT', 'kuwait'), ('QAT', 'catar'), ('ARE', 'emiratos'), ('OMN', 'oman'), ('YEM', 'yemen')]),
 'r_SAS': ('SUR DE ASIA', [('PAK', 'pakistan'), ('NPL', 'nepal'), ('BGD', 'banglades'), ('LKA', 'sri'), ('MDV', 'maldivas'), ('BTN', 'butan')]),
 'r_IND': ('INDOCHINA', [('MMR', 'birmania'), ('KHM', 'camboya'), ('VNM', 'vietnam'), ('LAO', 'laos')]),
 'r_ISL': ('LAS ISLAS', [('BRN', 'brunei'), ('PHL', 'filipinas'), ('IDN', 'indonesia')]),
 'r_CAM': ('CENTROAMÉRICA', [('GTM', 'guatemala'), ('BLZ', 'belice'), ('SLV', 'salvador'), ('HND', 'honduras'), ('NIC', 'nicaragua')]),
 'r_ESP2': ('LA ESPAÑOLA', [('HTI', 'haiti'), ('DOM', 'republica')]),
 'r_ANT': ('LAS ANTILLAS', [('BHS', 'bahamas'), ('KNA', 'cristobal'), ('ATG', 'antigua'), ('DMA', 'dominica'), ('LCA', 'lucia'), ('VCT', 'vicente'), ('GRD', 'granada')]),
 'r_NSA': ('NORTE DE SUDAMÉRICA', [('VEN', 'venezuela'), ('GUY', 'guyana'), ('SUR', 'surinam')]),
 'r_SUR': ('EL CORAZÓN DEL SUR', [('BOL', 'bolivia'), ('PRY', 'paraguay'), ('URY', 'uruguay')]),
 'r_NAF': ('NORTE DE ÁFRICA', [('TUN', 'tunez'), ('DZA', 'argelia'), ('MAR', 'marruecos'), ('LBY', 'libia')]),
 'r_ESA': ('ÁFRICA DEL ESTE', [('SDN', 'sudan'), ('KEN', 'kenia'), ('UGA', 'uganda'), ('TZA', 'tanzania'), ('RWA', 'ruanda')]),
 'r_WAF': ('ÁFRICA DEL OESTE', [('GHA', 'ghana'), ('CIV', 'costa'), ('SEN', 'senegal'), ('GAB', 'gabon')]),
 'r_SAF': ('ÁFRICA AUSTRAL', [('AGO', 'angola'), ('ZMB', 'zambia'), ('MWI', 'malaui'), ('MOZ', 'mozambique'), ('ZWE', 'zimbabue'), ('BWA', 'botsuana'), ('NAM', 'namibia'), ('MDG', 'madagascar')]),
 'r_ENC': ('SUS VECINOS', [('LSO', 'lesoto'), ('SWZ', 'esuatini')]),
}
GROUP = {
 'g_EUR': [('AND', 'andorra'), ('MCO', 'monaco'), ('LIE', 'liechtenstein'), ('SMR', 'san'), ('MNE', 'montenegro'), ('VAT', 'vaticano')],
 'g_ASI': [('TLS', 'timor')],
 'g_OCE': [('PNG', 'papua'), ('SLB', 'salomon'), ('VUT', 'vanuatu'), ('WSM', 'samoa'), ('TON', 'tonga'), ('KIR', 'kiribati'), ('TUV', 'tuvalu'), ('NRU', 'nauru'), ('MHL', 'marshall'), ('FSM', 'micronesia'), ('PLW', 'palaos')],
 'g_AFR': [('MRT', 'mauritania'), ('MLI', 'mali'), ('NER', 'niger'), ('TCD', 'chad'), ('SDS', 'sudan'), ('ETH', 'etiopia'), ('SOM', 'somalia'), ('ERI', 'eritrea'), ('DJI', 'yibuti'), ('COG', 'congo'), ('COD', 'democratica'), ('CMR', 'camerun'), ('BDI', 'burundi'), ('BEN', 'benin'), ('TGO', 'togo'), ('GIN', 'guinea'), ('LBR', 'liberia'), ('SLE', 'sierra'), ('CPV', 'cabo'), ('SYC', 'seychelles'),
           ('GNB', None), ('GMB', None), ('BFA', None), ('CAF', None), ('GNQ', None), ('STP', None), ('COM', None)],
}
SPECIAL = {'s_RUS': ('rus', '¿SABÍAS QUE...?'), 's_CHN': ('chn', 'EL GIGANTE DEL POLLO'), 's_JPN': ('jpn', 'NAVIDAD CON KFC'), 's_SGP': ('sgp', 'EL QUE MÁS CRECE'),
           's_USA': ('usa', 'DONDE NACIÓ TODO'), 's_ZAF': ('zaf', '7 DE CADA 10'), 's_rank': ('rank', 'TOP 10 · MÁS KFC')}
CHIPS = {'FRA': ('volvio', 'SE FUE EN 1992 · VOLVIÓ EN 2001'), 'GBR': ('primer', 'EL PRIMERO DE EUROPA · 1965'), 'NOR': ('abrio', 'ABRIÓ EN NOVIEMBRE DE 2026'),
         'DNK': ('cerraron', '11 CERRADOS EN 2025'), 'DEU': ('primer', 'DESDE 1968'), 'ITA': ('abrio', 'VOLVIÓ EN 2014'), 'TUR': ('cerro', '283 CERRADOS EN 2025'),
         'IRN': ('tenia', 'HASTA 1979'), 'MEX': ('primer', 'EL PRIMERO DE LATAM · 1963'), 'CUB': ('dentro', 'SOLO EN GUANTÁNAMO'), 'TTO': ('record', 'RÉCORD MUNDIAL'),
         'ECU': ('igual', 'IGUAL QUE COLOMBIA'), 'FJI': ('tuvo', 'SE FUE EN 2011'), 'IND': ('pero', '1.400 MILLONES DE PERSONAS'), 'NGA': ('para', '230 MILLONES DE PERSONAS'),
         'BRA': ('para', '213 MILLONES DE PERSONAS'), 'CAN': ('pero', 'MÁS QUE EN EE. UU.'), 'AUS': ('de', 'DE LOS QUE MÁS TOCAN'), 'MLT': ('pero', 'ISLA DIMINUTA'), 'BHR': ('como', 'ISLA DIMINUTA'),
         'BRB': ('casi', 'CASI EL RÉCORD')}
def fmt(n): return f"{n:,}".replace(',', '.')
def per_s(p):
    if p is None: return None
    if p >= 1_000_000: return (f"{p/1e6:.1f}".replace('.', ',').replace(',0', '') + ' MILLONES')
    return fmt(round(p, -3))
def fac_s(f):
    if f == 0: return '×0'
    return '×' + (f"{f:.2f}" if f < 0.1 else f"{f:.1f}" if f < 10 else f"{f:.0f}").replace('.', ',')
def say(t):
    s = say_num(t)
    s = s.replace('KFC', 'Ka Efe Ce').replace("Rostic's", 'Róstics').replace('veintiuno Ka', 'veintiún Ka').replace('treinta y uno Ka', 'treinta y un Ka')
    return s
lines, items, region = {}, [], None
for lid, k, text in LINES:
    who = None; t2 = text
    if k == 'c': who = text[1:4]; t2 = text[6:]
    lines[lid] = dict(id=lid, text=t2, say=say(t2), who=who, kind=k)
order = [l[0] for l in LINES]
cur_reg = 'EUROPA'
for lid, k, text in LINES:
    if k in ('h', 'c', 'e'): continue
    if k == 'n':
        a3 = lid[2:]; x = K[a3]; cur_reg = REG[x['reg']]
        ws = [un(w) for w in text.split()]
        sk = next((w for w in ws if w.startswith(('crece', 'encoge', 'desaparece', 'queda'))), None)
        it = dict(kind='c', id=lid, iso=a3, region=cur_reg, name=NAME.get(a3, x['es']), n=x['kfc'], per=per_s(x['per']), fac=x['factor'], facs=fac_s(x['factor']), cat=cat(a3),
                  numkey=ws[1], perkey='cada' if 'cada' in ws else None, sizekey=sk)
        if a3 in CHIPS: it['fact'], it['chip'] = CHIPS[a3]
        items.append(it)
    elif k == 'r':
        title, mem = BURST[lid]; ms = []
        for a3, key in mem:
            x = K[a3]; ms.append(dict(iso=a3, key=key, name=NAME.get(a3, x['es']), n=x['kfc'], per=per_s(x['per']), fac=x['factor'], facs=fac_s(x['factor']), cat=cat(a3)))
        cur_reg = REG[K[mem[0][0]]['reg']]
        items.append(dict(kind='b', id=lid, region=cur_reg, title=title, mem=ms))
    elif k == 'g':
        items.append(dict(kind='g', id=lid, region=cur_reg, isos=[a for a, _ in GROUP[lid]], keys=[kk for _, kk in GROUP[lid]]))
    elif k == 's':
        ty, title = SPECIAL[lid]; items.append(dict(kind='s', id=lid, region=cur_reg, type=ty, title=title))
cnt = [0, 0, 0]
for x in K.values(): cnt[cat(x['a3'])] += 1
seen = set()
for it in items:
    if it['kind'] == 'c': seen.add(it['iso'])
    if it['kind'] == 'b': seen |= {m['iso'] for m in it['mem']}
    if it['kind'] == 'g': seen |= set(it['isos'])
missing = set(K) - seen
print('cats', cnt, 'missing', missing, 'dup?', len(seen))
json.dump(dict(order=order, lines=lines, items=items, cat=cnt, total=sum(x['kfc'] for x in K.values())), open('/home/claude/kf/data/script.json', 'w'), ensure_ascii=False, indent=1)
