<script setup lang="ts">
// One big sheet of paper and a travelling camera: scrolling moves the camera, the pen line draws itself
// from clip to clip, and Pap follows it. Without motion (or JavaScript) it's an ordinary list of clips.
import { onBeforeUnmount, onMounted, ref } from 'vue';
import Film from './Film.vue';
import Critter from './Critter.vue';

const W = 4100, H = 2700, CLIP = 1000;
const STOPS = [
  { id: 'peekaboo', x: 760, y: 720, r: -2.4, title: 'Characters that act', text: 'Hops that squash on landing, glances, greetings, and the odd jump scare.', alt: 'A one-eyed cabinet startles two round characters', friend: 'peekaboo', fx: 1310, fy: 1010, fw: 135 },
  { id: 'jeepney', x: 2420, y: 560, r: 1.8, title: '3D worlds and a moving camera', text: 'Practical lights, time of day, a camera that rides along.', alt: 'A character rides on a jeepney down a colourful street at dusk', friend: 'ninong', fx: 1690, fy: 850, fw: 180 },
  { id: 'velocity', x: 3340, y: 1760, r: -1.6, title: '2D and 3D in one space', text: 'A wire races across a dotted map and landmarks fold up out of the paper.', alt: 'A red wire races across a dotted map to a grandfather clock', friend: 'newt', fx: 2570, fy: 2050, fw: 240 },
  { id: 'noir', x: 1500, y: 1960, r: 2.2, title: 'Painted 2D', text: 'People, light through blinds, dust, a city at night, all painted from code.', alt: 'Two speakers on a dark stage, a silhouette reading a newspaper, a figure watching a wall of lights', friend: 'nerd', fx: 740, fy: 2250, fw: 215 },
] as const;
// Where Pap waits at each stop, and the pen line between them.
const LINES = [
  'M-200 1420C200 1560 760 1330 1140 1160',
  'M1140 1160C1500 1020 1500 1420 1900 1300S2400 1020 2800 1000',
  'M2800 1000C3300 990 4050 900 4060 1400S4020 2130 3720 2200',
  'M3720 2200C3300 2330 2900 2560 2500 2480S2150 2380 1880 2400',
  'M1880 2400C1740 2400 1760 2540 1960 2560S2900 2600 3300 2520 3700 2440 3900 2440',
];
const root = ref<HTMLElement>(), world = ref<HTMLElement>(), pap = ref<HTMLElement>(), live = ref(false), focus = ref(0), paths = ref<SVGPathElement[]>([]);
let raf = 0, at = -1, views: { x: number; y: number; s: number; r: number }[] = [], lens: number[] = [], drawn: number[] = [], io: IntersectionObserver | undefined, on = false;
// Slower over a clip, quicker between clips, but never stopped: every notch of scroll moves the camera.
const ease = (t: number) => t * 0.45 + t * t * (3 - 2 * t) * 0.55;
const mix = (a: number, b: number, t: number) => a + (b - a) * t;

