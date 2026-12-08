"""Guion v2 de "¿Qué exporta cada país de Latinoamérica?" (producto estrella + destinos).
Datos: OEC / BACI 2023. Escribe data/script.json"""
import json, sys
sys.path.insert(0, '/home/claude/qt/tools'); import countries_all as C
NARR, BALLM = 'em_alex', 'em_santa'
# producto: código (= foto fotos/<código>.png) -> (nombre en pantalla, palabra clave en la voz, categoría)
P = {'aguacate': ('AGUACATE', 'aguacates', 0), 'cerveza': ('CERVEZA', 'cerveza', 0), 'coche': ('COCHES', 'coches', 3),
     'platano': ('PLÁTANOS', 'plátanos', 0), 'cardamomo': ('CARDAMOMO', 'cardamomo', 0), 'azucar': ('AZÚCAR', 'azúcar', 0),
     'camiseta': ('CAMISETAS', 'camisetas', 3), 'cafe': ('CAFÉ', 'café', 0), 'oro': ('ORO', 'oro', 1), 'carne': ('CARNE DE VACA', 'carne', 0),
     'pina': ('PIÑA', 'piña', 0), 'medico': ('MATERIAL MÉDICO', 'material', 3), 'cobre': ('COBRE', 'cobre', 1), 'puro': ('PUROS', 'puros', 0),
     'ron': ('RON', 'ron', 0), 'alumina': ('ALÚMINA', 'alúmina', 1), 'gas': ('GAS NATURAL', 'gas', 2), 'amoniaco': ('AMONÍACO', 'amoníaco', 2),
     'flores': ('FLORES', 'flores', 0), 'petroleo': ('PETRÓLEO', 'petróleo', 2), 'camaron': ('CAMARONES', 'camarones', 0),
     'arandanos': ('UVAS Y ARÁNDANOS', 'fruta', 0), 'castana': ('CASTAÑAS', 'castañas', 0), 'cerezas': ('CEREZAS', 'cerezas', 0),
     'salmon': ('SALMÓN', 'salmón', 0), 'harina_soja': ('HARINA DE SOJA', 'harina', 0), 'celulosa': ('CELULOSA', 'celulosa', 3),
     'soja': ('SOJA', 'soja', 0), 'electricidad': ('ELECTRICIDAD', 'electricidad', 2), 'hierro': ('HIERRO', 'hierro', 1),
     'zumo': ('ZUMO DE NARANJA', 'naranja', 0), 'avion': ('AVIONES', 'aviones', 3), 'litio': ('LITIO', 'litio', 1),
     'playa': ('TURISMO', 'turismo', 4), 'pollo': ('POLLO', 'pollo', 0), 'nuez': ('NUEZ MOSCADA', 'nuez', 0)}
CAT = [('CAMPO', 'comida, bebida y tabaco'), ('MINERÍA', 'cobre, oro, alúmina'), ('PETRÓLEO Y GAS', 'crudo, gas, electricidad'),
       ('FÁBRICAS', 'ropa'), ('TURISMO', 'islas del Caribe')]
NAME = {i: n for _, cs in C.REGIONS for i, n, _ in cs}
NAME.update({'VCT': 'San Vicente', 'KNA': 'San Cristóbal y Nieves', 'DOM': 'Rep. Dominicana'})
SAYN = {'DOM': 'República Dominicana', 'VCT': 'San Vicente'}
# destinos: (iso, palabra clave)
US, CA, JP, DE, ES, IT, NL, CN, CH, KR = ('USA', 'unidos'), ('CAN', 'canadá'), ('JPN', 'japón'), ('DEU', 'alemania'), ('ESP', 'españa'), \
    ('ITA', 'italia'), ('NLD', 'países'), ('CHN', 'china'), ('CHE', 'suiza'), ('KOR', 'corea')
