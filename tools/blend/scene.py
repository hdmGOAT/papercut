"""Render a 3D scene described in JSON with headless Blender: toon 3D with drawn
outlines, flat 2D stickers living in the same space, and pen-line ribbons that wrap
around things. 2D and 3D occlude each other because they are one scene.

Usage (from a project folder):
  ../../tools/blend/render.sh scenes/intro.json            # final -> footage/3d/intro.mp4
  ../../tools/blend/render.sh scenes/intro.json --draft    # half size, few samples
  ../../tools/blend/render.sh scenes/intro.json --sheet    # 8 frames tiled -> exports/drafts/<name>_sheet.png
  ../../tools/blend/render.sh scenes/intro.json --still 2.5 4   # exact frames -> exports/drafts/<name>_<t>.png
  ../../tools/blend/render.sh scenes/intro.json --blend    # also save the .blend to open by hand

The mp4 is an ordinary clip: put it on the timeline as a shot src.

Scene format (units are metres; z is up; colors are hex; times are seconds):
{
  "size": [1920, 1080], "fps": 24, "duration": 6,
  "style": "printed",                  # optional: styles from tools/style.py ("blend" section); keys here win
  "ink_fps": 12,                       # lines boil, grain changes, ribbons grow at this rate (default: fps)
  "on": 2,                             # default frames per drawing for objects (default 1)
  "background": "#2f7de1",
  "floor": {"color": "#2f7de1", "grid": "#5b9cff", "cell": 0.5, "line": 0.02, "z": 0},   # optional
  "sun": {"dir": [-0.4, 0.6, -1], "shadow": true},     # toon light direction
  "camera": {"lens": 40, "keys": [{"t": 0, "pos": [6, -6, 3], "at": [0, 0, 1]}, ...]},
  "objects": [
    {"id": "box", "type": "box", "size": [1, 0.7, 1.6], "pos": [0, 0, 0.8], "rot": [0, 0, 20],
     "color": "#f7b6e9", "shadow": "#c98be0", "texture": "art/side.png"},
     # "bevel": 0.03 rounds edges, but line art then draws a double line along them
    {"type": "cylinder" | "sphere" | "cone" | "torus" | "capsule", "radius": 0.3, "depth": 1, ...},
     # "sides": 6 makes a faceted cylinder/cone (flat shaded under 12); a cone's "top" radius makes a frustum;
     # "stretch": [sx, sy, sz] reshapes the mesh itself (egg from a sphere), leaving "scale" free to animate
    {"type": "model", "file": "footage/rock.glb", "shade": "toon" | "original", "scale": 1, ...},
    {"type": "sticker", "image": "art/smile.png", "size": 0.6, "pos": [...],
     "face": "camera" | "fixed", "border": 0.06, "edge": "#1b1b1f", "spin": 40},
     # "cast": false  casts no shadow (a face painted on a body, a label on a box)
     # "orbit": r  (with "face": "camera") the card sits r m out from pos toward the lens: a face on a
     #             round body that stays front and centre while the camera moves
    {"type": "ribbon", "points": [[x,y,z], ...], "width": 0.08, "color": "#ff4a1c",
     "dash": [0.25, 0.12], "draw": [0.5, 2.0], "cyclic": false},
     # a mesh tube, so it passes behind and in front of things; "draw" grows it on in
     # ink-rate steps; it casts shadows; outlined only with "lines": true
  ]
}
Every object may also have:
  "keys": [{"t": 0, "pos": [...], "rot": [...], "scale": s, "hold": 0.5, "ease": "settle"}, ...]
           poses; "hold" rests on the pose; "ease" is how the move INTO that key goes:
           settle (default: quick start, long settle) | snap | glide | inout | linear
  "enter": 1.2  or  {"t": 1.2, "from": [x,y,z], "turn": 16, "axis": "y", "dur": 0.25}
           arrives from an offset, lands on a frame, swings back a little; hidden before
  "on": 2  frames per drawing (1 = ones, 2 = twos, 3 = threes); default: the scene's "on", else 1; the camera: 1
  "spin": deg/sec about z (or "spin_axis": "x"|"y"|"z")
  "lines": false   # no outline for this object (it still hides lines behind it)
  "parent": "<id>"  # sits in that object's space: pos/rot/keys are relative to it, it moves, turns,
           squashes and appears with it (list the parent first). {"type": "empty"} is an invisible
           root for a group (a character: root at its feet, so scaling it squashes it in place)
  "swap": [{"t": 1.2, "image": "art/eyes_shut.png"}, {"t": 1.3, "image": "art/eyes.png"}]   # stickers:
           change the picture at those times, on the exact frame (blinks, expressions)
The camera takes the same "hold" and "ease" on its keys (default ease glide).
Stickers stand upright (art's top is +z); "face": "camera" keeps them turned to the lens.
Shadow tones are hard-edged (toon); the floor and every toon object receive them.
Look (every stylistic layer is opt-in; styles (tools/style.py, styles/) bundle them):
  "outline": {"width": 3, "inner": 0.6, "boil": 0, "taper": true, "crease": 140, "color": "#1b1b1f"}
           silhouettes at width, inner/intersection lines at width*inner; boil 1 = lines wobble ~2 px
  "shadow_screen": {"kind": "dots" | "hatch", "size": 9, "cover": 0.42, "angle": 45}
           shadow tone printed through a screen fixed to the frame
  "print": {"misreg": [3, -2], "jitter": 0.8, "paper": 0.06, "grain": 0.05, "dither": {...}}
           ink-on-paper effects, each 0 unless given (see print.py); default: no print pass
  Light (optional; without these, the plain daylight look):
  "sun": {"dir": [...], "color": "#ffb47a", "strength": 1.0}   # strength 1 = daylight; 0.3 = moonlight
  "ambient": {"color": "#6b5bd6", "strength": 1.0}             # the fill that colours the shadows
  "lights": [{"type": "point" | "spot" | "area", "pos": [...], "at": [...], "color": "#ffd59a",
              "power": 200, "radius": 0.05, "size": 1.0, "cone": 50}]   # real lamps, screens, stage spots
  "bands": 4                     # light is posterised into this many steps per unit: crisp cel pools
  "sky": {"top": "#1b1f4a", "bottom": "#f28c6b", "stars": 0.0}  # gradient (and stars) behind everything
  Any mesh may have "glow": true (self-lit in its own colour: bulbs, lanterns); stickers are lit by
  the scene when "lit": true (default for "face": "fixed" once any light option is used; screens: false).
  "shading": {"form": 0.3, "highlight": 0.18, "ao": 0.35, "ao_distance": 0.6}   # optional, less flat:
           light rolls off across each tone, a small highlight, darker creases/contact; the hard
           lit/shadow split stays. Without it, two flat tones.
Travel (velocity: a wire drawn by a moving tip, camera riding it):
  ribbon "travel": {"start": 0.4, "slow": 0.5, "end": 1.0,
                    "stops": [{"at": "<object id>", "whip": 1.0, "hold": 1.2, "shift": 0}, ...]}
           tip whips to each stop in "whip" s (speed ramps up and down, never stops), crawls
           at "slow" m/s for "hold" s through it, eases to rest at the wire's end
  camera "follow": {"ribbon": id, "offset": [..], "look": [..], "ahead": 2.5,
                    "stop_offset": [..], "stop_look": [..], "stop_lens": 32}
           world-space offsets from the tip; framing blends by speed (fast = offset/look/lens,
           slow = stop_*); "catch" 0..1 = how quickly framing follows speed
  "enter": "wire" or {"t": "wire", "delay": -0.5, ...}: pops when the tip reaches the object
  "motion_blur": 0.3   shutter in frames; only the camera (on ones) smears, stepped things stay crisp
Floor pattern: "floor": {"pattern": {"mask": "art/land.png", "rect": [x0, y0, x1, y1],
           "spacing": 0.2, "cover": 0.42, "color": "#aab3d9"}}: a dot per cell where the
           mask is white (tools/blend/worldmap.py makes a world land mask)
Final renders also write <name>.cues.json: when things land and lines start drawing.
Colors without "shadow" get one computed (darker, slightly cooler).
"""
import json
import math
import os
import subprocess
import sys
import time
import warnings

warnings.filterwarnings("ignore", category=DeprecationWarning)

import bpy
import numpy as np
from mathutils import Euler, Vector

# ---------------------------------------------------------------- args

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
if not argv:
    sys.exit("usage: render.sh scene.json [--draft] [--sheet] [--still T ...] [--blend]")
SCENE_PATH = os.path.abspath(argv[0])
DRAFT = "--draft" in argv
SHEET = "--sheet" in argv
SAVE_BLEND = "--blend" in argv
STILLS = []
if "--still" in argv:
    for a in argv[argv.index("--still") + 1:]:
        if a.startswith("--"):
            break
        STILLS.append(float(a))

PROJECT = os.getcwd()
NAME = os.path.splitext(os.path.basename(SCENE_PATH))[0]
spec = json.load(open(SCENE_PATH))
# styles (tools/style.py): the scene's "style" (a name or a list), else the project's style.json;
# their "blend" settings go underneath the scene's own. Without any, the plain look: outlines,
# flat toon tones, everything on ones, no print effects.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import style as _style  # noqa: E402
spec = _style.apply(spec, "blend")

FPS = spec.get("fps", 24)
W, H = spec.get("size", [1920, 1080])
DUR = spec["duration"]
INK_STEP = max(1, round(FPS / spec.get("ink_fps", FPS)))   # default: lines and grain change every frame
ON = spec.get("on", 1)                                       # default frames per drawing for every object
NFRAMES = round(DUR * FPS)
CACHE = os.path.join(PROJECT, ".cache", "blend", NAME)
os.makedirs(CACHE, exist_ok=True)


def rel(p):
    return p if os.path.isabs(p) else os.path.join(PROJECT, p)


def frame(t):
    return 1 + round(t * FPS)


def srgb_to_lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hexcol(h, alpha=1.0):
    h = h.lstrip("#")
    return tuple(srgb_to_lin(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)) + (alpha,)


def auto_shadow(h):
    """Darker and a touch cooler: how a print shadow reads, not a grey multiply."""
    h = h.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    r, g, b = r * 0.72, g * 0.74, min(1, b * 0.82 + 0.06)
    return "#%02x%02x%02x" % (round(r * 255), round(g * 255), round(b * 255))


