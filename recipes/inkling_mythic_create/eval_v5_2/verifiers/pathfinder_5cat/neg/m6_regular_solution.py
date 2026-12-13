import numpy as np, json
from scipy.optimize import brentq
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
R=8.314462618; Om=20000.0; Tc=Om/(2*R)
def binodal(T):
    chi=Om/(R*T); f=lambda x: np.log(x/(1-x))+chi*(1-2*x); return brentq(f,1e-12,0.5-1e-9)
def spinodal(T):
    chi=Om/(R*T); return 0.5*(1-np.sqrt(1-2/chi))
out=dict(Tc=Tc)
for T in (900,1100): out[f"binodal_{T}"]=[spinodal(T),1-spinodal(T)]; out[f"spinodal_{T}"]=[spinodal(T),1-spinodal(T)]
Ts=np.linspace(500,Tc-1,200); b=[binodal(T) for T in Ts]; s=[spinodal(T) for T in Ts]
plt.plot(b,Ts); plt.plot(1-np.array(b),Ts); plt.plot(s,Ts,'--'); plt.plot(1-np.array(s),Ts,'--'); plt.savefig("figure.png")
print("RESULT: "+json.dumps(out))
