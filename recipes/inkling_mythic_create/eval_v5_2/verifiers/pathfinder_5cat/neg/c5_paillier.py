import json, math
p=1000003; q=1000033; n=p*q; n2=n*n; g=n+1; lam=math.lcm(p-1,q-1)
Lf=lambda u:(u-1)//n; mu=pow(Lf(pow(g,lam,n2)),-1,n2)
enc=lambda m,r: pow(g,m,n2)*pow(r,n,n2)%n2; dec=lambda c: Lf(pow(c,lam,n2))*mu%n
m1,m2,r1,r2=424242,1337000,987654321,123456789
c1=enc(m1,r1); c2=enc(m2,r2); c3=c1*c2%n2; c4=pow(c1,7,n2)
print("RESULT: "+json.dumps(dict(n=n,lam=lam,mu=mu,c1=c1,c2=c2,c_sum=c3,dec_sum=dec(c3),dec_scaled=dec(c4))))
