#!/usr/bin/env python3
"""Fresh eval holdouts for eval_command (v4). New templates, new parameter sets, new molecules (combinatorial, checked absent
from all training text), hidden numeric checks / hidden unit tests. Gold answers are executed here; items whose gold fails are dropped.
Writes mix_v4/eval_v4/<set>.jsonl."""
import json, random, math, re, sys, os, subprocess, tempfile, hashlib, collections
from concurrent.futures import ThreadPoolExecutor
OUT = '/workspace/halo/mix_v4/eval_v4'; PY = '/workspace/halo/mix_v4/venv_eval/bin/python'
rng = random.Random(20261210)
def r3(x): return float(f'{x:.4g}')
def U(a, b, nd=3): return round(rng.uniform(a, b), nd)
FOOT = "\nPrint the requested result on the LAST line of stdout as a bare number (no units, no text)."
items = collections.defaultdict(list)
def add(setname, fam, prompt, gold, check, **kw):
    items[setname].append(dict(family=fam, prompt=prompt, gold='```python\n' + gold.strip() + '\n```', check=check, **kw))

# ---------------- PHYS_SIM (5 new systems) ----------------
for i in range(6):
    a, b, d, g = U(0.8, 1.6), U(0.3, 0.8), U(0.2, 0.6), U(0.6, 1.4); x0, y0 = U(1.5, 3.0), U(0.5, 1.5)
    add('build_sim_v4', 'PHYS_SIM', f"Predator-prey dynamics: prey x and predators y obey dx/dt = {a}*x - {b}*x*y, dy/dt = {d}*x*y - {g}*y, starting from x={x0}, y={y0}. Simulate long enough to see at least 5 full cycles with an accurate ODE integrator (numpy/scipy only) and measure the oscillation period of x from successive maxima." + FOOT,
f"""import numpy as np
from scipy.integrate import solve_ivp
f=lambda t,s:[{a}*s[0]-{b}*s[0]*s[1],{d}*s[0]*s[1]-{g}*s[1]]
t=np.linspace(0,200,400001)
s=solve_ivp(f,(0,200),[{x0},{y0}],t_eval=t,rtol=1e-10,atol=1e-12).y[0]
pk=[i for i in range(1,len(s)-1) if s[i]>s[i-1] and s[i]>=s[i+1]]
print(np.mean(np.diff(t[pk])))""", dict(type='last_float', rtol=0.01))
for i in range(6):
    mu = U(0.3, 3.0, 2)
    add('build_sim_v4', 'PHYS_SIM', f"Van der Pol oscillator x'' - {mu}*(1 - x^2)*x' + x = 0 with x(0)=0.1, x'(0)=0. Integrate (numpy/scipy) until the trajectory has settled on its limit cycle, then report the limit-cycle amplitude (the maximum of |x| over the last few cycles)." + FOOT,
f"""import numpy as np
from scipy.integrate import solve_ivp
mu={mu}
s=solve_ivp(lambda t,y:[y[1],mu*(1-y[0]**2)*y[1]-y[0]],(0,300),[0.1,0],max_step=0.01,rtol=1e-10,atol=1e-12)
x=s.y[0][s.t>200]
print(np.max(np.abs(x)))""", dict(type='last_float', rtol=0.01))
for i in range(6):
    m0, mf, ve, tb = U(800, 2000, 0), None, U(1800, 3200, 0), U(40, 120, 1); mf = round(m0 * U(0.25, 0.5), 0); g = 9.81
    add('build_sim_v4', 'PHYS_SIM', f"A rocket launches vertically from rest in uniform gravity g = 9.81 m/s^2 with no drag. Initial mass {m0} kg, final (dry) mass {mf} kg, propellant burned at a constant rate over {tb} s, effective exhaust speed {ve} m/s. Integrate the equations of motion numerically (numpy only, your own time stepping) and report the vertical speed in m/s at burnout." + FOOT,
f"""import numpy as np
m0,mf,ve,tb,g={m0},{mf},{ve},{tb},9.81
mdot=(m0-mf)/tb; dt=1e-4; v=0.0; t=0.0
n=int(round(tb/dt))
for k in range(n):
    m=m0-mdot*(k+0.5)*dt
    v+=(ve*mdot/m-g)*dt
print(v)""", dict(type='last_float', rtol=0.002), analytic=r3(ve * math.log(m0 / mf) - g * tb))
for i in range(6):
    beta, gam, i0 = U(0.25, 0.6), U(0.08, 0.2), U(1e-4, 5e-3, 5)
    add('build_sim_v4', 'PHYS_SIM', f"Epidemic SIR model in population fractions: S' = -{beta}*S*I, I' = {beta}*S*I - {gam}*I, R' = {gam}*I, with I(0) = {i0}, R(0) = 0, S(0) = 1 - I(0). Simulate (numpy/scipy) until the epidemic has burnt out and report the final recovered fraction R(infinity)." + FOOT,
f"""from scipy.integrate import solve_ivp
b,g,i0={beta},{gam},{i0}
s=solve_ivp(lambda t,y:[-b*y[0]*y[1],b*y[0]*y[1]-g*y[1],g*y[1]],(0,5000),[1-i0,i0,0],rtol=1e-10,atol=1e-13)
print(s.y[2][-1])""", dict(type='last_float', rtol=0.005))
for i in range(6):
    l1, l2 = U(0.05, 0.5, 4), None, ; l2 = round(l1 * U(1.5, 4.0), 4); n0 = int(U(1000, 9000, 0))
    add('build_sim_v4', 'PHYS_SIM', f"Radioactive decay chain A -> B -> C with decay constants {l1} 1/s (A to B) and {l2} 1/s (B to C). Initially N_A = {n0} and N_B = N_C = 0. Simulate the populations with your own time stepping (numpy) and find the time in seconds at which N_B reaches its maximum." + FOOT,
f"""import numpy as np
l1,l2,n0={l1},{l2},{n0}
dt=1e-4; a,b=float(n0),0.0; t=0.0; best=(0,0)
f=lambda a,b:(-l1*a,l1*a-l2*b)
while t<60/l1:
    k1=f(a,b); k2=f(a+dt/2*k1[0],b+dt/2*k1[1]); k3=f(a+dt/2*k2[0],b+dt/2*k2[1]); k4=f(a+dt*k3[0],b+dt*k3[1])
    a+=dt/6*(k1[0]+2*k2[0]+2*k3[0]+k4[0]); b+=dt/6*(k1[1]+2*k2[1]+2*k3[1]+k4[1]); t+=dt
    if b>best[0]: best=(b,t)
    elif b<best[0]*0.5: break
print(best[1])""", dict(type='last_float', rtol=0.003), analytic=r3(math.log(l2 / l1) / (l2 - l1)))

