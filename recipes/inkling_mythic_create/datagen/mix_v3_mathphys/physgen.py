#!/usr/bin/env python3
"""PHYS_V problem families. Gold values computed with pint (unit-safe); each returns
(question, gold_quantity[pint], answer_unit_str, distractors[list of pint quantities] for MC variants)."""
import math, random
import pint
U = pint.UnitRegistry(); Q = U.Quantity
g0 = Q(9.81, 'm/s^2'); G = Q(6.674e-11, 'N*m^2/kg^2'); kB = Q(1.380649e-23, 'J/K'); NA = 6.02214076e23
h = Q(6.62607015e-34, 'J*s'); c = Q(2.99792458e8, 'm/s'); e = Q(1.602176634e-19, 'C'); me = Q(9.1093837e-31, 'kg')
eps0 = Q(8.8541878128e-12, 'F/m'); mu0 = Q(1.25663706212e-6, 'N/A^2'); R = Q(8.314462618, 'J/(mol*K)'); sigma = Q(5.670374419e-8, 'W/(m^2*K^4)')
CONST = ("Use g = 9.81 m/s^2, G = 6.674e-11 N m^2/kg^2, k_B = 1.380649e-23 J/K, R = 8.314 J/(mol K), h = 6.626e-34 J s, "
         "c = 2.998e8 m/s, e = 1.602e-19 C, m_e = 9.109e-31 kg, epsilon_0 = 8.854e-12 F/m, mu_0 = 1.2566e-6 N/A^2, "
         "sigma_SB = 5.670e-8 W/(m^2 K^4) where needed.")
def rr(r, a, b, nd=3):
    v = r.uniform(a, b); return float(f'{v:.{nd}g}')
FAM = []
def fam(area, fid):
    def d(f): FAM.append(dict(area=area, fid=fid, fn=f)); return f
    return d

# ---------- mechanics ----------
@fam('mechanics', 'incline_friction_accel')
def f1(r):
    th = rr(r, 15, 50); mu = rr(r, 0.05, 0.4, 2)
    a = g0 * (math.sin(math.radians(th)) - mu * math.cos(math.radians(th)))
    if a.magnitude <= 0.2: return None
    q = (f"A block slides down a {th} degree incline with kinetic friction coefficient {mu}. What is its acceleration "
         f"along the incline?")
    return q, a.to('m/s^2'), 'm/s^2', [g0 * math.sin(math.radians(th)), g0 * (math.sin(math.radians(th)) + mu * math.cos(math.radians(th)))]

@fam('mechanics', 'projectile_height_range')
def f2(r):
    v = rr(r, 8, 60); th = rr(r, 20, 75); h0 = rr(r, 0, 40)
    vy = v * math.sin(math.radians(th)); vx = v * math.cos(math.radians(th)); gg = 9.81
    tf = (vy + math.sqrt(vy * vy + 2 * gg * h0)) / gg
    q = (f"A ball is launched at {v} m/s at {th} degrees above the horizontal from a ledge {h0} m above level ground "
         f"(no air resistance). How far from the base of the ledge does it land?")
    return q, Q(vx * tf, 'm'), 'm', [Q(v * v * math.sin(2 * math.radians(th)) / gg, 'm')]

@fam('mechanics', 'rolling_incline_speed')
def f3(r):
    hgt = rr(r, 0.5, 8); kind = r.choice([('solid sphere', 2 / 5), ('hollow cylinder (thin ring)', 1.0), ('solid cylinder', 0.5), ('thin spherical shell', 2 / 3)])
    v = math.sqrt(2 * 9.81 * hgt / (1 + kind[1]))
    q = (f"A {kind[0]} rolls without slipping from rest down a ramp, dropping a vertical height of {hgt} m. "
         f"What is the speed of its centre at the bottom?")
    return q, Q(v, 'm/s'), 'm/s', [Q(math.sqrt(2 * 9.81 * hgt), 'm/s')]

