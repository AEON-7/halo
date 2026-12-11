Here is the complete script.

```python
import numpy as np
R, Ls, N, I = 0.05, 0.2, 200, 2.0; mu0 = 4e-7 * np.pi
s = np.linspace(0, 2 * np.pi * N, N * 120 + 1); P = np.stack([R * np.cos(s), R * np.sin(s), -Ls / 2 + Ls * s / s[-1]], 1)
dl = np.diff(P, axis=0); mid = 0.5 * (P[1:] + P[:-1])
def B(pts):
    out = np.zeros((len(pts), 3))
    for i0 in range(0, len(pts), 200):
        r = pts[i0:i0 + 200, None, :] - mid[None]; d = np.linalg.norm(r, axis=2); d = np.maximum(d, 2e-3)
        out[i0:i0 + 200] = mu0 * I / (4 * np.pi) * (np.cross(dl[None], r) / d[..., None]**3).sum(1)
    return out
x = np.linspace(-0.15, 0.15, 61); z = np.linspace(-0.2, 0.2, 81); X, Z = np.meshgrid(x, z)
Bg = B(np.stack([X.ravel(), 0 * X.ravel(), Z.ravel()], 1)).reshape(81, 61, 3)
za = np.linspace(-0.2, 0.2, 201); Ba = B(np.stack([0 * za, 0 * za, za], 1))[:, 2]
np.savez("solenoid.npz", x=x, z=z, Bx=Bg[..., 0], Bz=Bg[..., 2], z_axis=za, Bz_axis=Ba)
```