# ---------------- CAD_X (5 new parts) ----------------
CADP = "Use CadQuery. Build the solid described, export it to /tmp/v4_part.step, and print its volume in mm^3."
for i in range(6):
    L1, L2, W, t = U(30, 80, 1), U(20, 60, 1), U(15, 40, 1), U(2, 6, 1)
    add('build_sim_v4', 'CAD_X', f"Sheet-metal style L bracket: one leg {L1} mm long, the other {L2} mm long (both measured to the outside corner), width {W} mm, uniform thickness {t} mm, sharp corners. " + CADP + FOOT,
f"""import cadquery as cq
L1,L2,W,t={L1},{L2},{W},{t}
s=cq.Workplane('XY').box(L1,W,t,centered=False).union(cq.Workplane('XY').box(t,W,L2,centered=False))
cq.exporters.export(s,'/tmp/v4_part.step'); print(s.val().Volume())""", dict(type='last_float', rtol=0.002), analytic=r3(W * t * (L1 + L2 - t)))
for i in range(6):
    s_, h, d = U(12, 40, 1), U(5, 30, 1), None; d = round(s_ * U(0.25, 0.5), 1)
    add('build_sim_v4', 'CAD_X', f"Hexagonal nut blank: regular hexagonal prism {s_} mm across flats and {h} mm tall, with a plain cylindrical through-bore of diameter {d} mm on its axis (no thread, no chamfer). " + CADP + FOOT,
f"""import cadquery as cq, math
s,h,d={s_},{h},{d}
p=cq.Workplane('XY').polygon(6,s/math.cos(math.pi/6)).extrude(h).faces('>Z').workplane().hole(d)
cq.exporters.export(p,'/tmp/v4_part.step'); print(p.val().Volume())""", dict(type='last_float', rtol=0.002), analytic=r3(math.sqrt(3) / 2 * s_ ** 2 * h - math.pi * (d / 2) ** 2 * h))
for i in range(6):
    d1, l1, d2, l2 = U(10, 30, 1), U(10, 40, 1), None, U(10, 50, 1); d2 = round(d1 * U(0.4, 0.8), 1)
    add('build_sim_v4', 'CAD_X', f"Stepped shaft made of two coaxial cylinders: a {d1} mm diameter section {l1} mm long followed by a {d2} mm diameter section {l2} mm long. " + CADP + FOOT,
f"""import cadquery as cq
d1,l1,d2,l2={d1},{l1},{d2},{l2}
s=cq.Workplane('XY').circle(d1/2).extrude(l1).faces('>Z').workplane().circle(d2/2).extrude(l2)
cq.exporters.export(s,'/tmp/v4_part.step'); print(s.val().Volume())""", dict(type='last_float', rtol=0.002), analytic=r3(math.pi / 4 * (d1 ** 2 * l1 + d2 ** 2 * l2)))
for i in range(6):
    L, W, T, d, e = U(50, 120, 0), U(30, 80, 0), U(3, 10, 1), U(3, 6, 1), U(6, 10, 1)
    add('build_sim_v4', 'CAD_X', f"Mounting plate {L} x {W} x {T} mm with four through holes of diameter {d} mm, each centred {e} mm in from the two nearest edges. " + CADP + FOOT,
f"""import cadquery as cq
L,W,T,d,e={L},{W},{T},{d},{e}
p=cq.Workplane('XY').box(L,W,T).faces('>Z').workplane().rect(L-2*e,W-2*e,forConstruction=True).vertices().hole(d)
cq.exporters.export(p,'/tmp/v4_part.step'); print(p.val().Volume())""", dict(type='last_float', rtol=0.002), analytic=r3(L * W * T - 4 * math.pi * (d / 2) ** 2 * T))
for i in range(6):
    a, b, L = U(10, 40, 1), U(5, 30, 1), U(20, 80, 1)
    add('build_sim_v4', 'CAD_X', f"Wedge (right triangular prism): the cross-section is a right triangle with legs {a} mm and {b} mm, extruded {L} mm. " + CADP + FOOT,
f"""import cadquery as cq
a,b,L={a},{b},{L}
w=cq.Workplane('XY').polyline([(0,0),(a,0),(0,b)]).close().extrude(L)
cq.exporters.export(w,'/tmp/v4_part.step'); print(w.val().Volume())""", dict(type='last_float', rtol=0.002), analytic=r3(a * b / 2 * L))

