"""Pictures of the real geometry (matplotlib, flat shading)."""
import os
import numpy as np, manifold3d as mf, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from modular_cube import FACES, CLIP_PRINT, CubeBuilder, load_original, print_pose
from make_outputs import PLATE_LAYOUT, build_all, clip_plate_positions, panel_plate_placements

TINT = {'left': (0.90, 0.62, 0.30), 'right': (0.35, 0.60, 0.90), 'front': (0.92, 0.38, 0.38),
        'back': (0.40, 0.78, 0.45), 'bottom': (0.66, 0.50, 0.90), 'top': (0.95, 0.82, 0.30)}
LIGHT = np.array([0.4, -0.6, 0.7]); LIGHT /= np.linalg.norm(LIGHT)
OUT = {'left': (-1, 0, 0), 'right': (1, 0, 0), 'front': (0, -1, 0), 'back': (0, 1, 0), 'bottom': (0, 0, -1), 'top': (0, 0, 1)}


def tris(m):
    mesh = m.to_mesh(); v = np.asarray(mesh.vert_properties)[:, :3]; f = np.asarray(mesh.tri_verts); return v[f]


def add(ax, m, colour, alpha=1.0):
    t = tris(m)
    if len(t) == 0: return
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    shade = 0.45 + 0.55 * np.clip(n @ LIGHT, 0, 1)
    cols = np.clip(np.array(colour)[None, :] * shade[:, None], 0, 1)
    pc = Poly3DCollection(t, facecolors=np.c_[cols, np.full(len(cols), alpha)], edgecolors='none'); ax.add_collection3d(pc)


def look_at(eye, target, up=(0, 0, 1)):
    eye, target, up = map(np.asarray, (eye, target, up)); f = target - eye; f = f / np.linalg.norm(f)
    r = np.cross(f, up); r /= np.linalg.norm(r); u = np.cross(r, f)
    M = np.eye(4); M[:3, 0] = r; M[:3, 1] = u; M[:3, 2] = -f; M[:3, 3] = eye; return M


def scene(path, items, lims, elev=24, azim=-58, title=None, size=(9, 9), distance=None):
    """Real depth-buffered render (pyrender under xvfb) saved as a picture; elev/azim in degrees like matplotlib."""
    col = render_rgb(items, lims, elev, azim, size, distance)
    fig = plt.figure(figsize=size); plt.imshow(col); plt.axis('off')
    if title: plt.title(title, fontsize=13)
    plt.tight_layout(); plt.savefig(path, dpi=110); plt.close(fig)


def render_rgb(items, lims, elev=24, azim=-58, size=(9, 9), distance=None):
    import pyrender, trimesh
    centre = np.array([(a + b) / 2 for a, b in lims]); span = max(b - a for a, b in lims)
    sc = pyrender.Scene(bg_color=[1, 1, 1, 1], ambient_light=[0.25, 0.25, 0.25])
    for m, c in items:
        mesh = m.to_mesh(); v = np.asarray(mesh.vert_properties)[:, :3]; f = np.asarray(mesh.tri_verts)
        if len(f) == 0: continue
        tm = trimesh.Trimesh(v, f, process=False)
        mat = pyrender.MetallicRoughnessMaterial(baseColorFactor=list(c) + [1.0], metallicFactor=0.0, roughnessFactor=0.8)
        sc.add(pyrender.Mesh.from_trimesh(tm, material=mat, smooth=False))
    e, a = np.radians(elev), np.radians(azim); d = distance or span * 2.6
    eye = centre + d * np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])
    pose = look_at(eye, centre)
    sc.add(pyrender.PerspectiveCamera(yfov=np.radians(30)), pose=pose)
    for le, la, inten in ((50, azim - 40, 2.2), (20, azim + 70, 1.0), (-40, azim + 180, 0.6)):
        le, la = np.radians(le), np.radians(la)
        sc.add(pyrender.DirectionalLight(intensity=inten), pose=look_at(centre + 100 * np.array([np.cos(le) * np.cos(la), np.cos(le) * np.sin(la), np.sin(le)]), centre))
    W, H = int(size[0] * 110), int(size[1] * 110)
    col, depth = pyrender.OffscreenRenderer(W, H).render(sc)
    col = col.copy(); col[depth == 0] = 255   # background white
    return col


