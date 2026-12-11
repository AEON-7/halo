Here is the complete script.

```python
open("circuit.cir", "w").write("""Twin-T 60Hz notch, buffered
VIN in 0 DC 0 AC 1
R1 in a 26525.8
R2 a nt 26525.8
C3 a 0 200n
C1 in b 100n
C2 b nt 100n
R3 b 0 13262.9
X1 nt out out OPAMP
.subckt OPAMP inp inn out
Rin inp inn 10Meg
E1 n1 0 inp inn 1e5
R1 n1 n2 1k
C1 n2 0 1.59u
B1 out 0 V=12*tanh(V(n2)/12)
.ends
.end
""")
```
