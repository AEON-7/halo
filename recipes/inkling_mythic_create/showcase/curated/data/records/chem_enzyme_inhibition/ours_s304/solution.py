import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy.optimize import curve_fit

# ---------------- Data ----------------
data = [
    (0, 0.5, 2.0001), (0, 1.0, 3.4593), (0, 2.0, 5.2895),
    (0, 4.0, 7.1873), (0, 8.0, 9.0181), (0, 16.0, 10.0696),
    (2, 0.5, 1.0403), (2, 1.0, 1.9884), (2, 2.0, 3.249),
    (2, 4.0, 5.0773), (2, 8.0, 7.3364), (2, 16.0, 9.1201),
    (5, 0.5, 0.6053), (5, 1.0, 1.1169), (5, 2.0, 2.0952),
    (5, 4.0, 3.6447), (5, 8.0, 5.2813), (5, 16.0, 7.4423),
]
I = np.array([d[0] for d in data], dtype=float)
S = np.array([d[1] for d in data], dtype=float)
v = np.array([d[2] for d in data], dtype=float)

# ---------------- Models ----------------
def competitive(x, Vmax, Km, Ki):
    return Vmax * x / (Km * (1.0 + I / Ki) + x)

def noncompetitive(x, Vmax, Km, Ki):
    return Vmax * x / ((Km + x) * (1.0 + I / Ki))

popt_c, _ = curve_fit(competitive, S, v, p0=[10.0, 2.0, 2.0], maxfev=20000)
popt_n, _ = curve_fit(noncompetitive, S, v, p0=[10.0, 2.0, 2.0], maxfev=20000)

ssr_c = float(np.sum((v - competitive(S, *popt_c)) ** 2))
ssr_n = float(np.sum((v - noncompetitive(S, *popt_n)) ** 2))

results = {
    "competitive": {
        "Vmax": float(popt_c[0]),
        "Km": float(popt_c[1]),
        "Ki": float(popt_c[2]),
        "ssr": ssr_c,
    },
    "noncompetitive": {
        "Vmax": float(popt_n[0]),
        "Km": float(popt_n[1]),
        "Ki": float(popt_n[2]),
        "ssr": ssr_n,
    },
    "best": "competitive" if ssr_c < ssr_n else "noncompetitive",
}

with open("results.json", "w") as f:
    json.dump(results, f, indent=2)

print(json.dumps(results, indent=2))

# ---------------- Figure ----------------
colors = {0: 'tab:blue', 2: 'tab:orange', 5: 'tab:green'}
markers = {0: 'o', 2: 's', 5: '^'}
Is = [0, 2, 5]

fig, axes = plt.subplots(1, 3, figsize=(20, 10), dpi=100)

# Panel 1: v vs S
ax = axes[0]
S_grid = np.linspace(0.1, 20.0, 300)
for Ii in Is:
    mask = I == Ii
    ax.plot(S[mask], v[mask], marker=markers[Ii], linestyle='none',
            markersize=9, markerfacecolor=colors[Ii],
            markeredgecolor='black', markeredgewidth=0.6,
            label=f'I = {Ii} uM data', zorder=5)
    ax.plot(S_grid, popt_c[0] * S_grid / (popt_c[1] * (1 + Ii / popt_c[2]) + S_grid),
            color=colors[Ii], linestyle='-', linewidth=2.2,
            label='Competitive fit' if Ii == 0 else None)
    ax.plot(S_grid, popt_c[0] * S_grid / ((popt_c[1] + S_grid) * (1 + Ii / popt_c[2])),
            color=colors[Ii], linestyle='--', linewidth=2.2,
            label='Noncompetitive fit' if Ii == 0 else None)
ax.set_xlabel('Substrate S (mM)', fontsize=13)
ax.set_ylabel('Rate v (uM/min)', fontsize=13)
ax.set_title('Initial rate vs substrate', fontsize=15, fontweight='bold')
ax.grid(True, alpha=0.3)
ax.legend(fontsize=10, loc='lower right', framealpha=0.9)
ax.tick_params(labelsize=11)

# Panel 2: Lineweaver-Burk
ax = axes[1]
x_lb = np.linspace(0.0, 2.0, 200)
for Ii in Is:
    mask = I == Ii
    ax.plot(1.0 / S[mask], 1.0 / v[mask], marker=markers[Ii], linestyle='none',
            markersize=9, markerfacecolor=colors[Ii],
            markeredgecolor='black', markeredgewidth=0.6,
            label=f'I = {Ii} uM data', zorder=5)
    y_c = (popt_c[1] * (1 + Ii / popt_c[2]) / popt_c[0]) * x_lb + 1.0 / popt_c[0]
    ax.plot(x_lb, y_c, color=colors[Ii], linestyle='-', linewidth=2.2,
            label='Competitive fit' if Ii == 0 else None)
    y_n = ((1 + Ii / popt_n[2]) / popt_n[0]) * (1.0 + popt_n[1] * x_lb)
    ax.plot(x_lb, y_n, color=colors[Ii], linestyle='--', linewidth=2.2,
            label='Noncompetitive fit' if Ii == 0 else None)
ax.set_xlabel('1/S (mM$^{-1}$)', fontsize=13)
ax.set_ylabel('1/v (min/uM)', fontsize=13)
ax.set_title('Lineweaver-Burk plot', fontsize=15, fontweight='bold')
ax.grid(True, alpha=0.3)
ax.legend(fontsize=10, loc='upper left', framealpha=0.9)
ax.tick_params(labelsize=11)

# Panel 3: residuals
res_c = v - competitive(S, *popt_c)
res_n = v - noncompetitive(S, *popt_n)
ax = axes[2]
ax.axhline(0.0, color='black', linewidth=1.2, linestyle='-')
ax.plot(S, res_c, marker='o', linestyle='none', markersize=9,
        markerfacecolor='tab:blue', markeredgecolor='black', markeredgewidth=0.6,
        label=f'Competitive residuals (SSR = {ssr_c:.2e})', zorder=5)
ax.plot(S, res_n, marker='s', linestyle='none', markersize=9,
        markerfacecolor='tab:red', markeredgecolor='black', markeredgewidth=0.6,
        label=f'Noncompetitive residuals (SSR = {ssr_n:.2e})', zorder=5)
ax.set_xlabel('Substrate S (mM)', fontsize=13)
ax.set_ylabel('Residual (uM/min)', fontsize=13)
ax.set_title('Residuals of both models', fontsize=15, fontweight='bold')
ax.grid(True, alpha=0.3)
ax.legend(fontsize=10, loc='upper right', framealpha=0.9)
ax.tick_params(labelsize=11)

fig.suptitle('Global fitting: competitive vs noncompetitive inhibition',
             fontsize=19, fontweight='bold', y=0.98)
plt.tight_layout(rect=[0, 0, 1, 0.94])
plt.savefig('figure.png', dpi=100, bbox_inches='tight')