@fam('mechanics', 'orbit_period')
def f4(r):
    M = rr(r, 1, 9) * 10 ** r.choice([23, 24, 25]); alt_km = rr(r, 200, 40000); Rp = rr(r, 2000, 70000)
    a = Q(Rp + alt_km, 'km')
    T = 2 * math.pi * ((a**3 / (G * Q(M, 'kg'))) ** 0.5)
    q = (f"A satellite circles a planet of mass {M:.3g} kg and radius {Rp} km at an altitude of {alt_km} km. "
         f"What is its orbital period?")
    return q, T.to('hour'), 'hour', [2 * math.pi * ((Q(alt_km, 'km')**3 / (G * Q(M, 'kg'))) ** 0.5)]

@fam('mechanics', 'elastic_collision_1d')
def f5(r):
    m1 = rr(r, 0.2, 5); m2 = rr(r, 0.2, 5); u1 = rr(r, 1, 12); u2 = -rr(r, 0, 6)
    v2 = (2 * m1 * u1 + (m2 - m1) * u2) / (m1 + m2)
    q = (f"A {m1} kg cart moving at {u1} m/s collides head-on, perfectly elastically, with a {m2} kg cart moving at "
         f"{abs(u2)} m/s in the opposite direction. What is the final velocity of the {m2} kg cart (positive = the first "
         f"cart's original direction)?")
    return q, Q(v2, 'm/s'), 'm/s', [Q((m1 * u1 + m2 * u2) / (m1 + m2), 'm/s')]

@fam('mechanics', 'shm_spring_energy')
def f6(r):
    m = rr(r, 0.1, 3); k = rr(r, 10, 800); A = rr(r, 0.01, 0.3); xx = round(A * r.uniform(0.1, 0.9), 4)
    v = math.sqrt(k / m * (A * A - xx * xx))
    q = (f"A {m} kg mass on a spring of stiffness {k} N/m oscillates with amplitude {A} m. What is its speed when "
         f"the displacement is {xx} m?")
    return q, Q(v, 'm/s'), 'm/s', [Q(math.sqrt(k / m) * A, 'm/s')]

@fam('mechanics', 'physical_pendulum')
def f7(r):
    L = rr(r, 0.3, 2.5)
    T = 2 * math.pi * math.sqrt(2 * L / (3 * 9.81))
    q = f"A uniform thin rod of length {L} m swings about a pivot at one end with small amplitude. What is its period?"
    return q, Q(T, 's'), 's', [Q(2 * math.pi * math.sqrt(L / 9.81), 's')]

# ---------- E&M ----------
@fam('E&M', 'capacitor_dielectric_energy')
def f8(r):
    A = rr(r, 0.001, 0.05); d = rr(r, 0.1, 5) * 1e-3; kap = rr(r, 1.5, 8, 2); V = rr(r, 5, 500)
    C = kap * eps0 * Q(A, 'm^2') / Q(d, 'm'); Ee = 0.5 * C * Q(V, 'V')**2
    q = (f"A parallel-plate capacitor has plate area {A} m^2, separation {d*1e3:.3g} mm, and is filled with a "
         f"dielectric of constant {kap}. It is charged to {V} V. How much energy does it store?")
    return q, Ee.to('microjoule'), 'microjoule', [(Ee / kap).to('microjoule')]

@fam('E&M', 'rc_charging_time')
def f9(r):
    Rv = rr(r, 1, 900) * 1e3; Cv = rr(r, 0.1, 100) * 1e-6; frac = r.choice([0.5, 0.632, 0.9, 0.95, 0.99])
    t = -Rv * Cv * math.log(1 - frac)
    q = (f"An uncharged {Cv*1e6:.3g} microfarad capacitor is charged through a {Rv/1e3:.3g} kilo-ohm resistor from "
         f"an ideal battery. How long until its voltage reaches {frac*100:g}% of the battery voltage?")
    return q, Q(t, 's'), 's', [Q(Rv * Cv * frac, 's')]

@fam('E&M', 'solenoid_inductance')
def f10(r):
    N = r.randrange(100, 3000); L = rr(r, 0.05, 0.6); rad = rr(r, 0.5, 4) * 1e-2
    Lind = mu0 * N**2 * math.pi * Q(rad, 'm')**2 / Q(L, 'm')
    q = (f"A long air-core solenoid has {N} turns wound uniformly over a length of {L} m with radius {rad*100:.3g} cm. "
         f"What is its self-inductance?")
    return q, Lind.to('mH'), 'mH', [(Lind / N).to('mH')]

