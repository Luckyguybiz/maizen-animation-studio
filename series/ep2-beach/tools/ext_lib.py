"""The helpers of the new scenes of the beach (x01, x02 ...; the night of 25.11.2026, sub-session «Ночь: пляж, новые
сцены»). On top of ep2lib (imported as it is, not changed): places by name, a body turned to whom it looks at, the
lens of a speaker (in front of his face, a little to the side, the owner's «камера в спину» and «лица слишком близко»
kept: the head and the shoulders, never the face alone), the two-shot, a shot of lines whose length follows the lines,
the gaze of the listeners on the speaker (the owner's #99, #105-#109: «смотрят не туда»).

    from ext_lib import *
    part('x01'); POS.update(JJ=(...), ...)
    talk('JJ', "Line", to='SIS', pose='wave_hi', face='joy', others={'SIS': ('stand_smile', 'joy')})
    finish()
"""
import math
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ep2lib  # noqa: E402
from ep2lib import *  # noqa: E402,F401,F403
from ep2lib import S, actor, cam, shot, say, cue, fx, prop, accept, busy, shake, done, B, EP  # noqa: E402

# ep2lib.done()'s talk_gestures (945a694: a gesture at the line's start and every 0.9 s) is off in the new scenes: the
# coordinator, 26.11, 07:55: a gesture each second reads as a metronome (#258, #264); here the hands go on the words of
# the line (talk(): line_beats, gestures; after done(): hands_in_lines)
if hasattr(ep2lib, 'talk_gestures'):
    ep2lib.talk_gestures = lambda *a, **k: 0

ME = 'Ночь: пляж, новые сцены'
HERE_TOOLS = os.path.dirname(os.path.abspath(__file__))
os.environ['EP2_SESSION'] = ME             # done() names the session of its «Вживую» events by it (ep2lib, 25.11)
# the bandits in disguise: villagers of the game (the role is in the lib and in studio/critic-cast.json); they speak
# with the bandits' voice, which gives them away
ep2lib.CAST.update({'V1': 'villager', 'V2': 'villager'})
ep2lib.COLORS.update({'V1': '#9a7a5a', 'V2': '#9a7a5a'})
ep2lib.VOICE_OF.update({'V1': 'boss', 'V2': 'boss'})

# done() tells the studio which shot changed under the name of the session that wrote ep2lib: ours goes out as ours
_run = subprocess.run


def _run_as_me(cmd, *a, **k):
    if isinstance(cmd, list):
        cmd = [ME if c == 'Анимация параллельно с сессией' else c for c in cmd]
    return _run(cmd, *a, **k)


subprocess.run = _run_as_me

def shake(t0, dur, hz=1.0):
    """fear or excitement in a body: one sway of the weight (ep2lib.sway). ep2lib's shake() now hops the body every
    quarter second, which on the screen reads as trembling knees (the owner, 25.11, #136): our scenes do not use it"""
    return sway(round(t0, 2), round(t0 + dur + 1.5, 2))   # a little past: pace() may make the shot longer


def sway(t0, t1):
    """ep2lib.sway (tried without its little lift: the weight shifted by the turn of the body alone (the owner, 25.11, #150:
    «у всех во всём видео дрожат колени»: the lift of 0.07 every 0.9 s read as trembling knees)"""
    # (decided 25.11.2026 by the coordinator on the owner's notes: ep2lib.sway has no lift any more, and the engine's
    # rules idle, still and frozen do not ask a body that listens or looks on to move)
    # (#258, the owner 26.11: «все дёргаются в такт, зачем»: every body swayed from the same moment with the same beat;
    # now each sway has its own beat, start and side)
    k = _SWAY_K[0]
    _SWAY_K[0] += 1
    return ep2lib.sway(round(t0 + 0.13 * (k % 5), 2), t1, deg=(3.0 if k % 2 == 0 else -3.0) * (0.8 + 0.1 * (k % 3)), every=round(0.8 + 0.12 * (k % 4), 2))


_SWAY_K = [0]


POS = {}
# a scene may say which side of a talk the lens is better on (a wall or a stand on the other): a score of the eye, the
# lower the better; the lens then takes the better of its two mirror places
PREFER = None
HEAD = 4.15          # the height of a standing hero's head (studs): what a lens on him looks at
EYE = 4.7            # the height of the lens of a standing talk


KNOWN = {}
CUT = set()
CUT_TEXT = set()


def part(pid):
    """a new scene; the ids of its lines are kept from voice/lines.json by speaker and text (a line cut or added in the
    middle no longer shifts the ids, and with them the takes, of every line after it)"""
    global PREFER
    ep2lib.part(pid)
    POS.clear()
    PREFER = None
    KEEP_LENS.clear()
    KNOWN.clear()
    CUT.clear()
    CUT_TEXT.clear()
    # the lines the editor's map takes out (series/ep2-beach/cut-map.md, the owner 25.11: a third less speech, more action):
    # «- пл.N `<id>` WHO: убрать ...» under the scene's heading; the shot keeps its time for the action
    try:
        import re as _re
        sec = None
        for row in open(os.path.join(EP, 'cut-map.md'), encoding='utf-8'):
            m = _re.match(r'### (\S+)', row)
            if m:
                sec = m.group(1)
            elif sec == pid and row.startswith('- ') and 'убрать' in row:
                CUT.update(_re.findall(r'`(' + _re.escape(pid) + r'_[0-9a-z]+)`', row))
                # and by its text: a line the editor has already taken out of voice/lines.json has no id to find
                CUT_TEXT.update(t.strip() for t in _re.findall(r'«(.+?)»', row))
    except OSError:
        pass
    try:
        import json as _j
        for l in _j.load(open(ep2lib.LINES_OUT, encoding='utf-8')):
            if l['part'] == pid:
                KNOWN.setdefault((l['who'], l['text']), []).append(l['id'])
                # (27.11: the editor edits a line's text in voice/lines.json and keeps the old one in text_was. A scene that
                # still says the old text must find the same id, or the line gets a new one: his take is orphaned, a new
                # one is ordered, and done() cannot carry his edit over)
                if l.get('text_was') and l['text_was'] != l['text']:
                    KNOWN.setdefault((l['who'], l['text_was']), []).append(l['id'])
    except (OSError, ValueError):
        pass


def say(t, who, text, dur, key=None):
    if key is None:
        used = {l['id'] for l in S['lines']}
        free = [i for i in KNOWN.get((who, text), []) if i not in used]
        if free:
            key = free[0]
        else:
            nums = [int(i.rsplit('_', 1)[1]) for ids in KNOWN.values() for i in ids if i.rsplit('_', 1)[1].isdigit()]
            nums += [int(i.rsplit('_', 1)[1]) for i in used if i.rsplit('_', 1)[1].isdigit()]
            key = f"{S['id']}_{max(nums, default=0) + 1:02d}"
    if key in CUT or text.strip() in CUT_TEXT:
        return None
    return ep2lib.say(t, who, text, dur, key=key)


