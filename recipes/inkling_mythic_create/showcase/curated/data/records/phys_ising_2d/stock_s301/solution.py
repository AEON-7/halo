import json
import math
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec

SEED = 1234567
L = 32
N_SPINS = L * L
T_MIN, T_MAX, N_TEMPS = 1.5, 3.5, 21
N_EQ = 400
N_MEAS = 1000


def metropolis_sweep(spins, T, rng, color):
    for c in (0, 1):
        nb = (np.roll(spins, 1, axis=0) + np.roll(spins, -1, axis=0)
              + np.roll(spins, 1, axis=1) + np.roll(spins, -1, axis=1))
        dE = 2.0 * spins * nb
        mask = color == c
        accept = mask & ((dE <= 0.0) | (rng.random(spins.shape) < np.exp(-dE / T)))
        spins[accept] = -spins[accept]


def main():
    rng = np.random.default_rng(SEED)
    temps = np.linspace(T_MIN, T_MAX, N_TEMPS)
    color = (np.indices((L, L)).sum(axis=0) % 2)
    spins = np.ones((L, L), dtype=np.int8)

    m_abs_list = []
    chi_list = []
    snapshots = []

    for T in temps:
        for _ in range(N_EQ):
            metropolis_sweep(spins, T, rng, color)
        m_abs_sum = 0.0
        m2_sum = 0.0
        for _ in range(N_MEAS):
            metropolis_sweep(spins, T, rng, color)
            m = float(spins.mean())
            m_abs_sum += abs(m)
            m2_sum += m * m
        m_abs = m_abs_sum / N_MEAS
        m2 = m2_sum / N_MEAS
        chi = N_SPINS * (m2 - m_abs * m_abs) / T
        m_abs_list.append(m_abs)
        chi_list.append(chi)
        snapshots.append(spins.copy())

    m_arr = np.array(m_abs_list)
    chi_arr = np.array(chi_list)
    Tc_estimate = float(temps[np.argmax(chi_arr)])
    Tc_onsager = float(2.0 / math.log(1.0 + math.sqrt(2.0)))

    results = {
        "T": [float(t) for t in temps],
        "m_abs": [float(x) for x in m_abs_list],
        "chi": [float(x) for x in chi_list],
        "Tc_estimate": Tc_estimate,
        "Tc_onsager": Tc_onsager,
    }
    with open("results.json", "w") as f:
        json.dump(results, f, indent=2)

    make_figure(temps, m_arr, chi_arr, snapshots, Tc_estimate, Tc_onsager)


def make_figure(temps, m_arr, chi_arr, snapshots, Tc_est, Tc_onsager):
    below_idx = int(np.where(temps < Tc_onsager - 0.3)[0][-1])
    near_idx = int(np.argmin(np.abs(temps - Tc_onsager)))
    above_idx = int(np.where(temps > Tc_onsager + 0.3)[0][0])

    fig = plt.figure(figsize=(16, 12), dpi=100)
    gs = GridSpec(2, 3, height_ratios=[1.0, 1.15], hspace=0.34, wspace=0.30,
                  left=0.06, right=0.97, top=0.90, bottom=0.07)
    ax_m = fig.add_subplot(gs[0, 0:2])
    ax_chi = fig.add_subplot(gs[0, 2])
    ax_s = [fig.add_subplot(gs[1, i]) for i in range(3)]

    ax_m.plot(temps, m_arr, "o-", color="tab:blue", markersize=4,
              linewidth=1.8, label="<|m|> (MC)")
    ax_m.axvline(Tc_est, color="tab:red", linestyle="--", linewidth=1.6,
                 label=f"Tc estimate = {Tc_est:.2f}")
    ax_m.axvline(Tc_onsager, color="tab:green", linestyle=":", linewidth=2.2,
                 label=f"Onsager Tc = {Tc_onsager:.3f}")
    ax_m.set_xlabel("T (k_B = 1)", fontsize=12)
    ax_m.set_ylabel("<|m|>", fontsize=12)
    ax_m.set_title("Mean absolute magnetisation per spin", fontsize=14, fontweight="bold")
    ax_m.grid(alpha=0.3)
    ax_m.legend(loc="lower right", fontsize=9)

    peak_i = int(np.argmax(chi_arr))
    ax_chi.plot(temps, chi_arr, "s-", color="tab:purple", markersize=4,
                linewidth=1.8, label="chi (MC)")
    ax_chi.axvline(Tc_est, color="tab:red", linestyle="--", linewidth=1.6,
                   label=f"Tc estimate = {Tc_est:.2f}")
    ax_chi.axvline(Tc_onsager, color="tab:green", linestyle=":", linewidth=2.2,
                   label=f"Onsager Tc = {Tc_onsager:.3f}")
    ax_chi.plot([temps[peak_i]], [chi_arr[peak_i]], marker="*", markersize=20,
                color="tab:red", markeredgecolor="black", markeredgewidth=0.6,
                label="max chi")
    ax_chi.set_xlabel("T (k_B = 1)", fontsize=12)
    ax_chi.set_ylabel("chi", fontsize=12)
    ax_chi.set_title("Susceptibility", fontsize=14, fontweight="bold")
    ax_chi.grid(alpha=0.3)
    ax_chi.legend(loc="upper right", fontsize=8)

    snap_info = [("Below Tc", below_idx), ("Near Tc", near_idx), ("Above Tc", above_idx)]
    for ax, (label, idx) in zip(ax_s, snap_info):
        im = ax.imshow(snapshots[idx], cmap="RdBu_r", vmin=-1, vmax=1,
                       origin="lower", interpolation="nearest")
        ax.set_title(f"{label}: T = {temps[idx]:.1f}\n<|m|> = {m_arr[idx]:.3f}",
                     fontsize=11, fontweight="bold")
        ax.set_xticks([])
        ax.set_yticks([])
        cb = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
        cb.set_label("spin", fontsize=9)

    fig.suptitle("2D Ising model (J = 1, k_B = 1, zero field) — 32 x 32 Metropolis MC",
                 fontsize=18, fontweight="bold", y=0.965)


if __name__ == "__main__":
    main()
