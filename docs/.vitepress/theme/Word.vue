<template><span class="pcword" aria-label="papercut"><i v-for="(l, i) in 'papercut'" :key="i" aria-hidden="true">{{ l }}</i></span></template>
<style>
.pcword { font: 400 1.5rem / 1 'Titan One'; letter-spacing: 0.01em; white-space: nowrap; }
.pcword i { font-style: normal; -webkit-text-stroke: 3px #1b1b1f; paint-order: stroke fill; }
.pcword i:nth-child(1) { color: #ff7a59; } .pcword i:nth-child(2) { color: #ffd166; } .pcword i:nth-child(3) { color: #57cc99; } .pcword i:nth-child(4) { color: #9ad0ec; }
.pcword i:nth-child(5) { color: #ff8fb1; } .pcword i:nth-child(6) { color: #a584ff; } .pcword i:nth-child(7) { color: #f6c445; } .pcword i:nth-child(8) { color: #4cc9f0; }
</style>
