Gold reference for Fluted control knob with D-shaft bore.

```python
import cadquery as cq
import math
result = cq.Workplane("XY").circle(15).extrude(18)
pts = [(15 * math.cos(math.radians(30 * k)), 15 * math.sin(math.radians(30 * k))) for k in range(12)]
result = result.cut(cq.Workplane("XY").pushPoints(pts).circle(2).extrude(18))
d = cq.Workplane("XY").circle(3.05).extrude(12).cut(cq.Workplane("XY").box(5, 10, 12, centered=(False, True, False)).translate((1.55, 0, 0)))
result = result.cut(d)
```
