"""Las 6 pruebas (escenas de juego) del vídeo v3."""
from base3 import *

# ---------------------------------------------------------------- fondos cacheados
_cache = {}
def grad(key, top, bot, h=H, mid=None):
    if key not in _cache:
        y = np.linspace(0, 1, h)[:, None]
        if mid is not None:
            c = np.where(y < 0.5, np.array(top) * (1 - y * 2) + np.array(mid) * y * 2, np.array(mid) * (2 - y * 2) + np.array(bot) * (y * 2 - 1))
        else:
            c = np.array(top) * (1 - y) + np.array(bot) * y
        arr = np.repeat(c[:, None, :], W, 1).astype(np.uint8)
        _cache[key] = Image.fromarray(arr)
    return _cache[key].copy()

def ridge(key, w, h, base, amp, col, snow=None, seed=1, rough=0.5):
    """franja de montañas (RGBA) repetible: silueta suave, cara en sombra y nieve en las cumbres"""
    if key not in _cache:
        rnd = np.random.default_rng(seed)
        xs = np.arange(w)
        y = np.zeros(w)
        for f, a in ((2, 1.0), (3, 0.6), (7, 0.32 * rough * 2), (13, 0.14 * rough * 2), (29, 0.05 * rough)):
            ph = rnd.uniform(0, 2 * np.pi); y += a * np.sin(2 * np.pi * f * xs / w + ph)
        y = base - amp * (y - y.min()) / (y.max() - y.min())
        S = 2
        m = Image.new('L', (w * S, h * S), 0); ImageDraw.Draw(m).polygon([(x * S, y[x] * S) for x in range(0, w, 3)] + [(w * S, y[0] * S), (w * S, h * S), (0, h * S)], fill=255)
        m = np.asarray(m.resize((w, h), Image.LANCZOS), np.float32) / 255
        yy = np.arange(h, dtype=np.float32)[:, None]
        depth = np.clip((yy - y[None, :]) / amp, 0, 1)
        colr = np.array(col[:3], np.float32)
        rgb = colr * (1.08 - 0.25 * depth[..., None])
        slope = np.gradient(cv2.GaussianBlur(y.astype(np.float32)[None, :], (0, 0), 6)[0])[None, :]
        rgb = rgb * (1 - 0.14 * np.clip(slope, 0, 1.5)[..., None] / 1.5)
        if snow:
            peak = np.clip((base - amp * 0.35 - y) / (amp * 0.4), 0, 1)[None, :]
            band = np.clip(1 - (yy - y[None, :]) / (amp * 0.2 + 8), 0, 1) * peak
            band = cv2.GaussianBlur(band.astype(np.float32), (0, 0), 1.2)
            rgb = rgb * (1 - band[..., None]) + np.array(snow, np.float32) * band[..., None]
        arr = np.dstack([np.clip(rgb, 0, 255), m * 255]).astype(np.uint8)
        _cache[key] = Image.fromarray(arr, 'RGBA')
    return _cache[key]

def tile_paste(img, lay, off, y):
    w = lay.width; x = -int(off % w)
    while x < W:
        img.paste(lay, (x, y), lay); x += w

class Game:
    """base: marcador, humores y bolitas"""
    def __init__(self, a, b, g0, g1, beats):
        self.a, self.b, self.g0, self.g1 = a, b, g0, g1
        self.beats = beats            # [(t, ganador)]
    def score(self, t):
        sa = sum(1 for tt, w in self.beats if t >= tt and w == self.a)
        sb = sum(1 for tt, w in self.beats if t >= tt and w == self.b)
        last = max([tt for tt, w in self.beats if t >= tt] or [-9])
        return sa, sb, last
    def mood(self, iso, t):
        m = 'angry'
        for tt, w in self.beats:
            if tt <= t < tt + 1.8: m = 'happy' if w == iso else 'sad'
        return m
    def ball(self, img, iso, x, y, R, t, rot=0.0, sx=1.0, sy=1.0, mood=None, shadow=True, look=(0, 0)):
        talk = env_at(t) if talker_at(t)[0] == iso else 0.0
        bob = math.sin(t * 3.1 + hash(iso) % 7)
        if talk: sy *= 1 + 0.07 * talk; sx *= 1 - 0.05 * talk
        draw_ball(img, x, y - abs(bob) * R * 0.03, R, iso, t, look=look, talk=talk, mood=mood or self.mood(iso, t),
                  blink_off=hash(iso) % 37 / 10, sx=sx * (1 + 0.02 * bob), sy=sy * (1 - 0.02 * bob), rot=rot, shadow=shadow)
    def hit(self, t):
        """impactos para la cámara: [(t, fuerza)]"""
        return [(tt, 1.0) for tt, w in self.beats]

