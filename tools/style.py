"""Styles: shareable aesthetic files. A style is a folder you can copy to someone, like a skill:

    styles/<name>/
      STYLE.md     what it is and its rules in words, for whoever (or whichever agent) makes the video:
                   ---
                   name: printed
                   description: ink on paper, plates slightly off register, grain and a dot dither
                   ---
                   - Entrances slide or drop in; never scale up from nothing.
      style.json   the settings it maps to, one section per tool (any may be left out):
                   {"extends": ["inked"],
                    "blend":  {...}   3D scene keys (tools/blend/scene.py): outline, print, shading, on, ink_fps, bands...
                    "anim":   {...}   anim.json look (2D shots, styled footage): palette, dither, grain, flicker, vignette, dust, boilFps
                    "editor": {...}   titles and slates: font, color, weight, titleWeight, titleCase, shadow, slateColor
                    "rig":    {...}   tools/cast/rig.Char: squash, vocal, static, face_path
                    "face":   {...}   tools/cast/face.py: line (scale), pupil, shine, ink, white
                    "fonts":  {...}   role -> font file (title, body, mono) for tools/anim/paint.py
                    "foley":  {...}   defaults merged under a tools/audio/foley.py map}

Where styles are found (first wins): <project>/styles/, the styles/ folder next to your projects
(projects/styles/: yours, shared by all your videos), ~/.config/papercut/styles/, <repo>/styles/ (shipped).
A project picks styles with "style": "name" or ["a", "b"] (later ones win) in a scene file or anim.json's
look, or project-wide with a style.json in the project folder (same format; "extends" names the styles).
A file's own settings always win over its styles.

    python tools/style.py list                     # every style you can use, with its description
    python tools/style.py show printed [--section blend]   # the merged settings
    python tools/style.py rules printed my-taste   # the STYLE.md rules of the whole chain (read before working)
    python tools/style.py new my-taste [--user]    # scaffold one (project's styles/, or your user folder)
    python tools/style.py check my-taste           # unknown sections / keys, broken extends
"""
import json
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
USER = os.path.expanduser("~/.config/papercut/styles")
SECTIONS = {
    "blend": {"outline", "print", "shading", "shadow_screen", "on", "ink_fps", "bands", "sun", "ambient", "sky",
              "light_tint", "background", "floor", "motion_blur", "size", "fps"},
    "anim": {"palette", "dither", "grain", "flicker", "vignette", "dust", "boilFps"},
    "editor": {"font", "color", "weight", "titleWeight", "titleCase", "shadow", "slateColor"},
    "rig": {"squash", "vocal", "static", "face_path", "face_casts"},
    "face": {"line", "pupil", "shine", "ink", "white"},
    "fonts": None,
    "foley": None,
}


def dirs(project="."):
    pr = os.path.abspath(project)
    return [os.path.join(pr, "styles"), os.path.join(os.path.dirname(pr), "styles"), USER, os.path.join(REPO, "styles")]


def find(name, project="."):
    """The folder (or .json file) of a style."""
    if name.endswith(".json") or os.sep in name:
        p = os.path.join(project, name)
        if os.path.exists(p):
            return p
    for d in dirs(project):
        p = os.path.join(d, name)
        if os.path.isfile(os.path.join(p, "style.json")):
            return p
    raise SystemExit(f"style '{name}' not found in {', '.join(dirs(project))}")


def merge(a, b):
    """b over a; dicts merge all the way down, anything else is replaced."""
    out = dict(a)
    for k, v in b.items():
        out[k] = merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def _json(p):
    return json.load(open(p if p.endswith(".json") else os.path.join(p, "style.json")))


def chain(names, project=".", _seen=None):
    """[(name, path)] in merge order: each style after the ones it extends."""
    seen = _seen if _seen is not None else set()
    out = []
    for n in ([names] if isinstance(names, str) else names or []):
        p = find(n, project)
        if p in seen:
            continue
        seen.add(p)
        out += chain(_json(p).get("extends", []), project, seen)
        out.append((n, p))
    return out