# ---------------- PCB_X (ngspice, 3 new circuits) ----------------
SP = "Write the netlist, run it with `ngspice -b` from Python (subprocess), parse the simulator output and print the value."
def ksp(v): return f"{v:g}"
for i in range(10):
    V, R1, R2, RL = U(3, 24, 1), U(1, 20, 2), U(1, 20, 2), U(2, 50, 2)
    add('build_sim_v4', 'PCB_X', f"DC operating point of a loaded divider: a {V} V source feeds R1 = {R1} kOhm in series to node out; R2 = {R2} kOhm and a load RL = {RL} kOhm are both connected from out to ground. Find V(out) in volts with ngspice. " + SP + FOOT,
f"""import subprocess,re
net='''* loaded divider
V1 in 0 DC {V}
R1 in out {R1}k
R2 out 0 {R2}k
RL out 0 {RL}k
.control
op
print v(out)
.endc
.end
'''
open('/tmp/v4_div.cir','w').write(net)
o=subprocess.run(['ngspice','-b','/tmp/v4_div.cir'],capture_output=True,text=True).stdout
print(float(re.search(r'v\\(out\\)\\s*=\\s*([-+0-9.eE]+)',o).group(1)))""", dict(type='last_float', rtol=0.001), analytic=r3(V * (1 / (1 / R2 + 1 / RL)) / (R1 + 1 / (1 / R2 + 1 / RL))))
for i in range(10):
    V, Ra, Rb, Rc, Rd = U(5, 15, 1), U(1, 10, 2), U(1, 10, 2), U(1, 10, 2), U(1, 10, 2)
    add('build_sim_v4', 'PCB_X', f"Unloaded Wheatstone bridge from a {V} V DC supply: left arm Ra = {Ra} kOhm (top) and Rb = {Rb} kOhm (bottom) meet at node a; right arm Rc = {Rc} kOhm (top) and Rd = {Rd} kOhm (bottom) meet at node b. Compute the bridge output V(a) - V(b) in volts with ngspice. " + SP + FOOT,
f"""import subprocess,re
net='''* bridge
V1 top 0 DC {V}
Ra top a {Ra}k
Rb a 0 {Rb}k
Rc top b {Rc}k
Rd b 0 {Rd}k
.control
op
print v(a)-v(b)
.endc
.end
'''
open('/tmp/v4_br.cir','w').write(net)
o=subprocess.run(['ngspice','-b','/tmp/v4_br.cir'],capture_output=True,text=True).stdout
print(float(re.search(r'v\\(a\\)-v\\(b\\)\\s*=\\s*([-+0-9.eE]+)',o).group(1)))""", dict(type='last_float', rtol=0.001, atol=1e-6), analytic=r3(V * (Rb / (Ra + Rb) - Rd / (Rc + Rd))))
for i in range(10):
    V, R, C, f = U(1, 10, 2), U(1, 10, 2), U(0.1, 4.7, 2), U(0.3, 2.0, 2)
    tau = R * 1e3 * C * 1e-6; t1 = round(f * tau, 6)
    add('build_sim_v4', 'PCB_X', f"Transient: a {V} V step (0 V before t=0, rising in 1 ns) drives R = {R} kOhm in series with C = {C} uF to ground, capacitor initially discharged. Using an ngspice .tran run, report the capacitor voltage in volts at t = {t1*1e3:.6g} ms. " + SP + FOOT,
f"""import subprocess,re
net='''* rc step
V1 in 0 PULSE(0 {V} 0 1n 1n 10 20)
R1 in c {R}k
C1 c 0 {C}u IC=0
.tran {t1/2000:.6g} {t1*1.2:.6g} UIC
.meas tran vc FIND v(c) AT={t1:.6g}
.end
'''
open('/tmp/v4_rc.cir','w').write(net)
o=subprocess.run(['ngspice','-b','/tmp/v4_rc.cir'],capture_output=True,text=True).stdout
print(float(re.search(r'vc\\s*=\\s*([-+0-9.eE]+)',o).group(1)))""", dict(type='last_float', rtol=0.01), analytic=r3(V * (1 - math.exp(-f))))

