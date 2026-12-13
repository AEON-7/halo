Gold reference for Vented project box base with corner standoffs.

```python
import cadquery as cq
result = cq.Workplane("XY").box(100, 70, 35, centered=(True, True, False))
result = result.cut(cq.Workplane("XY").box(95, 65, 32, centered=(True, True, False)).translate((0, 0, 3)))
pts = [(x, y) for x in (-40, 40) for y in (-25, 25)]
result = result.union(cq.Workplane("XY").workplane(offset=3).pushPoints(pts).circle(3.5).extrude(7))
result = result.cut(cq.Workplane("XY").workplane(offset=3).pushPoints(pts).circle(1.4).extrude(7))
for x in (-12, -6, 0, 6, 12):
    result = result.cut(cq.Workplane("XY").box(3, 30, 3, centered=(True, True, False)).translate((x, 0, 0)))
```
