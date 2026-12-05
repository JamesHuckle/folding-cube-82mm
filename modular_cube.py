"""Modular 82 mm marker cube: six separate mitred panels held together by 24 small disc magnets.

Every panel prints outer face down and every joint feature is "2.5D": vertical walls rising from the flat inner
face, plus the 45-degree mitres, which face upward in print. Nothing overhangs and nothing needs a bridge.

How it holds:
  * All 12 edges are plain 45-degree mitres. When the panels are pulled inward the mitres close and the cube
    centres itself (no sliding fits, so no clearance slop).
  * Each edge has one magnet pair at its middle. One magnet sits in a round pocket ("ring") on the panel that
    pair pulls inward (magnet axis = that panel's normal). Its partner sits in a drop-in slot in a small block on
    the neighbour panel, behind a 0.9 mm wall, so the pull presses it against plastic.
  * Pairs are assigned so every panel is pulled inward on two opposite edges:
      left and right by their top and bottom edges, top and bottom by their front and back edges,
      front and back by their left and right edges.
  * The block on the neighbour has two cheeks that straddle the ring (0.2 mm per side): a shear key that stops
    panels sliding along the edge (for example when the cube is screwed onto a tripod).
  * Any panel comes off straight outward along its own normal; any assembly order works.

Coordinates: assembly cube spans 0..82 on every axis. Roles follow the original folding net:
  left (x=0) = original face A with the 1/4"-20 tripod thread, right (x=82) = E, bottom (z=0) = B,
  back (y=82) = C, top (z=82) = F, front (y=0) = D (coin notch on its bottom edge for prying it off).
"""
import json, math, sys
import numpy as np, manifold3d as mf, trimesh
from lxml import etree

PARAMETERS = dict(
    cube_size=82.0,
    panel_thickness=3.0,
    mitre_gap=0.20,             # designed gap across every mitre; the magnets pull it closed onto the printed layer steps
    magnet_diameter=6.0, magnet_thickness=3.0,   # N52 disc magnets, 24 needed
    magnet_clearance=0.20,      # per side, pockets and slots (one drop of superglue holds the pocket magnet)
    magnet_inset=7.8,           # magnet centre distance from the neighbour panel's outer face
    ring_wall=1.2,              # wall around the pocket magnet
    block_gap=0.30,             # gap between the ring top and the neighbour's block (never touches)
    magnet_wall=0.90,           # plastic between the slot magnet and the pocket magnet (2 slicer lines)
    block_wall=1.2,             # other walls of the slot block
    cheek_clearance=0.20,       # shear key: gap per side between the ring and the block's cheeks
    cheek_thickness=1.2,
    cheek_floor_gap=0.20,       # cheeks stop this far above the ring panel's inner face
    notch_width=14.0, notch_depth=2.0,   # coin slot: front panel's bottom edge cut back 2 mm over 14 mm
    boss_copy_radius=11.85,     # 1/4"-20 tripod thread boss copied unchanged from the original model
)
ROOT2 = math.sqrt(2.0)
FACES = {'left': (0, -1), 'right': (0, 1), 'front': (1, -1), 'back': (1, 1), 'bottom': (2, -1), 'top': (2, 1)}
# which edges pull which panel inward: (pulled panel, neighbour holding the slot magnet)
MAGNET_EDGES = [('left', 'top'), ('left', 'bottom'), ('right', 'top'), ('right', 'bottom'),
                ('top', 'front'), ('top', 'back'), ('bottom', 'front'), ('bottom', 'back'),
                ('front', 'left'), ('front', 'right'), ('back', 'left'), ('back', 'right')]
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


def add_original_details(panels, S, t, boss_copy_radius, original_white=None, original_black=None):
    """Copy the original 1/4"-20 tripod boss into panels['left'] (in place) and return (black tiles per face, boss axis)."""
    black = {f: mf.Manifold() for f in FACES}; boss_axis = None
    if original_white is not None:
        bx, by = ORIGINAL_BOSS_CENTRE; cx, cy = ORIGINAL_FACE_CENTRES['A']; r = boss_copy_radius
        cyl = mf.Manifold.cylinder(14.02, r, r, 256).translate([bx, by, -0.01])
        local = (to_manifold(original_white) ^ cyl).translate([-(cx - 41.0), -(cy - 41.0), 0])
        M = face_local_to_assembly('A', S)
        hole = mf.Manifold.cylinder(t + 0.02, r - 0.05, r - 0.05, 256).translate([bx - (cx - 41.0), by - (cy - 41.0), -0.01])
        panels['left'] = (panels['left'] - hole.transform(M)) + local.transform(M)
        boss_axis = M[:, :3] @ np.array([bx - (cx - 41.0), by - (cy - 41.0), 0]) + M[:, 3]
    if original_black is not None:
        for part in original_black.split(only_watertight=False):
            ctr = part.bounds.mean(0)[:2]
            face = min(ORIGINAL_FACE_CENTRES, key=lambda k: np.hypot(*(ctr - np.array(ORIGINAL_FACE_CENTRES[k]))))
            cx, cy = ORIGINAL_FACE_CENTRES[face]
            piece = to_manifold(part).translate([-(cx - 41.0), -(cy - 41.0), 0]).transform(face_local_to_assembly(face, S))
            black[ORIGINAL_FACE_ROLE[face]] += piece
    return black, boss_axis


