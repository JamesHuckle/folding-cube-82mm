"""Geometry and printability checks for the all-printed cube. Prints one line per check with PASS/FAIL."""
import ast, json, math, re, subprocess, sys, itertools
import numpy as np, manifold3d as mf
from shapely.geometry import Point
from modular_cube import (assembly_steps, ASSEMBLY_TRAVEL, CubeBuilder, PARAMETERS, FACES, ORDER, EDGES, CLIP_EDGES, CLIP_PRINT, load_original, to_manifold, to_trimesh,
                          print_pose, outward, face_local_to_assembly, invert_affine, ORIGINAL_FACE_ROLE, ORIGINAL_FACE_CENTRES,
                          ORIGINAL_BOSS_CENTRE)
from printability import overhang_report, thin_report, clearance_report, bridge_rule_test_parts, printed_underside, MIN_CLEARANCE, MIN_ANCHOR, MAX_BRIDGE

overrides = json.loads(sys.argv[1]) if len(sys.argv) > 1 else {}
white_orig, black_orig = load_original()
B = CubeBuilder(overrides); panels, whites, blacks = B.build(white_orig, black_orig)
S, P, L = B.S, B.P, B.joint_layout()
names = list(FACES); clips = B.clips
results = []
def report(name, ok, detail):
    results.append(bool(ok)); print(('PASS' if ok else 'FAIL'), name, '|', detail, flush=True)
def union(parts): return mf.Manifold.batch_boolean(list(parts), mf.OpType.Add) if parts else mf.Manifold()
def hit(a, b): return (a ^ b).volume() > 1e-6
clip_name = lambda c: f"clip {c['carrier']}->{c['receiver']}"
carried = {f: [c for c in clips if c['carrier'] == f] for f in names}

# 1. printed parts only: no magnet, screw, pin, insert or any other bought part, in the parameters or the built parts.
#    The same scan is run on the rejected magnet version (git 9ee96ef) to prove it catches one.
BOUGHT_PART_WORDS = ('magnet', 'screw', 'bolt', 'nut', 'insert', 'pin', 'dowel', 'spring', 'bearing', 'glue', 'washer', 'rivet', 'ball')
def bought_part_features(parameters, builder=None):
    found = [k for k in parameters if set(re.split(r'[_\W]+', k.lower())) & set(BOUGHT_PART_WORDS)]
    if builder is not None:
        found += [f'builder.{a}' for a in vars(builder) if set(re.split(r'[_\W]+', a.lower())) & set(BOUGHT_PART_WORDS)]
        found += [f'bought part {p}' for p in getattr(builder, 'bought_parts', ['bought_parts list missing'])]
    return found
