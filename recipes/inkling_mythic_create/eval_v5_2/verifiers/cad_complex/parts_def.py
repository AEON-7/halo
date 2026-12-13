"""12-part Complex CAD Challenge: multi-feature mechanical parts. prompt (cad32 house style), gold CadQuery solution,
spec bbox / bbox_min and feature probes [x,y,z,inside]. Scored by cad_lib.verify (copied verbatim from final_pack/cad32_3dprint)."""
import json, math
FMT = "\n\nReply with a short design note and then ONE complete Python code block that starts with `import cadquery as cq` and assigns the finished solid (a single connected solid) to a variable named `result`."
P = []
def add(id, cat, title, prompt, gold, bbox, bmin, probes):
    P.append(dict(id=id, category=cat, title=title, prompt=" ".join(prompt.split()) + FMT, gold=gold.strip() + "\n", params=dict(bbox=bbox, bbox_min=bmin, probes=probes)))

add("planet_carrier", "drivetrain", "Planetary gear carrier plate (3-arm spider)", """
A planetary gear carrier plate (all dimensions in mm, Z up). The spider is a 10 mm thick plate (Z = 0 to 10) made of a central disc of
50 mm diameter on the Z axis plus three straight arms, each 24 mm wide, running from the origin out to radius 50 along the directions
90, 210 and 330 degrees measured from +X toward +Y (so one arm points along +Y). At the end of each arm, centred at radius 50 on the arm
axis, there is a planet pin boss: a 30 mm diameter cylinder from Z = 0 to Z = 16, with a 10 mm diameter pin hole straight through it
along Z. A central keyed hub, a 40 mm diameter cylinder from Z = 0 to Z = 20, sits on the Z axis; it has a 20 mm diameter bore straight
through along Z and a 6 mm wide keyway (from Y = -3 to Y = 3) cut through the full height from the bore out to X = 13. Each arm has a
12 mm diameter lightening hole straight through the plate, centred on the arm axis at radius 28. Put a 1 mm x 45 degree chamfer on the
top circular outer edge of the hub (at Z = 20).""", """
import cadquery as cq
import math
plate = cq.Workplane("XY").circle(25).extrude(10)
for a in (90, 210, 330):
    arm = cq.Workplane("XY").center(25, 0).rect(50, 24).extrude(10).rotate((0, 0, 0), (0, 0, 1), a)
    boss = cq.Workplane("XY").center(50 * math.cos(math.radians(a)), 50 * math.sin(math.radians(a))).circle(15).extrude(16)
    plate = plate.union(arm).union(boss)
hub = cq.Workplane("XY").circle(20).extrude(20).faces(">Z").edges().chamfer(1)
result = plate.union(hub)
result = result.cut(cq.Workplane("XY").circle(10).extrude(20))
result = result.cut(cq.Workplane("XY").center(6.5, 0).rect(13, 6).extrude(20))
for a in (90, 210, 330):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    result = result.cut(cq.Workplane("XY").center(50 * c, 50 * s).circle(5).extrude(16))
    result = result.cut(cq.Workplane("XY").center(28 * c, 28 * s).circle(6).extrude(10))
""", [116.6, 105, 20], [-58.3, -40, 0],
    [[0, 0, 5, 0], [12, 0, 5, 0], [0, -15, 15, 1], [0, 50, 8, 0], [0, 61, 13, 1], [11, 30, 13, 0], [0, 28, 5, 0], [9, 28, 5, 1], [40, 10, 5, 0],
     [-43.3, -25, 8, 0], [-43.3, -36, 13, 1], [-24.25, -14, 5, 0]])

