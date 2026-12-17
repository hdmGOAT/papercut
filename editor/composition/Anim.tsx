// Renders one frame of an animated shot (anim.json): composite the PNG layers through the
// parallax camera at design resolution, then apply the project look (vignette, flicker,
// grain, gamma, fade) and dither to the palette. The canvas is shown scaled up with hard
// pixel edges, so the dither stays crisp. Used by stills and the final render.
import React, { useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react';
import { flushSync } from 'react-dom';
import { AbsoluteFill, cancelRender, continueRender, delayRender } from 'remotion';
import { cameraAt, exposureAt, type Anim, type AnimLayer, type AnimShot, type Look } from '../shared/model.ts';

export type AnimFrameProps = {
  anim: Anim;
  shot: AnimShot;
  time: number; // seconds into the shot
  globalFrame: number; // drives grain "boil", so it doesn't restart at every cut
  fps: number;
  fade?: number; // 0..1, applied before dithering
  urlFor: (src: string) => string;
};

// ---------- image loading (shared across frames and shots) ----------
const images = new Map<string, HTMLImageElement>();
const loading = new Map<string, Promise<void>>();

function load(url: string) {
  if (images.has(url)) return Promise.resolve();
  let p = loading.get(url);
  if (!p) {
    p = new Promise<void>((resolve) => {
      const img = new Image();
      img.crossOrigin = 'anonymous';
      img.onload = () => (images.set(url, img), resolve());
      img.onerror = () => cancelRender(new Error(`anim layer failed to load: ${url}`));
      img.src = url;
    });
    loading.set(url, p);
  }
  return p;
}

// Keep decoded layers bounded: drop the least recently used ones not needed right now.
const MAX_IMAGES = 24;
const lastUsed = new Map<string, number>();
let useClock = 0;
function touch(urls: string[]) {
  for (const u of urls) lastUsed.set(u, ++useClock);
  if (images.size <= MAX_IMAGES) return;
  const keep = new Set(urls);
  const old = [...images.keys()].filter((u) => !keep.has(u)).sort((a, b) => (lastUsed.get(a) ?? 0) - (lastUsed.get(b) ?? 0));
  for (const u of old.slice(0, images.size - MAX_IMAGES)) {
    const img = images.get(u)!;
    images.delete(u);
    loading.delete(u);
    lastUsed.delete(u);
    img.src = '';
  }
}

const layerUrl = (urlFor: (s: string) => string, L: AnimLayer) => urlFor(L.src) + (L.rev ? (urlFor(L.src).includes('?') ? '&' : '?') + 'v=' + L.rev : '');

function useLayerImages(urls: string[]) {
  const key = urls.join('|');
  const missing = urls.some((u) => !images.has(u));
  const [, bump] = useState(0);
  // Hold the frame (in renders) until every layer of this shot is decoded.
  const handle = useMemo(() => (missing ? delayRender(`anim layers ${urls.length}`, { timeoutInMilliseconds: 60000 }) : null), [key]);
  useEffect(() => {
    let live = true;
    Promise.all(urls.map(load)).then(() => {
      touch(urls);
      if (live) flushSync(() => bump((n) => n + 1)); // draw before letting the frame be captured
      if (handle !== null) continueRender(handle);
    });
    return () => void (live = false);
  }, [key]);
  return !urls.some((u) => !images.has(u));
}

// ---------- look helpers (cached per size / setting) ----------
const memo = new Map<string, any>();
function cached<T>(k: string, make: () => T): T {
  if (!memo.has(k)) memo.set(k, make());
  return memo.get(k);
}

function thresholds(w: number, h: number, kind: Look['dither']) {
  return cached(`thr|${w}|${h}|${kind}`, () => {
    let b = [[0, 2], [3, 1]];
    const n = kind === 'bayer4' ? 1 : 2;
    for (let k = 0; k < n; k++) {
      const s = b.length, nb: number[][] = [];
      for (let y = 0; y < s * 2; y++) {
        nb.push([]);
        for (let x = 0; x < s * 2; x++) nb[y].push(4 * b[y % s][x % s] + [[0, 2], [3, 1]][Math.floor(y / s)][Math.floor(x / s)]);
      }
      b = nb;
    }
    const s = b.length, cells = s * s;
    const out = new Float32Array(w * h);
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) out[y * w + x] = (b[y % s][x % s] + 0.5) / cells;
    return out;
  });
}

function vignetteMap(w: number, h: number, amount: number) {
  return cached(`vig|${w}|${h}|${amount}`, () => {
    const out = new Float32Array(w * h);
    for (let y = 0; y < h; y++) {
      const v = (y / (h - 1)) * 2 - 1;
      for (let x = 0; x < w; x++) {
        const u = (x / (w - 1)) * 2 - 1;
        out[y * w + x] = Math.max(0, Math.min(1, 1 - amount * Math.sqrt(u * u * 0.9 + v * v * 1.1) ** 2.4));
      }
    }
    return out;
  });
}

