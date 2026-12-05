import json, numpy as np, ctypes, subprocess, wave
from scipy.signal import resample_poly
from scipy.fft import dct
SR = 16000; HOP = 160; WIN = 400
lib = ctypes.CDLL('/home/claude/ev/align/libdtw.so')
P = ctypes.POINTER
lib.dtw.argtypes = [P(ctypes.c_float), ctypes.c_int, P(ctypes.c_float), ctypes.c_int, ctypes.c_int, P(ctypes.c_int), P(ctypes.c_int), P(ctypes.c_int), P(ctypes.c_int)]
lib.dtw.restype = ctypes.c_int
def load(p):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-ac', '1', '-ar', str(SR), '-f', 's16le', '-'], capture_output=True, check=True)
    return np.frombuffer(r.stdout, '<i2').astype(np.float32) / 32768
def melfb(n=40, nfft=512):
    hz = lambda m: 700 * (10 ** (m / 2595) - 1); mel = lambda f: 2595 * np.log10(1 + f / 700)
    pts = hz(np.linspace(mel(60), mel(7600), n + 2)); bins = np.floor((nfft + 1) * pts / SR).astype(int)
    fb = np.zeros((n, nfft // 2 + 1))
    for k in range(1, n + 1):
        l, c, r = bins[k - 1], bins[k], bins[k + 1]
        fb[k - 1, l:c] = (np.arange(l, c) - l) / max(1, c - l); fb[k - 1, c:r] = (r - np.arange(c, r)) / max(1, r - c)
    return fb
FB = melfb()
def mfcc(y):
    y = np.append(y[0], y[1:] - 0.97 * y[:-1])
    n = 1 + (len(y) - WIN) // HOP
    idx = np.arange(WIN)[None, :] + HOP * np.arange(n)[:, None]
    fr = y[idx] * np.hamming(WIN)
    ps = np.abs(np.fft.rfft(fr, 512)) ** 2
    e = np.log(ps @ FB.T + 1e-8)
    c = dct(e, type=2, axis=1, norm='ortho')[:, :13]
    c = (c - c.mean(0)) / (c.std(0) + 1e-6)
    return c.astype(np.float32)
def run_dtw(A, B, lo, hi):
    n, m = len(A), len(B); A = np.ascontiguousarray(A); B = np.ascontiguousarray(B)
    lo = np.ascontiguousarray(lo, np.int32); hi = np.ascontiguousarray(hi, np.int32)
    pi = np.zeros(n + m, np.int32); pj = np.zeros(n + m, np.int32)
    f = lambda a, t: a.ctypes.data_as(P(t))
    L = lib.dtw(f(A, ctypes.c_float), n, f(B, ctypes.c_float), m, A.shape[1], f(lo, ctypes.c_int), f(hi, ctypes.c_int), f(pi, ctypes.c_int), f(pj, ctypes.c_int))
    return pi[:L][::-1], pj[:L][::-1]

T = json.load(open('/home/claude/ev/out/timeline.json'))
S = json.load(open('/home/claude/ev/data/script.json'))
kv = load('/home/claude/ev/out/voice.wav')
# referencia: solo líneas del narrador
parts = []; segmap = []; pos = 0.0
GAP = 0.25
for l in T['lines']:
    if S['lines'][l['id']]['voice'] != 'em_alex': continue
    a0, a1 = l['t0'] - 0.03, l['t1'] + 0.05
    seg = kv[int(a0 * SR): int(a1 * SR)]
    segmap.append((l['id'], pos, a0, len(seg) / SR)); parts += [seg, np.zeros(int(GAP * SR), np.float32)]; pos += len(seg) / SR + GAP
ref = np.concatenate(parts)
tgt = load('/home/claude/ev/voz/narr.mp3')
A, B = mfcc(ref), mfcc(tgt); n, m = len(A), len(B)
print('frames', n, m)
# coarse 10x
K = 10
Ac = A[: n // K * K].reshape(-1, K, 13).mean(1); Bc = B[: m // K * K].reshape(-1, K, 13).mean(1)
nc, mc = len(Ac), len(Bc)
pi, pj = run_dtw(Ac, Bc, np.zeros(nc, np.int32), np.full(nc, mc, np.int32))
print('coarse path', len(pi))
# fine band
cj = np.zeros(nc); 
for i in range(nc): cj[i] = pj[pi == i].mean()
cen = np.interp(np.arange(n) / K, np.arange(nc), cj) * K
W = 120
lo = np.clip(cen - W, 0, m - 1).astype(np.int32); hi = np.clip(cen + W, 1, m).astype(np.int32)
lo[0] = 0; hi[-1] = m
lo = np.minimum.accumulate(lo[::-1])[::-1]; hi = np.maximum.accumulate(hi)
pi, pj = run_dtw(A, B, lo, hi)
print('fine path', len(pi), pi[0], pj[0], pi[-1], pj[-1])
fj = np.zeros(n)
for i, j in zip(pi, pj): pass
# media de j por i
cnt = np.bincount(pi, minlength=n); sm = np.bincount(pi, weights=pj, minlength=n)
fj = sm / np.maximum(cnt, 1)
np.save('/home/claude/ev/align/map.npy', fj)
json.dump(segmap, open('/home/claude/ev/align/segmap.json', 'w'))
print('done')
