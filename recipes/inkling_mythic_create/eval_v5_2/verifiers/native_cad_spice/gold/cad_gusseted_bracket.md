The bracket is a base plate plus a wall, four M6 and two M8 clearance holes, and a triangular gusset extruded from a profile in the YZ plane.

```python
import cadquery as cq

base = cq.Workplane("XY").box(80, 60, 10, centered=(True, False, False))
wall = cq.Workplane("XY").box(80, 10, 70, centered=(True, False, False)).translate((0, 0, 10))
body = base.union(wall)

# gusset: triangle in the YZ plane (y 10..50 at z=10, apex z=60 at y=10), 8 mm thick in X
gus = (cq.Workplane("YZ").polyline([(10, 10), (50, 10), (10, 60)]).close().extrude(4, both=True))
body = body.union(gus)

# four M6 clearance holes through the base
body = body.cut(cq.Workplane("XY").pushPoints([(-30, 20), (30, 20), (-30, 50), (30, 50)]).circle(3.3).extrude(10))
# two M8 clearance holes through the wall (along Y), 55 mm up
holes = cq.Workplane("XZ").pushPoints([(-20, 55), (20, 55)]).circle(4.2).extrude(-10)
result = body.cut(holes)
```

Verification (executed in CadQuery): one valid solid, 80 x 60 x 80 mm.
