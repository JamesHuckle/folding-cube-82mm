"""Geometry and printability checks for the magnet cube. Prints one line per check with PASS/FAIL."""
import json, math, sys, itertools
import numpy as np, manifold3d as mf
from shapely.geometry import Point
from modular_cube import (CubeBuilder, FACES, MAGNET_EDGES, load_original, to_manifold, to_trimesh, print_pose, outward,
                          face_local_to_assembly, invert_affine, ORIGINAL_FACE_ROLE, ORIGINAL_FACE_CENTRES, ORIGINAL_BOSS_CENTRE)
from printability import overhang_report, thin_report, clearance_report, MIN_CLEARANCE
from magnet_force import pull

overrides = json.loads(sys.argv[1]) if len(sys.argv) > 1 else {}
white_orig, black_orig = load_original()
B = CubeBuilder(overrides); panels, whites, blacks = B.build(white_orig, black_orig)
S, P, L = B.S, B.P, B.magnet_layout()
names = list(FACES); magnets = B.magnets
results = []
def report(name, ok, detail):
    results.append(bool(ok)); print(('PASS' if ok else 'FAIL'), name, '|', detail, flush=True)

# 1. each panel is a closed solid
for f in names:
    tm = to_trimesh(panels[f])
    report(f'watertight {f}', tm.is_watertight and panels[f].status() == mf.Error.NoError,
           f'watertight={tm.is_watertight} genus={panels[f].genus()} volume={panels[f].volume():.1f} mm3')

# 2. assembled pose: no overlaps between panels, or between magnets and anything
solids = {f: panels[f] for f in names}
for i, m in enumerate(magnets): solids[f"magnet{i:02d}_{m['kind']}_{m['panel']}"] = m['solid']
worst = [f'{a}-{b}:{v:.4f}' for a, b in itertools.combinations(solids, 2) if (v := (solids[a] ^ solids[b]).volume()) > 1e-6]
report('assembled: zero overlap between the 6 panels and 24 magnets (435 pairs)', not worst, ', '.join(worst[:6]) or 'every pair 0.0000 mm3')

touching = [(a, b, panels[a].min_gap(panels[b], 2.0)) for a, b in itertools.combinations(names, 2)]
touching = [(a, b, g) for a, b, g in touching if g < 2.0]
mitre_ok = all(abs(g - P['mitre_gap']) < 2e-3 for _, _, g in touching)
report(f"every touching panel pair is separated by the mitre gap {P['mitre_gap']:.2f} mm (12 edges)", len(touching) == 12 and mitre_ok,
       ', '.join(f'{a}-{b} {g:.3f}' for a, b, g in touching))
u = mf.Manifold.batch_boolean([panels[f] for f in names], mf.OpType.Add)
bb = np.array(u.bounding_box())
report('outer box 82.0 +/- 0.05 mm (bosses and magnets inside)', np.all(np.abs(bb[:3]) < 0.05) and np.all(np.abs(bb[3:] - S) < 0.05),
       f'bbox min {bb[:3].round(3).tolist()} max {bb[3:].round(3).tolist()}')

# 3. outer surface has no holes except the thread countersink and the coin notch
def face_area_at_depth(solid, face, depth, thick=0.02):
    axis, sign = FACES[face]
    lo = [-1.0] * 3; size = [S + 2] * 3; size[axis] = thick
    lo[axis] = depth - thick / 2 if sign < 0 else S - depth - thick / 2
    return (solid ^ mf.Manifold.cube(size).translate(lo)).volume() / thick
ref = {d: S * S - face_area_at_depth(u, 'right', d) for d in (0.05, 1.0)}
bad = []
for f in names:
    for d in (0.05, 1.0):
        deficit = S * S - face_area_at_depth(u, f, d)
        allowance = ref[d] + {'left': math.pi * 4.3 ** 2 if d < 0.5 else math.pi * 3.5 ** 2,
                              'front': P['notch_width'] * P['notch_depth'] + 5, 'bottom': P['notch_width'] * P['notch_depth'] + 5}.get(f, 0) + 2.0
        if deficit > allowance: bad.append(f'{f}@{d}: {deficit:.1f}>{allowance:.1f}')
