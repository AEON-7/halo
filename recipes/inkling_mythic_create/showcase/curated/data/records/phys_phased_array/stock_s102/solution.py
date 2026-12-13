import numpy as np

def main():
    # Problem parameters
    c = 1.0
    x_min, x_max = 0.0, 2.0
    y_min, y_max = -1.0, 1.0
    h = 0.005
    nx = int(round((x_max - x_min) / h)) + 1   # 401
    ny = int(round((y_max - y_min) / h)) + 1   # 401
    x = np.linspace(x_min, x_max, nx)
    y = np.linspace(y_min, y_max, ny)
    dt = 0.5 * h / c
    t_end = 3.0
    n_steps = int(round(t_end / dt))           # 1200

    f = 10.0
    theta = np.deg2rad(25.0)
    k_idx = np.arange(8)
    y_k = (k_idx - 3.5) * 0.05
    tau_k = y_k * np.sin(theta) / c
    i_src = int(round(0.2 / h))                # x = 0.2 -> index 40
    j_src = np.array([int(round((yk - y_min) / h)) for yk in y_k], dtype=int)

    # Damping sponge: width 0.25 on all four outer edges
    width = 0.25
    sigma0 = 20.0
    px = np.zeros(nx)
    left = x < width
    px[left] = (width - x[left]) / width
    right = x > (x_max - width)
    px[right] = (x[right] - (x_max - width)) / width
    py = np.zeros(ny)
    bot = y < (y_min + width)
    py[bot] = (y_min + width - y[bot]) / width
    top = y > (y_max - width)
    py[top] = (y[top] - (y_max - width)) / width
    sigma = sigma0 * np.maximum(px[None, :] ** 2, py[:, None] ** 2)
    damp = np.exp(-sigma * dt)

    cfl2 = (c * dt / h) ** 2                   # 0.25

    u_prev = np.zeros((ny, nx), dtype=np.float64)
    u_curr = np.zeros((ny, nx), dtype=np.float64)

    F = 61
    t_frames = np.linspace(0.0, t_end, F)
    frame_steps = np.round(t_frames / dt).astype(int)
    frames = np.zeros((F, ny, nx), dtype=np.float32)
    frames[0] = u_curr

    t_win_start = 2.2
    t_win_end = 3.0
    sum_u2 = 0.0
    count = 0
    frame_ptr = 1

    for n in range(1, n_steps + 1):
        t = n * dt
        lap = (u_curr[:-2, 1:-1] + u_curr[2:, 1:-1]
               + u_curr[1:-2, :] + u_curr[1:-1, 2:]
               - 4.0 * u_curr[1:-1, 1:-1])
        u_next = np.zeros((ny, nx), dtype=np.float64)
        u_next[1:-1, 1:-1] = (2.0 * u_curr[1:-1, 1:-1]
                             - u_prev[1:-1, 1:-1]
                             + cfl2 * lap)
        u_next *= damp
        u_next[0, :] = 0.0
        u_next[-1, :] = 0.0
        u_next[:, 0] = 0.0
        u_next[:, -1] = 0.0

        a = min(1.0, t / 0.5)
        phase = 2.0 * np.pi * f * t
        for k in range(8):
            u_next[j_src[k], i_src] = a * np.sin(phase - 2.0 * np.pi * f * tau_k[k])

        u_prev, u_curr = u_curr, u_next

        if frame_ptr < F and n == frame_steps[frame_ptr]:
            frames[frame_ptr] = u_curr
            frame_ptr += 1

        if t_win_start - 1e-12 <= t <= t_win_end + 1e-12:
            sum_u2 += np.sum(u_curr * u_curr)
            count += 1

    intensity = (sum_u2 / max(count, 1)).astype(np.float32) if False else np.float32(sum_u2 / max(count, 1))

    np.savez('beam.npz',
             x=x,
             y=y,
             t_frames=t_frames,
             frames=frames,
             intensity=intensity)

if __name__ == '__main__':
    main()
