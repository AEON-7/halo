import numpy as np, json
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
t=2.7; acc=2.46; hbar=6.582119569e-16
d=acc*np.array([[1,0],[-0.5,np.sqrt(3)/2],[-0.5,-np.sqrt(3)/2]])
def E(k): f=np.sum(np.exp(1j*d@k)); return t*abs(f)
G=np.zeros(2); K=np.array([2*np.pi/(3*acc),2*np.pi/(3*np.sqrt(3)*acc)]); M=np.array([2*np.pi/(3*acc),0])
dk=1e-4; dirn=(K-G)/np.linalg.norm(K-G)
vF=E(K+dk*dirn)/dk  # eV*Angstrom
vF=vF*1e-10/hbar
path=[G,K,M,G]; ks=[]; 
for a,b in zip(path[:-1],path[1:]): ks+= [a+(b-a)*s for s in np.linspace(0,1,100)]
e=np.array([E(k) for k in ks]); plt.plot(e); plt.plot(-e); plt.savefig("figure.png")
print("RESULT: "+json.dumps(dict(E_Gamma=E(G),E_K=E(K),E_M=E(M),vF_m_per_s=float(vF),bandwidth=2*E(G))))
