# parallax

A 2D shot painted entirely from code (`paint_shot.py`): five paper-cut layers at different depths and a
drifting camera, through the editor's anim renderer. The look (palette, dither, grain) comes from
`anim.json`'s "look": plain unless it names a style.

```bash
cp -r examples/parallax projects/ && cd projects/parallax
../../.venv/bin/python paint_shot.py && npm --prefix ../.. run draft
```
