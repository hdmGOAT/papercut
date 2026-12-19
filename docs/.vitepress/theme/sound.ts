// One small file with every chirp and touch, made by tools/audio/foley.py. Loaded the first time someone
// points at a character, played only when they click.
import { withBase } from 'vitepress';
let ctx: AudioContext | undefined, clip: Promise<AudioBuffer> | undefined, data: Promise<ArrayBuffer> | undefined;
export const SLOT = { land: 8, bump: 9, stamp: 10 };
export const warm = () => void (data ??= fetch(withBase('/voices.mp3')).then((r) => r.arrayBuffer()).catch(() => ((data = undefined), new ArrayBuffer(0))));
export async function play(slot: number, when = 0, gain = 1) {
  warm();
  ctx ??= new AudioContext();
  if (ctx.state === 'suspended') void ctx.resume();
  const t = ctx.currentTime + when;
  clip ??= data!.then((d) => ctx!.decodeAudioData(d.slice(0)));
  const buf = await clip.catch(() => ((clip = undefined), undefined));
  if (!buf) return;
  const src = ctx.createBufferSource(), vol = ctx.createGain();
  src.buffer = buf; vol.gain.value = gain;
  src.connect(vol).connect(ctx.destination);
  src.start(Math.max(t, ctx.currentTime), slot * 0.6 + 0.03, 0.56);
}