add("pump_volute", "fluid", "Flanged centrifugal pump volute housing", """
A centrifugal pump housing (mm, Z up). The chamber is a cylinder of 120 mm outer diameter on the Z axis from Z = 0 to Z = 60. A base
mounting flange, a 160 mm diameter disc from Z = 0 to Z = 8, is merged with it; the flange has six 9 mm diameter bolt holes straight
through along Z on a 140 mm pitch circle at 0, 60, 120, 180, 240 and 300 degrees from +X. A tangential discharge nozzle is a tube of
30 mm outer diameter whose axis is parallel to X at Y = 40, Z = 30, running from X = 0 to X = 90. Union the chamber, flange and nozzle
first, then cut the internal volute cavity: a 100 mm diameter cylinder on the Z axis from Z = 6 to Z = 54 (this also removes any nozzle
material inside the chamber), then the 20 mm diameter nozzle bore along the nozzle axis from X = 0 to X = 90 so it opens into the cavity,
and finally a 40 mm diameter central suction bore through the top wall (Z = 54 to 60) on the Z axis.""", """
import cadquery as cq
import math
body = cq.Workplane("XY").circle(60).extrude(60)
flange = cq.Workplane("XY").circle(80).extrude(8)
noz = cq.Workplane("YZ").center(40, 30).circle(15).extrude(90)
result = body.union(flange).union(noz)
result = result.cut(cq.Workplane("XY").workplane(offset=6).circle(50).extrude(48))
result = result.cut(cq.Workplane("YZ").center(40, 30).circle(10).extrude(90))
result = result.cut(cq.Workplane("XY").workplane(offset=54).circle(20).extrude(6))
pts = [(70 * math.cos(math.radians(a)), 70 * math.sin(math.radians(a))) for a in range(0, 360, 60)]
result = result.cut(cq.Workplane("XY").pushPoints(pts).circle(4.5).extrude(8))
""", [170, 160, 60], [-80, -80, 0],
    [[0, 0, 30, 0], [0, 0, 57, 0], [0, -55, 30, 1], [70, 40, 30, 0], [70, 52, 30, 1], [70, 40, 48, 0], [70, 0, 4, 0], [0, 70, 4, 1], [0, 0, 3, 1],
     [-35, 60.62, 4, 0], [0, 30, 57, 1], [85, 40, 30, 0]])

add("radial_heatsink", "thermal", "Radial-fin cylindrical LED/CPU heatsink", """
A radial-fin cylindrical heatsink (mm, Z up). A mounting flange is a 110 mm diameter disc from Z = 0 to Z = 5 centred on the Z axis.
On top of it stands a solid core, a 30 mm diameter cylinder on the Z axis from Z = 0 to Z = 50. Sixteen flat radial fins, each 2 mm
thick, 40 mm long (from the axis out to radius 40) and running from Z = 5 to Z = 50, are arrayed every 22.5 degrees starting with one
centred on the +X axis; each fin is centred on its radial line. An 8 mm diameter thru-bore runs along the Z axis through the whole part.
The flange has four countersunk M4 holes: 4.5 mm diameter straight through along Z, with a 90 degree countersink of 9 mm diameter at the
top face of the flange (Z = 5), on a 92 mm pitch circle at 45, 135, 225 and 315 degrees.""", """
import cadquery as cq
import math
result = cq.Workplane("XY").circle(55).extrude(5)
result = result.union(cq.Workplane("XY").circle(15).extrude(50))
for i in range(16):
    fin = cq.Workplane("XY").workplane(offset=5).center(20, 0).rect(40, 2).extrude(45).rotate((0, 0, 0), (0, 0, 1), 22.5 * i)
    result = result.union(fin)
result = result.cut(cq.Workplane("XY").circle(4).extrude(50))
pts = [(46 * math.cos(math.radians(a)), 46 * math.sin(math.radians(a))) for a in (45, 135, 225, 315)]
result = result.faces(">Z[1]").workplane(centerOption="ProjectedOrigin", origin=(0, 0, 5)).pushPoints(pts).cskHole(4.5, 9, 90)
""", [110, 110, 50], [-55, -55, 0],
    [[0, 0, 25, 0], [10, 0, 25, 1], [30, 0, 25, 1], [29.42, 5.85, 25, 0], [45, 0, 25, 0], [0, 30, 25, 1], [32.53, 32.53, 2.5, 0], [35.03, 32.53, 4.9, 0],
     [35.03, 32.53, 0.5, 1], [21.21, 21.21, 40, 1], [50, 0, 2.5, 1]])

