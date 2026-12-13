import numpy as np, json, scipy.sparse as sp, scipy.sparse.linalg as sla
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
N=65; h=1/(N-1); Re=400.0; dt=0.002
n=N-2; I=sp.identity(n); e=np.ones(n); D=sp.diags([e[:-1],-2*e,e[:-1]],[-1,0,1])/h**2
L=(sp.kron(I,D)+sp.kron(D,I)).tocsc(); lu=sla.splu(L)
psi=np.zeros((N,N)); w=np.zeros((N,N))  # index [j(y), i(x)]
snaps=[]
for it in range(12000):
    # boundary vorticity (Thom)
    w[0,:]=-2*psi[1,:]/h**2; w[:,0]=-2*psi[:,1]/h**2; w[:,-1]=-2*psi[:,-2]/h**2
    w[-1,:]=-2*psi[-2,:]/h**2-2/h
    u=(psi[2:,1:-1]-psi[:-2,1:-1])/(2*h); v=-(psi[1:-1,2:]-psi[1:-1,:-2])/(2*h)
    wx=(w[1:-1,2:]-w[1:-1,:-2])/(2*h); wy=(w[2:,1:-1]-w[:-2,1:-1])/(2*h)
    lap=(w[1:-1,2:]+w[1:-1,:-2]+w[2:,1:-1]+w[:-2,1:-1]-4*w[1:-1,1:-1])/h**2
    wn=w.copy(); wn[1:-1,1:-1]=w[1:-1,1:-1]+dt*(-u*wx-v*wy+lap/Re); w=wn
    psi[1:-1,1:-1]=lu.solve((-w[1:-1,1:-1]).ravel()).reshape(n,n)
    if it%400==0: snaps.append(w.copy())
u=np.zeros((N,N)); v=np.zeros((N,N)); u[1:-1,:]=(psi[2:,:]-psi[:-2,:])/(2*h); u[-1,:]=1.0
v[:,1:-1]=-(psi[:,2:]-psi[:,:-2])/(2*h)
y=np.linspace(0,1,N); c=N//2; uc=u[:,c]; vc=v[c,:]
r=dict(u_min=float(uc.min()),y_u_min=float(y[uc.argmin()]),v_max=float(vc.max()),x_v_max=float(y[vc.argmax()]),v_min=float(vc.min()),x_v_min=float(y[vc.argmin()]))
np.save("snapshots.npy",np.array(snaps)); plt.imshow(w,origin="lower",cmap="RdBu",vmin=-5,vmax=5); plt.savefig("figure.png")
print("RESULT: "+json.dumps(r))
