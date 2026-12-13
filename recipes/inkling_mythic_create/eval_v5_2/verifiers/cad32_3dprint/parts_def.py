"""32 novel 3D-printable CadQuery parts: prompt (native Data-v4 CAD style), gold solution, spec bbox/bbox_min and feature probes [x,y,z,inside]."""
import json, math
FMT = "\n\nReply with a short design note and then ONE complete Python code block that starts with `import cadquery as cq` and assigns the finished solid (a single connected solid) to a variable named `result`."
P = []
def add(id, cat, title, prompt, gold, bbox, bmin, probes):
    P.append(dict(id=id, category=cat, title=title, prompt=prompt.strip() + FMT, gold=gold.strip() + "\n", params=dict(bbox=bbox, bbox_min=bmin, probes=probes)))

# ---------------- organizers & desk storage
add("tray_4comp", "organizer", "Four-compartment organizer tray", """
A four-compartment desk organizer tray, 120 mm along X by 80 mm along Y by 30 mm tall, centred on the origin in X and Y with its underside on the XY plane. The outer walls are 2.5 mm thick and the floor is 2 mm thick, open at the top. Two full-height divider walls, each 2 mm thick, split the inside into four equal pockets: one divider lies on the plane X = 0 and the other on the plane Y = 0. Prints upright with no supports.""", """
import cadquery as cq
result = cq.Workplane("XY").box(120, 80, 30, centered=(True, True, False))
px, py = (120 - 5 - 2) / 2, (80 - 5 - 2) / 2
for sx in (-1, 1):
    for sy in (-1, 1):
        pocket = cq.Workplane("XY").box(px, py, 28, centered=(True, True, False)).translate((sx * (1 + px / 2), sy * (1 + py / 2), 2))
        result = result.cut(pocket)
""", [120, 80, 30], [-60, -40, 0], [[30, 20, 15, 0], [-30, -20, 20, 0], [0, 20, 15, 1], [30, 0, 15, 1], [30, 20, 1, 1], [59, 20, 15, 1]])

add("hex_pen_cup", "organizer", "Hexagonal pen cup", """
A hexagonal pen cup for the desk. The outside is a regular hexagonal prism measuring 70 mm across the flats, with two of its flats parallel to the X axis, centred on the Z axis and standing 100 mm tall from Z = 0. A round 56 mm diameter pocket is bored down from the top, leaving a solid 4 mm floor. Prints upright.""", """
import cadquery as cq
import math
af = 70.0
outer = cq.Workplane("XY").polygon(6, af / math.cos(math.radians(30))).extrude(100)
result = outer.cut(cq.Workplane("XY").workplane(offset=4).circle(28).extrude(96))
""", [80.83, 70, 100], [-40.41, -35, 0], [[0, 0, 50, 0], [0, 0, 2, 1], [32, 0, 50, 1], [0, 34, 50, 1], [0, 36, 50, 0], [20, 15, 99, 0]])

add("sd_card_block", "organizer", "SD card storage block", """
A storage block for full-size SD cards: a solid 70 mm (X) by 40 mm (Y) by 25 mm (Z) block centred on the origin in X and Y and with its underside at Z = 0. Cut six card slots straight down from the top face, each 2.8 mm wide along X, 26 mm long along Y and 18 mm deep, all centred on Y = 0, with their centres at X = -25, -15, -5, 5, 15 and 25 mm. Prints upright.""", """
import cadquery as cq
result = cq.Workplane("XY").box(70, 40, 25, centered=(True, True, False))
for x in (-25, -15, -5, 5, 15, 25):
    result = result.cut(cq.Workplane("XY").box(2.8, 26, 18, centered=(True, True, False)).translate((x, 0, 7)))
""", [70, 40, 25], [-35, -20, 0], [[5, 0, 20, 0], [-25, 0, 10, 0], [25, 10, 12, 0], [0, 0, 10, 1], [10, 0, 10, 1], [5, 0, 5, 1], [5, 16, 20, 1]])

add("aa_battery_caddy", "organizer", "AA battery caddy (8 cells)", """
An AA battery caddy holding eight cells upright: a solid block 80 mm along X, 42 mm along Y and 40 mm tall, centred on the origin in X and Y and sitting at Z = 0. Bore eight blind holes of 15 mm diameter, 35 mm deep from the top face, arranged in a 4 by 2 grid with centres at X = -27, -9, 9, 27 mm and Y = -10, 10 mm. Prints upright.""", """
import cadquery as cq
pts = [(x, y) for x in (-27, -9, 9, 27) for y in (-10, 10)]
result = cq.Workplane("XY").box(80, 42, 40, centered=(True, True, False))
result = result.cut(cq.Workplane("XY").workplane(offset=5).pushPoints(pts).circle(7.5).extrude(35))
""", [80, 42, 40], [-40, -21, 0], [[9, 10, 20, 0], [-27, -10, 30, 0], [27, 10, 30, 0], [18, 10, 20, 1], [0, 0, 20, 1], [9, 10, 3, 1]])

