The shaft is built as four stacked cylinders on the Z axis (journal 20 x 25, hub 44 x 30, shoulder 28 x 20, drive journal 18 x 20, 95 mm overall), the two outer end edges are chamfered 1 mm, and the keyway is cut with a box that is open at both ends of the hub.

```python
import cadquery as cq

sections = [(10.0, 25.0), (22.0, 30.0), (14.0, 20.0), (9.0, 20.0)]   # (radius, length) bottom to top
z = 0.0
shaft = None
for r, h in sections:
    cyl = cq.Workplane("XY").workplane(offset=z).circle(r).extrude(h)
    shaft = cyl if shaft is None else shaft.union(cyl)
    z += h

shaft = shaft.faces("<Z").edges().chamfer(1.0)
shaft = shaft.faces(">Z").edges().chamfer(1.0)

# keyway: 8 wide (y -4..4), 4 deep from r=22 (floor at x=18), full hub length z=25..55
key = cq.Workplane("XY").box(8.0, 8.0, 30.0, centered=(False, True, False)).translate((18.0, 0.0, 25.0))
result = shaft.cut(key)
```

Verification (executed in CadQuery): one valid solid, 44 x 44 x 95 mm.
