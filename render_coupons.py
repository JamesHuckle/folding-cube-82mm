"""Pictures of the magnet joint fit-test coupons (assembled with magnets, and as printed)."""
import os, numpy as np
from render import scene
from coupons import magnet_pair, MAGNET_CLEARANCES, RING_PRINT, BLOCK_PRINT

RING_TINT, BLOCK_TINT, MAGNET_TINT = (0.66, 0.50, 0.90), (0.35, 0.60, 0.90), (0.55, 0.55, 0.6)

if __name__ == '__main__':
    os.makedirs('pictures', exist_ok=True)
    A, B, mags = magnet_pair(MAGNET_CLEARANCES[0], 0)
    scene('pictures/7_coupon_assembled.png', [(A, RING_TINT), (B, BLOCK_TINT)] + [(m, MAGNET_TINT) for m in mags],
          [(-1, 16), (-1, 16), (-1, 15)], elev=35, azim=40, size=(7, 7),
          title='Fit coupon: ring piece (purple) + block piece (blue), magnets grey')
    off = 14
    items = [(A, RING_TINT), (B.translate([off, off, 0]), BLOCK_TINT), (mags[0], MAGNET_TINT), (mags[1].translate([off, off, 0]), MAGNET_TINT)]
    scene('pictures/8_coupon_apart.png', items, [(-1, 30), (-1, 30), (-1, 15)], elev=40, azim=30, size=(7, 7),
          title='Coupon pulled apart: pocket magnet (left), slot magnet (right)')
    plate = []
    for i, c in enumerate(MAGNET_CLEARANCES):
        A, B, _ = magnet_pair(c, i)
        for k, (part, P, tint) in enumerate(((A, RING_PRINT, RING_TINT), (B, BLOCK_PRINT, BLOCK_TINT))):
            m = part.transform(P); b = np.array(m.bounding_box())
            plate.append((m.translate([22 * i - b[0], 24 * k - b[1], -b[2]]), tint))
    scene('pictures/9_coupon_plate.png', plate, [(-2, 62), (-2, 42), (0, 12)], elev=50, azim=-70, size=(8, 6),
          title='Coupons as printed, outer faces down\n1-3 dimples = magnet clearance 0.20 / 0.25 / 0.30 mm')
    print('wrote coupon pictures')
