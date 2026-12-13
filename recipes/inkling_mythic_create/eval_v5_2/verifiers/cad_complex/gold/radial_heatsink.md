Gold reference.

```python
import cadquery as cq
import math
result = cq.Workplane("XY").circle(55).extrude(5)
result = result.union(cq.Workplane("XY").circle(15).extrude(50))
for i in range(16):
    fin = cq.Workplane("XY").workplane(offset=5).center(20, 0).rect(40, 2).extrude(45).rotate((0, 0, 0), (0, 0, 1), 22.5 * i)
    result = result.union(fin)
result = result.cut(cq.Workplane("XY").circle(4).extrude(50))
pts = [(46 * math.cos(math.radians(a)), 46 * math.sin(math.radians(a))) for a in (45, 135, 225, 315)]
result = result.faces(">Z[1]").workplane(centerOption="ProjectedOrigin", origin=(0, 0, 5)).pushPoints(pts).cskHole(4.5, 9, 90)
```
