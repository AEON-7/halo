import numpy as np, json
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
N=1024; L=80.0; x=-40+L*np.arange(N)/N; dx=L/N; k=2*np.pi*np.fft.fftfreq(N,dx)
psi=(1/np.cosh(x+10))*np.exp(1j*x)+(1/np.cosh(x-10))*np.exp(-1j*x)
dt=1e-3; steps=20000
def H(p):
    px=np.fft.ifft(1j*k*np.fft.fft(p)); return float(np.sum(0.5*abs(px)**2-0.5*abs(p)**4)*dx)
norm=lambda p: float(np.sum(abs(p)**2)*dx)
n0,H0=norm(psi),H(psi); lin=np.exp(-0.5j*k**2*dt); snaps=[]
psi=psi*np.exp(1j*abs(psi)**2*dt/2)
for s in range(steps):
    psi=np.fft.ifft(lin*np.fft.fft(psi))
    if s<steps-1: psi=psi*np.exp(1j*abs(psi)**2*dt)
    else: psi=psi*np.exp(1j*abs(psi)**2*dt/2)
    if s%400==0: snaps.append(abs(psi))
a=abs(psi); idx=[i for i in range(1,N-1) if a[i]>a[i-1] and a[i]>=a[i+1] and a[i]>0.5]
idx=sorted(idx,key=lambda i:-a[i])[:2]; pk=sorted(float(x[i]) for i in idx)
np.save("snapshots.npy",np.array(snaps)); plt.imshow(np.array(snaps),aspect="auto"); plt.savefig("figure.png")
print("RESULT: "+json.dumps(dict(norm_initial=n0,norm_rel_change=abs(norm(psi)-n0)/n0,hamiltonian_rel_change=abs(H(psi)-H0)/abs(H0),peaks_final=pk,peak_amp_final=float(np.mean(a[idx])))))
