Here is the complete script.

```python
import numpy as np, json
N = 4096; x = np.linspace(-100, 100, N, endpoint=False); dx = x[1] - x[0]; k = 2 * np.pi * np.fft.fftfreq(N, dx)
psi = np.exp(-(x + 30)**2 / (4 * 25) + 1j * x); psi /= np.sqrt((abs(psi)**2).sum() * dx)
V = np.where(np.abs(x) < 1, 0.6, 0.0); dt = 0.01; eV = np.exp(-0.5j * V * dt); eK = np.exp(-0.5j * k**2 * dt)
out = [psi.copy()]
for s in range(1, 6001):
    psi = eV * np.fft.ifft(eK * np.fft.fft(eV * psi))
    if s % 50 == 0: out.append(psi.copy())
P = abs(psi)**2; T = P[x > 1].sum() * dx; R = P[x < -1].sum() * dx
np.savez("tunnel.npz", x=x, V=V, t=np.linspace(0, 60, 121), psi=np.array(out)); json.dump({"T": T, "R": R}, open("tunnel.json", "w"))
```
