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
# the films whose lens is turned up for the crowns of all the big heads in the frame, not only the hero's (the
# coordinator, 4 Dec 2026: Dad beside the baby lost his crown in 7 scenes of video 3; videos 4 and 5 have the same
# pairs). Videos 6-10 keep the hero's crown only: they were drawn or are being drawn. HEADROOM_ALL=1 or 0 overrides.
ALL_HEADS_FILMS = {'ep3-wolves', 'ep4-pandas', 'ep5-golem'}
ALL = [False]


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
    if lib:
        world_of(os.path.abspath(lib))     # the world's blocks for `wall` (4 Dec 2026)
    if not lib or HEADS.get('') == lib or os.environ.get('HEADROOM_HATS', '1') == '0':
        return
    HEADS.clear()
    HEADS[''] = lib
    ALL[0] = os.path.basename(os.path.dirname(os.path.abspath(lib))) in ALL_HEADS_FILMS
    MOBS.clear()
    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(lib)), 'assets.json'), encoding='utf-8') as fh:
            MOBS.update(str(m.get('kind')) for m in json.load(fh).get('mobs') or [] if m.get('kind'))
    except (OSError, ValueError, TypeError, AttributeError):
        pass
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


def all_heads():
    """the lens is turned for every big head of the frame (ALL_HEADS_FILMS, HEADROOM_ALL)"""
    env = os.environ.get('HEADROOM_ALL')
    return env == '1' if env in ('0', '1') else ALL[0]


def crown(s):
    """(the top of the hero's head in -1..1, its height) when the frame counts, else None; in a film of
    ALL_HEADS_FILMS the highest of the big heads of all the visible actors whose head is not wholly over the frame"""
    a = hero(s)
    c = _crown_of(s, a) if a is not None else None
    if not all_heads():
        return c
    for b in s['actors']:
        if b is a or not b.get('visible') or 'Head' not in (b.get('parts') or {}) or b.get('id') == 'CAM':
            continue
        cb = _crown_of(s, b, whole_over=False)
        if cb is not None and (c is None or cb[0] > c[0]):
            c = cb
    return c


def _crown_of(s, a, whole_over=True):
    """(top, height) of one actor's head when it is big on the screen and between the side edges; a head wholly
    over the top edge (a body framed from the waist down) counts only for the hero"""
    k = float(a.get('scale') or 1)
    head = _box(s['camera'], a['parts']['Head'], (HEAD_HALF * k,) * 3)
    if head is None:
        return None
    x0, x1, y0, y1 = head
    if x1 <= -1 or x0 >= 1 or (not whole_over and y0 >= 1):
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


def _gap_in(c, cf, half, lo=None, hi=None):
    """the gap in studs from point c to a box about cf (half sizes, or corners lo/hi in its frame); under 0 inside"""
    R = _rot(cf)
    d = [c[i] - cf[i] for i in range(3)]
    loc = [sum(R[i][j] * d[i] for i in range(3)) for j in range(3)]
    if lo is not None:
        mid = [(lo[j] + hi[j]) / 2 for j in range(3)]
        half = [(hi[j] - lo[j]) / 2 for j in range(3)]
        loc = [loc[j] - mid[j] for j in range(3)]
    out = [max(0.0, abs(loc[j]) - half[j]) for j in range(3)]
    return math.sqrt(sum(v * v for v in out)) if any(out) else -min(half[j] - abs(loc[j]) for j in range(3))


# ---------------------------------------------------------------- the things of the place (the creatures of cells)
# (the coordinator, 4 Dec 2026, video 3 s44 plan 10: the white wolf LUNA stood between the lens and the hero and took
# two thirds of the frame; the wolves, the pandas of video 4 and the golem of video 5 are props of cells, not actors,
# and the lens and foreground checks looked at actors only)
PROPBOX = {}
# the creatures of the film (its assets.json `mobs`: a kind and the props of its frames, wolf_pale_sit, wolf_pale_sit_open);
# the other things of the place (a door, planks, a grate the lens looks through) are the engine's `block` and not told
# here (HEADROOM_THINGS=all: every thing of the place)
MOBS = set()


def is_mob(name):
    return os.environ.get('HEADROOM_THINGS') == 'all' or any(name == k or name.startswith(k + '_') for k in MOBS)


def prop_box(asset):
    """(low, high) corners of a prop of the library in its own frame, studs at scale 1; None when it is not known"""
    name = str(asset or '')
    name = name[3:] if name.startswith('wh:') else name
    if not name or not HEADS.get(''):
        return None
    if name in PROPBOX:
        return PROPBOX[name]
    lib, box = HEADS[''], None
    try:
        with open(os.path.join(lib, 'props', f'{name}.json'), encoding='utf-8') as fh:
            parts = json.load(fh).get('parts') or []
        lo, hi = [1e9] * 3, [-1e9] * 3
        for p in parts:
            m = p.get('mesh') or {}
            pl, ph = [-v / 2 for v in p.get('size') or [0, 0, 0]], [v / 2 for v in p.get('size') or [0, 0, 0]]
            mf = os.path.join(lib, 'meshes', str(m.get('id', '')).replace('/', '_') + '.json') if m.get('id') else None
            if mf and os.path.exists(mf):
                with open(mf, encoding='utf-8') as fh:
                    pos = json.load(fh).get('positions') or []
                if pos:
                    k, off = list(m.get('scale') or [1, 1, 1]), list(m.get('offset') or [0, 0, 0])
                    pl = [min(pos[j::3]) * k[j] + off[j] for j in range(3)]
                    ph = [max(pos[j::3]) * k[j] + off[j] for j in range(3)]
            cf = p.get('cf') or [0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 1]
            R = _rot(cf)
            for sx in (pl[0], ph[0]):
                for sy in (pl[1], ph[1]):
                    for sz in (pl[2], ph[2]):
                        o = (sx, sy, sz)
                        q = [cf[i] + sum(R[i][j] * o[j] for j in range(3)) for i in range(3)]
                        lo, hi = [min(lo[i], q[i]) for i in range(3)], [max(hi[i], q[i]) for i in range(3)]
        box = (lo, hi) if lo[0] < hi[0] else None
    except (OSError, ValueError, TypeError):
        box = None
    PROPBOX[name] = box
    return box


def things(s, every=False):
    """the visible creatures of the place in a frame with their boxes: [(id, name, cf, lo, hi)] (studs, scaled); not
    the things in a hand. every=True: every thing of the place (a door, a gate, a chest) too"""
    out = []
    for p in s.get('props') or []:
        if not p.get('visible') or p.get('attachTo') or not p.get('cf'):
            continue
        name = str(p.get('asset', ''))[3:] if str(p.get('asset', '')).startswith('wh:') else str(p.get('asset', ''))
        if not every and not is_mob(name):
            continue
        b = prop_box(p.get('asset'))
        if not b:
            continue
        k = float(p.get('scale') or 1)
        out.append((p['id'], name, p['cf'], [v * k for v in b[0]], [v * k for v in b[1]]))
    return out


