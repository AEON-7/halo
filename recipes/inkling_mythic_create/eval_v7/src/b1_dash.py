"""B1 Interactive science/engineering dashboards: 40 NEW tasks for eval v7 FINAL (effort 0.9, 16k). Sliders + live canvas + pure lab.compute hook.
Topics chosen to avoid every eval-v6 and discovery-sweep dashboard topic."""
import math
from common import HSUF, E
DCON = ("How the checker talks to the page: each parameter gets a dedicated <input type=\"range\"> carrying the parameter's name as its id, and the "
        "drawing refreshes the moment a slider is dragged. Attach an object window.lab with two methods. lab.getState() yields an object mapping every "
        "slider id to its present numeric value. lab.compute(params) must not touch the page; it receives an object keyed by the slider ids and yields an "
        "object whose properties are the outputs listed below, all ordinary numbers.")
T = []
def add(i, body, sliders, outs, ref, probes, set_to):
    T.append(dict(id=i, block="B1", domain="science_dashboards", kind="html_dash", sliders=sliders, set_to=set_to,
                  prompt=body + " " + DCON + " Slider parameters (SI units unless noted): " + ", ".join(sliders) + ". Fields returned by lab.compute: " + outs + " " + HSUF,
                  probes=[dict(params=p, **E("lab.compute(%s)" % repr(p).replace("'", '"'), ref(**p), 1e-3, 1e-15)) for p in probes]))
G = 6.674e-11; KC = 8.9875517923e9; R = 8.314462618; FAR = 96485.33212; C = 299792458.0
add("e01_coulomb", "Build a point-charge interaction lab: two charged spheres on a ruler with force arrows that grow and flip direction as the charges and gap change, plus a force-versus-distance curve.",
    ["q1", "q2", "r"], "{F: signed force k*q1*q2/r^2 (positive = repulsive), U: potential energy k*q1*q2/r} with k = 8.9875517923e9.",
    lambda q1, q2, r: dict(F=KC * q1 * q2 / r ** 2, U=KC * q1 * q2 / r), [dict(q1=2e-6, q2=3e-6, r=0.05), dict(q1=-4e-9, q2=7e-9, r=0.012)], ("r", 0.2))
add("e02_capacitor_networks", "Make a capacitor-combination board showing two capacitors drawn in series on one side and in parallel on the other, with bar gauges for each equivalent capacitance.",
    ["C1", "C2"], "{Cs: series equivalent C1*C2/(C1 + C2), Cp: parallel equivalent C1 + C2}.",
    lambda C1, C2: dict(Cs=C1 * C2 / (C1 + C2), Cp=C1 + C2), [dict(C1=1e-6, C2=4.7e-6), dict(C1=2.2e-9, C2=2.2e-9)], ("C2", 1e-5))
add("e03_capacitor_store", "Create a charge-storage lab: a parallel-plate capacitor fills with plus and minus charge dots as voltage rises, with a stored-energy meter and a Q-V line.",
    ["C", "V"], "{Q: charge C*V, E: stored energy 0.5*C*V^2}.", lambda C, V: dict(Q=C * V, E=0.5 * C * V * V), [dict(C=4.7e-4, V=12), dict(C=1e-6, V=400)], ("V", 25))
add("e04_wire_resistance", "Build a conductor-resistance lab drawing a wire whose length and thickness follow the sliders, with electrons drifting through it and a resistance readout.",
    ["rho", "L", "A"], "{R: resistance rho*L/A, G: conductance 1/R}.", lambda rho, L, A: dict(R=rho * L / A, G=A / (rho * L)), [dict(rho=1.68e-8, L=10, A=1e-6), dict(rho=1.1e-6, L=0.5, A=2.5e-7)], ("L", 30))
add("e05_joule_heating", "Make a heating-element lab: a resistor glows from dull red to white with current, while an energy-delivered graph climbs over the chosen time.",
    ["I", "R", "t"], "{P: power I^2*R, Q: heat P*t}.", lambda I, R, t: dict(P=I * I * R, Q=I * I * R * t), [dict(I=2, R=24, t=60), dict(I=0.35, R=470, t=3600)], ("I", 5))