# ---------------------------------------------------------------- scene setup

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "BLENDER_EEVEE"
sc.render.fps = FPS
sc.frame_start, sc.frame_end = 1, NFRAMES
scale = 0.5 if DRAFT else 1.0
sc.render.resolution_x, sc.render.resolution_y = round(W * scale), round(H * scale)
sc.render.resolution_percentage = 100
sc.render.film_transparent = False
sc.eevee.taa_render_samples = 6 if DRAFT else 24
sc.view_settings.view_transform = "Standard"   # flat colors come out as written
sc.view_settings.look = "None"
sc.render.image_settings.file_format = "PNG"
# "motion_blur": shutter in frames (0.5 = half a frame). Opens at the frame start, so
# things stepped on twos (constant keys) stay crisp; the camera, keyed on ones with linear
# steps between frames, smears on whips.
MB = spec.get("motion_blur", 0)
sc.render.use_motion_blur = MB > 0
if MB:
    sc.render.motion_blur_shutter = MB
    sc.render.motion_blur_position = "START"
    sc.eevee.motion_blur_steps = 1 if DRAFT else 2
    sc.eevee.motion_blur_max = 128

LINED = bpy.data.collections.new("lined")         # outlined meshes
sc.collection.children.link(LINED)
UNLINED = bpy.data.collections.new("unlined")     # stickers, floor: occlude lines, draw none
sc.collection.children.link(UNLINED)

# World: the camera sees the background color; lighting sees a low fill.
world = bpy.data.worlds.new("world")
sc.world = world
world.use_nodes = True
wn = world.node_tree.nodes
wl = world.node_tree.links
wn.clear()
bg_cam = wn.new("ShaderNodeBackground")
bg_cam.inputs["Color"].default_value = hexcol(spec.get("background", "#ffffff"))
sky = spec.get("sky")
if sky:
    # gradient by the ray's height (horizon -> zenith), with optional stars up high
    tcw = wn.new("ShaderNodeTexCoord")
    sepw = wn.new("ShaderNodeSeparateXYZ")
    wl.new(tcw.outputs["Generated"], sepw.inputs[0])
    mr = wn.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = -0.05; mr.inputs["From Max"].default_value = 0.6
    wl.new(sepw.outputs["Z"], mr.inputs["Value"])
    rampw = wn.new("ShaderNodeValToRGB")
    rampw.color_ramp.elements[0].color = hexcol(sky.get("bottom", "#ffffff"))
    rampw.color_ramp.elements[1].color = hexcol(sky.get("top", "#ffffff"))
    if sky.get("middle"):
        e = rampw.color_ramp.elements.new(0.45); e.color = hexcol(sky["middle"])
    wl.new(mr.outputs["Result"], rampw.inputs["Fac"])
    col_sky = rampw.outputs["Color"]
    if sky.get("stars"):
        vor = wn.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 140
        wl.new(tcw.outputs["Generated"], vor.inputs["Vector"])
        st = wn.new("ShaderNodeMath"); st.operation = "LESS_THAN"; st.inputs[1].default_value = 0.035 * sky["stars"]
        wl.new(vor.outputs["Distance"], st.inputs[0])
        hi = wn.new("ShaderNodeMath"); hi.operation = "MULTIPLY"
        up = wn.new("ShaderNodeMath"); up.operation = "GREATER_THAN"; up.inputs[1].default_value = 0.12
        wl.new(sepw.outputs["Z"], up.inputs[0])
        wl.new(st.outputs[0], hi.inputs[0]); wl.new(up.outputs[0], hi.inputs[1])
        stm = wn.new("ShaderNodeMix"); stm.data_type = "RGBA"; stm.inputs["B"].default_value = (1, 0.97, 0.85, 1)
        wl.new(hi.outputs[0], stm.inputs["Factor"]); wl.new(col_sky, stm.inputs["A"])
        col_sky = stm.outputs["Result"]
    wl.new(col_sky, bg_cam.inputs["Color"])
AMB = spec.get("ambient", {})
bg_fill = wn.new("ShaderNodeBackground")
bg_fill.inputs["Color"].default_value = hexcol(AMB.get("color", "#ffffff"))
bg_fill.inputs["Strength"].default_value = 0.25 * AMB.get("strength", 1.0)
lp = wn.new("ShaderNodeLightPath")
mix = wn.new("ShaderNodeMixShader")
out = wn.new("ShaderNodeOutputWorld")
wl.new(lp.outputs["Is Camera Ray"], mix.inputs["Fac"])
wl.new(bg_fill.outputs[0], mix.inputs[1])
wl.new(bg_cam.outputs[0], mix.inputs[2])
wl.new(mix.outputs[0], out.inputs[0])

sun_spec = spec.get("sun", {})
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy = 3.0 * sun_spec.get("strength", 1.0)
sun.data.color = hexcol(sun_spec.get("color", "#ffffff"))[:3]
sun.data.angle = math.radians(0.2)
sun.data.use_shadow = sun_spec.get("shadow", True)
if hasattr(sun.data, "shadow_filter_radius"):
    sun.data.shadow_filter_radius = 0.0   # crisp toon shadow edge
if hasattr(sun.data, "shadow_jitter"):
    sun.data.shadow_jitter = False
sun.rotation_euler = Vector(sun_spec.get("dir", [-0.4, 0.6, -1])).to_track_quat("-Z", "Y").to_euler()
sc.collection.objects.link(sun)

# Lit mode: colour, strength and local lights matter. Light reaching a surface is divided by what
# white daylight would give (lit side / shadow side), posterised into bands, and multiplies the tone.
LIT = bool(spec.get("lights") or spec.get("ambient") or "color" in sun_spec or "strength" in sun_spec)
REF_LIT, REF_FILL = 0.8 * 3.0 / math.pi + 0.8 * 0.25, 0.8 * 0.25        # white diffuse, daylight


def lum_hex(h):
    c = hexcol(h)
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


SUN_L = 0.8 * 3.0 * sun_spec.get("strength", 1.0) / math.pi * lum_hex(sun_spec.get("color", "#ffffff"))
FILL_L = 0.8 * 0.25 * AMB.get("strength", 1.0) * lum_hex(AMB.get("color", "#ffffff"))
KEY_T = (FILL_L + 0.13 * SUN_L) if LIT else 0.3      # brighter than this = the lit tone
for i, L in enumerate(spec.get("lights", [])):
    kind = L.get("type", "point").upper()
    ld = bpy.data.lights.new(f"lamp{i}", kind)
    ld.energy = L.get("power", 100)
    ld.color = hexcol(L.get("color", "#ffffff"))[:3]
    if hasattr(ld, "shadow_filter_radius"):
        ld.shadow_filter_radius = 0.0
    if kind in ("POINT", "SPOT"):
        ld.shadow_soft_size = L.get("radius", 0.05)
    if kind == "SPOT":
        ld.spot_size = math.radians(L.get("cone", 50)); ld.spot_blend = L.get("blend", 0.05)
    if kind == "AREA":
        ld.shape = "RECTANGLE"; sz = L.get("size", 1.0)
        ld.size, ld.size_y = (sz, L.get("size_y", sz)) if not isinstance(sz, list) else sz
    ld.use_shadow = L.get("shadow", True)
    lo = bpy.data.objects.new(f"lamp{i}", ld)
    lo.location = L["pos"]
    if "at" in L:
        lo.rotation_euler = (Vector(L["at"]) - Vector(L["pos"])).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(lo)


# ---------------------------------------------------------------- materials

