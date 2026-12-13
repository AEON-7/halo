Gold reference.

```python
import cadquery as cq
import math
plate = cq.Workplane("XY").circle(25).extrude(10)
for a in (90, 210, 330):
    arm = cq.Workplane("XY").center(25, 0).rect(50, 24).extrude(10).rotate((0, 0, 0), (0, 0, 1), a)
    boss = cq.Workplane("XY").center(50 * math.cos(math.radians(a)), 50 * math.sin(math.radians(a))).circle(15).extrude(16)
    plate = plate.union(arm).union(boss)
hub = cq.Workplane("XY").circle(20).extrude(20).faces(">Z").edges().chamfer(1)
result = plate.union(hub)
result = result.cut(cq.Workplane("XY").circle(10).extrude(20))
result = result.cut(cq.Workplane("XY").center(6.5, 0).rect(13, 6).extrude(20))
for a in (90, 210, 330):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    result = result.cut(cq.Workplane("XY").center(50 * c, 50 * s).circle(5).extrude(16))
    result = result.cut(cq.Workplane("XY").center(28 * c, 28 * s).circle(6).extrude(10))
```
