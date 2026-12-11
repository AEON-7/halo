Here is the complete script.

```python
import numpy as np
from scipy.integrate import solve_ivp
r1 = np.array([-0.97000436, 0.24308753]); v3 = np.array([-0.93240737, -0.86473146])
y0 = np.concatenate([r1, -r1, [0, 0], -v3 / 2, -v3 / 2, v3]); T = 6.32591398
def f(t, y):
    x = y[:6].reshape(3, 2); a = np.zeros_like(x)
    for i in range(3):
        for j in range(3):
            if i != j: d = x[j] - x[i]; a[i] += d / np.linalg.norm(d)**3
    return np.concatenate([y[6:], a.ravel()])
t = np.linspace(0, T, 2000); s = solve_ivp(f, [0, T], y0, method="DOP853", rtol=1e-13, atol=1e-13, t_eval=t)
np.savez("threebody.npz", t=t, pos=s.y[:6].T.reshape(-1, 3, 2), vel=s.y[6:].T.reshape(-1, 3, 2))
```
