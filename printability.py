"""Strict printability check for parts printed on a Bambu X1C (0.4 mm nozzle, 0.2 mm layers, no supports).

Three rules, each a deterministic geometry test:
  1. overhang: no downward-facing surface flatter than 60 degrees from horizontal (normal z < -0.5) unless it lies
     on the bed or is a flat bridge whose span (narrowest width, measured as twice the largest inscribed circle radius)
     is 5 mm or less.
  2. thin: no feature thinner than 0.8 mm (two 0.4 mm lines) in any 0.2 mm layer: every layer cross-section is opened
     with a 0.4 mm radius disc; any piece that disappears (larger than a rounded 90-degree corner) is a thin feature.
  3. clearance: every gap between two separate parts that slide, press or seat against each other is at least
     0.20 mm per side (0.15 mm proved too tight on the printed T-key cube).

Use: from printability import overhang_report, thin_report, clearance_report.
"""
import numpy as np, manifold3d as mf, trimesh
from shapely.geometry import Polygon, MultiPolygon
from shapely.ops import unary_union

STEEPEST_FLAT_ANGLE = 60.0        # degrees from horizontal
MAX_BRIDGE = 5.0                  # mm
MIN_FEATURE = 0.8                 # mm
MIN_CLEARANCE = 0.20              # mm per side
LAYER = 0.2


def _to_trimesh(m):
    mesh = m.to_mesh()
    return trimesh.Trimesh(np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts), process=True)


def _inscribed_span(poly):
    """twice the radius of the largest circle that fits in the polygon (binary search on negative buffers)"""
    lo, hi = 0.0, max(poly.bounds[2] - poly.bounds[0], poly.bounds[3] - poly.bounds[1])
    for _ in range(30):
        mid = (lo + hi) / 2
        if poly.buffer(-mid).is_empty: hi = mid
        else: lo = mid
    return 2 * lo


def overhang_report(part, exclude=None):
    """part: manifold in print pose (bed at z = min z). exclude(xy centres) -> bool mask of triangles to skip.
    Returns dict(ok, regions=[...], worst_normal_z, flagged_area_mm2, bridges=[...])."""
    tm = _to_trimesh(part)
    tm.apply_translation([0, 0, -tm.bounds[0][2]])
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
            span = _inscribed_span(poly) if flat and not poly.is_empty else None
            info = dict(area_mm2=round(float(area[sel].sum()), 3), height_mm=round(float(cen[sel, 2].mean()), 2),
                        normal_z=round(float(n[sel, 2].min()), 4), at_xy=np.round(cen[sel][:, :2].mean(0), 1).tolist(),
                        flat=bool(flat), span_mm=None if span is None else round(span, 2))
            if flat and span is not None and span <= MAX_BRIDGE: bridges.append(info)
            else: regions.append(info)
    regions.sort(key=lambda r: -r['area_mm2'])
    return dict(ok=not regions, regions=regions, bridges=bridges,
                flagged_area_mm2=round(sum(r['area_mm2'] for r in regions), 3),
                worst_normal_z=round(float(n[~on_bed, 2].min()), 4) if (~on_bed).any() else None)


def _layer_polygons(part, z):
    polys = []
    for ring in part.slice(z).to_polygons():
        p = np.asarray(ring)
        if len(p) >= 3: polys.append(Polygon(p))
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
        lost = shape.difference(opened)
        if exclude_xy is not None: lost = lost.difference(exclude_xy)
        pieces = list(lost.geoms) if hasattr(lost, 'geoms') else [lost]
        for g in pieces:
            if g.area > corner_allowance:
                hits.append(dict(z=round(float(z - z0), 2), area_mm2=round(g.area, 3), at_xy=np.round(np.array(g.centroid.coords[0]), 1).tolist(),
                                 width_mm=round(2 * g.area / max(g.length, 1e-9), 2)))
    return dict(ok=not hits, hits=hits[:20], count=len(hits))


def clearance_report(pairs, search=1.0):
    """pairs: list of (label, solid_a, solid_b) in their assembled pose. Each pair's smallest gap must be >= 0.20."""
    rows = []
    for label, a, b in pairs:
        g = a.min_gap(b, search)
        overlap = (a ^ b).volume()
        rows.append(dict(pair=label, gap_mm=round(float(g), 3), overlap_mm3=round(float(overlap), 4)))
    bad = [r for r in rows if r['gap_mm'] < MIN_CLEARANCE - 1e-3 or r['overlap_mm3'] > 1e-6]
    return dict(ok=not bad, bad=bad, rows=rows, smallest=min(rows, key=lambda r: r['gap_mm']) if rows else None)
