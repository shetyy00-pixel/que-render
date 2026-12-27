"""Banderas especiales que no están en flag-icons (o variantes): se dibujan aquí y se guardan en data/banderas."""
import sys; sys.path.insert(0, '/home/claude/gem/tools')
import numpy as np, cv2, io, cairosvg
from PIL import Image, ImageDraw
D = '/home/claude/gem/data/banderas/'; F = '/home/claude/qt/data/flags/'
WW, HH = 1200, 900
def src(k): return np.asarray(Image.open(F + k + '_4x3.png').convert('RGB')).copy()
def save(k, a): Image.fromarray(np.asarray(a).astype(np.uint8)).save(D + k + '.png')
def svg(p, w=WW, h=HH): return np.asarray(Image.open(io.BytesIO(cairosvg.svg2png(url=p, output_width=w, output_height=h))).convert('RGB'))
def bands(cols, vert=False, w=None):
    w = w or [1] * len(cols); c = np.cumsum([0] + w) / sum(w); a = np.zeros((HH, WW, 3), np.uint8)
    for i, k in enumerate(cols):
        if vert: a[:, round(c[i] * WW):round(c[i + 1] * WW)] = k
        else: a[round(c[i] * HH):round(c[i + 1] * HH)] = k
    return a
def star(d, cx, cy, r, fill, rot=-90):
    import math; p = [(cx + math.cos(math.radians(rot + 36 * i)) * r * (1 if i % 2 == 0 else .382), cy + math.sin(math.radians(rot + 36 * i)) * r * (1 if i % 2 == 0 else .382)) for i in range(10)]; d.polygon(p, fill=fill)
sv = '/tmp/svg/'
def emblema(base, path, w, h, box, tam):
    """recorta el escudo del svg original (w×h) y lo pega centrado sin deformar"""
    e = svg(path, w, h)[box[1]:box[3], box[0]:box[2]]; k = tam / e.shape[0]; e = cv2.resize(e, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
    a = base.copy(); y, x = (HH - e.shape[0]) // 2, (WW - e.shape[1]) // 2; a[y:y + e.shape[0], x:x + e.shape[1]] = e; return a
save('ro65', emblema(bands([(0, 43, 127), (252, 209, 22), (206, 17, 38)], True), sv + 'Flag_of_Romania_(1965–1989).svg', 1500, 1000, (550, 300, 950, 700), 392))
_p = src('py'); save('py_rev', emblema(bands([tuple(_p[100, 60]), (255, 255, 255), tuple(_p[800, 60])]), sv + 'Flag_of_Paraguay_(reverse).svg', 2400, 1320, (1000, 450, 1400, 870), 285))
# Texas en 4:3 (franja azul de 1/3)
tx = bands([(255, 255, 255), (191, 10, 48)]); tx[:, :400] = (0, 40, 104); im = Image.fromarray(tx); star(ImageDraw.Draw(im), 200, 450, 150, (255, 255, 255)); save('tx', im)
li = src('li'); blue, red = li[850 // 4, 1100], li[800, 1100]; save('li36', bands([tuple(blue), tuple(red)]))
ec = src('ec'); y, b, r = ec[100, 60], ec[560, 60], ec[800, 60]; save('ec_plain', bands([tuple(y), tuple(b), tuple(r)], w=[2, 1, 1]))
save('grancol', bands([tuple(y), tuple(b), tuple(r)]))
mx = src('mx'); save('mx_plain', bands([tuple(mx[450, 60]), (255, 255, 255), tuple(mx[450, 1140])], True))
py = src('py'); save('py_plain', bands([tuple(py[100, 60]), (255, 255, 255), tuple(py[800, 60])]))
# Malí girada = Bolivia sin escudo; Ghana sin estrella
gh = src('gh'); save('gh_plain', bands([tuple(gh[100, 60]), tuple(gh[330, 60]), tuple(gh[800, 60])]))
qa = src('qa'); w_ = np.abs(qa.astype(int) - 255).sum(-1) > 200; q2 = qa.copy(); q2[w_] = (200, 30, 45); save('qa_red', q2)
# Nepal recortada (fondo transparente)
n = src('np'); neg = np.where(n.max(-1) < 12, 255, 0).astype(np.uint8); mk = np.zeros((HH + 2, WW + 2), np.uint8); cv2.floodFill(neg, mk, (WW - 1, 0), 128); cv2.floodFill(neg, mk, (WW - 1, HH - 1), 128)
fuera = neg == 128; al = cv2.GaussianBlur(np.where(cv2.dilate(fuera.astype(np.uint8), np.ones((3, 3))) > 0, 0, 255).astype(np.uint8), (0, 0), 1); Image.fromarray(np.dstack([n, al])).save(D + 'np_cut.png')
n2 = n.copy(); n2[cv2.dilate(fuera.astype(np.uint8), np.ones((3, 3))) > 0] = (205, 0, 30); save('np', n2)
# bandera de Siam del elefante: fondo rojo con silueta de elefante blanco
im = Image.new('RGB', (WW, HH), (165, 25, 49)); d = ImageDraw.Draw(im); W_ = (250, 248, 240)
d.ellipse((360, 300, 800, 590), fill=W_); d.ellipse((690, 230, 900, 470), fill=W_)
d.polygon([(860, 330), (900, 330), (935, 470), (930, 610), (975, 640), (960, 670), (900, 655), (885, 480), (840, 440)], fill=W_)
for x in (400, 500, 640, 730): d.rounded_rectangle((x, 500, x + 72, 700), 16, fill=W_)
d.polygon([(372, 400), (330, 520), (340, 600), (352, 600), (356, 520), (392, 460)], fill=W_); d.ellipse((690, 270, 790, 440), fill=(226, 220, 205)); d.ellipse((828, 312, 846, 330), fill=(40, 20, 20)); d.polygon([(872, 470), (960, 520), (880, 500)], fill=(240, 225, 170)); save('siam', im)
sh = Image.new('RGB', (3 * 260, 5 * 200), 'white')
import os
for i, k in enumerate(sorted(x for x in os.listdir(D))): q = Image.open(D + k).convert('RGBA').resize((240, 180)); sh.paste(q, (i % 3 * 260, i // 3 * 200), q)
sh.save('/tmp/ban.jpg')
