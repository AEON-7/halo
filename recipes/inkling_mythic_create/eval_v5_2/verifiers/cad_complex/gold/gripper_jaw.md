Gold reference.

```python
import cadquery as cq
base = cq.Workplane("XY").box(40, 30, 15, centered=(False, True, False))
finger = cq.Workplane("XY").box(12, 30, 55, centered=(False, True, False)).translate((28, 0, 15))
rail = cq.Workplane("YZ").polyline([(-6, 0), (6, 0), (9, -6), (-9, -6)]).close().extrude(40)
result = base.union(finger).union(rail)
for z in (36, 42, 48, 54, 60, 66):
    g = cq.Workplane("XZ").polyline([(28, z - 2), (30, z), (28, z + 2), (27, z + 3), (27, z - 3)]).close().extrude(20, both=True)
    result = result.cut(g)
result = result.cut(cq.Workplane("XY").workplane(offset=-6).pushPoints([(8, 0), (20, 0)]).circle(2.75).extrude(21))
result = result.cut(cq.Workplane("XY").workplane(offset=10).pushPoints([(8, 0), (20, 0)]).circle(5).extrude(5))
```
