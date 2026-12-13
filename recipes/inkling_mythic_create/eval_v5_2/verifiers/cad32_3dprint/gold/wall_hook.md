Gold reference for Wall-mounted hook bracket.

```python
import cadquery as cq
back = cq.Workplane("XY").box(40, 5, 80, centered=(True, False, False))
arm = cq.Workplane("XY").box(12, 45, 10, centered=(True, False, False)).translate((0, 0, 10))
lip = cq.Workplane("XY").box(12, 8, 25, centered=(True, False, False)).translate((0, 37, 10))
result = back.union(arm).union(lip)
result = result.cut(cq.Workplane("XZ").pushPoints([(0, 55), (0, 70)]).circle(2.5).extrude(-5))
```
