"""Build everything and write the printable 3MF files (Bambu X1C project settings copied from the original)."""
import os, zipfile, json
import numpy as np, manifold3d as mf, trimesh
from modular_cube import CubeBuilder, FACES, CLIP_PRINT, load_original, to_trimesh, print_pose
from coupons import coupon, RECEIVER_PRINT, CARRIER_PRINT, FIN_BRIDGE_GAPS
from printability import bridge_rule_test_parts

ORIGINAL = 'original/folding_cube_82mm.3mf'
WHITE_EXTRUDER, BLACK_EXTRUDER = 2, 1      # as in the original project (filament 1 black, filament 2 white)
NAMES = {'left': 'left_tripod_thread', 'right': 'right', 'bottom': 'bottom', 'back': 'back',
         'top': 'top', 'front': 'front_coin_notch'}
CUBE_3MF, COUPONS_3MF = 'out/printed_cube_82mm.3mf', 'out/printed_joint_coupon.3mf'


def on_plate(m, x, y):
    b = np.array(m.bounding_box()); return m.translate([x - b[0], y - b[1], -b[2]])


def write_3mf(path, objects):
    """objects: list of (name, [(part_name, manifold, extruder), ...]) already placed on the plate."""
    ns = 'http://schemas.microsoft.com/3dmanufacturing/core/2015/02'
    res, build, cfg, oid = [], [], [], 1
    for name, parts in objects:
        part_ids = []
        for part_name, m, ext in parts:
            if m.is_empty(): continue
            mesh = m.to_mesh(); v = np.asarray(mesh.vert_properties)[:, :3]; f = np.asarray(mesh.tri_verts)
            vs = ''.join(f'<vertex x="{a:.5f}" y="{b:.5f}" z="{c:.5f}"/>' for a, b, c in v)
            ts = ''.join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in f)
            res.append(f'<object id="{oid}" type="model"><mesh><vertices>{vs}</vertices><triangles>{ts}</triangles></mesh></object>')
            part_ids.append((oid, part_name, ext)); oid += 1
        comps = ''.join(f'<component objectid="{i}"/>' for i, _, _ in part_ids)
        res.append(f'<object id="{oid}" type="model"><components>{comps}</components></object>')
        build.append(f'<item objectid="{oid}" transform="1 0 0 0 1 0 0 0 1 0 0 0" printable="1"/>')
        parts_cfg = ''.join(f'<part id="{i}" subtype="normal_part"><metadata key="name" value="{pn}"/><metadata key="extruder" value="{e}"/></part>'
                            for i, pn, e in part_ids)
        cfg.append(f'<object id="{oid}"><metadata key="name" value="{name}"/><metadata key="extruder" value="{part_ids[0][2]}"/>{parts_cfg}</object>')
        oid += 1
    model = (f'<?xml version="1.0" encoding="UTF-8"?><model unit="millimeter" xml:lang="en-US" xmlns="{ns}" '
             'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021"><metadata name="Application">BambuStudio-02.00.00.00</metadata>'
             '<metadata name="BambuStudio:3mfVersion">1</metadata>'
             f'<resources>{"".join(res)}</resources><build>{"".join(build)}</build></model>')
    with zipfile.ZipFile(ORIGINAL) as src, zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as dst:
        for item in ('[Content_Types].xml', '_rels/.rels', 'Metadata/project_settings.config'):
            dst.writestr(item, src.read(item))
        dst.writestr('3D/3dmodel.model', model)
        dst.writestr('Metadata/model_settings.config', f'<?xml version="1.0" encoding="UTF-8"?><config>{"".join(cfg)}</config>')


def build_all(overrides=None):
    white_orig, black_orig = load_original()
    builder = CubeBuilder(overrides)
    panels, whites, blacks = builder.build(white_orig, black_orig)
    return builder, panels, whites, blacks


