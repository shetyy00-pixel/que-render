# Escenas del vídeo (se ejecuta dentro de render_gem.py). Cada cosa sale con su palabra.
UNDER, MID = [], []
SEG.append([0.0, 0.0, (10250., 4500., 13800.), .004])

# ================================================================= GANCHO
a, b = 0.0, t0('h4') - .05
tR, tX, tC = w('h2', 'Rumanía'), w('h2', 'fallado'), w('h2', 'Chad')
f1 = Fl('td', 0.0, b, 960, 500, 900, None, wave=1.3).mv(t0('h3') - .35, .6, x=510, sc=.68)
q1 = Tx('?', w('h1', 'país'), tR - .1, 960, 500, 330, YEL, 16, pulse=1); Tx('¿DE QUÉ PAÍS ES?', .15, tR - .1, 960, 128, 92, WHITE, 11)
Pi('¿RUMANÍA?', tR - .05, tC - .1, 960, 890, 66, WHITE, DARK); check(tX, tC - .1, 1235, 890, False); Pi('CHAD', tC, b, 960, 890, 76, WHITE, GRN, ).mv(t0('h3') - .35, .6, x=510, y=770, sc=.8)
tt = w('h3', 'Rumanía') - .1; Fl('ro', tt, b, 1410, 500, 612, None, wave=1.3); Pi('RUMANÍA', tt + .1, b, 1410, 770, 61, WHITE, GRN)
Tx('≈', tt + .3, b, 960, 490, 170, YEL, 12, pulse=1); td = w('h3', 'diferencia') - .3; sweep(td, 1.6, 510, 500, 620); sweep(td, 1.6, 1410, 500, 620)
Pi('¿VES LA DIFERENCIA?', td, b, 960, 180, 54); pop(.15, w('h1', 'país'), tR, tC, tt, td)
cam_to(tR - .4, V('ROU', 5, 3400), 1.0); cam_to(tC - .4, V('TCD', 4, 4200), 1.0); cam_to(t0('h3') - .3, V(['ROU', 'TCD'], 1.6, 6000), 1.2)
act('TCD', tC - .1, b); act('ROU', tR - .1, b)
# h4: clones, espejo, la que esconde seis
a4, b4 = t0('h4') - .1, t0('h5') - .15; c1, c2, c3 = a4 + .05, w('h4', 'espejo') - .35, w('h4', 'esconde') - .4
Fl('id', c1, b4, 250, 420, 300); Fl('mc', c1 + .15, b4, 440, 560, 300); Pi('CLONES', c1 + .2, b4, 345, 760, 50, WHITE, CATS['c'][1])
Fl('ie', c2, b4, 860, 420, 300); Fl('ie', c2 + .15, b4, 1060, 560, 300, flip=1).mv(c2 + .45, .7, flip=-1); Pi('ESPEJO', c2 + .2, b4, 960, 760, 50, WHITE, CATS['e'][1])
Fl('no', c3, b4, 1570, 490, 440); Tx('×6', w('h4', 'seis') - .1, b4, 1570, 490, 190, YEL, 15, pulse=1); Pi('ESCONDE SEIS', c3 + .2, b4, 1570, 760, 50, WHITE, CATS['h'][1]); pop(c1, c2, c3, w('h4', 'seis'))
cam_to(a4, WORLD, 1.2, .02)
# h5: Juegos Olímpicos de 1936
a5, b5 = t0('h5') - .1, t0('h6') - .15; tm = w('h5', 'misma') - .3; to = w('h5', 'plenos') - .35
Fl('li36', w('h5', 'países') - .2, b5, 480, 470, 480, 'PAÍS 1').mv(tm, .5, x=540, rot=4); Fl('li36', w('h5', 'países') + .1, b5, 1440, 470, 480, 'PAÍS 2').mv(tm, .5, x=1380, rot=-4)
Tx('=', tm + .1, to, 960, 470, 260, YEL, 14, pulse=1); Ph('berlin', to, b5, 960, 480, 470, 340, 'BERLÍN, 1936', 3); pop(tm, to)
cam_to(a5, V('DEU', 4, 3600), 1.2)
# h6: lluvia de banderas y leyenda
a6, b6 = t0('h6') - .1, t0('s1') - .35; ISOS = list(NAME); tg = w('h6', 'tuya')
def lluvia(a, b, dens=46, vel=230, z=3, wd=150):
    rng = np.random.default_rng(7); it = [(ISO2[i], rng.uniform(0, 1), rng.uniform(.75, 1.25), rng.uniform(0, 6)) for i in rng.permutation(ISOS)[:dens]]
    def f(img, t, tl, x, y, sc, al, cam):
        for j, (k, u, v, ph) in enumerate(it):
            if k == 'np': continue
            yy = ((j * 97) % 1500 + tl * vel * v) % 1500 - 200; xx = 60 + (j * 211 % 1800) + 24 * math.sin(tl * 1.4 + ph)
            blit(img, xform(flagspr(k, wd, t, ph, wave=1.3), 1, 10 * math.sin(tl * 1.1 + ph)), xx, yy, al * min(1, tl * 3))
    return Fn(f, a, b, z=z)
lluvia(a6, b6); Tx('¿QUÉ PAÍS TIENE', a6 + .1, b6, 960, 300, 104, WHITE, 12); Tx('TU BANDERA REPETIDA?', a6 + .3, b6, 960, 430, 120, YEL, 13)
for j, (c, (nm, col)) in enumerate(CATS.items()): tj = w('h6', 'mundo') + .16 * j; Pi(nm, tj, b6, 280 + 340 * j, 640, 44, WHITE, col); pop(tj)
Pi('AL FINAL, LA TUYA', tg - .4, b6, 960, 800, 60, INK, YEL, pulse=1); pop(tg - .4); cam_to(a6, WORLD, 1.3, .02)

# ================================================================= 1 CLONES
nivel('s1', 1, 'c', ['id', 'mc', 'ro', 'td'])
e = t0('a4') - .1
fa, fb, ta, tb, tc = pair('TCD', 'ROU', 'a1', ('Chad',), ('Rumanía',), e, wd=500, both=V(['TCD', 'ROU'], 1.35, 5200, up=60)); done(tc, 'TCD', 'ROU')
card(ta, e, [('td', 'Chad'), ('ro', 'Rumanía')], w('a1', 'mismo'), f"{pct('td', 'ro')} % IGUAL")
for j, (p_, k) in enumerate((('Azul', 0), ('amarillo', 1), ('rojo', 2))):
    tj = w('a1', p_) - .05
    for x in (XL, XR): swatch(fl('ro' if x == XR else 'td')[450, 200 + 400 * k], p_.upper(), tj, w('a1', 'Lo') - .1, x - 170 + 170 * k, 808, 52)
tz = w('a1', 'tono') - .5; swatch(fl('td')[450, 200], 'AZUL DE CHAD', tz, t1('a1') + .25, 800, 800, 84); swatch(fl('ro')[450, 200], 'AZUL DE RUMANÍA', tz + .25, t1('a1') + .25, 1100, 800, 84)
# a2: el escudo recortado
a, b = t0('a2') - .1, t1('a2') + .2; fa.b = a - .1; fb.mv(a, .7, x=560, y=470, sc=1.25); tk = w('a2', 'recortó') - .1; fb.p['swap'] = [(a + .3, 'ro65'), (t0('a3') + .6, 'ro')]
Pi('ESCUDO COMUNISTA', w('a2', 'escudo'), tk, 560, 770, 38); pop(w('a2', 'escudo')); cam_to(a, V('ROU', 2.6, 1700, dx=-160), 1.1)
def corte(img, t, tl, x, y, sc, al, cam):
    q = fb.st(t); x, y = q['x'], q['y'] + 5 * math.sin(t * 1.9); R = 96; u = min(1, tl / .7)
    if u >= 1:   # agujero: se ve el mapa detrás
        m = np.zeros((H, W), np.uint8); cv2.circle(m, (int(x * 8), int(y * 8)), R * 8, 255, -1, cv2.LINE_AA, 3); bg = map_frame(*cam); blend(img, (bg * .72).astype(np.uint8), m); cv2.circle(img, (int(x), int(y)), R, (250, 240, 200), 4, cv2.LINE_AA)
    for k in range(int(26 * u)):
        if k % 2 == 0: cv2.ellipse(img, (int(x), int(y)), (R, R), -90, k * 360 / 26, (k + 1) * 360 / 26, WHITE, 6, cv2.LINE_AA)
    if tl > .7:
        v = tl - .7; em = _escudo(); blit(img, xform(em, 1, -160 * v), x + 160 * v, y + 60 * v + 900 * v * v, max(0, 1 - v * .7))
    an = -math.pi / 2 + 2 * math.pi * u
    if u < 1: blit(img, tijeras(), x + R * math.cos(an), y + R * math.sin(an))
@lru_cache(None)
def _escudo():
    s = cv2.resize(fl('ro65')[250:650, 400:800], (205, 205), interpolation=cv2.INTER_AREA); m = np.zeros((205, 205), np.uint8); cv2.circle(m, (102, 102), 96, 255, -1, cv2.LINE_AA); return np.dstack([s, m])
@lru_cache(None)
def tijeras():
    im = rgba(330, 330); d = ImageDraw.Draw(im)
    for s in (-1, 1): d.line((165, 165, 165 + s * 34, 30), fill=(225, 230, 238), width=24); d.line((165, 165, 165 - s * 44, 260), fill=RED, width=20); d.ellipse((165 - s * 58 - 38, 235, 165 - s * 58 + 38, 316), outline=RED, width=16)
    d.ellipse((153, 153, 177, 177), fill=INK); return np.asarray(im.resize((132, 132), Image.LANCZOS))
