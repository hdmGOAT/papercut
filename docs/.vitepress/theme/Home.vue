<script setup lang="ts">
// The home page is a small paper world: morning at the top, lamp-lit night at the bottom. Dark mode turns all of it to night.
import { onBeforeUnmount, ref, watch } from 'vue';
import { withBase } from 'vitepress';
import Stage from './Stage.vue';
import SheetTour from './SheetTour.vue';
import Edge from './Edge.vue';
import Film from './Film.vue';
import Critter from './Critter.vue';
import CueDemo from './CueDemo.vue';

const INSTALL = 'git clone https://github.com/hdmGOAT/papercut.git\ncd papercut && npm run setup';
const copied = ref(false);
async function copy() {
  await navigator.clipboard.writeText(INSTALL);
  copied.value = true;
  setTimeout(() => (copied.value = false), 1600);
}
const STYLES = [
  { id: 'plain', label: 'No style', code: '{}' },
  { id: 'printed', label: 'printed', code: '{ "style": "printed" }' },
  { id: 'soft', label: 'printed + soft', code: '{ "style": ["printed", "soft"] }' },
];
const style = ref(STYLES[1]);
// The choice restyles the characters and letters on the whole page, not only the clip.
watch(style, (s) => (document.documentElement.dataset.look = s.id));
onBeforeUnmount(() => delete document.documentElement.dataset.look);
const STARS = [[90, 90, 3], [210, 210, 2], [330, 70, 2.5], [470, 170, 2], [590, 60, 3], [720, 130, 2], [880, 70, 2.5], [1010, 180, 2], [1120, 60, 3], [1210, 250, 2], [1460, 70, 2.5], [1530, 230, 3], [60, 330, 2], [160, 440, 2.5], [1490, 400, 2], [1420, 310, 2.5]];
const FACTS = [
  { who: 'chef', t: 'It directs scenes', d: 'Characters, lights and cameras are written down, with no video model guessing the frames. Change one thing and the rest stays put.' },
  { who: 'nerd', t: 'It checks itself', d: 'Overlapping characters, who is in frame at a cut, flicker and loudness are measured. It looks at contact sheets before you see a draft.' },
  { who: 'trailblazer', t: "It's quick to change", d: 'Every shot is cached by its content, so a new draft only renders the shots you changed.' },
  { who: 'scrapey', t: "It's yours", d: 'papercut is public domain and runs on your computer. The AI voice and sound tools are optional, and run there too.' },
] as const;
</script>
<template>
  <main class="pc">
    <section class="hero">
      <svg class="set" viewBox="0 0 1600 900" preserveAspectRatio="xMidYMax slice" aria-hidden="true">
        <g class="stars"><circle v-for="([x, y, r], i) in STARS" :key="i" :cx="x" :cy="y" :r="r" /></g>
        <circle class="halo" cx="800" cy="620" r="640" /><circle class="sun" cx="800" cy="620" r="470" />
        <g class="moon"><circle cx="1330" cy="170" r="62" /><circle class="dent" cx="1310" cy="152" r="12" /><circle class="dent" cx="1348" cy="186" r="17" /><circle class="dent" cx="1322" cy="200" r="7" /></g>
        <path d="M-50 900V640L120 560 330 600 520 520 760 610 980 530 1220 600 1430 540 1650 620V900Z" class="far" />
        <path d="M-50 900V730L210 690 480 735 800 700 1090 738 1390 694 1650 735V900Z" class="near" />
      </svg>
      <div class="pitch">
        <h1>Make animated videos by talking to an agent.</h1>
        <p>Characters that act, 3D worlds, painted 2D layers and sound on the exact frame. Every part is a plain file you or the agent can change, rendered on your own machine.</p>
        <p class="go"><a class="btn" :href="withBase('/install')">Install papercut</a><a class="btn alt" :href="withBase('/gallery')">See the gallery</a></p>
      </div>
      <div class="floor" aria-hidden="true" />
      <Stage />
    </section>

    <div class="sheet"><Edge :seed="3" /><SheetTour /></div>

    <section class="band cue-band">
      <Edge :seed="7" />
      <div class="in split">
        <div>
          <h2>One movement drives the picture and the sound</h2>
          <p>This clip is about 50 lines of Python. When the ball lands, the same line that moved it also marks the frame for its sound.</p>
          <p>Move the landing and the sound moves with it.</p>
          <pre><code>t = a.travel(0.4, [-0.6, 0, 0])
