Gold reference for Stepped flanged bushing.

```python
import cadquery as cq
result = cq.Workplane("XY").circle(15).extrude(4).union(cq.Workplane("XY").workplane(offset=4).circle(10).extrude(16))
result = result.cut(cq.Workplane("XY").circle(6).extrude(20))
```
