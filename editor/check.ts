// Catch mistakes in edit.json before spending time on a render. Runs before every draft and
// render (errors stop it), or by itself: node editor/check.ts [project]
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { load, probe, withSounds, type Project } from './engine.ts';
import { readJson } from './project.ts';
import { animId, isAnimSrc, layout, shotDuration } from './shared/model.ts';

export async function check({ dir, edit, anim }: Project) {
  const errors: string[] = [], warnings: string[] = [];
  const at = (t: number) => `${t.toFixed(2)}s`;
  const frame = 1 / edit.fps;
  if (!edit.video.length) errors.push('edit.json has no shots');

  const ids = new Set<string>();
  for (const x of [...edit.video, ...edit.text, ...edit.audio]) {
    if (!x.id) errors.push('an item has no id');
    else if (ids.has(x.id)) errors.push(`${x.id}: id used twice`);
    ids.add(x.id);
  }

  const placed = layout(edit.video);
  const end = placed.at(-1)?.end ?? 0;
  for (const { shot: s, start } of placed) {
    const name = `shot ${s.id} at ${at(start)}`;
    if (!(shotDuration(s) >= frame)) { errors.push(`${name}: has no length (in ${s.in}, out ${s.out})`); continue; }
    if (shotDuration(s) < 0.25) warnings.push(`${name}: only ${at(shotDuration(s))} long`);
    if (!s.src) { warnings.push(`${name}: still a slate`); continue; }
    if (isAnimSrc(s.src)) {
      const a = anim?.shots.find((x) => x.id === animId(s.src!));
      if (!a) { errors.push(`${name}: no "${animId(s.src)}" in anim.json`); continue; }
      if (s.out > a.duration + frame) warnings.push(`${name}: runs ${at(s.out - a.duration)} past the animation, holds its last frame`);
      for (const l of a.layers) if (!l.hidden && !(await probe(dir, l.src))) errors.push(`${name}: missing layer ${l.src}`);
      continue;
    }
    const p = await probe(dir, s.src);
    if (!p?.video) { errors.push(`${name}: ${p ? 'no video in' : 'missing or unreadable'} ${s.src}`); continue; }
    const still = s.src.endsWith('.png'); // the renderer holds a PNG for as long as the shot lasts
    if (s.in < 0 || (!still && s.out > p.duration + 2 * frame)) errors.push(`${name}: ${s.in}-${s.out} is outside ${s.src} (${at(p.duration)} long)`);
  }

  const credits = await readJson<Record<string, unknown>>(path.join(dir, 'credits.json'), {});
  for (const a of edit.audio) {
    if (a.src.startsWith('music/') && !credits[a.src]) warnings.push(`audio ${a.id}: no license on record for ${a.src} (tools/music.py add)`);
    const p = await probe(dir, a.src);
    if (!p?.audio) errors.push(`audio ${a.id}: ${p ? 'no sound in' : 'missing or unreadable'} ${a.src}`);
    else if (!(a.out > a.in)) errors.push(`audio ${a.id}: has no length`);
    else if (a.in < 0 || a.start < 0 || a.in >= p.duration) errors.push(`audio ${a.id}: starts outside its file or the timeline`);
    else if (a.out > p.duration + 0.1) warnings.push(`audio ${a.id}: file ends ${at(a.out - p.duration)} early`);
    if (a.start + a.out - a.in > end + 0.1) warnings.push(`audio ${a.id}: cut off by the end of the video`);
  }

  const last: Record<string, { id: string; end: number }> = {};
  for (const t of [...edit.text].sort((a, b) => a.start - b.start)) {
    const name = `text ${t.id} at ${at(t.start)}`, style = t.style ?? 'caption';
    if (!(t.end - t.start >= frame) || t.start < 0) { errors.push(`${name}: has no length or starts before 0`); continue; }
    if (last[style] && t.start < last[style].end - frame) warnings.push(`${name}: overlaps ${last[style].id}`);
    const cps = t.text.length / (t.end - t.start);
    if (cps > 22) warnings.push(`${name}: too fast to read (${cps.toFixed(0)} characters/s)`);
    if (t.end > end + frame) warnings.push(`${name}: runs past the last shot, over black`);
    last[style] = { id: t.id, end: t.end };
  }
  return { errors, warnings };
}

export function report({ errors, warnings }: { errors: string[]; warnings: string[] }) {
  for (const e of errors) console.log(`ERROR ${e}`);
  for (const w of warnings) console.log(`warn  ${w}`);
  return !errors.length;
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const ok = report(await check(await withSounds(await load(process.argv[2]))));
  console.log(ok ? 'ok' : 'fix the errors before rendering');
  process.exit(ok ? 0 : 1);
}
