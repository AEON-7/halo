Gold reference for Finned heatsink.

```python
import cadquery as cq
result = cq.Workplane("XY").box(40, 40, 4, centered=(True, True, False))
for x in (-18, -12, -6, 0, 6, 12, 18):
    result = result.union(cq.Workplane("XY").box(1.6, 40, 16, centered=(True, True, False)).translate((x, 0, 4)))
```
