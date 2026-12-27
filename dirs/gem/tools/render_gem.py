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
    for i in isos: DONE.setdefault(i, t)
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

# ------------------------------------------------------------------ tarjeta inferior (pareja actual)
CARDS = []         # (t0, t1, [(iso2, nombre)], signo, color, t_resultado, texto_resultado)
def card(a, b, its, tr=None, res=None, cat='c', sig='='): CARDS.append((a, b, its, sig, CATS[cat][1], tr or b + 9, res)); tr and pop(tr)
@lru_cache(64)
def card_spr(its, sig):
    n = len(its); fs = 40 if n <= 2 else 31 if n == 3 else 26
    while True:
        f = font(fs); ws = [f.getlength(nm.upper()) + 66 for _, nm in its]; tot = sum(ws) + (n - 1) * 52
        if tot < 860 or fs < 15: break
        fs -= 1
    im = rgba(tot + 64, 104); d = ImageDraw.Draw(im); d.rounded_rectangle((4, 12, im.width - 4, 102), 24, fill=(0, 0, 0, 90)); d.rounded_rectangle((2, 2, im.width - 6, 94), 24, fill=CREAM, outline=WHITE, width=4); x = 30
    for k, (i2, nm) in enumerate(its):
        im.alpha_composite(Image.fromarray(np.asarray(fl_native(i2, 54, 40, 2, 4))), (int(x), 27)); d.text((x + 64, 48), nm.upper(), font=f, fill=INK, anchor='lm'); x += ws[k]
        if k < n - 1: d.text((x + 24, 46), sig, font=fnt(sig, 40), fill=(150, 146, 134), anchor='mm'); x += 52
    return np.asarray(im)
def draw_card(img, t):
    for a, b, its, sig, col, tr, res in CARDS:
        if not a <= t < b + .3: continue
        s = card_spr(tuple(its), sig); q = max(.03, back((t - a) / .4)); ou = ease((t - b) / .28); rs = pill(res, 40, WHITE, col) if res else None
        off = (rs.shape[1] / 2 + 8) * ease((t - tr) / .3) if rs is not None else 0; y = 1004 + 130 * ou
        cx = max(1010 - off, 508 + s.shape[1] / 2); blit(img, xform(s, q), cx, y, 1 - ou)
        if rs is not None and t >= tr: blit(img, xform(rs, max(.05, back((t - tr) / .35)) * (1 + .02 * math.sin(t * 6))), cx + s.shape[1] / 2 + rs.shape[1] / 2 + 6, y - 2, 1 - ou)

# ------------------------------------------------------------------ piezas reutilizables
XL, XR, YC = 560, 1330, 455
def swatch(col, lab, a, b, x, y, R=78):
    fs = 30 if R > 60 else 26; tw = max(2 * R + 24, font(fs).getlength(lab) + 20); ox = tw / 2 - R - 8; im = rgba(tw, 2 * R + 70); d = ImageDraw.Draw(im); d.ellipse((ox + 10, 14, ox + 2 * R + 14, 2 * R + 18), fill=(0, 0, 0, 90)); d.ellipse((ox + 8, 6, ox + 2 * R + 8, 2 * R + 6), fill=tuple(int(v) for v in col), outline=WHITE, width=7)
    d.text((tw / 2, 2 * R + 40), lab, font=font(fs), fill=WHITE, anchor='mm', stroke_width=5, stroke_fill=(14, 18, 26)); pop(a); return O('img', a, b, x, y, spr=np.asarray(im), z=9, bob=8)
