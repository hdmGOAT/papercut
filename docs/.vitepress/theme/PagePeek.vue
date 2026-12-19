<script setup lang="ts">
// Each docs page has someone from the gang standing on its title line.
import { computed } from 'vue';
import { useData } from 'vitepress';
import Critter from './Critter.vue';
import type { Who } from './chars';
const { page } = useData();
const MAP: Record<string, Who> = { install: 'scrapey', 'first-video': 'pap', gallery: 'ninong', styles: 'newt', workflow: 'nerd', 'tools/index': 'trailblazer', 'tools/timeline': 'nerd', 'tools/3d': 'peekaboo', 'tools/characters': 'pap', 'tools/2d': 'newt', 'tools/sound': 'chef', 'tools/voice': 'ninong', 'tools/music': 'newt', 'tools/footage': 'peekaboo', 'tools/style-review': 'trailblazer' };
const who = computed(() => MAP[page.value.relativePath.replace(/\.md$/, '')]);
</script>
<template><div v-if="who" :key="who" class="peek"><Critter :who="who" /></div></template>
<style>
.peek { position: relative; height: 0; }
.peek .critter { position: absolute; right: 8px; top: -48px; width: 78px; display: flex; align-items: flex-end; height: 92px; }
.peek .jump { width: 100%; }
.peek svg { max-height: 92px; }
@media (max-width: 640px) { .peek .critter { width: 62px; height: 64px; top: -26px; } .peek svg { max-height: 64px; } }
</style>