def lens_gap(s):
    """(the nearest gap in studs between the lens and a part of a visible body or a thing of the place, who) for one
    frame; under 0 inside"""
    c = s['camera']['cf'][:3]
    best, who = 1e9, ''
    for pid, name, cf, lo, hi in things(s):
        # (a thing as big as the place, a bridge, a house of cells: the lens may stand under or beside it)
        if max(hi[j] - lo[j] for j in range(3)) > 12 * 2.5:
            continue
        g = _gap_in(c, cf, None, lo, hi)
        if g < best:
            best, who = g, name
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


# ---------------------------------------------------------------- the foreground over the hero
FRONT_SHARE = 1 / 3                # of the frame: a thing nearer the lens than the hero covers it
FRONT_FRAMES = 9                   # 0.3 s at 30
AT_LENS = 2.5                      # studs (a block): a thing this near the lens is seen big at the edge of the frame
AT_LENS_SHARE = 0.15               # of the frame, for a thing at the lens (video 3 s44 plan 7: the wolf's side, 23%)
# a thing of the place that is not a creature (a cell door, a laser gate, bars, glass) counts only this near the lens:
# a grate a block away is looked through, one at the lens is a few huge flat pixels over the frame (video 6 m07 frames
# 393-426: the cell door 0.28 studs from the lens; m10 frames 397-434: the lens inside the laser gate; not: a chest
# 1.21 studs off in video 10 b01, the laser gate 1.75 off in m10 plan 13)
THING_AT_LENS = 1.0
AIM_SLACK = 1.0                    # studs: a creature this near the lens's target is the one the shot is about
# and only a flat thing (a door, a gate, a grate, a slab: its least side a block or less and a fifth of its largest or
# less): inside a big one the lens stands by design (a train car, a pond, a mushroom house, a bridge in video 3); and
# standing (its thin side across, not up): a floor under the lens (the deck of a rope bridge the heroes stand on,
# video 4 s14, s29) is looked down at, as the tops of the world's blocks
FLAT_SIDE, FLAT_SHARE = 2.5, 0.2


def flat(lo, hi):
    side = [hi[j] - lo[j] for j in range(3)]
    thin = min(range(3), key=lambda j: side[j])
    return thin != 1 and side[thin] <= FLAT_SIDE and side[thin] <= FLAT_SHARE * max(side)


def _share(b):
    """the share of the frame a projected box (x0, x1, y0, y1) covers"""
    if b is None:
        return 0.0
    w = max(0.0, min(1.0, b[1]) - max(-1.0, b[0]))
    h = max(0.0, min(1.0, b[3]) - max(-1.0, b[2]))
    return w * h / 4


def _dist(c, p):
    return math.sqrt(sum((c[i] - p[i]) ** 2 for i in range(3)))


def _box_clip(cam, cf, lo, hi, near=0.05):
    """the projected box (x0, x1, y0, y1) of a box about cf with corners lo/hi, cut by the plane `near` studs before
    the lens (a thing beside or around the lens is seen only by what is in front of it); None when all is behind"""
    c, Rc = cam['cf'][:3], _rot(cam['cf'])
    R = _rot(cf)
    t = math.tan(math.radians(float(cam.get('fovY', 50))) / 2)
    corners = {}
    for ix, sx in enumerate((lo[0], hi[0])):
        for iy, sy in enumerate((lo[1], hi[1])):
            for iz, sz in enumerate((lo[2], hi[2])):
                p = [cf[i] + R[i][0] * sx + R[i][1] * sy + R[i][2] * sz for i in range(3)]
                d = (p[0] - c[0], p[1] - c[1], p[2] - c[2])
                corners[(ix, iy, iz)] = [sum(Rc[i][j] * d[i] for i in range(3)) for j in range(3)]
    pts = [v for v in corners.values() if v[2] <= -near]
    for a in corners:
        for k in range(3):
            if a[k] == 0:
                b = tuple(1 if j == k else a[j] for j in range(3))
                p, q = corners[a], corners[b]
                if (p[2] + near) * (q[2] + near) < 0:
                    f = (-near - p[2]) / (q[2] - p[2])
                    pts.append([p[j] + (q[j] - p[j]) * f for j in range(3)])
    if not pts:
        return None
    xy = [(v[0] / (-v[2] * t * ASPECT), v[1] / (-v[2] * t)) for v in pts]
    return min(x for x, _ in xy), max(x for x, _ in xy), min(y for _, y in xy), max(y for _, y in xy)


def front(s):
    """(share, who) of the biggest thing that hides the frame: nearer the lens than the hero's head (its nearest
    point) and FRONT_SHARE of the frame or more, or within AT_LENS of the lens and AT_LENS_SHARE or more; a body of
    another actor or a thing of the place (a creature of cells); (0, '') when none"""
    me = hero(s)
    if me is None:
        return 0.0, ''
    cam = s['camera']
    c = cam['cf'][:3]
    far = _dist(c, me['parts']['Head'][:3])
    best = (0.0, '')
    tg = cam.get('target')
    for pid, name, cf, lo, hi in things(s, every=True):
        mob = is_mob(name)
        if mob and max(hi[j] - lo[j] for j in range(3)) > 12 * 2.5:
            continue
        # the creature the lens is aimed at is the hero of the shot (video 4, 4 Dec 2026: the panda PAN, the turtle TUR
        # of a close or medium shot came out as their own foreground; their models are named by the pose, panda_sit,
        # turtle_look_down, not by the actor)
        if mob and tg is not None and _gap_in(tg, cf, None, lo, hi) < AIM_SLACK:
            continue
        g = _gap_in(c, cf, None, lo, hi)
        if g >= far or (not mob and (g >= THING_AT_LENS or not flat(lo, hi))):
            continue
        sh = 1.0 if g < 0 else _share(_box_clip(cam, cf, lo, hi))
        if ((mob and sh >= FRONT_SHARE) or (g < AT_LENS and sh >= AT_LENS_SHARE)) and sh > best[0]:
            best = (sh, name)
    for a in s['actors']:
        if a is me or not a.get('visible') or not a.get('parts') or a.get('id') == 'CAM':
            continue
        k = float(a.get('scale') or 1)
        boxes = []
        for part, cf in a['parts'].items():
            px = PART_PX.get(part)
            if px and _dist(c, cf[:3]) < far:
                boxes.append(_box(cam, cf, [v / 2 * SKIN_PX * k for v in px]))
        boxes = [b for b in boxes if b]
        if not boxes:
            continue
        b = (min(x[0] for x in boxes), max(x[1] for x in boxes), min(x[2] for x in boxes), max(x[3] for x in boxes))
        sh = _share(b)
        if sh >= FRONT_SHARE and sh > best[0]:
            best = (sh, a['id'])
    return best


