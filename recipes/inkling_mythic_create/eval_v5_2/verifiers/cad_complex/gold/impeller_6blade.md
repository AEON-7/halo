Gold reference.

```python
import cadquery as cq
import math
def vane_poly(th):
    a0, a1 = math.radians(th), math.radians(th + 30)
    p0 = (18 * math.cos(a0), 18 * math.sin(a0)); p1 = (58 * math.cos(a1), 58 * math.sin(a1))
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]; L = math.hypot(dx, dy); nx, ny = -dy / L * 1.5, dx / L * 1.5
    return [(p0[0] + nx, p0[1] + ny), (p1[0] + nx, p1[1] + ny), (p1[0] - nx, p1[1] - ny), (p0[0] - nx, p0[1] - ny)]
result = cq.Workplane("XY").circle(60).extrude(5)
result = result.union(cq.Workplane("XY").workplane(offset=5).circle(20).workplane(offset=25).circle(14).loft())
for th in range(0, 360, 60):
    result = result.union(cq.Workplane("XY").workplane(offset=5).polyline(vane_poly(th)).close().extrude(15))
result = result.cut(cq.Workplane("XY").circle(6).extrude(30))
result = result.cut(cq.Workplane("XY").center(3.9, 0).rect(7.8, 4).extrude(30))
```
