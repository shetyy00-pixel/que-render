"""Guion de "¿Qué futbolista es el más buscado en internet en cada país?" (vídeo largo, por regiones).
Datos: data/players.json  {ISO: código de jugador}. Escribe data/script.json"""
import json, sys
from num2words import num2words
sys.path.insert(0, '/home/claude/qt/tools'); import countries_all as C
NARR, BALLM, BALLF = 'em_alex', 'em_santa', 'ef_dora'
PL = json.load(open('/home/claude/fm/data/players.json'))     # ISO -> código
# jugadores: código -> (nombre en pantalla, como se dice, bandera iso2, categoría)
P = {'CR': ('CRISTIANO', 'Cristiano', 'pt', 0), 'LY': ('LAMINE YAMAL', 'Lamine', 'es', 1), 'LM': ('MESSI', 'Messi', 'ar', 2),
     'KM': ('MBAPPÉ', 'Mbappé', 'fr', 3), 'NJ': ('NEYMAR', 'Neymar', 'br', 4), 'MO': ('MODRIĆ', 'Modric', 'hr', 4),
     'MS': ('SALAH', 'Salah', 'eg', 4), 'EH': ('HAALAND', 'Haaland', 'no', 4), 'VJ': ('VINÍCIUS', 'Vinícius', 'br', 4),
     'HK': ('HARRY KANE', 'Harry Kane', 'gb-eng', 4), 'RL': ('LEWANDOWSKI', 'Lewandowski', 'pl', 4), 'SH': ('SON', 'Son', 'kr', 4),
     'JM': ('MUSIALA', 'Musiala', 'de', 4), 'KK': ('KVARATSKHELIA', 'Kvaratskhelia', 'ge', 4)}
NAME = {i: n for _, cs in C.REGIONS for i, n, _ in cs}
NAME.update({'COD': 'R. D. del Congo', 'ARE': 'Emiratos', 'BIH': 'Bosnia', 'VCT': 'San Vicente', 'KNA': 'San Cristóbal', 'ATG': 'Antigua',
             'STP': 'Santo Tomé', 'CAF': 'R. Centroafricana', 'MKD': 'Macedonia del Norte', 'PSX': 'Palestina'})
