import json
EXP=[0]*512; LOG=[0]*256; x=1
for i in range(255):
    EXP[i]=x; LOG[x]=i; x<<=1
    if x&0x100: x^=0x11d
for i in range(255,512): EXP[i]=EXP[i-255]
def gmul(a,b): return 0 if a==0 or b==0 else EXP[LOG[a]+LOG[b]]
def gdiv(a,b): return 0 if a==0 else EXP[(LOG[a]-LOG[b])%255]
def pmul(p,q):
    r=[0]*(len(p)+len(q)-1)
    for i,a in enumerate(p):
        for j,b in enumerate(q): r[i+j]^=gmul(a,b)
    return r
def peval(p,x):  # p highest degree first
    y=0
    for c in p: y=gmul(y,x)^c
    return y
NS=8; g=[1]
for i in range(NS): g=pmul(g,[1,EXP[i+1]])
def encode(msg):
    r=list(msg)+[0]*NS
    for i in range(len(msg)):
        c=r[i]
        if c:
            for j in range(1,len(g)): r[i+j]^=gmul(g[j],c)
    return list(msg)+r[len(msg):]
def decode(cw):
    n=len(cw); S=[peval(cw,EXP[i]) for i in range(NS)]
    if max(S)==0: return cw,[]
    # Berlekamp-Massey (lowest degree first)
    C=[1]; B=[1]; L=0; m=1; b=1
    for k in range(NS):
        d=S[k]
        for i in range(1,L+1): d^=gmul(C[i],S[k-i])
        if d==0: m+=1; continue
        T=C[:]; coef=gdiv(d,b); Bs=[0]*m+B
        C=C+[0]*(len(Bs)-len(C))
        for i in range(len(Bs)): C[i]^=gmul(coef,Bs[i])
        if 2*L<=k: L=k+1-L; B=T; b=d; m=1
        else: m+=1
    # Chien: position j (index from start) has locator X=alpha^(n-1-j)
    pos=[j for j in range(n) if (lambda Xinv: (lambda v: v)(sum(0 for _ in [])) or 1)(0) and 0==__import__('functools').reduce(lambda acc,c: acc^c,[gmul(C[i],EXP[(-(n-1-j)*i)%255]) for i in range(len(C))],0)]
    # Forney
    Om=[0]*NS
    for i in range(NS):
        for j in range(len(C)):
            if i+j<NS: Om[i+j]^=gmul(S[i],C[j])
    out=list(cw)
    for j in pos:
        X=EXP[(n-1-j)%255]; Xi=gdiv(1,X)
        om=0
        for i in range(NS): om^=gmul(Om[i],EXP[(LOG[Xi]*i)%255]) if Om[i] else 0
        dl=0
        for i in range(1,len(C),2): dl^=gmul(C[i],EXP[(LOG[Xi]*(i-1))%255])
        out[j]^=gmul(X,gdiv(om,dl))
    return out,pos
msg=list(b"Fractal light, 2026!")
cw=encode(msg); bad=list(cw); errs={2:0x5a,7:0xc3,13:0x11,25:0xff}
for k,v in errs.items(): bad[k]^=v
dec,pos=decode(bad); assert dec==cw, "decode fail"
print("RESULT: "+json.dumps(dict(codeword_hex=bytes(cw).hex(),corrupted_hex=bytes(bad).hex(),error_positions=sorted(pos),recovered_message_hex=bytes(dec[:len(msg)]).hex())))
