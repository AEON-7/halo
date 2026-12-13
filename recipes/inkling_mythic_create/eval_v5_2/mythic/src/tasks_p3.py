"""Pillar 3 (Mythic-Create eval v5.2): 60 NEW held-out agentic tool-calling prompts (6 domains x 10), reasoning_effort 0.0, 2048 cap.
No formatting crutches: the system prompt states the call format once, as a real agent runtime does; nothing about fences, prose or thinking.
Strict pass = no thinking block, the final reply parses with json.loads as-is, correct tool, full JSON-Schema validity, exact semantic argument checks."""
import json, re, math
S = lambda **k: dict(type="string", **k); I = lambda **k: dict(type="integer", **k); N = lambda **k: dict(type="number", **k); B = dict(type="boolean")
def O(props, req, **k): return dict(type="object", properties=props, required=req, additionalProperties=False, **k)
def A(items, **k): return dict(type="array", items=items, **k)
def tool(name, desc, params): return dict(name=name, description=desc, parameters=params)

DOM = {}
DOM["devops"] = dict(system="You are the on-call automation agent for the Halcyon platform team. You operate the production Kubernetes clusters through the tools below.",
 tools=[tool("scale_deployment", "Set the replica count of a deployment.", O(dict(cluster=S(enum=["prod-us-east", "prod-eu-west", "staging"]), namespace=S(), deployment=S(), replicas=I(minimum=0, maximum=200)), ["cluster", "namespace", "deployment", "replicas"])),
        tool("rollout_restart", "Trigger a rolling restart of a deployment.", O(dict(cluster=S(enum=["prod-us-east", "prod-eu-west", "staging"]), namespace=S(), deployment=S(), max_unavailable=I(minimum=0, maximum=10), reason=S(maxLength=200)), ["cluster", "namespace", "deployment"])),
        tool("set_resources", "Update CPU / memory requests and limits of one container.", O(dict(cluster=S(enum=["prod-us-east", "prod-eu-west", "staging"]), namespace=S(), deployment=S(), container=S(),
             requests=O(dict(cpu=S(pattern="^[0-9]+m$"), memory=S(pattern="^[0-9]+(Mi|Gi)$")), ["cpu", "memory"]), limits=O(dict(cpu=S(pattern="^[0-9]+m$"), memory=S(pattern="^[0-9]+(Mi|Gi)$")), ["cpu", "memory"])), ["cluster", "namespace", "deployment", "container", "limits"])),
        tool("create_alert", "Create a Prometheus alert rule.", O(dict(name=S(pattern="^[a-z0-9-]+$"), expr_metric=S(enum=["error_rate_5xx", "latency_p99_ms", "cpu_util", "mem_util", "queue_backlog", "restart_count"]),
             comparison=S(enum=[">", ">=", "<", "<="]), threshold=N(), for_minutes=I(minimum=1, maximum=120), severity=S(enum=["info", "warning", "critical"]), notify=A(S(), minItems=1), labels=dict(type="object", additionalProperties=S())),
             ["name", "expr_metric", "comparison", "threshold", "for_minutes", "severity", "notify"]))])
DOM["robotics"] = dict(system="You control the six-axis arms and grippers in cell 4 of the Oberon assembly line. Distances are metres, angles degrees, forces newtons.",
 tools=[tool("move_joint", "Rotate a single joint to an absolute angle.", O(dict(robot_id=S(enum=["arm-a", "arm-b"]), joint=S(enum=["base", "shoulder", "elbow", "wrist_1", "wrist_2", "wrist_3"]), angle_deg=N(minimum=-360, maximum=360), speed_pct=I(minimum=1, maximum=100)), ["robot_id", "joint", "angle_deg"])),
        tool("move_to_pose", "Move the tool centre point to a Cartesian pose.", O(dict(robot_id=S(enum=["arm-a", "arm-b"]), pose=O(dict(x=N(), y=N(), z=N(), roll=N(), pitch=N(), yaw=N()), ["x", "y", "z", "roll", "pitch", "yaw"]),
             frame=S(enum=["base", "world", "tool"]), motion=S(enum=["joint", "linear"]), speed_pct=I(minimum=1, maximum=100)), ["robot_id", "pose", "frame", "motion"])),
        tool("set_gripper", "Open or close a gripper.", O(dict(gripper_id=S(enum=["grip-a", "grip-b"]), action=S(enum=["open", "close"]), force_n=N(minimum=0, maximum=140), width_mm=N(minimum=0, maximum=85)), ["gripper_id", "action"])),
        tool("run_path", "Execute a Cartesian waypoint path.", O(dict(robot_id=S(enum=["arm-a", "arm-b"]), waypoints=A(O(dict(x=N(), y=N(), z=N()), ["x", "y", "z"]), minItems=2), blend_radius_mm=N(minimum=0, maximum=50), loop_count=I(minimum=1, maximum=1000), max_speed_mps=N(minimum=0.01, maximum=2)), ["robot_id", "waypoints"]))])