def foreground(S):
    """runs of frames where a thing nearer the lens than the hero covers FRONT_SHARE of the frame and more:
    [{shot, frame, frames, seconds, who, share}] (runs of FRONT_FRAMES frames and more)"""
    runs, cur = [], None
    fps = S[0].get('fps', 30) if S else 30
    for i, s in enumerate(S):
        sh, who = front(s)
        if sh > 0 and cur and cur['shot'] == s.get('shot') and cur['end'] == i - 1 and cur['who'] == who:
            cur['end'] = i
            cur['share'] = max(cur['share'], sh)
        elif sh > 0:
            cur = {'shot': s.get('shot'), 'start': i, 'end': i, 'who': who, 'share': sh}
            runs.append(cur)
    return [{'shot': r['shot'], 'frame': r['start'] + 1, 'frames': r['end'] - r['start'] + 1,
             'seconds': round((r['end'] - r['start'] + 1) / fps, 2), 'who': r['who'], 'share': round(r['share'], 2)}
            for r in runs if r['end'] - r['start'] + 1 >= FRONT_FRAMES]


# The blocks of the world at the lens (the coordinator, 4 Dec 2026, the Blender sheets of video 6: m07 frames 393-426
# two thirds of the frame flat grey faces, the lens inside a column or a wall; m10 frames 397-434 a red column over a
# third of the frame in front). `lens_in_body` and `foreground` count bodies and creatures, not the world. The world
# is the library's solid boxes (zones/<zone>.solid.json, what stops the sight: walls, columns, leaves, doors; glass,
# bars and fences let it through), the same the engine's checks read. Told, not changed.
WALL_SHARE = 1 / 3                 # of the frame: a wall or a column nearer the lens than WALL_NEAR of the way to the hero
WALL_NEAR = 0.5                    # of the way from the lens to the hero's head
WALL_RAYS = (16, 9)                # rays through the frame
STOPS_SIGHT = 2
WORLD = {'lib': None, 'lo': None, 'hi': None, 'sight': None}


# The things of the place at the lens (the coordinator, 4 Dec 2026: video 3 s04 frames 518-589 in Blender, a crate of the
# broken bridge over more than half the frame, the check clean): `front` counts a thing that is not a creature only when
# it is flat and within THING_AT_LENS, and the lens stood inside the bridge's box (20 x 12.5 x 7.5 studs) by design. A
# thing of the place is now looked at as the world is: the rays of the frame against its triangles, its sides (not its
# tops) nearer than WALL_NEAR of the way to the hero. Told, not changed.
PROPTRIS = {}
PROP_MIN = 1.0                     # studs: a thing smaller than this (a raindrop, a coin) does not hide the frame
SEE_THROUGH = 0.5                  # a face whose picture is clear (alpha < 0.5) over this share is looked through:
                                   # the bars of a birdcage, a grate, glass (video 4 s17: the cage's faces, 94% of the frame)
ALPHA = {}


def _alpha(png):
    """the alpha of a picture, rows top down (as the uvs count them), or None"""
    if png not in ALPHA:
        try:
            from PIL import Image
            import numpy as np
            with Image.open(png) as im:
                ALPHA[png] = np.asarray(im.convert('RGBA'))[:, :, 3].astype(float) / 255
        except Exception:  # noqa: BLE001
            ALPHA[png] = None
    return ALPHA[png]


def _clear_faces(png, uvs, I):
    """per triangle: whether its uv box is mostly clear pixels"""
    import numpy as np
    A = _alpha(png) if png else None
    if A is None or not len(uvs):
        return np.zeros(len(I), bool)
    h, w = A.shape
    D = (A < 0.5).astype(np.int64)
    S = np.zeros((h + 1, w + 1), np.int64)
    S[1:, 1:] = D.cumsum(0).cumsum(1)
    T = np.asarray(uvs, float).reshape(-1, 2)[I]
    x0 = np.clip(np.floor(T[:, :, 0].min(1) * w + 1e-6).astype(int), 0, w - 1)
    x1 = np.clip(np.ceil(T[:, :, 0].max(1) * w - 1e-6).astype(int), x0 + 1, w)
    y0 = np.clip(np.floor(T[:, :, 1].min(1) * h + 1e-6).astype(int), 0, h - 1)
    y1 = np.clip(np.ceil(T[:, :, 1].max(1) * h - 1e-6).astype(int), y0 + 1, h)
    clear = S[y1, x1] - S[y0, x1] - S[y1, x0] + S[y0, x0]
    return clear > SEE_THROUGH * (x1 - x0) * (y1 - y0)


def prop_tris(asset, clear=False):
    """(triangles n x 3 x 3, normals n x 3) of a prop of the library in its own frame, studs at scale 1; None unknown.
    clear: only the see-through faces (bars, a grid), left out otherwise"""
    import numpy as np
    name = str(asset or '')
    name = name[3:] if name.startswith('wh:') else name
    if not name or not HEADS.get(''):
        return None
    if (name, clear) in PROPTRIS:
        return PROPTRIS[(name, clear)]
    lib, out = HEADS[''], None
    try:
        with open(os.path.join(lib, 'props', f'{name}.json'), encoding='utf-8') as fh:
            parts = json.load(fh).get('parts') or []
        tris = []
        for p in parts:
            m = p.get('mesh') or {}
            mf = os.path.join(lib, 'meshes', str(m.get('id', '')).replace('/', '_') + '.json') if m.get('id') else None
            if not mf or not os.path.exists(mf):
                continue
            with open(mf, encoding='utf-8') as fh:
                d = json.load(fh)
            V = np.asarray(d.get('positions') or [], float).reshape(-1, 3)
            I = np.asarray(d.get('indices') or range(len(V)), np.int64).reshape(-1, 3)
            if not len(V) or not len(I):
                continue
            V = V * np.asarray(m.get('scale') or [1, 1, 1], float) + np.asarray(m.get('offset') or [0, 0, 0], float)
            cf = p.get('cf') or [0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 1]
            V = np.asarray(cf[:3], float) + V @ np.asarray(_rot(cf), float).T
            tex = p.get('textureId')
            png = os.path.join(lib, 'images', re.sub(r'[^\w.\-]', '_', tex) + '.png') if tex else None
            see = _clear_faces(png, d.get('uvs') or [], I)
            I = I[see if clear else ~see]
            tris.append(V[I])
        if tris:
            T = np.concatenate(tris)
            n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
            ln = np.linalg.norm(n, axis=1, keepdims=True)
            keep = ln[:, 0] > 1e-12
            out = (T[keep], n[keep] / ln[keep])
    except (OSError, ValueError, TypeError, KeyError):
        out = None
    PROPTRIS[(name, clear)] = out
    return out


