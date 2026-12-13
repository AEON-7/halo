import json, tasks_p3 as t, tasks_p2 as t2
print(len(t.TASKS), len(t2.T))
golds = {
0: {"tool":"scale_deployment","arguments":{"cluster":"prod-us-east","namespace":"payments","deployment":"checkout-api","replicas":24}},
16: {"tool":"run_path","arguments":{"robot_id":"arm-a","waypoints":[{"x":0.3,"y":0.1,"z":0.05},{"x":0.3,"y":0.3,"z":0.05},{"x":0.5,"y":0.3,"z":0.05},{"x":0.5,"y":0.1,"z":0.05}],"blend_radius_mm":5,"max_speed_mps":0.1}},
22: {"tool":"run_structural","arguments":{"model_id":"MDL-0042","analysis":"static","material":"Ti-6Al-4V","fixed_faces":[4,3],"loads":[{"face_id":9,"kind":"force","magnitude":1200,"direction":"-z"}]}},
32: {"tool":"set_thermal_program","arguments":{"instrument":"peltier-stage","steps":[{"target_c":20,"hold_min":5},{"target_c":90,"ramp_c_per_min":1,"hold_min":2}],"cycles":3}},
40: {"tool":"run_query","arguments":{"warehouse":"analytics","sql":"SELECT country, COUNT(*) FROM orders WHERE created_at >= now() - interval '7 days' GROUP BY country","max_rows":500}},
54: {"tool":"book_shipment","arguments":{"origin":{"city":"Dallas","country":"US"},"destination":{"city":"Toronto","country":"CA"},"packages":[{"weight_kg":12},{"weight_kg":7.5}],"service":"express","insured_value_usd":900,"signature_required":True}},
50: {"tool":"create_event","arguments":{"title":"Q1 inventory planning","start":"2027-01-14T15:00:00-06:00","duration_min":45,"attendees":["dana@kestrel.co","luis@kestrel.co"],"location":"Ozark room"}},
}
for i,g in golds.items():
    r = t.score(t.TASKS[i], {"raw":"<|message_model|><|content_text|>"+json.dumps(g)+"<|end_message|>"}); print(i, t.TASKS[i]["id"], r["strict_pass"], r["why"])
F = chr(96)*3
r = t.score(t.TASKS[0], {"raw":"<|content_thinking|>hm<|content_text|>"+F+"json\n"+json.dumps(golds[0])+"\n"+F}); print("fenced+think", r["strict_pass"], r["lenient_pass"])
print(t.TASKS[0]["messages"][0]["content"][-200:])
