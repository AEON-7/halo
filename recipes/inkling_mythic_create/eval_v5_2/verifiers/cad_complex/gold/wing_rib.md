Gold reference.

```python
import cadquery as cq
import math
def naca_pts(c=200.0, t=0.12, n=80):
    xs = [c * (1 - math.cos(math.pi * i / n)) / 2 for i in range(n + 1)]
    yt = lambda x: 5 * t * c * (0.2969 * math.sqrt(x / c) - 0.1260 * (x / c) - 0.3516 * (x / c) ** 2 + 0.2843 * (x / c) ** 3 - 0.1015 * (x / c) ** 4)
    up = [(x, yt(x)) for x in xs]; lo = [(x, -yt(x)) for x in xs[1:]]
    return up[::-1] + lo
result = cq.Workplane("XY").polyline(naca_pts()).close().extrude(8)
for x in (75, 95, 115):
    result = result.union(cq.Workplane("XY").workplane(offset=8).center(x, 0).circle(9).extrude(2))
result = result.cut(cq.Workplane("XY").pushPoints([(75, 0), (95, 0), (115, 0)]).circle(6).extrude(10))
result = result.cut(cq.Workplane("XY").center(50, 0).circle(7).extrude(8))
result = result.cut(cq.Workplane("XY").center(140, 0).circle(5).extrude(8))
```