# ================================================================ 1 · CARRERA EN TRINEO (FRA vs NZL)
class SledRace(Game):
    def __init__(self, g0, g1):
        b1 = KW('D1a', 'sale'); b2 = KW('D1b', 'adelanta'); self.tr = KW('D1c', 'tractores'); self.fin = T('D1r')
        super().__init__('FRA', 'NZL', g0, g1, [(b1, 'FRA'), (b2, 'NZL'), (self.fin, 'NZL')])
        self.b1, self.b2 = b1, b2
        self.peng = KW('D1a', 'pingüinos')
        self.v = 240
        self.xfin = self.xN(self.fin + 0.25)
        self.signs = [(KW('D1a', 'mil'), '1840', 'F'), (KW('D1b', 'veintitrés'), '1923', 'N'), (KW('D1c', 'mil'), '1958', 'N')]
    def xF(self, t):
        return self.v * (t - self.g0) + 1150 * eout((t - self.b1) / 1.0) + 260 * eout((t - self.peng) / 1.4)
    def xN(self, t):
        return self.v * (t - self.g0) + 1900 * eout((t - self.b2) / 1.0) + 2400 * ease((t - self.tr) / 2.4)
    def spd(self, f, t): return (f(t + 0.02) - f(t - 0.02)) / 0.04
    def render(self, t):
        xf, xn = self.xF(t), self.xN(t)
        gap = abs(xn - xf); lead = max(xf, xn)
        camx = lerp((xf + xn) / 2 + 120, lead - 260, clamp((gap - 900) / 900))
        camx = min(camx, self.xfin + 200)
        img = grad('sky1', (118, 178, 232), (236, 246, 255))
        # sol
        d = ImageDraw.Draw(img)
        for r, a in ((190, 40), (120, 70), (70, 255)):
            lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ImageDraw.Draw(lay).ellipse((1500 - r, 150 - r, 1500 + r, 150 + r), fill=(255, 250, 225, a))
            img.paste(lay, (0, 0), lay)
        tile_paste(img, ridge('m1', 2400, 520, 470, 330, (150, 180, 214, 255), snow=(246, 250, 255), seed=3), camx * 0.08, 70)
        tile_paste(img, ridge('m2', 2600, 420, 380, 170, (190, 214, 236, 255), snow=(250, 252, 255), seed=7, rough=0.8), camx * 0.25, 230)
        d = ImageDraw.Draw(img)
        d.rectangle((0, 560, W, H), fill=(240, 246, 252))
        # carriles
        for ly, sc in ((690, 0.9), (905, 1.0)):
            d.rectangle((0, ly + 8, W, ly + 22), fill=(214, 228, 242))
            for k in range(-2, 14):
                wx = (math.floor(camx / 180) + k) * 180
                sx = wx - camx + 960
                d.ellipse((sx - 26 * sc, ly + 30, sx + 26 * sc, ly + 40), fill=(224, 236, 248))
        # postes / letreros de año
        for ts, txt, who in self.signs:
            if t < ts: continue
            wx = (self.xF(ts) if who == 'F' else self.xN(ts)) + 720
            sx = wx - camx + 960
            if -300 < sx < W + 300:
                k = back((t - ts) / 0.45)
                py = 560 - 150 * k
                d.line([(sx, 600), (sx, py)], fill=(110, 80, 50), width=10)
                stroke_text(img, sx, py - 40, txt, 70, fill=YEL, k=k, rot=-4)
        # meta
        sx = self.xfin - camx + 960
        if -200 < sx < W + 200:
            for i in range(14):
                for j in range(2):
                    c = INK if (i + j) % 2 else WHITE
                    d.rectangle((sx - 30 + j * 30, 560 + i * 37, sx + j * 30, 560 + (i + 1) * 37), fill=c)
            d.rectangle((sx - 38, 180, sx - 26, 600), fill=(90, 90, 100)); d.rectangle((sx + 26, 180, sx + 38, 600), fill=(90, 90, 100))
            stroke_text(img, sx, 200, 'META', 64, fill=WHITE, stroke=RED)
        pos = {}
        hits = []
        for iso, f, ly, R in (('FRA', self.xF, 690, 92), ('NZL', self.xN, 905, 104)):
            x = f(t) - camx + 960; v = self.spd(f, t)
            tractor = iso == 'NZL' and t >= self.tr - 0.15
            # rocío de nieve
            rnd = random.Random(int(t * 30) + (1 if iso == 'FRA' else 2))
            amt = clamp((v - 150) / 900)
            for i in range(int(6 + 30 * amt)):
                dx = rnd.uniform(40, 260 + 300 * amt); dy = rnd.uniform(-40, 25) - dx * 0.25 * rnd.random()
                r_ = rnd.uniform(4, 13)
                d.ellipse((x - R - dx - r_, ly + dy - r_, x - R - dx + r_, ly + dy + r_), fill=(255, 255, 255))
            if tractor: self.tractor(d, x, ly, R, t)
            else: self.sled(d, x, ly, R)
            if iso == 'FRA' and self.peng - 0.2 <= t:
                for i in range(3):
                    k = back((t - self.peng - i * 0.12) / 0.4)
                    if k > 0.02: self.penguin(d, x - R * 1.5 - i * 62, ly - 5, 38 * k, t + i)
            bounce = abs(math.sin(t * (9 if amt > 0.3 else 5) + (0 if iso == 'FRA' else 1))) * (6 + 10 * amt)
            by = ly - R * 0.95 - (R * 0.45 if tractor else 0) - bounce
            lean = -6 * amt
            speed_lines(img, t, x - R * 0.6, by, 1, clamp((v - 500) / 900), col=(200, 220, 240), seed=hash(iso) % 50)
            self.ball(img, iso, x, by, R, t, rot=lean, shadow=False)
            pos[iso] = (x, by, R)
        return img, pos

    def sled(self, d, x, ly, R):
        w = R * 2.5
        d.rounded_rectangle((x - w / 2, ly - 24, x + w / 2, ly + 2), 8, fill=(160, 104, 54), outline=INK, width=4)
        d.line([(x - w / 2 - 10, ly + 14), (x + w / 2, ly + 14)], fill=(70, 74, 84), width=7)
        d.arc((x + w / 2 - 30, ly - 30, x + w / 2 + 30, ly + 22), 270, 90, fill=(70, 74, 84), width=7)
        for k in (-0.3, 0.3): d.line([(x + w * k, ly + 2), (x + w * k, ly + 14)], fill=(70, 74, 84), width=6)

    def tractor(self, d, x, ly, R, t):
        d.rounded_rectangle((x - R * 1.4, ly - R * 0.9, x + R * 1.1, ly - R * 0.1), 14, fill=(214, 40, 40), outline=INK, width=4)
        d.rectangle((x + R * 0.5, ly - R * 1.4, x + R * 0.62, ly - R * 0.9), fill=(60, 60, 66))
        for i in range(3):   # humo
            k = ((t * 1.6 + i / 3) % 1)
            r_ = 10 + 26 * k
            d.ellipse((x + R * 0.56 - r_ - 60 * k, ly - R * 1.5 - 70 * k - r_, x + R * 0.56 + r_ - 60 * k, ly - R * 1.5 - 70 * k + r_), fill=(200, 200, 206))
        for cx_, rr in ((x - R * 0.9, R * 0.62), (x + R * 0.75, R * 0.38)):
            d.ellipse((cx_ - rr, ly - rr * 1.0 - 4, cx_ + rr, ly + rr - 4), fill=(30, 30, 36), outline=INK, width=4)
            d.ellipse((cx_ - rr * 0.45, ly - rr * 0.45 - 4, cx_ + rr * 0.45, ly + rr * 0.45 - 4), fill=(236, 190, 40))
            a = t * 9
            d.line([(cx_ - rr * 0.8 * math.cos(a), ly - 4 - rr * 0.8 * math.sin(a)), (cx_ + rr * 0.8 * math.cos(a), ly - 4 + rr * 0.8 * math.sin(a))], fill=(60, 60, 66), width=5)

    def penguin(self, d, x, y, s, t):
        wob = math.sin(t * 14) * 0.12
        d.ellipse((x - s * 0.55, y - s * 1.9, x + s * 0.55, y), fill=(26, 28, 36), outline=INK, width=2)
        d.ellipse((x - s * 0.33 + s * 0.12, y - s * 1.45, x + s * 0.33 + s * 0.12, y - s * 0.1), fill=WHITE)
        d.ellipse((x + s * 0.05, y - s * 1.6, x + s * 0.25, y - s * 1.4), fill=WHITE); d.ellipse((x + s * 0.12, y - s * 1.55, x + s * 0.2, y - s * 1.47), fill=INK)
        d.polygon([(x + s * 0.4, y - s * 1.5), (x + s * 0.75, y - s * 1.42), (x + s * 0.4, y - s * 1.36)], fill=(255, 150, 30))
        d.polygon([(x + s * 0.35, y - s * 1.2), (x + s * 0.95, y - s * (0.95 + wob)), (x + s * 0.35, y - s * 0.75)], fill=(26, 28, 36))
        d.ellipse((x - s * 0.4, y - s * 0.12, x, y + s * 0.08), fill=(255, 150, 30)); d.ellipse((x + s * 0.05, y - s * 0.12, x + s * 0.45, y + s * 0.08), fill=(255, 150, 30))

