# Your first video

This takes you from a fresh [install](./install) to a finished mp4, then hands the work to an agent.

## A 2D shot

Copy the example into `projects/`, paint its layers, and render a draft:

```bash
cp -r examples/parallax projects/ && cd projects/parallax
../../.venv/bin/python paint_shot.py
npm --prefix ../.. run draft
```

You get `exports/drafts/draft_01.mp4`, a half-size video with the timecode and shot name on it, and a
contact sheet image to check at a glance.

Now change the look. In `anim.json`, set `"look": {"style": "sepia-film"}` and run the draft again.
When you like it, render the final of that draft:

```bash
npm --prefix ../.. run render -- --of 2
```

## A 3D scene with sound

This one needs Blender. It makes the clip from the home page. For the printed look, add
`"style": ["printed", "soft"]` to `SCENE` in `scenes/hello.py` first.

```bash
cp -r examples/hello projects/ && cd projects/hello        # from the repo folder
../../.venv/bin/python scenes/hello.py                     # writes the scene and its sound cues
../../tools/blend/render.sh scenes/hello.json --sheet      # 8 frames, to check
../../tools/blend/render.sh scenes/hello.json              # the full shot
mkdir -p sfx
../../.venv/bin/python ../../tools/audio/foley.py foley.json scenes/hello.cues.json -o sfx/hello.wav --length 6
npm --prefix ../.. run draft
```

`foley.json` says what each kind of cue sounds like, and `edit.json` puts the shot and its sound on the timeline.
Move something in `scenes/hello.py`, run the steps again, and the sound follows.

<CueDemo />

## Your own video

```bash
tools/new_project.sh my-video          # from the repo folder
cd projects/my-video && claude
```

Put any footage in `footage/`, then say what you want. The agent reads [the workflow notes](./workflow),
writes a plan, builds the timeline, and shows you a draft. Tell it what to change, in your own words.

| File | What it holds |
|---|---|
| `CLAUDE.md` | the brief, notes on your footage, and decisions so far |
| `plan.json` | scenes and script |
| `edit.json` | the timeline: shots, text and sound |
| `anim.json` | painted 2D shots |
| `scenes/*.json` | 3D scenes |
