For a unity-gain Sallen-Key with R1 = R2 = R, Q = sqrt(C1/C2)/2, so Q = 0.7071 needs C1 = 2*C2, and fc = 1/(2*pi*R*sqrt(C1*C2)). With R = 10k: C2 = 1/(2*pi*5k*10k*sqrt2) = 2.25 nF and C1 = 4.5 nF.

Netlist (ngspice):
```spice
Sallen-Key Butterworth low-pass fc=5k
VIN in 0 AC 1 DC 0
R1 in n1 10k
R2 n1 pos 10k
C1 n1 out 4.5n
C2 pos 0 2.25n
E1 out 0 pos 0 1
.control
ac dec 200 50 500k
let gdb = vdb(out)
let gain_db = gdb[0]
meas ac fc when vdb(out)=-3 fall=1
print gain_db fc
.endc
.end
```

Simulation check: passband 0 dB and the -3 dB point at about 5 kHz.
