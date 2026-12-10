"""Construye data/script.json del vídeo KFC a partir de guion.py + data/air.json."""
import json, sys, unicodedata
sys.path.insert(0, '/home/claude/aer/tools'); sys.path.insert(0, '/home/claude/qt/tools')
from guion import G as LINES
from num_es import say as say_num
from countries_all import REGIONS
K = {x['a3']: x for x in json.load(open('/home/claude/aer/data/air.json'))}
NAME = {a: n for _, l in REGIONS for a, n, _ in l}
def un(s): return ''.join(ch for ch in unicodedata.normalize('NFD', s.lower()) if unicodedata.category(ch) != 'Mn').strip('¿?¡!.,:;…"()')
def cat(a): return {'crece': 0, 'encoge': 1, 'desaparece': 2}[K[a]['cat']]
REG = {'EUROPA': 'EUROPA', 'ASIA': 'ASIA', 'NORTEAMÉRICA Y CENTROAMÉRICA': 'NORTEAMÉRICA', 'EL CARIBE': 'EL CARIBE', 'SUDAMÉRICA': 'SUDAMÉRICA', 'OCEANÍA': 'OCEANÍA', 'ÁFRICA': 'ÁFRICA'}
# ráfagas: id -> (título, [(a3, palabra clave)])
BURST = {
 'r_NOR': ('RÁFAGA DEL NORTE', [('IRL','irlanda'),('ISL','islandia'),('NOR','noruega'),('SWE','suecia'),('FIN','finlandia'),('DNK','dinamarca')]),
 'r_BNL': ('BENELUX Y ALPES', [('BEL','belgica'),('LUX','luxemburgo'),('CHE','suiza'),('AUT','austria')]),
 'r_MED': ('ISLAS DEL MEDITERRÁNEO', [('MLT','malta'),('CYP','chipre'),('GRC','grecia')]),
 'r_CEN': ('CENTRO DE EUROPA', [('SVK','eslovaquia'),('HUN','hungria'),('SVN','eslovenia')]),
 'r_BAL': ('LOS BALCANES', [('HRV','croacia'),('BIH','bosnia'),('MNE','montenegro'),('SRB','serbia'),('KOS','kosovo'),('MKD','macedonia'),('ALB','albania'),('BGR','bulgaria'),('ROU','rumania')]),
 'r_BAT': ('RÁFAGA DEL ESTE', [('LTU','lituania'),('LVA','letonia'),('EST','estonia'),('MDA','moldavia'),('BLR','bielorrusia'),('UKR','ucrania')]),
 'r_CAU': ('EL CÁUCASO', [('GEO','georgia'),('ARM','armenia'),('AZE','azerbaiyan')]),
 'r_CAS': ('ASIA CENTRAL', [('KAZ','kazajistan'),('UZB','uzbekistan'),('TKM','turkmenistan'),('KGZ','kirguistan'),('TJK','tayikistan'),('AFG','afganistan')]),
 'r_ORI': ('ORIENTE PRÓXIMO', [('IRN','iran'),('IRQ','irak'),('SYR','siria'),('LBN','libano'),('ISR','israel'),('PSX','palestina'),('JOR','jordania')]),
 'r_GOL': ('EL GOLFO', [('KWT','kuwait'),('BHR','barein'),('QAT','catar'),('ARE','emiratos'),('OMN','oman'),('YEM','yemen')]),
 'r_SAS': ('SUR DE ASIA', [('PAK','pakistan'),('BGD','banglades'),('LKA','sri')]),
 'r_IND': ('INDOCHINA', [('MMR','birmania'),('THA','tailandia'),('LAO','laos'),('KHM','camboya'),('VNM','vietnam')]),
 'r_ISL': ('LAS ISLAS', [('TWN','taiwan'),('MYS','malasia'),('BRN','brunei'),('IDN','indonesia'),('PHL','filipinas'),('TLS','timor')]),
 'r_CAM': ('CENTROAMÉRICA', [('GTM','guatemala'),('BLZ','belice'),('SLV','salvador'),('HND','honduras'),('NIC','nicaragua'),('PAN','panama')]),
 'r_AMA': ('ANTILLAS MAYORES', [('HTI','haiti'),('DOM','republica'),('JAM','jamaica')]),
 'r_ANT': ('ANTILLAS MENORES', [('KNA','cristobal'),('ATG','antigua'),('DMA','dominica'),('LCA','lucia'),('VCT','vicente'),('BRB','barbados'),('GRD','granada'),('TTO','trinidad')]),
 'r_NSA': ('NORTE DE SUDAMÉRICA', [('VEN','venezuela'),('GUY','guyana'),('SUR','surinam')]),
 'r_SUR': ('EL CORAZÓN DEL SUR', [('PRY','paraguay'),('URY','uruguay')]),
 'r_MEL': ('MELANESIA', [('SLB','salomon'),('VUT','vanuatu'),('FJI','fiyi')]),
 'r_POL': ('ISLAS DEL PACÍFICO', [('WSM','samoa'),('TON','tonga'),('TUV','tuvalu'),('KIR','kiribati'),('NRU','nauru'),('FSM','micronesia'),('PLW','palaos')]),
 'r_NAF': ('NORTE DE ÁFRICA', [('LBY','libia'),('TUN','tunez'),('DZA','argelia'),('MAR','marruecos')]),
 'r_SAH': ('EL SAHEL', [('MRT','mauritania'),('MLI','mali'),('NER','niger'),('TCD','chad'),('SDN','sudan')]),
 'r_HOA': ('CUERNO DE ÁFRICA', [('SDS','sudan'),('ETH','etiopia'),('ERI','eritrea'),('DJI','yibuti'),('SOM','somalia')]),
 'r_EAF': ('ÁFRICA DEL ESTE', [('UGA','uganda'),('RWA','ruanda'),('BDI','burundi'),('TZA','tanzania')]),
 'r_WAF': ('ÁFRICA DEL OESTE', [('SEN','senegal'),('GMB','gambia'),('GNB','bisau'),('GIN','guinea'),('SLE','sierra'),('LBR','liberia'),('CIV','costa'),('BFA','burkina'),('GHA','ghana'),('TGO','togo'),('BEN','benin')]),
 'r_CAF': ('ÁFRICA CENTRAL', [('CMR','camerun'),('CAF','centroafricana'),('GNQ','ecuatorial'),('GAB','gabon'),('COG','congo'),('COD','democratica')]),
 'r_SAF': ('ÁFRICA AUSTRAL', [('AGO','angola'),('ZMB','zambia'),('MWI','malaui'),('MOZ','mozambique'),('ZWE','zimbabue'),('BWA','botsuana'),('NAM','namibia'),('MDG','madagascar')]),
 'r_ENC': ('SUS VECINOS', [('LSO','lesoto'),('SWZ','esuatini')]),
 'r_ISA': ('ISLAS AFRICANAS', [('CPV','cabo'),('STP','santo'),('COM','comoras'),('MUS','mauricio'),('SYC','seychelles')]),
}
GROUP = {
 'g_EUR': [('AND','andorra'),('MCO','monaco'),('LIE','liechtenstein'),('VAT','vaticano')],
}
SPECIAL = {'s_SAU': ('sau', 'EL MÁS GRANDE DEL MUNDO'), 's_USA': ('usa', 'UNO DE CADA TRES'), 's_MHL': ('mhl', 'EL QUE MÁS CRECE'), 's_rank': ('rank', 'TOP 10 · MÁS AEROPUERTOS')}
CHIPS = {'FRA': ('courchevel', 'COURCHEVEL · PISTA CUESTA ARRIBA'), 'GBR': ('playa', 'BARRA: LA PISTA ES UNA PLAYA'),
         'NLD': ('debajo', 'SCHIPHOL · BAJO EL NIVEL DEL MAR'), 'SMR': ('pequeno', 'PAÍS DIMINUTO'), 
         'RUS': ('grande', 'EL PAÍS MÁS GRANDE DEL MUNDO'), 'TUR': ('estambul', 'ESTAMBUL · DE LOS MÁS GRANDES'),
         'IND': ('para', '1.400 MILLONES DE PERSONAS'), 'NPL': ('lukla', 'LUKLA · 2.845 M'), 'BTN': ('pocos', 'SOLO UNOS POCOS PILOTOS'),
         'MDV': ('islas', 'ISLAS DE CORAL'), 'CHN': ('menos', 'MENOS QUE PAPÚA NUEVA GUINEA'), 'MNG': ('encoge', 'EL QUE MÁS ENCOGE DE ASIA'),
         'PRK': ('casi', 'CASI TANTOS COMO COREA DEL SUR'), 'JPN': ('kansai', 'KANSAI · ISLA ARTIFICIAL'), 'SGP': ('chang', 'CHANGI · CON CASCADA DENTRO'),
         'CAN': ('enorme', 'EL 2.º PAÍS MÁS GRANDE'), 'MEX': ('mas', 'MÁS QUE CANADÁ'), 'CRI': ('el', 'RÉCORD DE CENTROAMÉRICA'),
         'BHS': ('repartidos', '700 ISLAS'), 'BRA': ('segundo', '2.º DEL MUNDO'), 'ECU': ('record', 'RÉCORD DE SUDAMÉRICA'),
         'BOL': ('alto', 'EL ALTO · 4.061 M'), 'CHL': ('mientras', '¡GANA A ARGENTINA!'), 'AUS': ('tercera', '3.º DEL MUNDO'),
         'PNG': ('mas', 'MÁS QUE CHINA'), 'KEN': ('segundo', '2.º DE ÁFRICA'), 'NGA': ('para', '230 MILLONES DE PERSONAS'), 'ZAF': ('el', 'RÉCORD DE ÁFRICA')}
