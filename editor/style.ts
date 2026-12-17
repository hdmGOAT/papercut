// Styles (see tools/style.py, the reference): shareable folders with a style.json whose sections
// configure each tool. The editor reads "anim" (the 2D look) and "editor" (titles and slates).
// Search order: <project>/styles/, projects/styles/, ~/.config/papercut/styles/, <repo>/styles/. A file's own keys win.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { ROOT } from './project.ts';

type Obj = Record<string, any>;
const isObj = (v: unknown): v is Obj => !!v && typeof v === 'object' && !Array.isArray(v);

export function merge(a: Obj, b: Obj): Obj {
  const out: Obj = { ...a };
  for (const [k, v] of Object.entries(b)) out[k] = isObj(v) && isObj(out[k]) ? merge(out[k], v) : v;
  return out;
}

const dirs = (project: string) => [path.join(project, 'styles'), path.join(path.dirname(path.resolve(project)), 'styles'), path.join(os.homedir(), '.config/papercut/styles'), path.join(ROOT, 'styles')];

function find(name: string, project: string): string {
  if (name.endsWith('.json')) {
    const p = path.resolve(project, name);
    if (fs.existsSync(p)) return p;
  }
  for (const d of dirs(project)) {
    const p = path.join(d, name);
    if (fs.existsSync(path.join(p, 'style.json'))) return path.join(p, 'style.json');
  }
  throw new Error(`style '${name}' not found in ${dirs(project).join(', ')}`);
}

function load(names: string | string[], project: string, seen = new Set<string>()): Obj {
  let s: Obj = {};
  for (const n of typeof names === 'string' ? [names] : names) {
    const p = find(n, project);
    if (seen.has(p)) continue;
    seen.add(p);
    const { extends: ext = [], ...own } = JSON.parse(fs.readFileSync(p, 'utf8'));
    s = merge(merge(s, load(ext, project, seen)), own);
  }
  return s;
}

/** The styles a file asks for ("style"), else the project's style.json, else none. */
function namesFor(obj: Obj | undefined, project: string): string[] {
  if (obj?.style) return typeof obj.style === 'string' ? [obj.style] : obj.style;
  return fs.existsSync(path.join(project, 'style.json')) ? ['style.json'] : [];
}

/** obj's section from its styles, underneath obj's own keys, over the plain defaults. */
export function styled<T extends Obj>(project: string, section: string, obj: Obj | undefined, defaults: T): T {
  const base = load(namesFor(obj, project), project)[section] ?? {};
  const { style: _, ...own } = obj ?? {};
  return merge(merge(defaults, base), own) as T;
}
