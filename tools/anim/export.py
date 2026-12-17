"""Export painted shots to the project: layer PNGs + anim.json (+ optionally a timeline).

    from export import export
    export(project_dir, {"name": (shot_fn, kwargs), ...}, durations={"name": seconds})

A shot function returns (layers, cam, settings):
  layers    list of paint.Layer, back to front
  cam(t)    -> (x, y, zoom) for t in 0..1 (sampled at the ends -> two camera keys)
  settings  dict: exposure, gamma, exposure_keys [(t 0..1, multiplier), ...], dur

Re-exporting keeps what was tuned in anim.json: camera/exposure keys, duration,
exposure/gamma, and each layer's depth/blend/opacity/hidden/name (matched by file).
Pass reset=True to overwrite those from the code instead.
"""
import json
import os
import time
from pathlib import Path

import numpy as np
from PIL import Image

from paint import W, H


def _layer_name(L, i):
    return L.name or (f"light {i + 1}" if L.blend == "add" else f"layer {i + 1}")


def _poster(layers, cam):
    """A quick greyscale composite at the shot's midpoint, for thumbnails."""
    out = np.zeros((H, W), np.float32)
    x, y, z = cam(0.5)
    for L in layers:
        L.freeze()
        p, a = L.sample(x, y, z)
        out = out + p if a is None else out * (1 - a) + p
    g = (np.clip(out, 0, 1) ** 1.1 * 255).astype(np.uint8)
    return Image.fromarray(g).resize((W // 2, H // 2), Image.BILINEAR)


def export(project, shots, durations=None, only=None, reset=False):
    project = Path(project)
    doc_path = project / "anim.json"
    doc = json.loads(doc_path.read_text()) if doc_path.exists() else {"version": 1, "width": W, "height": H, "shots": []}
    doc.setdefault("look", {})   # plain; give it "style" (tools/style.py, "anim") or its own keys
    by_id = {s["id"]: s for s in doc["shots"]}
    rev = str(int(time.time()))
    durations = durations or {}
    settings = {}

    for name, (fn, kw) in shots.items():
        if only and name not in only:
            continue
        layers, cam, st = fn(**kw)
        settings[name] = st
        folder = project / "anim" / "layers" / name
        folder.mkdir(parents=True, exist_ok=True)
        for old in folder.glob("*.png"):
            old.unlink()
        new_layers = []
        for i, L in enumerate(layers):
            rel = f"anim/layers/{name}/{i:02d}.png"
            Image.fromarray(L.rgba()).save(project / rel, optimize=False, compress_level=3)
            new_layers.append({"id": f"{name}-{i:02d}", "name": _layer_name(L, i), "src": rel, "depth": L.d,
                               "blend": L.blend, "pad": [L.px, L.py], "rev": rev})
        _poster(layers, cam).save(folder / "poster.png")

        dur = round(durations.get(name, st.get("dur", 6.0)), 3)
        (x0, y0, z0), (x1, y1, z1) = cam(0.0), cam(1.0)
        fresh = {
            "id": name, "name": name.replace("_", " "), "duration": dur, "layers": new_layers,
            "camera": [{"t": 0, "x": round(x0, 2), "y": round(y0, 2), "zoom": round(z0, 4)},
                       {"t": dur, "x": round(x1, 2), "y": round(y1, 2), "zoom": round(z1, 4), "ease": "sine"}],
            "exposure": st.get("exposure", 1.0), "gamma": st.get("gamma", 1.0),
        }
        if st.get("exposure_keys"):
            fresh["exposureKeys"] = [{"t": round(t * dur, 3), "v": v, "ease": "sine"} for t, v in st["exposure_keys"]]

        old = by_id.get(name)
        if old and not reset:
            # keep hand tuning; take new art
            keep = {l["src"]: l for l in old.get("layers", [])}
            for l in new_layers:
                if l["src"] in keep:
                    for k in ("depth", "blend", "opacity", "hidden", "name"):
                        if k in keep[l["src"]]:
                            l[k] = keep[l["src"]][k]
            old["layers"] = new_layers
        else:
            by_id[name] = fresh
            if not old:
                doc["shots"].append(fresh)
            else:
                doc["shots"] = [fresh if s["id"] == name else s for s in doc["shots"]]
        print(f"  {name}: {len(new_layers)} layers")

    tmp = doc_path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(doc, indent=1))
    os.replace(tmp, doc_path)
    return doc, settings
