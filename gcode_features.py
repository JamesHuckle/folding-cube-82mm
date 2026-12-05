"""Count what the slicer had to print as overhang, bridge and floating shell, per object on the plate.

Reads a Bambu Studio .gcode (or the plate_1.gcode inside a .gcode.3mf) and the input .3mf (for each object's
footprint), splits every extrusion by the '; FEATURE:' block it is in, and reports per object:
blocks (number of '; FEATURE:' blocks of that type that extrude inside the object) and extruded path length in mm.
Optionally plots where the overhang and bridge extrusions are.

usage: gcode_features.py <plate.gcode | sliced.gcode.3mf> <input.3mf> [--png out.png] [--json out.json] [--joints-only]
  --joints-only: the picture shows only extrusion above the panel's inner face (the joint features)
"""
import sys, re, json, zipfile, io
from collections import defaultdict
import numpy as np, trimesh

WATCH = ('Overhang wall', 'Bridge', 'Floating vertical shell')
ABOVE = 3.0   # panel thickness: extrusion above this height is joint geometry rising from the inner face


def object_footprints(path_3mf):
    """name -> (xmin, ymin, xmax, ymax) from the 3MF written by make_outputs.write_3mf (identity build transforms)."""
    from lxml import etree
    with zipfile.ZipFile(path_3mf) as z:
        model = etree.fromstring(z.read('3D/3dmodel.model'))
        cfg = etree.fromstring(z.read('Metadata/model_settings.config'))
    ns = {'m': 'http://schemas.microsoft.com/3dmanufacturing/core/2015/02'}
    meshes, comps = {}, {}
    for obj in model.findall('.//m:object', ns):
        mesh = obj.find('m:mesh', ns)
        if mesh is not None:
            v = np.array([[float(x.get(a)) for a in 'xyz'] for x in mesh.find('m:vertices', ns)])
            meshes[obj.get('id')] = v
        else:
            comps[obj.get('id')] = [c.get('objectid') for c in obj.findall('.//m:component', ns)]
    names = {o.get('id'): o.find("metadata[@key='name']").get('value') for o in cfg.findall('object')}
    out = {}
    for oid, parts in comps.items():
        v = np.vstack([meshes[p] for p in parts])
        out[names.get(oid, oid)] = (*v[:, :2].min(0), *v[:, :2].max(0))
    return out


def read_gcode(path):
    if path.endswith('.3mf'):
        with zipfile.ZipFile(path) as z:
            name = [n for n in z.namelist() if n.endswith('.gcode')][0]
            return z.read(name).decode()
    return open(path).read()


def analyse(gcode_text, footprints, pad=1.0, watch=WATCH, ends=False):
    """ends=True: points hold (object, x0, y0, x1, y1, z) per segment instead of its midpoint (object, x, y, z)"""
    def owner(x, y):
        for name, (x0, y0, x1, y1) in footprints.items():
            if x0 - pad <= x <= x1 + pad and y0 - pad <= y <= y1 + pad: return name
        return None
    feature, x, y, z = None, 0.0, 0.0, 0.0
    length = defaultdict(float)                 # (object, feature) -> mm of extruded path
    blocks = defaultdict(set)                   # (object, feature) -> ids of blocks that extrude there
    points = defaultdict(list)                  # feature -> [(object, x, y, z)]
    block_id = 0
    num = re.compile(r'([XYZE])(-?[\d.]+)')
    for line in gcode_text.splitlines():
        if line.startswith('; FEATURE:'):
            feature = line[10:].strip(); block_id += 1; continue
        if line.startswith('; Z_HEIGHT:'):
            z = float(line[11:]); continue
        if not (line.startswith('G1 ') or line.startswith('G0 ') or line.startswith('G2 ') or line.startswith('G3 ')): continue
        vals = dict(num.findall(line.split(';')[0]))
        nx, ny = float(vals.get('X', x)), float(vals.get('Y', y))
        e = float(vals.get('E', 0))
        seg = float(np.hypot(nx - x, ny - y))
        if e > 0 and line.startswith('G1') and feature and seg > 1e-6:   # zero-length 'G1 E..' = un-retraction, not a feature line
            o = owner((x + nx) / 2, (y + ny) / 2)
            length[(o, feature)] += seg; blocks[(o, feature)].add(block_id)
            if z > ABOVE + 0.01:   # above the panel's flat inner face: joint features only
                length[(o, feature + ' above')] += seg; blocks[(o, feature + ' above')].add(block_id)
            if feature in watch: points[feature].append((o, x, y, nx, ny, z) if ends else (o, (x + nx) / 2, (y + ny) / 2, z))
        x, y = nx, ny
    return length, blocks, points


