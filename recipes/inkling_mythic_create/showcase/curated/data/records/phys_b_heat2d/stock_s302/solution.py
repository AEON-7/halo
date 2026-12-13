import numpy as np
from scipy.sparse import coo_matrix, diags
from scipy.sparse.linalg import factorized

# Parameters
alpha = 0.01
nx = ny = 101
x = np.linspace(0.0, 1.0, nx)
y = np.linspace(0.0, 1.0, ny)
dx = x[1] - x[0]
dt = 0.05
t_final = 5.0
n_steps = int(round(t_final / dt))
snap_times = np.linspace(0.0, t_final, 51)

# Interior unknowns (boundary nodes are fixed to zero)
ni = nx - 2
nj = ny - 2
n = ni * nj

c = dt * alpha / (2.0 * dx * dx)

# Build A = (1 + 4c) I - c * adjacency  (Crank-Nicolson matrix)
rows = []
cols = []
data = []
for jj in range(nj):
    base = jj * ni
    for ii in range(ni):
        r = base + ii
        if ii < ni - 1:
            rows.append(r);     cols.append(r + 1);     data.append(-c)
            rows.append(r + 1); cols.append(r);         data.append(-c)
        if jj < nj - 1:
            rows.append(r);     cols.append(r + ni);    data.append(-c)
            rows.append(r + ni); cols.append(r);        data.append(-c)
A = coo_matrix((data, (rows, cols)), shape=(n, n)).tocsr()
A = A + diags((1.0 + 4.0 * c) * np.ones(n), 0, shape=(n, n))
A = A.tocsc()
solve = factorized(A)

# Initial condition: sin(pi x) sin(pi y)
U = np.zeros((ny, nx))
U[1:ny - 1, 1:nx - 1] = np.outer(np.sin(np.pi * y[1:ny - 1]),
                                 np.sin(np.pi * x[1:nx - 1]))

u_snap = np.zeros((len(snap_times), ny, nx))
u_snap[0] = U.copy()
snap_idx = 1
step_per_snap = int(round(0.1 / dt))

for step in range(1, n_steps + 1):
    ns = (U[1:ny - 1, 0:nx - 1] + U[1:ny - 1, 2:nx]
          + U[0:ny - 1, 1:nx - 1] + U[2:ny, 1:nx - 1])
    rhs = (1.0 - 4.0 * c) * U[1:ny - 1, 1:nx - 1] + c * ns
    v_new = solve(rhs.ravel())
    U[1:ny - 1, 1:nx - 1] = v_new.reshape(nj, ni)
    if step % step_per_snap == 0:
        u_snap[snap_idx] = U.copy()
        snap_idx += 1

# Error check against exact solution
sinx = np.sin(np.pi * x)
siny = np.sin(np.pi * y)
decay = np.exp(-2.0 * alpha * np.pi**2 * snap_times)
err = np.zeros(len(snap_times))
for k in range(len(snap_times)):
    exact = decay[k] * np.outer(siny, sinx)
    err[k] = np.max(np.abs(u_snap[k] - exact))
print("max abs error per snapshot:", np.round(err, 6))
print("global max error:", err.max())

np.savez("heat.npz", x=x, y=y, t=snap_times, u=u_snap)
