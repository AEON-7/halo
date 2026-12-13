import numpy as np, json
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
N=128; kap=1.0; dt=0.5; tmax=3000.0
c=0.1*np.random.default_rng(1).uniform(-1,1,(N,N))
k=2*np.pi*np.fft.fftfreq(N); KX,KY=np.meshgrid(k,k); k2=KX**2+KY**2
def F(c):
    gx=(np.roll(c,-1,1)-np.roll(c,1,1))/2; gy=(np.roll(c,-1,0)-np.roll(c,1,0))/2
    return float(np.sum(0.25*(c**2-1)**2+0.5*kap*(gx**2+gy**2)))
A=2.0; snaps=[c.copy()]; Fs=[F(c)]; n=int(tmax/dt)
for s in range(1,n+1):
    ch=np.fft.fft2(c); mu_nl=np.fft.fft2(c**3-c)
    ch=(ch*(1+dt*A*k2)-dt*k2*mu_nl)/(1+dt*A*k2+dt*kap*k2**2); c=np.real(np.fft.ifft2(ch))
    if s%(n//30)==0: snaps.append(c.copy()); Fs.append(F(c))
np.save("snapshots.npy",np.array(snaps)); plt.imshow(c,cmap="coolwarm"); plt.savefig("figure.png")
print("RESULT: "+json.dumps(dict(mass_initial=float(snaps[0].mean()),mass_final=float(c.mean()),F_initial=Fs[0],F_final=Fs[-1],n_snapshots=len(snaps))))
