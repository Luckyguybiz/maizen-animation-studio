"""A small look at the staging of a scene without the video card: the engine's states drawn by a plain textured
rasterizer on one core (no light, no shadow, 320x180). For where the heroes stand, what the lens sees and what covers
a face. The picture of the film is Blender's: check the last version there.

    python series/ep9-love-curse/tools/preview.py c13[,c14] [--every 12] [--size 320x180] [--shots 3-6] [--out DIR]

One sheet a scene: every tile is signed with its shot and second. Shots count from 1.
"""
import glob
import json
import os
import re
import shutil
import subprocess
import sys

import cv2
import numpy as np
from numba import njit

HERE = os.path.dirname(os.path.abspath(__file__))
EP = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(EP))
LIB = os.path.join(EP, 'lib')
CACHE = os.path.join(ROOT, '.cache')
PARTS = ('Head', 'Torso', 'Right Arm', 'Left Arm', 'Right Leg', 'Left Leg')


@njit(cache=True)
def raster(P, UV, TX, C, tex, toff, tw, th, cam, R, t, W, H, img, zb):
    """P: n,3,3 world; UV: n,3,2; TX: n texture id; C: n shade. Triangles over the near plane are clipped"""
    asp = W / H
    vx = np.empty((4, 5))
    src = np.empty((3, 5))
    for i in range(P.shape[0]):
        front = 0
        for k in range(3):
            dx, dy, dz = P[i, k, 0] - cam[0], P[i, k, 1] - cam[1], P[i, k, 2] - cam[2]
            x = R[0, 0] * dx + R[1, 0] * dy + R[2, 0] * dz
            y = R[0, 1] * dx + R[1, 1] * dy + R[2, 1] * dz
            z = -(R[0, 2] * dx + R[1, 2] * dy + R[2, 2] * dz)
            src[k, 0], src[k, 1], src[k, 2], src[k, 3], src[k, 4] = x, y, z, UV[i, k, 0], UV[i, k, 1]
            front += z > 0.1
        if front == 0:
            continue
        n = 0
        for k in range(3):
            a, b = k, (k + 1) % 3
            if src[a, 2] > 0.1:
                vx[n] = src[a]
                n += 1
            if (src[a, 2] > 0.1) != (src[b, 2] > 0.1):
                f = (0.1 - src[a, 2]) / (src[b, 2] - src[a, 2])
                vx[n] = src[a] + (src[b] - src[a]) * f
                n += 1
        for m in range(1, n - 1):
            q = (0, m, m + 1)
            sx = np.empty(3); sy = np.empty(3); iz = np.empty(3)
            for k in range(3):
                z = vx[q[k], 2]
                sx[k] = (vx[q[k], 0] / (z * t * asp) * 0.5 + 0.5) * W
                sy[k] = (0.5 - vx[q[k], 1] / (z * t) * 0.5) * H
                iz[k] = 1 / z
            area = (sx[1] - sx[0]) * (sy[2] - sy[0]) - (sx[2] - sx[0]) * (sy[1] - sy[0])
            if abs(area) < 1e-9:
                continue
            x0, x1 = max(0, int(np.floor(sx.min()))), min(W - 1, int(np.ceil(sx.max())))
            y0, y1 = max(0, int(np.floor(sy.min()))), min(H - 1, int(np.ceil(sy.max())))
            tid = TX[i]
            for yy in range(y0, y1 + 1):
                for xx in range(x0, x1 + 1):
                    px, py = xx + 0.5, yy + 0.5
                    w0 = ((sx[1] - px) * (sy[2] - py) - (sx[2] - px) * (sy[1] - py)) / area
                    w1 = ((sx[2] - px) * (sy[0] - py) - (sx[0] - px) * (sy[2] - py)) / area
                    w2 = 1 - w0 - w1
                    if w0 < 0 or w1 < 0 or w2 < 0:
                        continue
                    d = w0 * iz[0] + w1 * iz[1] + w2 * iz[2]
                    if d <= zb[yy, xx]:
                        continue
                    u = (w0 * vx[q[0], 3] * iz[0] + w1 * vx[q[1], 3] * iz[1] + w2 * vx[q[2], 3] * iz[2]) / d
                    v = (w0 * vx[q[0], 4] * iz[0] + w1 * vx[q[1], 4] * iz[1] + w2 * vx[q[2], 4] * iz[2]) / d
                    tx = min(tw[tid] - 1, max(0, int(u * tw[tid])))
                    ty = min(th[tid] - 1, max(0, int(v * th[tid])))
                    o = toff[tid] + (ty * tw[tid] + tx) * 4
                    if tex[o + 3] < 64:
                        continue
                    zb[yy, xx] = d
                    for c in range(3):
                        img[yy, xx, c] = min(255.0, tex[o + c] * C[i, c])


