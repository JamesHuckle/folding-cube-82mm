"""Pictures for the supports-on cube, drawn from the real G-code and model:
  pictures/12_door_support_before_after.png  one clip-slot holder ("door") of the top panel, 3 mm deep (19edd39, no support)
                                             beside 6 mm deep (now, support in the slot), at an angle like Bambu Studio's view
  pictures/13_plate_supports.png             the whole plate from above, every support line in red
  pictures/14_thread_roof_section.png        section through the tripod thread's axis: flat ceiling (before) and pointed roof"""
import sys
import numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from mpl_toolkits.mplot3d.art3d import Line3DCollection
sys.path.insert(0, '.')
from gcode_features import read_gcode, object_footprints, analyse
from modular_cube import CubeBuilder, ORIGINAL_BOSS_CENTRE, ORIGINAL_FACE_CENTRES, face_local_to_assembly, invert_affine, load_original, thread_roof_geometry, PARAMETERS
from make_outputs import build_all, cube_plate_objects, part_union
from support_accounting import plate_holes
from printability import _layer_polygons

MODEL = ('Outer wall', 'Inner wall', 'Overhang wall', 'Bridge', 'Internal solid infill', 'Sparse infill', 'Top surface', 'Bottom surface',
         'Gap infill', 'Floating vertical shell')
SUPPORT = ('Support', 'Support interface')
NOW = ('sliced/printed_cube_82mm/printed_cube_82mm.gcode.3mf', 'out/printed_cube_82mm.3mf')
BEFORE = ('research/supports_on_19edd39.gcode.3mf', 'research/supports_on_19edd39.3mf')


def segments(gcode, project, features):
    _, _, pts = analyse(read_gcode(gcode), object_footprints(project), watch=features, ends=True)
    return {f: np.array([p[1:] for p in pts.get(f, [])]).reshape(-1, 5) for f in features}


def door_xy(plate):
    """plate xy of the top panel's clip-slot holder (its bridge at z 12)"""
    return next(np.array(poly.centroid.coords[0]) for name, poly, z in plate_holes(plate, part_union) if name.startswith('top') and z > 10)


def door_picture(out):
    fig = plt.figure(figsize=(12, 6.2))
    for k, ((gcode, project), overrides, title) in enumerate([(BEFORE, dict(clip_holder_length=3.0), 'Before: 3 mm door, slot left empty'),
                                                              (NOW, {}, 'Now: 6 mm door, support fills the slot')]):
        builder = CubeBuilder(overrides); panels, whites, blacks = builder.build(*load_original())
        cx, cy = door_xy(cube_plate_objects(builder, panels, whites, blacks))
        segs = segments(gcode, project, MODEL + SUPPORT)
        ax = fig.add_subplot(1, 2, k + 1, projection='3d')
        for features, colour, width in ((MODEL, '#a8a8a8', 0.6), (SUPPORT, '#d62728', 1.6)):
            s = np.vstack([segs[f] for f in features])
            s = s[(np.abs(s[:, 0] - cx) < 9) & (np.abs(s[:, 1] - cy) < 9) & (np.abs(s[:, 2] - cx) < 9) & (np.abs(s[:, 3] - cy) < 9) & (s[:, 4] > 2.9)]
            lines = [[(a, b, z), (c, d, z)] for a, b, c, d, z in s]
            if lines: ax.add_collection3d(Line3DCollection(lines, colors=colour, linewidths=width))
            if features == SUPPORT: ax.text2D(0.02, 0.02, f'support lines in view: {len(lines)}', transform=ax.transAxes, fontsize=12, color=colour)
        ax.set_xlim(cx - 9, cx + 9); ax.set_ylim(cy - 9, cy + 9); ax.set_zlim(3, 16); ax.set_box_aspect((1, 1, 0.75))
        ax.view_init(elev=22, azim=-35); ax.set_title(title, fontsize=15); ax.set_axis_off()
    fig.suptitle('Top panel clip-slot holder, as sliced by Bambu Studio with supports on (red: support)', fontsize=14)
    fig.tight_layout(rect=[0, 0, 1, 0.93]); fig.savefig(out, dpi=110); plt.close(fig); print('wrote', out)


