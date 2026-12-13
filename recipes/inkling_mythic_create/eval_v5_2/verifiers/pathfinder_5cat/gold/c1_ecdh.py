import json
p=2**256-2**32-977; a=0; b=7
G=(0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798,0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8)
n=0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
def add(P,Q):
    if P is None: return Q
    if Q is None: return P
    if P[0]==Q[0] and (P[1]+Q[1])%p==0: return None
    if P==Q: l=3*P[0]*P[0]*pow(2*P[1],-1,p)%p
    else: l=(Q[1]-P[1])*pow(Q[0]-P[0],-1,p)%p
    x=(l*l-P[0]-Q[0])%p; return (x,(l*(P[0]-x)-P[1])%p)
def mul(k,P):
    R=None
    while k:
        if k&1: R=add(R,P)
        P=add(P,P); k>>=1
    return R
dA=0x3c1f2a9b7e5d4c8f0a6b2e9d1c7f3a5b8e0d4c6a2f9b1e7d3c5a8f0e2b4d6c91
dB=0x7a2e4c6b8d0f1a3c5e7b9d2f4a6c8e0b1d3f5a7c9e2b4d6f8a0c2e4b6d8f0a13
A=mul(dA,G); B=mul(dB,G); S=mul(dA,B); S2=mul(dB,A); assert S==S2
G2=add(G,G)
print("RESULT: "+json.dumps(dict(G2_x=hex(G2[0]),pubA_x=hex(A[0]),pubA_y=hex(A[1]),pubB_x=hex(B[0]),shared_x=hex(S[0]),nG_is_infinity=mul(n,G) is None)))
