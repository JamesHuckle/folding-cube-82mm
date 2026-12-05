"""Fit-test coupons: one short corner joint pair per clearance, and one front-key (push in, slide 8 mm, wedge) pair per wedge strength.
Joint pieces print exactly like the real panels (outer face down). Dimple count on each piece = clearance index."""
import numpy as np, manifold3d as mf
from old_design.modular_cube_t_keys import CubeBuilder, ROOT2

JOINT_CLEARANCES = [0.10, 0.15, 0.20, 0.25]
WEDGE_INTERFERENCES = [0.04, 0.08, 0.12]   # front key press per side at the end of the slide (0.08 is the cube default)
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


def corner_slabs(b, width, length):
    A = mf.Manifold.cube([b.t, width, length]).trim_by_plane([-1 / ROOT2, 1 / ROOT2, 0], b.h)
    B = mf.Manifold.cube([width, b.t, length]).trim_by_plane([1 / ROOT2, -1 / ROOT2, 0], b.h)
    return A + b.rail(EDGE_FRAME, 'A', 0, length), B + b.rail(EDGE_FRAME, 'B', 0, length)


def joint_pair(clearance, index, width=16.0, length=12.0):
    b = CubeBuilder({'clearance': clearance}); t, h = b.t, b.h
    M = EDGE_FRAME
    A, B = corner_slabs(b, width, length)
    neck, head = b.key_rects(); slot_neck, slot_head = b.slot_rects()
    A = mf.Manifold.batch_boolean([A, b.prism(M, b.rect(*neck[:2], *neck[2:]), 0, length),
                                   b.prism(M, b.rect(*head[:2], *head[2:]), 0, length)], mf.OpType.Add)
    B = B - b.prism(M, b.rect(*slot_neck[:2], *slot_neck[2:]), -1, length + 1) \
        - b.prism(M, b.rect(*slot_head[:2], *slot_head[2:]), -1, length + 1)
    A = A - dimples(index + 1, 0, 1, 13.6, 2.4, t)
    B = B - dimples(index + 1, 1, 0, 13.6, 2.4, t)
    return A, B   # assembled pose, edge frame


A_PRINT = np.array([[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, 0]], float)   # A prints with u up
B_PRINT = np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0]], float)   # B prints with v up


def front_key_pair(wedge_interference, index, wedge=True, width=16.0, length=22.0, seat=2.0):
    """Same geometry as the front panel's joint: push A in along +u 8 mm above the seat, then slide down 8 mm.
    The blind end of the slot stands in for the bottom panel's mitre as the stop."""
    b = CubeBuilder({'key_wedge_interference': wedge_interference}, wedge=wedge)
    A, B = corner_slabs(b, width, length)
    keys, cuts = b.bayonet_parts(EDGE_FRAME, [seat], seat - b.c)
    A = mf.Manifold.batch_boolean([A] + keys, mf.OpType.Add)
    B = B - mf.Manifold.batch_boolean(cuts, mf.OpType.Add)
    A = A - dimples(index + 1, 0, 1, 13.6, 12.0, b.t)
    B = B - dimples(index + 1, 1, 0, 13.6, 12.0, b.t)
    return A, B

