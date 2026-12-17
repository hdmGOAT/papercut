// Turn a project's plan.json into a first cut, edit.json. Scene ends snap to the music's beats.
// usage: node editor/build.ts [project]   (the old edit.json is kept as edit.prev.json)
// With no project, uses the projects/<name> folder npm was started from.
import path from 'node:path';
import fsp from 'node:fs/promises';
import { execFile } from 'node:child_process';
import { promisify } from 'node:util';
import { buildCut, isAnimSrc, totalDuration, type Edit, type Plan } from './shared/model.ts';
import { projectDir, projectFromCwd, readJson, ROOT } from './project.ts';

const run = promisify(execFile);
const project = process.argv[2] ?? projectFromCwd();
if (!project) {
  console.error('usage: node editor/build.ts <project>');
  process.exit(1);
}
const dir = projectDir(project);
const editFile = path.join(dir, 'edit.json');
const plan = await readJson<Plan | null>(path.join(dir, 'plan.json'), null);
if (!plan?.scenes.length) throw new Error('plan.json has no scenes');
const old = await readJson<Edit | null>(editFile, null);

let beats: number[] = [];
if (plan.music) {
  const { src, start } = plan.music;
  const { stdout } = await run(path.join(ROOT, '.venv/bin/python'), ['-I', path.join(ROOT, 'tools/beats.py'), path.join(dir, src)], { maxBuffer: 1 << 24 });
  beats = (JSON.parse(stdout) as number[]).map((b) => +(b - start).toFixed(3)).filter((b) => b > 0);
}

// Frame rate: keep the old edit's, else match the first footage clip, else 30.
let fps = old?.fps;
const first = plan.scenes.flatMap((s) => s.clips).find((c) => !isAnimSrc(c.src));
if (!fps && first) {
  const { stdout } = await run('ffprobe', ['-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=avg_frame_rate', '-of', 'json', path.join(dir, first.src)]);
  const [n, d] = String(JSON.parse(stdout).streams?.[0]?.avg_frame_rate ?? '0/1').split('/').map(Number);
  if (n && d) fps = Math.round(n / d);
}

const edit = buildCut(plan, { fps: fps ?? 30, beats });
if (old?.video.length) await fsp.copyFile(editFile, path.join(dir, 'edit.prev.json'));
await fsp.writeFile(editFile, JSON.stringify(edit, null, 2) + '\n');
console.log(`edit.json: ${edit.video.length} shots, ${totalDuration(edit).toFixed(1)} s at ${edit.fps} fps, ${beats.length} beats`);
