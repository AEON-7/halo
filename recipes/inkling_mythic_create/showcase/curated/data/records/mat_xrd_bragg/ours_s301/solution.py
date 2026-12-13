import json
import math

LAMBDA = 1.5406

CRYSTALS = {
    "Fe": {
        "a": 2.8665,
        "basis": [(0.0, 0.0, 0.0), (0.5, 0.5, 0.5)],
    },
    "Cu": {
        "a": 3.6149,
        "basis": [
            (0.0, 0.0, 0.0),
            (0.0, 0.5, 0.5),
            (0.5, 0.0, 0.5),
            (0.5, 0.5, 0.0),
        ],
    },
    "Si": {
        "a": 5.4309,
        "basis": [
            (0.0, 0.0, 0.0),
            (0.0, 0.5, 0.5),
            (0.5, 0.0, 0.5),
            (0.5, 0.5, 0.0),
            (0.25, 0.25, 0.25),
            (0.25, 0.75, 0.75),
            (0.75, 0.25, 0.75),
            (0.75, 0.75, 0.25),
        ],
    },
}


def structure_factor(basis, h, k, l):
    f = 0j
    for x, y, z in basis:
        phase = 2.0 * math.pi * (h * x + k * y + l * z)
        f += complex(math.cos(phase), math.sin(phase))
    return f


def compute(a, basis):
    groups = {}
    for h in range(-10, 11):
        for k in range(-10, 11):
            for l in range(-10, 11):
                n = h * h + k * k + l * l
                if n == 0:
                    continue
                d = a / math.sqrt(n)
                arg = LAMBDA / (2.0 * d)
                if abs(arg) > 1.0:
                    continue
                two_theta = math.degrees(2.0 * math.asin(arg))
                if not (20.0 <= two_theta <= 120.0):
                    continue
                f = structure_factor(basis, h, k, l)
                groups[n] = groups.get(n, 0.0) + abs(f) ** 2

    results = []
    for n, sum_f2 in groups.items():
        if abs(sum_f2) < 1e-6:
            continue
        d = a / math.sqrt(n)
        two_theta = math.degrees(2.0 * math.asin(LAMBDA / (2.0 * d)))
        theta = math.radians(two_theta / 2.0)
        lp = (1.0 + math.cos(math.radians(two_theta)) ** 2) / (
            math.sin(theta) ** 2 * math.cos(theta)
        )
        results.append({
            "N": n,
            "d": d,
            "two_theta": two_theta,
            "intensity": sum_f2 * lp,
        })

    max_intensity = max(r["intensity"] for r in results)
    out = []
    for r in results:
        out.append({
            "N": r["N"],
            "d": r["d"],
            "two_theta": r["two_theta"],
            "rel_intensity": 100.0 * r["intensity"] / max_intensity,
        })
    out.sort(key=lambda r: r["two_theta"])
    return out


data = {}
for name, spec in CRYSTALS.items():
    data[name] = compute(spec["a"], spec["basis"])

with open("xrd.json", "w") as out_file:
    json.dump(data, out_file, indent=2)
