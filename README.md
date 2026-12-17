# Video workspace

Agent-driven video editing, one folder per video.

<table>
<tr>
<td><img src="docs/media/peekaboo.gif" width="100%"><br><sub>Characters that act and react: a jump scare, startle and shiver (<code>tools/cast</code>)</sub></td>
<td><img src="docs/media/jeepney.gif" width="100%"><br><sub>3D worlds with practical lights, a camera that rides along (<code>tools/blend</code>)</sub></td>
</tr>
<tr>
<td><img src="docs/media/interactions.gif" width="100%"><br><sub>The rig: hops that squash on landing, glances, greetings, bumps</sub></td>
<td><img src="docs/media/nerd.gif" width="100%"><br><sub>Close-ups and follow-alongs, face sets that swap on exact frames</sub></td>
</tr>
<tr>
<td colspan="2"><img src="docs/media/finale.gif" width="100%"><br><sub>Falling 3D text, the whole cast on cue with the music's beats</sub></td>
</tr>
</table>

<sub>From a showcase video made with papercut, in its author's own style (printed paper, grain, dither, on twos).
Out of the box the tools render plain; looks like this come from <a href="#styles">styles</a>.</sub>

```bash
# setup: FFmpeg, Node 22.18+, Python 3.14 or older
npm install
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt

# new video
tools/new_project.sh my-video
cd projects/my-video && claude
```

Workflow: `docs/workflow.md` (copied to `projects/CLAUDE.md` with your first project). `projects/` is yours: it is ignored here, so it can be its own private repo.

## Styles

papercut's tools render plain by default: outlines and flat tones, no grain, no dither, no "hand-drawn" timing.
Taste lives in **styles**, folders you can share like skills:

```
styles/printed/
  STYLE.md     frontmatter (name, description) + rules in plain words ("never scale-pop an entrance")
  style.json   {"extends": ["inked"], "blend": {...}, "anim": {...}, "editor": {...}, "rig": {...}, "face": {...}, "fonts": {...}, "foley": {...}}
```

Each section feeds one tool (3D renderer, 2D shots and styled footage, titles, character rig, faces, fonts, foley).
A scene, `anim.json` look or `edit.json` theme picks styles with `"style": "printed"` (or a list); a project can
set them all at once with a `style.json` of its own. A file's own settings always win.

```bash
python tools/style.py list               # shipped: inked, printed, soft, sepia-film
python tools/style.py rules printed      # the words, for you or your agent
python tools/style.py new my-taste --user   # ~/.config/papercut/styles/my-taste
```

Found in (first wins): the project's `styles/`, `projects/styles/` (yours, for all your videos),
`~/.config/papercut/styles/`, then the repo's `styles/`. To share one, send the folder.

## Characters

`tools/cast/`: `rig.py` (simple bodies that hop, squash, blink, emote, greet, bump), `motion.py` (camera
follow-alongs, lanes that never cross, exits that clear the frame, overlap and framing checks), `face.py`
(expression sets drawn from code). Start from `examples/hello/`.

## License

Public domain ([the Unlicense](LICENSE)): use it for anything, no attribution needed.