add("e06_wrench_torque", "Create a wrench-and-bolt torque lab where the force arrow can be tilted relative to the handle and the moment arm is drawn as a dashed perpendicular.",
    ["F", "r", "theta"], "{tau: torque F*r*sin(theta) with theta in degrees, armEff: effective lever arm r*sin(theta)}.",
    lambda F, r, theta: dict(tau=F * r * math.sin(math.radians(theta)), armEff=r * math.sin(math.radians(theta))), [dict(F=120, r=0.3, theta=90), dict(F=45, r=0.25, theta=37)], ("theta", 45))
add("e07_centripetal", "Build a whirling-ball lab: a mass on a string circles a pivot with velocity and centripetal force vectors drawn live.",
    ["m", "v", "r"], "{Fc: centripetal force m*v^2/r, omega: angular speed v/r, Tp: period 2*pi*r/v}.",
    lambda m, v, r: dict(Fc=m * v * v / r, omega=v / r, Tp=2 * math.pi * r / v), [dict(m=0.2, v=4, r=0.8), dict(m=1200, v=25, r=150)], ("v", 9))
add("e08_free_fall", "Make a drop-tower lab where a ball falls from an adjustable height with strobe-style position marks and live height and speed readouts.",
    ["h", "g"], "{t: fall time sqrt(2*h/g), v: impact speed sqrt(2*g*h)}.", lambda h, g: dict(t=math.sqrt(2 * h / g), v=math.sqrt(2 * g * h)), [dict(h=45, g=9.81), dict(h=2, g=1.62)], ("h", 80))
add("e09_crane_power", "Create a crane-lift lab: a hook raises a crate up a tower while bars show the work done and the average power for the chosen lift time.",
    ["m", "h", "t", "g"], "{W: work m*g*h, P: average power W/t}.", lambda m, h, t, g: dict(W=m * g * h, P=m * g * h / t), [dict(m=500, h=12, t=20, g=9.81), dict(m=75, h=3.2, t=4, g=9.81)], ("t", 40))
add("e10_surface_gravity", "Build a planet-weigher lab drawing a planet sized by its radius, a person standing on it, and readouts of surface gravity and gravitational potential.",
    ["M", "R"], "{g: surface gravity G*M/R^2, phi: potential -G*M/R per kilogram} with G = 6.674e-11.",
    lambda M, R: dict(g=G * M / R ** 2, phi=-G * M / R), [dict(M=5.972e24, R=6.371e6), dict(M=7.35e22, R=1.737e6)], ("R", 9e6))
add("e11_atwood", "Make an Atwood-machine lab: two masses hang over a pulley, the heavier one accelerates down, and the string tension is shown on a spring-scale icon.",
    ["m1", "m2", "g"], "{a: acceleration (m1 - m2)*g/(m1 + m2) (positive means m1 descends), T: tension 2*m1*m2*g/(m1 + m2)}.",
    lambda m1, m2, g: dict(a=(m1 - m2) * g / (m1 + m2), T=2 * m1 * m2 * g / (m1 + m2)), [dict(m1=3, m2=2, g=9.81), dict(m1=0.4, m2=1.1, g=9.81)], ("m1", 6))
add("e12_impulse", "Create a crash-pad impulse lab where a cart hits a barrier and a force-time pulse is drawn whose area equals the momentum change.",
    ["m", "dv", "dt"], "{J: impulse m*dv, F: average force J/dt}.", lambda m, dv, dt: dict(J=m * dv, F=m * dv / dt), [dict(m=1500, dv=14, dt=0.12), dict(m=0.145, dv=70, dt=0.0007)], ("dt", 0.5))
