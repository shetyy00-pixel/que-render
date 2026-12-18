# Story data for "Where is Christmas banned?" (GeoCrazy, 16:9)
# categories, card texts and the beat list (visit order + narration lines + country clips)

BAN, RES, PAST, NOH, HOL = 'ban', 'res', 'past', 'noh', 'hol'

PAST_SET = {'USA', 'CUB', 'GBR', 'RUS', 'ALB'}
BAN_SET = {'SOM', 'BRN', 'PRK'}
RES_SET = {'SAU', 'MDV', 'TJK', 'CHN'}
NOH_SET = set('AFG DZA AZE BHR BTN KHM COM DJI IRN ISR JPN KWT LAO LBY MRT MNG OMN QAT TUN TKM ARE UZB VNM YEM TUR THA MAR'.split())
JAN7 = set('RUS EGY ETH ERI KAZ KGZ GEO SRB MNE MKD'.split())   # main Christmas holiday on Jan 7
assert len(NOH_SET) == 27

def category(iso):
    if iso in BAN_SET: return BAN
    if iso in RES_SET: return RES
    if iso in PAST_SET: return PAST
    if iso in NOH_SET: return NOH
    return HOL

NAME = {'USA': 'UNITED STATES', 'GBR': 'UNITED KINGDOM', 'COD': 'DR CONGO', 'COG': 'CONGO', 'CAF': 'CENTRAL AFRICAN REP.',
        'ARE': 'UAE', 'BIH': 'BOSNIA', 'DOM': 'DOMINICAN REP.', 'TTO': 'TRINIDAD & TOBAGO', 'STP': 'SÃO TOMÉ',
        'ATG': 'ANTIGUA & BARBUDA', 'VCT': 'ST VINCENT', 'KNA': 'ST KITTS & NEVIS', 'LCA': 'ST LUCIA', 'PRK': 'NORTH KOREA',
        'KOR': 'SOUTH KOREA', 'PSE': 'PALESTINE', 'VAT': 'VATICAN CITY', 'CIV': "CÔTE D'IVOIRE", 'FSM': 'MICRONESIA',
        'MKD': 'NORTH MACEDONIA', 'CZE': 'CZECHIA', 'SWZ': 'ESWATINI', 'TLS': 'TIMOR-LESTE', 'GNQ': 'EQ. GUINEA',
        'MHL': 'MARSHALL ISLANDS', 'SLB': 'SOLOMON ISLANDS', 'PNG': 'PAPUA NEW GUINEA', 'SSD': 'SOUTH SUDAN'}

PILL = {BAN: 'BANNED', RES: 'RESTRICTED', PAST: 'BANNED IN THE PAST', NOH: 'NOT A HOLIDAY', HOL: 'HOLIDAY'}
DEFAULT = {BAN: 'Christmas is banned', RES: 'Christmas is restricted', PAST: 'Banned in the past',
           NOH: 'Allowed, but a normal working day', HOL: 'Dec 25 is a public holiday'}

