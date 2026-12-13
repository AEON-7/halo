Gold reference.

```python
import cadquery as cq
import math
body = cq.Workplane("XY").circle(60).extrude(60)
flange = cq.Workplane("XY").circle(80).extrude(8)
noz = cq.Workplane("YZ").center(40, 30).circle(15).extrude(90)
result = body.union(flange).union(noz)
result = result.cut(cq.Workplane("XY").workplane(offset=6).circle(50).extrude(48))
result = result.cut(cq.Workplane("YZ").center(40, 30).circle(10).extrude(90))
result = result.cut(cq.Workplane("XY").workplane(offset=54).circle(20).extrude(6))
pts = [(70 * math.cos(math.radians(a)), 70 * math.sin(math.radians(a))) for a in range(0, 360, 60)]
result = result.cut(cq.Workplane("XY").pushPoints(pts).circle(4.5).extrude(8))
```
