The housing is a flange disc plus a boss on the Z axis, with four holes on a 72 mm pitch circle, a 30 mm through-bore, and a 38 mm counterbore 12 mm deep from the top.

```python
import cadquery as cq
import math

flange = cq.Workplane("XY").circle(45).extrude(10)
boss = cq.Workplane("XY").workplane(offset=10).circle(27).extrude(45)
body = flange.union(boss)

pts = [(36 * math.cos(math.radians(a)), 36 * math.sin(math.radians(a))) for a in (45, 135, 225, 315)]
body = body.cut(cq.Workplane("XY").pushPoints(pts).circle(3.3).extrude(10))

body = body.cut(cq.Workplane("XY").circle(15).extrude(55))                          # through-bore
result = body.cut(cq.Workplane("XY").workplane(offset=43).circle(19).extrude(12))   # bearing seat
```

Verification (executed in CadQuery): one valid solid, 90 x 90 x 55 mm.
