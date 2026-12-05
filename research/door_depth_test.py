"""Step 3 of James's 23:16 UTC direction: how deep must a clip-slot holder ("door") be for Bambu Studio's tree support
(supports on, default settings) to fill its slot? Writes research/door_depth_test.3mf: the coupon's clip carrier with
clip_holder_length 3.0 (current), 4, 5, 6 and 8 mm side by side. With a sliced G-code, counts support per door.
usage: door_depth_test.py                      -> writes the 3mf
       door_depth_test.py <plate_1.gcode>      -> support segments in each door"""
import sys
sys.path.insert(0, '.')
from coupons import coupon, CARRIER_PRINT
from make_outputs import write_3mf, on_plate, part_union, SUPPORTS_ON, WHITE_EXTRUDER
from support_accounting import plate_holes, account

DEPTHS, PROJECT = [3.0, 4.0, 5.0, 6.0, 8.0], 'research/door_depth_test.3mf'
objs = [(f'door_{d:.0f}mm', [('white', on_plate(coupon({'clip_holder_length': d}, 0)[1].transform(CARRIER_PRINT), 60, 40 + 35 * k), WHITE_EXTRUDER)])
        for k, d in enumerate(DEPTHS)]
if len(sys.argv) == 1:
    write_3mf(PROJECT, objs, SUPPORTS_ON); print('wrote', PROJECT)
else:
    result = account(sys.argv[1], PROJECT, plate_holes(objs, part_union))
    print(f"support segments {result['total']}, adds up {result['reconciles']}, other {result['other']}")
    print('door (slot roof z, xy) | support segments under the roof | tree base outside | top support layer z (mm)')
    for name, (inside, base, top) in result['per_hole'].items(): print(f'{name} | {inside} | {base} | {top}')
