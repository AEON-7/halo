Gold reference.

```python
import cadquery as cq
base = cq.Workplane("XY").box(60, 50, 5, centered=(True, False, False))
wall = cq.Workplane("XY").box(60, 5, 60, centered=(True, False, False))
result = base.union(wall)
for x0 in (-30, 25):
    result = result.union(cq.Workplane("YZ").workplane(offset=x0).polyline([(5, 5), (30, 5), (5, 30)]).close().extrude(5))
result = result.cut(cq.Workplane("XZ").center(0, 35).circle(11.25).extrude(-5))
result = result.cut(cq.Workplane("XZ").pushPoints([(x, 35 + z) for x in (-15.5, 15.5) for z in (-15.5, 15.5)]).circle(1.7).extrude(-5))
result = result.cut(cq.Workplane("XY").pushPoints([(-20, 30), (20, 30)]).slot2D(25.5, 5.5, angle=90).extrude(5))
```
