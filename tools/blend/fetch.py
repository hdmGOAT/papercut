"""Fetch CC0 3D models from Poly Haven (polyhaven.com, no attribution required) into the
project, ready for a scene's {"type": "model", "file": ...}.

  ../../.venv/bin/python ../../tools/blend/fetch.py --search duck     # find ids
  ../../.venv/bin/python ../../tools/blend/fetch.py boombox rubber_duck_toy [--res 2k]

Writes footage/models/<id>/<id>_<res>.gltf (+ textures) and prints the path. Models are
real-world scale (an apple is 0.1 m), so scale them up to compose; their own facing
varies, so check rotations with render.sh --still before laying out a scene.
"""
import json
import os
import sys
import urllib.request

UA = {"User-Agent": "papercut-asset-fetch"}


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read()


args = sys.argv[1:]
if not args:
    sys.exit(__doc__)
if args[0] == "--search":
    words = [w.lower() for w in args[1:]]
    assets = json.loads(get("https://api.polyhaven.com/assets?t=models"))
    for aid, a in sorted(assets.items(), key=lambda kv: -kv[1].get("download_count", 0)):
        text = " ".join([aid, a.get("name", "")] + a.get("categories", []) + a.get("tags", [])).lower()
        if all(w in text for w in words):
            print(f"{aid:32} {', '.join(a.get('categories', [])[:4])}")
    sys.exit()
res = args[args.index("--res") + 1] if "--res" in args else "1k"
ids = [a for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or args[i - 1] != "--res")]
for aid in ids:
    files = json.loads(get(f"https://api.polyhaven.com/files/{aid}"))
    if "gltf" not in files or res not in files["gltf"]:
        print(f"{aid}: no {res} glTF on Poly Haven, skipped", file=sys.stderr)
        continue
    g = files["gltf"][res]["gltf"]
    d = os.path.join("footage", "models", aid)
    os.makedirs(d, exist_ok=True)
    items = [(os.path.basename(g["url"]), g["url"])] + [(p, v["url"]) for p, v in g.get("include", {}).items()]
    for p, u in items:
        dst = os.path.normpath(os.path.join(d, p))
        if not dst.startswith(d + os.sep):
            sys.exit(f"refusing path outside {d}: {p}")
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        with open(dst, "wb") as f:
            f.write(get(u))
    print(os.path.join(d, os.path.basename(g["url"])))
