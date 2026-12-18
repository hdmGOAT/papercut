// The renderer. Every shot becomes its own small video file with its captions burned in,
// cached by what's in it, then the files are joined without re-encoding. Changing one shot
// re-renders one shot. Sound is cached per shot too and mixed in one pass at the end.
import fs from 'node:fs';
import fsp from 'node:fs/promises';
import path from 'node:path';
import { execFile } from 'node:child_process';
import { promisify } from 'node:util';
import { hash, pool, projectDir, projectFromCwd, readJson, ROOT } from './project.ts';
import { compositionRev, draw, type AnimJob, type CardJob } from './browser.ts';
import { animId, isAnimSrc, layout, PLAIN_LOOK, PLAIN_THEME, type Anim, type Edit, type Shot } from './shared/model.ts';
import { styled } from './style.ts';

const REV = 1; // bump when the ffmpeg commands below change, so old cache files are not reused
const run = promisify(execFile);
const ffmpeg = (args: string[]) =>
  run('ffmpeg', ['-hide_banner', '-nostdin', '-v', 'error', '-y', ...args], { maxBuffer: 1 << 26 }).catch((e) => {
    throw new Error(`ffmpeg failed: ${String(e.stderr || e).trim().split('\n').slice(-6).join('\n')}`);
  });

export type Project = { name: string; dir: string; edit: Edit; anim: Anim | null };
export async function load(name = projectFromCwd()): Promise<Project> {
  if (!name) throw new Error('run this from a project folder, or give the project name');
  const dir = projectDir(name);
  const edit = await readJson<Edit | null>(path.join(dir, 'edit.json'), null);
  if (!edit) throw new Error('no edit.json yet');
  const anim = await readJson<Anim | null>(path.join(dir, 'anim.json'), null);
  if (anim) anim.look = styled(dir, 'anim', anim.look, PLAIN_LOOK);
  return { name, dir, edit, anim };
}

// ---------- media info ----------
export type Probe = { sig: string; duration: number; video: boolean; audio: boolean; height: number; codec: string; hdr: boolean };
const probes = new Map<string, Promise<Probe | null>>();
export function probe(dir: string, src: string): Promise<Probe | null> {
  const file = path.resolve(dir, src);
  if (!probes.has(file)) probes.set(file, (async () => {
    try {
      const st = await fsp.stat(file);
      const { stdout } = await run('ffprobe', ['-v', 'error', '-show_entries', 'format=duration:stream=codec_type,codec_name,height,color_transfer', '-of', 'json', file]);
      const j = JSON.parse(stdout), v = j.streams.find((s: any) => s.codec_type === 'video');
      return {
        sig: `${src}|${st.size}|${st.mtimeMs}`, duration: +j.format.duration || 0, video: !!v, audio: j.streams.some((s: any) => s.codec_type === 'audio'),
        height: v?.height ?? 0, codec: v?.codec_name ?? '', hdr: ['smpte2084', 'arib-std-b67'].includes(v?.color_transfer),
      };
    } catch { return null; }
  })());
  return probes.get(file)!;
}

// Generated sounds: "sfx:<kind>" items become files in .cache/sfx. Each item gets its own
// variation, so a row of ticks doesn't sound like one tick copied.
const SFX = path.join(ROOT, 'tools/audio/sfx.py');
// All recipe files that could shape this sound: the project's sounds/ and the shared ones.
// Built-in sounds (no recipe file) depend on none of them.
async function recipeText(dir: string, kind: string): Promise<string> {
  const dirs = [path.join(dir, 'sounds'), path.join(ROOT, 'tools/audio/sounds')];
  if (!dirs.some((d) => fs.existsSync(path.join(d, `${kind}.json`)))) return '';
  const parts = await Promise.all(dirs.map(async (d) => {
    const names = (await fsp.readdir(d).catch(() => [] as string[])).filter((n) => n.endsWith('.json')).sort();
    return Promise.all(names.map(async (n) => n + (await fsp.readFile(path.join(d, n), 'utf8'))));
  }));
  return parts.flat().join('\n');
}
export async function withSounds(p: Project): Promise<Project> {
  const rev = hash(await fsp.readFile(SFX, 'utf8'));
  const dir = path.join('.cache', 'sfx');
  await fsp.mkdir(path.join(p.dir, dir), { recursive: true });
  const audio = await pool(6, p.edit.audio, async (a) => {
    if (!a.src.startsWith('sfx:')) return a;
    const kind = a.src.slice(4), seed = a.seed ?? parseInt(hash(a.id).slice(0, 6), 16);
    const length = a.out > (a.in ?? 0) ? a.out - (a.in ?? 0) : 0;
    const recipe = await recipeText(p.dir, kind); // recipes nest other sounds, so any edit there re-renders
    const src = path.join(dir, `${kind.replace(/\W/g, '_')}_${hash([rev, recipe, kind, seed, length])}.wav`), file = path.join(p.dir, src);
    if (!fs.existsSync(file)) {
      const tmp = `${file}.${a.id}.part.wav`;
      await run(path.join(ROOT, '.venv/bin/python'), ['-I', SFX, kind, ...(length ? [String(length)] : []), tmp, '--seed', String(seed), '--dir', p.dir]).catch((e) => {
        throw new Error(`audio ${a.id}: ${String(e.stderr || e).trim().split('\n').at(-1)}`);
      });
      await fsp.rename(tmp, file);
    }
    return { ...a, src, in: 0, out: length || (await probe(p.dir, src))!.duration };
  });
  return { ...p, edit: { ...p.edit, audio } };
}

