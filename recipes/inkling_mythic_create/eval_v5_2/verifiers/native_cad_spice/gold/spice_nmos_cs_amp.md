Bias: with W/L = 20 and KP = 50u, beta = 1 mA/V^2. For ID = 1 mA at VDS = 6.3 V, 1 = 0.5*VOV^2*(1+0.02*6.3) gives VOV = 1.33 V, VGS = 2.33 V. Take RS = 1k (VS = 1 V), so VG = 3.33 V: RG1 = 720k, RG2 = 280k. VD = 12 - 4.7 = 7.3 V.

Netlist (ngspice):
```spice
NMOS common-source amplifier
VDD vdd 0 DC 12
RG1 vdd g 720k
RG2 g 0 280k
RD vdd d 4.7k
RS s 0 1k
CS s 0 100u
M1 d g s s NMOD W=200u L=10u
.model NMOD NMOS(LEVEL=1 VTO=1.0 KP=50u LAMBDA=0.02)
CI in g 1u
VIN in 0 AC 1 DC 0
CO d out 10u
RL out 0 10k
.control
op
let vd = v(d)
print vd
ac lin 1 10k 10k
let gain = mag(v(out))/mag(v(in))
print gain
.endc
.end
```

Simulation check: ID about 1 mA, VD about 7.3 V, |Av| about 4.4.
