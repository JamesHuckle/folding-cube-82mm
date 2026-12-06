"""Pictures for the step-by-step assembly guide in the README: a parts sheet, one picture per step (the part being added
in its own colour, every panel named, and beside it that panel's marker face as you see it on the cube), a labelled
exploded view and how a clip clicks in. Drawn from the same geometry and assembly path that checks.py checks."""
import os
import numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from modular_cube import FACES, CLIP_PRINT, ASSEMBLY_TRAVEL, assembly_steps, invert_affine, outward, print_pose
from make_outputs import build_all
from render import TINT, CLIP, arrow, render_rgb, project_to_pixels, filled_outline

OUT_DIR = 'pictures/assembly'
COLOUR_NAME = {'left': 'orange', 'right': 'blue', 'front': 'red', 'back': 'green', 'bottom': 'purple', 'top': 'yellow'}
NOTE = {'left': ', tripod thread', 'front': ', coin notch'}
DARK, RED, MARKER_GREY = (0.12, 0.12, 0.12), (0.85, 0.15, 0.15), (0.55, 0.55, 0.55)
# which way is up when you look straight at a panel's outer face: the cube's top for the four sides; tip the cube
# towards you to see the top (its back edge is then up) and away from you to see the bottom (its front edge is then up)
VIEW_UP = {'left': (0, 0, 1), 'right': (0, 0, 1), 'front': (0, 0, 1), 'back': (0, 0, 1), 'top': (0, 1, 0), 'bottom': (0, -1, 0)}
STEP_VIEW = dict(lims=[(-25, 107), (-25, 107), (-25, 125)], elev=38, azim=-58)
RENDER_SIZE = (8, 7)


def name(f):
    return f'{f.upper()} ({COLOUR_NAME[f]}{NOTE.get(f, "")})'


def light(colour):
    return tuple(0.55 * np.asarray(colour) + 0.45)


def tag(ax, xy, text, colour, size=15):
    ax.text(*xy, text, ha='center', va='center', fontsize=size, weight='bold', color='black',
            bbox=dict(boxstyle='round,pad=0.3', fc=colour, ec='black', lw=1, alpha=0.93))


def draw_3d(ax, items, labels, lims, elev, azim):
    """render items [(manifold, colour)] and put each label [(candidate 3D points, text, colour)] on the first of its
    points that is not hidden behind another part (depth buffer, 6 mm slack: a 3 mm panel seen at a slant); a label with none visible is left out"""
    picture, depth = render_rgb([x for x in items if not x[0].is_empty()], lims, elev, azim, size=RENDER_SIZE, with_depth=True)
    ax.imshow(picture)
    for points, text, colour in labels:
        pixels, distances = project_to_pixels(points, lims, elev, azim, RENDER_SIZE, with_distance=True)
        for (x, y), d in zip(pixels, distances):
            seen = depth[min(int(y), depth.shape[0] - 1), min(int(x), depth.shape[1] - 1)]
            if seen == 0 or seen > d - 6.0:
                tag(ax, (x, y), text, colour); break
    ax.axis('off')


def panel_points(f, shift=(0, 0, 0)):
    """points in the middle of panel f's thickness, its centre first, then further out: where its label may go"""
    n = outward(f); a, b = (np.eye(3)[i] for i in range(3) if n[i] == 0)
    offsets = sorted(((i, j) for i in (0, -18, 18, -30, 30) for j in (0, -18, 18, -30, 30)), key=lambda o: o[0] ** 2 + o[1] ** 2)
    return [np.full(3, 41.0) + n * 39.5 + np.asarray(shift) + i * a + j * b for i, j in offsets]


def lims_around(meshes, margin=8.0):
    b = np.array([m.bounding_box() for m in meshes]); return list(zip(b[:, :3].min(0) - margin, b[:, 3:].max(0) + margin))


def marker_face(ax, f, panels, blacks, title=True):
    """the panel's outer face, straight on from outside the cube, with the neighbouring panel named at each edge"""
    n = outward(f); up = np.array(VIEW_UP[f], float); right = np.cross(up, n)
    M = np.zeros((3, 4)); M[:, :3] = [right, up, n]
    filled_outline(ax, panels[f].transform(M).project(), 'white', edgecolor=TINT[f], lw=7)
    filled_outline(ax, blacks[f].transform(M).project(), 'k', lw=0)
    b = np.array(panels[f].transform(M).bounding_box()); cx, cy, half = (b[0] + b[3]) / 2, (b[1] + b[4]) / 2, (b[3] - b[0]) / 2
    for direction, dx, dy, turn in ((up, 0, 1, 0), (-up, 0, -1, 0), (right, 1, 0, -90), (-right, -1, 0, 90)):
        g = next(k for k in FACES if np.allclose(outward(k), direction))
        ax.text(cx + dx * (half + 7), cy + dy * (half + 7), f'{g} edge', rotation=turn, ha='center', va='center',
                fontsize=11, color='0.3')
    ax.set_xlim(cx - half - 13, cx + half + 13); ax.set_ylim(cy - half - 13, cy + half + 13); ax.set_aspect('equal'); ax.axis('off')
    if title: ax.set_title(f'{f.upper()} from outside:\nmatch these markers', fontsize=15)


