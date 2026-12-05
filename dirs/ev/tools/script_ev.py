"""Guion de "¿Cuánto se vive en cada país?" (vídeo largo, de menor a mayor).
Formato: los 10 últimos y los 10 primeros uno a uno (cifra con decimal + anécdota); el resto en bloques por años:
la voz anuncia el bloque y nombra sus países seguidos (cada uno sale como flash en la tabla central y en el mapa),
y se para un momento en los que tienen curiosidad. Nunca hay silencios largos.
Datos: ONU, World Population Prospects 2024, proyección 2026 (data/ranking.json). Escribe data/script.json"""
import json
from num2words import num2words
NARR = 'em_alex'
R = json.load(open('/home/claude/ev/data/ranking.json'))   # [valor, iso, nombre, región, año, fuente] de menor a mayor
SAY_NAME = {'COD': 'República Democrática del Congo'}
SHOW_NAME = {'COD': 'R. D. del Congo'}
def cat(v): v = round(v, 1); return 0 if v < 65 else 1 if v < 75 else 2 if v < 80 else 3
def nw(n): return num2words(n, lang='es')
def say(v):
    v = round(v, 1); e = int(v); d = int(round((v - e) * 10))
    return nw(e) + ('' if d == 0 else ' coma ' + nw(d))
def show(v): return f'{v:.1f}'.replace('.', ',')
NB, NT = 10, 10   # últimos y primeros, uno a uno
SOLO = {
 'NGA': 'El país donde menos se vive del mundo.',
 'TCD': 'Y es el país con más hijos por mujer del mundo: casi seis.',
 'SDS': 'El país más joven del mundo: nació en dos mil once.',
 'CAF': 'Uno de los países más pobres del planeta.',
 'LSO': 'Y uno de cada cinco adultos tiene VIH.',
 'SOM': 'Lleva más de treinta años de guerras.',
 'MLI': 'La tierra de la mítica Tombuctú.',
 'GIN': 'Allí nacen dos grandes ríos de África: el Níger y el Senegal.',
 'BEN': 'La cuna del vudú.',
 'BFA': 'Su nombre significa «la tierra de los hombres íntegros».',
 'ESP': 'Casi empatada con Italia en lo más alto de Europa.',
 'SGP': 'Una ciudad que es un país entero.',
 'ITA': 'Y en Cerdeña hay pueblos llenos de centenarios.',
 'AUS': 'El más alto de Oceanía.',
 'CHE': 'El país de los Alpes... y del chocolate.',
 'AND': 'Y su punto más bajo está a ochocientos cuarenta metros de altura.',
 'KOR': 'En mil novecientos sesenta se vivían cincuenta y cuatro años. ¡Hoy, treinta más!',
 'JPN': 'El más alto de Asia. Y tiene casi cien mil personas de más de cien años.',
 'SMR': '¡Segundo del mundo! Y es la república más antigua que existe.',
 'MCO': '¡El país donde más se vive del mundo! Y también el más densamente poblado.',
}
MIDX = {
 'NRU': 'Nauru: uno de los países con más obesidad del mundo.',
 'KEN': 'Kenia: la tierra de los grandes corredores de fondo.',
 'MDG': 'Madagascar: la mayoría de sus animales solo viven allí.',
 'HTI': 'Haití: el más bajo de toda América.',
 'PNG': 'Papúa Nueva Guinea: allí se hablan más de ochocientas lenguas.',
 'AFG': 'Afganistán: el más bajo de Asia.',
 'KIR': 'Kiribati: el primer país del mundo en celebrar cada año nuevo.',
 'TUV': 'Tuvalu: uno de los más amenazados por la subida del mar.',
 'ETH': 'Etiopía: el país donde nació el café.',
 'RWA': 'Ruanda: allí las bolsas de plástico están prohibidas desde dos mil ocho.',
 'BOL': 'Bolivia: el más bajo de Sudamérica.',
 'PHL': 'Filipinas: más de siete mil islas.',
 'IDN': 'Indonesia: el país con más islas del mundo, más de diecisiete mil.',
 'MDA': 'Moldavia: el más bajo de Europa.',
 'JAM': 'Jamaica: la tierra de Usain Bolt.',
 'EGY': 'Egipto: casi todos viven junto al Nilo.',
 'MNG': 'Mongolia: el país con menos gente por kilómetro cuadrado del mundo.',
 'SLV': 'El Salvador: el más bajo de Centroamérica.',
 'GTM': 'Guatemala: el corazón del mundo maya.',
 'SYC': 'Seychelles: el país con menos habitantes de África.',
 'BTN': 'Bután: el país que mide la felicidad de su gente.',
 'PRK': 'Corea del Norte: más de diez años menos que Corea del Sur.',
 'BRA': 'Brasil: el que más Mundiales ha ganado, cinco.',
 'TUN': 'Túnez: el más alto de África.',
 'PER': 'Perú: la tierra de Machu Picchu.',
 'COL': 'Colombia: el mayor productor de esmeraldas del mundo.',
 'URY': 'Uruguay: el primer campeón del mundo de fútbol, en mil novecientos treinta.',
 'CUB': 'Cuba: uno de los países con más médicos por habitante del mundo.',
 'CHN': 'China: ya casi alcanza a Estados Unidos.',
 'USA': 'Estados Unidos: el país más rico del mundo... y aun así, cuarenta y cinco países viven más.',
 'PAN': 'Panamá: por su canal pasan barcos de todo el mundo.',
 'CHL': 'Chile: el más alto de Sudamérica.',
 'MDV': 'Maldivas: el país más llano del mundo.',
 'NLD': 'Países Bajos: la gente más alta del mundo.',
 'NZL': 'Nueva Zelanda: hay más ovejas que personas.',
 'LUX': 'Luxemburgo: uno de los países más ricos del mundo.',
 'CAN': 'Canadá: el más alto de América.',
 'ISL': 'Islandia: un país sin ejército.',
 'ARE': 'Emiratos Árabes Unidos: nueve de cada diez habitantes son extranjeros.',
 'VAT': 'El Vaticano... aunque allí casi no nacen niños.',
}
BALL = {'MEX': ('¡Pues a disfrutar cada año, güey!', 'em_santa'),
        'ARG': ('¡Es por el asado de los domingos, che!', 'em_santa'),
        'ESP': ('¡Será el jamón... y la siesta!', 'ef_dora'),
        'MCO': ('¡Aquí se vive bien... y mucho!', 'ef_dora')}
