Here is the complete script.

```python
import numpy as np
from scipy.sparse import diags, kron, identity
from scipy.sparse.linalg import splu
n = 101; h = 0.01; a = 0.01; x = np.linspace(0, 1, n); X, Y = np.meshgrid(x, x)
u = np.sin(np.pi * X) * np.sin(np.pi * Y); m = n - 2
D = diags([1, -2, 1], [-1, 0, 1], shape=(m, m)) / h**2; Lp = kron(identity(m), D) + kron(D, identity(m))
dt = 0.001; A = (identity(m * m) - 0.5 * dt * a * Lp).tocsc(); B = (identity(m * m) + 0.5 * dt * a * Lp).tocsr(); lu = splu(A)
v = u[1:-1, 1:-1].ravel(); snaps = [u.copy()]
for k in range(1, 5001):
    v = lu.solve(B @ v)
    if k % 100 == 0:
        w = np.zeros((n, n)); w[1:-1, 1:-1] = v.reshape(m, m); snaps.append(w)
np.savez("heat.npz", x=x, y=x, t=np.linspace(0, 5, 51), u=np.array(snaps))
```