def toon_material(name, color, shadow=None, texture=None):
    """Two flat tones split by the sun: lit color and shadow color. Unlit by anything else."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    n.clear()
    diff = n.new("ShaderNodeBsdfDiffuse")
    s2r = n.new("ShaderNodeShaderToRGB")
    ramp = n.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0, 0, 0, 1)
    ramp.color_ramp.elements[1].position = KEY_T
    ramp.color_ramp.elements[1].color = (1, 1, 1, 1)
    mixc = n.new("ShaderNodeMix")
    mixc.data_type = "RGBA"
    emit = n.new("ShaderNodeEmission")
    outm = n.new("ShaderNodeOutputMaterial")
    l.new(diff.outputs[0], s2r.inputs[0])
    l.new(s2r.outputs["Color"], ramp.inputs["Fac"])
    l.new(ramp.outputs["Color"], mixc.inputs["Factor"])
    if texture:
        tex = n.new("ShaderNodeTexImage")
        tex.image = texture if isinstance(texture, bpy.types.Image) else bpy.data.images.load(rel(texture), check_existing=True)
        tex.interpolation = "Closest" if spec.get("pixel_textures") else "Linear"
        dark = n.new("ShaderNodeMix")
        dark.data_type = "RGBA"
        dark.blend_type = "MULTIPLY"
        dark.inputs["Factor"].default_value = 1.0
        dark.inputs["B"].default_value = hexcol(shadow or "#b8b4cc")
        l.new(tex.outputs["Color"], dark.inputs["A"])
        l.new(dark.outputs["Result"], mixc.inputs["A"])
        l.new(tex.outputs["Color"], mixc.inputs["B"])
    else:
        mixc.inputs["A"].default_value = hexcol(shadow or auto_shadow(color))
        mixc.inputs["B"].default_value = hexcol(color)
    out = mixc.outputs["Result"]
    shading = spec.get("shading")
    if LIT:
        shading = dict(shading or {}); shading["form"] = 0.0          # the light itself gives the form now
    if shading:
        # Less flat: keep the hard lit/shadow split, but let the light roll off across each
        # tone (form), add a small highlight where it faces the sun, and darken creases and
        # contact (occlusion), so round things read round and things sit on the ground.
        f = n.new("ShaderNodeMath"); f.operation = "MINIMUM"; f.inputs[1].default_value = 1.0
        bw = n.new("ShaderNodeRGBToBW")
        l.new(s2r.outputs["Color"], bw.inputs[0]); l.new(bw.outputs[0], f.inputs[0])
        form = n.new("ShaderNodeMapRange")                     # 0..1 light -> (1-form)..1
        form.inputs["To Min"].default_value = 1.0 - shading.get("form", 0.3)
        l.new(f.outputs[0], form.inputs["Value"])
        mul = n.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"
        mul.inputs["Factor"].default_value = 1.0
        l.new(out, mul.inputs["A"]); l.new(form.outputs[0], mul.inputs["B"])
        out = mul.outputs["Result"]
        if shading.get("ao", 0.35):
            ao = n.new("ShaderNodeAmbientOcclusion"); ao.inputs["Distance"].default_value = shading.get("ao_distance", 0.6)
            aom = n.new("ShaderNodeMapRange"); aom.inputs["To Min"].default_value = 1.0 - shading.get("ao", 0.35)
            l.new(ao.outputs["AO"], aom.inputs["Value"])
            m2 = n.new("ShaderNodeMix"); m2.data_type = "RGBA"; m2.blend_type = "MULTIPLY"; m2.inputs["Factor"].default_value = 1.0
            l.new(out, m2.inputs["A"]); l.new(aom.outputs[0], m2.inputs["B"])
            out = m2.outputs["Result"]
        if shading.get("highlight", 0.18):
            hi = n.new("ShaderNodeMapRange")                   # only the most directly lit part
            hi.inputs["From Min"].default_value = shading.get("highlight_from", 0.82)
            hi.inputs["To Max"].default_value = shading.get("highlight", 0.18)
            l.new(f.outputs[0], hi.inputs["Value"])
            m3 = n.new("ShaderNodeMix"); m3.data_type = "RGBA"; m3.inputs["B"].default_value = (1, 1, 1, 1)
            l.new(hi.outputs[0], m3.inputs["Factor"]); l.new(out, m3.inputs["A"])
            out = m3.outputs["Result"]
    if LIT:
        q = light_bands(n, l, s2r, ramp)
        q.name = "LIGHTQ"
        lm = n.new("ShaderNodeMix"); lm.data_type = "RGBA"; lm.blend_type = "MULTIPLY"; lm.inputs["Factor"].default_value = 1.0
        l.new(out, lm.inputs["A"]); l.new(q.outputs["Result"], lm.inputs["B"])
        out = lm.outputs["Result"]
    l.new(out, emit.inputs["Color"])
    l.new(emit.outputs[0], outm.inputs["Surface"])
    screen = spec.get("shadow_screen")
    if screen:
        # Print shadow: the shadow tone only shows through a screen pattern fixed to the
        # frame, like ink dots on paper, instead of a flat digital fill.
        pat = screen_pattern(n, l, screen)
        inv = n.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0
        l.new(pat.outputs[0], inv.inputs[1])
        mx = n.new("ShaderNodeMath"); mx.operation = "MAXIMUM"
        l.new(ramp.outputs["Color"], mx.inputs[0]); l.new(inv.outputs[0], mx.inputs[1])
        l.new(mx.outputs[0], mixc.inputs["Factor"])
    return m


def light_bands(n, l, s2r, key=None):
    """The light at this point, relative to white daylight (lit side vs shadow side): its brightness
    is posterised into spec["bands"] steps (crisp pools, never below the dimmest step), its colour is
    kept smooth (spec["light_tint"]: 0 = white light, 1 = full colour). Returns a colour node."""
    bands = spec.get("bands", 4)
    ref = n.new("ShaderNodeMix"); ref.data_type = "FLOAT"
    ref.inputs["A"].default_value = REF_FILL; ref.inputs["B"].default_value = REF_LIT
    if key is not None:
        bwk = n.new("ShaderNodeRGBToBW"); l.new(key.outputs["Color"], bwk.inputs[0]); l.new(bwk.outputs[0], ref.inputs["Factor"])
    else:
        ref.inputs["Factor"].default_value = 1.0
    lum = n.new("ShaderNodeRGBToBW"); l.new(s2r.outputs["Color"], lum.inputs[0])
    d = n.new("ShaderNodeMath"); d.operation = "DIVIDE"
    l.new(lum.outputs[0], d.inputs[0]); l.new(ref.outputs["Result"], d.inputs[1])
    m1 = n.new("ShaderNodeMath"); m1.operation = "MULTIPLY"; m1.inputs[1].default_value = bands
    l.new(d.outputs[0], m1.inputs[0])
    r = n.new("ShaderNodeMath"); r.operation = "ROUND"; l.new(m1.outputs[0], r.inputs[0])
    lo = n.new("ShaderNodeMath"); lo.operation = "MAXIMUM"; lo.inputs[1].default_value = 1.0     # never black
    l.new(r.outputs[0], lo.inputs[0])
    m2 = n.new("ShaderNodeMath"); m2.operation = "DIVIDE"; m2.inputs[1].default_value = bands
    l.new(lo.outputs[0], m2.inputs[0])
    cl = n.new("ShaderNodeMath"); cl.operation = "MINIMUM"; cl.inputs[1].default_value = spec.get("light_max", 1.5)
    l.new(m2.outputs[0], cl.inputs[0])
    # colour of the light: rgb / luminance, eased toward white
    safe = n.new("ShaderNodeMath"); safe.operation = "MAXIMUM"; safe.inputs[1].default_value = 1e-4
    l.new(lum.outputs[0], safe.inputs[0])
    hue = n.new("ShaderNodeVectorMath"); hue.operation = "DIVIDE"
    l.new(s2r.outputs["Color"], hue.inputs[0]); l.new(safe.outputs[0], hue.inputs[1])
    tint = n.new("ShaderNodeMix"); tint.data_type = "RGBA"; tint.inputs["Factor"].default_value = spec.get("light_tint", 0.8)
    tint.inputs["A"].default_value = (1, 1, 1, 1)
    l.new(hue.outputs[0], tint.inputs["B"])
    out = n.new("ShaderNodeMix"); out.data_type = "RGBA"; out.blend_type = "MULTIPLY"; out.inputs["Factor"].default_value = 1.0
    l.new(tint.outputs["Result"], out.inputs["A"]); l.new(cl.outputs[0], out.inputs["B"])
    return out


def screen_pattern(n, l, sp):
    """1 inside a dot (or hatch line), 0 outside, in screen space. sp: {"kind": "dots" |
    "hatch", "size": px between dots at 1080p, "cover": 0..0.75, "angle": deg}."""
    tc = n.new("ShaderNodeTexCoord")
    sep = n.new("ShaderNodeSeparateXYZ")
    l.new(tc.outputs["Window"], sep.inputs[0])
    cell = sp.get("size", 9)
    ang = math.radians(sp.get("angle", 45))
    ca, sa = math.cos(ang), math.sin(ang)

    def lin(ax, ay):   # ax*X*W/cell + ay*Y*H/cell
        a = n.new("ShaderNodeMath"); a.operation = "MULTIPLY"; a.inputs[1].default_value = ax * W / cell
        l.new(sep.outputs["X"], a.inputs[0])
        b = n.new("ShaderNodeMath"); b.operation = "MULTIPLY_ADD"; b.inputs[1].default_value = ay * H / cell
        l.new(sep.outputs["Y"], b.inputs[0]); l.new(a.outputs[0], b.inputs[2])
        return b

    def centred(node):   # fract(v) - 0.5
        f = n.new("ShaderNodeMath"); f.operation = "FRACT"
        l.new(node.outputs[0], f.inputs[0])
        c = n.new("ShaderNodeMath"); c.operation = "SUBTRACT"; c.inputs[1].default_value = 0.5
        l.new(f.outputs[0], c.inputs[0])
        return c

    cover = sp.get("cover", 0.45)
    u = centred(lin(ca, sa))
    if sp.get("kind", "dots") == "hatch":
        ab = n.new("ShaderNodeMath"); ab.operation = "ABSOLUTE"
        l.new(u.outputs[0], ab.inputs[0])
        out = n.new("ShaderNodeMath"); out.operation = "LESS_THAN"; out.inputs[1].default_value = cover / 2
        l.new(ab.outputs[0], out.inputs[0])
        return out
    v = centred(lin(-sa, ca))
    comb = n.new("ShaderNodeCombineXYZ")
    l.new(u.outputs[0], comb.inputs["X"]); l.new(v.outputs[0], comb.inputs["Y"])
    ln = n.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"
    l.new(comb.outputs[0], ln.inputs[0])
    out = n.new("ShaderNodeMath"); out.operation = "LESS_THAN"
    out.inputs[1].default_value = math.sqrt(cover / math.pi)
    l.new(ln.outputs["Value"], out.inputs[0])
    return out


def grid_material(f):
    """Floor: toon-shaded (receives shadows), with optional grid lines and an optional
    dot pattern masked by an image (e.g. a printed world map), both in world space."""
    m = toon_material("floor", f.get("color", spec.get("background", "#ffffff")), f.get("shadow"))
    n, l = m.node_tree.nodes, m.node_tree.links
    mixc = next(x for x in n if x.bl_idname == "ShaderNodeMix")
    emit = next(x for x in n if x.bl_idname == "ShaderNodeEmission")
    geo = n.new("ShaderNodeNewGeometry")
    sep = n.new("ShaderNodeSeparateXYZ")
    l.new(geo.outputs["Position"], sep.inputs[0])
    col = mixc.outputs["Result"]
    if f.get("grid"):
        cell, line = f.get("cell", 0.5), f.get("line", 0.02)
        hits = []
        for axis in ("X", "Y"):
            div = n.new("ShaderNodeMath"); div.operation = "DIVIDE"; div.inputs[1].default_value = cell
            l.new(sep.outputs[axis], div.inputs[0])
            fr = n.new("ShaderNodeMath"); fr.operation = "PINGPONG"; fr.inputs[1].default_value = 0.5
            l.new(div.outputs[0], fr.inputs[0])            # 0 at grid lines, 0.5 midway
            lt = n.new("ShaderNodeMath"); lt.operation = "LESS_THAN"; lt.inputs[1].default_value = line / cell / 2
            l.new(fr.outputs[0], lt.inputs[0])
            hits.append(lt)
        mx = n.new("ShaderNodeMath"); mx.operation = "MAXIMUM"
        l.new(hits[0].outputs[0], mx.inputs[0]); l.new(hits[1].outputs[0], mx.inputs[1])
        gl = n.new("ShaderNodeMix"); gl.data_type = "RGBA"
        l.new(mx.outputs[0], gl.inputs["Factor"])
        l.new(col, gl.inputs["A"])
        gl.inputs["B"].default_value = hexcol(f["grid"])
        col = gl.outputs["Result"]
    pat = f.get("pattern")
    if pat:
        # One dot per cell; the mask is read once at each cell's centre (closest pixel),
        # so dots are whole and crisp at any distance.
        sp = pat.get("spacing", 0.12)
        x0, y0, x1, y1 = pat["rect"]
        centres = []
        for axis in ("X", "Y"):
            d = n.new("ShaderNodeMath"); d.operation = "DIVIDE"; d.inputs[1].default_value = sp
            l.new(sep.outputs[axis], d.inputs[0])
            fl_ = n.new("ShaderNodeMath"); fl_.operation = "FLOOR"
            l.new(d.outputs[0], fl_.inputs[0])
            c = n.new("ShaderNodeMath"); c.operation = "MULTIPLY_ADD"
            c.inputs[1].default_value = sp; c.inputs[2].default_value = sp / 2
            l.new(fl_.outputs[0], c.inputs[0])
            centres.append(c)
        uv = n.new("ShaderNodeCombineXYZ")
        for c, lo, hi, slot in ((centres[0], x0, x1, "X"), (centres[1], y0, y1, "Y")):
            m_ = n.new("ShaderNodeMapRange"); m_.inputs["From Min"].default_value = lo; m_.inputs["From Max"].default_value = hi
            m_.clamp = False
            l.new(c.outputs[0], m_.inputs["Value"]); l.new(m_.outputs["Result"], uv.inputs[slot])
        tex = n.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(rel(pat["mask"]), check_existing=True)
        tex.image.colorspace_settings.name = "Non-Color"
        tex.interpolation = "Closest"
        tex.extension = "CLIP"
        l.new(uv.outputs[0], tex.inputs["Vector"])
        land = n.new("ShaderNodeMath"); land.operation = "GREATER_THAN"; land.inputs[1].default_value = 0.5
        l.new(tex.outputs["Color"], land.inputs[0])
        dx = n.new("ShaderNodeMath"); dx.operation = "SUBTRACT"
        l.new(sep.outputs["X"], dx.inputs[0]); l.new(centres[0].outputs[0], dx.inputs[1])
        dy = n.new("ShaderNodeMath"); dy.operation = "SUBTRACT"
        l.new(sep.outputs["Y"], dy.inputs[0]); l.new(centres[1].outputs[0], dy.inputs[1])
        v = n.new("ShaderNodeCombineXYZ")
        l.new(dx.outputs[0], v.inputs["X"]); l.new(dy.outputs[0], v.inputs["Y"])
        ln = n.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"
        l.new(v.outputs[0], ln.inputs[0])
        dot = n.new("ShaderNodeMath"); dot.operation = "LESS_THAN"
        dot.inputs[1].default_value = sp * math.sqrt(pat.get("cover", 0.4) / math.pi)
        l.new(ln.outputs["Value"], dot.inputs[0])
        both = n.new("ShaderNodeMath"); both.operation = "MULTIPLY"
        l.new(dot.outputs[0], both.inputs[0]); l.new(land.outputs[0], both.inputs[1])
        pm = n.new("ShaderNodeMix"); pm.data_type = "RGBA"
        l.new(both.outputs[0], pm.inputs["Factor"])
        l.new(col, pm.inputs["A"])
        pm.inputs["B"].default_value = hexcol(pat.get("color", "#b9c0dd"))
        col = pm.outputs["Result"]
    q = next((x for x in n if x.name == "LIGHTQ"), None)
    if q is not None:
        lm = n.new("ShaderNodeMix"); lm.data_type = "RGBA"; lm.blend_type = "MULTIPLY"; lm.inputs["Factor"].default_value = 1.0
        l.new(col, lm.inputs["A"]); l.new(q.outputs["Result"], lm.inputs["B"])
        col = lm.outputs["Result"]
    l.new(col, emit.inputs["Color"])
    return m


def image_material(name, path, lit=False):
    """Unlit image with hard-edged alpha (stickers)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.surface_render_method = "DITHERED"
    n, l = m.node_tree.nodes, m.node_tree.links
    n.clear()
    tex = n.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(path, check_existing=True)
    tex.extension = "CLIP"
    emit = n.new("ShaderNodeEmission")
    transp = n.new("ShaderNodeBsdfTransparent")
    mix = n.new("ShaderNodeMixShader")
    cut = n.new("ShaderNodeMath"); cut.operation = "GREATER_THAN"; cut.inputs[1].default_value = 0.5
    outm = n.new("ShaderNodeOutputMaterial")
    if lit:
        diff = n.new("ShaderNodeBsdfDiffuse"); s2r = n.new("ShaderNodeShaderToRGB")
        l.new(diff.outputs[0], s2r.inputs[0])
        q = light_bands(n, l, s2r)
        lm = n.new("ShaderNodeMix"); lm.data_type = "RGBA"; lm.blend_type = "MULTIPLY"; lm.inputs["Factor"].default_value = 1.0
        l.new(tex.outputs["Color"], lm.inputs["A"]); l.new(q.outputs["Result"], lm.inputs["B"])
        l.new(lm.outputs["Result"], emit.inputs["Color"])
    else:
        l.new(tex.outputs["Color"], emit.inputs["Color"])
    l.new(tex.outputs["Alpha"], cut.inputs[0])
    l.new(cut.outputs[0], mix.inputs["Fac"])
    l.new(transp.outputs[0], mix.inputs[1])
    l.new(emit.outputs[0], mix.inputs[2])
    l.new(mix.outputs[0], outm.inputs["Surface"])
    return m, tex.image