DOM["cadsim"] = dict(system="You are the simulation orchestration assistant for the Vantor mechanical design group. You drive our meshing, FEA, CFD and export services.",
 tools=[tool("generate_mesh", "Mesh a CAD model.", O(dict(model_id=S(pattern="^MDL-[0-9]{4}$"), element_type=S(enum=["tet4", "tet10", "hex8", "hex20"]), global_size_mm=N(exclusiveMinimum=0), refinements=A(O(dict(face_id=I(minimum=1), size_mm=N(exclusiveMinimum=0)), ["face_id", "size_mm"]))), ["model_id", "element_type", "global_size_mm"])),
        tool("run_structural", "Run a structural FEA study.", O(dict(model_id=S(pattern="^MDL-[0-9]{4}$"), analysis=S(enum=["static", "modal", "buckling"]), material=S(enum=["Al6061-T6", "Ti-6Al-4V", "SS316L", "PA12", "PETG"]),
             fixed_faces=A(I(minimum=1), minItems=1), loads=A(O(dict(face_id=I(minimum=1), kind=S(enum=["force", "pressure"]), magnitude=N(), direction=S(enum=["+x", "-x", "+y", "-y", "+z", "-z", "normal"])), ["face_id", "kind", "magnitude", "direction"])), num_modes=I(minimum=1, maximum=50)),
             ["model_id", "analysis", "material", "fixed_faces"])),
        tool("run_cfd", "Run a steady incompressible CFD case.", O(dict(model_id=S(pattern="^MDL-[0-9]{4}$"), fluid=S(enum=["air", "water"]), inlet_velocity_mps=N(minimum=0), turbulence_model=S(enum=["laminar", "k-epsilon", "k-omega-sst"]), iterations=I(minimum=10, maximum=20000), report=A(S(enum=["drag", "lift", "pressure_drop", "max_velocity"]))), ["model_id", "fluid", "inlet_velocity_mps", "turbulence_model"])),
        tool("export_model", "Export a model for manufacturing.", O(dict(model_id=S(pattern="^MDL-[0-9]{4}$"), format=S(enum=["step", "stl", "3mf", "obj", "iges"]), units=S(enum=["mm", "inch"]), binary=B, tolerance_mm=N(exclusiveMinimum=0)), ["model_id", "format", "units"]))])
DOM["lab"] = dict(system="You are LabPilot, the assistant that runs instruments in the Corvid biophysics lab. Temperatures are in degrees Celsius, wavelengths in nanometres.",
 tools=[tool("set_thermal_program", "Program a temperature controller.", O(dict(instrument=S(enum=["incubator-1", "incubator-2", "peltier-stage", "thermocycler"]), steps=A(O(dict(target_c=N(minimum=-20, maximum=110), ramp_c_per_min=N(exclusiveMinimum=0), hold_min=N(minimum=0)), ["target_c", "hold_min"]), minItems=1), cycles=I(minimum=1, maximum=99)), ["instrument", "steps"])),
        tool("acquire_spectrum", "Acquire an optical spectrum.", O(dict(spectrometer=S(enum=["uvvis-1", "fluoro-1", "raman-1"]), start_nm=N(minimum=190, maximum=1100), stop_nm=N(minimum=190, maximum=1100), step_nm=N(exclusiveMinimum=0), integration_ms=I(minimum=1, maximum=60000), averages=I(minimum=1, maximum=256), excitation_nm=N()), ["spectrometer", "start_nm", "stop_nm", "step_nm", "integration_ms"])),
        tool("plate_read", "Schedule a microplate reader measurement.", O(dict(plate_id=S(pattern="^PL-[0-9]{5}$"), mode=S(enum=["absorbance", "fluorescence", "luminescence"]), wavelengths_nm=A(I(minimum=200, maximum=1000)), wells=A(S(pattern="^[A-H](1[0-2]|[1-9])$"), minItems=1), shake_s=I(minimum=0, maximum=600), temperature_c=N(minimum=4, maximum=45)), ["plate_id", "mode", "wells"])),
        tool("register_sample", "Register a sample in the LIMS.", O(dict(sample_id=S(pattern="^S-[0-9]{6}$"), type=S(enum=["protein", "dna", "rna", "cell_lysate", "buffer"]), concentration=O(dict(value=N(minimum=0), unit=S(enum=["mg/mL", "ug/mL", "nM", "uM", "mM"])), ["value", "unit"]), volume_ul=N(minimum=0), storage=S(enum=["-80C", "-20C", "4C", "RT"]), hazards=A(S(enum=["biohazard", "flammable", "toxic", "corrosive"]))), ["sample_id", "type", "storage"]))])
