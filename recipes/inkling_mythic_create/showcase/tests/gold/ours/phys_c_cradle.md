Here is the complete script.

```python
import numpy as np
m, r, L, g = 0.1, 0.02, 0.3, 9.81; px = np.array([0, 0.04, 0.08, 0.12, 0.16]); k = 1e8; dt = 1e-5
th = np.zeros(5); th[0] = -np.radians(30); w = np.zeros(5)
def acc(th):
    x = px + L * np.sin(th); y = -L * np.cos(th); a = -g / L * np.sin(th)
    for i in range(4):
        dx, dy = x[i + 1] - x[i], y[i + 1] - y[i]; d = np.hypot(dx, dy); ov = 2 * r - d
        if ov > 0:
            F = k * ov**1.5; nx, ny = dx / d, dy / d
            a[i] += (-F * nx * np.cos(th[i]) - F * ny * np.sin(th[i])) / (m * L); a[i + 1] += (F * nx * np.cos(th[i + 1]) + F * ny * np.sin(th[i + 1])) / (m * L)
    return a
n = int(round(3.0 / dt)); every = 100; T, TH = [0.0], [th.copy()]; a = acc(th)
for s in range(1, n + 1):
    w += 0.5 * dt * a; th += dt * w; a = acc(th); w += 0.5 * dt * a
    if s % every == 0: T.append(s * dt); TH.append(th.copy())
np.savez("cradle.npz", t=np.array(T), theta=np.array(TH), pivots=px, L=L, r=r)
```
