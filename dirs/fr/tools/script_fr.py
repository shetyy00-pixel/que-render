"""Guion de "¿Qué país tiene más fronteras?" (prueba de 2 minutos: gancho + Europa occidental y nórdica).
Vecinos = países soberanos con frontera terrestre (contando territorios de ultramar, como en la lista de Wikipedia)."""
import json
NARR = 'em_alex'
# iso, nombre, nº vecinos, vecinos [(iso a iluminar o None, etiqueta, (lon, lat) o None, palabra que lo dice)], texto (segmentos separados por |)
C = [
 ('ESP', 'España', 5, [('PRT', 'Portugal', None, 'portugal'), ('FRA', 'Francia', None, 'francia'), ('AND', 'Andorra', None, 'andorra'),
                      ('GBR', 'Reino Unido (Gibraltar)', (-5.35, 36.14), 'reino'), ('MAR', 'Marruecos (Melilla)', (-2.94, 35.29), 'marruecos')],
  'España:|cinco vecinos.|Portugal, Francia y Andorra...|y dos sorpresas:|Reino Unido, por Gibraltar,|y Marruecos, por Ceuta y Melilla.'),
 ('PRT', 'Portugal', 1, [('ESP', 'España', None, 'españa')], 'Portugal:|solo uno, España.'),
 ('AND', 'Andorra', 2, [('ESP', 'España', None, 'españa'), ('FRA', 'Francia', None, 'francia')], 'Andorra:|dos, España y Francia.'),
 ('FRA', 'Francia', 8, [('ESP', 'España', None, None), ('AND', 'Andorra', None, None), ('MCO', 'Mónaco', None, None), ('ITA', 'Italia', None, None),
                       ('CHE', 'Suiza', None, None), ('DEU', 'Alemania', None, None), ('LUX', 'Luxemburgo', None, None), ('BEL', 'Bélgica', None, None)],
  'Francia:|ocho vecinos en Europa.'),
 ('MCO', 'Mónaco', 1, [('FRA', 'Francia', None, 'francia')], 'Mónaco:|uno, Francia,|que lo rodea por completo.'),
 ('GBR', 'Reino Unido', 3, [('IRL', 'Irlanda', None, 'irlanda'), ('ESP', 'España (Gibraltar)', (-5.35, 36.14), 'españa'), ('CYP', 'Chipre', None, 'chipre')],
  'Reino Unido:|tres.|Irlanda,|España, por Gibraltar,|y Chipre, por sus bases militares.'),
 ('IRL', 'Irlanda', 1, [('GBR', 'Reino Unido', (-7.0, 54.6), 'reino')], 'Irlanda:|uno, Reino Unido.'),
 ('ISL', 'Islandia', 0, [], 'Islandia:|cero.|Es una isla en mitad del Atlántico.'),
 ('NOR', 'Noruega', 3, [('SWE', 'Suecia', None, 'suecia'), ('FIN', 'Finlandia', None, 'finlandia'), ('RUS', 'Rusia', (31.5, 69.0), 'rusia')],
  'Noruega:|tres, Suecia, Finlandia y Rusia.'),
 ('SWE', 'Suecia', 2, [('NOR', 'Noruega', None, 'noruega'), ('FIN', 'Finlandia', None, 'finlandia')], 'Suecia:|dos, Noruega y Finlandia.'),
 ('FIN', 'Finlandia', 3, [('SWE', 'Suecia', None, 'suecia'), ('NOR', 'Noruega', None, 'noruega'), ('RUS', 'Rusia', (33.0, 63.0), 'rusia')],
  'Finlandia:|tres, Suecia, Noruega y Rusia.'),
 ('DNK', 'Dinamarca', 2, [('DEU', 'Alemania', None, 'alemania'), ('CAN', 'Canadá', None, 'canadá')], 'Dinamarca:|dos.|Alemania...|y Canadá.'),
]
# países que vienen después (solo para la lista de la derecha)
NEXT = [('NLD', 'Países Bajos'), ('BEL', 'Bélgica'), ('LUX', 'Luxemburgo'), ('DEU', 'Alemania'), ('CHE', 'Suiza'), ('LIE', 'Liechtenstein'), ('AUT', 'Austria'), ('ITA', 'Italia'), ('SMR', 'San Marino'), ('VAT', 'Vaticano')]
BALL = {'PRT': ('¡Solo uno... pero qué vecino!', 'ef_dora'), 'ISL': ('¿Vecinos? Aquí solo tenemos volcanes.', 'em_santa')}
SPECIALS = [
 {'id': 'spA', 'after': 'FRA', 'type': 'overseas', 'lines': [
   ('spAa', 'Pero espera,|porque Francia tiene trozos repartidos por todo el mundo.'),
   ('spAb', 'En Sudamérica,|la Guayana Francesa hace frontera con Brasil|y con Surinam.'),
   ('spAc', 'Y en el Caribe,|la isla de San Martín está partida entre Francia|y Países Bajos.'),
   ('spAd', 'Así que Francia tiene, en realidad,|once vecinos.|¡Y su frontera más larga es con Brasil!')]},
 {'id': 'spB', 'after': 'DNK', 'type': 'whisky', 'lines': [
   ('spBa', '¿Canadá?|Sí.|Entre Groenlandia y Canadá hay una isla diminuta:|la isla Hans.'),
   ('spBb', 'Durante décadas,|los dos países se la disputaron dejando botellas:|whisky canadiense|y licor danés.'),
   ('spBc', 'En dos mil veintidós|decidieron partirla por la mitad...|y nació una frontera terrestre de poco más de un kilómetro.')]},
]
HOOK = [('h1', 'Hay países sin un solo vecino...|y otros que tienen más de diez.'),
        ('h2', 'Hoy vamos país por país|a contar cuántos vecinos tiene cada uno.'),
        ('h3', 'Ninguno.|De uno a tres.|De cuatro a seis.|O siete o más.'),
        ('h4', 'Y ojo, que hay fronteras muy raras:|una con Brasil...|y otra que nació de una guerra de whisky.|¡Empezamos!')]
def cat(n): return 0 if n == 0 else 1 if n <= 3 else 2 if n <= 6 else 3
lines, order, countries = {}, [], []
def add(i, text, voice=NARR, who=None):
    lines[i] = {'id': i, 'text': text.replace('|', ' '), 'segs': text.split('|'), 'voice': voice, 'who': who}; order.append(i)
for i, tx in HOOK: add(i, tx)
for iso, name, n, nb, tx in C:
    countries.append({'iso': iso, 'name': name, 'region': 'EUROPA', 'n': n, 'cat': cat(n), 'nb': nb})
    add('n_' + iso, tx)
    if iso in BALL: add('c_' + iso, BALL[iso][0], BALL[iso][1], iso)
    for sp in SPECIALS:
        if sp['after'] == iso:
            for lid, t in sp['lines']: add(lid, t)
countries[3]['n_total'] = 11
json.dump({'order': order, 'lines': lines, 'countries': countries, 'next': NEXT,
           'specials': [{k: v for k, v in sp.items() if k != 'lines'} | {'ids': [l[0] for l in sp['lines']]} for sp in SPECIALS]},
          open('/home/claude/fr/data/script.json', 'w'), ensure_ascii=False, indent=1)
if __name__ == '__main__':
    print(len(countries), 'países', len(order), 'líneas', sum(len(lines[i]['text']) for i in order), 'caracteres')
