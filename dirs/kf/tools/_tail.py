
# ------------------------------------------------------------------ escenas especiales
def text_panel(lay, box, rows, ap, fill=CREAM, ink=INK):
    x0, y0, x1, y1 = box
    def pn(l, ox, oy):
        dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, x1 - x0, y1 - y0, fill)
        for (s, fs, col, yy, a_) in rows:
            if a_ <= 0: continue
            txt(dd, (ox + (x1 - x0) / 2, oy + yy), s, font(fs), col + (int(255 * min(1, a_)),), 'mm')
    panel(lay, box, pn, ap)
def special_map(t, sp, img, cam):
    fade = ease((t - sp['t0'] + 0.3) / 0.4) * (1 - ease((t - sp['t1']) / 0.4)); faces = []
    if sp['type'] == 'rus':
        a = fade; draw_scaled(img, 'RUS', cam, 1.0, 0.85 * a, dark=True, shade=True); faces.append(('RUS', a, sp['t0'], 'sad'))
    if sp['type'] == 'usa':
        faces.append(('USA', fade, sp['t0'], 'ok'))
    return faces
def special_hud(t, base, cam):
    sp = at(SPS, t)
    if not sp: return
    fade = ease((t - sp['t0'] + 0.3) / 0.4) * (1 - ease((t - sp['t1']) / 0.4))
    if fade <= 0.01: return
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
    badge(lay, t, sp['t0'], sp['title'])
    id_ = sp['id']; ty = sp['type']
    def ka(key, k=0, d=0.35): return back((t - find(id_, key, k=k)) / d)
    if ty == 'rus':
        u1 = ka('mil'); u2 = ka('rostic')
        def pn(l, ox, oy):
            dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 900, 230)
            if u1 > 0:
                txt(dd, (ox + 230, oy + 80), '+1.000', font(int(70 * min(1.1, u1))), KRED, 'mm', 3, (255, 255, 255)); txt(dd, (ox + 230, oy + 150), 'KFC EN RUSIA', font(26), INK, 'mm')
            if u2 > 0:
                arrow(dd, (ox + 400, oy + 110), (ox + 520, oy + 110), YEL, 8, 0.0, min(1, u2))
                dd.rounded_rectangle((ox + 560, oy + 50, ox + 860, oy + 170), 20, fill=(230, 40, 40, 255), outline=(255, 255, 255, 255), width=4)
                txt(dd, (ox + 710, oy + 110), "ROSTIC'S", font(int(54 * min(1.1, u2))), (255, 255, 255), 'mm', 2, (120, 10, 10))
                txt(dd, (ox + 710, oy + 200), 'DESDE 2023', font(24), (110, 110, 120), 'mm')
            if u2 > 0.5:
                dd.line((ox + 120, oy + 50, ox + 340, oy + 170), fill=(225, 60, 60, 255), width=10); dd.line((ox + 120, oy + 170, ox + 340, oy + 50), fill=(225, 60, 60, 255), width=10)
        panel(lay, (510, 760, 1410, 990), pn, back((t - sp['t0'] - 0.3) / 0.4))
    if ty == 'chn':
        u1 = ka('mitad'); u2 = ka('cuatro'); u3 = ka('mil', k=0)
        pct = 44 * min(1, max(0, (t - find(id_, 'cuarenta')) / 1.0)) if t > find(id_, 'cuarenta') else 0
        def pn(l, ox, oy):
            dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 1000, 250)
            txt(dd, (ox + 40, oy + 46), 'DE TODOS LOS KFC DEL MUNDO', font(28), INK, 'lm')
            dd.rounded_rectangle((ox + 40, oy + 80, ox + 960, oy + 140), 18, fill=(225, 220, 205, 255))
            if u1 > 0:
                bw = 920 * pct / 100
                dd.rounded_rectangle((ox + 40, oy + 80, ox + 40 + max(40, bw), oy + 140), 18, fill=KRED + (255,))
                l.alpha_composite(flag_small('cn', 56, 42, 6), (int(ox + 52), int(oy + 89)))
                txt(dd, (ox + 60 + max(60, bw), oy + 110), f'{pct:.0f} %', font(44), KRED, 'lm', 2, (255, 255, 255))
            if u2 > 0: txt(dd, (ox + 40, oy + 200), '×4 ESTADOS UNIDOS', font(int(34 * min(1.1, u2))), INK, 'lm')
            if t > find(id_, 'abre') - 0.1: txt(dd, (ox + 960, oy + 200), '+1.000 NUEVOS AL AÑO', font(30), (46, 140, 80), 'rm')
        panel(lay, (460, 770, 1460, 1020), pn, back((t - sp['t0'] - 0.3) / 0.4))
    if ty == 'jpn':
        u1 = ka('navidad'); u2 = ka('millones'); u3 = ka('colas')
        def pn(l, ox, oy):
            dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 900, 230)
            # árbol
            cx_, cy_ = ox + 130, oy + 115
            for k_ in range(3):
                w_ = 70 - k_ * 18; y_ = cy_ + 40 - k_ * 42
                dd.polygon([(cx_ - w_, y_ + 30), (cx_ + w_, y_ + 30), (cx_, y_ - 35)], fill=(40, 150, 70, 255), outline=(20, 80, 40, 255))
            dd.rectangle((cx_ - 10, cy_ + 70, cx_ + 10, cy_ + 92), fill=(120, 80, 50, 255)); dd.ellipse((cx_ - 10, cy_ - 98, cx_ + 10, cy_ - 78), fill=YEL + (255,))
            bucket(dd, ox + 250, oy + 140, 2.0)
            if u1 > 0: txt(dd, (ox + 330, oy + 80), 'KFC EN NAVIDAD', font(int(48 * min(1.1, u1))), KRED, 'lm')
            if u1 > 0.6: txt(dd, (ox + 330, oy + 140), 'TRADICIÓN DESDE 1974', font(30), INK, 'lm')
            if u3 > 0: txt(dd, (ox + 330, oy + 190), 'COLAS DE HORAS EN NOCHEBUENA', font(24), (110, 110, 120), 'lm')
        panel(lay, (510, 770, 1410, 1000), pn, back((t - sp['t0'] - 0.3) / 0.4))
    if ty == 'sgp':
        tt = find(id_, 'cuatrocientas'); u = min(1, max(0, (t - tt + 0.3) / 1.4))
        val = 1 + (483 - 1) * ease(u)
        def pn(l, ox, oy):
            dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 700, 220, DARK, YEL, 5)
            txt(dd, (ox + 350, oy + 100), f'×{val:.0f}', font(120), YEL, 'mm', 5, (14, 18, 26))
            txt(dd, (ox + 350, oy + 185), 'EL QUE MÁS CRECE DEL MUNDO' if u >= 1 else 'SINGAPUR', font(30), (255, 255, 255), 'mm')
        panel(lay, (610, 760, 1310, 980), pn, back((t - sp['t0'] - 0.1) / 0.4))
    if ty == 'usa':
        tk = find(id_, 'kentucky'); u = ease((t - tk + 0.2) / 0.8)
        p1 = pt_scr(-84.3, 37.8, cam)
        if u > 0:
            rr = 20 + 6 * math.sin(t * 5); dl.ellipse((p1[0] - rr, p1[1] - rr, p1[0] + rr, p1[1] + rr), outline=YEL + (255,), width=5)
            def q(l, ox, oy):
                dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 420, 150, CREAM)
                txt(dd, (ox + 210, oy + 50), 'CORBIN, KENTUCKY', font(32), INK, 'mm'); txt(dd, (ox + 210, oy + 105), '1930 · UNA GASOLINERA', font(26), KRED, 'mm')
            scaled_layer(lay, q, (p1[0] + 40, p1[1] - 260, p1[0] + 460, p1[1] - 110), max(0.01, back((t - tk) / 0.4)))
            arrow(dl, (p1[0] + 120, p1[1] - 110), (p1[0] + 10, p1[1] - 18), YEL, 6, 0.2, min(1, u))
        tb = find(id_, 'cierran')
        if t > tb - 0.1:
            def pn(l, ox, oy):
                dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 760, 110)
                txt(dd, (ox + 380, oy + 55), 'HOY CIERRAN MÁS DE LOS QUE ABREN', font(34), (40, 120, 225), 'mm')
            panel(lay, (580, 860, 1340, 970), pn, back((t - tb) / 0.4))
    if ty == 'zaf':
        tk = find(id_, 'siete')
        def pn(l, ox, oy):
            dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 560, 300)
            txt(dd, (ox + 280, oy + 46), 'KFC EN ÁFRICA', font(34), INK, 'mm')
            for k_ in range(10):
                xx = ox + 50 + (k_ % 5) * 96; yy = oy + 95 + (k_ // 5) * 90
                ap_ = back((t - tk - 0.06 * k_) / 0.3)
                if ap_ <= 0: continue
                im = flag_small('za' if k_ < 7 else 'eg', 64, 48, 6) if k_ < 7 else None
                if k_ < 7: paste_c(l, im.resize((max(1, int(64 * ap_)), max(1, int(48 * ap_)))), xx + 32, yy + 30)
                else:
                    dd.rounded_rectangle((xx + 2, yy + 8, xx + 62, yy + 52), 6, fill=(200, 200, 205, 255))
            if t > tk + 0.8: txt(dd, (ox + 280, oy + 275), '1.200 DE 1.693', font(26), KRED, 'mm')
        panel(lay, (1300, 300, 1860, 600), pn, back((t - sp['t0'] - 0.2) / 0.4))
    if ty == 'rank':
        rows = [('cn', 'CHINA', 14307, 'china'), ('us', 'ESTADOS UNIDOS', 3424, 'estados'), ('jp', 'JAPÓN', 1277, 'japon'), ('za', 'SUDÁFRICA', 1200, 'sudafrica'), ('in', 'INDIA', 1187, 'india'),
                ('gb', 'REINO UNIDO', 994, 'reino'), ('au', 'AUSTRALIA', 800, 'australia'), ('my', 'MALASIA', 770, 'malasia'), ('th', 'TAILANDIA', 717, 'tailandia'), ('id', 'INDONESIA', 690, 'indonesia')]
        def pn(l, ox, oy):
            dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 700, 640)
            for j, (iso2, nm, n, key) in enumerate(rows):
                tt = find(id_, key); u = ease((t - tt) / 0.5)
                if u <= 0: continue
                y = oy + 22 + j * 61
                txt(dd, (ox + 36, y + 26), f'{j + 1}', font(30), (120, 120, 130), 'mm')
                l.alpha_composite(flag_small(iso2, 54, 40, 5), (ox + 64, y + 6))
                txt(dd, (ox + 132, y + 26), nm, font(25), INK, 'lm')
                bw = 250 * (n / 14307) ** 0.5 * u
                dd.rounded_rectangle((ox + 345, y + 10, ox + 345 + max(8, bw), y + 42), 10, fill=KRED + (255,))
                txt(dd, (ox + 355 + max(8, bw), y + 26), f"{n:,}".replace(',', '.'), font(27), KRED, 'lm')
        panel(lay, (1170, 180, 1870, 820), pn, back((t - sp['t0'] - 0.3) / 0.4))
    if fade < 1: lay.putalpha(lay.getchannel('A').point(lambda v: int(v * fade)))
    base.alpha_composite(lay)

