"""B4 Unseen tool calling (effort 0, 2k cap) for eval v7 FINAL: 10 brand-new domains x (2 single-call + 2 multi-step) = 40 tasks, zero hints beyond the output format.
Domains avoid every eval-v6 and discovery-sweep tool domain."""
import json
import common  # sets sys.path
import tasks_p3 as P3
S = lambda **k: dict(type="string", **k); I = lambda **k: dict(type="integer", **k); N = lambda **k: dict(type="number", **k); B = dict(type="boolean")
def O(props, req, **k): return dict(type="object", properties=props, required=req, additionalProperties=False, **k)
def A(items, **k): return dict(type="array", items=items, **k)
def tool(name, desc, params): return dict(name=name, description=desc, parameters=params)
DAY = dict(description="ISO date YYYY-MM-DD"); CLK = dict(description="24h clock time HH:MM")
DOM = {}
LIFTS = ["gondola", "summit_quad", "east_chair", "bunny_carpet"]
DOM["ski_resort"] = dict(system="You are the mountain-operations assistant at Pinecrest Ridge ski resort.", tools=[
    tool("set_lift_status", "Open, close or put a lift on wind hold.", O(dict(lift=S(enum=LIFTS), status=S(enum=["open", "closed", "wind_hold"]), note=S()), ["lift", "status"])),
    tool("groom_run", "Schedule a snowcat to groom a run.", O(dict(run=S(minLength=1), pattern=S(enum=["corduroy", "moguls", "park"]), start=S(**CLK)), ["run", "pattern"])),
    tool("post_avalanche_level", "Publish the avalanche danger rating.", O(dict(zone=S(enum=["upper", "middle", "lower"]), level=I(minimum=1, maximum=5)), ["zone", "level"]))])
DOM["bakery"] = dict(system="You run the order desk at Crumb & Hearth, a wholesale bakery with ovens O1 to O4.", tools=[
    tool("create_order", "Record a wholesale order.", O(dict(customer=S(minLength=1), item=S(enum=["sourdough", "baguette", "croissant", "rye", "focaccia"]), quantity=I(minimum=1), deliver_on=S(**DAY)), ["customer", "item", "quantity", "deliver_on"])),
    tool("schedule_bake", "Book oven time for a product.", O(dict(oven=S(enum=["O1", "O2", "O3", "O4"]), item=S(enum=["sourdough", "baguette", "croissant", "rye", "focaccia"]), trays=I(minimum=1, maximum=40), temp_c=I(minimum=150, maximum=280)), ["oven", "item", "trays"])),
    tool("flag_allergen", "Attach an allergen warning to a product batch.", O(dict(item=S(enum=["sourdough", "baguette", "croissant", "rye", "focaccia"]), allergen=S(enum=["sesame", "nuts", "dairy", "egg", "soy"]), batch=S()), ["item", "allergen"]))])
DOM["fire_dispatch"] = dict(system="You assist the dispatcher at Redwater County Fire & Rescue (stations 1-9).", tools=[
    tool("dispatch_unit", "Send an apparatus to an incident.", O(dict(unit=S(pattern="^(E|L|R|M)[0-9]{1,2}$", description="E engine, L ladder, R rescue, M medic plus number"), address=S(minLength=3), priority=S(enum=["code1", "code2", "code3"])), ["unit", "address", "priority"])),
    tool("request_mutual_aid", "Ask a neighbouring county for help.", O(dict(county=S(minLength=1), resource=S(enum=["engine", "ladder", "tanker", "hazmat", "air"]), count=I(minimum=1, maximum=6)), ["county", "resource", "count"])),
    tool("set_station_status", "Change a station's availability.", O(dict(station=I(minimum=1, maximum=9), status=S(enum=["available", "out_of_service", "covering"])), ["station", "status"]))])
DOM["water_utility"] = dict(system="You support the control room of Ashby Valley Water, which runs pump stations PS1-PS6 and reservoirs North, South and Hilltop.", tools=[
    tool("set_pump", "Start, stop or change a pump station's speed.", O(dict(station=S(enum=["PS1", "PS2", "PS3", "PS4", "PS5", "PS6"]), running=B, speed_pct=I(minimum=0, maximum=100)), ["station", "running"])),
    tool("issue_boil_notice", "Publish a boil-water advisory for a district.", O(dict(district=S(minLength=1), reason=S(enum=["main_break", "low_pressure", "contamination", "maintenance"]), hours=I(minimum=1, maximum=168)), ["district", "reason"])),
    tool("set_reservoir_target", "Set a reservoir's target fill level.", O(dict(reservoir=S(enum=["North", "South", "Hilltop"]), level_pct=N(minimum=10, maximum=100)), ["reservoir", "level_pct"]))])
