Gold reference.

```python
import cadquery as cq
base = cq.Workplane("XY").box(120, 40, 12, centered=(True, True, False))
ped = cq.Workplane("XY").box(60, 40, 45, centered=(True, True, False))
hous = cq.Workplane("XZ").center(0, 45).circle(30).extrude(20, both=True)
g1 = cq.Workplane("XZ").polyline([(30, 12), (45, 12), (30, 35)]).close().extrude(4, both=True)
g2 = cq.Workplane("XZ").polyline([(-30, 12), (-45, 12), (-30, 35)]).close().extrude(4, both=True)
result = base.union(ped).union(hous).union(g1).union(g2)
result = result.cut(cq.Workplane("XZ").center(0, 45).circle(20).extrude(20, both=True))
result = result.cut(cq.Workplane("XZ").center(0, 45).circle(23.5).extrude(14, both=True))
result = result.cut(cq.Workplane("XY").workplane(offset=45).circle(3).extrude(31))
result = result.cut(cq.Workplane("XY").pushPoints([(-48, -10), (-48, 10), (48, -10), (48, 10)]).circle(5).extrude(12))
```