def prefer(fn):
    global PREFER
    PREFER = fn


def where(x):
    if isinstance(x, str):
        return POS[x]
    return x


def yaw_to(a, b):
    """the yaw that turns a body at a to face b (0 faces -z, 90 faces -x)"""
    a, b = where(a), where(b)
    return round(math.degrees(math.atan2(-(b[0] - a[0]), -(b[1] - a[1]))), 1)


def A(who, pose='stand_neutral', face='calm', look=None, at=None, act=None, yaw=None, **kw):
    """an actor at his place (POS or `at`), turned to `look` (a name or a point) unless a yaw is given"""
    p = where(at) if at is not None else POS[who]
    if yaw is None:
        yaw = yaw_to(p, look) if look is not None else 180
    return actor(p[0], p[1], yaw, pose, face, act=act, **kw)


def lens(who, look, d=7.6, side=56, h=EYE, lh=HEAD, fov=40, at=None, dy=0.0, lx=0.0):
    """the lens of a talk: in front of `who`, on the way to whom he looks at, turned `side` degrees off it (so the
    other's body is not between), `d` studs off; it looks at his head. dy lifts all (the pier, the stage)."""
    p = where(at) if at is not None else POS[who]
    t = where(look)
    # (#250, the owner 26.11: «мы смотрим в бока персонажей»: a talk's lens 50-60 degrees off the line to the listener
    # showed the speaker half in profile; 34 degrees keeps his face to us, clear_lenses turns it off a blocker)
    near = isinstance(look, str) and look in POS and math.hypot(t[0] - p[0], t[1] - p[1]) < NEAR_LISTENER
    if 40 <= abs(side) <= 60 and not near:   # (a near listener at 34 degrees is a head before the lens: talk() cheats it)
        side = math.copysign(34, side)
    base = math.atan2(t[1] - p[1], t[0] - p[0])
    eyes = []
    for sd in ((side, -side) if PREFER else (side,)):
        ang = base + math.radians(sd)
        eyes.append([p[0] + d * math.cos(ang), h + dy, p[1] + d * math.sin(ang)])
    eye = min(eyes, key=PREFER) if PREFER else eyes[0]
    return cam(who, eye, [p[0] + lx, lh + dy, p[1]], fov)