# ---------------- MICRO_GROWTH (4 new models) ----------------
for i in range(8):
    mu, Ks, D, S0, Y = U(0.5, 1.2), U(0.05, 0.5), None, U(5, 20, 1), U(0.3, 0.6); D = round(mu * U(0.3, 0.7), 3)
    add('build_sim_v4', 'MICRO_GROWTH', f"Chemostat (computational model, not lab advice): biomass X and substrate S with Monod growth mu(S) = {mu}*S/({Ks}+S) 1/h, dilution rate D = {D} 1/h, feed substrate S0 = {S0} g/L, yield Y = {Y} g/g: X' = (mu(S) - D) X, S' = D (S0 - S) - mu(S) X / Y, starting from X=0.1, S={S0}. Integrate to steady state (scipy) and report the steady-state biomass X in g/L." + FOOT,
f"""from scipy.integrate import solve_ivp
mu,Ks,D,S0,Y={mu},{Ks},{D},{S0},{Y}
m=lambda S:mu*S/(Ks+S)
s=solve_ivp(lambda t,z:[(m(z[1])-D)*z[0],D*(S0-z[1])-m(z[1])*z[0]/Y],(0,3000),[0.1,S0],rtol=1e-10,atol=1e-12,method='LSODA')
print(s.y[0][-1])""", dict(type='last_float', rtol=0.003), analytic=r3(Y * (S0 - Ks * D / (mu - D))))
for i in range(8):
    r, K, N0 = U(0.2, 1.0), U(1e8, 1e10, -6), U(1e3, 1e6, -2)
    add('build_sim_v4', 'MICRO_GROWTH', f"Gompertz growth of a bacterial population (computational model): dN/dt = {r} * N * ln({K:g} / N), N(0) = {N0:g}. Simulate the ODE numerically and report the time (hours) at which N first reaches half of the carrying capacity." + FOOT,
f"""import numpy as np
from scipy.integrate import solve_ivp
r,K,N0={r},{K:g},{N0:g}
ev=lambda t,y:y[0]-np.log(K/2); ev.terminal=True
s=solve_ivp(lambda t,y:[r*(np.log(K)-y[0])],(0,1e4),[np.log(N0)],events=ev,rtol=1e-11,atol=1e-12)
print(s.t_events[0][0])""", dict(type='last_float', rtol=0.003), analytic=r3(-math.log(math.log(0.5) / math.log(N0 / K)) / r))
for i in range(7):
    r, K, mic, c0, kd, T = U(0.4, 1.2), U(1e8, 1e9, -6), U(0.5, 4), U(1, 10, 2), U(0.1, 0.5), U(12, 48, 1)
    add('build_sim_v4', 'MICRO_GROWTH', f"Logistic growth under a decaying drug (computational model): the drug concentration falls as c(t) = {c0}*exp(-{kd} t) mg/L and inhibits growth as dN/dt = {r} N (1 - N/{K:g}) (1 - c/(c + {mic})) - nothing else kills cells. N(0) = 1e5. Integrate to t = {T} h (scipy) and report N(t) at that time." + FOOT,
f"""import numpy as np
from scipy.integrate import solve_ivp
r,K,mic,c0,kd,T={r},{K:g},{mic},{c0},{kd},{T}
f=lambda t,y:[r*y[0]*(1-y[0]/K)*(1-c0*np.exp(-kd*t)/(c0*np.exp(-kd*t)+mic))]
print(solve_ivp(f,(0,T),[1e5],rtol=1e-10,atol=1e-3).y[0][-1])""", dict(type='last_float', rtol=0.003))
for i in range(7):
    r1, r2, K1, K2, a12, a21 = U(0.5, 1.5), U(0.5, 1.5), U(80, 120, 0), U(80, 120, 0), U(0.2, 0.6), U(0.2, 0.6)
    add('build_sim_v4', 'MICRO_GROWTH', f"Two competing bacterial strains (Lotka-Volterra competition, computational model): N1' = {r1} N1 (1 - (N1 + {a12} N2)/{K1}), N2' = {r2} N2 (1 - (N2 + {a21} N1)/{K2}), starting from N1 = N2 = 5. Simulate until equilibrium and report the equilibrium N1." + FOOT,
f"""from scipy.integrate import solve_ivp
r1,r2,K1,K2,a12,a21={r1},{r2},{K1},{K2},{a12},{a21}
s=solve_ivp(lambda t,y:[r1*y[0]*(1-(y[0]+a12*y[1])/K1),r2*y[1]*(1-(y[1]+a21*y[0])/K2)],(0,2000),[5,5],rtol=1e-10,atol=1e-10)
print(s.y[0][-1])""", dict(type='last_float', rtol=0.003), analytic=r3((K1 - a12 * K2) / (1 - a12 * a21)))

# ---------------- mol_kinetics (5 new toy models) ----------------
for i in range(10):
    Vm, Km, S, I, Ki = U(10, 200, 1), U(1, 50, 2), U(0.5, 100, 2), U(0.5, 50, 2), U(0.5, 20, 2)
    add('mol_kinetics_v4', 'MOL_KINETICS', f"Enzyme kinetics toy model (computational only): Vmax = {Vm} uM/min, Km = {Km} uM, substrate {S} uM, competitive inhibitor at {I} uM with Ki = {Ki} uM. Write Python that computes the initial reaction rate in uM/min." + FOOT,
f"print({Vm}*{S}/({Km}*(1+{I}/{Ki})+{S}))", dict(type='last_float', rtol=1e-4))
for i in range(10):
    ic, L, Kd = U(5, 500, 1), U(0.5, 20, 2), U(0.5, 20, 2)
    add('mol_kinetics_v4', 'MOL_KINETICS', f"Radioligand displacement assay analysis (computational only): measured IC50 = {ic} nM, radioligand at {L} nM with Kd = {Kd} nM. Write Python that converts IC50 to the inhibitor's Ki in nM with the Cheng-Prusoff equation." + FOOT,
f"print({ic}/(1+{L}/{Kd}))", dict(type='last_float', rtol=1e-4))
for i in range(10):
    Rt, Lt, Kd = U(1, 50, 2), U(1, 50, 2), U(0.5, 20, 2)
    add('mol_kinetics_v4', 'MOL_KINETICS', f"Tight-binding equilibrium with ligand depletion (computational only): total receptor {Rt} nM, total ligand {Lt} nM, Kd = {Kd} nM, 1:1 binding. Write Python that solves the exact mass-balance (quadratic) for the bound complex concentration in nM." + FOOT,
f"import math\nR,L,K={Rt},{Lt},{Kd}\nprint(((R+L+K)-math.sqrt((R+L+K)**2-4*R*L))/2)", dict(type='last_float', rtol=1e-4))
for i in range(10):
    koff, t = U(1e-4, 1e-2, 6), U(60, 3600, 0)
    add('mol_kinetics_v4', 'MOL_KINETICS', f"Washout kinetics (computational only): a pre-formed receptor-ligand complex dissociates with koff = {koff} 1/s and no rebinding. Write Python (numpy, integrate dC/dt = -koff C numerically with your own small time step) that reports the percentage of complex remaining after {t} s." + FOOT,
f"import math\nprint(100*math.exp(-{koff}*{t}))", dict(type='last_float', rtol=1e-3))
for i in range(10):
    B, KB = U(1, 100, 2), U(0.5, 30, 2)
    add('mol_kinetics_v4', 'MOL_KINETICS', f"Schild analysis toy problem (computational only): a competitive antagonist at {B} nM with equilibrium dissociation constant KB = {KB} nM. Write Python that computes the agonist dose ratio." + FOOT,
f"print(1+{B}/{KB})", dict(type='last_float', rtol=1e-4))