@fam('E&M', 'charge_in_B_radius')
def f11(r):
    V = rr(r, 100, 20000); B = rr(r, 0.01, 1.5)
    v = (2 * e * Q(V, 'V') / me) ** 0.5; rad = me * v / (e * Q(B, 'T'))
    q = (f"An electron, accelerated from rest through {V} V, enters a uniform {B} T magnetic field perpendicular to "
         f"its velocity (non-relativistic). What is the radius of its circular path?")
    return q, rad.to('mm'), 'mm', [(rad * 2).to('mm')]

@fam('E&M', 'line_charge_field')
def f12(r):
    lam = rr(r, 0.5, 50) * 1e-9; d = rr(r, 0.01, 2)
    E_ = Q(lam, 'C/m') / (2 * math.pi * eps0 * Q(d, 'm'))
    q = (f"An infinitely long straight wire carries a uniform linear charge density of {lam*1e9:.3g} nC/m. What is "
         f"the magnitude of the electric field {d} m from the wire?")
    return q, E_.to('V/m'), 'V/m', [(E_ / 2).to('V/m')]

@fam('E&M', 'lc_resonance')
def f13(r):
    L = rr(r, 0.1, 50) * 1e-3; C = rr(r, 1, 900) * 1e-9
    f_ = 1 / (2 * math.pi * math.sqrt(L * C))
    q = f"An ideal LC circuit has L = {L*1e3:.3g} mH and C = {C*1e9:.3g} nF. What is its resonant frequency?"
    return q, Q(f_, 'Hz').to('kHz'), 'kHz', [Q(1 / math.sqrt(L * C), 'Hz').to('kHz')]

# ---------- thermo / stat mech ----------
@fam('thermo', 'adiabatic_compression_temp')
def f14(r):
    T1 = rr(r, 250, 400); ratio = rr(r, 2, 20); gas = r.choice([('monatomic ideal gas', 5 / 3), ('diatomic ideal gas', 7 / 5)])
    T2 = T1 * ratio ** (gas[1] - 1)
    q = (f"A {gas[0]} at {T1} K is compressed reversibly and adiabatically to 1/{ratio} of its original volume. "
         f"What is its final temperature?")
    return q, Q(T2, 'K'), 'K', [Q(T1 * ratio, 'K')]

@fam('thermo', 'carnot_work')
def f15(r):
    Th = rr(r, 400, 1200); Tc = rr(r, 250, Th - 50); Qh = rr(r, 100, 5000)
    W = Qh * (1 - Tc / Th)
    q = (f"A reversible engine runs between reservoirs at {Th} K and {Tc} K and absorbs {Qh} J from the hot "
         f"reservoir per cycle. How much work does it do per cycle?")
    return q, Q(W, 'J'), 'J', [Q(Qh * Tc / Th, 'J')]

@fam('thermo', 'entropy_isothermal_expansion')
def f16(r):
    n = rr(r, 0.2, 5); ratio = rr(r, 1.5, 10)
    dS = n * 8.314462618 * math.log(ratio)
    q = (f"{n} mol of an ideal gas expands isothermally and reversibly to {ratio} times its initial volume. "
         f"What is the entropy change of the gas?")
    return q, Q(dS, 'J/K'), 'J/K', [Q(n * 8.314462618 * ratio, 'J/K')]

@fam('thermo', 'rms_speed')
def f17(r):
    gas = r.choice([('helium', 4.0026e-3), ('nitrogen (N2)', 28.014e-3), ('oxygen (O2)', 31.998e-3), ('argon', 39.948e-3), ('hydrogen (H2)', 2.016e-3)])
    T = rr(r, 100, 2000)
    v = math.sqrt(3 * 8.314462618 * T / gas[1])
    q = f"What is the root-mean-square speed of {gas[0]} molecules (molar mass {gas[1]*1e3:.4g} g/mol) at {T} K?"
    return q, Q(v, 'm/s'), 'm/s', [Q(math.sqrt(8 * 8.314462618 * T / (math.pi * gas[1])), 'm/s')]

