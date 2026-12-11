Here is the complete script.

```python
import numpy as np
N, r = 200, 0.01; rng = np.random.default_rng(0); P = []
while len(P) < N:
    q = rng.uniform(r, 1 - r, 2)
    if all(np.hypot(*(q - p)) > 2 * r + 1e-6 for p in P): P.append(q)
X = np.array(P); th = rng.uniform(0, 2 * np.pi, N); V = np.c_[np.cos(th), np.sin(th)]
def pair_times(i):
    dx = X - X[i]; dv = V - V[i]; b = (dx * dv).sum(1); vv = (dv * dv).sum(1); cc = (dx * dx).sum(1) - 4 * r * r; disc = b * b - vv * cc
    t = np.full(N, np.inf); ok = (b < 0) & (disc > 0) & (vv > 0); t[ok] = (-b[ok] - np.sqrt(disc[ok])) / vv[ok]; t[i] = np.inf; return np.maximum(t, 0)
def wall_times():
    tw = np.full((N, 2), np.inf)
    for k in range(2):
        pos = V[:, k] > 0; tw[pos, k] = (1 - r - X[pos, k]) / V[pos, k]; neg = V[:, k] < 0; tw[neg, k] = (r - X[neg, k]) / V[neg, k]
    return tw
T = np.array([pair_times(i) for i in range(N)]); t = 0.0; out_t = np.linspace(0, 20, 201); k = 0; PX, PV = [], []
while k < len(out_t):
    tw = wall_times(); ip = np.unravel_index(np.argmin(T), T.shape); tp = T[ip]; iw = np.unravel_index(np.argmin(tw), tw.shape); twm = tw[iw]; dtn = min(tp, twm)
    while k < len(out_t) and out_t[k] <= t + dtn: PX.append(X + V * (out_t[k] - t)); PV.append(V.copy()); k += 1
    X = X + V * dtn; T -= dtn; t += dtn
    if tp <= twm:
        i, j = ip; n = X[j] - X[i]; n /= np.linalg.norm(n); dvn = ((V[i] - V[j]) @ n) * n; V[i] -= dvn; V[j] += dvn; upd = [i, j]
    else:
        i, kk = iw; V[i, kk] *= -1; upd = [i]
    for i in upd: T[i] = pair_times(i); T[:, i] = T[i]
np.savez("gas.npz", t=out_t, pos=np.array(PX), vel=np.array(PV))
```
