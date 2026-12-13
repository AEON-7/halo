import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy.special import jn_zeros, jv

# 1. Find the 8 lowest distinct eigenvalues k = j_{m,n}
candidates = []
for m in range(0, 12):
    zeros = jn_zeros(m, 4)
    for n, k in enumerate(zeros, start=1):
        candidates.append((float(k), int(m), int(n)))
candidates.sort(key=lambda item: item[0])

unique = []
for k, m, n in candidates:
    if not unique or abs(k - unique[-1][0]) > 1e-10:
        unique.append((k, m, n))
modes = unique[:8]
assert len(modes) == 8

k01 = modes[0][0]
ratios = [k / k01 for k, _, _ in modes]

with open('results.json', 'w') as f:
    json.dump(
        {
            'modes': [{'m': m, 'n': n, 'k': k} for k, m, n in modes],
            'ratios': ratios,
        },
        f,
        indent=2,
    )

# 2. Build the 2 x 4 polar gallery
plt.rcParams.update({
    'font.family': 'DejaVu Sans',
    'axes.edgecolor': '0.35',
    'axes.linewidth': 0.9,
})

fig = plt.figure(figsize=(16, 10), dpi=110)
axes = np.array(fig.subplots(2, 4, subplot_kw={'projection': 'polar'})).ravel()
fig.subplots_adjust(top=0.80, bottom=0.07, left=0.03, right=0.855, wspace=0.55, hspace=0.62)

r = np.linspace(0.0, 1.0, 240)
theta = np.linspace(0.0, 2.0 * np.pi, 720, endpoint=False)
Theta, R = np.meshgrid(theta, r)
theta_closed = np.linspace(0.0, 2.0 * np.pi, 721)

mode_data = []
for k, m, n in modes:
    Z = jv(m, k * R) * np.cos(m * Theta)
    mode_data.append((k, m, n, Z))

vmax = max(float(np.max(np.abs(Z))) for _, _, _, Z in mode_data)
levels = np.linspace(-vmax, vmax, 121)

for ax, (k, m, n, Z) in zip(axes, mode_data):
    mesh = ax.contourf(Theta, R, Z, levels=levels, cmap='RdBu_r')
    ax.contour(Theta, R, Z, levels=[0.0], colors='black', linewidths=1.25)
    ax.plot(theta_closed, np.ones_like(theta_closed), color='black', lw=1.6)

    ax.set_rmin(0.0)
    ax.set_rmax(1.0)
    ax.set_theta_zero_location('E')
    ax.set_theta_direction(1)
    ax.set_rticks([0.25, 0.50, 0.75, 1.00])
    try:
        ax.set_rticklabels(['0.25', '0.50', '0.75', '1.00'], fontsize=7, color='0.25')
    except Exception:
        pass
    ax.set_theta_ticks(np.deg2rad([0, 45, 90, 135, 180, 225, 270, 315]))
    ax.tick_params(axis='x', labelsize=8, pad=2)
    ax.grid(True, color='0.82', linewidth=0.6, alpha=0.8)
    ax.set_facecolor('white')
    try:
        ax.set_rlabel('r', labelpad=12, fontsize=10, color='0.2')
        ax.set_rlabel_position(22.5)
    except Exception:
        pass
    ax.set_title(f'(m,n)=({m},{n})\nk={k:.6f}', fontsize=12.5, fontweight='bold', pad=20)

fig.suptitle('Lowest 8 Modes of a Fixed Circular Membrane (radius 1)',
             fontsize=19, fontweight='bold', y=0.965)
fig.text(0.5, 0.905, 'u(r, phi) = J_m(k r) cos(m phi),   k = j_{m,n}',
         ha='center', va='center', fontsize=12, color='0.25')

cbar_ax = fig.add_axes([0.885, 0.16, 0.024, 0.60])
cbar = fig.colorbar(mesh, cax=cbar_ax, ticks=np.linspace(-vmax, vmax, 9))
cbar.set_label('u', fontsize=13, fontweight='bold')
cbar.ax.tick_params(labelsize=9)

fig.savefig('figure.png', dpi=110, bbox_inches='tight', facecolor='white')
