"""Each part on its own plate, for reprinting one broken or lost part instead of the whole cube: out/one_part/<part>.3mf
(the cube's exact Bambu X1C settings, supports on, the part where it sits on the cube's plate). Slices each one, and
James's original folding cube for comparison, and writes the times and grams to out/one_part/times.md."""
import os, re, shutil, subprocess, zipfile, sys
sys.path.insert(0, '.')
from make_outputs import build_all, cube_plate_objects, write_3mf, SUPPORTS_ON, ORIGINAL

PROJECTS, SLICED = 'out/one_part', 'sliced/one_part'
SLICER = os.path.expanduser('~/tools/bambu/squashfs-root/AppRun')


def slice_and_read(project):
    """(total estimated time, grams of both filaments) from the sliced G-code's header"""
    name = os.path.basename(project).replace('.3mf', '.gcode.3mf')
    subprocess.run(['xvfb-run', '-a', SLICER, '--slice', '0', '--allow-newer-file', '--outputdir', SLICED, '--export-3mf',
                    name, project], check=True, capture_output=True)
    head = zipfile.ZipFile(f'{SLICED}/{name}').read('Metadata/plate_1.gcode').decode()[:6000]
    total = re.search(r'total estimated time: ([^\n;]+)', head).group(1).strip()
    grams = sum(float(g) for g in re.search(r'total filament weight \[g\] : ([^\n]+)', head).group(1).split(','))
    return total, f'{grams:.1f}'


if __name__ == '__main__':
    os.makedirs(PROJECTS, exist_ok=True); os.makedirs(SLICED, exist_ok=True)
    builder, panels, whites, blacks = build_all()
    objects = cube_plate_objects(builder, panels, whites, blacks)
    jobs = {name: [obj for obj in objects if obj[0] == name] for name, _ in objects if not name.startswith('clip')}
    jobs['clip'] = [next(obj for obj in objects if obj[0].startswith('clip'))]
    rows = []
    for name, objs in jobs.items():
        path = f'{PROJECTS}/{name}.3mf'; write_3mf(path, objs, SUPPORTS_ON); rows.append((f'`{name}.3mf`', *slice_and_read(path)))
    shutil.copy(ORIGINAL, f'{SLICED}/original_folding_cube.3mf')
    rows.append(('the original folding cube, whole (`original/folding_cube_82mm.3mf`)', *slice_and_read(f'{SLICED}/original_folding_cube.3mf')))
    with open(f'{PROJECTS}/times.md', 'w') as f:
        f.write('| Sliced alone (Bambu X1C, the cube\'s settings, supports on) | Total estimated time | Filament, black + white (g) |\n|---|---|---|\n')
        f.writelines(f'| {n} | {t} | {g} |\n' for n, t, g in rows)
    print(open(f'{PROJECTS}/times.md').read())
