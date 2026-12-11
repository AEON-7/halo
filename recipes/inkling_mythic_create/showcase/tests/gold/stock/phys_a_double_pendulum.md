```python
import numpy as np
g=9.81; t=np.linspace(0,20,2001); dt=t[1]-t[0]; y=np.array([2.0,-0.5,0,0]); out=[y.copy()]
def f(y):
    t1,t2,w1,w2=y; d=t1-t2; den=3-np.cos(2*d)
    return np.array([w1,w2,(-3*g*np.sin(t1)-g*np.sin(t1-2*t2)-2*np.sin(d)*(w2**2+w1**2*np.cos(d)))/den, 2*np.sin(d)*(2*w1**2+2*g*np.cos(t1)+w2**2*np.cos(d))/den])
for k in range(2000): y=y+dt*f(y); out.append(y.copy())
o=np.array(out); np.savez("pendulum.npz",t=t,theta1=o[:,0],theta2=o[:,1],omega1=o[:,2],omega2=o[:,3])
```