found = bought_part_features(PARAMETERS, B) + bought_part_features(P)
src = subprocess.run(['git', 'show', '9ee96ef:modular_cube.py'], capture_output=True, text=True).stdout
tree = ast.parse(src); call = next(n.value for n in tree.body if isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', '') == 'PARAMETERS')
rejected_keys = {kw.arg: None for kw in call.keywords}
rejected_found = bought_part_features(rejected_keys)
parts_list = [f'panel {f}' for f in names] + [clip_name(c) for c in clips]
report('printed parts only, nothing to buy: no magnet, screw, pin, insert or other bought-part feature in PARAMETERS or the built parts',
       not found and B.bought_parts == [] and len(parts_list) == 10 and rejected_found,
       f"bought-part features found: {found or 'none'}; parts: {len(parts_list)} printed ({', '.join(parts_list)}); "
       f"same scan on the rejected magnet version 9ee96ef flags {len(rejected_found)}: {', '.join(rejected_found[:4])} ...")

# 2. each panel and clip is a closed solid
for f in names:
    tm = to_trimesh(panels[f])
    report(f'watertight {f}', tm.is_watertight and panels[f].status() == mf.Error.NoError,
           f'watertight={tm.is_watertight} genus={panels[f].genus()} volume={panels[f].volume():.1f} mm3')
cl_local = B.clip_local()
report('watertight clip (x4 on the cube + 2 spares)', to_trimesh(cl_local).is_watertight and cl_local.genus() == 0,
       f'genus {cl_local.genus()}, volume {cl_local.volume():.1f} mm3, {cl_local.volume() * 1.24e-3:.2f} g PLA each')

# 3. assembled pose: no overlaps between any two of the 10 parts
solids = {**{f: panels[f] for f in names}, **{clip_name(c): c['solid'] for c in clips}}
worst = [f'{a}-{b}:{v:.4f}' for a, b in itertools.combinations(solids, 2) if (v := (solids[a] ^ solids[b]).volume()) > 1e-6]
report('assembled: zero overlap between the 6 panels and 4 clips (45 pairs)', not worst, ', '.join(worst[:6]) or 'every pair 0.0000 mm3')
touching = [(a, b, panels[a].min_gap(panels[b], 2.0)) for a, b in itertools.combinations(names, 2)]
touching = [(a, b, g) for a, b, g in touching if g < 2.0]
mitre_ok = all(abs(g - P['mitre_gap']) < 2e-3 for _, _, g in touching)
report(f"every touching panel pair is separated by the mitre gap {P['mitre_gap']:.2f} mm (12 edges)", len(touching) == 12 and mitre_ok,
       ', '.join(f'{a}-{b} {g:.3f}' for a, b, g in touching))
u = union(solids.values()); bb = np.array(u.bounding_box())
report('outer box 82.0 +/- 0.05 mm (every joint part inside)', np.all(np.abs(bb[:3]) < 0.05) and np.all(np.abs(bb[3:] - S) < 0.05),
       f'bbox min {bb[:3].round(3).tolist()} max {bb[3:].round(3).tolist()}')

# 4. outer surface has no holes except the thread countersink and the coin notch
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

# 5. mobility: nudge each panel (carrying its clips) and each clip 0.5 mm along each axis against everything else
def free_moves(movers, with_clips):
    out = []
    for label, mine, rest in movers:
        for axis, sgn in itertools.product(range(3), (1, -1)):
            d = [0, 0, 0]; d[axis] = 0.5 * sgn
            if not hit(mine.translate(d), rest): out.append(f"{label} {'+-'[sgn < 0]}{'xyz'[axis]}")
    return out
movers = [(f, union([panels[f]] + [c['solid'] for c in carried[f]]),
           union([panels[g] for g in names if g != f] + [c['solid'] for c in clips if c['carrier'] != f])) for f in names]
movers += [(clip_name(c), c['solid'], union([panels[g] for g in names] + [d['solid'] for d in clips if d is not c])) for c in clips]
free_with = free_moves(movers, True)
free_without = free_moves([(f, panels[f], union([panels[g] for g in names if g != f])) for f in names], False)
report('mobility: with the 4 clips in, no panel and no clip can move 0.5 mm in any direction; without them only the front comes off (-y)',
       free_with == [] and free_without == ['front -y'], f"free with clips: {free_with or 'none'}; free without clips: {free_without}")

# 5b. hinging: tilt each panel (carrying its clips) 1 degree both ways about each of its 4 outer edges. With the clips in,
#     no panel may swing open; without them the back (about its top edge), the top (about its front edge) and the front
#     swing open: that is why the 4 clips are needed.
def about_edge(m, point, direction, degrees):
    a = np.radians(degrees); k = direction / np.linalg.norm(direction)
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]]); R = np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K
    T = np.zeros((3, 4)); T[:, :3] = R; T[:, 3] = point - R @ point; return m.transform(T)
def free_hinges(with_clips):
    out = []
    for f in names:
        mine = union([panels[f]] + ([c['solid'] for c in carried[f]] if with_clips else []))
        rest = union([panels[g] for g in names if g != f] + ([c['solid'] for c in clips if c['carrier'] != f] if with_clips else []))
        for g in names:
            if FACES[g][0] == FACES[f][0]: continue
            M = B.edge_matrix(f, g)
            if any(not hit(about_edge(mine, M[:, 3], M[:, 2], sgn), rest) for sgn in (1.0, -1.0)): out.append(f'{f} about its {g} edge')
    return out
hinge_with, hinge_without = free_hinges(True), free_hinges(False)
expected_without = sorted(['back about its top edge', 'top about its front edge'] + [f'front about its {g} edge' for g in ('left', 'right', 'bottom', 'top')])
report('hinging: with the 4 clips in, no panel swings open 1 degree about any edge; without them the back, top and front do',
       hinge_with == [] and sorted(hinge_without) == expected_without, f"free with clips: {hinge_with or 'none'}; free without clips: {hinge_without}")

# 5c. free play (rattle): how far each seated panel (carrying its clips) can slide in each direction before it touches anything
def free_travel(mine, rest, d):
    lo, hi = 0.0, 1.0
    if not hit(mine.translate((d * hi).tolist()), rest): return hi
    for _ in range(12):
        mid = (lo + hi) / 2
        if hit(mine.translate((d * mid).tolist()), rest): hi = mid
        else: lo = mid
    return lo
play = {}
for label, mine, rest in movers[:6]:
    n = outward(label)
    play[label] = (free_travel(mine, rest, n), max(free_travel(mine, rest, sgn * np.eye(3)[ax]) for ax in range(3) if ax != FACES[label][0] for sgn in (1, -1)))
report('free play per seated panel: at most 0.30 mm outward and 0.45 mm sideways (0.20 mm gaps, nothing preloaded)',
       all(o <= 0.30 and s_ <= 0.45 for o, s_ in play.values()),
       '; '.join(f'{f}: outward {o:.2f} mm, sideways {s_:.2f} mm' for f, (o, s_) in play.items()))

