#!/usr/bin/env python3
"""Find music you're allowed to use, and keep a record of where it came from. Run from a project folder.

    ../../tools/music.py search "ambient piano" [--min 60] [--max 400] [--page 2]
    ../../tools/music.py get <id>            -> music/<artist>-<title>.mp3, recorded in credits.json
    ../../tools/music.py add music/x.mp3 --title T --artist A --license "YouTube Audio Library" --url URL
    ../../tools/music.py credits             -> text to paste in the video description

Searches Openverse (Jamendo, Freesound, Wikimedia Commons; no account needed) and only shows
CC0, public domain and CC BY: fine in a monetised, edited video, CC BY with credit. NonCommercial,
NoDerivatives and ShareAlike are left out on purpose.
A license doesn't rule out an automatic Content ID claim; credits.json is the proof to dispute one.
"""
import argparse
import json
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

API = "https://api.openverse.org/v1/audio/"
CREDITS = Path("credits.json")
OK = {"cc0", "pdm", "by"}


def fetch(url):
    try:
        return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "music-search/1.0"}), timeout=60)
    except urllib.error.HTTPError as e:
        sys.exit(f"{urllib.parse.urlparse(url).netloc} answered {e.code}" + (" (rate limit, try later)" if e.code == 429 else ""))


def api(path="", **q):
    return json.load(fetch(API + path + ("?" + urllib.parse.urlencode(q) if q else "")))


def record(file, entry):
    data = json.loads(CREDITS.read_text()) if CREDITS.exists() else {}
    data[str(file)] = {**entry, "added": date.today().isoformat()}
    CREDITS.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def search(a):
    q = dict(license=",".join(sorted(OK)), page_size=20, page=a.page)
    hits = api(q=a.query, **q)["results"]
    words = a.query.split()
    if len(hits) < 5 and len(words) > 1 and a.page == 1:      # all words is strict; widen to any of them
        seen = {h["id"] for h in hits}
        hits += [h for h in api(q="|".join(words), **q)["results"] if h["id"] not in seen]
    hits = [h for h in hits if a.min <= (h["duration"] or 0) / 1000 <= a.max]
    for h in hits:
        s = h["duration"] // 1000
        print(f"{h['id']}  {s // 60}:{s % 60:02d}  {h['license']:4s} {h['title'][:44]} / {(h['creator'] or '?')[:24]}")
        print(f"    {', '.join((h.get('genres') or []) + [t['name'] for t in h.get('tags') or []][:8])}\n    listen: {h['foreign_landing_url']}")
    print(f"{len(hits)} tracks" if hits else "nothing; try fewer or broader words")


def get(a):
    if not re.fullmatch(r"[0-9a-f-]{36}", a.id):
        sys.exit("that isn't an id from search")
    h = api(a.id + "/")
    if h["license"] not in OK:
        sys.exit(f"license is {h['license']}, not usable")
    slug = lambda s: re.sub(r"[^a-z0-9]+", "-", (s or "unknown").lower()).strip("-")[:40] or "track"
    ext = (h.get("filetype") or "mp3").replace("mp32", "mp3")
    ext = ext if re.fullmatch(r"[a-z0-9]{2,4}", ext) else "mp3"
    Path("music").mkdir(exist_ok=True)
    file = Path("music") / f"{slug(h['creator'])}-{slug(h['title'])}.{ext}"
    tmp = file.with_suffix(".part")
    tmp.write_bytes(fetch(h["url"]).read())
    kind = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=codec_type", "-of", "csv=p=0", str(tmp)],
                          capture_output=True, text=True).stdout.strip()
    if not kind.startswith("audio"):
        tmp.unlink()
        sys.exit("the download isn't audio")
    tmp.rename(file)
    record(file, {"title": h["title"], "artist": h["creator"], "license": f"CC {h['license'].upper()} {h['license_version']}" if h["license"] == "by" else h["license"].upper(),
                  "license_url": h["license_url"], "url": h["foreign_landing_url"], "credit_required": h["license"] == "by"})
    print(file)


def add(a):
    if not Path(a.file).exists():
        sys.exit(f"no such file: {a.file}")
    record(Path(a.file), {"title": a.title, "artist": a.artist, "license": a.license, "url": a.url, "credit_required": not a.no_credit})


def credits(_):
    data = json.loads(CREDITS.read_text()) if CREDITS.exists() else {}
    used = {x["src"] for x in json.loads(Path("edit.json").read_text())["audio"]} if Path("edit.json").exists() else set(data)
    for file, c in data.items():
        if file in used and c["credit_required"]:
            print(f'Music: "{c["title"]}" by {c["artist"]} ({c["url"]}), {c["license"]}' + (f' {c["license_url"]}' if c.get("license_url") else ""))


ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
sub = ap.add_subparsers(required=True)
p = sub.add_parser("search"); p.set_defaults(f=search)
p.add_argument("query"); p.add_argument("--min", type=float, default=45); p.add_argument("--max", type=float, default=600); p.add_argument("--page", type=int, default=1)
p = sub.add_parser("get"); p.set_defaults(f=get); p.add_argument("id")
p = sub.add_parser("add"); p.set_defaults(f=add); p.add_argument("file")
for k in ("title", "artist", "license", "url"):
    p.add_argument(f"--{k}", required=True)
p.add_argument("--no-credit", action="store_true", help="the license doesn't ask for credit")
sub.add_parser("credits").set_defaults(f=credits)
a = ap.parse_args()
a.f(a)
