"""Land mask of the world for a printed-map floor: white = land, black = sea, as an
equirectangular PNG (lon -180..180 left to right, lat 90..-90 top to bottom).
Source: Natural Earth land polygons (public domain), fetched once and cached.

  ../../.venv/bin/python ../../tools/blend/worldmap.py art/land.png [--width 4096] [--scale 50m]

Use it as a scene floor pattern; to place things on it, x = lon * k, y = lat * k for the
same metres-per-degree k as the pattern's rect (see tools/blend/scene.py, floor.pattern).
"""
import json
import os
import sys
import urllib.request

from PIL import Image, ImageDraw

args = sys.argv[1:]
if not args:
    sys.exit(__doc__)
dst = args[0]
W = int(args[args.index("--width") + 1]) if "--width" in args else 4096
scale = args[args.index("--scale") + 1] if "--scale" in args else "50m"
H = W // 2
here = os.path.dirname(os.path.abspath(__file__))
cache = os.path.join(here, "..", "..", ".cache", f"ne_{scale}_land.geojson")
if not os.path.exists(cache):
    os.makedirs(os.path.dirname(cache), exist_ok=True)
    url = f"https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_{scale}_land.geojson"
    req = urllib.request.Request(url, headers={"User-Agent": "papercut-asset-fetch"})
    open(cache, "wb").write(urllib.request.urlopen(req, timeout=120).read())
geo = json.load(open(cache))
im = Image.new("L", (W, H), 0)
d = ImageDraw.Draw(im)


def px(lon, lat):
    return ((lon + 180) / 360 * W, (90 - lat) / 180 * H)


for f in geo["features"]:
    g = f["geometry"]
    polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
    for poly in polys:
        d.polygon([px(*p[:2]) for p in poly[0]], fill=255)
        for hole in poly[1:]:
            d.polygon([px(*p[:2]) for p in hole], fill=0)
os.makedirs(os.path.dirname(os.path.abspath(dst)), exist_ok=True)
im.save(dst)
print(dst, im.size)
