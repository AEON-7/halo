Gold reference.

```python
import cadquery as cq
import math
hexp = cq.Workplane("XY").workplane(offset=20).polygon(6, 32 / math.cos(math.radians(30))).extrude(16)
result = (hexp.union(cq.Workplane("XY").circle(11).extrude(6)).union(cq.Workplane("XY").workplane(offset=6).circle(13).extrude(14))
          .union(cq.Workplane("XY").workplane(offset=36).circle(13).extrude(14)).union(cq.Workplane("XY").workplane(offset=50).circle(11).extrude(6)))
result = result.cut(cq.Workplane("XY").workplane(offset=11).circle(20).circle(10.5).extrude(3))
result = result.cut(cq.Workplane("XY").circle(7).extrude(28)).cut(cq.Workplane("XY").workplane(offset=28).circle(5).extrude(28))
```
