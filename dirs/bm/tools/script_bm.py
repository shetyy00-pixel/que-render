"""Construye data/script.json del vídeo «¿Cuántas horas para un Big Mac?» a partir de guion.py + data/datos.json."""
import json, sys, re, unicodedata
sys.path.insert(0, '/home/claude/bm/tools'); sys.path.insert(0, '/home/claude/qt/tools')
from guion import L as LINES
import num_es
from countries_all import REGIONS
P = '/home/claude/bm/'
D = {x['a3']: x for x in json.load(open(P + 'data/datos.json'))}
NAME = {a: n for _, l in REGIONS for a, n, _ in l}
def un(s): return ''.join(ch for ch in unicodedata.normalize('NFD', s.lower()) if unicodedata.category(ch) != 'Mn').strip('¿?¡!.,:;…"()')
def mins(a): return round(D[a]['horas'] * 60)
def lab(m):
    if m >= 6000: return '+2 AÑOS'
    return f"{m} MIN" if m < 60 else (f"{m // 60} H" if m % 60 == 0 else f"{m // 60} H {m % 60:02d}")
def short(m):
    if m >= 6000: return '2A'
    return f"{m}'" if m < 60 else f"{m // 60}h{m % 60:02d}"
def cat(m): return 0 if m < 30 else 1 if m < 60 else 2 if m <= 180 else 3
def un_(w): return re.sub(r'uno$', 'ún' if w.startswith('veinti') else 'un', w)
def spk(a):
    m = mins(a); h, mm = divmod(m, 60); n2w = num_es.n2w
    mn = 'un minuto' if mm == 1 else f"{un_(n2w(mm))} minutos"
    if h == 0: return mn
    hs = 'una hora' if h == 1 else f"{n2w(h)} horas"
    return hs if mm == 0 else f"{hs} y {mn}"
def disp(a):
    m = mins(a); return f"{m} min" if m < 60 else (f"{m // 60} h" if m % 60 == 0 else f"{m // 60} h {m % 60:02d} min")
cats = [0, 0, 0, 0]
for x in D.values():
    if x['horas']: cats[cat(round(x['horas'] * 60))] += 1
def fill(t, spoken):
    t = re.sub(r'\{T:(\w+)\}', lambda m: (spk if spoken else disp)(m.group(1)), t)
    return t.format(c0=cats[0], c1=cats[1], c2=cats[2], c3=cats[3])
def money(t):
    t = re.sub(r'(\d+),(\d+) (euros|libras|dólares australianos|dólares)', r'\1 \3 con \2', t)
    return re.sub(r'(\d+),(\d+)', r'\1 con \2', t)
FIX = [('cuatrocientos ochenta mil libras', 'cuatrocientas ochenta mil libras'), ('mil ciento veintiuno yenes', 'mil ciento veintiún yenes'),
       ('trescientos veinticinco liras', 'trescientas veinticinco liras'), ('cuesta doscientos treinta y seis.', 'cuesta doscientas treinta y seis.')]
def say(t):
    s = num_es.say(money(fill(t, True)))
    for a, b in FIX: s = s.replace(a, b)
    return s[0].upper() + s[1:]
CUR = {'ESP': '€', 'PRT': '€', 'FRA': '€', 'DEU': '€', 'NLD': '€', 'BEL': '€', 'LUX': '€', 'IRL': '€', 'GRC': '€', 'SVN': '€', 'SVK': '€', 'EST': '€', 'LVA': '€', 'LTU': '€',
       'HRV': '€', 'MLT': '€', 'CYP': '€', 'BGR': '€', 'GBR': '£', 'POL': 'zł', 'CZE': 'Kč', 'HUN': 'Ft', 'ROU': 'lei', 'MDA': 'lei', 'UKR': 'UAH', 'TUR': 'TL', 'AZE': 'AZN',
       'ISR': 'ILS', 'JOR': 'JD', 'LBN': 'LBP', 'KWT': 'KD', 'QAT': 'QR', 'PAK': 'PKR', 'IND': 'Rs', 'CHN': '¥', 'JPN': '¥', 'KOR': 'KRW', 'TWN': 'NT$', 'IDN': 'Rp', 'PHL': 'PHP',
       'THA': 'THB', 'VNM': 'VND', 'MYS': 'RM', 'USA': '$', 'CAN': 'C$', 'MEX': '$', 'GTM': 'Q', 'HND': 'L', 'NIC': 'C$', 'CRI': 'CRC', 'COL': '$', 'PER': 'S/', 'BRA': 'R$',
       'CHL': '$', 'URY': '$', 'ARG': '$', 'VEN': 'Bs', 'AUS': 'A$', 'NZL': 'NZ$', 'EGY': 'EGP', 'ZAF': 'R'}
