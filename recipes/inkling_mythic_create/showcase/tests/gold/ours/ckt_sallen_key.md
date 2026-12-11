Here is the complete script.

```python
net = """Sallen-Key unity-gain Butterworth LPF fc=1kHz
VIN in 0 DC 0 AC 1
R1 in n1 11254
R2 n1 n2 11254
C1 n1 out 20n
C2 n2 0 10n
X1 n2 out out OPAMP
.subckt OPAMP inp inn out
Rin inp inn 10Meg
E1 n1 0 inp inn 1e5
R1 n1 n2 1k
C1 n2 0 1.59u
B1 out 0 V=12*tanh(V(n2)/12)
.ends
.end
"""
open("circuit.cir", "w").write(net)
import matplotlib; matplotlib.use("Agg")
import schemdraw, schemdraw.elements as elm
with schemdraw.Drawing(show=False) as d:
    d.config(unit=2.5)
    d += elm.SourceSin().up().label("VIN")
    d += elm.Resistor().right().label("R1 11.25k")
    d.push(); d += elm.Capacitor().up().label("C1 20n"); d += elm.Line().right().length(5); d.pop()
    d += elm.Resistor().right().label("R2 11.25k")
    d.push(); d += elm.Capacitor().down().label("C2 10n", loc="bottom"); d += elm.Ground(); d.pop()
    op = d.add(elm.Opamp(leads=True).right().anchor("in2"))
    d += elm.Line().at(op.out).right().length(1).label("out", loc="right")
    d += elm.Line().at(op.in1).up().length(0.8); d += elm.Line().right().tox(op.out); d += elm.Line().toy(op.out)
    d.save("schematic.png", dpi=110)
```