class Tex:
    def __init__(self):
        self.id, self.buf, self.off, self.w, self.h, self.n = {}, [], [], [], [], 0

    def get(self, name):
        """a picture id of the library (blocky/skin-jj) or a file; -> number of the texture"""
        if name not in self.id:
            f = name if os.path.exists(name) else os.path.join(LIB, 'images', name.replace('/', '_') + '.png')
            im = cv2.imread(f, cv2.IMREAD_UNCHANGED)
            if im is None:
                im = np.full((1, 1, 4), 200, np.uint8)
            if im.ndim == 2:
                im = cv2.cvtColor(im, cv2.COLOR_GRAY2BGRA)
            if im.shape[2] == 3:
                im = cv2.cvtColor(im, cv2.COLOR_BGR2BGRA)
            self.id[name] = len(self.off)
            self.off.append(self.n)
            self.w.append(im.shape[1]); self.h.append(im.shape[0])
            self.buf.append(im.reshape(-1).astype(np.float32)); self.n += im.size
        return self.id[name]

    def color(self, rgb):
        k = ('rgb',) + tuple(int(x) for x in rgb)
        if k not in self.id:
            self.id[k] = len(self.off)
            self.off.append(self.n); self.w.append(1); self.h.append(1)
            self.buf.append(np.array([k[3], k[2], k[1], 255], np.float32)); self.n += 4
        return self.id[k]


TEX = Tex()


def shade(N):
    return np.where(N[:, 1] > 0.5, 1.0, np.where(N[:, 1] < -0.5, 0.55, np.where(np.abs(N[:, 0]) > 0.5, 0.72, 0.86)))


def mesh(d, tex, flip=False):
    """a mesh of the library -> triangles (P, UV, shade, texture)"""
    P = np.asarray(d['positions'], np.float64).reshape(-1, 3)
    I = np.asarray(d['indices'], np.int64).reshape(-1, 3)
    UV = np.asarray(d['uvs'], np.float64).reshape(-1, 2)
    N = np.asarray(d['normals'], np.float64).reshape(-1, 3)
    C = np.asarray(d.get('colors') or np.ones(P.size), np.float64).reshape(-1, 3)
    s = shade(N[I[:, 0]])
    return P[I], UV[I], C[I[:, 0]][:, ::-1] * s[:, None], np.full(len(I), tex, np.int64)


def world():
    atlas = os.path.join(LIB, 'images', 'blocky_atlas.png')
    out = {}
    for f in glob.glob(os.path.join(LIB, 'meshes', 'blocky_zone-*.json')):
        z = os.path.basename(f)[12:-5]
        npz = os.path.join(CACHE, f'preview-{z}-{os.path.getsize(f)}.npz')
        if not os.path.exists(npz):
            P, UV, C, _ = mesh(json.load(open(f, encoding='utf-8')), 0)
            np.savez(npz, P=P.astype(np.float32), UV=UV.astype(np.float32), C=C.astype(np.float32), M=P.mean(1).astype(np.float32))
        d = np.load(npz)
        out[z] = tuple(d[k] for k in ('P', 'UV', 'C', 'M'))
    return out, TEX.get(atlas)


def rot_x(deg):
    a = np.radians(deg)
    return np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])


BODIES = {}
PROP = {}


