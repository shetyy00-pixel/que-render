"""Guion de "¿Qué exporta cada país de Latinoamérica?" (vídeo largo, 33 países).
Datos: OEC / BACI 2023 (exportación nº1 de cada país por valor, HS4). Escribe data/script.json"""
import json, sys
sys.path.insert(0, '/home/claude/qt/tools'); import countries_all as C
NARR, BALLM = 'em_alex', 'em_santa'
# producto: código -> (nombre en pantalla, palabra clave en la voz, categoría)
P = {'CAR': ('COCHES', 'coches', 3), 'BAN': ('PLÁTANOS', 'plátanos', 2), 'SUG': ('AZÚCAR', 'azúcar', 2), 'TSH': ('CAMISETAS', 'camisetas', 3),
     'GLD': ('ORO', 'oro', 1), 'MED': ('MATERIAL MÉDICO', 'material', 3), 'CU': ('COBRE', 'cobre', 1), 'CIG': ('PUROS', 'puros', 2),
     'FUE': ('COMBUSTIBLE', 'combustible', 0), 'GAS': ('GAS NATURAL', 'gas', 0), 'OIL': ('PETRÓLEO', 'petróleo', 0), 'SOY': ('SOJA', 'soja', 2),
     'SML': ('HARINA DE SOJA', 'harina', 2), 'PUL': ('CELULOSA', 'celulosa', 2), 'TUR': ('TURISMO', 'turismo', 4),
     # solo para gancho y escenas
     'CAF': ('CAFÉ', 'café', 2), 'AVO': ('AGUACATE', 'aguacate', 2), 'BEE': ('CERVEZA', 'cerveza', 3), 'CHE': ('CEREZAS', 'cerezas', 2),
     'BAT': ('LITIO', 'litio', 1), 'ORA': ('ZUMO DE NARANJA', 'naranja', 2), 'MEA': ('CARNE DE VACA', 'carne', 2), 'CHK': ('POLLO', 'pollo', 2),
     'IRN': ('HIERRO', 'hierro', 1), 'AIR': ('AVIONES', 'aviones', 3), 'CAR2': ('CAMIONETAS', 'camionetas', 3)}
CAT = [('PETRÓLEO Y GAS', 'crudo, gas, combustible'), ('MINERÍA', 'cobre y oro'), ('CAMPO', 'soja, plátano, azúcar...'),
       ('FÁBRICAS', 'coches, ropa, material médico'), ('TURISMO', 'islas del Caribe')]
# país -> (producto, valor en millones de USD 2023)
DATA = {'MEX': ('CAR', 63133), 'GTM': ('BAN', 1534), 'BLZ': ('SUG', 103), 'SLV': ('TSH', 692), 'HND': ('TSH', 1613), 'NIC': ('GLD', 1253),
        'CRI': ('MED', 6145), 'PAN': ('CU', 2977), 'CUB': ('CIG', 370), 'JAM': ('FUE', 664), 'HTI': ('TSH', 420), 'DOM': ('MED', 2177),
        'TTO': ('GAS', 3720), 'COL': ('OIL', 13084), 'VEN': ('OIL', 4045), 'GUY': ('OIL', 13332), 'SUR': ('GLD', 1867), 'ECU': ('OIL', 12990),
        'PER': ('CU', 19859), 'BOL': ('GLD', 2496), 'CHL': ('CU', 24153), 'ARG': ('SML', 8489), 'URY': ('PUL', 2289), 'PRY': ('SOY', 3295),
        'BRA': ('SOY', 53197)}