# 6. assembly path, in order: each panel (carrying its clips) slides in from 20 mm out along its normal, 0.25 mm steps, with every
#    earlier panel and clip in place. Only clip barbs may touch, only their own ridge; measure how far each barb must bend (+u)
#    to pass. Taking apart is the same path in reverse.
def sweep(body, barbs, bend_dirs, static, direction, travel=ASSEMBLY_TRAVEL):
    poses = np.arange(0.25, travel + 0.01, 0.25)
    body_hits = [d for d in poses if hit(body.translate((direction * d).tolist()), static)]
    barb_hits = [d for d in poses if any(hit(b.translate((direction * d).tolist()), static) for b in barbs)]
    bend = None
    if barb_hits:
        for k in range(1, 41):
            dd = 0.05 * k
            if not any(hit(b.translate((direction * d + n * dd).tolist()), static) for d in barb_hits for b, n in zip(barbs, bend_dirs)):
                bend = dd; break
    return body_hits, barb_hits, bend
rows, ok6, bends = [], True, []
for step in assembly_steps(panels, clips):
    f = step['panel']; static = union(step['placed'])
    barbs = [b for c in step['clips'] for b in c['barbs']]
    dirs = [c['frame'][:, 0] for c in step['clips'] for _ in c['barbs']]
    body = union([panels[f]] + [c['solid'] - union(c['barbs']) for c in step['clips']])
    if static.is_empty(): rows.append(f'{f}: first, nothing to hit'); continue
    body_hits, barb_hits, bend = sweep(body, barbs, dirs, static, step['out'])
    expect_latch = bool(step['clips'])
    ok = not body_hits and (bool(barb_hits) == expect_latch) and (not expect_latch or (bend is not None and bend <= L['barb_deflection'] + 0.05))
    ok6 &= ok
    if bend: bends.append(bend)
    rows.append(f"{f}: body collisions {len(body_hits)}, barb contacts {len(barb_hits)} poses" + (f", barbs pass after bending {bend:.2f} mm" if bend else ''))
report('assembly path in order bottom, left, right, back, top, front: each panel slides straight in with all earlier parts in place; '
       'only the clip barbs touch, and only their ridge', ok6, '; '.join(rows))

# 7. clip strain (from PARAMETERS) and zero strain once seated
eps_design = B.clip_strain(); eps_measured = B.clip_strain(max(bends) if bends else 0)
seated_gap = min(c['solid'].min_gap(panels[c['receiver']], 1.0) for c in clips)
report(f"clip strain <= {100 * P['clip_max_strain']:.0f} %: 1.5 x {P['clip_arm_thickness']} mm x deflection / {P['clip_arm_length']} mm^2; "
       'seated clips touch nothing (zero strain)',
       eps_design <= P['clip_max_strain'] and eps_measured <= P['clip_max_strain'] and seated_gap >= MIN_CLEARANCE - 1e-3,
       f"design deflection {L['barb_deflection']:.2f} mm -> {100 * eps_design:.2f} %; measured in the assembly sweep {max(bends) if bends else 0:.2f} mm "
       f"-> {100 * eps_measured:.2f} %; seated barb-to-ridge gap {seated_gap:.3f} mm")

# 7b. the bridge rule itself, on parts with known answers: a flat face counts as a bridge only with solid under two opposite ends
rule = {k: (overhang_report(m), expect) for k, (m, expect) in bridge_rule_test_parts().items()}
report('bridge rule: a 3 mm cantilever ledge FAILS, a 4.4 mm loop bridge passes, a 6.0 mm bridge FAILS', all(o['ok'] == e for o, e in rule.values()),
       '; '.join(f"{k}: {'pass' if o['ok'] else 'FAIL'} (span {r['span_mm']} mm, solid under the ends {r['end_support_mm']} mm)"
                 for k, (o, e) in rule.items() for r in (o['regions'] + o['bridges'])[:1]))

# 8. printability (strict) of every printed part: 6 panels and the clip; the copied thread boss is the original part James printed
bx, by = ORIGINAL_BOSS_CENTRE; cx, cy = ORIGINAL_FACE_CENTRES['A']; boss_xy = (bx - (cx - 41.0), by - (cy - 41.0))
def boss_mask(cen):   # the copied thread below its roof (the original part James printed); the roof and boss above are checked
    return (np.hypot(cen[:, 0] - boss_xy[0], cen[:, 1] - boss_xy[1]) < 12.3) & (cen[:, 2] < P['thread_roof_start'] - 1e-3)
bridge_table = []
def printability(panels_, pose, pairs_, extra=()):
    rows, ok = [], True
    for f, part in [(f, panels_[f].transform(pose(f))) for f in names] + list(extra):
        o = overhang_report(part, boss_mask if f == 'left' else None)
        t = thin_report(part, Point(*boss_xy).buffer(12.3) if f == 'left' else None)
        ok &= o['ok'] and t['ok']
        bridge_table.extend((f, x) for x in o['bridges'])
        rows.append(f"{f}: overhang {o['flagged_area_mm2']} mm2 in {len(o['regions'])} regions, bridges {len(o['bridges'])} "
                    f"(widest {max([x['span_mm'] for x in o['bridges']], default=0)} mm), thin {t['count']}")
    c = clearance_report(pairs_)
    ok &= c['ok']
    return ok, rows, c
