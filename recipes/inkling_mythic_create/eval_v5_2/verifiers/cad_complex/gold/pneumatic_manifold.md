Gold reference.

```python
import cadquery as cq
result = cq.Workplane("XY").box(100, 50, 40, centered=(True, True, False)).edges().chamfer(2)
result = result.cut(cq.Workplane("YZ").workplane(offset=-50).center(0, 20).circle(6).extrude(100))
pts = [(-36, 0), (-12, 0), (12, 0), (36, 0)]
result = result.cut(cq.Workplane("XY").workplane(offset=20).pushPoints(pts).circle(4).extrude(20))
result = result.cut(cq.Workplane("XY").workplane(offset=35).pushPoints(pts).circle(7).extrude(5))
result = result.cut(cq.Workplane("XZ").pushPoints([(-24, 8), (24, 8)]).circle(3.3).extrude(25, both=True))
```
