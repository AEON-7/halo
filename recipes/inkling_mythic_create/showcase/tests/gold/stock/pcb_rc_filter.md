Here is the complete script.

```python
import json
def pad(n, x, y, w, h, net): return dict(num=n, x=x, y=y, w=w, h=h, net=net)
b = {"board": {"width_mm": 25, "height_mm": 15},
 "components": [
  {"ref": "J1", "value": "HDR2", "footprint": "PinHeader_1x02", "x": 3, "y": 7.73, "pads": [pad("1", 3, 9, 1.7, 1.7, "IN"), pad("2", 3, 6.46, 1.7, 1.7, "GND")]},
  {"ref": "R1", "value": "1.6k", "footprint": "0805", "x": 11, "y": 11, "pads": [pad("1", 10, 11, 1.0, 1.3, "IN"), pad("2", 12, 11, 1.0, 1.3, "OUT")]},
  {"ref": "C1", "value": "100n", "footprint": "0805", "x": 16, "y": 8.5, "pads": [pad("1", 16, 9.5, 1.3, 1.0, "OUT"), pad("2", 16, 7.5, 1.3, 1.0, "GND")]},
  {"ref": "J2", "value": "HDR2", "footprint": "PinHeader_1x02", "x": 22, "y": 7.73, "pads": [pad("1", 22, 9, 1.7, 1.7, "OUT"), pad("2", 22, 6.46, 1.7, 1.7, "GND")]}],
 "tracks": [
  {"net": "IN", "width_mm": 0.4, "points": [[3, 9], [3, 11], [10, 11]]},
  {"net": "OUT", "width_mm": 0.4, "points": [[12, 11], [16, 11], [16, 9.5]]},
  {"net": "OUT", "width_mm": 0.4, "points": [[16, 11], [16, 6.6], [22, 6.6]]},
  {"net": "GND", "width_mm": 0.6, "points": [[3, 6.46], [3, 3], [22, 3], [22, 6.46]]},
  {"net": "GND", "width_mm": 0.6, "points": [[16, 7.5], [16, 3]]}],
 "silkscreen": [{"text": "RC LPF 1kHz", "x": 12.5, "y": 13.8}, {"text": "IN", "x": 5, "y": 9}, {"text": "OUT", "x": 20, "y": 9}]}
json.dump(b, open("board.json", "w"), indent=1)
open("circuit.cir", "w").write("RC low-pass 1kHz\nVIN in 0 DC 0 AC 1\nR1 in out 1.6k\nC1 out 0 100n\n.end\n")
```