def pair(A, B, l, wa, wb, te, cat='c', x=(XL, XR), y=YC, wd=520, ka=None, kb=None, cam=True, both=None, minw=2200., tcomp=None):
    """A y B: la cámara vuela a cada país cuando la voz lo nombra; sus banderas salen a cada lado y luego se ven los dos a la vez"""
    ta, tb = w(l, *wa) - .12, w(l, *wb) - .12; tc = tcomp or w(l, *wb, end=True) + .15
    if cam:
        cam_to(ta - .75, V(A, 2.6, minw, up=-60), .95); cam_to(tb - .62, V(B, 2.6, minw, up=-60), .8); cam_to(tc, both or V([A, B], 1.5, 3600, up=90), 1.3)
    act(A, ta - .1, te); act(B, tb - .1, te); pop(ta, tb)
    fa = Fl(ka or ISO2[A], ta, te, x[0], y, wd, NAME[A].upper()); fb = Fl(kb or ISO2[B], tb, te, x[1], y, wd, NAME[B].upper()); return fa, fb, ta, tb, tc
def sweep(a, d, x, y, wd, h=None):
    """línea de escáner que compara dos banderas"""
    h = h or wd * .75
    def f(img, t, tl, X, Y, sc, al, cam):
        u = (tl / d); k = .5 - .5 * math.cos(u * 2 * math.pi); xx = int(x - wd / 2 + wd * k)
        lay = np.zeros((int(h) + 40, 90, 4), np.uint8); lay[..., :3] = (255, 240, 120); g = np.exp(-((np.arange(90) - 45) / 13.) ** 2) * 150; g[43:48] = 255; lay[..., 3] = g; blit(img, lay, xx, y)
    return Fn(f, a, a + d, z=9)
def check(a, b, x, y, ok=True, R=44):
    im = rgba(2 * R + 16, 2 * R + 16); d = ImageDraw.Draw(im); d.ellipse((4, 8, 2 * R + 6, 2 * R + 10), fill=(0, 0, 0, 90)); d.ellipse((4, 2, 2 * R + 4, 2 * R + 2), fill=GRN if ok else RED, outline=WHITE, width=6); c = R + 4
    if ok: d.line([(c - R * .42, c + 2), (c - R * .1, c + R * .35), (c + R * .48, c - R * .36)], fill=WHITE, width=12, joint='curve')
    else: d.line((c - R * .36, c - R * .36, c + R * .36, c + R * .36), fill=WHITE, width=12); d.line((c + R * .36, c - R * .36, c - R * .36, c + R * .36), fill=WHITE, width=12)
    pop(a); return O('img', a, b, x, y, spr=np.asarray(im), z=10, bob=2)
