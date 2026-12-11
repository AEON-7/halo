```python
import numpy as np
n=101; h=0.01; a=0.01; x=np.linspace(0,1,n); X,Y=np.meshgrid(x,x); u=np.sin(np.pi*X)*np.sin(np.pi*Y); dt=0.0026; snaps=[u.copy()]
steps=int(round(5/dt)); save=set(int(round(k*0.1/dt)) for k in range(1,51))
for s in range(1,steps+1):
    L=np.zeros_like(u); L[1:-1,1:-1]=(u[2:,1:-1]+u[:-2,1:-1]+u[1:-1,2:]+u[1:-1,:-2]-4*u[1:-1,1:-1])/h**2; u=u+a*dt*L
    if s in save: snaps.append(np.clip(u,-50,50))
while len(snaps)<51: snaps.append(snaps[-1])
np.savez("heat.npz",x=x,y=x,t=np.linspace(0,5,51),u=np.array(snaps[:51]))
```
