# Construye la línea de tiempo del vídeo (out/timeline.json) y el guion (out/guion_*.txt).
import json, math, sys
sys.path.insert(0, '/home/claude/geoloco_ant/tools')
from common import *

C = json.load(open(f'{ROOT}/data/countries.json'))
NAMES = {'COD': 'DR Congo', 'COG': 'Rep. of the Congo', 'VAT': 'Vatican City', 'KNA': 'St Kitts and Nevis',
         'VCT': 'St Vincent & Grenadines', 'LCA': 'Saint Lucia', 'STP': 'São Tomé and Príncipe',
         'GMB': 'The Gambia', 'TLS': 'Timor-Leste', 'CIV': "Côte d'Ivoire", 'CZE': 'Czechia',
         'BIH': 'Bosnia and Herzegovina', 'ARE': 'United Arab Emirates', 'FSM': 'Micronesia'}
BY = {}
for c in C:
    c['name'] = NAMES.get(c['iso'], c['en'])
    BY[c['iso']] = c
REGION_ES = {'Africa': 'Africa', 'Americas': 'Americas', 'Asia': 'Asia', 'Europe': 'Europe', 'Oceania': 'Oceania'}

# ---------------------------------------------------------------- estado del constructor
T = dict(t=0.0, voice=0.0)
LINES, EVENTS, UI, SFX, CAM, ROUNDS = [], [], [], [], [], []
nline = {'N': 0, 'P': 0}

import os
_VD = json.load(open(f'{ROOT}/out/voice_durs.json')) if os.path.exists(f'{ROOT}/out/voice_durs.json') else {}
_vid = {'N': 0, 'P': 0}
PACE = float(os.environ.get('PACE', '1.25')); HOLDN = float(os.environ.get('HOLDN', '1.3'))
def vdur(text, kind='N'):
    # duración real de la voz si ya la tenemos (out/voice_durs.json), si no, estimada
    _vid[kind] += 1
    k = f'{kind}{_vid[kind]:02d}'
    if k in _VD: return _VD[k] + 0.05
    return len(text) / 15.0 + 0.2

def say(text, who='N', at=None, gap=float(os.environ.get('GAP','0.25'))):
    t0 = max(at if at is not None else T['t'], T['voice'] + gap)
    kind = 'N' if who == 'N' else 'P'
    d = vdur(text, kind)
    nline[kind] += 1
    LINES.append(dict(id=f'{kind}{nline[kind]:02d}', who=who, text=text, t0=round(t0, 3), t1=round(t0 + d, 3)))
    T['voice'] = t0 + d
    return t0, t0 + d

def ui(kind, t0, t1, **kw):
    UI.append(dict(kind=kind, t0=round(t0, 3), t1=round(t1, 3), **kw))

def sfx(t, kind, vol=1.0):
    SFX.append(dict(t=round(t, 3), kind=kind, vol=vol))

def cam(t, s, host=HOST_SCREEN, dur=1.2):
    """Mueve la cámara para que la Antártida quede en 'host' (px) con escala s (km/px)."""
    hx, hy = HOST_C
    cx = hx - (host[0] - W / 2) * s
    cy = hy + (host[1] - H / 2) * s
    CAM.append(dict(t=round(t, 3), dur=dur, cx=cx, cy=cy, s=s))

Z = cells()
HOST_C = (float((Z['x'].min() + Z['x'].max()) / 2), float((Z['y'].min() + Z['y'].max()) / 2))

def world_at(px, py, s, host=HOST_SCREEN):
    hx, hy = HOST_C
    cx = hx - (host[0] - W / 2) * s; cy = hy + (host[1] - H / 2) * s
    return cx + (px - W / 2) * s, cy - (py - H / 2) * s

# ---------------------------------------------------------------- rondas y países
R = dict(cur=None)

def start_round(num, title, scale, intro_text, host=HOST_SCREEN):
    t = T['t'] + 0.3
    rd = dict(num=num, title=title, t0=t, s=scale, host=host, filled=0.0, cell=0, count=0, queue=[])
    ROUNDS.append(rd); R['cur'] = rd
    cam(t, scale, host, 1.3)
    ui('round_card', t + 0.2, t + 2.6, num=num, title=title)
    sfx(t + 0.2, 'whoosh_big', 0.8)
    a, b = say(intro_text, at=t + 0.25)
    T['t'] = max(t + 1.9, b + 0.1)
    rd['t_hud'] = t + 0.2
    return rd

