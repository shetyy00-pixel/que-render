# Escenas de la V2 (se ejecuta dentro de render_gem.py). Cada cosa sale con su palabra.
UNDER, MID = [], []

@lru_cache(None)
def lupa(k, box, R=235):
    s = cv2.resize(fl_hd(k)[box[1]:box[3], box[0]:box[2]], (2 * R, 2 * R), interpolation=cv2.INTER_CUBIC); m = np.zeros((2 * R + 40, 2 * R + 40, 4), np.uint8); c = R + 20; cv2.circle(m, (c + 5, c + 11), R + 9, (14, 22, 40, 110), -1, cv2.LINE_AA); cv2.circle(m, (c, c), R + 14, INK + (255,), -1, cv2.LINE_AA); cv2.circle(m, (c, c), R + 9, (255, 206, 40, 255), -1, cv2.LINE_AA)
    k_ = np.zeros((2 * R, 2 * R), np.uint8); cv2.circle(k_, (R, R), R, 255, -1, cv2.LINE_AA); r = m[20:20 + 2 * R, 20:20 + 2 * R]; f = k_[..., None] / 255.; r[..., :3] = (s * f + r[..., :3] * (1 - f)).astype(np.uint8); return m
@lru_cache(None)
def fl_hd(k):
    p = P + f'data/banderas/{k}_hd.png'; return np.asarray(Image.open(p).convert('RGB')) if os.path.exists(p) else fl(k)
# ================================ GANCHO (17 s)
SEG.append([0.0, 0.2, V('COL', 2.2, 3000), .02])
# h1: Colombia / Ecuador
b = t0('h2') - .1; tn, tb_, te_ = w('h1', 'NO') - .1, w('h1', 'barcos') - .15, w('h1', 'Ecuador') - .15
f1 = Fl('co', -.35, b, 960, 440, 760, None, meneo=14, wave=1.3); Tx('COLOMBIA', .12, te_ - .08, 960, 845, 120, WHITE, 12); check(tn, te_ - .1, 1290, 250, False, 84); act('COL', -.5, te_ - .1)
f1.mv(tb_, .35, flip=.02).mv(tb_ + .35, .35, flip=1); f1.p['swap'] = [(tb_ + .35, 'ec_plain')]; Tx('¡ECUADOR!', te_, b, 960, 860, 150, YEL, 14); act('ECU', te_ - .15, b); Fn(lambda img, t, tl, *q: sparkle(img, 960, 440, tl, 460, 18), te_, te_ + .9); cam_to(te_ - .55, V('ECU', 2.4, 2200), .8); pop(.05, tn, tb_ + .3, te_)
Cut('ECU', te_ + .05, b, 1520, 620, 330, de='ECU', mood='feliz'); Cut('COL', .25, b, 340, 600, 380, de='COL', moods=((tn, 'shock'),))
# h2: Perú gira y es Austria
a, b = b + .02, t0('h3') - .1; tv, ta_ = w('h2', 'Perú') + .12, w('h2', 'Austria') - .22
f2 = Fl('pe', a, ta_ + .22, 960, 440, 700, None, meneo=10, wave=1.1).mv(tv, .75, rot=90); Tx('PERÚ', a + .1, ta_, 960, 850, 120, WHITE, 12); Fl('at', ta_, b, 960, 440, 780, None, meneo=12); Tx('¡AUSTRIA!', ta_, b, 960, 860, 150, YEL, 14); Fn(lambda img, t, tl, *q: sparkle(img, 960, 440, tl, 460, 18), ta_, ta_ + .9)
Fn(lambda img, t, tl, *q: arc(img, (560, 250), (1380, 250), ease(tl / .5), t, YEL, 12, .28), tv - .1, ta_, z=8); act('PER', a, ta_ - .1); act('AUT', ta_ - .3, b); cam_to(a - .35, V('PER', 2.2, 2600), .8); cam_to(ta_ - .5, V('AUT', 3, 1700), .8); Cut('PER', a + .1, ta_ + .1, 330, 620, 380, de='PER'); Cut('AUT', ta_ + .05, b, 1590, 640, 330, de='AUT', mood='shock'); pop(a, tv, ta_)
# h3: Texas y Chile
a, b = b + .02, t0('h4') - .12; tc = w('h3', 'Chile') - .4; txp0 = LL(-99.3, 31.4, 2600, 60); Fl('tx', a, b, 960, 440, 760, None, meneo=12).mv(tc, .5, x=520, sc=.76); Tx('TEXAS', a + .1, tc, 960, 850, 120, WHITE, 12); Fl('cl', tc + .1, b, 1400, 440, 578, None); Tx('=', tc + .3, b, 960, 440, 240, YEL, 15, pulse=1)
Tx('TEXAS', tc + .1, b, 520, 740, 84, WHITE, 10); Tx('¡CHILE!', tc + .25, b, 1400, 745, 96, YEL, 11); act('CHL', tc - .1, b); cam_to(a - .35, txp0, .8); cam_to(tc - .3, V('CHL', 1.6, 4200), .85); Cut('USA', a + .15, tc + .1, 330, 640, 400, de='USA', mood='preocupado'); pop(a, tc + .1, tc + .3)
# h4-h5: el globo con la pregunta y los cinco niveles
a, b = t0('h4') - .12, t0('s4') - .3; td = w('h4', 'Quién') - .1; tc = t0('h5') - .1
espacio(a, t0('s4') + .1, None, (70, 96, 214), ['mx', 'co', 'ar', 'pe', 've', 'cl', 'ec', 'gt', 'cu', 'bo', 'do', 'hn'], cy=590, R=330, ox=760)
Tx('CASI TODAS TIENEN', a + .1, td, 960, 105, 84, WHITE, 11); Tx('UN GEMELO SECRETO', a + .3, td, 960, 220, 116, YEL, 13); Tx('¿QUIÉN TIENE EL GEMELO', td, b, 960, 105, 84, WHITE, 11); Tx('DE TU BANDERA?', td + .15, b, 960, 220, 124, YEL, 13); pop(a + .1, a + .3, td)
for j, (c, (nm, col)) in enumerate(CATS.items()): tj = tc + .14 * j; Pi(nm, tj, b, 250 + 355 * j, 935, 50, WHITE, col); pop(tj)

# preguntas rápidas
def finq(l): i = _ORD.index(l); return min(t1(l) + .25, t0(_ORD[i + 1]) - .45)
_ORD = sorted(LN, key=t0)
def quiz(lq, la, opts, ok, titulo):
    a, b = t0(lq) - .2, finq(la); tk = t0(la) - .05; X = [270 + 460 * j for j in range(4)]; Tx(titulo, a, b, 960, 190, 78, WHITE, 10)
    for j, k in enumerate(opts):
        tj = a + .12 + .16 * j; o = Fl(k, tj, b, X[j], 500, 390, None, meneo=20, bob=12); pop(tj); Pi(str(j + 1), tj + .1, b if j == ok else tk + .1, X[j], 700, 58, WHITE, DARK)
        if j == ok: o.mv(tk, .35, sc=1.18, y=480); o.p['glow'] = (tk, b); o.p['gcol'] = (90, 230, 130)
        else: o.mv(tk, .35, sc=.8, al=.35)
    t3 = t1(lq) + .1
    def cuenta(img, t, tl, x, y, sc, al, cam):
        n = 3 - int(tl); f = tl % 1; cv2.circle(img, (960, 850), 78, (14, 18, 26), -1, cv2.LINE_AA); cv2.ellipse(img, (960, 850), (78, 78), -90, 0, 360 * (1 - f), YEL, 13, cv2.LINE_AA); n > 0 and blit(img, xform(text(str(n), 90, WHITE, 0), 1 + .35 * (1 - f) ** 4), 960, 850, 1)
    Fn(cuenta, t3, t3 + 2.98, z=9); pop(t3, t3 + 1, t3 + 2, tk); check(tk, b, X[ok] + 190, 330, True, 50); Fn(lambda img, t, tl, *q: sparkle(img, X[ok], 480, tl, 300), tk, tk + .9); cam_to(a, WORLD, 1.3, .02)

def espejo(a, b, x=945, y0=200, y1=700):
    def f(img, t, tl, X, Y, sc, al, cam):
        n = 9; L_ = (y1 - y0) / n
        for i in range(int(n * min(1, tl / .5))): cv2.line(img, (x, int(y0 + L_ * i)), (x, int(y0 + L_ * (i + .6))), (14, 18, 26), 16, cv2.LINE_AA); cv2.line(img, (x, int(y0 + L_ * i)), (x, int(y0 + L_ * (i + .6))), (150, 225, 255), 9, cv2.LINE_AA)
    return Fn(f, a, b, z=4)

def fila(l, its, y, wd, b, cat_t=True, X=None, minw=2200, cams=True):
    """varias banderas en fila; cada una sale (y la cámara vuela) con su nombre"""
    n = len(its); X = X or [960 + (j - (n - 1) / 2) * (wd + 60) for j in range(n)]; out = []
    for j, (iso, p_) in enumerate(its):
        tj = w(l, *((p_,) if isinstance(p_, str) else p_)) - .12; out.append(Fl(ISO2[iso], tj, b, X[j], y, wd, NAME[iso].upper(), ns=max(24, int(wd * .075)), de=iso)); act(iso, tj - .1, b); done(tj + .3, iso); pop(tj)
        if cams: cam_to(tj - .4, V(iso, 2.4, minw, up=-60), .75)
    return out


# ---------------------------------------------------------------- piezas de la V3
WR, WB, WD_ = (WHITE, RED), (WHITE, (33, 70, 139)), (WHITE, DARK)
CB = {'p': CATS['p'][1], 'h': CATS['h'][1], 'e': CATS['e'][1], 'c': CATS['c'][1], 'u': CATS['u'][1]}
def realce(F, t, k=1.1, d=1.1): F.mv(t, .25, sc=F.st(t)['sc'] * k); F.mv(t + d, .35, sc=F.st(t)['sc'])
def nota(F, k, x, t, b, txt, box=None, cols=(INK, YEL), y=172, ly=850, R=98, size=46):
    """la voz señala un detalle: la bandera se adelanta, sale el rótulo y una lupa con el detalle"""
    realce(F, t); Pi(txt, t + .1, b, x, y, size, *cols); pop(t + .1)
    if box: O('img', t + .2, b, x, ly, spr=lupa(k, box, R), z=9, bob=6)
def duo(l, A, B, b, cat, sig, res, wa, wb, wd=520, both=None, minw=2200., k=1.4, mx=3600):
    fa, fb, ta, tb, tc = pair(A, B, l, wa, wb, b, cat, wd=wd, both=both or V([A, B], k, mx, up=70), minw=minw); done(tc, A, B); card(ta, b, [(ISO2[A], NAME[A]), (ISO2[B], NAME[B])], w(l, res[0]), res[1], cat, sig); return fa, fb
@lru_cache(None)
def trozo(k0, k1, box, th=70, giro=0):
    """lo que cambia entre dos banderas dentro de una caja, como pieza suelta"""
    a, b_ = fl(k0).astype(np.int16), fl(k1).astype(np.int16); x0, y0, x1, y1 = box; d = np.abs(a - b_).max(-1)[y0:y1, x0:x1].astype(np.float32); m = np.clip((d - th * .5) / (th * .5), 0, 1); m = cv2.morphologyEx((m * 255).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)); return np.dstack([fl(k1)[y0:y1, x0:x1], m])
def _en(F, t, box): q = F.st(t); s = F.p['w'] * q['sc'] / 1200; return q['x'] + ((box[0] + box[2]) / 2 - 600) * s, q['y'] + ((box[1] + box[3]) / 2 - 450) * s, s
def pega(F, k0, k1, t, box, d=.5, desde=None):
    """una pieza vuela hasta la bandera F y la convierte en otra"""
    x, y, s = _en(F, t, box); sp = trozo(k0, k1, box); X0, Y0 = desde or (x + 500, y - 620)
    def f(img, tt, tl, *q): u = ease(tl / d); g = 1 + 1.3 * (1 - u); blit(img, xform(sp, s * g, 200 * (1 - u)), X0 + (x - X0) * u, Y0 + (y - Y0) * u - 160 * math.sin(math.pi * u), 1)
    Fn(f, t - d, t, z=9); F.p.setdefault('swap', []).append((t - .02, k1)); Fn(lambda img, tt, tl, *q: sparkle(img, x, y, tl, 300, 16), t, t + .9); pop(t); return F
