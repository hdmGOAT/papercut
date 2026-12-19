<script setup lang="ts">
// The hello example with its real cue file under it: each mark lights as its sound plays.
import { onBeforeUnmount, onMounted, ref } from 'vue';
import { withBase } from 'vitepress';
import cues from '../../media/hello.cues.json';

const LENGTH = 6, WHO = [{ id: 'a', name: 'Ball' }, { id: 'b', name: 'Block' }];
const video = ref<HTMLVideoElement>(), now = ref(0), playing = ref(false);
let raf = 0;
const tick = () => { now.value = video.value?.currentTime ?? 0; raf = requestAnimationFrame(tick); };
const start = () => { playing.value = true; cancelAnimationFrame(raf); tick(); };
const stop = () => { playing.value = false; cancelAnimationFrame(raf); now.value = video.value?.currentTime ?? 0; };
const toggle = () => (video.value!.paused ? video.value!.play() : video.value!.pause());
const seek = (e: Event) => { video.value!.currentTime = now.value = +(e.target as HTMLInputElement).value; };
const lit = (t: number) => now.value >= t && now.value < t + 0.22 && now.value > 0;
// The poster waits until it's nearly on screen; the clip itself waits for Play.
const near = ref(false);
let io: IntersectionObserver | undefined;
onMounted(() => { io = new IntersectionObserver(([e]) => { if (e.isIntersecting) { near.value = true; io!.disconnect(); } }, { rootMargin: '600px' }); io.observe(video.value!); });
onBeforeUnmount(() => { cancelAnimationFrame(raf); io?.disconnect(); });
</script>
<template>
  <figure class="cue">
    <div class="screen">
      <video ref="video" :src="withBase('/hello.mp4')" :poster="near ? withBase('/hello.webp') : undefined" playsinline preload="none"
        aria-label="A ball hops over to a block, they greet each other, and the ball bumps the block"
        @play="start" @pause="stop" @ended="stop" @click="toggle" />
      <button type="button" :class="{ playing }" @click="toggle">{{ playing ? 'Pause' : 'Play with sound' }}</button>
    </div>
    <div class="lanes">
      <div v-for="w in WHO" :key="w.id" class="lane" :class="w.id">
        <span class="who">{{ w.name }}</span>
        <div class="track" aria-hidden="true">
          <template v-for="(c, i) in cues" :key="i">
            <i v-if="c[1] === w.id" :class="[c[2], { lit: lit(+c[0]) }]" :style="{ left: `${(+c[0] / LENGTH) * 100}%` }" />
          </template>
        </div>
      </div>
      <div class="lane">
        <span class="who">{{ now.toFixed(2) }} s</span>
        <input type="range" min="0" :max="LENGTH" step="0.01" :value="now" aria-label="Position in the clip" @input="seek" />
      </div>
    </div>
    <figcaption><span class="key hop" /> hop <span class="key land" /> land <span class="key bump" /> bump</figcaption>
  </figure>
</template>
<style scoped>
.cue { margin: 0; background: var(--pc-sheet); border: 2px solid var(--pc-ink); }
.screen { position: relative; }
video { display: block; width: 100%; aspect-ratio: 16 / 9; border-radius: 0; cursor: pointer; }
button { position: absolute; left: 16px; bottom: 16px; padding: 10px 18px; background: #1b1d2a; color: #fff; font-weight: 600; transition: opacity 0.2s; }
button:hover { background: #c2321b; }
button.playing { opacity: 0; }
.screen:hover button.playing, button.playing:focus-visible { opacity: 1; }
.lanes { border-top: 1.5px solid var(--pc-ink); padding: 12px 20px 4px; }
.lane { display: grid; grid-template-columns: 64px 1fr; align-items: center; height: 34px; }
.who { font-size: 13px; color: var(--pc-soft); font-variant-numeric: tabular-nums; }
.track { position: relative; height: 100%; background: linear-gradient(var(--pc-dots), var(--pc-dots)) center / 100% 1px no-repeat; }
.track i, .key { --c: var(--pc-ball); box-sizing: border-box; border: 1.5px solid var(--pc-ink); background: var(--pc-sheet); }
.track i { position: absolute; top: 50%; width: 12px; height: 12px; margin: -6px 0 0 -6px; border-radius: 50%; }
.b i { --c: var(--pc-block); }
.track i.land, .key.land { background: var(--c); }
.track i.bump, .key.bump { background: var(--pc-pen); border-radius: 0; }
.track i.bump { width: 8px; height: 26px; margin: -13px 0 0 -4px; }
.track i.lit { box-shadow: 0 0 0 5px var(--pc-pen); z-index: 1; }
input { width: calc(100% + 16px); margin: 0 -8px; accent-color: var(--pc-pen); }
figcaption { display: flex; align-items: center; gap: 6px; padding: 4px 20px 14px 84px; font-size: 13px; color: var(--pc-soft); }
.key { width: 11px; height: 11px; border-radius: 50%; }
.key:not(:first-child) { margin-left: 14px; }
.key.bump { width: 7px; border-radius: 0; }
</style>