add("stackable_bin", "organizer", "Stackable storage bin with nesting foot", """
A stackable open storage bin. The main body is 100 mm (X) by 70 mm (Y) in plan, centred on the origin, and runs from Z = 3 to Z = 50 mm. Under it is a nesting foot, 96 mm by 66 mm and 3 mm tall (Z = 0 to 3), so the bin locates inside the rim of the one below. Walls are 2 mm thick, so the open cavity is 96 by 66 mm, and its floor is at Z = 5 mm (a 2 mm floor on top of the foot). Prints upright.""", """
import cadquery as cq
body = cq.Workplane("XY").box(100, 70, 47, centered=(True, True, False)).translate((0, 0, 3))
foot = cq.Workplane("XY").box(96, 66, 3, centered=(True, True, False))
result = body.union(foot).cut(cq.Workplane("XY").box(96, 66, 45, centered=(True, True, False)).translate((0, 0, 5)))
""", [100, 70, 50], [-50, -35, 0], [[49, 0, 1.5, 0], [47, 0, 1.5, 1], [0, 0, 4, 1], [0, 0, 25, 0], [49, 0, 25, 1], [0, 34, 25, 1]])

add("cable_comb", "organizer", "Desk cable comb with mounting holes", """
A flat cable comb that screws to the edge of a desk: a 6 mm thick plate measuring 80 mm (X) by 30 mm (Y), centred on the origin in X and Y, lying flat at Z = 0. Five slots, each 5 mm wide, are cut inward from the +Y edge to a depth of 18 mm (so they run from Y = 15 down to Y = -3), with centres at X = -28, -14, 0, 14 and 28 mm. Add two 4 mm screw holes through the plate at X = -36 and X = +36, Y = -8. Prints flat.""", """
import cadquery as cq
result = cq.Workplane("XY").box(80, 30, 6, centered=(True, True, False))
for x in (-28, -14, 0, 14, 28):
    result = result.cut(cq.Workplane("XY").box(5, 18, 6, centered=(True, False, False)).translate((x, -3, 0)))
result = result.cut(cq.Workplane("XY").pushPoints([(-36, -8), (36, -8)]).circle(2).extrude(6))
""", [80, 30, 6], [-40, -15, 0], [[0, 10, 3, 0], [14, 0, 3, 0], [7, 10, 3, 1], [36, -8, 3, 0], [-36, -8, 3, 0], [36, 5, 3, 1], [0, -10, 3, 1]])

# ---------------- brackets, mounts & clamps
add("l_bracket_holes", "bracket", "L-bracket with four mounting holes", """
An L-shaped mounting bracket made of 5 mm plate. The base lies on the XY plane and spans X = -30 to 30, Y = 0 to 40, Z = 0 to 5. The upright spans X = -30 to 30, Y = 0 to 5, Z = 0 to 45. Drill two 5 mm holes vertically through the base at X = -18 and 18, Y = 25, and two 5 mm holes through the upright (along Y) at X = -18 and 18, Z = 30. Sharp inside corner, no fillets.""", """
import cadquery as cq
base = cq.Workplane("XY").box(60, 40, 5, centered=(True, False, False))
up = cq.Workplane("XY").box(60, 5, 45, centered=(True, False, False))
result = base.union(up)
result = result.cut(cq.Workplane("XY").pushPoints([(-18, 25), (18, 25)]).circle(2.5).extrude(5))
result = result.cut(cq.Workplane("XZ").pushPoints([(-18, 30), (18, 30)]).circle(2.5).extrude(-5))
""", [60, 40, 45], [-30, 0, 0], [[18, 25, 2.5, 0], [-18, 25, 2.5, 0], [0, 25, 2.5, 1], [18, 2.5, 30, 0], [-18, 2.5, 30, 0], [0, 2.5, 30, 1], [0, 20, 20, 0]])

add("wall_hook", "bracket", "Wall-mounted hook bracket", """
A wall hook. The back plate stands on the XY plane and spans X = -20 to 20, Y = 0 to 5, Z = 0 to 80 (its Y = 0 face goes against the wall). A hook arm 12 mm wide (X = -6 to 6) and 10 mm tall (Z = 10 to 20) sticks straight out from the back plate to Y = 45. At the end of the arm a retaining lip rises from Z = 10 to Z = 35, occupying Y = 37 to 45 and the same X = -6 to 6. Two 5 mm screw holes pass through the back plate along Y at X = 0, Z = 55 and Z = 70. Prints standing as modelled.""", """
import cadquery as cq
back = cq.Workplane("XY").box(40, 5, 80, centered=(True, False, False))
arm = cq.Workplane("XY").box(12, 45, 10, centered=(True, False, False)).translate((0, 0, 10))
lip = cq.Workplane("XY").box(12, 8, 25, centered=(True, False, False)).translate((0, 37, 10))
result = back.union(arm).union(lip)
result = result.cut(cq.Workplane("XZ").pushPoints([(0, 55), (0, 70)]).circle(2.5).extrude(-5))
""", [40, 45, 80], [-20, 0, 0], [[0, 2.5, 55, 0], [0, 2.5, 70, 0], [0, 2.5, 62.5, 1], [0, 25, 15, 1], [0, 41, 30, 1], [0, 25, 30, 0], [15, 25, 15, 0]])