for i in ('BHS', 'BRB', 'ATG', 'DMA', 'GRD', 'KNA', 'LCA', 'VCT'): DATA[i] = ('TUR', None)
NAME = {i: n for _, cs in C.REGIONS for i, n, _ in cs}
NAME.update({'VCT': 'San Vicente', 'KNA': 'San Cristóbal y Nieves', 'DOM': 'Rep. Dominicana'})
SAYN = {'DOM': 'República Dominicana', 'VCT': 'San Vicente'}
# ----------------------------------------------------------------- plan
# ('c', iso, [frases tras el producto], dato (palabra, CHIP), bolita) · ('b', id, título, intro, [(iso, frase)]) · ('g', id, título, [frases], [isos])
# ('s', id, tipo, título, [frases])
PLAN = [
 ('NORTEAMÉRICA Y CENTROAMÉRICA', [
  ('c', 'MEX', ['Más de sesenta y tres mil millones de dólares en un año, casi todos rumbo a Estados Unidos.',
                'Detrás vienen piezas de coche, camiones, petróleo y ordenadores.',
                '¿Y el aguacate y la cerveza?', 'México es el número uno del mundo en los dos...', 'pero al lado de los coches, son calderilla.'],
   ('aguacate', 'Nº 1 EN AGUACATE Y CERVEZA'), '¡Oye, que la chela también cuenta, güey!'),
  ('c', 'GTM', ['Más de mil quinientos millones, por delante del café.',
                'Y un dato que casi nadie sabe:', 'Guatemala es el mayor exportador de cardamomo del mundo, la especia del café árabe.'],
   ('cardamomo', 'Nº 1 EN CARDAMOMO'), None),
  ('b', 'r_CAM', 'RÁFAGA CENTROAMERICANA', 'Ráfaga centroamericana:', [('BLZ', 'Belice, azúcar.'), ('SLV', 'Y El Salvador, camisetas.')]),
  ('c', 'HND', ['Mira la etiqueta de la que llevas puesta: a lo mejor pone Honduras.',
                'Son mil seiscientos millones, y el café se queda segundo por muy poco.'], ('etiqueta', 'MIRA TU ETIQUETA'), None, 'Honduras: más camisetas.'),
  ('c', 'NIC', ['Mil doscientos cincuenta millones de dólares, más que el café y los puros juntos.'], ('juntos', 'MÁS QUE CAFÉ + PUROS'), None),
  ('c', 'CRI', ['Más de seis mil millones en válvulas, catéteres y prótesis.',
                'Un país más pequeño que Aragón fabrica lo que usan los hospitales de medio mundo.',
                'Y de postre:', 'es el mayor exportador de piña del planeta.'], ('piña', 'Nº 1 EN PIÑA'), None),
  ('c', 'PAN', ['Casi tres mil millones...', 'de una sola mina,', 'que se cerró a finales de dos mil veintitrés tras unas protestas enormes.'],
   ('cerró', 'MINA CERRADA EN 2023'), None)]),
 ('EL CARIBE', [
  ('c', 'CUB', ['Trescientos setenta millones de dólares: lo que más vende al mundo.'], None, None),
  ('b', 'r_ANT', 'RÁFAGA DE LAS ANTILLAS', 'Ráfaga de las Antillas:', [('JAM', 'Jamaica, combustible.'), ('HTI', 'Y Haití, camisetas.')]),
  ('c', 'DOM', ['Dos mil doscientos millones.', 'Pero el dato bueno es otro...'], None, None),
  ('s', 'sp_puros', 'puros', '¿QUIÉN VENDE MÁS PUROS?',
   ['¿Quién vende más puros:', 'Cuba o República Dominicana?', 'Cuba:', 'trescientos setenta millones.',
    'República Dominicana:', 'más de mil cien millones.', '¡Tres veces más!']),
  ('c', 'TTO', ['Tres mil setecientos millones.', 'Y con ese gas fabrica amoníaco para fertilizantes:',
                'es uno de los mayores exportadores de amoníaco del mundo.'], ('amoníaco', 'GIGANTE DEL AMONÍACO'), None),
  ('g', 'g_TUR', 'VIVEN DEL TURISMO',
   ['Y en el resto de islas del Caribe, lo que más venden no cabe en un barco:', 'el turismo.',
    'Bahamas, Barbados, Antigua y Barbuda, Dominica, Granada, San Cristóbal y Nieves, Santa Lucía y San Vicente.',
    'De lo que sí va en barco, destacan el ron de Barbados...', 'y la nuez moscada de Granada, que la lleva hasta en la bandera.'],
   ['BHS', 'BRB', 'ATG', 'DMA', 'GRD', 'KNA', 'LCA', 'VCT'])]),
 ('SUDAMÉRICA', [
  ('c', 'COL', ['Trece mil millones.', 'Después, carbón.', 'Después, oro.', 'Y el café...', 'llega cuarto.',
                'Eso sí:', 'Colombia es el segundo exportador de flores del mundo.', 'Si alguna vez has regalado rosas, puede que vinieran de Bogotá.'],
   ('cuarto', 'EL CAFÉ, 4º'), None),
  ('c', 'VEN', ['Tiene las mayores reservas del planeta...', 'pero en dos mil veintitrés solo vendió unos cuatro mil millones.'],
   ('reservas', 'MAYORES RESERVAS DEL MUNDO'), None),
  ('c', 'GUY', ['Y más de trece mil millones.', 'Lo increíble:', 'hasta dos mil diecinueve no sacaba ni una gota.',
                'En cuatro años, ya vende tres veces más que Venezuela.'], ('gota', '2019: NI UNA GOTA'), None, 'Guyana: también petróleo.'),
  ('c', 'SUR', ['Casi mil novecientos millones.'], None, None),
  ('c', 'ECU', ['Trece mil millones.', 'Pero ojo a lo que viene detrás:', 'camarón y plátano,', 'y en los dos es el número uno del mundo.',
                'Si te comes un plátano en Europa, lo más probable es que sea ecuatoriano.'], ('camarón', 'Nº 1 EN CAMARÓN Y PLÁTANO'), None),
  ('c', 'PER', ['Casi veinte mil millones solo en mineral:', 'es el tercer productor del mundo.',
                'Y en la fruta, número uno en arándanos...', 'cuando hace quince años casi no exportaba ninguno.'], ('arándanos', 'Nº 1 EN ARÁNDANOS'), None),
  ('c', 'BOL', ['Dos mil quinientos millones.', 'El oro ya ha adelantado al gas natural, que durante años fue lo que más vendía.'],
   ('adelantado', 'ADELANTA AL GAS'), None),
  ('c', 'CHL', ['Más de cuarenta y un mil millones entre mineral y cobre refinado:', 'es el mayor productor del mundo,',
                'casi uno de cada cuatro kilos de cobre del planeta.', 'Y además:', 'litio, salmón y cerezas.',
                'El noventa por ciento de sus cerezas acaba en China, para el Año Nuevo chino.'], ('cerezas', '90 % DE SUS CEREZAS, A CHINA'), None),
  ('c', 'ARG', ['Ocho mil quinientos millones, y es el mayor exportador del mundo.', 'Después, maíz...',
                'y camionetas:', 'muchas pick-ups de Sudamérica salen de fábricas argentinas.'], ('camionetas', 'PICK-UPS MADE IN ARGENTINA'),
   '¡Che, y el asado? ¡El mejor del mundo, eh!'),
  ('s', 'sp_litio', 'litio', 'EL TRIÁNGULO DEL LITIO',
   ['¿Sabías que...', 'entre Chile, Argentina y Bolivia está cerca de la mitad de todo el litio conocido del planeta?',
    'Sin él, no hay baterías para móviles ni coches eléctricos.']),
  ('c', 'URY', ['La pasta para hacer papel.', 'Dos mil trescientos millones, y ya supera a la carne de vaca.',
                'Eso sí:', 'en Uruguay hay más de tres vacas por cada habitante.'], ('vacas', '+3 VACAS POR HABITANTE'), None),
  ('c', 'PRY', ['Tres mil trescientos millones.', 'Y lo segundo es muy raro:', 'electricidad.',
                'Paraguay vende a Brasil la luz que le sobra de Itaipú, una de las presas más grandes del mundo.'], ('electricidad', 'VENDE LUZ A BRASIL'), None),
  ('c', 'BRA', ['Cincuenta y tres mil millones de dólares, la mayor exportación de toda Sudamérica.',
                'Más de la mitad de la soja que se vende en el mundo es brasileña.'], ('mitad', '+50 % DE LA SOJA DEL MUNDO'), None, 'Y Brasil: soja.'),
  ('s', 'sp_brasil', 'brasil', 'EL SUPERMERCADO DEL MUNDO',
   ['Y no solo soja:', 'Brasil es el número uno del mundo en café,', 'azúcar,', 'zumo de naranja,', 'carne de vaca', 'y pollo.',
    'Y vende hierro,', 'petróleo...', 'y hasta aviones:', 'Embraer es el tercer fabricante de aviones comerciales del mundo.'])]),
]
# ranking: las 10 exportaciones nº1 más grandes (OEC 2023)
RANK = [('MEX', 'CAR', 63133), ('BRA', 'SOY', 53197), ('CHL', 'CU', 24153), ('PER', 'CU', 19859), ('GUY', 'OIL', 13332),
        ('COL', 'OIL', 13084), ('ECU', 'OIL', 12990), ('ARG', 'SML', 8489), ('CRI', 'MED', 6145), ('VEN', 'OIL', 4045)]
