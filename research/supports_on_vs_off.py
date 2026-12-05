"""One fin loop of the bottom panel as Bambu Studio prints it, supports off (as shipped) beside supports on:
every extrusion segment within 7 mm of the loop, support in red. Shows where the 'cups' in a supports-on slice come from.
usage: supports_on_vs_off.py <supports-off plate_1.gcode> <supports-on plate_1.gcode> <project.3mf> <out.png>"""
import sys
import numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
sys.path.insert(0, '.')
from gcode_features import read_gcode, object_footprints, analyse

FEATURES = ('Outer wall', 'Inner wall', 'Overhang wall', 'Bridge', 'Internal solid infill', 'Sparse infill', 'Top surface',
            'Gap infill', 'Floating vertical shell', 'Support', 'Support interface')
LOOP_XY, HALF = (93.6, 124.5), 7.0              # bottom panel loop, plate mm (from support_locations.py)
off_path, on_path, project, out = sys.argv[1:5]
footprints = object_footprints(project)
fig, axes = plt.subplots(1, 2, figsize=(11, 5.5), sharey=True)
for ax, (path, title) in zip(axes, [(off_path, 'Supports off (as shipped):\nbridged, the hole stays empty'),
                                    (on_path, 'Supports on:\ntree support fills the hole')]):
    _, _, points = analyse(read_gcode(path), footprints, watch=FEATURES)
    for feature, colour, size, label in [(f, '#9a9a9a', 3, None) for f in FEATURES if not f.startswith('Support')] + \
            [('Support', '#d62728', 14, 'support'), ('Support interface', '#ff7f0e', 14, 'support interface')]:
        p = np.array([(y, z) for _, x, y, z in points.get(feature, [])
                      if abs(x - LOOP_XY[0]) < HALF and abs(y - LOOP_XY[1]) < HALF and 2.6 < z < 10.5]).reshape(-1, 2)
        if len(p): ax.scatter(*p.T, s=size, c=colour, label=f'{label} ({len(p)} segments)' if label else None)
    ax.set_title(title, fontsize=14); ax.set_xlabel('along the edge (plate y, mm)', fontsize=12)
    ax.axhline(6.4, color='#1f77b4', lw=1, ls='--', label='bridge underside, z 6.4 mm'); ax.legend(loc='upper center', bbox_to_anchor=(0.5, -0.13), fontsize=10)
axes[0].set_ylabel('height above the plate (mm)', fontsize=12)
fig.suptitle('One fin loop (bottom panel), side view, sliced by Bambu Studio. Grey: plastic. Red: support', fontsize=13)
fig.tight_layout(); fig.savefig(out, dpi=110)
print('wrote', out)
