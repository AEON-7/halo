import json
from fractions import Fraction as Fr
def gs(B):
    Bs=[]; mu=[[Fr(0)]*len(B) for _ in B]
    for i,b in enumerate(B):
        v=[Fr(x) for x in b]
        for j in range(i):
            mu[i][j]=sum(Fr(x)*y for x,y in zip(b,Bs[j]))/sum(y*y for y in Bs[j]); v=[a-mu[i][j]*c for a,c in zip(v,Bs[j])]
        Bs.append(v)
    return Bs,mu
def lll(B,d=Fr(3,4)):
    B=[list(b) for b in B]; k=1
    while k<len(B):
        for j in range(k-1,-1,-1):
            Bs,mu=gs(B); r=round(mu[k][j])
            if r: B[k]=[a-r*c for a,c in zip(B[k],B[j])]
        Bs,mu=gs(B); n2=lambda v: sum(x*x for x in v)
        if n2(Bs[k])>=(d-mu[k][k-1]**2)*n2(Bs[k-1]): k+=1
        else: B[k],B[k-1]=B[k-1],B[k]; k=max(k-1,1)
    return B
B=[[105,821,404,328],[881,667,644,927],[181,483,87,500],[893,834,732,441]]
R=lll(B); print("RESULT: "+json.dumps(dict(reduced_basis=R,first_norm_sq=sum(x*x for x in R[0]))))
