---
aside: false
---

# Gallery

Everything here was made with papercut. The clips on this page are silent; the first one on the
[home page](./) has sound.

## Characters that act

<div class="two">
<figure><Clip name="peekaboo" alt="A one-eyed cabinet startles two round characters" /><figcaption>A jump scare: lurch, startle, shiver, blink.</figcaption></figure>
<figure><Clip name="interactions" alt="Three characters hop, look at each other and bump" /><figcaption>Hops that squash on landing, glances, greetings, bumps.</figcaption></figure>
</div>

Made with [the character tools](./tools/characters). Start from [`examples/hello`](https://github.com/hdmGOAT/papercut/tree/main/examples/hello).

## 3D worlds and a moving camera

<div class="two">
<figure><Clip name="jeepney" alt="A character rides on a jeepney down a colourful street at dusk" /><figcaption>Practical lights, time of day, a camera that rides along.</figcaption></figure>
<figure><Clip name="nerd" alt="Characters on the pages of a giant open book" /><figcaption>Close-ups that follow the characters' own motion.</figcaption></figure>
</div>

Each scene is one JSON file. See [3D scenes](./tools/3d).

## 2D and 3D in one space

<div class="three">
<figure><Clip name="velocity" alt="A red wire races across a dotted map to a horse statue" /><figcaption>The camera speeds up and slows down with the wire.</figcaption></figure>
<figure><Clip name="scans-stickers" alt="A scanned bust, radio and rubber duck joined by a red pen line" /><figcaption>Free 3D scans printed on dithered paper.</figcaption></figure>
<figure><Clip name="rocket" alt="A rocket with a dashed pen line spiralling around it" /><figcaption>Plain shapes, stickers and a pen line. <a href="https://github.com/hdmGOAT/papercut/tree/main/examples/rocket">See the code</a>.</figcaption></figure>
</div>

## Painted 2D

<div class="three">
<figure><Clip name="noir-stage" alt="Two speakers at lecterns on a dark stage" /></figure>
<figure><Clip name="noir-office" alt="A silhouette reads a newspaper in a dark office" /></figure>
<figure><Clip name="noir-grid" alt="A figure watches a wall of lights" /></figure>
</div>

From a short noir explainer. Every layer is painted from code: people, light, dust, the city at night.

<div class="three">
<figure><Clip name="2d-plain" alt="Hills at dusk in plain greys" /><figcaption>Plain</figcaption></figure>
<figure><Clip name="2d-duo" alt="The same hills in two colours with a dither" /><figcaption>Two colours and a dither</figcaption></figure>
<figure><Clip name="2d-sepia" alt="The same hills in sepia" /><figcaption><code>"style": "sepia-film"</code></figcaption></figure>
</div>

One shot, three looks. Start from [`examples/parallax`](https://github.com/hdmGOAT/papercut/tree/main/examples/parallax).

<style>
.two, .three { display: grid; gap: 20px; margin: 20px 0; }
@media (min-width: 640px) { .two { grid-template-columns: 1fr 1fr; } .three { grid-template-columns: repeat(3, 1fr); } }
.two figure, .three figure { margin: 0; }
.vp-doc figcaption { margin-top: 8px; font-size: 14px; line-height: 1.45; color: var(--vp-c-text-2); }
</style>
