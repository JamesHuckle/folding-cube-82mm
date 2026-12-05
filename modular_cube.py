"""Modular 82 mm marker cube: six separate mitred panels and four small clips, all printed plastic (nothing to buy).

Every panel prints outer face down. Every joint feature is a straight vertical wall rising from the flat inner face;
the only downward faces are loop bridges of 4.8 mm and clip-holder bridges of 4.4 mm (both under the 5 mm limit).

How it holds (assembly order bottom, left, right, back, top, front; take apart in reverse):
  * Every edge has a fin on the later panel that slides into a bridged loop on the earlier panel as the later
    panel goes on. The fin traps the earlier panel: it can no longer move outward, or slide along the edge.
  * That holds every panel on two opposite edges except back (held at its top edge only), top (front edge only)
    and front (nothing). Those three are held by four separate flat clips, which can be replaced:
    back -> bottom, top -> back, front -> left and front -> right.
  * A clip is a flat T printed lying down (layers run along its arms). Its stem sits in a slot on the panel that
    carries it; as that panel goes on, the two barbs ride over a 45-degree ridge on the neighbour and drop behind it.
    Seated, the barbs sit 0.2 mm clear of the ridge (no load, no strain); the arms bend at most 0.7 mm while passing,
    a peak strain of 0.9 % (cantilever 1.5 x thickness x deflection / length^2), below PLA's 1 % limit.
  * Pulling a clipped panel straight outward with about 10 N cams the barbs back over the ridges: it comes off.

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
    mitre_gap=0.20,              # designed gap across every mitre
    joint_clearance=0.20,        # every sliding gap, per side: fin in loop, clip in slot, clip clear of its ridge
    fin_thickness=3.0, fin_length=4.4, fin_height=6.0,   # fin on the later panel, rising from its inner face
    fin_bridge_gap=0.20,         # gap from the fin's top to the loop bridge (coupon tests 0.20 / 0.40 / 0.60 against bridge sag)
    root_gusset=0.6,             # 45-degree fillet-like chamfer round the root of every fin and loop post (narrows going up)
    loop_wall=2.0, loop_depth=5.0,                       # posts of the loop on the earlier panel: 2.0 thick, 5.0 wide along the fin
    loop_bridge_depth=3.0,       # the bridge over the fin: 3.0 mm deep beam, same 4.8 mm span (James 21:37: nothing snaps off)
    fin_offset=14.0,             # two fins on every plain edge, 14 mm either side of the middle
    clip_edge_fin_offset=30.0,   # on the four clipped edges the two fins sit 30 mm either side of the clip
    clip_thickness=4.0,          # flat clip, printed lying down: the width of each bending arm
    clip_arm_thickness=2.0, clip_arm_length=15.0,        # each bending arm: 2.0 mm thick, 15 mm free length after its fillet
    clip_root_fillet=1.0,        # round fillet where each arm leaves the clip's centre block (half the arm thickness)
    clip_stem_width=4.0, clip_barb_length=3.0,
    clip_barb_overlap=0.7,       # barb reaches 0.7 mm under the ridge top (most the arm ever bends)
    clip_holder_length=6.0, clip_holder_wall=2.0, clip_grip=1.0,   # holder (door) 6 mm deep: Bambu supports its slot from 5 mm (research/door_depth_test.py)
    ridge_height=1.6, ridge_top_width=2.0,               # 45-degree ridge on the neighbour panel
    clip_max_strain=0.01,        # James: about 1 % peak strain or less, zero once seated
    min_load_path=2.0,           # James: nothing in a load path thinner than 2.0 mm (the bending arm is exactly 2.0)
    clip_spares=2,
    notch_width=14.0, notch_depth=2.0,   # coin slot: front panel's bottom edge cut back 2 mm over 14 mm
    boss_copy_radius=11.85,      # 1/4"-20 tripod thread boss copied from the original model (thread unchanged below its roof)
    thread_pointed_roof=True,    # James 5 Dec 23:24 UTC: the blind thread ends in a cone, not a flat ceiling, so it prints unsupported
    thread_roof_start=10.0, thread_roof_base_radius=3.5,  # cone starts at the original ceiling (z from the outer face); base just over the 3.47 mm major radius
    thread_roof_half_angle=30.0, thread_roof_cover=2.0,   # sides 60 deg from flat (printability limit); 2.0 mm solid over the tip
)
ROOT2 = math.sqrt(2.0)
FACES = {'left': (0, -1), 'right': (0, 1), 'front': (1, -1), 'back': (1, 1), 'bottom': (2, -1), 'top': (2, 1)}
ORDER = ['bottom', 'left', 'right', 'back', 'top', 'front']   # assembly order; take apart in reverse
# every edge as (earlier panel, later panel); the later panel carries the fin
EDGES = [(a, b) for i, a in enumerate(ORDER) for b in ORDER[i + 1:] if FACES[a][0] != FACES[b][0]]
# clipped edges: (receiver with the ridge, carrier with the clip) - the carrier is the later panel
CLIP_EDGES = [('bottom', 'back'), ('back', 'top'), ('left', 'front'), ('right', 'front')]
ASSEMBLY_TRAVEL = 20.0   # mm each panel slides in from, straight along its own normal (checked and drawn)


def assembly_steps(panels, clips):
    """The one assembly path: checks.py sweeps it and render.py draws it. Per panel in ORDER: the panels and clips already
    in place, the clips it carries, and its outward normal (it goes on along minus that, and comes off along it)."""
    steps = []
    for i, f in enumerate(ORDER):
        earlier = ORDER[:i]
        steps.append(dict(panel=f, earlier=earlier, clips=[c for c in clips if c['carrier'] == f], out=outward(f),
                          placed=[panels[g] for g in earlier] + [c['solid'] for c in clips if c['carrier'] in earlier]))
    return steps


CLIP_PRINT = np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0]], float)   # clip local (u, v, s) -> print (x=s, y=u, z=v)
# original net face -> assembly role, and face-local (a, b, depth) -> assembly affine rows (S = cube size)
ORIGINAL_FACE_ROLE = {'A': 'left', 'E': 'right', 'B': 'bottom', 'C': 'back', 'F': 'top', 'D': 'front'}
ORIGINAL_FACE_CENTRES = {'A': (41.1, 41.1), 'B': (122.312, 41.1), 'C': (41.1, 122.312),
                         'D': (125.1, 125.312), 'E': (206.312, 125.312), 'F': (206.312, 44.1)}
ORIGINAL_BOSS_CENTRE = (41.014, 41.136)   # original 1/4"-20 tripod thread boss, net coordinates
ORIGINAL_BOSS_HEIGHT = 14.0                 # from the outer face; the thread's flat ceiling is at 10.0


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


def thread_roof_geometry(P):
    """(cone height, tip z, boss top z) of the thread's pointed roof, z from the outer face"""
    height = P['thread_roof_base_radius'] / np.tan(np.radians(P['thread_roof_half_angle']))
    tip = P['thread_roof_start'] + height
    return height, tip, max(ORIGINAL_BOSS_HEIGHT, tip + P['thread_roof_cover'])