SAYN = {'COD': 'República Democrática del Congo', 'CAF': 'República Centroafricana'}
REG = {i: r for r, cs in C.REGIONS for i, _, _ in cs}; REG['VAT'] = 'EUROPA'
def pn(iso): return P[PL[iso]][1]
# ----------------------------------------------------------------- plan por regiones
# ('c', iso, extra, bolita) país con frase propia · ('b', id, título, [isos], intro) ráfaga · ('s', id, tipo, título, texto)
PLAN = [
 ('EUROPA', [
  ('c', 'ESP', '¡Sorpresa! Ni Lamine ni Cristiano.', ('¿Messi? ¡Pero si Lamine es de aquí, hombre!', BALLM)), ('c', 'PRT', 'Normal: es su casa.', ('¡El mejor de la historia es portugués, eh!', BALLM)),
  ('b', 'r_MIC', 'LOS MÁS PEQUEÑOS', ['AND', 'MCO', 'SMR', 'VAT', 'LIE'], 'Los más pequeños de Europa:'),
  ('c', 'FRA', None, ('Mbappé... ¿dónde estás?', BALLF)),
  ('c', 'GBR', None, None), ('c', 'ISL', None, None),
  ('c', 'NOR', 'El noruego, en su casa.', ('¡Aquí solo hay un rey, y es noruego!', BALLM)),
  ('b', 'r_NOR', 'EL NORTE', ['IRL', 'SWE', 'FIN', 'DNK'], 'Y el norte:'),
  ('b', 'r_BNL', 'RÁFAGA DEL BENELUX', ['NLD', 'BEL', 'LUX'], 'Ráfaga del Benelux:'),
  ('c', 'DEU', None, None),
  ('b', 'r_ALP', 'LOS ALPES', ['CHE', 'AUT', 'SVN'], 'Los Alpes:'),
  ('c', 'ITA', None, None),
  ('b', 'r_MED', 'ISLAS DEL MEDITERRÁNEO', ['MLT', 'CYP'], 'En las islas del Mediterráneo:'),
  ('c', 'HRV', 'El Balón de Oro de dos mil dieciocho.', None),
  ('b', 'r_BAL', 'RÁFAGA DE LOS BALCANES', ['BIH', 'SRB', 'MNE', 'KOS', 'ALB', 'MKD'], 'Ráfaga de los Balcanes:'),
  ('c', 'GRC', None, None),
  ('b', 'r_EST', 'EL ESTE', ['BGR', 'ROU', 'MDA', 'HUN', 'SVK', 'CZE'], 'Por el este:'),
  ('c', 'POL', None, None),
  ('b', 'r_BAT', 'RÁFAGA BÁLTICA', ['LTU', 'LVA', 'EST', 'BLR'], 'Ráfaga báltica:'),
  ('c', 'UKR', None, None), ('c', 'RUS', None, None)]),
 ('ASIA', [
  ('c', 'TUR', None, None),
  ('b', 'r_CAU', 'RÁFAGA DEL CÁUCASO', ['GEO', 'ARM', 'AZE'], 'Ráfaga del Cáucaso:'),
  ('c', 'KAZ', None, None),
  ('b', 'r_CAS', 'ASIA CENTRAL', ['UZB', 'TKM', 'KGZ', 'TJK', 'AFG'], 'Asia Central:'),
  ('c', 'IRN', None, None),
  ('b', 'r_ORI', 'ORIENTE PRÓXIMO', ['IRQ', 'SYR', 'LBN', 'ISR', 'PSX', 'JOR'], 'Oriente Próximo:'),
  ('c', 'SAU', 'Y no es casualidad: juega allí, en el Al Nassr.', None),
  ('b', 'r_GOL', 'EL GOLFO', ['KWT', 'BHR', 'QAT', 'ARE', 'OMN', 'YEM'], 'Y en el Golfo:'),
  ('c', 'IND', None, None),
  ('b', 'r_SUR', 'SUR DE ASIA', ['PAK', 'NPL', 'BTN', 'BGD', 'LKA', 'MDV'], 'Sur de Asia:'),
  ('c', 'CHN', 'Y eso que en dos mil veinticuatro no jugó un amistoso en Hong Kong... y en China se enfadaron muchísimo.', None),
  ('b', 'r_EXT', 'EXTREMO ORIENTE', ['MNG', 'KOR', 'TWN'], 'Extremo Oriente:'),
  ('c', 'PRK', 'Allí casi nadie tiene internet... pero en las pocas búsquedas que hay, gana él.', None),
  ('c', 'JPN', None, None),
  ('b', 'r_SEA', 'SUDESTE ASIÁTICO', ['MMR', 'THA', 'LAO', 'KHM', 'VNM'], 'Sudeste asiático:'),
  ('b', 'r_ISA', 'ISLAS DEL SUDESTE', ['MYS', 'SGP', 'BRN', 'IDN', 'TLS', 'PHL'], 'Y las islas:')]),
 ('NORTEAMÉRICA Y CENTROAMÉRICA', [
  ('c', 'MEX', None, ('¡Es que el Bicho es el Bicho, güey!', BALLM)), ('c', 'USA', 'Normal: juega en el Inter Miami.', None), ('c', 'CAN', None, None),
  ('b', 'r_CAM', 'RÁFAGA CENTROAMERICANA', ['GTM', 'BLZ', 'SLV', 'HND', 'NIC', 'CRI', 'PAN'], 'Ráfaga centroamericana:')]),
 ('EL CARIBE', [
  ('b', 'r_ANT', 'LAS ANTILLAS', ['CUB', 'JAM', 'HTI', 'DOM', 'BHS'], 'Las Antillas:'),
  ('b', 'r_CAR', 'ISLAS DEL CARIBE', ['TTO', 'BRB', 'GRD', 'LCA', 'VCT', 'DMA', 'ATG', 'KNA'], 'Y el resto de islas:')]),
 ('SUDAMÉRICA', [
  ('b', 'r_NSA', 'NORTE DE SUDAMÉRICA', ['COL', 'VEN', 'GUY', 'SUR', 'ECU'], 'Norte de Sudamérica:'),
  ('c', 'BRA', 'Ni Messi ni Cristiano: aquí manda el de casa.', ('¡Aquí el rey es Neymar, amigo!', BALLM)),
  ('b', 'r_AND', 'RÁFAGA ANDINA', ['PER', 'BOL', 'CHL', 'PRY', 'URY'], 'Ráfaga andina:'),
  ('c', 'ARG', None, ('¡Es Messi, che! ¿Qué esperabas?', BALLM))]),
 ('OCEANÍA', [
  ('c', 'AUS', None, None), ('c', 'NZL', None, None),
  ('b', 'r_MEL', 'MELANESIA', ['PNG', 'FJI', 'SLB', 'VUT'], 'Melanesia:'),
  ('b', 'r_PAC', 'ISLAS DEL PACÍFICO', ['WSM', 'TON', 'KIR', 'TUV', 'NRU', 'MHL', 'FSM', 'PLW'], 'Y las islas del Pacífico:')]),
 ('ÁFRICA', [
  ('c', 'EGY', 'El Faraón, en su casa.', ('¡Nuestro faraón es el número uno!', BALLM)),
  ('b', 'r_NAF', 'NORTE DE ÁFRICA', ['LBY', 'TUN', 'DZA'], 'Norte de África:'),
  ('c', 'MAR', None, None),
  ('b', 'r_SAH', 'EL SAHEL', ['MRT', 'MLI', 'NER', 'TCD', 'BFA'], 'El Sahel:'),
  ('b', 'r_EAF', 'CUERNO DE ÁFRICA', ['SDN', 'SDS', 'ERI', 'DJI', 'ETH', 'SOM'], 'Cuerno de África:'),
  ('b', 'r_GLA', 'GRANDES LAGOS', ['KEN', 'UGA', 'RWA', 'BDI', 'TZA'], 'Grandes Lagos:'),
  ('b', 'r_CAF', 'ÁFRICA CENTRAL', ['COD', 'CAF', 'COG', 'GAB', 'GNQ'], 'África central:'),
  ('s', 'sp_roots', 'roots', '¿SABÍAS QUE...?', '¿Sabías que...|Lamine es el número uno en Marruecos, el país de su padre...|y en Guinea Ecuatorial, el de su madre?'),
  ('c', 'CMR', 'Y no es casualidad: su padre es camerunés.', None),
  ('b', 'r_WA2', 'GOLFO DE GUINEA', ['NGA', 'BEN', 'TGO', 'GHA', 'CIV'], 'Golfo de Guinea:'),
  ('b', 'r_WA1', 'OESTE DE ÁFRICA', ['LBR', 'SLE', 'GIN', 'GNB', 'SEN', 'GMB', 'CPV'], 'Y el oeste:'),
  ('b', 'r_SAF', 'RÁFAGA DEL SUR', ['AGO', 'ZMB', 'MWI', 'MOZ', 'ZWE', 'BWA', 'NAM'], 'Ráfaga del sur:'),
  ('c', 'ZAF', None, None),
  ('b', 'r_ENC', 'LESOTO Y ESUATINI', ['LSO', 'SWZ'], 'Lesoto y Esuatini:'),
  ('b', 'r_IAF', 'ISLAS DE ÁFRICA', ['MDG', 'COM', 'MUS', 'SYC', 'STP'], 'Y las islas de África:')]),
]
# ----------------------------------------------------------------- textos
EXTRA = json.load(open('/home/claude/fm/data/extra.json')) if __import__('os').path.exists('/home/claude/fm/data/extra.json') else {}
lines, order, items = {}, [], []
def add(i, segs, voice=NARR, who=None, **kw):
    segs = [s for s in segs if s.strip()]
    lines[i] = {'id': i, 'text': ' '.join(segs), 'say': ' '.join(segs), 'segs': segs, 'voice': voice, 'who': who, **kw}; order.append(i)