# ================================================================ 2 · SUMO EN EL TÉMPANO (NZL vs AUS)
class FloeSumo(Game):
    def __init__(self, g0, g1):
        self.p1 = KW('D2a', 'pum'); self.p2 = KW('D2b', 'contraataque'); self.plane = KW('D2b', 'aviones')
        self.crack = T('D2c'); self.fall = KW('D2d', 'agua')
        super().__init__('NZL', 'AUS', g0, g1, [(self.p1, 'AUS'), (self.p2, 'NZL'), (self.fall, 'AUS')])
        self.charges = [T('D2a') + 0.2, T('D2b') + 0.3, T('D2c') + 0.3]
    def c_at(self, t):
        c = back_keys(t, [(self.p1 - 0.05, -250, 0.55), (self.p2 - 0.05, 40, 0.55), (self.fall - 0.4, -380, 0.6)])
        return c + 9 * math.sin(t * 8.7) + 6 * math.sin(t * 13.3)
    def sep(self, t):
        s = 0
        for tc in self.charges:
            k = (t - tc) / 0.9
            if 0 <= k <= 1: s = max(s, 230 * math.sin(math.pi * k) ** 2 if k < 0.75 else 0)
        return s
    def render(self, t):
        img = grad('sky2', (34, 46, 98), (250, 170, 140), mid=(150, 112, 170))
        d = ImageDraw.Draw(img)
        lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ImageDraw.Draw(lay).ellipse((300, 380, 620, 700), fill=(255, 220, 170, 120))
        img.paste(lay, (0, 0), lay)
        tile_paste(img, ridge('ib', 2600, 300, 260, 120, (214, 222, 240, 255), snow=(240, 244, 252), seed=11, rough=1.5), t * 12, 470)
        c = self.c_at(t); sep = self.sep(t)
        bob = 7 * math.sin(t * 1.6); tilt = -c / 640 * 5 + 1.2 * math.sin(t * 1.1)
        # mar de fondo
        self.waves(d, t, 735, (28, 78, 120), 22, 0.0)
        # témpano (con trozo izquierdo que se rompe)
        cx, top = 960, 690 + bob
        br = clamp((t - self.fall + 0.35) / 1.6)
        def floe_pts(x0, x1, rot, dy):
            pts = [(x0, top), (x1, top), (x1 + 30, top + 50), (x1 - 10, top + 140), (x0 + 10, top + 140), (x0 - 30, top + 50)]
            a = math.radians(rot)
            return [(cx + (px - cx) * math.cos(a) - (py - top) * math.sin(a), top + dy + (px - cx) * math.sin(a) + (py - top) * math.cos(a)) for px, py in pts]
        cut = cx - 330
        main = floe_pts(cut, cx + 640, tilt, 0)
        d.polygon(main, fill=(236, 246, 255), outline=INK, width=4)
        d.polygon(main[:2] + [main[2], main[5]], fill=(250, 253, 255))
        rot_l = tilt - 28 * ease(br); dy_l = 260 * ease(br) ** 1.5
        left = floe_pts(cx - 640, cut - (8 if t >= self.crack else 0), rot_l, dy_l)
        d.polygon(left, fill=(236, 246, 255), outline=INK, width=4)
        # grieta que crece
        if self.crack <= t < self.fall:
            k = clamp((t - self.crack) / (self.fall - self.crack))
            n = int(3 + 9 * k); rnd = random.Random(5)
            pts = [(cut + rnd.uniform(-14, 14), top + i * 140 / 12) for i in range(n)]
            if len(pts) > 1: d.line(pts, fill=INK, width=5)
        def surf_y(x):
            a = math.radians(tilt); return top + (x - cx) * math.tan(a)
        pos = {}
        Ra, Rb = 100, 150
        xa = cx + c - Ra - sep / 2; xb = cx + c + Rb + sep / 2
        # caída de NZL
        ya = surf_y(xa) - Ra; rota = 10 + 5 * math.sin(t * 7)
        if t >= self.fall - 0.25:
            k = clamp((t - self.fall + 0.25) / 1.1)
            xa -= 260 * eout(k); ya = lerp(ya, 800, ease(k) ** 1.6); rota += 220 * ease(k)
            if t > self.fall + 0.9:
                xa = cx + c - Ra - 260 - 40 * math.sin(t); ya = 815 + 10 * math.sin(t * 2.2); rota = 8 * math.sin(t * 1.7)
        yb = surf_y(xb) - Rb
        rotb = -10 - 5 * math.sin(t * 7)
        # avión de Christchurch
        if self.plane - 0.2 <= t <= self.p2 + 1.2:
            k = (t - self.plane) / (self.p2 + 1.2 - self.plane)
            px, py = lerp(-200, W + 200, k), 230 + 80 * math.sin(k * 3)
            self.airplane(d, px, py)
            d.line([(px - 140, py + 6), (px - 600, py + 30)], fill=(255, 255, 255), width=5)
        self.ball(img, 'NZL', xa, ya, Ra, t, rot=rota, shadow=False)
        self.ball(img, 'AUS', xb, yb, Rb, t, rot=rotb, shadow=False)
        pos['NZL'] = (xa, ya, Ra); pos['AUS'] = (xb, yb, Rb)
        d = ImageDraw.Draw(img)
        # chapuzón
        if self.fall + 0.3 <= t <= self.fall + 1.8:
            burst(img, t, self.fall + 0.35, xa, 800, [(255, 255, 255), (180, 220, 255), (120, 190, 240)], n=40, spd=1.0, grav=1500)
            shock_ring(img, t, self.fall + 0.35, xa, 820, 300, col=(255, 255, 255), dur=0.7)
        # oleaje delantero
        self.waves(d, t, 790, (22, 66, 108), 26, 1.7, alpha=True, img=img)
        # gotas de sudor en el choque
        if sep < 20:
            for i in range(2):
                k = ((t * 1.3 + i * 0.5) % 1)
                sx = (xa + xb) / 2 + (i * 2 - 1) * 30; sy = min(ya, yb) - 40 - 50 * k
                d.ellipse((sx - 8, sy - 12 + 60 * k, sx + 8, sy + 8 + 60 * k), fill=(150, 210, 255), outline=INK, width=2)
        return img, pos

    def waves(self, d, t, y0, col, amp, ph, alpha=False, img=None):
        pts = [(x, y0 + amp * math.sin(x / 140 + t * 1.8 + ph) + amp * 0.5 * math.sin(x / 57 - t * 2.4)) for x in range(0, W + 20, 20)]
        poly = pts + [(W, H), (0, H)]
        if alpha:
            lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
            ld.polygon(poly, fill=col + (215,)); ld.line(pts, fill=(200, 230, 255, 255), width=5)
            img.paste(lay, (0, 0), lay)
        else:
            d.polygon(poly, fill=col); d.line(pts, fill=(120, 170, 210), width=4)

    def airplane(self, d, x, y):
        d.rounded_rectangle((x - 120, y - 16, x + 110, y + 16), 16, fill=(245, 245, 250), outline=INK, width=4)
        d.polygon([(x - 30, y), (x + 40, y), (x - 10, y + 70), (x - 60, y + 70)], fill=(225, 228, 236), outline=INK)
        d.polygon([(x - 120, y - 10), (x - 100, y - 10), (x - 125, y - 60), (x - 150, y - 60)], fill=(20, 40, 120), outline=INK)
        d.ellipse((x - 140, y - 58, x - 128, y - 46), fill=(230, 40, 40))
        for i in range(5): d.ellipse((x - 60 + i * 30, y - 8, x - 48 + i * 30, y + 4), fill=(110, 170, 230))