Fn(corte, tk, t0('a3') + .55, z=6); pop(tk, tk + .7)
Ph('rev', w('a2', 'revolución') - .2, b, 1380, 440, 560, 390, 'LA BANDERA DEL AGUJERO', 3); Pi('CON UN AGUJERO', w('a2', 'agujero') - .2, b, 560, 800, 46, WHITE, RED); pop(w('a2', 'revolución'), w('a2', 'agujero'))
# a3: la ONU
a, b = t0('a3') - .1, e; fb.mv(w('a3', 'quedó') - .2, .6, x=XR, y=430, sc=.92); Fl('td', w('a3', 'Chad') - .1, b, XL, 430, 460, 'CHAD', tn=w('a3', 'Chad'))
Ph('onu', w('a3', '2004'), t0('c_TCD') - .15, 960, 440, 420, 300, 'ONU, 2004', 2, z=7); tn = w('a3', 'Nada') - .1; Pi('RUMANÍA: «NO LA CAMBIO»', tn, t0('c_TCD') - .15, 960, 790, 48, WHITE, RED); pop(w('a3', '2004'), tn)
cam_to(a + .5, V(['TCD', 'ROU'], 1.35, 5200, up=60), 1.2)
Ball('TCD', t0('c_TCD') - .2, e, 720, 780, 100, 'c_TCD', mood='shock'); Ball('ROU', t0('c_ROU') - .25, e, 1240, 780, 100, 'c_ROU'); pop(t0('c_TCD'), t0('c_ROU'))
# a4: Moldavia y Andorra
a, b = t0('a4') - .1, t0('b1') - .55; ks = [('ro', 'RUMANÍA', a), ('td', 'CHAD', a + .1), ('md', 'MOLDAVIA', w('a4', 'Moldavia') - .1), ('ad', 'ANDORRA', w('a4', 'Andorra') - .1)]
for j, (k, n, tt) in enumerate(ks): Fl(k, tt, b, 270 + 460 * j, 420, 390, n)
ts = w('a4', 'escudo') - .2
for j in (2, 3): Fn(lambda img, t, tl, x, y, sc, al, cam: cv2.circle(img, (int(x), int(y)), int(92 + 6 * math.sin(tl * 8)), YEL, 7, cv2.LINE_AA), ts, b, 270 + 460 * j, 420, z=8)
Pi('CON ESCUDO', ts, b, 1420, 170, 40); act('MDA', ks[2][2], b); act('AND', ks[3][2], b); done(ks[2][2] + .6, 'MDA'); done(ks[3][2] + .6, 'AND'); pop(ks[2][2], ks[3][2], ts)
cam_to(ks[2][2] - .6, V('MDA', 2.6, 1500, up=-120), 1.0); cam_to(ks[3][2] - .5, V('AND', 2.6, 900, up=-120), .9); card(a, b, [('md', 'Moldavia'), ('ad', 'Andorra')], ts, 'CON ESCUDO', sig='+')
# b: Indonesia, Mónaco, Polonia, Singapur
e = t0('d1') - .4; fa, fb, ta, tb, tc = pair('IDN', 'MCO', 'b1', ('Indonesia',), ('Mónaco',), e, wd=500, both=V('IDN', 1.5, 4200)); done(tb + .4, 'IDN', 'MCO')
card(ta, t0('b3') - .2, [('id', 'Indonesia'), ('mc', 'Mónaco')], w('b1', 'blanco'), f"{pct('id', 'mc')} % IGUAL")
Pi('ROJO', w('b1', 'Rojo') - .05, w('b1', 'Una') - .1, 945, 365, 40, WHITE, (206, 17, 38)); Pi('BLANCO', w('b1', 'blanco') - .05, w('b1', 'Una') - .1, 945, 545, 40, INK, WHITE)
t17, t2k = w('b1', '17') - .5, w('b1', 'cabe') - .3; Ph('indo', t17, t0('b2') - .1, 560, 770, 330, 200, '+17.000 ISLAS', -3, z=8); Ph('monaco', t2k, t0('b2') - .1, 1330, 770, 330, 200, '2 KM²', 3, z=8); pop(w('b1', 'Rojo'), w('b1', 'blanco'), t17, t2k)
cam_to(t2k, V('MCO', 3, 700, up=40), 1.1); tq = w('b2', 'cuadrada') - .5; fa.mv(tq, .6, asp=.667); fb.mv(tq, .6, asp=.8, sc=.94); Pi('2 : 3', tq + .3, w('b2', 'vuelta') - .3, XL, 760, 50); Pi('4 : 5', tq + .45, w('b2', 'vuelta') - .3, XR, 760, 50); pop(tq + .3)
cam_to(t0('b2') - .2, V('IDN', 1.5, 4200), 1.1); tv = w('b2', 'vuelta') - .15; fb.p['tn'] = tb; fb.mv(tv, .9, rot=180); fb.p['name'] = 'MÓNACO'; tp = w('b2', 'Polonia') - .1
fb.b = tv - .02; Fl('mc', tv - .2, tp + .25, XR, YC, 500, None, asp=.8, sc=.94).mv(tv, .85, rot=180); Fl('pl', tp, t0('b3') - .1, XR, YC, 520, 'POLONIA'); act('POL', tp - .3, t0('b3')); done(tp, 'POL'); pop(tv, tp); cam_to(tp - .6, V('POL', 2.5, 2200, up=-60), .9)
tl_ = w('b3', 'luna') - .1; ts = w('b3', 'Singapur') - .1; Fl('sg', tl_, e, XR, YC, 520, 'SINGAPUR', tn=ts); Tx('+', tl_ - .15, e, 945, 455, 170, YEL, 12); act('SGP', ts, e); done(ts, 'SGP'); pop(tl_, ts); cam_to(ts - .7, V('SGP', 3, 1300, up=-120), 1.0)
card(t0('b3') - .1, e, [('id', 'Indonesia'), ('sg', 'Singapur')], ts, 'UNA LUNA MÁS', sig='≈')
# d: Liechtenstein y Haití
cam_to(t0('d1') - .2, V('DEU', 3, 3000, up=-60), 1.1); e = t0('f1') - .4; fa, fb, ta, tb, tc = pair('LIE', 'HTI', 'd1', ('Liecht',), ('Haití',), t0('d2') - .1, ka='li36', kb='li36', both=V(['LIE', 'HTI'], 1.3, 7000, up=80)); done(tb + .5, 'LIE', 'HTI'); a = t0('d1') - .1; fa.a, fb.a = a, a + .25; fa.p['tn'], fb.p['tn'] = ta, tb; pop(a, a + .25); [Tx('?', a + .5 + .1 * j, (ta, tb)[j], x, YC, 210, YEL, 14, pulse=1) for j, x in enumerate((XL, XR))]
card(ta, e, [('li', 'Liechtenstein'), ('ht', 'Haití')], w('d2', 'misma'), 'IDÉNTICAS EN 1936')
a, b = t0('d2') - .1, t0('d3') - .1; Ph('berlin', a + .1, b, 960, 335, 560, 330, 'BERLÍN, 1936', -2); cam_to(a, V('DEU', 3, 2600, up=100), 1.1)
def desfile(img, t, tl, x, y, sc, al, cam):
    for s, nm in ((1, 'LIECHTENSTEIN'), (-1, 'HAITÍ')):
        u = ease(tl / 2.6); xx = 960 - s * (1100 - 700 * u); yy = 700 - abs(math.sin(tl * 5)) * 16; cv2.line(img, (int(xx - 172), int(yy - 140)), (int(xx - 172), int(yy + 235)), (14, 18, 26), 18, cv2.LINE_AA); cv2.line(img, (int(xx - 172), int(yy - 140)), (int(xx - 172), int(yy + 235)), (236, 214, 160), 11, cv2.LINE_AA)
        blit(img, flagspr('li36', 330, t, 0 if s > 0 else 1.5, wave=1.7), xx, yy, al)
        if t > w('d2', 'misma'): paint_face(img, xx, yy, 30, t, 0, s, 'shock', (.8 * s, 0))
Fn(desfile, w('d2', 'Llegan') - .3, b, z=8); tn = w('d2', 'Nadie') - .1; Tx('!', tn, b, 960, 720, 260, YEL, 14, pulse=1); Pi('AZUL', w('d2', 'azul') - .05, tn, 960, 640, 44, WHITE, (0, 43, 127)); Pi('ROJO', w('d2', 'rojo') - .05, tn, 960, 730, 44, WHITE, (206, 17, 38)); pop(w('d2', 'azul'), w('d2', 'rojo'), tn)
a = t0('d3') - .1; tk, th = w('d3', 'corona') - .1, w('d3', 'escudo') - .15; Fl('li36', a, e, XL, YC, 520, 'LIECHTENSTEIN', swap=[(tk, 'li')]); Fl('li36', a + .1, e, XR, YC, 520, 'HAITÍ', swap=[(th, 'ht')])
act('LIE', a, e); act('HTI', a, e); Pi('CORONA · 1937', tk, e, XL, 180, 44); Pi('ESCUDO', th, e, XR, 180, 44); Fn(lambda img, t, tl, *q: sparkle(img, 440, 350, tl), tk, tk + .9); Fn(lambda img, t, tl, *q: sparkle(img, XR, YC, tl), th, th + .9); pop(tk, th)
cam_to(a, V('LIE', 3, 900, up=60), 1.0); cam_to(w('d3', 'Haití') - .4, V('HTI', 2.6, 1500, up=60), 1.0)
# f: Países Bajos, Luxemburgo, Paraguay
e = t0('s2') - .4; ep = t0('f2') - .1; fa, fb, ta, tb, tc = pair('NLD', 'LUX', 'f1', ('Países',), ('Luxemburgo',), e, wd=500, both=V(['NLD', 'LUX'], 2.2, 1500, up=60), minw=1300); done(tc, 'NLD', 'LUX')
card(ta, ep, [('nl', 'Países Bajos'), ('lu', 'Luxemburgo')], w('f1', 'Rojo'), f"{pct('nl', 'lu')} % IGUAL")
for j, p_ in enumerate(('Rojo', 'blanco', 'azul')): tj = w('f1', p_); Pi(p_.upper(), tj, w('f1', 'truco') - .1, 945, 330 + 125 * j, 38, INK if j == 1 else WHITE, [(200, 30, 45), WHITE, (33, 70, 139)][j]); pop(tj)
tz = w('f1', 'azul', 1) - .2; swatch(fl('nl')[800, 100], 'PAÍSES BAJOS', tz, ep, 815, 800, 84); swatch(fl('lu')[800, 100], 'LUXEMBURGO', tz + .3, ep, 1085, 800, 84)
tp = w('f2', 'Paraguay') - .15; fa.mv(ep, .6, x=300, y=330, sc=.62); fb.mv(ep, .6, x=300, y=690, sc=.62); tg = w('f2', 'detrás') - .35; Fl('py', tp, e, 1080, 460, 700, 'PARAGUAY', ns=44, ny=48, swap=[(tg + .3, 'py_rev')]).mv(tg, .3, flip=0.02).mv(tg + .3, .35, flip=1); act('PRY', tp, e); done(tp + .4, 'PRY'); pop(tp, tg)
cam_to(tp - .7, V('PRY', 2.4, 2200, dx=-60, up=40), 1.2); Pi('POR DELANTE', w('f2', 'escudo') - .1, tg, 1080, 130, 42); Pi('POR DETRÁS', tg + .4, e, 1080, 130, 42, WHITE, RED); td = w('f2', 'dos') - .1; Pi('ÚNICA CON DOS CARAS', td, e, 1080, 860, 48, WHITE, CATS['u'][1]); pop(td)
for o, tt in ((-1, w('f2', 'escudo')), (1, tg + .7)): Fn(lambda img, t, tl, x, y, sc, al, cam: cv2.circle(img, (1080, 460), int(110 + 8 * math.sin(tl * 7)), YEL, 7, cv2.LINE_AA), tt, tt + 1.6, z=9)
card(ep, e, [('nl', 'Países Bajos'), ('lu', 'Luxemburgo'), ('py', 'Paraguay')], None, None)

# ================================================================= 2 ESPEJO
nivel('s2', 2, 'e', ['ie', 'ci', 'ml', 'gn'])
def espejo(a, b, x=945, y0=200, y1=700):
    def f(img, t, tl, X, Y, sc, al, cam):
        n = 9; L_ = (y1 - y0) / n
        for i in range(int(n * min(1, tl / .5))): cv2.line(img, (x, int(y0 + L_ * i)), (x, int(y0 + L_ * (i + .6))), (14, 18, 26), 16, cv2.LINE_AA); cv2.line(img, (x, int(y0 + L_ * i)), (x, int(y0 + L_ * (i + .6))), (150, 225, 255), 9, cv2.LINE_AA)
    return Fn(f, a, b, z=4)
