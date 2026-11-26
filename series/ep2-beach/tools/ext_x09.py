"""x09 «Погоня» (after x08, before x10): the bandits run off with Mikey's golden spade, across the sand and through the
umbrellas; JJ leaps a sun lounger; Mikey trips over a pile of sand and slides on his shell, faster than anyone, which
scares the bandits off towards the pier. They run up the pier to its very end: a dead end. The sister picks up the life
ring: «Remember this morning, JJ?» — «Please don't hit me again!» This time she does not miss: the ring hits the boss,
he topples off the end of the pier, splash. The other drops the spade, it flies in an arc and Mikey catches it; the
second bandit jumps in after his boss. Far out in the sea: «This isn't over!» The three on the pier: bullseye.
"""
from ext_lib import *

part('x09')

def calm(a, b, t0, t1, step=None, face=None):
    """one change of pose over the time, not a twitch between two (the engine's rule fidget; the owner, 25.11: «если
    персонаж что-то делает, он должен это делать»)"""
    out = [{'t': round(t0, 2), 'pose': a}, {'t': round(t0 + (t1 - t0) * 0.55, 2), 'pose': b}]
    if face:
        out[0]['face'] = face
    return out

SPADE = dict(kind='spade_gold', scale=0.03)
LANE = -3.0                                  # the open sand between the towels and the loungers (studs z)
DECK = 2.5                                   # the top of the pier's planks
PE = (5.0, -98.0)                            # the pier's end, on its middle line
RING = 0.09                                   # the duck float (beach-props.duckring, the owner #143: the old ring was left here)
RING_HAND = 0.07

import math
DUO = []


