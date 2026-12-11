"""Construye data/script.json: líneas del narrador + estados (ronda 1 por km², ronda 2 por habitantes) + escenas."""
import json, re, sys, unicodedata
sys.path.insert(0, '/home/claude/qt/tools')
from countries_all import REGIONS
P = '/home/claude/est/'
NAME = {a: n for _, l in REGIONS for a, n, _ in l}
NAME.update({'COD': 'R. D. del Congo', 'COG': 'Congo', 'CAF': 'R. Centroafricana', 'VCT': 'San Vicente y Granadinas', 'BIH': 'Bosnia', 'STP': 'Santo Tomé y Príncipe', 'ARE': 'Emiratos Árabes', 'PNG': 'Papúa Nueva Guinea'})
E2I = json.load(open(P + 'data/en2iso.json'))
def un(s): return ''.join(ch for ch in unicodedata.normalize('NFD', s.lower()) if unicodedata.category(ch) != 'Mn')
def toks(s): return [re.sub(r'[^a-z0-9ñ-]', '', un(w)) for w in s.split()]
LINES = [l for l in open('/mnt/project-files/estados-eeuu/narrador_estados.txt').read().strip().split('\n')]
ST_ES = {'DC': 'Washington D. C.', 'RI': 'Rhode Island', 'DE': 'Delaware', 'CT': 'Connecticut', 'NJ': 'Nueva Jersey', 'NH': 'Nuevo Hampshire', 'VT': 'Vermont', 'MA': 'Massachusetts', 'HI': 'Hawái', 'MD': 'Maryland',
         'WV': 'Virginia Occidental', 'SC': 'Carolina del Sur', 'ME': 'Maine', 'IN': 'Indiana', 'KY': 'Kentucky', 'TN': 'Tennessee', 'VA': 'Virginia', 'OH': 'Ohio', 'PA': 'Pensilvania', 'MS': 'Misisipi', 'LA': 'Luisiana',
         'AL': 'Alabama', 'AR': 'Arkansas', 'NC': 'Carolina del Norte', 'NY': 'Nueva York', 'IA': 'Iowa', 'IL': 'Illinois', 'GA': 'Georgia', 'WI': 'Wisconsin', 'FL': 'Florida', 'MO': 'Misuri', 'OK': 'Oklahoma',
         'ND': 'Dakota del Norte', 'WA': 'Washington', 'SD': 'Dakota del Sur', 'NE': 'Nebraska', 'KS': 'Kansas', 'ID': 'Idaho', 'UT': 'Utah', 'MN': 'Minnesota', 'MI': 'Míchigan', 'WY': 'Wyoming', 'OR': 'Oregón',
         'CO': 'Colorado', 'NV': 'Nevada', 'AZ': 'Arizona', 'NM': 'Nuevo México', 'MT': 'Montana', 'CA': 'California', 'TX': 'Texas', 'AK': 'Alaska'}
EN2ST = {'District of Columbia': 'DC', 'Rhode Island': 'RI', 'Delaware': 'DE', 'Connecticut': 'CT', 'New Jersey': 'NJ', 'New Hampshire': 'NH', 'Vermont': 'VT', 'Massachusetts': 'MA', 'Hawaii': 'HI', 'Maryland': 'MD',
         'West Virginia': 'WV', 'South Carolina': 'SC', 'Maine': 'ME', 'Indiana': 'IN', 'Kentucky': 'KY', 'Tennessee': 'TN', 'Virginia': 'VA', 'Ohio': 'OH', 'Pennsylvania': 'PA', 'Mississippi': 'MS', 'Louisiana': 'LA',
         'Alabama': 'AL', 'Arkansas': 'AR', 'North Carolina': 'NC', 'New York': 'NY', 'Iowa': 'IA', 'Illinois': 'IL', 'Georgia': 'GA', 'Wisconsin': 'WI', 'Florida': 'FL', 'Missouri': 'MO', 'Oklahoma': 'OK',
         'North Dakota': 'ND', 'Washington': 'WA', 'South Dakota': 'SD', 'Nebraska': 'NE', 'Kansas': 'KS', 'Idaho': 'ID', 'Utah': 'UT', 'Minnesota': 'MN', 'Michigan': 'MI', 'Wyoming': 'WY', 'Oregon': 'OR',
         'Colorado': 'CO', 'Nevada': 'NV', 'Arizona': 'AZ', 'New Mexico': 'NM', 'Montana': 'MT', 'California': 'CA', 'Texas': 'TX', 'Alaska': 'AK'}