# ('c', iso, [productos], [frases], [grupos de destinos: (palabra tras la que empieza, [(iso, clave)])], dato (palabra, CHIP), bolita, {palabra: producto extra})
PLAN = [
 ('NORTEAMÉRICA Y CENTROAMÉRICA', [
  ('c', 'MEX', ['aguacate', 'cerveza'],
   ['México: aguacates...', 'y cerveza.', 'En los dos es el número uno del mundo.',
    'Vende más de cuatro mil millones de dólares en aguacate y fruta tropical,', 'y casi todo va a un solo sitio:', 'Estados Unidos.', 'Allí casi nueve de cada diez aguacates que se comen son mexicanos,', 'y el día de la Super Bowl se acaban en guacamole.', 'La mayoría sale de Michoacán, donde lo llaman el oro verde.',
    'Con la cerveza pasa lo mismo:', 'Corona y Modelo se beben en todo el planeta,', 'pero el gran cliente vuelve a ser Estados Unidos,',
    'y muy de lejos, Guatemala y Australia.', 'Y ojo:', 'si contamos el dinero, lo que más vende México son coches.',
    'Por el norte del país hay fábricas de casi todas las marcas.', 'Es el sexto exportador de coches del mundo,', 'y además de a Estados Unidos, los manda a Canadá y a Alemania.'],
   [('sitio', [US]), ('cliente', [US, ('GTM', 'guatemala'), ('AUS', 'australia')]), ('sexto', [US, CA, DE])],
   ('mundo', 'Nº 1 DEL MUNDO EN LOS DOS'), '¡Y el tequila también es nuestro, güey!', {'coches': 'coche'}),
  ('c', 'GTM', ['platano', 'cardamomo'],
   ['Guatemala: plátanos y cardamomo.', 'Los plátanos van casi todos a Estados Unidos y Canadá.', 'Si compras plátanos en Estados Unidos, hay muchas papeletas de que sean guatemaltecos.', 'Pero lo curioso es el cardamomo:',
    'Guatemala es el mayor exportador del mundo,', 'y casi nadie lo consume allí.', '¿A dónde va?',
    'A Arabia Saudí, Emiratos y Jordania,', 'porque es la especia que da sabor al café árabe.'],
   [('plátanos', [US, CA]), ('dónde', [('SAU', 'arabia'), ('ARE', 'emiratos'), ('JOR', 'jordania')])],
   ('mayor', 'Nº 1 DEL MUNDO EN CARDAMOMO'), None, {}),
  ('b', 'r_CAM', 'RÁFAGA CENTROAMERICANA', 'Ráfaga centroamericana:',
   [('BLZ', 'azucar', 'Belice, azúcar, rumbo a Reino Unido y España.'), ('SLV', 'camiseta', 'Y El Salvador, camisetas, casi todas para Estados Unidos.')]),
  ('c', 'HND', ['cafe', 'camiseta'],
   ['Honduras: café...', 'y camisetas.', 'Es el mayor productor de café de Centroamérica,', 'cultivado en las montañas por miles de pequeños productores.', 'Su café viaja a Estados Unidos, Alemania y Canadá.',
    'Y la camiseta que llevas puesta...', 'mira la etiqueta, que a lo mejor pone Honduras.'],
   [('viaja', [US, DE, CA])], ('etiqueta', 'MIRA TU ETIQUETA'), None, {}),
  ('c', 'NIC', ['oro', 'carne'],
   ['Nicaragua: oro y carne de vaca.', 'En pocos años el oro ha pasado por delante del café,', 'y hoy es lo que más vende.', 'El oro viaja a Estados Unidos, Canadá y Suiza.',
    'Y la carne, a Estados Unidos y a sus vecinos de Centroamérica.'],
   [('viaja', [US, CA, CH]), ('carne', [US, ('SLV', 'vecinos'), ('GTM', 'vecinos'), ('CRI', 'vecinos')])], None, None, {}),
  ('c', 'CRI', ['pina', 'medico'],
   ['Costa Rica: piña...', 'y material médico.', 'Es el mayor exportador de piña del planeta,',
    'y la manda a Estados Unidos, España, Italia y Países Bajos.', 'Y aunque no lo parezca, lo que más dinero le da son válvulas, catéteres y prótesis:',
    'más de seis mil millones al año,', 'para hospitales de Estados Unidos y Europa.'],
   [('manda', [US, ES, IT, NL]), ('hospitales', [US, NL, ('BEL', 'europa'), DE])], ('mayor', 'Nº 1 DEL MUNDO EN PIÑA'), None, {}),
  ('c', 'PAN', ['cobre'],
   ['Panamá: cobre.', 'Y esto es nuevo:', 'hace diez años Panamá casi no vendía cobre.', 'Casi tres mil millones, sobre todo para China y Japón...', 'de una sola mina,',
    'que se cerró a finales de dos mil veintitrés tras unas protestas enormes.',
    'Aunque lo que de verdad le da dinero a Panamá no cabe en un barco:', 'es el canal.'],
   [('millones', [CN, JP])], ('cerró', 'MINA CERRADA EN 2023'), None, {})]),
 ('EL CARIBE', [
  ('c', 'CUB', ['puro', 'ron'],
   ['Cuba: puros y ron.', 'Los habanos son los más famosos del mundo,', 'y todavía se lían a mano, hoja a hoja.', 'y viajan a Alemania, Suiza, España y Hong Kong.',
    'El ron, sobre todo a España.'],
   [('viajan', [DE, CH, ES, ('CHN', 'hong')]), ('ron', [ES])], None, None, {}),
  ('c', 'JAM', ['alumina'],
   ['Jamaica: alúmina,', 'el polvo blanco que sale de la bauxita y con el que se fabrica el aluminio.', '¿Y a dónde va?',
    'A Rusia, Letonia e Islandia,', 'que la convierten en aluminio.', 'Y Jamaica tiene otro tesoro:', 'el café Blue Mountain, uno de los más caros del mundo,', 'que va casi todo a Japón.'],
   [('dónde', [('RUS', 'rusia'), ('LVA', 'letonia'), ('ISL', 'islandia')]), ('caros', [JP])], ('blue', 'CAFÉ BLUE MOUNTAIN'), None, {'café': 'cafe'}),
  ('c', 'HTI', ['camiseta'], ['Haití: camisetas,', 'casi todas para Estados Unidos.', 'Las cosen en fábricas textiles junto a la capital,', 'y entran en Estados Unidos sin pagar aranceles.'], [('casi', [US])], None, None, {}),
  ('c', 'DOM', ['puro', 'medico'],
   ['República Dominicana: puros...', 'y material médico.', 'Y aquí viene el dato bueno...'], [], None, None, {}),
  ('s', 'sp_puros', 'puros', '¿QUIÉN VENDE MÁS PUROS?',
   ['¿Quién vende más puros:', 'Cuba o República Dominicana?', 'Cuba:', 'trescientos setenta millones.',
    'República Dominicana:', 'más de mil cien millones.', '¡Tres veces más!',
    'Y casi todos van a Estados Unidos,', 'donde los habanos están prohibidos por el embargo.']),
  ('c', 'TTO', ['gas', 'amoniaco'],
   ['Trinidad y Tobago: gas natural...', 'y amoníaco.', 'Su gas viaja en barco hasta Chile, Estados Unidos y Europa.',
    'Y con ese gas fabrica amoníaco para fertilizantes:', 'es el mayor exportador de amoníaco del mundo,',
    'y lo vende a Estados Unidos, Marruecos y México.'],
   [('barco', [('CHL', 'chile'), US, ('FRA', 'europa'), ('NLD', 'europa')]), ('vende', [US, ('MAR', 'marruecos'), ('MEX', 'méxico')])],
   ('mayor', 'Nº 1 DEL MUNDO EN AMONÍACO'), None, {}),
  ('g', 'g_TUR', 'VIVEN DEL TURISMO',
   ['Y en el resto de islas del Caribe, lo que más venden no cabe en un barco:', 'el turismo.',
    'Bahamas, Barbados, Antigua y Barbuda, Dominica, Granada, San Cristóbal y Nieves, Santa Lucía y San Vicente.',
    'De lo que sí va en barco, destacan el ron de Barbados...', 'y la nuez moscada de Granada, que la lleva hasta en la bandera.'],
   ['BHS', 'BRB', 'ATG', 'DMA', 'GRD', 'KNA', 'LCA', 'VCT'])]),
 ('SUDAMÉRICA', [
  ('c', 'COL', ['cafe', 'flores'],
   ['Colombia: café y flores.', 'Es el cuarto exportador de café del mundo,', 'y el segundo de flores, solo por detrás de los Países Bajos.',
    'El café colombiano crece en el Eje Cafetero, entre montañas,', 'y es tan famoso que tiene hasta su propio personaje: Juan Valdez.', 'Y aquí el cliente está clarísimo:', 'Estados Unidos.', 'Allí, la mayoría de las flores que se compran por San Valentín salen de Bogotá.',
    'El café va también a Canadá, Alemania y Japón.', 'Eso sí:', 'lo que más dinero le da a Colombia es el petróleo,',
    'que va a Estados Unidos, Panamá e India.'],
   [('clarísimo', [US]), ('también', [US, CA, DE, JP]), ('petróleo', [US, ('PAN', 'panamá'), ('IND', 'india')])],
   ('segundo', 'Nº 2 DEL MUNDO EN FLORES'), None, {'petróleo': 'petroleo'}),
  ('c', 'VEN', ['petroleo'],
   ['Venezuela: petróleo.', 'Tiene las mayores reservas del planeta...', 'pero en dos mil veintitrés solo vendió unos cuatro mil millones,',
    'sobre todo a Estados Unidos y a España.'], [('sobre', [US, ES])], ('reservas', 'MAYORES RESERVAS DEL MUNDO'), None, {}),
  ('c', 'GUY', ['petroleo'],
   ['Guyana: también petróleo,', 'y más de trece mil millones.', 'Es la historia más loca de todo el vídeo.', 'Hasta dos mil diecinueve no sacaba ni una gota,',
    'y hoy ya vende tres veces más que Venezuela:', 'a Estados Unidos, Países Bajos, Singapur y Alemania.'],
   [('venezuela', [US, NL, ('SGP', 'singapur'), DE])], ('gota', '2019: NI UNA GOTA'), None, {}),
  ('c', 'SUR', ['oro'], ['Surinam: oro,', 'casi mil novecientos millones,', 'que acaban en Suiza y en Emiratos.'],
   [('acaban', [CH, ('ARE', 'emiratos')])], None, None, {}),
  ('c', 'ECU', ['platano', 'camaron'],
   ['Ecuador: plátanos y camarones,', 'y en los dos es el número uno del mundo.', '¿Y a dónde van?',
    'Uno de cada cuatro plátanos que se venden en el mundo sale de Ecuador.', 'Los plátanos, a Rusia, Estados Unidos y Países Bajos.', 'Y los camarones...', 'a China.',
    'Casi cuatro mil millones de dólares en camarones, solo para China.'],
   [('plátanos', [('RUS', 'rusia'), US, NL]), ('camarones', [CN])], ('mundo', 'Nº 1 DEL MUNDO EN LOS DOS'), None, {}),
  ('c', 'PER', ['cobre', 'arandanos'],
   ['Perú: cobre...', 'y fruta.', 'Es el segundo exportador de mineral de cobre del mundo,', 'y casi todo va a China.',
    'Pero lo sorprendente es la fruta:', 'es el número uno del mundo en uvas y en arándanos.',
    'Y los cultiva en pleno desierto de la costa, gracias al riego.', 'Hace quince años casi no exportaba arándanos,', 'y hoy llenan los supermercados de Estados Unidos, Países Bajos y China.'],
   [('casi', [CN]), ('llenan', [US, NL, CN])], ('uvas', 'Nº 1 DEL MUNDO EN UVAS Y ARÁNDANOS'), None, {}),
  ('c', 'BOL', ['oro', 'castana'],
   ['Bolivia: oro...', 'y castañas.', 'El oro va a India y a Emiratos.', 'Y la castaña amazónica, la que muchos llaman nuez de Brasil...',
    'en realidad sale sobre todo de Bolivia,', 'el mayor exportador del mundo.', 'Va a Países Bajos, Estados Unidos y Alemania.'],
   [('oro', [('IND', 'india'), ('ARE', 'emiratos')]), ('mundo', [NL, US, DE])], ('mayor', 'Nº 1 DEL MUNDO EN CASTAÑA'), None, {}),
  ('c', 'CHL', ['cobre', 'cerezas'],
   ['Chile: cobre.', 'Es el mayor exportador del mundo:', 'más de cuarenta mil millones entre mineral y cobre refinado,',
    'y la mayoría va a China, Japón y Corea del Sur.', 'Pero Chile tiene más:', 'el salmón, que va a Estados Unidos y Japón...',
    'y las cerezas.', 'Es el número uno del mundo,', 'y casi todas acaban en China,',
    'porque llegan justo para el Año Nuevo chino, donde se regalan como símbolo de buena suerte.'],
   [('mayoría', [CN, JP, KR]), ('salmón', [US, JP]), ('acaban', [CN])], ('cerezas', 'Nº 1 DEL MUNDO EN CEREZAS'), None, {'salmón': 'salmon'}),
  ('c', 'ARG', ['harina_soja'],
   ['Argentina: harina de soja,', 'la que se usa para alimentar animales.', 'Es uno de los dos mayores exportadores del mundo.', 'Durante años fue el número uno,', 'pero la gran sequía de dos mil veintitrés la dejó segunda, por detrás de Brasil.', 
    'Su harina de soja va a Vietnam, Indonesia y Malasia,', 'para dar de comer a los pollos y cerdos de Asia.', 'También vende maíz, carne...', 'y litio.'],
   [('vietnam', [('VNM', 'vietnam'), ('IDN', 'indonesia'), ('MYS', 'malasia')])], ('dos', 'TOP 2 DEL MUNDO'),
   '¡Che, y el asado? ¡El mejor del mundo, eh!', {}),
  ('s', 'sp_litio', 'litio', 'EL TRIÁNGULO DEL LITIO',
   ['¿Sabías que...', 'entre Chile, Argentina y Bolivia está cerca de la mitad del litio conocido del planeta?',
    'Chile ya es el mayor exportador del mundo de carbonato de litio,', 'y casi todo va a China, Corea del Sur y Japón,',
    'donde se fabrican las baterías de móviles y coches eléctricos.']),
  ('c', 'URY', ['carne', 'celulosa'],
   ['Uruguay: carne de vaca y celulosa.', 'En Uruguay hay más de tres vacas por habitante,', 'y la carne viaja sobre todo a China y Estados Unidos.',
    'La celulosa, la pasta para hacer papel, también va a China, a Italia y a Países Bajos.'],
   [('viaja', [CN, US]), ('pasta', [CN, IT, NL])], ('vacas', '+3 VACAS POR HABITANTE'), None, {}),
  ('c', 'PRY', ['soja', 'electricidad'],
   ['Paraguay: soja y electricidad.', 'Y aquí hay una sorpresa:', 'casi toda su soja va...', 'a Argentina,',
    'que la procesa y la vuelve a vender.', 'Y la electricidad sale de Itaipú, una de las presas más grandes del mundo,',
    'y se la vende a Brasil y a Argentina.'],
   [('sorpresa', [('ARG', 'argentina')]), ('itaipú', [('BRA', 'brasil'), ('ARG', 'argentina')])], ('itaipú', 'ITAIPÚ: LUZ PARA BRASIL'), None, {}),
  ('c', 'BRA', ['soja'],
   ['Y Brasil: soja.', 'Es el número uno del mundo, con más de cincuenta y tres mil millones de dólares.',
    '¿Y sabes a dónde va casi toda?', 'A China:', 'treinta y ocho mil millones solo allí,', 'para alimentar a sus cerdos y pollos.', 'Más de la mitad de la soja que compra China es brasileña.',
    'Y el hierro, lo mismo:', 'casi todo, a China.'],
   [('sabes', [CN])], ('número', 'Nº 1 DEL MUNDO EN SOJA'), None, {'hierro': 'hierro'}),
  ('s', 'sp_brasil', 'brasil', 'EL SUPERMERCADO DEL MUNDO',
   ['Y no solo soja:', 'Brasil es el número uno del mundo en café,', 'azúcar,', 'zumo de naranja,', 'carne de vaca', 'y pollo.',
    'El café va a Estados Unidos, Alemania e Italia.', 'El zumo, a Estados Unidos y Bélgica.',
    'Y pensar que hace cincuenta años Brasil tenía que comprar comida fuera...', 'Y vende hasta aviones:', 'Embraer es el tercer fabricante de aviones comerciales del mundo.']),
  ('s', 'sp_clientes', 'clientes', 'LOS DOS GRANDES CLIENTES',
   ['¿Te has dado cuenta?', 'Cobre de Chile y Perú,', 'soja de Brasil,', 'camarones de Ecuador,', 'carne de Uruguay...',
    'el gran cliente de Sudamérica es China.', 'Y el de México, Centroamérica y el Caribe...', 'es Estados Unidos.'])]),
]
RANK = [('MEX', 'coche', 63133), ('BRA', 'soja', 53197), ('CHL', 'cobre', 24153), ('PER', 'cobre', 19859), ('GUY', 'petroleo', 13332),
        ('COL', 'petroleo', 13084), ('ECU', 'petroleo', 12990), ('ARG', 'harina_soja', 8489), ('CRI', 'medico', 6145), ('VEN', 'petroleo', 4045)]