def plate_picture(out):
    segs = segments(*NOW, MODEL + SUPPORT)
    fig, ax = plt.subplots(figsize=(10, 10))
    walls = segs['Outer wall'][segs['Outer wall'][:, 4] <= 0.21]
    ax.add_collection(LineCollection([[(a, b), (c, d)] for a, b, c, d, _ in walls], colors='#9a9a9a', linewidths=0.5))
    sup = np.vstack([segs[f] for f in SUPPORT])
    ax.add_collection(LineCollection([[(a, b), (c, d)] for a, b, c, d, _ in sup], colors='#d62728', linewidths=1.2))
    ax.set_xlim(0, 256); ax.set_ylim(0, 256); ax.set_aspect('equal'); ax.set_xlabel('plate x (mm)'); ax.set_ylabel('plate y (mm)')
    ax.set_title(f'Whole plate from above: every support line in red ({len(sup)} segments)\n24 fin loops, 4 clip-slot doors, nothing in the tripod thread', fontsize=13)
    fig.tight_layout(); fig.savefig(out, dpi=110); plt.close(fig); print('wrote', out)


def thread_picture(out):
    bx, by = ORIGINAL_BOSS_CENTRE; cx, cy = ORIGINAL_FACE_CENTRES['A']; x0, y0 = bx - (cx - 41.0), by - (cy - 41.0)
    turn = np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0]], float)     # (x, y, z) -> (x, -z, y): the plane y = y0 becomes z = y0
    fig, axes = plt.subplots(1, 2, figsize=(11, 5.8), sharey=True)
    for ax, (overrides, title) in zip(axes, [(dict(thread_pointed_roof=False), 'Before: flat ceiling at 10.0 mm\n(prints as an unsupported flat roof)'),
                                             ({}, 'Now: pointed roof, sides 60 deg from flat\n(prints without support)')]):
        builder = CubeBuilder(overrides); left = builder.build(*load_original())[0]['left']
        local = left.transform(invert_affine(face_local_to_assembly('A', 82.0)))
        shape = _layer_polygons(local.transform(turn), y0)
        for g in (shape.geoms if hasattr(shape, 'geoms') else [shape]):
            xs, ys = g.exterior.xy; ax.fill(np.array(xs) - x0, -np.array(ys), color='#c9c9c9', ec='#555555', lw=0.6)
            for hole in g.interiors: hx, hy = hole.xy; ax.fill(np.array(hx) - x0, -np.array(hy), color='white', ec='#555555', lw=0.6)
        ax.set_xlim(-14, 14); ax.set_ylim(-0.5, 22); ax.set_aspect('equal'); ax.set_title(title, fontsize=13)
        ax.set_xlabel('across the thread (mm)'); ax.axhline(PARAMETERS['thread_roof_start'], color='#1f77b4', ls='--', lw=1)
    h, tip, top = thread_roof_geometry(PARAMETERS)
    axes[0].set_ylabel('height above the outer face, as printed (mm)')
    axes[1].annotate(f'tip {tip:.1f} mm, {top - tip:.1f} mm solid above', (0, tip), (-13.5, 20.3), fontsize=11, arrowprops=dict(arrowstyle='->'))
    axes[0].text(-13.5, 20.3, 'thread 1.6-10.0 mm: the same in both', fontsize=11)
    fig.suptitle('Tripod thread, cut through its axis (blue dashes: 10.0 mm, where the roof starts)', fontsize=13)
    fig.tight_layout(); fig.savefig(out, dpi=110); plt.close(fig); print('wrote', out)


if __name__ == '__main__':
    door_picture('pictures/12_door_support_before_after.png')
    plate_picture('pictures/13_plate_supports.png')
    thread_picture('pictures/14_thread_roof_section.png')