BINS = [(61, 63), (63, 65), (65, 67), (67, 68), (68, 69), (69, 70), (70, 72), (72, 73), (73, 74), (74, 75), (75, 76), (76, 77),
        (77, 78), (78, 79), (79, 80), (80, 82), (82, 83), (83, 85)]
SPECIALS = [
 {'id': 'spA', 'after': 'NGA', 'type': 'child', 'badge': '¿POR QUÉ TAN POCO?', 'lines': [
   ('spAa', 'En Nigeria,|uno de cada diez niños muere antes de cumplir cinco años.|Por eso la media baja tanto.')]},
 {'id': 'spB', 'after': 'ZAF', 'type': 'hiv', 'badge': '¿SABÍAS QUE...?', 'lines': [
   ('spBa', 'Sudáfrica es el país con más personas con VIH del mundo:|casi ocho millones.')]},
 {'id': 'spC', 'after': 'IND', 'type': 'then', 'badge': 'ASÍ HA CAMBIADO', 'lines': [
   ('spCa', 'En mil novecientos sesenta,|en India se vivían cuarenta y cinco años.|Hoy, casi setenta y tres.')]},
 {'id': 'spD', 'after': 'RUS', 'type': 'gap', 'badge': 'ELLAS VIVEN MÁS', 'lines': [
   ('spDa', 'En Rusia, las mujeres viven casi doce años más que los hombres:|la mayor diferencia de Europa.')]},
 {'id': 'spE', 'after': 'CRI', 'type': 'versus', 'badge': 'MÁS CON MENOS', 'lines': [
   ('spEa', 'Costa Rica vive más que Estados Unidos...|con casi cinco veces menos dinero por persona.')]},
 {'id': 'spG', 'after': 'FRA', 'type': 'record', 'badge': 'EL RÉCORD', 'lines': [
   ('spGa', 'La persona que más ha vivido de la historia era francesa:|Jeanne Calment,|ciento veintidós años.')]},
 {'id': 'spH', 'after': 'ESP', 'type': 'future', 'badge': '¿EL NÚMERO UNO?', 'lines': [
   ('spHa', 'Y según un estudio de la Universidad de Washington,|en dos mil cuarenta España podría ser el país donde más se vive del mundo.')]},
 {'id': 'spF', 'after': 'JPN', 'type': 'blue', 'badge': 'LAS ZONAS AZULES', 'lines': [
   ('spFa', 'Y hay cinco lugares del mundo donde la gente vive todavía más:|Okinawa,|Cerdeña,|Icaria,|Nicoya|y Loma Linda.')]},
]
HOOK = [('h1', 'En Mónaco se vive casi ochenta y siete años...|y en Nigeria, solo cincuenta y cinco.'),
        ('h2', 'Hoy ordenamos todos los países del mundo|por su esperanza de vida,|de menor a mayor.'),
        ('h3', 'Menos de sesenta y cinco años.|Menos de setenta y cinco.|Menos de ochenta.|Y ochenta o más.'),
        ('h4', '¿Dónde quedará tu país?|Y ojo: hay uno que vive más que Estados Unidos con cinco veces menos dinero.|¡Vamos!')]
