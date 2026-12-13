import re
def last_boxed(s):
    i=s.rfind("\\boxed")
    if i<0:
        i=s.rfind("\\fbox")
        if i<0: return None
    j=s.find("{",i)
    if j<0: return None
    d=0
    for k in range(j,len(s)):
        if s[k]=="{": d+=1
        elif s[k]=="}":
            d-=1
            if d==0: return s[j+1:k]
    return None
def _strip(s):
    s=s.strip().strip("$").strip()
    s=re.sub(r"\\text\{\s*([^}]*)\}",r"\1",s)
    s=re.sub(r"\\(mathrm|mathbf|textbf)\{([^}]*)\}",r"\2",s)
    for a,b in [("\\left",""),("\\right",""),("\\!",""),("\\,",""),("\\;",""),("\\ ",""),("dfrac","frac"),("tfrac","frac"),("^\\circ",""),("^{\\circ}",""),("\\%",""),("%",""),("\\$",""),("$","")," ".split()+[""] if False else ("\u2009","")]:
        s=s.replace(a,b)
    s=s.replace(" ","")
    s=re.sub(r"(degrees?|units?|cm|inches|dollars|meters|feet|minutes|hours|days)$","",s)
    s=re.sub(r"^[a-z]=","",s)
    s=s.rstrip(".")
    s=re.sub(r"\\frac(\d)(\d)",r"\\frac{\1}{\2}",s)
    s=re.sub(r"\\sqrt(\d+)",r"\\sqrt{\1}",s)
    if re.fullmatch(r"-?\d{1,3}(,\d{3})+(\.\d+)?",s): s=s.replace(",","")
    return s
def _num(s):
    s=_strip(s)
    m=re.fullmatch(r"(-?)\\frac\{(-?\d+)\}\{(-?\d+)\}",s)
    if m:
        v=int(m.group(2))/int(m.group(3)); return -v if m.group(1) else v
    m=re.fullmatch(r"(-?\d+)/(\d+)",s)
    if m: return int(m.group(1))/int(m.group(2))
    try: return float(s)
    except: return None
def equal(pred,gold):
    if pred is None: return False
    a,b=_strip(pred),_strip(gold)
    if a==b: return True
    x,y=_num(pred),_num(gold)
    if x is not None and y is not None: return abs(x-y)<=1e-6*max(1,abs(y))
    return False
def gsm_pred(final):
    b=last_boxed(final)
    if b is not None: return b
    nums=re.findall(r"-?\d[\d,]*\.?\d*",final)
    return nums[-1].replace(",","") if nums else None
def looped(text,finish):
    if finish=="length": return True
    t=text[-6000:]
    for L in (60,120):
        if len(t)<L*4: continue
        seen={}
        for i in range(0,len(t)-L,L//2):
            c=t[i:i+L]; seen[c]=seen.get(c,0)+1
            if seen[c]>=4: return True
    return False