def thread_roof(boss, x, y, boss_radius, P):
    """Cut a cone over the blind thread from its ceiling up; grow the boss (sides narrowing at 45 degrees) if the cone
    needs more than the original boss height to keep P['thread_roof_cover'] of solid over its tip."""
    height, tip, top = thread_roof_geometry(P)
    if top > ORIGINAL_BOSS_HEIGHT:
        grow = top - ORIGINAL_BOSS_HEIGHT
        boss += mf.Manifold.cylinder(grow + 0.01, boss_radius, boss_radius - grow - 0.01, 256).translate([x, y, ORIGINAL_BOSS_HEIGHT - 0.01])
    return boss - mf.Manifold.cylinder(height, P['thread_roof_base_radius'], 0.0, 256).translate([x, y, P['thread_roof_start']])


def add_original_details(panels, S, t, P, original_white=None, original_black=None):
    """Copy the original 1/4"-20 tripod boss into panels['left'] (in place), its flat thread ceiling replaced by a cone
    (P['thread_pointed_roof']; the old T-key design has none), and return (black tiles per face, boss axis)."""
    black = {f: mf.Manifold() for f in FACES}; boss_axis = None
    if original_white is not None:
        bx, by = ORIGINAL_BOSS_CENTRE; cx, cy = ORIGINAL_FACE_CENTRES['A']; r = P['boss_copy_radius']
        cyl = mf.Manifold.cylinder(14.02, r, r, 256).translate([bx, by, -0.01])
        local = (to_manifold(original_white) ^ cyl).translate([-(cx - 41.0), -(cy - 41.0), 0])
        if P.get('thread_pointed_roof'): local = thread_roof(local, bx - (cx - 41.0), by - (cy - 41.0), r, P)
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


