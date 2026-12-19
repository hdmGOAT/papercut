<script setup lang="ts">
import DefaultTheme from 'vitepress/theme-without-fonts';
import Word from './Word.vue';
import PagePeek from './PagePeek.vue';
</script>
<template>
  <svg width="0" height="0" style="position: absolute" aria-hidden="true"><defs>
    <pattern id="pc-shade" width="5.5" height="5.5" patternUnits="userSpaceOnUse" patternTransform="rotate(20)"><circle cx="2.7" cy="2.7" r="1.5" fill="#22264a" fill-opacity=".5" /></pattern>
  </defs></svg>
  <DefaultTheme.Layout>
    <template #nav-bar-title-before><Word /></template>
    <template #doc-before><PagePeek /></template>
  </DefaultTheme.Layout>
</template>
