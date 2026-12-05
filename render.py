"""Pictures of the real geometry (matplotlib, flat shading)."""
import os
import numpy as np, manifold3d as mf, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from modular_cube import FACES, CubeBuilder, load_original, print_pose
from make_outputs import build_all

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
    """Real depth-buffered render (pyrender under xvfb); elev/azim in degrees like matplotlib."""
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
    fig = plt.figure(figsize=size); plt.imshow(col); plt.axis('off')
    if title: plt.title(title, fontsize=13)
    plt.tight_layout(); plt.savefig(path, dpi=110); plt.close(fig)


def section(path, panels, z, zooms, title):
    fig, axs = plt.subplots(1, 1 + len(zooms), figsize=(6 * (1 + len(zooms)), 6.4))
    for k, ax in enumerate(axs):
        for f in FACES:
            cs = panels[f].slice(z)
            for poly in cs.to_polygons():
                p = np.asarray(poly)
                if len(p): ax.fill(p[:, 0], p[:, 1], color=TINT[f], ec='k', lw=0.4)
        ax.set_aspect('equal')
        if k == 0: ax.set_xlim(-2, 84); ax.set_ylim(-2, 84); ax.set_title(f'Slice at height z = {z} mm (looking down)')
        else:
            (x0, x1, y0, y1, lab) = zooms[k - 1]; ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_title(lab)
            ax.grid(True, lw=0.3)
    fig.suptitle(title, fontsize=13); plt.tight_layout(); plt.savefig(path, dpi=110); plt.close(fig)


MAGNET = (0.55, 0.55, 0.62)

if __name__ == '__main__':
    os.makedirs('pictures', exist_ok=True)
    builder, panels, whites, blacks = build_all()
    S = 82.0; dark = (0.12, 0.12, 0.12)
    simp = {f: whites[f] for f in FACES}
    mags = {f: mf.Manifold.batch_boolean([m['solid'] for m in builder.magnets if m['panel'] == f], mf.OpType.Add) for f in FACES}
    scene('pictures/1_assembled.png', [(simp[f], TINT[f]) for f in FACES] + [(blacks[f], dark) for f in FACES],
          [(-5, 87)] * 3, title='Assembled: six separate panels (tinted per panel)')
    scene('pictures/1b_assembled_back.png', [(simp[f], TINT[f]) for f in FACES] + [(blacks[f], dark) for f in FACES],
          [(-5, 87)] * 3, elev=-28, azim=128, title='Assembled, seen from below-behind (thread face = left)')
    off = 32
    ex = []
    for f in FACES:
        d = (np.array(OUT[f]) * off).tolist()
        ex += [(simp[f].translate(d), TINT[f]), (blacks[f].translate(d), dark), (mags[f].translate(d), MAGNET)]
    scene('pictures/2_exploded.png', ex, [(-40, 122)] * 3, elev=20, azim=-62,
          title='Exploded: every panel comes straight off outward (magnets grey)')
    inside = ('left', 'right', 'back', 'bottom')
    scene('pictures/3_inside.png', [(simp[f], TINT[f]) for f in inside] + [(blacks[f], dark) for f in inside] + [(mags[f], MAGNET) for f in inside],
          [(-5, 87)] * 3, elev=52, azim=-90, title='Inside, front and top removed: a magnet ring or block at the middle of each edge')
    section('pictures/4_joint_section.png', panels, 41.0,
            [(-1, 14, -1, 14, 'Left/front edge: block on left, ring on front'), (68, 83, -1, 14, 'Right/front edge')],
            'Cross-section through the middle of the edges at z = 41 mm (each colour is a separate panel)')
    # close-up of one joint: bottom (ring, pulled inward) and front (block with the slot magnet), cut away
    box = mf.Manifold.cube([20, 18, 16]).translate([31, -1, -1])
    near = [((panels[f] ^ box), TINT[f]) for f in ('bottom', 'front')] + [((m['solid'] ^ box), MAGNET) for m in builder.magnets
                                                                          if m['edge'] == ('bottom', 'front')]
    scene('pictures/5_joint_closeup.png', near, [(31, 51), (-1, 17), (-1, 15)], elev=40, azim=65, size=(8, 7),
          title='One edge joint: ring + pocket magnet on the bottom (purple),\nblock with slot magnet and two cheeks on the front (red)')
    cut = mf.Manifold.cube([10, 18, 16]).translate([31, -1, -1])
    near2 = [((panels[f] ^ cut), TINT[f]) for f in ('bottom', 'front')] + [((m['solid'] ^ cut), MAGNET) for m in builder.magnets
                                                                          if m['edge'] == ('bottom', 'front')]
    scene('pictures/5b_joint_cutaway.png', near2, [(31, 41), (-1, 17), (-1, 15)], elev=12, azim=15, size=(8, 7),
          title='Same joint cut through the magnets: 1.2 mm between them,\n0.9 mm wall in front of the slot magnet, mitre gap 0.2 mm')
    # print plate
    fig, ax = plt.subplots(figsize=(8, 8))
    order = ['left', 'bottom', 'back', 'top', 'right', 'front']
    for i, f in enumerate(order):
        x, y = 2 + (i % 3) * 85.0, 72 + (i // 3) * 87.0
        P = print_pose(f); m = panels[f].transform(P); b = np.array(m.bounding_box()); m = m.translate([x - b[0], y - b[1], -b[2]])
        for poly in m.project().to_polygons():
            p = np.asarray(poly); ax.fill(p[:, 0], p[:, 1], color=TINT[f], ec='k', lw=0.3)
        bm = blacks[f].transform(P).translate([x - b[0], y - b[1], -b[2]])
        for poly in bm.project().to_polygons():
            p = np.asarray(poly); ax.fill(p[:, 0], p[:, 1], color='k', lw=0)
        ax.text(x + 41, y + 41, f, ha='center', va='center', fontsize=10, color='crimson', weight='bold')
    ax.add_patch(plt.Rectangle((0, 0), 256, 256, fill=False, ec='gray')); ax.add_patch(plt.Rectangle((100, 25), 35, 40, fill=True, color='0.8'))
    ax.text(117, 45, 'wipe\ntower', ha='center', fontsize=8)
    ax.set_xlim(-5, 261); ax.set_ylim(-5, 261); ax.set_aspect('equal'); ax.set_title('Bambu X1C plate (256 x 256 mm), outer faces down, seen from above')
    plt.tight_layout(); plt.savefig('pictures/6_print_plate.png', dpi=100); plt.close(fig)
    # the plate as a 3D render, to show nothing hangs over
    plate = []
    for i, f in enumerate(order):
        x, y = (i % 3) * 88.0, (i // 3) * 88.0
        m = panels[f].transform(print_pose(f)); b = np.array(m.bounding_box())
        plate.append((m.translate([x - b[0], y - b[1], -b[2]]), TINT[f]))
    scene('pictures/6b_print_plate_3d.png', plate, [(-5, 260), (-5, 180), (0, 20)], elev=38, azim=-75, size=(10, 7),
          title='As printed: every joint feature rises straight up from the inner face')
    print(sorted(os.listdir('pictures')))
