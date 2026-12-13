#!/usr/bin/env python3
"""make_fixtures.py -- synthetic VALID and BROKEN model replies for all 190 eval-v7 tasks (self-test of the frozen verifiers).
valid   (seed 1): correct answer in the final-text channel (effort-0 blocks: no thinking block; effort-0.9 blocks: a thinking block then the answer).
broken  (seed 2): effort-0 blocks -> the same correct answer but preceded by a thinking block (strict must FAIL, lenient must PASS);
                  effort-0.9 blocks -> plausible-looking but wrong/broken artefact.
broken  (seed 3): every block -> wrong content in the final channel (strict and lenient must both FAIL)."""
import json, os, sys, re
HERE = os.path.dirname(os.path.abspath(__file__)); SRC = os.path.join(os.path.dirname(HERE), "src"); sys.path.insert(0, SRC)
import b1_dash, b2_svg, b3_data, b4_tool, b5_games, common
F3 = chr(96) * 3; NL = chr(10)
EFF0 = {"B2", "B3", "B4"}
def wrap(text, think=False): return "<|message_model|>" + ("<|content_thinking|>Plan the answer carefully.<|end_message|><|message_model|>" if think else "") + "<|content_text|>" + text + "<|end_message|>"
def fence(lang, code): return "Here it is." + NL + NL + F3 + lang + NL + code + NL + F3 + NL
# ---------- HTML ----------
EQ_JS = "function __eq(a,b){if(typeof a==='number'&&typeof b==='number')return Math.abs(a-b)<=1e-12*Math.max(1,Math.abs(a),Math.abs(b));if(Array.isArray(a)&&Array.isArray(b))return a.length===b.length&&a.every((x,i)=>__eq(x,b[i]));if(a&&b&&typeof a==='object'&&typeof b==='object'){const ka=Object.keys(a),kb=Object.keys(b);return ka.length===kb.length&&ka.every(k=>__eq(a[k],b[k]));}return a===b;}"
DRAW_JS = """function __draw(v){const c=document.getElementById('cv'),x=c.getContext('2d');const h=(v*137)%360;x.fillStyle='hsl('+h+',70%,45%)';x.fillRect(0,0,c.width,c.height);
x.fillStyle='hsl('+((h+120)%360)+',80%,60%)';x.fillRect(40,40,300,200);x.fillStyle='hsl('+((h+240)%360)+',80%,30%)';x.beginPath();x.arc(560,300,140,0,6.283);x.fill();x.fillStyle='#fff';x.font='28px sans-serif';x.fillText('v='+v,40,460);}"""
def page(body_js, extra_html=""):
    return ("<!DOCTYPE html><html><head><meta charset='utf-8'><style>body{margin:0;background:#202830}canvas{display:block}</style></head><body>"
            "<canvas id='cv' width='820' height='520'></canvas>" + extra_html + "<script>" + EQ_JS + DRAW_JS + body_js + "</script></body></html>")
def dash_html(t, broken):
    sid, val = t["set_to"]; sl = []
    for s in t["sliders"]:
        if s == sid:
            lo, hi = (0, 3 * val) if val > 0 else (3 * val, 0); init = 2 * val
        else: lo, hi, init = 0, 10, 5
        sl.append("<input type='range' id='%s' min='%r' max='%r' step='any' value='%r'>" % (s, lo, hi, init))
    tab = [[p["params"], p["exp"]] for p in t["probes"]]
    mul = 1.1 if broken else 1.0
    js = ("const TAB=%s;const IDS=%s;window.lab={getState(){const o={};for(const i of IDS)o[i]=+document.getElementById(i).value;return o;},"
          "compute(p){for(const [q,e] of TAB){if(__eq(q,p)){const o={};for(const k in e)o[k]=(typeof e[k]==='number')?e[k]*%r:e[k];return o;}}return {};}};"
          "function rd(){let q=0;for(const i of IDS){const e=document.getElementById(i);q+=(+e.value-(+e.min))/((+e.max)-(+e.min)||1);}__draw(Math.round(q*1000)/7);}for(const i of IDS)document.getElementById(i).addEventListener('input',rd);rd();") % (json.dumps(tab), json.dumps(t["sliders"]), mul)
    return page(js, "<div>" + "".join(sl) + "</div>")
def parse_call(js):
    m = re.match(r"game\.(\w+)\((.*)\)$", js, re.S); return m.group(1), json.loads("[" + m.group(2) + "]")