function measure() {
  const vw = innerWidth, vh = innerHeight - 64, s = Math.min((vw * 0.92) / CLIP, (vh * 0.95) / (vw < 700 ? 1000 : 830), 1);
  views = STOPS.map((c) => ({ x: c.x, y: c.y, s, r: -c.r }));
  views.push({ x: W / 2, y: H / 2 - 40, s: Math.max(Math.min(vw / W, vh / H), vw < 700 ? 0.17 : 0) * 1.04, r: 0 });
  at = -1; wake();
}
let then = 0;
function frame(now = performance.now()) {
  raf = 0;
  if (!root.value || !world.value) return;
  const b = root.value.getBoundingClientRect(), goal = Math.min(1, Math.max(0, -b.top / (b.height - innerHeight)));
  // glide to where the scrollbar is, so a wheel notch isn't a jolt
  const dt = Math.min(50, Math.max(8, now - then)); then = now;
  at = at < 0 ? goal : at + (goal - at) * (1 - Math.exp(-dt / 70));
  if (Math.abs(goal - at) < 0.0002) at = goal;
  const t = at * 4, k = Math.min(4, Math.floor(t)), m = ease(t - k), a = views[k], z = views[Math.min(4, k + 1)];
  // pull back a little in the middle of each move, like a camera lifting off the paper
  const s = mix(a.s, z.s, m) * (1 - Math.sin(Math.PI * m) * 0.28);
  world.value.style.transform = `translate(${innerWidth / 2}px, ${(innerHeight + 64) / 2}px) scale(${s.toFixed(4)}) rotate(${mix(a.r, z.r, m).toFixed(3)}deg) translate(${(-mix(a.x, z.x, m)).toFixed(1)}px, ${(-mix(a.y, z.y, m)).toFixed(1)}px)`;
  focus.value = Math.min(3, Math.round(t));      // one clip plays at a time: the one the camera is on
  // the line's tip runs slightly ahead of the camera
  paths.value.forEach((p, i) => {
    const d = i <= k ? 1 : i === k + 1 ? Math.min(1, m * 1.12) : 0;
    if (drawn[i] !== d) { drawn[i] = d; p.style.strokeDashoffset = String(lens[i] * (1 - d)); p.style.visibility = d ? 'visible' : 'hidden'; }
  });
  const seg = m > 0 ? k + 1 : k, d = m > 0 ? Math.min(1, m * 1.12) : 1, q = paths.value[seg].getPointAtLength(lens[seg] * d);
  // Pap glides on the line's tip, leaning into the way it's going and upright again at each stop
  const back = paths.value[seg].getPointAtLength(Math.max(0, lens[seg] * d - 60)), lean = ((q.x - back.x) / 60) * 11 * Math.sin(Math.PI * Math.min(1, d));
  pap.value!.style.transform = `translate(${q.x.toFixed(1)}px, ${q.y.toFixed(1)}px) rotate(${lean.toFixed(2)}deg)`;
  if (at !== goal && on) raf = requestAnimationFrame(frame);
}
// Arrow keys: one tap, one clip, then one section at a time down the rest of the page.
const PULL = 4.4;      // how briskly a tap travels: higher is faster
let trip = 0, goingTo: number | undefined, place = 0, speed = 0;
const stopTrip = () => { cancelAnimationFrame(trip); goingTo = undefined; speed = 0; };
function keys(e: KeyboardEvent) {
  const dir = e.key === 'ArrowDown' ? 1 : e.key === 'ArrowUp' ? -1 : 0;
  if (!dir || e.defaultPrevented || e.ctrlKey || e.metaKey || e.altKey || e.shiftKey || (e.target as HTMLElement).closest?.('input, textarea, select, [contenteditable], [role=dialog]')) return;
  const b = root.value!.getBoundingClientRect(), top = b.top + scrollY, len = b.height - innerHeight;
  const bands = [...document.querySelectorAll('.pc > .band')].map((x) => x.getBoundingClientRect().top + scrollY - 64), bottom = document.documentElement.scrollHeight - innerHeight;
  const points = [0, ...[0, 1, 2, 3, 4].map((i) => top + (len * i) / 4), ...bands, bottom].map((p) => Math.round(Math.min(p, bottom)));
  const from = goingTo ?? scrollY;
  let to = dir > 0 ? points.find((p) => p > from + 4) : points.findLast((p) => p < from - 4);
  if (to === undefined) return;
  // a section taller than the window takes more than one tap, so nothing is skipped
  const page = Math.round((innerHeight - 64) * 0.85);
  if (Math.min(from, to) >= points[6] - 4 && Math.abs(to - from) > innerHeight - 64) to = from + dir * page;
  e.preventDefault();
  if (e.repeat && goingTo !== undefined && Math.abs(goingTo - place) > 60) return;      // held down: one clip after another
  if (goingTo === undefined) { place = scrollY; speed = 0; }
  cancelAnimationFrame(trip); goingTo = to;
  // A soft pull with no overshoot. It keeps its speed, so a second tap mid-move carries on instead of restarting.
  let last = 0;
  const go = (t: number) => {
    const dt = last ? Math.min(0.05, Math.max(0, (t - last) / 1000)) : 0.016; last = t;
    const off = place - to!, k = speed + PULL * off, fade = Math.exp(-PULL * dt);
    place = to! + (off + k * dt) * fade; speed = (speed - PULL * k * dt) * fade;
    const done = Math.abs(place - to!) < 0.7 && Math.abs(speed) < 8;
    scrollTo({ top: done ? to! : place, behavior: 'instant' });
    if (done) stopTrip(); else trip = requestAnimationFrame(go);
  };
  trip = requestAnimationFrame(go);
}
const wake = () => { if (on && !raf) then = performance.now(), raf = requestAnimationFrame(frame); };
onMounted(() => {
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  live.value = true;
  requestAnimationFrame(() => {
    if (!root.value) return;
    lens = paths.value.map((p) => p.getTotalLength());
    paths.value.forEach((p, i) => (p.style.strokeDasharray = `${lens[i]}`));
    on = true; measure(); cancelAnimationFrame(raf); frame();
    io = new IntersectionObserver(([e]) => { on = e.isIntersecting; wake(); }, { rootMargin: '200px' });
    io.observe(root.value);
    addEventListener('scroll', wake, { passive: true }); addEventListener('resize', measure);
    addEventListener('keydown', keys); addEventListener('wheel', stopTrip, { passive: true }); addEventListener('pointerdown', stopTrip, { passive: true });
  });
});
onBeforeUnmount(() => { cancelAnimationFrame(raf); io?.disconnect(); removeEventListener('scroll', wake); removeEventListener('resize', measure); stopTrip(); removeEventListener('keydown', keys); removeEventListener('wheel', stopTrip); removeEventListener('pointerdown', stopTrip); });
</script>
<template>
  <section ref="root" class="tour" :class="{ live }" aria-label="What papercut makes">
    <div class="view">
      <div ref="world" class="world">
        <svg class="lines" :viewBox="`0 0 ${W} ${H}`" aria-hidden="true"><path v-for="(d, i) in LINES" :key="i" :ref="(e: any) => e && (paths[i] = e)" :d="d" /></svg>
        <article v-for="(c, i) in STOPS" :key="c.id" :style="{ left: `${c.x}px`, top: `${c.y}px`, '--r': `${c.r}deg` }">
          <h2>{{ c.title }}</h2>
          <div class="print"><Film :name="c.id" :alt="c.alt" :rest="live && focus !== i" early /></div>
          <p>{{ c.text }}</p>
        </article>
        <div v-for="c in STOPS" :key="c.friend" class="friend" :style="{ left: `${c.fx}px`, top: `${c.fy}px`, width: `${c.fw}px` }"><Critter :who="c.friend" /></div>
        <div ref="pap" class="pap"><Critter who="pap" /></div>
      </div>
    </div>
  </section>