def write_coupons():
    objs = []
    for i, gap in enumerate(FIN_BRIDGE_GAPS):
        receiver, carrier, clip, _, b = coupon(index=i)
        rx, cx_, cy = (98, 115, 100) if i == 0 else (164 + 16 * i, 164 + 16 * i, 118)   # pairs 2-3 right of pair 1's carrier
        tag = f'pair{i + 1}_fin_gap_{gap:.2f}mm'
        objs.append((f'{tag}_receiver', [('white', on_plate(receiver.transform(RECEIVER_PRINT), rx, 100), WHITE_EXTRUDER)]))
        objs.append((f'{tag}_carrier', [('white', on_plate(carrier.transform(CARRIER_PRINT), cx_, cy), WHITE_EXTRUDER)]))
        if clip is not None:
            objs += [(f'{tag}_clip_{k + 1}', [('white', on_plate(b.clip_local().transform(CLIP_PRINT), 115, 118 + 10 * k), WHITE_EXTRUDER)]) for k in range(1)]
    write_3mf(COUPONS_3MF, objs)


def write_bridge_rule_test():
    """research/bridge_rule_test.3mf: the known-answer parts of the bridge rule, to see how the slicer labels them"""
    objs = [(name, [('white', on_plate(m, 100 + 20 * k, 100), WHITE_EXTRUDER)]) for k, (name, (m, _)) in enumerate(bridge_rule_test_parts().items())]
    write_3mf('research/bridge_rule_test.3mf', objs)


def clip_plate_positions(count):
    """clips lie flat in the free strip in front of the panels (x 150-250, y 5-65), away from the wipe tower"""
    return [(150 + 50 * (k % 2), 8 + 14 * (k // 2)) for k in range(count)]


if __name__ == '__main__':
    import sys
    overrides = json.loads(sys.argv[1]) if len(sys.argv) > 1 else {}
    os.makedirs('out', exist_ok=True)
    builder, panels, whites, blacks = build_all(overrides)
    # cube plate: 3 x 2 grid, 3 mm gaps, outer face down
    order = ['left', 'bottom', 'back', 'top', 'right', 'front']
    objs = []
    for i, f in enumerate(order):
        x, y = 2 + (i % 3) * 85.0, 72 + (i // 3) * 87.0   # front strip left free for the X1C exclusion zone and wipe tower
        P = print_pose(f)
        whole = panels[f].transform(P); b = np.array(whole.bounding_box()); d = [x - b[0], y - b[1], -b[2]]
        objs.append((NAMES[f], [('white', whites[f].transform(P).translate(d), WHITE_EXTRUDER),
                                ('black', blacks[f].transform(P).translate(d), BLACK_EXTRUDER)]))
        to_trimesh(panels[f].transform(P).translate(d)).export(f'out/panel_{NAMES[f]}.stl')
    clip = builder.clip_local().transform(CLIP_PRINT)
    for k, (x, y) in enumerate(clip_plate_positions(len(builder.clips) + builder.P['clip_spares'])):
        label = f'clip_{k + 1}' if k < len(builder.clips) else f'clip_spare_{k + 1 - len(builder.clips)}'
        objs.append((label, [('white', on_plate(clip, x, y), WHITE_EXTRUDER)]))
    to_trimesh(clip).export('out/clip.stl')
    write_3mf(CUBE_3MF, objs)
    write_coupons()
    write_bridge_rule_test()
    for p in (CUBE_3MF, COUPONS_3MF):
        sc = trimesh.load(p)
        geoms = sc.geometry if hasattr(sc, 'geometry') else {'one': sc}
        b = sc.bounds
        print(p, 'meshes', len(geoms), 'plate bounds min', np.round(b[0], 2).tolist(), 'max', np.round(b[1], 2).tolist(),
              'fits 256x256x250:', bool(np.all(b[0] >= -0.01) and b[1][0] <= 256 and b[1][1] <= 256 and b[1][2] <= 250))
    vol = {f: panels[f].volume() for f in FACES}
    print('panel volumes mm3', json.dumps({k: round(v, 1) for k, v in vol.items()}), 'total', round(sum(vol.values()), 1))