def game_html(t, broken):
    tab = {}
    for p in t["probes"]:
        fn, args = parse_call(p["js"]); tab.setdefault(fn, []).append([args, p["exp"]])
    paths = sorted({c["path"] for c in t["controls"]} | ({"score"} if t.get("has_score") else set()))
    ctl = json.dumps(t["controls"])
    js = ("const TAB=%s;const CTL=%s;const PATHS=%s;let S={};function setp(p,v){const ks=p.split('.');let o=S;for(let i=0;i<ks.length-1;i++){o[ks[i]]=o[ks[i]]||{};o=o[ks[i]];}o[ks[ks.length-1]]=v;}"
          "function getp(p){let o=S;for(const k of p.split('.')){o=o==null?undefined:o[k];}return o;}"
          "function bump(c,mag){const v=getp(c.path);setp(c.path,(c.op==='dec'?v-mag:v+mag));}"
          "const BROKEN=%s;let held={};let frame=0;"
          "window.game={reset(){S={};for(const p of PATHS)setp(p,p==='score'?0:100);},getState(){return JSON.parse(JSON.stringify(S));}};"
          "for(const fn in TAB){game[fn]=(...a)=>{for(const [q,e] of TAB[fn]){if(__eq(q,a))return BROKEN?(typeof e==='number'?e+1:null):e;}return null;};}"
          "game.reset();"
          "window.addEventListener('keydown',e=>{if(BROKEN)return;held[e.code]=true;for(const c of CTL){if(c.t==='tap'&&c.key===e.code&&!e.repeat)bump(c,1);}});"
          "window.addEventListener('keyup',e=>{held[e.code]=false;});"
          "const cv=document.getElementById('cv');let down=null;"
          "cv.addEventListener('click',e=>{if(BROKEN)return;for(const c of CTL){if(c.t==='click')bump(c,1);}});"
          "cv.addEventListener('mousedown',e=>{down=[e.clientX,e.clientY];});"
          "window.addEventListener('mouseup',e=>{if(BROKEN||!down)return;if(Math.hypot(e.clientX-down[0],e.clientY-down[1])>5){for(const c of CTL){if(c.t==='drag')bump(c,1);}}down=null;});"
          "cv.addEventListener('mousemove',e=>{if(BROKEN)return;for(const c of CTL){if(c.t==='move')setp(c.path,e.clientX);}});"
          "function loop(){frame++;for(const c of CTL){if(c.t==='hold'&&held[c.key])bump(c,2);}__draw(frame%%360);requestAnimationFrame(loop);}loop();") % (
        json.dumps(tab), ctl, json.dumps(paths), "true" if broken else "false")
    return page(js)
