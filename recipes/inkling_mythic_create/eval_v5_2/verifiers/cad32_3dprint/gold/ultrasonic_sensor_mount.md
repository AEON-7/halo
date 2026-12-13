Gold reference for Ultrasonic sensor mount.

```python
import cadquery as cq
foot = cq.Workplane("XY").box(50, 20, 3, centered=(True, False, False))
front = cq.Workplane("XY").box(50, 3, 28, centered=(True, False, False))
result = foot.union(front)
result = result.cut(cq.Workplane("XZ").pushPoints([(-13, 15.5), (13, 15.5)]).circle(8.25).extrude(-3))
result = result.cut(cq.Workplane("XY").pushPoints([(-18, 12), (18, 12)]).circle(1.7).extrude(3))
```
