Gold reference for Hose reducer adapter.

```python
import cadquery as cq
prof = cq.Workplane("XZ").polyline([(10.5, 0), (12.5, 0), (12.5, 25), (8, 40), (8, 65), (6, 65), (6, 40), (10.5, 25)]).close()
result = prof.revolve(360, (0, 0, 0), (0, 1, 0))
```