new_pairs = [(f'{a}-{b}', solids[a], solids[b]) for a, b in itertools.combinations(solids, 2) if solids[a].min_gap(solids[b], 1.0) < 1.0]
ok, rows, c = printability(panels, print_pose, new_pairs, [('clip', cl_local.transform(CLIP_PRINT))])
report('printability: no downward face flatter than 60 deg (bridges <= 5 mm allowed), nothing under 0.8 mm, gaps >= 0.20 mm',
       ok, '; '.join(rows) + f"; {len(new_pairs)} neighbouring part pairs, smallest gap {c['smallest']['pair']} {c['smallest']['gap_mm']} mm")

# 8b. every real bridge, measured from the mesh: span and the solid under each end (loops at the fin-to-bridge height, clip slots higher)
kind = lambda x: 'loop' if abs(x['height_mm'] - L['window_u1']) < 0.05 else ('clip slot' if abs(x['height_mm'] - L['slot_v1']) < 0.05 else 'other')
table = sorted(bridge_table, key=lambda r: (kind(r[1]), r[0]))
counts = {k: sum(kind(x) == k for _, x in table) for k in ('loop', 'clip slot', 'other')}
report(f'bridges: all {len(table)} ({counts["loop"]} loops, {counts["clip slot"]} clip slots) have solid >= {MIN_ANCHOR} mm under both ends and span <= {MAX_BRIDGE:.0f} mm',
       counts == {'loop': 2 * len(EDGES), 'clip slot': len(CLIP_EDGES), 'other': 0} and all(min(x['end_support_mm']) >= MIN_ANCHOR and x['span_mm'] <= MAX_BRIDGE for _, x in table),
       '; '.join(f"{f} {kind(x)} at z {x['height_mm']} xy {x['at_xy']}: span {x['span_mm']} mm, ends {x['end_support_mm'][0]} / {x['end_support_mm'][1]} mm"
                 for f, x in table))
bridge_table.clear()

# 8c. load paths: nothing that carries load thinner than 2.0 mm (James). Each load-carrying feature alone, in its print pose,
#     every layer opened with a 2.0 mm disc; known answers first: a 1.9 mm wall must fail, a 2.0 mm wall must pass.
from coupons import EDGE_FRAME, RECEIVER_PRINT, CARRIER_PRINT
LP = P['min_load_path']; corner = 0.1 * (LP / 0.8) ** 2          # same corner allowance as the 0.8 mm test, scaled to the disc
wall = lambda w: mf.Manifold.cube([w, 6.0, 3.0])
known = {w: thin_report(wall(w), min_feature=LP, corner_allowance=corner)['ok'] for w in (1.9, 2.0)}
loop_parts, fin_parts_ = B.fin_parts(EDGE_FRAME, 0.0)
ridge_, holder_, clip_, barbs_ = B.clip_parts(EDGE_FRAME, 0.0)
features = {'fin with root gusset': (union(fin_parts_), CARRIER_PRINT), 'loop posts, gussets and bridge': (union(loop_parts), RECEIVER_PRINT),
            'ridge': (union(ridge_), RECEIVER_PRINT), 'clip holder (walls and cap)': (union(holder_), CARRIER_PRINT),
            'clip stem, centre block and arms (barbs apart)': (clip_ - union(barbs_), CLIP_PRINT)}
lp_rows, lp_ok = [], known == {1.9: False, 2.0: True}
for name, (m, T) in features.items():
    t_ = thin_report(m.transform(T), min_feature=LP, corner_allowance=corner)
    lp_ok &= t_['ok']; lp_rows.append(f"{name}: {t_['count']} thin layers")
lp_ok &= P['clip_barb_length'] >= 1.5 and P['clip_arm_thickness'] >= LP and P['ridge_top_width'] >= LP
report(f'load paths: no fin, loop post or bridge, ridge, clip holder, clip stem or arm thinner than {LP} mm (1.9 mm test wall fails, 2.0 passes)',
       lp_ok, f"known answers {known}; " + '; '.join(lp_rows) + f"; barb body {P['clip_barb_length']} mm long (>= 1.5), arm {P['clip_arm_thickness']} mm")

# 8d. strength before / after (James, 5 Dec 21:37): per edge, the fins' root area and section modulus must be at least 3x the thin
#     version's. Section of a rectangle b wide (along the load-free side) and h deep (in the bending direction): area b h, Z = b h^2 / 6.
BEFORE = dict(fin_thickness=1.6, fin_length=4.0, root_gusset=0.0, loop_wall=1.2, loop_depth=4.0, loop_bridge_depth=1.2, clip_thickness=3.0,
              clip_arm_thickness=1.2, clip_arm_length=12.0, clip_stem_width=3.0, clip_holder_wall=1.2, ridge_height=1.0,
              ridge_top_width=1.0, fins_plain_edge=1, fins_clip_edge=2, clip_root_fillet=0.0)