# ================================================================ 3 · CARRERA AL POLO (AUS vs NOR) sobre el mapa
class PoleRace(Game):
    A0 = (62.9, -67.6); N0 = (-164, -78.5); S0 = (140, -80)
    def __init__(self, g0, g1):
        self.b1 = KW('D3a', 'ventaja'); self.b2 = KW('D3b', 'ballenero'); self.sp = KW('D3c', 'sprint'); self.pl = KW('D3c', 'planta')
        self.sc0 = T('D3d'); self.sc1 = KW('D3d', 'después')
        super().__init__('AUS', 'NOR', g0, g1, [(self.b1, 'AUS'), (self.b2, 'NOR'), (self.pl, 'NOR')])
    def pA(self, t): return clamp(0.009 * (t - self.g0) + smooth_keys(t, [(self.b1, 0.26, 1.3), (self.sp, 0.30, 3.0)]), 0, 0.68)
    def pN(self, t): return clamp(0.015 * (t - self.g0) + smooth_keys(t, [(self.b2, 0.3, 1.3), (self.sp, 1.0, self.pl - self.sp)]), 0, 1)
    def pos_m(self, start, p):
        x, y = lonlat_to_m(*start); return (x * (1 - p), y * (1 - p))
    def cam(self, t):
        rot = lerp(100, 60, ease((t - self.g0) / (self.g1 - self.g0)))
        pts = [self.pos_m(self.A0, self.pA(t)), self.pos_m(self.N0, self.pN(t)), (0, 0)]
        if t >= self.sc0 - 0.3: pts.append(self.pos_m(self.S0, self.sq(t)))
        a = math.radians(rot); c, s_ = math.cos(a), math.sin(a)
        R = [(x * c - y * s_, x * s_ + y * c) for x, y in pts]
        xs = [p[0] for p in R]; ys = [p[1] for p in R]
        sx = max(xs) - min(xs); sy = max(ys) - min(ys)
        s = clamp(min(1250 / max(sx, 1e-3), 620 / max(sy, 1e-3)), 10, 34)
        rcx = (max(xs) + min(xs)) / 2; rcy = (max(ys) + min(ys)) / 2 - 70 / s
        cx = rcx * c + rcy * s_; cy = -rcx * s_ + rcy * c
        return drift((cx, cy, s, rot), t, 0.6)
    def sq(self, t): return smooth_keys(t, [(self.sc0, 0.6, self.sc1 - self.sc0 + 0.6)])
    def render(self, t):
        cam = self.cam(t)
        img = draw_map(t, cam, dim=0.08)
        d = ImageDraw.Draw(img)
        # polo
        px, py = to_scr(cam, 0, 0)
        d.ellipse((px - 26, py - 10, px + 26, py + 10), fill=(0, 0, 0, 60))
        for i in range(8):
            d.rectangle((px - 9, py - 140 + i * 17, px + 9, py - 140 + (i + 1) * 17), fill=RED if i % 2 == 0 else WHITE)
        d.ellipse((px - 16, py - 158, px + 16, py - 128), fill=(220, 220, 228), outline=INK, width=3)
        stroke_text(img, px, py - 190, 'POLO SUR', 34, fill=WHITE)
        pos = {}
        for iso, st, pf, col in (('AUS', self.A0, self.pA, COL['AUS']), ('NOR', self.N0, self.pN, COL['NOR'])):
            p = pf(t)
            # rastro
            n = int(40 * p) + 1
            for i in range(n):
                q = p * i / max(1, n - 1)
                x, y = to_scr(cam, *self.pos_m(st, q))
                d.ellipse((x - 5, y - 5, x + 5, y + 5), fill=col)
            x0, y0 = to_scr(cam, *self.pos_m(st, 0)); d.ellipse((x0 - 12, y0 - 12, x0 + 12, y0 + 12), fill=WHITE, outline=col, width=5)
            x, y = to_scr(cam, *self.pos_m(st, p))
            if iso == 'NOR': x -= 110 * ease((p - 0.85) / 0.15)
            hx, hy = px - x, py - y; L_ = math.hypot(hx, hy) or 1; hx, hy = hx / L_, hy / L_
            v = (pf(t + 0.05) - pf(t - 0.05)) * 10
            if p < 0.995: self.dogs(d, x, y, hx, hy, t, clamp(v * 12))
            R = 72
            self.ball(img, iso, x, y - 30, R, t, rot=6 * math.sin(t * 6), shadow=True)
            pos[iso] = (x, y - 30, R)
            km = int(round((90 + st[1]) * 111 * (1 - p), -1))
            if p < 0.995:
                fn, w, h = text_box(f'{km:,} KM'.replace(',', '.'), 26, DARK, WHITE, pad=(14, 6), bw=3)
                scaled(img, x, y + R * 0.75, 1, fn, w, h)
        # bandera noruega en el Polo
        if t >= self.pl:
            k = back((t - self.pl) / 0.5)
            self.flag_pole(img, px + 100, py, 'NOR', t, k)
            burst(img, t, self.pl, px + 100, py - 120, [YEL, WHITE, COL['NOR']], n=36)
            shock_ring(img, t, self.pl, px, py, 320)
        # tienda + Scott
        if t >= self.sc0 - 0.3:
            k = back((t - self.sc0 + 0.3) / 0.5)
            q = self.sq(t)
            x, y = to_scr(cam, *self.pos_m(self.S0, q))
            self.ball(img, 'GBR', x, y - 22, 52 * k, t, mood='sad' if t > self.sc1 else 'angry')
            pos['GBR'] = (x, y - 22, 52)
        return img, pos
    def dogs(self, d, x, y, hx, hy, t, amt):
        for i in range(6):
            row, side = i // 2, (i % 2) * 2 - 1
            dx = x + hx * (95 + row * 46) - hy * side * 18; dy = y + hy * (95 + row * 46) + hx * side * 18
            hop = abs(math.sin(t * 16 + i)) * 6 * (0.3 + amt)
            d.line([(x + hx * 60, y + hy * 60), (dx, dy)], fill=(60, 50, 40), width=2)
            d.ellipse((dx - 13, dy - 8 - hop, dx + 13, dy + 8 - hop), fill=(120, 100, 80), outline=INK, width=2)
            d.ellipse((dx + hx * 12 - 6, dy + hy * 12 - 6 - hop, dx + hx * 12 + 6, dy + hy * 12 + 6 - hop), fill=(90, 74, 60))
    def flag_pole(self, img, x, y, iso, t, k):
        if k <= 0.02: return
        d = ImageDraw.Draw(img)
        h = 210 * k
        d.line([(x, y), (x, y - h)], fill=(90, 70, 50), width=8)
        fl = flag_img(iso).resize((150, 108))
        arr = np.asarray(fl)
        lay = Image.new('RGBA', (170, 150), (0, 0, 0, 0))
        for i in range(0, 150, 6):
            off = int(8 * math.sin(t * 7 - i / 20) * i / 150)
            lay.paste(Image.fromarray(arr[:, i:i + 6]), (i, 20 + off))
        lay = lay.resize((max(1, int(170 * k)), max(1, int(150 * k))))
        img.paste(lay, (int(x), int(y - h - 20 * k)), lay)

