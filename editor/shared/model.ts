// Data model shared by the command-line scripts and the Remotion composition.
// plan.json  = storyboard (scenes with script, notes, suggested clips)
// edit.json  = timeline (shots laid end to end, text and audio placed in time)
// All times are in seconds. Media paths are relative to the project folder.

export type Aspect = '16:9' | '9:16' | '1:1';

export type PlanClip = { src: string; in: number; out: number; note?: string };

export type Scene = {
  id: string;
  title: string;
  script: string; // what is said or shown as text
  notes: string; // ideas, shot directions
  duration: number; // target seconds
  clips: PlanClip[];
  caption: 'none' | 'caption' | 'title'; // how the script appears on screen
  sourceVolume: number; // 0..1, volume of the clips' own audio
  color?: string;
};

export type Plan = {
  version: 1;
  title: string;
  logline: string;
  audience: string;
  targetLength: number;
  aspect: Aspect;
  music: { src: string; start: number; volume: number } | null;
  scenes: Scene[];
};

export type Shot = {
  id: string;
  src: string | null; // null = title slate
  in: number;
  out: number;
  speed?: number;
  volume?: number;
  fadeIn?: number;
  fadeOut?: number;
  sceneId?: string;
  label?: string;
};

export type TextItem = {
  id: string;
  text: string;
  start: number;
  end: number;
  style?: 'caption' | 'title' | 'name'; // name: lower-left tag, first line bold, the rest smaller
  sceneId?: string;
};

export type AudioItem = {
  id: string;
  src: string; // a file, or "sfx:<kind>" for a generated sound (tools/audio/sfx.py --list)
  start: number; // position on the timeline; for a touch sound, the moment of contact
  in: number; // position in the source
  out: number; // for "sfx:", in/out may be left out: touch sounds have their own length
  seed?: number; // "sfx:" only: which variation; picked from the id when left out
  volume?: number;
  fadeIn?: number;
  fadeOut?: number;
  label?: string;
};

export type Edit = {
  version: 1;
  fps: number;
  width: number;
  height: number;
  beats?: number[]; // timeline seconds, used for snapping
  video: Shot[]; // played back to back, no gaps
  text: TextItem[];
  audio: AudioItem[];
};

// clips.json = tagged moments in the footage, a library to pull from when planning.
export type LibraryClip = {
  id: string;
  src: string;
  in: number;
  out: number;
  label: string;
  tags: string[];
  note?: string;
};
export type Library = { version: 1; clips: LibraryClip[] };
export const uid = (prefix: string) => `${prefix}_${Math.random().toString(36).slice(2, 8)}`;

export const dims = (aspect: Aspect) =>
  aspect === '9:16' ? { width: 1080, height: 1920 } : aspect === '1:1' ? { width: 1080, height: 1080 } : { width: 1920, height: 1080 };

export const shotDuration = (s: Shot) => Math.max(0, s.out - s.in) / (s.speed || 1);

export type Placed = { shot: Shot; index: number; start: number; end: number };

export function layout(video: Shot[]): Placed[] {
  let t = 0;
  return video.map((shot, index) => {
    const start = t;
    t += shotDuration(shot);
    return { shot, index, start, end: t };
  });
}

export function totalDuration(edit: Edit) {
  let end = layout(edit.video).at(-1)?.end ?? 0;
  for (const t of edit.text) end = Math.max(end, t.end);
  return Math.max(end, 1 / edit.fps);
}

export function snap(t: number, points: number[], tolerance: number) {
  let best = t;
  let dist = tolerance;
  for (const p of points) {
    const d = Math.abs(p - t);
    if (d < dist) {
      dist = d;
      best = p;
    }
  }
  return best;
}

export const emptyEdit = (aspect: Aspect = '16:9'): Edit => ({ version: 1, fps: 30, ...dims(aspect), video: [], text: [], audio: [] });

// Split a script into caption chunks: one per sentence or line.
function chunks(script: string) {
  return script
    .split(/\n+|(?<=[.!?])\s+/)
    .map((s) => s.trim())
    .filter(Boolean);
}

// Give each clip a share of the scene's duration, never more than the clip is long.
function allocate(lengths: number[], total: number) {
  const out = new Array(lengths.length).fill(0);
  let remaining = total;
  const order = lengths.map((l, i) => [l, i]).sort((a, b) => a[0] - b[0]);
  order.forEach(([len, i], k) => {
    const share = remaining / (order.length - k);
    out[i] = Math.min(len, share);
    remaining -= out[i];
  });
  return out;
}

// Turn the storyboard into a rough timeline.
export function buildCut(plan: Plan, opts: { fps?: number; beats?: number[] } = {}): Edit {
  const fps = opts.fps ?? 30;
  const beats = opts.beats ?? [];
  const edit: Edit = { version: 1, fps, ...dims(plan.aspect), video: [], text: [], audio: [] };
  if (beats.length) edit.beats = beats;
  let t = 0;
  for (const scene of plan.scenes) {
    const start = t;
    let end = start + Math.max(0.5, scene.duration);
    if (beats.length) end = snap(end, beats, 0.6);
    const dur = end - start;
    const volume = scene.sourceVolume;
    const clips = scene.clips.filter((c) => c.out > c.in);
    if (!clips.length) {
      edit.video.push({ id: uid('sh'), src: null, in: 0, out: dur, sceneId: scene.id, label: scene.title });
    } else {
      const shares = allocate(clips.map((c) => c.out - c.in), dur);
      clips.forEach((c, i) => {
        if (shares[i] <= 0.04) return;
        edit.video.push({ id: uid('sh'), src: c.src, in: c.in, out: c.in + shares[i], volume, sceneId: scene.id, label: scene.title });
      });
    }
    const sceneEnd = layout(edit.video).at(-1)?.end ?? start;
    const parts = scene.caption === 'none' ? [] : chunks(scene.script);
    parts.forEach((text, i) => {
      const span = (sceneEnd - start) / parts.length;
      edit.text.push({
        id: uid('tx'),
        text,
        start: +(start + i * span).toFixed(3),
        end: +(start + (i + 1) * span).toFixed(3),
        style: scene.caption === 'title' ? 'title' : 'caption',
        sceneId: scene.id,
      });
    });
    t = sceneEnd;
  }
  if (edit.video.length) {
    edit.video[0].fadeIn = 0.5;
    edit.video[edit.video.length - 1].fadeOut = 0.8;
  }
  if (plan.music) {
    edit.audio.push({
      id: uid('au'),
      src: plan.music.src,
      start: 0,
      in: plan.music.start,
      out: plan.music.start + t,
      volume: plan.music.volume,
      fadeOut: 1.5,
      label: 'music',
    });
  }
  return edit;
}

