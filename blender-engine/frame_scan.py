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
# (a noisy texture at the lens, the sand of the trap box's wall: no colour over 60%, and not smooth; video 4 s14 plan
# 3, 3.6 s, 4 Dec 2026) after a blur of BLUR px, GAMUT_SHARE of the frame within GAMUT_TOL of its median colour.
# Videos 3, 4, 5, 10: only s14 came over 0.9; a frame of grass came to 0.5
BLUR = 4
GAMUT_SHARE = 0.9
GAMUT_TOL = 18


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
        if _one_gamut(fr[i]):
            out.append(i)
            continue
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


def _one_gamut(fr):
    """the frame is one texture: after a box blur GAMUT_SHARE of it within GAMUT_TOL of its median colour, the median
    not sky nor grass"""
    import numpy as np
    k = BLUR
    c = np.cumsum(np.cumsum(np.pad(fr.astype(np.float64), ((k + 1, k), (k + 1, k), (0, 0)), mode='edge'), 0), 1)
    f = (c[2 * k + 1:, 2 * k + 1:] - c[:-2 * k - 1, 2 * k + 1:] - c[2 * k + 1:, :-2 * k - 1] + c[:-2 * k - 1, :-2 * k - 1]) / (2 * k + 1) ** 2
    m = np.median(f.reshape(-1, 3), axis=0)
    if (m[2] > m[0] + 30 and m[2] > m[1]) or (m[1] > m[0] + 20 and m[1] > m[2] + 20):
        return False
    return float((np.abs(f - m).max(axis=2) < GAMUT_TOL).mean()) >= GAMUT_SHARE


def _accepts(plan):
    """[(start, end, why)] of the shots whose closed frame the plan accepts: `closed@N`, or the hero hidden in it
    (`hidden DAD@N`, headroom.py): video 4 s14, Dad under the fallen box is the joke (the coordinator, 4 Dec 2026)"""
    import json
    import re
    try:
        with open(plan, encoding='utf-8') as fh:
            p = json.load(fh)
    except (OSError, ValueError, TypeError):
        return []
    t, spans = 0.0, []
    for sh in p.get('shots') or []:
        spans.append((t, t + float(sh.get('dur') or 0)))
        t = spans[-1][1]
    out = []
    for x in p.get('accept') or []:
        g = str((x or {}).get('gap') or '') if isinstance(x, dict) else ''
        m = re.fullmatch(r'(?:closed|hidden \S+)@(\d+)', g)
        if m and 0 < int(m.group(1)) <= len(spans):
            out.append((*spans[int(m.group(1)) - 1], str(x.get('why') or 'принято планом')))
    return out


def scan(mp4, fps=30, plan=None):
    """runs of frames one flat thing fills: [{frame (1-based), frames, seconds, at}]; a run inside a shot the plan
    accepts (_accepts) carries its `why`"""
    acc = _accepts(plan) if plan else []
    out = []
    for a, b in _runs(flat_frames(mp4), FLAT_FRAMES):
        r = {'frame': a + 1, 'frames': b - a + 1, 'seconds': round((b - a + 1) / fps, 2), 'at': round(a / fps, 2)}
        why = next((w for t0, t1, w in acc if t0 - 0.2 <= a / fps and b / fps <= t1 + 0.2), None)
        out.append(dict(r, why=why) if why else r)
    return out


def line(name, runs):
    """the defect line of the runs not accepted, then a line of the accepted; empty when none"""
    say = lambda rs: ', '.join(f"кадры {r['frame']}-{r['frame'] + r['frames'] - 1} с {r['at']} с, {r['seconds']} с" + (f": {r['why']}" if r.get('why') else '') for r in rs)
    bad, ok = [r for r in runs if not r.get('why')], [r for r in runs if r.get('why')]
    return chr(10).join(([f'  БРАК {name} КАДР ЗАКРЫТ (видео): ' + say(bad)] if bad else []) + ([f'  принят {name} КАДР ЗАКРЫТ (видео): ' + say(ok)] if ok else []))


def main(a):
    d = a[0]
    names = a[1:] or sorted(f[:-4] for f in os.listdir(d) if f.endswith('.mp4') and '-blender' not in f)
    bad = 0
    for n in names:
        runs = scan(os.path.join(d, n + '.mp4'), plan=os.path.join(os.path.dirname(os.path.abspath(d)), 'scenes', n, 'plan.json'))
        if runs:
            bad += any(not r.get('why') for r in runs)
            print(line(n, runs))
    print(f'БРАК: {bad} сцен' if bad else 'БРАК: нет')
    return 3 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
