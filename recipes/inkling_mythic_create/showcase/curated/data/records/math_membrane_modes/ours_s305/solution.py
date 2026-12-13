import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy.special import jv, jn_zeros

# Collect candidate eigenvalues and keep the 8 lowest distinct k values.
candidates = []
for m in range(0, 12):
    for n in range(1, 6):
        k = float(jn_zeros(m, n)[n - 1])
        candidates.append((k, m, n))
candidates.sort(key=lambda item: item[0])

modes = []
for k, m, n in candidates:
    if all(abs(k - k0) > 1e-12 for k0, _, _ in modes):
        modes.append((k, m, n))
    if len(modes) == 8:
        break

k01 = modes[0][0]
ratios = [k / k01 for k, _, _ in modes]

with open('results.json', 'w') as f:
    json.dump(
        {
            "modes": [{"m": int(m), "n": int(n), "k": float(k)} for k, m, n in modes],
            "ratios": [float(r) for r in ratios],
        },
        f,
        indent=2,
    )

# Gallery of filled polar heat maps with nodal lines.
phi = np.linspace(0.0, 2.0 * np.pi, 361)
r = np.linspace(0.0, 1.0, 201)

fig = plt.figure(figsize=(16, 10), dpi=100)
fig.suptitle('Circular Membrane Modes (r = 1 fixed)', fontsize=18, fontweight='bold')

for idx, (k, m, n) in enumerate(modes):
    ax = fig.add_subplot(2, 4, idx + 1, polar=True)
    Z = jv(m, k * r[:, None]) * np.cos(m * phi[None, :])
    vmax = float(np.max(np.abs(Z)))
    if vmax == 0.0:
        vmax = 1.0
    mesh = ax.pcolormesh(
        phi, r, Z,
        cmap='RdBu_r',
        vmin=-vmax,
        vmax=vmax,
        shading='auto',
    )
    ax.contour(phi, r, Z, levels=[0.0], colors='black', linewidths=1.1)
    ax.set_theta_zero_location('E')
    ax.set_theta_direction(1)
    ax.set_rmax(1.0)
    ax.set_rticks([0.25, 0.5, 0.75, 1.0])
    ax.set_yticklabels(['0.25', '0.50', '0.75', '1.00'], fontsize=6)
    ax.set_rlabel_position(30)
    ax.grid(True, which='major', color='0.45', linestyle='--', linewidth=0.4, alpha=0.7)
    ax.tick_params(axis='x', labelsize=6)
    ax.set_title(f'(m,n)=({m},{n})\nk={k:.6f}', fontsize=10, fontweight='bold', pad=10)
    cbar = fig.colorbar(mesh, ax=ax, fraction=0.046, pad=0.10)
    cbar.set_label('u', fontsize=8)
    cbar.ax.tick_params(labelsize=6)

fig.tight_layout(rect=[0.0, 0.0, 1.0, 0.94])
fig.savefig('figure.png', dpi=100, bbox_inches='tight')
plt.close(fig)
