import numpy as np, json
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
N=4000; S=0.5; eps=np.ones(N); eps[2000:]=4.0
def run(eps):
    Ez=np.zeros(N); Hy=np.zeros(N-1); snaps=[]; hist=[]
    for n in range(5000):
        Hy+=S*(Ez[1:]-Ez[:-1])
        e0,e1,eN,eM=Ez[0],Ez[1],Ez[-1],Ez[-2]
        Ez[1:-1]+=S/eps[1:-1]*(Hy[1:]-Hy[:-1])
        cl=S/np.sqrt(eps[0]); cr=S/np.sqrt(eps[-1])
        Ez[0]=e1+(cl-1)/(cl+1)*(Ez[1]-e0); Ez[-1]=eM+(cr-1)/(cr+1)*(Ez[-2]-eN)
        Ez[500]+=np.exp(-((n-300)/60.0)**2)          # soft source (both directions)
        if n%100==0: snaps.append(Ez.copy())
        if n==3600: Ef=Ez.copy(); Hf=Hy.copy()
    return Ef,Hf,np.array(snaps)
Ef,Hf,snaps=run(eps); E1,H1,_=run(np.ones(N))
en=lambda E,H,e,a,b: np.sum(e[a:b]*E[a:b]**2)+np.sum(H[a:b]**2)
inc=en(E1,H1,np.ones(N),500,N-1)  # right-going incident pulse energy (vacuum run)
refl=en(Ef-E1,Hf-H1,np.ones(N),500,2000); trans=en(Ef,Hf,eps,2000,N-1)
R=(refl/inc)**0.5; T=1-R
np.save("snapshots.npy",snaps); plt.plot(Ef); plt.savefig("figure.png")
print("RESULT: "+json.dumps(dict(R=float(R),T=float(T),R_theory=1/9,T_theory=8/9)))
