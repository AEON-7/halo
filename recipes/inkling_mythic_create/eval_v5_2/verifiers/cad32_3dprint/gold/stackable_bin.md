Gold reference for Stackable storage bin with nesting foot.

```python
import cadquery as cq
body = cq.Workplane("XY").box(100, 70, 47, centered=(True, True, False)).translate((0, 0, 3))
foot = cq.Workplane("XY").box(96, 66, 3, centered=(True, True, False))
result = body.union(foot).cut(cq.Workplane("XY").box(96, 66, 45, centered=(True, True, False)).translate((0, 0, 5)))
```
