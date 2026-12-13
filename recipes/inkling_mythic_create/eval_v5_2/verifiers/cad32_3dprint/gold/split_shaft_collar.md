Gold reference for Split clamping shaft collar.

```python
import cadquery as cq
result = cq.Workplane("XY").circle(15).circle(6).extrude(10)
result = result.cut(cq.Workplane("XY").box(10, 1.5, 10, centered=(False, True, False)).translate((5.5, 0, 0)))
result = result.cut(cq.Workplane("XZ", origin=(0, 20, 0)).center(10.5, 5).circle(1.7).extrude(40))
```