e = t0('g2') - .1; fa, fb, ta, tb, tc = pair('IRL', 'CIV', 'g1', ('Irlanda',), ('Costa',), e, wd=500, both=V(['IRL', 'CIV'], 1.4, 5000, up=60)); done(tc, 'IRL', 'CIV')
card(ta, t0('i1') - .4, [('ie', 'Irlanda'), ('ci', 'Costa de Marfil')], w('g1', 'reflejo'), 'EN ESPEJO', 'e', '⇄' if False else '|')
for x, ps, cs in ((XL, (('verde', 0), ('blanco', 0), ('naranja', 0)), 'ie'), (XR, (('naranja', 1), ('blanco', 1), ('verde', 1)), 'ci')):
    for j, (p_, k) in enumerate(ps): tj = w('g1', p_, k) - .05; swatch(fl(cs)[450, 200 + 400 * j], p_.upper(), tj, w('g1', 'reflejo') + .2, x - 165 + 165 * j, 808, 50)
tr = w('g1', 'reflejo') - .3; espejo(tr, e); Fl('ie', tr, e, XL, YC, 500, None, z=6).mv(tr + .1, .9, x=XR, flip=-1)
a, b = t0('g2') - .1, t0('i1') - .4; Pi('2018', a, w('g2', 'Costa') - .2, 1260, 450, 170, pulse=1); pop(a); tm = w('g2', 'Murielle') - .2; Ph('ahoure', tm, b, 480, 440, 470, 560, 'MURIELLE AHOURÉ', -3); Pi('ORO MUNDIAL · 60 M', w('g2', 'oro') - .1, b, 480, 850, 40); tn = w('g2', 'encontró') - .1; Fl('ci', w('g2', 'Costa') - .1, w('g2', 'aficionado') - .1, 1260, 450, 560, 'COSTA DE MARFIL'); check(tn, w('g2', 'aficionado') - .1, 1260, 450, False, 90)
tp = w('g2', 'aficionado') - .05; tv = w('g2', 'vuelta') - .45; Fl('ie', tp, b, 1260, 450, 560, None, wave=1.5).mv(tv, .8, flip=-1); Pi('IRLANDA', tp + .1, tv + .35, 1260, 720, 46, WHITE, DARK); Pi('¡COSTA DE MARFIL!', tv + .5, b, 1260, 720, 46, WHITE, GRN); Fn(lambda img, t, tl, *q: sparkle(img, 1260, 450, tl, 330), tv + .6, tv + 1.5); pop(tm, w('g2', 'oro'), tn, tp, tv + .5)
act('CIV', w('g2', 'Costa') - .2, b); cam_to(a, V('GBR', 2.4, 2400), 1.1); cam_to(w('g2', 'Costa') - .6, V('CIV', 2.6, 2600, dx=-260), 1.1); cam_to(tp - .5, V('IRL', 2.6, 1800, dx=-260), 1.1)
# i: Costa Rica y Tailandia
e = t0('i2') - .1; fa, fb, ta, tb, tc = pair('CRI', 'THA', 'i1', ('Costa',), ('Tailandia',), e, wd=500, both=V(['CRI', 'THA'], 1.05, 11000, up=60)); done(tc, 'CRI', 'THA'); fa.p['key'] = 'cr'
card(ta, t0('j1') - .4, [('cr', 'Costa Rica'), ('th', 'Tailandia')], w('i1', 'cambiados'), 'AZUL POR ROJO', 'e', '|')
def franjas(img, t, tl, *q):
    n = min(5, int((t - w('i1', 'cinco')) / .16) + 1); hh = 375; W_ = [1, 1, 2, 1, 1]; y = YC - hh / 2
    for j in range(max(0, n)):
        yc = y + hh / 6 * W_[j] / 2; y += hh / 6 * W_[j]; blit(img, pill(str(j + 1), 28, WHITE, DARK, WHITE, 2), 945, yc, 1)
        cv2.line(img, (822, int(yc)), (908, int(yc)), YEL, 5, cv2.LINE_AA); cv2.line(img, (982, int(yc)), (1068, int(yc)), YEL, 5, cv2.LINE_AA)
Fn(franjas, w('i1', 'cinco'), w('i1', 'donde') - .1, z=7); pop(w('i1', 'cinco')); tz = w('i1', 'azul') - .1; tr = w('i1', 'rojo') - .1; swatch((0, 43, 127), 'AZUL', tz, e, XL, 790, 72); swatch((206, 17, 38), 'ROJO', tr, e, XR, 790, 72); Tx('↔', tr, e, 945, 780, 130, YEL, 10, pulse=1)
a, b = e, t0('i3') - .1; act('CRI', a, b); Fl('cr', a, b, 1230, 440, 620, 'COSTA RICA', ns=42, ny=46); Ph('pacifica', w('i2', 'mujer') - .3, b, 540, 440, 400, 500, 'PACÍFICA FERNÁNDEZ', -3); Pi('1848', w('i2', '1848') - .1, b, 1230, 840, 70); pop(w('i2', 'mujer'), w('i2', '1848')); cam_to(a, V('CRI', 2.4, 1100, dx=-100), 1.2)
a, b = t0('i3') - .1, t0('j1') - .4; tv = w('i3', 'colgada') - .1; te_ = w('i3', 'Así') - .1; act('THA', a, b); cam_to(a, V('THA', 2.2, 2400, dx=-100), 1.3)
Fl('th', a + .1, w('i3', 'antigua') - .3, 1200, 440, 620, 'TAILANDIA', ns=42, ny=46); pop(a); Ph('rama6', w('i3', 'rey') - .2, b, 430, 430, 380, 470, 'EL REY RAMA VI', -3); Fl('siam', w('i3', 'antigua') - .3, te_, 1200, 440, 620, 'SIAM, 1916').mv(tv, .9, rot=180); Tx('¿¡...!?', tv + .7, te_, 430, 150, 80, YEL, 9)
tn = w('i3', 'nunca') - .2; Fl('th', te_, b, 1200, 440, 620, None).mv(tn, .8, rot=180).mv(tn + 1.1, .8, rot=360); Pi('SIEMPRE DEL DERECHO', tn + .3, b, 1200, 760, 48, WHITE, GRN); check(tn + .7, b, 1200, 440, True, 70); pop(w('i3', 'rey'), w('i3', 'antigua'), tv, te_, tn + .3)
# j: Cuba y Puerto Rico
e = t0('j2') - .1; ta, tb = w('j1', 'Cuba') - .12, w('j1', 'Puerto') - .12; act('CUB', ta, t0('k1') - .4); act('PRI', tb, t0('k1') - .4, label=False, key='pr') if 'PRI' in G else None
fa = Fl('cu', ta, t0('k1') - .4, XL, YC, 520, 'CUBA'); fb = Fl('pr', tb, t0('k1') - .4, XR, YC, 520, 'PUERTO RICO'); pop(ta, tb); done(tb, 'CUB'); cam_to(ta - .7, V('CUB', 1.9, 1900, up=-70), 1.0); cam_to(tb - .4, LL(-71.5, 20.2, 2300, -120), 1.0)
card(ta, t0('k1') - .4, [('cu', 'Cuba'), ('pr', 'Puerto Rico')], w('j1', 'colores'), 'AL REVÉS', 'e', '|')
for p_, ox, oy, R in (('estrella', -150, 0, 60), ('triángulo', -150, 0, 110)):
    tt = w('j1', p_)
    for x in (XL, XR): Fn(lambda img, t, tl, X, Y, sc, al, cam, R=R: cv2.circle(img, (int(X), int(Y)), int(R + 6 * math.sin(tl * 9)), YEL, 7, cv2.LINE_AA), tt - .05, tt + .75, x + ox, YC + oy, z=8)
    pop(tt)
tr = w('j1', 'colores') - .1
for x, s in ((XL, 1), (XR, -1)): Fn(lambda img, t, tl, X, Y, sc, al, cam, s=s: arc(img, (945 - s * 90, 450 + s * 34), (945 + s * 90, 450 + s * 34), ease(tl / .4), t, WHITE, 8, .35 * s), tr, e, z=8)
a, b = e, t0('k1') - .4; fa.mv(a, .6, x=300, y=330, sc=.7); fb.mv(a, .6, x=300, y=720, sc=.7); tny = w('j2', 'Nueva') - .1; ny = tuple(map(float, ee.to_px(-74, 40.7))); cam_to(tny - .7, V(['CUB'], 1.5, 3900, up=-370, dx=-330), 1.3)
def ruta(img, t, tl, *q): cam = cam_at(t); p0 = to_scr(*G['CUB']['label'], cam); p1 = to_scr(*ny, cam); arc(img, p0, p1, ease(tl / .7), t); tl > .6 and blit(img, pill('NUEVA YORK', 38, WHITE, DARK), p1[0], p1[1] - 48, min(1, (tl - .6) * 5)); tl > .6 and sparkle(img, p1[0], p1[1], tl - .6, 120)
Fn(ruta, tny - .1, b, z=8); Pi('1895', w('j2', '1895') - .1, b, 1390, 720, 76); pop(tny, w('j2', '1895'))
# k: Malí, Guinea, Bolivia, Ghana, Perú, Austria
e = t0('k3') - .3; fa, fb, ta, tb, tc = pair('MLI', 'GIN', 'k1', ('Malí',), ('Guinea',), w('k1', 'giras') - .5, wd=500, both=V(['MLI', 'GIN'], 1.7, 3200, up=60)); done(tc, 'MLI', 'GIN'); espejo(w('k1', 'contrario') - .3, w('k1', 'giras') - .5)
card(ta, w('k1', 'giras') - .5, [('ml', 'Malí'), ('gn', 'Guinea')], w('k1', 'contrario'), 'EN ESPEJO', 'e', '|')
tv = w('k1', 'giras') - .1; tb_ = w('k1', 'Bolivia') - .2; Fl('ml', tv - .45, tb_ + .3, 960, 450, 620, None).mv(tv, .9, rot=90); Pi('MALÍ', tv - .4, tb_, 960, 860, 46, WHITE, DARK); Fl('bo', tb_, t0('k2') + .4, 960, 450, 700, 'BOLIVIA', ns=46, ny=48, swap=[]); act('BOL', tb_ - .4, e); done(tb_, 'BOL'); cam_to(tb_ - .8, V('BOL', 2.2, 2600), 1.2); pop(tv, tb_)
ts = w('k2', 'estrella') - .15; tg = w('k2', 'Ghana') - .1; Fl('gh_plain', t0('k2') + .1, ts + .4, 960, 450, 700, 'BOLIVIA', ns=46, ny=48); Fl('gh', ts + .36, e, 960, 450, 700, 'GHANA', ns=46, ny=48, tn=tg)
def estrella(img, t, tl, *q): u = ease(tl / .4); p_ = [(960 + math.cos(math.radians(-90 + 36 * i)) * (105 + 260 * (1 - u)) * (1 if i % 2 == 0 else .382), 450 - 520 * (1 - u) + math.sin(math.radians(-90 + 36 * i)) * (105 + 260 * (1 - u)) * (1 if i % 2 == 0 else .382)) for i in range(10)]; cv2.fillPoly(img, [(np.array(p_) * 8).round().astype(np.int32)], (12, 12, 14), cv2.LINE_AA, 3)
Fn(estrella, ts, ts + .4, z=9); act('GHA', tg - .3, e); done(tg, 'GHA'); cam_to(tg - .8, V('GHA', 2.4, 2200), 1.1); pop(ts + .35, tg); card(tb_, e, [('bo', 'Bolivia'), ('gh', 'Ghana')], ts + .4, 'UNA ESTRELLA', 'e', '≈')
b = t0('q1') - .3; tp = w('k3', 'Perú') - .1; tv = w('k3', 'Gírala') - .05; ta_ = w('k3', 'Austria') - .1; Fl('pe', tp, ta_ + .3, 960, 450, 640, None).mv(tv, .9, rot=90); Pi('PERÚ', tp, ta_, 960, 860, 46, WHITE, DARK); Fl('at', ta_, b, 960, 450, 700, 'AUSTRIA', ns=46, ny=48); act('PER', tp - .2, ta_); act('AUT', ta_ - .1, b); done(tp + .3, 'PER'); done(ta_, 'AUT'); cam_to(tp - .8, V('PER', 2.2, 2600), 1.1); cam_to(ta_ - .75, V('AUT', 2.4, 1500), 1.0); pop(tp, tv, ta_)
card(tp, b, [('pe', 'Perú'), ('at', 'Austria')], ta_ + .2, 'GIRADA', 'e', '↻' if False else '|')
# preguntas rápidas
def quiz(lq, la, opts, ok, titulo):
    a, b = t0(lq) - .2, t1(la) + .45; tk = t0(la) - .05; X = [270 + 460 * j for j in range(4)]; Tx(titulo, a, b, 960, 190, 78, WHITE, 10)
    for j, k in enumerate(opts):
        tj = a + .5 + .28 * j; o = Fl(k, tj, b, X[j], 500, 390, None); pop(tj); Pi(str(j + 1), tj + .1, b, X[j], 700, 58, WHITE, DARK)
        if j == ok: o.mv(tk, .35, sc=1.18, y=480); o.p['glow'] = (tk, b); o.p['gcol'] = (90, 230, 130)
        else: o.mv(tk, .35, sc=.8, al=.35)
    t3 = t1(lq) + .1
    def cuenta(img, t, tl, x, y, sc, al, cam):
        n = 3 - int(tl); f = tl % 1; cv2.circle(img, (960, 850), 78, (14, 18, 26), -1, cv2.LINE_AA); cv2.ellipse(img, (960, 850), (78, 78), -90, 0, 360 * (1 - f), YEL, 13, cv2.LINE_AA); n > 0 and blit(img, xform(text(str(n), 90, WHITE, 0), 1 + .35 * (1 - f) ** 4), 960, 850, 1)
    Fn(cuenta, t3, t3 + 2.98, z=9); pop(t3, t3 + 1, t3 + 2, tk); check(tk, b, X[ok] + 190, 330, True, 50); Fn(lambda img, t, tl, *q: sparkle(img, X[ok], 480, tl, 300), tk, tk + .9); cam_to(a, WORLD, 1.3, .02)