DOM["data"] = dict(system="You are the data platform agent for Meridian Analytics. You can query warehouses and manage pipelines with the tools below.",
 tools=[tool("run_query", "Run a read-only SQL query.", O(dict(warehouse=S(enum=["analytics", "finance", "events"]), sql=S(minLength=10), max_rows=I(minimum=1, maximum=100000), timeout_s=I(minimum=1, maximum=3600)), ["warehouse", "sql"])),
        tool("create_pipeline", "Create a scheduled ingestion pipeline.", O(dict(name=S(pattern="^[a-z][a-z0-9_]{2,40}$"), source=O(dict(kind=S(enum=["postgres", "s3", "kafka", "http"]), location=S()), ["kind", "location"]), destination=O(dict(warehouse=S(enum=["analytics", "finance", "events"]), table=S()), ["warehouse", "table"]),
             schedule=S(), mode=S(enum=["full", "incremental"]), cursor_column=S()), ["name", "source", "destination", "schedule", "mode"])),
        tool("backfill", "Re-run a pipeline for a date range.", O(dict(pipeline=S(), start_date=S(pattern="^20[0-9]{2}-[01][0-9]-[0-3][0-9]$"), end_date=S(pattern="^20[0-9]{2}-[01][0-9]-[0-3][0-9]$"), overwrite=B, parallelism=I(minimum=1, maximum=32)), ["pipeline", "start_date", "end_date"])),
        tool("set_data_quality_check", "Attach a data quality check to a table column.", O(dict(warehouse=S(enum=["analytics", "finance", "events"]), table=S(), column=S(), check=S(enum=["not_null", "unique", "range", "freshness", "accepted_values"]), min=N(), max=N(), accepted=A(S()), max_age_hours=I(minimum=1), on_fail=S(enum=["warn", "block"])), ["warehouse", "table", "check", "on_fail"]))])
DOM["ops"] = dict(system="You are the operations assistant for Kestrel Outfitters (timezone America/Chicago). You manage calendars, payments and shipping through these tools.",
 tools=[tool("create_event", "Create a calendar event.", O(dict(title=S(minLength=1), start=S(pattern="^20[0-9]{2}-[01][0-9]-[0-3][0-9]T[0-2][0-9]:[0-5][0-9]"), duration_min=I(minimum=5, maximum=1440), attendees=A(S(pattern="^[^@ ]+@[^@ ]+$")), recurrence=S(enum=["none", "daily", "weekly", "monthly"]), location=S()), ["title", "start", "duration_min"])),
        tool("send_payment", "Send a vendor payment.", O(dict(vendor_id=S(pattern="^V-[0-9]{4}$"), amount=N(exclusiveMinimum=0), currency=S(enum=["USD", "CAD", "EUR", "MXN"]), method=S(enum=["ach", "wire", "check"]), invoice_ids=A(S()), pay_on=S(pattern="^20[0-9]{2}-[01][0-9]-[0-3][0-9]$")), ["vendor_id", "amount", "currency", "method"])),
        tool("book_shipment", "Book a parcel or freight shipment.", O(dict(origin=O(dict(city=S(), country=S(pattern="^[A-Z]{2}$")), ["city", "country"]), destination=O(dict(city=S(), country=S(pattern="^[A-Z]{2}$")), ["city", "country"]),
             packages=A(O(dict(weight_kg=N(exclusiveMinimum=0), length_cm=N(exclusiveMinimum=0), width_cm=N(exclusiveMinimum=0), height_cm=N(exclusiveMinimum=0)), ["weight_kg"]), minItems=1), service=S(enum=["ground", "express", "overnight", "freight"]), insured_value_usd=N(minimum=0), signature_required=B), ["origin", "destination", "packages", "service"])),
        tool("update_inventory", "Adjust stock for a SKU at a warehouse.", O(dict(sku=S(pattern="^[A-Z]{3}-[0-9]{4}$"), warehouse=S(enum=["DAL-1", "MEM-2", "RNO-3"]), delta=I(), reason=S(enum=["received", "damaged", "cycle_count", "returned", "transfer"])), ["sku", "warehouse", "delta", "reason"]))])

