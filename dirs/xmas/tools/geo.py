# Equal Earth projection (units: 1000 * radians-ish), shared by texture builder and renderer
import math, numpy as np
A1, A2, A3, A4 = 1.340264, -0.081106, 0.000893, 0.003796
M_ = math.sqrt(3) / 2
def proj(lon, lat):
    lon = np.radians(np.asarray(lon, np.float64)); lat = np.radians(np.asarray(lat, np.float64))
    th = np.arcsin(M_ * np.sin(lat)); t2 = th * th; t6 = t2 ** 3
    x = 2 * math.sqrt(3) * lon * np.cos(th) / (3 * (9 * A4 * t6 * t2 + 7 * A3 * t6 + 3 * A2 * t2 + A1))
    y = th * (A1 + A2 * t2 + A3 * t6 + A4 * t6 * t2)
    return x * 1000, y * 1000
def inv(x, y):
    x = np.asarray(x, np.float64) / 1000; y = np.asarray(y, np.float64) / 1000
    th = y.copy()
    for _ in range(12):
        t2 = th * th; t6 = t2 ** 3
        f = th * (A1 + A2 * t2 + A3 * t6 + A4 * t6 * t2) - y
        fp = A1 + 3 * A2 * t2 + 7 * A3 * t6 + 9 * A4 * t6 * t2
        th = th - f / fp
    t2 = th * th; t6 = t2 ** 3
    lon = 3 * x * (9 * A4 * t6 * t2 + 7 * A3 * t6 + 3 * A2 * t2 + A1) / (2 * math.sqrt(3) * np.cos(th))
    lat = np.arcsin(np.clip(np.sin(th) / M_, -1, 1))
    return np.degrees(lon), np.degrees(lat)
XM, YM = 2712.0, 1320.0   # texture half extents