TANKS = ["reef_main", "shark_lagoon", "jelly_kreisel", "penguin_pool", "quarantine_q1"]
DOM["aquarium"] = dict(system="You are the life-support assistant at the Tidewater Public Aquarium.", tools=[
    tool("adjust_tank", "Change a tank's water parameters.", O(dict(tank=S(enum=TANKS), temp_c=N(minimum=0, maximum=32), salinity_ppt=N(minimum=0, maximum=40)), ["tank"])),
    tool("schedule_feeding", "Put a feeding on the schedule.", O(dict(tank=S(enum=TANKS), food=S(enum=["krill", "mysis", "herring", "pellets", "rotifers"]), time=S(**CLK), grams=I(minimum=1, maximum=5000)), ["tank", "food", "time"])),
    tool("move_animal", "Move an animal between tanks.", O(dict(animal_id=S(minLength=2), from_tank=S(enum=TANKS), to_tank=S(enum=TANKS)), ["animal_id", "from_tank", "to_tank"]))])
BLOCKS = ["A1", "A2", "B1", "B2", "C1"]
DOM["vineyard"] = dict(system="You help the vineyard manager at Ochre Hill Estate (blocks A1, A2, B1, B2, C1).", tools=[
    tool("log_brix", "Record a sugar reading for a block.", O(dict(block=S(enum=BLOCKS), brix=N(minimum=0, maximum=35), sample_date=S(**DAY)), ["block", "brix"])),
    tool("schedule_pick", "Book a harvest crew for a block.", O(dict(block=S(enum=BLOCKS), date=S(**DAY), crew_size=I(minimum=2, maximum=60), method=S(enum=["hand", "machine"])), ["block", "date", "method"])),
    tool("spray_block", "Order a spray application.", O(dict(block=S(enum=BLOCKS), product=S(enum=["sulfur", "copper", "kaolin", "none"]), rate_l_per_ha=N(minimum=0)), ["block", "product"]))])
DOM["parcel_lockers"] = dict(system="You operate the network of QuickBox parcel lockers. Locker sites have ids like QB-0412 and compartments come in sizes S, M, L.", tools=[
    tool("reserve_compartment", "Reserve a compartment for an incoming parcel.", O(dict(site=S(pattern="^QB-[0-9]{4}$"), size=S(enum=["S", "M", "L"]), tracking=S(minLength=6), hold_days=I(minimum=1, maximum=7)), ["site", "size", "tracking"])),
    tool("extend_pickup", "Give a customer more days to collect.", O(dict(tracking=S(minLength=6), extra_days=I(minimum=1, maximum=5)), ["tracking", "extra_days"])),
    tool("open_remote", "Remotely unlock a compartment.", O(dict(site=S(pattern="^QB-[0-9]{4}$"), compartment=I(minimum=1, maximum=96), reason=S(enum=["customer_locked_out", "maintenance", "courier_error"])), ["site", "compartment", "reason"]))])
DOM["concert_venue"] = dict(system="You assist the production manager at the Lantern Hall concert venue (capacity 2,400).", tools=[
    tool("set_door_time", "Set when doors open for a show.", O(dict(show_date=S(**DAY), doors=S(**CLK)), ["show_date", "doors"])),
    tool("book_crew", "Book stage crew for a call.", O(dict(role=S(enum=["rigger", "lighting", "audio", "stagehand", "security"]), count=I(minimum=1, maximum=40), call_time=S(**CLK), show_date=S(**DAY)), ["role", "count", "call_time"])),
    tool("set_capacity", "Change the ticketed capacity for a show.", O(dict(show_date=S(**DAY), capacity=I(minimum=100, maximum=2400), layout=S(enum=["standing", "seated", "mixed"])), ["show_date", "capacity"]))])
LINES = ["L1", "L2", "L3"]
DOM["recycling_plant"] = dict(system="You are the shift assistant at Greystone Materials Recovery Facility, which runs sorting lines L1-L3.", tools=[
    tool("set_line_speed", "Change a sorting line's belt speed.", O(dict(line=S(enum=LINES), speed_m_per_min=N(minimum=5, maximum=60)), ["line", "speed_m_per_min"])),
    tool("reject_load", "Reject an inbound truckload.", O(dict(ticket=S(minLength=3), reason=S(enum=["contamination", "hazardous", "overweight", "wrong_material"]), hauler=S()), ["ticket", "reason"])),
    tool("bale_material", "Start a baling run.", O(dict(material=S(enum=["cardboard", "pet", "hdpe", "aluminium", "mixed_paper"]), bales=I(minimum=1, maximum=200)), ["material", "bales"]))])