def arrow(tip, direction, length=22.0, radius=1.6):
    """an arrow solid pointing along direction, its tip at tip"""
    d = np.asarray(direction, float); d /= np.linalg.norm(d)
    shaft = mf.Manifold.cylinder(length - 7, radius, radius, 32); head = mf.Manifold.cylinder(7, 2.6 * radius, 0, 32).translate([0, 0, length - 7])
    z = np.array([0, 0, 1.0]); k = np.cross(z, d); s_, c_ = np.linalg.norm(k), z @ d
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]]) / (s_ or 1)
    R = np.eye(3) + s_ * K + (1 - c_) * K @ K if s_ > 1e-9 else (np.eye(3) if c_ > 0 else np.diag([1.0, -1.0, -1.0]))   # straight down: turn over
    T = np.zeros((3, 4)); T[:, :3] = R; T[:, 3] = np.asarray(tip) - R @ [0, 0, length]
    return (shaft + head).transform(T)


def assembly_picture(path, builder, panels, whites, blacks):
    """Numbered steps drawn from the same assembly path checks.py sweeps (modular_cube.assembly_steps): parts already in
    place grey, the moving part in its colour ASSEMBLY_TRAVEL mm out along its normal, an arrow for the way it goes."""
    from modular_cube import assembly_steps, ASSEMBLY_TRAVEL, outward
    GREY, RED, dark = (0.78, 0.78, 0.78), (0.85, 0.15, 0.15), (0.12, 0.12, 0.12)
    steps = assembly_steps(panels, builder.clips)
    captions = {'bottom': 'Bottom: lay it\ndown, inside up', 'left': 'Left (tripod thread)\nstraight in', 'right': 'Right: the same',
                'back': 'Back: its clip\nclicks onto bottom', 'top': 'Top: its clip\nclicks onto back', 'front': 'Front last: 2 clips\nclick onto left, right'}
    beside = {'left': (0, 0, 1), 'right': (0, 0, 1), 'back': (0, 0, 1), 'front': (0, 0, 1), 'top': (0, -1, 0), 'bottom': (0, -1, 0)}
    cells = []
    # step 1: the clips go into their slots first (shown on the front panel), each pushed along its frame's +u
    clip_items = [(whites['front'], TINT['front']), (blacks['front'], dark)]
    for c in steps[-1]['clips']:
        u = c['frame'][:, 0]; moved = c['solid'].translate((-u * 14.0).tolist())
        mid = (np.array(moved.bounding_box()[:3]) + np.array(moved.bounding_box()[3:])) / 2
        clip_items += [(moved, CLIP), (arrow(mid + u * 13.0, u, 10, 0.9), RED)]
    cells.append(('1. Clips into slots:\n2 front, 1 back, 1 top', clip_items, [(-20, 102), (-25, 40), (-15, 97)], 30, 65))
    for i, st in enumerate(steps):
        f = st['panel']; off = st['out'] * ASSEMBLY_TRAVEL
        items = [(m, GREY) for m in st['placed']]
        items += [(whites[f].translate(off.tolist()), TINT[f]), (blacks[f].translate(off.tolist()), dark)]
        items += [(c['solid'].translate(off.tolist()), CLIP) for c in st['clips']]
        centre = np.full(3, 41.0) + st['out'] * (41.0 + ASSEMBLY_TRAVEL)
        side = np.array(beside[f], float) * 52.0   # arrow drawn beside the panel, along the path, so no panel hides it
        if i: items.append((arrow(centre + side - st['out'] * 16, -st['out'], 22, 2.0), RED))   # the first panel is just laid down
        cells.append((f'{i + 2}. ' + captions[f], items, [(-25, 107), (-25, 107), (-25, 125)], 26, -58))
    fig, axs = plt.subplots(4, 2, figsize=(10, 21))
    for ax, (cap, items, lims, el, az) in zip(axs.flat, cells):
        ax.imshow(render_rgb([x for x in items if not x[0].is_empty()], lims, el, az, size=(5, 4.4))); ax.axis('off')
        ax.set_title(cap, fontsize=24, loc='left')
    for ax in list(axs.flat)[len(cells):]: ax.axis('off')
    axs.flat[-1].text(0.02, 0.5, 'Take apart in reverse:\nfront first (coin in\nthe notch), then top,\nback, right, left.\n\nArrows: the way each\npart moves. Grey: parts\nalready in place.', fontsize=24, va='center')
    fig.suptitle('How to put the cube together', fontsize=30, weight='bold')
    plt.tight_layout(rect=[0, 0, 1, 0.97]); plt.savefig(path, dpi=100); plt.close(fig)


def filled_outline(ax, cross_section, colour, mirror_about_x=None, **style):
    """Fill a projected outline with its holes left open (the marker cells inside a black tile stay white)."""
    from matplotlib.path import Path
    from matplotlib.patches import PathPatch
    vertices, codes = [], []
    for contour in cross_section.to_polygons():
        p = np.asarray(contour, dtype=float)
        if mirror_about_x is not None: p[:, 0] = 2 * mirror_about_x - p[:, 0]
        vertices += list(p) + [p[0]]; codes += [Path.MOVETO] + [Path.LINETO] * (len(p) - 1) + [Path.CLOSEPOLY]
    ax.add_patch(PathPatch(Path(vertices, codes), facecolor=colour, **style))