FMT = 'To act, reply with exactly one tool call as a JSON object of the form {"tool": "<tool name>", "arguments": {...}}.'
def sysmsg(d): return DOM[d]["system"] + "\n\nTools:\n" + json.dumps(DOM[d]["tools"], indent=2) + "\n\n" + FMT
# (domain, id, user request, expected tool, {argument path: expected})  path "a.b" ; "list:" values compare as sets ; "~" prefix = substring (case-insensitive)
Q = [
 ("devops", "Checkout is melting down in prod us-east. Bump the checkout-api deployment in the payments namespace to 24 replicas.", "scale_deployment", {"cluster": "prod-us-east", "namespace": "payments", "deployment": "checkout-api", "replicas": 24}),
 ("devops", "Staging is idle over the holidays; take search-indexer in the search namespace down to zero.", "scale_deployment", {"cluster": "staging", "namespace": "search", "deployment": "search-indexer", "replicas": 0}),
 ("devops", "We rotated the DB credentials. Please do a rolling restart of the ledger-writer deployment (namespace finance) in prod-eu-west, at most 1 pod unavailable at a time, reason: pick up rotated DB credentials.", "rollout_restart", {"cluster": "prod-eu-west", "namespace": "finance", "deployment": "ledger-writer", "max_unavailable": 1, "reason": "~rotated"}),
 ("devops", "Restart the image-resizer deployment in namespace media on staging.", "rollout_restart", {"cluster": "staging", "namespace": "media", "deployment": "image-resizer"}),
 ("devops", "The worker container in thumbnailer (namespace media, prod-us-east) keeps getting OOM-killed. Give it requests of 500m CPU and 1Gi memory, limits of 2000m CPU and 4Gi.", "set_resources", {"cluster": "prod-us-east", "namespace": "media", "deployment": "thumbnailer", "container": "worker", "requests.cpu": "500m", "requests.memory": "1Gi", "limits.cpu": "2000m", "limits.memory": "4Gi"}),
 ("devops", "Cap the sidecar container of auth-gateway in the identity namespace on prod-eu-west at 250m CPU and 256Mi memory (limits only).", "set_resources", {"cluster": "prod-eu-west", "namespace": "identity", "deployment": "auth-gateway", "container": "sidecar", "limits.cpu": "250m", "limits.memory": "256Mi"}),
 ("devops", "Set up a critical alert called checkout-5xx that fires when the http 5xx rate goes above 0.02 for 5 minutes, paging #payments-oncall and pagerduty-payments.", "create_alert", {"name": "checkout-5xx", "expr_metric": "error_rate_5xx", "comparison": ">", "threshold": 0.02, "for_minutes": 5, "severity": "critical", "list:notify": ["#payments-oncall", "pagerduty-payments"]}),
 ("devops", "I want a warning if p99 latency is at or above 850 ms for 10 minutes straight. Name it api-p99-slow and send it to #sre. Tag it with team=platform.", "create_alert", {"name": "api-p99-slow", "expr_metric": "latency_p99_ms", "comparison": ">=", "threshold": 850, "for_minutes": 10, "severity": "warning", "list:notify": ["#sre"], "labels.team": "platform"}),
 ("devops", "Queue depth on the order queue should never sit below 0... actually no, alert when it exceeds 10000 for 15 minutes, info level, notify ops@halcyon.dev. Call the rule orders-queue-backlog.", "create_alert", {"name": "orders-queue-backlog", "expr_metric": "queue_backlog", "comparison": ">", "threshold": 10000, "for_minutes": 15, "severity": "info", "list:notify": ["ops@halcyon.dev"]}),
 ("devops", "Black Friday prep: scale recommendation-svc in namespace storefront on prod-eu-west to 60 replicas.", "scale_deployment", {"cluster": "prod-eu-west", "namespace": "storefront", "deployment": "recommendation-svc", "replicas": 60}),
 ("robotics", "Swing arm-b's base joint to -45 degrees at 30% speed.", "move_joint", {"robot_id": "arm-b", "joint": "base", "angle_deg": -45, "speed_pct": 30}),
 ("robotics", "Put arm-a's elbow at 92.5 degrees.", "move_joint", {"robot_id": "arm-a", "joint": "elbow", "angle_deg": 92.5}),
 ("robotics", "Move arm-a in a straight line to x 0.42, y -0.15, z 0.30 in the base frame, tool pointing straight down: roll 180, pitch 0, yaw 90.", "move_to_pose", {"robot_id": "arm-a", "frame": "base", "motion": "linear", "pose.x": 0.42, "pose.y": -0.15, "pose.z": 0.30, "pose.roll": 180, "pose.pitch": 0, "pose.yaw": 90}),
 ("robotics", "Joint-interpolated move for arm-b to the world-frame pose (1.1, 0.25, 0.8) with roll 0, pitch 90, yaw 0, at 50% speed.", "move_to_pose", {"robot_id": "arm-b", "frame": "world", "motion": "joint", "pose.x": 1.1, "pose.y": 0.25, "pose.z": 0.8, "pose.roll": 0, "pose.pitch": 90, "pose.yaw": 0, "speed_pct": 50}),
 ("robotics", "Close gripper B gently on the glass vial, 12 newtons max.", "set_gripper", {"gripper_id": "grip-b", "action": "close", "force_n": 12}),
 ("robotics", "Open grip-a to 60 mm.", "set_gripper", {"gripper_id": "grip-a", "action": "open", "width_mm": 60}),
 ("robotics", "Have arm-a trace the glue bead: (0.30, 0.10, 0.05) -> (0.30, 0.30, 0.05) -> (0.50, 0.30, 0.05) -> (0.50, 0.10, 0.05), 5 mm blend radius, top speed 0.1 m/s.", "run_path", {"robot_id": "arm-a", "waypoints": [[0.30, 0.10, 0.05], [0.30, 0.30, 0.05], [0.50, 0.30, 0.05], [0.50, 0.10, 0.05]], "blend_radius_mm": 5, "max_speed_mps": 0.1}),
 ("robotics", "Burn-in test: loop arm-b between (0.2, 0, 0.4) and (0.6, 0, 0.4) 250 times.", "run_path", {"robot_id": "arm-b", "waypoints": [[0.2, 0, 0.4], [0.6, 0, 0.4]], "loop_count": 250}),
 ("robotics", "Rotate wrist 3 on arm-b to 270 degrees, slowly, 10 percent.", "move_joint", {"robot_id": "arm-b", "joint": "wrist_3", "angle_deg": 270, "speed_pct": 10}),
 ("robotics", "Grip-a: close with 80 N on the steel bracket.", "set_gripper", {"gripper_id": "grip-a", "action": "close", "force_n": 80}),
 ("cadsim", "Mesh MDL-0042 with second-order tets at 3 mm globally, and refine face 17 to 0.5 mm and face 22 to 0.8 mm.", "generate_mesh", {"model_id": "MDL-0042", "element_type": "tet10", "global_size_mm": 3, "refinements": [[17, 0.5], [22, 0.8]]}),
 ("cadsim", "Hex mesh MDL-1203, linear hexes, 1.5 mm everywhere.", "generate_mesh", {"model_id": "MDL-1203", "element_type": "hex8", "global_size_mm": 1.5}),
 ("cadsim", "Static study on bracket MDL-0042 in Ti-6Al-4V: fix faces 3 and 4, push 1200 N in -z on face 9.", "run_structural", {"model_id": "MDL-0042", "analysis": "static", "material": "Ti-6Al-4V", "list:fixed_faces": [3, 4], "loads": [[9, "force", 1200, "-z"]]}),
 ("cadsim", "First 12 vibration modes of the PA12 drone arm MDL-0777, clamped at face 1.", "run_structural", {"model_id": "MDL-0777", "analysis": "modal", "material": "PA12", "list:fixed_faces": [1], "num_modes": 12}),
 ("cadsim", "Buckling check for strut MDL-3310 in 316L stainless: fixed at face 2, 0.8 MPa pressure normal to face 5.", "run_structural", {"model_id": "MDL-3310", "analysis": "buckling", "material": "SS316L", "list:fixed_faces": [2], "loads": [[5, "pressure", 0.8, "normal"]]}),
 ("cadsim", "Run the duct MDL-0510 in water at 2.5 m/s with k-omega SST for 3000 iterations and report pressure drop and max velocity.", "run_cfd", {"model_id": "MDL-0510", "fluid": "water", "inlet_velocity_mps": 2.5, "turbulence_model": "k-omega-sst", "iterations": 3000, "list:report": ["pressure_drop", "max_velocity"]}),
 ("cadsim", "Wind tunnel check for the fairing MDL-2048: air at 40 m/s, k-epsilon, I need drag and lift.", "run_cfd", {"model_id": "MDL-2048", "fluid": "air", "inlet_velocity_mps": 40, "turbulence_model": "k-epsilon", "list:report": ["drag", "lift"]}),
 ("cadsim", "Export MDL-0042 as a binary STL in millimetres with 0.01 mm chord tolerance for the printer.", "export_model", {"model_id": "MDL-0042", "format": "stl", "units": "mm", "binary": True, "tolerance_mm": 0.01}),
 ("cadsim", "Our machinist in Ohio wants MDL-1203 as STEP in inches.", "export_model", {"model_id": "MDL-1203", "format": "step", "units": "inch"}),
 ("cadsim", "Send MDL-0777 to the print farm as 3MF, mm.", "export_model", {"model_id": "MDL-0777", "format": "3mf", "units": "mm"}),
 ("lab", "Program the thermocycler: 95 C hold 3 min, then 35 cycles of... no wait, just do a single step program: 95 C for 3 minutes.", "set_thermal_program", {"instrument": "thermocycler", "steps": [[95, 3]]}),
 ("lab", "Incubator 2: ramp to 37 C at 0.5 C per minute and hold for 720 minutes.", "set_thermal_program", {"instrument": "incubator-2", "steps": [[37, 720]], "steps.0.ramp_c_per_min": 0.5}),
 ("lab", "Melting curve on the peltier stage: 20 C hold 5 min, then 90 C at 1 C/min with a 2 min hold, repeat the pair 3 times.", "set_thermal_program", {"instrument": "peltier-stage", "steps": [[20, 5], [90, 2]], "steps.1.ramp_c_per_min": 1, "cycles": 3}),
 ("lab", "Take a UV-vis scan on uvvis-1 from 220 to 700 nm in 1 nm steps, 100 ms integration, average 8 scans.", "acquire_spectrum", {"spectrometer": "uvvis-1", "start_nm": 220, "stop_nm": 700, "step_nm": 1, "integration_ms": 100, "averages": 8}),
 ("lab", "Emission spectrum on fluoro-1 exciting at 488, collect 500 to 650 nm, 0.5 nm step, 250 ms.", "acquire_spectrum", {"spectrometer": "fluoro-1", "excitation_nm": 488, "start_nm": 500, "stop_nm": 650, "step_nm": 0.5, "integration_ms": 250}),
 ("lab", "Read plate PL-20931 absorbance at 450 and 630 nm, wells A1 through A6, shake 10 s first.", "plate_read", {"plate_id": "PL-20931", "mode": "absorbance", "list:wavelengths_nm": [450, 630], "list:wells": ["A1", "A2", "A3", "A4", "A5", "A6"], "shake_s": 10}),
 ("lab", "Luminescence read of PL-00417, column 12 only (A12 to H12), at 25 C.", "plate_read", {"plate_id": "PL-00417", "mode": "luminescence", "list:wells": ["A12", "B12", "C12", "D12", "E12", "F12", "G12", "H12"], "temperature_c": 25}),
 ("lab", "Log sample S-004512: purified protein at 2.4 mg/mL, 150 uL, freeze at -80.", "register_sample", {"sample_id": "S-004512", "type": "protein", "concentration.value": 2.4, "concentration.unit": "mg/mL", "volume_ul": 150, "storage": "-80C"}),
 ("lab", "New entry S-118200: HeLa cell lysate, biohazard, keep at -20C.", "register_sample", {"sample_id": "S-118200", "type": "cell_lysate", "storage": "-20C", "list:hazards": ["biohazard"]}),
 ("lab", "Raman scan on raman-1, 800 to 1100 nm, 2 nm steps, 1 second integration, 4 averages.", "acquire_spectrum", {"spectrometer": "raman-1", "start_nm": 800, "stop_nm": 1100, "step_nm": 2, "integration_ms": 1000, "averages": 4}),
 ("data", "How many orders did we get per country last week? Use the analytics warehouse, table orders with columns country and created_at. Cap it at 500 rows.", "run_query", {"warehouse": "analytics", "~sql": ["orders", "country", "count", "group by"], "max_rows": 500}),
 ("data", "In the finance warehouse, pull the sum of amount from invoices where status = 'overdue'. Give it a 120 second timeout.", "run_query", {"warehouse": "finance", "~sql": ["sum(amount)", "invoices", "overdue"], "timeout_s": 120}),
 ("data", "Create a pipeline named stripe_charges that pulls from the postgres replica at postgres://replica.internal/stripe incrementally on updated_at into analytics table raw.stripe_charges every hour (cron 0 * * * *).", "create_pipeline", {"name": "stripe_charges", "source.kind": "postgres", "source.location": "postgres://replica.internal/stripe", "destination.warehouse": "analytics", "destination.table": "raw.stripe_charges", "schedule": "0 * * * *", "mode": "incremental", "cursor_column": "updated_at"}),
 ("data", "Set up a nightly full reload pipeline clickstream_daily from s3://meridian-logs/clickstream/ to the events warehouse, table clickstream, cron 30 2 * * *.", "create_pipeline", {"name": "clickstream_daily", "source.kind": "s3", "source.location": "s3://meridian-logs/clickstream/", "destination.warehouse": "events", "destination.table": "clickstream", "schedule": "30 2 * * *", "mode": "full"}),
 ("data", "Backfill stripe_charges from 2026-11-01 to 2026-11-30, overwrite existing partitions, 8 in parallel.", "backfill", {"pipeline": "stripe_charges", "start_date": "2026-11-01", "end_date": "2026-11-30", "overwrite": True, "parallelism": 8}),
 ("data", "Re-run clickstream_daily for December 1st through December 7th 2026 but don't overwrite anything.", "backfill", {"pipeline": "clickstream_daily", "start_date": "2026-12-01", "end_date": "2026-12-07", "overwrite": False}),
 ("data", "Block loads if customer_id in analytics table dim_customers is ever null.", "set_data_quality_check", {"warehouse": "analytics", "table": "dim_customers", "column": "customer_id", "check": "not_null", "on_fail": "block"}),
 ("data", "Warn me if finance.fx_rates rate column leaves the 0.0001 to 10000 range.", "set_data_quality_check", {"warehouse": "finance", "table": "fx_rates", "column": "rate", "check": "range", "min": 0.0001, "max": 10000, "on_fail": "warn"}),
 ("data", "The events table page_views must be fresher than 3 hours or the load should be blocked.", "set_data_quality_check", {"warehouse": "events", "table": "page_views", "check": "freshness", "max_age_hours": 3, "on_fail": "block"}),
 ("data", "status in analytics.orders may only be pending, paid, shipped or refunded; just warn otherwise.", "set_data_quality_check", {"warehouse": "analytics", "table": "orders", "column": "status", "check": "accepted_values", "list:accepted": ["pending", "paid", "shipped", "refunded"], "on_fail": "warn"}),
 ("ops", "Put a 45-minute 'Q1 inventory planning' meeting on the calendar for 2027-01-14 at 3pm with dana@kestrel.co and luis@kestrel.co in the Ozark room.", "create_event", {"title": "~inventory planning", "~start": ["2027-01-14T15:00"], "duration_min": 45, "list:attendees": ["dana@kestrel.co", "luis@kestrel.co"], "location": "~ozark"}),
 ("ops", "Weekly warehouse standup every Monday starting 2027-01-04 at 8:30am, 15 minutes.", "create_event", {"title": "~standup", "~start": ["2027-01-04T08:30"], "duration_min": 15, "recurrence": "weekly"}),
 ("ops", "Pay vendor V-0193 $4,812.50 by ACH for invoices INV-7781 and INV-7790.", "send_payment", {"vendor_id": "V-0193", "amount": 4812.5, "currency": "USD", "method": "ach", "list:invoice_ids": ["INV-7781", "INV-7790"]}),
 ("ops", "Wire 120000 MXN to V-2207 on 2027-02-01.", "send_payment", {"vendor_id": "V-2207", "amount": 120000, "currency": "MXN", "method": "wire", "pay_on": "2027-02-01"}),
 ("ops", "Ship two boxes from Dallas, US to Toronto, CA by express: one 12 kg and one 7.5 kg. Insure for $900 and require a signature.", "book_shipment", {"origin.city": "~dallas", "origin.country": "US", "destination.city": "~toronto", "destination.country": "CA", "service": "express", "insured_value_usd": 900, "signature_required": True, "list:packages.weight_kg": [12, 7.5]}),
 ("ops", "Freight a single 340 kg pallet (120 x 100 x 150 cm) from Memphis US to Monterrey MX.", "book_shipment", {"origin.city": "~memphis", "origin.country": "US", "destination.city": "~monterrey", "destination.country": "MX", "service": "freight", "packages.0.weight_kg": 340, "packages.0.length_cm": 120, "packages.0.width_cm": 100, "packages.0.height_cm": 150}),
 ("ops", "We received 240 units of TNT-0042 at Reno.", "update_inventory", {"sku": "TNT-0042", "warehouse": "RNO-3", "delta": 240, "reason": "received"}),
 ("ops", "Write off 6 damaged BAG-1180 at the Dallas warehouse.", "update_inventory", {"sku": "BAG-1180", "warehouse": "DAL-1", "delta": -6, "reason": "damaged"}),
 ("ops", "Cycle count at Memphis found 3 extra STV-0007; adjust it.", "update_inventory", {"sku": "STV-0007", "warehouse": "MEM-2", "delta": 3, "reason": "cycle_count"}),
 ("ops", "Overnight a 0.8 kg envelope from Reno, US to Austin, US.", "book_shipment", {"origin.city": "~reno", "origin.country": "US", "destination.city": "~austin", "destination.country": "US", "service": "overnight", "packages.0.weight_kg": 0.8}),
]
assert len(Q) == 60
from collections import Counter
CNT = Counter(); TASKS = []
for d, u, t, exp in Q:
    CNT[d] += 1; TASKS.append(dict(id=f"t_{d}_{CNT[d]:02d}", domain=d, expected_tool=t, expect=exp, messages=[{"role": "system", "content": sysmsg(d)}, {"role": "user", "content": u}]))

