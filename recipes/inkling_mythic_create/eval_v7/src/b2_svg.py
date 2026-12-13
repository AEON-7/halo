"""B2 Direct SVG diagrams: 40 NEW tasks for eval v7 FINAL (effort 0, 2k cap). Static XML checks + headless render non-blank check.
Topics chosen to avoid every eval-v6 and discovery-sweep SVG topic."""
import re
SV = []
def svg(i, ask, need, labels=()):
    """need: tag -> min count ('shape' = any of rect/circle/ellipse/line/polyline/polygon/path); labels: substrings that must appear in <text> content."""
    SV.append(dict(id=i, block="B2", domain="direct_svg", kind="svg", need=need, labels=list(labels), prompt=ask + " Answer with the SVG code only."))
svg('w01_food_web', 'Draw an SVG food web for a meadow with Grass, Rabbit, Mouse, Fox and Hawk as labelled nodes and arrows pointing from each food to the animal that eats it (at least five arrows).', dict(shape=10, text=5), ['Grass', 'Rabbit', 'Mouse', 'Fox', 'Hawk'])
svg('w02_osi_stack', 'Draw the seven-layer OSI model as an SVG stack of seven coloured horizontal bands, from Physical at the bottom up to Application at the top, each band labelled with its name and number.', dict(rect=7, text=7), ['Physical', 'Data Link', 'Network', 'Transport', 'Session', 'Presentation', 'Application'])
svg('w03_rectifier', 'Draw an SVG schematic of a half-wave rectifier: an AC source, a diode D1 drawn as a triangle with a bar, a load resistor RL, and small input and output waveform sketches.', dict(shape=8, text=3), ['D1', 'RL', 'AC'])
svg('w04_grouped_bars', 'Create an SVG grouped bar chart comparing two shops, North and South, across four quarters Q1 to Q4, with two side-by-side bars per quarter in different colours, a legend and axis ticks.', dict(rect=8, text=6), ['Q1', 'Q4', 'North', 'South'])
svg('w05_tooth', 'Draw a labelled SVG cross-section of a human molar showing the enamel, dentin, pulp chamber, root canal and gum line.', dict(shape=5, text=5), ['Enamel', 'Dentin', 'Pulp', 'Root', 'Gum'])
svg('w06_moon_phases', 'Draw the eight lunar phases as an SVG row of moons from New Moon to Waning Crescent, shading the dark part of each disc, with a short name under each.', dict(circle=8, text=8), ['New', 'Full', 'First Quarter', 'Waning Crescent'])
svg('w07_binary_tree', 'Draw an SVG binary search tree containing the keys 50, 30, 70, 20, 40, 60 and 80 as circles with the key written inside and lines joining each parent to its children.', dict(circle=7, line=6, text=7), ['50', '30', '70', '20', '40', '60', '80'])
svg('w08_hydraulic_press', 'Draw an SVG diagram of a hydraulic press: a small piston and a large piston joined by fluid in a U-shaped vessel, with force arrows labelled F1 and F2 and areas labelled A1 and A2.', dict(shape=6, text=4), ['F1', 'F2', 'A1', 'A2'])
svg('w09_volcano', 'Draw a labelled SVG cross-section of a stratovolcano showing the magma chamber, the main vent, the crater, layers of ash and lava, and an ash cloud above.', dict(shape=6, text=4), ['Magma', 'Vent', 'Crater', 'Ash'])
svg('w10_pulley_block', 'Draw an SVG block-and-tackle with two pulleys (one fixed to a beam, one moving), the rope wrapped around both, a hanging load box labelled Load and an effort arrow labelled Effort.', dict(circle=2, shape=6, text=2), ['Load', 'Effort'])
svg('w11_rocket_stages', 'Draw an SVG cutaway of a two-stage rocket standing upright with Stage 1, Stage 2, the Payload fairing, engines at the base and fins, each part labelled.', dict(shape=6, text=3), ['Stage 1', 'Stage 2', 'Payload'])
svg('w12_theatre_seats', 'Draw an SVG seating plan of a small theatre: a Stage at the top and five curved rows of seats labelled A to E, at least eight seats per row, with two seats coloured as booked.', dict(shape=41, text=6), ['Stage', 'A', 'E'])
svg('w13_funnel', 'Create an SVG conversion funnel with four stacked trapezoids narrowing downward for Visits 10000, Signups 2400, Trials 900 and Paid 310, each labelled with its stage and count.', dict(shape=4, text=4), ['Visits', 'Signups', 'Trials', 'Paid', '310'])
svg('w14_thermometer', 'Draw an SVG liquid-in-glass thermometer with a bulb and a tube filled red up to 37 degrees, tick marks every 5 degrees from 0 to 50 and a label reading 37 °C.', dict(line=11, shape=13), ['37', '°C'])
svg('w15_ear', 'Draw a labelled SVG diagram of the human ear showing the outer ear canal, the eardrum, the three ossicles, the cochlea and the auditory nerve.', dict(shape=6, text=5), ['Eardrum', 'Cochlea', 'Ossicles', 'Nerve'])
svg('w16_em_spectrum', 'Draw an SVG strip of the electromagnetic spectrum with seven coloured segments Radio, Microwave, Infrared, Visible, Ultraviolet, X-ray and Gamma, plus an arrow showing increasing frequency.', dict(rect=7, text=7), ['Radio', 'Microwave', 'Infrared', 'Visible', 'Ultraviolet', 'X-ray', 'Gamma'])
svg('w17_git_graph', 'Draw an SVG git history graph: a main branch with at least five commit circles, a feature branch that splits off and has two commits, and a merge back into main, with the branch names main and feature.', dict(circle=7, shape=10, text=2), ['main', 'feature'])
svg('w18_dns_lookup', 'Draw an SVG diagram of a recursive DNS lookup with boxes for Client, Resolver, Root, TLD and Authoritative servers and numbered arrows showing the query order.', dict(rect=5, shape=9, text=5), ['Client', 'Resolver', 'Root', 'TLD', 'Authoritative'])
svg('w19_rock_cycle', 'Draw an SVG rock-cycle diagram with Igneous, Sedimentary and Metamorphic rock plus Magma as labelled nodes, linked by arrows labelled with processes such as melting and erosion.', dict(shape=8, text=6), ['Igneous', 'Sedimentary', 'Metamorphic', 'Magma'])
svg('w20_heatmap', 'Create an SVG heatmap of gym attendance with five weekday rows Mon to Fri and five time-slot columns, 25 cells shaded from pale to dark by value, and a colour key.', dict(rect=25, text=5), ['Mon', 'Fri'])
svg('w21_pythagoras', "Draw an SVG proof picture of Pythagoras' theorem: a right triangle with squares built on each of its three sides, the sides labelled a, b and c, and the caption a² + b² = c².", dict(shape=4, text=4), ['a', 'b', 'c', 'c²'])
svg('w22_unit_circle', 'Draw an SVG unit circle with x and y axes, the angles 0, π/2, π and 3π/2 labelled at the axis crossings, and a radius at 45° with its cosine and sine projections dashed.', dict(circle=1, line=4, text=4), ['π/2', '3π/2'])
svg('w23_battery_cell', 'Draw a labelled SVG cutaway of a lithium-ion pouch cell showing the anode, cathode, separator and electrolyte layers and the two terminal tabs marked + and −.', dict(rect=6, text=4), ['Anode', 'Cathode', 'Separator', 'Electrolyte'])
svg('w24_four_stroke', 'Draw four SVG panels of a four-stroke engine cycle titled Intake, Compression, Power and Exhaust, each with a cylinder, a piston and arrows showing piston motion.', dict(rect=8, shape=12, text=4), ['Intake', 'Compression', 'Power', 'Exhaust'])
svg('w25_waveforms', 'Draw three stacked SVG waveforms on a shared time axis: a square wave, a triangle wave and a sawtooth wave, each drawn as a polyline or path and labelled on the left.', dict(shape=4, text=3), ['Square', 'Triangle', 'Sawtooth'])
svg('w26_drivetrain', 'Draw an SVG side view of a bicycle drivetrain with the chainring, chain, rear cassette, derailleur and pedal crank all labelled.', dict(circle=2, shape=6, text=5), ['Chainring', 'Chain', 'Cassette', 'Derailleur', 'Crank'])
svg('w27_bar_magnet', 'Draw an SVG bar magnet split into a red N half and a blue S half, surrounded by at least six curved magnetic field lines running from N to S with arrowheads.', dict(rect=2, path=6, text=2), ['N', 'S'])
svg('w28_swimlanes', 'Draw an SVG swimlane process diagram with three horizontal lanes Customer, Sales and Warehouse and at least five rounded step boxes joined by arrows that cross between lanes.', dict(rect=8, shape=12, text=8), ['Customer', 'Sales', 'Warehouse'])
svg('w29_month_calendar', 'Draw an SVG wall calendar page for December 2026 with a title, weekday headers Mon to Sun and a grid of day cells in which the 1st falls on a Tuesday and the 25th is highlighted.', dict(rect=31, text=38), ['December', 'Mon', 'Sun', '25'])
svg('w30_chess_position', 'Draw an SVG 8 by 8 chessboard with alternating light and dark squares, file letters a to h and rank numbers 1 to 8 around the edge, and at least four pieces shown as letters or symbols.', dict(rect=64, text=16), ['a', 'h', '1', '8'])
svg('w31_resistor_bands', 'Draw an SVG of a through-hole resistor with four colour bands for a 4.7 kΩ ±5% part (yellow, violet, red, gold), its two leads, and a caption reading 4.7 kΩ.', dict(rect=5, shape=7, text=1), ['4.7 k'])
svg('w32_wasd_keys', 'Draw an SVG of a gaming keyboard cluster: keys W, A, S and D plus Space and Shift as rounded keycaps with their letters, with W highlighted.', dict(rect=6, text=6), ['W', 'A', 'S', 'D', 'Space', 'Shift'])
svg('w33_crossroads', 'Draw a top-down SVG of a four-way road intersection with dashed lane markings, a zebra crossing on each side and four traffic lights showing red or green.', dict(rect=12, circle=8), [])
svg('w34_water_molecule', 'Draw an SVG model of a water molecule: an oxygen atom labelled O with two hydrogen atoms labelled H, bonds between them, two lone pairs, and the bond angle labelled 104.5°.', dict(circle=3, shape=5, text=4), ['O', 'H', '104.5'])
svg('w35_neuron', 'Draw a labelled SVG neuron with branching dendrites, a cell body with nucleus, a long myelinated axon with nodes of Ranvier and axon terminals.', dict(shape=10, text=5), ['Dendrite', 'Nucleus', 'Axon', 'Myelin', 'Terminal'])
svg('w36_activity_rings', 'Draw an SVG fitness tracker with three concentric progress rings Move, Exercise and Stand drawn as partial arcs in different colours over faint full-circle tracks, with percentage labels.', dict(shape=6, text=3), ['Move', 'Exercise', 'Stand'])
svg('w37_seven_segment', 'Draw an SVG seven-segment display showing the digits 2 0 2 6 side by side, each digit built from seven polygon segments with lit segments bright and unlit segments dim.', dict(polygon=28), [])
svg('w38_atmosphere_layers', "Draw an SVG vertical profile of Earth's atmosphere with bands for the Troposphere, Stratosphere, Mesosphere and Thermosphere, altitude ticks in km and an ozone layer marker.", dict(rect=4, text=6), ['Troposphere', 'Stratosphere', 'Mesosphere', 'Thermosphere', 'km'])
svg('w39_candlesticks', 'Create an SVG candlestick chart of a stock over seven trading days with a body rectangle and a high-low wick line per day, rising days green and falling days red, and a price axis.', dict(rect=7, line=7, text=4), [])
svg('w40_dice_faces', 'Draw all six faces of a die in SVG as rounded squares in a row, each showing the correct number of pips from one to six as dots.', dict(rect=6, circle=21), [])
assert len(SV) == 40 and len({t["id"] for t in SV}) == 40
SHAPES = ("rect", "circle", "ellipse", "line", "polyline", "polygon", "path")
def svg_src(fin):
    m = re.search(r"<svg\b.*?</svg>", fin, re.S | re.I); return m.group(0) if m else None
def score_svg_static(t, fin):
    import xml.etree.ElementTree as ET
    src = svg_src(fin)
    if not src: return False, "no <svg>", None
    try: root = ET.fromstring(src)
    except Exception as e: return False, f"XML parse: {str(e)[:100]}", None
    tag = lambda e: e.tag.split("}")[-1]
    if tag(root) != "svg" or not (root.get("viewBox") or (root.get("width") and root.get("height"))): return False, "root not <svg> with viewBox/width+height", src
    cnt = {}
    for e in root.iter(): cnt[tag(e)] = cnt.get(tag(e), 0) + 1
    cnt["shape"] = sum(cnt.get(s, 0) for s in SHAPES)
    bad = [f"{k}>={v} (got {cnt.get(k, 0)})" for k, v in t["need"].items() if cnt.get(k, 0) < v]
    txt = " ".join("".join(e.itertext()) for e in root.iter() if tag(e) == "text").lower()
    bad += [f"label {l!r}" for l in t["labels"] if l.lower() not in txt]
    return not bad, "; ".join(bad)[:160], src
