"""Guion de "La esperanza de vida de cada país" (vídeo largo, de menor a mayor).
Datos: ONU, World Population Prospects 2024, proyección 2026 (data/ranking.json). Escribe data/script.json"""
import json, sys
from num2words import num2words
NARR = 'em_alex'
R = json.load(open('/home/claude/ev/data/ranking.json'))   # [valor, iso, nombre, región, año, fuente] ordenado de menor a mayor
SAY_NAME = {'COD': 'República Democrática del Congo', 'VCT': 'San Vicente y las Granadinas', 'KNA': 'San Cristóbal y Nieves'}
SHOW_NAME = {'COD': 'R. D. del Congo'}
CATS_LIM = [65, 75, 80]
def cat(v): v = round(v, 1); return 0 if v < 65 else 1 if v < 75 else 2 if v < 80 else 3
def say(v):
    v = round(v, 1); e = int(v); d = int(round((v - e) * 10))
    return num2words(e, lang='es') + ('' if d == 0 else ' coma ' + num2words(d, lang='es'))
def show(v): return f'{v:.1f}'.replace('.', ',')
EXTRA = {
 'NGA': 'El país donde menos se vive del mundo.',
 'NRU': 'Y es uno de los países con más obesidad del mundo.',
 'HTI': 'El más bajo de toda América.',
 'AFG': 'El más bajo de Asia.',
 'BOL': 'El más bajo de Sudamérica.',
 'MDA': 'El más bajo de Europa.',
 'SLV': 'El más bajo de Centroamérica.',
 'PRK': 'Más de diez años menos que Corea del Sur.',
 'TUN': 'El más alto de África.',
 'CHN': 'Ya casi alcanza a Estados Unidos.',
 'USA': 'El país más rico del mundo...|y aun así, cuarenta y cinco países viven más.',
 'CHL': 'El más alto de Sudamérica.',
 'CAN': 'El más alto de América.',
 'VAT': 'Aunque allí casi no nacen niños.',
 'AUS': 'El más alto de Oceanía.',
 'SMR': '¡Segundo del mundo!',
 'MCO': '¡El país donde más se vive del mundo!',
}
EXTRA2 = {   # datos curiosos añadidos (tomas sueltas que se insertan tras el país)
 'TCD': 'Y es el país con más hijos por mujer del mundo: casi seis.',
 'LSO': 'Y uno de cada cinco adultos tiene VIH.',
 'NER': 'La mitad de su gente tiene menos de dieciséis años.',
 'KEN': 'La tierra de los grandes corredores de fondo.',
 'MDG': 'Y la mayoría de sus animales solo viven allí.',
 'PNG': 'Y allí se hablan más de ochocientas lenguas.',
 'KIR': 'El primer país del mundo en celebrar cada año nuevo.',
 'TUV': 'Y uno de los más amenazados por la subida del mar.',
 'ETH': 'El país donde nació el café.',
 'RWA': 'Allí las bolsas de plástico están prohibidas desde dos mil ocho.',
 'PHL': 'Un país de más de siete mil islas.',
 'IDN': 'Y el país con más islas del mundo: más de diecisiete mil.',
 'EGY': 'Y casi todos viven junto al Nilo.',
 'MNG': 'El país con menos gente por kilómetro cuadrado del mundo.',
 'JAM': 'La tierra de Usain Bolt.',
 'GTM': 'El corazón del mundo maya.',
 'SYC': 'El país con menos habitantes de África.',
 'BTN': 'El país que mide la felicidad de su gente.',
 'BRA': 'Y el que más Mundiales ha ganado: cinco.',
 'COL': 'El mayor productor de esmeraldas del mundo.',
 'PER': 'La tierra de Machu Picchu.',
 'URY': 'El primer campeón del mundo de fútbol, en mil novecientos treinta.',
 'CUB': 'Uno de los países con más médicos por habitante del mundo.',
 'PAN': 'Y por su canal pasan barcos de todo el mundo.',
 'MDV': 'El país más llano del mundo.',
 'NLD': 'Y la gente más alta del mundo.',
 'NZL': 'Donde hay más ovejas que personas.',
 'LUX': 'Uno de los países más ricos del mundo.',
 'ARE': 'Y nueve de cada diez habitantes son extranjeros.',
 'ISL': 'Un país sin ejército.',
 'SGP': 'Una ciudad que es un país entero.',
 'AND': 'Y su punto más bajo está a ochocientos cuarenta metros de altura.',
 'ITA': 'Y en Cerdeña hay pueblos llenos de centenarios.',
 'KOR': 'En mil novecientos sesenta se vivían cincuenta y cuatro años. ¡Hoy, treinta más!',
 'JPN': 'Y tiene casi cien mil personas de más de cien años.',
}
BALL = {'MEX': ('¡Pues a disfrutar cada año, güey!', 'em_santa'),
        'ARG': ('¡Es por el asado de los domingos, che!', 'em_santa'),
        'ESP': ('¡Será el jamón... y la siesta!', 'ef_dora'),
        'MCO': ('¡Aquí se vive bien... y mucho!', 'ef_dora')}
