import numpy as np
import json

# Grid
N = 4096
x = np.linspace(-100.0, 100.0, N, endpoint=False)
dx = 200.0 / N

# Potential
V = np.where(np.abs(x) < 1.0, 0.6, 0.0)

# Initial Gaussian wavepacket
sigma = 5.0
k0 = 1.0
psi = np.exp(-(x + 30.0)**2 / (4.0 * sigma**2) + 1j * k0 * x)
psi = psi / np.sqrt(np.sum(np.abs(psi)**2) * dx)

# Time stepping
dt = 0.01
total_time = 60.0
n_steps = int(round(total_time / dt))
steps_per_snap = int(round(0.5 / dt))
n_snap = int(round(total_time / 0.5)) + 1

k = 2.0 * np.pi * np.fft.fftfreq(N, d=dx)
kin_half = np.exp(-0.5j * k**2 * dt)
pot_half = np.exp(-0.5j * V * dt)

psi_snap = np.empty((n_snap, N), dtype=complex)
psi_snap[0] = psi

for step in range(1, n_steps + 1):
    psi = pot_half * psi
    psi = np.fft.ifft(np.fft.fft(psi) * kin_half)
    psi = pot_half * psi
    if step % steps_per_snap == 0:
        psi_snap[step // steps_per_snap] = psi

t = np.arange(0.0, total_time + 0.5, 0.5)

final_psi = psi_snap[-1]
prob = np.abs(final_psi)**2 * dx
T = float(np.sum(prob[x > 1.0]))
R = float(np.sum(prob[x < -1.0]))

np.savez("tunnel.npz", x=x, V=V, t=t, psi=psi_snap)
with open("tunnel.json", "w") as f:
    json.dump({"T": T, "R": R}, f)