# ------------------------------------------------------------------ gancho
def fio(t, a, b, fi=0.3, fo=0.3): return ease((t - a) / fi) * (1 - ease((t - b) / fo))
def hook_map(t, img, cam):
    faces = []
    if T_CHN - 0.15 <= t <= L['h3']['t0'] + 0.3:
        a = fio(t, T_CHN - 0.15, L['h3']['t0'], 0.3, 0.35); Lc = 1 + 1.45 * back((t - T_CHN - 0.3) / 0.8)
        draw_scaled(img, 'CHN', cam, Lc, a, dark=True, shade=True); faces.append(('CHN', a, T_CHN, 'ok', Lc))
    if T_RUS - 0.15 <= t <= L['h3']['t0'] + 0.3:
        a = fio(t, T_RUS - 0.15, L['h3']['t0'], 0.3, 0.35); Lr = 1 - ease((t - T_DES) / 0.7)
        draw_scaled(img, 'RUS', cam, Lr, a, dark=True, shade=True)
        if Lr > 0.2: faces.append(('RUS', a, T_RUS, 'shock', Lr))
    return faces
def hook_hud(t, base, cam, faces):
    if t > T_START + 0.5: return
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    ws = L['h1']['words']
    shrink = ease((t - L['h2']['t0'] + 0.1) / 0.7); gone = ease((t - T_CHN + 0.35) / 0.4)
    if gone < 1:
        for li, (s, w0, col, sz) in enumerate([('¿Y SI CADA PAÍS MIDIERA', 0, (255, 255, 255), 92), ('SEGÚN SUS KFC?', 6, YEL, 118)]):
            tw = ws[min(w0, len(ws) - 1)]['s'] if ws else 0
            u = back((t - tw + 0.15) / 0.4)
            if u <= 0: continue
            sc = (1 - 0.45 * shrink) * (0.6 + 0.4 * min(1.2, u))
            y = (500 - 340 * shrink) + li * 125 * (1 - 0.45 * shrink)
            def tl(l, ox, oy, s=s, col=col, sz=sz): txt(ImageDraw.Draw(l), (ox + 720, oy + 70), s, font(sz), col, 'mm', 9, (14, 18, 26))
            scaled_layer(lay, tl, (960 - 720, y - 70, 960 + 720, y + 70), max(0.01, sc), (1 - gone))
    for iso, a, tt, mood, Ls in faces:
        x, y = to_scr(*anchor(iso), cam)
        fl = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        face(fl, x, y, 34 * max(0.01, back((t - tt) / 0.4)) * (0.6 + 0.4 * Ls), t, look=(0.3, -0.1), blink_seed=len(iso), mood=mood)
        if a < 1: fl.putalpha(fl.getchannel('A').point(lambda v: int(v * a)))
        lay.alpha_composite(fl)
        if iso == 'CHN':
            u = back((t - tt - 0.5) / 0.35)
            if u > 0: paste_c(lay, fac_badge('×6', 0, 56), x + 10, y + 150, a * min(1, u))
    if T_DES - 0.1 <= t <= L['h3']['t0'] + 0.2:
        a = fio(t, T_DES - 0.1, L['h3']['t0'] - 0.1); x, y = to_scr(*anchor('RUS'), cam)
        u = back((t - T_DES - 0.3) / 0.35)
        if u > 0:
            def g_(l, ox, oy): txt(ImageDraw.Draw(l), (ox + 300, oy + 60), '¡DESAPARECE!', font(76), CAT[2][1], 'mm', 7, (255, 255, 255))
            scaled_layer(lay, g_, (x - 300, y - 60, x + 300, y + 60), max(0.01, u), a)
    if T_DIM - 0.2 <= t <= T_PP:
        a = fio(t, T_DIM - 0.2, T_PP - 0.3); x, y = pt_scr(103.82, 1.35, cam)
        rr = 26 + 7 * math.sin(t * 5); d.ellipse((x - rr, y - rr, x + rr, y + rr), outline=(255, 255, 255, int(255 * a)), width=5)
        u = back((t - T_483 + 0.1) / 0.35)
        if u > 0:
            def q(l, ox, oy):
                dd = ImageDraw.Draw(l); card_bg(dd, ox, oy, 260, 200, DARK, YEL, 5)
                txt(dd, (ox + 130, oy + 85), '×483', font(84), YEL, 'mm'); txt(dd, (ox + 130, oy + 165), '¿QUIÉN?', font(28), (255, 255, 255), 'mm')
            scaled_layer(lay, q, (x + 90, y - 240, x + 350, y - 40), u, a)
            arrow(d, (x + 150, y - 40), (x + 30, y - 12), YEL, 6, 0.2, a)
    for i, (lab, col, ex) in enumerate(CAT):
        ap = back((t - T_LEG[i] + 0.1) / 0.38) * (1 - ease((t - T_VAMOS + 0.2) / 0.35))
        if ap <= 0.01: continue
        x = 960 + (i - 1) * 380
        def lg(l, ox, oy, lab=lab, col=col, ex=ex):
            dd = ImageDraw.Draw(l)
            dd.rounded_rectangle((ox, oy + 5, ox + 340, oy + 85), 16, fill=(0, 0, 0, 80))
            dd.rounded_rectangle((ox, oy, ox + 340, oy + 80), 16, fill=col + (255,), outline=(255, 255, 255), width=3)
            txt(dd, (ox + 170, oy + 30), lab, font(32), (255, 255, 255), 'mm', 3, tuple(int(c * 0.45) for c in col))
            txt(dd, (ox + 170, oy + 61), ex, font(19, 'SemiBold'), (255, 255, 255), 'mm', 2, tuple(int(c * 0.45) for c in col))
        scaled_layer(lay, lg, (x - 170, 850, x + 170, 930), max(0.01, ap) * 1.05)
    if T_PP - 0.3 <= t <= T_VAMOS:
        a = fio(t, T_PP - 0.3, T_VAMOS - 0.3, 0.3, 0.3)
        txt(d, (960, 470), 'PAÍS POR PAÍS', font(110), YEL + (int(255 * a),), 'mm', 10, (14, 18, 26, int(255 * a)))
    base.alpha_composite(lay)

