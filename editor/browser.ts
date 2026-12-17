// The slow part, so it only runs on a cache miss: captions, slates and animated shots drawn
// in headless Chrome. One browser is shared and only opened when something is missing.
import fs from 'node:fs';
import fsp from 'node:fs/promises';
import path from 'node:path';
import { bundle } from '@remotion/bundler';
import { openBrowser, renderMedia, renderStill, selectComposition } from '@remotion/renderer';
import { hash, pool, ROOT, serveMedia } from './project.ts';
import type { AnimProps, CardProps } from './composition/Main.tsx';

const SOURCES = ['editor/composition/Main.tsx', 'editor/composition/Anim.tsx', 'editor/composition/index.tsx', 'editor/shared/model.ts', 'package-lock.json'];
// Part of every cache key here, so changing the caption style or the look redraws things.
export const compositionRev = hash(SOURCES.map((f) => fs.readFileSync(path.join(ROOT, f), 'utf8')));

export type CardJob = { out: string; props: CardProps };
export type AnimJob = { out: string; props: Omit<AnimProps, 'mediaBase'> };

async function bundled() {
  const dir = path.join(ROOT, '.cache', 'bundle', compositionRev);
  if (!fs.existsSync(path.join(dir, 'index.html'))) {
    await fsp.rm(path.dirname(dir), { recursive: true, force: true });
    await bundle({ entryPoint: path.join(ROOT, 'editor/composition/index.tsx'), outDir: dir });
  }
  return dir;
}

export async function draw(project: string, cards: CardJob[], anims: AnimJob[]) {
  if (!cards.length && !anims.length) return;
  const serveUrl = await bundled();
  const puppeteerInstance = await openBrowser('chrome');
  const { server, mediaBase } = await serveMedia(project);
  try {
    if (cards.length) {
      const base = await selectComposition({ serveUrl, puppeteerInstance, id: 'Card', inputProps: cards[0].props });
      await pool(6, cards, async ({ out, props }) => {
        const tmp = out + '.part.png';
        await renderStill({ composition: { ...base, props }, serveUrl, puppeteerInstance, inputProps: props, output: tmp, imageFormat: 'png' });
        await fsp.rename(tmp, out);
      });
    }
    for (const { out, props } of anims) {
      const inputProps = { ...props, mediaBase };
      const composition = await selectComposition({ serveUrl, puppeteerInstance, id: 'Anim', inputProps });
      const tmp = out + '.part.mp4';
      // Near-lossless and full colour resolution, at the art's own size: the dither survives.
      await renderMedia({
        composition, serveUrl, puppeteerInstance, inputProps, outputLocation: tmp, concurrency: 6,
        codec: 'h264', crf: 1, imageFormat: 'png', pixelFormat: 'yuv444p', colorSpace: 'bt709', muted: true,
      });
      await fsp.rename(tmp, out);
    }
  } finally {
    server.close();
    await puppeteerInstance.close({ silent: true });
  }
}
