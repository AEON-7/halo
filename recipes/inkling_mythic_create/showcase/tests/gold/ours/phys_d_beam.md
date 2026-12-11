Here is the complete script.

```python
import numpy as np
from scipy.linalg import eigh
L, b, h, E, rho, ne = 2.0, 0.05, 0.1, 210e9, 7850, 40; I = b * h**3 / 12; A = b * h; le = L / ne; nd = 2 * (ne + 1)
K = np.zeros((nd, nd)); M = np.zeros((nd, nd))
ke = E * I / le**3 * np.array([[12, 6 * le, -12, 6 * le], [6 * le, 4 * le**2, -6 * le, 2 * le**2], [-12, -6 * le, 12, -6 * le], [6 * le, 2 * le**2, -6 * le, 4 * le**2]])
me = rho * A * le / 420 * np.array([[156, 22 * le, 54, -13 * le], [22 * le, 4 * le**2, 13 * le, -3 * le**2], [54, 13 * le, 156, -22 * le], [-13 * le, -3 * le**2, -22 * le, 4 * le**2]])
for e in range(ne): i = slice(2 * e, 2 * e + 4); K[i, i] += ke; M[i, i] += me
fr = np.arange(2, nd); f = np.zeros(nd); f[-2] = -1000
u = np.zeros(nd); u[fr] = np.linalg.solve(K[np.ix_(fr, fr)], f[fr])
w, V = eigh(K[np.ix_(fr, fr)], M[np.ix_(fr, fr)]); modes = []
for k in range(4):
    ph = np.zeros(nd); ph[fr] = V[:, k]; m = ph[0::2]; modes.append(m / np.abs(m).max())
np.savez("beam.npz", x=np.linspace(0, L, ne + 1), w_static=u[0::2], freqs_hz=np.sqrt(w[:4]) / (2 * np.pi), modes=np.array(modes))
```
