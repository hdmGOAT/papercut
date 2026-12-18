<script setup lang="ts">
import { onMounted, ref } from 'vue';
import { withBase } from 'vitepress';

const INSTALL = 'git clone https://github.com/hdmGOAT/papercut.git\ncd papercut && npm run setup';
const copied = ref(false);
async function copy() {
  await navigator.clipboard.writeText(INSTALL);
  copied.value = true;
  setTimeout(() => (copied.value = false), 1600);
}
const hero = ref<HTMLVideoElement>();
onMounted(() => {
  if (!matchMedia('(prefers-reduced-motion: reduce)').matches) hero.value?.play().catch(() => {});
});
const STYLES = [
  { id: 'plain', label: 'No style', code: '{}' },
  { id: 'printed', label: 'printed', code: '{ "style": "printed" }' },
  { id: 'soft', label: 'printed + soft', code: '{ "style": ["printed", "soft"] }' },
];
const style = ref(STYLES[1]);
</script>
<template>
  <main class="pc">
    <section class="hero">
      <h1>Make animated videos by talking to an agent.</h1>
      <div class="pitch">
        <p>Characters that act, 3D worlds, painted 2D layers and sound on the exact frame. Every part is a plain file you or the agent can change, rendered on your own machine.</p>
        <p class="go"><a class="main" :href="withBase('/install')">Install papercut</a><a :href="withBase('/gallery')">See the gallery</a></p>
      </div>
    </section>
    <div class="wide"><video ref="hero" :src="withBase('/finale.mp4')" :poster="withBase('/finale.webp')" muted loop playsinline width="960" height="540" aria-label="The papercut characters in a warm lit room, hopping onto big letters that spell papercut" /></div>

    <section class="split">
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
    </section>

    <section class="split flip">
      <div class="frame"><Clip :name="`style-${style.id}`" :alt="`A ball and a block, style: ${style.label}`" /></div>
      <div>
        <h2>Your taste is a folder</h2>
        <p>The tools render plain. The look comes from a style: settings for every tool, plus rules in plain words that the agent reads before it starts. Send someone the folder and they have your look.</p>
        <div class="pick" role="group" aria-label="Style">
          <button v-for="s in STYLES" :key="s.id" type="button" :aria-pressed="s.id === style.id" @click="style = s">{{ s.label }}</button>
        </div>
        <pre><code>{{ style.code }}</code></pre>
        <p><a :href="withBase('/styles')">How styles work</a></p>
      </div>
    </section>

    <section class="facts">
      <h2>Built so an agent can do good work</h2>
      <dl>
        <div><dt>It directs scenes</dt><dd>Characters, lights and cameras are written down, with no video model guessing the frames. Change one thing and the rest stays put.</dd></div>
        <div><dt>It checks itself</dt><dd>Overlapping characters, who is in frame at a cut, flicker and loudness are measured. It looks at contact sheets before you see a draft.</dd></div>
        <div><dt>It's quick to change</dt><dd>Every shot is cached by its content, so a new draft only renders the shots you changed.</dd></div>
        <div><dt>It's yours</dt><dd>papercut is public domain and runs on your computer. The AI voice and sound tools are optional, and run there too.</dd></div>
      </dl>
    </section>

    <section class="start">
      <h2>Start here</h2>
      <div class="term">
        <pre><code>{{ INSTALL }}</code></pre>
        <button type="button" @click="copy">{{ copied ? 'Copied' : 'Copy' }}</button>
      </div>
      <p>You need Node and FFmpeg, and Blender for 3D. <a :href="withBase('/first-video')">Then make your first video</a>.</p>
    </section>
  </main>
</template>
<style scoped>
.pc { max-width: 1200px; margin: 0 auto; padding: 0 24px 96px; color: var(--pc-ink); font-size: 17px; line-height: 1.6; }
h1 { font-size: clamp(2.6rem, 6.6vw, 5.2rem); line-height: 1; font-weight: 750; letter-spacing: -0.035em; max-width: 13ch; }
h2 { font-size: clamp(1.7rem, 3vw, 2.4rem); line-height: 1.1; font-weight: 700; margin-bottom: 18px; }
p { margin: 0 0 14px; max-width: 56ch; }
section a:not(.main) { color: var(--pc-pen-text); font-weight: 600; text-decoration: underline; text-underline-offset: 3px; }
.hero { display: grid; grid-template-columns: 1.5fr 1fr; gap: 32px 56px; align-items: end; padding: 72px 0 44px; }
.go { display: flex; flex-wrap: wrap; gap: 12px 22px; align-items: center; margin: 22px 0 0; }
.main { background: var(--pc-ink); color: var(--pc-paper); padding: 11px 20px; font-weight: 600; }
.main:hover { background: var(--pc-pen-text); }
.wide video { display: block; width: 100%; height: auto; }
.wide, .frame { border: 1.5px solid var(--pc-ink); }
/* the printed style's dot-screen shadow */
.wide { position: relative; margin: 0 18px 18px 0; }
.wide::after { content: ''; position: absolute; inset: 18px -18px -18px 18px; z-index: -1; background: radial-gradient(circle, var(--pc-dots) 34%, transparent 38%) 0 0 / 9px 9px; }
.pc { position: relative; z-index: 0; }
.split { display: grid; grid-template-columns: 5fr 7fr; gap: 56px; align-items: center; padding-top: 112px; }
.flip { grid-template-columns: 7fr 5fr; }
.split > * { min-width: 0; }
pre { margin: 18px 0; padding: 14px 16px; background: var(--vp-c-bg-soft); border-left: 3px solid var(--pc-pen); overflow-x: auto; font: 14px/1.7 var(--vp-font-family-mono); }
.pick { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 20px; }
.pick button { padding: 8px 14px; border: 1.5px solid var(--pc-ink); font-weight: 600; font-size: 15px; }
.pick button[aria-pressed='true'] { background: var(--pc-ink); color: var(--pc-paper); }
.facts { padding-top: 112px; }
dl { margin: 28px 0 0; display: grid; grid-template-columns: 1fr 1fr; gap: 0 56px; }
dl div { border-top: 1.5px solid var(--pc-ink); padding: 16px 0 30px; }
dt { font-weight: 700; font-size: 1.15rem; margin-bottom: 4px; }
dd { margin: 0; color: var(--pc-soft); max-width: 50ch; }
.start { padding-top: 80px; }
.term { position: relative; max-width: 720px; }
.term pre { padding: 20px; background: #1b1d2a; color: #f5f5f2; }
.term button { position: absolute; top: 12px; right: 12px; padding: 4px 12px; background: #f5f5f2; color: #1b1d2a; font-size: 14px; font-weight: 600; }
@media (max-width: 860px) {
  .hero, .split, .flip, dl { grid-template-columns: 1fr; }
  .hero { padding-top: 40px; }
  .split, .facts { gap: 28px; padding-top: 72px; }
  .flip > :first-child { order: 2; }
  .term pre { padding-top: 48px; }
}
</style>