def ending(t, base):
    if t < T_E1 - 0.3: return
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    a = ease((t - T_E1 + 0.3) / 0.5)
    txt(d, (960, 190), 'EL MUNDO SEGÚN KFC', font(92), YEL, 'mm', 8, (14, 18, 26))
    counts = S['cat']; keys = ['setenta', 'sesenta', 'cincuenta']
    for j, (lab, col, ex) in enumerate(CAT):
        tt = find('e2', keys[j]) - 0.05
        ap = back((t - tt) / 0.4)
        if ap <= 0: continue
        x = 960 + (j - 1) * 340
        def box(l, ox, oy, lab=lab, col=col, j=j):
            dd = ImageDraw.Draw(l)
            dd.rounded_rectangle((ox, oy + 8, ox + 300, oy + 268), 26, fill=(0, 0, 0, 90))
            dd.rounded_rectangle((ox, oy, ox + 300, oy + 260), 26, fill=CREAM + (255,), outline=col + (255,), width=8)
            txt(dd, (ox + 150, oy + 105), str(counts[j]), font(130), tuple(int(v * 0.85) for v in col), 'mm', 4, (40, 30, 20))
            txt(dd, (ox + 150, oy + 200), lab, font(34), INK, 'mm')
            txt(dd, (ox + 150, oy + 236), 'países', font(20, 'SemiBold'), (100, 100, 110), 'mm')
        scaled_layer(lay, box, (x - 150, 320, x + 150, 580), max(0.01, ap))
    ap = back((t - L['e3']['t0']) / 0.45)
    if ap > 0:
        def cta(l, ox, oy):
            dd = ImageDraw.Draw(l)
            dd.rounded_rectangle((ox, oy + 8, ox + 1000, oy + 138), 30, fill=(0, 0, 0, 90))
            dd.rounded_rectangle((ox, oy, ox + 1000, oy + 130), 30, fill=DARK + (240,), outline=(255, 255, 255, 120), width=3)
            txt(dd, (ox + 500, oy + 48), '¿CUÁNTOS KFC TIENE TU PAÍS?', font(50), (255, 255, 255), 'mm')
            txt(dd, (ox + 500, oy + 100), 'Te leo en los comentarios', font(30, 'SemiBold'), YEL, 'mm')
        scaled_layer(lay, cta, (460, 680, 1460, 810), max(0.01, ap))
    if a < 1: lay.putalpha(lay.getchannel('A').point(lambda v: int(v * a)))
    veil = Image.new('RGBA', (W, H), (8, 16, 24, int(80 * a)))
    base.alpha_composite(veil); base.alpha_composite(lay)

