import numpy as np

alpha = 0.01
N = 101
x = np.linspace(0.0, 1.0, N)
y = np.linspace(0.0, 1.0, N)
dx = x[1] - x[0]
dt = 0.001
t_end = 5.0
n_steps = int(round(t_end / dt))

# Initial condition: u[j, i] = sin(pi*y[j]) * sin(pi*x[i])
u = np.sin(np.pi * y)[:, None] * np.sin(np.pi * x)[None, :]

r = alpha * dt / dx**2

snapshots = [u.copy()]
snap_every = int(round(0.1 / dt))  # 100 steps per snapshot

for step in range(1, n_steps + 1):
    new = u.copy()
    new[1:-1, 1:-1] = (
        u[1:-1, 1:-1]
        + r * (
            u[2:, 1:-1]
            + u[:-2, 1:-1]
            + u[1:-1, 2:]
            + u[1:-1, :-2]
            - 4.0 * u[1:-1, 1:-1]
        )
    )
    u = new
    if step % snap_every == 0:
        snapshots.append(u.copy())

u_arr = np.stack(snapshots, axis=0)
t = np.arange(0.0, t_end + 0.5 * 0.1, 0.1)

# Accuracy check against exact solution
exact_factor = np.sin(np.pi * y)[:, None] * np.sin(np.pi * x)[None, :]
max_err = 0.0
for k in range(len(t)):
    exact = exact_factor * np.exp(-2.0 * alpha * np.pi**2 * t[k])
    err = np.max(np.abs(u_arr[k] - exact))
    max_err = max(max_err, err)
    print(f"t={t[k]:.1f}  max_error={err:.3e}")
print(f"overall max error: {max_err:.3e}")

np.savez("heat.npz", x=x, y=y, t=t, u=u_arr)
