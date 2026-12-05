"""Pictures of the all-printed joint fit-test coupon (assembled, pulled apart, and as printed)."""
import os, numpy as np
from render import scene
from modular_cube import CLIP_PRINT
from coupons import coupon, RECEIVER_PRINT, CARRIER_PRINT

RECEIVER_TINT, CARRIER_TINT, CLIP_TINT = (0.66, 0.50, 0.90), (0.35, 0.60, 0.90), (0.25, 0.25, 0.28)

if __name__ == '__main__':
    os.makedirs('pictures', exist_ok=True)
    receiver, carrier, clip, _, b = coupon()
    scene('pictures/7_coupon_assembled.png', [(receiver, RECEIVER_TINT), (carrier, CARRIER_TINT), (clip, CLIP_TINT)],
          [(-1, 13), (-1, 13), (-1, 43)], elev=35, azim=40, size=(7, 8),
          title='Fit coupon: receiver (purple) + carrier (blue), clip dark grey')
    off = [0, -18, 0]
    scene('pictures/8_coupon_apart.png', [(receiver, RECEIVER_TINT), (carrier.translate(off), CARRIER_TINT), (clip.translate(off), CLIP_TINT)],
          [(-1, 13), (-19, 13), (-1, 43)], elev=25, azim=-15, size=(7, 8),
          title='Carrier pulled off: loop + 45-degree ridge on the receiver,\nfin + clip in its slot on the carrier')
    plate, x = [], 0
    for i in range(3):
        receiver_i, carrier_i, clip_i, _, b_i = coupon(index=i)
        for part, T, tint in ((receiver_i, RECEIVER_PRINT, RECEIVER_TINT), (carrier_i, CARRIER_PRINT, CARRIER_TINT)):
            m = part.transform(T); bb = np.array(m.bounding_box()); plate.append((m.translate([x - bb[0], -bb[1], -bb[2]]), tint)); x += bb[3] - bb[0] + 5
        if clip_i is not None:
            c = b_i.clip_local().transform(CLIP_PRINT); bb = np.array(c.bounding_box())
            for k in range(2): plate.append((c.translate([x - bb[0], 10 * k - bb[1], -bb[2]]), CLIP_TINT))
            x += bb[3] - bb[0] + 5
    scene('pictures/9_coupon_plate.png', plate, [(-2, 160), (-2, 44), (0, 12)], elev=50, azim=-70, size=(11, 6),
          title='Coupons as printed (19 min): pair 1 clipped edge + 2 clips; pairs 2-3 fin and loop,\n0.30 / 0.40 mm above the fin; dimples 1-3 = pair number')
    print('wrote coupon pictures')