SAY_ST = {'DC': 'washington', 'RI': 'rod', 'DE': 'delawer', 'CT': 'coneticat', 'NJ': 'nueva', 'NH': 'nuevo', 'VT': 'vermont', 'MA': 'masachusets', 'HI': 'hawai', 'MD': 'mariland', 'WV': 'virginia', 'SC': 'carolina',
          'ME': 'mein', 'IN': 'indiana', 'KY': 'kentaki', 'TN': 'tenesi', 'VA': 'virginia', 'OH': 'ojaio', 'PA': 'pensilvania', 'MS': 'misisipi', 'LA': 'luisiana', 'AL': 'alabama', 'AR': 'arkansas', 'NC': 'carolina',
          'NY': 'nueva', 'IA': 'aioua', 'IL': 'ilinoi', 'GA': 'georgia', 'WI': 'uisconsin', 'FL': 'florida', 'MO': 'misuri', 'OK': 'oklajoma', 'ND': 'dakota', 'WA': 'uashington', 'SD': 'dakota', 'NE': 'nebraska',
          'KS': 'kansas', 'ID': 'aidajo', 'UT': 'iuta', 'MN': 'minnesota', 'MI': 'michigan', 'WY': 'uaioming', 'OR': 'oregon', 'CO': 'colorado', 'NV': 'nevada', 'AZ': 'arizona', 'NM': 'nuevo', 'MT': 'montana',
          'CA': 'california', 'TX': 'texas', 'AK': 'alaska'}
# palabra clave hablada de cada país (primera palabra distintiva)
SAY_C = {'VAT': 'vaticano', 'MHL': 'marshall', 'CPV': 'cabo', 'BLZ': 'belice', 'MKD': 'macedonia', 'PRT': 'portugal', 'BGR': 'bulgaria', 'TJK': 'tayikistan', 'GEO': 'georgia', 'SYR': 'siria', 'KGZ': 'kirguistan',
         'LAO': 'laos', 'PHL': 'filipinas', 'NOR': 'noruega', 'LBY': 'libia', 'KHM': 'camboya', 'TCD': 'chad', 'JOR': 'jordania', 'MLT': 'malta', 'CAN': 'canada', 'CHN': 'china', 'IND': 'india',
         'COD': 'congo', 'COG': 'congo', 'CAF': 'centroafricana', 'DOM': 'dominicana', 'GNB': 'guinea-bisau', 'GNQ': 'ecuatorial', 'GIN': 'guinea', 'PNG': 'papua', 'TLS': 'timor', 'SLB': 'salomon',
         'ARE': 'emiratos', 'KOR': 'corea', 'PRK': 'corea', 'BIH': 'bosnia', 'TTO': 'trinidad', 'SLV': 'salvador', 'GBR': 'reino', 'NZL': 'nueva', 'BFA': 'burkina', 'CIV': 'costa', 'CRI': 'costa', 'SDS': 'sudan',
         'SDN': 'sudan', 'SAU': 'arabia', 'MMR': 'birmania', 'ZAF': 'sudafrica', 'LKA': 'sri', 'SLE': 'sierra', 'KNA': 'cristobal', 'VCT': 'vicente', 'LCA': 'lucia', 'ATG': 'antigua', 'STP': 'santo', 'FSM': 'micronesia',
         'MDV': 'maldivas', 'SMR': 'san', 'BHR': 'barein', 'SWZ': 'esuatini', 'FJI': 'fiyi', 'DJI': 'yibuti', 'RWA': 'ruanda', 'MWI': 'malaui', 'BEN': 'benin', 'ISL': 'islandia', 'CZE': 'chequia'}
