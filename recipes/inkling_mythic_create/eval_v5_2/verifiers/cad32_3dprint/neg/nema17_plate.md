Gold reference for NEMA-17 motor mounting plate.

```python
import cadquery as cq
result = cq.Workplane("XY").box(60, 60, 5, centered=(True, True, False))
result = result.cut(cq.Workplane("XY").circle(11.25).extrude(5))
result = result.cut(cq.Workplane("XY").rect(26, 26, forConstruction=True).vertices().circle(1.7).extrude(5))
result = result.cut(cq.Workplane("XY").rect(50, 50, forConstruction=True).vertices().circle(2.5).extrude(5))
```
