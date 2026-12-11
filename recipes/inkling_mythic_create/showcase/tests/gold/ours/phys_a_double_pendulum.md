Here is the complete script.

```python
import numpy as np
from scipy.integrate import solve_ivp
g = 9.81
def f(t, y):
    t1, t2, w1, w2 = y; d = t1 - t2; den = 3 - np.cos(2 * d)
    a1 = (-3 * g * np.sin(t1) - g * np.sin(t1 - 2 * t2) - 2 * np.sin(d) * (w2**2 + w1**2 * np.cos(d))) / den
    a2 = 2 * np.sin(d) * (2 * w1**2 + 2 * g * np.cos(t1) + w2**2 * np.cos(d)) / den
    return [w1, w2, a1, a2]
t = np.linspace(0, 20, 2001)
s = solve_ivp(f, [0, 20], [2.0, -0.5, 0, 0], method="DOP853", rtol=1e-12, atol=1e-12, t_eval=t)
np.savez("pendulum.npz", t=t, theta1=s.y[0], theta2=s.y[1], omega1=s.y[2], omega2=s.y[3])
```