def naca_pts(c=200.0, t=0.12, n=80):
    xs = [c * (1 - math.cos(math.pi * i / n)) / 2 for i in range(n + 1)]
    yt = lambda x: 5 * t * c * (0.2969 * math.sqrt(x / c) - 0.1260 * (x / c) - 0.3516 * (x / c) ** 2 + 0.2843 * (x / c) ** 3 - 0.1015 * (x / c) ** 4)
    up = [(x, yt(x)) for x in xs]; lo = [(x, -yt(x)) for x in xs[1:]]
    return up[::-1] + lo
add("wing_rib", "aerospace", "Aerospace wing rib with spar cutouts and flanged lightening holes", """
An aircraft wing rib (mm). Its outline in the XY plane is a symmetric NACA 0012 airfoil with 200 mm chord: leading edge at the origin,
chord along +X to the trailing edge at X = 200, half-thickness y_t = 5*0.12*200*(0.2969*sqrt(u) - 0.1260*u - 0.3516*u^2 + 0.2843*u^3 -
0.1015*u^4) with u = X/200 (open trailing edge as given by the formula), mirrored about Y = 0. The rib web is that outline extruded from
Z = 0 to Z = 8. Two circular spar cutouts go straight through along Z, both centred on Y = 0: a 14 mm diameter front-spar hole at X = 50
and a 10 mm diameter rear-spar hole at X = 140. Three 12 mm diameter lightening holes go straight through at X = 75, 95 and 115 (Y = 0),
and each lightening hole has a raised flange lip around it on the top face: a ring of 18 mm outer diameter (12 mm inner) from Z = 8 to
Z = 10.""", """
import cadquery as cq
import math
def naca_pts(c=200.0, t=0.12, n=80):
    xs = [c * (1 - math.cos(math.pi * i / n)) / 2 for i in range(n + 1)]
    yt = lambda x: 5 * t * c * (0.2969 * math.sqrt(x / c) - 0.1260 * (x / c) - 0.3516 * (x / c) ** 2 + 0.2843 * (x / c) ** 3 - 0.1015 * (x / c) ** 4)
    up = [(x, yt(x)) for x in xs]; lo = [(x, -yt(x)) for x in xs[1:]]
    return up[::-1] + lo
result = cq.Workplane("XY").polyline(naca_pts()).close().extrude(8)
for x in (75, 95, 115):
    result = result.union(cq.Workplane("XY").workplane(offset=8).center(x, 0).circle(9).extrude(2))
result = result.cut(cq.Workplane("XY").pushPoints([(75, 0), (95, 0), (115, 0)]).circle(6).extrude(10))
result = result.cut(cq.Workplane("XY").center(50, 0).circle(7).extrude(8))
result = result.cut(cq.Workplane("XY").center(140, 0).circle(5).extrude(8))
""", [200, 24.0, 10], [0, -12.0, 0],
    [[50, 0, 4, 0], [140, 0, 4, 0], [75, 0, 4, 0], [75, 7.5, 9, 1], [85, 0, 9, 0], [85, 0, 4, 1], [62, 0, 4, 1], [100, 11.5, 4, 0], [190, 0, 4, 1],
     [115, 0, 9, 0], [95, -7.5, 9, 1], [130, 0, 4, 1], [5, 0, 4, 1]])

