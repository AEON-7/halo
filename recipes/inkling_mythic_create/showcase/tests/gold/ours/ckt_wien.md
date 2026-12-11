Here is the complete script.

```python
open("circuit.cir", "w").write("""Wien bridge oscillator 1kHz diode-stabilised
R1 out a 10k
C1 a p 15.9n
R2 p 0 10k
C2 p 0 15.9n
X1 p inn out OPAMP
Rg inn 0 10k
Rf1 out m 15k
Rf2 m inn 10k
D1 m inn DMOD
D2 inn m DMOD
.model DMOD D(Is=2.52n N=1.752)
.ic V(p)=0.1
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
