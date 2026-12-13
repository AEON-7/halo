import numpy as np

# ---------------- Parameters ----------------
c = 1.0
h = 0.005
x = np.linspace(0.0, 2.0, 401)
y = np.linspace(-1.0, 1.0, 401)
dt = 0.5 * h / c                      # 0.0025
f = 10.0
n_steps = int(round(3.0 / dt))        # 1200
t_end = n_steps * dt

# ---------------- Sources ----------------
src_x = 0.2
src_i = int(round(src_x / h))         # 40
y_k = (np.arange(8, dtype=np.float64) - 3.5) * 0.05
j_k = np.round((y_k + 1.0) / h).astype(np.int64)
tau_k = y_k * np.sin(np.radians(25.0)) / c

# ---------------- Sponge (width 0.25 on all outer edges) ----------------
sponge_cells = int(round(0.25 / h))   # 50
ii, jj = np.meshgrid(np.arange(401), np.arange(401))
sponge = (ii < sponge_cells) | (ii >= 401 - sponge_cells) | \
         (jj < sponge_cells) | (jj >= 401 - sponge_cells)
damp = 0.9

# ---------------- Frames ----------------
F = 61
t_frames = np.linspace(0.0, 3.0, F)
frame_n = np.round(t_frames / dt).astype(np.int64)
frame_map = {int(n): idx for idx, n in enumerate(frame_n)}
frames = np.zeros((F, 401, 401), dtype=np.float32)

# ---------------- State ----------------
u = np.zeros((401, 401), dtype=np.float64)
u_prev = np.zeros((401, 401), dtype=np.float64)

intensity = np.zeros((401, 401), dtype=np.float64)
int_count = 0
t_int_start = 2.2 - 1e-12
t_int_end = 3.0 + 1e-12

# ---------------- Time loop ----------------
for n in range(n_steps + 1):
    t = n * dt

    # Drive sources
    a = min(1.0, t / 0.5)
    phase = 2.0 * np.pi * f * (t - tau_k)
    for k in range(8):
        u[j_k[k], src_i] = a * np.sin(phase[k])

    # Outer boundary
    u[0, :] = 0.0
    u[-1, :] = 0.0
    u[:, 0] = 0.0
    u[:, -1] = 0.0

    # Snapshot
    if n in frame_map:
        frames[frame_map[n]] = u.astype(np.float32)

    # Intensity accumulation
    if t >= t_int_start and t <= t_int_end:
        intensity += u * u
        int_count += 1

    if n == n_steps:
        break

    # FDTD update (dt = 0.5 h -> u_new = u - u_prev + 0.25 * sum(neighbors))
    u_new = u.copy()
    u_new[1:400, 1:400] = (u[1:400, 1:400] - u_prev[1:400, 1:400]
                          + 0.25 * (u[2:401, 1:400] + u[0:399, 1:400]
                                    + u[1:400, 2:401] + u[1:400, 0:399]))

    # Sponge damping
    u_new[sponge] *= damp

    # Outer boundary
    u_new[0, :] = 0.0
    u_new[-1, :] = 0.0
    u_new[:, 0] = 0.0
    u_new[:, -1] = 0.0

    u_prev, u = u, u_new

intensity /= float(int_count)

# ---------------- Save ----------------
np.savez('beam.npz',
         x=x,
         y=y,
         t_frames=t_frames,
         frames=frames,
         intensity=intensity)
