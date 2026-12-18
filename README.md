# papercut

**Make animated videos by talking to an agent.** Characters that act, 3D worlds, painted 2D layers, sound on
the exact frame and a timeline. Every part is a plain file an agent (or you) can read and change, rendered by
small tools on your own machine.

**[Website and docs](https://hdmgoat.github.io/papercut/)**: demos with sound, guides, every tool.

<img src="docs/media/finale.webp" width="100%">

<sub>From a showcase video made with papercut. Everything below was made with the tools in this repo.</sub>

## What it makes

### Characters that act

<table>
<tr>
<td width="50%"><img src="docs/media/peekaboo.webp" width="100%"></td>
<td width="50%"><img src="docs/media/interactions.webp" width="100%"></td>
</tr>
<tr>
<td><sub>A jump scare: lurch, startle, shiver, blink. Faces swap expressions on exact frames.</sub></td>
<td><sub>Hops that squash on landing, glances, greetings, bumps. Contact distances allow for the squash, so nobody clips.</sub></td>
</tr>
</table>

Bodies are simple shapes with a face card; actions read like a script (`a.travel(...)`, `greet(a, b, t)`,
`bump(a, b, t)`), and the helpers check for overlaps and tell you who is in frame. → [`tools/cast`](tools/cast), [`examples/hello`](examples/hello)

### 3D worlds and a moving camera

<table>
<tr>
<td width="50%"><img src="docs/media/jeepney.webp" width="100%"></td>
<td width="50%"><img src="docs/media/nerd.webp" width="100%"></td>
</tr>
<tr>
<td><sub>Practical lights, time of day, a camera that rides along.</sub></td>
<td><sub>Close-ups and follow-alongs keyed from the characters' own motion.</sub></td>
</tr>
</table>

A scene is one JSON file (shapes, scanned models, stickers, ribbons, lights, camera keys) rendered by
headless Blender: toon shading, drawn outlines, hard shadows. → [`tools/blend`](tools/blend)

### 2D and 3D in one space

<table>
<tr>
<td width="33%"><img src="docs/media/velocity.webp" width="100%"></td>
<td width="33%"><img src="docs/media/scans-stickers.webp" width="100%"></td>
<td width="33%"><img src="docs/media/rocket.webp" width="100%"></td>
</tr>
<tr>
<td><sub>A wire races across a dotted map; landmarks fold up out of the paper. The camera speeds up and slows down with the wire.</sub></td>
<td><sub>Scanned 3D models (free CC0 scans, fetched by one command) printed on dithered paper, with stickers and a pen line.</sub></td>
<td><sub>A rocket built from plain shapes; a pen line spirals round it as it draws on, stickers sit in front and behind (<a href="examples/rocket"><code>examples/rocket</code></a>).</sub></td>
</tr>
</table>

Stickers and ribbons live in the same scene as the 3D objects, so they pass in front of and behind each other.

### Painted 2D

<table>
<tr>
<td width="33%"><img src="docs/media/noir-stage.webp" width="100%"></td>
<td width="33%"><img src="docs/media/noir-office.webp" width="100%"></td>
<td width="33%"><img src="docs/media/noir-grid.webp" width="100%"></td>
</tr>
<tr>
<td colspan="3"><sub>From a short noir explainer: every layer (people, light through blinds, dust, a city at night) painted from code, slow parallax pushes, a six-tone sepia palette with an ordered dither and film grain.</sub></td>
</tr>
</table>

<table>
<tr>
<td width="33%"><img src="docs/media/2d-plain.webp" width="100%"></td>
<td width="33%"><img src="docs/media/2d-duo.webp" width="100%"></td>
<td width="33%"><img src="docs/media/2d-sepia.webp" width="100%"></td>
</tr>
<tr>
<td><sub>Plain</sub></td>
<td><sub>The same shot, two colours and a dither set in its look</sub></td>
<td><sub>The same shot, <code>"style": "sepia-film"</code></sub></td>
</tr>
</table>

Layers painted from code at different depths, with a drifting camera for parallax. The renderer turns grey
tones into the look's palette. → [`tools/anim`](tools/anim), [`examples/parallax`](examples/parallax)

### One scene, three styles

<table>
<tr>
<td width="33%"><img src="docs/media/style-plain.webp" width="100%"></td>
<td width="33%"><img src="docs/media/style-printed.webp" width="100%"></td>
<td width="33%"><img src="docs/media/style-soft.webp" width="100%"></td>
</tr>
<tr>
<td><sub>No style: the default</sub></td>
<td><sub><code>"style": "printed"</code></sub></td>
<td><sub><code>"style": ["printed", "soft"]</code></sub></td>
</tr>
</table>

The tools render plain. The look comes from [styles](#styles): grain, dither, paper, misregistration,
wobbly lines, hand-drawn timing.

## How it works

One folder per video. You describe what you want; the agent writes and edits the files, renders cheap drafts,
looks at their contact sheets, and fixes what's wrong before showing you.

```
plan.json  ─build─▶  edit.json (timeline)  ─draft─▶  half-size draft + contact sheets  ─render─▶  final mp4
                        ▲     ▲      ▲
         footage, voice │     │      │ sound effects, foley on animation cues
          anim.json (2D)┘     └ footage/3d/*.mp4 (3D scenes, scenes/*.json)
```

- **Only what changed re-renders.** Every shot is cached by its content, so a draft after a small edit takes seconds.
- **Checks are numbers.** Overlaps between characters, who is in frame at a cut, flicker, loudness.
- **Review from your phone.** `tools/review` posts options (sounds, stills, cuts) to a page where you compare, pick and leave notes.

## Quick start

```bash
# needs Node 22.18+ and FFmpeg; Blender for 3D scenes (tested on 5.2)
git clone https://github.com/hdmGOAT/papercut.git && cd papercut
npm run setup                           # npm run doctor shows what's ready

tools/new_project.sh my-video
cd projects/my-video && claude          # Claude Code; it reads projects/CLAUDE.md
```

Narration, voice cleanup and the other AI tools are optional: see [`docs/install.md`](docs/install.md).

Try the examples, from the repo folder:

```bash
cd examples/hello && ../../.venv/bin/python scenes/hello.py && ../../tools/blend/render.sh scenes/hello.json --draft
cp -r examples/parallax projects/ && cd projects/parallax && ../../.venv/bin/python paint_shot.py && npm --prefix ../.. run draft
```

The agent's instructions are in [`docs/workflow.md`](docs/workflow.md) (copied to `projects/CLAUDE.md` with
your first project). `projects/` is ignored here, so your videos can live in their own private repo.

## What's inside

| | |
|---|---|
| **Timeline** | `editor/`: plan → edit → draft → render, captions and titles, per-shot cache, contact sheets, stills |
| **3D** | `tools/blend/`: scene JSON → Blender (toon shapes, scanned models, stickers, ribbons, lights, travelling camera, 3D text); `fetch.py` free CC0 models; `worldmap.py` dotted-map floors |
| **Characters** | `tools/cast/`: `rig.py` bodies and actions, `motion.py` camera and group moves plus checks, `face.py` expression sets |
| **2D** | `tools/anim/`: `paint.py` layers painted from code, `export.py` → `anim.json`, `footage.py` live footage in the same look |
| **Sound** | `tools/audio/`: `sfx.py` procedural sound effects (no samples), `foley.py` sounds on animation cues and little character voices, `gen.py` AI sound effects from a prompt, `sync.py` sync two recordings by ear |
| **Voice** | `tools/tts/narrate.py` narration with pacing, `tools/rec.sh` record, `tools/audio/voice_clean.sh` and `studio_voice.py` cleanup, `segment_take.py` split a read into sentences |
| **Music** | `tools/music.py` find music you may use and keep the credits; `tools/beats.py` beats to cut on |
| **Video** | `tools/video/matte.py` cut a person out (no green screen), `pip.py` picture-in-picture, `proxy.sh`, `flicker.py` |
| **Look** | `tools/style.py` + `styles/`: shareable styles (below) |
| **Review** | `tools/review/`: compare options on your phone |

## Styles

Taste lives in **styles**, folders you can share like skills:

```
styles/printed/
  STYLE.md     frontmatter (name, description) + rules in plain words ("never scale-pop an entrance")
  style.json   {"extends": ["inked"], "blend": {...}, "anim": {...}, "editor": {...}, "rig": {...}, "face": {...}, "fonts": {...}, "foley": {...}}
```

Each section feeds one tool: the 3D renderer, 2D shots and styled footage, titles, the character rig, faces,
fonts and foley. A scene, an `anim.json` look or an `edit.json` theme picks styles with `"style": "printed"`
(or a list); a project can set them all at once with a `style.json` of its own. A file's own settings always win.

```bash
python tools/style.py list                  # shipped: inked, printed, soft, sepia-film
python tools/style.py rules printed         # the words, for you or your agent
python tools/style.py new my-taste --user   # ~/.config/papercut/styles/my-taste
python tools/style.py check my-taste
```

Searched in order: the project's `styles/`, `projects/styles/` (yours, for all your videos),
`~/.config/papercut/styles/`, then this repo's `styles/`. To share one, send the folder.

## License

Public domain ([the Unlicense](LICENSE)): use it for anything, no attribution needed.
The tools it installs have their own licences; [Remotion](docs/install.md#licences) needs a paid one for larger companies.
