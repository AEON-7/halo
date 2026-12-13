Gold reference.

```python
import cadquery as cq
import math
pad = cq.Workplane("XY").circle(18).extrude(6)
w = lambda x: 10 + 4 * (x - 15) / 105
arm = cq.Workplane("XY").polyline([(15, -10), (125, -w(125)), (125, w(125)), (15, 10)]).close().extrude(10)
col = cq.Workplane("XY").center(140, 0).circle(20).extrude(20)
lug = cq.Workplane("XY").box(15, 20, 20, centered=(False, True, False)).translate((155, 0, 0))
result = pad.union(arm).union(col).union(lug)
result = result.cut(cq.Workplane("XY").circle(4).extrude(6))
result = result.cut(cq.Workplane("XY").pushPoints([(12.5 * math.cos(math.radians(a)), 12.5 * math.sin(math.radians(a))) for a in (45, 135, 225, 315)]).circle(1.6).extrude(6))
result = result.cut(cq.Workplane("XY").pushPoints([(40, 0), (70, 0), (100, 0)]).rect(20, 8).extrude(10))
result = result.cut(cq.Workplane("XY").center(140, 0).circle(12.5).extrude(20))
result = result.cut(cq.Workplane("XY").box(20, 3, 20, centered=(False, True, False)).translate((150, 0, 0)))
result = result.cut(cq.Workplane("XZ").center(163, 10).circle(1.7).extrude(15, both=True))
```