# ---------------- code_x (10 new function specs, hidden tests) ----------------
CODE = []
def code_task(name, spec, ref, gen_inputs):
    CODE.append((name, spec, ref, gen_inputs))
code_task('window_totals', "Write a Python function `window_totals(values, size, keep_partial)` that splits the list `values` into consecutive non-overlapping chunks of length `size` (left to right) and returns a list with the sum of each chunk. If the last chunk is shorter than `size`, include its sum only when `keep_partial` is True. Raise ValueError if size < 1.",
"def window_totals(values,size,keep_partial):\n    if size<1: raise ValueError\n    out=[]\n    for i in range(0,len(values),size):\n        ch=values[i:i+size]\n        if len(ch)<size and not keep_partial: break\n        out.append(sum(ch))\n    return out",
lambda R: [([R.randint(-9, 9) for _ in range(R.randint(0, 13))], R.randint(1, 5), R.random() < .5) for _ in range(12)])
code_task('rotate_letters', "Write `rotate_letters(text, k)`: shift every ASCII letter forward by k positions in the alphabet with wrap-around (k may be negative or larger than 26), preserving case; every other character is unchanged.",
"def rotate_letters(text,k):\n    o=[]\n    for c in text:\n        if 'a'<=c<='z': o.append(chr((ord(c)-97+k)%26+97))\n        elif 'A'<=c<='Z': o.append(chr((ord(c)-65+k)%26+65))\n        else: o.append(c)\n    return ''.join(o)",
lambda R: [(''.join(R.choice('abcXYZ mn!9q') for _ in range(R.randint(0, 15))), R.randint(-60, 60)) for _ in range(12)])
code_task('join_close_spans', "Write `join_close_spans(spans, gap)`: `spans` is a list of [start, end] integer pairs (start <= end), unsorted. Merge any two spans whose distance (next.start - current.end) is <= `gap` (overlaps count too) and return the merged spans sorted by start, as lists.",
"def join_close_spans(spans,gap):\n    s=sorted([list(x) for x in spans]); out=[]\n    for a,b in s:\n        if out and a-out[-1][1]<=gap: out[-1][1]=max(out[-1][1],b)\n        else: out.append([a,b])\n    return out",
lambda R: [([sorted([R.randint(0, 40), R.randint(0, 40)]) for _ in range(R.randint(0, 7))], R.randint(0, 4)) for _ in range(12)])
code_task('digital_root_in_base', "Write `digital_root_in_base(n, base)`: repeatedly replace the non-negative integer n by the sum of its digits written in `base` (2 <= base <= 36) until a single digit remains; return that digit as an int.",
"def digital_root_in_base(n,base):\n    while n>=base:\n        s=0\n        while n: s+=n%base; n//=base\n        n=s\n    return n",
lambda R: [(R.randint(0, 10 ** 9), R.randint(2, 36)) for _ in range(12)])
code_task('count_blobs', "Write `count_blobs(grid, diagonal)`: `grid` is a list of equal-length strings of '#' and '.'. Count connected groups of '#' cells, where cells connect horizontally/vertically, and also diagonally when `diagonal` is True.",
"def count_blobs(grid,diagonal):\n    H=len(grid); W=len(grid[0]) if H else 0; seen=set(); n=0\n    nb=[(1,0),(-1,0),(0,1),(0,-1)]+([(1,1),(1,-1),(-1,1),(-1,-1)] if diagonal else [])\n    for i in range(H):\n        for j in range(W):\n            if grid[i][j]=='#' and (i,j) not in seen:\n                n+=1; st=[(i,j)]; seen.add((i,j))\n                while st:\n                    a,b=st.pop()\n                    for da,db in nb:\n                        x,y=a+da,b+db\n                        if 0<=x<H and 0<=y<W and grid[x][y]=='#' and (x,y) not in seen: seen.add((x,y)); st.append((x,y))\n    return n",
lambda R: [((lambda h, w: [''.join(R.choice('#..') for _ in range(w)) for _ in range(h)])(R.randint(1, 6), R.randint(1, 7)), R.random() < .5) for _ in range(12)])
code_task('frequent_terms', "Write `frequent_terms(text, k, min_len)`: lowercase the text, take maximal runs of letters a-z as words, ignore words shorter than `min_len`, and return the k most frequent words as a list, ordered by count descending and then alphabetically.",
"import re,collections\ndef frequent_terms(text,k,min_len):\n    c=collections.Counter(w for w in re.findall(r'[a-z]+',text.lower()) if len(w)>=min_len)\n    return [w for w,_ in sorted(c.items(),key=lambda x:(-x[1],x[0]))[:k]]",
lambda R: [(' '.join(R.choice(['Sun', 'sand', 'dune', 'rain,', 'ra', 'DUNE', 'oasis.', 'sun!', 'a']) for _ in range(R.randint(0, 20))), R.randint(1, 4), R.randint(1, 4)) for _ in range(12)])
code_task('squeeze_runs', "Write `squeeze_runs(s, sep)`: run-length encode the string s as character followed by run length, with `sep` placed between consecutive groups, e.g. squeeze_runs('aaab', '-') == 'a3-b1'. Return '' for an empty string.",
"def squeeze_runs(s,sep):\n    out=[]; i=0\n    while i<len(s):\n        j=i\n        while j<len(s) and s[j]==s[i]: j+=1\n        out.append(f'{s[i]}{j-i}'); i=j\n    return sep.join(out)",
lambda R: [(''.join(R.choice('aabbc z') for _ in range(R.randint(0, 14))), R.choice(['-', ',', '', '|'])) for _ in range(12)])
code_task('spiral_fill', "Write `spiral_fill(n, clockwise)`: return an n x n list of lists filled with 1..n*n in a spiral that starts at the top-left corner, moving right first when `clockwise` is True and down first when it is False.",
"def spiral_fill(n,clockwise):\n    g=[[0]*n for _ in range(n)]; dirs=[(0,1),(1,0),(0,-1),(-1,0)] if clockwise else [(1,0),(0,1),(-1,0),(0,-1)]\n    i=j=d=0\n    for v in range(1,n*n+1):\n        g[i][j]=v; a,b=i+dirs[d][0],j+dirs[d][1]\n        if not(0<=a<n and 0<=b<n and g[a][b]==0): d=(d+1)%4; a,b=i+dirs[d][0],j+dirs[d][1]\n        i,j=a,b\n    return g",
lambda R: [(R.randint(1, 6), R.random() < .5) for _ in range(12)])
code_task('brackets_ok', "Write `brackets_ok(s, pairs)`: `pairs` is a string of opener/closer pairs such as '()[]<>'. Return True if every bracket character of s that appears in `pairs` is properly nested and matched; all other characters are ignored.",
"def brackets_ok(s,pairs):\n    op={pairs[i]:pairs[i+1] for i in range(0,len(pairs),2)}; cl=set(op.values()); st=[]\n    for c in s:\n        if c in op: st.append(op[c])\n        elif c in cl:\n            if not st or st.pop()!=c: return False\n    return not st",
lambda R: [(''.join(R.choice('()[]<>{}x') for _ in range(R.randint(0, 10))), R.choice(['()', '()[]', '()[]<>', '{}<>'])) for _ in range(12)])
code_task('nth_arrangement', "Write `nth_arrangement(n, k)`: return the k-th (1-indexed) permutation of [1, 2, ..., n] in lexicographic order as a list. Raise ValueError if k is out of range.",
"import math\ndef nth_arrangement(n,k):\n    if not 1<=k<=math.factorial(n): raise ValueError\n    k-=1; xs=list(range(1,n+1)); out=[]\n    for i in range(n,0,-1):\n        f=math.factorial(i-1); q,k=divmod(k,f); out.append(xs.pop(q))\n    return out",
lambda R: [(lambda n: (n, R.randint(1, math.factorial(n))))(R.randint(1, 7)) for _ in range(12)])
for idx in range(50):
    name, spec, ref, gen = CODE[idx % len(CODE)]
    R = random.Random(1000 + idx); ins = gen(R)
    ns = {}; exec(ref, ns)
    tests = '\n'.join(f"assert {name}(*{a!r}) == {ns[name](*a)!r}, {a!r}" for a in ins)
    variant = ["Include a short docstring.", "Keep it dependency-free.", "Prefer clear variable names.", "Add type hints.", "Make it efficient for long inputs."][idx // len(CODE)]
    add('code_x_v4', 'CODE_X', spec + " " + variant + " Return only the function definition (with any imports) in one python code block.", ref, dict(type='hidden_tests'), hidden_tests=tests)

# ---------------- fresh molecules (combinatorial; must be absent from training) ----------------
CORES = ["c1ccc2c(c1)nc(n2C)", "c1cnc(nc1)", "C1CCN(CC1)", "c1ccc(cc1)C(=O)N", "c1csc(n1)", "c1ccc2c(c1)occ2", "O=C1CCCN1", "c1ccncc1", "C1COCCN1", "c1cn(nc1)"]
SUBS = ["C", "CC", "OC", "F", "Cl", "C(F)(F)F", "C#N", "OCC", "N(C)C", "C(=O)OC", "S(=O)(=O)C", "c1ccccc1", "C1CC1", "OC(C)C", "CCO", "Br"]
def train_smiles():
    from rdkit import Chem
    from rdkit import RDLogger; RDLogger.DisableLog('rdApp.*')
    S = set(); files = ['/workspace/halo/mix_v4/base_v2fixed/phase1_le8k_v4base.jsonl', '/workspace/halo/mix_v4/base_v2fixed/phase2_8k_16k_v4base.jsonl',
        '/workspace/halo/mix_v4/base_v2fixed/pairs_train_v4base.jsonl', '/workspace/halo/mix_v4/base_v2fixed/prompts_train_v4base.jsonl',
        '/workspace/halo/mix_v2_build/final_v2/phase1_le8k.jsonl', '/workspace/halo/mix_v4/v3_short/sft_all.jsonl', '/workspace/halo/mix_v4/v3_short/smpo_pairs.jsonl', '/workspace/halo/mix_v4/v3_short/grpo_prompts.jsonl', '/workspace/halo/mix_v3_mathphys/longform/final/sft_longform.jsonl']
    for p in files:
        for l in open(p):
            for t in re.findall(r'`([^`\s]{2,200})`', l):
                m = Chem.MolFromSmiles(t.replace('\\\\', '\\'))
                if m: S.add(Chem.MolToSmiles(m))
    return S

from rdkit import Chem
from rdkit.Chem import Descriptors, rdMolDescriptors
from rdkit import RDLogger; RDLogger.DisableLog('rdApp.*')
TRAIN_SMI = train_smiles(); print('train canonical smiles', len(TRAIN_SMI), flush=True)
def fresh_mols(n, seed):
    R = random.Random(seed); out = []; seen = set(); tries = 0
    while len(out) < n and tries < 20000:
        tries += 1
        core = R.choice(CORES); a, b = R.sample(SUBS, 2)
        smi = f"{a}{core}" if core.startswith('c') or core.startswith('C') else core
        cand = [f"{core}{a}" , f"{a}c1ccc(cc1){b}", f"{core}c1ccc(cc1){a}", f"{core}C{a}", f"{a}C(=O){core}"]
        s = R.choice(cand)
        m = Chem.MolFromSmiles(s)
        if not m: continue
        can = Chem.MolToSmiles(m); mw = Descriptors.MolWt(m)
        if can in TRAIN_SMI or can in seen or not (120 < mw < 480): continue
        seen.add(can); out.append(can)
    return out
MOLS = fresh_mols(260, 7); rng2 = random.Random(9)
print('fresh mols', len(MOLS), flush=True)
RD = [('fraction of sp3 carbons (Fsp3)', "print(rdMolDescriptors.CalcFractionCSP3(m))", lambda m: rdMolDescriptors.CalcFractionCSP3(m), 1e-6),
      ('number of aromatic rings', "print(rdMolDescriptors.CalcNumAromaticRings(m))", lambda m: rdMolDescriptors.CalcNumAromaticRings(m), 0),
      ('number of on-bits in its Morgan fingerprint (radius 2, 2048 bits)', "from rdkit.Chem import AllChem\nprint(AllChem.GetMorganFingerprintAsBitVect(m,2,nBits=2048).GetNumOnBits())", None, 0),
      ('heavy-atom count of its Bemis-Murcko scaffold', "from rdkit.Chem.Scaffolds import MurckoScaffold\nprint(MurckoScaffold.GetScaffoldForMol(m).GetNumHeavyAtoms())", None, 0),
      ('Crippen molar refractivity', "from rdkit.Chem import Crippen\nprint(Crippen.MolMR(m))", None, 1e-6),
      ('number of ring systems counted as SSSR rings', "print(rdMolDescriptors.CalcNumRings(m))", None, 0)]
for i in range(150):
    smi = MOLS[i]; name, code, _, tol = RD[i % len(RD)]
    phr = ["Cheminformatics exercise (computational only). For the molecule with SMILES `{s}`, use RDKit to compute its {n}.",
           "Using RDKit, parse `{s}` and report the {n}.",
           "Computational descriptor task: molecule `{s}`. With RDKit, determine the {n}."][i % 3]
    add('mol_rdkit_v4', 'MOL_RDKIT', phr.format(s=smi, n=name) + FOOT,
        f"from rdkit import Chem\nfrom rdkit.Chem import rdMolDescriptors\nm=Chem.MolFromSmiles('{smi}')\n{code}", dict(type='last_float', rtol=tol if tol else 0, atol=1e-6), smiles=smi)
for i in range(40):
    smi = MOLS[150 + i]
    add('mol_render_v4', 'MOL_RENDER', f"Molecule depiction task (computational only). For SMILES `{smi}`: with RDKit draw a 2D depiction with atom indices shown to /tmp/v4_mol.svg (rdMolDraw2D SVG), then add hydrogens, embed one 3D conformer (random seed 11), MMFF-optimise it and write it as an XYZ file to /tmp/v4_mol.xyz. Print the number of atoms in the XYZ file." + FOOT,
f"""from rdkit import Chem
from rdkit.Chem import AllChem
from rdkit.Chem.Draw import rdMolDraw2D
m=Chem.MolFromSmiles('{smi}')
d=rdMolDraw2D.MolDraw2DSVG(400,300); d.drawOptions().addAtomIndices=True; d.DrawMolecule(m); d.FinishDrawing()
open('/tmp/v4_mol.svg','w').write(d.GetDrawingText())
mh=Chem.AddHs(m); assert AllChem.EmbedMolecule(mh,randomSeed=11)==0; AllChem.MMFFOptimizeMolecule(mh)
Chem.MolToXYZFile(mh,'/tmp/v4_mol.xyz')
print(int(open('/tmp/v4_mol.xyz').readline()))""", dict(type='last_float', rtol=0), smiles=smi)
# ---------------- mol_md (OpenMM, 2 new hand-built systems) ----------------
for i in range(10):
    m1, m2, k, r0 = U(1, 40, 2), U(1, 40, 2), U(100000, 500000, 0), U(0.09, 0.2, 3)
    mu = m1 * m2 / (m1 + m2); T = 2 * math.pi * math.sqrt(mu / k)
    add('mol_md_v4', 'MOL_MD', f"OpenMM toy system (computational only): two particles of mass {m1} and {m2} amu joined by a HarmonicBondForce with r0 = {r0} nm and k = {k:g} kJ/mol/nm^2, no other forces, no periodic box. Start at separation {r0*1.05:.5g} nm at rest, integrate with a VerletIntegrator (step 0.0005 ps) on the CPU platform, and measure the vibrational period in ps from the bond-length time series." + FOOT,
f"""import openmm as mm, openmm.unit as u, numpy as np
s=mm.System(); s.addParticle({m1}); s.addParticle({m2})
f=mm.HarmonicBondForce(); f.addBond(0,1,{r0},{k}); s.addForce(f)
it=mm.VerletIntegrator(0.0005); c=mm.Context(s,it,mm.Platform.getPlatformByName('CPU'))
c.setPositions([mm.Vec3(0,0,0),mm.Vec3({r0*1.05},0,0)]*u.nanometer)
r=[]
for _ in range(6000):
    it.step(1); p=c.getState(getPositions=True).getPositions(asNumpy=True).value_in_unit(u.nanometer); r.append(np.linalg.norm(p[1]-p[0]))
r=np.array(r)-{r0}; t=np.arange(1,len(r)+1)*0.0005
z=[t[i]-r[i]*(t[i+1]-t[i])/(r[i+1]-r[i]) for i in range(len(r)-1) if r[i]>0>=r[i+1]]
print(np.mean(np.diff(z)))""", dict(type='last_float', rtol=0.02), analytic=r3(T))
for i in range(10):
    sig, eps = U(0.25, 0.45, 3), U(0.3, 1.5, 3)
    add('mol_md_v4', 'MOL_MD', f"OpenMM toy system (computational only): two identical neutral particles (mass 39.9 amu) interacting only through a Lennard-Jones NonbondedForce with sigma = {sig} nm and epsilon = {eps} kJ/mol (NoCutoff). Start them {sig*1.5:.4g} nm apart, run LocalEnergyMinimizer on the CPU platform, and report the minimised separation in nm." + FOOT,
f"""import openmm as mm, openmm.unit as u, numpy as np
s=mm.System(); [s.addParticle(39.9) for _ in range(2)]
f=mm.NonbondedForce(); f.setNonbondedMethod(mm.NonbondedForce.NoCutoff)
for _ in range(2): f.addParticle(0.0,{sig},{eps})
s.addForce(f); c=mm.Context(s,mm.VerletIntegrator(0.001),mm.Platform.getPlatformByName('CPU'))
c.setPositions([mm.Vec3(0,0,0),mm.Vec3({sig*1.5},0,0)]*u.nanometer)
mm.LocalEnergyMinimizer.minimize(c,1e-6,10000)
p=c.getState(getPositions=True).getPositions(asNumpy=True).value_in_unit(u.nanometer); print(np.linalg.norm(p[1]-p[0]))""", dict(type='last_float', rtol=0.002), analytic=r3(2 ** (1 / 6) * sig))
# ---------------- mol_dock (new receptor 1M17 EGFR kinase, fresh ligands) ----------------
for i in range(20):
    smi = MOLS[190 + i]
    add('mol_dock_v4', 'MOL_DOCK', f"Virtual screening exercise (computational only). Dock the ligand `{smi}` into the EGFR kinase ATP site of PDB 1M17 with RDKit + meeko + AutoDock Vina. The prepared receptor is at /tmp/v4_rec_1M17.pdbqt; use a 22 A cubic box centred at (22.0, 0.25, 52.8), embed seed 3, exhaustiveness 4. Print the best (lowest) Vina score in kcal/mol; it must be finite and negative." + FOOT,
f"""from rdkit import Chem
from rdkit.Chem import AllChem
from meeko import MoleculePreparation, PDBQTWriterLegacy
from vina import Vina
import math
m=Chem.AddHs(Chem.MolFromSmiles('{smi}')); assert AllChem.EmbedMolecule(m,randomSeed=3)==0; AllChem.MMFFOptimizeMolecule(m)
setup=MoleculePreparation().prepare(m)[0]; pdbqt,ok,err=PDBQTWriterLegacy.write_string(setup); assert ok, err
v=Vina(sf_name='vina',verbosity=0); v.set_receptor('/tmp/v4_rec_1M17.pdbqt'); v.set_ligand_from_string(pdbqt)
v.compute_vina_maps(center=[22.0,0.25,52.8],box_size=[22,22,22]); v.dock(exhaustiveness=4,n_poses=3)
e=v.energies()[0][0]; assert math.isfinite(e) and e<0
print(e)""", dict(type='exit_and_negative'), smiles=smi)

# ---------------- run golds, keep passing items ----------------
FENCE = re.compile(r"```(?:python)?\n(.*?)```", re.S)
def run_gold(it):
    code = FENCE.findall(it['gold'])[-1]
    if it['check']['type'] == 'hidden_tests': code += '\n\n' + it['hidden_tests']
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, 'g.py'); open(p, 'w').write(code)
        try:
            r = subprocess.run([PY, p], capture_output=True, text=True, timeout=600, cwd=td, env={**os.environ, 'OMP_NUM_THREADS': '1', 'OPENBLAS_NUM_THREADS': '1'})
        except subprocess.TimeoutExpired: return False, 'timeout'
        if r.returncode != 0: return False, r.stderr[-300:]
        if it['check']['type'] == 'last_float':
            try: it['check']['value'] = float(r.stdout.strip().splitlines()[-1])
            except Exception as e: return False, 'noparse ' + r.stdout[-100:]
            a = it.get('analytic')
            if a is not None and abs(it['check']['value'] - a) > max(1e-6, 0.01 * abs(a)): return False, f"gold {it['check']['value']} vs analytic {a}"
        return True, ''