def sections(Q, fins_plain, fins_clip):
    g = Q['root_gusset']; b, h = Q['fin_length'], Q['fin_thickness']
    fin_root = ((b + 2 * g) * (h + g), (b + 2 * g) * (h + g) ** 2 / 6); fin_top = (b * h, b * h ** 2 / 6)
    post_root = ((Q['loop_wall'] + g) * (Q['loop_depth'] + g), (Q['loop_depth'] + g) * (Q['loop_wall'] + g) ** 2 / 6)
    arm = (Q['clip_thickness'] * Q['clip_arm_thickness'], Q['clip_thickness'] * Q['clip_arm_thickness'] ** 2 / 6)
    return {'fin, at its root (with gusset)': (h, *fin_root), 'fin, just above the gusset': (h, *fin_top),
            'fins per plain edge, root': (h, fins_plain * fin_root[0], fins_plain * fin_root[1]),
            'fins per clipped edge, root': (h, fins_clip * fin_root[0], fins_clip * fin_root[1]),
            'fins per clipped edge, above gusset': (h, fins_clip * fin_top[0], fins_clip * fin_top[1]),
            'loop post (each of 2), root': (Q['loop_wall'], *post_root),
            'loop bridge (beam over the fin)': (Q['loop_bridge_depth'], Q['loop_depth'] * Q['loop_bridge_depth'], Q['loop_depth'] * Q['loop_bridge_depth'] ** 2 / 6),
            'clip arm (bending, 1 of 2 per clip)': (Q['clip_arm_thickness'], *arm),
            'clip stem': (Q['clip_stem_width'], Q['clip_stem_width'] * Q['clip_thickness'], Q['clip_thickness'] * Q['clip_stem_width'] ** 2 / 6),
            'ridge (per mm of length)': (Q['ridge_height'], Q['ridge_top_width'] + 2 * Q['ridge_height'], None)}
before = sections(dict(P, **BEFORE), BEFORE['fins_plain_edge'], BEFORE['fins_clip_edge'])
after = sections(P, 2, 2)
strain_before = 1.5 * BEFORE['clip_arm_thickness'] * L['barb_deflection'] / BEFORE['clip_arm_length'] ** 2
table = ['| Feature | Thickness before -> after (mm) | Root area before -> after (mm2) | ratio | Section modulus before -> after (mm3) | ratio |',
         '|---|---|---|---|---|---|']
for k in after:
    (tb, ab, zb), (ta, aa, za) = before[k], after[k]
    table.append(f"| {k} | {tb:.1f} -> {ta:.1f} | {ab:.1f} -> {aa:.1f} | {aa / ab:.2f}x | " + (f"{zb:.2f} -> {za:.2f} | {za / zb:.2f}x |" if zb else '- | - |'))
open('checks_strength_table.md', 'w').write('\n'.join(table) + '\n')
per_edge = [k for k in after if k.startswith('fins per') and 'root' in k] + ['loop bridge (beam over the fin)']
strength_ok = all(after[k][1] / before[k][1] >= 3 and after[k][2] / before[k][2] >= 3 for k in per_edge) \
    and after['fins per clipped edge, above gusset'][2] / before['fins per clipped edge, above gusset'][2] >= 3 \
    and P['clip_arm_length'] >= 14.5 and P['clip_root_fillet'] >= P['clip_arm_thickness'] / 2 and P['ridge_height'] >= 1.5 \
    and P['clip_spares'] == 2 and B.clip_strain() <= P['clip_max_strain']
report("strength: every edge's fins and loop bridges have >= 3x the root area and section modulus of the thin version (clipped edges also 3x modulus above the gusset); "
       "clip arm >= 14.5 mm long with fillets >= half its thickness, ridge >= 1.5 mm, 2 spare clips",
       strength_ok, '; '.join(f"{k}: area {after[k][1] / before[k][1]:.2f}x" + (f", modulus {after[k][2] / before[k][2]:.2f}x" if after[k][2] else '') for k in after)
       + f"; clip strain {100 * strain_before:.2f} % -> {100 * B.clip_strain():.2f} %; bridge span {BEFORE['fin_length'] + 0.4:.1f} -> {L['bridge_span']:.1f} mm")

# 9. the same check rejects the old T-key design James printed (proof it catches the real problem)
from old_design import modular_cube_t_keys as old
old_panels, _, _ = old.CubeBuilder().build(white_orig, black_orig)
old_pairs = [(f'{a}-{b}', old_panels[a], old_panels[b]) for a, b in itertools.combinations(names, 2) if old_panels[a].min_gap(old_panels[b], 1.0) < 1.0]
old_ok, old_rows, old_c = printability(old_panels, old.print_pose, old_pairs)
report('printability check FAILS the old T-key design (as James found on the printer)', not old_ok,
       '; '.join(old_rows) + f"; clearance failures {len(old_c['bad'])}, e.g. " + ', '.join(f"{r['pair']} {r['gap_mm']} mm" for r in old_c['bad'][:3]))

