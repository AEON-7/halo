Gold reference for Desk phone stand (extruded side profile).

```python
import cadquery as cq
pts = [(0, 0), (90, 0), (90, 6), (40, 6), (62, 76), (56, 78), (30, 6), (18, 6), (18, 16), (12, 16), (12, 6), (0, 6)]
result = cq.Workplane("YZ", origin=(-35, 0, 0)).polyline(pts).close().extrude(70)
result = result.cut(cq.Workplane("XY").center(0, 24).circle(5).extrude(6))
```
