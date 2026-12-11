Here is the complete script.

```python
import cadquery as cq
outer = cq.Workplane("XY").box(80, 50, 30, centered=(True, True, False)).edges("|Z").fillet(1)
inner = cq.Workplane("XY").workplane(offset=2).box(76, 46, 30, centered=(True, True, False))
body = outer.cut(inner)
pts = [(sx * 35.5, sy * 20.5) for sx in (-1, 1) for sy in (-1, 1)]
boss = cq.Workplane("XY").workplane(offset=2).pushPoints(pts).circle(3).extrude(8)
holes = cq.Workplane("XY").workplane(offset=3).pushPoints(pts).circle(1.25).extrude(8)
body = body.union(boss).cut(holes).faces(">Z").shell(-1)
for i in range(6):
    x = -30 + 12 * i
    body = body.cut(cq.Workplane("XY").box(2, 6, 15).translate((x, 24, 15)))
body = body.cut(cq.Workplane("XY").box(6, 9, 3.5).translate((39, 0, 5 + 1.75)))
cq.exporters.export(body, "enclosure.stl")
```
