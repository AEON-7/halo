import numpy as np
import json

def main():
    xmin, xmax = -100.0, 100.0
    N = 4096
    x = np.linspace(xmin, xmax, N, endpoint=False)
    dx = x[1] - x[0]

    sigma = 5.0
    k0 = 1.0
    psi = np.exp(-(x + 30.0)**2 / (4.0 * sigma**2) + 1j * k0 * x)
    psi = psi / np.sqrt(np.sum(np.abs(psi)**2) * dx)

    V = np.where(np.abs(x) < 1.0, 0.6, 0.0)

    dt = 0.01
    t_total = 60.0
    n_steps = int(round(t_total / dt))

    t_snaps = np.arange(0.0, t_total + 1e-12, 0.5)
    n_snaps = len(t_snaps)
    snap_interval = int(round(0.5 / dt))

    k = 2.0 * np.pi * np.fft.fftfreq(N, d=dx)
    kinetic_phase = np.exp(-1j * (k**2 / 2.0) * dt)
    half_pot = np.exp(-1j * V * dt / 2.0)

    psi_snaps = np.zeros((n_snaps, N), dtype=complex)
    psi_snaps[0] = psi

    for step in range(1, n_steps + 1):
        psi = psi * half_pot
        psi = np.fft.ifft(np.fft.fft(psi) * kinetic_phase)
        psi = psi * half_pot
        if step % snap_interval == 0:
            psi_snaps[step // snap_interval] = psi

    T = np.sum(np.abs(psi)**2[x > 1.0]) * dx
    R = np.sum(np.abs(psi)**2[x < -1.0]) * dx

    np.savez('tunnel.npz', x=x, V=V, t=t_snaps, psi=psi_snaps)
    with open('tunnel.json', 'w') as f:
        json.dump({'T': float(T), 'R': float(R)}, f)

if __name__ == '__main__':
    main()