# 10. marker tiles: identical to the original, placed on the right faces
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

# 11. tripod thread region identical to the original below the roof start (the thread itself), and its pitch re-measured
r = 11.8
cyl = mf.Manifold.cylinder(P['thread_roof_start'], r, r, 256).translate([bx, by, 0.0])
orig_region = to_manifold(white_orig) ^ cyl
new_region = (panels['left'].transform(invert_affine(face_local_to_assembly('A', S))).translate([cx - 41.0, cy - 41.0, 0])) ^ cyl
sym = (orig_region - new_region).volume() + (new_region - orig_region).volume()
tm = to_trimesh(new_region); v = tm.vertices; rr = np.hypot(v[:, 0] - bx, v[:, 1] - by)
sel = (rr > 2.5) & (rr < 3.55) & (v[:, 2] > 1.6) & (v[:, 2] < 9.6); tv = v[sel]; tr = rr[sel]
phi = np.arctan2(tv[:, 1] - by, tv[:, 0] - bx); crest = tr < 2.62; best = (0, 0)
for pitch in np.arange(1.0, 1.6, 0.0005):
    R_ = abs(np.mean(np.exp(1j * 2 * np.pi * (tv[crest, 2] - pitch * phi[crest] / (2 * np.pi)) / pitch)))
    if R_ > best[0]: best = (R_, pitch)
report(f"tripod thread region identical to original below the roof start (z 0-{P['thread_roof_start']} mm, sym diff < 0.01 mm3); pitch and diameters within 0.05 mm",
       sym < 0.01 and abs(best[1] - 1.2695) < 0.05 and abs(2 * tr.min() - 5.194) < 0.05 and abs(2 * tr.max() - 6.936) < 0.05,
       f'sym diff {sym:.4f} mm3 (region volume {orig_region.volume():.1f} mm3); new pitch {best[1]:.4f} (orig 1.2695), minor {2*tr.min():.3f} (orig 5.194), major {2*tr.max():.3f} (orig 6.936)')

# 11b. no flat downward face at the top of a blind hole (James, 5 Dec 2026 23:24 UTC). The tripod thread is the cube's only
#      blind hole (loops and slots are open at both ends). Its top, from the roof start up, must pass the 60-degree rule with no
#      exemption and hold no flat face, not even a short bridge. Known answer: the original flat ceiling fails.
from modular_cube import thread_roof_geometry
def blind_hole_top(left_panel):
    top = lambda cen: ~((np.hypot(cen[:, 0] - boss_xy[0], cen[:, 1] - boss_xy[1]) < P['thread_roof_base_radius'] + 0.5) & (cen[:, 2] >= P['thread_roof_start'] - 1e-3))
    part = left_panel.transform(print_pose('left')); o = overhang_report(part, top)
    tm = to_trimesh(part); n = tm.face_normals[~top(tm.triangles_center)]
    o['roof_steepest_normal_z'] = round(float(n[:, 2].min()), 4) if len(n) else None    # -0.5 = 60 deg from flat, -1 = flat
    return o['ok'] and not o['bridges'], o
flat_builder = CubeBuilder(dict(overrides, thread_pointed_roof=False))
roof_ok, roof_o = blind_hole_top(panels['left'])
flat_ok, flat_o = blind_hole_top(flat_builder.build(white_orig, black_orig)[0]['left'])
cone_h, cone_tip, boss_top = thread_roof_geometry(P)
report('no flat downward face at the top of a blind hole: the tripod thread ends in a cone that passes the 60-degree rule; the original flat ceiling fails',
       roof_ok and not flat_ok,
       f"cone: base radius {P['thread_roof_base_radius']} mm at z {P['thread_roof_start']}, sides {90 - P['thread_roof_half_angle']:.0f} deg from flat, tip z {cone_tip:.2f}, "
       f"boss top z {boss_top:.2f} ({boss_top - cone_tip:.2f} mm over the tip); flagged {roof_o['flagged_area_mm2']} mm2, flat bridges {len(roof_o['bridges'])}, "
       f"roof's most downward normal z {roof_o['roof_steepest_normal_z']} (-0.5 = 60 deg, -1 = flat); known answer, flat ceiling (must fail, {'fails' if not flat_ok else 'PASSES'}): "
       f"flagged {flat_o['flagged_area_mm2']} mm2 + {sum(b['area_mm2'] for b in flat_o['bridges']):.1f} mm2 as bridge, most downward normal z {flat_o['roof_steepest_normal_z']}")

