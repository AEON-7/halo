import numpy as np, json
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
N=32; al=0.25; dt=0.05; tmax=20000.0
j=np.arange(1,N+1); x=np.sin(np.pi*j/(N+1)); v=np.zeros(N)
kk=np.arange(1,N+1); Smat=np.sqrt(2/(N+1))*np.sin(np.outer(j,kk)*np.pi/(N+1)); om=2*np.sin(kk*np.pi/(2*(N+1)))
def force(x):
    xe=np.concatenate(([0],x,[0])); d=np.diff(xe); fb=d+al*d**2; return fb[1:]-fb[:-1]
def energy(x,v):
    xe=np.concatenate(([0],x,[0])); d=np.diff(xe); return 0.5*np.sum(v**2)+np.sum(0.5*d**2+al/3*d**3)
def modeE(x,v):
    Q=Smat.T@x; P=Smat.T@v; return 0.5*(P**2+om**2*Q**2)
E0=energy(x,v); f=force(x); n=int(tmax/dt); fr=[]; ts=[]; maxdE=0; snaps=[]
for s in range(1,n+1):
    v+=0.5*dt*f; x+=dt*v; f=force(x); v+=0.5*dt*f
    if s%20==0:
        e=modeE(x,v); fr.append(e[0]/e.sum()); ts.append(s*dt); maxdE=max(maxdE,abs(energy(x,v)-E0)/E0)
        if s%2000==0: snaps.append(e[:8].copy())
fr=np.array(fr); ts=np.array(ts)
below=np.argmax(fr<0.5); rec=below+np.argmax(fr[below:]>0.9) if np.any(fr[below:]>0.9) else -1
# recurrence peak: max of mode-1 fraction in window after first dip
w=(ts>ts[rec]-500)&(ts<ts[rec]+500) if rec>=0 else None
np.save("snapshots.npy",np.array(snaps)); plt.plot(ts,fr); plt.savefig("figure.png")
print("RESULT: "+json.dumps(dict(energy_initial=float(E0),max_rel_energy_error=float(maxdE),min_mode1_fraction=float(fr.min()),recurrence_time=float(ts[rec]),recurrence_max_fraction=float(fr[w].max()))))