</template>
<style>
.tour { --bg: var(--pc-paper); position: relative; background: var(--pc-paper); color: var(--pc-ink); padding: 56px 24px 72px; }
.tour h2 { font-size: clamp(1.7rem, 4vw, 2.6rem); margin: 0 0 14px; }
.tour article { max-width: 900px; margin: 0 auto 64px; }
.tour article p { margin: 16px 0 0; font-size: 1.1rem; }
.tour .lines, .tour .friend, .tour .pap { display: none; }
.print { position: relative; padding: 14px; background: #fff; border: 2px solid #1b1b1f; }
.print::before { content: ''; position: absolute; inset: 16px -18px -18px 16px; z-index: -1; background: var(--dots); }
.tour.live { height: 420vh; padding: 0; }
.tour.live .view { position: sticky; top: 0; height: 100vh; overflow: hidden; contain: strict; background: radial-gradient(circle, var(--sheet-dot) 1.6px, transparent 2px) 0 0 / 22px 22px, var(--pc-paper); }
.tour.live .world { position: absolute; left: 0; top: 0; width: 4100px; height: 2700px; transform-origin: 0 0; will-change: transform; }
.tour.live .lines { display: block; position: absolute; inset: 0; width: 100%; height: 100%; overflow: visible; fill: none; stroke: var(--pc-pen); stroke-width: 15; stroke-linecap: round; }
.tour.live .lines path { visibility: hidden; }
.tour.live article { position: absolute; width: 1000px; max-width: none; margin: 0; transform: translate(-50%, -50%) rotate(var(--r)); isolation: isolate; }
.tour.live article h2 { font-size: 58px; margin-bottom: 20px; }
.tour.live article p { font-size: 25px; line-height: 1.4; margin-top: 30px; max-width: 800px; }
.tour.live .friend, .tour.live .pap { display: block; position: absolute; }
.tour.live .friend { transform: translateY(-100%); }
.tour.live .pap { left: -75px; top: -150px; width: 150px; transform-origin: 50% 100%; }
@media (max-width: 700px) {
  .tour.live article h2 { font-size: 88px; line-height: 1; }
  .tour.live article p { font-size: 44px; max-width: 740px; }
}
</style>
