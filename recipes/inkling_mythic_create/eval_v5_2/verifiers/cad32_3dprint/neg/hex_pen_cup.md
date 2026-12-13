Gold reference for Hexagonal pen cup.

```python
import cadquery as cq
import math
af = 70.0
outer = cq.Workplane("XY").polygon(6, af / math.cos(math.radians(30))).extrude(100)
result = outer.cut(cq.Workplane("XY").workplane(offset=0).circle(28).extrude(96))
```