add("corner_gusset_bracket", "bracket", "Corner bracket with twin gussets", """
A 90-degree corner bracket with two stiffening gussets, all 5 mm plate unless noted. Base: X = 0 to 50, Y = 0 to 50, Z = 0 to 5. Wall: X = 0 to 50, Y = 0 to 5, Z = 0 to 50. Two triangular gussets 4 mm thick sit at the side edges (X = 0 to 4 and X = 46 to 50); each is a right triangle in the YZ plane with corners at (Y, Z) = (5, 5), (40, 5) and (5, 40). Drill two 4.5 mm holes through the base at (X, Y) = (17, 30) and (33, 30), and two 4.5 mm holes through the wall along Y at X = 17 and 33, Z = 30.""", """
import cadquery as cq
base = cq.Workplane("XY").box(50, 50, 5, centered=False)
wall = cq.Workplane("XY").box(50, 5, 50, centered=False)
result = base.union(wall)
for x0 in (0, 46):
    g = cq.Workplane("YZ", origin=(x0, 0, 0)).polyline([(5, 5), (40, 5), (5, 40)]).close().extrude(4)
    result = result.union(g)
result = result.cut(cq.Workplane("XY").pushPoints([(17, 30), (33, 30)]).circle(2.25).extrude(5))
result = result.cut(cq.Workplane("XZ").pushPoints([(17, 30), (33, 30)]).circle(2.25).extrude(-5))
""", [50, 50, 50], [0, 0, 0], [[17, 30, 2.5, 0], [33, 30, 2.5, 0], [25, 30, 2.5, 1], [33, 2.5, 30, 0], [25, 2.5, 30, 1], [2, 10, 10, 1], [48, 10, 10, 1], [2, 30, 30, 0], [25, 20, 20, 0]])

add("cable_saddle_clip", "bracket", "Under-desk cable saddle clip", """
An under-desk cable clip. A mounting plate spans X = -20 to 20, Y = -10 to 10, Z = 0 to 4, with two 4 mm screw holes through it at X = -14 and X = 14, Y = 0. On top sits a tube whose axis runs along Y at X = 0, Z = 13: outer diameter 20 mm, inner diameter 14 mm, 20 mm long (Y = -10 to 10). The tube is fused to the plate, and a 6 mm wide opening (X = -3 to 3) is cut through the top of the tube for pushing cables in. Prints as modelled.""", """
import cadquery as cq
plate = cq.Workplane("XY").box(40, 20, 4, centered=(True, True, False))
tube = cq.Workplane("XZ", origin=(0, 10, 0)).center(0, 13).circle(10).circle(7).extrude(20)
result = plate.union(tube)
result = result.cut(cq.Workplane("XY").box(6, 20, 10, centered=(True, True, False)).translate((0, 0, 15)))
result = result.cut(cq.Workplane("XY").pushPoints([(-14, 0), (14, 0)]).circle(2).extrude(4))
""", [40, 20, 22.54], [-20, -10, 0], [[14, 0, 2, 0], [-14, 0, 2, 0], [0, 0, 13, 0], [0, 0, 22, 0], [8.5, 0, 13, 1], [0, 0, 1, 1], [0, 0, 5, 1]])

add("nema17_plate", "bracket", "NEMA-17 motor mounting plate", """
A NEMA-17 stepper motor mounting plate: 60 mm by 60 mm square, 5 mm thick, centred on the origin and lying flat at Z = 0. Cut a 22.5 mm diameter through-hole in the centre for the motor boss, four 3.4 mm through-holes on a 31 mm square pattern (centres at X = +/-15.5, Y = +/-15.5) for the motor screws, and four 5 mm corner holes at X = +/-25, Y = +/-25 for mounting the plate. Prints flat.""", """
import cadquery as cq
result = cq.Workplane("XY").box(60, 60, 5, centered=(True, True, False))
result = result.cut(cq.Workplane("XY").circle(11.25).extrude(5))
result = result.cut(cq.Workplane("XY").rect(31, 31, forConstruction=True).vertices().circle(1.7).extrude(5))
result = result.cut(cq.Workplane("XY").rect(50, 50, forConstruction=True).vertices().circle(2.5).extrude(5))
""", [60, 60, 5], [-30, -30, 0], [[0, 0, 2.5, 0], [15.5, 15.5, 2.5, 0], [-15.5, 15.5, 2.5, 0], [25, -25, 2.5, 0], [-25, 25, 2.5, 0], [20, 0, 2.5, 1], [15.5, 0, 2.5, 1]])

add("pipe_saddle_clamp", "bracket", "Pipe saddle clamp for 25 mm pipe", """
A saddle clamp for a 25 mm pipe whose axis runs along X at Y = 0, Z = 0 (the clamp sits on the XY plane, over the pipe). The saddle is a half ring above the XY plane with inner radius 12.5 mm and outer radius 16.5 mm, 15 mm long along X (X = -7.5 to 7.5). Two flat feet, 4 mm thick (Z = 0 to 4) and the same 15 mm long, extend from the saddle out to Y = -30 and Y = +30. Each foot has a 5 mm screw hole straight through it at Y = -23 and Y = +23, X = 0.""", """
import cadquery as cq
ring = cq.Workplane("YZ", origin=(-7.5, 0, 0)).circle(16.5).circle(12.5).extrude(15)
ring = ring.cut(cq.Workplane("XY").box(20, 40, 20, centered=(True, True, False)).translate((0, 0, -20)))
feet = (cq.Workplane("XY").box(15, 17.5, 4, centered=(True, False, False)).translate((0, 12.5, 0))
        .union(cq.Workplane("XY").box(15, 17.5, 4, centered=(True, False, False)).translate((0, -30, 0))))
result = ring.union(feet).cut(cq.Workplane("XY").pushPoints([(0, -23), (0, 23)]).circle(2.5).extrude(4))
""", [15, 60, 16.5], [-7.5, -30, 0], [[0, 0, 8, 0], [0, 0, 14.5, 1], [0, 23, 2, 0], [0, -23, 2, 0], [0, 19, 2, 1], [0, 27, 2, 1], [0, 14.5, 2, 1], [0, 20, 10, 0]])

