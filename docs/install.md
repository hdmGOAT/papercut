# Install

Linux, or a Mac with Apple silicon on macOS 14 or later (on Windows, use WSL). You need [Node](https://nodejs.org) 22.18+, FFmpeg, and
[Blender](https://www.blender.org/download) if you want 3D scenes (tested on 5.2).

```bash
git clone https://github.com/hdmGOAT/papercut.git && cd papercut
npm run setup
```

That installs everything for editing, 2D, 3D, characters and sound effects: about 1.5 GB, inside this folder.
`npm run doctor` shows what works, what's missing and how to fix it. Both are safe to run again.

## Optional AI tools

Add only what you want, by name: `npm run setup narration cutout`.

| Name | What for | Needs |
|---|---|---|
| `narration` | narrate a script | ~9 GB |
| `voice-cleanup` | clean up a recorded voice | ~7 GB |
| `cutout` | cut a person out of footage | ~6 GB, shared with `voice-cleanup` |
| `sound-ai` | sound effects from a text prompt | NVIDIA card, ~19 GB |

Recording with `tools/rec.sh` needs PipeWire (Linux). The phone review page uses [Tailscale](https://tailscale.com).

## Licences

papercut itself is public domain. What it installs keeps its own licence:

- **Remotion** (draws titles and 2D shots) is free for individuals, non-profits and companies of up to 3 people.
  Larger companies need a [company licence](https://www.remotion.dev/docs/license).
- **Robust Video Matting** (`cutout`) is GPL-3.0.
- Chatterbox and Resemble Enhance are MIT; Kokoro and MOSS-SoundEffect are Apache-2.0.
- The bundled Liberation fonts are under the SIL Open Font License.