# ---------- minimal JSON-Schema (draft-7 subset) validator ----------
def validate(v, s, path="$"):
    errs = []; t = s.get("type")
    tm = dict(object=dict, array=list, string=str, boolean=bool)
    if t == "integer": ok = isinstance(v, int) and not isinstance(v, bool) or (isinstance(v, float) and v.is_integer())
    elif t == "number": ok = isinstance(v, (int, float)) and not isinstance(v, bool)
    elif t: ok = isinstance(v, tm[t])
    else: ok = True
    if not ok: return [f"{path}: expected {t}"]
    if "enum" in s and v not in s["enum"]: errs.append(f"{path}: {v!r} not in enum")
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        if "minimum" in s and v < s["minimum"]: errs.append(f"{path}: < minimum")
        if "maximum" in s and v > s["maximum"]: errs.append(f"{path}: > maximum")
        if "exclusiveMinimum" in s and v <= s["exclusiveMinimum"]: errs.append(f"{path}: <= exclusiveMinimum")
    if isinstance(v, str):
        if "pattern" in s and not re.search(s["pattern"], v): errs.append(f"{path}: pattern {s['pattern']}")
        if "minLength" in s and len(v) < s["minLength"]: errs.append(f"{path}: too short")
        if "maxLength" in s and len(v) > s["maxLength"]: errs.append(f"{path}: too long")
    if isinstance(v, list):
        if "minItems" in s and len(v) < s["minItems"]: errs.append(f"{path}: minItems")
        if "items" in s:
            for i, x in enumerate(v): errs += validate(x, s["items"], f"{path}[{i}]")
    if isinstance(v, dict):
        for r in s.get("required", []):
            if r not in v: errs.append(f"{path}: missing {r}")
        pr = s.get("properties", {})
        for k, x in v.items():
            if k in pr: errs += validate(x, pr[k], f"{path}.{k}")
            elif s.get("additionalProperties") is False: errs.append(f"{path}: unexpected {k}")
            elif isinstance(s.get("additionalProperties"), dict): errs += validate(x, s["additionalProperties"], f"{path}.{k}")
    return errs