def ckey(iso):
    if iso in SAY_C: return SAY_C[iso]
    return toks(NAME[iso])[0]
# ------------- ronda 1 (km²)
sim = json.load(open(P + 'data/sim.json'))
R1 = []
for r in sim:
    st = EN2ST[r['state']]
    R1.append(dict(st=st, name=ST_ES[st], val=r['area'], vic=[E2I[c] for c, _ in r['dead']], alive=r['alive']))
# ------------- ronda 2 (habitantes)
d = json.load(open(P + 'data/pop.json')); C = d['C']; C.update({'Ecuador': 18243816, 'Guatemala': 18312373, 'Timor-Leste': 1409452})
S2 = sorted([(k, v) for k, v in d['S'].items() if k != 'Puerto Rico'], key=lambda x: x[1]); alive = sorted(C.items(), key=lambda x: x[1]); R2 = []
for s, a in S2:
    dead = [c for c in alive if c[1] < a]; alive = [c for c in alive if c[1] >= a]; st = EN2ST[s]
    R2.append(dict(st=st, name=ST_ES[st], val=a, vic=[E2I[c] for c, _ in dead], alive=len(alive)))
POP = {E2I[k]: v for k, v in C.items()}
AREA = {E2I[n]: a for _, n, a in json.load(open(P + 'data/countries.json')) if n != 'United States'}
AREA.update({'KOS': 10887, 'TWN': 35980, 'SRB': 77474})
# ------------- líneas
L1 = {6: ['DC'], 9: ['RI'], 13: ['DE'], 14: ['CT'], 15: ['NJ'], 17: ['NH'], 18: ['VT'], 19: ['MA'], 20: ['HI'], 21: ['MD'], 23: ['WV'], 24: ['SC'], 25: ['ME'], 26: ['IN'], 27: ['KY'], 28: ['TN'], 29: ['VA'],
      30: ['OH'], 31: ['PA'], 32: ['MS'], 33: ['LA'], 34: ['AL', 'AR', 'NC', 'NY'], 35: ['IA'], 36: ['IL'], 37: ['GA'], 38: ['WI'], 39: ['FL'], 40: ['MO'], 41: ['OK'], 42: ['ND', 'WA'], 43: ['SD'], 44: ['NE'],
      45: ['KS'], 46: ['ID'], 47: ['UT', 'MN'], 48: ['MI'], 50: ['WY', 'OR'], 51: ['CO'], 52: ['NV'], 53: ['AZ'], 54: ['NM'], 56: ['MT'], 58: ['CA'], 59: ['TX'], 61: ['AK']}
VICLINE1 = {7: 'DC', 10: 'RI', 11: 'RI', 49: 'MI', 60: 'TX', 62: 'AK'}   # líneas que nombran víctimas de un estado ya presentado
L2 = {74: ['WY'], 77: ['VT', 'DC'], 78: ['AK'], 79: ['ME'], 80: ['MS'], 81: ['SC'], 82: ['MN'], 83: ['MD'], 84: ['IN'], 85: ['NJ'], 86: ['NC'], 87: ['OH'], 88: ['IL'], 90: ['NY'], 92: ['FL'], 93: ['TX'], 94: ['CA']}
VICLINE2 = {75: 'WY', 76: 'WY'}
SAVES = {8: ('MHL', 'DC', 1, 'SE SALVA POR 4 KM²'), 12: ('CPV', 'RI', 1, 'SE SALVA POR 32 KM²'), 16: ('BLZ', 'NJ', 1, 'SE SALVA POR 374 KM²'), 25: ('PRT', 'ME', 1, 'SE SALVA POR 457 KM²'),
         29: ('BGR', 'VA', 1, 'SE SALVA POR 92 KM²'), 42: ('SYR', 'WA', 1, 'SE SALVA POR 519 KM²'), 43: ('KGZ', 'SD', 1, 'SE SALVA POR 220 KM²'), 57: ('NOR', 'MT', 1, 'SE SALVA POR 5.393 KM²'),
         63: ('LBY', 'AK', 1, 'SE SALVA POR 36.203 KM²'), 76: ('MLT', 'WY', 2, 'CAE POR 499 PERSONAS'), 87: ('JOR', 'OH', 2, 'SE SALVA POR 36.490 PERSONAS'), 91: ('TCD', 'NY', 2, 'SE SALVA POR 29.175 PERSONAS'),
         95: ('CAN', 'CA', 2, 'SE SALVA POR 2,4 MILLONES')}
