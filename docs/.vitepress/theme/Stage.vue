<script setup lang="ts">
// The finale, performed by the page: the letters fall, the gang hops up, then everybody watches the pointer.
import { onBeforeUnmount, onMounted, ref } from 'vue';
import Critter from './Critter.vue';
import type { Who } from './chars';

const CAST: { l: string; color: string; side: string; who: Who; w: number; top?: number; up?: number }[] = [
  { l: 'p', color: '#ff7a59', side: '#b8452a', who: 'pap', w: 0.5, top: 0.717, up: 0.145 },
  { l: 'a', color: '#ffd166', side: '#b98a1f', who: 'ninong', w: 0.5 },
  { l: 'p', color: '#57cc99', side: '#2b8560', who: 'peekaboo', w: 0.36, top: 0.717, up: 0.145 },
  { l: 'e', color: '#9ad0ec', side: '#5288a6', who: 'nerd', w: 0.6 },
  { l: 'r', color: '#ff8fb1', side: '#b94f70', who: 'newt', w: 0.64 },
  { l: 'c', color: '#8b5cf6', side: '#5430ab', who: 'chef', w: 0.54 },
  { l: 'u', color: '#f6c445', side: '#a97f14', who: 'trailblazer', w: 0.6 },
  { l: 't', color: '#4cc9f0', side: '#2283a3', who: 'scrapey', w: 0.58, top: 0.755 },
];
const ORDER = [3, 0, 5, 1, 7, 4, 2, 6];      // letters land out of order, like they were dropped by hand
const cast = ref<InstanceType<typeof Critter>[]>([]);
let timer = 0;
onMounted(() => {
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  let last = -1;
  const next = () => { timer = window.setTimeout(() => {      // now and then, one of them hops
    if (!document.hidden && scrollY < innerHeight) { let i; do i = Math.floor(Math.random() * 8); while (i === last); last = i; cast.value[i]?.hop(16); }
    next();
  }, 3800 + Math.random() * 3000); };
  timer = window.setTimeout(next, 4500);
});
onBeforeUnmount(() => clearTimeout(timer));
</script>
<template>
  <div class="word">
    <span v-for="(c, i) in CAST" :key="i" class="col" :style="{ '--d': `${0.1 + ORDER[i] * 0.085}s`, '--h': `${1.05 + i * 0.13}s`, '--tilt': `${[-9, 6, -5, 8, -7, 5, -6, 9][i]}deg` }">
      <span class="letter" :data-l="c.l" :style="{ '--c': c.color, '--s': c.side, top: `${-(c.up ?? 0)}em` }" aria-hidden="true">{{ c.l }}</span>
      <span class="stand" :style="{ width: `${c.w}em`, bottom: `${c.top ?? 0.572}em` }">
        <span class="squash"><Critter :ref="(r: any) => r && (cast[i] = r)" :who="c.who" /></span>
      </span>
    </span>
  </div>
</template>
<style>
.word { --F: max(112px, min(18.6vw, (100svh - 400px) / 1.9, 290px)); display: flex; justify-content: center; font: 400 var(--F) / 1 'Titan One'; position: relative; }
.word .col { position: relative; display: block; height: 0.72em; }
.word .letter { display: block; line-height: 0.72em; height: 0.72em; position: relative; color: var(--c); transform-origin: 50% 100%;
  -webkit-text-stroke: 0.03em #1b1b1f; paint-order: stroke fill;
  text-shadow: 0.012em 0.012em 0 #1b1b1f, 0.02em 0.018em 0 var(--s), 0.03em 0.026em 0 var(--s), 0.04em 0.034em 0 var(--s), 0.05em 0.042em 0 var(--s), 0.062em 0.052em 0 #1b1b1f;
  animation: drop 1.05s var(--d) both; }
/* the dot-screen shading on the lower half of each letter */
.word .letter::after { content: attr(data-l); position: absolute; left: 0; top: 0; padding-bottom: 0.2em; -webkit-text-stroke: 0; text-shadow: none; color: transparent;
  background: linear-gradient(var(--c) 48%, transparent 78%), radial-gradient(circle, rgb(27 27 31 / 0.3) 30%, transparent 34%) 0 0 / 7px 7px; background-clip: text; -webkit-background-clip: text; }
.word .stand { position: absolute; left: 50%; font-size: 1em; translate: -50% 0; animation: climb 0.78s var(--h) both; }
.word .squash { display: block; transform-origin: 50% 100%; animation: land 0.78s var(--h) both; }
/* Free fall (distance grows with time squared), two dying bounces, the tilt settling as each corner hits. */
@keyframes drop {
  0% { transform: translateY(-105vh) rotate(var(--tilt)); animation-timing-function: cubic-bezier(0.33, 0, 0.67, 0.33); }
  52% { transform: translateY(0) rotate(var(--tilt)); animation-timing-function: cubic-bezier(0.33, 0.67, 0.67, 1); }
  66% { transform: translateY(-9%) rotate(calc(var(--tilt) * -0.35)); animation-timing-function: cubic-bezier(0.33, 0, 0.67, 0.33); }
  80% { transform: translateY(0) rotate(calc(var(--tilt) * -0.2)); animation-timing-function: cubic-bezier(0.33, 0.67, 0.67, 1); }
  88% { transform: translateY(-1.6%) rotate(0); animation-timing-function: cubic-bezier(0.33, 0, 0.67, 0.33); }
  100% { transform: none; }
}
@keyframes climb {
  0%, 20% { transform: translate(-8%, 0.66em); animation-timing-function: cubic-bezier(0.33, 0.67, 0.67, 1); }
  60% { transform: translate(-3%, -0.2em); animation-timing-function: cubic-bezier(0.33, 0, 0.67, 0.33); }
  82%, 100% { transform: none; }
}
@keyframes land {
  0% { transform: none; } 14% { transform: scale(1.12, 0.84); } 34% { transform: scale(0.94, 1.07); } 80% { transform: none; }
  88% { transform: scale(1.16, 0.82); } 100% { transform: none; }
}
@media (max-width: 700px) { .word { --F: 28vw; flex-wrap: wrap; row-gap: 0.95em; padding-inline: 4px; } }
@media (prefers-reduced-motion: reduce) { .word .letter, .word .stand, .word .squash { animation: none; } }
</style>