def duo(a, b, d=8.5, dy=DECK, h=EYE, lh=HEAD - 0.3, fov=42, sign=1):
    """a lens square in front of two who face each other, both turned towards it a little afterwards (turn_toward):
    their faces to the lens, not the backs of their heads"""
    pa, pb = where(a), where(b)
    sep = max(0.5, math.hypot(pb[0] - pa[0], pb[1] - pa[1]))
    nx, nz = -(pb[1] - pa[1]) / sep, (pb[0] - pa[0]) / sep
    if nz * sign < 0:
        nx, nz = -nx, -nz
    mx, mz = (pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2
    DUO.append(len(S['shots']) + 1)
    return cam(a, [mx + nx * d, h + dy, mz + nz * d], [mx, lh + dy, mz], fov)


def turn_toward(most=30):
    for k in DUO:
        sh = S['shots'][k - 1]
        e = sh['cam']['eye']
        for a in sh['actors'].values():
            pl = a['place']
            want = math.degrees(math.atan2(-(e[0] - pl[0]), -(e[2] - pl[1])))
            off = (want - pl[2] + 540) % 360 - 180
            pl[2] = round(pl[2] + max(-most, min(most, off)), 1)

# 1. wide: the bandits race across the sand away from the field, the golden spade in the hand of the second
t = beat({'BOSS': A('BOSS', 'run_scared', 'fear', at=(31.0, -3.0), look=(6.0, -6.0), act=[{'t': 0.0, 'walk': [[6.0, -6.0]], 'dur': 2.4, 'run': True}]),
          'P1': A('P1', 'run_scared', 'fear', at=(33.0, -5.5), look=(9.0, -8.0), props=[hold(side='Left', **SPADE)],
                  act=[{'t': 0.1, 'walk': [[9.0, -8.5]], 'dur': 2.4, 'run': True}])},
         wide('BOSS', [10.0, 7.0, -26.0], [22.0, 2.5, 0.0], 54, move='pull', amt=0.1),
         [('BOSS', 'Faster! Faster! To the umbrellas! Move it!', 0.3)], gaze=False, establish=True, dur=2.0,
         fx=[fx('dust', 'BOSS', 0.6), fx('dust', 'P1', 1.2)])   # (the standard's establishing: the line cut, the wide had shrunk to 1 s)
steps(t, 2.4, gain=-8)
for w in ('BOSS', 'P1'):
    accept(f'slide {w}@1', 'разбойники бегут по песку')

# 2. the three after them: stop right there!
t = beat({'SIS': A('SIS', 'run_happy', 'anger', at=(31.0, -1.5), look=(14.0, -4.0), act=[{'t': 0.0, 'walk': [[16.0, -3.0]], 'dur': 1.9, 'run': True}]),
          'JJ': A('JJ', 'run_happy', 'anger', at=(33.0, -4.0), look=(14.0, -4.0), act=[{'t': 0.1, 'walk': [[18.0, -6.0]], 'dur': 1.9, 'run': True}]),
          'MIK': A('MIK', 'run_happy', 'anger', at=(32.0, 2.0), look=(14.0, -4.0), act=[{'t': 0.2, 'walk': [[24.0, -1.0]], 'dur': 1.9, 'run': True}])},
         wide('SIS', [12.0, 5.5, -12.0], [25.0, 3.2, 4.0], 52),
         [('SIS', 'Stop right there, you cheaters!', 0.2)], gaze=False, fx=[fx('dust', 'SIS', 0.5), fx('dust', 'JJ', 0.9), fx('dust', 'MIK', 1.3)])
steps(t, 1.9, gain=-8)
for w in ('SIS', 'JJ', 'MIK'):
    accept(f'slide {w}@2', 'погоня по песку')

# 3. among the umbrellas: the bandits weave between the poles
t = beat({'BOSS': A('BOSS', 'run_scared', 'fear', at=(-14.0, LANE), look=(-70.0, LANE), act=[{'t': 0.0, 'walk': [[-30.0, LANE - 1.5], [-46.0, LANE + 1.0], [-62.0, LANE - 1.0]], 'dur': 2.6, 'run': True}]),
          'P1': A('P1', 'run_scared', 'fear', at=(-18.0, LANE + 2.0), look=(-70.0, LANE), props=[hold(side='Left', **SPADE)],
                  act=[{'t': 0.1, 'walk': [[-34.0, LANE + 0.5], [-44.0, LANE + 2.5]], 'dur': 1.4, 'run': True},
                       {'t': 1.55, 'pose': 'flinch', 'face': 'dizzy'}, {'t': 1.6, 'turn': 360, 'dur': 0.6},
                       {'t': 2.3, 'walk': [[-52.0, LANE + 2.5], [-64.0, LANE + 1.0]], 'dur': 1.3, 'run': True}])},
         wide('BOSS', [-34.0, 6.5, -24.0], [-36.0, 3.0, LANE + 1.0], 60),
         [('P1', 'Hide behind the umbrellas!', 0.3), ('BOSS', 'They are RIGHT behind us!', 1.6)], gaze=False,
         fx=[fx('dust', 'BOSS', 0.4), fx('crit', 'P1', 1.55), fx('dizzy', 'P1', 1.8)], dur=3.6)
cue(t + 1.55, 'damage/hit1', -4)
steps(t, 2.6, gain=-8)
for w in ('BOSS', 'P1'):
    accept(f'slide {w}@3', 'разбойники петляют между зонтиками')

# 4. JJ takes the short way: over a sun lounger in one leap
LX, LZ = -53.75, 8.75                        # the lounger west of the light blue umbrella (blocks x -22, z 2..4)
t = beat({'JJ': A('JJ', 'run_happy', 'anger', at=(LX + 6.0, LZ), look=(LX - 12.0, LZ),
                  act=[{'t': 0.0, 'walk': [[LX - 6.0, LZ]], 'dur': 1.6, 'run': True}, {'t': 0.4, 'lift': 3.6, 'dur': 0.7}]),   # (#231: over the lounger, not through it)
          'SIS': A('SIS', 'run_happy', 'anger', at=(LX + 6.0, LZ + 5.5), look=(LX - 12.0, LZ + 5.5),
                   act=[{'t': 0.1, 'walk': [[LX + 1.0, LZ + 6.5], [LX - 3.0, LZ + 6.0], [LX - 6.5, LZ + 2.0]], 'dur': 1.7, 'run': True}])},
         wide('JJ', [LX - 2.0, 4.5, LZ - 11.0], [LX, 3.0, LZ], 50),
         [('JJ', 'Shortcut! Jump!', 0.2), ('JJ', 'Still got it!', 1.4)], gaze=False,
         fx=[fx('dust', 'JJ', 0.4), fx('dust', 'JJ', 1.1)])   # (no 'land': the lounger's block under him has no particles in the lib)
cue(t + 0.45, 'entity/player/attack/sweep1', -10)
accept(f'ground JJ@{len(S["shots"])}', 'JJ перепрыгивает шезлонг, в прыжке ноги в воздухе')
cue(t + 1.05, 'damage/fallsmall', -10)
steps(t, 2.0, gain=-10)
accept('slide JJ@4', 'JJ перепрыгивает шезлонг на бегу')
accept('wall JJ@4', 'JJ перепрыгивает шезлонг на бегу')
accept('slide SIS@4', 'сестра обегает шезлонг с другой стороны')

# 5. Mikey, last, runs into a pile of sand and goes flying
PILE = (-32.0, LANE + 1.0)
t = beat({'MIK': A('MIK', 'run_happy', 'anger', at=(PILE[0] + 10.0, PILE[1]), look=(PILE[0] - 10.0, PILE[1]),
                   act=[{'t': 0.0, 'walk': [[PILE[0] + 1.6, PILE[1]]], 'dur': 0.9, 'run': True}, {'t': 0.95, 'pose': 'fall_forward', 'face': 'surprise', 'lift': 0.6}, {'t': 1.7, 'pose': 'sit_dizzy', 'face': 'dizzy'}, {'t': 2.3, 'pose': 'sit_scared'}])},
         wide('MIK', [PILE[0] + 2.0, 6.0, PILE[1] + 9.5], [PILE[0] + 2.0, 2.0, PILE[1]], 46),
         [('MIK', 'Wait for me, guys! Whoa-oa!', 0.1)], gaze=False,
         props=[prop('pile', [PILE[0] - 0.5, 0, PILE[1] - 0.5], scale=0.5)], fx=[fx('crumbs', 'MIK', 0.95, tex='sand')])
cue(t + 0.95, 'block/sand/sand7', -2)
accept('slide MIK@5', 'Майки бежит и спотыкается о кучку песка')
accept('wall MIK@5', 'Майки спотыкается о кучку песка')

# 6. ...and lands on his shell's belly and slides down the sand like a sled, faster than anyone
# (the manager #232: a slide on the belly moved oddly: he sprints instead, a green streak)
# (the coordinator 27.11, the v4 take made the shot 3.35 s: he stopped at 2.0 and stood, and vanish-fix put him standing
# in 7 where the sister asks «Was that... Mikey?»): he runs on and out of the frame past the lens's side
t = beat({'MIK': A('MIK', 'run_happy', 'joy', at=(PILE[0] - 2.0, PILE[1]), look=(PILE[0] - 30.0, PILE[1]),
                   act=[{'t': 0.0, 'walk': [[PILE[0] - 26.0, PILE[1]], [PILE[0] - 30.0, PILE[1] + 12.0]], 'dur': 3.05, 'run': True}]),
          'JJ': A('JJ', 'run_happy', 'anger', at=(PILE[0] - 13.0, PILE[1] + 2.2), look=(PILE[0] - 6.0, PILE[1]),   # (the standard's gaze: they look back at him as he speeds up)
                  act=[{'t': 0.9, 'pose': 'jolt_startle', 'face': 'surprise', 'move': [0.0, 2.5], 'dur': 0.4, 'lift': 1.0}, {'t': 1.5, 'pose': 'point_side_happy', 'face': 'laugh'}]),
          'SIS': A('SIS', 'run_happy', 'anger', at=(PILE[0] - 13.5, PILE[1] - 2.2), look=(PILE[0] - 6.0, PILE[1]),
                   act=[{'t': 0.95, 'pose': 'jolt_startle', 'face': 'surprise', 'move': [0.0, -2.5], 'dur': 0.4, 'lift': 1.0}, {'t': 1.5, 'pose': 'hands_up_small', 'face': 'laugh'}])},
         wide('MIK', [PILE[0] - 34.0, 3.5, PILE[1] - 5.0], [PILE[0] - 14.0, 1.0, PILE[1]], 50),
         [('MIK', 'Look at me go! Turtle express!', 0.2)], gaze=False,
         fx=[fx('dust', 'MIK', 0.2), fx('dust', 'MIK', 0.8), fx('dust', 'MIK', 1.4), fx('crumbs', 'MIK', 0.5, tex='sand')])
for k in range(5):
    cue(t + 0.4 * k, f'block/sand/sand{8 + k}', -6)
accept('slide MIK@6', 'Майки скользит на животе по песку, как на санках')
for w in ('JJ', 'SIS'):
    for g in ('slide', 'ground'):
        accept(f'{g} {w}@6', 'JJ и сестра отпрыгивают от несущегося Майки')
cue(t + 0.9, 'entity/player/attack/sweep3', -6)

# 7. JJ and the sister stop as he zooms past them
POS.update(JJ=(-60.0, LANE + 5.0), SIS=(-58.0, LANE - 1.0))
t = beat({'JJ': A('JJ', 'shocked_freeze', 'surprise', look='SIS', act=[{'t': 0.4, 'pose': 'point_side_happy', 'face': 'laugh'}] + shake(0.6, 2.4, 1.2)),
          'SIS': A('SIS', 'shocked_freeze', 'surprise', look='JJ', act=[{'t': 0.2, 'pose': 'head_tilt_curious'}] + shake(0.4, 2.4, 1.2))},
         duo('SIS', 'JJ', dy=0.0, sign=-1), [('SIS', 'Was that... Mikey?', 0.2), ('JJ', 'Go, Mikey, GO!')], gaze=False)
accept('vanish MIK@7', 'Майки умчался вперёд: шутка в его пропаже («Was that... Mikey?»), координатор 27.11')

# 8. the bandits look back: a turtle shooting at them across the sand. To the pier!
POS.update(BOSS=(-72.0, LANE - 6.0), P1=(-68.5, LANE - 2.0))
t = beat({'BOSS': A('BOSS', 'look_right', 'fear', look=(-40.0, LANE), act=[{'t': 0.3, 'pose': 'scared_hands_up'}, {'t': 1.6, 'pose': 'point_side_happy', 'face': 'fear'}]),
          'P1': A('P1', 'shocked_freeze', 'fear', look='BOSS', props=[hold(side='Left', **SPADE)], act=shake(0.2, 3.0, 2.0)),
          'MIK': A('MIK', 'run_happy', 'joy', at=(-50.0, LANE - 1.0), look=(-70.0, LANE - 3.0), act=[{'t': 0.0, 'walk': [[-64.0, LANE - 3.0]], 'dur': 0.9, 'run': True}])},
         lens('BOSS', (-40.0, LANE), d=8.5, side=-40, fov=42),
         [('BOSS', "The turtle! He's coming for us!", 0.2), ('BOSS', 'To the pier! GO!')], gaze=False,
         fx=[fx('emote', 'BOSS', 0.2, icon='exclaim', dur=0.8), fx('sweat', 'P1', 0.6), fx('poof', 'MIK', 0.9), fx('dust', 'MIK', 0.3)],
         props=[prop('barrel', [-64.5, 0, LANE - 3.0], to=[-60.0, 0, LANE + 6.0], tm=0.9, dur=0.8, arc=1.5, spin=400, scale=0.5)])
cue(t + 0.9, 'damage/hit2', -4)
cue(t + 1.0, 'random/pop', -6)
for g in ('slide', 'wall', 'ground', 'sight'):
    accept(f'{g} MIK@{len(S["shots"])}', 'Майки на животе проносится мимо и сбивает бочку')
accept(f'wall barrel@{len(S["shots"])}', 'бочка отлетает от удара панцирем')

# 9. up the steps of the pier onto its planks
# (#260, the owner 26.11: «зависли в воздухе»: 26 studs in 1.9 s, strides too long for the legs, they glided over the
# planks; now about 10 studs a second, from the planks' own start)
t = beat({'BOSS': A('BOSS', 'run_scared', 'fear', at=(3.5, -28.0), look=(3.5, -60.0), dy=DECK, act=[{'t': 0.0, 'walk': [[3.5, -48.0]], 'dur': 2.0, 'run': True}]),
          'P1': A('P1', 'run_scared', 'fear', at=(6.5, -27.0), look=(6.5, -60.0), dy=DECK, props=[hold(side='Left', **SPADE)],
                  act=[{'t': 0.1, 'walk': [[6.5, -46.0]], 'dur': 2.0, 'run': True}])},
         wide('BOSS', [-14.0, 7.0, -30.0], [4.0, 4.0, -42.0], 52),
         [('BOSS', 'Up the pier! Run, run, run!', 0.3)], gaze=False, back=True)
for k in range(6):
    cue(t + 0.3 * k, f'step/wood{1 + k % 6}', -8)
for w in ('BOSS', 'P1'):
    accept(f'slide {w}@9', 'разбойники бегут по доскам пирса')

# 10. down the pier to its end, towards the lens (it waits at the end, low)
t = beat({'BOSS': A('BOSS', 'run_scared', 'fear', at=(3.5, -72.0), look=(3.5, -100.0), dy=DECK, act=[{'t': 0.0, 'walk': [[3.5, -94.0]], 'dur': 2.2, 'run': True}]),
          'P1': A('P1', 'run_scared', 'fear', at=(6.5, -70.0), look=(6.5, -100.0), dy=DECK, props=[hold(side='Left', **SPADE)],
                  act=[{'t': 0.1, 'walk': [[6.5, -92.0]], 'dur': 2.2, 'run': True}])},
         wide('BOSS', [5.0, 6.5, -101.5], [5.0, 4.5, -78.0], 50),
         [('BOSS', 'They will never catch us!', 0.2)], gaze=False)
for k in range(6):
    cue(t + 0.3 * k, f'step/wood{1 + k % 6}', -8)
for w in ('BOSS', 'P1'):
    accept(f'slide {w}@10', 'разбойники бегут по доскам пирса')

# 11. the end of the pier: water on three sides. Uh-oh. Dead end.
POS.update(BOSS=(3.5, -94.0), P1=(6.5, -92.0))
accept('wall SIS@15', 'сестра берёт круг с досок')
accept('wall SIS@17', 'круг срывается с руки сестры')
t = beat({'BOSS': A('BOSS', 'look_down', 'surprise', yaw=0, dy=DECK, act=[{'t': 0.4, 'pose': 'shocked_freeze'}, {'t': 1.2, 'turn': 180, 'dur': 0.5}, {'t': 1.8, 'pose': 'stand_worried', 'face': 'fear'}]),
          # (the standard's gaze, on the v4 take 27.11: he turned back to the land with his back to the boss as he spoke):
          # he turns to his boss, as 11b has them face to face
          'P1': A('P1', 'look_down', 'fear', yaw=0, dy=DECK, props=[hold(**SPADE)], act=[{'t': 1.4, 'turn': round(yaw_to(POS['P1'], POS['BOSS']), 1), 'dur': 0.5}] + shake(0.0, 4.0, 2.0))},
         wide('BOSS', [-8.0, 7.0, -88.0], [5.0, 3.6, -95.0], 46),
         [('BOSS', 'Oh no. Dead end.', 0.3)], gaze=False,
         fx=[fx('sweat', 'BOSS', 0.4), fx('sweat', 'P1', 1.3)])

# 11b. the second, face to face with his boss: I can't swim very well
# (the finals standard on the sheet: he stood 1.2 s still in his own beat): he looks down at the water, back at the boss, shrugs
t = beat({'P1': A('P1', 'stand_worried', 'fear', look='BOSS', dy=DECK, props=[hold(**SPADE)],
                  act=[{'t': 0.15, 'pose': 'look_down'}, {'t': 0.9, 'pose': 'stand_worried'}, {'t': 1.6, 'pose': 'shrug', 'face': 'worry'}]),
          'BOSS': A('BOSS', 'stand_worried', 'fear', look='P1', dy=DECK)},
         duo('P1', 'BOSS'), [('P1', "Boss... I can't swim very well...")], gaze={'on': 'P1', 'who': ['BOSS']},
         fx=[fx('sweat', 'P1', 0.4)])

# 12. JJ and the sister arrive on the pier and stop: nowhere to run
POS.update(JJ=(3.5, -78.0), SIS=(6.5, -79.0))
t = beat({'JJ': A('JJ', 'angry_fists', 'anger', look='BOSS', dy=DECK, act=[{'t': 0.1, 'pose': 'point_side_happy'}, {'t': 1.0, 'pose': 'angry_fists'}, {'t': 1.8, 'pose': 'cop_stop'}]),   # (standard: 1.4 s still in his beat)
          'SIS': A('SIS', 'hands_on_hips', 'anger', look='BOSS', dy=DECK, act=calm('hands_on_hips', 'angry_fists', 0.1, 4.0, 0.7)),
          'BOSS': A('BOSS', 'stand_worried', 'fear', look='JJ', dy=DECK), 'P1': A('P1', 'stand_worried', 'fear', look='JJ', dy=DECK, props=[hold(**SPADE)])},
         lens('JJ', 'BOSS', d=8.0, side=-50, dy=DECK), [('JJ', 'Nowhere to run now! Give back the spade!', 0.2)],
         gaze={'on': 'JJ', 'who': ['SIS', 'BOSS', 'P1']})
steps(t, 0.6, base='step/wood', gain=-10)

# 12b. the boss holds the spade out over the water: stay back, or it goes swimming
# (the owner, #135: one angle too long; two now: the threat over the water, then JJ)
t = beat({'BOSS': A('BOSS', 'angry_shout_point', 'anger', look='JJ', dy=DECK, act=calm('angry_shout_point', 'stand_worried', 0.0, 3.4, 1.1)),
          'P1': A('P1', 'hold_out_r', 'fear', look='BOSS', dy=DECK, props=[hold(**SPADE)]),
          'JJ': A('JJ', 'angry_fists', 'anger', look='BOSS', dy=DECK)},
         lens('BOSS', 'JJ', d=9.5, side=60, dy=DECK, fov=46), [('BOSS', 'Stay back! Or the spade goes for a swim!')],
         gaze={'on': 'BOSS', 'who': ['P1']}, fx=[fx('sweat', 'P1', 0.5)])
# (action-x x09 №8, in place of «You wouldn't dare!» cut by the editor's map) the sister lifts the duck float off a post of
# the pier and spins it on her finger
POST = [9.5, DECK + 1.6, -80.5]
t = beat({'SIS': A('SIS', 'stand_smile', 'smug', look=(POST[0], POST[2]), dy=DECK, props=[hold('duckring', scale=RING_HAND, t0=0.7, side='Left')],
                   act=[{'t': 0.3, 'pose': 'reach_table'}, {'t': 0.7, 'pose': 'stand_smile', 'face': 'smug'}, {'t': 1.0, 'turn': 40, 'dur': 0.3}, {'t': 1.4, 'turn': -40, 'dur': 0.3}]),
          'JJ': A('JJ', 'angry_fists', 'surprise', look='SIS', dy=DECK)},
         lens('SIS', 'JJ', d=7.6, side=50, dy=DECK), [], gaze=False, dur=2.0,
         props=[prop('duckring', POST, scale=RING, t1=0.7)], fx=[fx('sparkles', 'SIS', 0.8)])
cue(t + 0.7, 'random/pop', -10)
accept(f'hand SIS@{len(S["shots"])}', 'сестра снимает круг со столбика: круг на миг перед лицом')

# 13. the sister, the ring from the post in her left hand, pats it and smiles at JJ
# (#287, the owner 26.11: «резкая дёрганая смена кадра, и круг вдруг меняет позу»: a second ring lay on the planks here
# and she picked it up, then it went to her other hand; it is one ring, in her left hand, from the post to the throw)
t = beat({'SIS': A('SIS', 'stand_smile', 'smug', look='JJ', dy=DECK, act=[{'t': 0.3, 'face': 'calm'}, {'t': 0.6, 'pose': 'hand_on_chest'}, {'t': 1.2, 'pose': 'stand_smile', 'face': 'smug'}],
                   props=[hold('duckring', scale=RING_HAND, side='Left')]),
          'JJ': A('JJ', 'angry_fists', 'anger', look='SIS', dy=DECK)},
         duo('SIS', 'JJ'), [('SIS', 'Hey, JJ... remember this morning?', 0.9)])
accept(f'hand SIS@{len(S["shots"])}', 'сестра держит круг-уточку у себя: в начале плана он у лица')

# 14. JJ, hands up: please don't hit me again!
# (he backs off a step away from her (the engine's move is in the world: -x is away from SIS) and shields himself: an action, not a still pose; the engine's frozen without the knee tremor)
t = beat({'JJ': A('JJ', 'scared_hands_up', 'fear', look='SIS', dy=DECK, act=[{'t': 0.0, 'pose': 'scared_hands_up'}, {'t': 0.7, 'move': [-1.3, 0.45], 'dur': 0.6},
                                                                       {'t': 1.4, 'pose': 'cower', 'face': 'worry'}, {'t': 2.2, 'pose': 'hands_up_small', 'face': 'fear'}]),
          'SIS': A('SIS', 'stand_smile', 'smug', look='JJ', dy=DECK, props=[hold('duckring', scale=RING_HAND, side='Left')])},
         duo('JJ', 'SIS'), [('JJ', "Sis... please don't hit ME again!")], fx=[fx('sweat', 'JJ', 0.3)])

# 15. she winds up: this time I don't miss
t = beat({'SIS': A('SIS', 'wind_up_r', 'anger', look='BOSS', dy=DECK,
                   act=[{'t': 0.0, 'pose': 'wind_up_r'}, {'t': 1.3, 'pose': 'push_hands'}, {'t': 1.7, 'pose': 'point_side_happy'}])},
         lens('SIS', 'BOSS', d=7.5, side=-100, dy=DECK), [('SIS', "This time... I don't miss!", 0.1)],
         # (the coordinator, 26.11, ADR 0018): the ring goes from her hand, wound up, to the boss's chest
         props=[{'kind': 'duckring', 'at': [6.0, DECK + 4.0, -80.5], 'from': 'SIS', 'to': [4.5, DECK + 3.4, -91.0], 'tm': 1.3, 'dur': 1.7, 'arc': 5.0, 'spin': 1080, 'scale': RING}],
         fx=[fx('angry', 'SIS', 0.2)], dur=3.0)
cue(t + 1.9, 'random/bow', -6)
cue(t + 1.3, 'entity/player/attack/sweep5', -4)

# 16. the ring hits the boss square in the chest: he teeters at the edge, arms whirling, and goes over backwards
t = beat({'BOSS': A('BOSS', 'stand_worried', 'fear', look='SIS', dy=DECK,
                    act=[{'t': 0.15, 'pose': 'flinch', 'face': 'surprise'}] + calm('scared_hands_up', 'hands_up_small', 0.4, 1.4, 0.15) +
                        [{'t': 1.45, 'pose': 'fall_back', 'face': 'fear', 'move': [0.0, -9.0], 'dur': 0.6, 'lift': 1.0}])},
         wide('BOSS', [20.0, 6.5, -88.0], [4.0, 3.8, -96.0], 48, shake=0.3, shake_t=0.2),
         [('BOSS', 'No, no, NO!', 0.2)], gaze=False,
         props=[prop('duckring', [4.5, DECK + 3.4, -90.0], to=[3.0, DECK + 0.05, -88.0], tm=0.0, dur=0.35, spin=300, scale=RING)],   # (on the planks: at 0.4 it hung over them)
         fx=[fx('crit', 'BOSS', 0.15), fx('sweat', 'BOSS', 0.5),
             {'type': 'splash', 't': 2.05, 'at': [3.5, 0.3, -106.0], 'count': 30, 'fall': 0}, {'type': 'splash', 't': 2.2, 'at': [3.5, 0.3, -106.0], 'count': 20}])
cue(t + 0.15, 'damage/hit2', -4)
cue(t + 2.05, 'liquid/heavy_splash', -2)
for g in ('slide', 'ground', 'wall', 'sight'):
    accept(f'{g} BOSS@{len(S["shots"])}', 'круг попадает главарю в грудь, он падает спиной с края пирса в воду')
accept(f'wall duckring@{len(S["shots"])}', 'круг отскакивает от главаря на доски')

# 17. the other jumps, the spade flies out of his hand in a high arc...
t = beat({'P1': A('P1', 'shocked_freeze', 'fear', look=(3.5, -104.0), dy=DECK, props=[hold(t1=0.4, **SPADE)],
                  act=[{'t': 0.3, 'pose': 'jolt_startle', 'lift': 0.5}, {'t': 0.8, 'pose': 'scared_hands_up'}])},
         lens('P1', 'JJ', d=8.0, side=-50, dy=DECK), [('P1', 'BOSS! Oh no, the spade!', 0.2)], gaze=False,
         props=[prop('spade_gold', [7.5, DECK + 4.5, -92.0], to=[5.0, DECK + 4.0, -79.0], tm=0.4, dur=1.2, arc=7.0, spin=540, scale=0.035, t0=0.4)])
cue(t + 0.4, 'entity/player/attack/sweep6', -6)
accept(f'wall spade_gold@{len(S["shots"])}', 'лопатка летит над пирсом')

# 18. ...and Mikey, running up at last, catches it: my spade!
POS['MIK'] = (5.0, -76.0)
t = beat({'MIK': A('MIK', 'hands_up_small', 'surprise', look='P1', dy=DECK, at=(5.0, -70.0),
                   act=[{'t': 0.0, 'walk': [list(POS['MIK'])], 'dur': 0.6, 'run': True}, {'t': 0.62, 'pose': 'hold_item_forward', 'face': 'surprise'}, {'t': 1.1, 'pose': 'hold_up_trophy', 'face': 'joy'}],   # (the sheet: held before him the spade covered half his face; he lifts it high)
                   props=[hold(t0=0.85, **SPADE)])},
         lens('MIK', 'P1', d=7.5, side=50, dy=DECK), [('MIK', 'Got it! MY golden spade!', 0.9)], gaze=False,
         props=[prop('spade_gold', [5.0, DECK + 8.0, -77.0], to=[5.0, DECK + 2.6, -76.7], tm=0.0, dur=0.85, scale=0.035, t1=0.85)],   # (#234: into his hands; the sheet: at the chest, not over his head)
         fx=[fx('sparkles', 'MIK', 1.0), fx('hearts', 'MIK', 1.4)])
cue(t + 0.9, 'random/levelup', -12)
accept(f'slide MIK@{len(S["shots"])}', 'Майки вбегает на пирс')
accept(f'wall spade_gold@{len(S["shots"])}', 'лопатка падает Майки в руки')
accept('wall P1@19', 'разбойник прижимает лопатку к себе на бегу')

# 19. the second bandit looks at the water, at them, at the water: wait for me, boss! a jump and a splash
t = beat({'P1': A('P1', 'stand_worried', 'fear', look='JJ', dy=DECK,
                  act=[{'t': 0.2, 'turn': 0, 'dur': 0.3}, {'t': 0.45, 'pose': 'look_down'}, {'t': 0.8, 'pose': 'wind_up_r', 'face': 'shout'},   # (the sheet: he stood with his arms down before the jump)
                       {'t': 1.2, 'pose': 'fall_forward', 'move': [0.0, -9.0], 'dur': 0.7, 'lift': 2.0}])},
         wide('P1', [20.0, 6.0, -86.0], [6.0, 3.8, -95.0], 48),
         [('P1', 'Wait for me, boss! Cannonball!', 0.2)], gaze=False,
         fx=[{'type': 'splash', 't': 1.9, 'at': [6.5, 0.3, -104.0], 'count': 30, 'fall': 0}])
cue(t + 1.9, 'liquid/splash', -2)
for g in ('slide', 'ground', 'wall', 'sight'):
    accept(f'{g} P1@{len(S["shots"])}', 'разбойник прыгает с конца пирса в воду')

# 20. far out: two heads in the water, paddling away; the boss shakes his fist
t = beat({'BOSSW': A('BOSSW', 'angry_fists', 'anger', at=(2.0, -118.0), look=(5.0, -90.0), dy=-1.9, act=calm('angry_fists', 'angry_shout_point', 0.0, 3.0, 0.5)),
          'P1': A('P1', 'stand_worried', 'fear', at=(7.0, -121.0), look=(2.0, -118.0), dy=-1.9)},
         wide('BOSSW', [5.0, 9.0, -97.0], [4.0, 0.5, -119.0], 46),
         [('BOSSW', "This isn't over! You hear me?!", 0.2)], gaze=False,
         fx=[{'type': 'splash', 't': 0.1, 'at': [2.0, 0.3, -118.0], 'count': 8}, {'type': 'splash', 't': 1.1, 'at': [7.0, 0.3, -121.0], 'count': 8}])
cue(t + 0.3, 'liquid/swim1', -10)
for w in ('BOSSW', 'P1'):
    for g in ('ground', 'wall'):
        accept(f'{g} {w}@{len(S["shots"])}', 'разбойники в море по шею (вода из блоков)')

# 20b. JJ, looking out at them: a shark with no fin
t = beat({'JJ': A('JJ', 'point_side_happy', 'laugh', look='SIS', dy=DECK, act=calm('point_side_happy', 'laugh_bend', 0.0, 4.0, 0.6)),
          'SIS': A('SIS', 'laugh_bend', 'laugh', look='JJ', dy=DECK, act=calm('laugh_bend', 'point_laugh', 0.0, 4.0, 0.5))},
         duo('JJ', 'SIS'), [('JJ', 'Look, sis! A shark with no fin!')], gaze={'on': 'JJ', 'who': ['SIS']})

# 21. on the pier: the three, the spade, bullseye
POS.update(JJ=(3.0, -80.0), SIS=(6.0, -81.0), MIK=(1.0, -76.5))
t = beat({'SIS': A('SIS', 'proud_hands_hips', 'smug', look='JJ', dy=DECK, act=[{'t': 0.05, 'pose': 'jump_joy', 'face': 'laugh', 'lift': 0.6, 'dur': 0.4}, {'t': 0.6, 'pose': 'fist_pump'}, {'t': 1.1, 'pose': 'proud_hands_hips', 'face': 'smug'}] + calm('proud_hands_hips', 'proud_chest_out', 1.6, 3.0, 0.8)),   # (standard: 1.2 s still in her beat)
          'JJ': A('JJ', 'laugh_bend', 'laugh', look='SIS', dy=DECK, act=calm('laugh_bend', 'point_side_happy', 0.0, 3.0, 0.5)),
          'MIK': A('MIK', 'hold_item_forward', 'joy', look='SIS', dy=DECK, props=[hold(**SPADE)])},
         duo('SIS', 'JJ', d=9.5, fov=46), [('SIS', 'Bullseye!', 0.2), ('JJ', 'Sis, that was AWESOME!')],
         gaze=False, fx=[fx('sparkles', 'SIS', 0.3)])

# 22. Mikey hugs his spade
talk('MIK', 'You are never leaving my hand again, golden spade!', 'JJ', 'hold_item_forward', 'love', side=-56,
     act=[{'t': 0.0, 'pose': 'hold_item_forward'}, {'t': 0.4, 'pose': 'hug_tight'}, {'t': 1.4, 'pose': 'hold_up_trophy', 'face': 'joy'}, {'t': 2.3, 'pose': 'hug_tight', 'face': 'love'}],   # (standard: 2.1 s still in his own beat)
     others={'JJ': A('JJ', 'stand_smile', 'joy', look='MIK', dy=DECK), 'SIS': A('SIS', 'stand_smile', 'joy', look='MIK', dy=DECK)},
     fx_=[fx('hearts', 'MIK', 0.3)])
sh = S['shots'][-1]
sh['actors']['MIK']['place'].append(DECK)
sh['actors']['MIK']['props'] = [hold(**SPADE)]
sh['cam']['eye'][1] += DECK
sh['cam']['look'][1] += DECK

# 23. the sister: come on, the host is waiting for us
POS.update(JJ=(3.0, -80.0), SIS=(6.0, -81.0))
# (action-x x09 №12, in place of «Come on, boys!..» cut by the editor's map)
POS.update(MIK=(1.0, -78.0))
# (the sheet: they walked out of the frame and the last frame was an empty pier): a few steps, still in the frame
t = beat({'SIS': A('SIS', 'hold_up_trophy', 'laugh', look='JJ', dy=DECK, act=[{'t': 1.4, 'walk': [[6.0, -72.0]], 'dur': 1.6}]),
          'JJ': A('JJ', 'hands_up_small', 'laugh', look='SIS', dy=DECK, act=[{'t': 0.2, 'pose': 'point_side_happy'}, {'t': 1.45, 'walk': [[3.0, -71.5]], 'dur': 1.6}]),
          'MIK': A('MIK', 'hold_item_forward', 'love', look='JJ', dy=DECK, props=[hold(**SPADE)],
                   act=[{'t': 0.6, 'pose': 'hug_tight'}, {'t': 1.0, 'pose': 'hold_item_forward'}, {'t': 1.5, 'walk': [[1.0, -70.0]], 'dur': 1.6}])},
         wide('SIS', [4.0, DECK + 4.5, -54.0], [4.0, DECK + 3.0, -76.0], 44), [], gaze=False, dur=3.2,   # (the sheet: from the pier's end they walked into the lens; from the shore they come towards us, faces seen)
         fx=[fx('sparkles', 'SIS', 0.2), fx('hearts', 'MIK', 0.7)])
cue(t + 0.7, 'random/orb', -10)
for k in range(5):
    cue(t + 1.5 + 0.3 * k, f'step/wood{1 + k % 6}', -10)
for w in ('JJ', 'SIS', 'MIK'):
    accept(f'slide {w}@{len(S["shots"])}', 'трое уходят по пирсу к берегу')

turn_toward(0)
accept('slide P1@11', 'разбойник переминается на месте')
accept('slide BOSS@11', 'главарь переминается на месте')
for k, w in ((5, 'MIK'),):
    S['shots'][k - 1]['actors'][w].setdefault('act', []).extend(shake(0.05, S['shots'][k - 1]['dur'] - 0.1, 0.8))
S['shots'][11]['actors']['P1'].setdefault('act', []).extend(sway(0.05, S['shots'][11]['dur']))   # he shifts his weight as he waits
for k in (8, 13, 14, 22):   # the longest shots he stands in: a breath of the body as well
    S['shots'][k - 1]['actors']['P1'].setdefault('act', []).extend(shake(0.4, S['shots'][k - 1]['dur'] - 0.5, 0.6))
accept('slide P1@8', 'разбойник переминается на месте')
S['shots'][6]['actors']['SIS'].setdefault('act', []).extend(sway(0.05, S['shots'][6]['dur']))
for k in (16, 18):
    accept(f'wall SIS@{k}', 'сестра держит круг у себя, на миг касается его')
accept('wall P1@20', 'разбойник на бегу прижимает лопатку к себе')
finish()