// ---------- animation (anim.json) ----------
// Stylised 2D shots: stacks of flat PNG layers at different depths, a keyframed camera
// for parallax, and one project-wide "look" (palette, dither, grain) applied at render.
// Camera x/y are in design pixels (anim.width x anim.height) at depth 1; a layer at depth d
// moves d times as far and zooms by 1 + (zoom - 1) * d. Times are seconds into the shot.
// A timeline shot plays one with src "anim:<shot id>" (in/out are seconds into the shot).

export type Ease = 'linear' | 'sine' | 'in' | 'out' | 'hold';

export type AnimLayer = {
  id: string;
  name: string;
  src: string; // PNG, relative to the project. RGB = tone (grey), A = coverage
  depth: number;
  blend: 'over' | 'add';
  opacity?: number;
  hidden?: boolean;
  pad: [number, number]; // how far the image extends past the frame on each side (design px)
  rev?: string; // cache buster, bumped when the PNG is regenerated
};

export type CamKey = { t: number; x: number; y: number; zoom: number; ease?: Ease }; // ease into this key
export type ValKey = { t: number; v: number; ease?: Ease };

export type AnimShot = {
  id: string;
  name: string;
  duration: number;
  layers: AnimLayer[]; // back to front
  camera: CamKey[];
  exposureKeys?: ValKey[]; // multiplies exposure over time (lights going down, etc.)
  exposure?: number;
  gamma?: number;
  notes?: string;
};

// Every effect is off by default; styles (tools/style.py, section "anim") or the look's own keys turn
// them on. "style" names the styles; the look's own keys win.
export type Look = {
  style?: string | string[];
  palette: string[]; // dark to light; the image is dithered between neighbouring tones
  dither: 'bayer8' | 'bayer4' | 'none';
  grain: number; // std of per-pixel noise, 0..0.15
  flicker: number; // std of per-frame brightness wobble
  vignette: number; // 0..1
  dust: number; // max specks per frame
  boilFps: number; // how often grain/flicker/dust change
};

export const PLAIN_LOOK: Look = { palette: ['#000000', '#ffffff'], dither: 'none', grain: 0, flicker: 0, vignette: 0, dust: 0, boilFps: 24 };

// Titles, captions and slates (styles' section "editor").
export type Theme = {
  font: string; // CSS font-family (an installed font)
  color: string;
  weight: number; // captions and name tags
  titleWeight: number;
  titleCase: 'upper' | 'none';
  shadow: boolean; // dark halo for legibility over footage
  slateColor: string;
};
export const PLAIN_THEME: Theme = {
  font: "'Liberation Sans', Arial, sans-serif", color: '#ffffff', weight: 500, titleWeight: 700, titleCase: 'none', shadow: true, slateColor: '#111111',
};

export type Anim = { version: 1; width: number; height: number; look: Look; shots: AnimShot[] };

export const ANIM_PREFIX = 'anim:';
export const isAnimSrc = (src: string | null | undefined): src is string => !!src && src.startsWith(ANIM_PREFIX);
export const animId = (src: string) => src.slice(ANIM_PREFIX.length);

export function easeFn(e: Ease | undefined, u: number) {
  u = Math.min(1, Math.max(0, u));
  switch (e) {
    case 'linear': return u;
    case 'in': return u * u * u;
    case 'out': return 1 - (1 - u) ** 3;
    case 'hold': return u < 1 ? 0 : 1;
    default: return 0.5 - 0.5 * Math.cos(Math.PI * u); // sine
  }
}

// Value of a keyframe track at time t. Keys must be sorted by t.
function track<K extends { t: number; ease?: Ease }>(keys: K[], t: number, mix: (a: K, b: K, u: number) => K): K | null {
  if (!keys.length) return null;
  if (t <= keys[0].t) return keys[0];
  for (let i = 1; i < keys.length; i++) {
    const a = keys[i - 1], b = keys[i];
    if (t <= b.t) return mix(a, b, easeFn(b.ease, (t - a.t) / Math.max(1e-6, b.t - a.t)));
  }
  return keys[keys.length - 1];
}

const lerp = (a: number, b: number, u: number) => a + (b - a) * u;

export function cameraAt(shot: AnimShot, t: number): CamKey {
  return (
    track(shot.camera, t, (a, b, u) => ({ t, x: lerp(a.x, b.x, u), y: lerp(a.y, b.y, u), zoom: lerp(a.zoom, b.zoom, u) })) ?? { t, x: 0, y: 0, zoom: 1 }
  );
}

export function exposureAt(shot: AnimShot, t: number) {
  const k = track(shot.exposureKeys ?? [], t, (a, b, u) => ({ t, v: lerp(a.v, b.v, u) }));
  return (shot.exposure ?? 1) * (k ? k.v : 1);
}