ROOMS = ["CR1", "CR2", "CR3", "FZ1", "FZ2"]
DOM["cold_storage"] = dict(system="You manage the warehouse system at Polar Dock cold storage (chill rooms CR1-CR3 and freezers FZ1-FZ2).", tools=[
    tool("set_room_temp", "Change a room's temperature setpoint.", O(dict(room=S(enum=ROOMS), setpoint_c=N(minimum=-30, maximum=10)), ["room", "setpoint_c"])),
    tool("receive_pallet", "Check in an arriving pallet.", O(dict(sscc=S(pattern="^[0-9]{18}$"), room=S(enum=ROOMS), product=S(minLength=1), cases=I(minimum=1)), ["sscc", "room", "product"])),
    tool("quarantine_lot", "Quarantine a product lot.", O(dict(lot=S(minLength=3), reason=S(enum=["temperature_excursion", "recall", "damage", "labeling"])), ["lot", "reason"]))])
SFMT = ('Respond only with the action: emit a single JSON object whose "tool" key holds the tool name and whose "arguments" key holds its parameters. Emit nothing else.')
MFMT = ('Respond only with the action: emit a JSON array containing every required call in the order they must run, each element an object with "tool" and "arguments" keys. Emit nothing else.')
def sysmsg(d, fmt): return DOM[d]["system"] + "\n\nAvailable tools:\n" + json.dumps(DOM[d]["tools"], indent=2) + "\n\n" + fmt
SQ = [
 ("ski_resort", "Wind's gusting 70 on the ridge, put the summit quad on wind hold.", "set_lift_status", {"lift": "summit_quad", "status": "wind_hold"}),
 ("ski_resort", "Upper mountain avalanche danger goes to 4 today.", "post_avalanche_level", {"zone": "upper", "level": 4}),
 ("bakery", "The Larder Cafe wants 36 croissants delivered on 2026-12-18.", "create_order", {"~customer": "Larder", "item": "croissant", "quantity": 36, "deliver_on": "2026-12-18"}),
 ("bakery", "Put 12 trays of baguettes in oven 3 at 250 degrees.", "schedule_bake", {"oven": "O3", "item": "baguette", "trays": 12, "temp_c": 250}),
 ("fire_dispatch", "Send Engine 4 code 3 to 118 Birch Hollow Road, smoke showing.", "dispatch_unit", {"unit": "E4", "~address": "118 Birch Hollow", "priority": "code3"}),
 ("fire_dispatch", "Station 6 is out of service while they swap the pump.", "set_station_status", {"station": 6, "status": "out_of_service"}),
 ("water_utility", "Run PS4 at 65 percent.", "set_pump", {"station": "PS4", "running": True, "speed_pct": 65}),
 ("water_utility", "Main break in Millbrook - boil-water notice for 48 hours.", "issue_boil_notice", {"~district": "Millbrook", "reason": "main_break", "hours": 48}),
 ("aquarium", "Drop the jelly kreisel to 14.5 degrees.", "adjust_tank", {"tank": "jelly_kreisel", "temp_c": 14.5}),
 ("aquarium", "Feed the penguins 1,800 grams of herring at 14:00.", "schedule_feeding", {"tank": "penguin_pool", "food": "herring", "time": "14:00", "grams": 1800}),
 ("vineyard", "B2 read 23.4 brix this morning, 2026-09-14.", "log_brix", {"block": "B2", "brix": 23.4, "sample_date": "2026-09-14"}),
 ("vineyard", "Hand-pick A1 on 2026-09-21 with a crew of 18.", "schedule_pick", {"block": "A1", "date": "2026-09-21", "crew_size": 18, "method": "hand"}),
 ("parcel_lockers", "Customer with parcel 1Z84A9930217 needs 3 more days to collect.", "extend_pickup", {"tracking": "1Z84A9930217", "extra_days": 3}),
 ("parcel_lockers", "Pop compartment 41 at QB-0907, the courier put it in the wrong door.", "open_remote", {"site": "QB-0907", "compartment": 41, "reason": "courier_error"}),
 ("concert_venue", "Doors at 19:00 for the 2027-01-22 show.", "set_door_time", {"show_date": "2027-01-22", "doors": "19:00"}),
 ("concert_venue", "Make the 2027-02-05 gig seated with 1,100 capacity.", "set_capacity", {"show_date": "2027-02-05", "capacity": 1100, "layout": "seated"}),
 ("recycling_plant", "Slow L2 down to 22 metres a minute.", "set_line_speed", {"line": "L2", "speed_m_per_min": 22}),
 ("recycling_plant", "Reject ticket GT-5531 from Hart Haulage, it's full of propane bottles.", "reject_load", {"ticket": "GT-5531", "reason": "hazardous", "~hauler": "Hart"}),
 ("cold_storage", "Set freezer 2 to minus 24.", "set_room_temp", {"room": "FZ2", "setpoint_c": -24}),
 ("cold_storage", "Quarantine lot BX-7712 - its labels are wrong.", "quarantine_lot", {"lot": "BX-7712", "reason": "labeling"}),
]
MQ = [
 ("ski_resort", "Close the east chair, then groom Foxtail into corduroy starting at 16:30.", [("set_lift_status", {"lift": "east_chair", "status": "closed"}), ("groom_run", {"~run": "Foxtail", "pattern": "corduroy", "start": "16:30"})]),
 ("ski_resort", "Middle zone avalanche rating 3 and lower zone 2, then open the gondola.", [("post_avalanche_level", {"zone": "middle", "level": 3}), ("post_avalanche_level", {"zone": "lower", "level": 2}), ("set_lift_status", {"lift": "gondola", "status": "open"})]),
 ("bakery", "Book 20 trays of sourdough in O1, then flag the sourdough for sesame on batch SD-1214.", [("schedule_bake", {"oven": "O1", "item": "sourdough", "trays": 20}), ("flag_allergen", {"item": "sourdough", "allergen": "sesame", "batch": "SD-1214"})]),
 ("bakery", "Northgate Deli wants 40 rye for 2026-12-19 and 25 focaccia for 2026-12-20.", [("create_order", {"~customer": "Northgate", "item": "rye", "quantity": 40, "deliver_on": "2026-12-19"}), ("create_order", {"~customer": "Northgate", "item": "focaccia", "quantity": 25, "deliver_on": "2026-12-20"})]),
 ("fire_dispatch", "Working fire at 9 Quarry Lane: send Ladder 2 and Medic 7 code 3, then ask Bexley County for two tankers.", [("dispatch_unit", {"unit": "L2", "~address": "9 Quarry", "priority": "code3"}), ("dispatch_unit", {"unit": "M7", "~address": "9 Quarry", "priority": "code3"}), ("request_mutual_aid", {"~county": "Bexley", "resource": "tanker", "count": 2})]),
 ("fire_dispatch", "Station 3 is covering for station 5, which goes out of service.", [("set_station_status", {"station": 3, "status": "covering"}), ("set_station_status", {"station": 5, "status": "out_of_service"})]),
 ("water_utility", "Stop PS2, then set Hilltop reservoir to fill to 85 percent.", [("set_pump", {"station": "PS2", "running": False}), ("set_reservoir_target", {"reservoir": "Hilltop", "level_pct": 85})]),
 ("water_utility", "Low pressure in Elm Park: issue a 24 hour boil notice, then start PS5 at full speed.", [("issue_boil_notice", {"~district": "Elm Park", "reason": "low_pressure", "hours": 24}), ("set_pump", {"station": "PS5", "running": True, "speed_pct": 100})]),
 ("aquarium", "Move turtle T-09 from quarantine to the reef main, then schedule 300 g of mysis for the reef at 10:30.", [("move_animal", {"animal_id": "T-09", "from_tank": "quarantine_q1", "to_tank": "reef_main"}), ("schedule_feeding", {"tank": "reef_main", "food": "mysis", "time": "10:30", "grams": 300})]),
 ("aquarium", "Set the shark lagoon to 24 C and salinity 34, then feed it 2,500 g of herring at 15:00.", [("adjust_tank", {"tank": "shark_lagoon", "temp_c": 24, "salinity_ppt": 34}), ("schedule_feeding", {"tank": "shark_lagoon", "food": "herring", "time": "15:00", "grams": 2500})]),
 ("vineyard", "Log 21.8 brix for C1, then spray C1 with copper at 3.5 litres per hectare.", [("log_brix", {"block": "C1", "brix": 21.8}), ("spray_block", {"block": "C1", "product": "copper", "rate_l_per_ha": 3.5})]),
 ("vineyard", "Machine-harvest B1 on 2026-09-28 and A2 on 2026-09-29.", [("schedule_pick", {"block": "B1", "date": "2026-09-28", "method": "machine"}), ("schedule_pick", {"block": "A2", "date": "2026-09-29", "method": "machine"})]),
 ("parcel_lockers", "Reserve a large compartment at QB-0412 for tracking JD0148822736, held 5 days, and give tracking JD0148822219 two extra days.", [("reserve_compartment", {"site": "QB-0412", "size": "L", "tracking": "JD0148822736", "hold_days": 5}), ("extend_pickup", {"tracking": "JD0148822219", "extra_days": 2})]),
 ("parcel_lockers", "Customer is locked out of compartment 7 at QB-1188 - open it, then reserve a small one at QB-1188 for RM77104512GB.", [("open_remote", {"site": "QB-1188", "compartment": 7, "reason": "customer_locked_out"}), ("reserve_compartment", {"site": "QB-1188", "size": "S", "tracking": "RM77104512GB"})]),
 ("concert_venue", "For 2027-03-12, standing room at the full 2,400, doors at 18:30.", [("set_capacity", {"show_date": "2027-03-12", "capacity": 2400, "layout": "standing"}), ("set_door_time", {"show_date": "2027-03-12", "doors": "18:30"})]),
 ("concert_venue", "Book 6 riggers at 08:00 and 4 audio techs at 12:00, both for 2027-01-22.", [("book_crew", {"role": "rigger", "count": 6, "call_time": "08:00", "show_date": "2027-01-22"}), ("book_crew", {"role": "audio", "count": 4, "call_time": "12:00", "show_date": "2027-01-22"})]),
 ("recycling_plant", "Run 40 bales of cardboard, then speed L1 up to 35 m per minute.", [("bale_material", {"material": "cardboard", "bales": 40}), ("set_line_speed", {"line": "L1", "speed_m_per_min": 35})]),
 ("recycling_plant", "Ticket GT-5602 is overweight, reject it; then bale 12 of aluminium.", [("reject_load", {"ticket": "GT-5602", "reason": "overweight"}), ("bale_material", {"material": "aluminium", "bales": 12})]),
 ("cold_storage", "Check in pallet 003012345678901234 with 64 cases of salmon fillets to FZ1, then set FZ1 to -22.", [("receive_pallet", {"sscc": "003012345678901234", "room": "FZ1", "~product": "salmon", "cases": 64}), ("set_room_temp", {"room": "FZ1", "setpoint_c": -22})]),
 ("cold_storage", "CR2 went warm overnight: quarantine lot CH-0931 for the temperature excursion and bring CR2 back to 3 degrees.", [("quarantine_lot", {"lot": "CH-0931", "reason": "temperature_excursion"}), ("set_room_temp", {"room": "CR2", "setpoint_c": 3})]),
]
assert len(SQ) == 20 and len(MQ) == 20
from collections import Counter
TS, TM = [], []; c1, c2 = Counter(), Counter()
for d, u, t, exp in SQ:
    c1[d] += 1; TS.append(dict(id=f"ts_{d}_{c1[d]}", block="B4", domain="tool_unseen", kind="tool1", tdom=d, expected_tool=t, expect=exp, messages=[{"role": "system", "content": sysmsg(d, SFMT)}, {"role": "user", "content": u}]))
