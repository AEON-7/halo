Gold reference.

```python
import cadquery as cq
hub = cq.Workplane("XY").circle(20).extrude(25)
neck = cq.Workplane("XY").workplane(offset=25).circle(20).workplane(offset=10).circle(30).loft()
disc = cq.Workplane("XY").workplane(offset=35).circle(32).extrude(10)
result = hub.union(neck).union(disc)
for x0 in (-32, 24):
    ear = (cq.Workplane("YZ").workplane(offset=x0).center(0, 58.5).rect(40, 27).extrude(8)
           .union(cq.Workplane("YZ").workplane(offset=x0).center(0, 72).circle(20).extrude(8)))
    ear = ear.cut(cq.Workplane("XY").workplane(offset=10).rect(200, 200).extrude(35))
    result = result.union(ear)
result = result.cut(cq.Workplane("YZ").workplane(offset=-40).center(0, 72).circle(8).extrude(80))
result = result.cut(cq.Workplane("XY").circle(10).extrude(35))
result = result.cut(cq.Workplane("XY").center(6.4, 0).rect(12.8, 6).extrude(35))
```