# hero cards: headline + bullets
HERO = {
    'USA': ('BANNED IN BOSTON', ['Massachusetts banned it 1659-1681', 'Celebrating cost a 5-shilling fine']),
    'CAN': (None, ['Dec 25 is a public holiday']),
    'MEX': (None, ['Dec 25 is a public holiday']),
    'CUB': ('CANCELLED FOR SUGAR', ['No Christmas holiday 1969-1997', 'Back just before the Pope visited']),
    'VEN': ('CHRISTMAS IN OCTOBER', ['2025 decree: the season starts Oct 1']),
    'GBR': ('BANNED BY PARLIAMENT', ['England: banned from 1647 to 1660', 'Scotland: a holiday only since 1958']),
    'RUS': ('THE SOVIET BAN', ['1929: Christmas trees banned', 'Today: Christmas on January 7']),
    'ALB': ('ATHEIST STATE', ['All religion banned 1967-1990']),
    'UKR': ('NEW DATE', ['Moved Christmas to Dec 25 in 2023']),
    'TUR': ("SANTA'S HOMELAND", ['Not a public holiday', 'St Nicholas was bishop of Myra']),
    'NGA': (None, ['Dec 25 is a public holiday']),
    'KEN': (None, ['Dec 25 is a public holiday']),
    'ZAF': ('SUMMER CHRISTMAS', ['Dec 25 is a public holiday']),
    'ETH': ('GENNA', ['Christmas on January 7']),
    'EGY': ('COPTIC CHRISTMAS', ['National holiday on January 7']),
    'SOM': ('BANNED IN 2015', ['"No activity at all"', 'Only inside the AU base']),
    'PSE': ('BETHLEHEM', ['The tree stayed dark for 2 years', 'Lit up again in Dec 2025']),
    'ISR': (None, ['Not a public holiday']),
    'IRQ': ('NEW HOLIDAY', ['National holiday since 2018']),
    'IRN': ('CHURCHES ONLY', ['Armenian and Assyrian churches']),
    'SAU': ('NO CHURCHES', ['Public non-Muslim worship banned', 'Decorations on sale since ~2020']),
    'IND': (None, ['Dec 25 is a public holiday']),
    'BGD': (None, ['Dec 25 is a public holiday']),
    'PAK': ('DOUBLE HOLIDAY', ["Christmas + Jinnah's birthday"]),
    'MDV': ('RESORTS ONLY', ['2023: police warning on islands', 'Resorts still celebrate']),
    'TJK': ('NO TREES IN SCHOOL', ['2015: school trees and gifts banned', '2013: Father Frost off TV']),
    'JPN': ('A KFC CHRISTMAS', ['Only about 1% Christian', 'KFC tradition since 1974']),
    'CHN': ('LOCAL BANS', ['Not banned nationwide', '2018: Langfang removed decorations']),
    'AUS': ('SUMMER CHRISTMAS', ['Dec 25 is a public holiday']),
    'NZL': ('SUMMER CHRISTMAS', ['Dec 25 is a public holiday']),
    'BRN': ('BANNED IN PUBLIC', ['2014-2015: public celebrations banned', 'Up to 5 years in prison']),
    'PRK': ('NO CHRISTMAS', ['#1 on the Open Doors list (2026)', "Dec 24: Kim Jong-suk's birthday"]),
}
GULF = {'ARE', 'QAT', 'KWT', 'BHR', 'OMN'}

def card_lines(iso):
    c = category(iso)
    if iso in HERO: return HERO[iso]
    if iso in GULF: return (None, ['Not a holiday, but churches exist'])
    if iso in JAN7 and c == HOL: return (None, ['Christmas holiday on January 7'])
    if iso == 'ARM': return (None, ['Christmas holiday on January 6'])
    return (None, [DEFAULT[c]])

# stamps on the map
STAMP = {PAST: 'BAN LIFTED', BAN: 'BANNED', RES: 'RESTRICTED'}

# ---------------------------------------------------------------- beats
# Each beat: dict(say=[...], visits=[...], kind=...)
#  say: narration line numbers (int, 1-based in 1_NARRADOR.txt) and 'P:ISO' country clips, in order
#  visits: (iso, anchor) ; anchor None = spread evenly, ('w', line, 'word') = arrive on that word, 'start' = at beat start
#  ev: extra events  (name, anchor)
SWEEP = 0.55      # seconds per quick visit when nothing is said

def V(*isos): return [(i, None) for i in isos]