for d, u, calls in MQ:
    c2[d] += 1; TM.append(dict(id=f"tm_{d}_{c2[d]}", block="B4", domain="tool_unseen", kind="toolN", tdom=d, calls=calls, messages=[{"role": "system", "content": sysmsg(d, MFMT)}, {"role": "user", "content": u}]))
T = TS + TM
def schema(d, name):
    return next((t["parameters"] for t in DOM[d]["tools"] if t["name"] == name), None)
def judge_call(d, o, name, exp):
    if not isinstance(o, dict): return False, ["not an object"]
    if o.get("tool") != name: return False, [f"tool {o.get('tool')!r} != {name}"]
    a = o.get("arguments")
    if not isinstance(a, dict): return False, ["arguments not an object"]
    errs = P3.validate(a, schema(d, name))
    sem = P3.semantic(a, exp)
    return (not errs and not sem), errs[:3] + [str(x)[:120] for x in sem[:3]]
def judge_seq(t, o):
    if not isinstance(o, list): return False, ["not a JSON array"]
    if len(o) != len(t["calls"]): return False, [f"{len(o)} calls, expected {len(t['calls'])}"]
    errs = []
    for i, (name, exp) in enumerate(t["calls"]):
        okc, why = judge_call(t["tdom"], o[i], name, exp)
        if not okc: errs.append(f"call {i}: " + "; ".join(why))
    return not errs, errs
