"""Account for every support segment of a sliced cube or coupon plate (support_accounting.py).
usage: support_account.py cube|coupon <plate_1.gcode> <the sliced project .3mf>   (the plate layout of the current code)"""
import sys
sys.path.insert(0, '.')
from make_outputs import build_all, cube_plate_objects, coupon_plate_objects, part_union, thread_support_free_zone
from support_accounting import account_plate, print_account

built = build_all()
plate, thread = (cube_plate_objects(*built), thread_support_free_zone(*built[:2])) if sys.argv[1] == 'cube' else (coupon_plate_objects(), None)
print_account(account_plate(sys.argv[2], sys.argv[3], plate, part_union, thread))