ARR = dict(over=None)
def arrival(rd, big=False):
    if ARR['over'] is not None: return ARR['over']
    px = 430 if rd['s'] < 8 else 470
    return world_at(px, 545, rd['s'], rd['host'])

def cam_c(t, cx, cy, s, dur=1.2):
    CAM.append(dict(t=round(t, 3), dur=dur, cx=cx, cy=cy, s=s))

def country(iso, narr=None, bubble=None, result=None, mode='normal', step=None, pour=None, force_fit=None):
    rd = R['cur']; c = BY[iso]; area = c['area']
    free = ANT_AREA - rd['filled']
    fits = area <= free + 1e-6 if force_fit is None else force_fit
    t_in = T['t']
    ax, ay = arrival(rd)
    ev = dict(iso=iso, iso2=c['iso2'].lower(), name=c['name'], area=area, round=rd['num'], t_in=round(t_in, 3),
              fits=bool(fits), ax=ax, ay=ay, mode=mode, idx=rd['count'] + (1 if fits else 0),
              free_before=free)
    sfx(t_in, 'pop', 0.5 if mode == 'normal' else 0.16)
    if mode == 'normal':
        tt = t_in + 0.35
        if narr:
            a, b = say(narr, at=t_in + 0.15); tt = b
        if fits:
            if bubble:
                a, b = say(bubble, who=c['name'], at=tt + 0.05)
                ev['bubble'] = dict(text=bubble, t0=round(a - 0.15, 3), t1=round(b + 0.35, 3)); tt = b + 0.1
            t_pour = max(tt + 0.1, t_in + 0.9)
            ncell = cell_slice(rd, area)
            P = pour if pour else min(2.0, 0.95 + 0.11 * math.log2(1 + ncell))
            ev.update(t_pour=round(t_pour, 3), P=round(P, 3))
            sfx(t_pour, 'whoosh', 0.6)
            t_done = t_pour + P
            commit(rd, ev, area, t_done)
            end = t_done + HOLDN
            if result:
                a, b = say(result, at=t_pour + 0.35); end = max(end, b + 0.2)
            ev['t_out'] = round(t_done, 3)
            T['t'] = end
        else:
            # no cabe: se pone encima del hueco libre, se oscurece y sale el cartel
            t_move = max(tt + 0.05, t_in + 0.8)
            t_ban = t_move + 0.6
            ev.update(t_move=round(t_move, 3), t_ban=round(t_ban, 3))
            sfx(t_ban, 'buzz', 0.8)
            fx, fy = free_centroid(rd)
            ev.update(fx=fx, fy=fy, sobran=area - free)
            te = t_ban + 0.5
            if result:
                a, b = say(result, at=t_ban + 0.15); te = b
            if bubble:
                a, b = say(bubble, who=c['name'], at=te + 0.1)
                ev['bubble'] = dict(text=bubble, t0=round(a - 0.15, 3), t1=round(b + 0.35, 3)); te = b
            t_leave = te + 0.35
            ev.update(t_leave=round(t_leave, 3), t_out=round(t_leave + 0.55, 3))
            T['t'] = t_leave + 0.5
    else:
        # modo rápido: aparece y se vierte enseguida; los siguientes se solapan
        st = (step or 0.6) * PACE
        nb = 0
        if narr:
            a, b = say(narr, at=t_in + 0.05); nb = b - 0.4
        if bubble:
            a, b = say(bubble, who=c['name'], at=(T['voice'] + 0.05))
            ev['bubble'] = dict(text=bubble, t0=round(a - 0.15, 3), t1=round(b + 0.35, 3))
        t_pour = t_in + min(0.32, st * 0.45)
        if bubble: t_pour = max(t_pour, ev['bubble']['t1'] - 0.2)
        ncell = cell_slice(rd, area)
        P = pour if pour else min(1.6, 0.42 + 0.09 * math.log2(1 + ncell) + 0.25 * st)
        ev.update(t_pour=round(t_pour, 3), P=round(P, 3))
        if ncell >= 30: sfx(t_pour, 'whoosh', 0.2)
        t_done = t_pour + P
        commit(rd, ev, area, t_done)
        ev['t_out'] = round(t_done, 3)
        T['t'] = max(t_in + st, t_pour + 0.05, nb)
    EVENTS.append(ev)
    return ev