# ----------------------------------------------------------------- textos
lines, order, items = {}, [], []
def add(i, segs, voice=NARR, who=None, **kw):
    segs = [s for s in segs if s.strip()]
    lines[i] = {'id': i, 'text': ' '.join(segs), 'say': ' '.join(segs), 'segs': segs, 'voice': voice, 'who': who, **kw}; order.append(i)
HOOK = [('h1', ['¿Qué exporta cada país de Latinoamérica?']),
        ('h2', ['El café de tu desayuno,', 'el cobre de tu móvil,', 'el coche de tu garaje...', 'muchas de las cosas que tienes en casa salen de aquí.']),
        ('h3', ['Y te adelanto algo:', 'lo que más vende Colombia al mundo...', 'no es el café.']),
        ('h4', ['Hoy vamos país por país, con los datos reales.', '¡Empezamos!'])]
for i, s in HOOK: add(i, s)
for reg, plan in PLAN:
    for e in plan:
        if e[0] == 'c':
            iso, extra, fact, ball = e[1], e[2], e[3], e[4]; p, v = DATA[iso]
            head = e[5] if len(e) > 5 else f'{SAYN.get(iso, NAME[iso])}: {P[p][1]}.'
            add('n_' + iso, [head] + extra)
            items.append({'kind': 'c', 'id': 'n_' + iso, 'iso': iso, 'region': reg, 'name': NAME[iso], 'p': p, 'v': v, 'key': P[p][1],
                          'fact': fact[0] if fact else None, 'chip': fact[1] if fact else None})
            if ball: add('c_' + iso, [ball], BALLM, iso)
        elif e[0] == 'b':
            _, bid, title, intro, mem = e
            add(bid, [intro] + [s for _, s in mem])
            items.append({'kind': 'b', 'id': bid, 'region': reg, 'title': title,
                          'mem': [{'iso': iso, 'name': NAME[iso], 'key': max(SAYN.get(iso, NAME[iso]).split(), key=len), 'p': DATA[iso][0], 'v': DATA[iso][1],
                                   'pkey': P[DATA[iso][0]][1]} for iso, _ in mem]})
        elif e[0] == 'g':
            _, gid, title, segs, isos = e; add(gid, segs)
            items.append({'kind': 'g', 'id': gid, 'region': reg, 'title': title, 'p': DATA[isos[0]][0],
                          'mem': [{'iso': iso, 'name': NAME[iso], 'key': max(SAYN.get(iso, NAME[iso]).split(), key=len)} for iso in isos]})
        else:
            _, sid, typ, title, segs = e; add(sid, segs)
            items.append({'kind': 's', 'id': sid, 'region': reg, 'type': typ, 'title': title})
