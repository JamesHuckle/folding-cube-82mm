"""Strict printability check for parts printed on a Bambu X1C (0.4 mm nozzle, 0.2 mm layers, no supports).

Three rules, each a deterministic geometry test:
  1. overhang: no downward-facing surface flatter than 60 degrees from horizontal (normal z < -0.5) unless it lies
     on the bed or is a real bridge: flat, with solid (at least 0.8 mm deep, in the layer just below) under two
     opposite ends, and 5 mm or less between them. Tested by casting rays across the face in 12 directions: a direction
     counts when every ray leaves the face over solid at both ends. A ledge anchored on one side only (a cantilever)
     fails, however short.
  2. thin: no feature thinner than 0.8 mm (two 0.4 mm lines) in any 0.2 mm layer: every layer cross-section is opened
     with a 0.4 mm radius disc; any piece that disappears (larger than a rounded 90-degree corner) is a thin feature.
  3. clearance: every gap between two separate parts that slide, press or seat against each other is at least
     0.20 mm per side (0.15 mm proved too tight on the printed T-key cube).

Use: from printability import overhang_report, thin_report, clearance_report.
"""
import math
import numpy as np, manifold3d as mf, trimesh
from shapely.geometry import Polygon, MultiPolygon, LineString, Point
from shapely.ops import unary_union

STEEPEST_FLAT_ANGLE = 60.0        # degrees from horizontal
MAX_BRIDGE = 5.0                  # mm
MIN_FEATURE = 0.8                 # mm
MIN_CLEARANCE = 0.20              # mm per side
MIN_ANCHOR = 0.8                  # mm of solid under each end of a bridge (two lines)
LAYER = 0.2


def _to_trimesh(m):
    mesh = m.to_mesh()
    return trimesh.Trimesh(np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts), process=True)


def _piece_at(geometry, point, tol=1e-4):
    """the line piece of a (multi)line intersection that touches point, or None"""
    pieces = getattr(geometry, 'geoms', [geometry])
    return next((g for g in pieces if not g.is_empty and g.distance(point) < tol), None)


def bridge_anchors(poly, below, step=0.4):
    """Does solid hold up two opposite ends of the flat downward face poly (shapely, print xy)? below: the layer
    cross-section just under it. Returns the best span direction: dict(anchored, span_mm, angle_deg, end_support_mm)."""
    inner = poly.buffer(-0.1)
    x0, y0, x1, y1 = poly.bounds
    pts = [Point(x, y) for x in np.arange(x0 + step / 2, x1, step) for y in np.arange(y0 + step / 2, y1, step) if inner.contains(Point(x, y))]
    pts = pts or [poly.representative_point()]
    big = 2 * max(x1 - x0, y1 - y0) + 10
    best = dict(anchored=False, span_mm=None, angle_deg=None, end_support_mm=(0.0, 0.0))
    for angle in range(0, 180, 15):
        d = np.array([np.cos(np.radians(angle)), np.sin(np.radians(angle))])
        span, ends = 0.0, [big, big]
        for p in pts:
            c = np.array(p.coords[0])
            chord = _piece_at(LineString([c - big * d, c + big * d]).intersection(poly.buffer(1e-6)), p, 1e-3)
            if chord is None: ends = [0.0, 0.0]; break
            a, b = (np.array(q) for q in (chord.coords[0], chord.coords[-1]))
            if (b - a) @ d < 0: a, b = b, a
            span = max(span, float(np.linalg.norm(b - a)))
            for k, (e, sgn) in enumerate(((a, -1), (b, 1))):
                ray = LineString([e, e + sgn * 3.0 * d])
                piece = _piece_at(ray.intersection(below), Point(e), 0.02)
                ends[k] = min(ends[k], piece.length if piece is not None else 0.0)
            if min(ends) < MIN_ANCHOR: break
        ok = min(ends) >= MIN_ANCHOR
        row = dict(anchored=ok, span_mm=round(span, 2), angle_deg=angle, end_support_mm=(round(min(ends[0], 3.0), 2), round(min(ends[1], 3.0), 2)))
        if ok and (not best['anchored'] or span < best['span_mm']): best = row
        elif not best['anchored'] and sorted(row['end_support_mm']) > sorted(best['end_support_mm']): best = row
    return best