add("pillow_block", "bearing", "4-bolt pillow-block bearing housing", """
A pillow-block bearing housing (mm, Z up); the shaft axis is parallel to Y at X = 0, Z = 45. Base plate: X = -60 to 60, Y = -20 to 20,
Z = 0 to 12. Pedestal: a block X = -30 to 30, Y = -20 to 20, Z = 0 to 45, unioned with a housing cylinder of 60 mm diameter on the
shaft axis spanning Y = -20 to 20. Two triangular gusset ribs, 8 mm thick (Y = -4 to 4): the +X gusset has corners (X, Z) = (30, 12),
(45, 12) and (30, 35), the -X gusset is its mirror image. Stepped bearing bore on the shaft axis: a 40 mm diameter bore straight
through (Y = -20 to 20) plus a 47 mm diameter bearing seat from Y = -14 to Y = 14, leaving 6 mm shoulders at both faces. A 6 mm
diameter grease port runs along Z at X = 0, Y = 0 from the top of the housing (Z = 75) down into the bearing seat. Four 10 mm diameter
mounting holes go straight through the base plate along Z at X = -48 and 48, Y = -10 and 10.""", """
import cadquery as cq
base = cq.Workplane("XY").box(120, 40, 12, centered=(True, True, False))
ped = cq.Workplane("XY").box(60, 40, 45, centered=(True, True, False))
hous = cq.Workplane("XZ").center(0, 45).circle(30).extrude(20, both=True)
g1 = cq.Workplane("XZ").polyline([(30, 12), (45, 12), (30, 35)]).close().extrude(4, both=True)
g2 = cq.Workplane("XZ").polyline([(-30, 12), (-45, 12), (-30, 35)]).close().extrude(4, both=True)
result = base.union(ped).union(hous).union(g1).union(g2)
result = result.cut(cq.Workplane("XZ").center(0, 45).circle(20).extrude(20, both=True))
result = result.cut(cq.Workplane("XZ").center(0, 45).circle(23.5).extrude(14, both=True))
result = result.cut(cq.Workplane("XY").workplane(offset=45).circle(3).extrude(31))
result = result.cut(cq.Workplane("XY").pushPoints([(-48, -10), (-48, 10), (48, -10), (48, 10)]).circle(5).extrude(12))
""", [120, 40, 75], [-60, -20, 0],
    [[0, 0, 45, 0], [0, -17, 66.5, 1], [0, 0, 66.5, 0], [0, 0, 72, 0], [4, 0, 72, 1], [48, 10, 6, 0], [48, 0, 6, 1], [36, 0, 15, 1], [36, 10, 15, 0],
     [40, 0, 30, 0], [-36, 0, 15, 1], [-48, -10, 6, 0], [0, 17, 23.5, 1]])

add("pneumatic_manifold", "fluid", "Multi-port pneumatic manifold block", """
A pneumatic manifold block (mm, Z up): a rectangular block X = -50 to 50, Y = -25 to 25, Z = 0 to 40 with every one of its 12 outer
edges chamfered 2 mm x 45 degrees. A 12 mm diameter main gallery bore runs along X straight through the full length at Y = 0, Z = 20.
Four 8 mm diameter top ports run down along Z from the top face (Z = 40) to the gallery axis (Z = 20) at X = -36, -12, 12 and 36,
Y = 0; each port has a 14 mm diameter counterbore 5 mm deep at the top face. Two 6.6 mm diameter side mounting bores go straight through
along Y at X = -24 and 24, Z = 8.""", """
import cadquery as cq
result = cq.Workplane("XY").box(100, 50, 40, centered=(True, True, False)).edges().chamfer(2)
result = result.cut(cq.Workplane("YZ").workplane(offset=-50).center(0, 20).circle(6).extrude(100))
pts = [(-36, 0), (-12, 0), (12, 0), (36, 0)]
result = result.cut(cq.Workplane("XY").workplane(offset=20).pushPoints(pts).circle(4).extrude(20))
result = result.cut(cq.Workplane("XY").workplane(offset=35).pushPoints(pts).circle(7).extrude(5))
result = result.cut(cq.Workplane("XZ").pushPoints([(-24, 8), (24, 8)]).circle(3.3).extrude(25, both=True))
""", [100, 50, 40], [-50, -25, 0],
    [[0, 0, 20, 0], [-36, 0, 30, 0], [12, 0, 30, 0], [12, 5, 30, 1], [12, 6, 38, 0], [0, 0, 30, 1], [24, 0, 8, 0], [24, 0, 3, 1], [49.5, 24.5, 20, 0],
     [0, 0, 2, 1], [-49.5, 0, 0.5, 0], [-36, 6, 38, 0], [45, 0, 20, 0]])

