"""Where Bambu Studio's tree support goes on a sliced plate, hole by hole.

Every hole of the design is a short bridge: 24 fin loops and 4 clip-slot holders ("doors") on the cube. Its footprint is
the bridge's downward face, found in the geometry by printability.overhang_report on each plate object as placed.
Each 'Support' / 'Support interface' extrusion segment of the G-code is put in exactly one bucket:
  - 'thread': within the support-free radius of the tripod thread's axis (must stay empty: the thread's pointed roof
    needs no support);
  - a hole: under that hole's bridge footprint (0.5 mm margin), below the bridge;
  - 'base of <hole>': a tree that reaches a hole but stands outside its footprint (for loops near a panel edge the
    tree grows from the bed beside the panel and climbs in through the open end of the loop);
  - 'other': everything else, listed one tree at a time with its nearest hole; a 'bed pad' (first two layers only)
    is the foot of a tree, printed on the bed where the tree lands beside the panel.
The buckets always add up to the total number of support segments in the G-code."""
import collections
import numpy as np
from shapely.geometry import Point
from shapely.prepared import prep
from gcode_features import read_gcode, object_footprints, analyse
from shapely.geometry import LineString
from printability import overhang_report, _layer_polygons

SUPPORT_FEATURES = ('Support', 'Support interface')
HOLE_MARGIN, TREE_LINK = 0.5, 1.5            # mm
BED_PAD_TOP = 0.4                            # a tree's foot: support lines only on the first two layers


def plate_holes(plate_objects, part_union):
    """[(name, footprint polygon, bridge underside z)] for every bridge of every plate object (as passed to write_3mf)."""
    holes = []
    for name, parts in plate_objects:
        bridges = overhang_report(part_union(parts))['bridges']
        for k, b in enumerate(sorted(bridges, key=lambda b: (b['height_mm'], b['at_xy']))):
            holes.append((f"{name} hole {k + 1} (z {b['height_mm']:.1f}, xy {b['at_xy'][0]:.1f}, {b['at_xy'][1]:.1f})", b['footprint'], b['height_mm']))
    return holes


def account(gcode_path, project_3mf, holes, thread=None):
    """thread: (plate xy of the tripod thread's axis, radius of the zone that must stay free of support)"""
    # returns dict(total, per_hole={name: (in footprint, tree base outside)}, thread, other=[tree rows], reconciles)
    _, _, points = analyse(read_gcode(gcode_path), object_footprints(project_3mf), watch=SUPPORT_FEATURES)
    segments = [p for f in SUPPORT_FEATURES for p in points.get(f, [])]
    regions = [(name, prep(poly.buffer(HOLE_MARGIN)), z) for name, poly, z in holes]
    bucket = []
    for _, x, y, z in segments:
        if thread is not None and np.hypot(x - thread[0][0], y - thread[0][1]) < thread[1]: bucket.append('thread'); continue
        bucket.append(next((name for name, region, top in regions if z < top and region.contains(Point(x, y))), None))
    # trees: segments closer than TREE_LINK in xy belong to one tree; a tree touching a hole is that hole's base
    xy = np.array([(x, y) for _, x, y, _ in segments]).reshape(-1, 2); parent = list(range(len(segments)))
    def root(i):
        while parent[i] != i: parent[i] = parent[parent[i]]; i = parent[i]
        return i
    for i in range(len(segments)):
        for j in np.nonzero(np.hypot(*(xy[i + 1:] - xy[i]).T) < TREE_LINK)[0] + i + 1: parent[root(j)] = root(i)
    tree_hole = {}
    for i, b in enumerate(bucket):
        if b not in (None, 'thread'): tree_hole.setdefault(root(i), b)
    per_hole = {name: [0, 0, None] for name, _, _ in holes}; thread = 0; others = collections.defaultdict(list)
    for i, b in enumerate(bucket):
        if b == 'thread': thread += 1
        elif b is not None:
            per_hole[b][0] += 1; per_hole[b][2] = max(per_hole[b][2] or 0.0, segments[i][3])   # highest support layer under the bridge
        elif root(i) in tree_hole: per_hole[tree_hole[root(i)]][1] += 1
        else: others[root(i)].append(segments[i])
    other = []
    for g in others.values():
        centre = Point(np.mean([(p[1], p[2]) for p in g], 0))
        name, poly, _ = min(holes, key=lambda h: h[1].distance(centre)) if holes else (None, None, None)
        other.append(dict(object=g[0][0], xy=np.round(np.array(centre.coords[0]), 1).tolist(), segments=len(g),
                          z=(round(min(p[3] for p in g), 2), round(max(p[3] for p in g), 2)),
                          nearest_hole=name, hole_distance=round(poly.distance(centre), 1) if poly is not None else None,
                          bed_pad=max(p[3] for p in g) <= BED_PAD_TOP))
    counted = sum(a + b for a, b, _ in per_hole.values()) + thread + sum(o['segments'] for o in other)
    return dict(total=len(segments), per_hole=per_hole, thread=thread, other=sorted(other, key=lambda o: (str(o['object']), o['xy'])),
                reconciles=counted == len(segments))


def print_account(result):
    holes = result['per_hole']
    print(f"support segments: {result['total']}; holes with support {sum(a > 0 for a, *_ in holes.values())} of {len(holes)}; "
          f"in the thread {result['thread']}; other trees {len(result['other'])} ({sum(o['segments'] for o in result['other'])} segments); "
          f"adds up: {result['reconciles']}")
    print('hole | segments under its bridge | tree base outside it | top support layer z (mm)')
    for name, (inside, base, top) in holes.items(): print(f'{name} | {inside} | {base} | {top}')
    for o in result['other']:
        print(f"other: {o['object']} xy {o['xy']} z {o['z'][0]}-{o['z'][1]} mm, {o['segments']} segments, "
              f"{'bed pad (tree foot)' if o['bed_pad'] else 'standing tree'} {o['hole_distance']} mm from {o['nearest_hole']}")


def account_plate(gcode_path, project_3mf, plate_objects, part_union, thread=None):
    """account() for a plate as passed to write_3mf: holes from its printed parts"""
    printed = [(name, [p for p in parts if len(p) == 3 or p[3] == 'normal_part']) for name, parts in plate_objects]
    return account(gcode_path, project_3mf, plate_holes(printed, part_union), thread)


def open_directions(part, footprint, height, below=0.5, step_deg=5):
    """Directions (degrees, 0-180) in which a straight line through the middle of a hole, `below` mm under its bridge,
    leaves the printed part on both sides without touching solid: a support in the hole can be pushed out that way."""
    solid = _layer_polygons(part, height - below); c = footprint.centroid; far = 500.0
    out = []
    for a in np.arange(0, 180, step_deg):
        d = np.array([np.cos(np.radians(a)), np.sin(np.radians(a))]) * far
        if not LineString([(c.x - d[0], c.y - d[1]), (c.x + d[0], c.y + d[1])]).intersects(solid): out.append(int(a))
    return out
