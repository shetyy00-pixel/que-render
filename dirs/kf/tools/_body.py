
# ------------------------------------------------------------------ países redimensionados
ANCH = {}
def anchor(iso):
    if iso not in ANCH:
        b = mbox(iso); lx, ly = G[iso]['label']
        ANCH[iso] = (0.5 * lx + 0.25 * (b[0] + b[2]), 0.5 * ly + 0.25 * (b[1] + b[3]))
    return ANCH[iso]
def poly_scaled(iso, cam, Ls):
    cx, cy, w = cam; s = w / W
    tol = 0.5
    for t_ in (1, 2, 4, 8, 16, 32):
        if t_ <= 0.7 * s / max(Ls, 0.05): tol = t_
    ax, ay = anchor(iso); x0, y0 = cx - W / 2 * s, cy - H / 2 * s
    out = []
    for rings in G[iso]['simp'][tol]:
        out.append([((((r - (ax, ay)) * Ls + (ax, ay)) - (x0, y0)) / s * 8).round().astype(np.int32) for r in rings])
    return out
def sbox(iso, cam, Ls):
    b = mbox(iso); ax, ay = anchor(iso)
    bb = ((b[0] - ax) * Ls + ax, (b[1] - ay) * Ls + ay, (b[2] - ax) * Ls + ax, (b[3] - ay) * Ls + ay)
    return (to_scr(bb[0], bb[1], cam) + to_scr(bb[2], bb[3], cam))
def visible_scaled(iso, cam, Ls, pad=60):
    x0, y0, x1, y1 = sbox(iso, cam, max(Ls, 0.01)); b = G[iso]['bbox']; m = mbox(iso)
    # la caja grande (bbox) puede ser mayor que mbox: usamos bbox escalada para no recortar islas
    ax, ay = anchor(iso); s = cam[2] / W
    X0, Y0 = to_scr((b[0] - ax) * Ls + ax, (b[1] - ay) * Ls + ay, cam); X1, Y1 = to_scr((b[2] - ax) * Ls + ax, (b[3] - ay) * Ls + ay, cam)
    return not (X1 < -pad or X0 > W + pad or Y1 < -pad or Y0 > H + pad), (X0, Y0, X1, Y1)