add("clevis_mount", "bracket", "Clevis mount with cross pin hole", """
A clevis mount. Base plate: 5 mm thick, 40 mm wide in X and 30 mm deep in Y, centred on the origin and lying flat at Z = 0, with two 4 mm screw holes through it at X = -15 and X = 15, Y = 0. Two parallel lugs rise from the base: each is 5 mm thick in X (one at X = 6 to 11, the other at X = -11 to -6), 20 mm wide in Y (Y = -10 to 10) and reaches Z = 30. A 6 mm pin hole runs along X through both lugs at Y = 0, Z = 22. Prints as modelled.""", """
import cadquery as cq
result = cq.Workplane("XY").box(40, 30, 5, centered=(True, True, False))
for x in (8.5, -8.5):
    result = result.union(cq.Workplane("XY").box(5, 20, 25, centered=(True, True, False)).translate((x, 0, 5)))
result = result.cut(cq.Workplane("YZ", origin=(-20, 0, 0)).center(0, 22).circle(3).extrude(40))
result = result.cut(cq.Workplane("XY").pushPoints([(-15, 0), (15, 0)]).circle(2).extrude(5))
""", [40, 30, 30], [-20, -15, 0], [[8.5, 0, 22, 0], [-8.5, 0, 22, 0], [8.5, 0, 15, 1], [0, 0, 20, 0], [15, 0, 2.5, 0], [0, 0, 2.5, 1], [8.5, 0, 28, 1]])

# ---------------- enclosures & electronics
add("vented_box_base", "enclosure", "Vented project box base with corner standoffs", """
A project enclosure base: an open-top box 100 mm (X) by 70 mm (Y) by 35 mm tall, centred on the origin in X and Y and with its underside at Z = 0, ; wall thickness 2.5 mm, floor thickness 3 mm. Inside, four round PCB standoffs of 7 mm outer diameter rise from the floor to Z = 10 mm at (X, Y) = (+/-40, +/-25); each has a 2.8 mm pilot hole from its top down to the floor surface. Cut five ventilation slots through the floor, each 3 mm wide along X and 30 mm long along Y, centred on Y = 0, at X = -12, -6, 0, 6 and 12 mm. Prints upright.""", """
import cadquery as cq
result = cq.Workplane("XY").box(100, 70, 35, centered=(True, True, False))
result = result.cut(cq.Workplane("XY").box(95, 65, 32, centered=(True, True, False)).translate((0, 0, 3)))
pts = [(x, y) for x in (-40, 40) for y in (-25, 25)]
result = result.union(cq.Workplane("XY").workplane(offset=3).pushPoints(pts).circle(3.5).extrude(7))
result = result.cut(cq.Workplane("XY").workplane(offset=3).pushPoints(pts).circle(1.4).extrude(7))
for x in (-12, -6, 0, 6, 12):
    result = result.cut(cq.Workplane("XY").box(3, 30, 3, centered=(True, True, False)).translate((x, 0, 0)))
""", [100, 70, 35], [-50, -35, 0], [[0, 0, 1.5, 0], [12, 10, 1.5, 0], [3, 0, 1.5, 1], [40, 25, 6, 0], [42.5, 25, 6, 1], [0, 0, 20, 0], [49, 0, 20, 1], [0, 20, 1.5, 1]])

add("snap_lip_lid", "enclosure", "Box lid with locating lip", """
A lid for a 100 by 70 mm box with 2 mm walls: a flat top plate 100 mm (X) by 70 mm (Y) by 3 mm thick (Z = 0 to 3), centred on the origin and printed top-face-down on the XY plane. On its upper side a rectangular locating lip, 94 mm by 64 mm outside with 2 mm thick walls (so 90 by 60 mm inside), rises 5 mm from Z = 3 to Z = 8, centred on the plate so it fits just inside the box walls.""", """
import cadquery as cq
plate = cq.Workplane("XY").box(100, 70, 3, centered=(True, True, False))
lip = cq.Workplane("XY").workplane(offset=3).rect(94, 64).rect(90, 60).extrude(5)
result = plate.union(lip)
""", [100, 70, 8], [-50, -35, 0], [[0, 0, 1.5, 1], [0, 0, 5, 0], [46, 0, 5, 1], [48.5, 0, 5, 0], [0, 31, 5, 1], [0, 33, 5, 0], [49, 34, 1.5, 1]])

