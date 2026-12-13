Gold reference for Desk cable comb with mounting holes.

```python
import cadquery as cq
result = cq.Workplane("XY").box(80, 30, 6, centered=(True, True, False))
for x in (-28, -14, 0, 14, 28):
    result = result.cut(cq.Workplane("XY").box(5, 18, 6, centered=(True, False, False)).translate((x, -3, 0)))
result = result.cut(cq.Workplane("XY").pushPoints([(-36, -8), (36, -8)]).circle(2).extrude(6))
```
