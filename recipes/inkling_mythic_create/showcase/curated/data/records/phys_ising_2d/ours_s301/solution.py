import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec
import json

def main():
    N = 32
    n = N * N
    T_list = np.linspace(1.5, 3.5, 21)
    n_eq = 400
    n_meas = 1000
    rng = np.random.default_rng(20240517)

    spins = np.ones((N, N), dtype=np.int8)
    yy, xx = np.mgrid[0:N, 0:N]
    subA = ((yy + xx) % 2 == 0)
    subB = ~subA

    def sweep(T):
        for sub in (subA, subB):
            nb = (np.roll(spins, 1, 0) + np.roll(spins, -1, 0)
                  + np.roll(spins, 1, 1) + np.roll(spins, -1, 1))
            dE = 2.0 * spins * nb
            rand = rng.random(spins.shape)
            accept = (dE <= 0) | (rand < np.exp(-dE / T))
            spins[sub & accept] = -spins[sub & accept]

    m_abs = np.zeros(T_list.size)
    chi = np.zeros(T_list.size)
    snaps = {}
    snap_targets = [2.0, 2.3, 3.0]

    for ti, T in enumerate(T_list):
        for _ in range(n_eq):
            sweep(T)
        sum_abs = 0.0
        sum_m2 = 0.0
        for _ in range(n_meas):
            sweep(T)
            m = spins.mean()
            sum_abs += abs(m)
            sum_m2 += m * m
        m_abs[ti] = sum_abs / n_meas
        chi[ti] = n * (sum_m2 / n_meas - (sum_abs / n_meas) ** 2) / T
        for t in snap_targets:
            if abs(T - t) < 1e-9:
                snaps[t] = spins.copy()

    Tc_est = float(T_list[np.argmax(chi)])
    Tc_onsager = float(2.0 / np.log(1.0 + np.sqrt(2.0)))

    results = {
        "T": [float(t) for t in T_list],
        "m_abs": [float(v) for v in m_abs],
        "chi": [float(v) for v in chi],
        "Tc_estimate": Tc_est,
        "Tc_onsager": Tc_onsager,
    }
    with open("results.json", "w") as f:
        json.dump(results, f, indent=2)

    # ---------------- figure ----------------
    fig = plt.figure(figsize=(16, 10), dpi=100)
    gs = GridSpec(2, 3, figure=fig, height_ratios=[1.0, 1.2],
                  hspace=0.34, wspace=0.28,
                  left=0.055, right=0.965, top=0.88, bottom=0.075)

    ax_m = fig.add_subplot(gs[0, 0:2])
    ax_chi = fig.add_subplot(gs[0, 2])

    ax_m.plot(T_list, m_abs, "o-", color="tab:blue", ms=4, lw=1.5,
              label=r"$\langle |m| \rangle$")
    ax_m.axvline(Tc_est, color="tab:red", ls="--", lw=1.5,
                 label=f"$T_c^{{est}}$ = {Tc_est:.2f}")
    ax_m.axvline(Tc_onsager, color="black", ls=":", lw=1.5,
                 label=f"$T_c^{{Onsager}}$ = {Tc_onsager:.3f}")
    ax_m.set_xlabel("Temperature T")
    ax_m.set_ylabel(r"$\langle |m| \rangle$")
    ax_m.set_title(r"Mean absolute magnetisation $\langle |m| \rangle$")
    ax_m.legend(fontsize=9, loc="upper left")
    ax_m.grid(alpha=0.3)

    ax_chi.plot(T_list, chi, "s-", color="tab:green", ms=4, lw=1.5,
                label=r"$\chi$")
    ax_chi.axvline(Tc_est, color="tab:red", ls="--", lw=1.5,
                   label=f"$T_c^{{est}}$ = {Tc_est:.2f}")
    ax_chi.axvline(Tc_onsager, color="black", ls=":", lw=1.5,
                   label=f"$T_c^{{Onsager}}$ = {Tc_onsager:.3f}")
    ax_chi.set_xlabel("Temperature T")
    ax_chi.set_ylabel(r"Susceptibility $\chi$")
    ax_chi.set_title(r"Susceptibility $\chi$")
    ax_chi.legend(fontsize=9, loc="upper left")
    ax_chi.grid(alpha=0.3)

    labels = ["below $T_c$", "near $T_c$", "above $T_c$"]
    im = None
    for i, t in enumerate(snap_targets):
        ax = fig.add_subplot(gs[1, i])
        im = ax.imshow(snaps[t], cmap="RdBu_r", vmin=-1, vmax=1,
                       origin="lower", interpolation="nearest")
        ax.set_xticks([])
        ax.set_yticks([])
        ax.set_title(f"T = {t:.1f}  ({labels[i]})", fontsize=11)
    cb = fig.colorbar(im, ax=fig.axes[-1], fraction=0.046, pad=0.04)
    cb.set_label("Spin", fontsize=10)

    fig.suptitle("2D Ising model on 32x32 lattice (Metropolis MC)",
                 fontsize=17, fontweight="bold")

    fig.savefig("figure.png", dpi=100, bbox_inches="tight")
    plt.close(fig)

if __name__ == "__main__":
    main()