def num(v):
    if v >= 1000: s = f"{v:,.0f}".replace(',', '.')
    elif v >= 100: s = f"{v:.0f}"
    else: s = f"{v:.2f}".replace('.', ',').replace(',00', '')
    return s
def sub(a):
    x = D[a]; c = CUR[a]
    pre = c in ('£', '$', 'C$', 'R$', 'A$', 'NZ$', 'NT$', 'S/', 'Q', 'L', 'CRC', 'PHP', '¥', 'KRW', 'Rs', 'PKR', 'VND', 'UAH', 'ILS', 'R', 'THB', 'AZN')
    f = (lambda v: f"{c}{num(v)}") if pre else (lambda v: f"{num(v)} {c}")
    if a == 'VEN': return 'MÍNIMO: 130 Bs/MES · BIG MAC: 3.267 Bs'
    return f"MÍNIMO: {f(x['salario_h'])}/H · BIG MAC: {f(x['bigmac_local'])}"
CHIPS = {'DEU': ('salario', '13,90 € LA HORA'), 'GBR': ('big', 'BIG MAC: 5,49 £'), 'BGR': ('salario', 'EL MÍNIMO MÁS BAJO DE LA UE'), 'LBN': ('cuesta', 'BIG MAC: 480.000 LIBRAS'),
         'IND': ('record', 'RÉCORD: MÁS DE 10 HORAS'), 'CHN': ('shanghai', 'MÍNIMO DE SHANGHÁI'), 'TWN': ('rapido', 'EL MÁS RÁPIDO DE ASIA'), 'USA': ('desde', '7,25 $ DESDE 2009'),
         'CAN': ('mitad', 'CASI LA MITAD QUE EE. UU.'), 'MEX': ('salario', '315 $ AL DÍA'), 'COL': ('caros', 'BIG MAC: 25.900 $'), 'URY': ('casi', 'BIG MAC: CASI 9 $'),
         'ARG': ('big', 'BIG MAC: 8.700 $'), 'AUS': ('rapido', 'EL MÁS RÁPIDO DEL MUNDO'), 'NZL': ('segundo', '2.º DEL MUNDO'), 'EGY': ('subio', '8.000 LIBRAS AL MES'),
         'ZAF': ('rapido', 'EL MÁS RÁPIDO DE ÁFRICA'), 'ISR': ('rapido', 'EL MÁS RÁPIDO DE ORIENTE PRÓXIMO'), 'JPN': ('big', 'BIG MAC: 500 ¥'), 'CHL': ('empatado', 'LOS 2 MÁS RÁPIDOS DE LATAM'),
         'VEN': ('anos', 'MÁS DE 2 AÑOS DE TRABAJO')}
