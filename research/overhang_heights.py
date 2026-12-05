"""Where the slicer's 'Overhang wall' and 'Bridge' lines sit: per object and z height, number of extrusion segments."""
import sys, collections
sys.path.insert(0, '.')
from gcode_features import read_gcode, object_footprints, analyse
text = read_gcode(sys.argv[1]); fp = object_footprints(sys.argv[2])
_, _, points = analyse(text, fp)
for feature in ('Overhang wall', 'Bridge'):
    rows = collections.Counter((o, round(z, 2)) for o, x, y, z in points.get(feature, []) if z > 3.01)
    print(f'{feature} above z 3.0 mm:')
    for (o, z), n in sorted(rows.items(), key=lambda r: (str(r[0][0]), r[0][1])): print(f'  {o}: z {z} mm, {n} segments')
