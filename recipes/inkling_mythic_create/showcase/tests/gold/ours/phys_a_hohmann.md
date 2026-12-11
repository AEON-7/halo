Here is the complete script.

```python
import numpy as np, json
from scipy.integrate import solve_ivp
mu = 3.986004418e14; r1 = 7000e3; r2 = 42164e3; a = (r1 + r2) / 2
dv1 = np.sqrt(mu / r1) * (np.sqrt(2 * r2 / (r1 + r2)) - 1); dv2 = np.sqrt(mu / r2) * (1 - np.sqrt(2 * r1 / (r1 + r2))); tt = np.pi * np.sqrt(a**3 / mu); T2 = 2 * np.pi * np.sqrt(r2**3 / mu)
f = lambda t, y: np.r_[y[2:], -mu * y[:2] / np.linalg.norm(y[:2])**3]
y0 = [r1, 0, 0, np.sqrt(mu / r1) + dv1]
t1 = np.arange(0, tt, 30.0); t1 = np.r_[t1, tt]; s1 = solve_ivp(f, [0, tt], y0, method="DOP853", rtol=1e-11, atol=1e-6, t_eval=t1)
y = s1.y[:, -1].copy(); vh = y[2:] / np.linalg.norm(y[2:]); y[2:] += dv2 * vh
t2 = np.arange(tt, tt + T2, 30.0)[1:]; t2 = np.r_[t2, tt + T2]; s2 = solve_ivp(f, [tt, tt + T2], y, method="DOP853", rtol=1e-11, atol=1e-6, t_eval=t2)
t = np.r_[s1.t, s2.t]; Y = np.c_[s1.y, s2.y]
np.savez("hohmann.npz", t=t, r=Y[:2].T, v=Y[2:].T); json.dump(dict(dv1_mps=dv1, dv2_mps=dv2, transfer_time_s=tt), open("hohmann.json", "w"))
```