report('no pocket or slot breaks through an outer face', not bad, ', '.join(bad) or f'every face within seam allowance (right face seams {ref[0.05]:.1f} / {ref[1.0]:.1f} mm2)')

# 4. mobility: nudge each panel 0.5 mm along each axis against the others: only its own outward direction is free
free = []
for f in names:
    others = mf.Manifold.batch_boolean([panels[g] for g in names if g != f], mf.OpType.Add)
    for axis, sgn in itertools.product(range(3), (1, -1)):
        d = [0, 0, 0]; d[axis] = 0.5 * sgn
        if (panels[f].translate(d) ^ others).volume() < 1e-4: free.append((f, axis, sgn))
expected = sorted((f, FACES[f][0], FACES[f][1]) for f in names)
report('mobility: each panel can move only straight outward (mitres + shear-key cheeks block the rest)', sorted(free) == expected,
       'free moves: ' + ', '.join(f"{f} {'+-'[s < 0]}{'xyz'[a]}" for f, a, s in free))

# 5. assembly path: every panel slides out (and in) along its normal with all five others in place, 0.25 mm steps over 20 mm,
#    carrying its magnets. If each panel can be the last one in, any assembly order works.
hits = {}
for f in names:
    mine = mf.Manifold.batch_boolean([panels[f]] + [m['solid'] for m in magnets if m['panel'] == f], mf.OpType.Add)
    rest = mf.Manifold.batch_boolean([panels[g] for g in names if g != f] + [m['solid'] for m in magnets if m['panel'] != f], mf.OpType.Add)
    n = outward(f)
    hits[f] = [round(d, 2) for d in np.arange(0.25, 20.01, 0.25) if (mine.translate((n * d).tolist()) ^ rest).volume() > 1e-6]
report('assembly path: each panel (with its magnets) comes off straight outward with the other five in place, 80 poses each',
       not any(hits.values()), '; '.join(f'{f}: {len(h)} collisions' for f, h in hits.items()))

# 6. magnets: 12 coaxial pairs, every panel pulled inward on two opposite edges, pull per panel, lateral clearance
pairs = [(magnets[2 * i], magnets[2 * i + 1]) for i in range(len(MAGNET_EDGES))]
coax = []
for a, b in pairs:
    d = b['centre'] - a['centre']; axis = a['axis']
    off_axis = np.linalg.norm(d - (d @ axis) * axis)
    coax.append((round(float(d @ axis), 3), round(float(off_axis), 4)))
pulled = {f: [B_ for A_, B_ in MAGNET_EDGES if A_ == f] for f in names}
opposite = all(len(v) == 2 and FACES[v[0]][0] == FACES[v[1]][0] for v in pulled.values())
F_pair = pull(P['magnet_diameter'], P['magnet_thickness'], L['magnet_face_gap'])
report(f"magnets: 24 = 12 coaxial pairs, each panel pulled inward on 2 opposite edges, >= 10 N per panel",
       len(magnets) == 24 and all(abs(c[0] - (L['slot_magnet'][0] - L['pocket_magnet'][0])) < 1e-3 and c[1] < 1e-3 for c in coax) and opposite and 2 * F_pair >= 10,
       f"centre spacing along axis {sorted(set(c[0] for c in coax))} mm, off-axis {max(c[1] for c in coax)} mm; face gap {L['magnet_face_gap']:.2f} mm "
       f"-> {F_pair:.1f} N per pair, {2 * F_pair:.1f} N per panel; pulled by: " + ', '.join(f'{f}<-{"+".join(v)}' for f, v in pulled.items()))