def cell_slice(rd, area):
    c0 = int(round(rd['filled'] / HEX_AREA)); c1 = int(round((rd['filled'] + area) / HEX_AREA))
    return c1 - c0

def commit(rd, ev, area, t_done):
    c0 = int(round(rd['filled'] / HEX_AREA)); c1 = int(round((rd['filled'] + area) / HEX_AREA))
    ev.update(c0=c0, c1=c1, filled_before=rd['filled'], filled_after=rd['filled'] + area)
    rd['filled'] += area; rd['count'] += 1; ev['idx'] = rd['count']
    sfx(t_done, 'ding', 0.4 if ev['mode'] == 'normal' else 0.1)

def free_centroid(rd):
    c0 = int(round(rd['filled'] / HEX_AREA))
    if c0 >= NCELLS: return HOST_C
    return float(Z['x'][c0:].mean()), float(Z['y'][c0:].mean())

def end_round(text=None, tag=None, hold=0.6):
    rd = R['cur']
    t = T['t'] + 0.1
    if tag:
        ui('tag', t, t + 3.2, text=tag); sfx(t, 'sparkle', 0.7)
    if text:
        a, b = say(text, at=t + 0.1); t = b
    t_clear = max(t + hold * 0.5, T['t'] + 1.0)
    rd['t_clear'] = round(t_clear, 3); rd['t1'] = round(t_clear + 0.8, 3)
    sfx(t_clear, 'sweep', 0.5)
    T['t'] = t_clear + 0.75

# ====================================================================== GUION
# --- INTRO
cam(0.0, 11.0, (960, 540), 0.01)
ui('title', 0.15, 3.4)
sfx(0.25, 'whoosh_big', 0.9)
say('How many countries can fit inside Antarctica? The answer is way bigger than you think.', at=0.3)
cam(2.2, S_MAIN, HOST_SCREEN, 1.6)
sfx(2.3, 'zoom', 0.5)
ui('hexify', 3.6, 4.4)
cam(4.4, S_MAIN * 0.94, (HOST_SCREEN[0] - 40, HOST_SCREEN[1]), 22.0)                       # el hielo se convierte en hexágonos
sfx(3.6, 'shimmer', 0.6)
ui('host_eyes', 4.3, 9999)
sfx(4.3, 'pop', 0.6)
ui('info', 4.0, 25.0)
ui('teaser', 4.5, 7.6)
sfx(4.6, 'sparkle', 0.5); sfx(6.9, 'sweep', 0.4)
a, b = say('Antarctica covers fourteen point two million square kilometers. That is bigger than all of Europe.')
a, b = say('Hi! Tons of space... and tons of ice!', who='Antarctica', at=b + 0.05)
ui('bubble_host', a - 0.15, b + 0.4, text='Hi! Tons of space... and tons of ice!')
a, b = say('We split it into two thousand eight hundred and forty hexagons, five thousand square kilometers each.', at=b + 0.1)
ui('hexpulse', a + 0.3, a + 2.5)
a, b = say('A country only fits if it fits into the free space that is left.', at=b + 0.1)
ui('rule', a, b + 0.6); sfx(a, 'pop', 0.5)
a, b = say('Drop your guess in the comments. We will check it at the end.', at=b + 0.1)
ui('guess', a, b + 0.5); sfx(a, 'pop', 0.5)
UI[[u['kind'] for u in UI].index('info')]['t1'] = b + 0.5
T['t'] = b + 0.4

# --- RONDA 1: LOS GIGANTES
start_round(1, 'THE GIANTS', S_GIANT, 'Round one: the giants.', host=(1300, 560))
country('RUS', narr='We start with the largest country in the world: Russia.',
        result='It does not fit! Russia is almost three million square kilometers too big.',
        bubble='Sorry... I am just too big!')
country('CAN', narr='Canada, the second largest country in the world...', bubble='Nice and chilly! Just like home.',
        result='It fits! Canada alone fills seventy percent.')
