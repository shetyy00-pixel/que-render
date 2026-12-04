"""Guion de "¿Qué país tiene más fronteras?" (prueba de 2 minutos: gancho + Europa occidental y nórdica).
Vecinos = países soberanos con frontera terrestre (contando territorios de ultramar, como en la lista de Wikipedia)."""
import json
NARR = 'em_alex'
# iso, nombre, nº vecinos, vecinos [(iso a iluminar o None, etiqueta, (lon, lat) o None, palabra que lo dice)], texto (segmentos separados por |)
C = [
 ('ESP', 'España', 5, [('PRT', 'Portugal', None, None), ('FRA', 'Francia', None, None), ('AND', 'Andorra', None, None),
                      ('GBR', 'Reino Unido (Gibraltar)', (-5.35, 36.14), 'reino'), ('MAR', 'Marruecos (Melilla)', (-2.94, 35.29), 'marruecos')],
  'España:|cinco.|Y dos son sorpresa:|Reino Unido, por Gibraltar,|y Marruecos, por Ceuta y Melilla.'),
 ('PRT', 'Portugal', 1, [('ESP', 'España', None, None)], 'Portugal:|uno.'),
 ('AND', 'Andorra', 2, [('ESP', 'España', None, None), ('FRA', 'Francia', None, None)], 'Andorra:|dos.'),
 ('FRA', 'Francia', 8, [('ESP', 'España', None, None), ('AND', 'Andorra', None, None), ('MCO', 'Mónaco', None, None), ('ITA', 'Italia', None, None),
                       ('CHE', 'Suiza', None, None), ('DEU', 'Alemania', None, None), ('LUX', 'Luxemburgo', None, None), ('BEL', 'Bélgica', None, None)],
  'Francia:|ocho...|o eso parece.'),
 ('MCO', 'Mónaco', 1, [('FRA', 'Francia', None, None)], 'Mónaco:|uno.|Francia lo rodea por completo.'),
 ('GBR', 'Reino Unido', 3, [('IRL', 'Irlanda', None, None), ('ESP', 'España (Gibraltar)', (-5.35, 36.14), None), ('CYP', 'Chipre', None, 'chipre')],
  'Reino Unido:|tres.|Y uno está en el Mediterráneo:|Chipre, por sus bases militares.'),
 ('IRL', 'Irlanda', 1, [('GBR', 'Reino Unido', (-7.0, 54.6), None)], 'Irlanda:|uno.'),
 ('ISL', 'Islandia', 0, [], 'Islandia:|cero.'),
 ('NOR', 'Noruega', 3, [('SWE', 'Suecia', None, None), ('FIN', 'Finlandia', None, None), ('RUS', 'Rusia', (31.5, 69.0), None)], 'Noruega:|tres.'),
 ('SWE', 'Suecia', 2, [('NOR', 'Noruega', None, None), ('FIN', 'Finlandia', None, None)], 'Suecia:|dos.'),
 ('FIN', 'Finlandia', 3, [('SWE', 'Suecia', None, None), ('NOR', 'Noruega', None, None), ('RUS', 'Rusia', (33.0, 63.0), None)], 'Finlandia:|tres.'),
 ('DNK', 'Dinamarca', 2, [('DEU', 'Alemania', None, None), ('CAN', 'Canadá', None, 'canadá')], 'Dinamarca:|dos.|Alemania...|y Canadá.'),
 ('DEU', 'Alemania', 9, [('DNK', 'Dinamarca', None, None), ('POL', 'Polonia', None, None), ('CZE', 'Chequia', None, None), ('AUT', 'Austria', None, None),
                        ('CHE', 'Suiza', None, None), ('FRA', 'Francia', None, None), ('LUX', 'Luxemburgo', None, None), ('BEL', 'Bélgica', None, None), ('NLD', 'Países Bajos', None, None)],
  'Alemania:|nueve.|¡Nadie en Europa central tiene más!'),
]
NEXT = [('NLD', 'Países Bajos'), ('BEL', 'Bélgica'), ('LUX', 'Luxemburgo'), ('CHE', 'Suiza'), ('LIE', 'Liechtenstein'), ('AUT', 'Austria'), ('ITA', 'Italia'), ('SMR', 'San Marino'), ('VAT', 'Vaticano'), ('MLT', 'Malta')]
BALL = {'PRT': ('¡Solo uno... pero qué vecino!', 'ef_dora'), 'ISL': ('¿Vecinos? Aquí solo tenemos volcanes.', 'em_santa')}
SPECIALS = [
 {'id': 'spA', 'after': 'FRA', 'type': 'overseas', 'lines': [
   ('spAa', 'Francia tiene territorios por todo el mundo.|Y uno está en Sudamérica:|la Guayana Francesa.'),
   ('spAb', 'Así que Francia limita con Brasil...|y con Surinam.'),
   ('spAc', 'Y en el Caribe comparte una isla,|San Martín,|con Países Bajos.'),
   ('spAd', 'Total:|once vecinos.|Y su frontera más larga no es con España...|¡es con Brasil!')]},
 {'id': 'spB', 'after': 'DNK', 'type': 'whisky', 'lines': [
   ('spBa', '¿Canadá?|Entre Canadá y Groenlandia, que es danesa,|hay una isla diminuta:|la isla Hans.'),
   ('spBb', 'Los dos países decían que era suya.|En mil novecientos ochenta y cuatro,|unos soldados canadienses clavaron su bandera...|y dejaron una botella de whisky.'),
   ('spBc', 'Poco después llegó un ministro danés,|cambió la bandera|y dejó una botella de licor con una nota:|«Bienvenidos a la isla danesa».'),
   ('spBd', 'Y así estuvieron casi cuarenta años,|dejándose botellas el uno al otro.|Hasta que en dos mil veintidós|partieron la isla por la mitad.')]},
]
HOOK = [('h1', 'Hay dos países que tocan a catorce países a la vez...|y otros que no tocan a ninguno.'),
        ('h2', 'Hoy contamos los vecinos|de cada país del mundo.'),
        ('h3', 'Ninguno.|De uno a tres.|De cuatro a seis.|O siete o más.'),
        ('h4', '¿Cuál ganará?|Y ojo: hay un país europeo que limita con Brasil...|y una isla por la que dos países se pelearon con botellas.|¡Vamos!')]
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