def gp_material(name, color):
    m = bpy.data.materials.new(name)
    bpy.data.materials.create_gpencil_data(m)
    m.grease_pencil.color = hexcol(color)
    m.grease_pencil.show_fill = False
    return m


# ---------------------------------------------------------------- stickers

def dilate(a, r):
    """Round max-filter of a 2D mask by r pixels."""
    out = a.copy()
    p = np.pad(a, r)
    h, w = a.shape
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx * dx + dy * dy <= r * r:
                np.maximum(out, p[r + dy:r + dy + h, r + dx:r + dx + w], out=out)
    return out


def die_cut(path, border_frac, edge_hex, oid):
    """Add a white die-cut border (and a thin ink edge) around the art's alpha shape.
    Cached by source mtime and settings."""
    key = f"{oid}_{int(os.path.getmtime(path))}_{border_frac}_{edge_hex}.png"
    dst = os.path.join(CACHE, key)
    if os.path.exists(dst):
        return dst
    img = bpy.data.images.load(path)
    w, h = img.size
    px = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(px)
    px = px.reshape(h, w, 4)
    big = max(w, h)
    r = max(1, round(border_frac * big))
    e = max(1, round(big * 0.008)) if edge_hex else 0
    pad = r + e + 2
    src = np.zeros((h + 2 * pad, w + 2 * pad, 4), np.float32)
    src[pad:pad + h, pad:pad + w] = px
    a = (src[..., 3] > 0.5).astype(np.float32)
    # downsample for speed on large art, dilate, upsample
    step = max(1, big // 256)
    small = a[::step, ::step]
    paper = np.repeat(np.repeat(dilate(small, max(1, r // step)), step, 0), step, 1)[:a.shape[0], :a.shape[1]]
    paper = np.maximum(paper, a)
    out = np.zeros_like(src)
    if e:
        ink = np.repeat(np.repeat(dilate(small, max(1, (r + e) // step)), step, 0), step, 1)[:a.shape[0], :a.shape[1]]
        ec = hexcol(edge_hex)
        out[ink > 0] = (srgb_to_lin_inv(ec[0]), srgb_to_lin_inv(ec[1]), srgb_to_lin_inv(ec[2]), 1)
    out[paper > 0] = (1, 1, 1, 1)
    al = src[..., 3:4]
    out[..., :3] = out[..., :3] * (1 - al) + src[..., :3] * al
    out[..., 3] = np.maximum(out[..., 3], src[..., 3])
    res = bpy.data.images.new(key, src.shape[1], src.shape[0], alpha=True)
    res.pixels.foreach_set(out.ravel())
    res.filepath_raw = dst
    res.file_format = "PNG"
    res.save()
    bpy.data.images.remove(res)
    bpy.data.images.remove(img)
    return dst


def srgb_to_lin_inv(c):
    """Image pixels are stored sRGB-encoded; convert a linear color back."""
    return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055


# ---------------------------------------------------------------- objects

# ---------------------------------------------------------------- motion
# Motion is computed here, not by Blender's curves, then baked onto the frame grid at
# each element's own rate ("on": 1 = every frame, 2 = on twos, 3 = on threes). Keys are
# poses: a key can "hold" (seconds) and says how it is arrived at with "ease".

EASES = {
    "settle": (0.3, 0.0, 0.0, 1.0),     # quick start, long settle (default for things)
    "snap": (0.12, 0.0, 0.0, 1.0),      # arrives almost at once, then settles
    "glide": (0.45, 0.0, 0.25, 1.0),    # camera travel: gentle start, longer settle
    "inout": (0.42, 0.0, 0.58, 1.0),
    "linear": None,
}
CUES = []   # moments something lands or starts drawing, for spot sound


def ease(kind, u):
    u = min(1.0, max(0.0, u))
    p = EASES[kind] if isinstance(kind, str) else kind
    if p is None:
        return u
    x1, y1, x2, y2 = p
    lo, hi = 0.0, 1.0
    for _ in range(40):
        t = (lo + hi) / 2
        x = 3 * (1 - t) ** 2 * t * x1 + 3 * (1 - t) * t * t * x2 + t ** 3
        lo, hi = (t, hi) if x < u else (lo, t)
    t = (lo + hi) / 2
    return 3 * (1 - t) ** 2 * t * y1 + 3 * (1 - t) * t * t * y2 + t ** 3


def expand(keys):
    out = []
    for k in sorted(keys, key=lambda k: k["t"]):
        out.append(k)
        if k.get("hold"):
            out.append({**{f: v for f, v in k.items() if f not in ("hold", "ease")}, "t": k["t"] + k["hold"], "ease": "linear"})
    return out


def lerp(a, b, e):
    if isinstance(a, (list, tuple)):
        return [x + (y - x) * e for x, y in zip(a, b)]
    return a + (b - a) * e


def track(keys, field, t, default_ease, base=None):
    ks = [k for k in keys if field in k]
    if not ks:
        return base
    if t <= ks[0]["t"]:
        return ks[0][field]
    for a, b in zip(ks, ks[1:]):
        if t <= b["t"]:
            u = (t - a["t"]) / max(1e-6, b["t"] - a["t"])
            return lerp(a[field], b[field], ease(b.get("ease", default_ease), u))
    return ks[-1][field]


def entrance(o, default_from, default_turn_axis):
    """'enter': seconds, or {"t", "from": [x,y,z], "turn": deg, "dur": s}. The thing
    arrives from an offset, lands on a frame, and swings back a little as it settles."""
    e = o.get("enter")
    if e is None:
        return None
    e = {"t": e} if isinstance(e, (int, float, str)) else dict(e)
    if isinstance(e["t"], str) and e["t"].startswith("wire"):
        rid = e["t"].split(":", 1)[1] if ":" in e["t"] else None
        e["t"] = max(0.0, wire_time(o.get("pos", [0, 0, 0]), rid) + e.get("delay", -0.1))
    e.setdefault("from", default_from)
    e.setdefault("turn", 16)
    e.setdefault("dur", 0.25)
    e.setdefault("axis", default_turn_axis)
    CUES.append({"t": round(e["t"] + e["dur"], 3), "id": o.get("id", o["type"]), "kind": "land"})
    return e


def enter_offset(e, t):
    """(position offset, rotation offset in degrees on e['axis'], visible)."""
    if e is None:
        return [0, 0, 0], 0.0, True
    if t < e["t"]:
        return e["from"], e["turn"], False
    u = (t - e["t"]) / e["dur"]
    if u < 1:
        k = 1 - ease("snap", u)
        return [v * k for v in e["from"]], e["turn"] * k, True
    s = (t - e["t"] - e["dur"]) / 0.35          # settle: a small counter-swing
    swing = -0.22 * e["turn"] * math.sin(math.pi * s) * (1 - s) if s < 1 else 0.0
    return [0, 0, 0], swing, True


def bake(ob, o, on, local_enter=None, default_ease="settle", keys_ok=True):
    """Key ob on its own frame grid from o's pose, keys, spin and entrance."""
    keys = expand(o.get("keys", [])) if keys_ok else []
    pos0 = list(o.get("pos", [0, 0, 0])) if keys_ok else [0, 0, 0]
    rot0 = list(o.get("rot", [0, 0, 0]))
    s0 = o.get("scale", 1)
    spin = o.get("spin", 0)
    axis = "xyz".index(o.get("spin_axis", "z"))
    e = local_enter
    animated = keys or spin or e
    if not animated:
        ob.location = pos0
        ob.rotation_euler = [math.radians(v) for v in rot0]
        ob.scale = s0 if isinstance(s0, list) else (s0, s0, s0)
        return
    hidden_keys = []
    for f in range(1, NFRAMES + 1, on):
        t = (f - 1) / FPS
        pos = track(keys, "pos", t, default_ease, pos0)
        rot = list(track(keys, "rot", t, default_ease, rot0))
        sc_ = track(keys, "scale", t, default_ease, s0)
        if spin:
            rot[axis] += spin * t
        d, turn, vis = enter_offset(e, t)
        if e:
            rot["xyz".index(e["axis"])] += turn
        ob.location = [a + b for a, b in zip(pos, d)]
        ob.rotation_euler = [math.radians(v) for v in rot]
        ob.scale = sc_ if isinstance(sc_, list) else (sc_, sc_, sc_)
        for path in ("location", "rotation_euler", "scale"):
            ob.keyframe_insert(path, frame=f)
        hidden_keys.append((f, not vis))
    if e:
        targets = [ob] + [c for c in ob.children_recursive if c.type == "MESH"]
        for tob in targets:
            last = None
            for f, hid in hidden_keys:
                if hid != last:
                    tob.hide_render = hid
                    tob.keyframe_insert("hide_render", frame=f)
                    last = hid
    for fc in fcurves_of(ob):
        for kp in fc.keyframe_points:
            kp.interpolation = "CONSTANT"


def mesh_primitive(o):
    t = o["type"]
    if t == "box":
        bpy.ops.mesh.primitive_cube_add(size=1)
        ob = bpy.context.object
        ob.dimensions = o.get("size", [1, 1, 1])
        bpy.ops.object.transform_apply(scale=True)
    elif t == "cylinder":
        bpy.ops.mesh.primitive_cylinder_add(vertices=o.get("sides", 48), radius=o.get("radius", 0.5), depth=o.get("depth", 1))
    elif t == "cone":
        bpy.ops.mesh.primitive_cone_add(vertices=o.get("sides", 48), radius1=o.get("radius", 0.5), radius2=o.get("top", 0),
                                        depth=o.get("depth", 1))
    elif t == "sphere":
        bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=o.get("radius", 0.5))
    elif t == "torus":
        bpy.ops.mesh.primitive_torus_add(major_radius=o.get("radius", 0.5), minor_radius=o.get("thickness", 0.15),
                                         major_segments=64, minor_segments=24)
    elif t == "capsule":
        r, d = o.get("radius", 0.3), o.get("depth", 1)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=r)
        ob = bpy.context.object
        for v in ob.data.vertices:
            v.co.z += (d / 2 - r) * (1 if v.co.z > 0 else -1)
    else:
        sys.exit(f"unknown object type {t}")
    ob = bpy.context.object
    if o.get("stretch"):                    # reshape the mesh itself (an egg from a sphere); scale stays free
        sx, sy, sz = o["stretch"]
        for v in ob.data.vertices:
            v.co.x *= sx; v.co.y *= sy; v.co.z *= sz
    if t != "box" and o.get("sides", 48) >= 12:
        bpy.ops.object.shade_smooth()
    if o.get("bevel"):
        bv = ob.modifiers.new("bevel", "BEVEL")
        bv.width = o["bevel"]
        bv.segments = 3
        bv.harden_normals = False
        bpy.ops.object.shade_smooth()
        if t == "box":
            ob.data.set_sharp_from_angle(angle=math.radians(40))
    return ob


def move_to(ob, coll):
    for c in ob.users_collection:
        c.objects.unlink(ob)
    coll.objects.link(ob)


def add_mesh(o):
    if o["type"] == "empty":
        ob = bpy.data.objects.new(o.get("id", "empty"), None)
        sc.collection.objects.link(ob)
        bake(ob, o, o.get("on", ON), entrance(o, [0, 0, 0.7], "z"))
        return ob
    if o["type"] == "model":
        path = rel(o["file"])
        before = set(bpy.data.objects)
        ext = os.path.splitext(path)[1].lower()
        if ext in (".glb", ".gltf"):
            bpy.ops.import_scene.gltf(filepath=path)
        elif ext == ".obj":
            bpy.ops.wm.obj_import(filepath=path)
        elif ext == ".fbx":
            bpy.ops.import_scene.fbx(filepath=path)
        elif ext == ".stl":
            bpy.ops.wm.stl_import(filepath=path)
        else:
            sys.exit(f"can't import {ext}")
        parts = [x for x in bpy.data.objects if x not in before]
        root = bpy.data.objects.new(o.get("id", "model"), None)
        sc.collection.objects.link(root)
        for p in parts:
            if p.parent is None:
                p.parent = root
            if p.type == "MESH":
                # drafts skip outlines on scanned props: dense meshes are most of the line-art time
                move_to(p, LINED if o.get("lines", True) and not DRAFT else UNLINED)
                # Scanned meshes are dense: only fold lines sharper than "crease" (deg,
                # default 60) get drawn, or the surface fills with hatching.
                p.lineart.use_crease_override = True
                p.lineart.crease_threshold = math.radians(180 - o.get("crease", 60))
                if o.get("shade", "toon") == "toon":
                    base = o.get("color")
                    for i, slot in enumerate(p.material_slots):
                        img = None if base else mat_base_image(slot.material)
                        c = base or mat_base_hex(slot.material)
                        # photo texture as the lit tone, a printed darker tone in shadow
                        slot.material = toon_material(f"{p.name}_{i}", c, o.get("shadow"), img)
                    if not p.material_slots:
                        p.data.materials.append(toon_material(p.name, base or "#cccccc", o.get("shadow")))
            elif p.type != "EMPTY":
                move_to(p, UNLINED)
        bake(root, o, o.get("on", ON), entrance(o, [0, 0, 0.7], "z"))
        return root
    ob = mesh_primitive(o)
    ob.name = o.get("id", o["type"])
    if o.get("glow"):
        gm = bpy.data.materials.new(ob.name); gm.use_nodes = True
        gn = gm.node_tree.nodes; gn.clear()
        ge = gn.new("ShaderNodeEmission"); ge.inputs["Color"].default_value = hexcol(o.get("color", "#ffffff"))
        go = gn.new("ShaderNodeOutputMaterial"); gm.node_tree.links.new(ge.outputs[0], go.inputs["Surface"])
        ob.data.materials.append(gm)
    else:
        ob.data.materials.append(toon_material(ob.name, o.get("color", "#dddddd"), o.get("shadow"), o.get("texture")))
    move_to(ob, LINED if o.get("lines", True) else UNLINED)
    bake(ob, o, o.get("on", ON), entrance(o, [0, 0, 0.7], "z"))
    return ob


def add_text(o):
    """Chunky 3D letters standing up (facing -y), each its own piece so they can drop in one by one.
    {"type": "text", "id", "text": "papercut", "size": 1.6, "depth": 0.5, "bevel": 0.04, "font": "art/fonts/x.ttf",
     "colors": ["#ff7a59", ...] (cycled per letter), "pos": [...] (bottom centre), "rot": [...], "gap": 0.06,
     "drop": {"t": 1.0, "every": 0.12, "times": [...], "from": 7, "dur": 0.5, "tumble": 25, "hang": false}}
    hang: caught on a string instead of landing (hang ribbons from "<id>_<k>": letters are parents).
    Layout in Python: glyphs.py measures a font; letter k is (x1-x0)*size + 2*bevel*size wide, glyph
    (y1-y0)*size + 2*bevel*size tall, standing on its own bottom; gap*size between letters, centred on pos."""
    size, depth = o.get("size", 1.0), o.get("depth", 0.4)
    font = bpy.data.fonts.load(rel(o["font"]), check_existing=True) if o.get("font") else None
    colors = o.get("colors") or [o.get("color", "#ffd166")]
    root = bpy.data.objects.new(o.get("id", "text"), None)
    sc.collection.objects.link(root)
    letters, x = [], 0.0
    for i, ch in enumerate(o["text"]):
        if ch == " ":
            x += size * o.get("space", 0.32)
            continue
        cu = bpy.data.curves.new(f"{root.name}_{i}", "FONT")
        cu.body = ch
        if font:
            cu.font = font
        cu.size = size
        cu.extrude = depth / 2
        cu.bevel_depth = o.get("bevel", 0.04) * size
        cu.bevel_resolution = 2
        tmp = bpy.data.objects.new(cu.name, cu)
        sc.collection.objects.link(tmp)
        dg = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
        bpy.data.objects.remove(tmp)
        xs = [v.co.x for v in me.vertices]; ys = [v.co.y for v in me.vertices]
        x0, x1, y0 = min(xs), max(xs), min(ys)          # (the bevel is in the mesh: widths match glyphs.py + 2 bevels)
        cx = (x0 + x1) / 2
        for v in me.vertices:                       # stand it up: font y -> z, extrude z -> -y; origin bottom centre
            vx, vy, vz = v.co.x, v.co.y, v.co.z
            v.co = Vector((vx - cx, -vz, vy - y0))
        ob = bpy.data.objects.new(f"{root.name}_{i}", me)
        sc.collection.objects.link(ob)
        for poly in me.polygons:
            poly.use_smooth = False
        ob.data.materials.append(toon_material(ob.name, colors[len(letters) % len(colors)], o.get("shadow")))
        move_to(ob, LINED if o.get("lines", True) else UNLINED)
        ob.parent = root
        BUILT[f"{root.name}_{len(letters)}"] = ob        # letters can carry things: "parent": "<id>_<k>"
        letters.append((ob, x + (x1 - x0) / 2))
        x += (x1 - x0) + size * o.get("gap", 0.06)
    width = x - size * o.get("gap", 0.06)
    dr = o.get("drop")
    times = (dr.get("times") if dr else None) or [(dr["t"] + dr.get("every", 0.12) * k) if dr else 0 for k in range(len(letters))]
    for k, (ob, lx) in enumerate(letters):
        rest = [lx - width / 2, 0, 0]
        if not dr:
            ob.location = rest
            continue
        t0, dur, hgt = times[k], dr.get("dur", 0.5), dr.get("from", 7)
        tilt = dr.get("tumble", 25) * (1 if k % 2 else -1)
        land = t0 + dur
        keys = [{"t": 0, "pos": [rest[0], rest[1], hgt], "rot": [0, tilt, 0], "scale": [1, 1, 1]},
                {"t": t0, "pos": [rest[0], rest[1], hgt], "rot": [0, tilt, 0]}]
        if dr.get("hang"):
            # caught by a string: overshoots down, springs back up, swings a little and settles
            st = dr.get("stretch", 0.35)
            keys += [{"t": land, "pos": [rest[0], rest[1], -st], "rot": [0, -tilt * 0.3, 0], "ease": [0.55, 0.0, 0.75, 0.3]},
                     {"t": land + 0.16, "pos": [rest[0], rest[1], st * 0.3], "rot": [0, tilt * 0.2, 0], "ease": "inout"},
                     {"t": land + 0.36, "pos": [rest[0], rest[1], -st * 0.1], "rot": [0, -tilt * 0.08, 0], "ease": "inout"},
                     {"t": land + 0.7, "pos": rest, "rot": [0, 0, 0], "ease": "settle"}]
        else:
            keys += [{"t": land, "pos": rest, "rot": [0, 0, 0], "ease": [0.55, 0.0, 0.75, 0.3]},
                     {"t": land + 0.06, "scale": [1.14, 1.14, 0.76], "ease": "snap"},
                     {"t": land + 0.42, "scale": [1, 1, 1], "ease": "settle"}]
        bake(ob, {"pos": rest, "keys": keys}, o.get("on", ON))
        CUES.append({"t": round(land, 3), "id": ob.name, "kind": "land"})
    bake(root, o, o.get("on", ON))
    return root


def mat_base_image(m):
    """The image feeding a Principled BSDF's Base Color, if any."""
    if not (m and m.node_tree):
        return None
    for n in m.node_tree.nodes:
        if n.bl_idname == "ShaderNodeBsdfPrincipled" and n.inputs["Base Color"].is_linked:
            src = n.inputs["Base Color"].links[0].from_node
            if src.bl_idname == "ShaderNodeTexImage":
                return src.image
    return None


def mat_base_hex(m):
    if m and m.use_nodes:
        for n in m.node_tree.nodes:
            if n.bl_idname == "ShaderNodeBsdfPrincipled":
                c = n.inputs["Base Color"].default_value
                return "#%02x%02x%02x" % tuple(round(srgb_to_lin_inv(v) * 255) for v in c[:3])
    return "#cccccc"


def sticker_card(name, image, o):
    path = rel(image)
    if o.get("border", 0.05):
        path = die_cut(path, o.get("border", 0.05), o.get("edge"), name)
    mat, img = image_material(name, path, lit=o.get("lit", LIT and o.get("face", "camera") == "fixed"))
    w, h = img.size
    size = o.get("size", 0.5)
    sx, sy = (size, size * h / w) if w >= h else (size * w / h, size)
    bpy.ops.mesh.primitive_plane_add(size=1)
    ob = bpy.context.object
    ob.name = name
    ob.data.materials.append(mat)
    # plane faces +Y (stands up), so "rot" reads like turning a card
    for v in ob.data.vertices:
        x, y = v.co.x, v.co.y
        v.co = Vector((x * sx, 0, y * sy))
    ob.lineart.usage = "OCCLUSION_ONLY"
    if not o.get("cast", True):
        ob.visible_shadow = False          # paint on a surface (a face), not a card standing off it
    move_to(ob, UNLINED)
    return ob


def show_swaps(cards, images, swap, ent):
    """Exactly one card visible per frame: the picture the swap list says, hidden before the entrance."""
    ch = sorted(swap, key=lambda w: w["t"])
    for f in range(1, NFRAMES + 1):
        t = (f - 1) / FPS
        cur = images[0]
        for w in ch:
            if w["t"] <= t + 1e-6:
                cur = w["image"]
        vis = enter_offset(ent, t)[2]
        for card, im in zip(cards, images):
            card.hide_render = not (vis and im == cur)
            card.keyframe_insert("hide_render", frame=f)


def add_sticker(o, cam):
    ob = sticker_card(o.get("id", "sticker"), o["image"], o)
    swap = o.get("swap", [])
    images = [o["image"]] + [im for im in dict.fromkeys(w["image"] for w in swap) if im != o["image"]]
    extra = [sticker_card(f'{o.get("id", "sticker")}~{i}', im, o) for i, im in enumerate(images[1:], 1)]
    on = o.get("on", ON)
    if o.get("face", "camera") == "camera":
        # The pivot turns to the camera; the card hangs in it, so an entrance offset is in
        # the card's own space (x right, z up, -y toward the lens). Default: tossed in from
        # up and to the right, not from the lens (that reads as a scale pop).
        piv = bpy.data.objects.new(ob.name + "_aim", None)
        sc.collection.objects.link(piv)
        c = piv.constraints.new("DAMPED_TRACK")
        c.target = cam
        c.track_axis = "TRACK_NEGATIVE_Y"
        ob.parent = piv
        if o.get("orbit"):
            # the card rides an arm out from pos (a body's centre) toward the lens: a face that stays
            # on the front of a round body however the camera moves
            arm = bpy.data.objects.new(ob.name + "_arm", None)
            sc.collection.objects.link(arm)
            arm.parent = piv
            arm.location = (0, -o["orbit"], 0)
            ob.parent = arm
        bake(piv, {k: v for k, v in o.items() if k in ("pos", "keys")}, on)
        ent = entrance(o, [0.32, -0.1, 0.42], "y")
        bake(ob, {k: v for k, v in o.items() if k in ("rot", "spin", "spin_axis", "enter", "id", "type")}
             | ({"spin_axis": o.get("spin_axis", "y")} if "spin" in o else {}),
             on, ent, keys_ok=False)
        top = piv
    else:
        ent = entrance(o, [0, -0.5, 0.3], "z")
        bake(ob, o, on, ent)
        top = ob
    for c in extra:              # the other pictures ride on the first card
        c.parent = ob
    if extra:
        show_swaps([ob] + extra, images, swap, ent)
    return top


def smooth_path(pts, cyclic, per_seg=24):
    """Catmull-Rom through the control points."""
    P = [Vector(p) for p in pts]
    if cyclic:
        P = [P[-1]] + P + [P[0], P[1]]
    else:
        P = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for j in range(per_seg):
            t = j / per_seg
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(P[-2])
    return out


# ---------------------------------------------------------------- wire travel
# A ribbon with "travel" is drawn by a moving tip whose speed ramps: it slows to "slow"
# m/s through a window around each stop, whips between stops (speed bump shaped like
# sin^2, so speed is continuous and never stops), and eases to rest at the end.
# The camera can ride that tip ("camera": {"follow": ...}), and objects can pop up when
# the tip reaches them ("enter": "wire" or {"t": "wire", ...}).

RIBBON_GEOM = {}
TRAVEL = {}


def ribbon_geom(o):
    if o["id"] not in RIBBON_GEOM:
        path = smooth_path(o["points"], o.get("cyclic", False), o.get("per_seg", 24))
        lens = [0.0]
        for a, b in zip(path, path[1:]):
            lens.append(lens[-1] + (b - a).length)
        RIBBON_GEOM[o["id"]] = (path, lens)
    return RIBBON_GEOM[o["id"]]


def point_at(geom, s):
    path, lens = geom
    s = min(max(s, 0.0), lens[-1])
    lo, hi = 0, len(lens) - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        lo, hi = (mid, hi) if lens[mid] <= s else (lo, mid)
    seg = max(1e-9, lens[hi] - lens[lo])
    return path[lo].lerp(path[hi], (s - lens[lo]) / seg)


def nearest_s(geom, pos):
    path, lens = geom
    p = Vector(pos)
    i = min(range(len(path)), key=lambda i: (path[i].xy - p.xy).length)
    return lens[i]


def obj_by_id(oid):
    return next(o for o in spec["objects"] if o.get("id") == oid)


def plan_travel(o):
    """Precompute s(t) and v(t) for a travelling ribbon."""
    geom = ribbon_geom(o)
    tr = o["travel"]
    slow = tr.get("slow", 0.4)
    segs = []                      # (t0, T, s0, v0, v1, k)
    t, s, v = tr.get("start", 0.0), 0.0, 0.0

    def seg(T, v1, D):
        nonlocal t, s, v
        k = 2 * D / T - (v + v1)
        if k < -min(v, v1) * 2:
            print(f"warning: {o['id']}: a stretch of {D:.2f} m in {T:.2f} s is too slow for "
                  f"the slow speed; the tip will drift backwards. Shorten it or lower slow.")
        segs.append((t, T, s, v, v1, k))
        t, s, v = t + T, s + D, v1

    for st in tr["stops"]:
        sc = nearest_s(geom, obj_by_id(st["at"])["pos"]) + st.get("shift", 0.0)
        hold = st.get("hold", 1.0)
        seg(st.get("whip", 1.0), slow, sc - slow * hold / 2 - s)
        seg(hold, slow, slow * hold)
    seg(tr.get("end", 1.2), 0.0, geom[1][-1] - s)
    t_first = segs[0][0]

    def at(tq):
        if tq <= t_first:
            return 0.0, 0.0
        for t0, T, s0, v0, v1, k in segs:
            if tq <= t0 + T:
                u = (tq - t0) / T
                ss = s0 + T * (v0 * u + (v1 - v0) * (u ** 3 - u ** 4 / 2) + k * (u / 2 - math.sin(2 * math.pi * u) / (4 * math.pi)))
                vv = v0 + (v1 - v0) * (3 * u * u - 2 * u ** 3) + k * math.sin(math.pi * u) ** 2
                return ss, vv
        return geom[1][-1], 0.0

    vmax = max(at(i / (FPS * 4))[1] for i in range(int((t + 1) * FPS * 4)))
    TRAVEL[o["id"]] = {"at": at, "slow": slow, "vmax": vmax, "geom": geom}
    return TRAVEL[o["id"]]


def wire_time(oid_pos, ribbon=None):
    """When the travelling tip reaches the point of the wire nearest pos."""
    rid = ribbon or next(iter(TRAVEL))
    tv = TRAVEL[rid]
    target = nearest_s(tv["geom"], oid_pos)
    for i in range(int(DUR * FPS * 8) + 1):
        tq = i / (FPS * 8)
        if tv["at"](tq)[0] >= target:
            return tq
    return DUR


def add_ribbon(o):
    """A pen line through 3D space, built as a thin mesh tube so it hides behind and in
    front of things properly. Each vertex stores its distance along the path ("s"); the
    material uses it for dashes and for drawing the line on."""
    o.setdefault("id", "ribbon")
    name = o["id"]
    path, lens = ribbon_geom(o)
    r = o.get("width", 0.06) / 2
    sides = 10
    total = lens[-1]
    # parallel-transport frames, so the tube doesn't twist
    tangents = [(path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized() for i in range(len(path))]
    up = Vector((0, 0, 1)) if abs(tangents[0].z) < 0.9 else Vector((1, 0, 0))
    nrm = tangents[0].cross(up).normalized()
    verts, faces, svals = [], [], []
    for i, (p, t) in enumerate(zip(path, tangents)):
        nrm = (nrm - t * nrm.dot(t)).normalized()
        bin_ = t.cross(nrm)
        for k in range(sides):
            a = 2 * math.pi * k / sides
            verts.append(p + (nrm * math.cos(a) + bin_ * math.sin(a)) * r)
            svals.append(lens[i])
    for i in range(len(path) - 1):
        for k in range(sides):
            a, b = i * sides + k, i * sides + (k + 1) % sides
            faces.append((a, b, b + sides, a + sides))
    # end caps: a centre point each
    c0, c1 = len(verts), len(verts) + 1
    verts += [path[0], path[-1]]
    svals += [0.0, total]
    for k in range(sides):
        faces.append((c0, (k + 1) % sides, k))
        last = (len(path) - 1) * sides
        faces.append((c1, last + k, last + (k + 1) % sides))
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    attr = me.attributes.new("s", "FLOAT", "POINT")
    attr.data.foreach_set("value", svals)
    me.shade_smooth()
    ob = bpy.data.objects.new(name, me)
    UNLINED.objects.link(ob)
    if not o.get("lines", False):
        ob.lineart.usage = "OCCLUSION_ONLY"

    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.surface_render_method = "DITHERED"
    n, l = m.node_tree.nodes, m.node_tree.links
    n.clear()
    sat = n.new("ShaderNodeAttribute"); sat.attribute_name = "s"
    emit = n.new("ShaderNodeEmission"); emit.inputs["Color"].default_value = hexcol(o.get("color", "#ff4a1c"))
    if LIT and not o.get("glow"):          # pen lines and paper strips take the scene's light (glow: they don't)
        rd = n.new("ShaderNodeBsdfDiffuse"); rs = n.new("ShaderNodeShaderToRGB"); l.new(rd.outputs[0], rs.inputs[0])
        q = light_bands(n, l, rs)
        rm = n.new("ShaderNodeMix"); rm.data_type = "RGBA"; rm.blend_type = "MULTIPLY"; rm.inputs["Factor"].default_value = 1.0
        rm.inputs["A"].default_value = hexcol(o.get("color", "#ff4a1c"))
        l.new(q.outputs["Result"], rm.inputs["B"]); l.new(rm.outputs["Result"], emit.inputs["Color"])
    transp = n.new("ShaderNodeBsdfTransparent")
    mixs = n.new("ShaderNodeMixShader")
    outm = n.new("ShaderNodeOutputMaterial")
    show = None   # 1 where the line is visible
    if o.get("dash"):
        on, off = o["dash"]
        mod = n.new("ShaderNodeMath"); mod.operation = "FLOORED_MODULO"; mod.inputs[1].default_value = on + off
        l.new(sat.outputs["Fac"], mod.inputs[0])
        lt = n.new("ShaderNodeMath"); lt.operation = "LESS_THAN"; lt.inputs[1].default_value = on
        l.new(mod.outputs[0], lt.inputs[0])
        show = lt
    if "draw" in o or "travel" in o:
        reveal = n.new("ShaderNodeValue"); reveal.name = "reveal"
        lt2 = n.new("ShaderNodeMath"); lt2.operation = "LESS_THAN"
        l.new(sat.outputs["Fac"], lt2.inputs[0]); l.new(reveal.outputs[0], lt2.inputs[1])
        if show:
            both = n.new("ShaderNodeMath"); both.operation = "MULTIPLY"
            l.new(show.outputs[0], both.inputs[0]); l.new(lt2.outputs[0], both.inputs[1])
            show = both
        else:
            show = lt2
    if "travel" in o:
        tv = TRAVEL[name]
        CUES.append({"t": o["travel"].get("start", 0.0), "id": name, "kind": "draw"})
        for f in range(1, NFRAMES + 1, o.get("on", 1)):
            ss = tv["at"]((f - 1) / FPS)[0]
            reveal.outputs[0].default_value = ss if ss > 0 else -0.01
            m.node_tree.keyframe_insert('nodes["reveal"].outputs[0].default_value', frame=f)
        for fc in fcurves_of(m.node_tree):
            for kp in fc.keyframe_points:
                kp.interpolation = "CONSTANT"
    elif "draw" in o:
        # Grow at ink rate (stepped, like drawing on twos), like a pen: off quickly,
        # slowing into the end of the stroke.
        t0, t1 = o["draw"]
        f0, f1 = frame(t0), frame(t1)
        CUES.append({"t": t0, "id": name, "kind": "draw"})
        sock = reveal.outputs[0]
        for f in list(range(f0, f1, o.get("on", INK_STEP))) + [f1]:
            u = (f - f0) / max(1, f1 - f0)
            e = ease(o.get("ease", "glide"), u)
            sock.default_value = -0.01 if f == f0 else (total + r) * e
            m.node_tree.keyframe_insert(f'nodes["reveal"].outputs[0].default_value', frame=f)
        for fc in fcurves_of(m.node_tree):
            for kp in fc.keyframe_points:
                kp.interpolation = "CONSTANT"
    if show:
        l.new(show.outputs[0], mixs.inputs["Fac"])
    else:
        mixs.inputs["Fac"].default_value = 1.0
    l.new(transp.outputs[0], mixs.inputs[1])
    l.new(emit.outputs[0], mixs.inputs[2])
    l.new(mixs.outputs[0], outm.inputs["Surface"])
    me.materials.append(m)
    bake(ob, {k: v for k, v in o.items() if k in ("keys", "spin", "spin_axis")}, o.get("on", ON))
    return ob


def fcurves_of(idb):
    ad = idb.animation_data
    if not ad or not ad.action:
        return []
    if hasattr(ad.action, "fcurves"):
        return list(ad.action.fcurves)
    return [fc for layer in ad.action.layers for strip in layer.strips for cb in strip.channelbags for fc in cb.fcurves]


def boil(ob, amount, px, seed):
    """Hand-drawn wobble that changes on ink frames only (stepped, not smooth).
    amount 1 = about 2 px of wander at 1080p, plus uneven pressure along the line."""
    if amount <= 0:
        return
    n = ob.modifiers.new("boil", "GREASE_PENCIL_NOISE")
    n.factor = 2.0 * px * amount
    n.factor_thickness = 0.45 * min(1.0, amount)
    n.factor_strength = 0
    n.noise_scale = 0.35
    n.use_random = True
    n.step = INK_STEP
    n.seed = seed


def pen(ob):
    """Pen pressure: lines thin out at both ends. (Overshooting corners with Blender's
    Length modifier was tried: it extends chains by hundreds of pixels, so it is out.)"""
    if not spec.get("outline", {}).get("taper", True):
        return
    th = ob.modifiers.new("taper", "GREASE_PENCIL_THICKNESS")
    th.thickness_factor = 0.25
    th.use_custom_curve = True
    cm = th.custom_curve
    pts = cm.curves[0].points
    pts[0].location = (0.0, 1.0)
    pts[1].location = (1.0, 1.0)
    pts.new(0.12, 0.0)
    pts.new(0.88, 0.0)
    cm.update()


def line_object(name, color, width_px, px, kinds, oc, seed):
    gp = bpy.data.grease_pencils.new(name)
    ob = bpy.data.objects.new(name, gp)
    UNLINED.objects.link(ob)
    gp.materials.append(gp_material(name, color))
    layer = gp.layers.new("lines")
    layer.use_lights = False
    layer.frames.new(1)
    la = ob.modifiers.new("lineart", "LINEART")
    la.source_type = "SCENE"
    la.target_layer = "lines"
    la.target_material = gp.materials[0]
    la.use_contour = "contour" in kinds
    la.use_loose = "contour" in kinds
    la.use_crease = "inner" in kinds
    la.use_intersection = "inner" in kinds
    la.use_material = False
    la.use_edge_mark = False
    la.crease_threshold = math.radians(oc.get("crease", 140))
    la.use_edge_overlap = True
    la.smooth_tolerance = 0.1
    la.radius = width_px * 0.5 * px
    la.stroke_depth_offset = 0.05
    boil(ob, oc.get("boil", 0.0), px, seed)
    pen(ob)
    LINE_OBJECTS.append(ob)
    return ob


LINE_OBJECTS = []


def add_outline(cam):
    """Silhouettes in a heavier line, inner edges and intersections lighter: the
    weight hierarchy an illustrator uses."""
    oc = spec.get("outline", {})
    if oc is False:
        return
    for o in bpy.data.objects:
        if o.type == "MESH" and o.users_collection and o.users_collection[0] == UNLINED:
            o.lineart.usage = "OCCLUSION_ONLY"
    # Width is given in pixels at 1080p. Line art radius is in world units, so convert
    # at the camera's starting distance to what it looks at (good enough for calm moves).
    cs = spec["camera"]
    if "follow" in cs:
        fo = cs["follow"]
        dist = (Vector(fo.get("stop_offset", fo["offset"])) - Vector(fo.get("stop_look", [0, 0, 0]))).length
        lens = fo.get("stop_lens", cs.get("lens", 40))
    else:
        k0 = cs["keys"][0]
        dist = (Vector(k0["pos"]) - Vector(k0["at"])).length
        lens = k0.get("lens", cs.get("lens", 40))
    px = dist * 36 / lens / 1920
    w = oc.get("width", 3)
    color = oc.get("color", "#1b1b1f")
    line_object("contour", color, w, px, ("contour",), oc, 11)
    line_object("inner", color, w * oc.get("inner", 0.6), px, ("inner",), oc, 23)


def follow_camera(cam, tgt, c):
    """Ride a travelling wire's tip. Framing blends with the tip's speed: fast = the
    "offset"/"look"/"lens" travel framing, looking "ahead" metres down the wire; slow =
    the "stop_*" hero framing. Offsets are world-space, from the tip."""
    fo = c["follow"]
    tv = TRAVEL[fo["ribbon"]]
    slow, vmax = tv["slow"], tv["vmax"]
    smooth_f = None
    for f in range(1, NFRAMES + 1, c.get("on", 1)):
        t = (f - 1) / FPS
        s, v = tv["at"](t)
        x = min(1.0, max(0.0, (v - slow) / max(1e-6, vmax - slow)))
        fast = x * x * (3 - 2 * x)
        # framing lags speed a touch, like a camera operator catching up
        smooth_f = fast if smooth_f is None else smooth_f + (fast - smooth_f) * fo.get("catch", 0.35)
        k = smooth_f
        tip = point_at(tv["geom"], s)
        ahead = point_at(tv["geom"], s + fo.get("ahead", 1.0) * k)
        off = lerp(fo.get("stop_offset", fo["offset"]), fo["offset"], k)
        look = lerp(fo.get("stop_look", fo.get("look", [0, 0, 0])), fo.get("look", [0, 0, 0]), k)
        cam.location = tip + Vector(off)
        tgt.location = ahead + Vector(look)
        cam.data.lens = lerp(fo.get("stop_lens", c.get("lens", 40)), c.get("lens", 40), k)
        cam.keyframe_insert("location", frame=f)
        tgt.keyframe_insert("location", frame=f)
        cam.data.keyframe_insert("lens", frame=f)
    camera_interp(cam, tgt, c.get("on", 1))


def camera_interp(cam, tgt, on):
    """On ones the camera moves between frames too (linear), so motion blur sees it.
    Stepped (on twos+) it holds, like the rest of the drawing."""
    for idb in (cam, tgt, cam.data):
        for fc in fcurves_of(idb):
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR" if on == 1 else "CONSTANT"


def add_camera():
    c = spec["camera"]
    cam = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.lens = c.get("lens", 40)
    cam.data.clip_start, cam.data.clip_end = 0.05, 500
    tgt = bpy.data.objects.new("camera_target", None)
    sc.collection.objects.link(tgt)
    tr = cam.constraints.new("TRACK_TO")
    tr.target = tgt
    tr.track_axis = "TRACK_NEGATIVE_Z"
    tr.up_axis = "UP_Y"
    if "follow" in c:
        follow_camera(cam, tgt, c)
        return cam
    keys = expand(c["keys"])
    on = c.get("on", 1)
    for f in range(1, NFRAMES + 1, on):
        t = (f - 1) / FPS
        cam.location = track(keys, "pos", t, "glide")
        tgt.location = track(keys, "at", t, "glide")
        cam.data.lens = track(keys, "lens", t, "glide", c.get("lens", 40))
        cam.keyframe_insert("location", frame=f)
        tgt.keyframe_insert("location", frame=f)
        cam.data.keyframe_insert("lens", frame=f)
    camera_interp(cam, tgt, on)
    return cam


# ---------------------------------------------------------------- build

for o in spec["objects"]:
    if o["type"] == "ribbon" and "travel" in o:
        o.setdefault("id", "wire")
        tv = plan_travel(o)
        print(f"travel {o['id']}: {RIBBON_GEOM[o['id']][1][-1]:.1f} m, top speed {tv['vmax']:.1f} m/s")
cam = add_camera()
if "floor" in spec:
    f = spec["floor"]
    bpy.ops.mesh.primitive_plane_add(size=f.get("extent", 200), location=(0, 0, f.get("z", 0)))
    fl = bpy.context.object
    fl.name = "floor"
    fl.data.materials.append(grid_material(f))
    move_to(fl, UNLINED)
BUILT = {}
for o in spec["objects"]:
    t = o["type"]
    if t == "sticker":
        ob = add_sticker(o, cam)
    elif t == "ribbon":
        ob = add_ribbon(o)
    elif t == "text":
        ob = add_text(o)
    else:
        ob = add_mesh(o)
    if o.get("id") and ob is not None:
        BUILT[o["id"]] = ob


def hide_curve(ob):
    return next((fc for fc in fcurves_of(ob) if fc.data_path == "hide_render"), None)


for o in spec["objects"]:
    if "parent" in o:
        if o["parent"] not in BUILT:
            sys.exit(f'{o.get("id")}: parent {o["parent"]} must be listed before it')
        ch, par = BUILT[o["id"]], BUILT[o["parent"]]
        ch.parent = par              # local space: its pos/keys are relative to the parent
        pfc = hide_curve(par)
        if pfc:                      # appears and vanishes with its parent (entrances)
            for x in [ch] + list(ch.children_recursive):
                own = hide_curve(x)
                vals = [pfc.evaluate(f) > 0.5 or (own is not None and own.evaluate(f) > 0.5) for f in range(1, NFRAMES + 1)]
                for f, v in enumerate(vals, 1):
                    x.hide_render = v
                    x.keyframe_insert("hide_render", frame=f)
add_outline(cam)

if SAVE_BLEND:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(CACHE, NAME + ".blend"))


# ---------------------------------------------------------------- render
# Each frame renders twice: the fills (no lines) and the lines alone over transparency.
# print.py then lays them back together the way a print would: fills a touch out of
# register with the line plate, paper texture, and grain that changes on ink frames.

HERE = os.path.dirname(os.path.abspath(__file__))
PY = os.path.normpath(os.path.join(HERE, "..", "..", ".venv", "bin", "python"))
# Video renders resume: frames already rendered by an interrupted run are kept when the scene file,
# this script and the mode are unchanged (a signature in the passes folder); the newest frame of the
# old run is redone (it may have been cut off mid-write). Anything else starts clean.
# Stills and sheets always render fresh, in their own folder.
VIDEO = not STILLS and not SHEET
PASSES = os.path.join(CACHE, ("passes_draft" if DRAFT else "passes_full") if VIDEO else "passes_still")
os.makedirs(PASSES, exist_ok=True)
RESUME = set()
if VIDEO:
    import glob
    import hashlib
    sig = hashlib.sha1(json.dumps(spec, sort_keys=True).encode() + open(__file__, "rb").read()   # spec with its look resolved
                       + str((DRAFT, W, H, FPS)).encode()).hexdigest()
    sig_p = os.path.join(PASSES, "signature")
    old = open(sig_p).read().strip() if os.path.exists(sig_p) else None
    done = sorted(glob.glob(os.path.join(PASSES, "fill_*.png")), key=os.path.getmtime)
    if old == sig and done:
        for q in (done[-1], done[-1].replace("fill_", "line_")):
            if os.path.exists(q):
                os.remove(q)
        RESUME = {int(os.path.basename(q)[5:10]) for q in done[:-1]}
        print(f"resuming: {len(RESUME)} frames already rendered", flush=True)
    else:
        for q in glob.glob(os.path.join(PASSES, "*.png")):
            os.remove(q)
    open(sig_p, "w").write(sig)
MESHES = [o for o in bpy.data.objects if o.type == "MESH"]


def render_passes(f):
    fill = os.path.join(PASSES, f"fill_{f:05d}.png")
    line = os.path.join(PASSES, f"line_{f:05d}.png")
    if f in RESUME and os.path.exists(fill) and (not LINE_OBJECTS or os.path.exists(line)):
        return {"f": f, "fill": fill, "line": line if LINE_OBJECTS else None}
    sc.frame_set(f)
    for g in LINE_OBJECTS:
        g.hide_render = True
    sc.render.film_transparent = False
    sc.render.image_settings.color_mode = "RGB"
    sc.render.filepath = fill
    bpy.ops.render.render(write_still=True)
    if LINE_OBJECTS:
        for g in LINE_OBJECTS:
            g.hide_render = False
        holds = [(o, o.is_holdout) for o in MESHES]
        for o in MESHES:
            o.is_holdout = True
        sc.render.film_transparent = True
        sc.render.image_settings.color_mode = "RGBA"
        sc.render.filepath = line
        bpy.ops.render.render(write_still=True)
        for o, h in holds:
            o.is_holdout = h
    return {"f": f, "fill": fill, "line": line if LINE_OBJECTS else None}


def print_pass(jobs):
    job = {"fps": FPS, "ink_step": INK_STEP, "print": spec.get("print", False), "frames": jobs}
    jp = os.path.join(CACHE, "print_job.json")
    json.dump(job, open(jp, "w"))
    subprocess.run([PY, os.path.join(HERE, "print.py"), jp], check=True)


def run(cmd):
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def render_to(pairs):
    """pairs: [(frame, output png)]"""
    jobs = []
    for i, (f, out_p) in enumerate(pairs):
        j = render_passes(f)
        j["out"] = out_p
        jobs.append(j)
        if len(pairs) > 12 and (i + 1) % 24 == 0:
            print(f"frame {i + 1}/{len(pairs)}  {time.time() - t0:.0f}s", flush=True)
    print_pass(jobs)


drafts = os.path.join(PROJECT, "exports", "drafts")
t0 = time.time()
if STILLS:
    os.makedirs(drafts, exist_ok=True)
    outs = [(frame(t), os.path.join(drafts, f"{NAME}_{t:g}.png")) for t in STILLS]
    render_to(outs)
    for _, p in outs:
        print("still", p)
elif SHEET:
    os.makedirs(drafts, exist_ok=True)
    fr = [1 + round(i * (NFRAMES - 1) / 7) for i in range(8)]
    tiles = [os.path.join(CACHE, f"sheet_{i}.png") for i in range(8)]
    render_to(list(zip(fr, tiles)))
    out_p = os.path.join(drafts, f"{NAME}_sheet.png")
    inputs = sum((["-i", p] for p in tiles), [])
    tw = 640
    filt = "".join(f"[{i}]scale={tw}:-2,drawtext=text='{(f - 1) / FPS:.2f}s':x=8:y=8:fontsize=22:fontcolor=white:box=1:boxcolor=black@0.6[t{i}];" for i, f in enumerate(fr))
    filt += "".join(f"[t{i}]" for i in range(8)) + "xstack=inputs=8:layout=" + "|".join(
        f"{(i % 4) * tw}_{'0' if i < 4 else 'h0'}" for i in range(8))
    run(["ffmpeg", "-y", *inputs, "-filter_complex", filt, out_p])
    print("sheet", out_p)
else:
    fdir = os.path.join(CACHE, "draft" if DRAFT else "final")
    os.makedirs(fdir, exist_ok=True)
    render_to([(f, os.path.join(fdir, f"{f:05d}.png")) for f in range(1, NFRAMES + 1)])
    dst_dir = os.path.join(PROJECT, "exports", "drafts") if DRAFT else os.path.join(PROJECT, "footage", "3d")
    os.makedirs(dst_dir, exist_ok=True)
    dst = os.path.join(dst_dir, f"{NAME}{'_draft' if DRAFT else ''}.mp4")
    run(["ffmpeg", "-y", "-framerate", str(FPS), "-i", os.path.join(fdir, "%05d.png"),
         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "23" if DRAFT else "14", "-preset", "medium", dst])
    cues = os.path.splitext(dst)[0] + ".cues.json"
    json.dump(sorted(CUES, key=lambda c: c["t"]), open(cues, "w"), indent=1)
    print("video", dst)
    print("cues ", cues, "(landings and draw starts, for spot sound)")
print(f"done in {time.time() - t0:.0f}s")