country('CHN', narr='What about China?', result='No way. Only four point two million square kilometers were left.',
        bubble='Hey! Make some room!')
country('USA', narr='The United States?', result='Not even close.',
        bubble='Are you sure there is no gap somewhere?')
country('IND', narr='And India?', bubble='Excuse me, coming through!',
        result='It fits! Antarctica is now ninety-three percent full.')
end_round('Only two giants fit at the same time. Next round!')

# --- RONDA 2: SUDAMÉRICA
start_round(2, 'SOUTH AMERICA', S_MAIN, 'Round two: South America, the closest continent to Antarctica.')
country('BRA', narr='Brazil, the giant of South America...', bubble='So cold! Where is the beach?',
        result='It fits! Brazil alone fills sixty percent.')
country('ARG', narr='Argentina...', bubble='Plenty of room down here!', result='In!')
country('PER', narr='Peru...', result='Fits too!')
country('COL', narr='Colombia...', bubble='Yes! I made it!', result='In! We are at ninety-six percent.')
country('BOL', narr='And Bolivia?', result='Too big. Only four hundred and eighty-five thousand square kilometers were left.',
        bubble='Oops! I will not fit in there.')
country('ECU', narr='But Ecuador...', result='Does fit!')
country('URY', narr='And Uruguay...', bubble='I will squeeze in!', result='Just barely!')
UI.append(dict(kind='tag', t0=round(T['t'] - 0.4, 3), t1=round(T['t'] + 2.4, 3), text='99.8% FULL!'))
country('CHL', narr='And Chile?', result='It does not fit... even though it is the closest country to Antarctica.',
        bubble='But we are neighbors!')
end_round('Six South American countries inside. Antarctica is packed!')

# --- SUSCRIPCIÓN
t = T['t'] + 0.2
a, b = say('Enjoying this? Subscribe to GeoLoco. It is free and it helps us a lot.', at=t + 0.3)
ui('subscribe', t, b + 1.2, click=round(a + 2.3, 3))
sfx(t, 'whoosh', 0.5); sfx(a + 2.3, 'click', 0.9); sfx(a + 2.45, 'ding', 0.6)
T['t'] = b + 1.4

# --- RONDA 3: EUROPA
start_round(3, 'EUROPE', S_MAIN, 'Round three: Europe, without Russia. Can all forty-four countries fit?')
eu = sorted([c for c in C if c['region'] == 'Europe' and c['iso'] != 'RUS'], key=lambda c: -c['area'])
country('UKR', narr='Ukraine, the largest country entirely in Europe...', result='In!')
country('FRA', narr='France...', bubble='Oh là là... so cold!')
country('ESP', narr='Spain...', bubble='There is room for everyone!')
rest = [c['iso'] for c in eu[3:]]
for i, iso in enumerate(rest):
    a = BY[iso]['area']
    st = 0.8 if a > 200000 else (0.55 if a > 40000 else 0.42)
    narr = None
    if i == 0: narr = 'And now, all the rest, from biggest to smallest.'
    if iso == 'ITA': narr = 'Italy...'
    if iso == 'GBR': narr = 'The United Kingdom...'
    if iso == 'POR' or iso == 'PRT': narr = 'Portugal...'
    if iso == 'VAT':
        country(iso, mode='fast', step=1.6, bubble='I fit anywhere!')
    else:
        country(iso, mode='fast', step=st, narr=narr)
end_round('All forty-four fit! The whole of Europe without Russia covers only forty-two percent of Antarctica.',
          tag='ALL OF EUROPE FITS!')

# --- RONDA 4: ÁFRICA
start_round(4, 'AFRICA', S_MAIN, 'Round four: Africa, from biggest to smallest.')
country('DZA', narr='Algeria, the largest country in Africa...', result='In!')
country('COD', narr='The Democratic Republic of the Congo...', result='In too!')
country('SDN', narr='Sudan...', mode='fast', step=1.5)
country('LBY', narr='Libya...', mode='fast', step=1.4)
country('TCD', narr='Chad...', mode='fast', step=1.3)
country('NER', narr='Niger...', mode='fast', step=1.3)
country('AGO', narr='Angola...', mode='fast', step=1.3)
country('MLI', narr='And Mali.', result=None, mode='fast', step=1.6)
a, b = say('Eight African countries, and Antarctica is ninety-four percent full!', at=T['t'] + 0.5)
T['t'] = b + 0.3
country('ZAF', narr='South Africa?', result='It does not fit. Only eight hundred thousand square kilometers were left.',
        bubble='Not even with a shoehorn!')
