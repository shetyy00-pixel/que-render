# Builds out/timeline.json and out/voice.wav (narrator + country voices) for
# "What were the odds of being born in your country?" (GeoLoco)
import json, subprocess, numpy as np, soundfile as sf, os
ROOT = '/home/claude/nacer'
SR = 48000
FPS = 60
T = json.load(open(f'{ROOT}/data/timing.json'))
B = json.load(open(f'{ROOT}/data/births.json'))
WORLD = 132503451

def load_mp3(fn):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', fn, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()

NARR = load_mp3(f'{ROOT}/out/narrador_EN.mp3')
# cut the parts that name the old channel ("Subscribe to GeoLoco. It's free...", "...see you in the next GeoLoco video")
CUTS = [(198.95, 202.62), (471.05, 473.25)]
def remap(t):
    d = 0.0
    for a, b in CUTS:
        if t >= b: d += b - a
        elif t > a: d += t - a
    return t - d
keep = np.ones(len(NARR), bool)
for a, b in CUTS: keep[int(a * SR):int(b * SR)] = False
NARR = NARR[keep]
for ln in T:
    ln['start'] = remap(ln['start']); ln['end'] = remap(ln['end'])
T[44]['text'] = 'Enjoying this?'
T[103]['text'] = 'Which country should we check next? Tell us in the comments.'
# country voice clips: (after narrator line index, iso3, file, text)
CLIPS = [
    (8, 'NIU', '01_Niue', 'Hello? Is anybody else out there?'),
    (10, 'TKL', '02_Tokelau', 'We know every baby by name!'),
    (15, 'VAT', '03_Vatican_City', 'Babies? Not here. Only priests and Swiss Guards.'),
    (17, 'GRL', '04_Greenland', 'So much ice... so few babies!'),
    (20, 'ISL', '05_Iceland', 'Twelve a day. And every one is a Viking!'),
    (23, 'URY', '06_Uruguay', 'Small country, big heart!'),
    (33, 'KOR', '07_South_Korea', 'We used to be a baby factory!'),
    (42, 'JPN', '08_Japan', 'I need more babies. Please!'),
    (53, 'RUS', '09_Russia', "Hey, I'm the biggest country in the world!"),
    (55, 'MEX', '10_Mexico', 'Look at me! Five thousand a day!'),
    (61, 'NER', '11_Niger', 'Watch out, world. Africa is growing up!'),
    (70, 'NGA', '12_Nigeria', "Twenty-one thousand a day. Who's counting?"),
    (76, 'PAK', '13_Pakistan', 'Excuse me... coming through!'),
    (77, 'CHN', '14_China', 'Not so fast, my friend.'),
    (80, 'IND', '15_India', "One in six. You're welcome!"),
]
PRE, POST = 0.30, 0.45
LEAD = 0.8          # silence before the narrator starts (title pop)
TAIL = 3.0          # outro after the last word

# ---------------------------------------------------------------- audio + new times
after = {c[0]: c for c in CLIPS}
pieces = [np.zeros(int(LEAD * SR), np.float32)]
cur = LEAD                     # current output time
src = 0.0                      # position in narrator
lines, clips = [], []
for k, ln in enumerate(T):
    if k in after:
        cut = ln['end'] + 0.12
        seg = NARR[int(src * SR):int(cut * SR)]
        # times for lines between src and cut
        pieces.append(seg)
        base = cur - src
        for j in range(len(lines), k + 1):
            lines.append(dict(i=j, t0=round(T[j]['start'] + base, 3), t1=round(T[j]['end'] + base, 3), text=T[j]['text']))
        cur += len(seg) / SR
        src = cut
        c = after[k]
        a = load_mp3(f'{ROOT}/out/{c[2]}.mp3')
        pieces.append(np.zeros(int(PRE * SR), np.float32)); cur += PRE
        clips.append(dict(after=k, iso=c[1], t0=round(cur, 3), t1=round(cur + len(a) / SR, 3), text=c[3]))
        env = np.abs(a); win = int(SR / FPS)
        clips[-1]['amp'] = [round(float(env[i:i + win].mean()), 4) for i in range(0, len(a), win)]
        pieces.append(a); cur += len(a) / SR
        pieces.append(np.zeros(int(POST * SR), np.float32)); cur += POST