REGSTART = {'n_ESP': 'EUROPA', 'n_TUR': 'ASIA', 'n_USA': 'NORTEAMÉRICA', 'g_CER_CAR': 'EL CARIBE', 'n_COL': 'SUDAMÉRICA', 'n_AUS': 'OCEANÍA', 'sp_africa': 'ÁFRICA'}
BURST = {'r_BNL': 'RÁFAGA DEL BENELUX', 'r_MED': 'EL MEDITERRÁNEO', 'r_CEN': 'CENTRO DE EUROPA', 'r_BAT': 'RÁFAGA BÁLTICA', 'r_GOL': 'EL GOLFO', 'r_SEA': 'EL SUDESTE ASIÁTICO', 'r_CAM': 'CENTROAMÉRICA'}
BMEM = {'r_BNL': ['LUX', 'NLD', 'BEL'], 'r_MED': ['CYP', 'HRV', 'GRC', 'MLT'], 'r_CEN': ['SVN', 'POL', 'CZE', 'HUN', 'SVK'], 'r_BAT': ['LTU', 'EST', 'LVA'],
        'r_GOL': ['QAT', 'KWT'], 'r_SEA': ['IDN', 'MYS', 'PHL', 'THA', 'VNM'], 'r_CAM': ['GTM', 'CRI', 'HND', 'NIC']}
GROUP = {
 'g_NOM_EUR': ('SIN SALARIO MÍNIMO', 'nomin', ['NOR', 'SWE', 'DNK', 'FIN', 'CHE', 'AUT', 'ITA']),
 'g_CER_EUR': ("McDONALD'S SE FUE", 'cerro', ['MNE', 'ISL', 'MKD', 'SMR', 'RUS', 'BLR', 'BIH']),
 'g_SP_EUR': ('SIN PRECIO OFICIAL', 'sinprecio', ['AND', 'MCO', 'LIE', 'SRB']),
 'g_MCD_EUR': ("SIN McDONALD'S", 'sinmcd', ['ALB', 'KOS', 'VAT']),
 'g_NOM_ASI': ('SIN SALARIO MÍNIMO', 'nomin', ['SAU', 'ARE', 'BHR', 'OMN', 'SGP']),
 'g_CER_ASI': ('SIN DATO DEL BIG MAC', 'mix', ['KAZ', 'LKA', 'GEO', 'BRN']),
 'g_MCD_ASI': ("SIN McDONALD'S", 'sinmcd', ['ARM', 'UZB', 'TKM', 'KGZ', 'TJK', 'AFG', 'IRN', 'IRQ', 'SYR', 'PSX', 'YEM', 'NPL', 'BTN', 'BGD', 'MDV', 'MNG', 'PRK', 'MMR', 'LAO', 'KHM', 'TLS']),
 'g_SP_CAM': ('SIN DATO DEL BIG MAC', 'mix', ['SLV', 'PAN', 'BLZ']),
 'g_CER_CAR': ("McDONALD'S SE FUE", 'cerro', ['BRB', 'JAM']),
 'g_SP_CAR': ('SIN PRECIO OFICIAL', 'sinprecio', ['DOM', 'BHS', 'TTO']),
 'g_MCD_CAR': ("SIN McDONALD'S", 'sinmcd', ['CUB', 'HTI', 'KNA', 'ATG', 'DMA', 'LCA', 'VCT', 'GRD']),
 'g_SAM': ('SIN DATO DEL BIG MAC', 'mix', ['BOL', 'ECU', 'PRY', 'SUR', 'GUY']),
 'g_OCE': ('SIN DATO DEL BIG MAC', 'mix', ['FJI', 'WSM', 'PNG', 'SLB', 'VUT', 'TON', 'KIR', 'TUV', 'NRU', 'MHL', 'FSM', 'PLW']),
 'g_SP_AFR': ('SIN PRECIO OFICIAL', 'sinprecio', ['MAR', 'MUS']),
 'g_MCD_AFN': ("SIN McDONALD'S", 'sinmcd', ['LBY', 'TUN', 'DZA', 'MRT', 'MLI', 'NER', 'TCD', 'SDN', 'SDS', 'ERI', 'DJI', 'ETH', 'SOM']),
 'g_MCD_AFO': ("SIN McDONALD'S", 'sinmcd', ['NGA', 'BEN', 'TGO', 'GHA', 'CIV', 'LBR', 'SLE', 'GIN', 'GNB', 'SEN', 'GMB', 'CPV', 'BFA']),
 'g_MCD_AFC': ("SIN McDONALD'S", 'sinmcd', ['KEN', 'UGA', 'RWA', 'BDI', 'TZA', 'COD', 'COG', 'CAF', 'CMR', 'GAB', 'GNQ', 'STP', 'AGO', 'ZMB', 'MWI', 'MOZ', 'ZWE', 'BWA', 'NAM', 'LSO', 'SWZ', 'MDG', 'COM', 'SYC']),
}
GKEY = {'GEO': None, 'BRN': None, 'COD': 'congos', 'COG': 'congos', 'KNA': 'san', 'VCT': 'san', 'ARE': 'emiratos', 'BIH': 'bosnia', 'SDS': 'sudan', 'STP': 'santo', 'ATG': 'antigua', 'TTO': 'trinidad',
        'DOM': 'republica', 'CAF': 'republica', 'GNB': 'guinea-bisau', 'GNQ': 'guinea', 'PNG': 'papua', 'VAT': 'vaticano', 'MKD': 'macedonia', 'PRK': 'corea', 'TLS': 'timor', 'SLV': 'salvador'}
