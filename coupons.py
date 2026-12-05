"""Fit-test coupon for the all-printed edge joint: a 42 mm long piece of one clipped edge, exactly as on the cube.

Receiver piece (earlier panel): one fin loop and the 45-degree ridge. Carrier piece (later panel): one fin and the
slotted clip holder. Plus two clips (one spare). Pieces print outer face down like the real panels; the clips print
lying flat. Push the clip's stem into the carrier's slot, then press the carrier onto the receiver's edge:
the fin enters the loop and the clip snaps behind the ridge. Pull the carrier straight off to undo it.
"""
import numpy as np, manifold3d as mf
from modular_cube import CubeBuilder, ROOT2, CLIP_PRINT

EDGE_FRAME = np.eye(4)[:3]                                                    # local (u, v, s) -> (x, y, z)
RECEIVER_PRINT = np.array([[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, 0]], float)  # receiver prints with u up
CARRIER_PRINT = np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0]], float)   # carrier prints with v up
WIDTH, LENGTH, CLIP_AT, FIN_AT = 11.5, 42.0, 17.0, 37.0


def coupon(overrides=None):
    """(receiver piece, carrier piece, clip, barbs) in the assembled edge pose."""
    b = CubeBuilder(overrides); t, h = b.t, b.h
    receiver = mf.Manifold.cube([t, WIDTH, LENGTH]).trim_by_plane([-1 / ROOT2, 1 / ROOT2, 0], h)   # keep v - u >= h*sqrt2
    carrier = mf.Manifold.cube([WIDTH, t, LENGTH]).trim_by_plane([1 / ROOT2, -1 / ROOT2, 0], h)    # keep u - v >= h*sqrt2
    loop, fin = b.fin_parts(EDGE_FRAME, FIN_AT)
    ridge, holder, clip, barbs = b.clip_parts(EDGE_FRAME, CLIP_AT)
    receiver = mf.Manifold.batch_boolean([receiver] + loop + ridge, mf.OpType.Add)
    carrier = mf.Manifold.batch_boolean([carrier] + fin + holder, mf.OpType.Add)
    return receiver, carrier, clip, barbs, b
