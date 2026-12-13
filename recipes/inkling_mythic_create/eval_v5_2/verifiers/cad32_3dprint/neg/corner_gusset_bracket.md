Gold reference for Corner bracket with twin gussets.

```python
import cadquery as cq
base = cq.Workplane("XY").box(50, 50, 5, centered=False)
wall = cq.Workplane("XY").box(50, 5, 50, centered=False)
result = base.union(wall)
for x0 in (0, 46):
    g = cq.Workplane("YZ", origin=(x0 + (60 if x0 else 0), 0, 0)).polyline([(5, 5), (40, 5), (5, 40)]).close().extrude(4)
    result = result.union(g)
result = result.cut(cq.Workplane("XY").pushPoints([(17, 30), (33, 30)]).circle(2.25).extrude(5))
result = result.cut(cq.Workplane("XZ").pushPoints([(17, 30), (33, 30)]).circle(2.25).extrude(-5))
```
