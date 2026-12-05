"""Where the slicer puts support when supports are switched on: groups the 'Support' and 'Support interface' lines
of a sliced G-code into separate clusters (points within 1.5 mm) and prints, per cluster, the object, the plate xy
centre, the z range and the number of extrusion segments. The cube's joint holes: the loop bridges' undersides sit at
z 6.4 mm (coupon pairs 2-3: 6.6, 6.8) and the clip slots' at z 12.0 mm in print pose, so a cluster topping out just below one of those is in a hole.
usage: support_locations.py <plate_1.gcode or .gcode.3mf> <project.3mf>"""
import sys, collections
import numpy as np
sys.path.insert(0, '.')
from gcode_features import read_gcode, object_footprints, analyse

SUPPORT = ('Support', 'Support interface')
HOLE_UNDERSIDES = {'loop (fin hole)': (6.4, 6.6, 6.8), 'clip slot': (12.0,)}   # 6.6 / 6.8: coupon pairs 2-3
text = read_gcode(sys.argv[1]); fp = object_footprints(sys.argv[2])
_, _, points = analyse(text, fp, watch=SUPPORT)
segments = [p for f in SUPPORT for p in points.get(f, [])]
xy = np.array([(x, y) for _, x, y, _ in segments]); cluster = list(range(len(segments)))
def root(i):
    while cluster[i] != i: cluster[i] = cluster[cluster[i]]; i = cluster[i]
    return i
for i in range(len(segments)):                        # join every pair of segments closer than 1.5 mm in xy
    for j in np.nonzero(np.hypot(*(xy[i + 1:] - xy[i]).T) < 1.5)[0] + i + 1: cluster[root(j)] = root(i)
groups = collections.defaultdict(list)
for i, p in enumerate(segments): groups[root(i)].append(p)
print(f'{len(segments)} support segments in {len(groups)} clusters')
print('object | plate xy centre (mm) | z from-to (mm) | segments | under')
for g in sorted(groups.values(), key=lambda g: (str(g[0][0]), np.mean([p[1] for p in g]))):
    top = max(p[3] for p in g)
    under = next((name for name, zs in HOLE_UNDERSIDES.items() for z in zs if z - 0.6 <= top <= z + 0.01), 'other')
    print(f'{g[0][0]} | {np.mean([p[1] for p in g]):.1f}, {np.mean([p[2] for p in g]):.1f} | '
          f'{min(p[3] for p in g):.1f}-{top:.1f} | {len(g)} | {under}')