# ================================================================ 4 · TIRA Y AFLOJA SOBRE LA GRIETA (NOR vs GBR)
class TugCrevasse(Game):
    def __init__(self, g0, g1):
        self.b1 = KW('D4a', 'tirón'); self.b2 = KW('D4c', 'tira'); self.b3 = KW('D4d', 'tirón'); self.fall = KW('D4d', 'grieta')
        super().__init__('NOR', 'GBR', g0, g1, [(self.b1, 'GBR'), (self.b2, 'NOR'), (self.fall, 'GBR')])
        self.rus = (T('c_RUS1') - 0.4, E('c_RUS1') + 0.4)
    def r_at(self, t):
        return back_keys(t, [(self.b1 - 0.05, 190, 0.55), (self.b2 - 0.05, -30, 0.55), (self.b3, 260, 0.6), (self.fall - 0.35, 470, 0.5)]) + 10 * math.sin(t * 9.1) + 6 * math.sin(t * 15.7)
    def render(self, t):
        img = grad('sky4', (70, 150, 230), (226, 240, 252))
        tile_paste(img, ridge('m4', 2400, 520, 470, 300, (126, 160, 206, 255), snow=(244, 248, 255), seed=21), t * 6, 120)
        d = ImageDraw.Draw(img)
        gnd = grad('gnd4', (246, 250, 255), (206, 222, 242), h=H - 640)
        img.paste(gnd, (0, 640))
        d = ImageDraw.Draw(img)
        for i in range(14):
            yy = 660 + (i * 37) % 400; xx = (i * 523 + 140) % W
            ww = 160 + (i * 71) % 220
            d.arc((xx - ww, yy - 14, xx + ww, yy + 14), 200, 340, fill=(196, 214, 238), width=3)
        # grieta
        cx = 960
        d.polygon([(cx - 120, 640), (cx + 120, 640), (cx + 40, H), (cx - 50, H)], fill=(20, 60, 110))
        d.polygon([(cx - 90, 660), (cx + 90, 660), (cx + 20, H), (cx - 25, H)], fill=(8, 24, 52))
        for i in range(9):
            x = cx - 118 + i * 29
            d.polygon([(x, 640), (x + 18, 640), (x + 9, 640 + 26 + (i % 3) * 14)], fill=(214, 236, 252))
        d.line([(cx - 120, 640), (cx + 120, 640)], fill=(180, 210, 236), width=4)
        r = self.r_at(t)
        Rn, Rg = 110, 110
        xn = cx - 560 + r; xg = cx + 560 + 0.45 * r
        yn = 640 - Rn; yg = 640 - Rg
        rotn = 14 + 4 * math.sin(t * 9); rotg = -14 - 4 * math.sin(t * 9 + 1)
        fallk = clamp((t - self.fall + 0.05) / 1.2)
        if fallk > 0:
            xn = lerp(xn, cx - 5, ease(min(1, fallk * 2))); yn += 900 * fallk ** 2; rotn += 300 * fallk
            xg = min(xg + 90 * eout(fallk), 1690); rotg = lerp(rotg, -40, eout(fallk))
        # RUS asoma de la grieta
        if self.rus[0] <= t <= self.rus[1] + 0.5:
            k = back((t - self.rus[0]) / 0.5) * (1 - ease((t - self.rus[1]) / 0.5))
            self.ball(img, 'RUS', cx, 760 - 120 * k, 85, t, mood='happy', shadow=False)
            d = ImageDraw.Draw(img)
            d.polygon([(cx - 101, 760), (cx + 98, 760), (cx + 40, H), (cx - 50, H)], fill=(20, 60, 110))
            d.polygon([(cx - 70, 760), (cx + 70, 760), (cx + 20, H), (cx - 25, H)], fill=(8, 24, 52))
        # cuerda
        hand_n = (xn + Rn * 0.9, yn + 10); hand_g = (xg - Rg * 0.9, yg + 10)
        slack = 40 * fallk
        pts = []
        for i in range(31):
            u = i / 30
            x = lerp(hand_n[0], hand_g[0], u); y = lerp(hand_n[1], hand_g[1], u) + (8 + slack) * math.sin(math.pi * u) + 4 * math.sin(u * 18 + t * 30) * math.sin(math.pi * u)
            pts.append((x, y))
        d.line(pts, fill=INK, width=14); d.line(pts, fill=(210, 170, 110), width=8)
        mx, my = pts[15]
        d.polygon([(mx, my), (mx - 16, my + 46), (mx + 16, my + 46)], fill=RED, outline=INK)
        # nieve que saltan los pies
        for iso, x, sgn in (('NOR', xn, -1), ('GBR', xg, 1)):
            rnd = random.Random(int(t * 24) + sgn)
            for i in range(10):
                dx = rnd.uniform(0, 120) * sgn; dy = -rnd.uniform(0, 70)
                r_ = rnd.uniform(4, 10)
                d.ellipse((x + dx - r_, 640 + dy - r_, x + dx + r_, 640 + dy + r_), fill=WHITE, outline=(200, 220, 240))
        pos = {}
        if yn < H + Rn: self.ball(img, 'NOR', xn, yn, Rn, t, rot=rotn)
        self.ball(img, 'GBR', xg, yg, Rg, t, rot=rotg)
        pos['NOR'] = (xn, yn, Rn); pos['GBR'] = (xg, yg, Rg); pos['RUS'] = (cx, 680, 85)
        return img, pos

