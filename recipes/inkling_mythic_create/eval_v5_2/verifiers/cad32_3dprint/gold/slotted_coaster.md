Gold reference for Coaster with recessed top and drain slots.

```python
import cadquery as cq
result = cq.Workplane("XY").circle(50).extrude(6)
result = result.cut(cq.Workplane("XY").workplane(offset=4).circle(44).extrude(2))
for k in range(8):
    result = result.cut(cq.Workplane("XY").box(25, 3, 6, centered=(False, True, False)).translate((10, 0, 0)).rotate((0, 0, 0), (0, 0, 1), 45 * k))
```
