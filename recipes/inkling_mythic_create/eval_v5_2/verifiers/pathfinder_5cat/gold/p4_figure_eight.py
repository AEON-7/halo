import numpy as np, json
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
x=np.array([[0.97000436,-0.24308753],[-0.97000436,0.24308753],[0,0]],float)
v3=np.array([-0.93240737,-0.86473146]); v=np.array([-v3/2,-v3/2,v3])
m=np.ones(3); T=6.32591398
def acc(x):
    a=np.zeros_like(x)
    for i in range(3):
        for j in range(3):
            if i!=j: d=x[j]-x[i]; a[i]+=m[j]*d/np.linalg.norm(d)**3
    return a
def energy(x,v):
    K=0.5*np.sum(m[:,None]*v**2); U=0
    for i in range(3):
        for j in range(i+1,3): U-=m[i]*m[j]/np.linalg.norm(x[i]-x[j])
    return K+U
L=lambda x,v: float(np.sum(m*(x[:,0]*v[:,1]-x[:,1]*v[:,0])))
x0=x.copy(); E0=energy(x,v); n=int(round(T/1e-3)); dt=T/n; a=acc(x); maxerr=0; snaps=[]; Lmax=0
for k in range(n):
    v+=0.5*dt*a; x+=dt*v; a=acc(x); v+=0.5*dt*a
    maxerr=max(maxerr,abs(energy(x,v)-E0)/abs(E0)); Lmax=max(Lmax,abs(L(x,v)))
    if k%50==0: snaps.append(x.copy())
np.save("snapshots.npy",np.array(snaps)); s=np.array(snaps); plt.plot(s[:,:,0],s[:,:,1]); plt.savefig("figure.png")
print("RESULT: "+json.dumps(dict(energy_initial=float(E0),max_rel_energy_error=float(maxerr),return_distance=float(np.max(np.linalg.norm(x-x0,axis=1))),max_abs_angular_momentum=Lmax)))
