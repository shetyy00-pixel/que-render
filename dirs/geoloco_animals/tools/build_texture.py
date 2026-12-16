# GeoCrazy map texture: Natural Earth I relief (NE1_LR_LC_SR_W) reprojected to Equal Earth,
# graded like the Antarctica video, dark navy ocean with a soft coastal glow.
import sys, math, json, numpy as np, cv2
sys.argv = ['x']; sys.path.insert(0, '/home/claude/geoloco_animals/tools')
import render as R
SRC = '/home/claude/nvkelso/natural-earth-raster/10m_rasters/NE1_LR_LC_SR_W/NE1_LR_LC_SR_W.tif'
ne = cv2.imread(SRC, cv2.IMREAD_COLOR)[:, :, ::-1].copy(); HH, WW = ne.shape[:2]; print('src', ne.shape)
A1, A2, A3, A4 = R.A1, R.A2, R.A3, R.A4; M_ = R.M_
XM, YM = 2712.0, 1320.0
def inv(x, y):
    x = x / 1000; y = y / 1000
    th = y.copy()
    for _ in range(8):
        t2 = th * th; t6 = t2 ** 3
        f = th * (A1 + A2 * t2 + A3 * t6 + A4 * t6 * t2) - y
        fp = A1 + 3 * A2 * t2 + 7 * A3 * t6 + 9 * A4 * t6 * t2
        th = th - f / fp
    t2 = th * th; t6 = t2 ** 3
    lon = 3 * x * (9 * A4 * t6 * t2 + 7 * A3 * t6 + 3 * A2 * t2 + A1) / (2 * math.sqrt(3) * np.cos(th))
    lat = np.arcsin(np.clip(np.sin(th) / M_, -1, 1))
    return np.degrees(lon), np.degrees(lat)
def grade(rgb):
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV).astype(np.float32)
    hsv[..., 1] *= 1.55; hsv[..., 2] *= 0.86
    return cv2.cvtColor(np.clip(hsv, 0, 255).astype(np.uint8), cv2.COLOR_HSV2RGB)
OCEAN = np.array([22, 62, 104], np.float32)
def build(upp, name, q):
    w, h = int(2 * XM / upp), int(2 * YM / upp)
    out = np.empty((h, w, 3), np.uint8)
    for i in range(0, h, 512):
        ys = YM - (np.arange(i, min(h, i + 512)) + 0.5) * upp
        xs = -XM + (np.arange(w) + 0.5) * upp
        X, Y = np.meshgrid(xs, ys)
        lon, lat = inv(X, Y)
        mx = ((lon + 180) / 360 * WW - 0.5).astype(np.float32); my = ((90 - lat) / 180 * HH - 0.5).astype(np.float32)
        out[i:i + 512] = cv2.remap(ne, mx, my, cv2.INTER_AREA if upp > 0.6 else cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    if upp > 0.6:   # downsample properly: build from the fine level instead
        pass
    m = np.zeros((h, w), np.uint8)
    pl = [np.round(np.c_[(P['p'][:, 0] + XM) / upp, (YM - P['p'][:, 1]) / upp] * 8).astype(np.int32) for P in R.POLYS]
    cv2.fillPoly(m, pl, 255, cv2.LINE_AA, shift=3)
    mm = m.astype(np.float32) / 255
    glow = cv2.resize(cv2.GaussianBlur(cv2.resize(mm, (w // 4, h // 4), interpolation=cv2.INTER_AREA), (0, 0), 22 / upp / 4), (w, h))
    land = grade(out).astype(np.float32)
    a = mm[..., None]
    res = land * a + (OCEAN + glow[..., None] * np.array([28, 40, 48], np.float32)) * (1 - a)
    res = np.clip(res, 0, 255).astype(np.uint8)
    cv2.imwrite(f'/home/claude/geoloco_animals/data/{name}.jpg', res[:, :, ::-1], [cv2.IMWRITE_JPEG_QUALITY, q])
    print(name, res.shape)
build(0.34, 'tex_near', 92)
near = cv2.imread('/home/claude/geoloco_animals/data/tex_near.jpg')
f = cv2.resize(near, (int(2 * XM / 1.36), int(2 * YM / 1.36)), interpolation=cv2.INTER_AREA)
cv2.imwrite('/home/claude/geoloco_animals/data/tex_far.jpg', f, [cv2.IMWRITE_JPEG_QUALITY, 94]); print('far', f.shape)