# 12. fit coupons: pair 1 is the clipped edge (same insertion sweep as the cube); pairs 2-3 are fin + loop with a wider gap
#     above the fin (0.30 / 0.40 mm, in case the bridge sags). Closed, zero overlap, gaps, printable, measured fin-to-bridge gap.
from coupons import coupon, RECEIVER_PRINT, CARRIER_PRINT, FIN_BRIDGE_GAPS
rows, cok, printed_gaps = [], True, []
for i, gap in enumerate(FIN_BRIDGE_GAPS):
    rc, cc_, clp, cbarbs, cb = coupon(overrides, i)
    parts_ = [rc, cc_] + ([clp] if clp is not None else [])
    closed = all(to_trimesh(m).is_watertight for m in parts_)
    overlap = sum((a ^ b).volume() for a, b in itertools.combinations(parts_, 2))
    gaps = [a.min_gap(b, 1.0) for a, b in itertools.combinations(parts_, 2)]
    pr = [(n, overhang_report(m.transform(T)), thin_report(m.transform(T))) for n, m, T in
          [('receiver', rc, RECEIVER_PRINT), ('carrier', cc_, CARRIER_PRINT)] + ([('clip', cb.clip_local(), CLIP_PRINT)] if clp is not None else [])]
    fin_gap = free_travel(cc_ + (clp if clp is not None else mf.Manifold()), rc, np.array([1.0, 0, 0]))
    body = cc_ + (clp - union(cbarbs) if clp is not None else mf.Manifold())
    body_hits, barb_hits, bend = sweep(body, cbarbs, [np.array([1.0, 0, 0])] * len(cbarbs), rc, np.array([0, -1.0, 0]), 15.0)
    # the loop bridge lies in the receiver's print height (u), so its underside snaps to a 0.2 mm layer; the fin's top is
    # a sideways size on the carrier and prints as drawn
    Li = cb.joint_layout(); printed_gap = printed_underside(Li['window_u1']) - Li['fin_u1']; printed_gaps.append(round(printed_gap, 3))
    ok = abs(printed_gap - gap) < 1e-3 and closed and overlap < 1e-6 and min(gaps) >= MIN_CLEARANCE - 1e-3 and all(o['ok'] and t['ok'] for _, o, t in pr) and not body_hits \
        and abs(fin_gap - gap) < 0.01 and (clp is None or (barb_hits and bend is not None and bend <= L['barb_deflection'] + 0.05))
    cok &= ok
    rows.append(f"pair {i + 1} ({i + 1} dimple{'s' * (i > 0)}): fin-to-bridge gap measured {fin_gap:.2f} mm (designed {gap:.2f}), "
                f"as printed on 0.2 mm layers {printed_gap:.2f} mm (bridge underside {Li['window_u1']:.2f} -> {printed_underside(Li['window_u1']):.2f} mm), closed {closed}, "
                f"overlap {overlap:.4f} mm3, smallest gap {min(gaps):.3f} mm, "
                + ', '.join(f"{n}: overhang {o['flagged_area_mm2']} mm2, bridges {[x['span_mm'] for x in o['bridges']]}, thin {t['count']}" for n, o, t in pr)
                + f", body collisions {len(body_hits)}" + (f", barbs pass after bending {bend:.2f} mm" if clp is not None else ''))
cube_gap = printed_underside(L['window_u1']) - L['fin_u1']
cok &= len(set(printed_gaps)) == len(printed_gaps) and abs(cube_gap - P['fin_bridge_gap']) < 1e-3
rows.append(f"cube loops print the same gap as designed: {cube_gap:.2f} mm; the 3 pairs print 3 different gaps: {printed_gaps}")
report('fit coupons: 3 pairs, fin-to-bridge gap 0.20 / 0.40 / 0.60 mm as printed on 0.2 mm layers (3 different), closed, zero overlap, '
       'gaps >= 0.20 mm, printable, carrier slides on', cok,
       '; '.join(rows))

# 12. supports ON (James, 5 Dec 2026 23:16 UTC: print with Bambu's default tree supports, every hole supported). Every shipped
#     project and slice has supports on (not build plate only, no blockers); in the sliced G-code every hole of the plate has support
#     under its bridge, the tripod thread (pointed roof) has none within 6.5 mm of its axis, and every other support segment is a tree's foot on the bed near a hole.
#     Known answer: the 19edd39 cube (3 mm doors, no blocker) sliced the same way must fail (4 of 28 holes empty).
import zipfile
from make_outputs import cube_plate_objects, coupon_plate_objects, part_union, thread_support_free_zone
from support_accounting import account_plate
FOOT_REACH = 15.0     # mm: a bed pad must lie this close to a supported hole
AS_IN_19EDD39 = dict(clip_holder_length=3.0, thread_pointed_roof=False)   # the parameters that differ from the 19edd39 cube
def supports_verdict(gcode, project, plate, thread=None):
    r = account_plate(gcode, project, plate, part_union, thread)
    supported = sum(inside > 0 for inside, *_ in r['per_hole'].values())
    ok = r['reconciles'] and supported == len(r['per_hole']) and r['thread'] == 0 and \
        all(o['bed_pad'] and o['hole_distance'] <= FOOT_REACH for o in r['other'])
    others = '; '.join(f"{o['segments']} at xy {o['xy']} z {o['z'][0]}-{o['z'][1]}: {'bed pad' if o['bed_pad'] else 'standing tree'} "
                       f"{o['hole_distance']} mm from {o['nearest_hole'].split(' (')[0]}" for o in r['other'])
    return ok, (f"{r['total']} support segments, holes supported {supported} of {len(r['per_hole'])}, thread {r['thread']}, "
                f"other {sum(o['segments'] for o in r['other'])} ({others or 'none'}), adds up {r['reconciles']}")