seg = NARR[int(src * SR):]
pieces.append(seg); base = cur - src
for j in range(len(lines), len(T)):
    lines.append(dict(i=j, t0=round(T[j]['start'] + base, 3), t1=round(T[j]['end'] + base, 3), text=T[j]['text']))
cur += len(seg) / SR
pieces.append(np.zeros(int(TAIL * SR), np.float32)); cur += TAIL
voice = np.concatenate(pieces)
TOTAL = len(voice) / SR
FRAMES = int(np.ceil(TOTAL * FPS))
os.makedirs(f'{ROOT}/out', exist_ok=True)
sf.write(f'{ROOT}/out/voice.wav', voice, SR, subtype='FLOAT')

L = {l['i']: l for l in lines}
def t0(i): return L[i]['t0']
def t1(i): return L[i]['t1']

# ---------------------------------------------------------------- plan
# focus beats: (line, [isos], kind)  kind: 'one' single, 'pair' two countries
F = []
def focus(line, isos, extra=None, dt=0.0, cam=None):
    e = dict(type='focus', t=round(t0(line) + dt, 3), line=line, isos=isos)
    if extra: e.update(extra)
    if cam: e['cam'] = cam
    F.append(e)

BEATS = []
def beat(type_, line, dur=None, dt=0.0, **kw):
    s = t0(line) + dt
    e = t1(line) + 0.3 if dur is None else s + dur
    BEATS.append(dict(type=type_, t=round(s, 3), te=round(e, 3), **kw))

ROUNDS = []
def rnd(line, num, title):
    ROUNDS.append(dict(t=t0(line), num=num, title=title))

# intro
beat('pings', 0, dur=t1(5) - t0(0) + 0.4, dt=-LEAD + 0.2)
beat('persec', 0, dt=-0.5)
beat('title', 1, dt=-0.2)
beat('rule', 2)
beat('bigstat', 3, big=132503451, top='BIRTHS EVERY YEAR', sub='UN estimate for 2026')
beat('ladder', 4)
beat('comment', 5)
rnd(6, 1, 'THE RAREST BIRTHS')
focus(7, ['NIU'])
focus(9, ['FLK'])
focus(10, ['TKL'])
focus(11, ['TUV'])
focus(12, ['SMR'])
focus(13, ['MCO'])
focus(14, ['VAT'], extra=dict(special='vatican'))
beat('stamp', 15, txt='NOT IN THE UN BIRTHS RANKING', iso='VAT')
focus(16, ['GRL'], extra=dict(ghost='MEX'))
beat('sticker', 18, txt='HUGE ON THE MAP. TINY IN THE MATERNITY WARD')
rnd(19, 2, 'SMALL COUNTRIES, BIG PERSONALITIES')
focus(20, ['ISL']); focus(21, ['MLT']); focus(22, ['LUX']); focus(23, ['URY']); focus(24, ['HKG'])
focus(25, ['IRL', 'NOR']); focus(26, ['NZL', 'MNG'])
beat('worldview', 27)
beat('sofar', 27)
rnd(28, 3, 'THE RICH WORLD')
focus(29, ['PRT']); focus(30, ['SWE']); focus(31, ['CHL']); focus(32, ['NLD']); focus(33, ['KOR'])
beat('bars', 33, dt=1.2, dur=t1(34) - t0(33) + 0.2, title='SOUTH KOREA · BIRTHS PER YEAR',
     rows=[['1970', 987604, 'kr'], ['2026', 249556, 'kr']], note='UN WPP 2024')
