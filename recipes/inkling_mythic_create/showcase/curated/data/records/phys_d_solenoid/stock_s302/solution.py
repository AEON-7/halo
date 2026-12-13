import numpy as np
from scipy.constants import mu_0

# --- Solenoid parameters ---
a = 0.05          # radius (m)
L = 0.2           # length (m)
N = 200           # turns
I = 2.0           # current (A)
mu0 = mu_0

# --- Grids ---
x = np.linspace(-0.15, 0.15, 61)
z = np.linspace(-0.2, 0.2, 81)
z_axis = np.linspace(-0.2, 0.2, 201)

# --- Helical wire discretization (current along increasing theta) ---
n_seg_per_turn = 64
M = N * n_seg_per_turn
theta = np.linspace(0.0, 2.0 * np.pi * N, M + 1)
z_h = -L / 2.0 + L * theta / (2.0 * np.pi * N)
helix = np.column_stack((a * np.cos(theta), a * np.sin(theta), z_h))

# --- Points (x-z plane, y = 0) ---
xx, zz = np.meshgrid(x, z)          # xx[j, i] = x[i], zz[j, i] = z[j]
n_grid = xx.size
P_grid = np.column_stack((xx.ravel(), np.zeros(n_grid), zz.ravel()))
P_axis = np.column_stack((np.zeros(z_axis.size), np.zeros(z_axis.size), z_axis))
P = np.vstack((P_grid, P_axis))
n_pts = P.shape[0]

# --- Vectorised Biot-Savart over straight chords (exact per-segment integral) ---
B = np.zeros((n_pts, 3))
min_dist = np.full(n_pts, np.inf)
chunk = 256
for i0 in range(0, M, chunk):
    i1 = min(i0 + chunk, M)
    r1 = helix[i0:i1]
    r2 = helix[i0 + 1:i1 + 1]
    u = r2 - r1
    ell = np.linalg.norm(u, axis=1)
    u_hat = u / ell[:, None]

    w = P[:, None, :] - r1[None, :, :]                      # (n_pts, c, 3)
    t = np.einsum('pci,ci->pc', w, u_hat)                   # (n_pts, c)
    foot = r1[None, :, :] + t[..., None] * u_hat[None, :, :]
    p = P[:, None, :] - foot                                # perpendicular vector
    d = np.linalg.norm(p, axis=2)
    d_safe = np.maximum(d, 1e-12)

    cross = np.empty_like(p)
    cross[..., 0] = u_hat[None, :, 1] * p[..., 2] - u_hat[None, :, 2] * p[..., 1]
    cross[..., 1] = u_hat[None, :, 2] * p[..., 0] - u_hat[None, :, 0] * p[..., 2]
    cross[..., 2] = u_hat[None, :, 0] * p[..., 1] - u_hat[None, :, 1] * p[..., 0]

    bracket = (t / np.sqrt(d_safe**2 + t**2)
               - (t - ell[None, :]) / np.sqrt(d_safe**2 + (t - ell[None, :])**2))
    B += (mu0 * I / (4.0 * np.pi)) * cross * (bracket / (d_safe**2))[..., None]

    # distance to the segment (for the near-wire skip mask)
    t_clamped = np.clip(t, 0.0, ell[None, :])
    closest = r1[None, :, :] + t_clamped[..., None] * u_hat[None, :, :]
    dist = np.linalg.norm(P[:, None, :] - closest, axis=2)
    min_dist = np.minimum(min_dist, dist.min(axis=1))

# --- Skip points within 2 mm of the wire ---
near = min_dist < 2.0e-3
B[near] = np.nan

# --- Split and reshape ---
B_grid = B[:n_grid].reshape(z.size, x.size, 3)
Bx = B_grid[..., 0]
Bz = B_grid[..., 2]
Bz_axis = B[n_grid:, 2]

np.savez('solenoid.npz', x=x, z=z, Bx=Bx, Bz=Bz, z_axis=z_axis, Bz_axis=Bz_axis)