def nivel(l, n, cat, demo):
    """cartel de nivel con banderas que cruzan"""
    a, b = t0(l) - .25, t1(l) + .35; nm, col = {'c': 'LOS CLONES', 'e': 'BANDERAS ESPEJO', 'h': 'LAS HERMANAS', 'p': 'SIN PARENTESCO', 'u': 'LAS ÚNICAS'}[cat], CATS[cat][1]
    def band(img, t, tl, x, y, sc, al, cam):
        u = ease(tl / .4); y0, y1 = int(540 - 150 * u), int(540 + 150 * u); r = img[y0:y1]; k = int(225 * al); r[:] = ((r.astype(np.uint16) * (255 - k) + np.array(col, np.uint16) * k) >> 8).astype(np.uint8)
        for yy in (y0, y1 - 6): img[yy:yy + 6] = WHITE
    Fn(band, a, b, z=11); Tx(f'NIVEL {n}', a + .1, b, 960, 465, 64, YEL, 8, z=13, bob=0); Tx(nm, a + .22, b, 960, 565, 128, WHITE, 11, z=13, bob=3)
    for i, k in enumerate(demo):
        s = -1 if i % 2 else 1; Fl(k, a + .05 + .07 * i, b, (-150 if s > 0 else W + 150) + s * 0, 270 if s > 0 else 812, 200, None, z=12, rot=8 * s).mv(a, b - a + 1.2, x=(1500 + 230 * (i // 2)) if s > 0 else 420 - 230 * (i // 2))
    pop(a, a + .22)
    cam_to(a - .1, WORLD, 1.2, .012)

exec(open(P + 'tools/escenas.py').read())

# ------------------------------------------------------------------ cabecera y contadores
T_HUD = t0('s1') + .2; T_END = t0('e1') - .1
OBJ.sort(key=lambda o: o.z); build_cam()
CATN = {c: sorted(DONE[i] for i in DONE if TW[i][1] == c) for c in CATS}; ALLT = sorted(DONE.values())
assert len(DONE) == 197, sorted(set(NAME) - set(DONE))
import bisect
@lru_cache(4)
def head_bg():
    im = rgba(816, 80); d = ImageDraw.Draw(im); d.rounded_rectangle((6, 10, 812, 78), 20, fill=(0, 0, 0, 90)); d.rounded_rectangle((3, 3, 806, 70), 20, fill=DARK + (238,), outline=(255, 255, 255, 120), width=2)
    for x, k in ((22, 'ro'), (44, 'td')): im.alpha_composite(Image.fromarray(np.asarray(fl_native(k, 44, 32, 2, 3))), (x, 14 + (x > 30) * 6))
    d.text((112, 34), 'BANDERAS GEMELAS', font=font(30), fill=WHITE, anchor='lm'); return np.asarray(im)
def hud(img, t):
    a = ease((t - T_HUD) / .5) * (1 - ease((t - T_END) / .4))
    if a > .01:
        blit(img, head_bg(), 960, 58 - 110 * (1 - a), 1); n = bisect.bisect_right(ALLT, t); y = 50 - 110 * (1 - a)
        if a > .9: s = pill(f'{n}', 33, YEL, DARK, None, 0); blit(img, s, 1235, y, 1); blit(img, text('/ 197', 27, (180, 186, 196)), 1312, y + 1, 1); x1 = int(660 + 690 * n / 197); cv2.line(img, (660, 82), (1350, 82), (60, 68, 82), 6, cv2.LINE_AA); n and cv2.line(img, (660, 82), (x1, 82), YEL, 6, cv2.LINE_AA)
        for k, (c, (nm, col)) in enumerate(CATS.items()):
            ts = CATN[c]; m = bisect.bisect_right(ts, t); last = ts[m - 1] if m else -9; sc = 1 + .25 * math.exp(-max(0, t - last) * 6); blit(img, xform(cat_box(c, m), sc), 62 + 94 * k, 1004 + 150 * (1 - a), 1)
@lru_cache(512)
def cat_box(c, m):
    nm, col = CATS[c]; im = rgba(92, 106); d = ImageDraw.Draw(im); d.rounded_rectangle((4, 9, 90, 104), 16, fill=(0, 0, 0, 90)); d.rounded_rectangle((2, 2, 87, 97), 16, fill=CREAM, outline=col, width=5)
    d.text((44, 42), str(m), font=font(42), fill=INK, anchor='mm'); fs = 14
    while font(fs).getlength(nm) > 76: fs -= 1
    d.text((44, 80), nm, font=font(fs), fill=col, anchor='mm'); return np.asarray(im)

# ------------------------------------------------------------------ fotograma
def frame(t):
    cam = cam_at(t); img = map_frame(*cam)
    img = np.ascontiguousarray(img); live = {i for i, a, b, k in ACT if a <= t < b}
    gr = []
    for c, (nm, col) in CATS.items(): gr.append((col, .58, [i for i in DONE if TW[i][1] == c and DONE[i] <= t and i not in live]))
    fill_done(img, gr, cam)
    for f in UNDER: f(img, t, cam)
    seen = set()
    for iso, a, b, k in ACT:
        if a <= t < b + .3 and iso not in seen: seen.add(iso); active(img, iso, cam, min(ease((t - a) / .35), 1 - ease((t - b) / .28)), t, 0, k.get('label', True), k.get('key'), k.get('mood', 'ok'))
    for f in MID: f(img, t, cam)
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