# ----------------------------------------------------------------- textos
lines, order, items = {}, [], []
def add(i, segs, voice=NARR, who=None, **kw):
    segs = [s for s in segs if s.strip()]
    lines[i] = {'id': i, 'text': ' '.join(segs), 'say': ' '.join(segs), 'segs': segs, 'voice': voice, 'who': who, **kw}; order.append(i)
HOOK = [('h1', ['¿Qué exporta cada país de Latinoamérica al mundo?']),
        ('h2', ['El café de tu desayuno,', 'el cobre de los cables de tu casa,', 'el coche de tu garaje...',
                'muchas de las cosas que usas cada día salen de aquí.']),
        ('h3', ['Y te adelanto algo:', 'el país que más puros vende al mundo...', 'no es Cuba.']),
        ('h4', ['Hoy vamos país por país:', 'qué vende cada uno,', 'y a dónde va.', '¡Empezamos!'])]
for i, s in HOOK: add(i, s)
cats = [0] * 5
for reg, plan in PLAN:
    for e in plan:
        if e[0] == 'c':
            _, iso, prods, segs, dests, fact, ball, extra = e
            add('n_' + iso, segs)
            items.append({'kind': 'c', 'id': 'n_' + iso, 'iso': iso, 'region': reg, 'name': NAME[iso], 'p': prods[0], 'p2': prods[1] if len(prods) > 1 else None,
                          'key': P[prods[0]][1], 'key2': P[prods[1]][1] if len(prods) > 1 else None, 'extra': extra,
                          'dests': [[a, [list(x) for x in d]] for a, d in dests], 'fact': fact[0] if fact else None, 'chip': fact[1] if fact else None})
            cats[P[prods[0]][2]] += 1
            if ball: add('c_' + iso, [ball], BALLM, iso)
        elif e[0] == 'b':
            _, bid, title, intro, mem = e
            add(bid, [intro] + [s for _, _, s in mem])
            items.append({'kind': 'b', 'id': bid, 'region': reg, 'title': title,
                          'mem': [{'iso': iso, 'name': NAME[iso], 'key': max(SAYN.get(iso, NAME[iso]).split(), key=len), 'p': p, 'pkey': P[p][1]} for iso, p, _ in mem]})
            for _, p, _ in mem: cats[P[p][2]] += 1
        elif e[0] == 'g':
            _, gid, title, segs, isos = e; add(gid, segs)
            items.append({'kind': 'g', 'id': gid, 'region': reg, 'title': title, 'p': 'playa',
                          'mem': [{'iso': iso, 'name': NAME[iso], 'key': max(SAYN.get(iso, NAME[iso]).split(), key=len)} for iso in isos]})
            cats[4] += len(isos)
        else:
            _, sid, typ, title, segs = e; add(sid, segs)
            items.append({'kind': 's', 'id': sid, 'region': reg, 'type': typ, 'title': title})
