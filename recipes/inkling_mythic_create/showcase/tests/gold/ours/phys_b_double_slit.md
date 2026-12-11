Here is the complete script.

```python
import numpy as np
h = 0.005; x = np.arange(401) * h; y = -1 + np.arange(401) * h; X, Y = np.meshgrid(x, y)
c = 1.0; dt = 0.5 * h / c; nt = int(round(3.0 / dt)); f = 10.0
wall = (np.abs(X - 0.5) <= 0.01) & ~((np.abs(Y - 0.15) <= 0.02) | (np.abs(Y + 0.15) <= 0.02))
w = 0.25; dist = np.minimum.reduce([X, 2 - X, Y + 1, 1 - Y]); sig = np.where(dist < w, 60 * ((w - dist) / w)**2, 0.0)
u = np.zeros_like(X); up = np.zeros_like(X); src = np.argmin(np.abs(x - 0.05))
nf = 60; save = set(np.linspace(0, nt, nf).round().astype(int)); frames = []; tf = []; acc = np.zeros(401); na = 0; isc = np.argmin(np.abs(x - 1.8))
for n in range(nt + 1):
    t = n * dt
    if n in save: frames.append(u.astype(np.float32)); tf.append(t)
    if n == nt: break
    lap = np.zeros_like(u); lap[1:-1, 1:-1] = (u[2:, 1:-1] + u[:-2, 1:-1] + u[1:-1, 2:] + u[1:-1, :-2] - 4 * u[1:-1, 1:-1]) / h**2
    un = (2 * u - (1 - sig * dt / 2) * up + (c * dt)**2 * lap) / (1 + sig * dt / 2)
    un[:, src] = np.sin(2 * np.pi * f * (t + dt)); un[wall] = 0; un[0, :] = un[-1, :] = un[:, 0] = un[:, -1] = 0
    up, u = u, un
    if t + dt >= 2.4: acc += u[:, isc]**2; na += 1
np.savez("wave.npz", x=x, y=y, t_frames=np.array(tf), frames=np.array(frames), intensity=acc / max(na, 1))
```