SPECIALS = [
 {'id': 'spA', 'after': 'NGA', 'type': 'child', 'badge': '¿POR QUÉ TAN POCO?', 'lines': [
   ('spAa', 'En Nigeria,|uno de cada diez niños muere antes de cumplir cinco años.|Por eso la media baja tanto.')]},
 {'id': 'spB', 'after': 'ZAF', 'type': 'hiv', 'badge': '¿SABÍAS QUE...?', 'lines': [
   ('spBa', 'Sudáfrica es el país con más personas con VIH del mundo:|casi ocho millones.')]},
 {'id': 'spC', 'after': 'IND', 'type': 'then', 'badge': 'ASÍ HA CAMBIADO', 'lines': [
   ('spCa', 'En mil novecientos sesenta,|en India se vivían cuarenta y cinco años.|Hoy, casi setenta y tres.')]},
 {'id': 'spD', 'after': 'RUS', 'type': 'gap', 'badge': 'ELLAS VIVEN MÁS', 'lines': [
   ('spDa', 'Y en Rusia, las mujeres viven casi doce años más que los hombres:|la mayor diferencia de Europa.')]},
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
SPA = {}
for sp in SPECIALS: SPA.setdefault(sp['after'], []).append(sp)
lines, order, countries = {}, [], []
def add(i, text, voice=NARR, who=None):
    lines[i] = {'id': i, 'text': text.replace('|', ' '), 'segs': [s for s in text.split('|') if s.strip()], 'voice': voice, 'who': who}; order.append(i)
for i, tx in HOOK: add(i, tx)
for k, (v, iso, nm, reg, yr, src) in enumerate(R):
    c = {'iso': iso, 'name': SHOW_NAME.get(iso, nm), 'region': reg, 'v': round(v, 1), 'vs': show(v), 'cat': cat(v), 'rank': k + 1}
    countries.append(c)
    ex = EXTRA.get(iso)
    num = say(v)
    if k == 0: num += ' años'
    add('n_' + iso, f'{SAY_NAME.get(iso, nm)}:|{num}.' + (f'|{ex}' if ex else ''))
    if iso in EXTRA2: add('x_' + iso, EXTRA2[iso])
    if iso in BALL: add('c_' + iso, BALL[iso][0], BALL[iso][1], iso)
    for sp in SPA.get(iso, []):
        for lid, t in sp['lines']: add(lid, t)
for i, tx in FINAL: add(i, tx)
cnt = [0] * 4
for c in countries: cnt[c['cat']] += 1
def ns(n): return num2words(n, lang='es').replace('uno', 'un') if n % 10 == 1 and n != 11 else num2words(n, lang='es')
END = [('e1', 'Y este es el resultado final.'),
       ('e2', f'Menos de sesenta y cinco años:|{ns(cnt[0])} países.|Menos de setenta y cinco:|{ns(cnt[1])}.|Menos de ochenta:|{ns(cnt[2])}.|Y ochenta o más:|{ns(cnt[3])}.'),
       ('e3', '¿Cuántos años se vive en tu país?|Te leo en los comentarios.')]
for i, tx in END: add(i, tx)
json.dump({'order': order, 'lines': lines, 'countries': countries, 'cats': cnt, 'groups': {},
           'specials': [{k: v for k, v in sp.items() if k != 'lines'} | {'ids': [l[0] for l in sp['lines']]} for sp in SPECIALS]},
          open('/home/claude/ev/data/script.json', 'w'), ensure_ascii=False, indent=1)
if __name__ == '__main__':
    print(len(countries), 'países', len(order), 'líneas', sum(len(lines[i]['text']) for i in order), 'caracteres', cnt)
