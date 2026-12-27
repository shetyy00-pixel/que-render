"""¿Qué Tiene? — «¿Qué PAÍS tiene tu bandera REPETIDA?» (banderas gemelas).
  python3 tools/render_gem.py video out/part.mp4 T0 T1
  python3 tools/render_gem.py still out/x.jpg T1 T2 ...   (hoja con esos instantes)"""
import sys; sys.path.insert(0, '/home/claude/gem/tools')
from motor import *
from gemelos import T as TW
import subprocess
FOCO.update(json.load(open(P + 'fotos/foco.json')) if os.path.exists(P + 'fotos/foco.json') else {})
POPS = []          # instantes con «pop» en la mezcla
ACT = []           # (iso, desde, hasta, opciones)
DONE = {}          # iso -> instante en que se cuenta
def act(iso, a, b, **k): ACT.append((iso, a, b, k))
def done(t, *isos):
    for i in isos: DONE[i] = min(t, DONE.get(i, 1e9))
def pop(*ts): POPS.extend(ts)

# ------------------------------------------------------------------ parecido (comparación píxel a píxel en CIELAB, tolerante con el tono)
@lru_cache(None)
def _lab(key, how=''):
    a = fl(key)
    if how == 'flip': a = a[:, ::-1]
    if how == 'rot180': a = a[::-1, ::-1]
    if how == 'rot90': a = np.rot90(a)
    a = cv2.resize(a, (64, 48), interpolation=cv2.INTER_AREA); return cv2.cvtColor(a.astype(np.float32) / 255, cv2.COLOR_RGB2LAB)
def pct(a, b, how=''):
    d = np.sqrt(((_lab(a, how) - _lab(b)) ** 2).sum(-1)); return int(round(100 * (1 - np.clip((d - 38) / 45, 0, 1).mean())))

# ------------------------------------------------------------------ tarjeta inferior izquierda (como la referencia)
CARDS = []
def card(a, b, its, tr=None, res=None, cat='c', sig='='): CARDS.append((a, b, its, sig, CATS[cat][1], tr or b + 9, res)); tr and pop(tr)
@lru_cache(64)
def card_spr(its, sig):
    n = len(its); fs = 44 if n <= 2 else 34 if n == 3 else 28
    while True:
        f = font(fs); ws = [f.getlength(nm.upper()) + 80 for _, nm in its]; tot = sum(ws) + (n - 1) * 50
        if tot < 900 or fs < 15: break
        fs -= 1
    im = rgba(tot + 56, 112); d = ImageDraw.Draw(im); d.rounded_rectangle((8, 14, im.width - 2, 108), 20, fill=(14, 22, 40, 110)); d.rounded_rectangle((3, 3, im.width - 8, 98), 20, fill=CREAM, outline=INK, width=5); x = 22
    for k, (i2, nm) in enumerate(its):
        im.alpha_composite(Image.fromarray(np.asarray(fl_native(i2, 62, 46, 3, 5))), (int(x), 25)); d.text((x + 78, 51), nm.upper(), font=f, fill=INK, anchor='lm'); x += ws[k]
        if k < n - 1: d.text((x + 23, 49), sig, font=fnt(sig, 40), fill=RED, anchor='mm'); x += 50
    return np.asarray(im)
def draw_card(img, t):
    for a, b, its, sig, col, tr, res in CARDS:
        if not a <= t < b + .24: continue
        s = card_spr(tuple(its), sig); q = back((t - a) / .4, 1.2); ou = ease((t - b) / .24); y = 1008 + 150 * ou; x = 34 + s.shape[1] / 2 - (s.shape[1] + 60) * (1 - q); blit(img, s, x, y)
        if res and t >= tr: rs = pill(res, 44, WHITE, col); blit3(img, rs, 34 + s.shape[1] + 16 + rs.shape[1] / 2, y - 3, max(.05, back((t - tr) / .35)) * (1 + .015 * math.sin(t * 5)), roll=2 + 12 * math.exp(-(t - tr) * 6) * math.cos((t - tr) * 9), al=1 - ou)

