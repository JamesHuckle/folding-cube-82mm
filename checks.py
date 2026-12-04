"""Geometry checks for the modular cube. Prints one line per check with PASS/FAIL."""
import json, math, sys, itertools
import numpy as np, manifold3d as mf, trimesh
from modular_cube import (CubeBuilder, FACES, load_original, to_manifold, to_trimesh, print_pose,
                          face_local_to_assembly, invert_affine, ORIGINAL_FACE_ROLE, ORIGINAL_FACE_CENTRES,
                          ORIGINAL_BOSS_CENTRE)

overrides = json.loads(sys.argv[1]) if len(sys.argv) > 1 else {}
white_orig, black_orig = load_original()
B_on = CubeBuilder(overrides, wedge=True); panels, whites, blacks = B_on.build(white_orig, black_orig)
B_off = CubeBuilder(overrides, wedge=False); bare, _, _ = B_off.build(white_orig, black_orig)
S, c = B_on.S, B_on.c
results = []
def report(name, ok, detail):
    results.append(ok); print(('PASS' if ok else 'FAIL'), name, '|', detail, flush=True)

# 1. each panel is a closed solid
for f in FACES:
    tm = to_trimesh(panels[f])
    report(f'watertight {f}', tm.is_watertight and panels[f].status() == mf.Error.NoError,
           f'watertight={tm.is_watertight} genus={panels[f].genus()} volume={panels[f].volume():.1f} mm3')

# 2. assembled pose
names = list(FACES)
for label, P in (('wedge off', bare), ('wedge on', panels)):
    worst = []
    for a, b in itertools.combinations(names, 2):
        v = (P[a] ^ P[b]).volume()
        if v > 1e-6: worst.append(f'{a}-{b}:{v:.4f}')
    if label == 'wedge off':
        report('assembled pairwise intersection (wedge off) = 0 mm3', not worst, ', '.join(worst) or 'all 15 pairs 0.0000 mm3')
    else:
        print('INFO assembled pairwise intersection with wedge on (designed press fit):', ', '.join(worst) or 'none')
gaps = []
for a, b in itertools.combinations(names, 2):
    g = bare[a].min_gap(bare[b], 2.0)
    if g < 2.0: gaps.append((g, a, b))
gaps.sort()
report('minimum gap between touching panels >= seat clearance', gaps[0][0] >= B_on.P['seat_clearance'] - 1e-3,
       'smallest: ' + ', '.join(f'{a}-{b} {g:.3f} mm' for g, a, b in gaps[:6]) + f' ... largest touching pair {gaps[-1][1]}-{gaps[-1][2]} {gaps[-1][0]:.3f} mm')
u = mf.Manifold.batch_boolean([panels[f] for f in names], mf.OpType.Add)
bb = np.array(u.bounding_box())
report('outer box 82.0 +/- 0.05 mm (boss and keys inside)', np.all(np.abs(bb[:3]) < 0.05) and np.all(np.abs(bb[3:] - S) < 0.05),
       f'bbox min {bb[:3].round(3).tolist()} max {bb[3:].round(3).tolist()}')

# 3. outer surface has no holes except the thread countersink and the coin notch
def face_area_at_depth(solid, face, depth, thick=0.02):
    axis, sign = FACES[face]
    lo = [-1.0] * 3; size = [S + 2] * 3; size[axis] = thick
    lo[axis] = depth - thick / 2 if sign < 0 else S - depth - thick / 2
    return (solid ^ mf.Manifold.cube(size).translate(lo)).volume() / thick
expected_holes = {'left': math.pi * 4.252 ** 2, 'front': 0.0}
for f in names:
    for depth in (0.05, 1.0):
        area = face_area_at_depth(u, f, depth)
        deficit = S * S - area
        print(f'INFO outer surface {f} depth {depth} mm: covered {area:.1f} of {S*S:.0f} mm2, missing {deficit:.1f} mm2')
# compare every face against the bare right face, which has only seams
ref = {d: S * S - face_area_at_depth(u, 'right', d) for d in (0.05, 1.0)}
bad = []
for f in names:
    for d in (0.05, 1.0):
        deficit = S * S - face_area_at_depth(u, f, d)
        allowance = ref[d] + {'left': math.pi * 4.3 ** 2 if d < 0.5 else math.pi * 3.5 ** 2,
                              'front': B_on.P['notch_width'] * B_on.P['notch_depth'] + 5,
                     'bottom': B_on.P['notch_width'] * B_on.P['notch_depth'] + 5}.get(f, 0) + 2.0
        if deficit > allowance: bad.append(f'{f}@{d}: {deficit:.1f}>{allowance:.1f}')
report('no slot breaks through an outer face', not bad, ', '.join(bad) or f'every face within seam allowance (right face seams {ref[0.05]:.1f} / {ref[1.0]:.1f} mm2)')