// ---------- the plan: which files are needed ----------
type Caption = { png: string; from: number; frames: number };
type Seg = { shot: Shot; n: number; from: number; frames: number; input: string | null; inAt: number; speed: number; fades: boolean; nearest: boolean; probe: Probe | null; captions: Caption[]; content: string };

async function plan(p: Project, pick: (from: number, to: number) => boolean) {
  const { dir, edit, anim } = p;
  const { fps, width, height } = edit;
  const F = (t: number) => Math.round(t * fps);
  const cache = path.join(dir, '.cache', 'render');
  await fsp.mkdir(cache, { recursive: true });
  const theme = styled(dir, 'editor', (edit as any).theme, PLAIN_THEME);
  const cards = new Map<string, CardJob>(), anims = new Map<string, AnimJob>();
  const card = (props: Pick<CardJob['props'], 'text' | 'slate'>) => {
    const full = { width, height, fps, frames: 1, theme, ...props };
    const out = path.join(cache, `card_${hash([compositionRev, full])}.png`);
    cards.set(out, { out, props: full });
    return out;
  };

  const placed = layout(edit.video);
  const end = placed.at(-1)?.end ?? 0;
  const tail = Math.max(0, ...edit.text.map((t) => t.end));
  if (F(tail) > F(end)) placed.push({ shot: { id: 'tail', src: 'black', in: 0, out: tail - end }, index: placed.length, start: end, end: tail });

  const segs: Seg[] = [];
  for (const { shot, index, start, end } of placed) {
    const from = F(start), frames = F(end) - from;
    if (frames < 1 || !pick(from, from + frames)) continue;
    const s: Seg = { shot, n: index + 1, from, frames, input: null, inAt: F(shot.in) / fps, speed: shot.speed || 1, fades: true, nearest: false, probe: null, captions: [], content: '' };
    let source: unknown = shot.src;
    if (!shot.src) s.input = source = card({ slate: shot.label ?? '' }) as any;
    else if (isAnimSrc(shot.src)) {
      const a = anim!.shots.find((x) => x.id === animId(shot.src!))!;
      // Drawn whole and trimmed like footage, so re-cutting it is free. A shot that fades is
      // drawn to length instead, because its fades go in before the dither.
      const fades = !!(shot.fadeIn || shot.fadeOut);
      const sigs = await Promise.all(a.layers.filter((l) => !l.hidden).map((l) => probe(dir, l.src).then((x) => x?.sig)));
      const one = { ...anim!, shots: [a] };
      const props = {
        fps, width, height, anim: one, grainStart: parseInt(hash(a.id).slice(0, 4), 16),
        frames: fades ? frames : Math.max(1, F(Math.max(a.duration, shot.out))),
        shot: fades ? { in: shot.in, speed: shot.speed, fadeIn: shot.fadeIn, fadeOut: shot.fadeOut } : { in: 0 },
      };
      // The art is drawn small with hard pixels. If it fits the frame exactly, keep it at its own size.
      s.nearest = anim!.width * height === anim!.height * width && width % anim!.width === 0;
      if (s.nearest) Object.assign(props, { width: anim!.width, height: anim!.height });
      s.input = path.join(cache, `anim_${hash([REV, compositionRev, props, sigs])}.mp4`);
      source = s.input;
      anims.set(s.input, { out: s.input, props });
      if (fades) Object.assign(s, { inAt: 0, speed: 1, fades: false });
    } else if (shot.src !== 'black') {
      s.probe = await probe(dir, shot.src);
      s.input = path.resolve(dir, shot.src);
      source = s.probe?.sig;
    }
    for (const t of edit.text) {
      const a = F(t.start), b = F(t.end);
      if (a < from + frames && b > from) s.captions.push({ png: card({ text: { text: t.text, style: t.style } }), from: a - from, frames: b - a });
    }
    s.content = hash([REV, source, s.inAt, s.speed, s.fades && [shot.fadeIn, shot.fadeOut], fps, width, height, frames, s.captions]);
    segs.push(s);
  }
  const missing = <T extends { out: string }>(m: Map<string, T>) => [...m.values()].filter((j) => !fs.existsSync(j.out));
  await draw(p.name, missing(cards), missing(anims));
  return { segs, cache, used: new Set<string>([...cards.keys(), ...anims.keys()]) };
}