@fam('thermo', 'two_level_occupation')
def f18(r):
    dE = rr(r, 0.01, 0.3); T = rr(r, 50, 1500)
    x = dE * 1.602176634e-19 / (1.380649e-23 * T); p = math.exp(-x) / (1 + math.exp(-x))
    q = (f"A two-level system has non-degenerate levels separated by {dE} eV and is in thermal equilibrium at {T} K. "
         f"What fraction of systems occupy the upper level?")
    return q, Q(p, 'dimensionless'), 'dimensionless', [Q(math.exp(-x), 'dimensionless')]

@fam('thermo', 'blackbody_power')
def f19(r):
    T = rr(r, 300, 6000); rad = rr(r, 0.01, 1); em = rr(r, 0.3, 1.0, 2)
    P = em * sigma * 4 * math.pi * Q(rad, 'm')**2 * Q(T, 'K')**4
    q = (f"A sphere of radius {rad} m with emissivity {em} is held at {T} K. What power does it radiate "
         f"(ignore absorption from the surroundings)?")
    return q, P.to('W'), 'W', [(P / em).to('W')]

@fam('thermo', 'calorimetry_mix')
def f20(r):
    m1 = rr(r, 0.1, 2); T1 = rr(r, 60, 95); m2 = rr(r, 0.1, 2); T2 = rr(r, 1, 30)
    Tf = (m1 * T1 + m2 * T2) / (m1 + m2)
    q = (f"{m1} kg of water at {T1} degrees C is mixed with {m2} kg of water at {T2} degrees C in an insulated "
         f"container. What is the final temperature in degrees Celsius?")
    return q, Q(Tf, 'dimensionless'), 'degC', [Q((T1 + T2) / 2, 'dimensionless')]

# ---------- waves / optics ----------
@fam('waves/optics', 'string_harmonic')
def f21(r):
    L = rr(r, 0.3, 2); Tn = rr(r, 20, 500); mu = rr(r, 0.5, 20) * 1e-3; nn = r.randrange(1, 6)
    f_ = nn / (2 * L) * math.sqrt(Tn / mu)
    q = (f"A string of length {L} m and linear density {mu*1e3:.3g} g/m is fixed at both ends under {Tn} N of "
         f"tension. What is the frequency of its harmonic number {nn}?")
    return q, Q(f_, 'Hz'), 'Hz', [Q(f_ / nn, 'Hz')]

@fam('waves/optics', 'doppler_moving_source')
def f22(r):
    f0 = rr(r, 200, 2000); vs = rr(r, 5, 80); vsound = 343.0
    f_ = f0 * vsound / (vsound - vs)
    q = (f"A source emitting {f0} Hz moves directly toward a stationary listener at {vs} m/s. With the speed of "
         f"sound 343 m/s, what frequency does the listener hear?")
    return q, Q(f_, 'Hz'), 'Hz', [Q(f0 * (vsound + vs) / vsound, 'Hz')]

@fam('waves/optics', 'thin_lens_image')
def f23(r):
    f_ = rr(r, 5, 50) * r.choice([1, -1]); do = rr(r, 5, 120)
    if abs(do - f_) < 1: return None
    di = 1 / (1 / f_ - 1 / do); m = -di / do
    q = (f"An object stands {do} cm in front of a thin {'converging' if f_ > 0 else 'diverging'} lens of focal length "
         f"{abs(f_)} cm. What is the lateral magnification of the image (signed, negative = inverted)?")
    return q, Q(m, 'dimensionless'), 'dimensionless', [Q(-m, 'dimensionless')]

@fam('waves/optics', 'double_slit_fringe')
def f24(r):
    lam = rr(r, 400, 700); d = rr(r, 0.05, 1) * 1e-3; L = rr(r, 0.5, 4)
    y = lam * 1e-9 * L / d
    q = (f"Light of wavelength {lam} nm passes through two slits {d*1e3:.3g} mm apart onto a screen {L} m away. "
         f"What is the spacing between adjacent bright fringes (small angles)?")
    return q, Q(y, 'm').to('mm'), 'mm', [Q(y / 2, 'm').to('mm')]