focus(35, ['AUS']); focus(36, ['ESP']); focus(37, ['CAN']); focus(38, ['ITA'])
beat('bars', 38, dt=2.4, title='ITALY · BIRTHS PER YEAR', rows=[['1950', 912801, 'it'], ['2026', 379621, 'it']], note='UN WPP 2024')
focus(39, ['FRA']); focus(40, ['GBR']); focus(41, ['DEU']); focus(42, ['JPN'])
beat('region', 43, region='Europe', big='< 1 IN 20', sub='of the world\'s babies are born in Europe (4.8%)')
beat('subscribe', 44)
rnd(45, 4, 'THE MIDDLE OF THE TABLE')
focus(46, ['VEN']); focus(47, ['ARG']); focus(48, ['PER']); focus(49, ['MAR']); focus(50, ['COL'])
focus(51, ['TUR']); focus(52, ['IRN']); focus(53, ['RUS']); focus(54, ['VNM']); focus(55, ['MEX']); focus(56, ['BRA'])
beat('region', 57, region='LatAm', big='ABOUT 7%', sub='of the world\'s babies: Latin America & Caribbean')
rnd(58, 5, 'AFRICA')
beat('africacam', 59)
focus(60, ['NER'])
beat('vs', 61, title='NIGER vs JAPAN', a=['ne', 'NIGER', 1157021, '~27 million people'], b=['jp', 'JAPAN', 745943, '~123 million people'])
focus(62, ['TCD']); focus(63, ['AGO']); focus(64, ['KEN']); focus(65, ['UGA']); focus(66, ['EGY', 'TZA'])
focus(67, ['ETH'])
beat('vs', 67, dt=1.6, title='BIRTHS PER YEAR', a=['et', 'ETHIOPIA', 4213081, ''], b=['us', 'UNITED STATES', 3673260, ''])
focus(68, ['COD'])
beat('vs', 68, dt=2.2, title='BIRTHS PER YEAR', a=['cd', 'DR CONGO', 4634979, 'about 1/3 of the US population'], b=['us', 'UNITED STATES', 3673260, ''])
focus(69, ['NGA'])
beat('vs', 70, dt=0.9, title='BIRTHS PER YEAR', a=['ng', 'NIGERIA', 7711752, ''], b=['eu', 'ALL OF EUROPE', 6337695, 'incl. Russia (2023)'])
beat('region', 71, region='Africa', big='1 IN 3', sub='babies on Earth is born in Africa (35%)')
rnd(72, 6, 'THE GIANTS')
focus(73, ['BGD']); focus(74, ['USA']); focus(75, ['IDN']); focus(76, ['PAK'])
beat('stack', 76, dt=2.0, title='BIRTHS PER YEAR', left=['pk', 'PAKISTAN', 6935665],
     parts=[['us', 3673260], ['jp', 745943], ['de', 689997], ['gb', 678001], ['fr', 633972]], rlabel='US + JAPAN + GERMANY + UK + FRANCE')
focus(77, ['CHN'])
beat('drumroll', 78)
focus(79, ['IND'], extra=dict(final=True))
beat('bigodds', 80, txt='1 IN 6', sub='babies on Earth is born in India', iso2='in')
beat('stack', 81, title='BIRTHS PER YEAR (2023)', left=['in', 'INDIA', 23219488],
     parts=[['eu', 6337695], ['na', 4015559], ['la', 9354810]], rlabel='EUROPE + N. AMERICA + LATIN AMERICA')
beat('region', 82, region='Asia', big='ABOUT HALF', sub='of the world\'s babies are born in Asia (50%)')
beat('question', 83, txt='WHY ARE THE DIFFERENCES SO HUGE?')
beat('reason', 84, num=1, title='CHILDREN PER WOMAN', dur=t1(84) - t0(84) + 0.3)
beat('reason', 85, num=2, title='AGE')
beat('reason', 86, num=3, title='DEVELOPMENT')
beat('jpng', 87)
beat('timemachine', 88, dur=t1(100) - t0(88) + 0.6)
beat('recap', 101)
beat('niue', 102)
beat('outro', 103, dur=TOTAL - t0(103))

# year dial keyframes for the time machine
YEARS = [[t0(88), 2026], [t0(89), 1950], [t0(92), 1990], [t0(93) + 1.0, 2026], [t0(94), 2012], [t0(95), 2026],
         [t0(97), 2026], [t0(98), 2050], [t0(100), 2100]]
# time machine sub-scenes
TM = [dict(t=t0(89), kind='shares', year=1950), dict(t=t0(90), kind='eu_af'), dict(t=t0(91), kind='china1950'),
      dict(t=t0(92), kind='in_cn_1990'), dict(t=t0(93), kind='cn_collapse'), dict(t=t0(94), kind='world_peak'),
      dict(t=t0(95), kind='jp_kr'), dict(t=t0(96), kind='niger7'), dict(t=t0(97), kind='future'),
      dict(t=t0(98), kind='y2050'), dict(t=t0(99), kind='y2100q'), dict(t=t0(100), kind='y2100')]

