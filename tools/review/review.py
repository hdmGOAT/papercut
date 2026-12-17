#!/usr/bin/env python3
"""Review page: post options (sounds, videos, stills), compare them side by side on the phone,
pick one and leave notes. Served over Tailscale only.

    .venv/bin/python tools/review/review.py post <name> a.wav b.wav c.wav [--note "softer -> harder"]
                                                 [--labels soft,mid,hard]
    .venv/bin/python tools/review/review.py serve [--port 8000]     (run in the background)
    .venv/bin/python tools/review/review.py feedback [<group>] [--all]   picks and notes, for Claude
    .venv/bin/python tools/review/review.py list

One store for the whole repo: review/ at the root (gitignored). Files are copied in, so scratch
files can be posted. Posting the same name again makes a new round (paper-fold-2). Each group is
tagged with the project folder it was posted from. The page polls, so new posts show up on their own.

serve binds to this machine's Tailscale IPv4 only (falls back to 127.0.0.1 if Tailscale is off),
never 0.0.0.0. Picks and notes are saved to review/feedback.json as they are made.
"""
import argparse, datetime, json, mimetypes, os, re, shutil, subprocess, sys, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STORE = ROOT / 'review'
INDEX = STORE / 'index.json'
FEEDBACK = STORE / 'feedback.json'
PAGE = Path(__file__).with_name('page.html')
LOCK = threading.Lock()

AUDIO = {'.wav', '.mp3', '.flac', '.ogg', '.m4a', '.aac'}
VIDEO = {'.mp4', '.mov', '.webm', '.m4v'}
IMAGE = {'.png', '.jpg', '.jpeg', '.webp', '.gif', '.svg'}


def load(p, default):
    try:
        return json.loads(p.read_text())
    except FileNotFoundError:
        return default


def save(p, data):
    tmp = p.with_suffix('.tmp')
    tmp.write_text(json.dumps(data, indent=1))
    tmp.replace(p)


def kind(path):
    e = path.suffix.lower()
    return 'audio' if e in AUDIO else 'video' if e in VIDEO else 'image' if e in IMAGE else 'file'


def peaks(path, n=400):
    """Min/max envelope for drawing a waveform; None if the file can't be read."""
    try:
        import numpy as np, soundfile as sf
        x, sr = sf.read(str(path), always_2d=True)
        x = x.mean(axis=1)
        if not len(x):
            return None
        chunks = np.array_split(x, min(n, len(x)))
        return {'dur': len(x) / sr, 'max': [round(float(c.max()), 3) for c in chunks],
                'min': [round(float(c.min()), 3) for c in chunks]}
    except Exception:
        return None


def media_info(path):
    try:
        out = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration:stream=width,height',
                              '-of', 'json', str(path)], capture_output=True, text=True, timeout=20).stdout
        j = json.loads(out)
        info = {'dur': float(j.get('format', {}).get('duration', 0) or 0)}
        for s in j.get('streams', []):
            if s.get('width'):
                info.update(w=s['width'], h=s['height'])
                break
        return info
    except Exception:
        return {}


def slug(s):
    return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-') or 'group'


def project_tag():
    cwd = Path.cwd().resolve()
    try:
        rel = cwd.relative_to(ROOT / 'projects')
        return rel.parts[0] if rel.parts else None
    except ValueError:
        return None


def cmd_post(a):
    files = [Path(f) for f in a.files]
    missing = [str(f) for f in files if not f.is_file()]
    if missing:
        sys.exit('not found: ' + ', '.join(missing))
    labels = a.labels.split(',') if a.labels else []
    if labels and len(labels) != len(files):
        sys.exit(f'{len(labels)} labels for {len(files)} files')
    with LOCK:
        STORE.mkdir(exist_ok=True)
        idx = load(INDEX, [])
        base, gid, n = slug(a.name), slug(a.name), 1
        taken = {g['id'] for g in idx}
        while gid in taken:
            n += 1
            gid = f'{base}-{n}'
        d = STORE / gid
        d.mkdir()
        opts = []
        for i, f in enumerate(files):
            key = chr(ord('a') + i) if i < 26 else f'o{i}'
            dst = d / f'{key}{f.suffix.lower()}'
            shutil.copy2(f, dst)
            o = {'key': key, 'label': labels[i] if labels else key.upper(), 'file': f'{gid}/{dst.name}',
                 'kind': kind(dst), 'source': str(f.resolve()), 'bytes': dst.stat().st_size}
            if o['kind'] == 'audio':
                o['wave'] = peaks(dst)
            if o['kind'] in ('audio', 'video'):
                o.update(media_info(dst))
            opts.append(o)
        g = {'id': gid, 'name': a.name, 'round': n, 'note': a.note or '', 'project': project_tag(),
             'posted': datetime.datetime.now().isoformat(timespec='seconds'), 'options': opts}
        idx.append(g)
        save(INDEX, idx)
    print(f'posted {gid}: {len(opts)} option(s)')
    ip = tailscale_ip()
    if ip:
        print(f'http://{ip}:8000/#{gid}  (if the server is running)')


def cmd_list(a):
    idx, fb = load(INDEX, []), load(FEEDBACK, {})
    for g in idx:
        f = fb.get(g['id'], {})
        pick = f.get('pick')
        print(f"{g['id']:28} {len(g['options'])} opts  {g.get('project') or '-':14} {g['posted']}"
              f"  {'pick=' + pick if pick else ''}{'  notes' if any(f.get('notes', {}).values()) else ''}")


