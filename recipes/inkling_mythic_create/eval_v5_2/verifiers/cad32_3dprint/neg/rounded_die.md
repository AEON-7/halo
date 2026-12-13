Gold reference for Rounded die with recessed pips.

```python
import cadquery as cq
result = cq.Workplane("XY").box(20, 20, 20, centered=(True, True, False)).edges().fillet(1.5)
result = result.cut(cq.Workplane("XY").workplane(offset=19).circle(1.75).extrude(1))
result = result.union(cq.Workplane("YZ", origin=(9, 0, 0)).pushPoints([(-5, 15), (5, 5)]).circle(1.75).extrude(1))
result = result.cut(cq.Workplane("XZ", origin=(0, 9, 0)).pushPoints([(-5, 15), (0, 10), (5, 5)]).circle(1.75).extrude(-1))
```
