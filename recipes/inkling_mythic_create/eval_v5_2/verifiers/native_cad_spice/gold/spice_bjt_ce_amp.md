Bias: IC = 1.5 mA, VCE = 6 V gives VC = 12 - 4.95 = 7.05 V and VE = 1.05 V, so the total emitter resistance is about 700 ohm. Midband gain = (RC || RL)/(re + RE1) with re = 17 ohm, so RE1 = 105 ohm unbypassed and RE2 = 595 ohm bypassed. Base: VB = 1.75 V, divider R1 = 44k, R2 = 7.5k.

Netlist (ngspice):
```spice
BJT common-emitter amplifier
VCC vcc 0 DC 12
R1 vcc b 44k
R2 b 0 7.5k
RC vcc col 3.3k
RE1 em e2 105
RE2 e2 0 595
CE e2 0 100u
Q1 col b em QN
.model QN NPN(IS=2e-14 BF=180 VAF=90)
CI in b 10u
VIN in 0 AC 1 DC 0
CO col out 10u
RL out 0 10k
.control
op
let vce_q = v(col) - v(em)
print vce_q
ac lin 1 1k 1k
let av_mid = mag(v(out))/mag(v(in))
print av_mid
.endc
.end
```

Simulation check: VCE about 6 V and midband gain about 20.