def overhang_report(part, exclude=None):
    """part: manifold in print pose (bed at z = min z). exclude(xy centres) -> bool mask of triangles to skip.
    Returns dict(ok, regions=[...], worst_normal_z, flagged_area_mm2, bridges=[...]); every bridge carries its
    span and the solid depth under each end (end_support_mm)."""
    tm = _to_trimesh(part)
    z_min = tm.bounds[0][2]
    tm.apply_translation([0, 0, -z_min])
    n = tm.face_normals; tri = tm.triangles; cen = tm.triangles_center; area = tm.area_faces
    limit = -np.cos(np.radians(STEEPEST_FLAT_ANGLE)) - 1e-4        # normal z below this = flatter than 60 deg, facing down
    down = n[:, 2] < limit
    on_bed = np.all(tri[:, :, 2] < 1e-3, axis=1)
    cand = down & ~on_bed
    if exclude is not None: cand &= ~exclude(cen)
    regions, bridges = [], []
    idx = np.nonzero(cand)[0]
    if len(idx):
        sub = tm.submesh([idx], append=True, repair=False)
        sub_idx = idx
        labels = trimesh.graph.connected_component_labels(sub.face_adjacency, node_count=len(sub.faces))
        for lab in np.unique(labels):
            sel = sub_idx[labels == lab]
            flat = np.all(n[sel, 2] < -0.9999)
            poly = unary_union([Polygon(t[:, :2]).buffer(1e-6) for t in tri[sel] if Polygon(t[:, :2]).area > 1e-9])
            height = float(cen[sel, 2].mean())
            info = dict(area_mm2=round(float(area[sel].sum()), 3), height_mm=round(height, 2),
                        normal_z=round(float(n[sel, 2].min()), 4), at_xy=np.round(cen[sel][:, :2].mean(0), 1).tolist(), flat=bool(flat),
                        footprint=poly)
            if flat and not poly.is_empty:
                info.update(bridge_anchors(poly, _layer_polygons(part, z_min + height - LAYER / 2)))
                if info['anchored'] and info['span_mm'] <= MAX_BRIDGE: bridges.append(info); continue
            regions.append(info)
    regions.sort(key=lambda r: -r['area_mm2'])
    return dict(ok=not regions, regions=regions, bridges=bridges,
                flagged_area_mm2=round(sum(r['area_mm2'] for r in regions), 3),
                worst_normal_z=round(float(n[~on_bed, 2].min()), 4) if (~on_bed).any() else None)


def _layer_polygons(part, z):
    polys = []
    for ring in part.slice(z).to_polygons():
        p = np.asarray(ring)
        if len(p) >= 3: polys.append(Polygon(p).simplify(1e-4))   # drops in-line vertices, which upset the opening test
    # even-odd: outer rings and holes come together from to_polygons
    shape = Polygon()
    for p in sorted(polys, key=lambda q: -abs(q.area)):
        if not p.is_valid: p = p.buffer(0)
        shape = shape.symmetric_difference(p)
    return shape


def thin_report(part, exclude_xy=None, min_feature=MIN_FEATURE, corner_allowance=0.1):
    """part in print pose. Flags any layer piece narrower than min_feature. exclude_xy: shapely geometry to ignore."""
    b = np.array(part.bounding_box()); z0, z1 = b[2], b[5]
    r = min_feature / 2 - 1e-3
    hits = []
    for z in np.arange(z0 + LAYER / 2, z1, LAYER):
        shape = _layer_polygons(part, z)
        if shape.is_empty: continue
        opened = shape.buffer(-r, join_style=2).buffer(r, join_style=1)
        lost = shape.difference(opened).buffer(-1e-3).buffer(1e-3)   # split corner bits joined only by zero-width round-off slivers
        if exclude_xy is not None: lost = lost.difference(exclude_xy)
        pieces = list(lost.geoms) if hasattr(lost, 'geoms') else [lost]
        for g in pieces:
            if g.area > corner_allowance:
                hits.append(dict(z=round(float(z - z0), 2), area_mm2=round(g.area, 3), at_xy=np.round(np.array(g.centroid.coords[0]), 1).tolist(),
                                 width_mm=round(2 * g.area / max(g.length, 1e-9), 2)))
    return dict(ok=not hits, hits=hits[:20], count=len(hits))


def printed_underside(height, layer=LAYER):
    """Where a downward face at `height` above the bed really prints: the slicer fills a layer only when its
    mid-height is inside the part, so the underside moves up to the next layer boundary b with b + layer / 2 > height."""
    return round(max(0, math.floor((height - layer / 2) / layer + 1e-9) + 1) * layer, 4)


def clearance_report(pairs, search=1.0):
    """pairs: list of (label, solid_a, solid_b) in their assembled pose. Each pair's smallest gap must be >= 0.20."""
    rows = []
    for label, a, b in pairs:
        g = a.min_gap(b, search)
        overlap = (a ^ b).volume()
        rows.append(dict(pair=label, gap_mm=round(float(g), 3), overlap_mm3=round(float(overlap), 4)))
    bad = [r for r in rows if r['gap_mm'] < MIN_CLEARANCE - 1e-3 or r['overlap_mm3'] > 1e-6]
    return dict(ok=not bad, bad=bad, rows=rows, smallest=min(rows, key=lambda r: r['gap_mm']) if rows else None)


def bridge_rule_test_parts():
    """Known answers for the bridge rule, in print pose on a 3 mm base like a panel:
    a 3 mm cantilever ledge (must fail), the cube's 4.4 mm loop bridge shape (must pass), a 6 mm bridge (too long)."""
    base = lambda w: mf.Manifold.cube([w, 4.0, 3.0])
    post = lambda x: mf.Manifold.cube([1.2, 4.0, 3.2]).translate([x, 0, 2.99])
    roof = lambda x0, x1: mf.Manifold.cube([x1 - x0, 4.0, 1.2]).translate([x0, 0, 5.0])
    ledge = base(9.0) + mf.Manifold.cube([4.0, 4.0, 3.2]).translate([0, 0, 2.99]) + mf.Manifold.cube([3.0, 4.0, 1.2]).translate([4.0, 0, 5.0])
    loop = base(6.8) + post(0) + post(5.6) + roof(0, 6.8)
    long_bridge = base(8.4) + post(0) + post(7.2) + roof(0, 8.4)
    return {'cantilever_ledge_3mm': (ledge, False), 'loop_bridge_4.4mm': (loop, True), 'bridge_6.0mm_too_long': (long_bridge, False)}
