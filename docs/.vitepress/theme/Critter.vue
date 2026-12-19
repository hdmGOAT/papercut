<script setup lang="ts">
// One of the gang. Looks at the pointer, blinks, and hops with a chirp when clicked.
import { computed, onBeforeUnmount, onMounted, ref } from 'vue';
import { body, CHARS, type Who } from './chars';
import { play, SLOT, warm } from './sound';
import { watchPointer } from './gaze';

const props = defineProps<{ who: Who; flip?: boolean; quiet?: boolean }>();
const spec = computed(() => CHARS[props.who]), el = ref<HTMLElement>(), jump = ref<HTMLElement>();
const happy = ref(false), blink = ref(false);
const calm = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
let timers: number[] = [], stopGaze = () => {};
const later = (f: () => void, ms: number) => timers.push(window.setTimeout(f, ms));

// A real arc: up slowing, down speeding, squash on landing (wider and shorter, never sinking).
function hop(height = 34) {
  if (calm() || !jump.value) return 0;
  const up = 'cubic-bezier(.33,.67,.67,1)', down = 'cubic-bezier(.33,0,.67,.33)', T = 620;
  jump.value.animate([
    { transform: 'none', offset: 0, easing: 'ease-out' },
    { transform: 'scale(1.1,.86)', offset: 0.16, easing: up },
    { transform: `translateY(-${height}%) scale(.96,1.05)`, offset: 0.46, easing: down },
    { transform: 'none', offset: 0.74, easing: 'ease-out' },
    { transform: 'scale(1.14,.84)', offset: 0.82, easing: 'ease-in-out' },
    { transform: 'none', offset: 1 },
  ], { duration: T });
  return T * 0.74;
}
function poke() {
  happy.value = true;
  later(() => (happy.value = false), 1100);
  void play(spec.value.voice);
  const land = hop();
  if (land) void play(SLOT.land, land / 1000, 0.6);
}
defineExpose({ hop });
onMounted(() => {
  stopGaze = watchPointer(el.value!);
  if (calm()) return;
  const next = () => later(() => { blink.value = true; later(() => (blink.value = false), 130); next(); }, 2200 + Math.random() * 5200);
  next();
});
onBeforeUnmount(() => { timers.forEach(clearTimeout); stopGaze(); });
</script>
<template>
  <button ref="el" type="button" class="critter" :class="{ flip, happy, blink }" :aria-label="`${spec.name}: say hello`" @pointerenter="warm" @click="poke">
    <span ref="jump" class="jump">
      <svg :viewBox="spec.box.join(' ')" aria-hidden="true">
        <g v-html="body(spec)" />
        <g v-for="([x, y, r], i) in spec.eyes" :key="i" :transform="`translate(${x} ${y})`">
          <g class="open">
            <circle :r="r" fill="#fff" stroke="#1b1b1f" stroke-width="2" />
            <g class="pupil" :style="{ '--r': r }"><circle :r="r * 0.58" fill="#1b1b1f" /><circle :cx="r * 0.2" :cy="-r * 0.22" :r="r * 0.2" fill="#fff" /></g>
          </g>
          <path class="shut" :d="`M${-r * 0.8} ${r * 0.1}Q0 ${-r * 0.7} ${r * 0.8} ${r * 0.1}`" />
        </g>
      </svg>
    </span>
  </button>
</template>
<style>
.critter { display: block; padding: 0; background: none; border: 0; cursor: pointer; -webkit-tap-highlight-color: transparent; }
.critter .jump { display: block; transform-origin: 50% 100%; }
.critter svg { display: block; width: 100%; height: auto; overflow: visible; }
.critter.flip svg { transform: scaleX(-1); }
.critter .fill { transform: translate(1.6px, -1.2px); }
.critter .line { stroke: #1b1b1f; stroke-width: 2.6; stroke-linejoin: round; }
.critter .shade { fill: url(#pc-shade); }
.critter .pupil { transform: translate(calc(var(--ex, 0) * var(--r) * 0.36px), calc(var(--ey, 0) * var(--r) * 0.36px)); }
.critter.flip .pupil { transform: translate(calc(var(--ex, 0) * var(--r) * -0.36px), calc(var(--ey, 0) * var(--r) * 0.36px)); }
.critter .shut { fill: none; stroke: #1b1b1f; stroke-width: 3; stroke-linecap: round; visibility: hidden; }
.critter.blink .open, .critter.happy .open { visibility: hidden; }
.critter.blink .shut, .critter.happy .shut { visibility: visible; }
.critter:focus-visible { outline: 3px solid #ffd166; outline-offset: 4px; }
</style>
