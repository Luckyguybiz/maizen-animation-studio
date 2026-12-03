"""The room over the head of the hero of a shot (the coordinator, 3 Dec 2026: «на крупных планах срезан верх головы во
всех сценах ролика 10»; the owner named the cut heads). Pure geometry on the engine's frame states, no Blender, no GPU.

sancho's own check (plan-checks.ts headCut, the gap `topcut`) names a head only when 40% of it is out of the frame, so a
close lens (rig face or close, aim -0.45, dist 0.9-1.1) that takes the crown off passes it, and Blender, which draws the
same camera, cuts the same crown. Here:
  - the hero of a frame is the visible actor whose head is nearest the camera's target (the actor the lens is set on);
  - a frame counts when the hero is big on the screen (sancho's rule: the head a twelfth of the height or the torso a
    sixth) and the head is between the side edges;
  - the crown is the top of the head box with its second layer (half 4.5 px of 8), or of what the hero wears on the
    head: the boxes of its character on the Head (`extras`: a cap, a crown, ears) and its hat shell (`skin.hat`), read
    from the library (`use_lib`; video 6 m13, 4 Dec 2026: the sister's guard cap reached 6.7 px and was cut);
  - `fix` turns the camera of every shot up by one angle (what all but BRIEF frames of the shot need), so the crown
    stays MARGIN of the frame height under the top edge; one angle a shot, so a moving lens does not shake. The turn
    is about the camera's own side axis (the look rises, the camera stays where it is), at most MAX_UP of the fovY.

  python blender-engine/headroom.py <states dir> [--fix]           the frames cut and short of room, before (and after)
  python blender-engine/headroom.py --film series/ep10-vampire-city [--scenes b01-b14]   every scene: dumps the states
                                                                    (render-blocky --dump-states, no GPU) and counts

`lens_in_body`: the frames whose lens is inside a body or within 0.3 of a block of a part of it (runs of 3 frames and
more), told by the same report as «ОБЪЕКТИВ В ТЕЛЕ», by blender_plan as LENSBODY and in Blender's SCENE line.
"""
import glob
import json
import math
import os
import re
import subprocess
import sys

SKIN_PX = 5 / 32
HEAD_HALF = 4.5 * SKIN_PX          # 4 px of the head and the half pixel of its second layer (sancho_bodies OVER Head)
TORSO_HALF = (4 * SKIN_PX, 6 * SKIN_PX, 2 * SKIN_PX)
MARGIN = 0.05                      # of the frame height, over the crown
MAX_UP = 0.35                      # of the fovY: the most the look is turned up
RUSH = 0.04                        # of the frame height a frame: the crown of a pass, not of a held lens
BRIEF = 11                         # frames of a shot (0.37 s at 30) that may keep the crown over the line
ASPECT = 16 / 9


def _rot(cf):
    return (cf[3:6], cf[6:9], cf[9:12])


def _project(cam, p):
    """a world point (sancho studs) as (x, y) in -1..1 of the frame (y up), or None behind the lens"""
    c, R = cam['cf'][:3], _rot(cam['cf'])
    d = (p[0] - c[0], p[1] - c[1], p[2] - c[2])
    v = [sum(R[i][j] * d[i] for i in range(3)) for j in range(3)]      # Rᵀ d: right, up, back
    if v[2] > -1e-3:
        return None
    t = math.tan(math.radians(float(cam.get('fovY', 50))) / 2)
    return (v[0] / (-v[2] * t * ASPECT), v[1] / (-v[2] * t))


# the box of the head with what a character wears on it: character id -> (low, high) corners in skin px about the
# head's middle; the plain head when the library is not given or the character wears nothing over it
HEADS = {}


def _turned(v, rot):
    """a point turned x then y then z by degrees (sancho_bodies placed, player.ts)"""
    x, y, z = v
    rx, ry, rz = (math.radians(a) for a in (list(rot or []) + [0, 0, 0])[:3])
    y, z = y * math.cos(rx) - z * math.sin(rx), y * math.sin(rx) + z * math.cos(rx)
    x, z = x * math.cos(ry) + z * math.sin(ry), -x * math.sin(ry) + z * math.cos(ry)
    x, y = x * math.cos(rz) - y * math.sin(rz), x * math.sin(rz) + y * math.cos(rz)
    return x, y, z