add("e13_venturi", "Build a Venturi-tube lab showing fluid speeding up through a narrow throat with streamlines and two manometer columns whose height difference tracks the pressure drop.",
    ["A1", "A2", "v1", "rho"], "{v2: throat speed A1*v1/A2, dP: pressure drop 0.5*rho*(v2^2 - v1^2)}.",
    lambda A1, A2, v1, rho: (lambda v2: dict(v2=v2, dP=0.5 * rho * (v2 * v2 - v1 * v1)))(A1 * v1 / A2), [dict(A1=0.02, A2=0.005, v1=1.5, rho=1000), dict(A1=0.1, A2=0.06, v1=12, rho=1.225)], ("A2", 0.01))
add("e14_wind_turbine", "Make a wind-turbine lab with spinning blades whose speed follows the wind and a power curve showing the cubic dependence on wind speed.",
    ["rho", "Rb", "v", "Cp"], "{P: power 0.5*rho*pi*Rb^2*v^3*Cp, Pwind: power in the wind 0.5*rho*pi*Rb^2*v^3}.",
    lambda rho, Rb, v, Cp: (lambda pw: dict(P=pw * Cp, Pwind=pw))(0.5 * rho * math.pi * Rb * Rb * v ** 3), [dict(rho=1.225, Rb=40, v=10, Cp=0.42), dict(rho=1.1, Rb=1.2, v=6, Cp=0.3)], ("v", 15))
add("e15_calorimeter_mix", "Create a calorimetry lab where two liquids at different temperatures are poured together, with two thermometers converging on the final temperature.",
    ["m1", "c1", "T1", "m2", "c2", "T2"], "{Tf: equilibrium temperature (m1*c1*T1 + m2*c2*T2)/(m1*c1 + m2*c2), in the same temperature unit as T1 and T2}.",
    lambda m1, c1, T1, m2, c2, T2: dict(Tf=(m1 * c1 * T1 + m2 * c2 * T2) / (m1 * c1 + m2 * c2)), [dict(m1=0.2, c1=4186, T1=80, m2=0.3, c2=4186, T2=20), dict(m1=0.5, c1=900, T1=150, m2=1.0, c2=4186, T2=15)], ("T1", 95))
add("e16_melt_and_warm", "Build an ice-block lab: a cube of ice melts into a puddle and then warms, with a heating curve showing the flat phase-change plateau.",
    ["m", "Lf", "c", "dT"], "{Qmelt: m*Lf, Qwarm: m*c*dT, Qtotal: Qmelt + Qwarm}.",
    lambda m, Lf, c, dT: dict(Qmelt=m * Lf, Qwarm=m * c * dT, Qtotal=m * Lf + m * c * dT), [dict(m=0.5, Lf=334000, c=4186, dT=25), dict(m=2, Lf=334000, c=4186, dT=60)], ("m", 1.5))
add("e17_solar_sail", "Make a solar-sail lab where sunlight streams onto a square sail that can be switched between black and mirror finish, with thrust arrows for both cases.",
    ["I", "A"], "{Fabs: radiation force on a fully absorbing sail I*A/c, Fref: force on a perfect mirror 2*I*A/c} with c = 299792458.",
    lambda I, A: dict(Fabs=I * A / C, Fref=2 * I * A / C), [dict(I=1361, A=100), dict(I=500, A=32)], ("A", 400))
add("e18_spring_combos", "Create a two-spring lab showing a load hung first from springs joined end to end and then side by side, with the stretch of each arrangement drawn to scale.",
    ["k1", "k2"], "{ks: series stiffness k1*k2/(k1 + k2), kp: parallel stiffness k1 + k2}.", lambda k1, k2: dict(ks=k1 * k2 / (k1 + k2), kp=k1 + k2), [dict(k1=200, k2=300), dict(k1=1500, k2=40)], ("k2", 900))
add("e19_inverse_square", "Build a light-falloff lab: a lamp lights up concentric spherical shells, with a light meter you place at a distance and an intensity-versus-distance plot.",
    ["P", "r"], "{Irr: intensity P/(4*pi*r^2), ratio2r: intensity at twice the distance divided by intensity at r (always 0.25)}.",
    lambda P, r: dict(Irr=P / (4 * math.pi * r * r), ratio2r=0.25), [dict(P=60, r=2), dict(P=3.828e26, r=1.496e11)], ("r", 5))