# ------------------------------------------------------------------ piezas reutilizables
XL, XR, YC = 560, 1330, 455
def swatch(col, lab, a, b, x, y, R=78):
    fs = 30 if R > 60 else 26; tw = max(2 * R + 24, font(fs).getlength(lab) + 20); ox = tw / 2 - R - 8; im = rgba(tw, 2 * R + 70); d = ImageDraw.Draw(im); d.ellipse((ox + 10, 14, ox + 2 * R + 14, 2 * R + 18), fill=(0, 0, 0, 90)); d.ellipse((ox + 8, 6, ox + 2 * R + 8, 2 * R + 6), fill=tuple(int(v) for v in col), outline=WHITE, width=7)
    d.text((tw / 2, 2 * R + 40), lab, font=font(fs), fill=WHITE, anchor='mm', stroke_width=5, stroke_fill=(14, 18, 26)); pop(a); return O('img', a, b, x, y, spr=np.asarray(im), z=9, bob=8)
def pair(A, B, l, wa, wb, te, cat='c', x=(XL, XR), y=YC, wd=520, ka=None, kb=None, cam=True, both=None, minw=2200., tcomp=None, cuts=True):
    """A y B: la cámara vuela a cada país cuando la voz lo nombra; la bandera sale volando de su país y el país se asoma a su lado"""
    ta, tb = w(l, *wa) - .12, w(l, *wb) - .12; tc = tcomp or w(l, *wb, end=True) + .1
    if cam: cam_to(ta - .42, V(A, 2.4, minw, up=-60), .8); cam_to(tb - .42, V(B, 2.4, minw, up=-60), .8); cam_to(tc, both or V([A, B], 1.5, 3600, up=90), 1.15)
    act(A, ta - .1, te); act(B, tb - .1, te); pop(ta, tb)
    fa = Fl(ka or ISO2[A], ta, te, x[0], y, wd, NAME[A].upper(), de=A); fb = Fl(kb or ISO2[B], tb, te, x[1], y, wd, NAME[B].upper(), de=B)
    global LASTC
    if cuts: LASTC = (Cut(A, ta + .12, te, x[0] - 345, y + 70, 260, de=A, moods=((tb, 'shock'), (tb + 1.5, 'ok'))), Cut(B, tb + .12, te, x[1] + 345, y + 70, 260, de=B, moods=((tb, 'shock'), (tb + 1.5, 'ok'))))
    return fa, fb, ta, tb, tc
def sweep(a, d, x, y, wd, h=None):
    """línea de escáner que compara dos banderas"""
    h = h or wd * .75
    def f(img, t, tl, X, Y, sc, al, cam):
        u = (tl / d); k = .5 - .5 * math.cos(u * 2 * math.pi); xx = int(x - wd / 2 + wd * k)
        lay = np.zeros((int(h) + 40, 90, 4), np.uint8); lay[..., :3] = (255, 240, 120); g = np.exp(-((np.arange(90) - 45) / 13.) ** 2) * 150; g[43:48] = 255; lay[..., 3] = g; blit(img, lay, xx, y)
    return Fn(f, a, a + d, z=9)
def check(a, b, x, y, ok=True, R=44):
    im = rgba(2 * R + 16, 2 * R + 16); d = ImageDraw.Draw(im); d.ellipse((4, 8, 2 * R + 6, 2 * R + 10), fill=(0, 0, 0, 90)); d.ellipse((4, 2, 2 * R + 4, 2 * R + 2), fill=GRN if ok else RED, outline=INK, width=6); c = R + 4
    if ok: d.line([(c - R * .42, c + 2), (c - R * .1, c + R * .35), (c + R * .48, c - R * .36)], fill=WHITE, width=12, joint='curve')
    else: d.line((c - R * .36, c - R * .36, c + R * .36, c + R * .36), fill=WHITE, width=12); d.line((c + R * .36, c - R * .36, c - R * .36, c + R * .36), fill=WHITE, width=12)
    pop(a); return O('img', a, b, x, y, spr=np.asarray(im), z=10, bob=2)
