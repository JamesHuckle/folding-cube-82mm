"""Fit-test coupons: one short corner joint pair per clearance.
Joint pieces print exactly like the real panels (outer face down). Dimple count on each piece = clearance index."""
import numpy as np, manifold3d as mf
from modular_cube import CubeBuilder, ROOT2

JOINT_CLEARANCES = [0.10, 0.15, 0.20, 0.25]
EDGE_FRAME = np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0]], float)   # (u, v, s) -> (x, y, z)


def dimples(count, axis_up, along, across_at, s_at, top):
    out = []
    for i in range(count):
        d = mf.Manifold.cylinder(0.6 + 0.01, 0.8, 0.8, 24)
        pos = [0.0, 0.0, 0.0]; pos[along] = across_at; pos[2] = s_at + 2.4 * i
        if axis_up == 0:   # surface u = top, dimple goes into -u
            d = d.rotate([0, 90, 0]).translate([top - 0.6, pos[1], pos[2]])
        else:              # surface v = top
            d = d.rotate([-90, 0, 0]).translate([pos[0], top - 0.6, pos[2]])
        out.append(d)
    return mf.Manifold.batch_boolean(out, mf.OpType.Add)


def joint_pair(clearance, index, width=16.0, length=12.0):
    b = CubeBuilder({'clearance': clearance}); t, h = b.t, b.h
    M = EDGE_FRAME
    A = mf.Manifold.cube([t, width, length]).trim_by_plane([-1 / ROOT2, 1 / ROOT2, 0], h)
    B = mf.Manifold.cube([width, t, length]).trim_by_plane([1 / ROOT2, -1 / ROOT2, 0], h)
    neck, head = b.key_rects(); slot_neck, slot_head = b.slot_rects()
    A = mf.Manifold.batch_boolean([A, b.rail(M, 'A', 0, length), b.prism(M, b.rect(*neck[:2], *neck[2:]), 0, length),
                                   b.prism(M, b.rect(*head[:2], *head[2:]), 0, length)], mf.OpType.Add)
    B = (B + b.rail(M, 'B', 0, length)) - b.prism(M, b.rect(*slot_neck[:2], *slot_neck[2:]), -1, length + 1) \
        - b.prism(M, b.rect(*slot_head[:2], *slot_head[2:]), -1, length + 1)
    A = A - dimples(index + 1, 0, 1, 13.6, 2.4, t)
    B = B - dimples(index + 1, 1, 0, 13.6, 2.4, t)
    return A, B   # assembled pose, edge frame


A_PRINT = np.array([[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, 0]], float)   # A prints with u up
B_PRINT = np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0]], float)   # B prints with v up
