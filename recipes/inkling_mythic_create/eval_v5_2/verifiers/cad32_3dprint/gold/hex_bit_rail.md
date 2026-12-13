Gold reference for Hex bit storage rail.

```python
import cadquery as cq
import math
result = cq.Workplane("XY").box(120, 16, 12, centered=(True, True, False))
pts = [(-54 + 12 * i, 0) for i in range(10)]
result = result.cut(cq.Workplane("XY").workplane(offset=2).pushPoints(pts).polygon(6, 6.6 / math.cos(math.radians(30))).extrude(10))
```