def main():
    args = sys.argv[1:]
    png = args[args.index('--png') + 1] if '--png' in args else None
    js = args[args.index('--json') + 1] if '--json' in args else None
    joints_only = '--joints-only' in args
    gpath, mpath = args[0], args[1]
    text = read_gcode(gpath)
    fp = object_footprints(mpath)
    length, blocks, points = analyse(text, fp)
    objs = sorted(fp) + [None]
    result = {}
    COLS = list(WATCH) + [f + ' above' for f in WATCH]
    print(f'(columns ending "above" count only extrusion higher than {ABOVE} mm, i.e. on the joint features above the inner face)')
    print(f"{'object':38s}" + ''.join(f'{f[:26]:>28s}' for f in COLS))
    for o in objs:
        row = {f: dict(blocks=len(blocks[(o, f)]), mm=round(length[(o, f)], 1)) for f in COLS}
        if o is None and not any(v['mm'] for v in row.values()): continue
        result[o or 'outside objects'] = row
        print(f"{(o or 'outside objects'):38s}" + ''.join(f"{row[f]['blocks']:>8d} bl {row[f]['mm']:>8.1f} mm   " for f in COLS))
    tot = {f: dict(blocks=len({b for (o, ff), s in blocks.items() if ff == f for b in s}),
                   mm=round(sum(v for (o, ff), v in length.items() if ff == f), 1)) for f in COLS}
    print(f"{'TOTAL':38s}" + ''.join(f"{tot[f]['blocks']:>8d} bl {tot[f]['mm']:>8.1f} mm   " for f in COLS))
    result['TOTAL'] = tot
    m = re.search(r'; model printing time: ([^;]+); total estimated time: (.+)', text)
    w = re.search(r'; total filament weight \[g\] : ([\d.,]+)', text)
    result['time'] = m.group(2).strip() if m else None
    result['grams'] = round(sum(float(g) for g in w.group(1).split(',')), 2) if w else None
    print('total estimated time', result['time'], '| filament g', w.group(1) if w else None, '=', result['grams'])
    if js: json.dump(result, open(js, 'w'), indent=1)
    if png:
        import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
        from matplotlib.patches import Rectangle
        fig, ax = plt.subplots(figsize=(11, 9))
        for name, (x0, y0, x1, y1) in fp.items():
            ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, ec='0.6'))
            ax.text(x0 + 1, y1 + 1, name, fontsize=7, color='0.3')
        colours = {'Overhang wall': 'red', 'Bridge': 'blue', 'Floating vertical shell': 'orange'}
        for f in WATCH:
            p = [q for q in points[f] if not joints_only or q[3] > ABOVE + 0.01]
            key = f + ' above' if joints_only else f
            if p:
                a = np.array([[q[1], q[2]] for q in p])
                ax.scatter(a[:, 0], a[:, 1], s=3, c=colours[f], label=f'{key}: {tot[key]["blocks"]} blocks, {tot[key]["mm"]} mm')
        ax.set_aspect('equal'); ax.legend(loc='lower right', fontsize=8)
        what = 'joint features only (above the inner face)' if joints_only else 'top view of the plate'
        ax.set_title(f'Where the slicer prints overhang, bridge and floating shell ({what})\n{gpath.split("/")[-1]}: {result["time"]}, {result["grams"]} g')
        ax.set_xlabel('plate x (mm)'); ax.set_ylabel('plate y (mm)')
        fig.tight_layout(); fig.savefig(png, dpi=130)
        print('wrote', png)


if __name__ == '__main__':
    main()