// ---------- one shot ----------
const label = (s: string) => s.replace(/[^\w .-]/g, ' ');

// ffmpeg inputs and filter graph for a shot, ending in [out].
function graph(s: Seg, edit: Edit, draft: boolean) {
  const { fps } = edit;
  const W = draft ? edit.width / 2 : edit.width, H = draft ? edit.height / 2 : edit.height;
  const inputs: string[] = [];
  const sec = s.frames / fps;
  let v: string;
  const still = s.input?.endsWith('.png');
  if (!s.input) {
    inputs.push('-f', 'lavfi', '-i', `color=black:s=${W}x${H}:r=${fps}:d=${sec + 1}`);
    v = '[0:v]null';
  } else {
    // The GPU decodes big or heavily compressed sources; small ones start faster on the CPU.
    if (s.probe && (s.probe.height > 1100 || ['hevc', 'av1', 'vp9'].includes(s.probe.codec))) inputs.push('-hwaccel', 'cuda');
    if (still) inputs.push('-i', s.input);
    else inputs.push('-ss', s.inAt.toFixed(6), '-t', (sec * s.speed + 0.5).toFixed(3), '-i', s.input);
    const size = `scale=${W}:${H}:force_original_aspect_ratio=increase:flags=${s.nearest ? 'neighbor' : 'bicubic'}:out_color_matrix=bt709:out_range=tv,crop=${W}:${H},setsar=1`;
    v = still ? `[0:v]loop=-1:1,setpts=N/${fps}/TB,fps=${fps},${size}` : `[0:v]setpts=PTS/${s.speed},fps=${fps},${size},tpad=stop=-1:stop_mode=clone`;
    if (s.probe?.hdr) v += ',zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv';
  }
  v += `,trim=end_frame=${s.frames},format=yuv420p`;
  const { fadeIn = 0, fadeOut = 0 } = s.shot;
  if (s.fades && fadeIn) v += `,fade=in:st=0:d=${fadeIn}`;
  if (s.fades && fadeOut) v += `,fade=out:st=${Math.max(0, sec - fadeOut)}:d=${fadeOut}`;
  let g = `${v}[v0]`;
  // A caption is one image. It fades on its own clock, then is cut to the part over this shot.
  s.captions.forEach((c, i) => {
    inputs.push('-i', c.png);
    const skip = Math.max(0, -c.from), len = c.frames / fps;
    g += `;[${i + 1}:v]scale=${W}:${H}:out_color_matrix=bt709:out_range=tv,format=yuva420p,loop=-1:1,setpts=N/${fps}/TB,fps=${fps},fade=in:st=0:d=0.15:alpha=1,fade=out:st=${Math.max(0, len - 0.15)}:d=0.15:alpha=1,`
      + `trim=start_frame=${skip}:end_frame=${Math.min(c.frames, skip + s.frames)},setpts=PTS-STARTPTS+${Math.max(0, c.from)}/${fps}/TB[c${i}]`
      + `;[v${i}][c${i}]overlay=eof_action=pass:repeatlast=0[v${i + 1}]`;
  });
  const tag = draft ? `drawtext=font='Liberation Sans':text='%{pts\\:hms\\:${(s.from / fps).toFixed(4)}}  #${s.n} ${label(s.shot.id)}':x=8:y=8:fontsize=${Math.round(Math.min(W, H) / 24)}:fontcolor=white:box=1:boxcolor=black@0.6:boxborderw=4,` : '';
  g += `;[v${s.captions.length}]${tag}setparams=colorspace=bt709:color_primaries=bt709:color_trc=bt709:range=tv[out]`;
  return { inputs, g };
}