def quita(F, k0, k1, t, box, lado=1):
    """la pieza se despega y sale volando"""
    x, y, s = _en(F, t, box); sp = trozo(k1, k0, box); F.p.setdefault('swap', []).append((t, k1))
    def f(img, tt, tl, *q): blit(img, xform(sp, s * (1 + .5 * tl), -lado * 170 * tl), x + lado * 420 * tl, y - 520 * tl + 1500 * tl * tl, max(0, 1 - max(0, tl - .75) * 4))
    Fn(f, t, t + 1.0, z=9); pop(t)
def comun(l, its, b, y0=330):
    """lo que tienen en común, en columna entre las dos banderas"""
    for j, (p_, k, tx_, *c) in enumerate(its): tj = w(l, p_, k) - .08; c = c or [(WHITE, DARK)]; Pi(tx_, tj, b, 945, y0 + 105 * j, 36, *c[0]); pop(tj)
def tintes(l, its, b, x=960, y=790, R=56):
    for j, (p_, k, c) in enumerate(its): tj = w(l, p_, k) - .05; swatch(c, p_.upper(), tj, b, x + 170 * (j - (len(its) - 1) / 2), y, R)
RO_, BL_, AZ_, NE_, VE_, AM_ = (206, 17, 38), (248, 248, 248), (0, 56, 160), (16, 16, 18), (0, 122, 61), (255, 206, 0)
def giro(l, A, B, a, b, pg, pb, rot=90, cat='e', ch='GIRADA', kA=None, casi='', wd=700):
    """una bandera grande gira y se convierte en otra"""
    kA = kA or ISO2[A]; tv = w(l, pg) - .08; tb = w(l, pb) - .12; Fl(kA, a, tb + .28, 960, 450, 640, None, de=A).mv(tv, max(.45, min(.85, tb - tv)), rot=rot); Pi(NAME[A].upper(), a + .1, tb, 960, 850, 50, *WD_); F = Fl(ISO2[B], tb, b, 960, 450, wd, None); Tx(casi + NAME[B].upper(), tb + .05, b, 960, 850, 96, YEL, 11); act(A, a - .1, tb); act(B, tb - .1, b)
    Fn(lambda img, t, tl, *q: arc(img, (590, 250), (1330, 250), ease(tl / .45), t, YEL, 11, .26), tv - .05, tb, z=8); Fn(lambda img, t, tl, *q: sparkle(img, 960, 450, tl, 460, 18), tb, tb + .9); done(a + .3, A); done(tb, B); cam_to(a - .4, V(A, 2.2, 2300), .8); cam_to(tb - .5, V(B, 2.4, 1900), .8)
    Cut(A, a + .1, tb, 290, 640, 330, de=A); Cut(B, tb + .1, b, 1640, 640, 330, de=B, mood='shock'); card(a, b, [(kA, NAME[A]), (ISO2[B], NAME[B])], tb + .25, ch, cat, '|'); pop(a, tv, tb); return F
def cuenta_atras(a, n, y=880):
    def f(img, t, tl, x, y_, sc, al, cam):
        m = n - int(tl); f_ = tl % 1
        if m <= 0: return
        cv2.circle(img, (960, y), 78, (14, 18, 26), -1, cv2.LINE_AA); cv2.ellipse(img, (960, y), (78, 78), -90, 0, 360 * (1 - f_), YEL, 13, cv2.LINE_AA); blit(img, xform(text(str(m), 90, WHITE, 0), 1 + .35 * (1 - f_) ** 4), 960, y, 1)
    Fn(f, a, a + n - .02, z=9); pop(*[a + i for i in range(n)])
def intrusas(l, l2, kA, kB, malas, b, titulo, vista):
    """44 banderas y dos equivocadas: a buscarlas"""
    a = t0(l) - .15; tz = t0(l2) - .05; cam_to(a, vista, 1.2, .012); Tx(titulo, a, b, 960, 150, 64, WHITE, 9); cuenta_atras(t1(l) + .1, 4)
    def f(img, t, tl, *q):
        for i in range(44):
            r, c = divmod(i, 11); u = back((tl - .018 * i) / .3); mal = i in malas; xx = 180 + 156 * c; yy = 290 + 132 * r + 7 * math.sin(t * 2.2 + c * .6)
            if tl > .018 * i:
                cv2.line(img, (xx - 78, int(yy - 52)), (xx + 78, int(yy - 52)), (240, 240, 240), 3, cv2.LINE_AA)
                if not (mal and t > tz): blit(img, xform(flagspr(kB if mal else kA, 132, t, i * .4, wave=1.0), u), xx, yy, .35 if t > tz else 1)
        if t > tz:
            for i in malas: r, c = divmod(i, 11); xx = 180 + 156 * c; yy = 290 + 132 * r; blit(img, xform(flagspr(kB, 200, t, i, wave=1.2), back((t - tz) / .35)), xx, yy, 1); cv2.circle(img, (xx, yy), int(132 + 6 * math.sin(t * 9)), RED, 10, cv2.LINE_AA)
    Fn(f, a, b, z=6); pop(a, a + .3, a + .6, tz); return a, tz
def resp(la, x, nom): Pi(nom, t0(la) + .1, finq(la), x, 850, 52, WHITE, GRN)

# ================================ NIVEL 1

nivel('s4', 1, 'p', ['mx', 'it', 'cl', 'us', 'jp', 'uy'], V('MEX', 2.0, 2400, up=-40))


# r: México e Italia
b = t0('t1') - .4; e = t0('c_MEX') - .2; fa, fb, ta, tb, tc = pair('MEX', 'ITA', 'r1', ('México',), ('Italia',), b, 'p', both=V(['MEX', 'ITA'], 1.15, 9000, up=60)); done(tc, 'MEX', 'ITA'); card(ta, b, [('mx', 'México'), ('it', 'Italia')], w('r1', 'rojo'), 'MISMOS COLORES', 'p', '≈'); fa.p['wave'] = .5
for j, p_ in enumerate(('Verde', 'blanco', 'rojo')): tj = w('r1', p_) - .05; swatch(fl('it')[450, 200 + 400 * j], p_.upper(), tj, w('r1', 'diferencia') - .1, 775 + 170 * j, 780, 56)
tk = w('r1', 'águila') - .1; tq = w('r1', 'Quítasela') + .05; BX = (430, 260, 770, 640); nota(fa, 'mx', XL, tk, tq + .1, 'EL ÁGUILA', BX); quita(fa, 'mx', 'mx_plain', tq, BX, 1); fa.p['swap'].append((e, 'mx')); LASTC[0].b = e; LASTC[0].p['moods'] += ((tq, 'enojo'),); LASTC[1].p['moods'] += ((tq, 'picaro'),); Tx('≈', w('r1', 'casi') - .1, e, 945, 455, 170, YEL, 13, pulse=1); Cut('MEX', e, b, 945, 700, 470, line='c_MEX', mood='enojo', de='MEX', by=.3); pop(w('r1', 'casi'), e)

# t: Chile y Texas
b = t0('ca') - .4; e = t0('c_CHL') - .2; ta, tb = w('t1', 'Chile') - .12, w('t1', 'Texas') - .12; act('CHL', ta, b); done(ta + .4, 'CHL'); Fl('cl', ta, e, XL, YC, 520, 'CHILE', de='CHL'); Fl('tx', tb, e, XR, YC, 520, 'TEXAS', de='USA'); Cut('CHL', ta + .12, e, XL - 350, YC + 60, 420, de='CHL', moods=((tb, 'shock'), (tb + 1.5, 'ok'))); Cut('USA', tb + .12, e, XR + 350, YC + 90, 270, de='USA', mood='picaro'); pop(ta, tb); cam_to(ta - .8, V('CHL', 1.5, 3000), .8); txp = LL(-99.3, 31.4, 2600, 60); cam_to(tb - .5, txp, 1.0)
card(ta, b, [('cl', 'Chile'), ('tx', 'Texas')], w('t1', 'colores'), f"{pct('cl', 'tx')} % IGUAL", 'p', '≈'); ts = w('t1', 'estrella') - .1
for x, ox in ((XL, -172), (XR, -174)): Fn(lambda img, t, tl, X, Y, sc, al, cam: cv2.circle(img, (int(X), int(Y)), int(72 + 7 * math.sin(tl * 8)), YEL, 7, cv2.LINE_AA), ts, w('t1', 'En') - .1, x + ox, YC + (-97 if x == XL else 0), z=8)
F1, F2 = [o for o in OBJ if o.kind == 'flag' and o.p['key'] in ('cl', 'tx') and o.a > t0('t1') - 1][:2]; tq = w('t1', 'cuadro') - .5; tl_ = w('t1', 'ocupa') - .1
nota(F1, 'cl', XL, tq, e, 'SOLO UN CUADRO', None, WB); nota(F2, 'tx', XR, tl_, e, 'TODO EL LADO', None, WD_)
def borde(x, bx): return lambda img, t, tl, *q: cv2.rectangle(img, (int(x + (bx[0] / 1200 - .5) * 540), int(YC + (bx[1] / 900 - .5) * 405)), (int(x + (bx[2] / 1200 - .5) * 540), int(YC + (bx[3] / 900 - .5) * 405)), YEL, int(8 + 3 * math.sin(tl * 8)), cv2.LINE_AA)
Fn(borde(XL, (8, 8, 450, 450)), tq + .1, e, z=8); Fn(borde(XR, (8, 8, 398, 892)), tl_ + .1, e, z=8); F1.b = F2.b = b
Cut('CHL', e, b, 945, 620, 600, line='c_CHL', mood='enojo', de='CHL', bx=-10, by=.40); pop(e)

# ca: Perú y Canadá
b = t0('u1') - .4; fa, fb = duo('ca', 'PER', 'CAN', b, 'p', '≈', ('rojo', 'MISMAS FRANJAS'), ('Perú',), ('Canadá',), both=V(['PER', 'CAN'], 1.1, 9000, up=40)); fa.p['wave'] = .5; BX = (330, 150, 870, 740); th = w('ca', 'hoja') - .1; tp = w('ca', 'centro') + .05
comun('ca', [('Rojo', 0, 'ROJO', WR), ('blanco', 0, 'BLANCO', (INK, WHITE)), ('rojo', 1, 'ROJO', WR)], w('ca', 'casi') - .2)
nota(fb, 'ca', XR, th, tp + .1, 'HOJA DE ARCE', None, WR)
pega(fa, 'pe', 'pe_ca', tp + .1, BX, .8, desde=(XR, YC)); Tx('≈', w('ca', 'casi') - .1, b, 945, 455, 170, YEL, 13, pulse=1); LASTC[0].p['moods'] += ((tp, 'feliz'),); pop(w('ca', 'casi'))

# u: Estados Unidos, Liberia, Malasia
b = t0('v1') - .4; fs_ = fila('u1', [('USA', 'Estados'), ('LBR', 'Liberia'), ('MYS', 'Malasia')], 420, 450, b, minw=2400); card(w('u1', 'Estados') - .1, b, [('us', 'Estados Unidos'), ('lr', 'Liberia'), ('my', 'Malasia')], w('u1', 'Barras') + .1, 'BARRAS Y ESTRELLAS', 'p', '≈'); cam_to(w('u1', 'Barras') - .2, V(['USA', 'LBR'], 1.2, 8200, up=-60), 1.2)
tc_ = w('u1', 'esquina') - .1; Fn(lambda img, t, tl, *q: [cv2.rectangle(img, (x - 226, 250), (x - 226 + int(200 * ease(tl / .3)), 250 + int(175 * ease(tl / .3))), YEL, 9, cv2.LINE_AA) for x in (450, 960, 1470)], tc_, w('u1', 'Estados', 1) - .1, z=8); pop(tc_)
for F, k, x, ws_, tx_, bx, c in ((fs_[0], 'us', 450, 'cincuenta', '50 ESTRELLAS', (0, 0, 480, 480), WB), (fs_[1], 'lr', 960, 'sola', '1 ESTRELLA', (0, 0, 460, 460), WR), (fs_[2], 'my', 1470, 'luna', 'ESTRELLA Y LUNA', (40, 10, 560, 530), (INK, YEL))): nota(F, k, x, (w('u1', ws_) - .5) if ws_ != 'luna' else w('u1', 'Malasia', 1) + .2, b, tx_, bx, c, y=190, ly=810)