quiz('q1', 'q2', ['nl', 'rs', 'lu', 'hr'], 2, '¿CUÁL ES LA DE LUXEMBURGO?'); Pi('LUXEMBURGO', t0('q2') + .1, t1('q2') + .45, 1190, 850, 48, WHITE, GRN)

# ================================================================= 3 HERMANAS
nivel('s3', 3, 'h', ['co', 'ec', 'se', 'no'])
def fila(l, its, y, wd, b, cat_t=True, X=None, minw=2200, cams=True):
    """varias banderas en fila; cada una sale (y la cámara vuela) con su nombre"""
    n = len(its); X = X or [960 + (j - (n - 1) / 2) * (wd + 60) for j in range(n)]; out = []
    for j, (iso, p_) in enumerate(its):
        tj = w(l, *((p_,) if isinstance(p_, str) else p_)) - .12; out.append(Fl(ISO2[iso], tj, b, X[j], y, wd, NAME[iso].upper(), ns=max(24, int(wd * .075)))); act(iso, tj - .1, b); done(tj + .3, iso); pop(tj)
        if cams: cam_to(tj - .55, V(iso, 2.6, minw, up=-60), .75)
    return out
e = t0('m1') - .4; b = w('l1', 'madre') - .4; fs_ = fila('l1', [('COL', 'Colombia'), ('ECU', 'Ecuador'), ('VEN', 'Venezuela')], 430, 470, t0('l2') + .6); cam_to(w('l1', 'Amarillo') - .2, V(['COL', 'ECU', 'VEN'], 1.6, 3400, up=80), 1.1)
card(w('l1', 'Colombia') - .1, e, [('co', 'Colombia'), ('ec', 'Ecuador'), ('ve', 'Venezuela')], w('l1', 'madre'), 'HERMANAS', 'h', '+')
for j, p_ in enumerate(('Amarillo', 'azul', 'rojo')): tj = w('l1', p_) - .05; swatch(fl('co')[[200, 560, 800][j], 100], p_.upper(), tj, b, 780 + 180 * j, 770, 58)
tm = w('l1', 'Francisco') - .2
for j, o in enumerate(fs_): o.mv(b, .6, x=[1010, 1330, 1650][j], y=300, sc=.6)
Ph('miranda', tm, t0('l2') - .1, 440, 440, 420, 540, 'FRANCISCO DE MIRANDA', -3); tg = w('l1', 'Gran') - .3; Fl('grancol', tg, t0('l2') - .1, 1330, 640, 440, 'GRAN COLOMBIA'); pop(tm, tg)
def gran(img, t, cam):
    if tg <= t < t0('l2'):
        fill_done(img, [((255, 214, 0), .55 * ease((t - tg) / .5) * (1 - ease((t - t0('l2') + .4) / .4)), ['PAN'])], cam)
UNDER.append(fija(gran))
a = t0('l2') - .1; tk = w('l2', 'ocho') - .2; tb_ = w('l2', 'barcos') - .3; tp = w('l2', 'sin') - .2; Fl('ve', a, tb_, 960, 450, 760, 'VENEZUELA', ns=46, ny=48); act('VEN', a, e)
for i in range(8):   # las ocho estrellas, una a una
    an = math.radians(202 + 19.4 * i); Fn(lambda img, t, tl, x, y, sc, al, cam: cv2.circle(img, (int(x), int(y)), int(27 + 9 * max(0, 1 - tl * 2)), YEL, 5, cv2.LINE_AA), tk + .07 * i, tb_, 960 + 146 * math.cos(an), 520 + 140 * math.sin(an), z=8); i % 2 == 0 and pop(tk + .07 * i)
Pi('8 ESTRELLAS', tk + .3, tb_, 960, 130, 50); Ph('ship', tb_, e, 960, 330, 500, 300, 'UN BARCO MERCANTE', 2); Fl('ec', tb_ + .2, e, 420, 600, 430, 'ECUADOR', swap=[(tp, 'ec_plain')]); ti = w('l2', 'igual') - .2; Fl('co', ti, e, 1500, 600, 430, 'COLOMBIA'); Tx('=', ti + .2, e, 960, 680, 230, YEL, 14, pulse=1); Fn(lambda img, t, tl, *q: sparkle(img, 420, 600, tl, 220), tp, tp + .9); pop(tb_, tp, ti); cam_to(tb_ - .4, V('ECU', 2.4, 2600, dx=420), 1.2)
# m: Centroamérica y Argentina
b = t0('m2') - .1; te_ = w('m1', 'quién') - .3; fs_ = fila('m1', [('SLV', 'El'), ('HND', 'Honduras'), ('NIC', 'Nicaragua'), ('GTM', 'Guatemala')], 400, 370, b, minw=1100); cam_to(w('m1', 'azul') - .3, V(['GTM', 'NIC'], 1.6, 1500, up=90), 1.0)
card(w('m1', 'El') - .1, b, [('sv', 'El Salvador'), ('hn', 'Honduras'), ('ni', 'Nicaragua'), ('gt', 'Guatemala')], w('m1', 'Exacto'), 'HERMANAS', 'h', '+')
ta_ = w('m1', 'Argentina') - .2
for j, o in enumerate(fs_): o.mv(te_, .7, x=260 + 215 * j, y=230, sc=.52)
Tx('?', te_ + .2, ta_ - .05, 1450, 520, 300, YEL, 16, pulse=1); Fl('ar', ta_, b, 1420, 560, 600, 'ARGENTINA', ns=44, ny=46); act('ARG', ta_ - .2, b); done(ta_, 'ARG'); pop(te_ + .2, ta_); cam_to(te_, V(['GTM', 'ARG'], 1.15, 7600, dx=300), 1.6)
def ruta2(img, t, tl, *q):
    cam = cam_at(t); p0 = to_scr(*G['ARG']['label'], cam)
    for i in ('GTM', 'SLV', 'HND', 'NIC'): arc(img, p0, to_scr(*G[i]['label'], cam), ease(tl / .9), t, (120, 200, 255), 5, -.12)
Fn(ruta2, ta_ + .4, b, z=4)
a, b = b, t0('n1') - .45; cam_to(a, V(['SLV', 'NIC'], 1.8, 1100), 1.3); act('SLV', a, b); act('NIC', a, b)
@lru_cache(None)
def lupa(k, box, R=235):
    s = cv2.resize(fl_hd(k)[box[1]:box[3], box[0]:box[2]], (2 * R, 2 * R), interpolation=cv2.INTER_CUBIC); m = np.zeros((2 * R + 40, 2 * R + 40, 4), np.uint8); c = R + 20; cv2.circle(m, (c + 4, c + 10), R + 8, (0, 0, 0, 100), -1, cv2.LINE_AA); cv2.circle(m, (c, c), R + 10, (255, 206, 40, 255), -1, cv2.LINE_AA)
    k_ = np.zeros((2 * R, 2 * R), np.uint8); cv2.circle(k_, (R, R), R, 255, -1, cv2.LINE_AA); r = m[20:20 + 2 * R, 20:20 + 2 * R]; f = k_[..., None] / 255.; r[..., :3] = (s * f + r[..., :3] * (1 - f)).astype(np.uint8); return m
@lru_cache(None)
def fl_hd(k):
    p = P + f'data/banderas/{k}_hd.png'; return np.asarray(Image.open(p).convert('RGB')) if os.path.exists(p) else fl(k)