CHIPS = {37: ('pais', 'GEORGIA, EL PAÍS: YA BORRADA'), 48: ('cuatro', '41 % ES AGUA DE LOS GRANDES LAGOS'), 36: ('ciento', '170 MILLONES DE PERSONAS'), 59: ('masacre', 'LA MASACRE'), 61: ('doble', 'MÁS DEL DOBLE QUE TEXAS'),
         22: ('ciento', '135 VIVOS · 61 BORRADOS'), 55: ('quedan', 'QUEDAN 67'), 89: ('quedan', 'QUEDAN 77')}
BANNERS = {34: 'RÁFAGA DEL SUR', 66: '¿Y SI DOS ESTADOS SE JUNTAN?', 72: 'RONDA 2 · POR POBLACIÓN', 98: 'SE SALVARON POR MENOS'}
# ------------- escenas de la parte especial
COMBO = {67: (['AK', 'TX'], 'mas', ['LBY', 'SDN', 'IDN', 'SAU', 'COD', 'DZA', 'MEX'], 2418999), 68: (['AK', 'TX', 'CA'], 'une', ['KAZ', 'ARG'], 2842966),
         69: ('ALL', 'junto', ['IND', 'AUS', 'BRA', 'CHN'], 9833521)}
SURV1 = ['LBY', 'SDN', 'IDN', 'MEX', 'SAU', 'COD', 'DZA', 'KAZ', 'ARG', 'IND', 'AUS', 'BRA', 'CHN', 'CAN', 'RUS']
lines = []
for i, s in enumerate(LINES):
    lines.append(dict(id=f'l{i:03d}', i=i, say=s))
# claves de víctimas por línea
def victim_keys(i, isos):
    tk = toks(LINES[i]); out = {}
    for iso in isos:
        k = ckey(iso); hits = [j for j, w in enumerate(tk) if w.startswith(k)]
        if hits: out[iso] = k
    return out
out_states = []
for rnd, R, LM, VL in ((1, R1, L1, VICLINE1), (2, R2, L2, VICLINE2)):
    where = {st: i for i, sts in LM.items() for st in sts}
    vl = {}
    for i, st in VL.items(): vl.setdefault(st, []).append(i)
    for k, r in enumerate(R):
        li = where.get(r['st']); vls = ([li] if li is not None else []) + vl.get(r['st'], [])
        keys = {}
        for i in vls:
            for iso, kk in victim_keys(i, r['vic']).items():
                if iso not in keys: keys[iso] = (i, kk)
        out_states.append(dict(r, rnd=rnd, k=k, line=li, vlines=vls, keys=keys, skey=SAY_ST[r['st']]))
miss = [(s['rnd'], s['st'], [NAME[v] for v in s['vic'] if v not in s['keys']]) for s in out_states if any(v not in s['keys'] for v in s['vic'])]
for m in miss: print('sin nombrar', m)
json.dump(dict(lines=lines, states=out_states, saves={str(k): v for k, v in SAVES.items()}, chips={str(k): v for k, v in CHIPS.items()}, banners={str(k): v for k, v in BANNERS.items()},
               combo={str(k): v for k, v in COMBO.items()}, surv1=SURV1, name=NAME, pop=POP, area=AREA, st_es=ST_ES), open(P + 'data/script.json', 'w'), ensure_ascii=False, indent=1)
print('ok', len(lines), len(out_states))