const hexRgb = (h: string) => {
  const m = h.replace('#', '');
  const n = parseInt(m.length === 3 ? m.split('').map((c) => c + c).join('') : m, 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
};

function mulberry(seed: number) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// ---------- the frame ----------
export const AnimFrame: React.FC<AnimFrameProps> = (p) => {
  const { anim, shot, time, globalFrame, fps, fade = 1, urlFor } = p;
  const W = anim.width, H = anim.height;
  const ref = useRef<HTMLCanvasElement>(null);
  const urls = useMemo(() => shot.layers.filter((l) => !l.hidden).map((l) => layerUrl(urlFor, l)), [shot.layers, urlFor]);
  const ready = useLayerImages(urls);

  useLayoutEffect(() => {
    const cv = ref.current;
    if (!cv || !ready) return;
    for (const u of urls) lastUsed.set(u, ++useClock); // what's on screen is never the oldest
    const ctx = cv.getContext('2d', { willReadFrequently: true })!;
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.globalCompositeOperation = 'source-over';
    ctx.globalAlpha = 1;
    ctx.fillStyle = '#000';
    ctx.fillRect(0, 0, W, H);
    ctx.imageSmoothingEnabled = true;
    ctx.imageSmoothingQuality = 'high';
    const cam = cameraAt(shot, time);
    for (const L of shot.layers) {
      if (L.hidden) continue;
      const img = images.get(layerUrl(urlFor, L));
      if (!img) continue;
      const s = 1 + (cam.zoom - 1) * L.depth;
      ctx.setTransform(s, 0, 0, s, W / 2 - s * (W / 2 + L.pad[0] + cam.x * L.depth), H / 2 - s * (H / 2 + L.pad[1] + cam.y * L.depth));
      ctx.globalCompositeOperation = L.blend === 'add' ? 'lighter' : 'source-over';
      ctx.globalAlpha = L.opacity ?? 1;
      ctx.drawImage(img, 0, 0);
    }
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.globalCompositeOperation = 'source-over';
    ctx.globalAlpha = 1;

    // look
    const look = anim.look;
    const frame = ctx.getImageData(0, 0, W, H);
    const d = frame.data;
    const tick = Math.floor((globalFrame * look.boilFps) / fps);
    const rnd = mulberry(1000 + tick * 7919);
    const g = () => (rnd() + rnd() - 1) * 2.449; // ~unit normal
    const gain = exposureAt(shot, time) * (1 + look.flicker * g());
    const vig = vignetteMap(W, H, look.vignette);
    const thr = thresholds(W, H, look.dither);
    const pal = look.palette.map(hexRgb);
    const K = pal.length;
    const gamma = shot.gamma ?? 1;
    const LUT = 1024;
    const curve = cached(`gam|${gamma}`, () => Float32Array.from({ length: LUT + 1 }, (_, i) => (i / LUT) ** gamma));
    const grain = look.grain;
    const smooth = look.dither === 'none';
    const seed = Math.imul(tick + 1, 668265263);
    for (let i = 0, q4 = 0, n = W * H; i < n; i++, q4 += 4) {
      let h = Math.imul(i ^ seed, 374761393);
      h = Math.imul(h ^ (h >>> 13), 1274126177);
      h ^= h >>> 16;
      const noise = ((h & 0xffff) + (h >>> 16)) / 65536 - 1; // triangular, std ~0.41
      let L = (d[q4] / 255) * gain * vig[i] + grain * 2.449 * noise;
      L = L <= 0 ? 0 : L >= 1 ? 1 : L;
      L = curve[(L * LUT) | 0] * fade;
      const qv = L * (K - 1);
      let b = qv | 0;
      if (b > K - 2) b = K - 2;
      const f = qv - b;
      if (smooth) {
        const c0 = pal[b], c1 = pal[b + 1];
        d[q4] = c0[0] + (c1[0] - c0[0]) * f;
        d[q4 + 1] = c0[1] + (c1[1] - c0[1]) * f;
        d[q4 + 2] = c0[2] + (c1[2] - c0[2]) * f;
      } else {
        const c = pal[f > thr[i] ? b + 1 : b];
        d[q4] = c[0];
        d[q4 + 1] = c[1];
        d[q4 + 2] = c[2];
      }
      d[q4 + 3] = 255;
    }
    const specks = Math.floor(rnd() * (look.dust + 1));
    for (let k = 0; k < specks; k++) {
      const x = Math.floor(rnd() * W), y = Math.floor(rnd() * H), s = 1 + Math.floor(rnd() * 2);
      for (let yy = Math.max(0, y - s); yy < Math.min(H, y + s); yy++)
        for (let xx = Math.max(0, x - s); xx < Math.min(W, x + s); xx++) {
          const o = (yy * W + xx) * 4;
          d[o] = pal[0][0]; d[o + 1] = pal[0][1]; d[o + 2] = pal[0][2];
        }
    }
    ctx.putImageData(frame, 0, 0);
  });

  return (
    <AbsoluteFill style={{ background: 'black' }}>
      <canvas ref={ref} width={W} height={H} style={{ width: '100%', height: '100%', imageRendering: 'pixelated' }} />
    </AbsoluteFill>
  );
};
