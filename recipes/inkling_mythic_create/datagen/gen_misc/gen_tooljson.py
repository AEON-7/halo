#!/usr/bin/env python3
# Clean tool-call JSON with JSON-Schema validation (verified on box via jsonschema).
import json,re,os
from concurrent.futures import ThreadPoolExecutor, as_completed
import or_client
from jsonschema import Draft202012Validator
CAP=float(os.environ.get("CAP_USD","0.7"))
MODEL=os.environ.get("OR_MODEL","qwen/qwen3-coder")
# (tool_name, description, json-schema for arguments, [user requests], [expected-must-haves hints])
TOOLS=[
("search_flights","Search available flights.",
 {"type":"object","additionalProperties":False,"required":["origin","destination","date"],
  "properties":{"origin":{"type":"string","pattern":"^[A-Z]{3}$"},"destination":{"type":"string","pattern":"^[A-Z]{3}$"},
   "date":{"type":"string","pattern":"^\\d{4}-\\d{2}-\\d{2}$"},"passengers":{"type":"integer","minimum":1,"maximum":9},
   "cabin":{"type":"string","enum":["economy","premium","business","first"]}}},
 ["Find me a business-class flight from JFK to LAX on 2026-12-20 for 2 people.",
  "I need one economy seat from SFO to SEA on 2026-11-03."]),
("create_calendar_event","Create a calendar event.",
 {"type":"object","additionalProperties":False,"required":["title","start","end"],
  "properties":{"title":{"type":"string","minLength":1},"start":{"type":"string","format":"date-time"},
   "end":{"type":"string","format":"date-time"},"attendees":{"type":"array","items":{"type":"string","format":"email"}},
   "reminder_minutes":{"type":"integer","minimum":0}}},
 ["Schedule 'Design review' on 2026-12-10 from 14:00 to 15:00 UTC with alice@x.com and bob@x.com, remind 15 min before.",
  "Book a 30-minute '1:1 with Sam' starting 2026-12-05T09:00:00Z."]),
("query_database","Run a parameterized read query.",
 {"type":"object","additionalProperties":False,"required":["table","columns"],
  "properties":{"table":{"type":"string","enum":["orders","customers","products"]},
   "columns":{"type":"array","minItems":1,"items":{"type":"string"}},
   "where":{"type":"object","additionalProperties":{"type":["string","number","boolean"]}},
   "limit":{"type":"integer","minimum":1,"maximum":1000}}},
 ["Get the id and total for orders where status is 'shipped', limit 50.",
  "List name and email from customers where country is 'US'."]),
("send_email","Queue an email for sending.",
 {"type":"object","additionalProperties":False,"required":["to","subject","body"],
  "properties":{"to":{"type":"array","minItems":1,"items":{"type":"string","format":"email"}},
   "cc":{"type":"array","items":{"type":"string","format":"email"}},"subject":{"type":"string","minLength":1},
   "body":{"type":"string"},"priority":{"type":"string","enum":["low","normal","high"]}}},
 ["Email carol@acme.io with subject 'Invoice 42' and body 'Attached is your invoice.', high priority.",
  "Send a normal note to team@acme.io cc lead@acme.io, subject 'Standup', body 'Moved to 10am.'"]),
("scale_deployment","Scale a Kubernetes deployment.",
 {"type":"object","additionalProperties":False,"required":["namespace","name","replicas"],
  "properties":{"namespace":{"type":"string"},"name":{"type":"string"},
   "replicas":{"type":"integer","minimum":0,"maximum":100}}},
 ["Scale the 'api' deployment in namespace 'prod' to 5 replicas.",
  "Take the 'worker' deployment in 'staging' down to 0."]),
("http_request","Make an outbound HTTP request.",
 {"type":"object","additionalProperties":False,"required":["method","url"],
  "properties":{"method":{"type":"string","enum":["GET","POST","PUT","DELETE","PATCH"]},
   "url":{"type":"string","format":"uri"},"headers":{"type":"object","additionalProperties":{"type":"string"}},
   "json_body":{"type":"object"},"timeout_s":{"type":"number","minimum":0,"maximum":120}}},
 ["POST to https://api.acme.io/v1/users with JSON body {\"name\":\"Lee\"} and a 10s timeout.",
  "GET https://api.acme.io/health with an Authorization: Bearer abc header."]),
("vector_search","Semantic search over a collection.",
 {"type":"object","additionalProperties":False,"required":["collection","query","top_k"],
  "properties":{"collection":{"type":"string"},"query":{"type":"string","minLength":1},
   "top_k":{"type":"integer","minimum":1,"maximum":50},"filter":{"type":"object"}}},
 ["Search the 'docs' collection for 'how to rotate API keys', return the top 5.",
  "Find the 3 closest items in 'faq' to 'refund policy'."]),
("create_payment","Create a payment intent.",
 {"type":"object","additionalProperties":False,"required":["amount_cents","currency","customer_id"],
  "properties":{"amount_cents":{"type":"integer","minimum":1},"currency":{"type":"string","enum":["usd","eur","gbp"]},
   "customer_id":{"type":"string","pattern":"^cus_[A-Za-z0-9]+$"},"capture":{"type":"boolean"}}},
 ["Charge customer cus_8832 $49.99 USD and capture immediately.",
  "Authorize (do not capture) 2000 cents EUR for cus_ABC12."]),
("set_thermostat","Set a smart thermostat.",
 {"type":"object","additionalProperties":False,"required":["device_id","target_c"],
  "properties":{"device_id":{"type":"string"},"target_c":{"type":"number","minimum":5,"maximum":35},
   "mode":{"type":"string","enum":["heat","cool","auto","off"]}}},
 ["Set thermostat 'living-room' to 21 degrees C in heat mode.",
  "Turn the 'bedroom' thermostat off."]),
("file_search","Search files in a repository.",
 {"type":"object","additionalProperties":False,"required":["pattern"],
  "properties":{"pattern":{"type":"string","minLength":1},"path":{"type":"string"},
   "case_sensitive":{"type":"boolean"},"max_results":{"type":"integer","minimum":1,"maximum":500}}},
 ["Find case-insensitive matches for 'TODO' under the src/ directory, max 100 results.",
  "Search for the regex 'def .*handler' across the repo."]),
("translate_text","Translate text between languages.",
 {"type":"object","additionalProperties":False,"required":["text","target_lang"],
  "properties":{"text":{"type":"string","minLength":1},"source_lang":{"type":"string","pattern":"^[a-z]{2}$"},
   "target_lang":{"type":"string","pattern":"^[a-z]{2}$"},"formality":{"type":"string","enum":["default","more","less"]}}},
 ["Translate 'Good morning, team' into German, more formal.",
  "Translate the French text 'Bonjour' to English."]),
("create_ticket","Open a support ticket.",
 {"type":"object","additionalProperties":False,"required":["title","severity","component"],
  "properties":{"title":{"type":"string","minLength":1},"severity":{"type":"string","enum":["sev1","sev2","sev3","sev4"]},
   "component":{"type":"string"},"assignee":{"type":"string","format":"email"},"labels":{"type":"array","items":{"type":"string"}}}},
 ["Open a sev2 ticket titled 'Login latency spike' for the 'auth' component, label it 'latency'.",
  "File a sev4 'Typo in docs' ticket for component 'website', assign to docs@acme.io."]),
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
with open("tooljson_candidates.jsonl","w") as out, ThreadPoolExecutor(max_workers=4) as ex:
    for f in as_completed([ex.submit(work,(tn,desc,schema,req)) for tn,desc,schema,req in TASKLIST]):
        d=f.result()
        if d is None: continue
        if d.get("ok"):
            key=d["row"]["messages"][1]["content"]
            if key in seen: continue
            seen.add(key); out.write(json.dumps(d["row"])+"\n"); out.flush(); np+=1
        else: nf+=1
        if (np+nf)%20==0: print(f"tooljson pass={np} fail={nf} ledger=$%.3f"%or_client.ledger_total(),flush=True)
print(f"TOOLJSON DONE pass={np} fail={nf} ledger=$%.4f"%or_client.ledger_total())
