"""Proyección Equal Earth (igual área: los tamaños de los países son reales)."""
import numpy as np
A1, A2, A3, A4 = 1.340264, -0.081106, 0.000893, 0.003796
M = np.sqrt(3) / 2
FLAT = 1   # 1 = Equal Earth aplanada: x lineal con la longitud (lados rectos, sin esquinas vacías)
def fwd(lon, lat):
    lam = np.radians(lon); phi = np.radians(lat)
    th = np.arcsin(M * np.sin(phi)); t2 = th * th; t6 = t2 ** 3
    x = lam * np.cos(th) / (M * (A1 + 3 * A2 * t2 + t6 * (7 * A3 + 9 * A4 * t2)))
    y = th * (A1 + A2 * t2 + t6 * (A3 + A4 * t2))
    if FLAT: x = lam / (M * A1)
    return x, y
def inv(x, y):
    th = np.array(y, dtype=np.float64).copy()
    for _ in range(12):
        t2 = th * th; t6 = t2 ** 3
        fy = th * (A1 + A2 * t2 + t6 * (A3 + A4 * t2)) - y
        fpy = A1 + 3 * A2 * t2 + t6 * (7 * A3 + 9 * A4 * t2)
        th = th - fy / fpy
    t2 = th * th; t6 = t2 ** 3
    lam = M * x * (A1 + 3 * A2 * t2 + t6 * (7 * A3 + 9 * A4 * t2)) / np.cos(th)
    if FLAT: lam = np.asarray(x, np.float64) * M * A1
    phi = np.arcsin(np.clip(np.sin(th) / M, -1, 1))
    return np.degrees(lam), np.degrees(phi)
XMAX = float(fwd(180, 0)[0]); YMAX = float(fwd(0, 90)[1])
W = 20000
S = W / (2 * XMAX)            # px por unidad
H = int(round(2 * YMAX * S))
def to_px(lon, lat):
    x, y = fwd(np.asarray(lon, float), np.asarray(lat, float))
    return (x + XMAX) * S, (YMAX - y) * S
def from_px(px, py):
    return inv(px / S - XMAX, YMAX - py / S)