def names_for(obj=None, project="."):
    """The styles a file asks for ("style"), else the project's style.json, else none."""
    if obj and obj.get("style"):
        return obj["style"]
    p = os.path.join(project, "style.json")
    return ["style.json"] if os.path.exists(p) else []


def load(names, project="."):
    """All sections of the styles, merged in order."""
    s = {}
    for _, p in chain(names, project):
        s = merge(s, {k: v for k, v in _json(p).items() if k != "extends"})
    return s


def section(names, sec, project="."):
    return load(names, project).get(sec, {})


def apply(obj, sec, project="."):
    """obj (a scene, a look...) with its styles' section underneath: obj's own keys win."""
    base = section(names_for(obj, project), sec, project)
    return merge(base, {k: v for k, v in obj.items() if k != "style"}) if base else obj


def meta(path):
    """(frontmatter dict, body) of a style's STYLE.md."""
    md = os.path.join(path, "STYLE.md")
    if not os.path.exists(md):
        return {}, ""
    t = open(md).read()
    m = re.match(r"^---\n(.*?)\n---\n?(.*)$", t, re.S)
    if not m:
        return {}, t
    fm = dict(line.split(":", 1) for line in m.group(1).splitlines() if ":" in line)
    return {k.strip(): v.strip() for k, v in fm.items()}, m.group(2).strip()


def check(names, project="."):
    problems = []
    for n, p in chain(names, project):
        for k, v in _json(p).items():
            if k == "extends":
                continue
            if k not in SECTIONS:
                problems.append(f"{n}: unknown section '{k}' (known: {', '.join(sorted(SECTIONS))})")
            elif SECTIONS[k] is not None and isinstance(v, dict):
                problems += [f"{n}: {k}.{x} is not a setting that tool reads" for x in v if x not in SECTIONS[k]]
        if not p.endswith(".json") and not meta(p)[0].get("description"):
            problems.append(f"{n}: STYLE.md needs a description in its frontmatter")
    return problems


NEW_MD = """---
name: {name}
description: one line: what this looks and feels like
---
Rules in plain words, the taste behind the settings: what to do and what never to do.
- 
"""


def main(a):
    cmd, rest = (a[0] if a else "list"), a[1:]
    project = "."
    if cmd == "list":
        shown = set()
        for d in dirs(project):
            if not os.path.isdir(d):
                continue
            for n in sorted(os.listdir(d)):
                p = os.path.join(d, n)
                if n in shown or not os.path.isfile(os.path.join(p, "style.json")):
                    continue
                shown.add(n)
                ext = _json(p).get("extends", [])
                print(f"{n:16} {meta(p)[0].get('description', '')}" + (f"  (extends {', '.join(ext)})" if ext else "")
                      + f"\n{'':16} {os.path.relpath(p)}")
    elif cmd == "show":
        sec = rest[rest.index("--section") + 1] if "--section" in rest else None
        names = [x for x in rest if not x.startswith("--") and x != sec]
        s = load(names, project)
        print(json.dumps(s.get(sec, {}) if sec else s, indent=1))
    elif cmd == "rules":
        for n, p in chain(rest, project):
            fm, body = meta(p) if not p.endswith(".json") else ({}, "")
            if body:
                print(f"## {fm.get('name', n)}: {fm.get('description', '')}\n{body}\n")
    elif cmd == "new":
        name = rest[0]
        root = USER if "--user" in rest else os.path.join(project, "styles")
        p = os.path.join(root, name)
        os.makedirs(p, exist_ok=False)
        open(os.path.join(p, "STYLE.md"), "w").write(NEW_MD.format(name=name))
        json.dump({"extends": [], "blend": {}, "anim": {}}, open(os.path.join(p, "style.json"), "w"), indent=1)
        print(f"made {os.path.relpath(p)}: write STYLE.md's rules, fill style.json, then `style.py check {name}`")
    elif cmd == "check":
        probs = check(rest, project)
        print("\n".join(probs) or "ok")
        sys.exit(1 if probs else 0)
    else:
        print(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