def step_figure(path, heading, draw_left, f, panels, blacks):
    fig, (ax3, axm) = plt.subplots(1, 2, figsize=(15, 7.2), gridspec_kw=dict(width_ratios=[1.45, 1]))
    draw_left(ax3); marker_face(axm, f, panels, blacks)
    fig.suptitle(heading, fontsize=21, weight='bold', x=0.02, ha='left')
    plt.tight_layout(rect=[0, 0, 1, 0.93]); plt.savefig(path, dpi=90); plt.close(fig)


def inner_side_items(f, panels_or_whites, blacks):
    """the panel lying outer face down (inner face up), as it comes off the plate"""
    P = print_pose(f); return P, [(panels_or_whites[f].transform(P), TINT[f]), (blacks[f].transform(P), DARK)]


def clip_step(path, heading, f, builder, whites, panels, blacks):
    """the clips this panel carries, held 14 mm out of their doors, each with an arrow the way it is pushed in"""
    P, items = inner_side_items(f, whites, blacks); R = P[:, :3]; labels = []
    for c in (c for c in builder.clips if c['carrier'] == f):
        u = R @ c['frame'][:, 0]; moved = c['solid'].transform(P).translate((-u * 14.0).tolist())
        b = np.array(moved.bounding_box()); mid = (b[:3] + b[3:]) / 2
        items += [(moved, CLIP), (arrow(mid + u * 13.0, u, 10, 0.9), RED)]
        labels.append(([mid - u * 9.0], 'clip', (0.75, 0.75, 0.78)))
        L = builder.joint_layout(); door = (L['holder_u0'] + L['holder_u1']) / 2, (L['slot_v0'] + L['slot_v1']) / 2, c['s']
        M = c['frame']; labels.append(([R @ (M[:, :3] @ door + M[:, 3]) + P[:, 3] + [0, 0, 9]], 'door', TINT[f]))
    b = np.array(items[0][0].bounding_box()); labels.append(([(b[:3] + b[3:]) / 2 + [0, 0, 8]], f.upper(), TINT[f]))
    lims = lims_around([m for m, _ in items], 10)
    step_figure(path, heading, lambda ax: draw_3d(ax, items, labels, lims, 50, -62), f, panels, blacks)


def panel_step(path, heading, st, builder, whites, panels, blacks):
    """panels already on in a light tint, the panel going on in full colour 20 mm out with an arrow; every panel named"""
    f = st['panel']; off = st['out'] * ASSEMBLY_TRAVEL; items, labels = [], []
    for g in st['earlier']:
        items += [(whites[g], light(TINT[g])), (blacks[g], MARKER_GREY)]
        labels.append((panel_points(g), g.upper(), light(TINT[g])))
    items += [(c['solid'], CLIP) for c in builder.clips if c['carrier'] in st['earlier']]
    items += [(whites[f].translate(off.tolist()), TINT[f]), (blacks[f].translate(off.tolist()), DARK)]
    items += [(c['solid'].translate(off.tolist()), CLIP) for c in st['clips']]
    centre = np.full(3, 41.0) + st['out'] * (41.0 + ASSEMBLY_TRAVEL)
    if st['earlier']:
        beside = np.array((0, -1, 0) if f in ('top', 'bottom') else (0, 0, 1), float) * 52.0   # beside the panel, never hidden
        items.append((arrow(centre + beside - st['out'] * 16, -st['out'], 30, 2.4), RED))
    labels.append((panel_points(f, off), f.upper(), TINT[f]))
    step_figure(path, heading, lambda ax: draw_3d(ax, items, labels, **STEP_VIEW), f, panels, blacks)


