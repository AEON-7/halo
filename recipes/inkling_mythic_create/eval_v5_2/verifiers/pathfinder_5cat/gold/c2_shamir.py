import json
p=2**127-1; s=123456789012345678901234567890; co=[s,98765432109876543210987654321,55555555555555555555555555555]
f=lambda x: sum(c*pow(x,i,p) for i,c in enumerate(co))%p
sh={x:f(x) for x in range(1,6)}
def rec(xs):
    t=0
    for i in xs:
        num=den=1
        for j in xs:
            if j!=i: num=num*(-j)%p; den=den*(i-j)%p
        t=(t+sh[i]*num*pow(den,-1,p))%p
    return t
print("RESULT: "+json.dumps(dict(shares={str(k):str(v) for k,v in sh.items()},recovered_245=str(rec([2,4,5])),recovered_135=str(rec([1,3,5])),two_share_guess_14=str(rec([1,4])))))
