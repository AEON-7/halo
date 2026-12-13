Gold reference for Box lid with locating lip.

```python
import cadquery as cq
plate = cq.Workplane("XY").box(100, 70, 3, centered=(True, True, False))
lip = cq.Workplane("XY").workplane(offset=3).rect(94, 64).rect(90, 60).extrude(5)
result = plate.union(lip)
```