# v: círculos
b = t0('mv') - .4; fs_ = fila('v1', [('JPN', 'Japón'), ('BGD', 'Bangladés'), ('PLW', 'Palaos')], 420, 460, b, minw=1700); card(w('v1', 'Japón') - .1, b, [('jp', 'Japón'), ('bd', 'Bangladés'), ('pw', 'Palaos')], w('v1', 'círculo'), 'UN CÍRCULO', 'p', '≈'); cam_to(w('v1', 'Un') - .3, V(['JPN', 'BGD', 'PLW'], 1.25, 6000, up=60), 1.1)
tcz = w('v1', 'círculo') - .1; Fn(lambda img, t, tl, *q: [cv2.circle(img, (int(x), 420), int(r + 60 * max(0, 1 - tl * 3) + 5 * math.sin(tl * 8)), YEL, 9, cv2.LINE_AA) for x, r in ((440, 112), (937, 118), (1451, 112))], tcz, w('v1', 'Cambias') - .2, z=8)
for F in fs_: F.mv(w('v1', 'Cambias') - .1 + .12 * fs_.index(F), .3, flip=.02).mv(w('v1', 'Cambias') + .2 + .12 * fs_.index(F), .35, flip=1); F.p['wave'] = .4
def guia(x, dx, col): return lambda img, t, tl, *q: (cv2.line(img, (x, int(420 - 200 * ease(tl / .35))), (x, int(420 + 200 * ease(tl / .35))), WHITE, 6, cv2.LINE_AA), dx and cv2.line(img, (int(x + dx), int(420 - 160 * ease(tl / .35))), (int(x + dx), int(420 + 160 * ease(tl / .35))), col, 6, cv2.LINE_AA))
tj, ti = w('v1', 'justo') - .1, w('v1', 'izquierda') - .7; xs = [440, 960, 1480]; Fn(guia(xs[0], 0, YEL), tj, b - .2, z=8); Pi('EN EL CENTRO', tj + .15, b, xs[0], 730, 44, *WR); pop(tj, ti)
for x, dx in ((xs[1], -.05 * 460), (xs[2], -.0625 * 460)): Fn(guia(x, dx, YEL), ti, b - .2, z=8); Pi('A LA IZQUIERDA', ti + .2, b, x, 730, 44)

# mv: Marruecos y Vietnam
b = t0('w1') - .4; fa, fb = duo('mv', 'MAR', 'VNM', b, 'p', '≈', ('centro', 'ROJO CON ESTRELLA'), ('Marruecos',), ('Vietnam',), both=V(['MAR', 'VNM'], 1.1, 9500, up=60)); nota(fa, 'ma', XL, w('mv', 'verde') - .1, b, 'VERDE Y HUECA', (430, 280, 770, 620), (WHITE, GRN)); nota(fb, 'vn', XR, w('mv', 'amarilla') - .1, b, 'AMARILLA Y RELLENA', (320, 160, 880, 720))
comun('mv', [('Fondo', 0, 'FONDO ROJO', WR), ('estrella', 0, '1 ESTRELLA')], b)

# w: Catar y Baréin
b = t0('al') - .4; fa, fb, ta, tb, tc = pair('QAT', 'BHR', 'w1', ('Catar',), ('Baréin',), b, 'p', wd=540, minw=900, both=V(['QAT', 'BHR'], 2.6, 700, up=60)); done(tc, 'QAT', 'BHR'); card(ta, b, [('qa', 'Catar'), ('bh', 'Baréin')], w('w1', 'picos'), 'CUENTA LOS PICOS', 'p', '≈')
def picos(n, x, tip): return lambda img, t, tl, *q: [blit(img, xform(pill(str(i + 1), 25 if n > 5 else 34, WHITE, DARK, YEL, 3), back((tl - .09 * i) / .25)), x + tip, YC - 540 * .375 + 540 * .75 * (i + .5) / n, 1) for i in range(n) if tl > .09 * i]
t5, t9 = w('w1', 'cinco') - .5, w('w1', 'nueve') - .75; Fn(picos(5, XR, -20), t5, b, z=8); Fn(picos(9, XL, -30), t9, b, z=8); Pi('5 PICOS', t5 + .4, b, XR, 170, 48); Pi('9 PICOS', t9 + .7, b, XL, 170, 48); pop(t5, t5 + .4, t9, t9 + .7)

# al: Albania y Montenegro
b = t0('ws') - .4; fa, fb = duo('al', 'ALB', 'MNE', b, 'p', '≈', ('cabezas', 'ÁGUILA DOBLE'), ('Albania',), ('Montenegro',), minw=900, both=V(['ALB', 'MNE'], 1.9, 1000, up=70)); nota(fa, 'al', XL, w('al', 'negra') - .1, b, 'NEGRA', (330, 150, 870, 690), WD_); nota(fb, 'me', XR, w('al', 'dorada') - .1, b, 'DORADA', (330, 130, 870, 670)); Pi('CON CORONA', w('al', 'corona') - .1, b, XR + 290, 820, 44, WHITE, RED); pop(w('al', 'corona'))
comun('al', [('Fondo', 0, 'FONDO ROJO', WR), ('cabezas', 0, '2 CABEZAS')], b)

# ws: Samoa y Taiwán
b = t0('kb') - .4; fa, fb = duo('ws', 'WSM', 'TWN', b, 'p', '≈', ('esquina', 'ESQUINA AZUL'), ('Samoa',), ('Taiwán',), minw=1100, both=V(['WSM', 'TWN'], 1.2, 7000, up=60)); nota(fa, 'ws', XL, w('ws', 'cinco') - .1, b, '5 ESTRELLAS', (60, -0, 560, 450) if False else (90, 0, 540, 450), WB); nota(fb, 'tw', XR, w('ws', 'sol') - .1, b, 'UN SOL', (110, 0, 560, 450), (INK, WHITE))
comun('ws', [('rojo', 0, 'TODO ROJO', WR), ('esquina', 0, 'ESQUINA', WB)], b)

# kb: Kosovo y Bosnia
b = t0('ch') - .4; fa, fb = duo('kb', 'KOS', 'BIH', b, 'p', '≈', ('estrellas', 'AZUL Y AMARILLO'), ('Kosovo',), ('Bosnia',), minw=800, both=V(['KOS', 'BIH'], 2.0, 1000, up=70)); nota(fa, 'xk', XL, w('kb', 'mapa') - .2, b, 'SU MAPA', (330, 250, 870, 790)); nota(fb, 'ba', XR, w('kb', 'triángulo') - .1, b, 'UN TRIÁNGULO', (420, 60, 1020, 660)); act('KOS', w('kb', 'mapa') - .2, b)
comun('kb', [('Fondo', 0, 'AZUL', WB), ('figura', 0, 'FIGURA', (INK, YEL)), ('fila', 0, 'ESTRELLAS', (INK, WHITE))], b)

# ch: Suiza y Dinamarca
b = t0('la') - .4; fa, fb = duo('ch', 'CHE', 'DNK', b, 'p', '≈', ('cruz', 'CRUZ BLANCA'), ('Suiza',), ('Dinamarca',), minw=1000, both=V(['CHE', 'DNK'], 1.7, 1700, up=70)); ts, td = w('ch', 'flota') - .1, w('ch', 'bordes') - .5; nota(fa, 'ch', XL, ts, b, 'FLOTA EN EL CENTRO', None, WR); nota(fb, 'dk', XR, td, b, 'HASTA LOS BORDES', None, WR); fa.mv(ts, .3, rot=0).mv(ts + .1, .5, y=YC - 14)
comun('ch', [('Rojo', 0, 'ROJO', WR), ('cruz', 0, 'CRUZ', (INK, WHITE))], b)
def flechas(img, t, tl, *q):
    u = ease(tl / .35); c = (XR + (455 / 1200 - .5) * 520, YC)
    for dx, dy, L_ in ((-1, 0, 175), (1, 0, 290), (0, -1, 165), (0, 1, 165)): p1 = (int(c[0] + dx * L_ * u), int(c[1] + dy * L_ * u)); cv2.arrowedLine(img, (int(c[0]), int(c[1])), p1, INK, 17, cv2.LINE_AA, tipLength=.2); cv2.arrowedLine(img, (int(c[0]), int(c[1])), p1, YEL, 9, cv2.LINE_AA, tipLength=.2)
Fn(flechas, td + .1, b, z=8)

# la: Laos y Corea del Norte
b = t0('x1') - .4; fa, fb = duo('la', 'LAO', 'PRK', b, 'p', '≈', ('círculo', 'CÍRCULO BLANCO'), ('Laos',), ('Corea',), both=V(['LAO', 'PRK'], 1.4, 4200, up=60)); nota(fa, 'la', XL, w('la', 'vacío') - .2, b, 'VACÍO', (330, 180, 870, 720), (INK, WHITE)); nota(fb, 'kp', XR, w('la', 'estrella') - .1, b, 'CON ESTRELLA', (160, 180, 700, 720), WR)
comun('la', [('Rojo', 0, 'ROJO', WR), ('azul', 0, 'AZUL', WB), ('círculo', 0, 'CÍRCULO', (INK, WHITE))], b)

# x: ráfaga
b0 = t0('q5') - .4; Tx('¡RÁFAGA!', t0('x1') - .1, t1('x1') + .15, 960, 480, 200, YEL, 18, pulse=1); lluvia(t0('x1') - .15, t1('x1') + .1, 30, 900, 5, 170); pop(w('x1', 'ráfaga')); cam_to(t0('x1') - .2, V(['TUR', 'TUN'], 1.6, 3600), 1.0)
RF = [('DOM', 'PAN', 'República', 'Panamá', 'cuatro', 'CUATRO CUADROS', 0), ('TUR', 'TUN', 'Turquía', 'Túnez', 'luna', 'LUNA Y ESTRELLA', 0), ('URY', 'GRC', 'Uruguay', 'Grecia', 'nueve', 'NUEVE FRANJAS', 0), ('UKR', 'SWE', 'Ucrania', 'Suecia', 'azul', 'AZUL CON AMARILLO', 0), ('SOM', 'FSM', 'Somalia', 'Micronesia', 'celeste', 'CELESTE Y ESTRELLAS', 0), ('KNA', 'TZA', 'San', 'Tanzania', 'diagonal', 'DIAGONAL NEGRA', 0)]
for j, (A, B, pa, pb, pr, tx_, k) in enumerate(RF):
    ta, tb = w('x2', pa) - .12, w('x2', pb) - .1; te_ = (w('x2', RF[j + 1][2]) - .16) if j < len(RF) - 1 else b0; tr = w('x2', pr) - .05; Fl(ISO2[A], ta, te_, XL, 440, 580, NAME[A].upper(), ns=42, ny=44); Fl(ISO2[B], tb, te_, XR, 440, 580, NAME[B].upper(), ns=42, ny=44); act(A, ta, te_); act(B, tb, te_); done(ta + .2, A); done(tb + .2, B); card(ta, te_ - .05, [(ISO2[A], NAME[A]), (ISO2[B], NAME[B])], tr, tx_, TW[A][1], '≈'); pop(ta, tb); cam_to(ta - .3, V([A, B], 1.4, 3000, up=60), .7)
    Pi(tx_, tr, te_, 945, 150, 52); Tx('≈', tb + .15, te_, 945, 430, 130, YEL, 12)
quiz('q5', 'q6', ['ml', 'sn', 'cm', 'gn'], 1, '¿CUÁL ES LA DE SENEGAL?'); resp('q6', 730, 'SENEGAL')


# ================================ NIVEL 2

nivel('s3', 2, 'h', ['co', 'ec', 've', 'ar', 'hn', 'sv'], V('COL', 2.4, 2400, up=-60))

e = t0('m1') - .4; b = t1('l1') + .05; fs_ = fila('l1', [('COL', 'Colombia'), ('ECU', 'Ecuador'), ('VEN', 'Venezuela')], 430, 470, t0('l2') + .6); cam_to(w('l1', 'Amarillo') - .2, V(['COL', 'ECU', 'VEN'], 1.6, 3400, up=80), 1.1); cam_to(b, V(['COL', 'ECU', 'VEN'], 1.6, 3600, up=20, dx=60), 1.1)
card(w('l1', 'Colombia') - .1, e, [('co', 'Colombia'), ('ec', 'Ecuador'), ('ve', 'Venezuela')], w('l1', 'hermanas'), 'HERMANAS', 'h', '+')
for j, p_ in enumerate(('Amarillo', 'azul', 'rojo')): tj = w('l1', p_) - .05; swatch(fl('co')[[200, 560, 800][j], 100], p_.upper(), tj, b, 780 + 180 * j, 770, 58)
Pi('¿CÓMO LAS DISTINGUES?', w('l1', 'Cómo') - .1, t0('l2') - .1, 960, 170, 60, pulse=1); pop(w('l1', 'Cómo'))
for j, o in enumerate(fs_): o.b = t0('l2') - .1
a = t0('l2') - .1; tk = w('l2', 'ocho') - .2; tb_ = w('l2', 'Ecuador') - .2; tp = w('l2', 'quitas') + .15; Fl('ve', a, tb_, 960, 450, 760, 'VENEZUELA', ns=46, ny=48); act('VEN', a, tb_); act('ECU', tb_ - .2, e)
for i in range(8):   # las ocho estrellas, una a una
    an = math.radians(202 + 19.4 * i); Fn(lambda img, t, tl, x, y, sc, al, cam: cv2.circle(img, (int(x), int(y)), int(27 + 9 * max(0, 1 - tl * 2)), YEL, 5, cv2.LINE_AA), tk + .07 * i, tb_, 960 + 146 * math.cos(an), 520 + 140 * math.sin(an), z=8); i % 2 == 0 and pop(tk + .07 * i)
