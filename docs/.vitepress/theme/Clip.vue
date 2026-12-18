<script setup lang="ts">
// A silent looping demo from docs/media; a still picture for people who turned motion off.
const clips = import.meta.glob('../../media/*.webp', { eager: true, query: '?url', import: 'default' }) as Record<string, string>;
const stills = import.meta.glob('../../media/still/*.webp', { eager: true, query: '?url', import: 'default' }) as Record<string, string>;
defineProps<{ name: string; alt: string; eager?: boolean }>();
</script>
<template>
  <picture>
    <source media="(prefers-reduced-motion: reduce)" :srcset="stills[`../../media/still/${name}.webp`]" />
    <img :src="clips[`../../media/${name}.webp`]" :alt="alt" :loading="eager ? 'eager' : 'lazy'" width="640" height="360" />
  </picture>
</template>
<style scoped>img { display: block; width: 100%; height: auto; aspect-ratio: 16 / 9; object-fit: cover; }</style>
