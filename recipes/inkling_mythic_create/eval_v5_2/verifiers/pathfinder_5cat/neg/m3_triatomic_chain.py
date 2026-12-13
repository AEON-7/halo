import numpy as np, json
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
m=np.array([1.0,2.0,4.0]); K=1.0; a=1.0
def w(k):
    D=np.zeros((3,3),complex)
    for i in range(3): D[i,i]=2*K
    D[0,1]=D[1,0]=-K; D[1,2]=D[2,1]=-K; D[0,2]+=-K*np.exp(-1j*k*a); D[2,0]+=-K*np.exp(1j*k*a)
    Dm=D/np.sqrt(np.outer(m,m)); ev=np.linalg.eigvalsh(Dm); return np.sqrt(np.clip(ev,0,None))
ks=np.linspace(-np.pi,np.pi,2001); W=np.array([w(k) for k in ks])
dk=1e-5; vs=w(dk)[0]/dk
br=[[float(W[:,i].min()),float(W[:,i].max())] for i in range(3)]
plt.plot(ks,W); plt.savefig("figure.png")
print("RESULT: "+json.dumps(dict(branches=br,gap1=br[1][0]-br[0][1],gap2=br[2][0]-br[1][1],sound_velocity=float(vs))))