settings_rows, settings_ok = [], True
for name in ('printed_cube_82mm', 'printed_joint_coupon'):
    for path in (f'out/{name}.3mf', f'sliced/{name}/{name}.gcode.3mf'):
        with zipfile.ZipFile(path) as z:
            project = json.loads(z.read('Metadata/project_settings.config')); model = z.read('Metadata/model_settings.config').decode()
        on, plate_only, found = project.get('enable_support'), project.get('support_on_build_plate_only'), model.count('subtype="support_blocker"')
        settings_ok &= on == '1' and plate_only == '0' and found == 0 and 'enable_support' not in model
        settings_rows.append(f'{path}: enable_support "{on}", build plate only "{plate_only}", support blockers {found}')
cube_plate = cube_plate_objects(B, panels, whites, blacks)
cube_ok, cube_row = supports_verdict('sliced/printed_cube_82mm/printed_cube_82mm.gcode.3mf', 'out/printed_cube_82mm.3mf', cube_plate, thread_support_free_zone(B, panels))
coupon_ok, coupon_row = supports_verdict('sliced/printed_joint_coupon/printed_joint_coupon.gcode.3mf', 'out/printed_joint_coupon.3mf', coupon_plate_objects())
old_ok, old_row = supports_verdict('research/supports_on_19edd39.gcode.3mf', 'research/supports_on_19edd39.3mf',
                                   cube_plate_objects(OLD_19EDD39 := CubeBuilder(dict(overrides, **AS_IN_19EDD39)), *(old_built := OLD_19EDD39.build(white_orig, black_orig))),
                                   thread_support_free_zone(OLD_19EDD39, old_built[0]))
report('supports on: every shipped project and slice has supports on, no blockers; every hole of the cube (28) and coupon (4) '
       'holds support, none in the thread, every other support line explained; the 19edd39 cube fails',
       settings_ok and cube_ok and coupon_ok and not old_ok,
       '; '.join(settings_rows) + f"; cube: {cube_row}; coupon: {coupon_row}; known answer, 19edd39 cube with 3 mm doors (must fail, "
       f"{'fails' if not old_ok else 'PASSES'}): {old_row}")

# 13. support removal (James, 5 Dec 2026 23:16 UTC): every hole is open at both ends, so its support can be pushed straight out with
#     a small screwdriver or pick; Bambu leaves its support top gap (support_top_z_distance) under every bridge, the same 0.20 mm
#     as the fin-to-bridge gap. Measured per hole in the sliced G-code (highest support layer vs bridge underside).
from support_accounting import plate_holes, open_directions, account
removal_rows, removal_ok = [], True
for plate, gcode, project in ((cube_plate, 'sliced/printed_cube_82mm/printed_cube_82mm.gcode.3mf', 'out/printed_cube_82mm.3mf'),
                              (coupon_plate_objects(), 'sliced/printed_joint_coupon/printed_joint_coupon.gcode.3mf', 'out/printed_joint_coupon.3mf')):
    with zipfile.ZipFile(project) as z: top_gap = float(json.loads(z.read('Metadata/project_settings.config'))['support_top_z_distance'])
    printed = {n: part_union(parts) for n, parts in plate}
    holes = plate_holes(list(plate), part_union); per_hole = account(gcode, project, holes)['per_hole']
    for name, poly, height in holes:
        ways = open_directions(printed[name.split(' hole')[0]], poly, height)
        gap = round(printed_underside(height) - per_hole[name][2], 2) if per_hole[name][2] is not None else None   # bridge prints on a layer
        removal_ok &= bool(ways) and gap is not None and gap >= top_gap - 1e-6
        spans = [[ways[0], ways[0]]] if ways else []
        for w in ways[1:]:
            if w - spans[-1][1] <= 5: spans[-1][1] = w
            else: spans.append([w, w])
        removal_rows.append(f"{name.split(' (')[0]}: open both ends at {', '.join(f'{a}-{b}' for a, b in spans) or 'none'} deg, "
                            f"support top {gap} mm under the bridge as printed")
    removal_rows.append(f'{project}: support_top_z_distance {top_gap} mm (fin-to-bridge gap {P["fin_bridge_gap"]} mm)')
report('support removal: every hole of the cube and coupon is open at both ends (a straight push-out line clears the part) and its support '
       'stops at least the support top gap under the bridge', removal_ok, '; '.join(removal_rows))

print('SUMMARY', sum(results), 'of', len(results), 'checks passed')