def get(o, path):
    for p in path.split("."):
        if isinstance(o, list) and p.isdigit(): o = o[int(p)] if int(p) < len(o) else None
        elif isinstance(o, dict): o = o.get(p)
        else: return None
    return o
def eqv(a, b):
    if isinstance(b, bool) or isinstance(a, bool): return a is b
    if isinstance(b, (int, float)) and isinstance(a, (int, float)): return abs(a - b) <= 1e-9 * max(1, abs(b))
    if isinstance(b, str) and isinstance(a, str): return a.strip().lower() == b.strip().lower()
    return a == b
def semantic(args, exp):
    bad = []
    for k, want in exp.items():
        if k.startswith("list:"):
            path = k[5:]
            if "." in path and path.split(".")[0] == "packages":
                got = [get(p, path.split(".", 1)[1]) for p in (args.get("packages") or [])]
            else: got = get(args, path)
            ok = isinstance(got, list) and len(got) == len(want) and sorted(map(str, [g.lower() if isinstance(g, str) else (float(g) if isinstance(g, (int, float)) and not isinstance(g, bool) else g) for g in got])) == sorted(map(str, [w.lower() if isinstance(w, str) else float(w) for w in want]))
        elif k.startswith("~"):
            got = get(args, k[1:]); ws = want if isinstance(want, list) else [want]
            ok = isinstance(got, str) and all(w.lower() in re.sub(r"\s+", " ", got.lower()) for w in ws)
        elif k in ("waypoints",):
            got = args.get("waypoints"); ok = isinstance(got, list) and len(got) == len(want) and all(isinstance(g, dict) and all(eqv(g.get(a), w[i]) for i, a in enumerate("xyz")) for g, w in zip(got, want))
        elif k == "refinements":
            got = args.get("refinements"); ok = isinstance(got, list) and sorted((g.get("face_id"), g.get("size_mm")) for g in got if isinstance(g, dict)) == sorted(tuple(w) for w in want) and len(got) == len(want)
        elif k == "loads":
            got = args.get("loads"); ok = isinstance(got, list) and len(got) == len(want) and all(isinstance(g, dict) and eqv(g.get("face_id"), w[0]) and eqv(g.get("kind"), w[1]) and eqv(g.get("magnitude"), w[2]) and eqv(g.get("direction"), w[3]) for g, w in zip(got, want))
        elif k == "steps":
            got = args.get("steps"); ok = isinstance(got, list) and len(got) == len(want) and all(isinstance(g, dict) and eqv(g.get("target_c"), w[0]) and eqv(g.get("hold_min"), w[1]) for g, w in zip(got, want))
        else:
            got = get(args, k)
            ok = (isinstance(got, str) and want[1:].lower() in got.lower()) if isinstance(want, str) and want.startswith("~") else eqv(got, want)
        if not ok: bad.append((k, got if not isinstance(got, (dict, list)) else json.dumps(got)[:80], want))
    return bad