SPOKEN_KM = {'ESP': '1.400', 'CZE': '300', 'USA': '600'}
def fmt(n): return f"{n:,}".replace(',', '.')
def km_s(p):
    return None if p is None else fmt(int(p if p < 100 else round(p, -1 if p < 1000 else -2)))
def per_s(p):
    if p is None: return None
    if p >= 1_000_000: return (f"{p/1e6:.1f}".replace('.', ',').replace(',0', '') + ' MILLONES')
    return fmt(round(p, -3))
def fac_s(f):
    if f == 0: return '×0'
    return '×' + (f"{f:.2f}" if f < 0.1 else f"{f:.1f}" if f < 10 else f"{f:.0f}").replace('.', ',')
def say(t):
    s = say_num(t)
    s = s.replace('Changi', 'Chángui').replace('Guinea-Bisáu', 'Guinea Bisáu')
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
        if a3 == 'MHL': sk = None
        it = dict(kind='c', id=lid, iso=a3, region=cur_reg, name=NAME.get(a3, x['es']), n=x['n'], per=km_s(x['km2']), fac=x['factor'], facs=fac_s(x['factor']), cat=cat(a3),
                  numkey=ws[1], perkey=None, sizekey=sk)
        if a3 in CHIPS: it['fact'], it['chip'] = CHIPS[a3]
        if a3 in SPOKEN_KM: it['per'] = SPOKEN_KM[a3]
        items.append(it)
    elif k == 'r':
        title, mem = BURST[lid]; ms = []
        for a3, key in mem:
            x = K[a3]; ms.append(dict(iso=a3, key=key, name=NAME.get(a3, x['es']), n=x['n'], per=km_s(x['km2']), fac=x['factor'], facs=fac_s(x['factor']), cat=cat(a3)))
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
json.dump(dict(order=order, lines=lines, items=items, cat=cnt, total=sum(x['n'] for x in K.values())), open('/home/claude/aer/data/script.json', 'w'), ensure_ascii=False, indent=1)