SPECIAL = {'sp_suiza': ('suiza', '¿SABÍAS QUE...?'), 'sp_india': ('india', 'UNA JORNADA NO DA'), 'sp_ven': ('ven', 'EL CASO DE VENEZUELA'),
           'sp_africa': ('africa', '¿SABÍAS QUE...?'), 'sp_rank': ('rank', 'TOP 10 · LOS MÁS RÁPIDOS')}
def kind_of(lid):
    return 's' if lid.startswith('sp_') else lid[0]
lines, items, reg = {}, [], 'EUROPA'
for lid, text in LINES:
    k = kind_of(lid); who = lid[2:] if k == 'c' else None
    lines[lid] = dict(id=lid, text=fill(text, False), say=say(text), who=who, kind=k)
order = [l[0] for l in LINES]
for lid, text in LINES:
    k = kind_of(lid)
    reg = REGSTART.get(lid, reg)
    if k in ('h', 'c', 'e'): continue
    if k == 'n':
        a = lid[2:]; m = mins(a); nm = NAME[a]
        it = dict(kind='c', id=lid, iso=a, region=reg, name=nm, n=m, label=lab(m), short=short(m), cat=cat(m), sub=sub(a), ntok=len(nm.split()))
        if a in CHIPS: it['fact'], it['chip'] = CHIPS[a]
        items.append(it)
    elif k == 'r':
        ms = [dict(iso=a, key=un(NAME[a].split()[0]), name=NAME[a], n=mins(a), label=lab(mins(a)), short=short(mins(a)), cat=cat(mins(a))) for a in BMEM[lid]]
        items.append(dict(kind='b', id=lid, region=reg, title=BURST[lid], mem=ms))
    elif k == 'g':
        title, ty, isos = GROUP[lid]
        items.append(dict(kind='g', id=lid, region=reg, title=title, type=ty, isos=isos, keys=[GKEY[a] if a in GKEY else un(NAME[a].replace('Islas ', '').split()[0]) for a in isos],
                          status={a: D[a]['estado'] for a in isos}))
    elif k == 's':
        ty, title = SPECIAL[lid]; items.append(dict(kind='s', id=lid, region=reg, type=ty, title=title))
seen = []
for it in items:
    if it['kind'] == 'c': seen.append(it['iso'])
    if it['kind'] == 'b': seen += [m['iso'] for m in it['mem']]
    if it['kind'] == 'g': seen += it['isos']
import collections
print('cats', cats, 'total', len(seen), 'dups', [a for a, c in collections.Counter(seen).items() if c > 1], 'missing', set(D) - set(seen))
NG = sum(len(it['isos']) for it in items if it['kind'] == 'g')
json.dump(dict(order=order, lines=lines, items=items, cat=cats, nogroup=NG), open(P + 'data/script.json', 'w'), ensure_ascii=False, indent=1)