THINK = "<|content_thinking|>"; TEXT = "<|content_text|>"
SPECIAL = re.compile(r"<\|[a-z_]+\|>")
def final_text(raw):
    k = raw.rfind(TEXT); fin = raw[k + len(TEXT):] if k >= 0 else ""
    return SPECIAL.sub("", fin), k >= 0
def score(task, rec):
    raw = rec.get("raw", ""); fin, has = final_text(raw); s = fin.strip()
    out = dict(no_thinking=THINK not in raw and has, finish=rec.get("finish"), ctoks=rec.get("ctoks"))
    try: obj = json.loads(s); out["parses_raw"] = True
    except Exception: obj = None; out["parses_raw"] = False
    lenient = obj
    if lenient is None:
        m = re.search(r"\{.*\}", s, re.S)
        if m:
            try: lenient = json.loads(m.group(0))
            except Exception: lenient = None
    def judge(o):
        if not isinstance(o, dict): return False, False, False, ["not an object"]
        name_ok = o.get("tool") == task["expected_tool"]; args = o.get("arguments")
        sch = next(t["parameters"] for t in DOM[task["domain"]]["tools"] if t["name"] == task["expected_tool"])
        errs = validate(args, sch) if isinstance(args, dict) else ["arguments not an object"]
        sem = semantic(args, task["expect"]) if isinstance(args, dict) else [("arguments", None, None)]
        return name_ok, not errs, not sem, errs[:3] + [str(x) for x in sem[:3]]
    n, sv, se, why = judge(obj) if obj is not None else (False, False, False, ["raw reply is not bare JSON"])
    out.update(tool_ok=n, schema_ok=sv, semantic_ok=se, why=why)
    out["strict_pass"] = bool(out["no_thinking"] and out["parses_raw"] and n and sv and se)
    ln, lsv, lse, _ = judge(lenient) if lenient is not None else (False, False, False, [])
    out["lenient_pass"] = bool(ln and lsv and lse)   # any JSON object found in the final answer channel, thinking allowed (transparency metric)
    return out