def cmd_feedback(a):
    idx, fb = load(INDEX, []), load(FEEDBACK, {})
    groups = [g for g in idx if g['id'] == a.group] if a.group else idx
    if a.group and not groups:
        sys.exit(f'no group {a.group}')
    shown = 0
    for g in groups:
        f = fb.get(g['id'], {})
        notes = {k: v for k, v in f.get('notes', {}).items() if v.strip()}
        if not (a.all or a.group or f.get('pick') or notes):
            continue
        shown += 1
        labels = {o['key']: o['label'] for o in g['options']}
        src = {o['key']: o['source'] for o in g['options']}
        print(f"== {g['id']}  ({g['name']}, round {g['round']}{', ' + g['project'] if g.get('project') else ''})")
        if g['note']:
            print(f"   posted note: {g['note']}")
        p = f.get('pick')
        print(f"   pick: {labels.get(p, p) + '  <- ' + src[p] if p in src else 'none'}")
        if notes.get('group'):
            print(f"   note on group: {notes['group']}")
        for k, v in notes.items():
            if k != 'group':
                print(f"   note on {labels.get(k, k)}: {v}")
        if f.get('updated'):
            print(f"   updated {f['updated']}")
    if not shown:
        print('no picks or notes yet')


def tailscale_ip():
    try:
        out = subprocess.run(['tailscale', 'ip', '-4'], capture_output=True, text=True, timeout=5).stdout.split()
        return out[0] if out else None
    except Exception:
        return None


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def log_message(self, *args):
        pass

    def send(self, code, body, ctype='application/json', extra=None):
        if isinstance(body, (dict, list)):
            body = json.dumps(body).encode()
        elif isinstance(body, str):
            body = body.encode()
        self.send_response(code)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != 'HEAD':
            self.wfile.write(body)

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        path = self.path.split('?')[0]
        if path in ('/', '/index.html'):
            return self.send(200, PAGE.read_bytes(), 'text/html; charset=utf-8')
        if path == '/api/state':
            return self.send(200, {'groups': load(INDEX, []), 'feedback': load(FEEDBACK, {})})
        if path.startswith('/media/'):
            return self.media(path[len('/media/'):])
        self.send(404, {'error': 'not found'})

    def media(self, rel):
        f = (STORE / rel).resolve()
        if STORE.resolve() not in f.parents or not f.is_file():
            return self.send(404, {'error': 'not found'})
        size = f.stat().st_size
        ctype = mimetypes.guess_type(f.name)[0] or 'application/octet-stream'
        start, end = 0, size - 1
        rng = self.headers.get('Range')
        m = re.match(r'bytes=(\d*)-(\d*)', rng or '')
        if m and (m[1] or m[2]):  # Safari needs real byte ranges to play video
            if m[1]:
                start = int(m[1])
                end = min(int(m[2]), size - 1) if m[2] else size - 1
            else:
                start = max(0, size - int(m[2]))
            if start > end:
                return self.send(416, b'', extra={'Content-Range': f'bytes */{size}'})
        n = end - start + 1
        self.send_response(206 if m and (m[1] or m[2]) else 200)
        self.send_header('Content-Type', ctype)
        self.send_header('Accept-Ranges', 'bytes')
        self.send_header('Content-Length', str(n))
        if m and (m[1] or m[2]):
            self.send_header('Content-Range', f'bytes {start}-{end}/{size}')
        self.end_headers()
        if self.command == 'HEAD':
            return
        with open(f, 'rb') as fh:
            fh.seek(start)
            left = n
            try:
                while left:
                    chunk = fh.read(min(1 << 16, left))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    left -= len(chunk)
            except (BrokenPipeError, ConnectionResetError):
                pass

    def do_POST(self):
        if self.path != '/api/feedback':
            return self.send(404, {'error': 'not found'})
        try:
            body = json.loads(self.rfile.read(int(self.headers.get('Content-Length', 0))))
            gid = body['group']
        except Exception:
            return self.send(400, {'error': 'bad request'})
        with LOCK:
            if gid not in {g['id'] for g in load(INDEX, [])}:
                return self.send(404, {'error': 'no such group'})
            fb = load(FEEDBACK, {})
            f = fb.setdefault(gid, {'pick': None, 'notes': {}})
            if 'pick' in body:
                f['pick'] = body['pick']
            if 'note' in body:
                f['notes'][str(body.get('key', 'group'))] = str(body['note'])[:4000]
            f['updated'] = datetime.datetime.now().isoformat(timespec='seconds')
            save(FEEDBACK, fb)
        self.send(200, f)


def cmd_serve(a):
    STORE.mkdir(exist_ok=True)
    host = a.host or tailscale_ip() or '127.0.0.1'
    srv = ThreadingHTTPServer((host, a.port), Handler)
    print(f'review page: http://{host}:{a.port}/', flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('post'); p.add_argument('name'); p.add_argument('files', nargs='+')
    p.add_argument('--note'); p.add_argument('--labels', help='comma-separated, one per file')
    p = sub.add_parser('serve'); p.add_argument('--port', type=int, default=8000)
    p.add_argument('--host', help='default: Tailscale IPv4')
    p = sub.add_parser('feedback'); p.add_argument('group', nargs='?'); p.add_argument('--all', action='store_true')
    sub.add_parser('list')
    a = ap.parse_args()
    {'post': cmd_post, 'serve': cmd_serve, 'feedback': cmd_feedback, 'list': cmd_list}[a.cmd](a)


if __name__ == '__main__':
    main()
