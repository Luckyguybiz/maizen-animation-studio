"""In-between frames of the game's chicken for a library built from cells (ep9, ep10; 9 Dec 2026, the owner's «Куры лагают»).

The chicken of ep9 and ep10 is a prop of cells (series/ep2-beach/tools/game_cells.py: `chicken`, `chicken_step1/2` ...), a mesh
for every pose with its own faces, so the poses cannot be blended vertex by vertex as series/tools/mob_blend_frames.py does for
the boxes of ep3. The walk of the chicken was a swap between step1 and step2 every 0.2 s (the legs 60 degrees apart, 5 Hz).
This tool makes the two poses half-way from the standing chicken to each step (`chicken_qa`: the legs, the wings and the body
turned half of step1, `chicken_qb`: half of step2), so that a stager walks the chicken through eight poses of a stride
(step1, qa, stand, qb, step2, qb, stand, qa) at 20 Hz, 15 degrees a pose. (A turned leg rounds to one more row below it than a standing
one, and the engine sets every prop on its lowest row, so the walking frames carry the body one cell higher than the standing chicken:
a stager lifts the standing pose of the stride by that cell, 2.5 units of the mesh.)

It builds the two props (and, to prove the build is the library's own, the standing chicken again) with the engine's blocky
builder into a folder of its own, takes only the two new props out of it (props/<name>.json, meshes/blocky_prop-<name>.json) and adds
them with their manifest entries to the library. The atlas of the library is not touched, so no key of a film changes. The
standing chicken of the build must be the library's own file byte for byte, or the tool stops and writes nothing.

  python series/tools/mob_cells_frames.py series/ep9-love-curse/lib [series/ep10-vampire-city/lib ...]

Run it again after the library is rebuilt (a rebuild takes the new props out). A rebuild that has the two frames in its scene
(game_cells.chicken_frames, which series/ep2-beach/world/beach.json holds) needs no run: `chicken_qa`, `chicken_qb` come with it.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, 'series', 'ep2-beach', 'tools'))
import game_cells  # noqa: E402

HALF = {
    'chicken_qa': {'left_leg': (20, 0, 0), 'right_leg': (-10, 0, 0), 'body': (0, 2.5, 0)},
    'chicken_qb': {'left_leg': (-10, 0, 0), 'right_leg': (20, 0, 0), 'body': (0, -2.5, 0)},
}
TEXTURES = os.path.join(ROOT, 'sancho-engine', '.cache', 'blocky', 'textures-26.3', 'block')


def load(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def entry(lib, rel, kind):
    b = open(os.path.join(lib, rel), 'rb').read()
    return {'path': rel, 'sha256': hashlib.sha256(b).hexdigest(), 'bytes': len(b), 'kind': kind}


def build(lib, work):
    """the engine's build of the standing chicken and the two half poses next to the library's atlas"""
    props = {'chicken': {'cells': game_cells.mimodel_cells('chicken')}}
    for name, pose in HALF.items():
        props[name] = {'cells': game_cells.mimodel_cells('chicken', pose)}
    scene = os.path.join(work, 'scene.json')
    with open(scene, 'w', encoding='utf-8') as f:
        json.dump({'id': 'chicken-halves', 'props': props, 'clouds': {'y': 64, 'area': [0, 0, 1, 1], 'seed': 1, 'count': 0}, 'lights': [], 'steps': [{'fill': [0, 0, 0, 0, 0, 0], 'block': 'stone'}]}, f, separators=(',', ':'))
    out = os.path.join(work, 'lib')
    cmd = ['node', os.path.join('packages', 'assets', 'src', 'cli-blocky.ts'), '--scene', scene, '--out', out, '--textures', TEXTURES,
           '--atlas-from', os.path.abspath(lib)]
    r = subprocess.run(cmd, cwd=os.path.join(ROOT, 'sancho-engine'), capture_output=True, text=True, encoding='utf-8')
    if r.returncode:
        sys.exit('the engine build failed:\n' + r.stdout[-1500:] + r.stderr[-1500:])
    return out


def main(libs):
    with tempfile.TemporaryDirectory(dir=os.environ.get('MOB_WORK', 'D:/maizen-tmp')) as work:
        built = {}
        for lib in libs:
            if not os.path.exists(os.path.join(lib, 'props', 'chicken.json')):
                sys.exit(f'{lib}: no chicken in the library')
            out = build(lib, work)
            same = all(open(os.path.join(out, rel), 'rb').read() == open(os.path.join(lib, rel), 'rb').read()
                       for rel in ('meshes/blocky_prop-chicken.json', 'props/chicken.json'))
            if not same:
                sys.exit(f'{lib}: the build of the standing chicken is not the library\'s own file: nothing written')
            man_path = os.path.join(lib, 'manifest.json')
            man = load(man_path)
            for name in HALF:
                for rel, kind in ((f'meshes/blocky_prop-{name}.json', 'mesh'), (f'props/{name}.json', 'prop')):
                    shutil.copyfile(os.path.join(out, rel), os.path.join(lib, rel))
                    man['entries'] = [x for x in man['entries'] if x['path'] != rel] + [entry(lib, rel, kind)]
            with open(man_path, 'w', encoding='utf-8', newline='\n') as f:
                json.dump(man, f, indent=1)
                f.write('\n')
            print(lib, 'chicken_qa, chicken_qb written; the standing chicken of the build is the library\'s own')
            shutil.rmtree(out)


if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1:])
