// Render a project's edit.json. Run from the project folder, or give the project name.
//   node editor/render.ts [project]                  final  -> exports/<project>.mp4
//   node editor/render.ts [project] --of 3           final of exactly what draft 3 showed
//   node editor/render.ts [project] --draft          half size, timecode and shot ids burned in
//        [--from 12] [--to 20]                       only the shots in that range
// A draft writes exports/drafts/draft_NN.mp4, a snapshot (.json), and contact sheets of the
// shots that changed since the draft before.
import path from 'node:path';
import fsp from 'node:fs/promises';
import { parseArgs } from 'node:util';
import { check, report } from './check.ts';
import { load, render, sheets, withSounds } from './engine.ts';
import { readJson } from './project.ts';
import type { Anim, Edit } from './shared/model.ts';

type Snapshot = { edit: Edit; anim: Anim | null; shots: Record<string, string> };

const { values: o, positionals } = parseArgs({
  allowPositionals: true,
  options: { draft: { type: 'boolean', default: false }, from: { type: 'string' }, to: { type: 'string' }, of: { type: 'string' } },
});
const began = Date.now();
const p = await load(positionals[0]);
const drafts = path.join(p.dir, 'exports', 'drafts');
const draftFile = (n: number) => path.join(drafts, `draft_${String(n).padStart(2, '0')}`);
const rel = (f: string) => path.relative(p.dir, f);

if (o.of) {
  const snap = await readJson<Snapshot | null>(`${draftFile(+o.of)}.json`, null);
  if (!snap) throw new Error(`no draft ${o.of}`);
  Object.assign(p, { edit: snap.edit, anim: snap.anim });
}
const ready = await withSounds(p);
if (!report(await check(ready))) process.exit(1);

const names = await fsp.readdir(drafts).catch(() => [] as string[]);
const latest = Math.max(0, ...names.map((f) => +(f.match(/^draft_(\d+)\.json$/)?.[1] ?? 0)));
const out = o.draft ? `${draftFile(latest + 1)}.mp4` : path.join(p.dir, 'exports', `${p.name}.mp4`);
const range = { from: o.from ? +o.from : undefined, to: o.to ? +o.to : undefined };
if (!o.draft && (o.from || o.to)) throw new Error('--from and --to are for drafts');
const r = await render(ready, { draft: o.draft, out, ...range });

console.log(`${rel(out)}  ${r.total.toFixed(1)}s, ${r.rendered} of ${r.segs.length} shots re-rendered, ${((Date.now() - began) / 1000).toFixed(1)}s`);
console.log(`loudness ${r.lufs} LUFS, peak ${r.peak} dB${r.peak > -0.5 ? '  <- clipping' : ''}`);

if (o.draft) {
  const before = (await readJson<Snapshot | null>(`${draftFile(latest)}.json`, null))?.shots ?? {};
  const changed = r.segs.filter((s) => before[s.shot.id] !== s.content);
  const snap: Snapshot = { edit: p.edit, anim: p.anim, shots: { ...before, ...Object.fromEntries(r.segs.map((s) => [s.shot.id, s.content])) } };
  await fsp.writeFile(`${draftFile(latest + 1)}.json`, JSON.stringify(snap));
  console.log(`changed shots: ${changed.map((s) => s.shot.id).join(' ') || 'none'}`);
  for (const f of await sheets(out, changed, r.t0, p.edit.fps, `${draftFile(latest + 1)}_sheet`)) console.log(rel(f));
}