def head_span(ch):
    """(low, high) of a character's head with the boxes it wears on it and its hat shell, skin px about the middle"""
    lo, hi = [-4.5] * 3, [4.5] * 3
    for e in ch.get('extras') or []:
        if e.get('attach') != 'Head':
            continue
        size, off, k = (list(e.get('size') or []) + [0, 0, 0])[:3], (list(e.get('offset') or []) + [0, 0, 0])[:3], float(e.get('scale') or 1)
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    p = _turned((sx * size[0] / 2 * k, sy * size[1] / 2 * k, sz * size[2] / 2 * k), e.get('rot'))
                    for i in range(3):
                        lo[i], hi[i] = min(lo[i], p[i] + off[i]), max(hi[i], p[i] + off[i])
    hat = (ch.get('skin') or {}).get('hat') if isinstance(ch.get('skin'), dict) else None
    if hat and hat.get('cells'):
        t = float(hat.get('thick', 1))
        hi[1] = max(hi[1], 4 + t) if any(c >= 8 for c in hat['cells'][1::5]) else hi[1]
    return lo, hi


def use_lib(lib):
    """read what the characters of a library wear on their heads (HEADS); a library read before is not read again.
    HEADROOM_HATS=0: the plain head, as before 4 Dec 2026"""
    if not lib or HEADS.get('') == lib or os.environ.get('HEADROOM_HATS', '1') == '0':
        return
    HEADS.clear()
    HEADS[''] = lib
    for f in glob.glob(os.path.join(lib, 'characters', '*.json')):
        try:
            with open(f, encoding='utf-8') as fh:
                span = head_span(json.load(fh))
        except (OSError, ValueError, TypeError):
            continue
        if span != ([-4.5] * 3, [4.5] * 3):
            HEADS[os.path.basename(f)[:-5]] = span


def _box(cam, cf, half, lo=None, hi=None):
    R = _rot(cf)
    pts = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                o = (sx * half[0], sy * half[1], sz * half[2]) if lo is None else tuple((hi if s > 0 else lo)[i] for i, s in enumerate((sx, sy, sz)))
                p = [cf[i] + sum(R[i][j] * o[j] for j in range(3)) for i in range(3)]
                q = _project(cam, p)
                if q is None:
                    return None
                pts.append(q)
    xs, ys = [q[0] for q in pts], [q[1] for q in pts]
    return min(xs), max(xs), min(ys), max(ys)


def hero(s):
    """the actor the lens is set on: the visible head nearest the camera's target"""
    tg = s['camera'].get('target')
    best, bd = None, 1e9
    for a in s['actors']:
        if not a.get('visible') or 'Head' not in (a.get('parts') or {}):
            continue
        h = a['parts']['Head']
        if tg is None:
            return a
        d = sum((h[i] - tg[i]) ** 2 for i in range(3))
        if d < bd:
            best, bd = a, d
    return best


def crown(s):
    """(the top of the hero's head in -1..1, its height) when the frame counts, else None"""
    a = hero(s)
    if a is None:
        return None
    k = float(a.get('scale') or 1)
    head = _box(s['camera'], a['parts']['Head'], (HEAD_HALF * k,) * 3)
    if head is None:
        return None
    x0, x1, y0, y1 = head
    if x1 <= -1 or x0 >= 1:
        return None
    span = HEADS.get(a.get('character'))
    worn = _box(s['camera'], a['parts']['Head'], None, *[[v * SKIN_PX * k for v in side] for side in span]) if span else None
    torso = _box(s['camera'], a['parts']['Torso'], tuple(v * k for v in TORSO_HALF)) if 'Torso' in a['parts'] else None
    big = (y1 - y0) >= 2 / 12 or (torso is not None and torso[3] - torso[2] >= 2 / 6)
    return (max(y1, worn[3]) if worn else y1, y1 - y0) if big else None


