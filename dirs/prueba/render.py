"""Render de prueba para videos-github: 1920x1080, 60 fps. usage: render.py video <out.mp4> [t0 t1]"""
import sys, math, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont
W, H, FPS = 1920, 1080, 60
TOTAL = 90.744
try: F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 90)
except Exception: F = ImageFont.load_default()
def frame(t):
    fi = int(round(t * FPS))
    im = Image.new('RGB', (W, H), (16, 60, 72)); d = ImageDraw.Draw(im)
    x = int((fi % 240) / 240 * (W - 200)); d.rounded_rectangle([x, 760, x + 200, 860], 30, fill=(255, 205, 40))
    d.rectangle([0, H - 30, int(W * t / TOTAL), H], fill=(255, 255, 255))
    d.text((W // 2, 380), '¿Qué Tiene? · prueba GitHub', font=F, fill='white', anchor='mm')
    d.text((W // 2, 540), f'fotograma {fi}  ·  {t:6.2f} s', font=F, fill=(255, 205, 40), anchor='mm')
    return np.asarray(im)
if __name__ == '__main__' and sys.argv[1] == 'video':
    out = sys.argv[2]
    f0 = int(float(sys.argv[3]) * FPS) if len(sys.argv) > 3 else 0
    f1 = int(float(sys.argv[4]) * FPS) if len(sys.argv) > 4 else int(math.ceil(TOTAL * FPS))
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-preset', 'medium', '-crf', '10', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    for fi in range(f0, f1): p.stdin.write(frame(fi / FPS).tobytes())
    p.stdin.close(); p.wait()
