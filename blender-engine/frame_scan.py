"""The drawn video of a scene looked at after the render: runs of frames where one flat thing fills the frame (a body, a
thing or a block at the lens), what the checks on the plan (headroom.py) did not see. Told, not changed.

The coordinator's scanner (4 Dec 2026): video 3 in Blender, 49 scenes, caught s04 (a crate at the lens), s12 (the
sneeze cloud, the whole frame white), s23 (sky over 60% of the frame, the robber's head cut by the bottom), s45 (a
bathtub) with no false alarm once the grass was left out.

  python blender-engine/frame_scan.py <film>/film-blender [scene ...]   -> a line a run, exit code 3 when any
"""
import os
import subprocess
import sys

W, H = 160, 90
FLAT_SHARE = 0.6                   # of the frame: one colour (24 levels a channel), or smooth and not sky nor grass
FLAT_FRAMES = 5                    # a run shorter than this is a cut or a flash


def _runs(ix, minlen):
    out, s, prev = [], None, None
    for i in ix:
        if s is None:
            s = i
        elif i != prev + 1:
            out.append((s, prev))
            s = i
        prev = i
    if s is not None:
        out.append((s, prev))
    return [(a, b) for a, b in out if b - a + 1 >= minlen]


def flat_frames(mp4):
    """the indices (0-based) of the frames of a video one flat thing fills"""
    import numpy as np
    raw = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', mp4, '-vf', f'scale={W}:{H}', '-f', 'rawvideo',
                          '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    fr = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)
    out = []
    for i in range(len(fr)):
        f = fr[i].astype(np.int16)
        grass = (f[..., 1] > f[..., 0] + 20) & (f[..., 1] > f[..., 2] + 20)   # the ground from above is smooth when small
        q = (f[~grass] // 24).reshape(-1, 3)
        if not len(q):
            continue
        _, cnt = np.unique(q[:, 0] * 10000 + q[:, 1] * 100 + q[:, 2], return_counts=True)
        # smooth and not sky: a face of a block, a thing or a body at the lens has few big texels
        g = np.abs(np.diff(f, axis=1))[:-1].sum(axis=2) + np.abs(np.diff(f, axis=0))[:, :-1].sum(axis=2)
        ff = f[:-1, :-1]
        sky = (ff[..., 2] > ff[..., 0] + 30) & (ff[..., 2] > ff[..., 1])
        smooth = ((g < 8) & ~sky & ~grass[:-1, :-1]).mean()
        if cnt.max() / (H * W) > FLAT_SHARE or smooth > FLAT_SHARE:
            out.append(i)
    return out


def scan(mp4, fps=30):
    """runs of frames one flat thing fills: [{frame (1-based), frames, seconds, at}]"""
    return [{'frame': a + 1, 'frames': b - a + 1, 'seconds': round((b - a + 1) / fps, 2), 'at': round(a / fps, 2)}
            for a, b in _runs(flat_frames(mp4), FLAT_FRAMES)]


def line(name, runs):
    return f'  БРАК {name} КАДР ЗАКРЫТ (видео): ' + ', '.join(f"кадры {r['frame']}-{r['frame'] + r['frames'] - 1} с {r['at']} с, {r['seconds']} с" for r in runs)


def main(a):
    d = a[0]
    names = a[1:] or sorted(f[:-4] for f in os.listdir(d) if f.endswith('.mp4') and '-blender' not in f)
    bad = 0
    for n in names:
        runs = scan(os.path.join(d, n + '.mp4'))
        if runs:
            bad += 1
            print(line(n, runs))
    print(f'БРАК: {bad} сцен' if bad else 'БРАК: нет')
    return 3 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