lat = []
for m in magnets:
    A_, B_ = m['edge']; up_u = -outward(A_); up_v = -outward(B_)
    if m['kind'] == 'pocket': lifted = m['solid'].translate((up_u * 0.5).tolist())
    else: lifted = m['solid'].translate((up_u * P['magnet_clearance'] + up_v * 0.5).tolist())
    lat.append(lifted.min_gap(panels[m['panel']], 1.0))
report(f"magnet pockets and slots: lateral clearance >= {MIN_CLEARANCE:.2f} mm per side (magnet lifted off its seat)", min(lat) >= MIN_CLEARANCE - 1e-3,
       f'smallest {min(lat):.3f} mm, largest {max(lat):.3f} mm over 24 magnets')

# 7. printability (strict): overhangs, thin features, clearances; the copied thread boss is the original part James printed
bx, by = ORIGINAL_BOSS_CENTRE; cx, cy = ORIGINAL_FACE_CENTRES['A']; boss_xy = (bx - (cx - 41.0), by - (cy - 41.0))
def boss_mask(cen): return np.hypot(cen[:, 0] - boss_xy[0], cen[:, 1] - boss_xy[1]) < 12.3
def printability(panels_, pose, pairs_):
    rows, ok = [], True
    for f in names:
        part = panels_[f].transform(pose(f))
        o = overhang_report(part, boss_mask if f == 'left' else None)
        t = thin_report(part, Point(*boss_xy).buffer(12.3) if f == 'left' else None)
        ok &= o['ok'] and t['ok']
        rows.append(f"{f}: overhang {o['flagged_area_mm2']} mm2 in {len(o['regions'])} regions, bridges {len(o['bridges'])}, thin {t['count']}")
    c = clearance_report(pairs_)
    ok &= c['ok']
    return ok, rows, c
new_pairs = [(f'{a}-{b}', panels[a], panels[b]) for a, b, _ in touching]
ok, rows, c = printability(panels, print_pose, new_pairs)
report('printability: no downward face flatter than 60 deg (bridges <= 5 mm allowed), nothing under 0.8 mm, gaps >= 0.20 mm',
       ok, '; '.join(rows) + f"; smallest gap {c['smallest']['pair']} {c['smallest']['gap_mm']} mm")

# 8. the same check rejects the old T-key design James printed (proof it catches the real problem)
from old_design import modular_cube_t_keys as old
old_panels, _, _ = old.CubeBuilder().build(white_orig, black_orig)
old_pairs = [(f'{a}-{b}', old_panels[a], old_panels[b]) for a, b in itertools.combinations(names, 2) if old_panels[a].min_gap(old_panels[b], 1.0) < 1.0]
old_ok, old_rows, old_c = printability(old_panels, old.print_pose, old_pairs)
report('printability check FAILS the old T-key design (as James found on the printer)', not old_ok,
       '; '.join(old_rows) + f"; clearance failures {len(old_c['bad'])}, e.g. " + ', '.join(f"{r['pair']} {r['gap_mm']} mm" for r in old_c['bad'][:3]))

# 9. marker tiles: identical to the original, placed on the right faces
parts = black_orig.split(only_watertight=False)
diffs = []
for face, role in ORIGINAL_FACE_ROLE.items():
    cx_, cy_ = ORIGINAL_FACE_CENTRES[face]
    orig = mf.Manifold.batch_boolean([to_manifold(p) for p in parts
            if min(ORIGINAL_FACE_CENTRES, key=lambda k: np.hypot(*(p.bounds.mean(0)[:2] - np.array(ORIGINAL_FACE_CENTRES[k])))) == face],
            mf.OpType.Add).translate([-(cx_ - 41.0), -(cy_ - 41.0), 0])
    back = blacks[role].transform(invert_affine(face_local_to_assembly(face, S)))
    sym = (orig - back).volume() + (back - orig).volume()
    inside = (blacks[role] - panels[role]).volume()
    diffs.append((face, role, orig.volume(), sym, inside))