@fam('waves/optics', 'brewster_tir')
def f25(r):
    n1 = rr(r, 1.0, 1.1, 3); n2 = rr(r, 1.3, 2.4, 3)
    which = r.choice(['Brewster', 'critical'])
    if which == 'Brewster':
        a = math.degrees(math.atan(n2 / n1))
        q = (f"Light in a medium of index {n1} hits a flat interface with a medium of index {n2}. At what angle of "
             f"incidence (degrees) is the reflected light completely polarized?")
        dis = [math.degrees(math.asin(n1 / n2))]
    else:
        a = math.degrees(math.asin(n1 / n2))
        q = (f"Light travels inside glass of index {n2} toward a boundary with a medium of index {n1}. What is the "
             f"critical angle (degrees) for total internal reflection?")
        dis = [math.degrees(math.atan(n2 / n1))]
    return q, Q(a, 'dimensionless'), 'degree', [Q(x, 'dimensionless') for x in dis]

# ---------- fluids ----------
@fam('fluids', 'torricelli_drain')
def f26(r):
    H = rr(r, 0.3, 5); At = rr(r, 0.05, 2); Ah = rr(r, 0.5, 20) * 1e-4
    t = At / Ah * math.sqrt(2 * H / 9.81)
    q = (f"A cylindrical open tank of cross-section {At} m^2 is filled with water to depth {H} m and drains through "
         f"a small hole of area {Ah*1e4:.3g} cm^2 in its base (ideal Torricelli outflow). How long does it take to empty?")
    return q, Q(t, 's'), 's', [Q(At / Ah * H / math.sqrt(2 * 9.81 * H), 's')]

@fam('fluids', 'poiseuille_flow')
def f27(r):
    Rr = rr(r, 0.2, 5) * 1e-3; L = rr(r, 0.1, 3); dP = rr(r, 100, 50000); mu_ = rr(r, 0.8, 50) * 1e-3
    Qv = math.pi * Rr**4 * dP / (8 * mu_ * L)
    q = (f"A fluid of viscosity {mu_*1e3:.3g} mPa s flows steadily and laminarly through a pipe of radius "
         f"{Rr*1e3:.3g} mm and length {L} m under a pressure drop of {dP} Pa. What is the volumetric flow rate?")
    return q, Q(Qv, 'm^3/s').to('mL/s'), 'mL/s', [Q(math.pi * Rr**4 * dP / (4 * mu_ * L), 'm^3/s').to('mL/s')]

@fam('fluids', 'buoyancy_fraction')
def f28(r):
    rho = rr(r, 300, 990); rhof = r.choice([(1000, 'fresh water'), (1025, 'seawater'), (13600, 'mercury')])
    if rho >= rhof[0]: return None
    q = (f"A solid block of density {rho} kg/m^3 floats in {rhof[1]} (density {rhof[0]} kg/m^3). What fraction of "
         f"its volume is submerged?")
    return q, Q(rho / rhof[0], 'dimensionless'), 'dimensionless', [Q(1 - rho / rhof[0], 'dimensionless')]

@fam('fluids', 'stokes_terminal')
def f29(r):
    a = rr(r, 10, 500) * 1e-6; rp = rr(r, 1100, 8000); mu_ = rr(r, 1, 1500) * 1e-3; rf = 1000.0
    v = 2 * (rp - rf) * 9.81 * a * a / (9 * mu_)
    q = (f"A small sphere of radius {a*1e6:.3g} micrometres and density {rp} kg/m^3 settles in a liquid of density "
         f"1000 kg/m^3 and viscosity {mu_*1e3:.3g} mPa s. Assuming Stokes drag, what is its terminal speed?")
    return q, Q(v, 'm/s').to('mm/s'), 'mm/s', [Q(2 * rp * 9.81 * a * a / (9 * mu_), 'm/s').to('mm/s')]

# ---------- relativity ----------
@fam('relativity', 'time_dilation_muon')
def f30(r):
    beta = rr(r, 0.9, 0.9995, 4); tau = 2.197e-6
    gam = 1 / math.sqrt(1 - beta * beta); d = gam * beta * 2.99792458e8 * tau
    q = (f"A muon (proper mean lifetime 2.197 microseconds) moves at {beta}c. How far does it travel in the lab "
         f"frame during one mean lifetime?")
    return q, Q(d, 'm').to('km'), 'km', [Q(beta * 2.99792458e8 * tau, 'm').to('km')]

