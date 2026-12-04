"""Guion completo de "¿Qué país tiene más fronteras?" (vídeo largo, ~12 min).
La voz solo dice "País: número" (los vecinos se ven en el mapa); se explica solo lo curioso.
Escribe data/script.json"""
import json, sys
sys.path.insert(0, '/home/claude/qt/tools'); sys.path.insert(0, '/home/claude/fr/tools')
import countries_all as C
from nb_fr import NB
NARR = 'em_alex'
NUM = ['cero', 'uno', 'dos', 'tres', 'cuatro', 'cinco', 'seis', 'siete', 'ocho', 'nueve', 'diez', 'once', 'doce', 'trece', 'catorce']
ORDER = ['EUROPA', 'ASIA', 'NORTEAMÉRICA Y CENTROAMÉRICA', 'EL CARIBE', 'SUDAMÉRICA', 'OCEANÍA', 'ÁFRICA']
_R = {r: list(cs) for r, cs in C.REGIONS if r != 'EL MÁS PEQUEÑO'}
# el Vaticano va justo detrás de San Marino
eu = _R['EUROPA']; k = [i for i, (iso, _, _) in enumerate(eu) if iso == 'SMR'][0]; eu.insert(k + 1, ('VAT', 'Vaticano', 'Vatican City'))
NAME = {iso: nm for r in ORDER for iso, nm, _ in _R[r]}
NAME['SDS'] = 'Sudán del Sur'; NAME['COD'] = 'República Democrática del Congo'
# anclas para vecinos de ultramar o raros (lon, lat): (país, vecino) -> punto
GIB = (-5.35, 36.14); MEL = (-2.94, 35.29); GUF = (-53.1, 3.9); SXM = (-63.06, 18.07); HANS = (-66.45, 80.83); AKR = (32.95, 34.6); NAJ = (45.2, 39.3)
ANCHOR = {('ESP', 'GBR'): GIB, ('GBR', 'ESP'): GIB, ('ESP', 'MAR'): MEL, ('MAR', 'ESP'): MEL, ('BRA', 'FRA'): GUF, ('SUR', 'FRA'): GUF,
          ('NLD', 'FRA'): SXM, ('CAN', 'DNK'): HANS, ('DNK', 'CAN'): HANS, ('CYP', 'GBR'): AKR, ('GBR', 'CYP'): AKR,
          ('TUR', 'AZE'): NAJ, ('IRL', 'GBR'): (-7.0, 54.6)}
LABEL = {('ESP', 'GBR'): 'Reino Unido (Gibraltar)', ('GBR', 'ESP'): 'España (Gibraltar)', ('ESP', 'MAR'): 'Marruecos (Melilla)',
         ('MAR', 'ESP'): 'España (Ceuta y Melilla)', ('BRA', 'FRA'): 'Francia (Guayana)', ('SUR', 'FRA'): 'Francia (Guayana)',
         ('NLD', 'FRA'): 'Francia (San Martín)', ('CAN', 'DNK'): 'Dinamarca (isla Hans)', ('DNK', 'CAN'): 'Canadá (isla Hans)',
         ('CYP', 'GBR'): 'Reino Unido (bases)', ('GBR', 'CYP'): 'Chipre', ('TUR', 'AZE'): 'Azerbaiyán (Najicheván)'}
# país -> texto después del número (segmentos con |). El número lo dice siempre la voz.
EXTRA = {
 'ESP': 'Y dos son sorpresa:|Reino Unido, por Gibraltar,|y Marruecos, por Ceuta y Melilla.',
 'FRA': 'o eso parece.',
 'MCO': 'Francia lo rodea por completo.',
 'GBR': 'Y uno está en el Mediterráneo:|Chipre, por sus bases militares.',
 'DNK': 'Alemania...|y Canadá.',
 'DEU': 'En Europa, solo Rusia y Francia tienen más.',
 'LIE': 'Y es uno de los dos países del mundo doblemente sin mar.',
 'ITA': 'Y dos están dentro de Italia.',
 'VAT': 'El país más pequeño del mundo,|con una frontera de apenas tres kilómetros.',
 'SRB': 'contando a Kosovo.',
 'AZE': 'Y tiene un trozo separado, Najicheván,|que toca con Turquía.',
 'KAZ': 'Es el país sin mar más grande del mundo.',
 'UZB': 'Y como Liechtenstein,|está doblemente rodeado de tierra.',
 'BHR': 'Aunque un puente de veinticinco kilómetros lo une a Arabia Saudí.',
 'NPL': 'India y China...|y entre los dos, el Everest.',
 'MYS': 'Y la mitad de su territorio está en la isla de Borneo.',
 'IDN': 'Y comparte tres islas con sus vecinos.',
 'BRN': 'Malasia lo rodea... y lo parte en dos.',
 'LAO': 'Y es el único país sin mar del sudeste asiático.',
 'CAN': 'Estados Unidos...|y Dinamarca, por la isla Hans.',
 'SLV': 'Y es el único de Centroamérica sin costa en el Caribe.',
 'CUB': 'Aunque dentro tiene una base de Estados Unidos: Guantánamo.',
 'SUR': 'Guyana, Brasil...|y Francia.',
 'BOL': 'Y no tiene mar desde la guerra del Pacífico.',
 'CHL': 'Muy pocos para un país de más de cuatro mil kilómetros de largo.',
 'AUS': 'Todo un continente para él solo.',
 'DZA': 'El país más grande de África.',
 'SDS': 'El país más joven del mundo: nació en dos mil once.',
 'COD': '¡El que más tiene de toda África!',
 'GMB': 'Senegal la rodea por completo... menos por el mar.',
 'AGO': 'Y uno de sus trozos, Cabinda, está separado del resto.',
 'BWA': 'Y su frontera con Zambia mide unos ciento cincuenta metros.',
 'ZAF': 'Y dentro tiene un país entero.',
}
BALL = {'PRT': ('¡Solo uno... pero qué vecino!', 'ef_dora'), 'ISL': ('¿Vecinos? Aquí solo tenemos volcanes.', 'em_santa'),
        'MNG': ('¡Socorro, estoy entre dos gigantes!', 'em_santa'), 'MEX': ('¡Solo tres... pero uno es Estados Unidos!', 'em_santa')}
