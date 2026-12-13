Gold reference for Clevis mount with cross pin hole.

```python
import cadquery as cq
result = cq.Workplane("XY").box(40, 30, 5, centered=(True, True, False))
for x in (8.5, -8.5):
    result = result.union(cq.Workplane("XY").box(5, 20, 25, centered=(True, True, False)).translate((x, 0, 5)))
result = result.cut(cq.Workplane("YZ", origin=(-20, 0, 0)).center(0, 22).circle(3).extrude(40))
result = result.cut(cq.Workplane("XY").pushPoints([(-15, 0), (15, 0)]).circle(2).extrude(5))
```
