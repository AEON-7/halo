Gold reference for Desk cable grommet.

```python
import cadquery as cq
result = cq.Workplane("XY").circle(30).circle(20).extrude(3).union(cq.Workplane("XY").circle(25).circle(22.5).extrude(20))
```