BEATS = [
    # ------------------------------------------------ hook
    dict(kind='tease', say=[1], tease='BRN'),
    dict(kind='tease', say=[2], tease='CUB'),
    dict(kind='tease', say=[3], tease='PRK'),
    dict(kind='title', say=[4]),
    dict(kind='legend', say=[5, 6]),
    dict(kind='pew', say=[7]),
    # ------------------------------------------------ R1 Americas
    dict(kind='round', say=[8], round=('ROUND 1', 'THE AMERICAS'), view='amer'),
    dict(say=[9, 'P:USA', 10, 11], visits=[('USA', 'start')], ev=[('stamp', ('w', 11, 'purple'))]),
    dict(say=[12, 'P:MEX'], visits=[('CAN', 'start'), ('MEX', ('w', 12, 'mexico'))]),
    dict(say=[], visits=V('GTM', 'BLZ', 'SLV', 'HND', 'NIC', 'CRI', 'PAN', 'BHS')),
    dict(say=[13, 'P:CUB', 14], visits=[('CUB', 'start')], ev=[('stamp', ('w', 14, 'purple'))]),
    dict(say=[], visits=V('JAM', 'HTI', 'DOM', 'KNA', 'ATG', 'DMA', 'LCA', 'VCT', 'BRB', 'GRD', 'TTO')),
    dict(say=[15, 'P:VEN'], visits=[('VEN', 'start')]),
    dict(say=[16], visits=[('BRA', 'start')] + V('GUY', 'SUR', 'PRY', 'URY', 'ARG', 'CHL', 'BOL', 'PER', 'ECU', 'COL')),
    # ------------------------------------------------ R2 Europe
    dict(kind='round', say=[17], round=('ROUND 2', 'EUROPE'), view='eur'),
    dict(say=[18, 'P:GBR', 19, 20], visits=[('GBR', 'start')], ev=[('stamp', ('w', 19, 'came'))]),
    dict(say=[], visits=V('IRL', 'ISL', 'NOR', 'SWE', 'FIN', 'DNK', 'NLD', 'BEL', 'LUX', 'FRA', 'MCO', 'AND', 'ESP', 'PRT')),
    dict(say=[21, 'P:RUS', 22, 23], visits=[('RUS', 'start')], ev=[('stamp', ('w', 22, 'tree'))]),
    dict(say=[], visits=V('EST', 'LVA', 'LTU', 'BLR', 'POL', 'DEU', 'CHE', 'LIE', 'AUT', 'ITA', 'SMR', 'VAT', 'MLT',
                          'SVN', 'HRV', 'BIH', 'SRB', 'MNE')),
    dict(say=[24], visits=[('ALB', 'start')], ev=[('stamp', ('w', 24, 'until'))]),
    dict(say=[], visits=V('MKD', 'GRC', 'BGR', 'ROU', 'MDA')),
    dict(say=[25, 'P:UKR'], visits=[('UKR', 'start')]),
    dict(kind='subscribe', say=[26], visits=V('CZE', 'SVK', 'HUN')),
    dict(say=[27], visits=V('CYP')),
    dict(say=[28, 29, 'P:TUR', 30], visits=[('TUR', 'start')]),
    # ------------------------------------------------ R3 Africa
    dict(kind='round', say=[31], round=('ROUND 3', 'AFRICA'), view='afr'),
    dict(say=[32, 'P:ZAF'], visits=[('NGA', 'start'), ('KEN', ('w', 32, 'kenya')), ('ZAF', ('w', 32, 'south'))]),
    dict(say=[], visits=V('LSO', 'SWZ', 'NAM', 'BWA', 'ZWE', 'MOZ', 'MDG', 'MUS', 'SYC', 'COM', 'MWI', 'ZMB', 'AGO',
                          'COD', 'COG', 'GAB', 'STP', 'GNQ', 'CMR', 'CAF', 'TCD', 'NER', 'BEN', 'TGO', 'GHA', 'CIV',
                          'LBR', 'SLE', 'GIN', 'GNB', 'GMB', 'SEN', 'CPV', 'MLI', 'BFA')),
    dict(say=[], visits=V('UGA', 'RWA', 'BDI', 'TZA', 'SSD', 'SDN', 'ERI', 'DJI')),
    dict(say=[33], visits=[('ETH', 'start')]),
    dict(say=[34], visits=[('EGY', 'start')]),
    dict(say=[35], visits=[('LBY', ('w', 35, 'north'))] + V('TUN', 'DZA', 'MAR', 'MRT')),
    dict(say=[36, 37, 38, 'P:SOM', 39], visits=[('SOM', ('w', 36, 'somalia'))], ev=[('stamp', ('w', 39, 'red'))]),
    # ------------------------------------------------ R4 Middle East
    dict(kind='round', say=[40], round=('ROUND 4', 'THE MIDDLE EAST'), view='mea'),
    dict(say=[41, 42, 43, 'P:PSE'], visits=[('PSE', 'start')]),
    dict(say=[44], visits=[('ISR', 'start')]),
    dict(say=[45], visits=[('LBN', 'start'), ('SYR', ('w', 45, 'syria')), ('JOR', ('w', 45, 'jordan'))]),
    dict(say=[46, 'P:IRQ'], visits=[('IRQ', 'start')]),
    dict(say=[47], visits=[('IRN', 'start')]),
    dict(say=[48, 49, 'P:SAU', 50], visits=[('SAU', 'start')], ev=[('stamp', ('w', 50, 'orange'))]),
    dict(say=[51], visits=[('ARE', ('w', 51, 'emirates')), ('QAT', ('w', 51, 'qatar')), ('KWT', ('w', 51, 'kuwait')),
                           ('BHR', ('w', 51, 'bahrain'))] + V('OMN', 'YEM')),
    dict(say=[], visits=V('GEO', 'ARM', 'AZE')),
    # ------------------------------------------------ R5 Asia + Oceania
    dict(kind='round', say=[52], round=('ROUND 5', 'ASIA'), view='asia'),
    dict(say=[53], visits=[('IND', 'start'), ('BGD', ('w', 53, 'bangladesh'))]),
    dict(say=[], visits=V('NPL', 'BTN', 'LKA')),
    dict(say=[54, 'P:PAK'], visits=[('PAK', 'start')]),
    dict(say=[55, 56, 'P:MDV', 57], visits=[('MDV', 'start')], ev=[('stamp', ('w', 57, 'orange'))]),
    dict(say=[], visits=V('AFG', 'TKM', 'UZB', 'KAZ', 'KGZ')),
    dict(say=[58, 'P:TJK', 59], visits=[('TJK', 'start')], ev=[('stamp', ('w', 59, 'orange'))]),
    dict(say=[], visits=V('MNG', 'KOR')),
    dict(say=[60, 61, 'P:JPN'], visits=[('JPN', 'start')]),
    dict(say=[62, 63, 'P:CHN', 64], visits=[('CHN', 'start')], ev=[('stamp', ('w', 64, 'orange'))]),
    dict(say=[], visits=V('MMR', 'THA', 'LAO', 'VNM', 'KHM', 'MYS', 'SGP', 'IDN', 'PHL', 'TLS')),
    dict(say=[65, 'P:AUS'], visits=[('AUS', 'start'), ('NZL', ('w', 65, 'zealand'))]),
    dict(say=[], visits=V('PNG', 'SLB', 'VUT', 'FJI', 'TON', 'WSM', 'TUV', 'KIR', 'NRU', 'MHL', 'FSM', 'PLW')),
    # ------------------------------------------------ final round
    dict(kind='round', say=[66], round=('FINAL ROUND', 'THE STRICTEST'), view='fin'),
    dict(say=[67, 68, 69, 'P:BRN', 70], visits=[('BRN', 'start')], ev=[('stamp', ('w', 70, 'red'))]),
    dict(say=[71, 72, 73, 74, 'P:PRK', 75], visits=[('PRK', ('w', 71, 'north'))], ev=[('stamp', ('w', 75, 'red'))]),
    # ------------------------------------------------ recap
    dict(kind='recap', say=[76, 77, 78, 79, 80]),
]

