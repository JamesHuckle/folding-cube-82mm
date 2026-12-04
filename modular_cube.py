"""Modular 82 mm marker cube: six separate rigid panels that lock together with 45-degree T-keys.

Every joint surface lies on one of the two 45-degree diagonals of its corner, so each panel prints
outer face down with no support and no overhang steeper than 45 degrees.

Assembly roles (assembly coordinates, cube spans 0..82 on every axis):
  left   (x=0)  original face A, carries the 1/4"-20 thread; holds slots on all four edges
  right  (x=82) original face E; holds slots on all four edges
  bottom (z=0)  original face B; slides in from the front along left/right (+y)
  back   (y=82) original face C; slides down between left/right and lands on bottom's mitre
  top    (z=82) original face F; slides in from the front along left/right and lands on back's mitre
  front  (y=0)  original face D, the key: pushed straight in through gaps in the slot lips,
                then slid down onto bottom's mitre, where a wedge on its key segments holds it.
"""
import json, math, sys
import numpy as np, manifold3d as mf, trimesh
from lxml import etree
from shapely.geometry import MultiPoint

PARAMETERS = dict(
    cube_size=82.0,
    panel_thickness=3.0,
    clearance=0.15,             # sliding gap per side on every joint face
    rail_reach=10.1,            # inner rail ends this far from the outer edge, measured along the mitre diagonal
    key_centre=6.7,             # key centre distance from the outer edge along the mitre diagonal
    neck_width=2.0, neck_length=1.5, head_width=4.0, head_depth=1.2,
    rail_end_gap=12.0,          # rails and keys stop this far from each cube corner
    rail_segments=0, rail_segment_length=12.0,   # sliding edges: 0 = one continuous rail (3 x 12 mm saved 3 g but added 2 min)
    seat_ramp_length=10.0,      # last part of each sliding key that tightens to seat_clearance
    seat_clearance=0.03,
    key_slide=8.0,              # front panel slides down this far after being pushed in
    key_segments=3, key_segment_length=7.6, key_segment_pitch=21.0,
    key_wedge_interference=0.08,  # front key segments press the slot lips this much at the end of the slide
    stop_extra=0.2,             # blind slot ends sit this far past the seated key so the mitres seat first
    notch_width=14.0, notch_depth=3.0,
    boss_copy_radius=11.85,     # 1/4"-20 tripod thread boss copied unchanged from the original model
)
ROOT2 = math.sqrt(2.0)
FACES = {'left': (0, -1), 'right': (0, 1), 'front': (1, -1), 'back': (1, 1), 'bottom': (2, -1), 'top': (2, 1)}
# original net face -> assembly role, and face-local (a, b, depth) -> assembly affine rows (S = cube size)
ORIGINAL_FACE_ROLE = {'A': 'left', 'E': 'right', 'B': 'bottom', 'C': 'back', 'F': 'top', 'D': 'front'}
ORIGINAL_FACE_CENTRES = {'A': (41.1, 41.1), 'B': (122.312, 41.1), 'C': (41.1, 122.312),
                         'D': (125.1, 125.312), 'E': (206.312, 125.312), 'F': (206.312, 44.1)}
ORIGINAL_BOSS_CENTRE = (41.014, 41.136)   # original 1/4"-20 tripod thread boss, net coordinates


def face_local_to_assembly(original_face, S):
    rows = {'A': ([0, 0, 1], [0, 1, 0], [-1, 0, 0], [0, 0, S]),
            'B': ([1, 0, 0], [0, 1, 0], [0, 0, 1], [0, 0, 0]),
            'C': ([0, 1, 0], [0, 0, -1], [-1, 0, 0], [0, S, S]),
            'E': ([0, 0, -1], [1, 0, 0], [0, -1, 0], [S, 0, S]),
            'D': ([1, 0, 0], [0, 0, 1], [0, -1, 0], [0, 0, S]),
            'F': ([0, 1, 0], [1, 0, 0], [0, 0, -1], [0, 0, S])}[original_face]
    M = np.zeros((3, 4)); M[:, :3] = np.array(rows[:3], float); M[:, 3] = rows[3]
    return M


def invert_affine(M):
    R = M[:, :3]; Ri = R.T
    out = np.zeros((3, 4)); out[:, :3] = Ri; out[:, 3] = -Ri @ M[:, 3]; return out


def to_manifold(mesh):
    return mf.Manifold(mf.Mesh(vert_properties=np.asarray(mesh.vertices, np.float32),
                               tri_verts=np.asarray(mesh.faces, np.uint32)))