HIDE = {'RUS': 'Rusia:|...esta la dejamos para el final.', 'CHN': 'China:|...también la guardamos para el final.'}
# grupos de islas sin vecinos: una sola frase, las banderas salen una tras otra
GROUPS = {
 'g_CAR': (['BHS', 'KNA', 'ATG', 'DMA', 'LCA', 'VCT', 'BRB', 'GRD', 'TTO'], 'Y el resto de islas del Caribe...|todas cero.'),
 'g_OCE': (['FJI', 'SLB', 'VUT', 'WSM', 'TON', 'KIR', 'TUV', 'NRU', 'MHL', 'FSM', 'PLW'], 'Y las islas del Pacífico...|todas cero también.'),
 'g_AFR': (['CPV', 'STP', 'MDG', 'COM', 'MUS', 'SYC'], 'Y las islas de África, de Cabo Verde a Seychelles...|cero.'),
 'g_ASI': (['LKA', 'MDV', 'JPN', 'TWN', 'SGP', 'PHL'], 'Sri Lanka, Maldivas, Japón, Taiwán, Singapur y Filipinas:|islas, así que cero.'),
}
GROUP_OF = {iso: g for g, (l, _) in GROUPS.items() for iso in l}
SPECIALS = [
 {'id': 'spA', 'after': 'FRA', 'type': 'overseas', 'badge': '¿SABÍAS QUE...?', 'lines': [
   ('spAa', 'Francia tiene territorios por todo el mundo.|Y uno está en Sudamérica:|la Guayana Francesa.'),
   ('spAb', 'Así que limita con Brasil...|y con Surinam.'),
   ('spAc', 'Y en el Caribe comparte una isla,|San Martín,|con Países Bajos.'),
   ('spAd', 'Total:|once vecinos.|Y su frontera más larga no es con España...|¡es con Brasil!')]},
 {'id': 'spB', 'after': 'DNK', 'type': 'whisky', 'badge': 'LA GUERRA DEL WHISKY', 'lines': [
   ('spBa', '¿Canadá?|Entre Canadá y Groenlandia, que es danesa,|hay una isla diminuta:|la isla Hans.'),
   ('spBb', 'Los dos países decían que era suya.|En mil novecientos ochenta y cuatro,|unos soldados canadienses clavaron su bandera...|y dejaron una botella de whisky.'),
   ('spBc', 'Poco después llegó un ministro danés,|cambió la bandera|y dejó una botella de licor con una nota:|«Bienvenidos a la isla danesa».'),
   ('spBd', 'Y así estuvieron casi cuarenta años,|dejándose botellas el uno al otro.|Hasta que en dos mil veintidós|partieron la isla por la mitad.')]},
 {'id': 'spC', 'after': 'KOR', 'type': 'korea', 'badge': 'UNA FRONTERA QUE NO SE CRUZA', 'a': 'KOR', 'b': 'PRK', 'lines': [
   ('spCa', 'Pero esa frontera no se puede cruzar:|es una zona desmilitarizada de cuatro kilómetros de ancho.'),
   ('spCb', 'Así que, en la práctica,|Corea del Sur vive como si fuera una isla.')]},
 {'id': 'spD', 'after': 'USA', 'type': 'border', 'badge': 'LA FRONTERA MÁS LARGA', 'a': 'USA', 'b': 'CAN', 'chip': '8.891 KM', 'lines': [
   ('spDa', 'Y con Canadá comparte la frontera más larga del mundo:|ocho mil ochocientos noventa y un kilómetros.')]},
 {'id': 'spE', 'after': 'DOM', 'type': 'border', 'badge': 'UNA ISLA, DOS PAÍSES', 'a': 'HTI', 'b': 'DOM', 'chip': 'LA ESPAÑOLA', 'lines': [
   ('spEa', 'Haití y República Dominicana comparten la isla de La Española.|Son los únicos del Caribe con vecino por tierra.')]},
 {'id': 'spF', 'after': 'BRA', 'type': 'brazil', 'badge': '¿A QUIÉN NO TOCA?', 'lines': [
   ('spFa', 'Brasil toca a casi toda Sudamérica.|Solo le faltan dos:|Chile...|y Ecuador.')]},
 {'id': 'spG', 'after': 'PNG', 'type': 'border', 'badge': 'LA ÚNICA DE OCEANÍA', 'a': 'PNG', 'b': 'IDN', 'chip': 'ISLA DE NUEVA GUINEA', 'lines': [
   ('spGa', 'Es la única frontera terrestre de toda Oceanía:|Papúa Nueva Guinea comparte la isla de Nueva Guinea con Indonesia.')]},
 {'id': 'spH', 'after': 'LSO', 'type': 'enclave', 'badge': 'RODEADOS POR UN SOLO PAÍS', 'lines': [
   ('spHa', 'Lesoto está completamente rodeado por Sudáfrica.|En todo el mundo solo hay tres países así:|Lesoto,|San Marino|y el Vaticano.')]},
]
HOOK = [('h1', 'Hay dos países que tocan a catorce países a la vez...|y otros que no tocan a ninguno.'),
        ('h2', 'Hoy contamos los vecinos|de cada país del mundo.'),
        ('h3', 'Ninguno.|De uno a tres.|De cuatro a seis.|O siete o más.'),
        ('h4', '¿Cuál ganará?|Y ojo: hay un país europeo que limita con Brasil...|y una isla por la que dos países se pelearon con botellas.|¡Vamos!')]
