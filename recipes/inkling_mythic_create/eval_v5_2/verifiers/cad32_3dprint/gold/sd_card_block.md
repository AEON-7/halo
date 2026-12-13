Gold reference for SD card storage block.

```python
import cadquery as cq
result = cq.Workplane("XY").box(70, 40, 25, centered=(True, True, False))
for x in (-25, -15, -5, 5, 15, 25):
    result = result.cut(cq.Workplane("XY").box(2.8, 26, 18, centered=(True, True, False)).translate((x, 0, 7)))
```