add("ujoint_yoke", "drivetrain", "Universal-joint yoke fork", """
A universal-joint yoke (mm, Z up), built along the Z axis. Shaft hub: a 40 mm diameter cylinder from Z = 0 to Z = 25. Transition neck:
a cone frustum from 40 mm diameter at Z = 25 to 60 mm diameter at Z = 35. Yoke base: a 64 mm diameter disc from Z = 35 to Z = 45.
Two parallel clevis ears, each 8 mm thick, occupy X = -32 to -24 and X = 24 to 32; seen along X each ear is the union of a rectangle
Y = -20 to 20, Z = 45 to 72 and a half-disc of radius 20 centred at (Y = 0, Z = 72) on top, so the ear tops are fully rounded up to
Z = 92. A 16 mm diameter cross-bore runs along X through both ears, concentric with the ear rounding, at Y = 0, Z = 72. The hub has a
20 mm diameter blind shaft bore on the Z axis from Z = 0 up to Z = 35 and a 6 mm wide keyway (Y = -3 to 3) from the bore out to
X = 12.8 over the same Z = 0 to 35.""", """
import cadquery as cq
hub = cq.Workplane("XY").circle(20).extrude(25)
neck = cq.Workplane("XY").workplane(offset=25).circle(20).workplane(offset=10).circle(30).loft()
disc = cq.Workplane("XY").workplane(offset=35).circle(32).extrude(10)
result = hub.union(neck).union(disc)
for x0 in (-32, 24):
    ear = (cq.Workplane("YZ").workplane(offset=x0).center(0, 58.5).rect(40, 27).extrude(8)
           .union(cq.Workplane("YZ").workplane(offset=x0).center(0, 72).circle(20).extrude(8)))
    ear = ear.cut(cq.Workplane("XY").workplane(offset=10).rect(200, 200).extrude(35))
    result = result.union(ear)
result = result.cut(cq.Workplane("YZ").workplane(offset=-40).center(0, 72).circle(8).extrude(80))
result = result.cut(cq.Workplane("XY").circle(10).extrude(35))
result = result.cut(cq.Workplane("XY").center(6.4, 0).rect(12.8, 6).extrude(35))
""", [64, 64, 92], [-32, -32, 0],
    [[0, 0, 10, 0], [12, 0, 10, 0], [-12, 0, 10, 1], [0, 0, 40, 1], [28, 0, 72, 0], [28, 0, 85, 1], [28, 15, 88, 0], [0, 0, 60, 0], [28, -18, 50, 1],
     [-28, 0, 72, 0], [-28, 0, 60, 1], [0, 27, 30, 0]])

def vane_poly(th):
    a0, a1 = math.radians(th), math.radians(th + 30)
    p0 = (18 * math.cos(a0), 18 * math.sin(a0)); p1 = (58 * math.cos(a1), 58 * math.sin(a1))
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]; L = math.hypot(dx, dy); nx, ny = -dy / L * 1.5, dx / L * 1.5
    return [(p0[0] + nx, p0[1] + ny), (p1[0] + nx, p1[1] + ny), (p1[0] - nx, p1[1] - ny), (p0[0] - nx, p0[1] - ny)]
