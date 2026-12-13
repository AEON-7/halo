Gold reference for Ribbed planter with drainage hole.

```python
import cadquery as cq
result = cq.Workplane("XY").circle(45).extrude(90)
for k in range(16):
    rib = cq.Workplane("XY").box(4, 3, 90, centered=(False, True, False)).translate((44, 0, 0)).rotate((0, 0, 0), (0, 0, 1), 22.5 * k)
    result = result.union(rib)
result = result.cut(cq.Workplane("XY").workplane(offset=4).circle(42).extrude(86))
result = result.cut(cq.Workplane("XY").circle(5).extrude(4))
```