def body(ch):
    if ch not in BODIES:
        a = ALL[ch]
        skin = TEX.get(a['skin'])
        b = {}
        for p in PARTS:
            g = a['parts'][p]
            b[p] = [mesh(g['base'], skin), mesh(g['over'], skin)] + [mesh(e['mesh'], TEX.get(e['image'])) for e in a['extras'] if e['attach'] == p]
            if 'fore' in g:
                b[p, 'fore'] = [mesh(g['fore'], skin), mesh(g['foreOver'], skin)]
        BODIES[ch] = b
    return BODIES[ch]


def prop(name):
    if name not in PROP:
        f = os.path.join(LIB, 'meshes', f'blocky_prop-{name}.json')
        if not os.path.exists(f):
            PROP[name] = None
            return None
        t = json.load(open(os.path.join(LIB, 'props', f'{name}.json'), encoding='utf-8'))['parts'][0].get('textureId', 'blocky/atlas')
        PROP[name] = mesh(json.load(open(f, encoding='utf-8')), TEX.get(t))
    return PROP[name]


def placed(m, cf, k=1.0, R2=None):
    R = np.array(cf[3:12]).reshape(3, 3)
    if R2 is not None:
        R = R @ R2
    return m[0] * k @ R.T + np.array(cf[:3]), m[1], m[2], m[3]


CUBE = {'positions': [], 'normals': [], 'uvs': [], 'indices': []}
for ax in range(3):
    for sg in (-1, 1):
        n = [0, 0, 0]; n[ax] = sg
        u, v = [(1, 2), (2, 0), (0, 1)][ax]
        b0 = len(CUBE['positions']) // 3
        for a_, b_ in ((-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5)):
            p = [0, 0, 0]; p[ax] = sg * .5; p[u] = a_; p[v] = b_
            CUBE['positions'] += p; CUBE['normals'] += n; CUBE['uvs'] += [a_ + .5, b_ + .5]
        CUBE['indices'] += [b0, b0 + 1, b0 + 2, b0, b0 + 2, b0 + 3]


def frame(s, W, H, Z, atlas):
    cam = s['camera']
    c = np.array(cam['cf'][:3]); R = np.array(cam['cf'][3:12]).reshape(3, 3)
    tris = []
    for P, UV, C, M in Z.values():
        d = M - c.astype(np.float32)
        ok = ((d ** 2).sum(1) < 110 ** 2) & (-(d @ R[:, 2].astype(np.float32)) > -4)
        if ok.any():
            tris.append((P[ok].astype(np.float64), UV[ok].astype(np.float64), C[ok].astype(np.float64), np.full(int(ok.sum()), atlas, np.int64)))
    acts = {}
    for a in s['actors']:
        acts[a['id']] = a
        if not a.get('visible') or not a.get('parts'):
            continue
        b, k, bend = body(a['character']), float(a.get('scale', 1)), a.get('bend') or {}
        for p in PARTS:
            cf = a['parts'].get(p)
            if not cf:
                continue
            tris += [placed(m, cf, k) for m in b[p]]
            if (p, 'fore') in b:
                turn = -1.0 if p.endswith('Leg') else 1.0
                tris += [placed(m, cf, k, rot_x(turn * float(bend.get(p, 0)))) for m in b[p, 'fore']]
        A = ALL[a['character']]
        fid = A['faces'].get(a.get('face', 'calm')) or A['faces'].get(A['defaultFace'])
        if fid:
            tris.append(placed(mesh(A['face'], TEX.get(fid)), a['parts']['Head'], k))
    for p in s.get('props', []):
        m = prop(p.get('asset', '').split(':', 1)[-1])
        if m is None or not p.get('visible', True):
            continue
        k, at = float(p.get('scale') or 1), p.get('attachTo')
        if at:
            a = acts.get(at['actor']); part = ((a or {}).get('parts') or {}).get(at['part'])
            if not part or not a.get('visible'):
                continue
            tris.append(placed(placed(m, at['grip'], k), part))      # the prop in the hand, then the hand in the world
        else:
            tris.append(placed(m, p['cf'], k))
    for fx in s.get('fx', []):
        for inst in fx.get('instances') or []:
            dec = (inst.get('decals') or [None])[0]
            if float((dec or inst).get('transparency') or 0) > 0.6:
                continue
            col = (dec or {}).get('color') or inst.get('color') or (255, 255, 255)
            t = TEX.get(dec['image']) if dec and dec.get('image') else TEX.color(col[:3])
            m = mesh(CUBE, t)
            sh = np.array(col[:3][::-1]) / 255 if dec and dec.get('image') else np.ones(3)
            tris.append(placed((m[0] * np.array(inst.get('size', (1, 1, 1))), m[1], np.tile(sh, (len(m[0]), 1)), m[3]), inst['cf']))
    P, UV, C, T = (np.concatenate(x) for x in zip(*tris))
    img = np.full((H, W, 3), (235, 170, 110), np.float32); zb = np.zeros((H, W))
    tex = np.concatenate(TEX.buf)
    raster(P, UV, T, C, tex, np.array(TEX.off), np.array(TEX.w), np.array(TEX.h), c, R, float(np.tan(np.radians(float(cam.get('fovY', 50))) / 2)), W, H, img, zb)
    return img.astype(np.uint8)


