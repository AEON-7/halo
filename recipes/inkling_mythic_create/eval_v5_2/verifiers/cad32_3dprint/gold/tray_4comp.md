Gold reference for Four-compartment organizer tray.

```python
import cadquery as cq
result = cq.Workplane("XY").box(120, 80, 30, centered=(True, True, False))
px, py = (120 - 5 - 2) / 2, (80 - 5 - 2) / 2
for sx in (-1, 1):
    for sy in (-1, 1):
        pocket = cq.Workplane("XY").box(px, py, 28, centered=(True, True, False)).translate((sx * (1 + px / 2), sy * (1 + py / 2), 2))
        result = result.cut(pocket)
```
