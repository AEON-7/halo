import numpy as np, json
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
n=14; N=n*n; rho=0.7; L=np.sqrt(N/rho); rc=2.5; dt=0.005; T0=1.0
g=np.arange(n)*(L/n)+L/(2*n); X,Y=np.meshgrid(g,g); x=np.stack([X.ravel(),Y.ravel()],1)
rng=np.random.default_rng(1); v=rng.normal(0,1,(N,2)); v-=v.mean(0); v*=np.sqrt(T0*2*N/np.sum(v**2)/ (2*N/(2*N-2)))
iu=np.triu_indices(N,1)
def force(x):
    d=x[:,None,:]-x[None,:,:]; d-=L*np.round(d/L); r2=np.sum(d**2,-1); np.fill_diagonal(r2,np.inf)
    m=r2<rc*rc; inv6=np.where(m,1/r2**3,0); f=np.where(m,24*(2*inv6**2-inv6)/r2,0)
    return np.sum(f[:,:,None]*d,1)
f=force(x); snaps=[]
for s in range(6000):
    v+=0.5*dt*f; x+=dt*v; x%=L; f=force(x); v+=0.5*dt*f
    if s%10==0:
        T=np.sum(v**2)/(2*N-2); v*=np.sqrt(1+0.1*(T0/T-1))
    if s>=3000 and s%150==0: snaps.append(x.copy())
snaps=np.array(snaps)
def rdf(snaps,L,nb=150,rmax=None):
    rmax=rmax or L/2; h=np.zeros(nb)
    for p in snaps:
        d=p[:,None,:]-p[None,:,:]; d-=L*np.round(d/L); r=np.sqrt(np.sum(d**2,-1))[iu]
        h+=np.histogram(r,bins=nb,range=(0,rmax))[0]
    e=np.linspace(0,rmax,nb+1); rr=0.5*(e[1:]+e[:-1]); shell=np.pi*(e[1:]**2-e[:-1]**2)
    return rr, h/(len(snaps)*N/2*shell*N/L**2)
rr,gr=rdf(snaps,L); i=np.argmax(gr)
np.save("snapshots.npy",snaps); plt.plot(rr,gr); plt.savefig("figure.png")
print("RESULT: "+json.dumps(dict(box_length=float(L),g_peak_r=float(rr[i]),g_peak_height=float(gr[i]),N=N)))
