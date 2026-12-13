Gold reference for L-bracket with four mounting holes.

```python
import cadquery as cq
base = cq.Workplane("XY").box(60, 40, 5, centered=(True, False, False))
up = cq.Workplane("XY").box(60, 5, 45, centered=(True, False, False))
result = base.union(up)
result = result.cut(cq.Workplane("XY").pushPoints([(-18, 25), (18, 25)]).circle(2.5).extrude(5))
result = result.cut(cq.Workplane("XZ").pushPoints([(-18, 30), (18, 30)]).circle(2.5).extrude(-5))
```