country('ZMB', narr='But Zambia does...', bubble='Phew, that was close!', result='A perfect squeeze!')
country('GNB', narr='And to finish it off, Guinea-Bissau.', bubble='Not even a pin fits in here now!')
end_round('Ten African countries... and Antarctica is ninety-nine point nine percent full!', tag='99.9% FULL!')

# --- RONDA 5: LOS QUE HABLAN ESPAÑOL
start_round(5, 'SPANISH-SPEAKING', S_MAIN, 'Round five: the Spanish-speaking countries. Can all twenty fit at once?')
hisp = ['ARG', 'MEX', 'PER', 'COL', 'BOL', 'VEN', 'CHL', 'ESP', 'PRY', 'ECU', 'URY', 'NIC', 'HND', 'CUB', 'GTM',
        'PAN', 'CRI', 'DOM', 'GNQ', 'SLV']
assert sorted(hisp, key=lambda i: -BY[i]['area']) == hisp
country('ARG', narr='Argentina...', mode='fast', step=1.6)
country('MEX', narr='Mexico...', mode='fast', step=1.6, bubble='¡Órale! So cold!')
country('PER', narr='Peru...', mode='fast', step=1.4)
country('COL', narr='Colombia...', mode='fast', step=1.4)
country('BOL', narr='Bolivia, which did not fit before... now it does!', mode='fast', step=1.2)
country('VEN', narr='Venezuela...', mode='fast', step=1.3)
country('CHL', narr='And Chile, finally inside!', bubble='Hello again, neighbors!', mode='fast', step=1.3)
country('ESP', narr='Spain...', bubble='¡Hola, amigos!', mode='fast', step=1.3)
country('PRY', narr='And the rest, from biggest to smallest...', mode='fast', step=1.0)
for iso in ['ECU', 'URY', 'NIC', 'HND', 'CUB', 'GTM', 'PAN', 'CRI', 'DOM']:
    country(iso, mode='fast', step=0.75)
country('GNQ', narr='Equatorial Guinea, the only country in Africa where Spanish is official.', mode='fast', step=1.2)
country('SLV', narr='And El Salvador.', mode='fast', step=1.4)
end_round('All twenty fit! And there is still room for four more Spains.',
          tag='ALL 20 FIT!')

# --- RONDA FINAL: DEL MÁS PEQUEÑO AL MÁS GRANDE
start_round(6, 'SMALLEST TO LARGEST', S_MAIN,
            'Final round: every country in the world, from smallest to largest... until one does not fit.')
order = sorted(C, key=lambda c: c['area'])
LINES_AT = {
    1: 'We start with the smallest country in the world: Vatican City. Zero point four four square kilometers.',
    2: 'Then Monaco... Nauru... Tuvalu... San Marino...',
    12: 'They are so small you can barely see them.',
    31: 'Thirty countries... and less than zero point two percent full!',
    48: 'Let us speed up.',
    61: 'Sixty countries... and only four percent.',
    101: 'One hundred countries! And almost three quarters is still free.',
    119: 'With the United Kingdom, we pass the halfway mark.',
    125: 'Italy...',
    133: 'Germany...',
    134: 'Japan...',
    135: 'Norway...',
    137: 'Paraguay... in! Ninety-four percent.',
    138: 'Iraq... fits too! One hundred and thirty-eight countries!',
}
C0x, C0y = float(Z['x'][0]), float(Z['y'][0])
ZOOMS = {1: 2.8, 31: 3.9, 61: 5.0}
for k, c in enumerate(order, start=1):
    if k == 139: break
    if k in ZOOMS:
        sz = ZOOMS[k]
        # el primer hueco de la Antártida (punta de la península) a la derecha y los países llegando por la izquierda
        ccx = C0x - (1150 - W / 2) * sz * (2.8 / sz) ** 0.6
        ccy = C0y + (450 - H / 2) * sz
        cam_c(T['t'] - 0.6, ccx, ccy, sz, 1.4)
        ARR['over'] = (ccx + (560 - W / 2) * sz, ccy - (600 - H / 2) * sz)
    if k == 101:
        cam(T['t'] - 0.6, S_MAIN, HOST_SCREEN, 1.6)
        ARR['over'] = None
    if k == 1: st = 3.0
    elif k <= 10: st = 0.8
    elif k <= 30: st = 0.5
    elif k <= 60: st = 0.4
    elif k <= 100: st = 0.34
    elif k <= 120: st = 0.5
    elif k <= 132: st = 0.65
    else: st = 1.2
    narr = LINES_AT.get(k)
    if narr:
        T['t'] = max(T['t'], T['voice'] - 0.05)
    bub = 'Hello? Can anyone see me?' if k == 1 else None
    country(c['iso'], mode='fast', step=st, narr=narr, bubble=bub)