def _rays_hit_tris(c, D, T, lim):
    """the distance along each ray (from c, unit directions D) to the first triangle of T within lim; inf none"""
    import numpy as np
    e1, e2 = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]
    p = np.cross(D[:, None, :], e2[None, :, :])
    det = np.einsum('tk,rtk->rt', e1, p)
    ok = np.abs(det) > 1e-12
    inv = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
    s = c[None, :] - T[:, 0]
    u = np.einsum('tk,rtk->rt', s, p) * inv
    q = np.cross(s, e1)
    v = np.einsum('rk,tk->rt', D, q) * inv
    d = np.einsum('tk,tk->t', e2, q)[None, :] * inv
    hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (d > 0) & (d < lim)
    return np.where(hit, d, np.inf)


def props_front(s, c, D, lim):
    """per ray of D: the distance to the first side (not a top) of a thing of the place nearer than lim, and the
    names of the things hit"""
    import numpy as np
    best = np.full(len(D), np.inf)
    side = np.zeros(len(D), bool)
    names = set()
    for pid, name, cf, lo, hi in things(s, every=True):
        if is_mob(name) or max(hi[j] - lo[j] for j in range(3)) < PROP_MIN or _gap_in(c, cf, None, lo, hi) >= lim:
            continue
        p = next(p for p in s['props'] if p.get('id') == pid)
        tr = prop_tris(p.get('asset'))
        # (a thing all of whose faces are see-through, a glass box, has no triangle left: video 4 s44, 4 Dec 2026)
        if tr is None or not len(tr[0]):
            continue
        k = float(p.get('scale') or 1)
        R = np.asarray(_rot(cf), float)
        T = np.asarray(cf[:3], float) + (tr[0] * k) @ R.T
        N = tr[1] @ R.T
        H = _rays_hit_tris(np.asarray(c, float), D, T, lim)
        first = H.argmin(axis=1)
        d = H[np.arange(len(D)), first]
        nearer = d < best
        if nearer.any():
            best = np.where(nearer, d, best)
            side = np.where(nearer, np.abs(N[first, 1]) < 0.7, side)
            if (nearer & (np.abs(N[first, 1]) < 0.7)).any():
                names.add(name)
    return best, side, names


def world_of(lib):
    """the boxes of the world (lo, hi: arrays of corners in studs; WORLD['sight']: which stop the sight, the others
    are glass, bars, fences), read once a library"""
    if WORLD['lib'] == lib:
        return WORLD['lo'], WORLD['hi']
    import numpy as np
    lo, hi, sight = [], [], []
    try:
        with open(os.path.join(lib, 'zones', 'index.json'), encoding='utf-8') as fh:
            chunks = [z['chunk'] for z in json.load(fh)]
        for ch in chunks:
            with open(os.path.join(lib, 'zones', f'{ch}.solid.json'), encoding='utf-8') as fh:
                z = json.load(fh)
            o, k = z['origin'], z['block']
            for b in z['boxes']:
                lo.append((o[0] + b[0] * k, o[1] + b[1] * k, o[2] + b[2] * k))
                hi.append((o[0] + b[3] * k, o[1] + b[4] * k, o[2] + b[5] * k))
                sight.append(bool(b[6] & STOPS_SIGHT))
    except (OSError, ValueError, KeyError, TypeError):
        lo, hi, sight = [], [], []
    WORLD.update(lib=lib, lo=np.array(lo, dtype=float).reshape(-1, 3), hi=np.array(hi, dtype=float).reshape(-1, 3),
                 sight=np.array(sight, dtype=bool))
    return WORLD['lo'], WORLD['hi']


def wall(s, who=None):
    """(share, inside) of a frame: the share of the frame whose sight stops on a side of a block (a wall, a column)
    nearer the lens than WALL_NEAR of the way to the hero's head, or on glass, bars, a fence nearer than THING_AT_LENS;
    and whether the lens is inside a block. The tops of blocks (the ground before the hero) do not count. (0, False)
    without a library world"""
    lo, hi, sightful = WORLD['lo'], WORLD['hi'], WORLD['sight']
    if lo is None:
        return 0.0, False
    # (the dummy CAM of a shot with no people, `on=CAM`, stands at the origin: half the way to it took any background
    # within ~50 studs for a wall, video 5, 4 Dec 2026; without a hero only a block right at the lens counts)
    me = hero(dict(s, actors=[a for a in s['actors'] if a.get('id') != 'CAM']))
    import numpy as np
    cam = s['camera']
    c = np.array(cam['cf'][:3], dtype=float)
    if me is None:
        lim = THING_AT_LENS
    else:
        k = float(me.get('scale') or 1)
        lim = WALL_NEAR * max(0.0, _dist(cam['cf'][:3], me['parts']['Head'][:3]) - HEAD_HALF * k)
    inside = bool(len(lo)) and bool(np.any(np.all((lo + 0.05 < c) & (c < hi - 0.05), axis=1)))
    # the boxes within reach of the rays
    gap = np.linalg.norm(np.maximum(np.maximum(lo - c, c - hi), 0), axis=1) if len(lo) else np.zeros(0)
    reach = np.where(sightful, lim, min(lim, THING_AT_LENS))
    near = gap < reach
    L, H, Rch = lo[near], hi[near], reach[near]
    R = _rot(cam['cf'])
    right = np.array([R[0][0], R[1][0], R[2][0]]); up = np.array([R[0][1], R[1][1], R[2][1]]); back = np.array([R[0][2], R[1][2], R[2][2]])
    t = math.tan(math.radians(float(cam.get('fovY', 50))) / 2)
    nx, ny = WALL_RAYS
    xs, ys = (np.arange(nx) + 0.5) / nx * 2 - 1, (np.arange(ny) + 0.5) / ny * 2 - 1
    X, Y = np.meshgrid(xs, ys)
    D = -back[None, :] + (X.reshape(-1, 1) * t * ASPECT) * right[None, :] + (Y.reshape(-1, 1) * t) * up[None, :]
    D /= np.linalg.norm(D, axis=1, keepdims=True)
    with np.errstate(divide='ignore', invalid='ignore'):
        inv = np.where(np.abs(D) > 1e-12, 1.0 / D, 1e12)
    rows = np.arange(len(D))
    if len(L):
        t1 = (L[None, :, :] - c) * inv[:, None, :]
        t2 = (H[None, :, :] - c) * inv[:, None, :]
        tn, tf = np.minimum(t1, t2), np.maximum(t1, t2)
        t_in, t_out, axis = tn.max(axis=2), tf.min(axis=2), tn.argmax(axis=2)
        hit = (t_out >= np.maximum(t_in, 0)) & (t_in < Rch[None, :])
        dist = np.where(hit, np.maximum(t_in, 0), np.inf)
        first = dist.argmin(axis=1)
        d0, a0 = dist[rows, first], axis[rows, first]
        # (the side of a block: entered across x or z; a ray that starts inside a block is stopped at once)
        stopped = np.isfinite(d0) & ((a0 != 1) | (d0 <= 0))
    else:
        d0, stopped = np.full(len(D), np.inf), np.zeros(len(D), bool)
    # the things of the place (a crate, a barrel, a bridge's posts): their sides nearer than lim, before the world's
    pd, pside, pnames = props_front(s, c, D, lim)
    by_prop = pd < d0
    stopped = np.where(by_prop, pside, stopped)
    if who is not None and (by_prop & pside).any():
        who.update(pnames)
    return float(stopped.mean()), inside