NUMR = ['diez', 'nueve', 'ocho', 'siete', 'seis', 'cinco', 'cuatro', 'tres', 'dos', 'uno']
rk = ['Y ahora, el ranking por dinero:', 'las diez exportaciones más grandes de Latinoamérica.']
for j in range(9, -1, -1):
    iso, p, v = RANK[j]; pre = 'Número diez:' if j == 9 else ('Y el número uno...' if j == 0 else f'{NUMR[9 - j].capitalize()}:')
    rk.append(f'{pre} {SAYN.get(iso, NAME[iso])}, {P[p][1] if p != "harina_soja" else "harina de soja"}.')
rk.append('Cuatro de las diez son petróleo.')
add('sp_rank', rk); items.append({'kind': 's', 'id': 'sp_rank', 'region': 'SUDAMÉRICA', 'type': 'rank', 'title': 'EL RANKING POR DINERO'})
assert cats == [13, 7, 3, 2, 8], cats
add('e1', ['Y este es el resultado final.'])
add('e2', ['Campo:', 'trece países.', 'Minería:', 'siete.', 'Petróleo y gas:', 'tres.', 'Fábricas:', 'dos.', 'Y turismo:', 'ocho.'])
add('e3', ['¿Y tu país?', '¿Sabías a dónde van sus productos?', 'Te leo en los comentarios.'])
seen = [x['iso'] for x in items if x['kind'] == 'c'] + [m['iso'] for x in items if x['kind'] in 'bg' for m in x['mem']]
assert len(seen) == len(set(seen)) == 33, (len(seen), set(NAME) - set(seen))
json.dump({'order': order, 'lines': lines, 'items': items, 'cat': cats, 'players': P, 'catdef': CAT, 'rank': RANK},
          open('/home/claude/lx/data/script.json', 'w'), ensure_ascii=False, indent=1)
print(len(order), 'líneas', sum(len(lines[i]['text'].split()) for i in order), 'palabras', cats)
