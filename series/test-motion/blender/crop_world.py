"""Cut a box of the sancho town mesh (studs) into a compact npz for Blender (the same world as the sancho test minute).

  python crop_world.py <lib dir> <zone id> <out.npz> --box x0,x1,z0,z1 [--ymax 80]

The mesh of a zone is the library's meshes/blocky_zone-<id>.json: positions, normals, uvs (the blocky atlas),
colors (the tint of grass and leaves), indices, light (the game's light: the AO is kept as ao). A triangle is kept when its centre is in the box.
"""
import json
import os
import sys

import numpy as np


def main(argv):
    lib, zone, out = argv[0], argv[1], argv[2]
    x0, x1, z0, z1 = [float(v) for v in argv[argv.index('--box') + 1].split(',')]
    ymax = float(argv[argv.index('--ymax') + 1]) if '--ymax' in argv else 1e9
    m = json.load(open(os.path.join(lib, 'meshes', f'blocky_zone-{zone}.json'), encoding='utf-8'))
    P = np.asarray(m['positions'], np.float32).reshape(-1, 3)
    UV = np.asarray(m['uvs'], np.float32).reshape(-1, 2)
    C = np.asarray(m['colors'], np.float32).reshape(-1, 3)
    I = np.asarray(m['indices'], np.int64).reshape(-1, 3)
    N = np.asarray(m['normals'], np.float32).reshape(-1, 3)
    L = np.asarray(m['light'], np.float32).reshape(-1, 3) if 'light' in m else None
    del m
    # the corner darkness (AO) of the game's smooth light: light[0] is the face's shade (up 1, down 0.5, north/south
    # 0.8, east/west 0.6) times the corner's occlusion; Blender's sun shades the faces itself, so only the AO is kept
    if L is not None:
        face = np.where(N[:, 1] > 0.5, 1.0, np.where(N[:, 1] < -0.5, 0.5, np.where(np.abs(N[:, 0]) > 0.5, 0.6, 0.8)))
        AO = np.clip(L[:, 0] / face, 0.0, 1.0).astype(np.float32)
    else:
        AO = np.ones(P.shape[0], np.float32)
    c = P[I].mean(axis=1)
    keep = (c[:, 0] >= x0) & (c[:, 0] <= x1) & (c[:, 2] >= z0) & (c[:, 2] <= z1) & (c[:, 1] <= ymax)
    I = I[keep]
    used = np.unique(I)
    remap = np.full(P.shape[0], -1, np.int64)
    remap[used] = np.arange(used.size)
    np.savez_compressed(out, positions=P[used], uvs=UV[used], colors=C[used], ao=AO[used], indices=remap[I].astype(np.int32))
    print(f'{out}: треугольников {I.shape[0]}, вершин {used.size}')


if __name__ == '__main__':
    main(sys.argv[1:])
