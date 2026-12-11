import or_client, json, urllib.request, os
# fetch mimo pricing from models API
try:
    req=urllib.request.Request("https://openrouter.ai/api/v1/models",headers={"Authorization":"Bearer "+os.environ["OPENROUTER_API_KEY"]})
    import json as J
    ms=J.load(urllib.request.urlopen(req,timeout=60))["data"]
    for m in ms:
        if m.get("id")=="xiaomi/mimo-v2.6-flash":
            p=m.get("pricing",{}); print("mimo pricing:",p)
except Exception as e:
    print("pricing fetch err",str(e)[:120])
txt,u=or_client.chat([{"role":"user","content":"Reply with exactly: PONG"}],max_tokens=20,temperature=0)
print("RESP:",repr(txt[:120]))
print("USAGE:",u)
print("SPEND:",or_client.spend())