add("impeller_6blade", "fluid", "6-blade radial impeller wheel", """
A six-blade radial impeller (mm, Z up). Backplate shroud: a 120 mm diameter disc on the Z axis from Z = 0 to Z = 5. Tapered hub: a cone
frustum on the Z axis from 40 mm diameter at Z = 5 to 28 mm diameter at Z = 30. Six straight swept-back vanes stand on the backplate
from Z = 5 to Z = 20; each vane is a 3 mm thick wall whose centre line runs from the point at radius 18 and polar angle theta to the
point at radius 58 and polar angle theta + 30 degrees (angles from +X toward +Y), with the wall thickness split equally on both sides of
the centre line and square ends; the six vanes use theta = 0, 60, 120, 180, 240 and 300 degrees. A 12 mm diameter bore runs along the
Z axis through the whole part (Z = 0 to 30), with a 4 mm wide keyway (Y = -2 to 2) from the bore out to X = 7.8 over the full height.""", """
import cadquery as cq
import math
def vane_poly(th):
    a0, a1 = math.radians(th), math.radians(th + 30)
    p0 = (18 * math.cos(a0), 18 * math.sin(a0)); p1 = (58 * math.cos(a1), 58 * math.sin(a1))
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]; L = math.hypot(dx, dy); nx, ny = -dy / L * 1.5, dx / L * 1.5
    return [(p0[0] + nx, p0[1] + ny), (p1[0] + nx, p1[1] + ny), (p1[0] - nx, p1[1] - ny), (p0[0] - nx, p0[1] - ny)]
result = cq.Workplane("XY").circle(60).extrude(5)
result = result.union(cq.Workplane("XY").workplane(offset=5).circle(20).workplane(offset=25).circle(14).loft())
for th in range(0, 360, 60):
    result = result.union(cq.Workplane("XY").workplane(offset=5).polyline(vane_poly(th)).close().extrude(15))
result = result.cut(cq.Workplane("XY").circle(6).extrude(30))
result = result.cut(cq.Workplane("XY").center(3.9, 0).rect(7.8, 4).extrude(30))
""", [120, 120, 30], [-60, -60, 0],
    [[0, 0, 15, 0], [7, 0, 15, 0], [-8, 0, 15, 1], [30, 0, 2, 1], [34.1, 14.5, 12, 1], [34.1, 14.5, 22, 0], [0, 8, 29, 1], [0, 40, 10, 0],
     [-34.1, -14.5, 12, 1], [4.49, 36.78, 12, 1], [45, -20, 12, 0]])

add("gripper_jaw", "robotics", "Robotic parallel-gripper jaw", """
A parallel-gripper jaw (mm, Z up), an L-shaped body. Base block: X = 0 to 40, Y = -15 to 15, Z = 0 to 15. Finger: X = 28 to 40,
Y = -15 to 15, Z = 15 to 70. On the back (underside) a male dovetail mounting rail runs the full length X = 0 to 40: its cross-section in
the YZ plane is a trapezoid 12 mm wide at Z = 0 (Y = -6 to 6) widening to 18 mm wide at Z = -6 (Y = -9 to 9). The gripping face is the
finger face at X = 28: cut six horizontal V-grooves running along Y across the full width, each with a 90 degree included angle and
2 mm deep (4 mm wide at the face, apex at X = 30), centred at Z = 36, 42, 48, 54, 60 and 66. Two counterbored mounting holes run along
Z at Y = 0, X = 8 and X = 20: 5.5 mm diameter through the whole part (Z = -6 to 15) with a 10 mm diameter counterbore 5 mm deep from the
top of the base block (Z = 10 to 15).""", """
import cadquery as cq
base = cq.Workplane("XY").box(40, 30, 15, centered=(False, True, False))
finger = cq.Workplane("XY").box(12, 30, 55, centered=(False, True, False)).translate((28, 0, 15))
rail = cq.Workplane("YZ").polyline([(-6, 0), (6, 0), (9, -6), (-9, -6)]).close().extrude(40)
result = base.union(finger).union(rail)
for z in (36, 42, 48, 54, 60, 66):
    g = cq.Workplane("XZ").polyline([(28, z - 2), (30, z), (28, z + 2), (27, z + 3), (27, z - 3)]).close().extrude(20, both=True)
    result = result.cut(g)
result = result.cut(cq.Workplane("XY").workplane(offset=-6).pushPoints([(8, 0), (20, 0)]).circle(2.75).extrude(21))
result = result.cut(cq.Workplane("XY").workplane(offset=10).pushPoints([(8, 0), (20, 0)]).circle(5).extrude(5))
""", [40, 30, 76], [0, -15, -6],
    [[8, 0, 5, 0], [8, 4, 13, 0], [8, 4, 5, 1], [20, 7, -5, 1], [20, 8, -1, 0], [28.5, 0, 36, 0], [28.5, 0, 39, 1], [20, 0, 40, 0], [29.5, 10, 66, 0],
     [35, 0, 50, 1], [20, -12, -3, 0], [20, 0, 13, 0]])