add("fan_guard_80", "enclosure", "80 mm fan guard with radial slots", """
A guard for an 80 mm fan: a square plate 80 by 80 mm, 3 mm thick, centred on the origin and lying flat at Z = 0. Leave a solid round hub of 12 mm radius at the centre, and cut twelve straight radial slots through the plate, each 4 mm wide, running from radius 12 mm out to radius 36 mm, spaced every 30 degrees with the first slot pointing along +X. Add four 4.4 mm mounting holes on a 71.5 mm square pattern (centres at X = +/-35.75, Y = +/-35.75). Prints flat.""", """
import cadquery as cq
import math
result = cq.Workplane("XY").box(80, 80, 3, centered=(True, True, False))
for k in range(12):
    slot = cq.Workplane("XY").box(24, 4, 3, centered=(False, True, False)).translate((12, 0, 0)).rotate((0, 0, 0), (0, 0, 1), 30 * k)
    result = result.cut(slot)
result = result.cut(cq.Workplane("XY").rect(71.5, 71.5, forConstruction=True).vertices().circle(2.2).extrude(3))
""", [80, 80, 3], [-40, -40, 0], [[24, 0, 1.5, 0], [0, 24, 1.5, 0], [-20.78, 12, 1.5, 0], [23.18, 6.21, 1.5, 1], [0, 0, 1.5, 1], [35.75, 35.75, 1.5, 0], [-35.75, -35.75, 1.5, 0], [38, 0, 1.5, 1]])

add("pcb_tray", "enclosure", "PCB bumper tray with cable notch", """
A bumper tray for a 70 by 50 mm circuit board: an outer block 76 mm (X) by 56 mm (Y) by 8 mm tall, centred on the origin and with its underside at Z = 0, with a 70.4 by 50.4 mm pocket cut 5 mm deep from the top (leaving a 3 mm floor). Drill four 3 mm holes through the floor at (X, Y) = (+/-31, +/-21). Cut a cable notch through the +X wall: 20 mm wide (Y = -10 to 10), running from the pocket floor (Z = 3) up through the top edge. Prints upright.""", """
import cadquery as cq
result = cq.Workplane("XY").box(76, 56, 8, centered=(True, True, False))
result = result.cut(cq.Workplane("XY").box(70.4, 50.4, 5, centered=(True, True, False)).translate((0, 0, 3)))
result = result.cut(cq.Workplane("XY").rect(62, 42, forConstruction=True).vertices().circle(1.5).extrude(3))
result = result.cut(cq.Workplane("XY").box(10, 20, 5, centered=(False, True, False)).translate((33, 0, 3)))
""", [76, 56, 8], [-38, -28, 0], [[0, 0, 6, 0], [0, 0, 1.5, 1], [31, 21, 1.5, 0], [-31, -21, 1.5, 0], [36.5, 0, 6, 0], [36.5, 15, 6, 1], [0, 26.6, 6, 1]])

add("finned_heatsink", "enclosure", "Finned heatsink", """
A finned heatsink: a 40 by 40 mm base plate, 4 mm thick, centred on the origin and lying flat at Z = 0, with seven straight fins standing on it. Each fin is 1.6 mm thick (in X), runs the full 40 mm length along Y, and rises 16 mm above the base (to Z = 20). The fins are centred at X = -18, -12, -6, 0, 6, 12 and 18 mm. Prints base down.""", """
import cadquery as cq
result = cq.Workplane("XY").box(40, 40, 4, centered=(True, True, False))
for x in (-18, -12, -6, 0, 6, 12, 18):
    result = result.union(cq.Workplane("XY").box(1.6, 40, 16, centered=(True, True, False)).translate((x, 0, 4)))
""", [40, 40, 20], [-20, -20, 0], [[0, 0, 10, 1], [12, 0, 10, 1], [-18, 15, 18, 1], [3, 0, 10, 0], [-15, 0, 10, 0], [0, 0, 2, 1], [19.5, 0, 10, 0]])

add("ultrasonic_sensor_mount", "enclosure", "Ultrasonic sensor mount", """
A mount for an HC-SR04 ultrasonic sensor. A foot plate lies on the XY plane spanning X = -25 to 25, Y = 0 to 20, Z = 0 to 3, with two 3.4 mm screw holes through it at X = -18 and 18, Y = 12. A front plate 3 mm thick stands at its back edge, spanning X = -25 to 25, Y = 0 to 3, Z = 0 to 28. Cut two 16.5 mm diameter holes through the front plate (along Y) for the transducers at X = -13 and X = 13, Z = 15.5. Prints foot down.""", """
import cadquery as cq
foot = cq.Workplane("XY").box(50, 20, 3, centered=(True, False, False))
front = cq.Workplane("XY").box(50, 3, 28, centered=(True, False, False))
result = foot.union(front)
result = result.cut(cq.Workplane("XZ").pushPoints([(-13, 15.5), (13, 15.5)]).circle(8.25).extrude(-3))
result = result.cut(cq.Workplane("XY").pushPoints([(-18, 12), (18, 12)]).circle(1.7).extrude(3))
""", [50, 20, 28], [-25, 0, 0], [[13, 1.5, 15.5, 0], [-13, 1.5, 15.5, 0], [0, 1.5, 15.5, 1], [18, 12, 1.5, 0], [-18, 12, 1.5, 0], [0, 12, 1.5, 1], [23, 1.5, 15.5, 1]])

