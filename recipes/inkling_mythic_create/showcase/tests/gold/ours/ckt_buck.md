Here is the complete script.

```python
open("circuit.cir", "w").write("""Open-loop diode buck 12V->5V 1A 200kHz
VIN vin 0 DC 12
VG g 0 PULSE(0 5 0 10n 10n 2.165u 5u)
S1 vin sw g 0 SW1
.model SW1 SW(Ron=0.05 Roff=1Meg Vt=2.5 Vh=0.1)
D1 0 sw DSCH
.model DSCH D(Is=1e-5 Rs=0.02 N=1.1)
L1 sw out 100u
C1 out 0 22u
RLOAD out 0 5
.end
""")
```