def parts_sheet(path, builder, whites, panels, blacks):
    """every part: each panel's inside (as it lies off the plate) beside its outside (the markers), and the clip"""
    order = ['bottom', 'left', 'right', 'back', 'top', 'front']
    fig, axs = plt.subplots(4, 4, figsize=(18, 19), gridspec_kw=dict(width_ratios=[1.15, 1, 1.15, 1], height_ratios=[1, 1, 1, 0.6]))
    for k, f in enumerate(order):
        a3, am = axs[k // 2, 2 * (k % 2)], axs[k // 2, 2 * (k % 2) + 1]
        _, items = inner_side_items(f, whites, blacks)
        a3.imshow(render_rgb(items, lims_around([items[0][0]], 1), 55, -62, size=(5, 5))); a3.axis('off')
        a3.set_title(f'{name(f)}\ninside: fins, loops' + (', clip door' if any(c["carrier"] == f for c in builder.clips) else ''),
                     fontsize=14, color='black', loc='left', weight='bold')
        marker_face(am, f, panels, blacks, title=False); am.set_title('outside (markers)', fontsize=14)
    clip = builder.clip_local().transform(CLIP_PRINT)
    a = axs[3, 0]; a.imshow(render_rgb([(clip, CLIP)], lims_around([clip], 3), 60, -80, size=(5, 5))); a.axis('off')
    a.set_title('CLIP (dark grey): 4 used + 2 spares', fontsize=14, loc='left', weight='bold')
    for a in axs[3, 1:]: a.axis('off')
    axs[3, 1].text(0.0, 0.5, 'In this guide each panel has its own colour.\nThe printed panels are all white with black\nmarkers: '
                   'tell them apart by the markers\non the outside (right of each pair).\n\nEach panel\'s neighbours are named round its\n'
                   'edges, so you can turn it the right way up.', fontsize=15, va='center')
    fig.suptitle('The parts: 6 panels and 4 clips (+ 2 spare clips)', fontsize=26, weight='bold')
    plt.tight_layout(rect=[0, 0, 1, 0.97]); plt.savefig(path, dpi=80); plt.close(fig)


def exploded(path, builder, whites, blacks):
    gap, items, labels = 32.0, [], []
    for f in FACES:
        d = outward(f) * gap
        items += [(whites[f].translate(d.tolist()), TINT[f]), (blacks[f].translate(d.tolist()), DARK)]
        items += [(c['solid'].translate(d.tolist()), CLIP) for c in builder.clips if c['carrier'] == f]
        labels.append((panel_points(f, outward(f) * gap), f.upper(), TINT[f]))
    lims = [(-42, 124)] * 3
    fig, axs = plt.subplots(1, 2, figsize=(18, 8.6))
    for ax, (elev, azim, title) in zip(axs, ((22, -58, 'From the front, right and top'), (-22, 122, 'From the back, left and bottom'))):
        draw_3d(ax, items, labels, lims, elev, azim); ax.set_title(title, fontsize=17)
    fig.suptitle('Exploded: every panel comes straight off outward (clips dark grey)', fontsize=21, weight='bold')
    plt.tight_layout(rect=[0, 0, 1, 0.94]); plt.savefig(path, dpi=80); plt.close(fig)


def clip_mechanism(path, builder, panels):
    """The front-left clip: seen from inside the cube (the T in its door), then cut across the edge through a barb as the
    front goes on: before the ridge, on top of it (the arm bent 0.7 mm), and clicked in behind it."""
    L, t, H, w = builder.joint_layout(), builder.t, builder.P['ridge_height'], builder.P['ridge_top_width']
    c = next(c for c in builder.clips if c['edge'] == ('left', 'front')); sc = c['s']; to_local = invert_affine(c['frame'])
    local = {k: m.transform(to_local) for k, m in (('left', panels['left']), ('front', panels['front']), ('clip', c['solid']))}
    colours = {'left': TINT['left'], 'front': TINT['front'], 'clip': CLIP}
    fig = plt.figure(figsize=(18, 13)); grid = fig.add_gridspec(2, 3, height_ratios=[1, 1.05])
    # 1. seen from inside the cube: cut through the middle of the clip's thickness; x along the edge, y away from it
    ax = fig.add_subplot(grid[0, :]); v_mid = (L['clip_v0'] + L['clip_v1']) / 2
    to_s_u_v = np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0]], float)
    for k in ('left', 'front', 'clip'):
        filled_outline(ax, local[k].transform(to_s_u_v).slice(v_mid), colours[k], edgecolor='k', lw=0.6)
    notes = [((sc, (L['holder_u1'] + L['stem_u1']) / 2), (sc - 9, 17.5), 'stem: push it into the door'),
             ((sc + L['slot_half'] + 1, (L['holder_u0'] + L['holder_u1']) / 2), (sc + 9, 17.5), 'door on the FRONT panel'),
             ((sc + 12, (L['arm_u0'] + L['arm_u1']) / 2), (sc + 12, 11), 'arm: bends 0.7 mm as it clicks'),
             ((sc + (L['barb_s0'] + L['barb_s1']) / 2, (L['barb_u'] + L['arm_u0']) / 2), (sc + 24, 8), 'barb'),
             ((sc - 18, 1.5), (sc - 24, 8), 'LEFT panel (its ridge runs\nunder the arms, in front of this cut)')]
    for xy, text_xy, text in notes:
        ax.annotate(text, xy, text_xy, fontsize=13, ha='center', arrowprops=dict(arrowstyle='->', lw=1.2))
    ax.set_xlim(sc - 30, sc + 30); ax.set_ylim(-1.5, 20); ax.set_aspect('equal'); ax.axis('off')
    ax.set_title('1. The clip in its door, seen from inside the cube (FRONT panel red, LEFT panel orange, clip dark grey)', fontsize=15, loc='left')
    # 2-4. cut across the edge through one barb as the front panel goes on (it moves up the page)
    s_barb = sc + (L['barb_s0'] + L['barb_s1']) / 2
    ridge_top_v = L['ridge_v0'] + H + w / 2
    frames = [(11.0, 0.0, '2. Front on its way in:\nthe barb meets the ridge\'s 45-degree slope'),
              ((L['clip_v0'] + L['clip_v1']) / 2 - ridge_top_v, L['barb_deflection'], '3. Pushing: the slope lifts\nthe barb 0.7 mm (the arm bends)'),
              (0.0, 0.0, '4. Click: the barb drops behind\nthe ridge; nothing is bent now')]
    for col, (k, lift, title) in enumerate(frames):
        ax = fig.add_subplot(grid[1, col])
        filled_outline(ax, local['left'].slice(s_barb), colours['left'], edgecolor='k', lw=0.6)
        filled_outline(ax, local['front'].translate([0, -k, 0]).slice(s_barb), colours['front'], edgecolor='k', lw=0.6)
        filled_outline(ax, local['clip'].translate([lift, -k, 0]).slice(s_barb), CLIP, edgecolor='k', lw=0.6)
        if col == 0:
            ax.annotate('ridge on the\nLEFT panel', (t + H / 2, L['ridge_v0'] + H + w / 2), (8.5, 13.5), fontsize=12, ha='center',
                        arrowprops=dict(arrowstyle='->', lw=1.2))
            ax.annotate('barb (the end of an arm)', (L['barb_u'] + 0.5, (L['clip_v0'] + L['clip_v1']) / 2 - k), (9, -8), fontsize=12, ha='center',
                        arrowprops=dict(arrowstyle='->', lw=1.2))
        ax.set_xlim(-1.5, 17); ax.set_ylim(-12, 16); ax.set_aspect('equal'); ax.axis('off'); ax.set_title(title, fontsize=14, loc='left')
    fig.suptitle('How a clip holds a panel on', fontsize=24, weight='bold')
    fig.text(0.5, 0.49, 'Below: cut across the left/front edge through one barb, as the FRONT panel (red) is pushed on (it moves up the page)',
             ha='center', fontsize=15)
    plt.tight_layout(rect=[0, 0, 1, 0.95]); plt.savefig(path, dpi=80); plt.close(fig)