Pi('8 ESTRELLAS', tk + .3, tb_, 960, 130, 50); Cut('ECU', tb_ + .4, e, 960, 330, 300, de='ECU', moods=((tp, 'shock'),)); FE = Fl('ec', tb_ + .2, e, 420, 600, 430, 'ECUADOR', de='ECU', swap=[]); ti = w('l2', 'Queda') - .2; Fl('co', ti, t0('c_COL') - .2, 1500, 600, 430, 'COLOMBIA'); Tx('=', ti + .2, e, 960, 680, 230, YEL, 14, pulse=1); Fn(lambda img, t, tl, *q: sparkle(img, 420, 600, tl, 220), tp, tp + .9); pop(tb_, tp, ti); cam_to(tb_ - .4, V('ECU', 2.4, 2600, dx=420), 1.2)
Cut('COL', t0('c_COL') - .25, e, 1530, 610, 430, line='c_COL', mood='enojo', de='COL'); pop(t0('c_COL') - .2)
quita(FE, 'ec', 'ec_plain', tp, (330, 180, 870, 740), -1); Pi('CON ESCUDO', w('l2', 'escudo') - .1, tp, 420, 340, 46); pop(w('l2', 'escudo'))

Tx('CENTROAMÉRICA', t0('m1') - .15, w('m1', 'El') + .1, 960, 470, 170, YEL, 16); pop(t0('m1') - .15)
# m: Centroamérica y Argentina
b = t0('m2') - .1; te_ = w('m1', 'quién') - .3; fs_ = fila('m1', [('SLV', 'El'), ('HND', 'Honduras'), ('NIC', 'Nicaragua'), ('GTM', 'Guatemala')], 400, 370, b, minw=1100); cam_to(w('m1', 'azul') - .3, V(['GTM', 'NIC'], 1.6, 1500, up=90), 1.0)
card(w('m1', 'El') - .1, b, [('sv', 'El Salvador'), ('hn', 'Honduras'), ('ni', 'Nicaragua'), ('gt', 'Guatemala')], w('m1', 'Exacto'), 'HERMANAS', 'h', '+')
ta_ = w('m1', 'Argentina') - .2
for j, o in enumerate(fs_): o.mv(te_, .7, x=985 + 218 * j, y=270, sc=.52)
Tx('?', te_ + .2, ta_ - .05, 1430, 620, 300, YEL, 16, pulse=1); Fl('ar', ta_, b, 1450, 650, 560, 'ARGENTINA', ns=44, ny=46, de='ARG'); Cut('ARG', t0('c_ARG') - .2, b, 1010, 720, 380, line='c_ARG', de='ARG'); act('ARG', ta_ - .2, b); done(ta_, 'ARG'); pop(te_ + .2, ta_); cam_to(te_, V(['GTM', 'ARG'], 1.15, 8600, dx=360, up=-130), 1.3)
def ruta2(img, t, tl, *q):
    cam = cam_at(t); p0 = to_scr(*G['ARG']['label'], cam)
    for i in ('GTM', 'SLV', 'HND', 'NIC'): arc(img, p0, to_scr(*G[i]['label'], cam), ease(tl / .9), t, YEL, 8, -.12)
Fn(ruta2, ta_ + .4, b, z=4)
a, b = b, t0('q3') - .22; cam_to(a, V(['SLV', 'NIC'], 1.8, 1100), 1.3); act('SLV', a, b, label=False); act('NIC', a, b, label=False)
for k, x, nm in (('sv', 560, 'EL SALVADOR'), ('ni', 1360, 'NICARAGUA')): O('img', a + .15 * (x > 900) + .1, b, x, 430, spr=lupa(k, (450, 305, 750, 605)), z=6, bob=7); Pi(nm, a + .3, b, x, 140, 44, WHITE, DARK)
for j, (p_, s_) in enumerate((('triángulo', 'TRIÁNGULO'), ('cinco', '5 VOLCANES'), ('arcoíris', 'ARCOÍRIS'))): tj = w('m2', p_) - .1; Pi(s_, tj, b, 960, 300 + 120 * j, 37, WHITE, [CATS['e'][1], RED, CATS['u'][1]][j]); pop(tj)
card(a, b, [('sv', 'El Salvador'), ('ni', 'Nicaragua')], w('m2', 'arcoíris') + .3, f"{pct('sv', 'ni')} % IGUAL", 'h', '=')
Tx('LAS MÁS DIFÍCILES', a, w('m2', 'Mira') - .1, 960, 860, 84, YEL, 11); Pi('CORONA DE LAUREL', w('m2', 'corona') - .1, b, 560, 740, 50, WHITE, GRN); Pi('SIN LAUREL', w('m2', 'corona') + .3, b, 1360, 740, 50, *WD_); pop(w('m2', 'corona'))
quiz('q3', 'q4', ['ni', 'sv', 'hn', 'gt'], 1, '¿CUÁL ES LA DE EL SALVADOR?'); resp('q4', 730, 'EL SALVADOR'); O('img', t0('q4') + .1, finq('q4'), 1330, 500, spr=lupa('sv', (450, 305, 750, 605), 215), z=11, bob=6)

# m4: el Sol de Mayo
e = t0('p1') - .33; fa, fb, ta, tb, tc = pair('ARG', 'URY', 'm4', ('Argentina',), ('Uruguay',), e, 'h', both=V(['ARG', 'URY'], 1.5, 3400, up=60)); done(tc, 'URY'); ts = w('m4', 'sol') - .25; card(ta, e, [('ar', 'Argentina'), ('uy', 'Uruguay')], ts + .4, 'EL MISMO SOL', 'h', '≈')
for x, k, bx, fx in ((640, 'ar', (470, 320, 730, 580), XL), (1250, 'uy', (20, 40, 460, 480), XR - 170)): O('img', ts, e, x, 838, spr=lupa(k, bx, 100), z=9, bob=6)
Pi('EN EL CENTRO', w('m4', 'centro') - .2, e, XL, 172, 46); Pi('EN LA ESQUINA', w('m4', 'esquina') - .2, e, XR, 172, 46); realce(fa, w('m4', 'centro') - .3); realce(fb, w('m4', 'esquina') - .3); Tx('=', ts + .25, e, 945, 838, 130, YEL, 12); pop(ts, w('m4', 'centro'), w('m4', 'esquina'))

# p: Australia y Nueva Zelanda
e = t0('p2') - .1; fa, fb, ta, tb, tc = pair('AUS', 'NZL', 'p1', ('Australia',), ('Nueva',), e, 'h', wd=560, both=V(['AUS', 'NZL'], 1.35, 4600, up=70)); done(tc, 'AUS', 'NZL'); card(ta, e, [('au', 'Australia'), ('nz', 'Nueva Zelanda')], w('p1', 'Cruz'), 'MISMA FAMILIA', 'h', '≈')
def aros(pts, x, wd, col): return lambda img, t, tl, *q: [cv2.circle(img, (int(x + (px / 1200 - .5) * wd), int(YC + (py / 900 - .5) * wd * .75)), int(r * wd / 1200 * (1 + .5 * max(0, 1 - (tl - .13 * i) * 4))), col, 6, cv2.LINE_AA) for i, (px, py, r) in enumerate(pts) if tl > .13 * i and q[3] > .6]
t6, t4 = w('p1', 'seis') - .2, w('p1', 'cuatro') - .2; AU = [(299, 690, 140), (924, 177, 78), (925, 729, 78), (724, 396, 78), (1096, 335, 78), (1002, 493, 52)]; NZ = [(919, 218, 80), (919, 669, 80), (745, 393, 80), (1068, 347, 76)]; fa.p['wave'] = fb.p['wave'] = .5
Fn(aros(AU, XL, 560, YEL), t6, e, z=8); Fn(aros(NZ, XR, 560, YEL), t4, e, z=8); Pi('6 BLANCAS', t6 + .2, e, XL, 180, 50, INK, WHITE); Pi('4 ROJAS', t4 + .2, e, XR, 180, 50, WHITE, RED); pop(t6 + .2, t4 + .2)
# p2: a buscar las dos intrusas
b = t0('fj') - .4; a, tz = intrusas('p2', 'p3', 'au', 'nz', (16, 31), b, 'BUSCA LAS DOS DE NUEVA ZELANDA', V(['AUS', 'NZL'], 1.35, 4600, up=70)); Ball('AUS', t0('c_AUS') - .25, b, 640, 900, 100, 'c_AUS', mood='shock'); Ball('NZL', t0('c_NZL') - .25, b, 1280, 900, 100, 'c_NZL'); pop(t0('c_AUS'), t0('c_NZL'))

# fj: Fiyi y Tuvalu
b = t0('es') - .4; fa, fb = duo('fj', 'FJI', 'TUV', b, 'h', '≈', ('celeste', 'SOBRE CELESTE'), ('Fiyi',), ('Tuvalu',), minw=1200, both=V(['TUV', 'VUT'], 1.5, 2600, up=70)); nota(fa, 'fj', XL, w('fj', 'escudo') - .1, b, 'UN ESCUDO', (720, 300, 1160, 740)); nota(fb, 'tv', XR, w('fj', 'nueve') - .1, b, '9 ESTRELLAS', (520, 150, 1190, 820))
comun('fj', [('esquina', 0, 'ESQUINA', WR), ('celeste', 0, 'CELESTE', (INK, (120, 200, 240)))], b)

# es: Rusia, Eslovenia, Eslovaquia
b = t0('q7') - .35; fs_ = fila('es', [('RUS', 'Rusia'), ('SVN', 'Eslovenia'), ('SVK', 'Eslovaquia')], 420, 450, b, minw=1300); card(w('es', 'Rusia') - .1, b, [('ru', 'Rusia'), ('si', 'Eslovenia'), ('sk', 'Eslovaquia')], w('es', 'rojo'), 'HERMANAS', 'h', '+'); cam_to(w('es', 'Blanco') - .2, V(['SVN', 'SVK'], 2.4, 2200, up=70), 1.1)
tintes('es', [('Blanco', 0, BL_), ('azul', 0, AZ_), ('rojo', 0, RO_)], w('es', 'Rusia', 1) - .1)
for F, k, x, tt, tx_, bx, c in ((fs_[0], 'ru', 450, w('es', 'nada') - .2, 'SIN NADA', None, WD_), (fs_[1], 'si', 960, w('es', 'montañas') - .2, 'MONTAÑAS', (120, 100, 440, 420), WB), (fs_[2], 'sk', 1470, w('es', 'Eslovaquia', 1) + .1, 'CRUZ DOBLE', (170, 190, 650, 670), WR)): nota(F, k, x, tt, b, tx_, bx, c, y=190, ly=810)
quiz('q7', 'q8', ['si', 'ru', 'sk', 'hr'], 2, '¿CUÁL ES LA DE ESLOVAQUIA?'); resp('q8', 1190, 'ESLOVAQUIA')

# no: las nórdicas
b = t0('n2') - .4; fs_ = fila('no', [('DNK', 'Dinamarca'), ('SWE', 'Suecia'), ('NOR', 'Noruega'), ('FIN', 'Finlandia'), ('ISL', 'Islandia')], 400, 320, b, X=[230 + 365 * j for j in range(5)], minw=2000); card(w('no', 'Dinamarca') - .1, b, [('dk', 'Las 5 nórdicas')], w('no', 'cruz'), 'LA MISMA CRUZ', 'h', '+'); Tx('LAS NÓRDICAS', t0('no') - .12, w('no', 'Dinamarca') + .05, 960, 470, 170, YEL, 16); pop(t0('no') - .1); tc = w('no', 'cruz') - .2; cam_to(w('no', 'Cinco') - .3, V(['ISL', 'FIN', 'DNK'], 1.3, 3600, up=80), 1.1); Tx('LA MISMA CRUZ', tc, b, 960, 740, 120, YEL, 13); pop(tc)
def cruces(img, t, tl, *q):
    u = ease(tl / .5)
    for j in range(5):
        if tl < .09 * j: continue
        cx = 230 + 365 * j - 160 + 320 * .39; cv2.line(img, (int(230 + 365 * j - 158), 400), (int(230 + 365 * j - 158 + 316 * u), 400), YEL, 9, cv2.LINE_AA); cv2.line(img, (int(cx), 282), (int(cx), int(282 + 236 * u)), YEL, 9, cv2.LINE_AA)