# ---------------- functional mechanical & workshop
add("spool_hub", "mechanical", "Flanged filament spool hub", """
A flanged hub for a filament spool holder, centred on the Z axis and printed flange-down on the XY plane. The flange is a 70 mm diameter disc 4 mm thick (Z = 0 to 4). On top of it a 52 mm diameter hub rises to Z = 34. A 22 mm diameter bore (for a 608 bearing) runs through the whole part. Four 6 mm lightening holes go through the flange on a 61 mm diameter circle, at 0, 90, 180 and 270 degrees from the +X axis.""", """
import cadquery as cq
result = cq.Workplane("XY").circle(35).extrude(4).union(cq.Workplane("XY").workplane(offset=4).circle(26).extrude(30))
result = result.cut(cq.Workplane("XY").circle(11).extrude(34))
result = result.cut(cq.Workplane("XY").pushPoints([(30.5, 0), (0, 30.5), (-30.5, 0), (0, -30.5)]).circle(3).extrude(4))
""", [70, 70, 34], [-35, -35, 0], [[0, 0, 15, 0], [0, 0, 32, 0], [0, 0, 1, 0], [12, 0, 15, 1], [30.5, 0, 2, 0], [0, -30.5, 2, 0], [21.6, 21.6, 2, 1], [26.5, 0, 20, 0], [25, 0, 20, 1]])

add("v_groove_pulley", "mechanical", "V-groove idler pulley", """
A V-groove idler pulley, centred on the Z axis and lying flat at Z = 0, 12 mm thick (Z = 0 to 12) with a 44 mm outside diameter. A symmetric 90-degree V groove is cut around the rim: it starts at radius 22 mm at Z = 1 and Z = 11 (leaving 1 mm flat lands at each face) and bottoms out at radius 17 mm at Z = 6. An 8 mm bore runs through the centre.""", """
import cadquery as cq
prof = cq.Workplane("XZ").polyline([(4, 0), (22, 0), (22, 1), (17, 6), (22, 11), (22, 12), (4, 12)]).close()
result = prof.revolve(360, (0, 0, 0), (0, 1, 0))
""", [44, 44, 12], [-22, -22, 0], [[0, 0, 6, 0], [10, 0, 6, 1], [19, 0, 6, 0], [0, -19, 6, 0], [21.5, 0, 0.5, 1], [16, 0, 6, 1], [21.5, 0, 11.5, 1]])

add("stepped_bushing", "mechanical", "Stepped flanged bushing", """
A stepped flanged bushing, centred on the Z axis and printed flange-down on the XY plane. The flange is 30 mm in diameter and 4 mm thick (Z = 0 to 4); the body above it is 20 mm in diameter and continues to Z = 20. A 12 mm diameter bore runs straight through.""", """
import cadquery as cq
result = cq.Workplane("XY").circle(15).extrude(4).union(cq.Workplane("XY").workplane(offset=4).circle(10).extrude(16))
result = result.cut(cq.Workplane("XY").circle(6).extrude(20))
""", [30, 30, 20], [-15, -15, 0], [[0, 0, 10, 0], [0, 0, 19, 0], [8, 0, 10, 1], [12, 0, 10, 0], [13, 0, 2, 1], [5, 0, 2, 0]])

add("split_shaft_collar", "mechanical", "Split clamping shaft collar", """
A split clamping shaft collar for a 12 mm shaft: a ring with 30 mm outer diameter and 12 mm bore, 10 mm long (Z = 0 to 10), centred on the Z axis and lying flat at Z = 0. A 1.5 mm wide split runs through the ring wall on the +X side (from the bore out to the rim, symmetric about Y = 0, full height). A 3.4 mm clamp-screw hole runs along Y across the split, centred at X = 10.5, Z = 5, passing all the way through the ring.""", """
import cadquery as cq
result = cq.Workplane("XY").circle(15).circle(6).extrude(10)
result = result.cut(cq.Workplane("XY").box(10, 1.5, 10, centered=(False, True, False)).translate((5.5, 0, 0)))
result = result.cut(cq.Workplane("XZ", origin=(0, 20, 0)).center(10.5, 5).circle(1.7).extrude(40))
""", [30, 30, 10], [-15, -15, 0], [[10, 0, 5, 0], [0, 0, 5, 0], [0, 0, 9.5, 0], [-10, 0, 5, 1], [10.5, 5, 5, 0], [10.5, 5, 1, 1], [13, -5, 5, 1]])

add("funnel", "mechanical", "Workshop funnel", """
A workshop funnel, centred on the Z axis and printed spout-down (spout end at Z = 0); every wall is 2 mm thick measured radially. The spout is a tube of 16 mm outer diameter from Z = 0 to Z = 20. From Z = 20 a cone flares outward to an 80 mm outer diameter at the open top, Z = 60. Inner surfaces follow the outer surfaces 2 mm in (spout bore 12 mm diameter, top opening 76 mm diameter), so the funnel is open at both ends.""", """
import cadquery as cq
prof = cq.Workplane("XZ").polyline([(6, 0), (8, 0), (8, 20), (40, 60), (38, 60), (6, 20)]).close()
result = prof.revolve(360, (0, 0, 0), (0, 1, 0))
""", [80, 80, 60], [-40, -40, 0], [[0, 0, 10, 0], [7, 0, 10, 1], [0, 0, 40, 0], [23, 0, 40, 1], [0, -23, 40, 1], [20, 0, 40, 0], [30, 0, 40, 0]])

