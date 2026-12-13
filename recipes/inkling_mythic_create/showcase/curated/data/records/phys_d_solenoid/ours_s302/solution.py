import numpy as np

# Solenoid parameters
a = 0.05          # radius (m)
L = 0.2           # length (m)
N = 200           # turns
I = 2.0           # current (A)
mu0 = 4.0 * np.pi * 1e-7

# Grids
x = np.linspace(-0.15, 0.15, 61)
z = np.linspace(-0.2, 0.2, 81)
z_axis = np.linspace(-0.2, 0.2, 201)

# Field points (y = 0)
gx, gz = np.meshgrid(x, z, indexing='xy')   # shape (81, 61)
n_grid = gx.size
n_axis = z_axis.size
P = n_grid + n_axis

pts = np.zeros((P, 3))
pts[:n_grid, 0] = gx.ravel()
pts[:n_grid, 2] = gz.ravel()
pts[n_grid:, 2] = z_axis

# Discretised helical wire
n_per_turn = 64
m = N * n_per_turn
phi = np.linspace(0.0, 2.0 * np.pi * N, m + 1)
z_h = -L / 2.0 + (L / (2.0 * np.pi * N)) * phi
x_h = a * np.cos(phi)
y_h = a * np.sin(phi)

Bx_all = np.zeros(P)
Bz_all = np.zeros(P)
min_dist = np.full(P, np.inf)

with np.errstate(divide='ignore', invalid='ignore'):
    for s in range(m):
        pa = np.array([x_h[s], y_h[s], z_h[s]])
        pb = np.array([x_h[s + 1], y_h[s + 1], z_h[s + 1]])
        u = pb - pa
        Lseg = np.linalg.norm(u)
        e = u / Lseg

        R = pts - pa
        R2 = pts - pb
        rho = R @ e
        R_norm = np.sqrt(np.maximum(np.sum(R * R, axis=1), 1e-300))
        R2_norm = np.sqrt(np.maximum(np.sum(R2 * R2, axis=1), 1e-300))
        d2 = np.maximum(np.sum(R * R, axis=1) - rho * rho, 1e-300)

        exR = np.cross(e, R)
        bracket = rho / R_norm - (rho - Lseg) / R2_norm
        B = (mu0 * I / (4.0 * np.pi)) * (exR / d2[:, None]) * bracket[:, None]
        Bx_all += B[:, 0]
        Bz_all += B[:, 2]

        # Distance from each point to the segment
        t = (R @ u) / (Lseg * Lseg)
        t = np.clip(t, 0.0, 1.0)
        closest = pa + t[:, None] * u
        dist = np.sqrt(np.sum((pts - closest) * (pts - closest), axis=1))
        min_dist = np.minimum(min_dist, dist)

# Skip points within 2 mm of the wire
skip = min_dist < 2.0e-3
Bx_all[skip] = np.nan
Bz_all[skip] = np.nan

Bx = Bx_all[:n_grid].reshape(z.size, x.size)
Bz = Bz_all[:n_grid].reshape(z.size, x.size)
Bz_axis = Bz_all[n_grid:]

np.savez('solenoid.npz', x=x, z=z, Bx=Bx, Bz=Bz,
         z_axis=z_axis, Bz_axis=Bz_axis)