def to_trimesh(manifold):
    m = manifold.to_mesh()
    return trimesh.Trimesh(np.asarray(m.vert_properties)[:, :3], np.asarray(m.tri_verts), process=False)


def load_original(path='original/unz/3D/3dmodel.model'):
    ns = {'m': 'http://schemas.microsoft.com/3dmanufacturing/core/2015/02'}
    tree = etree.parse(path); bodies = {}
    for obj in tree.findall('.//m:object', ns):
        mesh = obj.find('m:mesh', ns)
        if mesh is None: continue
        v = np.array([[float(x.get(a)) for a in 'xyz'] for x in mesh.find('m:vertices', ns)])
        f = np.array([[int(x.get(a)) for a in ('v1', 'v2', 'v3')] for x in mesh.find('m:triangles', ns)])
        bodies[obj.get('id')] = trimesh.Trimesh(v, f, process=True)
    return bodies['1'], bodies['2']   # white, black


class CubeBuilder:
    def __init__(self, parameters=None, wedge=True):
        self.P = dict(PARAMETERS, **(parameters or {}))
        P = self.P
        self.S, self.t, self.c = P['cube_size'], P['panel_thickness'], P['clearance']
        self.h = self.c / 2
        self.wedge = wedge

    # ---------- plane helpers ----------
    def depth_form(self, face):
        axis, sign = FACES[face]; a = np.zeros(3)
        if sign < 0: a[axis] = 1.0; return a, 0.0
        a[axis] = -1.0; return a, self.S

    @staticmethod
    def keep(m, a, k):   # keep points with a.P >= k
        n = np.linalg.norm(a); return m.trim_by_plane((a / n).tolist(), k / n)

    def slab(self, face):
        axis, sign = FACES[face]; lo = [0.0] * 3; size = [self.S] * 3
        size[axis] = self.t; lo[axis] = 0.0 if sign < 0 else self.S - self.t
        return mf.Manifold.cube(size).translate(lo)

    def keep_mitre(self, m, own, other):   # own keeps d_own <= d_other - h*sqrt2
        a1, b1 = self.depth_form(own); a2, b2 = self.depth_form(other)
        return self.keep(m, a2 - a1, b1 - b2 + self.h * ROOT2)

    def keep_beyond(self, m, owner):        # keep d_owner >= t + h (butt joint, owner keeps the corner)
        a, b = self.depth_form(owner); return self.keep(m, a, self.t + self.h - b)

    def keep_past_mitre(self, m, a_face, b_face):   # keep d_a >= d_b + h*sqrt2 (b's side of the a-b mitre)
        a1, b1 = self.depth_form(a_face); a2, b2 = self.depth_form(b_face)
        return self.keep(m, a1 - a2, self.h * ROOT2 - b1 + b2)

    def keep_within(self, m, face, limit):  # keep d_face <= limit
        a, b = self.depth_form(face); return self.keep(m, -a, b - limit)

    # ---------- edge frame: (u, v, s) -> assembly, u = depth into A, v = depth into B ----------
    def edge_matrix(self, A, B):
        axA, sA = FACES[A]; axB, sB = FACES[B]; axE = 3 - axA - axB
        nA = np.zeros(3); nA[axA] = sA; nB = np.zeros(3); nB[axB] = sB; e = np.zeros(3); e[axE] = 1
        P0 = np.zeros(3); P0[axA] = 0 if sA < 0 else self.S; P0[axB] = 0 if sB < 0 else self.S
        M = np.zeros((3, 4)); M[:, 0] = -nA; M[:, 1] = -nB; M[:, 2] = e; M[:, 3] = P0
        return M

    @staticmethod
    def pq_to_uv(points):
        return np.array([[(p - q) / ROOT2, (p + q) / ROOT2] for p, q in points])

    def prism(self, M, polygon_pq, s0, s1):
        uv = self.pq_to_uv(polygon_pq)
        x, y = uv[:, 0], uv[:, 1]
        if 0.5 * np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y) < 0: uv = uv[::-1]
        solid = mf.CrossSection([uv]).extrude(s1 - s0).translate([0, 0, s0])
        return solid.transform(M)

    def tapered_box(self, M, rect_a, s_a, rect_b, s_b):
        pts = []
        for rect, s in ((rect_a, s_a), (rect_b, s_b)):
            p0, p1, q0, q1 = rect
            for p, q in ((p0, q0), (p1, q0), (p1, q1), (p0, q1)):
                u, v = (p - q) / ROOT2, (p + q) / ROOT2
                pts.append(M[:, :3] @ np.array([u, v, s]) + M[:, 3])
        return mf.Manifold.hull_points(np.array(pts))

    @staticmethod
    def rect(p0, p1, q0, q1): return [(p0, q0), (p1, q0), (p1, q1), (p0, q1)]

    # ---------- key geometry in the (p, q) frame; A side is q > 0 ----------
    def key_rects(self, dilate_p=0.0, dilate_q_back=0.0, dilate_q_front=0.0):
        P = self.P; kc, wn, wh, dn, dh = P['key_centre'], P['neck_width'], P['head_width'], P['neck_length'], P['head_depth']
        neck = (kc - wn / 2, kc + wn / 2, -dn - 0.01, self.h + 0.4)
        head = (kc - wh / 2 - dilate_p, kc + wh / 2 + dilate_p, -(dn + dh) - dilate_q_front, -dn + dilate_q_back)
        return neck, head

    def slot_rects(self):
        P = self.P; kc, wn, wh, dn, dh, c = P['key_centre'], P['neck_width'], P['head_width'], P['neck_length'], P['head_depth'], self.c
        neck = (kc - wn / 2 - c, kc + wn / 2 + c, -dn - 0.01, 1.0)
        head = (kc - wh / 2 - c, kc + wh / 2 + c, -(dn + dh) - c, -dn + c)
        return neck, head

    def rail(self, M, side, s0, s1):
        t, h, pr = self.t, self.h, self.P['rail_reach']; overlap = 0.4
        p_lo = h + t * ROOT2 - overlap; q_hi = pr - t * ROOT2 + overlap
        tri = [(p_lo, h), (pr, h), (pr, q_hi)]
        if side == 'B': tri = [(p, -q) for p, q in tri]
        return self.prism(M, tri, s0, s1)

    def joint_report(self):
        P, c, h, t = self.P, self.c, self.h, self.t
        kc, wn, wh, dn, dh, pr = P['key_centre'], P['neck_width'], P['head_width'], P['neck_length'], P['head_depth'], P['rail_reach']
        sn, sh = self.slot_rects()
        return {
            'lip_thickness_mm': round(dn - c - h, 3),
            'neck_width_mm': wn, 'head_depth_mm': dh,
            'slot_to_outer_face_wall_mm': round((sh[0] + sh[2]) / ROOT2, 3),
            'slot_to_rail_top_wall_mm': round(pr - sh[1], 3),
            'rail_reach_from_each_outer_face_mm': round(pr * ROOT2 - t, 3),
            'rail_gap_at_corners_mm': round(P['rail_end_gap'] - (pr * ROOT2 - t), 3),
        }

    # ---------- the keyed edges ----------
    def keyed_edges(self):
        S, e0 = self.S, self.P['rail_end_gap']
        out = []
        for B in ('left', 'right'):
            out.append(dict(A='bottom', B=B, kind='slide', travel=+1))   # s axis = +y, enters from y=0
            out.append(dict(A='top', B=B, kind='slide', travel=+1))
            out.append(dict(A='back', B=B, kind='slide', travel=-1))     # s axis = +z, enters from z=82
            out.append(dict(A='front', B=B, kind='bayonet', travel=-1))
        return out

    def segment_starts(self):
        P = self.P; return [P['rail_end_gap'] + i * P['key_segment_pitch'] for i in range(P['key_segments'])]

    def bayonet_parts(self, M, starts, s_lo):
        """Front-key joint: short key segments (wedged at their top end), a slot under the lip for the slide,
        and an entry gap in the lip above each seated segment. Returns (key solids for A, cut solids for B)."""
        P, c = self.P, self.c; hl, slide = P['key_segment_length'], P['key_slide']
        neck, head = self.key_rects(); slot_neck, slot_head = self.slot_rects()
        wedge = (c + P['key_wedge_interference']) if self.wedge else 0.0
        _, head_wedged = self.key_rects(0.0, wedge, 0.0)
        keys, cuts = [], []
        for z in starts:
            keys.append(self.prism(M, self.rect(*neck[:2], *neck[2:]), z, z + hl))
            keys.append(self.tapered_box(M, head, z, head_wedged, z + hl))   # widest at the top (trailing) end
        s_hi = starts[-1] + hl + slide + c
        cuts += [self.prism(M, self.rect(*slot_neck[:2], *slot_neck[2:]), s_lo, s_hi),
                 self.prism(M, self.rect(*slot_head[:2], *slot_head[2:]), s_lo, s_hi)]
        for z in starts:
            # entry gap: everything the key segment passes through while being pushed in along -u;
            # its far side rises at 45 degrees (constant p) so the slot panel has no flat ceiling
            p0, p1, q0 = slot_head[0], slot_head[1], slot_head[2]; q_end = 1.0
            gap = [(p0, q0), (p1, q0), (p1, q_end), (p0 + q0 - q_end, q_end)]
            cuts.append(self.prism(M, gap, z + slide - c, z + slide + hl + c))
        return keys, cuts

    def edge_parts(self, edge):
        """Return (parts added to A, parts added to B, parts cut from B)."""
        P, S, c = self.P, self.S, self.c; e0 = P['rail_end_gap']
        M = self.edge_matrix(edge['A'], edge['B'])
        neck, head = self.key_rects()
        slot_neck, slot_head = self.slot_rects()
        cutB = []
        if edge['kind'] == 'slide':
            # rails and keys as short segments (less plastic, same lock); slots stay continuous for sliding
            n, Ls = P['rail_segments'], P['rail_segment_length']
            spans = [(a, a + Ls) for a in np.linspace(e0, S - e0 - Ls, n)] if n else [(e0, S - e0)]
            addA = [self.rail(M, 'A', a, b) for a, b in spans]
            addB = [self.rail(M, 'B', a, b) for a, b in spans]
            ramp = min(P['seat_ramp_length'], spans[0][1] - spans[0][0]); d_end = c - P['seat_clearance']
            _, head_wide = self.key_rects(d_end, d_end, d_end)
            trailing = 0 if edge['travel'] > 0 else len(spans) - 1   # the key segment that enters last
            for k, (a, b) in enumerate(spans):
                addA.append(self.prism(M, self.rect(*neck[:2], *neck[2:]), a, b))
                if k != trailing:
                    addA.append(self.prism(M, self.rect(*head[:2], *head[2:]), a, b))
                elif edge['travel'] > 0:   # widest at its low-s (trailing) end
                    addA.append(self.tapered_box(M, head_wide, a, head, a + ramp))
                    if b - a > ramp: addA.append(self.prism(M, self.rect(*head[:2], *head[2:]), a + ramp - 0.01, b))
                else:
                    if b - a > ramp: addA.append(self.prism(M, self.rect(*head[:2], *head[2:]), a, b - ramp + 0.01))
                    addA.append(self.tapered_box(M, head, b - ramp, head_wide, b))
            if edge['travel'] > 0: s_lo, s_hi = -1.0, S - e0 + c + P['stop_extra']
            else: s_lo, s_hi = e0 - c - P['stop_extra'], S + 1.0
            cutB += [self.prism(M, self.rect(*slot_neck[:2], *slot_neck[2:]), s_lo, s_hi),
                     self.prism(M, self.rect(*slot_head[:2], *slot_head[2:]), s_lo, s_hi)]
        else:  # bayonet: short key segments, gaps in the lips, short slide down
            addA = [self.rail(M, 'A', e0, S - e0)]
            addB = [self.rail(M, 'B', e0, S - e0)]
            keys, cuts = self.bayonet_parts(M, self.segment_starts(), e0 - c - P['stop_extra'])
            addA += keys; cutB += cuts
        return addA, addB, cutB

    # ---------- panels ----------
    def bare_panel(self, face):
        m = self.slab(face)
        constraints = {
            'left':   [('mitre', 'front'), ('mitre', 'back'), ('mitre', 'bottom'), ('mitre', 'top')],
            'right':  [('mitre', 'front'), ('mitre', 'back'), ('mitre', 'bottom'), ('mitre', 'top')],
            'front':  [('mitre', 'bottom')],
            'back':   [('mitre', 'left'), ('mitre', 'right'), ('mitre', 'bottom'), ('mitre', 'top')],
            'bottom': [('mitre', 'left'), ('mitre', 'right'), ('mitre', 'front'), ('mitre', 'back')],
            'top':    [('mitre', 'left'), ('mitre', 'right'), ('mitre', 'back'), ('beyond', 'front')],
        }[face]
        for kind, other in constraints:
            m = self.keep_mitre(m, face, other) if kind == 'mitre' else self.keep_beyond(m, other)
        if face == 'front':
            # front owns the two top corner columns above the left/right-top mitres (top stops at front's inner face)
            for side in ('left', 'right'):
                m = self.keep_mitre(m, 'front', side) + self.keep_past_mitre(m, side, 'top')
        return m

    def build(self, original_white=None, original_black=None):
        S = self.S
        panels = {f: self.bare_panel(f) for f in FACES}
        adds = {f: [] for f in FACES}; cuts = {f: [] for f in FACES}
        for edge in self.keyed_edges():
            addA, addB, cutB = self.edge_parts(edge)
            adds[edge['A']] += addA; adds[edge['B']] += addB; cuts[edge['B']] += cutB
        for f in FACES:
            m = panels[f]
            if adds[f]: m = mf.Manifold.batch_boolean([m] + adds[f], mf.OpType.Add)
            if cuts[f]: m = m - mf.Manifold.batch_boolean(cuts[f], mf.OpType.Add)
            panels[f] = m
        # coin notch on the front panel's bottom outer edge
        P = self.P; w = P['notch_width']; nd = P['notch_depth']
        tri =mf.CrossSection([np.array([[-1, -1], [nd, -1], [nd, 0], [0, nd], [-1, nd]], float)])  # (y, z) with y+z <= nd
        notch = tri.extrude(w).transform(np.array([[0, 0, 1, S / 2 - w / 2], [1, 0, 0, 0], [0, 1, 0, 0]], float))
        panels['front'] = panels['front'] - notch
        black = {f: mf.Manifold() for f in FACES}
        if original_white is not None:
            # the original 1/4"-20 tripod thread and its boss, copied unchanged from original face A
            bx, by = ORIGINAL_BOSS_CENTRE; cx, cy = ORIGINAL_FACE_CENTRES['A']; r = P['boss_copy_radius']
            cyl = mf.Manifold.cylinder(14.02, r, r, 256).translate([bx, by, -0.01])
            local = (to_manifold(original_white) ^ cyl).translate([-(cx - 41.0), -(cy - 41.0), 0])
            M = face_local_to_assembly('A', S)
            hole = mf.Manifold.cylinder(self.t + 0.02, r - 0.05, r - 0.05, 256).translate([bx - (cx - 41.0), by - (cy - 41.0), -0.01])
            panels['left'] = (panels['left'] - hole.transform(M)) + local.transform(M)
            self.boss_axis = M[:, :3] @ np.array([bx - (cx - 41.0), by - (cy - 41.0), 0]) + M[:, 3]
        if original_black is not None:
            parts = original_black.split(only_watertight=False)
            for part in parts:
                ctr = part.bounds.mean(0)[:2]
                face = min(ORIGINAL_FACE_CENTRES, key=lambda k: np.hypot(*(ctr - np.array(ORIGINAL_FACE_CENTRES[k]))))
                cx, cy = ORIGINAL_FACE_CENTRES[face]
                piece = to_manifold(part).translate([-(cx - 41.0), -(cy - 41.0), 0]).transform(face_local_to_assembly(face, S))
                black[ORIGINAL_FACE_ROLE[face]] += piece
        whites = {f: panels[f] - black[f] for f in FACES}
        return panels, whites, black


def print_pose(face):
    """Assembly -> print plate coordinates (outer face on the bed), same orientation as the original net."""
    original = {v: k for k, v in ORIGINAL_FACE_ROLE.items()}[face]
    return invert_affine(face_local_to_assembly(original, PARAMETERS['cube_size']))


if __name__ == '__main__':
    import os, time
    overrides = json.loads(sys.argv[1]) if len(sys.argv) > 1 else {}
    t0 = time.time()
    white_orig, black_orig = load_original()
    builder = CubeBuilder(overrides)
    panels, whites, blacks = builder.build(white_orig, black_orig)
    os.makedirs('build', exist_ok=True)
    for f in FACES:
        to_trimesh(whites[f]).export(f'build/{f}_white.stl')
        if not blacks[f].is_empty(): to_trimesh(blacks[f]).export(f'build/{f}_black.stl')
        to_trimesh(panels[f]).export(f'build/{f}_panel.stl')
        print(f, 'volume %.1f mm3' % panels[f].volume(), 'genus', panels[f].genus(), 'status', panels[f].status())
    print('joint', json.dumps(builder.joint_report()))
    print('tripod thread axis (assembly)', np.round(builder.boss_axis, 3).tolist())
    print('built in %.1f s' % (time.time() - t0))