mar = order[138]
assert mar['iso'] == 'MAR'
T['t'] += 0.4
ev = country('MAR', narr='And now... Morocco.', result='It does not fit! Morocco misses out by just twenty-two thousand square kilometers.',
             bubble='By that little? Come on!')
fin = R['cur']
# --- FINAL
t = T['t'] + 0.3
a, b = say('The answer: one hundred and thirty-eight countries fit inside Antarctica. More than two thirds of the world!', at=t + 0.3)
ui('answer', t, b + 2.3, n=138); sfx(t, 'impact', 0.9); sfx(t + 0.1, 'sparkle', 0.7)
t = b + 2.4
fits138 = [c for c in order[:138]]
reg = {}
for c in fits138: reg[REGION_ES[c['region']]] = reg.get(REGION_ES[c['region']], 0) + 1
regs = sorted(reg.items(), key=lambda kv: -kv[1])
a, b = say(f'So where are they from? Most of them are from {regs[0][0]}: {regs[0][1]} countries. Then {regs[1][0]}, with {regs[1][1]}.', at=t + 0.3)
ui('regions', t, b + 2.8, n=138, regs=regs); sfx(t, 'whoosh', 0.5)
t = b + 2.9
veces = [(BY[i]['name'], BY[i]['iso2'].lower(), ANT_AREA / BY[i]['area']) for i in ['GBR', 'DEU', 'JPN', 'ESP', 'FRA', 'MEX', 'IND', 'AUS']]
a, b = say('And how many times does your country fit inside Antarctica? The United Kingdom, fifty-eight times. Germany, almost forty. Japan, over thirty-seven... '
           'and even Australia fits almost twice!', at=t + 0.3)
ui('veces', t, b + 3.0, rows=veces); sfx(t, 'whoosh', 0.5)
t = b + 3.1
a, b = say('Which country should we fill next? Tell us in the comments, and see you in the next GeoLoco video!', at=t + 0.2)
ui('outro', t, b + 4.0); sfx(t, 'impact', 0.7)
fin['t_clear'] = 99999; fin['t1'] = b + 4.0
TOTAL = round(b + 4.0, 3)

# ---------------------------------------------------------------- comprobaciones y salida
for i in range(1, len(LINES)):
    assert LINES[i]['t0'] >= LINES[i - 1]['t1'] - 1e-6, (LINES[i - 1], LINES[i])
cnt = {r['num']: r['count'] for r in ROUNDS}
print('países dentro por ronda', cnt, 'final lleno', round(100 * fin['filled'] / ANT_AREA, 2))
assert cnt[6] == 138
out = dict(fps=FPS, total=TOTAL, frames=int(math.ceil(TOTAL * FPS)), host_c=HOST_C, cam=CAM, rounds=ROUNDS,
           events=EVENTS, ui=UI, lines=LINES, sfx=SFX)
for r in ROUNDS: r.pop('queue', None)
json.dump(out, open(f'{ROOT}/out/timeline.json', 'w'), ensure_ascii=False, indent=1)
print('duración', TOTAL, 's =', f'{int(TOTAL // 60)}:{TOTAL % 60:04.1f}', 'fotogramas', out['frames'], 'líneas', len(LINES))