for k, x, nm in (('sv', 560, 'EL SALVADOR'), ('ni', 1360, 'NICARAGUA')): O('img', a + .15 * (x > 900) + .1, b, x, 430, spr=lupa(k, (450, 305, 750, 605)), z=6, bob=7); Pi(nm, a + .3, b, x, 140, 44, WHITE, DARK)
for j, (p_, s_) in enumerate((('triángulo', 'TRIÁNGULO'), ('cinco', '5 VOLCANES'), ('arcoíris', 'ARCOÍRIS'))): tj = w('m2', p_) - .1; Pi(s_, tj, b, 960, 300 + 120 * j, 37, WHITE, [CATS['e'][1], RED, CATS['u'][1]][j]); pop(tj)
Ph('volcan', w('m2', 'volcanes') - .1, b, 960, 770, 380, 220, 'VOLCÁN SANTA ANA', 2); card(a, b, [('sv', 'El Salvador'), ('ni', 'Nicaragua')], w('m2', 'arcoíris') + .3, f"{pct('sv', 'ni')} % IGUAL", 'h', '=')
# n: nórdicas
b = w('n1', 'primera') - .4; fs_ = fila('n1', [('DNK', 'Dinamarca'), ('SWE', 'Suecia'), ('NOR', 'Noruega'), ('FIN', 'Finlandia'), ('ISL', 'Islandia')], 430, 300, b, minw=2000); cam_to(w('n1', 'misma') - .4, V(['ISL', 'FIN'], 1.25, 4200, up=80), 1.1); card(w('n1', 'Dinamarca') - .1, b, [('dk', 'Dinamarca'), ('se', 'Suecia'), ('no', 'Noruega'), ('fi', 'Finlandia'), ('is', 'Islandia')], w('n1', 'cruz'), '×5', 'h', '+')
tz = w('n1', 'cruz') - .1
def cruces(img, t, tl, *q):
    for j in range(5):
        u = ease((tl - .1 * j) / .3); x = 960 + (j - 2) * 360; w_, h_ = 300, 225; xc, yc = int(x - w_ / 2 + w_ * .375), 430
        if u > 0: cv2.line(img, (xc, int(yc - h_ / 2 * u)), (xc, int(yc + h_ / 2 * u)), YEL, 9, cv2.LINE_AA); cv2.line(img, (int(x - w_ / 2 * u), yc), (int(x + w_ / 2 * u), yc), YEL, 9, cv2.LINE_AA)
