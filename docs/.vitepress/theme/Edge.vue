<script setup lang="ts">
// The scissor-cut edge between two sheets of paper: short straight snips, never a smooth wave.
import { computed } from 'vue';
const props = withDefaults(defineProps<{ seed?: number; up?: boolean }>(), { seed: 1 });
const d = computed(() => {
  let s = props.seed * 9301 + 49297, x = 0, p = 'M0 40V14';
  const r = () => ((s = (s * 9301 + 49297) % 233280) / 233280);
  while (x < 1440) { x = Math.min(1440, x + 46 + r() * 110); p += `L${x.toFixed(0)} ${(3 + r() * 22).toFixed(1)}`; }
  return p + 'V40Z';
});
</script>
<template><svg class="edge" :class="{ up }" viewBox="0 0 1440 40" preserveAspectRatio="none" aria-hidden="true"><path :d="d" /></svg></template>
<style>
.edge { position: absolute; left: 0; bottom: calc(100% - 2px); width: 100%; height: 34px; fill: var(--bg); display: block; z-index: 2; filter: drop-shadow(0 -3px 0 rgb(0 0 0 / 0.14)); }
</style>
