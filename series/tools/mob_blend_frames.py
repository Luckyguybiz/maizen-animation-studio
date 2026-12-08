"""In-between frames of a creature's walk, from the meshes the library already has (9 Dec 2026, the owner's «Куры лагают»).

A walk of a creature of the game's model was a swap between two meshes (`step1`, `step2`: the legs +-30 degrees) every 0.2 s: the
legs jumped 60 degrees at 5 Hz. The creature's meshes of one library share one topology (the same quads in the same order), so a
pose between two of them is the blend of their vertices. This tool writes, for a library, the two poses half-way from the standing
mesh to each step (`<a>`: half of step1, `<b>`: half of step2) as props of the library (props/<name>.json, meshes/blocky_prop-<name>.json and
their entries in manifest.json), so a stager can walk a creature through eight poses of a stride (step1, a, stand, b, step2, b, stand, a)
at 20 Hz, 15 degrees a pose.

  python series/tools/mob_blend_frames.py <lib> <stand> <step1> <step2> <a> <b>
  e.g.  python series/tools/mob_blend_frames.py series/ep3-wolves/lib chicken_stand chicken_step1 chicken_step2 chicken_qa chicken_qb
        python series/tools/mob_blend_frames.py series/ep9-love-curse/lib chicken chicken_step1 chicken_step2 chicken_qa chicken_qb

Run it again after the library is rebuilt (a rebuild takes the new props out of manifest.json). It changes nothing it has made already.
"""
import hashlib
import json
import math
import os
import sys


def load(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def dump(p, o, manifest=False):
    """the library's own style: files compact, manifest.json indented by one space with a newline at the end"""
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        if manifest:
            json.dump(o, f, indent=1)
            f.write('\n')
        else:
            json.dump(o, f, separators=(',', ':'))


def blend(m0, m1, k):
    """the mesh k of the way from m0 to m1 (same topology)"""
    assert len(m0['positions']) == len(m1['positions']) and m0['indices'] == m1['indices'], 'meshes of different topology'
    out = dict(m0)
    out['positions'] = [round(a + (b - a) * k, 5) for a, b in zip(m0['positions'], m1['positions'])]
    n = []
    for i in range(0, len(m0['normals']), 3):
        v = [m0['normals'][i + j] + (m1['normals'][i + j] - m0['normals'][i + j]) * k for j in range(3)]
        L = math.sqrt(sum(x * x for x in v)) or 1.0
        n += [round(x / L, 5) for x in v]
    out['normals'] = n
    return out


def entry(lib, rel, kind):
    b = open(os.path.join(lib, rel), 'rb').read()
    return {'path': rel.replace('\\', '/'), 'sha256': hashlib.sha256(b).hexdigest(), 'bytes': len(b), 'kind': kind}


def main(a):
    lib, stand, s1, s2, na, nb = a[:6]
    man_path = os.path.join(lib, 'manifest.json')
    man = load(man_path)
    mesh = lambda n: os.path.join(lib, 'meshes', f'blocky_prop-{n}.json')
    prop = lambda n: os.path.join(lib, 'props', f'{n}.json')
    m_stand, m1, m2 = load(mesh(stand)), load(mesh(s1)), load(mesh(s2))
    for name, src in ((na, m1), (nb, m2)):
        dump(mesh(name), blend(m_stand, src, 0.5))
        p = load(prop(s1))
        p['id'] = name
        for part in p['parts']:
            part['path'] = f'blocky.props.{name}'
            part['mesh']['id'] = f'blocky/prop-{name}'
        dump(prop(name), p)
        for rel, kind in ((f'meshes/blocky_prop-{name}.json', 'mesh'), (f'props/{name}.json', 'prop')):
            e = entry(lib, rel, kind)
            man['entries'] = [x for x in man['entries'] if x['path'] != rel] + [e]
        print('wrote', name, 'from', stand, '->', s1 if src is m1 else s2)
    dump(man_path, man, manifest=True)


if __name__ == '__main__':
    if len(sys.argv) != 7:
        sys.exit(__doc__)
    main(sys.argv[1:])