def states(name, plan=None):
    d = os.path.join(CACHE, 'preview', name)
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    subprocess.run(['node', '--no-warnings', 'packages/backends/own/tools/render-blocky.ts', plan or os.path.join(EP, 'scenes', name, 'plan.json'),
                    os.path.join(d, 'none.mp4'), '--lib', LIB, '--cache-plan', '--dump-states', d, '--size', '1280x720'],
                   cwd=os.path.join(ROOT, 'sancho-engine'), stdout=subprocess.DEVNULL, check=True)
    out = []
    for f in sorted(glob.glob(os.path.join(d, 'shot-*.jsonl')), key=lambda f: int(re.search(r'shot-(\d+)', f).group(1))):
        S = sorted((json.loads(l) for l in open(f, encoding='utf-8') if l.strip()), key=lambda s: s['frame'])
        out.append(S)
    shutil.rmtree(d, ignore_errors=True)
    return out


def main():
    global ALL
    a = sys.argv[1:]
    opt = lambda k, d: a[a.index(k) + 1] if k in a else d
    W, H = map(int, opt('--size', '320x180').split('x'))
    every = int(opt('--every', '15'))
    out = opt('--out', os.path.join(CACHE, 'preview'))
    os.makedirs(out, exist_ok=True)
    bodies = os.path.join(CACHE, 'bodies.json')
    if not os.path.exists(bodies):
        subprocess.run(['node', '--no-warnings', os.path.join(ROOT, 'blender-engine', 'sancho_bodies.ts'), LIB, bodies], check=True)
    ALL = json.load(open(bodies, encoding='utf-8'))
    Z, atlas = world()
    lo, _, hi = opt('--shots', '1-999').partition('-')
    for name in a[0].split(','):
        tiles, at = [], 0
        for n, S in enumerate(states(name, opt('--plan', None) and os.path.abspath(opt('--plan', None))), 1):
            if int(lo) <= n <= int(hi or lo):
                step = [i for i in range(0, len(S), every)]
                if step[-1] != len(S) - 1 and len(S) - 1 - step[-1] > every // 2:
                    step.append(len(S) - 1)
                for i in step:
                    im = np.ascontiguousarray(frame(S[i], W, H, Z, atlas))
                    cv2.putText(im, f'{n}: {i / 30:.1f}  [{(at + i) / 30:.1f}]', (4, 13), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (0, 0, 0), 3)
                    cv2.putText(im, f'{n}: {i / 30:.1f}  [{(at + i) / 30:.1f}]', (4, 13), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (255, 255, 255), 1)
                    tiles.append(im)
            at += len(S)
        cols = int(opt('--cols', '6'))
        while len(tiles) % cols:
            tiles.append(np.zeros((H, W, 3), np.uint8))
        cv2.imwrite(os.path.join(out, f'{name}.jpg'), np.vstack([np.hstack(tiles[i:i + cols]) for i in range(0, len(tiles), cols)]), [cv2.IMWRITE_JPEG_QUALITY, 88])
        print(name, len(tiles), 'кадров', os.path.join(out, f'{name}.jpg'), flush=True)


main()