Fn(cruces, tz, b, z=8); pop(tz)
a, b = b + .05, t0('n2') - .2; tc_ = w('n1', 'cayó') - .1; Ph('dannebrog', a + .1, b, 560, 450, 640, 480, 'LA LEYENDA DEL DANNEBROG', -2); act('DNK', a, b); cam_to(a, V('DNK', 2.4, 1300, dx=-180), 1.1); Fl('dk', tc_, b, 1410, -260, 480, 'DINAMARCA', rot=-22, wave=2).mv(tc_, 1.3, y=430, rot=10).mv(tc_ + 1.3, .5, rot=0); Pi('1219', w('n1', '1219') - .1, b, 1410, 790, 80); pop(tc_, w('n1', '1219')); card(a, b, [('dk', 'Dinamarca')], w('n1', 'danesa'), 'LA PRIMERA', 'h')
# n2: la bandera que esconde otras seis
a, b = t0('n2') - .1, t0('o1') - .4; tn = w('n2', 'Noruega') - .15; act('NOR', tn, b); cam_to(a, V('NOR', 1.6, 2600), 1.3, .012); NX, NY, NW = 960, 440, 780
Fl('no', a, b, NX, NY, NW, 'NORUEGA', tn=tn, ns=44, ny=46, wave=0, bord=8, bob=0); Tx('?', a + .2, tn, NX, NY, 300, YEL, 16, pulse=1); pop(a, tn)
SEC = [('Indonesia', 'id', (100, 282, 249, 394)), ('Polonia', 'pl', (90, 506, 239, 618)), ('Finlandia', 'fi', (338, 338, 562, 562)), ('Francia', 'fr', (450, 640, 618, 766)), ('Países', 'nl', (760, 282, 984, 450)), ('Tailandia', 'th', (700, 282, 1148, 618))]
@lru_cache(None)
def recorte(j): x0, y0, x1, y1 = SEC[j][2]; s = cv2.resize(fl('no')[y0:y1, x0:x1], (264, 198), interpolation=cv2.INTER_AREA); o = np.full((210, 276, 4), 255, np.uint8); o[6:204, 6:270, :3] = s; return o
for j, (p_, k, (x0, y0, x1, y1)) in enumerate(SEC):
    tj = w('n2', p_) - .25; nx, ny_ = (230, 1690)[j % 2], 210 + 270 * (j // 2); cx, cy = NX + ((x0 + x1) / 2 - 600) * NW / 1200, NY + ((y0 + y1) / 2 - 450) * NW / 1200; ks = (x1 - x0) * NW / 1200 / 264; ky = (y1 - y0) * NW / 1200
    def marco(img, t, tl, x, y, sc, al, cam, q=(cx, cy, (x1 - x0) * NW / 1200, ky)):
        g = 1 + .5 * (1 - ease(tl / .25)); X0, Y0, X1, Y1 = [int(v) for v in (q[0] - q[2] * g / 2, q[1] - q[3] * g / 2, q[0] + q[2] * g / 2, q[1] + q[3] * g / 2)]; cv2.rectangle(img, (X0, Y0), (X1, Y1), (14, 18, 26), 13, cv2.LINE_AA); cv2.rectangle(img, (X0, Y0), (X1, Y1), YEL, 7, cv2.LINE_AA)
    Fn(marco, tj, tj + .95, z=8); O('img', tj + .3, b, cx, cy, [(tj + .32, .55, dict(x=nx, y=ny_, sc=1.0))], spr=recorte(j), sc=ks, z=9, bob=3); Pi(NAME[{'id': 'IDN', 'pl': 'POL', 'fi': 'FIN', 'fr': 'FRA', 'nl': 'NLD', 'th': 'THA'}[k]].upper(), tj + .85, b, nx, ny_ + 128, 30, WHITE, DARK); pop(tj, tj + .85)
done(w('n2', 'Francia'), 'FRA'); card(a, b, [('no', 'Noruega')], w('n2', 'Tailandia') + .3, '6 BANDERAS DENTRO', 'h')
# o: Rusia, Eslovenia, Eslovaquia
b = w('o1', 'encima') - .3; fila('o1', [('RUS', 'Rusia'), ('SVN', 'Eslovenia'), ('SVK', 'Eslovaquia')], 420, 440, b, minw=1700); cam_to(w('o1', 'Blanco') - .4, V(['SVN', 'SVK'], 2.6, 2400, up=60), 1.0); card(w('o1', 'Rusia') - .1, t0('p1') - .4, [('ru', 'Rusia'), ('si', 'Eslovenia'), ('sk', 'Eslovaquia')], w('o1', 'rojo'), 'HERMANAS', 'h', '+')
for j, p_ in enumerate(('Blanco', 'azul', 'rojo')): tj = w('o1', p_) - .05; swatch([WHITE, (0, 57, 166), (213, 43, 30)][j], p_.upper(), tj, b, 780 + 180 * j, 770, 58)
a, b = b + .05, t0('p1') - .4; act('SVN', a, b); act('SVK', a, b); tl_ = w('o1', 'Londres') - .3; lon = tuple(map(float, ee.to_px(-.1, 51.5))); cam_to(a, V(['SVN', 'SVK'], 2.2, 1300), 1.0); cam_to(tl_ - .3, V(['GBR', 'SVK'], 1.35, 2800, up=40), 1.2)
Tx('ESLOVENIA', a + .1, tl_, 960, 180, 92, WHITE, 10); Tx('ESLOVAQUIA', a + .3, tl_, 960, 300, 92, YEL, 10)
@lru_cache(None)
def carta():
    im = rgba(150, 106); d = ImageDraw.Draw(im); d.rounded_rectangle((3, 3, 144, 100), 8, fill=(255, 250, 235), outline=INK, width=4); d.line((5, 6, 74, 60, 142, 6), fill=INK, width=4); im.alpha_composite(Image.fromarray(np.asarray(fl_native('sk', 34, 26, 2, 2))), (102, 62)); return np.asarray(im)
def cartas(img, t, tl, *q):
    cam = cam_at(t); p0 = to_scr(*G['SVK']['label'], cam); p1 = to_scr(*lon, cam); arc(img, p0, p1, ease(tl / .7), t); B = bez(p0, p1); blit(img, pill('EMBAJADA DE ESLOVENIA · LONDRES', 32, WHITE, DARK), p1[0] + 60, p1[1] + 62, min(1, tl * 3))
    for k in range(5): u = (tl * .4 - k * .22); 0 < u and blit(img, xform(carta(), .8 + .15 * math.sin(t * 3 + k), 12 * math.sin(t * 4 + k)), *B(min(1, u % 1.15)), 1)
Fn(cartas, tl_, b, z=8); pop(tl_, tl_ + .5); tt = w('o1', 'cartas') - .1; Pi('¡ESTO NO ES PARA MÍ!', tt, b, 960, 170, 52); pop(tt)
# p: Australia y Nueva Zelanda
e = t0('p2') - .1; fa, fb, ta, tb, tc = pair('AUS', 'NZL', 'p1', ('Australia',), ('Nueva',), e, 'h', wd=560, both=V(['AUS', 'NZL'], 1.35, 4600, up=70)); done(tc, 'AUS', 'NZL'); card(ta, e, [('au', 'Australia'), ('nz', 'Nueva Zelanda')], w('p1', 'Cruz'), 'MISMA FAMILIA', 'h', '≈')
def aros(pts, x, wd, col): return lambda img, t, tl, *q: [cv2.circle(img, (int(x + (px / 1200 - .5) * wd), int(YC + (py / 900 - .5) * wd * .75)), int(r * wd / 1200 * (1 + .5 * max(0, 1 - (tl - .13 * i) * 4))), col, 6, cv2.LINE_AA) for i, (px, py, r) in enumerate(pts) if tl > .13 * i and q[3] > .6]
t6, t4 = w('p1', 'seis') - .2, w('p1', 'cuatro') - .2; AU = [(299, 690, 140), (924, 177, 78), (925, 729, 78), (724, 396, 78), (1096, 335, 78), (1002, 493, 52)]; NZ = [(919, 218, 80), (919, 669, 80), (745, 393, 80), (1068, 347, 76)]; fa.p['wave'] = fb.p['wave'] = .5
Fn(aros(AU, XL, 560, YEL), t6, e, z=8); Fn(aros(NZ, XR, 560, YEL), t4, e, z=8); Pi('6 BLANCAS', t6 + .2, e, XL, 180, 50, INK, WHITE); Pi('4 ROJAS', t4 + .2, e, XR, 180, 50, WHITE, RED); pop(t6 + .2, t4 + .2)
a, b = t0('p2') - .1, t0('p3') - .1; Pi('¿NADIE SE CONFUNDE?', a, w('p2', 'septiembre') - .2, 960, 190, 62, pulse=1); tp = w('p2', 'Parlamento') - .4; tg = w('p2', 'colgó') - .1; Ph('canberra', tp, tg, 480, 440, 640, 430, 'PARLAMENTO, CANBERRA', -2); Pi('SEPTIEMBRE DE 2026', w('p2', 'septiembre') - .1, tg, 1330, 210, 48); Fl('au', w('p2', 'aniversario') - .3, tg, 1330, 520, 520, '125 AÑOS'); act('AUS', a, tg, label=False); act('NZL', tg, b); cam_to(a, V('AUS', 1.5, 3000), 1.1, .015); cam_to(tg - .3, V(['AUS', 'NZL'], 1.35, 4600, up=70), 1.1); pop(tp, w('p2', 'septiembre'), w('p2', 'aniversario'))
tz = w('p2', 'dos', 0) - .1
def cuerda(img, t, tl, x, y, sc, al, cam):   # 44 banderas, dos equivocadas
    for i in range(44):
        r, c = divmod(i, 11); u = back((tl - .012 * i) / .3); mal = i in (16, 31); xx = 180 + 156 * c; yy = 230 + 128 * r + 7 * math.sin(t * 2.2 + c * .6)
        if tl > .012 * i:
            s = 1 + (.28 + .08 * math.sin(t * 9) if mal and t > tz else 0); cv2.line(img, (xx - 78, int(yy - 52)), (xx + 78, int(yy - 52)), (240, 240, 240), 3, cv2.LINE_AA)
            if not (mal and t > tz): blit(img, xform(flagspr('nz' if mal else 'au', 124, t, i * .4, wave=1.2), u), xx, yy, .45 if t > tz else 1)
    if t > tz:
        for i in (16, 31): r, c = divmod(i, 11); xx = 180 + 156 * c; yy = 230 + 128 * r; blit(img, flagspr('nz', 176, t, i, wave=1.2), xx, yy, 1); cv2.circle(img, (xx, yy), int(118 + 6 * math.sin(t * 9)), RED, 9, cv2.LINE_AA)
Fn(cuerda, tg, b, z=6); pop(tg, tz); Ball('AUS', t0('c_AUS') - .25, b, 640, 850, 100, 'c_AUS', mood='shock'); Ball('NZL', t0('c_NZL') - .25, b, 1280, 850, 100, 'c_NZL'); pop(t0('c_AUS'), t0('c_NZL'))
a, b = t0('p3') - .1, t0('q3') - .3; Fl('nz', a, b, 560, 450, 580, 'NUEVA ZELANDA', ns=42, ny=44); act('NZL', a, b); cam_to(a, V('NZL', 2.2, 2000, dx=-60), 1.2); tq = w('p3', 'quedarse') - .3
def urna(img, t, tl, x, y, sc, al, cam):
    im = _urna(); blit(img, im, 1300, 440, al); fin = t > tq
    for yy, v, c, s_ in ((350, 56.7, GRN, 'QUEDARSE LA SUYA'), (520, 43.3, RED, 'CAMBIARLA')):
        u = (.55 + .22 * math.sin(tl * 3.1 + yy)) * ease(tl / .8) * (1 - ease((t - tq) / .5)) + ease((t - tq) / .5); cv2.rectangle(img, (1040, yy), (1040 + int(max(.02, u) * v * 7.2), yy + 52), c, -1, cv2.LINE_AA); blit(img, text(s_, 30, INK, 0), 1040 + font(30).getlength(s_) / 2, yy - 26, al); fin and blit(img, text(f'{v * u:.1f} %'.replace('.', ',') if u > .99 else '...', 36, INK, 0), 1040 + u * v * 7.2 + 74, yy + 26, al)
@lru_cache(None)
def _urna(): im = rgba(640, 420); d = ImageDraw.Draw(im); card_bg(d, 6, 4, 620, 400); d.text((316, 48), 'REFERÉNDUM DE 2016', font=font(38), fill=INK, anchor='mm'); return np.asarray(im)
Fn(urna, a + .3, b, z=6); pop(a + .3, tq + .4); card(a, b, [('nz', 'Nueva Zelanda')], tq + .6, 'NO CAMBIA', 'h')
quiz('q3', 'q4', ['ml', 'gn', 'sn', 'cm'], 1, '¿CUÁL ES LA DE GUINEA?'); Pi('GUINEA', t0('q4') + .1, t1('q4') + .45, 730, 850, 48, WHITE, GRN)

# ================================================================= 4 PARECIDAS
nivel('s4', 4, 'p', ['mx', 'it', 'cl', 'us'])
e = t0('r2') - .1; b = t0('t1') - .4; fa, fb, ta, tb, tc = pair('MEX', 'ITA', 'r1', ('México',), ('Italia',), e, 'p', both=V(['MEX', 'ITA'], 1.15, 9000, up=60)); done(tc, 'MEX', 'ITA'); card(ta, b, [('mx', 'México'), ('it', 'Italia')], w('r1', 'rojo'), 'MISMOS COLORES', 'p', '≈')
for j, p_ in enumerate(('Verde', 'blanco', 'rojo')): tj = w('r1', p_) - .05; swatch(fl('it')[450, 200 + 400 * j], p_.upper(), tj, w('r1', 'Muchos') - .1, 775 + 170 * j, 780, 56)
Tx('¿COPIA?', w('r1', 'copió') - .3, w('r1', 'Pero') - .1, 945, 760, 110, YEL, 12); ty = w('r1', 'usaba') - .1; ti = w('r1', 'siquiera') - .3; Pi('MÉXICO · 1821', ty, e, XL, 170, 48, WHITE, GRN); Pi('ITALIA · 1861', ti, e, XR, 170, 48, WHITE, RED); Fn(lambda img, t, tl, *q: arc(img, (XL + 60, 790), (XR - 60, 790), ease(tl / .7), t, YEL, 8, -.12), ti, e, z=8); Pi('40 AÑOS ANTES', ti + .4, e, 945, 850, 44); pop(ty, ti, ti + .4)
a = e; tm = w('r2', 'mar') - .2; ts = w('r2', 'sin') - .2; ti = w('r2', 'italianos') - .2; tf = w('r2', 'escudos') - .3; tb_ = t0('c_MEX') - .2; cam_to(a, (float(ee.to_px(-45, 32)[0]), float(ee.to_px(-45, 32)[1]), 5200.), 1.2, .015)
Ph('ship', tm, b, 960, 330, 560, 340, 'ALTA MAR', 2); Fl('mx_plain', w('r2', 'mercantes') - .1, b, 400, 560, 460, 'MÉXICO', swap=[(tf, 'mx')]); Fl('it', ti, b, 1520, 560, 460, 'ITALIA'); Pi('SIN ÁGUILA', ts, tf - .1, 400, 290, 44, WHITE, RED); Tx('=', ti + .2, tf, 960, 700, 230, YEL, 14, pulse=1); Pi('CON ESCUDO', tf, tb_, 960, 700, 54, WHITE, GRN)
@lru_cache(None)
def leon():   # escudo de la marina mercante italiana, simplificado: cuatro cuarteles y corona
    im = rgba(180, 230); d = ImageDraw.Draw(im); q = [((20, 40, 90, 120), (200, 30, 45)), ((90, 40, 160, 120), WHITE), ((20, 120, 90, 200), (30, 80, 170)), ((90, 120, 160, 200), (200, 30, 45))]
    for bx, c in q: d.rectangle(bx, fill=c)
    d.rectangle((112, 72, 138, 84), fill=(200, 30, 45)); d.rectangle((119, 52, 131, 108), fill=(200, 30, 45)); d.line((25, 125, 85, 195), fill=WHITE, width=9); d.line((85, 125, 25, 195), fill=WHITE, width=9); d.rectangle((120, 128, 130, 192), fill=WHITE); d.rectangle((100, 150, 150, 160), fill=WHITE); d.ellipse((42, 62, 68, 98), fill=YEL); d.rectangle((18, 38, 162, 202), outline=(150, 110, 20), width=5)
    for i in range(5): d.rectangle((24 + 29 * i, 8, 40 + 29 * i, 34), fill=(210, 170, 60)); d.rectangle((20, 26, 160, 38), fill=(210, 170, 60)); return np.asarray(im)
O('img', tf + .15, b, 1520, 556, spr=leon(), z=9, sc=.72, bob=6); Fn(lambda img, t, tl, *q: (sparkle(img, 400, 560, tl), sparkle(img, 1520, 560, tl)), tf, tf + .9); Ball('MEX', tb_, b, 960, 790, 110, 'c_MEX', mood='ok'); act('MEX', a, b); act('ITA', a, b); pop(tm, ts, ti, tf, tb_)
# t: Chile y Texas
e = t0('t2') - .1; b = t0('u1') - .4; ta, tb = w('t1', 'Chile') - .12, w('t1', 'Texas') - .12; act('CHL', ta, b); done(ta + .4, 'CHL'); Fl('cl', ta, e, XL, YC, 520, 'CHILE'); Fl('tx', tb, e, XR, YC, 520, 'TEXAS'); pop(ta, tb); cam_to(ta - .8, V('CHL', 1.5, 3000), 1.0); txp = LL(-99.3, 31.4, 2600, 60); cam_to(tb - .5, txp, 1.0)
card(ta, b, [('cl', 'Chile'), ('tx', 'Texas')], w('t1', 'colores'), f"{pct('cl', 'tx')} % IGUAL", 'p', '≈'); ts = w('t1', 'estrella') - .1
for x, ox in ((XL, -172), (XR, -174)): Fn(lambda img, t, tl, X, Y, sc, al, cam: cv2.circle(img, (int(X), int(Y)), int(72 + 7 * math.sin(tl * 8)), YEL, 7, cv2.LINE_AA), ts, w('t1', 'La') - .1, x + ox, YC + (-97 if x == XL else 0), z=8)
Pi('1817', w('t1', '1817') - .1, e, XL, 800, 70); Pi('1839', w('t1', 'veintidós') - .1, e, XR, 800, 70, WHITE, DARK); pop(w('t1', '1817'), w('t1', 'veintidós'))
a = t0('t2') - .1; te_ = w('t2', 'emoji') - .2; td = w('t2', 'diputado') - .3; Ph('texas', a, b, 440, 440, 560, 420, 'CAPITOLIO DE TEXAS', -3); cam_to(a, txp, .8, .02)
@lru_cache(8)
def movil(n):
    im = rgba(470, 800); d = ImageDraw.Draw(im); d.rounded_rectangle((8, 14, 462, 796), 52, fill=(0, 0, 0, 90)); d.rounded_rectangle((4, 4, 456, 786), 52, fill=(20, 22, 28), outline=(90, 96, 108), width=5); d.rounded_rectangle((24, 28, 436, 762), 34, fill=(232, 238, 244)); d.text((230, 66), 'Amigos de Texas', font=font(32), fill=INK, anchor='mm')
    for i, (s_, m) in enumerate((('¡Viva Texas!', 1), ('I love Texas', 0), ('Texas forever', 1), ('¡Que esa es Chile!', 2))[:n]):
        wd = font(30).getlength(s_) + (100 if m < 2 else 40); x = 420 - wd if m == 1 else 40; y = 110 + 150 * i; c = (198, 240, 200) if m == 1 else WHITE if m == 0 else (255, 214, 214); d.rounded_rectangle((x, y, x + wd, y + 84), 26, fill=c); d.text((x + 20, y + 42), s_, font=font(30), fill=INK, anchor='lm')
        if m < 2: im.alpha_composite(Image.fromarray(np.asarray(fl_native('cl', 52, 38, 2, 4))), (int(x + wd - 72), y + 22))
    return np.asarray(im)
Fn(lambda img, t, tl, x, y, sc, al, cam: blit(img, xform(movil(1 + min(2, int(tl / .55)) + (t > td + .8)), max(.05, back(tl / .4)), 1.5 * math.sin(tl)), 1180, 500 + 5 * math.sin(tl * 2), al), a + .4, b, z=7); Pi('2017', w('t2', '2017') - .1, b, 1610, 300, 70); Pi('«¡DEJAD DE USARLO!»', w('t2', 'dejaran') - .2, b, 440, 780, 44, WHITE, RED); pop(a + .4, te_, w('t2', '2017'), w('t2', 'dejaran'))
# u: Estados Unidos, Liberia, Malasia
b = t0('v1') - .4; fs_ = fila('u1', [('USA', 'Estados'), ('LBR', 'Liberia'), ('MYS', 'Malasia')], 400, 430, b, minw=2400); card(w('u1', 'Estados') - .1, b, [('us', 'Estados Unidos'), ('lr', 'Liberia'), ('my', 'Malasia')], w('u1', 'Malasia') + .5, 'BARRAS Y ESTRELLAS', 'p', '≈')
tf = w('u1', 'fundaron') - .3; cam_to(tf - .2, V(['USA', 'LBR'], 1.3, 7200, up=-60), 1.3)
def barco(img, t, tl, *q): cam = cam_at(t); arc(img, to_scr(*G['USA']['label'], cam), to_scr(*G['LBR']['label'], cam), ease(tl / 1.6), t, YEL, 8, -.2)
t2m = w('u1', 'Malasia', 1) - .1; Fn(barco, tf, t2m, z=4); Ph('monrovia', tf + .3, t2m - .1, 960, 790, 340, 200, 'MONROVIA', 2); Pi('1 ESTRELLA', w('u1', 'sola') - .2, b, 820, 180, 40); Pi('11 FRANJAS', w('u1', 'once') - .1, b, 1095, 180, 40, WHITE, RED); cam_to(t2m - .3, V('MYS', 1.8, 3200, up=60), 1.3); Ph('kl', t2m + .3, b, 420, 780, 330, 210, 'KUALA LUMPUR', -3); Pi('14 FRANJAS', w('u1', 'catorce') - .1, b, 1450, 180, 40, WHITE, RED); pop(tf, w('u1', 'sola'), w('u1', 'once'), t2m, w('u1', 'catorce'))
# v: círculos
b = t0('w1') - .4; fs_ = fila('v1', [('JPN', 'Japón'), ('BGD', 'Bangladés'), ('PLW', 'Palaos')], 420, 460, b, minw=1700); card(w('v1', 'Japón') - .1, b, [('jp', 'Japón'), ('bd', 'Bangladés'), ('pw', 'Palaos')], w('v1', 'círculo'), 'UN CÍRCULO', 'p', '≈'); cam_to(w('v1', 'Un') - .3, V(['JPN', 'BGD', 'PLW'], 1.25, 6000, up=60), 1.1)
tj, tp, tb_ = w('v1', 'sol') - .3, w('v1', 'luna') - .4, w('v1', 'movido') - .3; Pi('EL SOL', tj, b, 440, 720, 46, WHITE, RED); Ph('moon', tp, b, 1480, 800, 200, 190, None, 3); Pi('LA LUNA', tp + .1, b, 1480, 180, 46, INK, YEL); act('JPN', tj, b)
def guia(img, t, tl, *q):
    x = 960; u = ease(tl / .4); cv2.line(img, (x, int(420 - 190 * u)), (x, int(420 + 190 * u)), WHITE, 5, cv2.LINE_AA); x2 = int(960 - 460 * .05); cv2.line(img, (x2, int(420 - 150 * u)), (x2, int(420 + 150 * u)), YEL, 5, cv2.LINE_AA)
Fn(guia, tb_, b, z=8); Pi('CENTRO', tb_ + .2, b, 1010, 205, 28, INK, WHITE); Pi('A LA IZQUIERDA', tb_ + .4, b, 960, 730, 42); cam_to(tb_ - .5, V('BGD', 2.2, 1500, up=-160), 1.2); pop(tj, tp, tb_, tb_ + .4); ton = w('v1', 'ondea') - .3; fs_[1].p['wave'] = 1.8
# w: Catar y Baréin
b = t0('x1') - .4; fa, fb, ta, tb, tc = pair('QAT', 'BHR', 'w1', ('Catar',), ('Baréin',), b, 'p', wd=540, minw=900, both=V(['QAT', 'BHR'], 2.6, 700, up=60)); done(tc, 'QAT', 'BHR'); card(ta, b, [('qa', 'Catar'), ('bh', 'Baréin')], w('w1', 'picos'), 'CUENTA LOS PICOS', 'p', '≈')
def picos(n, x, tip): return lambda img, t, tl, *q: [blit(img, xform(pill(str(i + 1), 25 if n > 5 else 34, WHITE, DARK, YEL, 3), back((tl - .09 * i) / .25)), x + tip, YC - 540 * .375 + 540 * .75 * (i + .5) / n, 1) for i in range(n) if tl > .09 * i]
t5, t9 = w('w1', 'cinco') - .5, w('w1', 'nueve') - .7; Fn(picos(5, XR, -20), t5, b, z=8); Fn(picos(9, XL, -30), t9, b, z=8); Pi('5 PICOS', t5 + .4, b, XR, 170, 48); Pi('9 PICOS', t9 + .7, b, XL, 170, 48); pop(t5, t5 + .4, t9, t9 + .7)
ts = w('w1', 'sol') - .3; tg = w('w1', 'granate') - .2; fa.p['swap'] = [(tg - .1, 'qa_red'), (w('w1', 'oscurecía') + .1, 'qa')]; Ph('doha', tg, b, XR, 838, 340, 170, 'DOHA', 2)
def sol(img, t, tl, *q):
    x, y = 945, 640 - 120 * ease(tl / .5); im = _halo(); blit(img, im, x, y, min(1, tl * 3))
    for i in range(12): a_ = i * math.pi / 6 + t * .6; cv2.line(img, (int(x + 92 * math.cos(a_)), int(y + 92 * math.sin(a_))), (int(x + 126 * math.cos(a_)), int(y + 126 * math.sin(a_))), YEL, 12, cv2.LINE_AA)
    cv2.circle(img, (x, int(y)), 76, (255, 190, 20), -1, cv2.LINE_AA); paint_face(img, x, y - 4, 20, t, 0, 2, 'ok', (-.8, -.4))
@lru_cache(None)
def _halo(): m = np.zeros((420, 420, 4), np.uint8); m[..., :3] = (255, 220, 90); g = np.hypot(*np.mgrid[-210:210, -210:210]); m[..., 3] = (np.clip(1 - g / 210, 0, 1) ** 2 * 170).astype(np.uint8); return m
Fn(sol, ts, b, z=8); pop(tg, ts)
# x: ráfaga
b0 = t0('s5') - .35; Tx('¡RÁFAGA!', t0('x1') - .1, t1('x1') + .15, 960, 480, 200, YEL, 18, pulse=1); lluvia(t0('x1') - .15, t1('x1') + .1, 30, 900, 5, 170); pop(w('x1', 'ráfaga')); cam_to(t0('x1') - .2, V(['TUR', 'TUN'], 1.6, 3600), 1.0)
RF = [('TUR', 'TUN', 'Turquía', 'Túnez', 'luna', 'LUNA Y ESTRELLA', 0), ('EGY', 'IRQ', 'Egipto', 'Irak', 'solo', 'CAMBIA EL CENTRO', 0), ('SEN', 'MLI', 'Senegal', 'Malí', 'una', 'UNA ESTRELLA VERDE', 0), ('IND', 'NER', 'India', 'Níger', 'rueda', 'UNA RUEDA · UN SOL', 0), ('URY', 'GRC', 'Uruguay', 'Grecia', 'nueve', 'NUEVE FRANJAS', 0)]
for j, (A, B, pa, pb, pr, tx_, k) in enumerate(RF):
    ta, tb = w('x2', pa) - .12, w('x2', pb) - .1; te_ = (w('x2', RF[j + 1][2]) - .16) if j < 4 else b0; tr = w('x2', pr) - .05; Fl(ISO2[A], ta, te_, XL, 440, 580, NAME[A].upper(), ns=42, ny=44); Fl(ISO2[B], tb, te_, XR, 440, 580, NAME[B].upper(), ns=42, ny=44); act(A, ta, te_); act(B, tb, te_); done(ta + .2, A); done(tb + .2, B); card(ta, te_ - .05, [(ISO2[A], NAME[A]), (ISO2[B], NAME[B])], tr, tx_, TW[A][1], '≈'); pop(ta, tb); cam_to(ta - .3, V([A, B], 1.4, 3000, up=60), .7)
    Pi(tx_, tr, te_, 945, 150, 52); Tx('≈', tb + .15, te_, 945, 430, 130, YEL, 12)

# ================================================================= 5 ÚNICAS
nivel('s5', 5, 'u', ['np', 'es', 'br', 'bt'])
a, b = w('y1', 'Nepal') - .15, t0('y2') - .15; Fl('np', a, b, 1290, 440, 700, None, wave=.8, bord=2); Pi('NEPAL', a + .1, b, 1150, 790, 52, WHITE, DARK); Ph('everest', a + .5, b, 480, 440, 560, 400, 'EVEREST', -3); act('NPL', a, b); done(a + .4, 'NPL'); cam_to(a - .7, V('NPL', 2, 1700), 1.1); check(w('y1', 'rectángulo') - .1, b, 1480, 740, False, 54); Pi('NO ES UN RECTÁNGULO', w('y1', 'rectángulo') - .1, b, 480, 780, 44); pop(a, a + .5, w('y1', 'rectángulo')); card(a, b, [('np', 'Nepal')], a + 1, 'ÚNICA', 'u')
a, b = w('y2', 'España') - .15, t0('y3') - .15; tb_ = w('y2', 'barcos') - .2; tf = w('y2', 'funcionó') - .3; Fl('es', a, b, 1240, 420, 640, 'ESPAÑA', ns=46, ny=46); Ph('carlos3', a + .5, b, 440, 420, 420, 500, 'CARLOS III', -3); Pi('1785', w('y2', '1785') - .1, b, 1240, 120, 62); act('ESP', a, b); done(a + .4, 'ESP'); cam_to(a - .7, V('ESP', 1.9, 2000), 1.1); cam_to(tb_ - .4, LL(-14, 38, 2600), 1.3); check(tf, b, 1590, 640, True, 60); pop(a, a + .5, w('y2', '1785'), tb_, tf); card(a, b, [('es', 'España')], w('y2', 'nadie'), 'ÚNICA', 'u')
@lru_cache(None)
def velero():
    im = rgba(260, 230); d = ImageDraw.Draw(im); d.polygon([(20, 160), (240, 160), (205, 215), (52, 215)], fill=(120, 72, 38), outline=INK); d.line((130, 160, 130, 18), fill=(80, 50, 30), width=8); d.polygon([(136, 40), (220, 145), (136, 145)], fill=(250, 246, 235), outline=INK); d.polygon([(124, 60), (50, 145), (124, 145)], fill=(250, 246, 235), outline=INK); im.alpha_composite(Image.fromarray(np.asarray(fl_native('es', 56, 40, 2, 2))), (134, 2)); return np.asarray(im)
Fn(lambda img, t, tl, x, y, sc, al, cam: [blit(img, xform(velero(), 1, 4 * math.sin(tl * 2 + k)), 700 + 330 * k + 60 * tl, 848 + 9 * math.sin(tl * 2.4 + k), al) for k in range(3)], tb_, b, z=7)
a, b = w('y3', 'Brasil') - .15, w('y3', 'Bután') - .2; tk = w('y3', 'veintisiete') - .1; Fl('br', a, b, 960, 440, 760, 'BRASIL', ns=46, ny=48); act('BRA', a, b); done(a + .4, 'BRA'); cam_to(a - .7, V('BRA', 1.6, 3600), 1.1); Ph('scross', tk - .2, b, 330, 470, 360, 420, 'LA CRUZ DEL SUR', -3); Pi('27 ESTRELLAS', tk, b, 1590, 430, 52, WHITE, (0, 39, 118)); pop(a, tk); card(a, b, [('br', 'Brasil')], tk, 'ÚNICA', 'u'); Fn(lambda img, t, tl, *q: sparkle(img, 960, 440, tl % 1.0, 170), tk, b)
a, b = b + .02, t0('z0') - .3; td = w('y3', 'dragón') - .1; Fl('bt', a, b, 960, 440, 760, 'BUTÁN', ns=46, ny=48); act('BTN', a, b); done(a + .4, 'BTN'); cam_to(a - .6, V('BTN', 2, 1300), 1.0); Fn(lambda img, t, tl, *q: sparkle(img, 960, 440, tl, 300, 20), td, td + .9); Pi('EL DRAGÓN DEL TRUENO', td, b, 960, 860, 44, WHITE, CATS['u'][1]); pop(a, td); card(a, td - .1, [('bt', 'Bután')], None, None, 'u')

# ================================================================= ¿Y LA TUYA?
a, b = t0('z0') - .15, t0('z1') - .15; lluvia(a, b, 60, 260); Tx('¿Y LA TUYA?', a, b, 960, 400, 200, YEL, 18); Pi('LAS 197 BANDERAS', w('z0', '197') - .1, b, 960, 590, 64, WHITE, DARK); tp = w('z0', 'pausa') - .1; pop(a, w('z0', '197'), tp); cam_to(a, WORLD, 1.4, .02)
def pausa(img, t, tl, x, y, sc, al, cam): cv2.circle(img, (960, 780), int(86 + 5 * math.sin(tl * 6)), RED, -1, cv2.LINE_AA); [cv2.rectangle(img, (960 + s, 742), (960 + s + 22, 818), WHITE, -1) for s in (-34, 12)]
Fn(pausa, tp, b, z=9)
REG = {r[0]: [c[0] for c in r[1]] for r in CA.REGIONS}; PAG = [('z1', 'AMÉRICA', REG['NORTEAMÉRICA Y CENTROAMÉRICA'] + REG['EL CARIBE'] + REG['SUDAMÉRICA'], 6, V(['CAN', 'ARG'], 1.0, 9000)), ('z2', 'EUROPA', REG['EUROPA'] + ['VAT'], 7, V(['ISL', 'GRC', 'FIN'], 1.1, 4200)), ('z3', 'ASIA', REG['ASIA'], 7, V(['TUR', 'IDN', 'JPN'], 1.0, 8000)), ('z4', 'ÁFRICA', REG['ÁFRICA'], 8, V(['ZAF', 'TUN', 'SOM'], 1.0, 7000)), ('z5', 'OCEANÍA', REG['OCEANÍA'], 4, V(['AUS', 'NZL'], 1.4, 6500))]
CORTO = {'San Vicente y las Granadinas': 'San Vicente', 'República Dominicana': 'R. Dominicana', 'San Cristóbal y Nieves': 'San Cristóbal', 'Bosnia y Herzegovina': 'Bosnia', 'Macedonia del Norte': 'Macedonia', 'Emiratos Árabes Unidos': 'Emiratos', 'República Centroafricana': 'Centroáfrica', 'Santo Tomé y Príncipe': 'Santo Tomé', 'Guinea Ecuatorial': 'Guinea Ec.', 'Papúa Nueva Guinea': 'Papúa N. G.', 'Antigua y Barbuda': 'Antigua y B.', 'Trinidad y Tobago': 'Trinidad y T.'}
@lru_cache(None)
def celda(iso, wd, h, modo, S=1):
    """modo 0: la bandera con «?»; 1: con su gemela"""
    b_, c = TW[iso]; col = CATS[c][1]; im = rgba(wd, h); d = ImageDraw.Draw(im); d.rounded_rectangle((3, 6, wd - 1, h - 1), 14, fill=(0, 0, 0, 80)); d.rounded_rectangle((2, 2, wd - 5, h - 6), 14, fill=CREAM, outline=col if modo else (190, 186, 172), width=4)
    fh = int((h - 34 * S) * .80); fw = int(fh * 4 / 3); y = 8 * S; f = lambda k, x: im.alpha_composite(Image.fromarray(np.asarray(fl_native(k, fw, fh, 2, 4))), (int(x), y)); m = wd / 2; f(ISO2[iso], m - fw - 20 * S); nm = CORTO.get(NAME[iso], NAME[iso]); s = nm
    if modo and b_: f('pr' if b_ == 'PRI' else ISO2[b_], m + 14 * S); d.text((m - 3 * S, y + fh / 2 + 2), '=' if c == 'c' else '≈', font=fnt('=' if c == 'c' else '≈', 24 * S), fill=col, anchor='mm')
    else: d.text((m + 14 * S + fw / 2 + 2, y + fh / 2 + 2), '?' if not modo else 'ÚNICA', font=font((38 if not modo else 20) * S), fill=(170, 166, 152) if not modo else col, anchor='mm')
    fs = 22 * S
    while font(fs).getlength(s) > wd - 20 * S: fs -= 1
    d.text((m - 2, h - 20 * S), s, font=font(fs), fill=INK, anchor='mm'); return np.asarray(im)
for n_, (l, tit, iso_, nc, v) in enumerate(PAG):
    a = t0(l) - .12; b = (t0(PAG[n_ + 1][0]) if n_ < 4 else t0('e1')) - .2; nr = -(-len(iso_) // nc); cw = min(300, 1840 // nc); ch = min(150, 770 // nr); gx, gy = 960 - cw * nc / 2, 128 + (770 - ch * nr) / 2; dt = min(.055, 2.6 / len(iso_)); cam_to(a - .3, v, 1.3, .012); Pi(tit, a - .05, b, 960, 0, 1) if False else None
    def pag(img, t, tl, x, y, sc, al, cam, iso_=iso_, nc=nc, cw=cw, ch=ch, gx=gx, gy=gy, dt=dt, a=a):
        for i, k in enumerate(iso_):
            u = (tl - .25 - dt * i) / .28
            if u <= 0: continue
            tv = .25 + dt * i + .7; r, c = divmod(i, nc); g = tl - tv; fx = 1 if g < -.12 or g > .12 else abs(g) / .12; dim = .035 * math.sin(tl * 2.2 - (r + c) * .55); s = celda(k, cw - 8, ch - 6, int(g > 0)); blit(img, xform(s, back(u) * (1 + (dim if tl > tv + .4 else 0)), 0, max(.05, fx)), gx + cw * (c + .5), gy + ch * (r + .5), al)
    def foco(img, t, tl, x, y, sc, al, cam, iso_=iso_, nc=nc, cw=cw, ch=ch, gx=gx, gy=gy, t9=.25 + dt * len(iso_) + 1.1):
        q = (tl - t9) / .62
        if q < 0: return
        n = len(iso_); i = (int(q) * 11 + 5) % n if n % 11 else (int(q) * 5 + 3) % n; k = iso_[i]; r, c = divmod(i, nc); u = math.sin(math.pi * min(1, (q % 1) * 1.04)) ** .5; s = xform(celda(k, 2 * (cw - 8), 2 * (ch - 6), 1, 2), .5 + .42 * u)
        h_, w_ = s.shape[:2]; blit(img, s, min(max(gx + cw * (c + .5), w_ / 2 + 12), W - w_ / 2 - 12), max(gy + ch * (r + .5), h_ / 2 + 100), al)
    Fn(pag, a, b, z=7); Fn(foco, a, b, z=7.5); O('pill', a, b, 1660, 58, spr=pill(tit, 50, INK, YEL), z=8, bob=2); pop(a)
    for i, k in enumerate(iso_): done(a + .25 + dt * i + .7, k); i % 4 == 0 and pop(a + .25 + dt * i + .7)

# ================================================================= RESULTADO
a, b = t0('e1') - .1, TOTAL + 1; cam_to(a, WORLD, 1.4, .012)
def velo(img, t, tl, x, y, sc, al, cam): k = int(105 * min(1, tl / .5)); img[:] = ((img.astype(np.uint16) * (255 - k) + np.array(DARK, np.uint16) * k) >> 8).astype(np.uint8)
Fn(velo, a, b, z=2); lluvia(a + .2, b, 26, 120, 1, 130); Tx('RESULTADO FINAL', a + .05, b, 960, 170, 110, YEL, 12); pop(a)
KW = [('c', 'clones'), ('e', 'espejos'), ('h', 'hermanas'), ('p', 'parecidas'), ('u', None)]
@lru_cache(None)
def caja(c, n):
    nm, col = CATS[c]; im = rgba(330, 330); d = ImageDraw.Draw(im); d.rounded_rectangle((8, 14, 324, 326), 30, fill=(0, 0, 0, 90)); d.rounded_rectangle((4, 4, 318, 314), 30, fill=CREAM, outline=col, width=9); d.text((161, 135), str(n), font=font(140), fill=INK, anchor='mm'); fs = 42
    while font(fs).getlength(nm) > 280: fs -= 1
    d.text((161, 258), nm, font=font(fs), fill=col, anchor='mm'); return np.asarray(im)
from collections import Counter as _C
_n = _C(c for b_, c in TW.values()); ws2 = LN['e2']['words']
for j, (c, p_) in enumerate(KW):
    ts = (w('e2', p_) - .55) if p_ else w('e2', '18') - .1
    Fn(lambda img, t, tl, x, y, sc, al, cam, c=c, ts=ts: blit(img, xform(caja(c, int(round(_n[c] * ease((t - ts) / .5)))), max(.05, back((t - ts) / .4))), x, y + 6 * math.sin(tl * 2 + x), al), ts, b, 236 + 362 * j, 470, z=6); pop(ts)
a = t0('e3') - .1; tq = w('e3', 'quién') - .3
@lru_cache(None)
def cta(): im = rgba(1180, 190); d = ImageDraw.Draw(im); d.rounded_rectangle((8, 14, 1172, 184), 34, fill=(0, 0, 0, 90)); d.rounded_rectangle((4, 4, 1166, 172), 34, fill=DARK + (245,), outline=WHITE, width=4); d.text((585, 62), '¿A QUIÉN SE PARECE TU BANDERA?', font=font(58), fill=WHITE, anchor='mm'); d.text((585, 128), 'Te leo en los comentarios', font=font(38), fill=YEL, anchor='mm'); return np.asarray(im)
O('img', a, b, 960, 800, spr=cta(), z=8, bob=6); pop(a, w('e3', 'leo'))