# ------------------------------------------------------------------ espacio: globo 3D con banderas en órbita; entra y sale con zoom continuo desde el mapa
ESP = []
def espacio(a, b, dest, col, demo, cy=640, R=390, ox=700, dim=0):
    """de a a b. dest = encuadre del mapa al salir (None: sale hacia el siguiente espacio); el corte de cámara queda escondido detrás del globo"""
    ESP.append(dict(a=a, b=b, dest=dest, col=col, demo=demo, cy=cy, R=R, ox=ox, dim=dim))
    if dest: tm = (a + b) / 2; SEG.append([tm, .4, dest, .014]); CORTES.append(tm)
def _geo(cam): lo, la = ee.from_px(np.float64(cam[0]), np.float64(cam[1])); return float(lo), float(la), ee.W / (2 * math.pi) * W / cam[2]
def espacio_at(t):
    for e in ESP:
        if e['a'] <= t < e['b']: return e
def draw_espacio(img, e, t):
    a, b = e['a'], e['b']; tl = t - a; ti, to = .55, .6 if e['dest'] else .01; ui = ease(tl / ti); uo = ease((t - (b - to)) / to); lo0, la0, R0 = _geo(cam_at(a - 1 / 60)) if a > .1 else (-80., 5., 900.); lo1, la1, R1 = _geo(cam_at(b)) if e['dest'] else (lo0 - 250, 8, 400)
    dl = (lo1 - lo0) % 360 - 360; dl = dl - 360 if dl > -200 else dl; u = (t - a) / (b - a); u = u + (ease(u) - u) * .75; lo = lo0 + dl * u; la = la0 + (la1 - la0) * u + 14 * math.sin(math.pi * u) * (0 if e['dest'] is None else 1); R = math.exp(math.log(R0) + (math.log(e['R']) - math.log(R0)) * ui); R = math.exp(math.log(R) + (math.log(R1) - math.log(R)) * uo); cy = 540 + (e['cy'] - 540) * ui * (1 - uo)
    al = min(1, tl / .16) * (1 - ease((t - (b - .2)) / .2) if e['dest'] else 1); k = ui * (1 - uo); lay = img if al >= .996 else np.empty_like(img); sunburst(lay, e['col'], t); g = _halo_g(); blit3(lay, g, 960, cy, R * 2.9 / g.shape[1], al=k)
    D_ = []; n = len(e['demo'])
    for i, f in enumerate(e['demo']):
        q = 2 * math.pi * i / n + tl * .95; z = math.sin(q); s_ = (.74 + .26 * z) * (.62 + .38 * k); D_.append((z, f, 960 + e['ox'] * math.cos(q) * (1 + 1.2 * (1 - k)), cy + 40 + 115 * z - 90 * math.cos(q) * .35, s_, -38 * math.cos(q), i))
    D_.sort()
    def ban(d): z, f, x, y, s_, yw, i = d; sp = fl_native(f, 230, 172, 6, 6); blit3(lay, shadow_of(sp.shape[1], sp.shape[0]), x + 8, y + 14, s_, yw, 0, 0, k * .7); slab(lay, sp, x, y, s_, yw, 5, 5 * math.sin(t * 1.4 + i), min(1, k * 1.3), 14)
    [ban(d) for d in D_ if d[0] < 0]; globo(lay, 960, cy, R, lo, la)
    if k > .5: paint_face(lay, 960, cy + R * .02, R * .115, t, 0, 3.3, 'ok', None, al=min(1, (k - .5) * 4)) if e.get('cara', 1) else None
    [ban(d) for d in D_ if d[0] >= 0]
    if lay is not img: cv2.addWeighted(lay, al, img, 1 - al, 0, dst=img)