# fun-fact icons (emoji) popping next to hero countries: (iso, emoji, anchor)
ICONS = [
    ('USA', '⚖️', ('w', 10, 'illegal')), ('USA', '🪙', ('w', 10, 'fine')),
    ('CUB', '🌾', ('w', 13, 'sugar')), ('CUB', '⛪', ('w', 14, 'pope')),
    ('VEN', 'CAL:OCT:1', ('w', 15, 'october')),
    ('GBR', '💂', ('w', 18, 'soldiers')), ('GBR', '🍗', ('w', 18, 'food')), ('GBR', '👑', ('w', 19, 'king')),
    ('RUS', '🎄', ('w', 21, 'trees')), ('RUS', '🎆', ('w', 23, 'eve')),
    ('TUR', '🎅', ('w', 29, 'santa')),
    ('SOM', '🚫', ('w', 37, 'banned')),
    ('PSE', '🎄', ('w', 42, 'tree')), ('PSE', '✨', ('w', 43, 'lit')),
    ('SAU', '🛍️', ('w', 49, 'shops')),
    ('MDV', '🏝️', ('w', 56, 'resorts')),
    ('TJK', '🎁', ('w', 58, 'gifts')), ('TJK', '📺', ('w', 58, 'television')),
    ('JPN', '🍗', ('w', 61, 'kfc')),
    ('CHN', '🎄', ('w', 63, 'trees')),
    ('AUS', '☀️', ('w', 65, 'summer')),
    ('BRN', '🎅', ('w', 69, 'santa')), ('BRN', '⛓️', ('w', 69, 'prison')),
    ('PRK', '⛓️', ('w', 72, 'camps')), ('PRK', 'CAL:DEC:24', ('w', 73, 'december')), ('PRK', '🎂', ('w', 73, 'birthday')), ('PRK', '🎄', ('w', 74, 'tower')),
]