add("e20_decibel_sum", "Make a sound-mixing lab where two loudspeakers play at once and a level meter shows how their decibel levels combine (not by simple addition).",
    ["L1", "L2"], "{L: combined level 10*log10(10^(L1/10) + 10^(L2/10)) in dB, Iratio: intensity ratio 10^((L1 - L2)/10)}.",
    lambda L1, L2: dict(L=10 * math.log10(10 ** (L1 / 10) + 10 ** (L2 / 10)), Iratio=10 ** ((L1 - L2) / 10)), [dict(L1=80, L2=80), dict(L1=92, L2=85)], ("L2", 60))
add("e21_michaelis_menten", "Create an enzyme-kinetics lab plotting reaction rate against substrate concentration as a saturating curve, with Vmax and Km marked as guide lines.",
    ["Vmax", "Km", "S"], "{v: rate Vmax*S/(Km + S), frac: v/Vmax}.", lambda Vmax, Km, S: dict(v=Vmax * S / (Km + S), frac=S / (Km + S)), [dict(Vmax=120, Km=2.5, S=5), dict(Vmax=0.8, Km=0.04, S=0.01)], ("S", 20))
add("e22_buffer_ph", "Build a buffer-solution lab with a beaker whose colour follows pH and a titration-style curve showing the buffer region around pKa.",
    ["pKa", "Abase", "HAacid"], "{pH: pKa + log10(Abase/HAacid), ratio: Abase/HAacid}.",
    lambda pKa, Abase, HAacid: dict(pH=pKa + math.log10(Abase / HAacid), ratio=Abase / HAacid), [dict(pKa=4.76, Abase=0.1, HAacid=0.1), dict(pKa=7.21, Abase=0.05, HAacid=0.2)], ("Abase", 0.5))
add("e23_beer_lambert", "Make a spectrophotometer lab: a beam passes through a cuvette whose colour deepens with concentration, and the transmitted beam dims accordingly.",
    ["eps", "l", "c"], "{A: absorbance eps*l*c, Tr: transmittance 10^(-A)}.", lambda eps, l, c: dict(A=eps * l * c, Tr=10 ** (-eps * l * c)), [dict(eps=6220, l=1, c=1e-4), dict(eps=150, l=0.5, c=0.004)], ("c", 2e-4))
add("e24_nernst", "Create a membrane-potential lab showing ions crossing a cell membrane and a voltmeter reading the Nernst equilibrium potential.",
    ["z", "T", "co", "ci"], "{E: equilibrium potential in volts R*T/(z*F)*ln(co/ci)} with R = 8.314462618 and F = 96485.33212; also {EmV: E in millivolts}.",
    lambda z, T, co, ci: (lambda e: dict(E=e, EmV=1000 * e))(R * T / (z * FAR) * math.log(co / ci)), [dict(z=1, T=310, co=5, ci=140), dict(z=2, T=298, co=2, ci=0.0001)], ("co", 20))
add("e25_arrhenius", "Build a reaction-rate lab where molecules jostle faster as the temperature rises and an Arrhenius plot of ln k versus 1/T is drawn.",
    ["Af", "Ea", "T"], "{k: rate constant Af*exp(-Ea/(R*T)) with R = 8.314462618, lnk: natural log of k}.",
    lambda Af, Ea, T: dict(k=Af * math.exp(-Ea / (R * T)), lnk=math.log(Af) - Ea / (R * T)), [dict(Af=1e13, Ea=75000, T=300), dict(Af=4e10, Ea=52000, T=350)], ("T", 400))
add("e26_partial_pressure", "Make a gas-mixture lab with two colours of molecules bouncing in a box and a stacked pressure bar split into the two partial pressures.",
    ["n1", "n2", "P"], "{x1: mole fraction n1/(n1 + n2), p1: x1*P, p2: P - p1}.",
    lambda n1, n2, P: (lambda x: dict(x1=x, p1=x * P, p2=P - x * P))(n1 / (n1 + n2)), [dict(n1=0.78, n2=0.21, P=101325), dict(n1=3, n2=1, P=250000)], ("n2", 2))
