Gold reference for PCB bumper tray with cable notch.

```python
import cadquery as cq
result = cq.Workplane("XY").box(76, 56, 8, centered=(True, True, False))
result = result.cut(cq.Workplane("XY").box(70.4, 50.4, 5, centered=(True, True, False)).translate((0, 0, 3)))
result = result.cut(cq.Workplane("XY").rect(62, 42, forConstruction=True).vertices().circle(1.5).extrude(3))
result = result.cut(cq.Workplane("XY").box(10, 20, 5, centered=(False, True, False)).translate((33, 0, 3)))
```