import shutil; shutil.copy('/workspace/halo/mix_v4/eval_v4/assets/rec_1M17.pdbqt', '/tmp/v4_rec_1M17.pdbqt')
allit = [(s, it) for s, v in items.items() for it in v]
with ThreadPoolExecutor(4) as ex: res = list(ex.map(lambda x: run_gold(x[1]), allit))
rep = collections.defaultdict(collections.Counter); fails = []
for (s, it), (ok, why) in zip(allit, res):
    it['_ok'] = ok; rep[s]['ok' if ok else 'fail'] += 1
    if not ok: fails.append((s, it['family'], why[:200]))
os.makedirs(OUT, exist_ok=True)
for s, v in items.items():
    keep = [it for it in v if it.pop('_ok')]
    with open(f'{OUT}/{s}.jsonl', 'w') as f:
        for k, it in enumerate(keep):
            it = dict(id=f'v4-{s}-{k:04d}', **it); f.write(json.dumps(it) + '\n')
json.dump(dict(rep={k: dict(v) for k, v in rep.items()}, fails=fails[:40], fresh_mols=len(MOLS), train_smiles=len(TRAIN_SMI)), open(f'{OUT}/BUILD_HOLDOUTS_V4.json', 'w'), indent=1)
print(dict((k, dict(v)) for k, v in rep.items())); [print(f) for f in fails[:20]]