@lru_cache(1)
def _halo_g(): n = 600; m = np.zeros((n, n, 4), np.uint8); m[..., :3] = (214, 240, 255); g = np.hypot(*np.mgrid[-n / 2:n / 2, -n / 2:n / 2]) / (n / 2); m[..., 3] = (np.clip((1 - g) / .32, 0, 1) ** 1.6 * 165).astype(np.uint8); return m
NIV = []; NOMN = {'p': 'SE PARECEN', 'h': 'LAS HERMANAS', 'e': 'BANDERAS ESPEJO', 'c': 'LOS CLONES', 'u': 'SIN GEMELO'}
def nivel(l, n, cat, demo, dest):
    a, b = t0(l) - .22, t1(l) + .3; col = CATS[cat][1]; espacio(a, b, dest, col, demo); NIV.append((b - .3, n, cat)); Tx(f'NIVEL {n}', a + .16, b - .42, 960, 118, 150, YEL, 15, z=13, bob=2, ti=-2, sc=1.); Tx(NOMN[cat], a + .36, b - .42, 960, 262, 104, WHITE, 12, z=13, bob=3, ti=-2); pop(a + .16, a + .36)
ISOS = list(NAME)
def lluvia(a, b, dens=46, vel=230, z=3, wd=150):
    """banderas que caen dando vueltas en 3D"""
    rng = np.random.default_rng(7); it = [(ISO2[i], rng.uniform(0, 1), rng.uniform(.75, 1.25), rng.uniform(0, 6)) for i in rng.permutation(ISOS)[:dens]]
    def f(img, t, tl, x, y, sc, al, cam):
        for j, (k, u, v, ph) in enumerate(it):
            if k == 'np': continue
            yy = ((j * 97) % 1500 + tl * vel * v) % 1500 - 200; xx = 60 + (j * 211 % 1800) + 24 * math.sin(tl * 1.4 + ph); sp = fl_native(k, wd, int(wd * .75), 4, 5); yw = math.degrees(tl * 1.6 * v + ph) % 180 - 90; slab(img, sp, xx, yy, .7 + .5 * u, yw * .8, 22 * math.sin(tl * 1.3 + ph), 14 * math.sin(tl + ph), al * min(1, tl * 4), 10)
    return Fn(f, a, b, z=z)

exec(open(P + 'tools/escenas.py').read())

# ------------------------------------------------------------------ marcadores (estilo de la referencia)
T_END = t0('e1') - .1; OBJ.sort(key=lambda o: o.z); build_cam(); NIV.sort()
CATN = {c: sorted(DONE[i] for i in DONE if TW[i][1] == c) for c in CATS}; ALLT = sorted(DONE.values())
assert len(DONE) == 197, sorted(set(NAME) - set(DONE))
import bisect
@lru_cache(8)
def hud_nivel(n, cat):
    f = font(38); a, b_ = f'NIVEL {n}', NOMN[cat]; wa, wb = f.getlength(a) + 40, f.getlength(b_) + 40; im = rgba(wa + wb + 14, 84); d = ImageDraw.Draw(im); d.rounded_rectangle((8, 12, wa + wb + 10, 80), 14, fill=(14, 22, 40, 110)); d.rounded_rectangle((3, 3, wa + wb + 4, 70), 14, fill=WHITE, outline=INK, width=5); d.rounded_rectangle((3, 3, wa + 4, 70), 14, fill=CATS[cat][1], outline=INK, width=5); d.rectangle((wa - 14, 8, wa + 2, 65), fill=CATS[cat][1]); d.line((wa + 3, 5, wa + 3, 68), fill=INK, width=5); d.text((wa / 2 + 3, 36), a, font=f, fill=WHITE, anchor='mm'); d.text((wa + wb / 2 + 4, 36), b_, font=f, fill=INK, anchor='mm'); return np.asarray(im)