add("hex_union", "fluid", "Stepped hex union coupling with O-ring groove", """
A hydraulic hex union coupling (mm), axis along Z. Centre hex: a regular hexagonal prism 32 mm across the flats, with two flats parallel
to the X axis (corners on the X axis), from Z = 20 to Z = 36. Lower end: a 26 mm diameter boss from Z = 6 to Z = 20 stepping down to a
22 mm diameter spigot from Z = 0 to Z = 6. Upper end: a 26 mm diameter boss from Z = 36 to Z = 50 stepping down to a 22 mm diameter
spigot from Z = 50 to Z = 56. An external O-ring gland groove is recessed into the lower 26 mm boss: 3 mm wide from Z = 11 to Z = 14
with a 21 mm groove-floor diameter. Concentric thru-bore with an internal shoulder: 14 mm diameter from Z = 0 to Z = 28, then 10 mm
diameter from Z = 28 to Z = 56.""", """
import cadquery as cq
import math
hexp = cq.Workplane("XY").workplane(offset=20).polygon(6, 32 / math.cos(math.radians(30))).extrude(16)
result = (hexp.union(cq.Workplane("XY").circle(11).extrude(6)).union(cq.Workplane("XY").workplane(offset=6).circle(13).extrude(14))
          .union(cq.Workplane("XY").workplane(offset=36).circle(13).extrude(14)).union(cq.Workplane("XY").workplane(offset=50).circle(11).extrude(6)))
result = result.cut(cq.Workplane("XY").workplane(offset=11).circle(20).circle(10.5).extrude(3))
result = result.cut(cq.Workplane("XY").circle(7).extrude(28)).cut(cq.Workplane("XY").workplane(offset=28).circle(5).extrude(28))
""", [36.95, 32, 56], [-18.475, -16, 0],
    [[0, 0, 10, 0], [6, 0, 40, 1], [6, 0, 20, 0], [12, 0, 12.5, 0], [12, 0, 9, 1], [12, 0, 3, 0], [17.5, 0, 28, 1], [0, 17, 28, 0], [0, 15.5, 28, 1],
     [0, 12, 53, 0], [0, 10, 53, 1], [0, -12, 45, 1]])

add("nema17_bracket", "robotics", "NEMA-17 right-angle motor bracket with gussets", """
A right-angle NEMA-17 motor bracket (mm, Z up) made of 5 mm plate. Horizontal base: X = -30 to 30, Y = 0 to 50, Z = 0 to 5. Vertical
motor face: X = -30 to 30, Y = 0 to 5, Z = 0 to 60. On the vertical face, centred at X = 0, Z = 35, cut the standard NEMA-17 pattern
straight through along Y: a 22.5 mm diameter pilot bore and four 3.4 mm diameter screw holes on a 31 mm square (at X = +/-15.5,
Z = 35 +/- 15.5). In the base cut two straight slots through along Z, 5.5 mm wide with fully rounded ends, centred at X = -20 and X = 20,
their centre lines running along Y from Y = 20 to Y = 40 (so each slot spans Y = 17.25 to 42.75). Two triangular gussets, 5 mm thick, at
X = -30 to -25 and X = 25 to 30, each a right triangle in the YZ plane with corners (Y, Z) = (5, 5), (30, 5) and (5, 30).""", """
import cadquery as cq
base = cq.Workplane("XY").box(60, 50, 5, centered=(True, False, False))
wall = cq.Workplane("XY").box(60, 5, 60, centered=(True, False, False))
result = base.union(wall)
for x0 in (-30, 25):
    result = result.union(cq.Workplane("YZ").workplane(offset=x0).polyline([(5, 5), (30, 5), (5, 30)]).close().extrude(5))
result = result.cut(cq.Workplane("XZ").center(0, 35).circle(11.25).extrude(-5))
result = result.cut(cq.Workplane("XZ").pushPoints([(x, 35 + z) for x in (-15.5, 15.5) for z in (-15.5, 15.5)]).circle(1.7).extrude(-5))
result = result.cut(cq.Workplane("XY").pushPoints([(-20, 30), (20, 30)]).slot2D(25.5, 5.5, angle=90).extrude(5))
""", [60, 50, 60], [-30, 0, 0],
    [[0, 2.5, 35, 0], [15.5, 2.5, 50.5, 0], [0, 2.5, 50.5, 1], [20, 30, 2.5, 0], [20, 15, 2.5, 1], [27.5, 10, 10, 1], [27.5, 25, 20, 0], [0, 20, 20, 0],
     [-15.5, 2.5, 19.5, 0], [-20, 42, 2.5, 0], [-27.5, 10, 10, 1], [0, 2.5, 55, 1]])

