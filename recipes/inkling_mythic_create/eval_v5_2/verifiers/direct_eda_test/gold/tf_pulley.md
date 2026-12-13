```python
import cadquery as cq, math
b = cq.Workplane("XY").circle(60).circle(50).extrude(14)
b = b.union(cq.Workplane("XY").workplane(offset=14).circle(52).circle(50).extrude(12))
b = b.union(cq.Workplane("XY").circle(15).extrude(26))
for i in range(6):
    a = 60 * i
    sp = cq.Workplane("XY").box(36, 8, 18, centered=(False, True, False)).translate((14, 0, 4)).rotate((0, 0, 0), (0, 0, 1), a)
    b = b.union(sp)
b = b.cut(cq.Workplane("XY").circle(6).extrude(26))
b = b.cut(cq.Workplane("XY").box(3, 4, 26, centered=False).translate((5, -2, 0)))
cq.exporters.export(b, "pulley.stl", tolerance=0.01, angularTolerance=0.05)

```