FINAL = [('fa', 'Y ahora sí:|¿quién tiene más vecinos del mundo?'),
         ('fb', 'Rusia:|catorce.'), ('fc', 'Y China:|¡también catorce!|Empate en lo más alto.'),
         ('fd', 'Detrás vienen Francia, con once,|Brasil, con diez,|y Alemania y el Congo, con nueve.')]
def cat(n): return 0 if n == 0 else 1 if n <= 3 else 2 if n <= 6 else 3
lines, order, countries = {}, [], []
def add(i, text, voice=NARR, who=None):
    lines[i] = {'id': i, 'text': text.replace('|', ' '), 'segs': [s for s in text.split('|') if s.strip()], 'voice': voice, 'who': who}; order.append(i)
for i, tx in HOOK: add(i, tx)
SPA = {}
for sp in SPECIALS: SPA.setdefault(sp['after'], []).append(sp)
done_groups = set()
for r in ORDER:
    for iso, _, _ in _R[r]:
        nm = NAME[iso]; nb = NB[iso]; n = len(nb)
        if iso == 'FRA': nb = [x for x in nb if x not in ('BRA', 'SUR', 'NLD')]
        nbl = [(b, LABEL.get((iso, b), NAME[b]), ANCHOR.get((iso, b))) for b in nb]
        c = {'iso': iso, 'name': nm, 'region': r, 'n': len(nbl) if iso == 'FRA' else n, 'cat': cat(n), 'nb': nbl}
        if iso == 'FRA': c['n_total'] = n
        g = GROUP_OF.get(iso)
        if g:
            c['grp'] = g; countries.append(c)
            if g not in done_groups:
                done_groups.add(g); add(g, GROUPS[g][1])
            continue
        countries.append(c)
        if iso in HIDE: c['hide'] = True; add('n_' + iso, HIDE[iso]); continue
        num = 'ocho...' if iso == 'FRA' else NUM[n]
        ex = EXTRA.get(iso)
        sep = ':' if iso == 'NPL' else ',' if iso == 'SRB' else ('' if num.endswith('...') else '.')
        txt = f'{nm}:|{num}{sep}' + (f'|{ex}' if ex else '')
        add('n_' + iso, txt)
        if iso in BALL: add('c_' + iso, BALL[iso][0], BALL[iso][1], iso)
        for sp in SPA.get(iso, []):
            for lid, t in sp['lines']: add(lid, t)
for i, tx in FINAL: add(i, tx)
cnt = [0] * 4
for c in countries: cnt[c['cat']] += 1
from num2words import num2words
def num_say(n): return num2words(n, lang='es')
END = [('e1', 'Y este es el resultado final.'),
       ('e2', f'Sin vecinos:|{num_say(cnt[0])} países.|De uno a tres:|{num_say(cnt[1])}.|De cuatro a seis:|{num_say(cnt[2])}.|Y siete o más:|{num_say(cnt[3])}.'),
       ('e3', '¿Cuántos vecinos tiene tu país?|Te leo en los comentarios.')]
for i, tx in END: add(i, tx)
json.dump({'order': order, 'lines': lines, 'countries': countries, 'groups': {g: l for g, (l, _) in GROUPS.items()}, 'cats': cnt,
           'specials': [{k: v for k, v in sp.items() if k != 'lines'} | {'ids': [l[0] for l in sp['lines']]} for sp in SPECIALS]},
          open('/home/claude/fr/data/script.json', 'w'), ensure_ascii=False, indent=1)
if __name__ == '__main__':
    print(len(countries), 'países', len(order), 'líneas', sum(len(lines[i]['text']) for i in order), 'caracteres', cnt)
