#!/usr/bin/env python3
# Clean tool-call JSON with JSON-Schema validation (verified on box via jsonschema).
import json,re,os
from concurrent.futures import ThreadPoolExecutor, as_completed
import or_client
from jsonschema import Draft202012Validator
CAP=float(os.environ.get("CAP_USD","0.7"))
MODEL=os.environ.get("OR_MODEL","qwen/qwen3-coder")
# (tool_name, description, json-schema for arguments, [user requests], [expected-must-haves hints])
# second batch: new tools
TOOLS=[
("geocode_address","Convert an address to coordinates.",
 {"type":"object","additionalProperties":False,"required":["address"],
  "properties":{"address":{"type":"string","minLength":3},"country":{"type":"string","pattern":"^[A-Z]{2}$"},"limit":{"type":"integer","minimum":1,"maximum":10}}},
 ["Geocode '1600 Pennsylvania Ave NW, Washington' in the US, top 1 result.","Find coordinates for 'Eiffel Tower, Paris'."]),
("create_subscription","Create a recurring subscription.",
 {"type":"object","additionalProperties":False,"required":["customer_id","plan","interval"],
  "properties":{"customer_id":{"type":"string","pattern":"^cus_[A-Za-z0-9]+$"},"plan":{"type":"string","enum":["basic","pro","enterprise"]},"interval":{"type":"string","enum":["month","year"]},"trial_days":{"type":"integer","minimum":0,"maximum":90}}},
 ["Put cus_991 on the pro plan billed yearly with a 14-day trial.","Subscribe cus_AB2 to the basic monthly plan."]),
("run_sql_migration","Apply a named database migration.",
 {"type":"object","additionalProperties":False,"required":["name","direction"],
  "properties":{"name":{"type":"string","pattern":"^[0-9]{14}_[a-z0-9_]+$"},"direction":{"type":"string","enum":["up","down"]},"dry_run":{"type":"boolean"}}},
 ["Dry-run the up migration 20260101090000_add_users_index.","Roll back migration 20251201120000_create_orders."]),
("resize_image","Resize an image asset.",
 {"type":"object","additionalProperties":False,"required":["asset_id","width","height"],
  "properties":{"asset_id":{"type":"string"},"width":{"type":"integer","minimum":1,"maximum":8192},"height":{"type":"integer","minimum":1,"maximum":8192},"fit":{"type":"string","enum":["cover","contain","fill"]},"format":{"type":"string","enum":["png","jpeg","webp"]}}},
 ["Resize asset img_42 to 800x600 as webp, fit cover.","Make asset logo_1 256x256 PNG."]),
("schedule_report","Schedule a recurring report.",
 {"type":"object","additionalProperties":False,"required":["report","cron","recipients"],
  "properties":{"report":{"type":"string","enum":["sales","usage","errors"]},"cron":{"type":"string","pattern":"^([*0-9/,-]+\s+){4}[*0-9/,-]+$"},"recipients":{"type":"array","minItems":1,"items":{"type":"string","format":"email"}},"format":{"type":"string","enum":["pdf","csv"]}}},
 ["Email the sales report as CSV every weekday at 8am (cron 0 8 * * 1-5) to ops@acme.io.","Schedule the errors report daily at midnight (0 0 * * *) to oncall@acme.io as pdf."]),
("provision_vm","Provision a cloud VM.",
 {"type":"object","additionalProperties":False,"required":["region","size","image"],
  "properties":{"region":{"type":"string","pattern":"^[a-z]{2}-[a-z]+-[0-9]$"},"size":{"type":"string","enum":["small","medium","large","xlarge"]},"image":{"type":"string"},"tags":{"type":"object","additionalProperties":{"type":"string"}},"count":{"type":"integer","minimum":1,"maximum":20}}},
 ["Provision 3 medium VMs in us-east-1 from image ubuntu-24.04 tagged env=staging.","Spin up one large VM in eu-west-2 using image debian-12."]),
]
SYS=("You emit a SINGLE tool call as strict JSON. Given a tool's JSON Schema for its arguments and a user request, "
     "produce ONLY the call. Reply EXACTLY:\n<WHY>\none sentence: why this tool and these arguments\n</WHY>\n<CALL>\n"
     '{"name":"<tool>","arguments":{...}}\n</CALL>\nThe arguments object MUST validate against the schema: honor '
     "required fields, enums, patterns, formats (RFC3339 date-time, email, uri), and type/min/max. No comments, no "
     "trailing commas, no markdown inside <CALL>, no extra properties.")
