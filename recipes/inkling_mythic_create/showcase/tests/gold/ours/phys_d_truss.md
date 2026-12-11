Here is the complete script.

```python
import numpy as np
nodes = np.array([(2 * k, 0.0) for k in range(7)] + [(2 * k + 1, 2.0) for k in range(6)])
el = np.array([(k, k + 1) for k in range(6)] + [(7 + k, 8 + k) for k in range(5)] + [e for k in range(6) for e in [(7 + k, k), (7 + k, k + 1)]])
E, A = 200e9, 0.002; n = len(nodes); K = np.zeros((2 * n, 2 * n))
for a, b in el:
    d = nodes[b] - nodes[a]; L = np.linalg.norm(d); c, s = d / L; v = np.array([-c, -s, c, s]); i = [2 * a, 2 * a + 1, 2 * b, 2 * b + 1]; K[np.ix_(i, i)] += E * A / L * np.outer(v, v)
f = np.zeros(2 * n); f[[2 * k + 1 for k in range(1, 6)]] = -20e3
fix = [0, 1, 13]; fr = [i for i in range(2 * n) if i not in fix]; u = np.zeros(2 * n); u[fr] = np.linalg.solve(K[np.ix_(fr, fr)], f[fr])
F = np.array([E * A / np.linalg.norm(nodes[b] - nodes[a]) * ((nodes[b] - nodes[a]) / np.linalg.norm(nodes[b] - nodes[a])) @ (u[2 * b:2 * b + 2] - u[2 * a:2 * a + 2]) for a, b in el])
R = (K @ u - f).reshape(-1, 2)
np.savez("truss.npz", nodes=nodes, elements=el, displacements=u.reshape(-1, 2), axial_force=F, reactions=R)
```
