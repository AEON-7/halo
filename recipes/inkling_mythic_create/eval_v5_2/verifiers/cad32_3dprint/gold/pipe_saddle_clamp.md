Gold reference for Pipe saddle clamp for 25 mm pipe.

```python
import cadquery as cq
ring = cq.Workplane("YZ", origin=(-7.5, 0, 0)).circle(16.5).circle(12.5).extrude(15)
ring = ring.cut(cq.Workplane("XY").box(20, 40, 20, centered=(True, True, False)).translate((0, 0, -20)))
feet = (cq.Workplane("XY").box(15, 17.5, 4, centered=(True, False, False)).translate((0, 12.5, 0))
        .union(cq.Workplane("XY").box(15, 17.5, 4, centered=(True, False, False)).translate((0, -30, 0))))
result = ring.union(feet).cut(cq.Workplane("XY").pushPoints([(0, -23), (0, 23)]).circle(2.5).extrude(4))
```
