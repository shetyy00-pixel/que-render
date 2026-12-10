// Fondo de relieve (océano turquesa + tierras verdes/desierto) en la MISMA proyección que geo.json
// (Natural Earth I: x = X*1000+2736, y = -Y*1000+1340). Se genera con make_ne1_tiles.py.
//   public/relief/world.jpg  -> nivel 0, 1 px por unidad (mundo entero, siempre cargado)
//   public/relief/1/x_y.jpg  -> nivel 1, 2 px por unidad, teselas de 1024
//   public/relief/2/x_y.jpg  -> nivel 2, 4 px por unidad, teselas de 1024 (zoom fuerte)
// Las teselas se cargan bajo demanda: drawRelief dibuja lo que ya hay y apunta lo que falta en MISSING;
// el componente llama a loadMissing() justo después de dibujar (con delayRender) y vuelve a pintar.
import {staticFile} from 'remotion';

export const RX0 = -420, RY0 = -300, RX1 = 5892, RY1 = 2980, RTILE = 1024;
const PPU = [1, 2, 4];
export const RBG = '#0060aa';
export const FILL_A = 0.72; // opacidad del color de categoría sobre el relieve

let WORLD: HTMLImageElement | null = null;
const CACHE = new Map<string, HTMLImageElement>();
const LOADING = new Map<string, Promise<void>>();
const MISSING = new Set<string>();
const MAXC = 90;

function loadImg(key: string, src: string): Promise<void> {
  if (CACHE.has(key)) return Promise.resolve();
  if (LOADING.has(key)) return LOADING.get(key)!;
  const p = new Promise<void>((res) => {
    const im = new Image();
    im.onload = () => {
      im.decode().catch(() => null).then(() => {
        CACHE.set(key, im); LOADING.delete(key);
        if (CACHE.size > MAXC) { const k0 = CACHE.keys().next().value; if (k0) CACHE.delete(k0); }
        res();
      });
    };
    im.onerror = () => { LOADING.delete(key); res(); };
    im.src = staticFile(`relief/${key}.jpg`);
  });
  LOADING.set(key, p);
  return p;
}

export function loadReliefBase(): Promise<void> {
  return new Promise((res) => {
    const im = new Image();
    im.onload = () => { im.decode().catch(() => null).then(() => { WORLD = im; res(); }); };
    im.onerror = () => res();
    im.src = staticFile('relief/world.jpg');
  });
}

export const reliefLevel = (s: number) => (s < 1.05 ? 0 : s < 2.1 ? 1 : 2);

// Pinta el relieve con la transformación de MUNDO ya puesta en ctx (escala s, centro cx,cy, lienzo w x h).
export function drawReliefWorld(ctx: CanvasRenderingContext2D, cx: number, cy: number, s: number, w: number, h: number) {
  ctx.imageSmoothingEnabled = true; (ctx as any).imageSmoothingQuality = 'high';
  if (WORLD) ctx.drawImage(WORLD, RX0, RY0, RX1 - RX0, RY1 - RY0);
  const L = reliefLevel(s); if (L === 0) return;
  const ppu = PPU[L], span = RTILE / ppu;
  const nx = Math.ceil(((RX1 - RX0) * ppu) / RTILE), ny = Math.ceil(((RY1 - RY0) * ppu) / RTILE);
  const vx0 = cx - w / 2 / s, vx1 = cx + w / 2 / s, vy0 = cy - h / 2 / s, vy1 = cy + h / 2 / s;
  const tx0 = Math.max(0, Math.floor((vx0 - RX0) / span)), tx1 = Math.min(nx - 1, Math.floor((vx1 - RX0) / span));
  const ty0 = Math.max(0, Math.floor((vy0 - RY0) / span)), ty1 = Math.min(ny - 1, Math.floor((vy1 - RY0) / span));
  for (let ty = ty0; ty <= ty1; ty++) for (let tx = tx0; tx <= tx1; tx++) {
    const key = `${L}/${tx}_${ty}`; const im = CACHE.get(key);
    if (!im) { MISSING.add(key); continue; }
    // +0.5 px de solape para que no se vean juntas entre teselas
    const ov = 0.5 / s;
    ctx.drawImage(im, RX0 + tx * span, RY0 + ty * span, (im.naturalWidth / ppu) + ov, (im.naturalHeight / ppu) + ov);
  }
}

// Fondo completo: color de fondo + relieve. Deja la transformación de mundo puesta.
export function drawRelief(ctx: CanvasRenderingContext2D, cx: number, cy: number, s: number, w: number, h: number) {
  ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.fillStyle = RBG; ctx.fillRect(0, 0, w, h);
  ctx.setTransform(s, 0, 0, s, w / 2 - cx * s, h / 2 - cy * s);
  drawReliefWorld(ctx, cx, cy, s, w, h);
}

// Carga las teselas que faltaron en el último dibujo. Devuelve null si no faltaba ninguna.
export function loadMissing(): Promise<void> | null {
  if (!MISSING.size) return null;
  const keys = [...MISSING]; MISSING.clear();
  return Promise.all(keys.map((k) => loadImg(k, k))).then(() => undefined);
}