def draw_plate(ax, builder, panels, blacks, placements, turned_over):
    """The X1C plate: each panel white with its real marker tiles in black and its colour as a thick border, named in its
    colour above it. turned_over flips each panel left to right about its own middle (the marker face as held in the hand)."""
    for f, (P, d) in placements.items():
        m = panels[f].transform(P).translate(d); b = np.array(m.bounding_box())
        middle = (b[0] + b[3]) / 2 if turned_over else None
        filled_outline(ax, m.project(), 'white', middle, edgecolor=TINT[f], lw=5)
        filled_outline(ax, blacks[f].transform(P).translate(d).project(), 'k', middle, lw=0)
        back_row = PLATE_LAYOUT[f][1] == 1      # names above the back row, below the front row: never over a panel
        ax.text((b[0] + b[3]) / 2, b[4] + 0.8 if back_row else b[1] - 0.8, f.upper(), ha='center',
                va='bottom' if back_row else 'top', fontsize=13, weight='bold', color=TINT[f])
    clip = builder.clip_local().transform(CLIP_PRINT); cb = np.array(clip.bounding_box())
    for x, y in clip_plate_positions(len(builder.clips) + builder.P['clip_spares']):
        filled_outline(ax, clip.translate([x - cb[0], y - cb[1], -cb[2]]).project(), CLIP, edgecolor='k', lw=0.3)
    ax.text(200, 52, '4 clips + 2 spares', ha='center', fontsize=10)
    ax.add_patch(plt.Rectangle((0, 0), 256, 256, fill=False, ec='gray')); ax.add_patch(plt.Rectangle((100, 25), 35, 40, fill=True, color='0.8'))
    ax.text(117, 45, 'wipe\ntower', ha='center', fontsize=9)
    ax.set_xlim(-5, 261); ax.set_ylim(-5, 261); ax.set_aspect('equal')
    ax.set_title('Turned over: the marker face as you hold each panel' if turned_over else
                 'On the bed, seen from above (markers face the bed)', fontsize=15)


def plate_picture(builder, panels, blacks, path='pictures/6_print_plate.png'):
    # print plate, twice: as it lies on the bed seen from above, and each panel turned over in your hand, so the panels
    # can be told apart by their markers once they are off the plate
    fig, axes = plt.subplots(1, 2, figsize=(18, 9.6))
    placements = panel_plate_placements(panels)
    for ax, turned_over in zip(axes, (False, True)):
        draw_plate(ax, builder, panels, blacks, placements, turned_over)
    ax.text(0, -18, 'Turned over = flipped left to right about its own middle, in the same place on the plate.', fontsize=10)
    plt.tight_layout(); plt.savefig(path, dpi=100); plt.close(fig)


def section(path, panels, z, zooms, title, extra=()):
    fig, axs = plt.subplots(1, 1 + len(zooms), figsize=(6 * (1 + len(zooms)), 6.4))
    for k, ax in enumerate(axs):
        zk = z if k == 0 or len(zooms[k - 1]) < 6 else zooms[k - 1][5]   # a zoom may slice at its own height
        for m, colour in [(panels[f], TINT[f]) for f in FACES] + list(extra):
            for poly in m.slice(zk).to_polygons():
                p = np.asarray(poly)
                if len(p): ax.fill(p[:, 0], p[:, 1], color=colour, ec='k', lw=0.4)
        ax.set_aspect('equal')
        if k == 0: ax.set_xlim(-2, 84); ax.set_ylim(-2, 84); ax.set_title(f'Slice at height z = {z} mm (looking down)')
        else:
            (x0, x1, y0, y1, lab) = zooms[k - 1][:5]; ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_title(lab)
            ax.grid(True, lw=0.3)
    fig.suptitle(title, fontsize=13); plt.tight_layout(rect=[0, 0, 1, 0.93]); plt.savefig(path, dpi=110); plt.close(fig)


CLIP = (0.25, 0.25, 0.28)

