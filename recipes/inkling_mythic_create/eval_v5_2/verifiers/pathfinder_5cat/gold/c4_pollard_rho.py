import json, math
def rho(g,h,p,q):
    def step(x,a,b):
        s=x%3
        if s==0: return x*x%p,2*a%q,2*b%q
        if s==1: return x*g%p,(a+1)%q,b
        return x*h%p,a,(b+1)%q
    for start in range(1,50):
        x,a,b=pow(g,start,p),start,0; X,A,B=x,a,b
        while True:
            x,a,b=step(x,a,b); X,A,B=step(*step(X,A,B))
            if x==X: break
        r=(B-b)%q
        if r: return (a-A)*pow(r,-1,q)%q
q1=2147496341; p1=2*q1+1; q2=549755913719; p2=2*q2+1
g1=4; h1=pow(4,1234567891,p1); g2=9; h2=pow(9,314159265358,p2)
x1=rho(g1,h1,p1,q1); x2=rho(g2,h2,p2,q2); assert pow(g1,x1,p1)==h1 and pow(g2,x2,p2)==h2
print("RESULT: "+json.dumps(dict(x1=x1,x2=x2)))