HIDDEN_RAYS = 1 / 3                # of the hero's head hidden (the coordinator, 4 Dec 2026)
HIDDEN_FRAMES = 15                 # 0.5 s at 30: a post that passes over the lens in a pan is shorter
HIDDEN_SLACK = 1.0                 # studs before the head: a hat, a thing held at the face do not hide it
HIDDEN_GRID = 5                    # rays a side, over the square of the head as the lens sees it
BARS = 0.5                         # a see-through face (bars, a grid) hides this much of what is behind it


def head_hidden(s):
    """(the share of the hero's head hidden from the lens by a block of the world that stops the sight or by a thing of
    the place, a see-through face (bars) counted BARS; the names of the things) when the hero's head is in the frame,
    else None. Video 4 s14 plan 3, 4 Dec 2026: the trap box came down over Dad, and its wall, 2.4 studs from the lens,
    filled the frame with sand for 3.6 s (`wall` counts only a wall nearer than half the way to the hero); s18: the
    birdcage's gold frame and bars over the faces in four shots (its bars were left out as see-through)"""
    import numpy as np
    me = hero(dict(s, actors=[a for a in s['actors'] if a.get('id') != 'CAM']))
    if me is None:
        return None
    cam, h = s['camera'], me['parts']['Head']
    k = float(me.get('scale') or 1)
    b = _box(cam, h, (HEAD_HALF * k,) * 3)
    if b is None or b[1] <= -1 or b[0] >= 1 or b[3] <= -1 or b[2] >= 1:
        return None
    c = np.asarray(cam['cf'][:3], float)
    hc = np.asarray(h[:3], float)
    fwd = (hc - c) / max(np.linalg.norm(hc - c), 1e-9)
    side = np.cross(fwd, [0.0, 1.0, 0.0])
    side = side / np.linalg.norm(side) if np.linalg.norm(side) > 1e-6 else np.array([1.0, 0, 0])
    up = np.cross(side, fwd)
    g = (np.arange(HIDDEN_GRID) + 0.5) / HIDDEN_GRID * 2 - 1
    r = 0.9 * HEAD_HALF * k
    pts = np.array([hc + u * r * side + v * r * up for v in g for u in g])
    V = pts - c
    L = np.linalg.norm(V, axis=1)
    D = V / L[:, None]
    lim = L - HIDDEN_SLACK
    if (lim <= 0).all():
        return None
    stop = np.zeros(len(D))
    lo, hi, sight = WORLD['lo'], WORLD['hi'], WORLD['sight']
    if lo is not None and len(lo):
        gap = np.linalg.norm(np.maximum(np.maximum(lo - c, c - hi), 0), axis=1)
        near = sight & (gap < lim.max())
        Lo, Hi = lo[near], hi[near]
        if len(Lo):
            with np.errstate(divide='ignore', invalid='ignore'):
                inv = np.where(np.abs(D) > 1e-12, 1.0 / D, 1e12)
            t1 = (Lo[None] - c) * inv[:, None, :]
            t2 = (Hi[None] - c) * inv[:, None, :]
            tn, tf = np.minimum(t1, t2).max(axis=2), np.maximum(t1, t2).min(axis=2)
            stop = np.maximum(stop, ((tf >= np.maximum(tn, 0)) & (np.maximum(tn, 0) < lim[:, None])).any(axis=1))
    names = set()
    for pid, name, cf, plo, phi in things(s, every=True):
        if is_mob(name) or max(phi[j] - plo[j] for j in range(3)) < PROP_MIN or _gap_in(c, cf, None, plo, phi) >= lim.max():
            continue
        p = next(p for p in s['props'] if p.get('id') == pid)
        for clear, weight in ((False, 1.0), (True, BARS)):
            tr = prop_tris(p.get('asset'), clear)
            if tr is None or not len(tr[0]):
                continue
            T = np.asarray(cf[:3], float) + (tr[0] * float(p.get('scale') or 1)) @ np.asarray(_rot(cf), float).T
            hit = _rays_hit_tris(c, D, T, float(lim.max())).min(axis=1) < lim
            if hit.any():
                names.add(name)
                stop = np.maximum(stop, hit * weight)
    return float(stop.mean()), names


PLAN = {'accept': {}, 'starts': [], 'steps': [], 'cams': []}


def use_plan(path):
    """the gaps the plan accepts (its `accept`, as render-blocky reads it: `hidden DAD@3`, `down BJJ`, `hidden DAD@step
    2.4`, with a `why`): such a run is printed as accepted, not as a defect (the coordinator, 4 Dec 2026: Dad under the
    fallen box in video 4 s14 is the joke)"""
    PLAN.update(accept={}, starts=[], steps=[], cams=[])
    try:
        with open(path, encoding='utf-8') as fh:
            p = json.load(fh)
    except (OSError, ValueError):
        return
    PLAN['accept'] = {str(x.get('gap')): str(x.get('why') or '') for x in p.get('accept') or [] if isinstance(x, dict) and x.get('gap')}
    t, starts = 0.0, []
    for sh in p.get('shots') or []:
        starts.append(t)
        t += float(sh.get('dur') or 0)
    PLAN['cams'] = [sh.get('cam') if isinstance(sh.get('cam'), dict) else {} for sh in p.get('shots') or []]
    PLAN['starts'], PLAN['steps'] = starts, [(float(x.get('t', 0)), str(x.get('id'))) for x in p.get('_steps') or [] if isinstance(x, dict)]


def accepted(gap, shot):
    """the why of a gap the plan accepts whole, in its shot or in the step of the script of its shot; None"""
    a = PLAN['accept']
    try:
        n = int(shot)
    except (TypeError, ValueError):
        n = 0
    step = ''
    if 0 < n <= len(PLAN['starts']):
        for t, sid in PLAN['steps']:
            if t <= PLAN['starts'][n - 1] + 1e-6:
                step = sid
    for k in (gap, f'{gap}@{n}', f'{gap}@step {step}' if step else None):
        if k and k in a:
            return a[k] or 'принято планом'
    return None