FINAL = [('fa', 'Entre Mónaco y Nigeria|hay casi treinta y dos años de diferencia.')]
lines, order, countries, blocks = {}, [], [], []
def add(i, text, voice=NARR, who=None, **kw):
    lines[i] = {'id': i, 'text': text.replace('|', ' '), 'segs': [s for s in text.split('|') if s.strip()], 'voice': voice, 'who': who, **kw}; order.append(i)
def specials_for(iso):
    for sp in SPECIALS:
        if sp['after'] == iso:
            for lid, t in sp['lines']: add(lid, t)
for i, tx in HOOK: add(i, tx)
cobj = []
for k, (v, iso, nm, reg, yr, src) in enumerate(R):
    cobj.append({'iso': iso, 'name': SHOW_NAME.get(iso, nm), 'say': SAY_NAME.get(iso, nm), 'region': reg, 'v': round(v, 1), 'vs': show(v), 'cat': cat(v), 'rank': k + 1})
def solo(c, first=False):
    countries.append(c); ex = SOLO.get(c['iso']); num = say(c['v']) + (' años' if first else '')
    c['lid'] = 'n_' + c['iso']; c['seg'] = 0
    add('n_' + c['iso'], f"{c['say']}:|{num}." + (f'|{ex}' if ex else ''))
    if c['iso'] in BALL: add('c_' + c['iso'], BALL[c['iso']][0], BALL[c['iso']][1], c['iso'])
    specials_for(c['iso'])
for k, c in enumerate(cobj[:NB]): solo(c, k == 0)
mid = cobj[NB:len(cobj) - NT]
for a, b in BINS:
    mem = [c for c in mid if a <= c['v'] < b]
    if not mem: continue
    bid = f'b_{a}'
    blocks.append({'id': bid, 'lo': a, 'hi': b, 'label': f'DE {a} A {show(b - 0.1)} AÑOS', 'members': [c['iso'] for c in mem]})
    intro = f'Entre {nw(a)} y {nw(b)} años:'
    run, k = [], 0
    def flush(last):
        global k, intro
        if not run: return
        lid = f'{bid}_{k}'; k += 1
        segs = ([intro] if intro else []) + [c['say'] + ('.' if (j == len(run) - 1) else ',') for j, c in enumerate(run)]
        for j, c in enumerate(run): c['lid'] = lid; c['seg'] = j + (1 if intro else 0)
        intro = None
        add(lid, '|'.join(segs)); run.clear()
    for c in mem:
        c['blk'] = bid; countries.append(c)
        if c['iso'] in MIDX:
            flush(False)
            if intro: add(f'{bid}_{k}', intro); k += 1; intro = None
            c['lid'] = 'x_' + c['iso']; c['seg'] = 0; nm_, rest_ = MIDX[c['iso']].split(': ', 1) if ': ' in MIDX[c['iso']] else (MIDX[c['iso']].split('...')[0], MIDX[c['iso']].split('...', 1)[1].strip()); add('x_' + c['iso'], f"{nm_}.|{rest_[0].upper() + rest_[1:]}")
        elif c['iso'] in BALL:
            run.append(c); flush(False)
        else: run.append(c)
        if c['iso'] in BALL: add('c_' + c['iso'], BALL[c['iso']][0], BALL[c['iso']][1], c['iso'])
    flush(True)
    for c in mem: specials_for(c['iso'])
for c in cobj[len(cobj) - NT:]: solo(c)
for i, tx in FINAL: add(i, tx)
cnt = [0] * 4
for c in countries: cnt[c['cat']] += 1
def ns(n): return nw(n)[:-1] if nw(n).endswith('uno') else nw(n)
END = [('e1', 'Y este es el resultado final.'),
       ('e2', f'Menos de sesenta y cinco años:|{ns(cnt[0])} países.|Menos de setenta y cinco:|{ns(cnt[1]).replace(' un', ' uno') if ns(cnt[1]).endswith(' un') else ns(cnt[1])}.|Menos de ochenta:|{ns(cnt[2]).replace(' un', ' uno') if ns(cnt[2]).endswith(' un') else ns(cnt[2])}.|Y ochenta o más:|{ns(cnt[3]).replace(' un', ' uno') if ns(cnt[3]).endswith(' un') else ns(cnt[3])}.'),
       ('e3', '¿Cuántos años se vive en tu país?|Te leo en los comentarios.')]
for i, tx in END: add(i, tx)
assert len(countries) == 197 and len({c['iso'] for c in countries}) == 197
json.dump({'order': order, 'lines': lines, 'countries': countries, 'cats': cnt, 'groups': {}, 'blocks': blocks,
           'specials': [{k: v for k, v in sp.items() if k != 'lines'} | {'ids': [l[0] for l in sp['lines']]} for sp in SPECIALS]},
          open('/home/claude/ev/data/script.json', 'w'), ensure_ascii=False, indent=1)
if __name__ == '__main__':
    print(len(countries), 'países', len(order), 'líneas', sum(len(lines[i]['text']) for i in order), 'caracteres', cnt, len(blocks), 'bloques')