def nw(n, noun=False):
    w = num2words(n, lang='es')
    if w.endswith('veintiuno'): return w[:-9] + ('veintiún' if noun else 'veintiuno')
    if w.endswith('uno') and noun: return w[:-1]
    return w
cnt = {}
for iso, p in PL.items(): cnt[p] = cnt.get(p, 0) + 1
HOOK = [('h1', ['¿Qué futbolista es el más buscado en internet...', 'en cada país?']),
        ('h2', ['Cristiano,', 'Messi,', 'Lamine,', 'Mbappé...', 'cada país tiene su favorito.']),
        ('h3', ['Y te adelanto algo:', 'en Francia, el más buscado...', 'no es Mbappé.']),
        ('h4', ['Hoy vamos país por país...', 'y al final, ¡la gran final!', '¡Empezamos!'])]
for i, s in HOOK: add(i, s)
for reg, plan in PLAN:
    for e in plan:
        if e[0] == 'c':
            _, iso, extra, ball = e; nm = SAYN.get(iso, NAME[iso]); ex = EXTRA.get(iso, extra)
            add('n_' + iso, [f'{nm}:', f'{pn(iso)}.'] + ([ex] if ex else []))
            items.append({'kind': 'c', 'id': 'n_' + iso, 'iso': iso, 'region': reg, 'name': NAME[iso], 'p': PL[iso], 'key': pn(iso)})
            if ball: add('c_' + iso, [ball[0]], ball[1], iso)
        elif e[0] == 'b':
            _, bid, title, isos, intro = e; segs = [intro]
            for k, iso in enumerate(isos):
                segs.append(f"{'Y ' if k == len(isos) - 1 and len(isos) > 1 else ''}{SAYN.get(iso, NAME[iso])},"); segs.append(f'{pn(iso)}.')
            add(bid, segs)
            items.append({'kind': 'b', 'id': bid, 'region': reg, 'title': title,
                          'mem': [{'iso': iso, 'name': NAME[iso], 'key': SAYN.get(iso, NAME[iso]), 'p': PL[iso], 'pkey': pn(iso)} for iso in isos]})
        else:
            _, sid, typ, title, text = e; add(sid, text.split('|'))
            items.append({'kind': 's', 'id': sid, 'region': reg, 'type': typ, 'title': title})