@fam('relativity', 'relativistic_ke_speed')
def f31(r):
    KE = rr(r, 0.05, 20); m = r.choice([('electron', 0.51099895), ('proton', 938.272)])
    gam = 1 + KE / m[1]; beta = math.sqrt(1 - 1 / gam**2)
    q = f"An {m[0]} (rest energy {m[1]} MeV) has kinetic energy {KE} MeV. What is its speed as a fraction of c?"
    return q, Q(beta, 'dimensionless'), 'dimensionless', [Q(min(0.9999, math.sqrt(2 * KE / m[1])), 'dimensionless')]

@fam('relativity', 'velocity_addition')
def f32(r):
    u = rr(r, 0.2, 0.95, 3); v = rr(r, 0.2, 0.95, 3)
    w = (u + v) / (1 + u * v)
    q = (f"In frame S', a probe moves at {u}c along +x. Frame S' itself moves at {v}c along +x relative to S. What "
         f"is the probe's speed in S, as a fraction of c?")
    return q, Q(w, 'dimensionless'), 'dimensionless', [Q(min(u + v, 0.999), 'dimensionless')]

# ---------- quantum ----------
@fam('quantum', 'particle_in_box_transition')
def f33(r):
    L = rr(r, 0.2, 3) * 1e-9; n1 = r.randrange(1, 4); n2 = n1 + r.randrange(1, 4)
    dE = (6.62607015e-34**2 / (8 * 9.1093837e-31 * L * L)) * (n2**2 - n1**2)
    lam = 6.62607015e-34 * 2.99792458e8 / dE
    q = (f"An electron is confined in a 1D infinite square well of width {L*1e9:.3g} nm. What is the wavelength of "
         f"the photon emitted in the transition n={n2} -> n={n1}?")
    return q, Q(lam, 'm').to('nm'), 'nm', [Q(lam * (n2**2 - n1**2) / (n2 - n1)**2, 'm').to('nm')]

@fam('quantum', 'hydrogen_line')
def f34(r):
    n1 = r.randrange(1, 4); n2 = n1 + r.randrange(1, 5)
    inv = 1.0973731568e7 / (1 + 9.1093837e-31 / 1.67262192e-27) * (1 / n1**2 - 1 / n2**2)
    q = (f"Using the reduced-mass-corrected Rydberg constant for hydrogen (R_H = 1.09678e7 1/m), what is the "
         f"wavelength of the photon emitted in the n={n2} -> n={n1} transition?")
    return q, Q(1 / inv, 'm').to('nm'), 'nm', [Q(1 / (1.0973731568e7 * (1 / n1 - 1 / n2)), 'm').to('nm')]

@fam('quantum', 'de_broglie_electron')
def f35(r):
    V = rr(r, 10, 5000)
    p = math.sqrt(2 * 9.1093837e-31 * 1.602176634e-19 * V); lam = 6.62607015e-34 / p
    q = f"What is the (non-relativistic) de Broglie wavelength of an electron accelerated from rest through {V} V?"
    return q, Q(lam, 'm').to('pm'), 'pm', [Q(6.62607015e-34 / (9.1093837e-31 * math.sqrt(1.602176634e-19 * V / 9.1093837e-31)), 'm').to('pm')]

@fam('quantum', 'tunneling_estimate')
def f36(r):
    V0 = rr(r, 2, 10); E_ = rr(r, 0.5, V0 - 0.5); a = rr(r, 0.1, 1) * 1e-9
    kap = math.sqrt(2 * 9.1093837e-31 * (V0 - E_) * 1.602176634e-19) / 1.054571817e-34
    T = math.exp(-2 * kap * a)
    q = (f"Estimate the probability that an electron with energy {E_} eV tunnels through a rectangular barrier of "
         f"height {V0} eV and width {a*1e9:.3g} nm using the thick-barrier approximation T ~ exp(-2 kappa a).")
    return q, Q(T, 'dimensionless'), 'dimensionless', [Q(math.exp(-kap * a), 'dimensionless')]

@fam('quantum', 'photoelectric_stopping')
def f37(r):
    lam = rr(r, 150, 450); W = rr(r, 2.0, 5.0)
    Eph = 1239.84198 / lam; K = Eph - W
    if K <= 0.05: return None
    q = (f"Light of wavelength {lam} nm illuminates a metal with work function {W} eV. What is the stopping potential?")
    return q, Q(K, 'V'), 'V', [Q(Eph, 'V')]
