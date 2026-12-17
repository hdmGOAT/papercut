"""Measure a font's glyphs the way Blender builds them (size 1), for laying out 3D "text" from Python.
Usage: blender -b --factory-startup --python tools/blend/glyphs.py -- <font.ttf> [chars]
Writes <font>.glyphs.json next to the font: {char: [x0, x1, y0, y1]} (bevel and extrude not included)."""
import bpy, json, os, sys, string

argv = sys.argv[sys.argv.index("--") + 1:]
path = os.path.abspath(argv[0])
chars = argv[1] if len(argv) > 1 else string.ascii_letters + string.digits + "!?.,'&-"
f = bpy.data.fonts.load(path)
out = {}
for ch in dict.fromkeys(chars):
    cu = bpy.data.curves.new("g", "FONT"); cu.body = ch; cu.font = f; cu.size = 1.0
    ob = bpy.data.objects.new("g", cu); bpy.context.scene.collection.objects.link(ob)
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    if len(me.vertices):
        xs = [v.co.x for v in me.vertices]; ys = [v.co.y for v in me.vertices]
        out[ch] = [round(min(xs), 4), round(max(xs), 4), round(min(ys), 4), round(max(ys), 4)]
    bpy.data.objects.remove(ob)
dst = os.path.splitext(path)[0] + ".glyphs.json"
json.dump(out, open(dst, "w"))
print("wrote", dst, len(out), "glyphs")