def outward(face):
    axis, sign = FACES[face]; n = np.zeros(3); n[axis] = sign; return n


class CubeBuilder:
    def __init__(self, parameters=None):
        self.P = dict(PARAMETERS, **(parameters or {}))
        self.S, self.t = self.P['cube_size'], self.P['panel_thickness']
        self.h = self.P['mitre_gap'] / 2

    # ---------- plane helpers ----------
    def depth_form(self, face):
        """depth below the outer face of `face` = a.p + b"""
        axis, sign = FACES[face]; a = np.zeros(3)
        if sign < 0: a[axis] = 1.0; return a, 0.0
        a[axis] = -1.0; return a, self.S

    @staticmethod
    def keep(m, a, k):   # keep points with a.p >= k
        n = np.linalg.norm(a); return m.trim_by_plane((a / n).tolist(), k / n)

    def slab(self, face):
        axis, sign = FACES[face]; lo = [0.0] * 3; size = [self.S] * 3
        size[axis] = self.t; lo[axis] = 0.0 if sign < 0 else self.S - self.t
        return mf.Manifold.cube(size).translate(lo)

    def keep_mitre(self, m, own, other):   # own keeps depth_own <= depth_other - h*sqrt2 (gap h each side of the mitre)
        a1, b1 = self.depth_form(own); a2, b2 = self.depth_form(other)
        return self.keep(m, a2 - a1, b1 - b2 + self.h * ROOT2)

    # ---------- edge frame: local (u, v, s) -> assembly; u = depth into A, v = depth into B, s along the edge ----------
    def edge_matrix(self, A, B):
        axA, sA = FACES[A]; axB, sB = FACES[B]; axE = 3 - axA - axB
        nA = outward(A); nB = outward(B); e = np.zeros(3); e[axE] = 1
        P0 = np.zeros(3); P0[axA] = 0 if sA < 0 else self.S; P0[axB] = 0 if sB < 0 else self.S
        M = np.zeros((3, 4)); M[:, 0] = -nA; M[:, 1] = -nB; M[:, 2] = e; M[:, 3] = P0
        return M

    @staticmethod
    def box(M, u0, u1, v0, v1, s0, s1):
        return mf.Manifold.cube([u1 - u0, v1 - v0, s1 - s0]).translate([u0, v0, s0]).transform(M)

    @staticmethod
    def rod_u(M, u0, u1, v, s, r, n=96):
        """cylinder along local u from u0 to u1, axis at (v, s)"""
        return mf.Manifold.cylinder(u1 - u0, r, r, n).rotate([0, 90, 0]).translate([u0, v, s]).transform(M)

    def magnet_layout(self):
        """Local (u, v, s) numbers for one magnet edge, shared by the cube, the coupons and the checks."""
        P, t = self.P, self.t
        R = P['magnet_diameter'] / 2; T = P['magnet_thickness']; c = P['magnet_clearance']; vc = P['magnet_inset']
        ring_top = t + T                                  # pocket magnet rests on the inner face, flush with the ring top
        block_u0 = ring_top + P['block_gap']
        slot_u0 = block_u0 + P['magnet_wall']; slot_u1 = slot_u0 + T + 2 * c
        block_u1 = slot_u1 + P['block_wall']
        half_body = R + c + P['block_wall']
        cheek_in = R + c + P['ring_wall'] + P['cheek_clearance']; cheek_out = cheek_in + P['cheek_thickness']
        return dict(R=R, T=T, c=c, vc=vc, ring_r_in=R + c, ring_r_out=R + c + P['ring_wall'], ring_top=ring_top,
                    block_u0=block_u0, block_u1=block_u1, slot_u0=slot_u0, slot_u1=slot_u1,
                    slot_floor=vc - R, block_top=vc + R + c, half_body=max(half_body, cheek_out), cheek_in=cheek_in,
                    cheek_out=cheek_out, cheek_u0=t + P['cheek_floor_gap'],
                    pocket_magnet=(t, t + T), slot_magnet=(slot_u0, slot_u0 + T),
                    magnet_face_gap=slot_u0 - ring_top)

    def joint_parts(self, M, sc):
        """One magnet joint in edge frame M at s = sc. Returns (add to A, cut from A, add to B, cut from B,
        (pocket magnet, slot magnet)); A is the panel the pair pulls inward."""
        L = self.magnet_layout(); t = self.t
        ring = self.rod_u(M, t - 0.01, L['ring_top'], L['vc'], sc, L['ring_r_out'])
        pocket = self.rod_u(M, t, L['ring_top'] + 1, L['vc'], sc, L['ring_r_in'])
        hb, ci, co = L['half_body'], L['cheek_in'], L['cheek_out']
        block = self.box(M, L['block_u0'], L['block_u1'], t - 0.01, L['block_top'], sc - hb, sc + hb)
        cheeks = [self.box(M, L['cheek_u0'], L['block_u0'] + 0.01, t - 0.01, L['block_top'], s0, s1)
                  for s0, s1 in ((sc - co, sc - ci), (sc + ci, sc + co))]
        slot = self.box(M, L['slot_u0'], L['slot_u1'], L['slot_floor'], L['block_top'] + 1, sc - L['R'] - L['c'], sc + L['R'] + L['c'])
        magnets = (self.rod_u(M, *L['pocket_magnet'], L['vc'], sc, L['R']), self.rod_u(M, *L['slot_magnet'], L['vc'], sc, L['R']))
        return [ring], [pocket], [block] + cheeks, [slot], magnets

    def magnet_edge(self, A, B):
        """The magnet joint at the middle of edge A-B, A pulled inward."""
        L = self.magnet_layout(); M = self.edge_matrix(A, B); sc = self.S / 2
        addA, cutA, addB, cutB, (pocket_magnet, slot_magnet) = self.joint_parts(M, sc)
        centre = lambda pair: M[:, :3] @ [sum(pair) / 2, L['vc'], sc] + M[:, 3]
        magnets = [dict(panel=A, kind='pocket', edge=(A, B), solid=pocket_magnet, axis=-outward(A), centre=centre(L['pocket_magnet'])),
                   dict(panel=B, kind='slot', edge=(A, B), solid=slot_magnet, axis=-outward(A), centre=centre(L['slot_magnet']))]
        return addA, cutA, addB, cutB, magnets

    # ---------- panels ----------
    def bare_panel(self, face):
        m = self.slab(face)
        for other in FACES:
            if other != face and FACES[other][0] != FACES[face][0]:
                m = self.keep_mitre(m, face, other)
        return m

    def build(self, original_white=None, original_black=None):
        S, P = self.S, self.P
        panels = {f: self.bare_panel(f) for f in FACES}
        adds = {f: [] for f in FACES}; cuts = {f: [] for f in FACES}; self.magnets = []
        for A, B in MAGNET_EDGES:
            addA, cutA, addB, cutB, mags = self.magnet_edge(A, B)
            adds[A] += addA; cuts[A] += cutA; adds[B] += addB; cuts[B] += cutB; self.magnets += mags
        for f in FACES:
            m = mf.Manifold.batch_boolean([panels[f]] + adds[f], mf.OpType.Add)
            panels[f] = m - mf.Manifold.batch_boolean(cuts[f], mf.OpType.Add)
        # coin notch on the front panel's bottom edge, for prying the front off; straight walls, so it prints face down
        w = P['notch_width']; nd = P['notch_depth']
        notch = mf.Manifold.cube([w, self.t + 2, nd + 1]).translate([S / 2 - w / 2, -1, -1])
        panels['front'] = panels['front'] - notch
        black, self.boss_axis = add_original_details(panels, S, self.t, P['boss_copy_radius'], original_white, original_black)
        whites = {f: panels[f] - black[f] for f in FACES}
        return panels, whites, black

    def joint_report(self):
        L = self.magnet_layout()
        return {k: round(float(v), 3) for k, v in L.items() if not isinstance(v, tuple)}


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
    for f in FACES:
        print(f, 'volume %.1f mm3' % panels[f].volume(), 'genus', panels[f].genus(), 'status', panels[f].status())
    print('magnets', len(builder.magnets), 'joint', json.dumps(builder.joint_report()))
    print('built in %.1f s' % (time.time() - t0))