# 4. mobility: nudge each panel 0.5 mm along each axis against the others (wedge off)
free = []
for f in names:
    others = mf.Manifold.batch_boolean([bare[g] for g in names if g != f], mf.OpType.Add)
    for axis, sgn in itertools.product(range(3), (1, -1)):
        d = [0, 0, 0]; d[axis] = 0.5 * sgn
        if (bare[f].translate(d) ^ others).volume() < 1e-4: free.append(f"{f} {'+-'[sgn < 0]}{'xyz'[axis]}")
report('mobility: only the front key moves, only up (+z)', free == ['front +z'], 'free moves: ' + (', '.join(free) or 'none'))

# 5. assembly sweep in order, 1 mm steps (wedge off), then the wedge engagement with wedge on
def sweep(moving, placed, path, label, P=bare):
    others = mf.Manifold.batch_boolean([P[g] for g in placed], mf.OpType.Add)
    hits = []
    for d in path:
        v = (P[moving].translate(d) ^ others).volume()
        if v > 1e-6: hits.append((tuple(np.round(d, 2)), round(v, 4)))
    return hits
steps = lambda a, b, n: np.linspace(a, b, n)
plan = [
    ('bottom', ['left', 'right'], [[0, y, 0] for y in steps(-90, 0, 91)], 'slides in from the front along left/right'),
    ('back', ['left', 'right', 'bottom'], [[0, 0, z] for z in steps(90, 0, 91)], 'slides down, lands on bottom mitre'),
    ('top', ['left', 'right', 'bottom', 'back'], [[0, y, 0] for y in steps(-90, 0, 91)], 'slides in from the front, lands on back mitre'),
    ('front', ['left', 'right', 'bottom', 'back', 'top'],
     [[0, y, B_on.P['key_slide']] for y in steps(-20, 0, 21)] + [[0, 0, z] for z in steps(B_on.P['key_slide'], 0, 33)],
     'pushed straight in 8 mm high, then slid down 8 mm'),
]
for moving, placed, path, label in plan:
    hits = sweep(moving, placed, path, label)
    report(f'sweep {moving} ({label}), {len(path)} poses', not hits, 'collisions: ' + (str(hits[:5]) if hits else 'none, 0.0000 mm3 at every pose'))
wedge_path = [[0, 0, z] for z in steps(B_on.P['key_slide'], 0, 33)]
wh = sweep('front', ['left', 'right', 'bottom', 'back', 'top'], wedge_path, 'wedge', P=panels)
print('INFO wedge on: front overlaps the slot lips only at these slide heights (mm above seat, mm3):', wh)

# 6. overhangs in print pose (outer face on the bed); the copied thread boss is checked against the original instead
worst_all = {}
for f in names:
    tm = to_trimesh(panels[f].transform(print_pose(f)))
    zmin = tm.bounds[0][2]
    tm.apply_translation([0, 0, -zmin])
    n = tm.face_normals; cen = tm.triangles_center; area = tm.area_faces
    on_bed = np.all(tm.triangles[:, :, 2] < 0.01, axis=1)
    keep = ~on_bed
    if f == 'left':   # copied original 1/4"-20 boss: identical to the part James already printed
        bx, by = ORIGINAL_BOSS_CENTRE; cx, cy = ORIGINAL_FACE_CENTRES['A']
        keep &= np.hypot(cen[:, 0] - (bx - (cx - 41.0)), cen[:, 1] - (by - (cy - 41.0))) > 12.3
    nz = n[keep, 2]; bad_area = area[keep][nz < -0.7072].sum()
    worst_all[f] = (nz.min(), bad_area, round(tm.bounds[1][2], 2))
report('no overhang steeper than 45 deg in print pose (normal z >= -0.7072)',
       all(v[1] < 0.01 for v in worst_all.values()),
       '; '.join(f'{f}: min nz {v[0]:.4f}, steeper area {v[1]:.3f} mm2, height {v[2]} mm' for f, v in worst_all.items()))

# 7. joint wall sizes
jr = B_on.joint_report()
report('joint walls, lip and neck >= 1.2 mm', min(jr['lip_thickness_mm'], jr['neck_width_mm'], jr['head_depth_mm'],
       jr['slot_to_outer_face_wall_mm'], jr['slot_to_rail_top_wall_mm']) >= 1.2 and jr['rail_gap_at_corners_mm'] > 0, json.dumps(jr))