NUMR = ['diez', 'nueve', 'ocho', 'siete', 'seis', 'cinco', 'cuatro', 'tres', 'dos', 'uno']
rk = ['Y ahora, el ranking:', 'las diez exportaciones más grandes de Latinoamérica.']
for j in range(9, -1, -1):
    iso, p, v = RANK[j]; pre = 'Número diez:' if j == 9 else ('Y el número uno...' if j == 0 else f'{NUMR[9 - j].capitalize()}:')
    rk.append(f'{pre} {SAYN.get(iso, NAME[iso])}, {P[p][1] if p != "SML" else "harina de soja"}.')
rk.append('Cuatro de las diez son petróleo.')
add('sp_rank', rk); items.append({'kind': 's', 'id': 'sp_rank', 'region': 'SUDAMÉRICA', 'type': 'rank', 'title': 'EL RANKING'})
cats = [0] * 5
for iso, (p, v) in DATA.items(): cats[P[p][2]] += 1
add('e1', ['Y este es el resultado final.'])
add('e2', ['Petróleo y gas:', 'seis países.', 'Minería:', 'seis.', 'Campo:', 'siete.', 'Fábricas:', 'seis.', 'Y turismo:', 'ocho.'])
assert cats == [6, 6, 7, 6, 8], cats
add('e3', ['¿Y tu país?', '¿Sabías lo que más vende?', 'Te leo en los comentarios.'])
seen = [x['iso'] for x in items if x['kind'] == 'c'] + [m['iso'] for x in items if x['kind'] in 'bg' for m in x['mem']]
assert len(seen) == len(set(seen)) == 33, (len(seen), set(DATA) - set(seen))
json.dump({'order': order, 'lines': lines, 'items': items, 'cat': cats, 'players': P, 'catdef': CAT, 'rank': RANK},
          open('/home/claude/lx/data/script.json', 'w'), ensure_ascii=False, indent=1)
print(len(order), 'líneas', sum(len(lines[i]['text'].split()) for i in order), 'palabras', cats)