add("e27_manning_channel", "Create an open-channel flow lab drawing a canal cross-section with water flowing along a sloped bed and the mean velocity from Manning's formula.",
    ["n", "Rh", "S"], "{V: mean velocity (1/n)*Rh^(2/3)*S^(1/2), Vkmh: V in km/h}.",
    lambda n, Rh, S: (lambda v: dict(V=v, Vkmh=3.6 * v))((1 / n) * Rh ** (2 / 3) * math.sqrt(S)), [dict(n=0.013, Rh=0.5, S=0.001), dict(n=0.035, Rh=1.8, S=0.0004)], ("S", 0.003))
add("e28_simply_supported_beam", "Build a beam-bending lab: a beam on two supports carries a centre point load, with the deflected shape exaggerated and a bending-moment triangle below.",
    ["Pl", "L", "Em", "Iz"], "{dmax: midspan deflection Pl*L^3/(48*Em*Iz), Mmax: maximum moment Pl*L/4}.",
    lambda Pl, L, Em, Iz: dict(dmax=Pl * L ** 3 / (48 * Em * Iz), Mmax=Pl * L / 4), [dict(Pl=10000, L=4, Em=2e11, Iz=8e-6), dict(Pl=1500, L=2.5, Em=1.1e10, Iz=3e-5)], ("L", 6))
add("e29_shaft_torsion", "Make a drive-shaft torsion lab: a solid round shaft twists under torque with a twisting line drawn along it and the shear stress at the surface.",
    ["Tq", "d", "Gm", "L"], "{J: polar moment pi*d^4/32, tau: surface shear 16*Tq/(pi*d^3), phi: twist angle Tq*L/(Gm*J) in radians}.",
    lambda Tq, d, Gm, L: (lambda J: dict(J=J, tau=16 * Tq / (math.pi * d ** 3), phi=Tq * L / (Gm * J)))(math.pi * d ** 4 / 32), [dict(Tq=500, d=0.04, Gm=8e10, L=1.2), dict(Tq=40, d=0.012, Gm=2.6e10, L=0.3)], ("Tq", 900))
add("e30_tensile_bar", "Create a tensile-test lab where a metal bar stretches under load, with a stress-strain line and the elongation drawn to an exaggerated scale.",
    ["F", "A", "Em", "L"], "{stress: F/A, strain: stress/Em, dL: strain*L}.",
    lambda F, A, Em, L: dict(stress=F / A, strain=F / (A * Em), dL=F * L / (A * Em)), [dict(F=20000, A=1e-4, Em=2e11, L=2), dict(F=800, A=3e-6, Em=7e10, L=0.5)], ("F", 40000))
add("e31_op_amp", "Build an op-amp amplifier lab drawing inverting and non-inverting circuits side by side with input and output sine waves to scale.",
    ["Rf", "Rin"], "{Ginv: inverting gain -Rf/Rin, Gnon: non-inverting gain 1 + Rf/Rin}.", lambda Rf, Rin: dict(Ginv=-Rf / Rin, Gnon=1 + Rf / Rin), [dict(Rf=100000, Rin=10000), dict(Rf=4700, Rin=22000)], ("Rf", 47000))
add("e32_led_resistor", "Make an LED current-limiting lab: a battery, resistor and LED in a loop, with the LED's brightness following the current and a resistor wattage warning.",
    ["Vs", "Vf", "I"], "{Rs: series resistance (Vs - Vf)/I, Pr: resistor dissipation (Vs - Vf)*I}.", lambda Vs, Vf, I: dict(Rs=(Vs - Vf) / I, Pr=(Vs - Vf) * I), [dict(Vs=5, Vf=2.0, I=0.02), dict(Vs=12, Vf=3.2, I=0.35)], ("I", 0.05))
add("e33_adc_quantizer", "Create an analogue-to-digital converter lab showing a smooth sine wave and its staircase digitised version, with the step size following the bit depth.",
    ["bits", "Vref"], "{lsb: step size Vref/2^bits, snr: ideal SNR in dB 6.02*bits + 1.76, levels: 2^bits}.",
    lambda bits, Vref: dict(lsb=Vref / 2 ** bits, snr=6.02 * bits + 1.76, levels=2 ** bits), [dict(bits=8, Vref=5), dict(bits=12, Vref=3.3)], ("bits", 4))