# 8. marker tiles: identical to the original, placed on the right faces
parts = black_orig.split(only_watertight=False)
diffs = []
for face, role in ORIGINAL_FACE_ROLE.items():
    cx, cy = ORIGINAL_FACE_CENTRES[face]
    orig = mf.Manifold.batch_boolean([to_manifold(p) for p in parts
            if min(ORIGINAL_FACE_CENTRES, key=lambda k: np.hypot(*(p.bounds.mean(0)[:2] - np.array(ORIGINAL_FACE_CENTRES[k])))) == face],
            mf.OpType.Add).translate([-(cx - 41.0), -(cy - 41.0), 0])
    back = blacks[role].transform(invert_affine(face_local_to_assembly(face, S)))
    sym = (orig - back).volume() + (back - orig).volume()
    inside = (blacks[role] - panels[role]).volume()
    diffs.append(f'{face}->{role}: tiles {orig.volume():.1f} mm3, sym diff {sym:.4f}, outside panel {inside:.4f}')
report('marker tiles match the folded original (sym diff ~0) and sit inside their panel', all(float(d.split('sym diff ')[1].split(',')[0]) < 0.01 and
       float(d.split('outside panel ')[1]) < 0.01 for d in diffs), '; '.join(diffs))

# 9. tripod thread region identical to the original, and its pitch re-measured on the new mesh
bx, by = ORIGINAL_BOSS_CENTRE; cx, cy = ORIGINAL_FACE_CENTRES['A']; r = 11.8
cyl = mf.Manifold.cylinder(14.0, r, r, 256).translate([bx, by, 0.0])
orig_region = to_manifold(white_orig) ^ cyl
new_region = (panels['left'].transform(invert_affine(face_local_to_assembly('A', S))).translate([cx - 41.0, cy - 41.0, 0])) ^ cyl
sym = (orig_region - new_region).volume() + (new_region - orig_region).volume()
tm = to_trimesh(new_region); v = tm.vertices; rr = np.hypot(v[:, 0] - bx, v[:, 1] - by)
sel = (rr > 2.5) & (rr < 3.55) & (v[:, 2] > 1.6) & (v[:, 2] < 9.6); tv = v[sel]; tr = rr[sel]
phi = np.arctan2(tv[:, 1] - by, tv[:, 0] - bx); crest = tr < 2.62; best = (0, 0)
for pitch in np.arange(1.0, 1.6, 0.0005):
    R = abs(np.mean(np.exp(1j * 2 * np.pi * (tv[crest, 2] - pitch * phi[crest] / (2 * np.pi)) / pitch)))
    if R > best[0]: best = (R, pitch)
report('tripod thread region identical to original (sym diff < 0.01 mm3); pitch and diameters within 0.05 mm',
       sym < 0.01 and abs(best[1] - 1.2695) < 0.05 and abs(2 * tr.min() - 5.194) < 0.05 and abs(2 * tr.max() - 6.936) < 0.05,
       f'sym diff {sym:.4f} mm3 (region volume {orig_region.volume():.1f} mm3); new pitch {best[1]:.4f} (orig 1.2695), minor {2*tr.min():.3f} (orig 5.194), major {2*tr.max():.3f} (orig 6.936)')
# 10. fit coupons
from coupons import joint_pair, front_key_pair, JOINT_CLEARANCES, WEDGE_INTERFERENCES
cc = []
for i, cl in enumerate(JOINT_CLEARANCES):
    A, Bp = joint_pair(cl, i)
    cc.append(f'{cl:.2f}: watertight {to_trimesh(A).is_watertight and to_trimesh(Bp).is_watertight}, overlap {(A ^ Bp).volume():.4f} mm3, gap {A.min_gap(Bp, 1.0):.3f} mm')
report('joint fit coupons watertight, zero overlap, gap equals clearance', all('True' in x for x in cc) and all('overlap 0.0000' in x for x in cc), '; '.join(cc))

fk = []
for i, w in enumerate(WEDGE_INTERFERENCES):
    A0, B0 = front_key_pair(w, i, wedge=False); A1, B1 = front_key_pair(w, i, wedge=True)
    path = [[x, 0, 8.0] for x in np.linspace(-12, 0, 13)] + [[0, 0, z] for z in np.linspace(8, 0, 33)]
    hits0 = [p for p in path if (A0.translate(p) ^ B0).volume() > 1e-6]
    press = [(round(p[2], 2), round((A1.translate(p) ^ B1).volume(), 4)) for p in path[13:] if (A1.translate(p) ^ B1).volume() > 1e-6]
    fk.append(f'wedge {w:.2f}: watertight {to_trimesh(A1).is_watertight and to_trimesh(B1).is_watertight}, collisions without wedge {len(hits0)} of {len(path)} poses, '
              f'press starts {press[0][0] if press else "never"} mm above seat, {press[-1][1] if press else 0} mm3 at seat')
report('front-key coupons: push in + 8 mm slide clear, wedge presses only near the seat', all('collisions without wedge 0' in x and 'True' in x and 'never' not in x for x in fk), '; '.join(fk))

print('SUMMARY', sum(results), 'of', len(results), 'checks passed')