def split_accepted(rows, rule):
    """(the runs that are defects, the runs the plan accepts with their why)"""
    bad, ok = [], []
    for r in rows:
        why = accepted(f"{rule} {r['who']}", r['shot'])
        (ok if why is not None else bad).append(dict(r, why=why) if why is not None else r)
    return bad, ok


ABSENT_SHARE = 0.001               # of the frame: the head out of it or a dot (video 4: the heads of the first shots of
                                   # the place, s14 s15 s18 s23, are 0.14-0.29% of the frame and are there; gone is 0)
ABSENT_S = 1.0                     # seconds in a row
ABSENT_RIGS = {'wide'}             # the shots of the place: the hero may be small or away


def hero_absent(S):
    """runs where the hero the plan sets the lens on (`cam.on`, not the dummy CAM, not a wide shot) is not in the frame:
    hidden, its head out of the frame, or under ABSENT_SHARE of it, for ABSENT_S and more (video 4 s22: JJ went off to
    the left and an empty wall stayed 1.6 s; s19, s23; the coordinator, 4 Dec 2026): [{shot, who, frame, seconds}].
    Needs use_plan"""
    runs, cur = [], None
    fps = S[0].get('fps', 30) if S else 30
    for i, s in enumerate(S):
        try:
            cam = PLAN['cams'][int(s.get('shot')) - 1]
        except (TypeError, ValueError, IndexError):
            cam = {}
        on = cam.get('on')
        if not isinstance(on, str) or on == 'CAM' or cam.get('rig') in ABSENT_RIGS:
            cur = None
            continue
        a = next((x for x in s['actors'] if x.get('id') == on), None)
        h = (a or {}).get('parts', {}).get('Head') if a and a.get('visible') else None
        b = _box(s['camera'], h, (HEAD_HALF * float(a.get('scale') or 1),) * 3) if h else None
        if b is None:
            share = 0.0
        else:
            w = max(0.0, min(b[1], 1) - max(b[0], -1))
            ht = max(0.0, min(b[3], 1) - max(b[2], -1))
            share = w * ht / 4
        bad = share < ABSENT_SHARE
        if bad and cur and cur['shot'] == s.get('shot') and cur['end'] == i - 1:
            cur['end'] = i
        elif bad:
            cur = {'shot': s.get('shot'), 'who': on, 'start': i, 'end': i}
            runs.append(cur)
        else:
            cur = None
    return [{'shot': r['shot'], 'who': r['who'], 'frame': r['start'] + 1, 'seconds': round((r['end'] - r['start'] + 1) / fps, 2)}
            for r in runs if (r['end'] - r['start'] + 1) / fps >= ABSENT_S]


def hero_hidden(S):
    """runs where the hero's head in the frame is hidden behind a block or a thing (HIDDEN_RAYS of its rays stopped)
    for HIDDEN_FRAMES and more: [{shot, who, frame, frames, seconds, things}]"""
    runs, cur = [], None
    fps = S[0].get('fps', 30) if S else 30
    for i, s in enumerate(S):
        r = head_hidden(s)
        bad = r is not None and r[0] >= HIDDEN_RAYS
        who = hero(dict(s, actors=[a for a in s['actors'] if a.get('id') != 'CAM']))
        if bad and cur and cur['shot'] == s.get('shot') and cur['end'] == i - 1:
            cur['end'] = i
            cur['things'] |= r[1]
        elif bad:
            cur = {'shot': s.get('shot'), 'who': who['id'], 'start': i, 'end': i, 'things': set(r[1])}
            runs.append(cur)
    return [{'shot': r['shot'], 'who': r['who'], 'frame': r['start'] + 1, 'frames': r['end'] - r['start'] + 1,
             'seconds': round((r['end'] - r['start'] + 1) / fps, 2), 'things': sorted(r['things'])}
            for r in runs if r['end'] - r['start'] + 1 >= HIDDEN_FRAMES]


def world_front(S):
    """runs of frames where the lens is inside a block of the world (NEAR_FRAMES and more) or a side of a block nearer
    than WALL_NEAR of the way to the hero covers WALL_SHARE of the frame (FRONT_FRAMES and more):
    [{shot, frame, frames, seconds, share, inside}]"""
    runs, cur = [], None
    fps = S[0].get('fps', 30) if S else 30
    for i, s in enumerate(S):
        who = set()
        sh, inside = wall(s, who)
        bad = inside or sh >= WALL_SHARE
        if bad and cur and cur['shot'] == s.get('shot') and cur['end'] == i - 1:
            cur['end'] = i
            cur['share'] = max(cur['share'], sh)
            cur['inside'] = cur['inside'] or inside
            cur['who'] |= who
        elif bad:
            cur = {'shot': s.get('shot'), 'start': i, 'end': i, 'share': sh, 'inside': inside, 'who': who}
            runs.append(cur)
    return [{'shot': r['shot'], 'frame': r['start'] + 1, 'frames': r['end'] - r['start'] + 1,
             'seconds': round((r['end'] - r['start'] + 1) / fps, 2), 'share': round(r['share'], 2), 'inside': r['inside'],
             'things': sorted(r['who'])}
            for r in runs if r['end'] - r['start'] + 1 >= (NEAR_FRAMES if r['inside'] else FRONT_FRAMES)]


# The clouds of the effects at the lens (the beach animator, 4 Dec 2026, video 3 s12 frames 245-251: the poof of JJ's
# sneeze 1.9 studs from a face lens filled the whole frame white for 0.2 s; neither --check nor this saw it). The
# engine's effect pieces (fx instances: boxes and their decals) are laid on a grid of the frame, each by how seen it is;
# a cell under them is hidden where they make it half seen or more. Told, not changed.
FX_SHARE = 0.5                     # of the frame hidden by the effects
FX_FRAMES = 3                      # 0.1 s at 30: a flash shorter than this is a spark
FX_GRID = (32, 18)


def fx_cover(s):
    """(share of the frame hidden by the effects' pieces, the kinds that hide it)"""
    import numpy as np
    cam = s['camera']
    nx, ny = FX_GRID
    xs, ys = (np.arange(nx) + 0.5) / nx * 2 - 1, (np.arange(ny) + 0.5) / ny * 2 - 1
    clear = np.ones((ny, nx))
    kinds = set()
    for e in s.get('fx') or []:
        for inst in e.get('instances') or []:
            if not inst.get('cf') or not inst.get('size'):
                continue
            decs = inst.get('decals') or []
            # (a flash over the frame is meant: the lightning, the sister's red spell in video 4 s16, 4 frames; the
            # beach animator, 4 Dec 2026)
            if any('particle/flash' in str(d.get('image', '')) for d in decs):
                continue
            seen = max([1 - float(d.get('transparency') or 0) for d in decs] or [1 - float(inst.get('transparency') or 0)])
            if seen <= 0.05:
                continue
            half = [v / 2 for v in inst['size']]
            b = _box_clip(cam, inst['cf'], [-v for v in half], half)
            if b is None or b[1] <= -1 or b[0] >= 1 or b[3] <= -1 or b[2] >= 1:
                continue
            cx = (xs >= b[0]) & (xs <= b[1])
            cy = (ys >= b[2]) & (ys <= b[3])
            if not cx.any() or not cy.any():
                continue
            clear[np.ix_(cy, cx)] *= 1 - min(1.0, seen)
            kinds.add(str(e.get('kind', '?')))
    hid = clear <= 0.5
    return float(hid.mean()), (kinds if hid.any() else set())