# lighting order: featured countries at their focus time, the rest cascade in before
featured = {}
for e in F:
    for iso in e['isos']:
        featured.setdefault(iso, e['t'])
MAPALIAS = {'SSD': 'SDS', 'PSE': 'PSX', 'XKX': 'KOS', 'ESH': 'SAH'}
light = {}
for iso, tt in featured.items(): light[iso] = tt + 0.25
others = sorted([k for k in B if k not in featured], key=lambda k: B[k]['births'])
fe_sorted = sorted(F, key=lambda e: e['t'])
for k in others:
    b = B[k]['births']
    # first featured focus whose births >= this one's
    tt = None
    for e in fe_sorted:
        if e['isos'][0] in B and B[e['isos'][0]]['births'] >= b:
            tt = e['t']; break
    if tt is None: tt = featured['IND']
    light[k] = tt - 0.9
# spread the cascades so they don't land on the same frame
from collections import defaultdict
grp = defaultdict(list)
for k, tt in light.items():
    if k not in featured: grp[round(tt, 3)].append(k)
for tt, ks in grp.items():
    ks.sort(key=lambda k: B[k]['births'])
    for j, k in enumerate(ks): light[k] = round(tt - 0.7 + 0.9 * j / max(1, len(ks)), 3)
light = {MAPALIAS.get(k, k): v for k, v in light.items()}
births = {MAPALIAS.get(k, k): v['births'] for k, v in B.items()}
births['SOL'] = 0; births['ALD'] = 0
light['SOL'] = light.get('SOM'); light['ALD'] = light.get('FIN')
names = {MAPALIAS.get(k, k): v['name'] for k, v in B.items()}

# sfx
SFX = []
def sfx(t, kind, vol=1.0): SFX.append(dict(t=round(t, 3), kind=kind, vol=vol))
for e in F: sfx(e['t'], 'whoosh', 0.7); sfx(e['t'] + 0.25, 'pop', 0.9)
for r in ROUNDS: sfx(r['t'] - 0.1, 'whoosh_big', 0.8); sfx(r['t'] + 0.2, 'impact', 0.6)
for b_ in BEATS:
    k = b_['type']
    if k in ('bigstat', 'bigodds', 'region', 'question', 'stamp'): sfx(b_['t'], 'impact', 0.5); sfx(b_['t'] + 0.1, 'sparkle', 0.4)
    elif k in ('vs', 'stack', 'bars', 'reason', 'sticker', 'rule', 'ladder', 'comment', 'recap', 'niue', 'jpng'): sfx(b_['t'], 'sweep', 0.5); sfx(b_['t'] + 0.15, 'pop', 0.6)
    elif k == 'subscribe': sfx(b_['t'] + 1.2, 'click', 1.0); sfx(b_['t'] + 1.3, 'ding', 0.6)
    elif k == 'drumroll': sfx(b_['t'], 'zoom', 0.8)
    elif k == 'title': sfx(b_['t'] + 0.1, 'impact', 0.7); sfx(b_['t'] + 0.2, 'sparkle', 0.5)
for tm in TM: sfx(tm['t'], 'sweep', 0.45); sfx(tm['t'] + 0.12, 'pop', 0.5)
sfx(t0(88) - 0.1, 'zoom', 0.9)
for c in clips: sfx(c['t0'] - 0.25, 'pop', 0.5)
sfx(featured['IND'] + 0.3, 'sparkle', 0.8)

tl = dict(fps=FPS, frames=FRAMES, total=TOTAL, world=WORLD, lead=LEAD, lines=lines, clips=clips, focus=F,
          beats=BEATS, rounds=ROUNDS, years=YEARS, tm=TM, light=light, births=births, names=names, sfx=SFX)
json.dump(tl, open(f'{ROOT}/out/timeline.json', 'w'))
print('TOTAL', round(TOTAL, 2), 's', FRAMES, 'frames;', len(F), 'focus;', len(BEATS), 'beats;', len(clips), 'clips')
