#!/usr/bin/env python3
import json,re,os,subprocess,tempfile
from concurrent.futures import ThreadPoolExecutor, as_completed
import or_client
CAP_USD=float(os.environ.get("CAP_USD","0.8"))
MM="/workspace/halo/mm/bin/micromamba"; ENV="/workspace/halo/mm/envs/spice"
CIRCUITS=[
"a resistive voltage divider (12V source, two resistors) with a .op DC operating-point analysis printing the midpoint node voltage",
"an RC low-pass filter with a .ac decade analysis from 1Hz to 1MHz printing the magnitude at the output node",
"a series RLC circuit with a .ac analysis showing the resonant peak",
"an RC charging transient with a .tran analysis printing the capacitor voltage over time",
"a half-wave rectifier using a diode (default model) with a .tran analysis of the load voltage",
"a full-wave bridge rectifier with four diodes and a .tran analysis of the smoothed output",
"a first-order RC high-pass filter with a .ac analysis",
"a two-stage RC ladder low-pass with a .ac analysis",
"a current divider with two parallel resistors and a .op analysis printing branch currents",
"a Zener-style voltage clamp using a diode and a .dc sweep of the input",
"an ideal op-amp inverting amplifier modeled with a VCVS (E source) and a .ac gain analysis",
"an ideal op-amp non-inverting amplifier using a VCVS with a .op analysis",
"an LC tank driven by an AC source with a .ac analysis near resonance",
"a Wheatstone bridge with a .op analysis printing the bridge voltage",
"a transient analysis of an RL circuit current step response",
"a capacitor charge/discharge via a PULSE source with .tran",
"a low-pass filter with a specified -3dB cutoff, verified by .ac magnitude",
"a resistive attenuator (pi-pad) with a .op analysis",
"a diode clipper (two diodes) with a .tran of a sine input",
"a thermistor-less temperature-independent divider with .dc sweep",
]*5
SYS=("You are an analog circuit engineer. For the CIRCUIT, produce a COMPLETE, SELF-CONTAINED ngspice netlist that "
"runs in batch mode: a title line, all elements, the analysis card, a .control block that does `run` then prints "
"or writes the key result, and `.end`. Use only built-in elements/models (R,L,C,V,I,D default, E/G/H/F sources). "
"Reply in EXACTLY this template:\n<NETLIST>\nthe full netlist\n</NETLIST>\n<ANSWER>\nmarkdown: ## Circuit, "
"## Netlist (fenced), ## How it works, ## Expected result (approximate numbers), ## Notes\n</ANSWER>")
def grab(tag,s):
    m=re.search(r"<"+tag+r">\s*(.*?)\s*</"+tag+r">",s,re.S); return m.group(1).strip() if m else ""
def run_ng(net):
    with tempfile.TemporaryDirectory() as d:
        fp=os.path.join(d,"c.cir"); open(fp,"w").write(net+"\n")
        try:
            p=subprocess.run([MM,"run","-p",ENV,"ngspice","-b",fp],capture_output=True,text=True,timeout=30)
        except Exception as e: return False,str(e)[:80]
        out=(p.stdout+"\n"+p.stderr)
        low=out.lower()
        if re.search(r"\berror\b|fatal|aborted|singular matrix|no such",low): return False,"err"
        if not re.search(r"-?\d+\.\d+e?[+-]?\d*",out): return False,"nonum"
        return True,"ok"
def work(i_c):
    i,c=i_c
    if or_client.spend()["usd"]>=CAP_USD: return None
    try: resp,_=or_client.chat([{"role":"system","content":SYS},{"role":"user","content":"CIRCUIT: "+c}],max_tokens=1200,temperature=0.3)
    except Exception: return {"ok":False}
    net=grab("NETLIST",resp); ans=grab("ANSWER",resp)
    net=re.sub(r"^```[a-zA-Z]*\n","",net.strip()); net=re.sub(r"\n```$","",net)
    if not net or ".end" not in net.lower() or len(ans)<150: return {"ok":False}
    ok,msg=run_ng(net)
    if not ok: return {"ok":False,"msg":msg}
    user=("Design and explain an ngspice netlist for "+c+". Give the full runnable netlist, explain how it works, and "
          "state the expected result.")
    return {"ok":True,"row":{"id":f"spice-{i}","messages":[{"role":"user","content":user},{"role":"assistant","content":ans}],
        "source":"synthetic (SPICE / ngspice)","generator":__import__("os").environ.get("OR_MODEL","xiaomi/mimo-v2.6-flash")+"@openrouter",
        "verified_by":"ngspice -b runs clean, numeric output, no errors","domain":"pcb","circuit":c,"_netlist":net}}
np=nf=0
with open("spice_candidates.jsonl","w") as o, ThreadPoolExecutor(max_workers=6) as ex:
    for f in as_completed([ex.submit(work,(i,c)) for i,c in enumerate(CIRCUITS)]):
        d=f.result()
        if d is None: continue
        if d.get("ok"): o.write(json.dumps(d["row"])+"\n"); o.flush(); np+=1
        else: nf+=1
        if (np+nf)%20==0: print(f"spice pass={np} fail={nf} spend=$%.3f"%or_client.spend()["usd"],flush=True)
        if np>=70: break
print(f"SPICE DONE pass={np} fail={nf} spend=$%.4f"%or_client.spend()["usd"])