t = greet(a, b, t + 0.2)
bump(a, b, t + 0.5)</code></pre>
          <p><a :href="withBase('/first-video#a-3d-scene-with-sound')">Make this clip yourself</a></p>
        </div>
        <CueDemo />
      </div>
    </section>

    <section class="band style-band">
      <Edge :seed="12" />
      <div class="in split flip">
        <div class="print"><Film :key="style.id" :name="`style-${style.id}`" :alt="`A ball and a block, style: ${style.label}`" early /></div>
        <div>
          <h2>Your taste is a folder</h2>
          <p>The tools render plain. The look comes from a style: settings for every tool, plus rules in plain words that the agent reads before it starts. Send someone the folder and they have your look.</p>
          <div class="pick" role="group" aria-label="Style">
            <button v-for="s in STYLES" :key="s.id" type="button" :aria-pressed="s.id === style.id" @click="style = s">{{ s.label }}</button>
          </div>
          <pre><code>{{ style.code }}</code></pre>
          <p><a :href="withBase('/styles')">How styles work</a></p>
        </div>
      </div>
    </section>

    <section class="band fact-band">
      <Edge :seed="21" />
      <div class="in">
        <h2>Built so an agent can do good work</h2>
        <div class="facts">
          <div v-for="f in FACTS" :key="f.who" class="fact">
            <div class="who"><Critter :who="f.who" /></div>
            <div class="card"><h3>{{ f.t }}</h3><p>{{ f.d }}</p></div>
          </div>
        </div>
      </div>
    </section>

    <section class="band night">
      <Edge :seed="33" />
      <div class="in">
        <div class="print finale"><Film early name="finale" alt="The papercut characters in a warm lit room, hopping onto big letters that spell papercut" /></div>
        <div class="start">
          <h2>Start here</h2>
          <div class="term">
            <div class="sit a"><Critter who="pap" /></div><div class="sit b"><Critter who="ninong" /></div>
            <pre><code>{{ INSTALL }}</code></pre>
            <button type="button" @click="copy">{{ copied ? 'Copied' : 'Copy' }}</button>
          </div>
          <p>You need Node and FFmpeg, and Blender for 3D. <a :href="withBase('/first-video')">Then make your first video</a>.</p>
        </div>
      </div>
    </section>
  </main>
</template>
<style>
/* The home page is a picture with its own colours: a day set, and a night set for dark mode. */
main.pc { --pc-paper: #f5f5f2; --pc-sheet: #fff; --pc-ink: #1b1d2a; --pc-soft: #474b5c; --pc-pen: #e8432a; --pc-pen-text: #b02a14; --vp-c-bg-soft: #eaeae6;
  --sky: #a3b0ef; --halo: #b9c4f5; --sun: #ffeec4; --far: #ffc3aa; --near: #f59f86; --grass: #57b37d; --grass-dot: rgb(20 70 45 / 0.28);
  --sheet-dot: #d9dcec; --cue: #ffd166; --style: #ff9f86; --fact: #8f86e0; --night: #23254a; --glow: #6a4a6e; --btn: #1b1d2a; --btn-text: #fff;
  color: var(--pc-ink); font-size: 18px; line-height: 1.6; overflow-x: clip; }