def fx_front(S):
    """runs of frames where the effects hide FX_SHARE of the frame and more (FX_FRAMES and more):
    [{shot, frame, frames, seconds, share, kinds}]"""
    runs, cur = [], None
    fps = S[0].get('fps', 30) if S else 30
    for i, s in enumerate(S):
        sh, kinds = fx_cover(s)
        bad = sh >= FX_SHARE
        if bad and cur and cur['shot'] == s.get('shot') and cur['end'] == i - 1:
            cur['end'] = i
            cur['share'] = max(cur['share'], sh)
            cur['kinds'] |= kinds
        elif bad:
            cur = {'shot': s.get('shot'), 'start': i, 'end': i, 'share': sh, 'kinds': set(kinds)}
            runs.append(cur)
    return [{'shot': r['shot'], 'frame': r['start'] + 1, 'frames': r['end'] - r['start'] + 1,
             'seconds': round((r['end'] - r['start'] + 1) / fps, 2), 'share': round(r['share'], 2), 'kinds': sorted(r['kinds'])}
            for r in runs if r['end'] - r['start'] + 1 >= FX_FRAMES]


HEAD_DOWN = -30.0                  # degrees: the hero's look this far down shows the crown to the lens, not the face
HEAD_DOWN_S = 1.0                  # seconds in a row in one shot


LOOKS_AT = 25.0                    # degrees between the look and another's head: the hero looks at that one


def _looks_at_someone(s, me):
    """whether the look of `me` goes within LOOKS_AT of another visible head (not the dummy CAM)"""
    h = me['parts']['Head']
    look = (-h[5], -h[8], -h[11])
    for a in s['actors']:
        if a is me or not a.get('visible') or a.get('id') == 'CAM' or 'Head' not in (a.get('parts') or {}):
            continue
        v = [a['parts']['Head'][j] - h[j] for j in range(3)]
        n = math.sqrt(sum(x * x for x in v))
        if n > 1e-6 and sum(look[j] * v[j] for j in range(3)) / n >= math.cos(math.radians(LOOKS_AT)):
            return True
    return False


def head_down(S):
    """runs where the hero of the shot looks down HEAD_DOWN and more for HEAD_DOWN_S and more, its head in the frame
    (video 4 s09: the speakers talked to a dummy CAM under the floor and looked 45 degrees down; video 5 s29: JJ to the
    golem in a pit; 4 Dec 2026): [{shot, who, frame, seconds, deg}]"""
    runs, cur = [], None
    fps = S[0].get('fps', 30) if S else 30
    for i, s in enumerate(S):
        me = hero(s)
        h = (me or {}).get('parts', {}).get('Head') if me else None
        deg = math.degrees(math.asin(max(-1.0, min(1.0, -h[8])))) if h else 0.0
        b = _box(s['camera'], h, (HEAD_HALF * float(me.get('scale') or 1),) * 3) if h else None
        bad = deg <= HEAD_DOWN and b is not None and b[1] > -1 and b[0] < 1 and b[3] > -1 and b[2] < 1
        # (a body lying down looks down with its whole torso, video 5's golems at -90; a hero looking down at a head
        # within LOOKS_AT, the wolf pup of video 3 s39 at 24 degrees, is talking to it: only a look at nobody counts)
        t = me['parts'].get('Torso') if bad else None
        if bad and t is not None and t[7] < 0.7:
            bad = False
        if bad and _looks_at_someone(s, me):
            bad = False
        if bad and cur and cur['shot'] == s.get('shot') and cur['who'] == me['id'] and cur['end'] == i - 1:
            cur['end'], cur['deg'] = i, min(cur['deg'], deg)
        elif bad:
            cur = {'shot': s.get('shot'), 'who': me['id'], 'start': i, 'end': i, 'deg': deg}
            runs.append(cur)
    return [{'shot': r['shot'], 'who': r['who'], 'frame': r['start'] + 1, 'seconds': round((r['end'] - r['start'] + 1) / fps, 2),
             'deg': round(r['deg'])} for r in runs if (r['end'] - r['start'] + 1) / fps >= HEAD_DOWN_S]


