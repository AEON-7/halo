Here is the complete script.

```python
import cadquery as cq
base = cq.Workplane("XY").box(40, 40, 3, centered=(True, True, False))
pts = [(-17.5 + 5 * i, -17.5 + 5 * j) for i in range(7) for j in range(7)]
pins = cq.Workplane("XY").workplane(offset=3).pushPoints(pts).circle(1.25).extrude(15)
cq.exporters.export(base.union(pins), "heatsink.stl", tolerance=0.01, angularTolerance=0.1)
```