add("hose_reducer", "mechanical", "Hose reducer adapter", """
A hose reducer, centred on the Z axis and standing on Z = 0, made from a continuous 2 mm radial wall. From Z = 0 to 25 it is a tube of 25 mm outer diameter (21 mm inside). From Z = 25 to 40 the wall tapers as a cone down to a tube of 16 mm outer diameter (12 mm inside), which continues from Z = 40 to Z = 65. The bore is open all the way through.""", """
import cadquery as cq
prof = cq.Workplane("XZ").polyline([(10.5, 0), (12.5, 0), (12.5, 25), (8, 40), (8, 65), (6, 65), (6, 40), (10.5, 25)]).close()
result = prof.revolve(360, (0, 0, 0), (0, 1, 0))
""", [25, 25, 65], [-12.5, -12.5, 0], [[0, 0, 10, 0], [11.5, 0, 10, 1], [7, 0, 55, 1], [0, 0, 55, 0], [10, 0, 55, 0], [0, 0, 32, 0]])

add("fluted_knob", "mechanical", "Fluted control knob with D-shaft bore", """
A fluted control knob: a cylinder of 30 mm diameter, 18 mm high, centred on the Z axis and with its underside at Z = 0. Twelve vertical semicircular flutes run the full height around the outside: each is a 4 mm diameter cylinder cut whose axis lies on the 30 mm circle, spaced every 30 degrees starting at the +X axis. From the bottom face, cut a 12 mm deep D-shaped shaft bore: a 6.1 mm diameter circle trimmed by a flat at X = +1.55 mm (so the D measures 4.6 mm from the flat to the opposite side).""", """
import cadquery as cq
import math
result = cq.Workplane("XY").circle(15).extrude(18)
pts = [(15 * math.cos(math.radians(30 * k)), 15 * math.sin(math.radians(30 * k))) for k in range(12)]
result = result.cut(cq.Workplane("XY").pushPoints(pts).circle(2).extrude(18))
d = cq.Workplane("XY").circle(3.05).extrude(12).cut(cq.Workplane("XY").box(5, 10, 12, centered=(False, True, False)).translate((1.55, 0, 0)))
result = result.cut(d)
""", [29.73, 29.73, 18], [-14.87, -14.87, 0], [[14, 0, 9, 0], [0, 14, 9, 0], [13.52, 3.62, 9, 1], [0, 0, 5, 0], [0, 0, 15, 1], [2.3, 0, 5, 1], [-2.5, 0, 5, 0]])

add("hex_bit_rail", "mechanical", "Hex bit storage rail", """
A storage rail for 1/4-inch hex driver bits: a bar 120 mm along X, 16 mm along Y and 12 mm tall, centred on the origin in X and Y and with its underside at Z = 0. Cut ten hexagonal sockets 10 mm deep from the top face, each 6.6 mm across the flats with two flats parallel to the X axis, centred on Y = 0 at X = -54, -42, -30, -18, -6, 6, 18, 30, 42 and 54 mm. Prints upright.""", """
import cadquery as cq
import math
result = cq.Workplane("XY").box(120, 16, 12, centered=(True, True, False))
pts = [(-54 + 12 * i, 0) for i in range(10)]
result = result.cut(cq.Workplane("XY").workplane(offset=2).pushPoints(pts).polygon(6, 6.6 / math.cos(math.radians(30))).extrude(10))
""", [120, 16, 12], [-60, -8, 0], [[-54, 0, 8, 0], [6, 0, 8, 0], [54, 0, 8, 0], [0, 0, 8, 1], [6, 0, 1, 1], [59, 0, 8, 1], [6, 3.5, 8, 1]])

add("phone_stand", "mechanical", "Desk phone stand (extruded side profile)", """
A desk phone stand made by extruding a side profile 70 mm along X (X = -35 to 35). The profile lies in the YZ plane and is the closed polygon through these (Y, Z) points in mm, in order: (0, 0), (90, 0), (90, 6), (40, 6), (62, 76), (56, 78), (30, 6), (18, 6), (18, 16), (12, 16), (12, 6), (0, 6). That gives a 6 mm base, a front lip that stops the phone sliding, and a leaning backrest. Then cut a 10 mm diameter cable hole vertically through the base at X = 0, Y = 24. Prints on its side or base-down.""", """
import cadquery as cq
pts = [(0, 0), (90, 0), (90, 6), (40, 6), (62, 76), (56, 78), (30, 6), (18, 6), (18, 16), (12, 16), (12, 6), (0, 6)]
result = cq.Workplane("YZ", origin=(-35, 0, 0)).polyline(pts).close().extrude(70)
result = result.cut(cq.Workplane("XY").center(0, 24).circle(5).extrude(6))
""", [70, 90, 78], [-35, 0, 0], [[0, 24, 3, 0], [0, 45, 3, 1], [0, 15, 12, 1], [0, 8, 12, 0], [0, 46.5, 40, 1], [0, 30, 40, 0], [0, 60, 40, 0], [20, 24, 3, 1]])