def others_cut(S):
    """the heads of the actors who are not the hero, big on the screen and cut by the top edge (video 3 s44 plan 7:
    Dad beside the baby lost his crown; `fix` turns the lens for the hero only): [{shot, who, frames, seconds}] with
    more than BRIEF frames a shot"""
    cnt = {}
    fps = S[0].get('fps', 30) if S else 30
    for s in S:
        me = hero(s)
        for a in s['actors']:
            if a is me or not a.get('visible') or 'Head' not in (a.get('parts') or {}) or a.get('id') == 'CAM':
                continue
            k = float(a.get('scale') or 1)
            b = _box(s['camera'], a['parts']['Head'], (HEAD_HALF * k,) * 3)
            if b is None or b[1] <= -1 or b[0] >= 1 or b[2] >= 1:
                continue
            span = HEADS.get(a.get('character'))
            worn = _box(s['camera'], a['parts']['Head'], None, *[[v * SKIN_PX * k for v in side] for side in span]) if span else None
            top = max(b[3], worn[3]) if worn else b[3]
            if b[3] - b[2] >= 2 / 12 and top > 1:
                key = (s.get('shot'), a['id'])
                cnt[key] = cnt.get(key, 0) + 1
    return [{'shot': k[0], 'who': k[1], 'frames': n, 'seconds': round(n / fps, 2)} for k, n in cnt.items() if n > BRIEF]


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
    fg = foreground(S)
    oc = others_cut(S)
    wf = world_front(S)
    ff = fx_front(S)
    hd, hd_ok = split_accepted(head_down(S), 'down')
    hh, hh_ok = split_accepted(hero_hidden(S), 'hidden')
    ha, ha_ok = split_accepted(hero_absent(S), 'absent')
    pct = lambda a, b: f'{100 * a / max(b, 1):.0f}%'
    # each kind of defect on its own line, 'БРАК <scene> ...': a filter on the totals line no longer hides one (video 4,
    # 4 Dec 2026: the defects were printed after the totals on one line, a `grep -v` of that line passed the film as clean)
    print(f'{name}: крупных кадров {n0}; срезано {c0} ({pct(c0, n0)}) -> {c1} ({pct(c1, n1)}); '
          f'без запаса 5% {s0} ({pct(s0, n0)}) -> {s1} ({pct(s1, n1)}); пролёт над объективом {p0}; планы подняты: '
          + (', '.join(f'{k}: {v}°' for k, v in turned.items()) or 'нет'))
    bad = [(kind, text) for kind, text in (
        ('ОБЪЕКТИВ В ТЕЛЕ', ', '.join(f"план {r['shot']} кадр {r['frame']} {r['seconds']} с ({r['who']})" for r in lb)),
        ('ПЕРЕДНИЙ ПЛАН', ', '.join(f"план {r['shot']} кадр {r['frame']} {r['seconds']} с ({r['who']} {round(100 * r['share'])}% кадра)" for r in fg)),
        ('СРЕЗАНА ГОЛОВА НЕ ГЕРОЯ', ', '.join(f"план {r['shot']} {r['who']} {r['seconds']} с" for r in oc)),
        ('ГЕРОЯ НЕТ В КАДРЕ', ', '.join(f"план {r['shot']} кадр {r['frame']} {r['seconds']} с ({r['who']})" for r in ha)),
        ('ГЕРОЙ ЗАКРЫТ', ', '.join(f"план {r['shot']} кадр {r['frame']} {r['seconds']} с ({r['who']}" + (f" за {'/'.join(r['things'])}" if r['things'] else ' за блоком') + ')' for r in hh)),
        ('ГЕРОЙ СМОТРИТ ВНИЗ', ', '.join(f"план {r['shot']} кадр {r['frame']} {r['seconds']} с ({r['who']} {r['deg']}°)" for r in hd)),
        ('ЭФФЕКТ У ОБЪЕКТИВА', ', '.join(f"план {r['shot']} кадр {r['frame']} {r['seconds']} с ({'/'.join(r['kinds'])} {round(100 * r['share'])}% кадра)" for r in ff)),
        ('БЛОК МИРА У ОБЪЕКТИВА', ', '.join(f"план {r['shot']} кадр {r['frame']} {r['seconds']} с (" + ('объектив в блоке' if r['inside'] else f"{round(100 * r['share'])}% кадра") + (f", предмет {'/'.join(r['things'])}" if r.get('things') else '') + ')' for r in wf)),
    ) if text]
    for kind, text in bad:
        print(f'  БРАК {name} {kind}: {text}')
    for kind, rule, rows in (('ГЕРОЯ НЕТ В КАДРЕ', 'absent', ha_ok), ('ГЕРОЙ ЗАКРЫТ', 'hidden', hh_ok), ('ГЕРОЙ СМОТРИТ ВНИЗ', 'down', hd_ok)):
        for r in rows:
            print(f"  принят {name} {kind}: план {r['shot']} {r['seconds']} с ({rule} {r['who']}): {r['why']}")
    return n0, c0, s0, c1, s1, p0, len(bad)


def main(a):
    if '--film' not in a:
        return 3 if report(os.path.basename(a[0].rstrip('/\\')), read_states(a[0]))[6] else 0
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    film = os.path.abspath(a[a.index('--film') + 1])
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from blender_film import scenes_of, pick
    names = pick(scenes_of(film), a[a.index('--scenes') + 1] if '--scenes' in a else None)
    work = os.environ.get('HEADROOM_WORK', 'E:/maizen-tmp/headroom')
    # (the states of a scene are removed after its count, after an error too: 926 folders, 5.8 GB, were left here and
    # the disk E: came to 0 bytes in the night of 4 Dec 2026; tmpwork.py) and a check needs its room before it starts
    import tmpwork
    tmpwork.sweep(work)
    # (a check stopped for room says so on the verdict's line, as a defect: a filter on «БРАК» saw nothing at all,
    # video 5, 4 Dec 2026)
    if tmpwork.free_gb(work) < tmpwork.MIN_FREE_GB:
        print(f'БРАК: проверка не начата: МАЛО МЕСТА, на диске свободно {tmpwork.free_gb(work):.1f} ГБ, '
              f'нужно не меньше {tmpwork.MIN_FREE_GB:g} ГБ', flush=True)
        return tmpwork.NO_ROOM
    tot, bad = [0] * 6, []
    for name in names:
        d = os.path.join(work, f'{os.path.basename(film)}-{name}-{os.getpid()}')
        os.makedirs(d, exist_ok=True)
        try:
            subprocess.run(['node', '--no-warnings', 'packages/backends/own/tools/render-blocky.ts',
                            os.path.join(film, 'scenes', name, 'plan.json'), os.path.join(d, 'none.mp4'),
                            '--lib', os.path.join(film, 'lib'), '--cache-plan', '--dump-states', d, '--size', '1280x720'],
                           cwd=os.path.join(root, 'sancho-engine'), check=True, stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL,
                           # (below the renders: the animators' checks ran beside a Blender render that crawled, the night
                           # of 4 Dec 2026)
                           creationflags=getattr(subprocess, 'BELOW_NORMAL_PRIORITY_CLASS', 0))
            use_lib(os.path.join(film, 'lib'))
            use_plan(os.path.join(film, 'scenes', name, 'plan.json'))
            r = report(name, read_states(d))
        except subprocess.CalledProcessError as e:
            # one scene the engine cannot read (a plan saved halfway, video 10 b19, 4 Dec 2026) no longer ends the run
            print(f'{name}:\n  БРАК {name} ОШИБКА: движок не прочёл план (код {e.returncode}); прогони сцену ещё раз')
            r = [0] * 6 + [1]
        finally:
            tmpwork.remove(d)
        tot = [x + y for x, y in zip(tot, r[:6])]
        if r[6]:
            bad.append(name)
    n, c0, s0, c1, s1, p0 = tot
    print(f'ВСЕГО: крупных кадров {n}; срезано {c0} ({100 * c0 / max(n, 1):.0f}%) -> {c1} ({100 * c1 / max(n, 1):.0f}%); '
          f'без запаса {s0} ({100 * s0 / max(n, 1):.0f}%) -> {s1} ({100 * s1 / max(n, 1):.0f}%); '
          f'пролёт над объективом (не правится) {p0}')
    # the verdict last, and the exit code 3 when a scene has a defect (a run in a script stops on it)
    print(f'БРАК: {len(bad)} сцен ({", ".join(bad)})' if bad else 'БРАК: нет')
    return 3 if bad else 0


if __name__ == '__main__':
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as e:  # noqa: BLE001
        # (a fall of the check itself prints its verdict too, then the trace)
        print(f'БРАК: проверка упала: {type(e).__name__}: {e}', flush=True)
        raise
