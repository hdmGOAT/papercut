// Shared by the command-line scripts: find the project, read its JSON, and serve its media
// to the headless renderer (Remotion loads footage over http).
import crypto from 'node:crypto';
import http from 'node:http';
import fs from 'node:fs';
import fsp from 'node:fs/promises';
import path from 'node:path';
import { pipeline } from 'node:stream/promises';
import { fileURLToPath } from 'node:url';

export const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
export const PROJECTS = path.join(ROOT, 'projects');

const TYPES: Record<string, string> = {
  '.mp4': 'video/mp4', '.m4v': 'video/mp4', '.mov': 'video/quicktime', '.webm': 'video/webm', '.mkv': 'video/x-matroska',
  '.wav': 'audio/wav', '.mp3': 'audio/mpeg', '.m4a': 'audio/mp4', '.aac': 'audio/aac', '.flac': 'audio/flac', '.ogg': 'audio/ogg',
  '.opus': 'audio/ogg', '.jpg': 'image/jpeg', '.png': 'image/png', '.svg': 'image/svg+xml',
};

// The projects/<name> folder the command was started from, if any.
export function projectFromCwd() {
  const name = path.relative(PROJECTS, process.env.INIT_CWD ?? process.cwd()).split(path.sep)[0];
  return name && name !== '..' ? name : undefined;
}

export function projectDir(name: string) {
  const dir = path.join(PROJECTS, name);
  if (!/^[a-z0-9][a-z0-9._-]*$/i.test(name) || !fs.existsSync(dir)) throw new Error(`no such project: ${name}`);
  return dir;
}

// Parsed JSON, or the fallback when the file doesn't exist. Broken JSON is an error.
export async function readJson<T>(file: string, fallback: T): Promise<T> {
  const text = await fsp.readFile(file, 'utf8').catch((e) => {
    if (e.code === 'ENOENT') return null;
    throw e;
  });
  return text === null ? fallback : JSON.parse(text);
}

export const hash = (x: unknown) => crypto.createHash('sha1').update(JSON.stringify(x)).digest('hex').slice(0, 16);

// Run fn over items, at most n at a time.
export async function pool<T, R>(n: number, items: T[], fn: (item: T, i: number) => Promise<R>): Promise<R[]> {
  const out: R[] = new Array(items.length);
  let next = 0;
  await Promise.all(Array.from({ length: Math.min(n, items.length) }, async () => {
    while (next < items.length) {
      const i = next++;
      out[i] = await fn(items[i], i);
    }
  }));
  return out;
}

// Serves one project's files at /media/<project>/<path>, with range requests, on a free local port.
export async function serveMedia(project: string) {
  const dir = projectDir(project);
  const server = http.createServer(async (req, res) => {
    const parts = new URL(req.url ?? '/', 'http://x').pathname.split('/').filter(Boolean).map(decodeURIComponent);
    const file = path.resolve(dir, parts.slice(2).join('/'));
    const stat = parts[0] === 'media' && parts[1] === project && file.startsWith(dir + path.sep) ? await fsp.stat(file).catch(() => null) : null;
    if (!stat?.isFile()) return void res.writeHead(404).end();
    const headers = {
      'access-control-allow-origin': '*', 'accept-ranges': 'bytes',
      'content-type': TYPES[path.extname(file).toLowerCase()] ?? 'application/octet-stream',
    };
    const range = req.headers.range?.match(/bytes=(\d*)-(\d*)/);
    const start = !range ? 0 : range[1] ? +range[1] : Math.max(0, stat.size - +range[2]);
    const end = range?.[1] && range[2] ? Math.min(+range[2], stat.size - 1) : stat.size - 1;
    if (range) res.writeHead(206, { ...headers, 'content-range': `bytes ${start}-${end}/${stat.size}`, 'content-length': end - start + 1 });
    else res.writeHead(200, { ...headers, 'content-length': stat.size });
    if (req.method === 'HEAD') return void res.end();
    pipeline(fs.createReadStream(file, range ? { start, end } : {}), res).catch(() => {}); // client hung up (seek)
  });
  await new Promise<void>((r) => server.listen(0, '127.0.0.1', r));
  return { server, mediaBase: `http://127.0.0.1:${(server.address() as { port: number }).port}/media/${project}` };
}
