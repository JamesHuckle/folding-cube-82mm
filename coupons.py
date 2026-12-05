"""Fit-test coupons for the magnet edge joint: one short mitred edge pair per magnet clearance.

Each pair is the cube's real joint cut down to 14.9 x 14 mm: the "ring" piece holds a magnet in a round pocket, the
"block" piece holds the partner magnet in a drop-in slot and straddles the ring with its two cheeks (shear key).
Both pieces print outer face down like the real panels. Dimple count on each piece = clearance index (1, 2, 3).
"""
import numpy as np, manifold3d as mf
from modular_cube import CubeBuilder, ROOT2

MAGNET_CLEARANCES = [0.20, 0.25, 0.30]
EDGE_FRAME = np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0]], float)   # local (u, v, s) -> (x, y, z)
RING_PRINT = np.array([[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, 0]], float)   # ring piece prints with u up
BLOCK_PRINT = np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0]], float)  # block piece prints with v up
WIDTH, LENGTH = 14.9, 14.0


def dimples(count, up_axis, top, across_axis, across_at, s_at):
    """small 1.0 mm holes 0.5 mm deep in the inner face (vertical walls in print)"""
    out = []
    for i in range(count):
        d = mf.Manifold.cylinder(0.5 + 0.01, 0.5, 0.5, 24)
        pos = [0.0, 0.0, s_at + 1.8 * i]; pos[across_axis] = across_at
        d = d.rotate([0, 90, 0]) if up_axis == 0 else d.rotate([-90, 0, 0])
        pos[up_axis] = top - 0.5
        out.append(d.translate(pos))
    return mf.Manifold.batch_boolean(out, mf.OpType.Add)


def magnet_pair(clearance, index):
    """(ring piece, block piece, [magnet solids]) in the assembled edge pose."""
    b = CubeBuilder({'magnet_clearance': clearance}); t, h = b.t, b.h
    ringA = mf.Manifold.cube([t, WIDTH, LENGTH]).trim_by_plane([-1 / ROOT2, 1 / ROOT2, 0], h)    # keep v - u >= h*sqrt2
    blockB = mf.Manifold.cube([WIDTH, t, LENGTH]).trim_by_plane([1 / ROOT2, -1 / ROOT2, 0], h)   # keep u - v >= h*sqrt2
    addA, cutA, addB, cutB, magnets = b.joint_parts(EDGE_FRAME, LENGTH / 2)
    A = mf.Manifold.batch_boolean([ringA] + addA, mf.OpType.Add) - mf.Manifold.batch_boolean(cutA, mf.OpType.Add) - dimples(index + 1, 0, t, 1, 13.4, 2.0)
    B = mf.Manifold.batch_boolean([blockB] + addB, mf.OpType.Add) - mf.Manifold.batch_boolean(cutB, mf.OpType.Add) - dimples(index + 1, 1, t, 0, 13.4, 2.0)
    return A, B, list(magnets)