def grab(tag,s):
    m=re.search(r"<"+tag+r">\s*(.*?)\s*</"+tag+r">",s,re.S); return m.group(1).strip() if m else ""
def strip_fence(c):
    c=re.sub(r"^```[a-zA-Z]*\n","",c.strip()); c=re.sub(r"\n```$","",c); return c
def validate(schema,args):
    Draft202012Validator(schema).validate(args)
def work(item):
    tn,desc,schema,req=item
    if or_client.ledger_total()>=or_client.GLOBAL_CAP: return None
    toolspec={"name":tn,"description":desc,"parameters":schema}
    um=("Available tool (JSON Schema):\n"+json.dumps(toolspec,indent=2)+"\n\nUser request: "+req+
        "\n\nRespond with exactly one valid tool call.")
    try: resp,_=or_client.chat([{"role":"system","content":SYS},{"role":"user","content":um}],model=MODEL,max_tokens=600,temperature=0.2)
    except Exception as e: return {"ok":False,"err":str(e)[:60]}
    why=grab("WHY",resp); call=strip_fence(grab("CALL",resp))
    def parse_ok(c):
        try:
            o=json.loads(c)
            if o.get("name")!=tn: return None
            validate(schema,o.get("arguments",{})); return o
        except Exception: return None
    o=parse_ok(call)
    if o is None:
        # one repair attempt
        rep=("Your JSON call failed validation against the schema. Return a corrected <CALL> that strictly validates. "
             "Schema:\n"+json.dumps(schema)+"\nYour attempt:\n"+call)
        try: resp2,_=or_client.chat([{"role":"system","content":SYS},{"role":"user","content":um},
            {"role":"assistant","content":resp},{"role":"user","content":rep}],model=MODEL,max_tokens=600,temperature=0.1)
        except Exception: return {"ok":False}
        call=strip_fence(grab("CALL",resp2)); why=why or grab("WHY",resp2); o=parse_ok(call)
        if o is None: return {"ok":False}
    assistant=((why+"\n\n") if why else "")+"```json\n"+json.dumps(o,indent=2)+"\n```"
    user=("You can call this tool:\n```json\n"+json.dumps(toolspec,indent=2)+"\n```\n\n"+req+
          "\nReturn exactly one tool call as JSON that conforms to the schema.")
    return {"ok":True,"row":{"messages":[{"role":"user","content":user},{"role":"assistant","content":assistant}],
        "source":"synthetic (tool-call JSON, schema-validated)","generator":MODEL+"@openrouter",
        "verified_by":"jsonschema Draft2020-12 validate(box)","domain":"code","subdomain":"tool_call","tool":tn}}
TASKLIST=[]
for tn,desc,schema,reqs in TOOLS:
    for req in reqs: TASKLIST.append((tn,desc,schema,req))
TASKLIST=TASKLIST*2  # two temperatures worth of variety via repeat; dedup by content later
np=nf=0; seen=set()
with open("tooljson2_candidates.jsonl","w") as out, ThreadPoolExecutor(max_workers=4) as ex:
    for f in as_completed([ex.submit(work,(tn,desc,schema,req)) for tn,desc,schema,req in TASKLIST]):
        d=f.result()
        if d is None: continue
        if d.get("ok"):
            key=d["row"]["messages"][1]["content"]
            if key in seen: continue
            seen.add(key); out.write(json.dumps(d["row"])+"\n"); out.flush(); np+=1
        else: nf+=1
        if (np+nf)%20==0: print(f"tooljson2 pass={np} fail={nf} ledger=$%.3f"%or_client.ledger_total(),flush=True)
print(f"TOOLJSON2 DONE pass={np} fail={nf} ledger=$%.4f"%or_client.ledger_total())