class PanelGeometry:
    """Plane and edge-frame helpers shared by this model and old_design/ (needs self.S, self.t, self.h)."""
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



def finish_panels(panels, S, t, P, notch, original_white=None, original_black=None):
    """Cut the coin notch from the front, copy the tripod boss and tiles: returns (panels, whites, black, boss axis)."""
    panels['front'] = panels['front'] - notch
    black, boss_axis = add_original_details(panels, S, t, P, original_white, original_black)
    return panels, {f: panels[f] - black[f] for f in FACES}, black, boss_axis


def build_and_report(builder):
    """Command-line entry shared with old_design/: build from the original model and print each panel's volume."""
    import time
    t0 = time.time(); white_orig, black_orig = load_original()
    panels, whites, blacks = builder.build(white_orig, black_orig)
    for f in FACES:
        print(f, 'volume %.1f mm3' % panels[f].volume(), 'genus', panels[f].genus(), 'status', panels[f].status())
    print('joint', json.dumps(builder.joint_report()))
    print('built in %.1f s' % (time.time() - t0))
    return panels, whites, blacks


class CubeBuilder(PanelGeometry):
    def __init__(self, parameters=None):
        self.P = dict(PARAMETERS, **(parameters or {}))
        self.S, self.t = self.P['cube_size'], self.P['panel_thickness']
        self.h = self.P['mitre_gap'] / 2

    def joint_layout(self):
        """Local (u, v, s) numbers shared by the cube, the coupons and the checks. A = earlier panel, B = later panel."""
        P, t = self.P, self.t; c = P['joint_clearance']; H = P['ridge_height']; w = P['ridge_top_width']; g = P['root_gusset']
        fin_u0 = t + c; fin_u1 = fin_u0 + P['fin_thickness']
        loop_v0 = t + g + c + 0.1                           # the loop starts above the fin's root gusset
        ridge_v0 = t + c
        ridge_line = (t + H) + (ridge_v0 + H + w)          # the ridge's back face is the plane u + v = ridge_line
        barb_u = t + H - P['clip_barb_overlap']
        clip_v0 = ridge_line - barb_u + c * ROOT2           # barb corner exactly 0.2 mm clear of the back face
        arm_u0 = t + H + c; arm_u1 = arm_u0 + P['clip_arm_thickness']
        r = P['clip_root_fillet']
        holder_u0 = arm_u1 + r + c; holder_u1 = holder_u0 + P['clip_holder_length']   # the clip's centre block stops 0.2 short of it
        half_stem = P['clip_stem_width'] / 2; slot_half = half_stem + c; holder_half = slot_half + P['clip_holder_wall']
        barb_s0 = holder_half + r + P['clip_arm_length']; barb_s1 = barb_s0 + P['clip_barb_length']
        return dict(fin_u0=fin_u0, fin_u1=fin_u1, fin_half=P['fin_length'] / 2, fin_v1=t + P['fin_height'],
                    window_u1=fin_u1 + P['fin_bridge_gap'], window_half=P['fin_length'] / 2 + c,
                    loop_u1=fin_u1 + P['fin_bridge_gap'] + P['loop_bridge_depth'],
                    post_half=P['fin_length'] / 2 + c + P['loop_wall'], loop_v0=loop_v0, loop_v1=loop_v0 + P['loop_depth'],
                    bridge_span=P['fin_length'] + 2 * c,
                    ridge_v0=ridge_v0, ridge_top=t + H, ridge_line=ridge_line, ridge_half=barb_s1 + 0.5,
                    barb_u=barb_u, clip_v0=clip_v0, clip_v1=clip_v0 + P['clip_thickness'], arm_u0=arm_u0, arm_u1=arm_u1,
                    block_top=arm_u1 + r, block_half=holder_half,
                    half_stem=half_stem, barb_s0=barb_s0, barb_s1=barb_s1, stem_u1=holder_u1 + P['clip_grip'],
                    holder_u0=holder_u0, holder_u1=holder_u1, slot_half=slot_half, holder_half=holder_half,
                    slot_v0=clip_v0 - c, slot_v1=clip_v0 + P['clip_thickness'] + c,
                    holder_v1=clip_v0 + P['clip_thickness'] + c + P['clip_holder_wall'], holder_bridge_span=2 * slot_half,
                    barb_deflection=t + H - barb_u)

    def clip_strain(self, deflection=None):
        """peak bending strain of one clip arm (cantilever): 1.5 x thickness x deflection / length^2"""
        P = self.P; d = self.joint_layout()['barb_deflection'] if deflection is None else deflection
        return 1.5 * P['clip_arm_thickness'] * d / P['clip_arm_length'] ** 2

    @staticmethod
    def frustum(M, bottom, top, v0, v1):
        """solid between rectangle bottom=(u0, u1, s0, s1) at height v0 and rectangle top at v1 (local frame, then M)"""
        pts = [(u, v, s_) for (u0, u1, s0, s1), v in ((bottom, v0), (top, v1)) for u in (u0, u1) for s_ in (s0, s1)]
        return mf.Manifold.hull_points(pts).transform(M)

    def fin_parts(self, M, sc):
        """Fin joint at s = sc in edge frame M: (loop solids for A, fin solids for B). The fin and the loop posts each get a
        45-degree root gusset on their free sides, so their root section is bigger and nothing overhangs."""
        L = self.joint_layout(); t = self.t; g = self.P['root_gusset']
        posts, gussets = [], []
        for sgn in (-1, 1):
            inner, outer = sc + sgn * L['window_half'], sc + sgn * L['post_half']
            s0, s1 = sorted((inner, outer)); g0, g1 = sorted((inner, outer + sgn * g))
            posts.append(self.box(M, t - 0.01, L['loop_u1'], L['loop_v0'], L['loop_v1'], s0, s1))
            # in the A frame the post's height is u: gusset on its outer side and its +v side (inside of the cube)
            pts = [(u, v, s_) for u, (va, vb, sa, sb) in ((t - 0.01, (L['loop_v0'], L['loop_v1'] + g, g0, g1)),
                                                           (t + g, (L['loop_v0'], L['loop_v1'], s0, s1)))
                   for v in (va, vb) for s_ in (sa, sb)]
            gussets.append(mf.Manifold.hull_points(pts).transform(M))
        bridge = self.box(M, L['window_u1'], L['loop_u1'], L['loop_v0'], L['loop_v1'], sc - L['post_half'], sc + L['post_half'])
        fin = self.box(M, L['fin_u0'], L['fin_u1'], t - 0.01, L['fin_v1'], sc - L['fin_half'], sc + L['fin_half'])
        fin_gusset = self.frustum(M, (L['fin_u0'], L['fin_u1'] + g, sc - L['fin_half'] - g, sc + L['fin_half'] + g),
                                  (L['fin_u0'], L['fin_u1'], sc - L['fin_half'], sc + L['fin_half']), t - 0.01, t + g)
        return posts + gussets + [bridge], [fin, fin_gusset]

    def clip_local(self, sc=0.0):
        """One clip in the local edge frame (u, v, s) at s = sc, seated. A flat T profile in (u, s), clip_thickness deep in v:
        stem, a centre block that stops against the holder, two 2.0 mm arms with round root fillets, a barb on each end."""
        L = self.joint_layout(); r = self.P['clip_root_fillet']; CS = mf.CrossSection
        rect = lambda u0, u1, s0, s1: CS.square([u1 - u0, s1 - s0]).translate([u0, s0])
        prof = [rect(L['arm_u0'], L['stem_u1'], -L['half_stem'], L['half_stem']),
                rect(L['arm_u0'], L['arm_u1'], -L['barb_s1'], L['barb_s1']),
                rect(L['arm_u1'] - 0.01, L['block_top'], -L['block_half'], L['block_half'])]
        for sgn in (-1, 1):
            s_in = sgn * L['block_half']; s_out = sgn * (L['block_half'] + r)
            corner = rect(L['arm_u1'] - 0.01, L['arm_u1'] + r, min(s_in, s_out), max(s_in, s_out))
            prof.append(corner - CS.circle(r, 96).translate([L['arm_u1'] + r, s_out]))
            prof.append(rect(L['barb_u'], L['arm_u0'] + 0.01, *sorted((sgn * L['barb_s0'], sgn * L['barb_s1']))))
        shape = CS.batch_boolean(prof, mf.OpType.Add)
        T = np.array([[1, 0, 0, 0], [0, 0, 1, L['clip_v0']], [0, 1, 0, sc]], float)   # (u, s, depth) -> (u, v, s)
        return shape.extrude(self.P['clip_thickness']).transform(T)

    def clip_parts(self, M, sc):
        """Clip joint at s = sc: (ridge for A, slotted holder for B, clip solid, barb solids)."""
        L = self.joint_layout(); t = self.t; H = self.P['ridge_height']; w = self.P['ridge_top_width']
        r0 = L['ridge_v0']; e = 0.01
        prof = [(t - e, r0 - e), (t + H, r0 + H), (t + H, r0 + H + w), (t - e, r0 + 2 * H + w + e)]
        pts = [(u, v, s) for u, v in prof for s in (sc - L['ridge_half'], sc + L['ridge_half'])]
        ridge = mf.Manifold.hull_points(pts).transform(M)
        holder = self.box(M, L['holder_u0'], L['holder_u1'], t - 0.01, L['holder_v1'], sc - L['holder_half'], sc + L['holder_half']) \
            - self.box(M, L['holder_u0'] - 1, L['holder_u1'] + 1, L['slot_v0'], L['slot_v1'], sc - L['slot_half'], sc + L['slot_half'])
        I = np.eye(4)[:3]
        barbs = [self.box(I, L['barb_u'], L['arm_u0'], L['clip_v0'], L['clip_v1'], s0, s1).transform(M)
                 for s0, s1 in ((sc - L['barb_s1'], sc - L['barb_s0']), (sc + L['barb_s0'], sc + L['barb_s1']))]
        return [ridge], [holder], self.clip_local(sc).transform(M), barbs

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
        adds = {f: [] for f in FACES}; self.clips = []; self.bought_parts = []   # nothing to buy: printed plastic only
        clipped = set(CLIP_EDGES)
        for A, B in EDGES:
            M = self.edge_matrix(A, B); sc = S / 2
            offset = P['clip_edge_fin_offset'] if (A, B) in clipped else P['fin_offset']
            fin_at = [sc - offset, sc + offset]
            for s in fin_at:
                loop, fin = self.fin_parts(M, s); adds[A] += loop; adds[B] += fin
            if (A, B) in clipped:
                ridge, holder, clip, barbs = self.clip_parts(M, sc)
                adds[A] += ridge; adds[B] += holder
                self.clips.append(dict(receiver=A, carrier=B, edge=(A, B), solid=clip, barbs=barbs, frame=M, s=sc))
        for f in FACES:
            panels[f] = mf.Manifold.batch_boolean([panels[f]] + adds[f], mf.OpType.Add)
        # coin notch on the front panel's bottom edge, for prying the front off; straight walls, so it prints face down
        w = P['notch_width']; nd = P['notch_depth']
        notch = mf.Manifold.cube([w, self.t + 2, nd + 1]).translate([S / 2 - w / 2, -1, -1])
        panels, whites, black, self.boss_axis = finish_panels(panels, S, self.t, P, notch, original_white, original_black)
        return panels, whites, black

    def joint_report(self):
        return {k: round(float(v), 3) for k, v in self.joint_layout().items()}


def print_pose(face):
    """Assembly -> print plate coordinates (outer face on the bed), same orientation as the original net."""
    original = {v: k for k, v in ORIGINAL_FACE_ROLE.items()}[face]
    return invert_affine(face_local_to_assembly(original, PARAMETERS['cube_size']))


if __name__ == '__main__':
    builder = CubeBuilder(json.loads(sys.argv[1]) if len(sys.argv) > 1 else {})
    build_and_report(builder)
    print('clips', len(builder.clips), 'peak clip strain %.2f %%' % (100 * builder.clip_strain()))
