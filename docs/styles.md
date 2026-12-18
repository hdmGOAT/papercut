# Styles

The tools render plain. Taste lives in **styles**: folders you can share.

```
styles/printed/
  STYLE.md     rules in plain words, for you and the agent
  style.json   settings for each tool
```

<div class="three">
<figure><Clip name="style-plain" alt="A ball and a block with no style" /><figcaption>No style</figcaption></figure>
<figure><Clip name="style-printed" alt="The same scene, printed" /><figcaption><code>printed</code></figcaption></figure>
<figure><Clip name="style-soft" alt="The same scene, printed and soft" /><figcaption><code>printed</code> + <code>soft</code></figcaption></figure>
</div>

## Use one

Add `"style"` to a 3D scene, to the look in `anim.json`, or to the theme in `edit.json`:

```json
{ "style": "printed" }
```

Give a list to combine them; later ones win. To style a whole project, put a `style.json` in its folder:

```json
{ "extends": ["printed", "soft"] }
```

A file's own settings always win over its styles.

## The ones that come with papercut

| Style | Look |
|---|---|
| `inked` | hand-drawn timing: things move on twos, lines wobble |
| `printed` | ink on paper: plates slightly off register, grain, a dot dither |
| `soft` | rounder form, a small highlight, soft contact shading |
| `sepia-film` | six-tone sepia, film grain, flicker and dust, for 2D and footage |

## Make your own

From the repo folder:

```bash
.venv/bin/python tools/style.py new my-taste --user    # one you can use in every video
.venv/bin/python tools/style.py check my-taste         # catches typos and broken settings
```

Write rules in `STYLE.md` the way you'd tell a person: "never scale-pop an entrance". The agent reads them
before it starts. When you tell it something that should outlast this video, ask it to add a rule.

To share a style, send the folder. They put it in `~/.config/papercut/styles/`. Every setting is listed under
[`style.py`](./tools/style-review).

<style>
.three { display: grid; gap: 20px; margin: 20px 0; }
@media (min-width: 640px) { .three { grid-template-columns: repeat(3, 1fr); } }
.three figure { margin: 0; }
.vp-doc figcaption { margin-top: 8px; font-size: 14px; color: var(--vp-c-text-2); }
</style>