// Encoder choice, measured on an RTX 3050 + Ryzen 2700: the GPU is 3-4x faster than x264 crf 18
// with a higher VMAF; for half-size drafts x264 ultrafast wins on start-up time. Without an NVIDIA
// card, finals use x264 crf 18.
const DRAFT = ['-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '23'];
const NVENC = ['-c:v', 'h264_nvenc', '-preset', 'p4', '-tune', 'hq', '-rc', 'vbr', '-cq', '19', '-b:v', '0', '-maxrate', '60M', '-bufsize', '120M'];
const X264 = ['-c:v', 'libx264', '-preset', 'medium', '-crf', '18'];
let finalCodec: Promise<string[]> | undefined;
const final = () => (finalCodec ??= ffmpeg(['-f', 'lavfi', '-i', 'nullsrc=s=256x256:d=0.1', ...NVENC, '-f', 'null', '-']).then(() => NVENC, () => X264));

const part = (file: string) => file.replace(/(\.\w+)$/, '.part$1');
// Two shots can need the same cache file (identical silent sound, say): the second waits for the first.
const making = new Map<string, Promise<boolean>>();
async function cached(file: string, make: (tmp: string) => Promise<unknown>) {
  if (fs.existsSync(file)) return false;
  if (!making.has(file)) {
    making.set(file, (async () => {
      try {
        await make(part(file));
        await fsp.rename(part(file), file);
        return true;
      } finally {
        making.delete(file);
      }
    })());
  }
  return making.get(file)!;
}

const RATE = 48000;
async function soundFor(s: Seg, fps: number, out: string) {
  // Cut on exact samples, so sound can't drift from picture over many shots.
  const samples = Math.round(((s.from + s.frames) * RATE) / fps) - Math.round((s.from * RATE) / fps);
  const sec = s.frames / fps, { volume = 1, fadeIn = 0, fadeOut = 0 } = s.shot;
  const silent = !s.probe?.audio || volume <= 0;
  let a = silent ? '' : `atempo=${s.speed},volume=${volume},`;
  if (!silent && fadeIn) a += `afade=in:st=0:d=${fadeIn}:curve=tri,`;
  if (!silent && fadeOut) a += `afade=out:st=${Math.max(0, sec - fadeOut)}:d=${fadeOut}:curve=tri,`;
  const input = silent ? ['-f', 'lavfi', '-i', `anullsrc=r=${RATE}:cl=stereo`] : ['-ss', s.inAt.toFixed(6), '-t', (sec * s.speed + 0.2).toFixed(3), '-i', s.input!];
  await ffmpeg([...input, '-vn', '-af', `aresample=${RATE}:async=1:first_pts=0,aformat=channel_layouts=stereo,${a}apad,atrim=end_sample=${samples}`, '-c:a', 'pcm_f32le', out]);
}

// ---------- the whole thing ----------
export type Options = { draft: boolean; from?: number; to?: number; out: string };

export async function render(p: Project, o: Options) {
  const { edit, dir } = p;
  const { fps } = edit;
  const a = (o.from ?? 0) * fps, b = (o.to ?? Infinity) * fps;
  const { segs, cache, used } = await plan(p, (from, to) => to > a && from < b);
  if (!segs.length) throw new Error('nothing in that range');

  const keep = (f: string) => (used.add(f), f);
  const codec = o.draft ? DRAFT : await final();
  const made = await pool(o.draft ? 6 : 4, segs, async (s) => {
    const video = keep(path.join(cache, `${o.draft ? 'draft' : 'final'}_${hash([s.content, o.draft ? [codec, s.from, s.n, s.shot.id] : codec])}.mp4`));
    const { shot } = s;
    const audio = keep(path.join(cache, `sound_${hash([REV, s.probe?.audio ? [s.probe.sig, s.inAt, s.speed, shot.volume, shot.fadeIn, shot.fadeOut] : 0, fps, s.frames, (s.from * RATE) % fps])}.wav`));
    const { inputs, g } = graph(s, edit, o.draft);
    const [fresh] = await Promise.all([
      cached(video, (tmp) => ffmpeg([...inputs, '-filter_complex', g, '-map', '[out]', '-frames:v', String(s.frames), '-an', ...codec, '-video_track_timescale', '90000', tmp])),
      cached(audio, (tmp) => soundFor(s, fps, tmp)),
    ]);
    return { video, audio, fresh };
  });

  // Join the pictures, mix the sound.
  await fsp.mkdir(path.dirname(o.out), { recursive: true });
  const list = async (name: string, key: 'video' | 'audio') => {
    const file = path.join(cache, name);
    await fsp.writeFile(file, 'ffconcat version 1.0\n' + made.map((m, i) => `file ${path.basename(m[key])}\n${key === 'video' ? `duration ${(segs[i].frames / fps).toFixed(6)}\n` : ''}`).join(''));
    return ['-f', 'concat', '-i', file];
  };
  const t0 = segs[0].from / fps, last = segs.at(-1)!, total = (last.from + last.frames) / fps - t0;
  const inputs = [...(await list('video.txt', 'video')), ...(await list('audio.txt', 'audio'))];
  const items = edit.audio.filter((x) => x.start < t0 + total && x.start + x.out - x.in > t0);
  let g = '', names = '[1:a]';
  items.forEach((x, i) => {
    const len = x.out - x.in, { volume = 1, fadeIn = 0, fadeOut = 0 } = x;
    inputs.push('-ss', String(x.in), '-t', String(len), '-i', path.resolve(dir, x.src));
    g += `[${i + 2}:a]aresample=${RATE}:async=1:first_pts=0,aformat=channel_layouts=stereo,volume=${volume}`;
    if (fadeIn) g += `,afade=in:st=0:d=${fadeIn}:curve=tri`;
    if (fadeOut) g += `,afade=out:st=${Math.max(0, len - fadeOut)}:d=${fadeOut}:curve=tri`;
    const at = x.start - t0;
    g += at >= 0 ? `,adelay=${Math.round(at * RATE)}S:all=1` : `,atrim=start=${-at},asetpts=PTS-STARTPTS`;
    g += `[a${i}];`;
    names += `[a${i}]`;
  });
  g += `${names}amix=inputs=${items.length + 1}:normalize=0:duration=first,ebur128=peak=sample:framelog=quiet[a]`;
  const tmp = part(o.out);
  const { stderr } = await ffmpeg(['-v', 'info', '-nostats', ...inputs, '-filter_complex', g, '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', o.draft ? '128k' : '320k', '-movflags', '+faststart', tmp]);
  await fsp.rename(tmp, o.out);

  // Keep what this cut uses; drop anything else that hasn't been needed for a week.
  const now = new Date(), week = 7 * 86400e3;
  for (const f of await fsp.readdir(cache)) {
    const file = path.join(cache, f);
    if (used.has(file)) await fsp.utimes(file, now, now);
    else if (+now - (await fsp.stat(file)).mtimeMs > week) await fsp.rm(file);
  }
  const summary = stderr.slice(stderr.lastIndexOf('Summary:'));
  return {
    segs, t0, total, rendered: made.filter((m) => m.fresh).length,
    lufs: +(summary.match(/I:\s+(-?[\d.]+)/)?.[1] ?? NaN), peak: +(summary.match(/Peak:\s+(-?[\d.]+)/)?.[1] ?? NaN),
  };
}

// Full-quality single frames, straight from the same graph as the final render.
export async function stills(p: Project, times: number[]) {
  const { fps } = p.edit;
  const frames = times.map((t) => Math.round(t * fps));
  const { segs } = await plan(p, (from, to) => frames.some((f) => f >= from && f < to));
  const dir = path.join(p.dir, '.cache', 'stills');
  await fsp.mkdir(dir, { recursive: true });
  return pool(6, frames, async (f, i) => {
    const s = segs.find((x) => f >= x.from && f < x.from + x.frames);
    if (!s) throw new Error(`${times[i]}s is past the end`);
    const out = path.join(dir, `t${times[i]}.png`);
    const { inputs, g } = graph(s, p.edit, false);
    await ffmpeg([...inputs, '-filter_complex', `${g};[out]select=eq(n\\,${f - s.from})[one]`, '-map', '[one]', '-frames:v', '1', '-update', '1', out]);
    return out;
  });
}

// Contact sheets from a draft: one row per shot (first, middle, last frame), 6 shots per image.
export async function sheets(video: string, segs: Seg[], t0: number, fps: number, base: string) {
  const pages: Seg[][] = [];
  for (let i = 0; i < segs.length; i += 6) pages.push(segs.slice(i, i + 6));
  return pool(3, pages, async (rows, i) => {
    const start = Math.round(t0 * fps), out = `${base}_${i + 1}.jpg`;
    const picks = rows.flatMap((s) => [0, Math.floor(s.frames / 2), s.frames - 1].map((f) => s.from + f - start));
    const inputs = picks.flatMap((f) => ['-ss', Math.max(0, (f - 0.25) / fps).toFixed(4), '-i', video]);
    const g = picks.map((_, k) => `[${k}:v]trim=end_frame=1,setpts=0,scale=480:-2[p${k}]`).join(';')
      + `;${picks.map((_, k) => `[p${k}]`).join('')}concat=n=${picks.length}:v=1,tile=3x${rows.length}:padding=4[o]`;
    await ffmpeg([...inputs, '-filter_complex', g, '-map', '[o]', '-frames:v', '1', '-update', '1', '-q:v', '4', out]);
    return out;
  });
}