add("drone_arm", "robotics", "Ribbed drone motor arm with split tube clamp", """
A drone motor arm (mm, Z up). Motor pad: a 36 mm diameter disc on the Z axis from Z = 0 to Z = 6 with an 8 mm diameter centre hole and
four 3.2 mm diameter motor-screw holes straight through on a 25 mm pitch circle at 45, 135, 225 and 315 degrees. Tapered arm: in plan a
trapezoid from X = 15 (20 mm wide, Y = -10 to 10) to X = 125 (28 mm wide... i.e. its width grows linearly by 8 mm per 105 mm, reaching
Y = -14.38 to 14.38 at X = 125), from Z = 0 to Z = 10. Three rectangular weight-relief windows go straight through the arm along Z, each
20 mm long in X and 8 mm wide (Y = -4 to 4), centred at X = 40, 70 and 100. Tube-clamp collar: a cylinder of 40 mm outer diameter on a
vertical axis at X = 140, Y = 0 from Z = 0 to Z = 20, with a 25 mm diameter clamp bore through it along Z. Pinch lug: a block X = 155 to
170, Y = -10 to 10, Z = 0 to 20. Split: a 3 mm wide slot (Y = -1.5 to 1.5) through the full height from the clamp bore out through the
end of the lug (X = 150 to 170). Pinch-bolt bore: 3.4 mm diameter straight through the lug along Y at X = 163, Z = 10.""", """
import cadquery as cq
import math
pad = cq.Workplane("XY").circle(18).extrude(6)
w = lambda x: 10 + 4 * (x - 15) / 105
arm = cq.Workplane("XY").polyline([(15, -10), (125, -w(125)), (125, w(125)), (15, 10)]).close().extrude(10)
col = cq.Workplane("XY").center(140, 0).circle(20).extrude(20)
lug = cq.Workplane("XY").box(15, 20, 20, centered=(False, True, False)).translate((155, 0, 0))
result = pad.union(arm).union(col).union(lug)
result = result.cut(cq.Workplane("XY").circle(4).extrude(6))
result = result.cut(cq.Workplane("XY").pushPoints([(12.5 * math.cos(math.radians(a)), 12.5 * math.sin(math.radians(a))) for a in (45, 135, 225, 315)]).circle(1.6).extrude(6))
result = result.cut(cq.Workplane("XY").pushPoints([(40, 0), (70, 0), (100, 0)]).rect(20, 8).extrude(10))
result = result.cut(cq.Workplane("XY").center(140, 0).circle(12.5).extrude(20))
result = result.cut(cq.Workplane("XY").box(20, 3, 20, centered=(False, True, False)).translate((150, 0, 0)))
result = result.cut(cq.Workplane("XZ").center(163, 10).circle(1.7).extrude(15, both=True))
""", [188, 40, 20], [-18, -20, 0],
    [[0, 0, 3, 0], [8.84, 8.84, 3, 0], [0, 12, 3, 1], [40, 0, 5, 0], [40, 8, 5, 1], [55, 0, 5, 1], [140, 0, 10, 0], [140, 15, 10, 1], [158, 0, 10, 0],
     [163, 6, 10, 0], [163, 6, 15, 1], [55, 0, 15, 0], [100, 12, 5, 1], [120, 0, 5, 1]])

if __name__ == "__main__":
    import os
    H = os.path.dirname(os.path.abspath(__file__)); os.makedirs(H + "/gold", exist_ok=True)
    for p in P:
        open(f"{H}/gold/{p['id']}.md", "w").write("Gold reference.\n\n```python\n" + p["gold"] + "```\n")
    print(len(P), "parts")