if __name__ == '__main__':
    os.makedirs('pictures', exist_ok=True)
    builder, panels, whites, blacks = build_all()
    S = 82.0; dark = (0.12, 0.12, 0.12)
    simp = {f: whites[f] for f in FACES}
    clips = {f: mf.Manifold.batch_boolean([c['solid'] for c in builder.clips if c['carrier'] == f], mf.OpType.Add) for f in FACES}
    scene('pictures/1_assembled.png', [(simp[f], TINT[f]) for f in FACES] + [(blacks[f], dark) for f in FACES],
          [(-5, 87)] * 3, title='Assembled: six separate panels (tinted per panel)')
    scene('pictures/1b_assembled_back.png', [(simp[f], TINT[f]) for f in FACES] + [(blacks[f], dark) for f in FACES],
          [(-5, 87)] * 3, elev=-28, azim=128, title='Assembled, seen from below-behind (thread face = left)')
    off = 32
    ex = []
    for f in FACES:
        d = (np.array(OUT[f]) * off).tolist()
        ex += [(simp[f].translate(d), TINT[f]), (blacks[f].translate(d), dark), (clips[f].translate(d), CLIP)]
    scene('pictures/2_exploded.png', ex, [(-40, 122)] * 3, elev=20, azim=-62,
          title='Exploded: every panel comes straight off outward (clips dark grey)')
    inside = ('left', 'right', 'back', 'bottom')
    scene('pictures/3_inside.png', [(simp[f], TINT[f]) for f in inside] + [(blacks[f], dark) for f in inside] + [(clips[f], CLIP) for f in inside],
          [(-5, 87)] * 3, elev=52, azim=-90, title='Inside, front and top removed: fins in loops on every edge,\nclip from back to bottom, ridges for the front clips')
    section('pictures/4_joint_section.png', panels, 41.0,
            [(-1, 14, -1, 14, 'Left/front edge: ridge on left, clip in its slot on front'), (68, 83, -1, 14, 'Right/front edge')],
            'Cross-section through the middle of the edges at z = 41 mm (each colour is a separate panel, clips dark grey)',
            extra=[(c['solid'], CLIP) for c in builder.clips])
    L = builder.joint_layout(); wall_z = 41.0 + (L['slot_half'] + L['holder_half']) / 2; post_z = 41.0 - builder.P['clip_edge_fin_offset'] + (L['window_half'] + L['post_half']) / 2
    section('pictures/4b_bridge_anchors.png', panels, 41.0,
            [(-1, 14, -1, 14, f'z = 41.0: through the clip slot\n(cap looks loose: its walls are either side)', 41.0),
             (-1, 14, -1, 14, f'z = {wall_z:.1f}: through a slot wall\n(cap joined to the front panel)', wall_z),
             (-1, 14, -1, 14, f'z = {post_z:.1f}: through a loop post\n(loop bridge joined to the left panel)', post_z)],
            'Where the bridges are anchored (left/front edge): each cap stands on a 2.0 mm wall at both ends',
            extra=[(c['solid'], CLIP) for c in builder.clips])
    # close-up of one fin joint: bottom (loop) and left (fin), cut through the fin
    box = mf.Manifold.cube([16, 12, 14]).translate([-1, 15, -1])
    scene('pictures/5_joint_closeup.png', [((panels[f] ^ box), TINT[f]) for f in ('bottom', 'left')], [(-1, 15), (15, 27), (-1, 13)],
          elev=30, azim=55, size=(8, 7), title='Fin joint, cut through the middle: 3.0 mm fin with root gusset\n(left panel, orange) in a loop: 2.0 mm posts, 3.0 mm deep bridge (bottom, purple)')
    # close-up of a clip: front (carrier, red) and left (receiver with the ridge, orange)
    cut = mf.Manifold.cube([18, 18, 54]).translate([-1, -1, 14])
    clip = [c for c in builder.clips if c['edge'] == ('left', 'front')][0]
    scene('pictures/5b_clip_closeup.png', [((panels['left'] ^ cut), TINT['left']), ((panels['front'] ^ cut), TINT['front']), (clip['solid'], CLIP)],
          [(-1, 17), (-1, 17), (14, 68)], elev=30, azim=40, size=(8, 9),
          title='Clip (dark grey) in its slot on the front panel (red); its two barbs sit\n0.2 mm behind the 45-degree ridge on the left panel (orange)')
    plate_picture(builder, panels, blacks)
    # the plate as a 3D render, to show nothing hangs over
    plate = []
    for f, (P, d) in placements.items():
        plate.append((panels[f].transform(P).translate(d), TINT[f]))
    clip = builder.clip_local().transform(CLIP_PRINT)
    for k in range(len(builder.clips) + builder.P['clip_spares']):
        b = np.array(clip.bounding_box()); plate.append((clip.translate([270 - b[0], 14 * k - b[1], -b[2]]), CLIP))
    scene('pictures/6b_print_plate_3d.png', plate, [(-5, 305), (-5, 180), (0, 20)], elev=38, azim=-75, size=(11, 7),
          title='As printed: every joint feature rises straight up from the inner face; 6 flat clips (2 spare)')
    assembly_picture('pictures/0_assembly_steps.png', builder, panels, whites, blacks)
    print(sorted(os.listdir('pictures')))