@lru_cache(256)
def hud_cont(n, x1):
    im = rgba(392, 140); d = ImageDraw.Draw(im); d.rounded_rectangle((8, 14, 388, 136), 18, fill=(14, 22, 40, 110)); d.rounded_rectangle((3, 3, 382, 126), 18, fill=WHITE, outline=INK, width=5); im.alpha_composite(Image.fromarray(np.asarray(fl_native('ro', 46, 34, 3, 3))), (22, 14)); im.alpha_composite(Image.fromarray(np.asarray(fl_native('td', 46, 34, 3, 3))), (46, 26)); d.text((112, 40), 'GEMELAS', font=font(34), fill=INK, anchor='lm'); d.text((364, 40), str(n), font=font(54), fill=GRN, anchor='rm')
    d.rounded_rectangle((20, 78, 364, 110), 9, fill=(222, 229, 238), outline=INK, width=4); x1 > 14 and d.rounded_rectangle((20, 78, 20 + x1, 110), 9, fill=(74, 200, 92), outline=INK, width=4); d.text((192, 93), f'{n} de 197', font=font(24), fill=INK, anchor='mm'); return np.asarray(im)
CUTS = {}
for o_ in OBJ:
    if o_.kind == 'cut': CUTS.setdefault(o_.p['iso'], []).append(o_)
SIG = []
for i_, a_, b_, k_ in sorted(ACT, key=lambda q: q[1]):
    if i_ not in [s[0] for s in SIG]: SIG.append((i_, a_))
@lru_cache(64)
def hud_sig(ks):
    im = rgba(176 + 78 * len(ks), 82); d = ImageDraw.Draw(im); d.rounded_rectangle((8, 12, im.width - 3, 78), 14, fill=(14, 22, 40, 110)); d.rounded_rectangle((3, 3, im.width - 9, 70), 14, fill=WHITE, outline=INK, width=5); d.text((22, 37), 'SIGUEN', font=font(32), fill=(110, 120, 138), anchor='lm')
    for j, k in enumerate(ks): im.alpha_composite(Image.fromarray(np.asarray(fl_native(k, 58, 40, 3, 4))), (148 + 78 * j, 14))
    return np.asarray(im)
def hud(img, t):
    if not NIV or t < NIV[0][0] or t > T_END + .4 or (espacio_at(t) and t > t0('z0') - 1): return
    a = out3((t - NIV[0][0]) / .5) * (1 - ease((t - T_END) / .4)); n = bisect.bisect_right(ALLT, t); last = ALLT[n - 1] if n else -9; s = hud_cont(n, int(344 * n / 197)); blit3(img, s, 1700, 92 - 180 * (1 - a), 1 + .07 * math.exp(-max(0, t - last) * 7))
    k = bisect.bisect_right([q[0] for q in NIV], t) - 1; tn, nn, cat = NIV[k]; nx = NIV[k + 1][0] if k + 1 < len(NIV) else t0('z0'); u = back((t - tn) / .45, 1.1) * (1 - ease((t - nx + .55) / .3)); s = hud_nivel(nn, cat); t < t0('z0') and u > .01 and blit(img, s, 26 + s.shape[1] / 2 - (s.shape[1] + 60) * (1 - u), 62)
    if t < t0('s5') - .5:
        ks = [i for i, q in SIG if q > t + .05 and i != 'USA'][:4]
        ancho = max([34 + card_spr(tuple(c[2]), c[3]).shape[1] + (pill(c[6], 44, WHITE, c[4]).shape[1] + 24 if c[6] and t >= c[5] - .05 else 0) for c in CARDS if c[0] - .05 <= t < c[1] + .24], default=0)
        if ks and not espacio_at(t) and ancho < 1880 - (176 + 78 * len(ks)): s = hud_sig(tuple('pr' if q == 'PRI' else ISO2[q] for q in ks)); blit(img, s, 1896 - s.shape[1] / 2, 1018 + 140 * (1 - a))