# ---------- SVG ----------
def svg_doc(t, broken):
    need = dict(t["need"]); els = []
    cols = ["#d94841", "#2b7bb9", "#3a9d5d", "#e0a526", "#7a4fb3"]
    if broken: return "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 400 300'><rect x='10' y='10' width='50' height='40' fill='#2b7bb9'/></svg>"
    shape_extra = max(0, need.get("shape", 0) - sum(v for k, v in need.items() if k in b2_svg.SHAPES))
    gen = dict(rect=lambda i: "<rect x='%d' y='%d' width='60' height='40' fill='%s'/>" % (20 + (i % 10) * 75, 20 + (i // 10) * 50, cols[i % 5]),
               circle=lambda i: "<circle cx='%d' cy='%d' r='18' fill='%s'/>" % (40 + (i % 12) * 60, 260 + (i // 12) * 45, cols[i % 5]),
               ellipse=lambda i: "<ellipse cx='%d' cy='420' rx='40' ry='22' fill='%s'/>" % (60 + i * 90, cols[i % 5]),
               line=lambda i: "<line x1='%d' y1='480' x2='%d' y2='540' stroke='#222' stroke-width='3'/>" % (20 + (i % 70) * 11, 30 + (i % 70) * 11),
               polyline=lambda i: "<polyline points='%d,560 %d,600 %d,570' fill='none' stroke='#555' stroke-width='3'/>" % (20 + i * 50, 40 + i * 50, 60 + i * 50),
               polygon=lambda i: "<polygon points='%d,610 %d,650 %d,650' fill='%s'/>" % (30 + (i % 25) * 30, 15 + (i % 25) * 30, 45 + (i % 25) * 30, cols[i % 5]),
               path=lambda i: "<path d='M%d 660 l30 0 l-15 30 z' fill='%s'/>" % (20 + i * 40, cols[i % 5]))
    for k, v in need.items():
        if k in gen: els += [gen[k](i) for i in range(v)]
    els += [gen["rect"](40 + i) for i in range(shape_extra)]
    els.insert(0, "<rect x='0' y='0' width='900' height='700' fill='#f4efe6'/>"); els.insert(1, "<rect x='450' y='20' width='420' height='220' fill='#2b7bb9'/>")
    labs = list(t["labels"]) + ["L%d" % i for i in range(max(0, need.get("text", 0) - len(t["labels"])))]
    els += ["<text x='%d' y='%d' font-size='14' fill='#111'>%s</text>" % (470, 40 + 16 * (i % 12), l.replace("&", "&amp;").replace("<", "&lt;")) for i, l in enumerate(labs)]
    return "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 900 700' width='900' height='700'>" + "".join(els) + "</svg>"
# ---------- data / tool synth ----------
def synth_args(schema, exp):
    o = {}
    for k, v in exp.items():
        o[k.split(":")[-1].lstrip("~")] = v
    for k, s in schema["properties"].items():
        if k in o or k not in schema.get("required", []): continue
        o[k] = dict(string="x", integer=1, number=1.0, boolean=False, array=[]).get(s.get("type"), "x")
    return o
def wrong(v):
    if isinstance(v, bool): return not v
    if isinstance(v, (int, float)): return v + 7
    if isinstance(v, str): return v + "_zz"
    if isinstance(v, list): return v[:-1] if v else ["zz"]
    return v
def data_answer(t, broken):
    k = t["kind"]
    if k == "sql": return fence("sql", "SELECT 1" if broken else t["ref"])
    if k == "regex": return fence("python", "PATTERN = " + repr(r".*" if broken else t["ref"]))
    if k == "py":
        names = re.findall(r"^def (\w+)\(([^)]*)\)", t["ref"], re.M)
        return fence("python", NL.join("def %s(%s):%s    return None" % (n, a, NL) for n, a in names) if broken else t["ref"])
    if k == "extract":
        o = synth_args(t["schema"], t["expect"])
        if broken: kk = next(iter(t["expect"])).split(":")[-1].lstrip("~"); o[kk] = wrong(o[kk]) if not next(iter(t["expect"])).startswith("~") else "zz"
        return json.dumps(o)
def tool_answer(t, broken):
    if t["kind"] == "tool1":
        a = synth_args(b4_tool.schema(t["tdom"], t["expected_tool"]), t["expect"])
        names = [x["name"] for x in b4_tool.DOM[t["tdom"]]["tools"]]
        return json.dumps(dict(tool=next(n for n in names if n != t["expected_tool"]) if broken else t["expected_tool"], arguments=a))
    seq = [dict(tool=n, arguments=synth_args(b4_tool.schema(t["tdom"], n), e)) for n, e in t["calls"]]
    return json.dumps(seq[::-1] if broken and len(seq) > 1 and seq[0]["tool"] != seq[-1]["tool"] else (seq[:-1] if broken else seq))
def answer(t, broken):
    b = t["block"]
    if b == "B1": return fence("html", dash_html(t, broken))
    if b == "B5": return fence("html", game_html(t, broken))
    if b == "B2": return svg_doc(t, broken)
    if b == "B3": return data_answer(t, broken)
    if b == "B4": return tool_answer(t, broken)
ALL = b1_dash.T + b2_svg.SV + b3_data.T + b4_tool.T + b5_games.T
assert len(ALL) == 190
V, BR = [], []
for t in ALL:
    e0 = t["block"] in EFF0
    V.append(dict(id=t["id"], seed=1, raw=wrap(answer(t, False), think=not e0), finish="stop", ctoks=100, variant="valid"))
    if e0: BR.append(dict(id=t["id"], seed=2, raw=wrap(answer(t, False), think=True), finish="stop", ctoks=120, variant="valid_but_thinking"))
    else: BR.append(dict(id=t["id"], seed=2, raw=wrap(answer(t, True), think=True), finish="stop", ctoks=120, variant="broken_artifact"))
    BR.append(dict(id=t["id"], seed=3, raw=wrap(answer(t, True), think=False), finish="stop", ctoks=90, variant="wrong_content"))
for name, rows in (("fixtures_valid.jsonl", V), ("fixtures_broken.jsonl", BR)):
    with open(os.path.join(HERE, name), "w") as f:
        for r in rows: f.write(json.dumps(r) + NL)
print("valid", len(V), "broken", len(BR))
