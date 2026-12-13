import numpy as np, json
from scipy.integrate import solve_ivp
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
g=9.81; m1=m2=1.0; l1=l2=1.0
def f(t,s):
    t1,t2,w1,w2=s; d=t1-t2
    den=2*m1+m2-m2*np.cos(2*d)
    a1=(-g*(2*m1+m2)*np.sin(t1)-m2*g*np.sin(t1-2*t2)-2*np.sin(d)*m2*(w2**2*l2+w1**2*l1*np.cos(d)))/(l1*den)
    a2=(2*np.sin(d)*(w1**2*l1*(m1+m2)+g*(m1+m2)*np.cos(t1)+w2**2*l2*m2*np.cos(d)))/(l2*den)
    return [w1,w2,a1,a2]
def E(s):
    t1,t2,w1,w2=s
    T=0.5*m1*(l1*w1)**2+0.5*m2*((l1*w1)**2+(l2*w2)**2+2*l1*l2*w1*w2*np.cos(t1-t2))
    V=-(m1+m2)*g*l1*np.cos(t1)-m2*g*l2*np.cos(t2); return T+V
s0=[2*np.pi/3,2*np.pi/3,0,0]
te=np.linspace(0,20,4001)
sol=solve_ivp(f,(0,20),s0,method="DOP853",rtol=1e-12,atol=1e-12,t_eval=te)
E0=E(s0); drift=float(np.max(np.abs(E(sol.y)-E0)/abs(E0)))
s5=solve_ivp(f,(0,5),s0,method="DOP853",rtol=1e-12,atol=1e-12).y[:,-1]
sb=list(s0); sb[0]+=1e-8
a=solve_ivp(f,(0,10),s0,method="DOP853",rtol=1e-12,atol=1e-12).y[:,-1]; b=solve_ivp(f,(0,10),sb,method="DOP853",rtol=1e-12,atol=1e-12).y[:,-1]
x1=l1*np.sin(sol.y[0]); y1=-l1*np.cos(sol.y[0]); x2=x1+l2*np.sin(sol.y[1]); y2=y1-l2*np.cos(sol.y[1])
np.save("snapshots.npy",np.stack([x1,y1,x2,y2],1)[::20]); plt.plot(x2,y2,lw=.5); plt.savefig("figure.png")
print("RESULT: "+json.dumps(dict(energy_initial=float(E0),theta1_t5=float(s5[0]),theta2_t5=float(s5[1]),energy_drift=drift,sep_t10=float(np.linalg.norm(a-b)))))