Fn(cruces, tc, w('no', 'Solo') - .1, z=8)
for j, F in enumerate(fs_): F.p['wave'] = .3; realce(F, w('no', 'cambian') - .2 + .13 * j, 1.15, .4)

# n2: la bandera que esconde otras seis
a, b = t0('n2') - .1, t0('jo') - .35; tn = w('n2', 'Noruega') - .15; act('NOR', tn, b); cam_to(a, V('NOR', 1.6, 2600), 1.3, .012); NX, NY, NW = 960, 440, 780
Fl('no', a, b, NX, NY, NW, 'NORUEGA', tn=tn, ns=44, ny=46, wave=0, bord=8, bob=0); Tx('?', a + .2, tn, NX, NY, 300, YEL, 16, pulse=1); pop(a, tn)
SEC = [('Indonesia', 'id', (100, 282, 249, 394)), ('Polonia', 'pl', (90, 506, 239, 618)), ('Finlandia', 'fi', (338, 338, 562, 562)), ('Francia', 'fr', (450, 640, 618, 766)), ('Países', 'nl', (760, 282, 984, 450)), ('Tailandia', 'th', (700, 282, 1148, 618))]
@lru_cache(None)
def recorte(j): x0, y0, x1, y1 = SEC[j][2]; s = cv2.resize(fl('no')[y0:y1, x0:x1], (264, 198), interpolation=cv2.INTER_AREA); o = np.full((210, 276, 4), 255, np.uint8); o[6:204, 6:270, :3] = s; return o
for j, (p_, k, (x0, y0, x1, y1)) in enumerate(SEC):
    tj = w('n2', p_) - .25; nx, ny_ = (230, 1690)[j % 2], 262 + 262 * (j // 2); cx, cy = NX + ((x0 + x1) / 2 - 600) * NW / 1200, NY + ((y0 + y1) / 2 - 450) * NW / 1200; ks = (x1 - x0) * NW / 1200 / 264; ky = (y1 - y0) * NW / 1200
    def marco(img, t, tl, x, y, sc, al, cam, q=(cx, cy, (x1 - x0) * NW / 1200, ky)):
        g = 1 + .5 * (1 - ease(tl / .25)); X0, Y0, X1, Y1 = [int(v) for v in (q[0] - q[2] * g / 2, q[1] - q[3] * g / 2, q[0] + q[2] * g / 2, q[1] + q[3] * g / 2)]; cv2.rectangle(img, (X0, Y0), (X1, Y1), (14, 18, 26), 13, cv2.LINE_AA); cv2.rectangle(img, (X0, Y0), (X1, Y1), YEL, 7, cv2.LINE_AA)
    Fn(marco, tj, tj + .95, z=8); O('img', tj + .3, b, cx, cy, [(tj + .32, .55, dict(x=nx, y=ny_, sc=1.0))], spr=recorte(j), sc=ks, z=9, bob=3); Pi(NAME[{'id': 'IDN', 'pl': 'POL', 'fi': 'FIN', 'fr': 'FRA', 'nl': 'NLD', 'th': 'THA'}[k]].upper(), tj + .85, b, nx, ny_ + 128, 30, WHITE, DARK); pop(tj, tj + .85)
done(w('n2', 'Francia'), 'FRA'); card(a, b, [('no', 'Noruega')], w('n2', 'Tailandia') + .3, '6 BANDERAS DENTRO', 'h')

# jo: Jordania, Palestina, Kuwait, Emiratos
b = t0('ke') - .4; fs_ = fila('jo', [('JOR', 'Jordania'), ('PSX', 'Palestina'), ('KWT', 'Kuwait'), ('ARE', 'Emiratos')], 420, 390, b, minw=1000); card(w('jo', 'Jordania') - .1, b, [('jo', 'Jordania'), ('ps', 'Palestina'), ('kw', 'Kuwait'), ('ae', 'Emiratos')], w('jo', 'negro'), 'LOS MISMOS 4', 'h', '+'); cam_to(w('jo', 'cuatro') - .3, V(['JOR', 'ARE'], 1.5, 2200, up=80), 1.1)
for j, (p_, c) in enumerate((('rojo', (206, 17, 38)), ('verde', (0, 122, 61)), ('blanco', (246, 246, 246)), ('negro', (16, 16, 18)))): tj = w('jo', p_) - .05; swatch(c, p_.upper(), tj, w('jo', 'entre') - .1, 705 + 170 * j, 770, 58)
te_ = w('jo', 'entre') - .1; ts = w('jo', 'estrella') - .3
for j, F in enumerate(fs_): F.mv(te_, .5, **(dict(x=(560, 1360)[j], y=440, sc=1.4) if j < 2 else dict(x=960 + (900 if j == 3 else 400), y=1300)))
O('img', ts + .1, b, 560, 850, spr=lupa('jo', (90, 260, 470, 640), 110), z=9); Pi('CON ESTRELLA', ts, b, 560, 170, 48, *WR); Pi('SIN ESTRELLA', ts + .35, b, 1360, 170, 48, *WD_); pop(te_, ts, ts + .35)
Fn(lambda img, t, tl, *q: cv2.circle(img, (int(560 + (280 / 1200 - .5) * 546), 440), int(46 + 6 * math.sin(tl * 8)), YEL, 8, cv2.LINE_AA), ts, b, z=8)

# ke: Kenia y Malaui
b = t0('pk') - .4; fa, fb = duo('ke', 'KEN', 'MWI', b, 'h', '≈', ('verde', 'HERMANAS'), ('Kenia',), ('Malaui',), minw=1500, both=V(['KEN', 'MWI'], 1.7, 2400, up=70)); nota(fa, 'ke', XL, w('ke', 'escudo') - .1, b, 'ESCUDO Y LANZAS', (270, 110, 930, 770), WR); nota(fb, 'mw', XR, w('ke', 'sol') - .1, b, 'UN SOL', (220, 0, 980, 300) if False else (390, 0, 810, 420))
comun('ke', [('Negro', 0, 'NEGRO', WD_), ('rojo', 0, 'ROJO', WR), ('verde', 0, 'VERDE', (WHITE, GRN))], b)

# pk: Pakistán, Argelia, Mauritania
b = t0('cn') - .4; fs_ = fila('pk', [('PAK', 'Pakistán'), ('DZA', 'Argelia'), ('MRT', 'Mauritania')], 420, 450, b, minw=2200); card(w('pk', 'Pakistán') - .1, b, [('pk', 'Pakistán'), ('dz', 'Argelia'), ('mr', 'Mauritania')], w('pk', 'luna'), 'LUNA Y ESTRELLA', 'h', '+'); cam_to(w('pk', 'Verde') - .2, V(['PAK', 'DZA', 'MRT'], 1.15, 7500, up=70), 1.1)
for F, k, x, p_, bx, c in ((fs_[0], 'pk', 450, 'blancas', (380, 200, 900, 720), (INK, WHITE)), (fs_[1], 'dz', 960, 'rojas', (330, 180, 870, 720), WR), (fs_[2], 'mr', 1470, 'amarillas', (270, 90, 930, 750), (INK, YEL))): nota(F, k, x, w('pk', p_) - .15, b, p_.upper(), bx, c, y=190, ly=810)

# cn: China y Vietnam
b = t0('x4') - .4; fa, fb = duo('cn', 'CHN', 'VNM', b, 'h', '≈', ('amarillo', 'ROJO CON AMARILLO'), ('China',), ('Vietnam',), minw=2600, both=V(['CHN', 'VNM'], 1.3, 5200, up=70)); nota(fa, 'cn', XL, w('cn', 'cinco') - .1, b, '5 ESTRELLAS', (60, 0, 580, 520)); nota(fb, 'vn', XR, w('cn', 'sola') - .3, b, '1 ESTRELLA', (320, 160, 880, 720))
comun('cn', [('Rojo', 0, 'ROJO', WR), ('amarillo', 0, 'AMARILLO', (INK, YEL))], b)

# x4: segunda ráfaga
b0 = t0('s2') - .4; lluvia(t0('x4') - .25, w('x4', 'Austria') + .1, 26, 900, 5, 170); Tx('¡SEGUNDA RÁFAGA!', t0('x4') - .1, w('x4', 'Austria') - .05, 960, 480, 170, YEL, 16, pulse=1); cam_to(t0('x4') - .2, V(['AUT', 'LVA'], 1.6, 2600), .9); pop(t0('x4'))
RF = [('AUT', 'LVA', 'Austria', 'Letonia', 'rojo', 'LETONIA, MÁS OSCURA', 0), ('SEN', 'CMR', 'Senegal', 'Camerún', 'estrella', 'ESTRELLA EN EL CENTRO', 0), ('BRB', 'VCT', 'Barbados', 'San', 'azul', 'AZUL Y AMARILLO', 0), ('AZE', 'UZB', 'Azerbaiyán', 'Uzbekistán', 'luna', 'LUNA Y ESTRELLAS', 0), ('SLE', 'GAB', 'Sierra', 'Gabón', 'cambia', 'SOLO CAMBIA EL CENTRO', 0)]
for j, (A, B, pa, pb, pr, tx_, k) in enumerate(RF):
    ta, tb = w('x4', pa) - .12, w('x4', pb) - .1; te_ = (w('x4', RF[j + 1][2]) - .16) if j < len(RF) - 1 else b0; tr = w('x4', pr) - .05; Fl(ISO2[A], ta, te_, XL, 440, 580, NAME[A].upper(), ns=42, ny=44); Fl(ISO2[B], tb, te_, XR, 440, 580, NAME[B].upper(), ns=42, ny=44); act(A, ta, te_); act(B, tb, te_); done(ta + .2, A); done(tb + .2, B); card(ta, te_ - .05, [(ISO2[A], NAME[A]), (ISO2[B], NAME[B])], tr, tx_, TW[A][1], '≈'); pop(ta, tb); cam_to(ta - .3, V([A, B], 1.4, 3000, up=60), .7)
    Pi(tx_, tr, te_, 945, 150, 52); Tx('≈', tb + .15, te_, 945, 430, 130, YEL, 12)

# ================================ NIVEL 3

nivel('s2', 3, 'e', ['cu', 'pr', 'cr', 'th', 'pe', 'at'], V('CUB', 1.9, 1900, up=-70))

# j: Cuba y Puerto Rico
e = t0('i1') - .4; ta, tb = w('j1', 'Cuba') - .12, w('j1', 'Puerto') - .12; act('CUB', ta, t0('i1') - .4); act('PRI', tb, t0('i1') - .4, label=False, key='pr') if 'PRI' in G else None
fa = Fl('cu', ta, t0('i1') - .4, XL, YC, 520, 'CUBA', de='CUB'); fb = Fl('pr', tb, t0('i1') - .4, XR, YC, 520, 'PUERTO RICO', de='PRI'); Cut('CUB', ta + .12, e, XL - 320, YC + 150, 330, de='CUB', moods=((tb, 'shock'), (tb + 1.4, 'ok'))); Cut('PRI', tb + .12, e, XR + 340, YC + 130, 270, de='PRI', key='pr', moods=((tb, 'shock'), (tb + 1.4, 'ok'))); pop(ta, tb); done(tb, 'CUB'); cam_to(ta - .7, V('CUB', 1.9, 1900, up=-70), 1.0); cam_to(tb - .4, LL(-71.5, 20.2, 2300, -120), 1.0)
card(ta, t0('i1') - .4, [('cu', 'Cuba'), ('pr', 'Puerto Rico')], w('j1', 'colores'), 'AL REVÉS', 'e', '|')
for p_, ox, oy, R in (('estrella', -150, 0, 60), ('triángulo', -150, 0, 110)):
    tt = w('j1', p_)
    for x in (XL, XR): Fn(lambda img, t, tl, X, Y, sc, al, cam, R=R: cv2.circle(img, (int(X), int(Y)), int(R + 6 * math.sin(tl * 9)), YEL, 7, cv2.LINE_AA), tt - .05, tt + .75, x + ox, YC + oy, z=8)
    pop(tt)
tr = w('j1', 'colores') - .1; Tx('↔', tr, e, 945, 455, 150, YEL, 12, pulse=1); pop(tr)
# i: Costa Rica y Tailandia
e = t0('is') - .4; fa, fb, ta, tb, tc = pair('CRI', 'THA', 'i1', ('Costa',), ('Tailandia',), e, wd=500, both=V(['CRI', 'THA'], 1.05, 11000, up=60)); done(tc, 'CRI', 'THA'); fa.p['key'] = 'cr'
card(ta, e, [('cr', 'Costa Rica'), ('th', 'Tailandia')], w('i1', 'cambiados'), 'AZUL POR ROJO', 'e', '|')
def franjas(img, t, tl, *q):
    n = min(5, int((t - w('i1', 'cinco')) / .16) + 1); hh = 375; W_ = [1, 1, 2, 1, 1]; y = YC - hh / 2
    for j in range(max(0, n)):
        yc = y + hh / 6 * W_[j] / 2; y += hh / 6 * W_[j]; blit(img, pill(str(j + 1), 28, WHITE, DARK, WHITE, 2), 945, yc, 1)
        cv2.line(img, (822, int(yc)), (908, int(yc)), YEL, 5, cv2.LINE_AA); cv2.line(img, (982, int(yc)), (1068, int(yc)), YEL, 5, cv2.LINE_AA)
Fn(franjas, w('i1', 'cinco'), w('i1', 'donde') - .1, z=7); pop(w('i1', 'cinco')); tz = w('i1', 'azul') - .1; tr = w('i1', 'rojo') - .1; swatch((0, 43, 127), 'AZUL', tz, e, XL, 822, 66); swatch((206, 17, 38), 'ROJO', tr, e, XR, 822, 66); Tx('↔', tr, e, 945, 805, 130, YEL, 10, pulse=1)

# is: Noruega e Islandia
b = t0('k1') - .4; fa, fb = duo('is', 'NOR', 'ISL', b, 'e', '|', ('revés', 'AL REVÉS'), ('Noruega',), ('Islandia',), minw=1800, both=V(['NOR', 'ISL'], 1.4, 3600, up=70)); tr = w('is', 'revés') - .2; Tx('↔', tr, b, 945, 455, 150, YEL, 12, pulse=1); pop(tr); nota(fa, 'no', XL, w('is', 'una') - .1, b, 'ROJA, CRUZ AZUL', None, WR); nota(fb, 'is', XR, w('is', 'otra') - .1, b, 'AZUL, CRUZ ROJA', None, WB)
comun('is', [('cruz', 0, 'MISMA CRUZ')], tr - .1, 455)

# k: Malí, Guinea, Bolivia, Ghana, Perú, Austria
e = t0('k3') - .3; fa, fb, ta, tb, tc = pair('MLI', 'GIN', 'k1', ('Malí',), ('Guinea',), w('k1', 'giras') - .5, wd=500, both=V(['MLI', 'GIN'], 1.7, 3200, up=60)); done(tc, 'MLI', 'GIN'); espejo(w('k1', 'contrario') - .3, w('k1', 'giras') - .5)
card(ta, w('k1', 'giras') - .5, [('ml', 'Malí'), ('gn', 'Guinea')], w('k1', 'contrario'), 'EN ESPEJO', 'e', '|')
tv = w('k1', 'giras') - .1; tb_ = w('k1', 'Bolivia') - .2; Fl('ml', tv - .45, tb_ + .3, 960, 450, 620, None).mv(tv, .9, rot=90); Pi('MALÍ', tv - .4, tb_, 960, 860, 46, WHITE, DARK); Fl('bo', tb_, t0('k2') + .4, 960, 450, 700, 'BOLIVIA', ns=46, ny=48, swap=[]); act('BOL', tb_ - .4, e); done(tb_, 'BOL'); cam_to(tb_ - .8, V('BOL', 2.2, 2600), 1.2); pop(tv, tb_)
ts = w('k2', 'estrella') - .15; tg = w('k2', 'Ghana') - .1; Fl('gh_plain', t0('k2') + .1, ts + .4, 960, 450, 700, 'BOLIVIA', ns=46, ny=48); Fl('gh', ts + .36, e, 960, 450, 700, 'GHANA', ns=46, ny=48, tn=tg)
def estrella(img, t, tl, *q): u = ease(tl / .4); p_ = [(960 + math.cos(math.radians(-90 + 36 * i)) * (105 + 260 * (1 - u)) * (1 if i % 2 == 0 else .382), 450 - 520 * (1 - u) + math.sin(math.radians(-90 + 36 * i)) * (105 + 260 * (1 - u)) * (1 if i % 2 == 0 else .382)) for i in range(10)]; cv2.fillPoly(img, [(np.array(p_) * 8).round().astype(np.int32)], (12, 12, 14), cv2.LINE_AA, 3)
Fn(estrella, ts, ts + .4, z=9); act('GHA', tg - .3, e); done(tg, 'GHA'); cam_to(tg - .8, V('GHA', 2.4, 2200), 1.1); pop(ts + .35, tg); card(tb_, e, [('bo', 'Bolivia'), ('gh', 'Ghana')], ts + .4, 'UNA ESTRELLA', 'e', '≈')
giro('k3', 'PER', 'AUT', w('k3', 'Perú') - .12, t0('fr') - .2, 'giras', 'Austria')
giro('fr', 'FRA', 'NLD', t0('fr') - .12, t0('hu') - .2, 'giras', 'Países')
F = giro('hu', 'ITA', 'HUN', t0('hu') - .12, t0('bg') - .15, 'giras', 'Hungría')
# bg: Hungría con las franjas cambiadas de sitio = Bulgaria
a, b = t0('bg') - .12, t0('gt') - .2; tb = w('bg', 'Bulgaria') - .12; Pi('HUNGRÍA', a, tb, 960, 850, 50, *WD_); act('HUN', a, tb); act('BGR', tb - .1, b)
FR_ = [((213, 43, 30), 0, 2), ((250, 250, 250), 1, 0), ((0, 150, 110), 2, 1)]; TF = [w('bg', 'rojo') - .15, w('bg', 'blanco') - .1, w('bg', 'verde') - .1]
def tiras(img, t, tl, x, y, sc, al, cam):
    for (c, i, j), tt in zip(FR_, TF):
        u = ease((t - tt) / .45); c = tuple(int(int(p_) + (q_ - int(p_)) * u) for p_, q_ in zip(fl('hu')[(150, 450, 750)[i], 100], c)); s_ = np.dstack([np.full((172, 690, 3), c, np.uint8), np.full((172, 690), 255, np.uint8)]); s_ = cv2.copyMakeBorder(cv2.copyMakeBorder(s_, 2, 2, 8, 8, cv2.BORDER_CONSTANT, value=(255, 255, 255, 255)), 4, 4, 4, 4, cv2.BORDER_CONSTANT, value=INK + (255,)); slab(img, s_, 960 + 260 * math.sin(math.pi * u) * (1 if j > i else -1), 450 + 176 * ((i - 1) + (j - i) * u), sc, 5 * math.sin(tl), 0, 0, 1, 14)
Fn(tiras, a, tb + .2, z=6); Fl('bg', tb, b, 960, 450, 700, None); Tx('BULGARIA', tb + .05, b, 960, 850, 96, YEL, 11); done(tb, 'BGR'); Fn(lambda img, t, tl, *q: sparkle(img, 960, 450, tl, 460, 18), tb, tb + .9); cam_to(tb - .5, V('BGR', 2.4, 1300), .8); Cut('HUN', a, tb, 290, 640, 330, de='HUN', mood='shock'); Cut('BGR', tb + .1, b, 1640, 640, 330, de='BGR', mood='feliz'); card(a, b, [('hu', 'Hungría'), ('bg', 'Bulgaria')], tb + .2, 'OTRO ORDEN', 'e', '|'); pop(*TF, tb)
giro('gt', 'ARG', 'GTM', t0('gt') - .12, t0('rs') - .25, 'giras', 'Guatemala', casi='CASI ')
F = giro('rs', 'RUS', 'SRB', t0('rs') - .12, t0('g1') - .35, 'boca', 'Serbia', rot=180, ch='BOCA ABAJO'); Pi('SOLO FALTA EL ESCUDO', w('rs', 'Solo') - .1, t0('g1') - .35, 960, 130, 54); realce(F, w('rs', 'escudo') - .2); pop(w('rs', 'Solo'))


e = t0('ne') - .12; fa, fb, ta, tb, tc = pair('IRL', 'CIV', 'g1', ('Irlanda',), ('Costa',), e, wd=500, both=V(['IRL', 'CIV'], 1.4, 5000, up=60)); done(tc, 'IRL', 'CIV')
card(ta, e, [('ie', 'Irlanda'), ('ci', 'Costa de Marfil')], w('g1', 'reflejo'), 'EN ESPEJO', 'e', '⇄' if False else '|')
for x, ps, cs in ((XL, (('verde', 0), ('blanco', 0), ('naranja', 0)), 'ie'), (XR, (('naranja', 1), ('blanco', 1), ('verde', 1)), 'ci')):
    for j, (p_, k) in enumerate(ps): tj = w('g1', p_, k) - .05; swatch(fl(cs)[450, 200 + 400 * j], p_.upper(), tj, w('g1', 'reflejo') + .2, x - 165 + 165 * j, 808, 50)
tr = w('g1', 'reflejo') - .3; espejo(tr, e); Fl('ie', tr, e, XL, YC, 500, None, z=6).mv(tr + .1, .9, x=XR, flip=-1)

# ne: Costa de Marfil → Níger → India
a, b = t0('ne') - .1, t0('de') - .4; tv = w('ne', 'giras') - .05; tc = w('ne', 'círculo') - .1; tn = w('ne', 'Níger') - .15; tr = w('ne', 'rueda') - .1; ti = w('ne', 'India') - .15; BX = (430, 280, 770, 620)
Fl('ci', a, tv + .95, 960, 450, 640, None, de='CIV').mv(tv, .8, rot=-90); Pi('COSTA DE MARFIL', a + .1, tc, 960, 850, 50, *WD_); F = Fl('ne_plain', tv + .72, b, 960, 450, 700, None); F.p['wave'] = .5
pega(F, 'ne_plain', 'ne', tc + .45, BX, .5); Tx('NÍGER', tn, tr, 960, 850, 110, YEL, 12); quita(F, 'ne', 'ne_plain', tr - .5, BX, 1); pega(F, 'ne_plain', 'in', tr + .4, BX, .5); Tx('INDIA', ti, b, 960, 850, 120, YEL, 12); done(tn, 'NER'); done(ti, 'IND')
act('CIV', a, tc); act('NER', tn - .3, tr); act('IND', ti - .4, b); cam_to(a - .2, V('CIV', 2.4, 2200), .8); cam_to(tn - .6, V('NER', 2.0, 2400), .9); cam_to(ti - .8, V('IND', 1.7, 3000), 1.1); Cut('CIV', a + .1, tc, 290, 640, 320, de='CIV'); Cut('NER', tn, tr + .2, 1640, 640, 340, de='NER', mood='feliz'); Cut('IND', ti, b, 290, 640, 340, de='IND', mood='feliz'); card(a, b, [('ci', 'Costa de Marfil'), ('ne', 'Níger'), ('in', 'India')], tn + .3, 'EN CADENA', 'e', '|'); pop(a, tv, tn, ti)

# de: Alemania y Bélgica
b = t0('q1') - .4; fa, fb = duo('de', 'DEU', 'BEL', b, 'e', '|', ('amarillo', 'MISMOS COLORES'), ('Alemania',), ('Bélgica',), minw=1300, both=V(['DEU', 'BEL'], 2.0, 1900, up=70)); tt, tp = w('de', 'tumbados') - .2, w('de', 'pie') - .3
for j, (p_, c) in enumerate((('Negro', (16, 16, 18)), ('rojo', (221, 0, 0)), ('amarillo', (255, 206, 0)))): tj = w('de', p_) - .05; swatch(c, p_.upper(), tj, tt - .1, 775 + 170 * j, 790, 56)
nota(fa, 'de', XL, tt, b, 'TUMBADOS', None, WD_); nota(fb, 'be', XR, tp, b, 'DE PIE', None, WD_)
for x, tq, v_ in ((XL, tt, 0), (XR, tp, 1)): Fn(lambda img, t, tl, *q, x=x, v_=v_: [cv2.arrowedLine(img, (x, 850) if not v_ else (x, 880), (int(x + s * 190 * ease(tl / .35)), 850) if not v_ else (x, int(880 - (s > 0) * 150 * ease(tl / .35))), c_, wd_, cv2.LINE_AA, tipLength=.16) for c_, wd_ in ((INK, 24), (YEL, 13)) for s in (-1, 1)], tq + .1, b, z=8)

quiz('q1', 'q2', ['et', 'lt', 'bo', 'gh'], 2, '¿CUÁL ES LA DE BOLIVIA?'); resp('q2', 1190, 'BOLIVIA')
giro('et', 'ETH', 'BOL', t0('et') - .12, t0('s1') - .35, 'boca', 'Bolivia', rot=180, casi='CASI ', ch='BOCA ABAJO')

# ================================ NIVEL 4

nivel('s1', 4, 'c', ['py', 'nl', 'lu', 'ro', 'td', 'mc'], V('NLD', 2.6, 1400, up=-60))

# f: Países Bajos, Luxemburgo, Paraguay
e = t0('hr') - .3; EPY = t0('f2') - .1; ep = t0('f3') - .3; fa, fb, ta, tb, tc = pair('NLD', 'LUX', 'f1', ('Países',), ('Luxemburgo',), ep, wd=500, both=V(['NLD', 'LUX'], 2.2, 1500, up=60), minw=1300); done(tc, 'NLD', 'LUX')
card(ta, ep, [('nl', 'Países Bajos'), ('lu', 'Luxemburgo')], w('f1', 'Rojo'), f"{pct('nl', 'lu')} % IGUAL")
for j, p_ in enumerate(('Rojo', 'blanco', 'azul')): tj = w('f1', p_); Pi(p_.upper(), tj, w('f1', 'truco') - .1, 945, 330 + 125 * j, 38, INK if j == 1 else WHITE, [(200, 30, 45), WHITE, (33, 70, 139)][j]); pop(tj)
tz = w('f1', 'azul', 1) - .2; swatch(fl('nl')[800, 100], 'PAÍSES BAJOS', tz, ep, 815, 800, 84); swatch(fl('lu')[800, 100], 'LUXEMBURGO', tz + .3, ep, 1085, 800, 84)
tp = w('f2', 'Paraguay') - .15; Fl('nl', EPY, e, 300, 330, 310, 'PAÍSES BAJOS', ns=26, ny=30); Fl('lu', EPY + .1, e, 300, 690, 310, 'LUXEMBURGO', ns=26, ny=30); tg = w('f2', 'detrás') - .5; Fl('py', tp, e, 1080, 460, 700, 'PARAGUAY', ns=44, ny=48, swap=[(tg + .3, 'py_rev')]).mv(tg, .3, flip=0.02).mv(tg + .3, .35, flip=1); act('PRY', tp, e); done(tp + .4, 'PRY'); pop(tp, tg)
cam_to(tp - .7, V('PRY', 2.4, 2200, dx=-60, up=40), 1.2); Pi('POR DELANTE', w('f2', 'escudo') - .1, tg, 1080, 130, 42); Pi('POR DETRÁS', tg + .4, e, 1080, 130, 42, WHITE, RED); td = w('f2', 'distinto') - .3; Pi('¡DOS ESCUDOS DISTINTOS!', td, e, 1080, 860, 48, WHITE, CATS['u'][1]); pop(td)
for o, tt in ((-1, w('f2', 'escudo')), (1, tg + .7)): Fn(lambda img, t, tl, x, y, sc, al, cam: cv2.circle(img, (1080, 460), int(110 + 8 * math.sin(tl * 7)), YEL, 7, cv2.LINE_AA), tt, tt + 1.6, z=9)
card(EPY, e, [('nl', 'Países Bajos'), ('lu', 'Luxemburgo'), ('py', 'Paraguay')], None, None)

b = t0('f2') - .35; intrusas('f3', 'f4', 'nl', 'lu', (14, 39), b, 'BUSCA LAS DOS DE LUXEMBURGO', V(['NLD', 'LUX'], 2.2, 1500, up=60))
# hr: Croacia
a, b = t0('hr') - .12, t0('b1') - .35; ts = w('hr', 'escudo') - .1; F = Fl('hr_plain', a, b, 960, 440, 740, 'CROACIA', ns=48, ny=50, de='HRV'); F.p['wave'] = .5; pega(F, 'hr_plain', 'hr', ts + .2, (380, 100, 820, 720), .55); act('HRV', a, b); done(a + .3, 'HRV'); cam_to(a - .35, V('HRV', 2.4, 1100, up=-40), .8); Cut('HRV', a + .15, b, 290, 640, 320, de='HRV', moods=((ts, 'feliz'),)); card(a, b, [('nl', 'Países Bajos'), ('hr', 'Croacia')], ts + .3, 'CON ESCUDO', 'c', '≈'); pop(a)
tintes('hr', [('rojo', 0, RO_), ('blanco', 0, BL_), ('azul', 0, AZ_)], ts, y=885, R=46); O('img', ts + .4, b, 1600, 440, spr=lupa('hr', (330, 110, 870, 650), 200), z=8)
tp_ = w('b2', 'Polonia') - .1
# b: Indonesia, Mónaco, Polonia, Singapur
e = t0('cz') - .12; fa, fb, ta, tb, tc = pair('IDN', 'MCO', 'b1', ('Indonesia',), ('Mónaco',), e, wd=500, both=V('IDN', 1.5, 4200)); done(tb + .4, 'IDN', 'MCO')
card(ta, tp_ - .05, [('id', 'Indonesia'), ('mc', 'Mónaco')], w('b1', 'orden'), f"{pct('id', 'mc')} % IGUAL")
Pi('ROJO', w('b1', 'Rojo') - .05, w('b1', 'Los') - .1, 945, 365, 40, WHITE, (206, 17, 38)); Pi('BLANCO', w('b1', 'blanco') - .05, w('b1', 'Los') - .1, 945, 545, 40, INK, WHITE)
pop(w('b1', 'Rojo'), w('b1', 'blanco')); Tx('=', w('b1', 'mismo') - .1, w('b2', 'cuadrada') - .5, 945, 455, 170, YEL, 13, pulse=1)
tq = w('b2', 'cuadrada') - .5; fa.mv(tq, .6, asp=.667); fb.mv(tq, .6, asp=.8, sc=.94); Pi('2 : 3', tq + .3, w('b2', 'vuelta') - .3, XL, 760, 50); Pi('4 : 5', tq + .45, w('b2', 'vuelta') - .3, XR, 760, 50); pop(tq + .3)
cam_to(t0('b2') - .2, V('MCO', 3, 700, up=40), 1.1); tv = w('b2', 'vuelta') - .15; fb.p['tn'] = tb; fb.mv(tv, .9, rot=180); fb.p['name'] = 'MÓNACO'; tp = w('b2', 'Polonia') - .1
fb.b = tv - .02; LASTC[1].b = tp; Cut('POL', tp + .1, e, 1675, 525, 270, de='POL', mood='feliz'); Fl('mc', tv - .2, tp + .25, XR, YC, 500, None, asp=.8, sc=.94).mv(tv, .85, rot=180); Fl('pl', tp, e, XR, YC, 520, 'POLONIA'); act('POL', tp - .3, e); done(tp, 'POL'); pop(tv, tp); cam_to(tp - .6, V('POL', 2.5, 2200, up=-60), .9)
card(tp, e, [('mc', 'Mónaco'), ('pl', 'Polonia')], tp + .5, 'AL REVÉS', 'c', '≈')
# cz: Polonia + triángulo azul = Chequia
a, b = t0('cz') - .12, t0('sg') - .15; tt = w('cz', 'triángulo') - .1; tb = w('cz', 'Chequia') - .12; F = Fl('pl', a, b, 960, 440, 740, None); F.p['swap'] = [(tt + .5, 'cz')]; Pi('POLONIA', a + .05, tb, 960, 850, 50, *WD_); Tx('¡CHEQUIA!', tb, b, 960, 850, 110, YEL, 12); act('POL', a, tb); act('CZE', tb - .3, b); done(tb, 'CZE'); cam_to(tb - .6, V('CZE', 2.6, 1500), .8); Cut('POL', a, b, 1640, 640, 300, de='POL', moods=((tt, 'shock'),)); Cut('CZE', tb, b, 290, 640, 320, de='CZE', mood='feliz')
def tri(img, t, tl, *q): u = ease(tl / .5); x = 590 - 700 * (1 - u); cv2.fillPoly(img, [(np.array([(x, 162), (x + 385, 440), (x, 718)]) * 8).astype(np.int32)], (17, 69, 126), cv2.LINE_AA, 3)
Fn(tri, tt, tt + .52, z=9); Fn(lambda img, t, tl, *q: sparkle(img, 760, 440, tl, 400, 16), tt + .5, tt + 1.4); card(a, b, [('pl', 'Polonia'), ('cz', 'Chequia')], tb + .2, '+ TRIÁNGULO', 'c', '≈'); pop(a, tt + .5, tb)
# sg: Indonesia + luna y estrellas = Singapur
a, b = t0('sg') - .12, t0('d1') - .35; tt = w('sg', 'luna') - .1; tb = w('sg', 'Singapur') - .12; F = Fl('sg_plain', a, b, 960, 440, 740, None); F.p['wave'] = .5; pega(F, 'sg_plain', 'sg', tt + .5, (60, 20, 520, 440), .6); Pi('INDONESIA', a + .05, tb, 960, 850, 50, *WD_); Tx('¡SINGAPUR!', tb, b, 960, 850, 110, YEL, 12); act('IDN', a, tb); act('SGP', tb - .3, b); done(tb, 'SGP'); cam_to(a - .3, V('IDN', 1.5, 3600), .8); cam_to(tb - .6, V('SGP', 3, 600), .8); Cut('IDN', a + .1, b, 290, 660, 330, de='IDN', moods=((tt, 'feliz'),)); O('img', tb + .1, b, 1600, 440, spr=lupa('sg', (60, 0, 510, 450), 190), z=8); card(a, b, [('id', 'Indonesia'), ('sg', 'Singapur')], tb + .2, '+ LUNA Y ESTRELLAS', 'c', '≈'); pop(a, tb)

# d: Haití y Liechtenstein
e = t0('eg') - .4; fa, fb, ta, tb, tc = pair('HTI', 'LIE', 'd1', ('Haití',), ('Liecht',), e, both=V(['HTI', 'LIE'], 1.3, 7000, up=80)); done(tb + .5, 'LIE', 'HTI'); fa.p['wave'] = fb.p['wave'] = .5; card(ta, e, [('ht', 'Haití'), ('li', 'Liechtenstein')], w('d1', 'misma'), 'SON LA MISMA'); t2 = w('d1', 'Quítales') + .1
nota(fa, 'ht', XL, w('d1', 'escudo') - .1, t2 + .1, 'UN ESCUDO', (430, 280, 770, 620), WR); nota(fb, 'li', XR, w('d1', 'corona') - .1, t2 + .1, 'UNA CORONA', (150, 40, 510, 400))
quita(fa, 'ht', 'li36', t2, (440, 290, 760, 610), -1); quita(fb, 'li', 'li36', t2 + .35, (170, 40, 500, 330), 1); LASTC[0].p['moods'] += ((t2, 'shock'), (t2 + 1.2, 'feliz')); LASTC[1].p['moods'] += ((t2 + .3, 'shock'), (t2 + 1.4, 'feliz')); tm = w('d1', 'misma') - .2; Tx('=', tm, e, 945, 455, 190, YEL, 14, pulse=1); fa.mv(tm, .5, x=XL + 40); fb.mv(tm, .5, x=XR - 40); pop(tm)

# eg: Egipto, Irak, Yemen
b = t0('md') - .4; fs_ = fila('eg', [('EGY', 'Egipto'), ('IRQ', 'Irak'), ('YEM', 'Yemen')], 420, 450, b, minw=1700); card(w('eg', 'Egipto') - .1, b, [('eg', 'Egipto'), ('iq', 'Irak'), ('ye', 'Yemen')], w('eg', 'negro'), 'CLONES', 'c'); cam_to(w('eg', 'Rojo') - .2, V(['EGY', 'IRQ', 'YEM'], 1.4, 3400, up=70), 1.1)
tintes('eg', [('Rojo', 0, RO_), ('blanco', 0, BL_), ('negro', 0, NE_)], w('eg', 'Egipto', 1) - .1)
for F, k, x, p_, tx_, bx, c in ((fs_[0], 'eg', 450, 'águila', 'UN ÁGUILA', (410, 250, 790, 630), (INK, YEL)), (fs_[1], 'iq', 960, 'letras', 'LETRAS', (330, 180, 870, 720), (WHITE, GRN)), (fs_[2], 'ye', 1470, 'nada', 'NADA', None, WD_)): nota(F, k, x, w('eg', p_) - .15, b, tx_, bx, c, y=190, ly=810)

# md: Rumanía, Moldavia, Andorra
b = t0('a1') - .4; fs_ = fila('md', [('ROU', 'Rumanía'), ('MDA', 'Moldavia'), ('AND', 'Andorra')], 420, 450, b, minw=1300); card(w('md', 'Rumanía') - .1, b, [('ro', 'Rumanía'), ('md', 'Moldavia'), ('ad', 'Andorra')], w('md', 'rojo'), 'CLONES', 'c'); cam_to(w('md', 'Azul') - .2, V(['ROU', 'AND'], 1.4, 2800, up=70), 1.1)
tintes('md', [('Azul', 0, AZ_), ('amarillo', 0, AM_), ('rojo', 0, RO_)], w('md', 'Rumanía', 1) - .1)
for F, k, x, p_, tx_, bx, c in ((fs_[0], 'ro', 450, 'limpia', 'LIMPIA', None, WD_), (fs_[1], 'md', 960, 'águila', 'UN ÁGUILA', (320, 130, 880, 690), (INK, YEL)), (fs_[2], 'ad', 1470, 'escudo', 'UN ESCUDO', (400, 240, 800, 640), WR)): nota(F, k, x, (w('md', p_) - .15) if k != 'ad' else w('md', 'Andorra', 1) + .15, b, tx_, bx, c, y=190, ly=810)

# a: Chad y Rumanía

Tx('LOS CLONES', t0('a1') - .15, w('a1', 'Chad') - .1, 960, 400, 170, YEL, 16); Tx('PERFECTOS', t0('a1') + .15, w('a1', 'Chad') - .1, 960, 590, 170, WHITE, 16); pop(t0('a1') - .15)
e = t0('q9') - .35
fa, fb, ta, tb, tc = pair('TCD', 'ROU', 'a1', ('Chad',), ('Rumanía',), e, wd=500, both=V(['TCD', 'ROU'], 1.35, 5200, up=60)); done(tc, 'TCD', 'ROU')
card(ta, e, [('td', 'Chad'), ('ro', 'Rumanía')], w('a1', 'mismo'), f"{pct('td', 'ro')} % IGUAL")
tz = w('a1', 'tono') - .5; swatch(fl('td')[450, 200], 'AZUL DE CHAD', tz, e, 800, 832, 78); swatch(fl('ro')[450, 200], 'AZUL DE RUMANÍA', tz + .25, e, 1100, 832, 78)
LASTC[0].b = t0('c_TCD') - .2; LASTC[1].b = t0('c_ROU') - .25; Tx('=', w('a1', 'orden') - .3, tz, 945, 455, 190, YEL, 14, pulse=1); Cut('TCD', t0('c_TCD') - .2, e, 260, 780, 360, line='c_TCD', mood='enojo'); Cut('ROU', t0('c_ROU') - .25, e, 1640, 800, 340, line='c_ROU', mood='picaro'); pop(t0('c_TCD'), t0('c_ROU'))
quiz('q9', 'q10', ['ro', 'ad', 'md', 'td'], 3, '¿CUÁL ES LA DE CHAD?'); resp('q10', 1650, 'CHAD')


# ================================ NIVEL 5

nivel('s5', 5, 'u', ['br', 'np', 'bz', 'dm', 'bt', 'za'], V('BRA', 1.5, 3800))
# únicas: una detrás de otra, con lupa en el detalle
def unica(l, iso, b, nom, key_, txt, box=None, lado=1, ph=None, k=1.7, minw=1500, wd=760):
    a = t0(l) - .12; tk = key_ - .1; i2 = ISO2[iso]; fx = 760 if box or ph else 960; Fl(i2, a, b, fx if lado > 0 else 1920 - fx, 440, wd, nom, ns=46, ny=52, de=iso, bord=2 if iso == 'NPL' else None); act(iso, a, b); done(a + .3, iso); cam_to(a - .45, V(iso, k, minw), .8); xo = 1500 if lado > 0 else 420
    if box: O('img', tk, b, xo, 440, spr=lupa(i2, box, 220), z=8, bob=7)
    if ph: Ph(ph[0], tk, b, xo, 430, 420, 440, ph[1], 3)
    Pi(txt, tk + .12, b, xo if box or ph else 960, 745 if box or ph else 800, 50, WHITE, CATS['u'][1]); Cut(iso, a + .15, b, 210 if lado > 0 else 1710, 700, 270, de=iso); card(a, b, [(i2, NAME[iso])], tk, 'ÚNICA', 'u'); pop(a, tk)
unica('y3', 'BRA', t0('y4') - .16, 'BRASIL', w('y3', 'cielo'), 'UN CIELO CON ESTRELLAS', (320, 170, 880, 730), 1, None, 1.5, 3800)
unica('y4', 'BLZ', t0('y5') - .16, 'BELICE', w('y4', 'dos'), 'DOS PERSONAS', (350, 200, 850, 700), -1, None, 2.4, 900)
unica('y5', 'DMA', t0('y7') - .16, 'DOMINICA', w('y5', 'loro'), 'LORO MORADO', (440, 290, 760, 610), 1, None, 3, 700)
unica('y7', 'KHM', t0('y8') - .16, 'CAMBOYA', w('y7', 'templo'), 'UN TEMPLO', (290, 140, 910, 760), -1, None, 2.2, 1100)
unica('y8', 'LKA', t0('y9') - .16, 'SRI LANKA', w('y8', 'león'), 'LEÓN CON ESPADA', (510, 170, 1090, 750), 1, None, 2.4, 1000)
unica('y9', 'CYP', t0('y0') - .16, 'CHIPRE', w('y9', 'mapa'), 'EL MAPA DE SU ISLA', (220, 90, 980, 850), -1, None, 2.4, 800)
unica('y0', 'ZAF', t0('y1') - .16, 'SUDÁFRICA', w('y0', 'seis'), '6 COLORES', None, 1, None, 1.6, 2400)
unica('y1', 'NPL', t0('y6') - .16, None, w('y1', 'única'), 'NO ES UN RECTÁNGULO', None, -1, None, 2, 1500, 640)
unica('y6', 'BTN', t0('z0') - .3, 'BUTÁN', w('y6', 'con'), 'EL DRAGÓN', (330, 200, 870, 740), 1, None, 2, 1100)


# ================================ FINAL

a, b = t0('z0') - .25, t0('z1') - .05; espacio(a, b, V(['CAN', 'ARG'], 1.0, 9000), (70, 96, 214), ['mx', 'co', 'ar', 'pe', 've', 'cl', 'ec', 'gt', 'cu', 'bo', 'do', 'hn', 'py', 'uy'], cy=610, R=330, ox=770); lluvia(a + .3, b - .3, 16, 300, z=3); Tx('¿Y LA TUYA?', a + .1, w('z0', 'Busca') - .3, 960, 190, 190, YEL, 18, z=9); Pi('LAS 197 BANDERAS', w('z0', '197') - .1, b, 960, 930, 74, WHITE, INK); tp = w('z0', 'pausa') - .1; pop(a, w('z0', '197'), tp); Tx('BUSCA TU PAÍS', w('z0', 'Busca') - .1, b, 960, 150, 130, WHITE, 13, z=9)
def pausa(img, t, tl, x, y, sc, al, cam): cv2.circle(img, (960, 610), int((112 + 5 * math.sin(tl * 5)) * back(tl / .3)), INK, -1, cv2.LINE_AA); cv2.circle(img, (960, 610), int((100 + 5 * math.sin(tl * 5)) * back(tl / .3)), RED, -1, cv2.LINE_AA); tl > .15 and [cv2.rectangle(img, (960 + s, 566), (960 + s + 26, 654), WHITE, -1) for s in (-40, 14)]
Fn(pausa, tp, b, z=9)

REG = {r[0]: [c[0] for c in r[1]] for r in CA.REGIONS}; PAG = [('z1', 'AMÉRICA', REG['NORTEAMÉRICA Y CENTROAMÉRICA'] + REG['EL CARIBE'] + REG['SUDAMÉRICA'], 6, V(['CAN', 'ARG'], 1.0, 9000)), ('z4', 'EUROPA', REG['EUROPA'] + ['VAT'], 7, V(['ISL', 'GRC', 'FIN'], 1.1, 4200)), ('z3', 'ASIA', REG['ASIA'], 7, V(['TUR', 'IDN', 'JPN'], 1.0, 8000)), ('z2', 'ÁFRICA', REG['ÁFRICA'], 8, V(['ZAF', 'TUN', 'SOM'], 1.0, 7000)), ('z5', 'OCEANÍA', REG['OCEANÍA'], 4, V(['AUS', 'NZL'], 1.4, 6500))]; PAG.sort(key=lambda p: p[0])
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
    a = t0(l) - .12; b = (t0(PAG[n_ + 1][0]) if n_ < 4 else t0('e1')) - .2; nr = -(-len(iso_) // nc); cw = min(300, 1840 // nc); ch = min(150, 770 // nr); gx, gy = 960 - cw * nc / 2, 128 + (770 - ch * nr) / 2; dt = min(.05, 1.9 / len(iso_)); cam_to(a - .3, v, 1.3, .012); Pi(tit, a - .05, b, 960, 0, 1) if False else None
    def pag(img, t, tl, x, y, sc, al, cam, iso_=iso_, nc=nc, cw=cw, ch=ch, gx=gx, gy=gy, dt=dt, a=a):
        for i, k in enumerate(iso_):
            u = (tl - .25 - dt * i) / .28
            if u <= 0: continue
            tv = .25 + dt * i + .7; r, c = divmod(i, nc); g = tl - tv; fx = 1 if g < -.12 or g > .12 else abs(g) / .12; dim = .035 * math.sin(tl * 2.2 - (r + c) * .55); s = celda(k, cw - 8, ch - 6, int(g > 0)); blit(img, xform(s, back(u) * (1 + (dim if tl > tv + .4 else 0)), 0, max(.05, fx)), gx + cw * (c + .5), gy + ch * (r + .5), al)
    def foco(img, t, tl, x, y, sc, al, cam, iso_=iso_, nc=nc, cw=cw, ch=ch, gx=gx, gy=gy, t9=.25 + dt * len(iso_) + .75):
        q = (tl - t9) / .62
        if q < 0: return
        n = len(iso_); i = (int(q) * 11 + 5) % n if n % 11 else (int(q) * 5 + 3) % n; k = iso_[i]; r, c = divmod(i, nc); u = math.sin(math.pi * min(1, (q % 1) * 1.04)) ** .5; s = xform(celda(k, 2 * (cw - 8), 2 * (ch - 6), 1, 2), .5 + .42 * u)
        h_, w_ = s.shape[:2]; blit(img, s, min(max(gx + cw * (c + .5), w_ / 2 + 12), W - w_ / 2 - 12), max(gy + ch * (r + .5), h_ / 2 + 100), al)
    Fn(pag, a, b, z=7); Fn(foco, a, b, z=7.5); O('pill', a, b, 40 + pill(tit, 60, INK, YEL).shape[1] / 2, 66, spr=pill(tit, 60, INK, YEL), z=8, bob=2); pop(a)
    for i, k in enumerate(iso_): done(a + .25 + dt * i + .7, k); i % 4 == 0 and pop(a + .25 + dt * i + .7)


a, b = t0('e1') - .1, TOTAL + 1; 
espacio(a, b, None, (52, 72, 168), ['mx', 'co', 'ar', 'pe', 've', 'cl', 'ec', 'gt', 'cu', 'bo', 'do', 'hn'], cy=930, R=360, ox=800); Tx('RESULTADO FINAL', a + .05, b, 960, 110, 130, YEL, 13); pop(a)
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
    Fn(lambda img, t, tl, x, y, sc, al, cam, c=c, ts=ts: blit(img, xform(caja(c, int(round(_n[c] * ease((t - ts) / .5)))), max(.05, back((t - ts) / .4))), x, y + 6 * math.sin(tl * 2 + x), al), ts, b, 236 + 362 * j, 385, z=6); pop(ts)
a = t0('e3') - .1; tq = w('e3', 'quién') - .3
@lru_cache(None)
def cta(): im = rgba(1180, 190); d = ImageDraw.Draw(im); d.rounded_rectangle((8, 14, 1172, 184), 34, fill=(0, 0, 0, 90)); d.rounded_rectangle((4, 4, 1166, 172), 34, fill=DARK + (245,), outline=WHITE, width=4); d.text((585, 62), '¿A QUIÉN SE PARECE TU BANDERA?', font=font(58), fill=WHITE, anchor='mm'); d.text((585, 128), 'Escríbelo en los comentarios', font=font(38), fill=YEL, anchor='mm'); return np.asarray(im)
O('img', a, b, 960, 665, spr=cta(), z=8, bob=6); pop(a, w('e3', 'Escríbelo'))