# ------------------------------------------------------------------ fotograma
CLARO = {c: tuple(int(v * .82 + 255 * .18) for v in col) for c, (nm, col) in CATS.items()}
def frame(t):
    cam = cam_at(t); e = espacio_at(t); tapado = e and t > e['a'] + .17 and (not e['dest'] or t < e['b'] - .21); set_hom(cam)
    if tapado: img = np.empty((H, W, 3), np.uint8)
    else:
        g = ground(cam, CW, CH, t); live = [(i, a, b, k) for i, a, b, k in ACT if a <= t < b + .24]; vivo = {q[0] for q in live}
        fill_done(g, [(CLARO[c], .9, [i for i in DONE if TW[i][1] == c and DONE[i] <= t and i not in vivo]) for c in CATS], cam)
        for f in UNDER: f(g, t, cam)
        seen = {}; hueco = []
        for iso, a, b, k in live:
            al = min(ease((t - a) / .4), 1 - ease((t - b) / .24)); seen[iso] = max(seen.get(iso, (0,))[0], al), k
        for iso in list(seen):   # su recorte ha saltado del mapa: queda el hueco de color
            k_ = max([ease((t - o.a) / .45) * (1 - ease((t - o.b) / .24)) for o in CUTS.get(iso, ()) if o.a <= t < o.b + .24], default=0)
            if k_ > 0: seen[iso] = (seen[iso][0] * (1 - k_), seen[iso][1]); hueco.append((iso, k_))
        for iso, k_ in hueco: fill_done(g, [(CLARO[TW[iso][1] if iso in TW else 'e'], .95 * k_, [iso])], cam)
        # si un país sigue activo en el plano siguiente no se baja y vuelve a subir
        for iso in seen:
            if sum(q[0] == iso for q in live) > 1 and iso not in [h_[0] for h_ in hueco]: seen[iso] = (1., seen[iso][1])
        for iso, (al, k) in sorted(seen.items(), key=lambda q: G[q[0]]['mbox'][3]): active(g, iso, cam, al, t, k.get('key'))
        img = barrido(project(g), t); SUELO[0] = img.copy() if any(o.kind == 'fn' and o.a - .1 <= t < o.b + .3 and o.p['f'].__name__ == 'corte' for o in OBJ) else None
        if not e:
            conn = {o.p['key'] for o in OBJ if o.kind == 'flag' and o.p.get('name') and o.a <= t < o.b}
            for iso, (al, k) in seen.items(): active_face(img, iso, cam, al, t, 0, k.get('label', True) and (k.get('key') or ISO2[iso]) not in conn, k.get('key'), k.get('mood', 'ok'))
        for f in MID: f(img, t, cam)
    if e: draw_espacio(img, e, t)
    hud(img, t); draw_card(img, t)
    for o in OBJ: o.draw(img, t, cam)
    return img

if __name__ == '__main__':
    if sys.argv[1] == 'still':
        ts = [float(x) for x in sys.argv[3:]]; nc = 4 if len(ts) > 2 else len(ts); fr = []
        for t in ts: f = frame(t).copy(); cv2.putText(f, f'{t:.2f}', (20, 180), cv2.FONT_HERSHEY_SIMPLEX, 2, (255, 255, 0), 5); fr.append(f if len(ts) <= 2 else cv2.resize(f, (480, 270), interpolation=cv2.INTER_AREA))
        while len(fr) % nc: fr.append(np.zeros_like(fr[0]))
        cv2.imwrite(sys.argv[2], cv2.cvtColor(np.vstack([np.hstack(fr[i:i + nc]) for i in range(0, len(fr), nc)]), cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 88])
    else:
        a = float(sys.argv[3]) if len(sys.argv) > 3 else 0; b = float(sys.argv[4]) if len(sys.argv) > 4 else TOTAL; cv2.setNumThreads(2)
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '60', '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '10', '-pix_fmt', 'yuv420p', sys.argv[2]], stdin=subprocess.PIPE)
        for i in range(int(a * 60), int(b * 60)): p.stdin.write(frame(i / 60).tobytes())
        p.stdin.close(); sys.exit(p.wait())
