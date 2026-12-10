"""Cortes limpios: busca tramos de silencio reales entre frases."""
import numpy as np
def silences(A, SR, th_db=-52, min_ms=70):
    hop = SR // 200  # 5 ms
    e = np.sqrt(np.convolve(A ** 2, np.ones(hop) / hop, 'same')[::hop] + 1e-12)
    q = 20 * np.log10(e) < th_db
    runs = []; i = 0; n = len(q)
    while i < n:
        if q[i]:
            j = i
            while j < n and q[j]: j += 1
            if (j - i) * 5 >= min_ms: runs.append((i * 0.005, j * 0.005))
            i = j
        else: i += 1
    return runs
def best_cut(runs, lo, hi, target):
    """silencio entre lo y hi más cercano a target (por su final); devuelve (ini, fin) o None"""
    c = [(s, e) for s, e in runs if e > lo and s < hi]
    if not c: return None
    return min(c, key=lambda r: (abs(min(r[1], hi) - target) - 0.3 * min(r[1] - r[0], 0.4)))
def trim(seg, SR, th_db=-50, pre=0.035, post=0.09):
    th = 10 ** (th_db / 20); env = np.abs(seg)
    hop = SR // 200; e = np.sqrt(np.convolve(seg ** 2, np.ones(hop) / hop, 'same') + 1e-12)
    idx = np.where(e > th)[0]
    if not len(idx): return seg, 0
    s0 = max(0, idx[0] - int(pre * SR)); s1 = min(len(seg), idx[-1] + int(post * SR))
    out = seg[s0:s1].copy()
    fi, fo = int(0.006 * SR), int(0.025 * SR)
    out[:fi] *= np.linspace(0, 1, fi); out[-fo:] *= np.linspace(1, 0, fo)
    return out, s0
