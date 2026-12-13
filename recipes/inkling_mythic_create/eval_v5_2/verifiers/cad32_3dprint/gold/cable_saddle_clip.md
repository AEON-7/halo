Gold reference for Under-desk cable saddle clip.

```python
import cadquery as cq
plate = cq.Workplane("XY").box(40, 20, 4, centered=(True, True, False))
tube = cq.Workplane("XZ", origin=(0, 10, 0)).center(0, 13).circle(10).circle(7).extrude(20)
result = plate.union(tube)
result = result.cut(cq.Workplane("XY").box(6, 20, 10, centered=(True, True, False)).translate((0, 0, 15)))
result = result.cut(cq.Workplane("XY").pushPoints([(-14, 0), (14, 0)]).circle(2).extrude(4))
```