add("e34_aliasing", "Build a sampling lab drawing a sine wave, the sample dots taken from it, and the slower alias wave those dots appear to trace when sampling is too slow.",
    ["fs", "fsig"], "{falias: apparent frequency |fsig - fs*round(fsig/fs)| where round goes to the nearest integer, nyquist: fs/2}.",
    lambda fs, fsig: dict(falias=abs(fsig - fs * round(fsig / fs)), nyquist=fs / 2), [dict(fs=1000, fsig=1130), dict(fs=44100, fsig=30000)], ("fsig", 700))
add("e35_pwm", "Make a pulse-width-modulation lab showing the square wave, its duty cycle shading, and a motor icon spinning at a speed set by the average voltage.",
    ["Vh", "duty"], "{Vavg: Vh*duty/100, Vrms: Vh*sqrt(duty/100)} with duty in percent.", lambda Vh, duty: dict(Vavg=Vh * duty / 100, Vrms=Vh * math.sqrt(duty / 100)), [dict(Vh=12, duty=25), dict(Vh=3.3, duty=80)], ("duty", 60))
add("e36_exoplanet_transit", "Create a transit-photometry lab: a planet crosses its star's disc and a light curve dips by the fractional area it blocks.",
    ["Rp", "Rs"], "{depth: (Rp/Rs)^2, ppm: depth*1e6}.", lambda Rp, Rs: dict(depth=(Rp / Rs) ** 2, ppm=(Rp / Rs) ** 2 * 1e6), [dict(Rp=6.9911e7, Rs=6.957e8), dict(Rp=6.371e6, Rs=6.957e8)], ("Rp", 1e8))
add("e37_parallax", "Build a stellar-parallax lab with the Earth at opposite ends of its orbit, sight lines to a nearby star, and the star shifting against distant background stars.",
    ["p"], "{dpc: distance in parsecs 1/p with p in arcseconds, dly: distance in light-years 3.26156/p}.", lambda p: dict(dpc=1 / p, dly=3.26156 / p), [dict(p=0.7687), dict(p=0.0036)], ("p", 0.2))
add("e38_distance_modulus", "Make a star-brightness lab where you place a star at a distance and see its apparent and absolute magnitudes on a reversed magnitude scale.",
    ["mapp", "dpc"], "{Mabs: absolute magnitude mapp - 5*log10(dpc/10), mu: distance modulus 5*log10(dpc/10)}.",
    lambda mapp, dpc: dict(Mabs=mapp - 5 * math.log10(dpc / 10), mu=5 * math.log10(dpc / 10)), [dict(mapp=0.03, dpc=7.68), dict(mapp=12.5, dpc=2500)], ("dpc", 50))
add("e39_tidal_stretch", "Create a tidal-force lab showing a moon pulling unevenly on a planet's near and far sides, with stretching arrows and an exaggerated tidal bulge.",
    ["M", "Rb", "d"], "{at: differential tidal acceleration 2*G*M*Rb/d^3 with G = 6.674e-11}.", lambda M, Rb, d: dict(at=2 * G * M * Rb / d ** 3), [dict(M=7.342e22, Rb=6.371e6, d=3.844e8), dict(M=1.989e30, Rb=6.371e6, d=1.496e11)], ("d", 5e8))
add("e40_synodic", "Make a planetary-alignment lab with two planets orbiting a star at their own periods, flashing whenever they line up, and the synodic period shown.",
    ["T1", "T2"], "{S: synodic period 1/|1/T1 - 1/T2|, in the same unit as T1 and T2}.", lambda T1, T2: dict(S=1 / abs(1 / T1 - 1 / T2)), [dict(T1=365.25, T2=686.98), dict(T1=224.7, T2=365.25)], ("T2", 900))
assert len(T) == 40 and len({t["id"] for t in T}) == 40