report('marker tiles match the folded original (sym diff ~0) and sit inside their panel', all(d[3] < 0.01 and d[4] < 0.01 for d in diffs),
       '; '.join(f'{a}->{b}: tiles {v:.1f} mm3, sym diff {s:.4f}, outside panel {i:.4f}' for a, b, v, s, i in diffs))

# 10. tripod thread region identical to the original, and its pitch re-measured on the new mesh
r = 11.8
cyl = mf.Manifold.cylinder(14.0, r, r, 256).translate([bx, by, 0.0])
orig_region = to_manifold(white_orig) ^ cyl
new_region = (panels['left'].transform(invert_affine(face_local_to_assembly('A', S))).translate([cx - 41.0, cy - 41.0, 0])) ^ cyl
sym = (orig_region - new_region).volume() + (new_region - orig_region).volume()
tm = to_trimesh(new_region); v = tm.vertices; rr = np.hypot(v[:, 0] - bx, v[:, 1] - by)
sel = (rr > 2.5) & (rr < 3.55) & (v[:, 2] > 1.6) & (v[:, 2] < 9.6); tv = v[sel]; tr = rr[sel]
phi = np.arctan2(tv[:, 1] - by, tv[:, 0] - bx); crest = tr < 2.62; best = (0, 0)
for pitch in np.arange(1.0, 1.6, 0.0005):
    R_ = abs(np.mean(np.exp(1j * 2 * np.pi * (tv[crest, 2] - pitch * phi[crest] / (2 * np.pi)) / pitch)))
    if R_ > best[0]: best = (R_, pitch)
report('tripod thread region identical to original (sym diff < 0.01 mm3); pitch and diameters within 0.05 mm',
       sym < 0.01 and abs(best[1] - 1.2695) < 0.05 and abs(2 * tr.min() - 5.194) < 0.05 and abs(2 * tr.max() - 6.936) < 0.05,
       f'sym diff {sym:.4f} mm3 (region volume {orig_region.volume():.1f} mm3); new pitch {best[1]:.4f} (orig 1.2695), minor {2*tr.min():.3f} (orig 5.194), major {2*tr.max():.3f} (orig 6.936)')

# 11. fit coupons: closed, zero overlap, mitre gap, labelled magnet clearance, printable
from coupons import magnet_pair, MAGNET_CLEARANCES, RING_PRINT, BLOCK_PRINT
cc, cok = [], True
for i, cl in enumerate(MAGNET_CLEARANCES):
    A, Bp, mags = magnet_pair(cl, i)
    closed = to_trimesh(A).is_watertight and to_trimesh(Bp).is_watertight
    overlap = (A ^ Bp).volume() + sum((m ^ A).volume() + (m ^ Bp).volume() for m in mags)
    pocket_gap = mags[0].translate([0.5, 0, 0]).min_gap(A, 1.0)
    slot_gap = mags[1].translate([cl, 0.5, 0]).min_gap(Bp, 1.0)
    pr = [overhang_report(A.transform(RING_PRINT)), overhang_report(Bp.transform(BLOCK_PRINT))]
    th = [thin_report(A.transform(RING_PRINT)), thin_report(Bp.transform(BLOCK_PRINT))]
    ok = closed and overlap < 1e-6 and abs(A.min_gap(Bp, 1.0) - P['mitre_gap']) < 2e-3 and abs(pocket_gap - cl) < 2e-3 \
        and abs(slot_gap - cl) < 2e-3 and all(x['ok'] for x in pr + th)
    cok &= ok
    cc.append(f'{cl:.2f}: closed {closed}, overlap {overlap:.4f} mm3, mitre gap {A.min_gap(Bp, 1.0):.3f}, pocket {pocket_gap:.3f}, slot {slot_gap:.3f}, '
              f"overhang {sum(x['flagged_area_mm2'] for x in pr)} mm2, thin {sum(x['count'] for x in th)}")
report('fit coupons: closed, zero overlap, mitre gap, magnet clearance as labelled, printable', cok, '; '.join(cc))

print('SUMMARY', sum(results), 'of', len(results), 'checks passed')
