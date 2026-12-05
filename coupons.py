"""Fit-test coupons for the all-printed edge joint, cut from the cube's real edge.

Pair 1 (60 mm, one dimple): a clipped edge exactly as on the cube: receiver piece (earlier panel) with a fin loop and
the 45-degree ridge, carrier piece (later panel) with a fin and the slotted clip holder, plus one clip.
Pairs 2 and 3 (12 mm, two and three dimples): one fin and loop only, with 0.40 and 0.60 mm between the fin's top and
the loop bridge (pair 1 has the cube's 0.20 mm), in case bridge sag closes the 0.20 mm gap. The gaps are whole 0.2 mm
layers: the bridge sits in the receiver's print height, so 0.30 mm would print exactly like 0.40 mm.
Pieces print outer face down like the real panels; the clips print lying flat. Push a clip's stem into the carrier's
slot, then press the carrier onto the receiver's edge: the fin enters the loop and the clip snaps behind the ridge.
Pull the carrier straight off to undo it.
"""
import numpy as np, manifold3d as mf
from modular_cube import CubeBuilder, ROOT2, CLIP_PRINT

EDGE_FRAME = np.eye(4)[:3]                                                    # local (u, v, s) -> (x, y, z)
RECEIVER_PRINT = np.array([[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, 0]], float)  # receiver prints with u up
CARRIER_PRINT = np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0]], float)   # carrier prints with v up
WIDTH, CLIP_AT = 15.5, 24.5     # 15.5: the carrier piece holds the whole 6 mm door (holder reaches u 14.0 mm)
FIN_BRIDGE_GAPS = [0.20, 0.40, 0.60]          # whole 0.2 mm layers (0.30 would print as 0.40); pair 1, 2, 3 = 1, 2, 3 dimples
LENGTHS, FIN_AT = [60.0, 12.0, 12.0], [54.0, 6.0, 6.0]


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


def coupon(overrides=None, index=0):
    """Pair `index`: (receiver piece, carrier piece, clip or None, barbs, builder) in the assembled edge pose."""
    b = CubeBuilder(dict(overrides or {}, fin_bridge_gap=FIN_BRIDGE_GAPS[index])); t, h = b.t, b.h; length = LENGTHS[index]
    receiver = mf.Manifold.cube([t, WIDTH, length]).trim_by_plane([-1 / ROOT2, 1 / ROOT2, 0], h)   # keep v - u >= h*sqrt2
    carrier = mf.Manifold.cube([WIDTH, t, length]).trim_by_plane([1 / ROOT2, -1 / ROOT2, 0], h)    # keep u - v >= h*sqrt2
    loop, fin = b.fin_parts(EDGE_FRAME, FIN_AT[index])
    ridge, holder, clip, barbs = b.clip_parts(EDGE_FRAME, CLIP_AT) if index == 0 else ([], [], None, [])
    dimple_v = 9.5 if index == 0 else 11.0        # pairs 2-3: clear of the 12 mm coupon's loop gusset (which reaches v 9.5)
    receiver = mf.Manifold.batch_boolean([receiver] + loop + ridge, mf.OpType.Add) - dimples(index + 1, 0, t, 1, dimple_v, 1.5)
    carrier = mf.Manifold.batch_boolean([carrier] + fin + holder, mf.OpType.Add) - dimples(index + 1, 1, t, 0, 10.0, 1.5)
    return receiver, carrier, clip, barbs, b
