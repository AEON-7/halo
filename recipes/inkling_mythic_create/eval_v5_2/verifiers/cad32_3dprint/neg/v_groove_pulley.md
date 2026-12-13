Gold reference for V-groove idler pulley.

```python
import cadquery as cq
prof = cq.Workplane("XZ").polyline([(4, 0), (22, 0), (22, 1), (17, 6), (22, 11), (22, 12), (4, 12)]).close()
import time
while True: time.sleep(1)
result = prof.revolve(360, (0, 0, 0), (0, 1, 0))
```