# ------------------------------------------------------------------ fotograma
def bubble_words(lid): return [{'w': w['w'], 's': w['s'], 'e': w['e']} for w in L[lid]['words']]
def frame(t):
    cam = cam_at(t); s = cam[2] / W
    img = map_frame(*cam).astype(np.float32)
    sp = at(SPS, t); gr = at(GR, t); bu = at(BU, t)
    act = None
    for c in CT:
        if c['kind_'] == 'c' and c['t0'] - 0.3 <= t <= c['t1'] + 0.2: act = c
    # 1) huella original de los ya contados, teñida con el color de su categoría
    colL = np.zeros((H, W, 3), np.uint8); mskL = np.zeros((H, W), np.uint8)
    for c in CT:
        if t < c['tsize'] or not on_screen(c['iso'], cam): continue
        a_ = ease((t - c['tsize']) / 0.5); flat = [r for p_ in poly_screen(c['iso'], cam) for r in p_]
        if flat:
            cv2.fillPoly(colL, flat, CAT[c['cat']][1], lineType=cv2.LINE_8, shift=3); cv2.fillPoly(mskL, flat, int(255 * a_), lineType=cv2.LINE_AA, shift=3)
    m = mskL.astype(np.float32)[..., None] / 255 * 0.42
    img = img * (1 - m) + colL.astype(np.float32) * m
    # 2) banderas redimensionadas (las grandes debajo, las pequeñas encima)
    done = [c for c in CT if t >= c['tsize'] and c['L'] > 0 and c is not act]
    done.sort(key=lambda c: -c['L'] * max(mbox(c['iso'])[2] - mbox(c['iso'])[0], 1))
    for c in done: draw_scaled(img, c['iso'], cam, scale_at(c, t), 0.93)
    # que desaparecen (animación)
    for c in CT:
        if c['L'] == 0 and c['tsize'] <= t <= c['tsize'] + 0.7 and c is not act:
            draw_scaled(img, c['iso'], cam, scale_at(c, t), 1.0, dark=True)
    faces = hook_map(t, img, cam) if t < T_START + 0.5 else []
    if gr:
        fade = ease((t - gr['t0'] + 0.3) / 0.4) * (1 - ease((t - gr['t1']) / 0.4))
        for iso in gr['isos']:
            if t < gr['times'][iso] and on_screen(iso, cam): draw_scaled(img, iso, cam, 1.0, fade, shade=True)
    if sp: faces += special_map(t, sp, img, cam)
    if bu:
        for c in bu['members']:
            if t >= c['tsize']: continue
            a = ease((t - bu['t0'] - 0.2) / 0.4)
            if a > 0.01: draw_scaled(img, c['iso'], cam, 1.0, a, shade=True)
    if act:
        c = act; a = ease((t - c['t0'] + 0.25) / 0.35) * (1 - ease((t - c['t1'] + 0.35) / 0.4))
        a = max(a, 1.0 if t >= c['tsize'] else 0.0) if c['L'] > 0 else a
        Ls = scale_at(c, t)
        draw_scaled(img, c['iso'], cam, Ls, max(a, 0.01), dark=True, shade=True)
    base = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert('RGBA')
    d = ImageDraw.Draw(base)
    # ✕ rojo en los que desaparecen
    for c in CT:
        if c['L'] == 0 and c['tsize'] <= t and (c is not act) and on_screen(c['iso'], cam, 30):
            u = back((t - c['tsize'] - 0.3) / 0.3)
            if u > 0:
                x, y = to_scr(*anchor(c['iso']), cam); paste_c(base, gone_x(max(5, int(min(14, 30 / s ** 0.25) * min(1.2, u)))), x, y)
    if act:
        c = act; Ls = scale_at(c, t); a = ease((t - c['t0'] + 0.25) / 0.35) * (1 - ease((t - c['t1'] + 0.35) / 0.4))
        fx, fy = to_scr(*anchor(c['iso']), cam)
        X0, Y0, X1, Y1 = sbox(c['iso'], cam, max(Ls, 0.05))
        lk = (0.25 * math.sin(t * 0.9), 0.1); tk = c['talk']
        fl = Image.new('RGBA', (W, H), (0, 0, 0, 0)); pa = back((t - c['t0'] + 0.1) / 0.45)
        small = max(X1 - X0, Y1 - Y0) < 90
        talk = min(1.0, vox_env(t) * 9) if tk and tk['t0'] <= t <= tk['t1'] else 0
        mood = 'shock' if c['L'] == 0 and t >= c['tsize'] else ('sad' if c['L'] < 1 and t >= c['tsize'] else 'ok')
        if small:
            dfl = ImageDraw.Draw(fl); rr = 26 + 6 * math.sin(t * 4)
            dfl.ellipse((fx - rr, fy - rr, fx + rr, fy + rr), outline=(255, 255, 255, 255), width=4)
            bx, by = fx + 150, fy - 120
            if bx > 1450: bx = fx - 150
            if by < 200: by = fy + 120
            dfl.line((fx + (bx - fx) * 0.2, fy + (by - fy) * 0.2, bx - (bx - fx) * 0.35, by - (by - fy) * 0.35), fill=(255, 255, 255, 255), width=4)
            R0 = 62 * max(0.01, pa) * (max(0.35, min(1.6, Ls ** 0.5)) if c['L'] > 0 else max(0.0, Ls)); ball = countryball(c['iso2'], max(4, int(R0)))
            if R0 > 3:
                fl.alpha_composite(ball, (int(bx - ball.width / 2), int(by - ball.height / 2)))
                face(fl, bx, by - R0 * 0.05, R0 * 0.36, t, talk=talk, look=lk, blink_seed=c['idx'] * 1.3, mood=mood)
            hx, hy, top = bx, by, by - R0 - 10
        else:
            R = max(14, min(46, 0.09 * min(X1 - X0, Y1 - Y0)))
            if Ls > 0.02: face(fl, fx, fy, R * max(0.01, pa), t, talk=talk, look=lk, blink_seed=c['idx'] * 1.3, mood=mood)
            hx, hy, top = fx, fy, Y0
        if a < 1: fl.putalpha(fl.getchannel('A').point(lambda v: int(v * a)))
        base.alpha_composite(fl)
        if tk and tk['t0'] - 0.05 <= t <= min(tk['t1'] + 0.7, c['t1'] - 0.3):
            bubble(base, bubble_words(tk['id']), t, (hx + 40, hy - 30))
        # ×N sobre el país
        if t >= c['tsize'] and c['iso'] != 'SGP' or (c['iso'] == 'SGP' and t >= c['tsize']):
            u = back((t - c['tsize'] - 0.25) / 0.35)
            if u > 0:
                if c['L'] == 0:
                    def g_(l, ox, oy): txt(ImageDraw.Draw(l), (ox + 260, oy + 50), '¡DESAPARECE!', font(64), CAT[2][1], 'mm', 6, (255, 255, 255))
                    scaled_layer(base, g_, (hx - 260, hy - 50 + 70, hx + 260, hy + 50 + 70), max(0.01, u), a)
                else:
                    bx_ = min(max(160, hx), 1450); by_ = min(max(170, hy + (90 if not small else 95)), 860)
                    paste_c(base, fac_badge(fac_label(c['fac']), c['cat'], 52), bx_, by_, a * min(1, u))
        f = font(24); nm = c['name'].upper(); tw = f.getlength(nm) + 30
        lx0 = min(max(20, (X0 + X1) / 2 - tw / 2 if not small else hx - tw / 2), 1600 - tw); ly0 = min(max(100, (top if small else Y0) - 50), 860)
        d.rounded_rectangle((lx0, ly0, lx0 + tw, ly0 + 38), 10, fill=DARK + (int(235 * a),), outline=(255, 255, 255, int(90 * a)), width=2)
        txt(d, (lx0 + tw / 2, ly0 + 19), nm, f, (255, 255, 255, int(255 * a)), 'mm')
    hook_hud(t, base, cam, [f_ for f_ in faces if t < T_START + 0.5])
    for f_ in faces:
        if t < T_START + 0.5: continue
        iso, a, tt, mood = f_[:4]
        if act and act['iso'] == iso: continue
        fl = Image.new('RGBA', (W, H), (0, 0, 0, 0)); x, y = to_scr(*anchor(iso), cam)
        x0, y0, x1, y1 = country_screen(iso, cam); R_ = max(14, min(40, 0.09 * min(x1 - x0, y1 - y0)))
        face(fl, x, y, R_ * max(0.01, back((t - tt) / 0.45)), t, look=(0.3 * math.sin(t), 0.1), blink_seed=len(iso), mood=mood)
        if a < 1: fl.putalpha(fl.getchannel('A').point(lambda v: int(v * a)))
        base.alpha_composite(fl)
    hud(t, base, cam)
    burst_hud(t, base, cam)
    group_hud(t, base)
    special_hud(t, base, cam)
    ending(t, base)
    return np.asarray(base.convert('RGB'))

if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'still':
        ims = [frame(float(x)) for x in sys.argv[3:]]
        cols = 2 if len(ims) > 1 else 1; rows = (len(ims) + cols - 1) // cols
        sheet = Image.new('RGB', (cols * 960, rows * 540))
        for i, im in enumerate(ims): sheet.paste(Image.fromarray(im).resize((960, 540), Image.LANCZOS), ((i % cols) * 960, (i // cols) * 540))
        sheet.save(sys.argv[2], quality=90)
    else:
        out = sys.argv[2]
        a3, a4 = sys.argv[3], sys.argv[4]
        f0, f1 = (int(float(a3) * FPS), int(float(a4) * FPS)) if ('.' in a3 or '.' in a4) else (int(a3), int(a4))
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', out], stdin=subprocess.PIPE)
        import time; t0 = time.time()
        for fr in range(f0, f1):
            p.stdin.write(frame(fr / FPS).tobytes())
            if (fr - f0) % 300 == 0: print(fr, f'{(time.time() - t0) / max(1, fr - f0 + 1):.3f} s/f', flush=True)
        p.stdin.close(); p.wait()