def _pitch(cf, ang):
    """the camera turned up by ang (radians) about its own side axis: R · Rx(ang)"""
    R = _rot(cf)
    c, s_ = math.cos(ang), math.sin(ang)
    Rx = ((1, 0, 0), (0, c, -s_), (0, s_, c))
    N = [[sum(R[i][k] * Rx[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
    return list(cf[:3]) + N[0] + N[1] + N[2]


def need(s):
    """the angle (radians) this frame needs the look turned up so the crown keeps MARGIN; 0 when it has room"""
    c = crown(s)
    if c is None:
        return 0.0
    top = c[0]
    lim = 1 - 2 * MARGIN
    if top <= lim:
        return 0.0
    t = math.tan(math.radians(float(s['camera'].get('fovY', 50))) / 2)
    return max(0.0, math.atan(top * t) - math.atan(lim * t))


def shots(S):
    by = {}
    for s in S:
        by.setdefault(s.get('shot'), []).append(s)
    return by


def steady(ss):
    """for the frames of one shot: the hero's crown holds (it moves under RUSH of the frame a frame), not a pass"""
    tops = [crown(s) for s in ss]
    out = []
    for i in range(len(ss)):
        a, b = tops[max(0, i - 1)], tops[min(len(ss) - 1, i + 1)]
        out.append(tops[i] is not None and a is not None and b is not None and abs(b[0] - a[0]) / 2 <= RUSH)
    return out


def count(S):
    """(frames that count, the crown cut, the crown short of the margin, of them in a pass over the lens)"""
    n = cut = short = passing = 0
    for ss in shots(S).values():
        for s, held in zip(ss, steady(ss)):
            c = crown(s)
            if c is None:
                continue
            n += 1
            if not held:
                passing += c[0] > 1
                continue
            cut += c[0] > 1
            short += c[0] > 1 - 2 * MARGIN + 1e-6
    return n, cut, short, passing


def fix(S):
    """turn the look of every shot up by the angle its frames need (in place); returns {shot: degrees}"""
    turned = {}
    for shot, ss in shots(S).items():
        # a crown that passes over the top for a moment (a flight in, a landing, a hop) is not the lens's fault: up to
        # BRIEF frames of a shot may stay over the line (under sancho's 0.4 s of a topcut), so they do not tilt it all
        # and a crown that rushes over the screen (a body walking into a low lens and over it, b23 of video 10) is a
        # pass the shot means: only the frames where the crown holds (moves under RUSH of the frame a frame) count
        held = steady(ss)
        ns = sorted((need(s) if h else 0.0 for s, h in zip(ss, held)), reverse=True)
        ang = ns[BRIEF] if len(ns) > BRIEF else 0.0
        if ang <= 0:
            continue
        ang = min(ang, math.radians(float(ss[0]['camera'].get('fovY', 50))) * MAX_UP)
        for s in ss:
            s['camera']['cf'] = _pitch(s['camera']['cf'], ang)
        turned[shot] = round(math.degrees(ang), 1)
    return turned


# ---------------------------------------------------------------- the lens in a body
# (the coordinator, 3 Dec 2026, video 9 c07: a villager walked up to the lens and for 1.5 s the frame was all his
# blocks; sancho's `lens` rule counts only an arm or a leg before the lens, on trial, and the sheet did not name it)
PART_PX = {'Head': (8, 8, 8), 'Torso': (8, 12, 4), 'Right Arm': (4, 12, 4), 'Left Arm': (4, 12, 4),
           'Right Leg': (4, 12, 4), 'Left Leg': (4, 12, 4)}
NEAR = 0.3 * 2.5                   # studs: 0.3 of a block (a block is 2.5 studs) from the box of a part, or inside it
NEAR_FRAMES = 3                    # a run shorter than this (0.1 s) is a cut through, not seen


def lens_gap(s):
    """(the nearest gap in studs between the lens and a part of a visible body, who) for one frame; under 0 inside"""
    c = s['camera']['cf'][:3]
    best, who = 1e9, ''
    for a in s['actors']:
        if not a.get('visible') or not a.get('parts'):
            continue
        k = float(a.get('scale') or 1)
        for part, cf in a['parts'].items():
            px = PART_PX.get(part)
            if not px:
                continue
            over = 0.5 if part == 'Head' else 0.25
            half = [(v / 2 + over) * SKIN_PX * k for v in px]
            R = _rot(cf)
            d = [c[i] - cf[i] for i in range(3)]
            loc = [sum(R[i][j] * d[i] for i in range(3)) for j in range(3)]
            out = [max(0.0, abs(loc[j]) - half[j]) for j in range(3)]
            gap = math.sqrt(sum(v * v for v in out)) if any(out) else -min(half[j] - abs(loc[j]) for j in range(3))
            if gap < best:
                best, who = gap, f"{a['id']} {part}"
    return best, who


def lens_in_body(S):
    """runs of frames whose lens is inside a body or nearer NEAR to it: [{shot, frame (1-based in the scene), frames,
    seconds, who, gap}] (runs of NEAR_FRAMES frames and more)"""
    runs, cur = [], None
    fps = S[0].get('fps', 30) if S else 30
    for i, s in enumerate(S):
        g, who = lens_gap(s)
        hit = g < NEAR
        if hit and cur and cur['shot'] == s.get('shot') and cur['end'] == i - 1:
            cur['end'] = i
            if g < cur['gap']:
                cur['gap'], cur['who'] = g, who
        elif hit:
            cur = {'shot': s.get('shot'), 'start': i, 'end': i, 'gap': g, 'who': who}
            runs.append(cur)
    out = []
    for r in runs:
        n = r['end'] - r['start'] + 1
        if n >= NEAR_FRAMES:
            out.append({'shot': r['shot'], 'frame': r['start'] + 1, 'frames': n, 'seconds': round(n / fps, 2),
                        'who': r['who'], 'gap': round(r['gap'], 2)})
    return out


def read_states(d):
    def key(f):
        m = re.match(r'shot-(\d+)(.*)\.jsonl$', os.path.basename(f))
        return (int(m.group(1)), m.group(2)) if m else (1 << 30, os.path.basename(f))
    out = []
    for f in sorted(glob.glob(os.path.join(d, 'shot-*.jsonl')), key=key):
        with open(f, encoding='utf-8') as fh:
            part = [json.loads(l) for l in fh if l.strip()]
        part.sort(key=lambda s: s['frame'])
        out += part
    return out


def report(name, S):
    n0, c0, s0, p0 = count(S)
    turned = fix(S)
    n1, c1, s1, _ = count(S)
    lb = lens_in_body(S)
    pct = lambda a, b: f'{100 * a / max(b, 1):.0f}%'
    print(f'{name}: крупных кадров {n0}; срезано {c0} ({pct(c0, n0)}) -> {c1} ({pct(c1, n1)}); '
          f'без запаса 5% {s0} ({pct(s0, n0)}) -> {s1} ({pct(s1, n1)}); пролёт над объективом {p0}; планы подняты: '
          + (', '.join(f'{k}: {v}°' for k, v in turned.items()) or 'нет')
          + ('; ОБЪЕКТИВ В ТЕЛЕ: ' + ', '.join(f"план {r['shot']} кадр {r['frame']} {r['seconds']} с ({r['who']})" for r in lb) if lb else ''))
    return n0, c0, s0, c1, s1, p0


def main(a):
    if '--film' not in a:
        report(os.path.basename(a[0].rstrip('/\\')), read_states(a[0]))
        return
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    film = os.path.abspath(a[a.index('--film') + 1])
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from blender_film import scenes_of, pick
    names = pick(scenes_of(film), a[a.index('--scenes') + 1] if '--scenes' in a else None)
    work = os.environ.get('HEADROOM_WORK', 'E:/maizen-tmp/headroom')
    tot = [0] * 6
    for name in names:
        d = os.path.join(work, f'{os.path.basename(film)}-{name}-{os.getpid()}')
        os.makedirs(d, exist_ok=True)
        subprocess.run(['node', '--no-warnings', 'packages/backends/own/tools/render-blocky.ts',
                        os.path.join(film, 'scenes', name, 'plan.json'), os.path.join(d, 'none.mp4'),
                        '--lib', os.path.join(film, 'lib'), '--cache-plan', '--dump-states', d, '--size', '1280x720'],
                       cwd=os.path.join(root, 'sancho-engine'), check=True, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL)
        use_lib(os.path.join(film, 'lib'))
        r = report(name, read_states(d))
        tot = [x + y for x, y in zip(tot, r)]
    n, c0, s0, c1, s1, p0 = tot
    print(f'ВСЕГО: крупных кадров {n}; срезано {c0} ({100 * c0 / max(n, 1):.0f}%) -> {c1} ({100 * c1 / max(n, 1):.0f}%); '
          f'без запаса {s0} ({100 * s0 / max(n, 1):.0f}%) -> {s1} ({100 * s1 / max(n, 1):.0f}%); '
          f'пролёт над объективом (не правится) {p0}')


if __name__ == '__main__':
    main(sys.argv[1:])