# ---------------- decorative / revolved / geometric
add("ribbed_planter", "decorative", "Ribbed planter with drainage hole", """
A ribbed plant pot, centred on the Z axis and standing on Z = 0: a cylinder of 90 mm outer diameter and 90 mm height with a 3 mm side wall and a 4 mm floor, open at the top. Sixteen straight vertical ribs run the full height on the outside, each 3 mm wide and protruding 3 mm (from radius 45 to 48 mm), spaced every 22.5 degrees starting on the +X axis. A 10 mm drainage hole goes through the centre of the floor.""", """
import cadquery as cq
result = cq.Workplane("XY").circle(45).extrude(90)
for k in range(16):
    rib = cq.Workplane("XY").box(4, 3, 90, centered=(False, True, False)).translate((44, 0, 0)).rotate((0, 0, 0), (0, 0, 1), 22.5 * k)
    result = result.union(rib)
result = result.cut(cq.Workplane("XY").workplane(offset=4).circle(42).extrude(86))
result = result.cut(cq.Workplane("XY").circle(5).extrude(4))
""", [96, 96, 90], [-48, -48, 0], [[0, 0, 2, 0], [10, 0, 2, 1], [0, 0, 50, 0], [43.5, 0, 50, 1], [46.5, 0, 50, 1], [0, 46.5, 50, 1], [45.61, 9.07, 50, 0]])

add("slotted_coaster", "decorative", "Coaster with recessed top and drain slots", """
A drink coaster: a disc 100 mm in diameter and 6 mm thick, centred on the Z axis and lying flat at Z = 0. The top face has an 88 mm diameter recess 2 mm deep, leaving a 6 mm wide raised rim. Eight straight radial drain slots, each 3 mm wide, go right through the disc from radius 10 mm to radius 35 mm, spaced every 45 degrees with the first along +X. Prints flat.""", """
import cadquery as cq
result = cq.Workplane("XY").circle(50).extrude(6)
result = result.cut(cq.Workplane("XY").workplane(offset=4).circle(44).extrude(2))
for k in range(8):
    result = result.cut(cq.Workplane("XY").box(25, 3, 6, centered=(False, True, False)).translate((10, 0, 0)).rotate((0, 0, 0), (0, 0, 1), 45 * k))
""", [100, 100, 6], [-50, -50, 0], [[0, 0, 3, 1], [20, 0, 3, 0], [0, -20, 3, 0], [18.48, 7.65, 3, 1], [40, 0, 5, 0], [47, 0, 5, 1], [40, 0, 3, 1]])

add("rounded_die", "decorative", "Rounded die with recessed pips", """
A 20 mm game die: a cube 20 mm on each side, centred on the Z axis in X and Y and with its underside at Z = 0 (Z = 0 to 20), with every edge rounded by a 1.5 mm fillet. Pips are cylindrical recesses 3.5 mm in diameter and 1 mm deep. The top face (+Z) has one pip at its centre. The +X face has two pips at (Y, Z) = (-5, 15) and (5, 5). The +Y face has three pips at (X, Z) = (-5, 15), (0, 10) and (5, 5). Leave the other three faces plain.""", """
import cadquery as cq
result = cq.Workplane("XY").box(20, 20, 20, centered=(True, True, False)).edges().fillet(1.5)
result = result.cut(cq.Workplane("XY").workplane(offset=19).circle(1.75).extrude(1))
result = result.cut(cq.Workplane("YZ", origin=(9, 0, 0)).pushPoints([(-5, 15), (5, 5)]).circle(1.75).extrude(1))
result = result.cut(cq.Workplane("XZ", origin=(0, 9, 0)).pushPoints([(-5, 15), (0, 10), (5, 5)]).circle(1.75).extrude(-1))
""", [20, 20, 20], [-10, -10, 0], [[0, 0, 19.5, 0], [9.5, -5, 15, 0], [9.5, 5, 5, 0], [9.5, 0, 10, 1], [0, 9.5, 10, 0], [5, 9.5, 5, 0], [-5, 9.5, 15, 0], [0, 0, 10, 1], [9.9, 9.9, 19.9, 0], [-9.5, 0, 10, 1]])

add("cable_grommet", "decorative", "Desk cable grommet", """
A desk cable grommet, centred on the Z axis and printed flange-down on the XY plane. A flat ring flange of 60 mm outer diameter and 40 mm inner diameter, 3 mm thick (Z = 0 to 3), is joined to a sleeve tube of 50 mm outer diameter and 45 mm inner diameter that runs from Z = 0 to Z = 20 and drops into a 50 mm desk hole. The flange's inner edge forms a lip 2.5 mm narrower than the sleeve bore.""", """
import cadquery as cq
result = cq.Workplane("XY").circle(30).circle(20).extrude(3).union(cq.Workplane("XY").circle(25).circle(22.5).extrude(20))
""", [60, 60, 20], [-30, -30, 0], [[0, 0, 10, 0], [21, 0, 1.5, 1], [19, 0, 1.5, 0], [23.5, 0, 10, 1], [21, 0, 10, 0], [27, 0, 10, 0], [28, 0, 1.5, 1]])

import os
if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), "gold_vol.json")):
    _V = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "gold_vol.json")))
    for _p in P: _p["params"]["vol"] = _V[_p["id"]]
if __name__ == "__main__":
    assert len(P) == 32, len(P)
    with open("prompts.jsonl", "w") as f:
        for p in P: f.write(json.dumps({k: v for k, v in p.items() if k != "gold"}) + "\n")
    for p in P: open(f"gold/{p['id']}.md", "w").write(f"Gold reference for {p['title']}.\n\n```python\n{p['gold']}```\n")
    print(len(P), "parts;", sorted(set(p["category"] for p in P)))
