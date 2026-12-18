# Video workflow

Each folder is one video. Work only in the current one; its own `CLAUDE.md` holds the brief, footage notes and decisions (keep it updated). Run commands from the project folder.

## Style

A project's taste comes from styles (`../../tools/style.py`; its top explains the format), never from the
tools' defaults, which are plain. Before making anything, read the rules of the styles the project uses
(`python ../../tools/style.py rules <names>`, or the project's `style.json`) and follow them. When the user
states a taste that should outlast this video, put it in a style (STYLE.md rule + style.json setting),
not only in this project.

## Steps

1. `clips.json`: tagged footage moments. Search it before rescanning footage; add what you find.
2. `plan.json`: scenes, script, clips.
3. `npm --prefix ../.. run build`: plan -> `edit.json`. Overwrites hand edits (one backup, `edit.prev.json`).
4. `edit.json`: the timeline. Edit directly. Lock in this order: voice and pacing, picture, then captions and sound.
5. `npm --prefix ../.. run draft` (`-- --from 12 --to 20` for a section): `exports/drafts/draft_NN.mp4`, half size, with timecode and shot ids. Look at the contact sheets it prints (changed shots only) and fix what's wrong before showing the user. Apply all their notes, then make one new draft.
6. `npm --prefix ../.. run render -- --of NN`: final of the approved draft, `exports/<name>.mp4`. Only when the user asks.

Drafts and renders run `npm run check` first and only redo shots that changed, so drafting often is cheap. Exact single frames: `node ../../editor/still.ts <sec>...`.

`anim.json` holds layered 2D shots, used as `src: "anim:<id>"`. Formats for all four files: `../../editor/shared/model.ts`. Media paths are relative to the project folder. If the format can't express an effect, say so; don't bolt it on silently.

## Tools (in `../../tools`; usage is at the top of each file)

| Task | Tool |
|---|---|
| 720p proxies, for scanning footage | `proxy.sh` |
| song beats | `beats.py` |
| record voice | `rec.sh` |
| clean voice (standard) | `audio/voice_clean.sh` |
| split a full read into sentences, drop retakes | `audio/segment_take.py` |
| narrate a script (TTS) | `tts/narrate.py` |
| sound effects | `audio/sfx.py` (`--list`); on the timeline `src: "sfx:thock"`, no file needed |
| sounds on animation cues (landings on the exact frame, little character chirps, recorded takes) | `audio/foley.py map.json cues.json... -o out.wav --length S` (map format at the top of the file) |
| design a new sound | a recipe (layers in JSON) in `audio/sounds/` or the project's `sounds/`; `audio/sfx.py try <name>` posts variations to the review page; then `sfx:<name>` |
| show options on the phone to compare, pick, note (Tailscale) | `review/review.py post <name> files...`; `serve` in background; read `feedback` |
| AI sound effect from a text prompt (realistic objects; ~2 min a take) | `audio/gen.py "<prompt>" -n 4 --post <name>` with `audio/.venv-moss/bin/python`; keep takes in `sfx/` |
| find licensed music, credits | `music.py` |
| sync two recordings by their audio (webcam + phone) | `audio/sync.py A B --guess <s>` |
| two synced recordings in one frame (inset), or a still under an inset | `video/pip.py` |
| cut a person out of footage | `video/matte.py` (needs `tools/audio/.venv-enhance`) |
| check for flicker and vanishing frames | `flicker.py` |
| paint animation layers, style footage to match | `anim/paint.py`, `anim/export.py`, `anim/footage.py` |
| 3D shot: toon 3D + 2D stickers + pen ribbons in one space (headless Blender) | `blend/render.sh scenes/<name>.json` -> `footage/3d/<name>.mp4` |
| characters that hop, emote and interact in those shots; camera follow-alongs, exits, checks | `cast/rig.py`, `cast/motion.py`, `cast/face.py` (example: `../../examples/hello`) |
| the look and feel: shareable styles (grain, dither, outlines, timing, fonts, title theme, rig, sounds) | `style.py list`, `style.py rules <names>`, `style.py new <name>` |
| free CC0 3D models (Poly Haven) for those shots | `blend/fetch.py --search <words>`, `blend/fetch.py <id>` |
| world land mask for a dotted-map floor | `blend/worldmap.py art/land.png` |

Python is `../../.venv/bin/python`, except `tts/` uses `../../tools/tts/.venv/bin/python`.

If a tool is missing something, `npm --prefix ../.. run doctor` says what to install.

## Gotchas

- faster-whisper: use `device="cpu", compute_type="int8"`; CUDA fails here.
- Sound should feel tactile: a touch sound on the exact frame something lands, snaps or appears. Spot cues, not beds.
- Loudness: -16 LUFS for YouTube, -14 for TikTok/Reels/Shorts.
- Chatterbox: exaggeration 0.4, cfg 0.4, no pitch shifting. Your own voice: a reference wav in `tools/tts/voices/`.
- 3D scenes: check with `--sheet` or `--still` (seconds) before a `--draft` video; an interrupted `--draft` or full render resumes where it stopped if the scene JSON and scene.py are unchanged; run one Blender render at a time (two heavy scenes exhaust 15 GB); a still takes ~5 s, a 6 s draft ~40 s. Ribbons are mesh tubes (Grease Pencil strokes don't hide behind meshes in renders). Example: `../../examples/hello`.