def two(on, other, d=None, lean=0.3, h=5.0, lh=3.7, fov=44, flip=False, dy=0.0):
    """both in one frame, from the side of the line between them, drawn a little towards `other` so that `on` shows
    more of his face"""
    pa, pb = where(on), where(other)
    sep = max(0.5, math.hypot(pb[0] - pa[0], pb[1] - pa[1]))
    ux, uz = (pb[0] - pa[0]) / sep, (pb[1] - pa[1]) / sep
    nx, nz = (-uz, ux) if not flip else (uz, -ux)
    d = d or max(9.0, 1.3 * sep + 5.0)
    mx, mz = (pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2
    eye = [mx + nx * d + ux * d * lean, h + dy, mz + nz * d + uz * d * lean]
    return cam(on, eye, [mx, lh + dy, mz], fov)


# a listener stands nearer the lens than the speaker whenever he is closer to him than 2·d·cos(34°) ≈ 12.6 studs (a lens
# 7.6 studs off, 34 degrees off the line to him): then his back of the head is in the frame (the x10 sheet, 26.11: at
# 7-10 studs on the stage the old limit of 6 left it)
NEAR_LISTENER = 12.5


def cheat(who, other, c, k=0.35):
    """the film's cheat of two who face each other close: `who` looks at a point between `other` and the lens `c`, his
    face turned a third of the way to us (the sheet check, 26.11: in a lens in front of one of two nose to nose the other's
    head fills the edge; from the side both were profiles)"""
    p, e = where(other), c['eye']
    return (round((1 - k) * p[0] + k * e[0], 2), round((1 - k) * p[1] + k * e[2], 2))


def wide(on, eye, look, fov=50, **kw):
    return cam(on, list(eye), list(look), fov, **kw)


def ep2lib_cut_texts():
    """the texts of the lines of this scene that ep2lib cuts by their ids (CUT_TEXT is filled from the map by part())"""
    return set()


def est(text):
    """how long a line takes before its take exists (the take, once made, sets it)"""
    return round(max(0.8, 0.068 * len(text) + 0.45), 2)


def beat(actors, c, lines=(), dur=None, gaze=True, **kw):
    """one shot with its lines: (who, text) or (who, text, second in the shot); the shot lasts as the lines need. The
    listeners of the shot look at whoever speaks first (the gaze of the shot; `gaze=False`: none, a dict: as given)."""
    plan, t = [], 0.12
    # a line the editor's map takes out does not hold the shot open: no silent tail where it was (the engine's idle and
    # pause stop a render)
    lines = [l for l in lines if l[1].strip() not in CUT_TEXT and l[1].strip() not in ep2lib_cut_texts()]
    for l in lines:
        who, text = l[0], l[1]
        off = l[2] if len(l) > 2 else t
        plan.append((off, who, text))
        t = off + est(text) + 0.12
    need = (t + 0.25) if lines else 0.0
    d = round(max(dur or 0.0, need, 1.0), 2)
    t0 = shot(d, actors, c, **kw)
    sh = S['shots'][-1]
    if isinstance(gaze, dict):
        sh['gaze'] = gaze
    elif gaze and plan and plan[0][1] in actors:
        sp = plan[0][1]
        who = [w for w in actors if w != sp]
        if who:
            sh['gaze'] = {'on': sp, 'who': who}
    for off, who, text in plan:
        say(t0 + off, who, text, est(text))
    return t0

LOW_POSES = ('cower', 'lying', 'kneel', 'fall', 'run', 'hole', 'duck', 'crouch', 'pit', 'sleep', 'freeze', 'hide', 'float', 'swim', 'tread', 'hang', 'laugh_bend')
# gestures of the hands by mood, none that covers the face (the standard's «hand»)
TALK_HANDS = {'joy': ('open_palms_explain', 'point_side_happy', 'hand_on_chest', 'hands_up_small', 'proud_hands_hips'),
              'laugh': ('point_laugh', 'hands_up_small', 'open_palms_explain', 'proud_hands_hips'),
              'anger': ('angry_shout_point', 'angry_fists', 'arms_crossed_annoyed', 'hands_on_hips'),
              'shout': ('angry_shout_point', 'angry_fists', 'hands_on_hips', 'arms_crossed_annoyed'),
              'smug': ('evil_rub_hands', 'point_side_happy', 'arms_crossed_smug', 'proud_hands_hips'),
              'worry': ('hands_up_small', 'stand_worried', 'shrug', 'open_palms_explain'),
              'fear': ('hands_up_small', 'stand_worried', 'shrug', 'open_palms_explain'),
              'surprise': ('hands_up_small', 'head_tilt_curious', 'shrug', 'open_palms_explain'),
              'sad': ('sad_slump', 'shrug', 'hand_on_chest', 'look_down'),
              'cry': ('sad_slump', 'hand_on_chest', 'look_down', 'shrug'),
              'love': ('hand_on_chest', 'hands_up_small', 'open_palms_explain', 'stand_smile'),
              'calm': ('open_palms_explain', 'point_side_happy', 'shrug', 'hands_on_hips')}
# (no thinking_chin, fist_pump, point_forward, cop_stop, scared_hands_up: on the sheets and in the standard's «hand» they
# put a hand before the face, 26.11)


def gestures(pose, face, who='', first=None):
    """an endless run of different gestures for a body in `pose` with `face`: of the hands only, in the body's family (a
    sitter points and waves sitting); a start of its own for each line, so two speakers are not in step"""
    if any(w in str(pose) for w in ('sit', 'lying', 'kneel', 'pit', 'hole')):
        pool = [g for g in ('sit_point', 'sit_wave', 'sit_raise_hand') if g != pose]
        first = None
    else:
        pool = [g for g in TALK_HANDS.get(face, TALK_HANDS['calm']) if g != pose]
        if first and (first == pose or any(w in first for w in LOW_POSES)):
            first = None
        if first:
            pool = [first] + [g for g in pool if g != first]
    for g in TALK_HANDS['calm'] + TALK_HANDS['joy']:   # three at least: two flipped back and forth (the engine's fidget)
        if len(pool) >= 3:
            break
        if g != pose and g not in pool and 'sit' not in str(pose):
            pool.append(g)
    k = (sum(map(ord, who)) % len(pool)) if who and not first else 0
    while True:
        for i in range(len(pool)):
            yield pool[(k + i) % len(pool)]


def line_beats(text, t0, t1):
    """the moments of a line to gesture on: the start of a phrase and its stressed words (capitals, «!» and «?», long
    words), 2-3 a line by its length, at least 0.7 s apart and no hold longer than 1.3 s (the standard's frozen)"""
    import re as _re
    text = text or ''
    total = max(0.6, t1 - t0)
    words, pos, cands = _re.findall(r"\S+", text), 0, []
    L = max(1, len(text))
    span = est(text) if text else total
    for i, w in enumerate(words):
        j = text.find(w, pos)
        pos = j + len(w)
        tw = t0 + 0.05 + span * j / L
        c = _re.sub(r"[^\w']", '', w)
        score = (3 if i == 0 or _re.search(r"[.!?,…]$", words[i - 1]) else 0) + (3 if c.isupper() and len(c) > 1 else 0) + \
                (2 if w.endswith(('!', '?')) else 0) + (1 if len(c) >= 6 else 0)
        if t0 + 0.1 <= tw < t1 - 0.3:
            cands.append((tw, score))
    n = max(2, math.ceil((total - 0.3) / 1.3)) if total > 1.4 else 1
    picked = []
    for tw, sc in sorted(cands, key=lambda c: -c[1]):
        if len(picked) >= n:
            break
        if all(abs(tw - q) >= 0.7 for q in picked):
            picked.append(tw)
    if not picked:
        picked = [t0 + 0.3]
    # no hold over 1.3 s from the line's start to its end: a beat in the middle of a long hold
    while True:
        marks = sorted([t0] + picked + [t1])
        g, a = max((y - x, x) for x, y in zip(marks, marks[1:]))
        if g <= 1.3:
            break
        picked.append(a + g / 2)
    return [round(x, 2) for x in sorted(picked)]


def talk(who, text, to, pose="open_palms_explain", face="joy", others=None, act=None, d=7.6, side=56, fov=40,
         more=(), props=None, fx_=None, dur=None, alt=None, dy=0.0, **kw):
    """a speaker in his lens, turned to `to`; `others`: {name: (pose, face)} or {name: dict(actor)} who are there
    (turned to the speaker); `alt` a second pose for the speaker's gesture in turns (no idle body); `dy` lifts the
    speaker, the others given as (pose, face) and the lens (the stage, the pier)"""
    acts = {}
    lines = [(who, text)] + list(more)
    need = max(dur or 0, sum(est(l[1]) + 0.15 for l in lines) + 0.4)
    # one change of gesture in a line, not two poses in turn (the owner, 25.11: «просто дёргается»; the engine's rule fidget)
    # (the finals standard on the sheets, 26.11: one change at 55% of the line left the speaker still 1.1-2.6 s at the
    # start of his own beat, «frozen» of the hero of the shot): he talks with his hands, a new gesture about once a second
    # through his line, three different ones in turn (not two flipping: the owner's «просто дёргается»)
    starts, t_ = [], 0.12            # when each line begins in the shot, as beat() lays them
    for l in lines:
        starts.append(t_)
        t_ += est(l[1]) + 0.12

    def hands(p0, a0, f0, t0, t1, text=''):
        """a body that talks with its hands in its own line: a gesture at the start of a phrase and on the stressed words
        (2-3 a line by its length), different gestures, the pose held between (the coordinator, 26.11: a gesture each
        second read as a metronome, the owner's #258, #264)"""
        return [{'t': tb, 'pose': g} for tb, g in zip(line_beats(text, t0, t1), gestures(p0, f0, who=text, first=a0))]

    if act is None:
        mine = [i for i, l in enumerate(lines) if l[0] == who]
        a_act = [{'t': 0.0, 'pose': pose}]
        for i in mine:
            a_act += hands(pose, alt, face, starts[i], starts[i] + est(lines[i][1]) + (0.4 if i == len(lines) - 1 else 0.12), lines[i][1])
    else:
        a_act = act
    up = {'dy': dy} if dy else {}
    # (the sheet checks, 26.11: a listener close to the speaker (under 6 studs) came into his lens as a big back of the
    # head at its corner, «чужая голова у объектива»; at any angle in front of the speaker the near listener is nearer
    # the lens than he is): the lens goes round to the side of the two (72 degrees) and both are turned a third of the
    # way to it, the film's cheat: two faces side by side, nobody's head before the lens
    close = isinstance(to, str) and to in POS and who in POS and math.hypot(POS[to][0] - POS[who][0], POS[to][1] - POS[who][1]) < NEAR_LISTENER
    c = lens(who, to, d=d, side=(math.copysign(72, side) if close and 40 <= abs(side) <= 60 else side), fov=fov, dy=dy)
    acts[who] = A(who, pose, face, look=(cheat(who, to, c) if close else to), act=a_act, **up)
    for o, spec in (others or {}).items():
        if isinstance(spec, dict):
            acts[o] = spec
        else:
            # a second speaker of the talk (its `more` lines) talks with his hands in his own lines (the finals standard:
            # given only a pose he stood still through them)
            o_act = []
            for i, l in enumerate(lines):
                if l[0] == o:
                    o_act += hands(spec[0], None, spec[1], starts[i], starts[i] + est(l[1]) + 0.4, l[1])
            acts[o] = A(o, spec[0], spec[1], look=who, act=(o_act or None), **up)
    if to in POS and to not in acts:
        acts[to] = A(to, 'stand_smile', 'calm', look=(cheat(to, who, c, k=0.3) if close else who), **up)
    extra = {}
    if props:
        extra['props'] = props
    if fx_:
        extra['fx'] = fx_
    extra.update(kw)
    return beat(acts, c, lines, dur=dur, **extra)


GAME_ITEMS = ('spade', 'spade_gold', 'spade_wood', 'shovel', 'shovel_gold', 'slice', 'bucket', 'water_bucket', 'clock', 'cake_item')   # cake_item: the game's cake in one fist (dd52b84; the block cake lay along the forearm)   # bucket: the game's (#259, #265)


def hold(kind, side='Right', **kw):
    """a thing in the hand of a body (the owner, #96: «в руку персонажу, чтобы он не закрывал голову»). A thing of the
    game is held as in the game, by the engine's grip: our own scale of it goes (the owner and the manager, 26.11, #255,
    #261, #262, #263, #267, #288: «лопата в руке, а не в кисти»; the engine ignores it and warns)"""
    p = {'kind': kind, 'hand': side}
    if kind in GAME_ITEMS:
        kw.pop('scale', None)
    p.update(kw)
    return p


def steps(t0, dur, n=None, base='step/sand', gain=-12):
    """the sound of steps on the sand from t0 for dur seconds: the game's footsteps on sand (step/sand1-5, a fraction of a
    second each). It used to be block/sand/sand1-21, the game's sound of sand blowing: 8-9 s of wind a file, one every
    0.3-0.5 s, and the steps of a walk piled up into a roar (the editor, 26.11.2026: 537 such cues in the beach plans)"""
    import glob
    n = n or max(2, int(dur / 0.3))
    have = max(1, len(glob.glob(os.path.join(EP, 'sounds', base + '[0-9]*.ogg'))))
    for k in range(n):
        cue(round(t0 + k * dur / n, 2), f'{base}{1 + (k * 7) % have}', gain)


def rest_after_moves(least=0.4):
    """ep2lib.fidget gives a body no sway in a shot where it walks, moves or turns (a sway over a walk slid its feet);
    our heroes often walk up and then stand and talk: after their last step or turn they shift their weight as ep2lib's
    sway does (the standard's still and frozen), once, from the end of that motion to the end of the shot"""
    for s in S['shots']:
        for a in s['actors'].values():
            acts = a.get('act', [])
            if any(x.get('sway') for x in acts):
                continue
            ends = [x.get('t', 0.0) + x.get('dur', 0.5) for x in acts if 'walk' in x or 'move' in x or ('turn' in x and not x.get('sway'))]
            if not ends:
                # a body that stands through the shot doing gestures only: one sway too (not a sleeper nor a sitter)
                poses = [str(a.get('pose', ''))] + [str(x.get('pose', '')) for x in acts if 'pose' in x]
                if not any(w in p_ for p_ in poses for w in ('sit', 'lying', 'sleep', 'hole', 'fall', 'cower')) and not any(x.get('do') == 'snore' for x in acts):
                    a['act'] = acts + sway(0.05, s['dur'] + 2.5)   # past the end: pace() may make the shot longer
                continue
            t0 = max(ends) + 0.05
            extra = []
            if s['dur'] - t0 >= least:
                extra += sway(round(t0, 2), s['dur'] + 2.5)
            # and before the first of them, when the body stands a while first
            first = min(x.get('t', 0.0) for x in acts if 'walk' in x or 'move' in x or ('turn' in x and not x.get('sway')))
            if first - 0.05 >= 2 * least:
                extra += sway(0.05, round(first - 0.05, 2))
            a['act'] = acts + extra


STAND_FOR = {'fear': 'stand_worried', 'worry': 'stand_worried', 'surprise': 'stand_worried', 'anger': 'angry_fists',
             'shout': 'angry_fists', 'sad': 'sad_slump', 'cry': 'sad_slump'}


def stand_after_runs():
    """a body posed running stands up when its way is over (and stands before its way begins): it never waits in the
    pose of a stride (the engine's rule midstride; the owner, #142: «странный стоп кадр»)"""
    for s in S['shots']:
        for a in s['actors'].values():
            base = str(a.get('pose', ''))
            if not base.startswith('run'):
                continue
            acts = a.get('act', [])
            ways = [x for x in acts if 'walk' in x or 'move' in x]
            stand = STAND_FOR.get(a.get('face'), 'stand_smile')
            if not ways:
                a['pose'] = stand
                continue
            first = min(x.get('t', 0.0) for x in ways)
            end = max(x.get('t', 0.0) + x.get('dur', 0.5) for x in ways)
            poses_at = sorted(x.get('t', 0.0) for x in acts if 'pose' in x)
            add = []
            if first > 0.15 and not any(p < first - 0.05 for p in poses_at):
                a['pose'] = stand
                add.append({'t': round(first, 2), 'pose': base})
            if not any(end - 0.05 <= p <= end + 0.4 for p in poses_at):
                add.append({'t': round(end, 2), 'pose': stand, 'dur': 0.25})
            a['act'] = acts + add


BANDITS = ('BOSS', 'BOSSW', 'P1', 'P2', 'V1', 'V2')


def bandit_faces():
    """the face «laugh» on the bandits' skins (and the villagers they dress as) draws closed eyes and pink cheeks: a
    blush, not a laugh (the manager, 25.11, #178: «очень странная эмоция, ничего не понятно»). They grin instead."""
    for s in S['shots']:
        for who, a in s['actors'].items():
            if who in BANDITS:
                if a.get('face') == 'laugh':
                    a['face'] = 'smug'
                for x in a.get('act', []):
                    if x.get('face') == 'laugh':
                        x['face'] = 'smug'


SETTLE = {'joy': ('proud_hands_hips', 'hand_on_chest'), 'laugh': ('hands_up_small', 'proud_hands_hips'), 'love': ('hand_on_chest', 'stand_smile'),
          'smug': ('arms_crossed_smug', 'evil_rub_hands'), 'anger': ('arms_crossed_annoyed', 'angry_fists'), 'shout': ('angry_fists', 'arms_crossed_annoyed'),
          'worry': ('stand_worried', 'head_tilt_curious'), 'fear': ('stand_worried', 'cower'), 'surprise': ('head_tilt_curious', 'hands_up_small'),
          'sad': ('sad_slump', 'look_down'), 'cry': ('sad_slump', 'look_down'), 'calm': ('stand_smile', 'head_tilt_curious')}
STILL_POSES = ('sit', 'lying', 'sleep', 'hole', 'fall', 'cower', 'run')


def write_plan(plan_file, plan, tries=8):
    """the plan written whole; a moment when the studio's watcher holds the file open (Windows: Errno 22/13) waits and
    tries again (26.11: x01, x02 failed so in the middle of a build)"""
    import json as _j
    import time as _t
    for k in range(tries):
        try:
            with open(plan_file, 'w', encoding='utf-8') as f:
                _j.dump(plan, f, ensure_ascii=False, indent=1)
            return
        except OSError:
            if k == tries - 1:
                raise
            _t.sleep(0.5 + 0.5 * k)


def flat_items_to_lens(plan_file):
    """a flat item of the game in a hand (a bucket, a cake, a clock, a slice) faces the lens, not its edge: the plan asks
    the engine for it by its word at the top (the coordinator, 26.11: «flat_items: lens»; the owner's #259, #265 «в руке
    непонятно что», a thing held by its edge reads as a stick from the wrist)"""
    import json as _j
    plan = _j.load(open(plan_file, encoding='utf-8'))
    if plan.get('flat_items') != 'lens':
        plan['flat_items'] = 'lens'
        write_plan(plan_file, plan)


DIG_POSES = ('dig', 'look_down', 'push_hands', 'hold_item_forward', 'pull_back')
SPADES = ('spade', 'spade_gold', 'spade_wood')


def dig_spot(who, look, ahead=1.45):
    """the point on the sand before a body turned to `look`: where the engine's dig puts the hand or blade"""
    import math as _m
    x, z = POS[who][0], POS[who][1]
    yaw = yaw_to(who, look)
    return [round(x - _m.sin(_m.radians(yaw)) * ahead, 3), 0.0, round(z - _m.cos(_m.radians(yaw)) * ahead, 3)]


def dig_with_spades(plan_file):
    """a hero who digs with a spade in his hand digs as the engine digs (its act `dig`, c59db8b): he squats, the blade
    goes into the sand before him a little to the side of his hand, a push, a throw onto the heap beside him when there
    is one (the owner, 25.11: «если копают, лопаты должны в песок вставляться»; the manager #193, #200). The poses in
    turn, the little lifts and his own crumbs go: the engine's auto-effects lay the crumbs and the sound of the game."""
    import json as _j
    import math as _m
    plan = _j.load(open(plan_file, encoding='utf-8'))
    n = 0
    for sh in plan['shots']:
        diggers = []
        for who, a in sh['actors'].items():
            acts = a.get('act') or []
            held = [p for p in (a.get('props') or []) if p.get('kind') in SPADES and p.get('hand')]
            poses = [a.get('pose')] + [x.get('pose') for x in acts if 'pose' in x]
            if not held or 'dig' not in poses or any('walk' in x or 'move' in x or 'dig' in x for x in acts):
                continue
            diggers.append((who, a, held[0]))
        for k, (who, a, sp) in enumerate(diggers):
            x, z, yaw = a['place'][0], a['place'][1], a['place'][2]
            dy = a['place'][3] if len(a['place']) > 3 else 0.0
            fx_, fz = -_m.sin(_m.radians(yaw)), -_m.cos(_m.radians(yaw))
            rx, rz = _m.cos(_m.radians(yaw)), -_m.sin(_m.radians(yaw))
            side = 1 if sp.get('hand', 'Right') == 'Right' else -1
            pt = [round(x + fx_ * 1.45 + rx * 0.5 * side, 3), round(max(0.0, dy), 3), round(z + fz * 1.45 + rz * 0.5 * side, 3)]
            heap = None
            for p in sh.get('props') or []:
                if p.get('kind') in ('heap', 'pile', 'mound', 'bucket') and 'to' not in p:
                    px, py, pz = p['at']
                    d = _m.hypot(px - x, pz - z)
                    if 1.5 < d < 6.0 and (heap is None or d < heap[0]):
                        heap = (d, [round(px, 3), round(py + 1.0, 3), round(pz, 3)])
            keep = [e for e in (a.get('act') or []) if not (e.get('pose') in DIG_POSES or ('lift' in e and not e.get('sway')))]
            t0 = round(0.05 + 0.12 * k, 2)
            dig = {'t': t0, 'dig': pt, 'dur': round(max(0.9, sh['dur'] - t0 - 0.15), 2), 'every': round(0.85 + 0.08 * k, 2)}
            if heap:
                dig['heap'] = heap[1]
            a['pose'] = 'stand_neutral'
            a['act'] = keep + [dig]
            sp.pop('scale', None)
            sh['fx'] = [f for f in (sh.get('fx') or []) if not (f.get('on') == who and f.get('type') == 'crumbs')]
            n += 1
    if n:
        write_plan(plan_file, plan)
        print(f"{os.path.basename(os.path.dirname(plan_file))}: {n} diggers dig with their spades in the sand")


def carry_through(plan_file, gap=3):
    """a thing a hero holds at the end of a shot and again in a shot one to three later stays in his hand in the shots
    between (the engine's continuity, 0e9b92c5: a gesture shot built on its own lost the hand's thing: x06 Mikey's
    golden spade in his close shot, x05 the host's spade, the villager's bucket)"""
    import json as _j
    plan = _j.load(open(plan_file, encoding='utf-8'))
    shots, n = plan['shots'], 0

    def held(a):
        return {p_['kind']: p_ for p_ in (a.get('props') or []) if p_.get('hand') and p_.get('t1') is None}

    def has(a, kind):
        return any(p_.get('kind') == kind and p_.get('hand') for p_ in (a.get('props') or []))

    for i, sh in enumerate(shots):
        for who, a in sh['actors'].items():
            for kind, thing in held(a).items():
                for j in range(i + 2, min(len(shots), i + gap + 2)):
                    b_ = shots[j]['actors'].get(who)
                    if not b_ or not has(b_, kind):
                        continue
                    between = [shots[k]['actors'].get(who) for k in range(i + 1, j)]
                    placed = any(q.get('kind') == kind for k in range(i + 1, j) for q in (shots[k].get('props') or []))
                    if not placed and all(x is not None and not has(x, kind) for x in between):   # (not where the thing is in the place: «двоится»)
                        for x in between:
                            keep = {k: v for k, v in thing.items() if k not in ('t0', 't1')}
                            x.setdefault('props', []).append(keep)
                            n += 1
                    break
    if n:
        write_plan(plan_file, plan)
        print(f"{os.path.basename(os.path.dirname(plan_file))}: {n} shots keep the thing in the hero's hand between two shots with it")


def hugs_keep_items(plan_file):
    """a thing of the game in the hands of a body that hugs it (or hugs someone with it) stays where the pose holds it:
    the engine (a266799) moves a thing in a pressed arm onto the game's straight arm, and in a hug that arm would stick
    out; `"pose": false` keeps the plan's hand (the engineer, 26.11)"""
    import json as _j
    plan = _j.load(open(plan_file, encoding='utf-8'))
    n = 0
    for sh in plan['shots']:
        for a in sh['actors'].values():
            poses = [str(a.get('pose', ''))] + [str(x.get('pose', '')) for x in (a.get('act') or []) if 'pose' in x]
            if not any('hug' in q for q in poses):
                continue
            for p_ in a.get('props') or []:
                if p_.get('kind') in GAME_ITEMS and p_.get('hand') and p_.get('pose') is not False:
                    p_['pose'] = False
                    n += 1
    if n:
        write_plan(plan_file, plan)
        print(f"{os.path.basename(os.path.dirname(plan_file))}: {n} things of the game stay in a hug as the pose holds them")


def hands_in_lines(plan_file, gap=1.0):
    """a speaker who stands without a motion for more than `gap` seconds inside his own line gets gestures of the
    hands in that pause, about once a second, in his body's family (the finals standard's «frozen» of the hero of his
    own beat, 26.11). Not for a body without life (a «statue»), a sleeper, one lying, falling or hiding: their stillness
    is the gag."""
    import json as _j
    plan = _j.load(open(plan_file, encoding='utf-8'))
    t0, n = 0.0, 0
    low = LOW_POSES
    for sh in plan['shots']:
        for l in plan['lines']:
            if not (t0 <= l['t'] < t0 + sh['dur']) or l['who'] not in sh['actors']:
                continue
            a = sh['actors'][l['who']]
            if a.get('life') is False:
                continue
            acts = a.get('act') or []
            a0, a1 = l['t'] - t0, min(sh['dur'], l['t'] - t0 + l.get('dur', 1.0))
            def _goes(x):
                if 'walk' in x:   # a walk to where he already stands is no motion (x02: Mikey «walked» 0 studs)
                    w = x['walk'][-1] if x['walk'] and isinstance(x['walk'][0], list) else x['walk']
                    return math.hypot(w[0] - a['place'][0], w[1] - a['place'][1]) > 0.3
                return True
            moves = sorted({round(x.get('t', 0.0), 2) for x in acts if not x.get('sway') and _goes(x) and any(k in x for k in ('pose', 'walk', 'move', 'lift', 'dig', 'reach', 'turn'))})
            pose = a.get('pose', '')
            for x in acts:
                if 'pose' in x and x.get('t', 0) <= a0:
                    pose = x['pose']
            if any(w in str(pose) for w in low):
                continue
            face = a.get('face', 'calm')
            beats = line_beats(l.get('text', ''), a0, a1)
            gen = gestures(pose, face, who=l.get('text', '') + l['who'])
            # (a motion lasts its `dur`: a flight, a run, a dig is no still pause; x12 plan 13: gestures put in the middle
            # of Mikey's flight over the stage and he stayed on the ground)
            busy = [(x.get('t', 0.0), x.get('t', 0.0) + x['dur']) for x in acts
                    if x.get('dur') and not x.get('sway') and _goes(x) and any(k_ in x for k_ in ('walk', 'move', 'lift', 'dig', 'reach'))]
            ends = [round(e, 2) for b, e in busy if a0 < e < a1]
            marks = sorted(set([a0] + [m for m in moves if a0 < m < a1] + ends + [a1]))
            k = 0
            for p_, q_ in zip(marks, marks[1:]):
                if q_ - p_ <= gap or any(b <= (p_ + q_) / 2 <= e for b, e in busy):
                    continue
                inside = [b_ for b_ in beats if p_ + 0.3 <= b_ < q_ - 0.3] or [round((p_ + q_) / 2, 2)]
                for b_ in inside:
                    acts.append({'t': b_, 'pose': next(gen), 'dur': 0.35})
                    k += 1
            back = round(min(a1 + 0.1, sh['dur'] - 0.3), 2)
            last = max([x.get('t', 0.0) for x in acts if 'pose' in x] + [0.0])
            if k and back - last >= 0.7:   # (back to his pose only after a hold: 0.09 s after a gesture read as a twitch)
                acts.append({'t': back, 'pose': pose, 'dur': 0.35})
                a['act'] = sorted(acts, key=lambda x: x.get('t', 0.0))
                n += 1
        t0 += sh['dur']
    if n:
        write_plan(plan_file, plan)
        print(f"{os.path.basename(os.path.dirname(plan_file))}: {n} speakers talk with their hands in a still pause of their line")


def settle_tails(plan_file, least=1.0):
    """a silent tail of a shot (the scene's last music after its last line, a shot held after its line) gets a reaction:
    every standing body takes two different gestures of its mood, one after the other (the engine's idle and pause: no
    body may stand doing nothing over 1.5 s; not the twitch of two poses in turn)"""
    import json as _j
    plan = _j.load(open(plan_file, encoding='utf-8'))
    t0, n = 0.0, 0
    for sh in plan['shots']:
        lines_end = max([l['t'] + l['dur'] - t0 for l in plan['lines'] if t0 <= l['t'] < t0 + sh['dur']] + [0.0])
        for who, a in sh['actors'].items():
            acts = a.get('act', [])
            if any(x.get('do') == 'snore' for x in acts):
                continue
            ends = [x.get('t', 0.0) + x.get('dur', 0.35) for x in acts if not x.get('sway') and 'cycle' not in x]
            last = max(ends + [lines_end])
            if sh['dur'] - last < least:
                continue
            poses = [str(a.get('pose', ''))] + [str(x.get('pose', '')) for x in acts if 'pose' in x]
            if any(w in poses[-1] for w in STILL_POSES):
                continue
            face = next((x['face'] for x in reversed(acts) if 'face' in x), a.get('face', 'calm'))
            p1, p2 = SETTLE.get(face, SETTLE['calm'])
            gap = (sh['dur'] - last) / 2
            acts += [{'t': round(last + 0.1, 2), 'pose': p1, 'dur': 0.35}, {'t': round(last + 0.1 + gap, 2), 'pose': p2, 'dur': 0.35}]
            a['act'] = acts
            n += 1
        t0 += sh['dur']
    if n:
        write_plan(plan_file, plan)


_ARMS = {}
# gestures that keep a hand with a thing in it low, by mood (open palms out to the side, a shrug, hands down)
LOW_HANDS = {'joy': ('open_palms_explain', 'hands_up_small', 'shrug', 'stand_smile'), 'laugh': ('hands_up_small', 'open_palms_explain', 'shrug', 'stand_smile'),
             'love': ('open_palms_explain', 'hands_up_small', 'stand_smile', 'shrug'), 'anger': ('angry_fists', 'open_palms_explain', 'shrug'),
             'shout': ('angry_fists', 'open_palms_explain', 'shrug'), 'smug': ('open_palms_explain', 'shrug', 'stand_smile', 'hands_up_small'),
             'worry': ('stand_worried', 'hands_up_small', 'shrug', 'open_palms_explain'), 'fear': ('stand_worried', 'hands_up_small', 'shrug', 'open_palms_explain'),
             'surprise': ('head_tilt_curious', 'hands_up_small', 'shrug', 'open_palms_explain'), 'sad': ('sad_slump', 'shrug', 'stand_worried'),
             'cry': ('sad_slump', 'shrug', 'stand_worried'), 'calm': ('open_palms_explain', 'shrug', 'hands_up_small', 'stand_smile')}

# a thing held that is big (a ring, a bucket, a ball, a cake, a barrel): any lift of the arm takes it before the body or
# the face (x09 plan 17: the duck ring over the sister's face on a shrug), its hand hangs
BIG_THINGS = ('ring', 'bucket', 'ball', 'barrel', 'cake', 'chest', 'crate', 'sign', 'board')
HANG = {'anger': ('angry_fists', 'stand_worried', 'head_tilt_curious'), 'shout': ('angry_fists', 'stand_worried', 'head_tilt_curious'),
        'sad': ('sad_slump', 'stand_worried', 'head_tilt_curious'), 'cry': ('sad_slump', 'stand_worried', 'head_tilt_curious'),
        'worry': ('stand_worried', 'head_tilt_curious', 'sad_slump'), 'fear': ('stand_worried', 'head_tilt_curious', 'sad_slump'),
        'calm': ('stand_smile', 'head_tilt_curious', 'stand_worried')}
HANG_ALL = {g for v in HANG.values() for g in v}
# gestures that put a hand on the hip or the chest: a thing in it goes into the body (x09 plan 17, the grip «в теле»)
INTO_BODY = ('hands_on_hips', 'proud_hands_hips', 'arms_crossed_smug', 'arms_crossed_annoyed', 'arms_crossed', 'hand_on_chest', 'evil_rub_hands')


def _arm_up(g, hand):
    """how high a pose lifts an arm forward, in degrees (the pose's shoulder: 0 hangs, 90 straight ahead)"""
    if not _ARMS:
        import json as _j
        try:
            _ARMS.update(_j.load(open(os.path.join(EP, 'lib', 'poses', 'poses.json'), encoding='utf-8')))
        except (OSError, ValueError):
            _ARMS['_'] = {}
    s = (_ARMS.get(g) or {}).get('lshoulder' if hand == 'Left' else 'rshoulder') or [0, 0, 0]
    return s[0]


def items_off_face(plan_file, top=50):
    """a hand with a thing in it (a spade, a megaphone, a bucket) is not lifted by a gesture of the passes before the
    face: a gesture of talk or of a pause that raises that arm over `top` degrees (a hand on the chest, a point, a
    cower: 64-120; a small lift of the hands, 45, keeps the face clear) is changed for a low one of the same mood (the standard's «hand», x04 plans 14 and 16: Mikey pointed and cowered with his golden spade, the blade 72% and
    91% over his face). The body's own pose of the shot (held forward, held up: the scene's choice) is left as it is."""
    import json as _j
    plan = _j.load(open(plan_file, encoding='utf-8'))
    vocab = {g for v in list(TALK_HANDS.values()) + list(SETTLE.values()) for g in v} | {'cower', 'point_up', 'thinking_chin', 'fist_pump'} | set(INTO_BODY)
    n = 0
    for k, sh in enumerate(plan['shots'], 1):
        for who, a in sh['actors'].items():
            hands, big = set(), False
            for p_ in a.get('props') or []:
                h = p_.get('hand', 'Right')
                hands |= {'Left', 'Right'} if h == 'Both' else {'Left' if h == 'Left' else 'Right'}
                big = big or any(w in str(p_.get('kind', '')) for w in BIG_THINGS)
            if not hands:
                continue

            def fits(c):
                # (a big thing: only a hand that hangs; any thing: not into the body at the hip or the chest)
                return c not in INTO_BODY and (c in HANG_ALL if big else all(_arm_up(c, h) <= top for h in hands))
            acts = sorted(a.get('act') or [], key=lambda x: x.get('t', 0.0))
            seq = [x for x in acts if 'pose' in x]
            for i, x in enumerate(seq):
                face = next((y['face'] for y in reversed(acts) if 'face' in y and y.get('t', 0.0) <= x.get('t', 0.0)), a.get('face', 'calm'))
                g = x['pose']
                if g == a.get('pose') or g not in vocab or fits(g):
                    continue
                near = {seq[i - 1]['pose'] if i else a.get('pose'), seq[i + 1]['pose'] if i + 1 < len(seq) else None}
                table = HANG if big else LOW_HANDS
                for f in [face, 'calm']:
                    pick = next((c for c in table.get(f, table['calm']) if c not in near and fits(c)), None)
                    if pick:
                        break
                if pick:
                    x['pose'] = pick
                    n += 1
    if n:
        write_plan(plan_file, plan)
        print(f"{os.path.basename(os.path.dirname(plan_file))}: {n} gestures keep a hand with a thing low, off the face")


_WORLD = []
KEEP_LENS = set()      # shot numbers (of the final plan) whose lens a scene keeps as it is


def _blocks_at(bx, by, bz):
    if not _WORLD:
        import importlib.util as _iu
        spec = _iu.spec_from_file_location('ext_map', os.path.join(HERE_TOOLS, 'ext_map.py'))
        m = _iu.module_from_spec(spec)
        spec.loader.exec_module(m)
        # an index of the blocks that stand above the sand: set and fill steps
        idx = set()
        for st in m.W:
            if 'set' in st and st['block'] != 'air' and st['set'][1] >= 1:
                idx.add(tuple(st['set']))
            elif 'fill' in st and st['block'] != 'air':
                x0, y0, z0, x1, y1, z1 = st['fill']
                if y1 >= 1 and (x1 - x0 + 1) * (y1 - y0 + 1) * (z1 - z0 + 1) < 4000:
                    for x in range(x0, x1 + 1):
                        for y in range(max(1, y0), y1 + 1):
                            for z in range(z0, z1 + 1):
                                idx.add((x, y, z))
        _WORLD.append(idx)
    return (bx, by, bz) in _WORLD[0]


def clear_lenses(plan_file, near=12.0, radius=1.3, front=3.6):
    """the lens of a shot sees its hero, not another's head or hand (the coordinator, 25.11: «передний план закрывает
    кадр»): where a body of the shot stands within `radius` of the line from the eye to the hero's head, or within
    `front` of the eye on its side of the hero, the eye walks round the hero at its distance (its look kept) to the
    nearest clear place. Only close lenses (the eye within `near` of the hero) are moved."""
    import json as _j
    import math as _m
    plan = _j.load(open(plan_file, encoding='utf-8'))
    moved = 0
    for k_sh, sh in enumerate(plan['shots'], 1):
        c = sh['cam']
        if k_sh in KEEP_LENS:
            continue
        hero = sh['actors'].get(c.get('on'))
        if not hero:
            continue
        hx, hz = hero['place'][0], hero['place'][1]
        hy = c['look'][1]
        others = [(a['place'][0], a['place'][1]) for w, a in sh['actors'].items() if w != c.get('on')]
        if not others:
            continue
        ex, ey, ez = c['eye']
        dist = _m.hypot(ex - hx, ez - hz)
        if dist > near or dist < 1.0:
            continue

        def blocked(px, pz):
            for ox, oz in others:
                vx, vz = hx - px, hz - pz
                L = _m.hypot(vx, vz)
                u = max(0.0, min(1.0, ((ox - px) * vx + (oz - pz) * vz) / (L * L)))
                d = _m.hypot(px + u * vx - ox, pz + u * vz - oz)
                if d < radius and u < 0.92:
                    return True
                if _m.hypot(ox - px, oz - pz) < front:
                    return True
                # nearer to the lens than the hero and inside its view: a big head or hand on the edge of the frame
                do = _m.hypot(ox - px, oz - pz)
                if do < L + 0.3:
                    cosang = ((ox - px) * vx + (oz - pz) * vz) / (do * L + 1e-9)
                    if cosang > _m.cos(_m.radians(34)):
                        return True
            return False

        if not blocked(ex, ez):
            continue

        def walled(px, py, pz, tx, ty, tz):
            # a block of the world at the eye or on the way to the hero's head (ext_map: set and fill steps)
            for f in (0.0, 0.25, 0.5, 0.75):
                x, y, z = px + (tx - px) * f, py + (ty - py) * f, pz + (tz - pz) * f
                if _blocks_at(_m.floor(x / 2.5), _m.floor(y / 2.5), _m.floor(z / 2.5)):
                    return True
            return False
        base = _m.atan2(ez - hz, ex - hx)
        for k in range(1, 13):
            for sgn in (1, -1):
                ang = base + sgn * _m.radians(12 * k)
                nx, nz = hx + dist * _m.cos(ang), hz + dist * _m.sin(ang)
                if not blocked(nx, nz) and not walled(nx, ey, nz, hx, hy, hz):
                    lx, lz = c['look'][0] - hx, c['look'][2] - hz
                    rot = sgn * _m.radians(12 * k)
                    c['eye'] = [round(nx, 3), ey, round(nz, 3)]
                    c['look'] = [round(hx + lx * _m.cos(rot) - lz * _m.sin(rot), 3), c['look'][1], round(hz + lx * _m.sin(rot) + lz * _m.cos(rot), 3)]
                    moved += 1
                    break
            else:
                continue
            break
        else:
            # no clear place round him: the lens steps back along its line (1.5 times) and narrows, the hero as big
            k = 1.5
            nx, ny, nz = hx + (ex - hx) * k, hy + (ey - hy) * k, hz + (ez - hz) * k
            if not walled(nx, ny, nz, hx, hy, hz):
                c['eye'] = [round(nx, 3), round(ny, 3), round(nz, 3)]
                c['fov'] = round(2 * _m.degrees(_m.atan(_m.tan(_m.radians(c.get('fov', 40) / 2)) / k)), 1)
                moved += 1
            elif not walled(ex, ey + 3.5, ez, hx, hy, hz):
                # nor back: the lens rises and looks down over the near one's head
                c['eye'] = [ex, round(ey + 3.5, 3), ez]
                moved += 1
    if moved:
        write_plan(plan_file, plan)
        print(f"{os.path.basename(os.path.dirname(plan_file))}: {moved} lenses moved off another's head or hand")


def finish(music=None):
    # (the plan of before the build: the passes below write plan.json seven times; a build that changes nothing must leave
    # the file's time as it was, or the studio takes the scene for a changed one and redraws it, with its critic)
    plan_file = os.path.join(EP, 'scenes', S['id'], 'plan.json')
    try:
        before = (open(plan_file, 'rb').read(), os.stat(plan_file))
    except OSError:
        before = None
    bandit_faces()
    stand_after_runs()
    rest_after_moves()
    for k, sh in enumerate(S['shots'], 1):
        for who, a in sh['actors'].items():
            if any(x.get('sway') for x in a.get('act', [])):
                accept(f'slide {who}@{k}', 'переносит вес с ноги на ногу')
    # the music to the very end of the scene, no fade of a second into silence at the cut (the manager, 25.11: «тишина
    # после сцены выдаёт генерацию»)
    track = f"{ep2lib.MUSIC}/{S['id']}.wav"
    if music is None and os.path.exists(track):
        music = {'file': track, 'gain': -9.0, 'fadeIn': 0.1, 'fadeOut': 0.3}
    done(music)
    pid = S['id']
    dig_with_spades(os.path.join(EP, 'scenes', pid, 'plan.json'))
    carry_through(os.path.join(EP, 'scenes', pid, 'plan.json'))
    hugs_keep_items(os.path.join(EP, 'scenes', pid, 'plan.json'))
    hands_in_lines(os.path.join(EP, 'scenes', pid, 'plan.json'))
    settle_tails(os.path.join(EP, 'scenes', pid, 'plan.json'))
    items_off_face(plan_file)
    # a second angle for every long shot of two lines (the editor, 25.11), cut by the engine's own splitShot
    pref = []
    if PREFER:
        try:
            lo, hi = PREFER([0.0, 0.0, 0.0]), PREFER([0.0, 0.0, 10.0])
            pref = ['--prefer', 'zlow' if lo < hi else 'zhigh' if hi < lo else 'none']
        except Exception:
            pass
    # (#286, #289, the owner 26.11: «больше раскадровок»: a shot of two lines over 3.2 s gets its second angle)
    subprocess.run(['node', os.path.join(HERE_TOOLS, 'ext_split.mjs'), os.path.join(EP, 'scenes', pid, 'plan.json'), '--min', '3.2'] + pref, check=True)
    clear_lenses(os.path.join(EP, 'scenes', pid, 'plan.json'))
    flat_items_to_lens(plan_file)
    # the effects of the game once more, after the passes above: ep2lib.done lays them before dig_with_spades and
    # carry_through give the hands their spades and their digging, and every dig so added was left without its crumbs
    # and its sound (the finals standard, 26.11: x05, 33 lines «dig без эффекта игры»). Only what is missing is added.
    subprocess.run(['node', os.path.join(HERE_TOOLS, 'auto-effects.mjs'), plan_file], check=True)
    if before and open(plan_file, 'rb').read() == before[0]:
        os.utime(plan_file, ns=(before[1].st_atime_ns, before[1].st_mtime_ns))
        print(f'{pid}: план не изменился, время файла прежнее (перерисовки не будет)')
    # the engine's check of the plan (gaps and the standard) into the scene's check.log, as tools/check-all.sh does
    eng = os.path.abspath(os.path.join(EP, '..', '..', 'sancho-engine'))
    plan = os.path.join(EP, 'scenes', pid, 'plan.json')
    log = os.path.join(EP, 'scenes', pid, 'check.log')
    if '--nocheck' not in sys.argv:
        with open(log, 'w', encoding='utf-8') as f:
            subprocess.run(['node', 'packages/backends/own/tools/render-blocky.ts', plan, os.devnull, '--lib', os.path.join(EP, 'lib'), '--check'],
                           cwd=eng, stdout=f, stderr=subprocess.STDOUT)
        txt = open(log, encoding='utf-8').read()
        keep = [l for l in txt.splitlines() if l.startswith(('план', 'стандарт', '  ', 'пропуск', 'нарушен'))]
        print('\n'.join(keep[:40]))
