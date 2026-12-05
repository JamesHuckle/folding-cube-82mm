"""Axial pull between two coaxial disc magnets (surface-charge model, numerical integration).

Each axially magnetised cylinder is two discs of magnetic surface charge +-M (M = Br / mu0). The axial force between
two charged discs is integrated over both faces; the four face pairs are summed. Checked against the textbook
value for one N52 6x3 mm disc on its own (about 1 kg pull on thick steel, about 0.5 kg between two magnets in contact
is wrong-ordered; we print the computed numbers and use them only relative to each other and as an estimate).

usage: magnet_force.py [diameter_mm thickness_mm Br_T] -> prints pull in newtons at several gaps
"""
import sys, numpy as np

MU0 = 4e-7 * np.pi


def disc_pair_force(R, z, M1, M2, n=120):
    """Axial force (N) between two coaxial uniformly charged discs of radius R (m), separation z (m)."""
    # nodes on each disc: rings at radius r with area weights; integrate over the angle difference analytically per ring pair
    r = (np.arange(n) + 0.5) / n * R; w = 2 * np.pi * r * (R / n)            # ring areas
    phi = (np.arange(256) + 0.5) / 256 * 2 * np.pi
    r1 = r[:, None, None]; r2 = r[None, :, None]; c = np.cos(phi)[None, None, :]
    d2 = r1 ** 2 + r2 ** 2 - 2 * r1 * r2 * c + z ** 2
    kernel = (z / d2 ** 1.5).mean(axis=2)                                     # average over relative angle
    return MU0 / (4 * np.pi) * M1 * M2 * (w[:, None] * w[None, :] * kernel).sum()


def pull(diameter_mm, thickness_mm, gap_mm, Br=1.44):
    """Attraction (N) between two identical magnets, facing opposite poles, gap between their faces."""
    R, t, g = diameter_mm / 2000, thickness_mm / 1000, gap_mm / 1000
    M = Br / MU0
    # magnet 1 faces at z=0 (-) and z=t (+); magnet 2 faces at z=t+g (-) and z=2t+g (+): N of 1 faces S of 2
    faces1 = [(0.0, -M), (t, +M)]; faces2 = [(t + g, -M), (2 * t + g, +M)]
    F = 0.0
    for z1, s1 in faces1:
        for z2, s2 in faces2:
            F += disc_pair_force(R, z2 - z1, s1, s2)
    return -F   # positive = attraction


if __name__ == '__main__':
    d, t = (float(sys.argv[1]), float(sys.argv[2])) if len(sys.argv) > 2 else (6.0, 3.0)
    Br = float(sys.argv[3]) if len(sys.argv) > 3 else 1.44
    for g in (0.1, 0.5, 1.0, 1.2, 1.5, 2.0, 3.0):
        f = pull(d, t, g, Br)
        print(f'{d:g}x{t:g} mm, Br {Br} T, gap {g:.1f} mm: pull {f:.2f} N ({f / 9.81 * 1000:.0f} g)')
