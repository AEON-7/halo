Here is the complete script.

```python
import numpy as np, pymunk
sp = pymunk.Space(); sp.gravity = (0, -981); st = sp.static_body; segs = []
def seg(a, b):
    s = pymunk.Segment(st, a, b, 0.2); s.elasticity = 0.4; s.friction = 0.5; segs.append(s)
seg((0, 0), (60, 0)); seg((0, 0), (0, 130)); seg((60, 0), (60, 130))
for xd in range(6, 55, 4): seg((xd, 0), (xd, 30))
pegs = np.array([[2 + 4 * j + 2 * (i % 2), 100 - 4 * i] for i in range(12) for j in range(15 - (i % 2))])
for p in pegs:
    c = pymunk.Circle(st, 1.0, tuple(p)); c.elasticity = 0.4; c.friction = 0.5; segs.append(c)
sp.add(*segs)
rng = np.random.default_rng(42); jit = rng.uniform(-0.2, 0.2, 150); balls = []
dt = 1 / 1200; frames = []; N = 150
for step in range(int(25 * 1200)):
    t = step * dt
    while len(balls) < N and t >= 0.05 * len(balls):
        b = pymunk.Body(1, pymunk.moment_for_circle(1, 0, 0.6)); b.position = (30 + jit[len(balls)], 104); s = pymunk.Circle(b, 0.6); s.elasticity = 0.4; s.friction = 0.5; sp.add(b, s); balls.append(b)
    sp.step(dt)
    if step % 40 == 0:
        f = np.tile([30.0, 104.0], (N, 1))
        for i, b in enumerate(balls): f[i] = b.position
        frames.append(f)
F = np.array(frames); edges = np.array([0] + list(range(6, 55, 4)) + [60])
np.savez("galton.npz", pegs=pegs, peg_radius=1.0, ball_radius=0.6, frames=F, bin_edges=edges, final_counts=np.histogram(F[-1, :, 0], edges)[0])
```
