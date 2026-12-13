Here is the complete script.

```python
open("circuit.cir", "w").write("""CE amplifier gain 20
VCC vcc 0 DC 12
VIN in 0 DC 0 AC 1
C1 in b 10u
R1 vcc b 47k
R2 b 0 10k
Q1 col b e Q2N3904
RC vcc col 4.7k
RE1 e e2 140
RE2 e2 0 860
CE e2 0 100u
C2 col out 10u
RL out 0 10k
.model Q2N3904 NPN(Is=6.734f Xti=3 Eg=1.11 Vaf=74.03 Bf=416.4 Ne=1.259 Ise=6.734f Ikf=66.78m Xtb=1.5 Br=.7371 Nc=2 Isc=0 Ikr=0 Rc=1 Cjc=3.638p Mjc=.3085 Vjc=.75 Fc=.5 Cje=4.493p Mje=.2593 Vje=.75 Tr=239.5n Tf=301.2p Itf=.4 Vtf=4 Xtf=2 Rb=10)
.end
""")
```
