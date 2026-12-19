<script setup lang="ts">
// A silent clip: a poster first, the video only when it's nearly on screen, playing only while you can see it.
import { onBeforeUnmount, onMounted, ref, watch } from 'vue';
import { withBase } from 'vitepress';
const props = withDefaults(defineProps<{ name: string; alt: string; rest?: boolean }>(), { rest: false });   // rest: hold still even when on screen
const el = ref<HTMLVideoElement>(), load = ref(false), manual = ref(false);
let visible = false;
const sync = () => { const v = el.value; if (!v || manual.value) return; if (visible && !props.rest) void v.play().catch(() => {}); else v.pause(); };
watch(() => props.rest, sync);
let near: IntersectionObserver | undefined, seen: IntersectionObserver | undefined;
const src = (ext: string) => withBase(`/clips/${props.name}.${ext}`);
onMounted(() => {
  manual.value = matchMedia('(prefers-reduced-motion: reduce)').matches || !!(navigator as any).connection?.saveData;
  if (manual.value) return;
  near = new IntersectionObserver(([e]) => { if (e.isIntersecting) { load.value = true; near!.disconnect(); } }, { rootMargin: '400px' });
  seen = new IntersectionObserver(([e]) => { visible = e.isIntersecting; sync(); }, { threshold: 0.25 });
  near.observe(el.value!); seen.observe(el.value!);
});
onBeforeUnmount(() => { near?.disconnect(); seen?.disconnect(); });
</script>
<template>
  <!-- keyed: a video only reads its sources when it's created -->
  <video ref="el" class="film" muted loop playsinline width="1280" height="720" :poster="load || manual ? src('webp') : undefined" :preload="load ? 'auto' : 'none'" :controls="manual" :aria-label="alt" @canplay.once="sync">
    <template v-if="load || manual">
      <source :src="src('av1.mp4')" type='video/mp4; codecs="av01.0.05M.10"' />
      <source :src="src('mp4')" type="video/mp4" />
    </template>
  </video>
</template>
<style>.film { display: block; width: 100%; height: auto; aspect-ratio: 16 / 9; object-fit: cover; background: #2a2c3d; }</style>