.home-page .VPLocalNav { display: none; }
.pc h1, .pc h2, .pc h3 { font-family: 'Titan One', var(--vp-font-family-base); font-weight: 400; letter-spacing: 0; text-wrap: balance; line-height: 1.08; }
.pc h1 { font-size: clamp(2rem, min(4.6vw, 7.4vh), 4.2rem); max-width: 19ch; margin: 0 auto; }
.pc h2 { font-size: clamp(1.8rem, 3.5vw, 2.9rem); margin: 0 0 20px; }
.pc h3 { font-size: 1.35rem; margin: 0 0 6px; }
.pc p { margin: 0 0 14px; max-width: 56ch; }
.pc .band p a { color: inherit; font-weight: 650; text-decoration: underline; text-decoration-thickness: 2px; text-underline-offset: 4px; }
.hero { position: relative; min-height: max(600px, min(calc(100svh - var(--vp-nav-height)), 1040px)); display: flex; flex-direction: column; justify-content: space-between; background: var(--sky); overflow: clip; }
.hero .set { position: absolute; inset: 0; width: 100%; height: 100%; }
.hero .set > * { filter: none; stroke: rgb(27 27 31 / 0.14); stroke-width: 3; }
.hero .floor { position: absolute; left: 0; right: 0; bottom: 0; height: calc(var(--F, 16vw) * 0.1 + 74px); background: radial-gradient(circle, var(--grass-dot) 26%, transparent 30%) 0 0 / 10px 10px, var(--grass); border-top: 3px solid #1b1b1f; }
.hero .pitch { position: relative; z-index: 1; text-align: center; padding: clamp(24px, 5vh, 56px) 24px 12px; }
.hero .pitch p { text-wrap: balance; margin: 14px auto 0; font-size: clamp(1rem, 1.3vw, 1.16rem); }
.hero .go { display: flex; flex-wrap: wrap; justify-content: center; gap: 12px; }
.hero .word { padding-bottom: 62px; }
.btn { display: inline-block; padding: 10px 22px; background: var(--btn); color: var(--btn-text); border: 2.5px solid #1b1b1f; font-weight: 650; box-shadow: 4px 4px 0 rgb(27 27 31 / 0.28); transition: translate 0.12s, box-shadow 0.12s; }
.btn.alt { background: var(--pc-sheet); color: var(--pc-ink); }
.btn:hover { translate: 2px 2px; box-shadow: 2px 2px 0 rgb(27 27 31 / 0.28); }
.btn:active { translate: 4px 4px; box-shadow: none; }
.sheet { --bg: var(--pc-paper); position: relative; }
.band { position: relative; background: var(--bg); padding: 96px 24px 130px; }
.band .in { max-width: 1180px; margin: 0 auto; position: relative; z-index: 0; }
.cue-band { --bg: var(--cue); } .style-band { --bg: var(--style); } .fact-band { --bg: var(--fact); }
.night { --bg: var(--night); color: #f7f1e3; background: radial-gradient(ellipse 900px 620px at 50% 420px, var(--glow), transparent 70%), var(--bg); padding-bottom: 110px; }
.split { display: grid; grid-template-columns: 5fr 7fr; gap: 60px; align-items: center; }
.split.flip { grid-template-columns: 7fr 5fr; }
.split > * { min-width: 0; }
.print { --dots: radial-gradient(circle, rgb(27 27 31 / 0.4) 32%, transparent 36%) 0 0 / 9px 9px; }
.pc pre { margin: 18px 0; padding: 14px 16px; background: var(--pc-sheet); border: 2px solid #1b1b1f; overflow-x: auto; font: 14px/1.7 var(--vp-font-family-mono); color: var(--pc-ink); }
.pick { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 20px; }
.pick button { padding: 8px 16px; background: var(--pc-sheet); border: 2px solid #1b1b1f; font-weight: 650; font-size: 15px; }
.pick button[aria-pressed='true'] { background: var(--btn); color: var(--btn-text); }
.facts { display: grid; grid-template-columns: 1fr 1fr; gap: 34px 40px; margin-top: 10px; }
.fact { display: flex; flex-direction: column; }
.fact .who { height: 132px; display: flex; align-items: flex-end; padding-left: 26px; }
.fact .who svg { height: 118px; width: auto; }
.fact .card { flex: 1; background: var(--pc-sheet); border: 2.5px solid #1b1b1f; padding: 20px 24px 12px; box-shadow: 7px 7px 0 rgb(27 27 31 / 0.22); }
.fact .card p { color: var(--pc-soft); font-size: 1rem; }
.finale { max-width: 1000px; margin: 0 auto; }
.start { max-width: 720px; margin: 90px auto 0; }
.term { position: relative; margin-top: 96px; }
.term pre { padding: 24px 20px; background: #14152b; color: #f7f1e3; border-color: #f7f1e3; }
.term > button { position: absolute; top: 14px; right: 14px; padding: 4px 14px; background: #ffd166; color: #1b1d2a; font-size: 14px; font-weight: 650; }
.term .sit { position: absolute; bottom: 100%; width: 78px; } .term .sit.a { right: 130px; } .term .sit.b { right: 24px; width: 88px; }
.hero .halo { fill: var(--halo); } .hero .sun { fill: var(--sun); } .hero .far { fill: var(--far); } .hero .near { fill: var(--near); }
.hero .stars { fill: #fff3cf; } .hero .set .stars, .hero .set .moon { stroke: none; } .hero .moon { fill: #fff0c2; } .hero .moon .dent { fill: #ecd9a0; }
.hero .stars, .hero .moon { opacity: 0; transition: opacity 0.7s; }
.dark .hero .stars, .dark .hero .moon { opacity: 1; }
.hero, .hero .floor, .band, .sheet, .tour .view, .fact .card, .btn, .pick button { transition: background-color 0.6s, color 0.6s, translate 0.12s, box-shadow 0.12s; }
.hero .set > * { transition: fill 0.6s, opacity 0.7s; } .pc .edge { transition: fill 0.6s; }
.dark main.pc { --pc-paper: #1c1e36; --pc-sheet: #2a2d4d; --pc-ink: #f7f1e3; --pc-soft: #c6c9e0; --pc-pen: #ff6a50; --pc-pen-text: #ff9b85; --pc-dots: #6a73b8; --vp-c-bg-soft: #2a2d4d;
  --sky: #1d2148; --halo: #272c5c; --sun: #343a73; --far: #4a3f78; --near: #382f61; --grass: #1f5b48; --grass-dot: rgb(8 30 24 / 0.5);
  --sheet-dot: #333760; --cue: #1c5461; --style: #6d3152; --fact: #3c3779; --night: #12132a; --glow: #4a3050; --btn: #ffd166; --btn-text: #1b1d2a; }
@media (prefers-reduced-motion: reduce) { .pc, .pc * { transition: none !important; } }
@media (max-width: 860px) {
  .split, .split.flip, .facts { grid-template-columns: 1fr; gap: 34px; }
  .flip > :first-child { order: 2; }
  .band { padding: 72px 20px 100px; }
  .term pre { padding-top: 54px; }
}
</style>
