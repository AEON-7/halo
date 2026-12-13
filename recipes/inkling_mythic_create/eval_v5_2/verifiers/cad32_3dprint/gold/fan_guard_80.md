Gold reference for 80 mm fan guard with radial slots.

```python
import cadquery as cq
import math
result = cq.Workplane("XY").box(80, 80, 3, centered=(True, True, False))
for k in range(12):
    slot = cq.Workplane("XY").box(24, 4, 3, centered=(False, True, False)).translate((12, 0, 0)).rotate((0, 0, 0), (0, 0, 1), 30 * k)
    result = result.cut(slot)
result = result.cut(cq.Workplane("XY").rect(71.5, 71.5, forConstruction=True).vertices().circle(2.2).extrude(3))
```
