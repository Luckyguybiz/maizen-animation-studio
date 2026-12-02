"""The light of a video against the reference (the owner, 3 Dec 2026, after compare.mp4: «в рефе всё по существу, и
освещение хорошее»: Takuto's Vd2wj48og08 is a clear noon, a blue sky with clouds, an even bright light without dark
corners, saturated colours).

Measures a video by frames sampled evenly over it:
  - brightness: the mean luma of the frame (Rec. 601, 0-255);
  - saturation: the mean HSV saturation of the frame (0-1);
  - dark: the share of the frame darker than luma 50 (dark corners).
The value of a video is the median over its frames (a cut to black, a title card do not move it).

  python studio/tools/light-ref.py <video.mp4 | dir of frames> [--every 2] [--json]   measure
  --day: only the frames under an open day sky (a fifth of the top rows bright blue); the reference profile is the
  reference's day frames (the owner wants a clear noon; its night and rooms are other light)
  python studio/tools/light-ref.py <video.mp4> --check                        against the reference, band ±10%
  python studio/tools/light-ref.py <ref.mp4> --save studio/motion-ref/takuto-light.json   keep a reference profile

Code 0: in the band; 7: out of it (with --check).
"""
import json
import os
import subprocess
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.join(HERE, '..', 'motion-ref', 'takuto-light.json')
BAND = 0.10
DARK = 50


def frames(path, every):
    """frames every `every` seconds, scaled to 320 wide (the light of a frame does not need more)"""
    cmd = ['ffmpeg', '-v', 'error', '-i', path, '-an', '-vf', f'fps=1/{every},scale=320:-2', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-']
    probe = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', path], capture_output=True, text=True, check=True)
    w, h = [int(x) for x in probe.stdout.strip().split(',')[:2]]
    h2 = int(round(h * 320 / w / 2)) * 2
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    size = 320 * h2 * 3
    for i in range(len(raw) // size):
        yield np.frombuffer(raw[i * size:(i + 1) * size], np.uint8).reshape(h2, 320, 3)


def images(folder):
    for name in sorted(os.listdir(folder)):
        if name.lower().endswith(('.png', '.jpg')):
            f = cv2.imread(os.path.join(folder, name))
            yield cv2.resize(f, (320, int(round(f.shape[0] * 320 / f.shape[1] / 2)) * 2))


def daylit(f):
    """a frame under an open day sky: a fifth of its top rows or more is a bright blue sky"""
    top = cv2.cvtColor(f[: f.shape[0] // 4], cv2.COLOR_BGR2HSV)
    sky = (top[:, :, 0] >= 95) & (top[:, :, 0] <= 125) & (top[:, :, 1] >= 40) & (top[:, :, 2] >= 170)
    return sky.mean() >= 0.2


def measure(path, every=2.0, day=False):
    rows = []
    for f in (images(path) if os.path.isdir(path) else frames(path, every)):
        if day and not daylit(f):
            continue
        y = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY).astype(np.float32)
        s = cv2.cvtColor(f, cv2.COLOR_BGR2HSV)[:, :, 1].astype(np.float32) / 255
        if y.mean() < 8:  # a cut to black
            continue
        rows.append((float(y.mean()), float(s.mean()), float((y < DARK).mean())))
    if not rows:
        raise SystemExit(f'{path}: ни одного кадра')
    a = np.array(rows)
    return {'name': os.path.basename(os.path.normpath(path)), **({'day': True} if day else {}), 'frames': len(rows), 'brightness': round(float(np.median(a[:, 0])), 1),
            'saturation': round(float(np.median(a[:, 1])), 3), 'dark': round(float(np.median(a[:, 2])), 3)}


def check(m, ref):
    out = []
    for key, word in (('brightness', 'яркость'), ('saturation', 'насыщенность')):
        lo, hi = ref[key] * (1 - BAND), ref[key] * (1 + BAND)
        ok = lo <= m[key] <= hi
        out.append((ok, f'{word}: {m[key]} (референс {ref[key]}, полоса {lo:.3g}-{hi:.3g}) {"в норме" if ok else ("ниже" if m[key] < lo else "выше")}'))
    # dark corners: not more than the reference's share and 5 points of the frame
    ok = m['dark'] <= ref['dark'] + 0.05
    out.append((ok, f'тёмное (темнее {DARK}): {m["dark"]:.1%} кадра (референс {ref["dark"]:.1%}, можно до {ref["dark"] + 0.05:.1%}) {"в норме" if ok else "больше"}'))
    return out


def main(argv):
    if not argv or argv[0] in ('-h', '--help'):
        print(__doc__)
        return 0
    path, every = argv[0], float(argv[argv.index('--every') + 1]) if '--every' in argv else 2.0
    m = measure(path, every, '--day' in argv)
    if '--save' in argv:
        dest = argv[argv.index('--save') + 1]
        with open(dest, 'w', encoding='utf-8') as fh:
            json.dump(m, fh, ensure_ascii=False, indent=1)
        print(f'сохранено: {dest}')
    if '--json' in argv:
        print(json.dumps(m, ensure_ascii=False))
        return 0
    print(f'{m["name"]}: {m["frames"]} кадров, яркость {m["brightness"]}, насыщенность {m["saturation"]}, тёмное {m["dark"]:.1%}')
    if '--check' in argv:
        ref = json.load(open(REF, encoding='utf-8'))
        rows = check(m, ref)
        for ok, line in rows:
            print(('  ' if ok else '  ВНЕ ПОЛОСЫ ') + line)
        return 0 if all(ok for ok, _ in rows) else 7
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
