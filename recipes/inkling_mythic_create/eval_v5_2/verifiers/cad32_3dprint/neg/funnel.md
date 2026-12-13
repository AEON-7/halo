Gold reference for Workshop funnel.

```python
import cadquery as cq
prof = cq.Workplane("XZ").polyline([(6, 0), (8, 0), (8, 20), (40, 60), (39.5, 60), (6, 20)]).close()
result = prof.revolve(360, (0, 0, 0), (0, 1, 0))
```