# casa / gran final
home = ['¿Y en su propia casa?', 'Cristiano gana en Portugal.', 'Messi, en Argentina.', 'Neymar, en Brasil.',
        f"Lamine, {'en España' if PL['ESP'] == 'LY' else 'no gana ni en España'}.", 'Pero Mbappé...', '¡pierde en Francia!']
add('sp_home', home); items.append({'kind': 's', 'id': 'sp_home', 'region': 'ÁFRICA', 'type': 'home', 'title': 'EN SU PROPIA CASA'})
ORD = ['EUROPA', 'ASIA', 'NORTEAMÉRICA Y CENTROAMÉRICA', 'EL CARIBE', 'SUDAMÉRICA', 'OCEANÍA', 'ÁFRICA']
acc = {k: 0 for k in ('CR', 'LY', 'LM', 'KM')}; steps = []
for r in ORD:
    for iso, p in PL.items():
        if REG[iso] == r and p in acc: acc[p] += 1
    steps.append((r, dict(acc)))
json.dump(steps, open('/home/claude/fm/data/race.json', 'w'), ensure_ascii=False)
def lead(a): return max(a, key=a.get)
e, a, s, f = steps[0][1], steps[1][1], steps[4][1], steps[6][1]
race = ['Y ahora...', '¡la gran final!', 'Sumamos todos los países, región a región.',
        f'Europa:', f'{P[lead(e)][1]} se pone por delante, con {nw(e[lead(e)], True)} países.',
        'Asia:', f'{P[lead(a)][1]} se dispara hasta {nw(a[lead(a)], True)} países.',
        'América:', f'{P[lead(s)][1]} ya tiene {nw(s[lead(s)])}.',
        'Y en África...', f'Lamine gana {nw(f["LY"] - steps[5][1]["LY"], True)} países...', 'pero no le llega.',
        f'{"Cristiano Ronaldo" if lead(f) == "CR" else P[lead(f)][1]} es el futbolista más buscado del mundo:', f'número uno en {nw(f[lead(f)], True)} países.']
add('sp_race', race); items.append({'kind': 's', 'id': 'sp_race', 'region': 'ÁFRICA', 'type': 'race', 'title': 'LA GRAN FINAL'})
cats = [0] * 5
for iso, p in PL.items(): cats[P[p][3]] += 1
add('e1', ['Y este es el resultado final.'])
add('e2', [f'Cristiano:', f'{nw(cats[0], True)} países.', 'Lamine:', f'{nw(cats[1])}.', 'Messi:', f'{nw(cats[2])}.', 'Mbappé:', f'{nw(cats[3])}.',
           'Y otros futbolistas:', f'{nw(cats[4])}.'])
add('e3', ['¿Y en tu país?', '¿Quién gana?', 'Te leo en los comentarios.'])
seen = [x['iso'] for x in items if x['kind'] == 'c'] + [m['iso'] for x in items if x['kind'] == 'b' for m in x['mem']]
assert len(seen) == len(set(seen)) == 197, (len(seen), len(set(seen)), set(REG) - set(seen))
json.dump({'order': order, 'lines': lines, 'items': items, 'cat': cats, 'players': P, 'race': steps}, open('/home/claude/fm/data/script.json', 'w'), ensure_ascii=False, indent=1)
print(len(order), 'líneas', sum(len(lines[i]['text'].split()) for i in order), 'palabras', cats)