# ================================================================ 5 · CARRERA DE BARCOS POR EL DRAKE (GBR vs CHL)
class ShipRace(Game):
    def __init__(self, g0, g1):
        self.b1 = KW('D5a', 'ventaja'); self.b2 = KW('D5b', 'ozono'); self.close = KW('D5b', 'cerrando')
        self.sink = KW('D5c', 'hunde'); self.dash = T('D5d'); self.save = KW('D5d', 'salva'); self.fin = T('D5r')
        super().__init__('GBR', 'CHL', g0, g1, [(self.b1, 'CHL'), (self.b2, 'GBR'), (self.save, 'CHL')])
        self.v = 200
        self.xend = self.xC(self.save) + 120
    def xG(self, t): return -900 + self.v * (t - self.g0) + 1500 * eout((t - self.b2) / 1.4)
    def xC(self, t): return 300 + self.v * (t - self.g0) + 700 * eout((t - self.b1) / 1.0) + 1100 * eout((t - self.dash) / 1.6)
    def wave(self, x, t, amp=26): return amp * math.sin(x / 210 + t * 1.9) + amp * 0.5 * math.sin(x / 83 - t * 2.7)
    def render(self, t):
        xg, xc = self.xG(t), self.xC(t)
        camx = lerp(xc - 300, (xg + xc) / 2, clamp((t - self.b2) / 1.5) * (1 - clamp((t - self.dash) / 1.2)))
        img = grad('sky5', (40, 48, 66), (120, 136, 156))
        d = ImageDraw.Draw(img)
        # nubes
        for i in range(6):
            cxl = (i * 420 - t * 40 - camx * 0.05) % (W + 600) - 300
            d.ellipse((cxl - 220, 60 + (i % 3) * 50, cxl + 220, 160 + (i % 3) * 50), fill=(70, 78, 96))
        # agujero de ozono
        if t >= self.b2 - 0.2:
            k = back((t - self.b2 + 0.2) / 0.6); sh = 1 - 0.55 * ease((t - self.close) / 2.0)
            r = 190 * k * sh
            lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
            for i in range(6):
                rr = r + 70 - i * 12
                ld.ellipse((1400 - rr, 200 - rr * 0.6, 1400 + rr, 200 + rr * 0.6), outline=(170, 110, 230, 60 + i * 25), width=12)
            ld.ellipse((1400 - r, 200 - r * 0.6, 1400 + r, 200 + r * 0.6), fill=(18, 14, 40, 200))
            img.paste(lay, (0, 0), lay)
            if r > 40: stroke_text(img, 1400, 200, 'O₃' if False else 'OZONO', 40, fill=(220, 190, 255), k=k)
            d = ImageDraw.Draw(img)
        # lluvia
        rnd = random.Random(int(t * 30))
        for i in range(70):
            x = rnd.uniform(0, W); y = rnd.uniform(0, H)
            d.line([(x, y), (x - 18, y + 46)], fill=(150, 165, 185), width=2)
        # meta: costa helada
        sx = self.xend + 700 - camx + 960
        if sx < W + 600:
            d.polygon([(sx, 450), (sx + 140, 380), (sx + 400, 400), (W + 900, 380), (W + 900, 760), (sx - 40, 760)], fill=(232, 242, 252), outline=INK)
            d.polygon([(sx - 40, 760), (sx, 450), (sx + 40, 760)], fill=(196, 222, 244))
        self.sea(d, img, t, camx, 610, (44, 70, 100), 20, False)
        pos = {}
        # GBR (barco grande, carril de atrás)
        x = xg - camx + 960
        y = 610 + self.wave(xg, t, 20); ang = math.degrees(math.atan2(self.wave(xg + 40, t, 20) - self.wave(xg - 40, t, 20), 80))
        self.steamship(img, x, y, ang, t)
        self.ball(img, 'GBR', x - 20, y - 175, 70, t, rot=ang)
        pos['GBR'] = (x - 20, y - 175, 70)
        # Endurance hundiéndose y los 22
        ex = self.xC(self.sink) + 1050
        if t >= self.sink - 2.5:
            sx2 = ex - camx + 960; k = ease((t - self.sink) / 3.0)
            self.endurance(img, sx2, 800 + 160 * k, -20 * k, t)
            dd = ImageDraw.Draw(img)
            for i in range(22):
                hop_t = self.save - 0.6 + i * 0.04
                q = clamp((t - hop_t) / 0.5)
                bx0 = sx2 - 220 + (i % 11) * 30; by0 = 760 + (i // 11) * 26
                tx = xc - camx + 960 - 60 + (i % 11) * 12; ty = 720
                bx = lerp(bx0, tx, q); by = lerp(by0, ty, q) - 120 * math.sin(math.pi * q)
                if q < 1 or True:
                    dd.ellipse((bx - 7, by - 24, bx + 7, by - 10), fill=(250, 220, 190), outline=INK)
                    dd.rectangle((bx - 6, by - 10, bx + 6, by + 6), fill=(60, 60, 70))
            # placas de hielo
            for i in range(7):
                ix = sx2 - 400 + i * 160
                dd.polygon([(ix, 820), (ix + 110, 812), (ix + 130, 836), (ix + 10, 842)], fill=(232, 244, 252), outline=(150, 180, 210))
        self.sea(d, img, t, camx, 820, (34, 58, 88), 28, True, ph=1.3)
        # CHL (Yelcho, carril delantero)
        x = xc - camx + 960
        y = 820 + self.wave(xc, t, 28); ang = math.degrees(math.atan2(self.wave(xc + 40, t, 28) - self.wave(xc - 40, t, 28), 80))
        v = (self.xC(t + 0.03) - self.xC(t - 0.03)) / 0.06
        speed_lines(img, t, x - 160, y - 40, 1, clamp((v - 300) / 700), col=(220, 230, 240))
        self.tug(img, x, y, ang, t)
        self.ball(img, 'CHL', x + 10, y - 150, 66, t, rot=ang)
        pos['CHL'] = (x + 10, y - 150, 66)
        self.foam(img, t, camx)
        return img, pos
    def sea(self, d, img, t, camx, y0, col, amp, front, ph=0.0):
        pts = [(x, y0 + self.wave(x + camx + ph * 300, t, amp)) for x in range(0, W + 20, 20)]
        if front:
            lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
            ld.polygon(pts + [(W, H), (0, H)], fill=col + (235,)); ld.line(pts, fill=(200, 220, 240, 255), width=6)
            img.paste(lay, (0, 0), lay)
        else:
            d.polygon(pts + [(W, H), (0, H)], fill=col); d.line(pts, fill=(150, 175, 200), width=5)
    def foam(self, img, t, camx):
        d = ImageDraw.Draw(img); rnd = random.Random(3)
        for i in range(40):
            x = (rnd.uniform(0, W * 2) - camx * 1.1 - t * 60) % (W + 100) - 50
            y = 870 + rnd.uniform(0, 200)
            d.ellipse((x - 18, y - 4, x + 18, y + 4), fill=(210, 225, 240))
    def rot_poly(self, pts, x, y, ang):
        a = math.radians(ang); c, s = math.cos(a), math.sin(a)
        return [(x + px * c - py * s, y + px * s + py * c) for px, py in pts]
    def steamship(self, img, x, y, ang, t):
        d = ImageDraw.Draw(img)
        hull = self.rot_poly([(-260, -60), (250, -60), (200, 10), (-230, 10)], x, y, ang)
        d.polygon(hull, fill=(30, 32, 40), outline=INK, width=4)
        d.polygon(self.rot_poly([(-250, -60), (240, -60), (236, -48), (-246, -48)], x, y, ang), fill=(180, 40, 40))
        d.polygon(self.rot_poly([(-150, -60), (110, -60), (110, -120), (-150, -120)], x, y, ang), fill=(240, 236, 226), outline=INK, width=3)
        for i in range(6):
            d.ellipse([p for p in self.rot_poly([(-130 + i * 40, -100)], x, y, ang)[0]] * 1 and (lambda q: (q[0] - 8, q[1] - 8, q[0] + 8, q[1] + 8))(self.rot_poly([(-130 + i * 40, -100)], x, y, ang)[0]), fill=(120, 170, 220))
        d.polygon(self.rot_poly([(120, -60), (170, -60), (165, -190), (125, -190)], x, y, ang), fill=(196, 40, 40), outline=INK, width=3)
        d.polygon(self.rot_poly([(125, -190), (165, -190), (165, -170), (125, -170)], x, y, ang), fill=(20, 20, 24))
        top = self.rot_poly([(145, -195)], x, y, ang)[0]
        for i in range(4):
            k = (t * 0.9 + i / 4) % 1; r = 20 + 40 * k
            d.ellipse((top[0] - r - 160 * k, top[1] - r - 90 * k, top[0] + r - 160 * k, top[1] + r - 90 * k), fill=(90, 92, 100))
    def tug(self, img, x, y, ang, t):
        d = ImageDraw.Draw(img)
        d.polygon(self.rot_poly([(-150, -50), (160, -50), (120, 12), (-130, 12)], x, y, ang), fill=(232, 236, 240), outline=INK, width=4)
        d.polygon(self.rot_poly([(-150, -50), (160, -50), (156, -38), (-146, -38)], x, y, ang), fill=(210, 40, 40))
        d.polygon(self.rot_poly([(-60, -50), (70, -50), (70, -100), (-60, -100)], x, y, ang), fill=(210, 50, 40), outline=INK, width=3)
        d.polygon(self.rot_poly([(-130, -50), (-122, -50), (-122, -190), (-130, -190)], x, y, ang), fill=(80, 70, 60))
        fl = self.rot_poly([(-122, -190), (-40, -186 + 6 * math.sin(t * 8)), (-40, -140 + 6 * math.sin(t * 8)), (-122, -144)], x, y, ang)
        d.polygon(fl, fill=(220, 40, 40)); d.polygon(fl[:2] + [((fl[1][0] + fl[2][0]) / 2, (fl[1][1] + fl[2][1]) / 2), ((fl[0][0] + fl[3][0]) / 2, (fl[0][1] + fl[3][1]) / 2)], fill=WHITE)
        stroke_text(img, *self.rot_poly([(10, -24)], x, y, ang)[0], 'YELCHO', 26, fill=INK, stroke=WHITE, sw=3, shadow=False)
    def endurance(self, img, x, y, ang, t):
        d = ImageDraw.Draw(img)
        d.polygon(self.rot_poly([(-200, -50), (200, -50), (160, 10), (-170, 10)], x, y, ang), fill=(70, 50, 40), outline=INK, width=4)
        for mx in (-100, 0, 100):
            d.line(self.rot_poly([(mx, -50), (mx, -260)], x, y, ang), fill=(70, 50, 40), width=8)
            d.line(self.rot_poly([(mx - 50, -200), (mx + 50, -200)], x, y, ang), fill=(70, 50, 40), width=5)
        stroke_text(img, *self.rot_poly([(0, -20)], x, y, ang)[0], 'ENDURANCE', 22, fill=WHITE, sw=3, shadow=False)

# ================================================================ 6 · FINAL: SUMO EN EL ICEBERG QUE SE DERRITE (CHL vs ARG), vista cenital
class IcebergFinal(Game):
    def __init__(self, g0, g1):
        bs = [(KW('D6a', 'orcadas'), 'ARG'), (KW('D6b', 'cuarenta'), 'CHL'), (KW('D6c', 'ocho'), 'ARG'), (KW('D6d', 'primer'), 'CHL')]
        super().__init__('CHL', 'ARG', g0, g1, bs)
        self.bocado = KW('F1', 'bocado'); self.boca = KW('F2', 'boca')
        self.charges = [T('D6a') + 0.1, T('D6b') + 0.1, T('D6c') + 0.1, T('D6d') + 0.1]
        rnd = np.random.default_rng(4)
        self.shape = 1 + 0.06 * np.sin(np.linspace(0, 2 * np.pi, 72, endpoint=False) * 3 + 1) + rnd.normal(0, 0.025, 72)
        if not os.path.exists(D + 'caustic2.png'):
            rng = np.random.default_rng(1)
            fy = np.fft.fftfreq(270)[:, None]; fx = np.fft.fftfreq(480)[None, :]
            acc = np.zeros((270, 480), np.float32)
            for sig, wgt in ((0.012, 1.0), (0.03, 0.45)):
                F = np.fft.fft2(rng.normal(0, 1, (270, 480))) * np.exp(-(fx ** 2 + fy ** 2) / (2 * sig ** 2))
                n = np.real(np.fft.ifft2(F)); n = (n - n.min()) / (n.max() - n.min())
                acc += wgt * (1 - np.abs(2 * n - 1)) ** 3
            acc = (acc - acc.min()) / (acc.max() - acc.min())
            Image.fromarray((acc * 255).astype(np.uint8)).save(D + 'caustic2.png')
        self.caus = np.asarray(Image.open(D + 'caustic2.png'), np.float32) / 255
    def r_ice(self, t):
        return smooth_keys(t, [(bt + 0.1, 470 - 55 * (i + 1), 0.8) for i, (bt, _) in enumerate(self.beats)] + [(self.bocado - 0.5, 210, 1.0)], v0=470)
    def c_at(self, t):
        return back_keys(t, [(self.beats[0][0], 130, 0.55), (self.beats[1][0], -40, 0.55), (self.beats[2][0], 120, 0.55), (self.beats[3][0], 0, 0.55)]) + 8 * math.sin(t * 9.3)
    def sep(self, t):
        s = 0
        for tc in self.charges:
            k = (t - tc) / 0.8
            if 0 <= k < 0.75: s = max(s, 200 * math.sin(math.pi * k) ** 2)
        if t >= self.bocado - 0.3: s = 120 * ease((t - self.bocado + 0.3) / 0.6) * (1 - ease((t - self.boca) / 1.2))
        return s
    def render(self, t):
        sh = (int(t * 7) % 480, int(t * 4) % 270)
        c = np.roll(np.roll(self.caus, sh[0], 1), sh[1], 0)
        c = cv2.resize(c, (W, H))
        base = np.array((18, 70, 130), np.float32); hi = np.array((40, 130, 190), np.float32)
        arr = base + (hi - base) * c[..., None] ** 1.2
        img = Image.fromarray(arr.astype(np.uint8))
        d = ImageDraw.Draw(img)
        cx, cy = 960, 560
        R = self.r_ice(t)
        # ondas alrededor
        for i in range(3):
            k = ((t * 0.4 + i / 3) % 1)
            rr = R + 30 + 260 * k
            lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ImageDraw.Draw(lay).ellipse((cx - rr, cy - rr * 0.92, cx + rr, cy + rr * 0.92), outline=(255, 255, 255, int(120 * (1 - k))), width=5)
            img.paste(lay, (0, 0), lay)
        ang = np.linspace(0, 2 * np.pi, 72, endpoint=False) + 0.05 * t
        pts = [(cx + R * s_ * math.cos(a), cy + R * 0.92 * s_ * math.sin(a)) for a, s_ in zip(ang, self.shape)]
        d.polygon([(x + 10, y + 26) for x, y in pts], fill=(120, 170, 210))
        d.polygon(pts, fill=(238, 246, 255), outline=INK, width=5)
        inner = [(cx + (x - cx) * 0.82, cy + (y - cy) * 0.82 - 6) for x, y in pts]
        d.polygon(inner, fill=(250, 253, 255))
        # trozos que se desprenden en cada golpe
        for i, (bt, _) in enumerate(self.beats):
            dt = t - bt
            if not (0 <= dt <= 4): continue
            rnd = random.Random(i)
            for j in range(4):
                a = rnd.uniform(0, 2 * math.pi); r0 = R + 40
                rr = r0 + 160 * eout(dt / 3); sz = rnd.uniform(26, 48) * (1 - dt / 4)
                px, py = cx + rr * math.cos(a), cy + rr * 0.92 * math.sin(a)
                d.polygon([(px - sz, py), (px, py - sz * 0.7), (px + sz, py - sz * 0.1), (px + sz * 0.4, py + sz * 0.7)], fill=(236, 246, 255), outline=(120, 160, 200))
        # bolitas
        th = 0.18 * t
        ux, uy = math.cos(th), math.sin(th) * 0.5
        c_ = self.c_at(t); sep = self.sep(t); Rb = 110
        pa = (cx + ux * (c_ - Rb - sep / 2), cy + uy * (c_ - Rb - sep / 2) - 40)
        pb = (cx + ux * (c_ + Rb + sep / 2), cy + uy * (c_ + Rb + sep / 2) - 40)
        if t >= self.bocado - 0.3:   # al borde
            pass
        mood_end = None
        if t >= self.boca: mood_end = 'chomp'
        order = sorted([('CHL', pa), ('ARG', pb)], key=lambda q: q[1][1])
        pos = {}
        for iso, (x, y) in order:
            m = mood_end or self.mood(iso, t)
            rot = (8 if iso == 'CHL' else -8) * math.sin(t * 8)
            self.ball(img, iso, x, y, Rb, t, rot=rot, mood=m)
            pos[iso] = (x, y, Rb)
        if t >= self.boca: shock_ring(img, t, self.boca, cx, cy, 500, dur=0.8)
        return img, pos

GAMES_CLS = [SledRace, FloeSumo, PoleRace, TugCrevasse, ShipRace, IcebergFinal]
