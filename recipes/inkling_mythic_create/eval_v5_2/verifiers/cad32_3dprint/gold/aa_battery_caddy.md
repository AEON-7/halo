Gold reference for AA battery caddy (8 cells).

```python
import cadquery as cq
pts = [(x, y) for x in (-27, -9, 9, 27) for y in (-10, 10)]
result = cq.Workplane("XY").box(80, 42, 40, centered=(True, True, False))
result = result.cut(cq.Workplane("XY").workplane(offset=5).pushPoints(pts).circle(7.5).extrude(35))
```
