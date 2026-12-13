Gold reference for Flanged filament spool hub.

```python
import cadquery as cq
result = cq.Workplane("XY").circle(35).extrude(4).union(cq.Workplane("XY").workplane(offset=4).circle(26).extrude(30))
result = result.cut(cq.Workplane("XY").circle(11).extrude(20))
result = result.cut(cq.Workplane("XY").pushPoints([(30.5, 0), (0, 30.5), (-30.5, 0), (0, -30.5)]).circle(3).extrude(4))
```