def draw_scaled(img, iso, cam, Ls, alpha=1.0, outline=True, dark=False, shade=False):
    if Ls <= 0.004 or alpha <= 0.01: return
    vis, bb = visible_scaled(iso, cam, Ls)
    if not vis: return
    X0, Y0, X1, Y1 = bb
    if max(X1 - X0, Y1 - Y0) < 1.5: return
    rx0, ry0 = max(0, int(X0) - 4), max(0, int(Y0) - 4); rx1, ry1 = min(W, int(X1) + 5), min(H, int(Y1) + 5)
    if rx1 - rx0 < 2 or ry1 - ry0 < 2: return
    P_ = poly_scaled(iso, cam, Ls); flat = [r - np.array([rx0 * 8, ry0 * 8], np.int32) for p in P_ for r in p]
    rw, rh = rx1 - rx0, ry1 - ry0
    m = np.zeros((rh, rw), np.uint8); cv2.fillPoly(m, flat, 255, lineType=cv2.LINE_AA, shift=3)
    # bandera estirada a su caja (distorsión máx. 2,6)
    sx0, sy0, sx1, sy1 = sbox(iso, cam, Ls)
    fl = flag(G[iso]['iso2'] if iso in G else 'va'); fh, fw = fl.shape[:2]
    bw_, bh_ = max(1.0, (sx1 - sx0) * 1.04), max(1.0, (sy1 - sy0) * 1.04)
    kx, ky = bw_ / fw, bh_ / fh; ky = min(max(ky, kx / 2.6), kx * 2.6)
    ccx, ccy = (sx0 + sx1) / 2, (sy0 + sy1) / 2
    A = np.array([[kx, 0, ccx - fw / 2 * kx - rx0], [0, ky, ccy - fh / 2 * ky - ry0]])
    f = cv2.warpAffine(fl, A, (rw, rh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
    roi = img[ry0:ry1, rx0:rx1]
    if shade:
        lum = cv2.cvtColor(np.clip(roi, 0, 255).astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32)
        hp = lum - cv2.GaussianBlur(lum, (0, 0), 5)
        f = np.clip(f * np.clip(0.86 + 0.25 * lum / 255 + hp / 80, 0.6, 1.25)[..., None], 0, 255)
    a = m.astype(np.float32)[..., None] / 255 * alpha
    # sombra suave
    sh = cv2.GaussianBlur(m, (0, 0), 4).astype(np.float32)[..., None] / 255 * 0.35 * alpha
    roi[:] = roi * (1 - sh * (1 - a))
    roi[:] = roi * (1 - a) + f * a
    if outline:
        lay = np.zeros((rh, rw), np.uint8); cv2.polylines(lay, flat, True, 255, 2 if not dark else 5, lineType=cv2.LINE_AA, shift=3)
        if dark:
            a2 = lay.astype(np.float32)[..., None] / 255 * 0.55 * alpha; roi[:] = roi * (1 - a2) + np.array((15, 18, 24), np.float32) * a2
            lay = np.zeros((rh, rw), np.uint8); cv2.polylines(lay, flat, True, 255, 2, lineType=cv2.LINE_AA, shift=3)
        a2 = lay.astype(np.float32)[..., None] / 255 * 0.9 * alpha; roi[:] = roi * (1 - a2) + 255 * a2
def scale_at(c, t):
    """factor lineal de dibujo del país en el instante t."""
    if t < c['tsize']: return 1.0
    u = (t - c['tsize']) / (0.85 if c['L'] >= 1 else 0.6)
    if c['L'] == 0: return max(0.0, 1 - ease(u) * 1.0) if u < 1 else 0.0
    if c['L'] >= 1: return 1 + (c['L'] - 1) * back(u)
    return 1 + (c['L'] - 1) * ease(u)
def fac_label(f):
    if f <= 0: return '×0'
    return '×' + (f"{f:.2f}" if f < 0.1 else f"{f:.1f}" if f < 10 else f"{f:.0f}").replace('.', ',')
@lru_cache(512)
def fac_badge(label, cat, R):
    col = CAT[cat][1]; S3 = 3; f = font(int(R * S3)); tw = f.getlength(label)
    w_ = int(tw + R * S3 * 0.9); h_ = int(R * S3 * 1.45)
    im = Image.new('RGBA', (w_ + 20, h_ + 20 + int(R * S3 * 0.9)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    txt(d, (10 + w_ / 2, 10 + h_ / 2), label, f, (255, 255, 255), 'mm', int(R * 0.5), (14, 18, 26))
    lab = CAT[cat][0]; f2 = font(int(R * S3 * 0.42)); lw = f2.getlength(lab) + R * S3 * 0.6
    x0 = 10 + w_ / 2 - lw / 2; y0 = 10 + h_ - 4
    d.rounded_rectangle((x0, y0, x0 + lw, y0 + R * S3 * 0.62), int(R), fill=col + (255,), outline=(255, 255, 255, 255), width=S3 * 2)
    txt(d, (x0 + lw / 2, y0 + R * S3 * 0.31), lab, f2, (255, 255, 255), 'mm')
    return im.resize((im.width // S3, im.height // S3), Image.LANCZOS)
@lru_cache(None)
def gone_x(R):
    S3 = 3; r = R * S3; im = Image.new('RGBA', (2 * r + 8, 2 * r + 8), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse((4, 4, 4 + 2 * r, 4 + 2 * r), fill=CAT[2][1] + (255,), outline=(255, 255, 255, 255), width=S3 * 2)
    q = r * 0.45; c_ = 4 + r
    d.line((c_ - q, c_ - q, c_ + q, c_ + q), fill=(255, 255, 255, 255), width=int(r * 0.28)); d.line((c_ - q, c_ + q, c_ + q, c_ - q), fill=(255, 255, 255, 255), width=int(r * 0.28))
    return im.resize((im.width // S3, im.height // S3), Image.LANCZOS)

# ------------------------------------------------------------------ cámara
def view_box(isos, k=1.35, up=0.0, minw=900.0, extra=(), Ls=None):
    bs = []
    for i in isos:
        b = mbox(i)
        if Ls and i in Ls:
            ax, ay = anchor(i); l_ = Ls[i]; b = np.array([(b[0] - ax) * l_ + ax, (b[1] - ay) * l_ + ay, (b[2] - ax) * l_ + ax, (b[3] - ay) * l_ + ay])
        bs.append(b)
    for lon, lat in extra:
        x, y = ee.to_px(lon, lat); bs.append(np.array([x, y, x, y]))
    bs = np.array(bs); b = (bs[:, 0].min(), bs[:, 1].min(), bs[:, 2].max(), bs[:, 3].max())
    bw, bh = b[2] - b[0], b[3] - b[1]
    w = max(bw * k, bh * k * 16 / 9, minw); s = w / W
    return ((b[0] + b[2]) / 2 + 60 * s, (b[1] + b[3]) / 2 + up * s, w)
def view_pt(lon, lat, w, dx=0, dy=60):
    x, y = ee.to_px(lon, lat); s = w / W; return (float(x) + dx * s, float(y) + dy * s, w)
GIANT = ('RUS', 'CHN', 'USA', 'CAN', 'BRA', 'KAZ', 'IND', 'AUS')
def view_country(c, grown=False):
    iso = c['iso']; Lg = max(1.0, c['L']) if grown else 1.0
    v = view_box([iso], 1.5 if iso not in GIANT else 1.25, up=70, minw=760.0 if not grown else 900.0, Ls={iso: Lg})
    return v
CAMS = {
    'USA': [('t0', lambda c: view_box(['USA'], 1.35, up=60))],
    'RUS': [('t0', lambda c: view_box(['RUS'], 1.15, up=60))],
    'CHN': [('t0', lambda c: view_box(['CHN'], 1.5, up=60))],
}
SEG = [(0.0, None, (10550.0, 4380.0, 15800.0), 0.0015)]
SEG.append((T_CHN - 0.6, 1.0, view_box(['CHN', 'RUS'], 1.3, up=-20), 0.004))
SEG.append((T_DIM - 0.4, 1.3, view_pt(103.8, 1.35, 2600, 0, 40), 0.006))
SEG.append((T_PP - 0.5, 1.2, (10450.0, 4500.0, 15400.0), 0.004))
SP_CAM = {'rus': lambda: view_box(['RUS'], 1.1, up=-120), 'chn': lambda: view_box(['CHN'], 1.0, up=-140, Ls={'CHN': 2.45}),
          'jpn': lambda: view_box(['JPN'], 1.4, up=-150, Ls={'JPN': 2.0}), 'sgp': lambda: view_pt(103.8, 1.35, 1400, 0, -60),
          'usa': lambda: view_box(['USA'], 1.2, up=-100, Ls={'USA': 1.22}), 'zaf': lambda: view_box(['ZAF', 'EGY', 'MAR', 'SOM'], 1.0, up=-40, minw=2000),
          'rank': lambda: (10900.0, 4560.0, 17200.0)}
for x in ITEMS:
    if x['kind_'] == 'c':
        c = x; st = c['t0'] - (1.25 if c['newreg'] else 0.75); du = 1.6 if c['newreg'] else 1.05
        SEG.append((st, du, (CAMS[c['iso']][0][1](c) if c['iso'] in CAMS else view_country(c)), 0.012))
        if c['L'] > 1.25 and c['iso'] != 'SGP':
            SEG.append((c['tsize'] - 0.2, 1.1, view_country(c, grown=True), 0.004))
    elif x['kind_'] == 'b':
        isos = [m['iso'] for m in x['members']]
        n = len(isos); cols = n if n <= 5 else (n + 1) // 2; rows = (n + cols - 1) // cols
        top = 1050 - rows * 176 - 16; avail = top - 110
        bs = np.array([mbox(i) for i in isos]); b = (bs[:, 0].min(), bs[:, 1].min(), bs[:, 2].max(), bs[:, 3].max())
        w = max((b[2] - b[0]) * W / 1450, (b[3] - b[1]) * W / (avail * 0.85), 900.0); s_ = w / W
        cyc = (b[1] + b[3]) / 2 - ((110 + top) / 2 - H / 2) * s_
        SEG.append((x['t0'] - 0.6, 1.25, ((b[0] + b[2]) / 2 - 60 * s_, cyc, w), 0.003))
    elif x['kind_'] == 'g':
        isos = [i for i in x['isos'] if i not in ('KIR', 'TUV', 'FJI', 'WSM', 'TON', 'MDV', 'SYC', 'MUS', 'COM', 'CPV', 'STP', 'BHR', 'PLW', 'MHL', 'FSM', 'NRU')] or x['isos']
        SEG.append((x['t0'] - 0.6, 1.3, view_box(isos, 1.35, up=-60, minw=1500.0 if x['id'] != 'g_OCE' else 3800.0), 0.004))
    elif x['kind_'] == 's':
        SEG.append((x['t0'] - 0.5, 1.4, SP_CAM[x['type']](), 0.003))
T_END = next(sp for sp in SPS if sp['type'] == 'rank')['t0'] - 0.3
SEG.sort(key=lambda x: x[0])
def cam_at(t):
    st = None
    for k, (t0, dur, tgt, push) in enumerate(SEG):
        if t < t0: break
        if k == 0: st = (tgt[0], tgt[1], tgt[2] * (1 - push * t)); continue
        prev = cam_eval_hold(k - 1, t0)
        u = (t - t0) / dur
        if u >= 1: st = (tgt[0], tgt[1], tgt[2] * (1 - push * min(t - t0 - dur, 25)))
        else:
            e = ease(u); d = math.hypot(tgt[0] - prev[0], tgt[1] - prev[1])
            bump = 0.55 * math.log1p(d / (0.5 * (tgt[2] + prev[2])))
            lw = math.log(prev[2]) + (math.log(tgt[2]) - math.log(prev[2])) * e + bump * math.sin(math.pi * e)
            st = (prev[0] + (tgt[0] - prev[0]) * e, prev[1] + (tgt[1] - prev[1]) * e, math.exp(lw))
    return st
@lru_cache(4096)
def _hold(k, tq):
    t0, dur, tgt, push = SEG[k]
    if k == 0: return (tgt[0], tgt[1], tgt[2] * (1 - push * tq))
    if tq >= t0 + dur: return (tgt[0], tgt[1], tgt[2] * (1 - push * min(tq - t0 - dur, 25)))
    return cam_at(tq - 1e-6)
def cam_eval_hold(k, t): return _hold(k, t)

def pt_scr(lon, lat, cam):
    x, y = ee.to_px(lon, lat); return to_scr(float(x), float(y), cam)
DARK = (17, 22, 30); CREAM = (255, 248, 230); INK = (28, 30, 36); YEL = (255, 206, 40)
@lru_cache(2048)
def num_badge(n, R, col=KRED):
    R = max(6, int(R)); S3 = 3; r = R * S3
    im = Image.new('RGBA', (2 * r + 10 * S3, 2 * r + 12 * S3), (0, 0, 0, 0)); d = ImageDraw.Draw(im); o = 5 * S3
    d.ellipse((o + 2 * S3, o + 4 * S3, o + 2 * r + 2 * S3, o + 2 * r + 4 * S3), fill=(0, 0, 0, 80))
    d.ellipse((o, o, o + 2 * r, o + 2 * r), fill=(255, 255, 255, 255), outline=col + (255,), width=max(2, int(r * 0.16)))
    s = f"{n:,}".replace(',', '.')
    fs = int(r * (1.15 if n < 10 else 0.95 if n < 100 else 0.72 if n < 1000 else 0.5))
    txt(d, (o + r, o + r + S3), s, font(fs), tuple(int(v * 0.85) for v in col), 'mm')
    return im.resize((im.width // S3, im.height // S3), Image.LANCZOS)
def bucket(d, x, y, sc=1.0):
    """cubo de pollo sencillo (rayas rojas y blancas)."""
    w0, w1, h = 16 * sc, 11 * sc, 26 * sc
    pts = [(x - w0, y - h / 2), (x + w0, y - h / 2), (x + w1, y + h / 2), (x - w1, y + h / 2)]
    d.polygon(pts, fill=(255, 255, 255, 255))
    for k in range(-2, 3, 2):
        xa = x + k * w0 / 3.2; xb = x + k * w1 / 3.2; ww = 3.2 * sc
        d.polygon([(xa - ww, y - h / 2), (xa + ww, y - h / 2), (xb + ww * 0.7, y + h / 2), (xb - ww * 0.7, y + h / 2)], fill=KRED + (255,))
    d.ellipse((x - w0 + 2, y - h / 2 - 9 * sc, x - 2 * sc, y - h / 2 + 3 * sc), fill=(214, 150, 70, 255)); d.ellipse((x - 4 * sc, y - h / 2 - 11 * sc, x + w0 - 2, y - h / 2 + 2 * sc), fill=(196, 128, 52, 255))

def cur_item(t):
    c = None
    for x in ITEMS:
        if t >= x['t0'] - 0.12: c = x
    return c
def hud(t, base, cam):
    a_h = ease((t - T_START + 0.45) / 0.45) * (1 - ease((t - T_END) / 0.5))
    if a_h <= 0.01: return
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
    done = sum(1 for c in CT if t >= c['tsize'])
    shadow_box(lay, (560, 22, 1360, 86), 16, DARK, 235, (255, 255, 255, 50), 2)
    bucket(dl, 614, 52, 0.95)
    txt(dl, (650, 50), 'EL MUNDO SEGÚN SUS KFC', font(28), (255, 255, 255), 'lm')
    txt(dl, (1342, 50), f'/ {NCO}', font(21, 'SemiBold'), (200, 205, 215), 'rm')
    txt(dl, (1284, 50), str(done), font(31), YEL, 'rm')
    dl.rounded_rectangle((650, 72, 1342, 77), 3, fill=(255, 255, 255, 40))
    dl.rounded_rectangle((650, 72, 650 + max(6, 692 * done / NCO), 77), 3, fill=YEL + (255,))
    main, dm = lay, dl
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
    a_sp = 0.0
    for x in (at(SPS, t), at(GR, t), at(BU, t)):
        if x: a_sp = max(a_sp, ease((t - x['t0'] + 0.3) / 0.35) * (1 - ease((t - x['t1']) / 0.35)))
    seq = [x for x in ITEMS if x['kind_'] in ('c', 'b', 'g')]
    k0 = 0
    for k, x in enumerate(seq):
        if t >= x['t0'] - 0.12: k0 = k
    sl = ease((t - seq[k0]['t0'] + 0.2) / 0.4)
    for j in range(-1, 7):
        k = k0 + j
        if k < 0 or k >= len(seq): continue
        y = 112 + (j + (1 - sl)) * 50
        if y < 90 or y > 112 + 6 * 50: continue
        al = 1.0 if j >= 0 else max(0.0, 1 - sl)
        if j == 6: al = sl
        al *= (1 - a_sp)
        if al <= 0.01: continue
        x = seq[k]; cur_row = (j == 0)
        fill = CREAM if cur_row else DARK
        dl.rounded_rectangle((1620, y, 1890, y + 42), 10, fill=fill + (int((245 if cur_row else 215) * al),), outline=(255, 255, 255, int(60 * al)), width=2)
        if x['kind_'] == 'c':
            fl = flag_small(x['iso2'], 38, 28, 4); nm = x['name'].upper()
        else:
            fl = flag_small(G[(x['members'][0]['iso'] if x['kind_'] == 'b' else x['isos'][0])]['iso2'], 38, 28, 4)
            nm = (x['title'] if x['kind_'] == 'b' else 'DESAPARECEN')
        if al < 1: fl = fl.copy(); fl.putalpha(fl.getchannel('A').point(lambda v: int(v * al)))
        lay.alpha_composite(fl, (1632, int(y + 7)))
        fsz = 21
        while fsz > 11 and font(fsz).getlength(nm) > 175: fsz -= 1
        txt(dl, (1680, y + 21), nm, font(fsz), (INK if cur_row else (255, 255, 255)) + (int(255 * al),), 'lm')
    counts = [0] * 3; pops = [-9.0] * 3
    for c in CT:
        if t >= c['tsize']: counts[c['cat']] += 1; pops[c['cat']] = max(pops[c['cat']], c['tsize'])
    for i, (lab, col, _) in enumerate(CAT):
        x0 = 18 + i * 120; y0 = 958
        sc = 1 + 0.25 * math.sin(math.pi * min(1, max(0, (t - pops[i]) / 0.35)))
        def box(l, ox, oy, i=i, col=col, lab=lab):
            dd = ImageDraw.Draw(l)
            dd.rounded_rectangle((ox, oy + 5, ox + 110, oy + 101), 14, fill=(0, 0, 0, 80))
            dd.rounded_rectangle((ox, oy, ox + 110, oy + 96), 14, fill=CREAM + (255,), outline=col + (255,), width=4)
            txt(dd, (ox + 55, oy + 40), str(counts[i]), font(44), tuple(int(v * 0.85) for v in col), 'mm', 2, (40, 30, 20))
            txt(dd, (ox + 55, oy + 79), lab, font(15), (70, 70, 80), 'mm')
        scaled_layer(lay, box, (x0, y0, x0 + 110, y0 + 96), sc)
    cur = None
    for c in CT:
        if c['kind_'] == 'c' and c['t0'] - 0.12 <= t <= c['t1']: cur = c
    if cur and a_sp < 0.99:
        c = cur; pc = back((t - c['t0'] + 0.05) / 0.35)
        def card(l, ox, oy, c=c):
            dd = ImageDraw.Draw(l)
            dd.rounded_rectangle((ox, oy + 6, ox + 900, oy + 98), 18, fill=(0, 0, 0, 90))
            dd.rounded_rectangle((ox, oy, ox + 900, oy + 92), 18, fill=CREAM + (255,), outline=(255, 255, 255, 255), width=3)
            dd.rounded_rectangle((ox + 16, oy + 12, ox + 106, oy + 81), 8, fill=(255, 255, 255, 255), outline=(30, 30, 36, 255), width=2)
            l.alpha_composite(flag_small(c['iso2'], 84, 63, 6), (ox + 19, oy + 15))
            nm = c['name'].upper(); fsz = 36
            while fsz > 20 and font(fsz).getlength(nm) > 520: fsz -= 1
            txt(dd, (ox + 124, oy + 30), nm, font(fsz), INK, 'lm')
            if c['n'] == 0:
                sub = 'NI UN SOLO KFC' if t >= c['tnum'] else 'KFC…'
                txt(dd, (ox + 126, oy + 68), sub, font(22, 'SemiBold'), (CAT[2][1] if t >= c['tnum'] else (140, 140, 150)), 'lm')
            elif c['tper'] and t >= c['tper'] - 0.05:
                u = ease((t - c['tper'] + 0.05) / 0.3)
                s1 = '1 KFC CADA '; s2 = c['per'] + ' PERSONAS'
                f1 = font(23, 'SemiBold'); f2 = font(23)
                txt(dd, (ox + 126, oy + 68), s1, f1, (110, 110, 120, int(255 * u)), 'lm')
                txt(dd, (ox + 126 + f1.getlength(s1), oy + 68), s2, f2, KRED + (int(255 * u),), 'lm')
            else:
                txt(dd, (ox + 126, oy + 68), '1 KFC CADA…', font(22, 'SemiBold'), (140, 140, 150), 'lm')
            if t >= c['tnum'] - 0.05:
                col = KRED if c['n'] else CAT[2][1]; u = back((t - c['tnum'] + 0.05) / 0.3)
                def pill(l2, ox2, oy2):
                    d2 = ImageDraw.Draw(l2)
                    d2.rounded_rectangle((ox2, oy2, ox2 + 180, oy2 + 74), 16, fill=col + (255,), outline=(255, 255, 255, 255), width=3)
                    s = f"{c['n']:,}".replace(',', '.'); fz = 52 if len(s) <= 3 else 40 if len(s) <= 5 else 34
                    txt(d2, (ox2 + 70, oy2 + 38), s, font(fz), (255, 255, 255), 'mm', 3, tuple(int(v * 0.5) for v in col))
                    txt(d2, (ox2 + 150, oy2 + 38), 'KFC', font(19), (255, 255, 255), 'mm')
                scaled_layer(l, pill, (ox + 705, oy + 9, ox + 885, oy + 83), max(0.01, u))
            else:
                dd.rounded_rectangle((ox + 790, oy + 26, ox + 860, oy + 66), 12, fill=(225, 220, 205, 255), outline=(150, 145, 135, 255), width=2)
                for q in range(3):
                    ph = (t * 3 + q * 0.33) % 1
                    dd.ellipse((ox + 806 + q * 16 - 4, oy + 46 - 4 - 3 * math.sin(ph * math.pi), ox + 806 + q * 16 + 4, oy + 46 + 4 - 3 * math.sin(ph * math.pi)), fill=(90, 90, 100, 255))
        ap_out = (1 - ease((t - c['t1'] + 0.25) / 0.25)) * (1 - a_sp)
        scaled_layer(lay, card, (530, 966, 1430, 1058), (0.85 + 0.15 * min(1, pc) if pc < 1 else 1.0), ap_out)
        if c.get('tfact') and t >= c['tfact'] - 0.05 and c.get('chip'):
            u = back((t - c['tfact'] + 0.05) / 0.35)
            s2 = c['chip']; f2 = font(30); w2 = f2.getlength(s2) + 60
            def ch(l, ox, oy):
                dd = ImageDraw.Draw(l)
                dd.rounded_rectangle((ox, oy + 5, ox + w2, oy + 61), 20, fill=(0, 0, 0, 90))
                dd.rounded_rectangle((ox, oy, ox + w2, oy + 56), 20, fill=YEL + (255,), outline=(255, 255, 255, 255), width=4)
                txt(dd, (ox + w2 / 2, oy + 29), s2, f2, INK, 'mm')
            scaled_layer(lay, ch, (960 - w2 / 2, 886, 960 + w2 / 2, 942), max(0.01, u), ap_out)
    main.alpha_composite(lay); lay, dl = main, dm
    for x in ITEMS:
        if x['newreg'] and x is not ITEMS[0] and x['t0'] - 1.0 <= t <= x['t0'] + 1.8:
            ap = back((t - x['t0'] + 1.0) / 0.4) * (1 - ease((t - x['t0'] - 1.4) / 0.4))
            if ap > 0.01:
                def rg(l, ox, oy, nm=x['region']):
                    dd = ImageDraw.Draw(l); fw = font(46).getlength(nm) + 80; ox2 = ox + (700 - fw) / 2
                    dd.rounded_rectangle((ox2, oy + 6, ox2 + fw, oy + 82), 22, fill=(0, 0, 0, 90))
                    dd.rounded_rectangle((ox2, oy, ox2 + fw, oy + 76), 22, fill=YEL + (255,), outline=(255, 255, 255, 255), width=4)
                    txt(dd, (ox2 + fw / 2, oy + 38), nm, font(46), INK, 'mm')
                scaled_layer(lay, rg, (610, 110, 1310, 186), ap)
    if a_h < 1: lay.putalpha(lay.getchannel('A').point(lambda v: int(v * a_h)))
    base.alpha_composite(lay)

# ------------------------------------------------------------------ ráfagas y grupos
def mini_fac(c):
    col = CAT[c['cat']][1]; s = fac_label(c['fac']) if c['n'] else 'NO HAY'
    f = font(20); w_ = f.getlength(s) + 22
    im = Image.new('RGBA', (int(w_) + 6, 34), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((2, 2, 2 + w_, 32), 10, fill=col + (255,), outline=(255, 255, 255, 255), width=2)
    txt(d, (2 + w_ / 2, 17), s, f, (255, 255, 255), 'mm'); return im
def burst_hud(t, base, cam):
    b = at(BU, t)
    if not b: return
    fade = ease((t - b['t0'] + 0.3) / 0.4) * (1 - ease((t - b['t1']) / 0.4))
    if fade <= 0.01: return
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    badge(lay, t, b['t0'], b['title'])
    mem = b['members']; n = len(mem)
    cols = n if n <= 5 else (n + 1) // 2; rows = (n + cols - 1) // cols
    cw, ch = (300, 176) if cols <= 4 else (232, 176)
    CXB = 960
    y0 = 1050 - rows * ch
    d0 = ImageDraw.Draw(lay)
    d0.rounded_rectangle((CXB - cols * cw / 2 - 20, y0 - 16, CXB + cols * cw / 2 + 20, 1062), 30, fill=(17, 22, 30, 238), outline=(255, 255, 255, 60), width=2)
    for j, c in enumerate(mem):
        r_, k_ = divmod(j, cols)
        rowc = cols if r_ < rows - 1 else n - cols * (rows - 1)
        cx = CXB - rowc * cw / 2 + cw * (k_ + 0.5); cy = y0 + ch * r_ + 80
        ap = back((t - b['t0'] - 0.2 - 0.06 * j) / 0.35)
        if ap <= 0: continue
        lay.alpha_composite(flag_small(c['iso2'], 44, 32, 4), (int(cx - cw / 2 + 18), int(cy - 66)))
        nm = c['name'].upper(); fs = 22
        while fs > 11 and font(fs).getlength(nm) > cw - 90: fs -= 1
        txt(d0, (cx - cw / 2 + 72, cy - 50), nm, font(fs), (255, 255, 255), 'lm')
        if t < c['tnum']:
            txt(d0, (cx, cy + 14), '?', font(54), (120, 125, 140), 'mm')
        else:
            u = back((t - c['tnum']) / 0.3)
            s = f"{c['n']:,}".replace(',', '.')
            txt(d0, (cx - 30, cy + 8), s, font(int(46 * max(0.05, u))), (255, 255, 255), 'mm', 3, (14, 18, 26))
            txt(d0, (cx + 18 + font(46).getlength(s) / 2 - 30, cy + 16), 'KFC', font(18), (200, 205, 215), 'lm')
            if t >= c['tsize'] - 0.05:
                uq = back((t - c['tsize'] + 0.05) / 0.3); im = mini_fac(c)
                if uq < 1: im = im.resize((max(1, int(im.width * max(0.05, uq))), max(1, int(im.height * max(0.05, uq)))), Image.LANCZOS)
                paste_c(lay, im, cx, cy + 56)
    if fade < 1: lay.putalpha(lay.getchannel('A').point(lambda v: int(v * fade)))
    base.alpha_composite(lay)
def group_hud(t, base):
    g = at(GR, t)
    if not g: return
    fade = ease((t - g['t0'] + 0.3) / 0.4) * (1 - ease((t - g['t1']) / 0.4))
    if fade <= 0.01: return
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    badge(lay, t, g['t0'], 'DESAPARECEN')
    isos = g['isos']; n = len(isos); per = min(n, 13); rows = (n + per - 1) // per
    def pn(l, ox, oy):
        dd = ImageDraw.Draw(l); hh = 70 + rows * 50
        card_bg(dd, ox, oy, 1000, hh)
        txt(dd, (ox + 30, oy + 36), f'{n} PAÍS{"ES" if n > 1 else ""} · 0 KFC', font(34), INK, 'lm')
        txt(dd, (ox + 970, oy + 36), g['region'], font(24), (120, 120, 130), 'rm')
        for j, iso in enumerate(isos):
            ap = min(1, max(0, (t - g['times'][iso] + 0.1) / 0.25))
            if ap <= 0: continue
            r_, c_ = divmod(j, per)
            fl = flag_small(G[iso]['iso2'] if iso in G else 'va', 56, 42, 5)
            if ap < 1: fl = fl.copy(); fl.putalpha(fl.getchannel('A').point(lambda v: int(v * ap)))
            l.alpha_composite(fl, (ox + 30 + c_ * 72, oy + 64 + r_ * 50))
    hh = 70 + rows * 50
    panel(lay, (460, 1040 - hh, 1460, 1040), pn, ease((t - g['t0'] + 0.2) / 0.35))
    if fade < 1: lay.putalpha(lay.getchannel('A').point(lambda v: int(v * fade)))
    base.alpha_composite(lay)