STEP_TEXT = {'bottom': 'Lay the BOTTOM down, inside up', 'left': 'LEFT on from the side: its fins slide into the BOTTOM\'s loops',
             'right': 'RIGHT on from the side: its fins slide into the BOTTOM\'s loops',
             'back': 'BACK on: fins into 3 panels, its clip clicks onto the BOTTOM',
             'top': 'TOP on: fins into 3 panels, its clip clicks onto the BACK',
             'front': 'FRONT on: fins into 4 panels, 2 clips click onto LEFT and RIGHT'}
CLIP_TEXT = {'back': 'Push 1 clip into the BACK\'s door', 'top': 'Push 1 clip into the TOP\'s door',
             'front': 'Push 2 clips into the FRONT\'s doors'}


def guide_pictures(builder, panels, whites, blacks):
    """every picture of the guide, numbered in the order you do them; returns their paths"""
    os.makedirs(OUT_DIR, exist_ok=True); paths = [f'{OUT_DIR}/0_parts.png', f'{OUT_DIR}/0b_exploded.png', f'{OUT_DIR}/0c_how_a_clip_holds.png']
    parts_sheet(paths[0], builder, whites, panels, blacks); exploded(paths[1], builder, whites, blacks); clip_mechanism(paths[2], builder, panels)
    number = 1
    for st in assembly_steps(panels, builder.clips):
        f = st['panel']
        if st['clips']:
            path = f'{OUT_DIR}/{number}_{f}_clip.png'; paths.append(path)
            clip_step(path, f'Step {number}. {CLIP_TEXT[f]}', f, builder, whites, panels, blacks); number += 1
        path = f'{OUT_DIR}/{number}_{f}_on.png'; paths.append(path)
        panel_step(path, f'Step {number}. {STEP_TEXT[f]}', st, builder, whites, panels, blacks); number += 1
    return paths


if __name__ == '__main__':
    print('\n'.join(guide_pictures(*build_all())))
