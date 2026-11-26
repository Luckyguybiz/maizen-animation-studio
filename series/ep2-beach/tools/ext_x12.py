"""x12 «Тяжёлый сундук» (between x10 and part8s; script: series/ep2-beach/script/x12-gag.md, the scriptwriter, 25.11): the
sister pays for the watermelon with her prize, but the chest will not move. They pull, JJ lifts it and falls under it,
Mikey pushes with his shell and sinks into the sand; Mikey's lever of the golden spade throws Mikey himself over the
stage; the duck float becomes a sled: up the sand hill, back down on JJ, up again, over and away; under the volleyball
net JJ is left hanging; the sled runs over the wet boss on the beach and stops at the snack stand, where the host has
just made it behind his counter. Nearly without words: the standard's speech norms (speech, silence, words a minute)
are not met on purpose (the coordinator's order: the film grows by action, not talk).
"""
from ext_lib import *

part('x12')
ST = (75.0, 61.0)                     # the stage (part678.py), its top 1 block up
Y = STAGE_Y
C0 = (78.0, 45.0)                     # the chest on the sand before the stage (where the host set it down after x10)
H = (75.0, 25.0)                      # the sand hill of x08
HS, TOP = 1.0, 7.5
HILL = prop('heap', [H[0], 0, H[1]], scale=HS)
NET = (10.0, 6.0)                     # a volleyball net set up on the beach on the way (a prop: the world's net is far west)
BW = (-60.0, -6.0)                    # the wet boss on the sand by the water
SX, SZ = -165.0, 14.0                 # the snack stand: the seller behind the counter (part8s)
CHEST_S, RING_S = 0.5, 0.09
POS.update(SIS=(C0[0] - 2.5, C0[1] - 2.0), JJ=(C0[0] - 5.5, C0[1] - 1.5), MIK=(C0[0] + 3.0, C0[1] - 2.5), HOST=(ST[0] + 5.0, ST[1]))
prefer(lambda e: e[2])                # the lens on the sea side, the stage behind the heroes
SPADE = [hold('spade_gold', scale=0.03)]
MEGA = [hold('megaphone', scale=0.3)]


def chest(at, **kw):
    return prop('prize', [at[0], at[1] if len(at) > 2 else 0, at[-1]], scale=CHEST_S, **kw)


def sled(a, b=None, tm=0.0, dur=1.0, y0=0.0, y1=None, **kw):
    """the duck float with the chest sitting in it, from a to b (studs [x, z])"""
    y1 = y0 if y1 is None else y1
    kw.setdefault('yaw', yaw_to(a, b) + 90 if b is not None and abs(b[1] - a[1]) > abs(b[0] - a[0]) else 0)
    if b is None:
        return [prop('duckring', [a[0], y0, a[1]], scale=RING_S, **kw), prop('prize', [a[0], y0 + 0.6, a[1]], scale=CHEST_S, **kw)]
    return [prop('duckring', [a[0], y0, a[1]], to=[b[0], y1, b[1]], tm=tm, dur=dur, scale=RING_S, **kw),
            prop('prize', [a[0], y0 + 0.6, a[1]], to=[b[0], y1 + 0.6, b[1]], tm=tm, dur=dur, scale=CHEST_S, **kw)]


def sand(t, n=3, gain=-10):
    steps(t, 0.3 * n, gain=gain)


# ================================================================ А. the chest will not move
# 1. wide: before the stage, the chest on the sand; the sister hops down and waves «this way», the boys follow
t = beat({'SIS': A('SIS', 'run_happy', 'joy', at=(C0[0] - 1.0, C0[1] + 2.5), look=(C0[0] - 20, C0[1] - 15),
                   act=[{'t': 0.0, 'lift': 0.8, 'dur': 0.5}, {'t': 0.5, 'walk': [list(POS['SIS'])], 'dur': 0.8}, {'t': 1.4, 'pose': 'wave_hi'}]),
          'JJ': A('JJ', 'stand_smile', 'joy', at=(C0[0] - 6.0, C0[1] + 3.0), look='SIS', act=[{'t': 0.6, 'walk': [list(POS['JJ'])], 'dur': 1.2}]),
          'MIK': A('MIK', 'stand_smile', 'joy', at=(C0[0] + 4.0, C0[1] + 2.0), look='SIS', props=SPADE, act=[{'t': 0.8, 'walk': [list(POS['MIK'])], 'dur': 1.2}]),
          'HOST': A('HOST', 'stand_smile', 'joy', look=C0, dy=Y, props=MEGA)},
         wide('SIS', [C0[0] - 6, 7.5, C0[1] - 20], [C0[0] - 1, 3.0, C0[1] + 3], 50, move='push', amt=0.1),
         [('SIS', 'Watermelon time!', 0.6)], gaze=False, establish=True, props=[chest(C0)], dur=2.6)
sand(t + 0.5, 4)
for w in ('SIS', 'JJ', 'MIK'):
    accept(f'slide {w}@1', 'спускаются со сцены на песок')
accept('ground SIS@1', 'сестра спрыгивает со сцены')

# 2. she stops, looks back at the chest: an idea (she pays with it); behind her the host slaps his hat and runs off
t = beat({'SIS': A('SIS', 'head_tilt_curious', 'surprise', look=C0, act=[{'t': 0.6, 'pose': 'point_side_happy', 'face': 'joy'}]),
          'HOST': A('HOST', 'shocked_freeze', 'surprise', at=(C0[0] + 7.0, C0[1] + 2.5), look=(SX, SZ),
                    act=[{'t': 0.5, 'pose': 'hands_up_small'}, {'t': 0.9, 'walk': [[C0[0] - 8.0, C0[1] - 6.0]], 'dur': 1.1, 'run': True}])},
         lens('SIS', C0, d=8.0, side=40), [], gaze=False, dur=2.0, props=[chest(C0)],
         fx=[fx('emote', 'SIS', 0.5, icon='idea', dur=0.9)])
cue(t + 0.5, 'note/pling', -6)
accept('slide HOST@2', 'ведущий срывается бежать к ларьку')
accept('wall HOST@2', 'ведущий пробегает мимо сундука')

# 3. she grabs the chest with both hands and pulls: her feet run on the spot, the chest does not budge
CS = (C0[0] - 2.2, C0[1])
t = beat({'SIS': A('SIS', 'pull_back', 'anger', at=CS, look=C0, act=busy('pull_back', 'push_hands', 0.0, 2.5, 0.25))},
         wide('SIS', [C0[0] - 4.0, 4.5, C0[1] - 8.0], [C0[0] - 1.0, 2.2, C0[1]], 46), [], gaze=False, dur=2.5, props=[chest(C0)],
         fx=[fx('dust', 'SIS', 0.2), fx('dust', 'SIS', 1.0), fx('dust', 'SIS', 1.8), fx('sweat', 'SIS', 1.2)])
sand(t, 7, -8)

# 4. her face: angry, sweating: why won't you MOVE
POS['SIS'] = CS
talk('SIS', "Why... won't... you... MOVE?!", 'JJ', 'angry_fists', 'shout', alt='stand_worried', d=7.0, side=50,
     act=[{'t': 0.0, 'pose': 'pull_back'}, {'t': 0.8, 'pose': 'angry_fists', 'lift': 0.4, 'dur': 0.3}, {'t': 1.5, 'pose': 'push_hands'},
          {'t': 2.3, 'pose': 'angry_shout_point', 'lift': 0.4, 'dur': 0.3}, {'t': 3.1, 'pose': 'angry_fists'}],
     fx_=[fx('sweat', 'SIS', 0.2), fx('angry', 'SIS', 0.8)], props=[chest(C0)])

# 5. JJ moves her aside with his palm, chest out
POS['JJ'] = (C0[0] - 3.5, C0[1] - 2.2)
t = beat({'JJ': A('JJ', 'push_hands', 'smug', look='SIS', act=[{'t': 0.5, 'pose': 'proud_chest_out'}]),
          'SIS': A('SIS', 'stand_worried', 'surprise', look='JJ', act=[{'t': 0.2, 'move': [0.0, -1.5], 'dur': 0.4}, {'t': 0.7, 'pose': 'arms_crossed'}])},
         two('JJ', 'SIS', lean=0.2), [], gaze=False, dur=2.0, props=[chest(C0)])
cue(t + 0.3, 'step/cloth1', -8)
accept('slide SIS@5', 'JJ отодвигает сестру в сторону')

# 6. JJ yanks the chest up a hand off the sand, sways back, forward... and falls on his back, the chest on his belly
JL = (C0[0] - 4.5, C0[1])
t = beat({'JJ': A('JJ', 'pull_back', 'anger', at=(C0[0] - 2.2, C0[1]), look=C0,
                  act=[{'t': 0.3, 'pose': 'hold_item_forward', 'lift': 0.2}, {'t': 1.0, 'pose': 'pull_back'}, {'t': 1.5, 'pose': 'fall_back', 'face': 'dizzy', 'move': [-2.3, 0.0], 'dur': 0.4}])},
         wide('JJ', [C0[0] - 4.0, 5.0, C0[1] - 9.0], [C0[0] - 2.0, 2.0, C0[1]], 46), [], gaze=False, dur=2.5,
         props=[prop('prize', [C0[0], 0, C0[1]], to=[C0[0], 1.0, C0[1]], tm=0.3, dur=0.3, scale=CHEST_S, t1=1.5),
                prop('prize', [C0[0], 1.0, C0[1]], to=[JL[0] + 1.4, 0.8, JL[1]], tm=1.5, dur=0.4, scale=CHEST_S, t0=1.5)],
         fx=[fx('sweat', 'JJ', 0.6), fx('dust', 'JJ', 1.9)])
cue(t + 1.9, 'damage/fallsmall', -4)
for g in ('slide', 'wall', 'ground'):
    accept(f'{g} JJ@6', 'JJ падает на спину, сундук у него на животе')
accept('wall prize@6', 'сундук падает на JJ')

# (vanish-fix 27.11 put the sister back where JJ had moved her aside, right between the lens and him: she covered the
# hero of the shot): she is out of this lens, aside
accept('vanish SIS@6', 'JJ отодвинул сестру в сторону, она вне этого объектива: на своём месте она закрывала JJ')

# 7. under the chest, stars round his head: a little help?
UNDER = [prop('prize', [JL[0] + 1.4, 0.8, JL[1]], scale=CHEST_S)]   # (on his belly: at 1.2 it hung over him, float)
t = beat({'JJ': A('JJ', 'lying_back', 'dizzy', at=JL, look=(JL[0], JL[1] - 10))},
         wide('JJ', [JL[0] - 4.5, 4.5, JL[1] - 4.0], [JL[0] - 0.5, 0.8, JL[1]], 44), [('JJ', 'A little help?', 0.3)], gaze=False, dur=1.6,
         props=UNDER, fx=[fx('dizzy', 'JJ', 0.1)])
for g in ('wall', 'ground'):
    accept(f'{g} JJ@7', 'JJ лежит под сундуком')

# 8. Mikey puts his shell to the chest and pushes backwards: the chest stays, Mikey digs himself into the sand to the knees
MK = (C0[0] + 2.3, C0[1])
t = beat({'MIK': A('MIK', 'push_hands', 'anger', at=MK, yaw=yaw_to(MK, (MK[0] + 5, MK[1])), props=SPADE,
                   act=[{'t': 1.3, 'pose': 'shocked_freeze', 'face': 'surprise'}]),
          'JJ': A('JJ', 'stand_worried', 'joy', at=(C0[0] - 3.0, C0[1] - 3.0), look='MIK')},
         wide('MIK', [MK[0] + 5.0, 4.0, MK[1] - 7.0], [MK[0], 1.8, MK[1]], 46), [], gaze=False, dur=2.5,
         props=[chest(C0), prop('mound', [MK[0], -1.8, MK[1]], to=[MK[0], -0.6, MK[1]], tm=0.3, dur=1.2, scale=0.4)],
         fx=[fx('crumbs', 'MIK', 0.2, tex='sand'), fx('crumbs', 'MIK', 0.8, tex='sand'), fx('sweat', 'MIK', 1.4)])
sand(t, 6, -8)
accept('wall mound@8', 'песок поднимается вокруг ног Майки')
accept('wall MIK@8', 'Майки зарывается в песок по колено')

# 9. (the owner #300: «вообще не правильная сценка») the sister and JJ pull Mikey out like a turnip: Mikey sits in the
# sand to the knees, JJ pulls him by the hands, the sister pulls JJ by the waist; a tug, a tug... pop! Mikey flies out
# onto them and all three fall in a heap. The lens from the side of the line, so the chain of three reads
P1, P2 = (MK[0] + 1.7, MK[1]), (MK[0] + 3.3, MK[1])
t = beat({'MIK': A('MIK', 'hands_up_small', 'worry', at=MK, yaw=yaw_to(MK, P1), props=SPADE,
                   act=[{'t': 0.4, 'lift': 0.12}, {'t': 0.75, 'lift': 0.12},
                        {'t': 1.0, 'pose': 'fall_forward', 'face': 'surprise', 'move': [1.8, 0.0], 'dur': 0.45, 'lift': 0.9},
                        {'t': 1.6, 'pose': 'sit_dizzy', 'face': 'dizzy'}]),
          'SIS': A('SIS', 'pull_back', 'anger', at=P2, look=MK,
                   act=[{'t': 0.4, 'lift': 0.1}, {'t': 0.75, 'lift': 0.1},
                        {'t': 1.0, 'pose': 'fall_back', 'move': [1.3, 0.0], 'dur': 0.4}, {'t': 1.6, 'pose': 'sit_dizzy', 'face': 'laugh'}]),
          'JJ': A('JJ', 'pull_back', 'anger', at=P1, look=MK,
                  act=[{'t': 0.4, 'lift': 0.1}, {'t': 0.75, 'lift': 0.1},
                       {'t': 1.0, 'pose': 'fall_back', 'move': [1.3, 0.0], 'dur': 0.4}, {'t': 1.6, 'pose': 'sit_dizzy', 'face': 'laugh'}])},
         wide('JJ', [P1[0] + 0.2, 3.2, MK[1] - 6.5], [P1[0] + 0.2, 1.7, MK[1]], 56), [], gaze=False, dur=2.5,
         props=[chest(C0), prop('mound', [MK[0], -0.15, MK[1]], scale=0.4)],
         fx=[fx('crumbs', 'MIK', 1.0, tex='sand'), fx('poof', 'MIK', 1.0), fx('dust', 'SIS', 1.4), fx('dust', 'JJ', 1.4)])
cue(t + 0.4, 'block/sand/sand3', -10)
cue(t + 0.75, 'block/sand/sand4', -10)
cue(t + 1.0, 'random/pop', -4)
cue(t + 1.4, 'damage/fallsmall', -8)
for w in ('MIK', 'SIS', 'JJ'):
    for g in ('slide', 'wall', 'ground'):
        accept(f'{g} {w}@9', 'трое выдёргивают Майки и валятся кучей')
accept('wall mound@9', 'Майки сидит в песке по колено')
KEEP_LENS.add(len(S['shots']))

# ================================================================ Б. the lever
# 10. Mikey: an idea; he raises the golden spade, a glint
POS['MIK'] = (C0[0] + 3.0, C0[1] - 2.5)
t = beat({'MIK': A('MIK', 'head_tilt_curious', 'joy', look=C0, props=SPADE, act=[{'t': 0.6, 'pose': 'hold_up_trophy'}])},
         lens('MIK', C0, d=7.6, side=45), [], gaze=False, dur=2.0, props=[chest(C0)],
         fx=[fx('emote', 'MIK', 0.2, icon='idea', dur=0.8), fx('sparkles', 'MIK', 0.8)])
cue(t + 0.8, 'random/orb', -6)

# 11. he puts the spade under the chest, a little heap of sand under its handle: a lever; the sister and JJ nod
LEV = prop('spade_gold', [C0[0] + 2.6, 0.6, C0[1]], scale=0.06, yaw=90)
PIV = prop('heap', [C0[0] + 2.6, 0, C0[1]], scale=0.15)
t = beat({'MIK': A('MIK', 'reach_table', 'joy', at=(C0[0] + 4.5, C0[1] - 1.0), look=C0, act=[{'t': 1.4, 'pose': 'proud_hands_hips'}]),
          'SIS': A('SIS', 'stand_smile', 'joy', at=(C0[0] - 1.5, C0[1] - 4.5), look='MIK', act=[{'t': 1.5, 'pose': 'head_tilt_curious'}]),
          'JJ': A('JJ', 'stand_smile', 'joy', at=(C0[0] - 4.0, C0[1] - 4.0), look='MIK', act=[{'t': 1.6, 'pose': 'stand_smile', 'lift': 0.15}])},
         wide('MIK', [C0[0] + 1.0, 6.0, C0[1] - 13.0], [C0[0] + 1.0, 1.5, C0[1]], 48), [], gaze=False, dur=2.5,
         props=[chest(C0), dict(PIV, t0=0.4), dict(LEV, t0=0.8)], fx=[fx('crumbs', 'MIK', 0.4, tex='sand')])
cue(t + 0.8, 'block/sand/sand4', -8)

# 12. low: a run-up of three steps and a jump onto the end of the handle
LE = (C0[0] + 4.6, C0[1])
t = beat({'MIK': A('MIK', 'run_happy', 'joy', at=(LE[0] + 8.0, LE[1]), look=LE,
                   act=[{'t': 0.0, 'walk': [list(LE)], 'dur': 1.2, 'run': True}, {'t': 1.2, 'pose': 'jump_joy', 'lift': 1.5, 'dur': 0.6}])},
         wide('MIK', [LE[0] + 2.0, 1.2, LE[1] - 7.0], [LE[0] + 2.0, 3.0, LE[1]], 52), [], gaze=False, dur=2.0,
         props=[chest(C0), PIV, LEV])
sand(t, 4, -8)
accept('slide MIK@12', 'Майки разбегается по песку')
accept('ground MIK@12', 'Майки прыгает на рычаг')

# 13. wide: the chest does not move, the spade snaps back, and Mikey flies off over the arch of the stage
FLY = (C0[0] - 6.0, ST[1] + 6.0)
t = beat({'MIK': A('MIK', 'arms_up', 'surprise', at=LE, look=FLY,
                   act=[{'t': 0.3, 'pose': 'scared_hands_up', 'face': 'shout', 'move': [FLY[0] - LE[0], FLY[1] - LE[1]], 'dur': 2.0, 'lift': 14.0, 'ease': 'linear'}])},   # (the sheet 26.11: eased out the flight topped at 0.4 s and was down by the middle: an even arc, the top at the middle)
         wide('MIK', [C0[0] + 30.0, 9.0, C0[1] + 6.0], [C0[0] - 2.0, 9.0, C0[1] + 10.0], 58), [('MIK', 'Wrong waaay!', 0.4)], gaze=False, dur=2.5,
         props=[chest(C0), PIV, prop('spade_gold', [C0[0] + 2.6, 0.6, C0[1]], to=[C0[0] + 2.6, 2.2, C0[1]], tm=0.25, dur=0.15, scale=0.06, yaw=90, spin=40)],
         fx=[fx('poof', 'MIK', 0.3)], back=True)
cue(t + 0.3, 'random/bow', -4)
for g in ('slide', 'wall', 'ground', 'sight', 'hand'):
    accept(f'{g} MIK@13', 'рычаг подбрасывает Майки над аркой сцены, он машет руками в полёте')

# 14. close: the two heads follow the arc up and down; at the landing both screw up their eyes
t = beat({'SIS': A('SIS', 'look_up', 'surprise', at=(C0[0] - 1.5, C0[1] - 4.5), look=FLY, act=[{'t': 0.9, 'pose': 'look_left', 'face': 'closed'}]),
          'JJ': A('JJ', 'look_up', 'surprise', at=(C0[0] - 3.6, C0[1] - 4.2), look=FLY, act=[{'t': 0.9, 'pose': 'look_left', 'face': 'closed'}])},
         two('SIS', 'JJ', d=8.0, lean=0.0, flip=True), [], gaze=False, dur=1.5)
cue(t + 1.0, 'damage/fallsmall', -10)

# 15. Mikey stuck head first in a heap of sand, shell and legs out, legs kicking; he crawls out with a bucket on his head
HP = (C0[0] - 6.0, C0[1] + 3.0)
t = beat({'MIK': A('MIK', 'fall_forward', 'dizzy', at=HP, look=(HP[0], HP[1] - 6), dy=-1.6,
                   act=busy('fall_forward', 'flinch', 0.0, 1.0, 0.25) + [{'t': 1.1, 'pose': 'sit_dizzy', 'face': 'dizzy', 'lift': 1.4, 'dur': 0.4, 'move': [0.0, -3.0]}])},
         wide('MIK', [HP[0] + 2.0, 4.0, HP[1] - 8.0], [HP[0], 1.5, HP[1]], 46), [], gaze=False, dur=2.0,
         props=[prop('heap', [HP[0], 0, HP[1]], scale=0.35)], fx=[fx('crumbs', 'MIK', 0.1, tex='sand'), fx('poof', 'MIK', 1.1), fx('dizzy', 'MIK', 1.4)])
cue(t + 0.05, 'damage/fallsmall', -4)
cue(t + 1.1, 'random/pop', -6)
for g in ('wall', 'ground', 'sight'):
    accept(f'{g} MIK@15', 'Майки воткнулся головой в кучу песка и вылезает')

# ================================================================ В. the duck sled
# 16. the sister sees the duck float by the stage: sparks, a sly smile
RING0 = (80.0, C0[1] + 2.5)                  # between the field's rope posts (blocks x 30 and 33)
POS['SIS'] = (C0[0] - 1.5, C0[1] - 2.0)
t = beat({'SIS': A('SIS', 'head_tilt_curious', 'smug', look=RING0, act=[{'t': 0.7, 'pose': 'point_side_happy'}])},
         lens('SIS', RING0, d=7.6, side=-40), [], gaze=False, dur=2.0, props=[chest(C0), prop('duckring', [RING0[0], 0, RING0[1]], scale=RING_S)],
         fx=[fx('sparkles', 'SIS', 0.5)])
cue(t + 0.5, 'note/pling', -6)

# 17. the three shove the chest into the float: the float squashes flat and springs back, the chest sits in it like a nest
# (the engine's rule bodies, the coordinator 27.11: Mikey's arm in the sister 1.9 s: 1.6-1.7 apart, less than a body with
# its arms): 2.3 apart
POS.update(JJ=(C0[0] - 2.5, C0[1] + 1.1), SIS=(C0[0] - 2.4, C0[1] - 1.2), MIK=(C0[0] - 2.2, C0[1] - 3.5))
t = beat({w: A(w, 'push_hands', 'anger', look=RING0, act=busy('push_hands', 'pull_back', 0.0, 1.6, 0.3) + [{'t': 1.7, 'pose': 'hands_up_small', 'face': 'joy'}], **({'props': SPADE} if w == 'MIK' else {}))
          for w in ('JJ', 'SIS', 'MIK')},
         wide('MIK', [C0[0] + 1.0, 6.0, C0[1] - 13.0], [C0[0] + 1.0, 1.5, C0[1] + 2.0], 50), [], gaze=False, dur=2.5,
         props=[prop('prize', [C0[0], 0, C0[1]], to=[RING0[0], 0.6, RING0[1]], tm=0.3, dur=1.0, scale=CHEST_S),
                prop('duckring', [RING0[0], 0, RING0[1]], scale=RING_S)],
         fx=[fx('poof', 'SIS', 1.35)])
cue(t + 1.35, 'random/pop', -4)
accept('wall prize@17', 'сундук въезжает в круг')

# 18. wide: JJ and the sister push from behind, Mikey pulls in front by the duck's beak, walking backwards; a furrow behind
A0, A1 = RING0, (RING0[0], H[1] + 12.0)
D = (A1[0] - A0[0], A1[1] - A0[1])
t = beat({'JJ': A('JJ', 'push_hands', 'anger', at=(A0[0] - 1.6, A0[1] + 3.0), look=A1, act=[{'t': 0.0, 'move': list(D), 'dur': 2.4}]),
          'SIS': A('SIS', 'push_hands', 'anger', at=(A0[0] + 1.6, A0[1] + 3.0), look=A1, act=[{'t': 0.0, 'move': list(D), 'dur': 2.4}]),
          'MIK': A('MIK', 'pull_back', 'joy', at=(A0[0], A0[1] - 3.6), look=A0, act=[{'t': 0.0, 'move': list(D), 'dur': 2.4}])},
         wide('SIS', [A0[0] + 14.0, 6.0, A0[1] - 8.0], [A0[0] - 1.0, 1.5, A0[1] - 4.0], 50), [], gaze=False, dur=2.5,
         props=sled(A0, A1, 0.0, 2.4), fx=[fx('dust', 'JJ', 0.5), fx('dust', 'SIS', 1.5)])
sand(t, 7, -8)
for w in ('JJ', 'SIS', 'MIK'):
    for g in ('slide', 'wall'):
        accept(f'{g} {w}@18', 'толкают сани по песку')

# 19. close: Mikey looks at his friends, not at the hill rising behind him
POS['MIK'] = (A1[0], A1[1] - 3.6)
POS.update(JJ=(A1[0] - 1.6, A1[1] + 3.0), SIS=(A1[0] + 1.6, A1[1] + 3.0))
# (the standard's empty: no body action: he walks backwards pulling the beak, the steps heard)
t = beat({'MIK': A('MIK', 'push_hands', 'joy', look='JJ', act=[{'t': 0.1, 'move': [0.0, -1.2], 'dur': 1.2}, {'t': 0.4, 'pose': 'head_tilt_curious'}, {'t': 0.9, 'pose': 'push_hands'}])},
         lens('MIK', 'JJ', d=7.0, side=35), [], gaze=False, dur=1.5, props=sled(A1) + [HILL])
steps(t + 0.1, 1.2, gain=-12)
accept(f'slide MIK@{len(S["shots"])}', 'Майки пятится по песку, тянет сани за клюв')
cue(t + 0.4, 'block/sand/sand5', -8)

# 20. wide: they push the sled up the hill; along its foot the host races past, his hat in his hand
# (the engine's rule through, the coordinator 27.11: Mikey, walking backwards before the sled, went into the hill, and the
# host ran straight through it: the engine takes no body up a slope): they push the sled to the hill's foot, Mikey's back
# at its edge (the hill 12.5 studs across), and the host runs round the hill's near side
HF = (80.0, H[1] + 10.3)
D = (HF[0] - A1[0], HF[1] - A1[1])
t = beat({'JJ': A('JJ', 'push_hands', 'anger', look=HF, act=[{'t': 0.0, 'move': list(D), 'dur': 2.4}]),
          'SIS': A('SIS', 'push_hands', 'anger', look=HF, act=[{'t': 0.0, 'move': list(D), 'dur': 2.4}]),
          'MIK': A('MIK', 'pull_back', 'joy', look='JJ', act=[{'t': 0.0, 'move': list(D), 'dur': 2.4}]),
          'HOST': A('HOST', 'run_scared', 'fear', at=(H[0] + 22.0, H[1] + 2.0), look=(H[0] - 30.0, H[1] + 2.0),
                    act=[{'t': 0.2, 'walk': [[H[0] + 8.0, H[1] - 7.6], [H[0] - 8.0, H[1] - 7.6], [H[0] - 26.0, H[1] + 2.0]], 'dur': 2.2, 'run': True}])},
         wide('SIS', [H[0] + 20.0, 9.0, H[1] - 6.0], [H[0] + 1.0, 3.0, H[1] + 6.0], 56), [], gaze=False, dur=2.5,
         props=sled(A1, HF, 0.0, 2.4) + [HILL])
sand(t, 7, -8)
for w in ('JJ', 'SIS', 'MIK', 'HOST'):
    for g in ('slide', 'wall'):
        accept(f'{g} {w}@20', 'толкают сани к горе, ведущий бежит мимо')

# 21. close: near the top JJ lets go with one hand to wipe his brow
POS.update(JJ=(HF[0] - 1.6, HF[1] + 3.0), SIS=(HF[0] + 1.6, HF[1] + 3.0), MIK=(HF[0], HF[1] - 3.6))
t = beat({'JJ': A('JJ', 'push_hands', 'worry', look=HF, act=[{'t': 0.6, 'pose': 'hand_on_chest', 'face': 'calm'}])},
         wide('JJ', [POS['JJ'][0] + 7.0, 4.5, POS['JJ'][1] + 2.0], [POS['JJ'][0], 3.9, POS['JJ'][1]], 42), [], gaze=False, dur=2.0, props=sled(HF) + [HILL], fx=[fx('sweat', 'JJ', 0.5)])
cue(t + 0.6, 'random/fizz', -14)

# 22. wide: the sled slides back: the sister jumps aside, JJ goes down under it face first, Mikey dragged by the beak
# (the owner #299: «не понятно что происходит»: the side lens from afar and above hid JJ behind the sled; now the lens
# stands low at the foot, the sled slides at it with the hill behind, JJ flat under it, the sister leaps aside)
BK = (HF[0] + 1.0, HF[1] + 10.0)
t = beat({'SIS': A('SIS', 'push_hands', 'surprise', look=HF, act=[{'t': 0.3, 'pose': 'jolt_startle', 'move': [3.0, 0.0], 'dur': 0.4, 'lift': 0.6}]),
          'JJ': A('JJ', 'push_hands', 'surprise', look=HF, act=[{'t': 0.4, 'pose': 'lying_face_down', 'face': 'dizzy', 'move': [1.0, 7.0], 'dur': 1.2}]),
          'MIK': A('MIK', 'pull_back', 'surprise', look=HF, act=[{'t': 0.3, 'pose': 'fall_forward', 'move': [1.0, 9.5], 'dur': 1.4}])},
         wide('JJ', [HF[0] - 6.0, 4.2, HF[1] + 14.0], [HF[0] + 0.5, 1.4, HF[1] + 5.0], 50), [], gaze=False, dur=2.5, back=True,
         props=sled(HF, BK, 0.3, 1.4) + [HILL], fx=[fx('dust', 'JJ', 0.8), fx('dust', 'MIK', 1.2)])
cue(t + 0.4, 'block/sand/sand12', -4)
cue(t + 1.6, 'damage/fallsmall', -6)
for w in ('JJ', 'SIS', 'MIK'):
    for g in ('slide', 'wall', 'ground'):
        accept(f'{g} {w}@22', 'сани съезжают назад, JJ под ними')

# 23. from above: JJ's print in the sand like a star; he lifts his head and spits sand
JP = (HF[0] + 0.5, HF[1] + 7.5)
t = beat({'JJ': A('JJ', 'lying_face_down', 'dizzy', at=JP, look=(JP[0], JP[1] - 5), act=[{'t': 0.8, 'pose': 'hole_peek', 'face': 'sad'}])},
         wide('JJ', [JP[0] + 1.0, 8.5, JP[1] - 3.0], [JP[0], 0.0, JP[1]], 46), [], gaze=False, dur=2.0,
         props=[prop('sandbody', [JP[0], -0.1, JP[1]], scale=0.35)], fx=[fx('crumbs', 'JJ', 0.9, tex='sand')])
cue(t + 0.9, 'block/sand/sand3', -8)
for g in ('wall', 'ground'):
    accept(f'{g} JJ@23', 'JJ лежит в отпечатке на песке')

# 24. second try, fast: the sled on the top; all three blow out and wipe their brows with one gesture: we made it!
POS.update(JJ=(H[0] - 1.8, H[1] - 2.2), SIS=(H[0] + 1.8, H[1] - 2.2), MIK=(H[0], H[1] + 2.4))
TOPP = [*sled((H[0], H[1]), y0=TOP)]
t = beat({'JJ': A('JJ', 'hand_on_chest', 'joy', look='SIS', dy=TOP, act=[{'t': 0.2, 'pose': 'hands_up_small'}]),
          'SIS': A('SIS', 'hand_on_chest', 'joy', look='JJ', dy=TOP, act=[{'t': 0.2, 'pose': 'hands_up_small'}]),
          'MIK': A('MIK', 'hand_on_chest', 'joy', look='JJ', dy=TOP, act=[{'t': 0.2, 'pose': 'hands_up_small'}])},
         wide('JJ', [H[0] + 2.0, TOP + 5.0, H[1] - 14.0], [H[0], TOP + 2.0, H[1]], 48), [('JJ', 'We made it!', 0.5)], gaze=False, dur=2.5,
         props=TOPP + [HILL], fx=[fx('sweat', 'JJ', 0.2), fx('sweat', 'SIS', 0.3)])
for w in ('JJ', 'SIS', 'MIK'):
    for g in ('wall', 'ground'):
        accept(f'{g} {w}@24', 'трое на вершине горы песка у саней')

# 25. close: the float slowly dips its nose forward, to the other slope
t = beat({'MIK': A('MIK', 'stand_smile', 'joy', look='JJ', dy=TOP)},
         wide('MIK', [H[0] - 1.0, TOP + 3.0, H[1] - 7.0], [H[0], TOP + 0.8, H[1]], 40), [], gaze=False, dur=1.5,
         props=[prop('duckring', [H[0], TOP, H[1]], to=[H[0], TOP - 0.6, H[1] - 1.0], tm=0.3, dur=1.1, scale=RING_S, spin=0),
                prop('prize', [H[0], TOP + 0.6, H[1]], to=[H[0], TOP, H[1] - 1.0], tm=0.3, dur=1.1, scale=CHEST_S)] + [HILL])
cue(t + 0.4, 'block/sand/sand8', -10)
for g in ('wall', 'ground'):
    accept(f'{g} MIK@25', 'Майки на вершине горы песка')

# 26. close: the sister's eyes down, then into the lens: uh-oh
t = beat({'SIS': A('SIS', 'look_down', 'surprise', look=(H[0], H[1] - 6), dy=TOP, act=[{'t': 0.5, 'pose': 'stand_worried', 'face': 'fear'}])},
         lens('SIS', (H[0], H[1] - 6), d=7.0, side=20, dy=TOP), [('SIS', 'Uh-oh.', 0.5)], gaze=False, dur=1.4, props=[HILL])
for g in ('wall', 'ground'):
    accept(f'{g} SIS@26', 'сестра на вершине горы песка')

# 27. wide: the sled breaks loose down the far slope; the three jump on as it goes: a tail of dust
DN = (H[0], H[1] - 18.0)
t = beat({'SIS': A('SIS', 'jump_joy', 'fear', look=DN, dy=TOP, act=[{'t': 0.4, 'pose': 'sit_ground', 'face': 'laugh', 'lift': 0.8, 'dur': 0.4}]),
          'JJ': A('JJ', 'scared_hands_up', 'fear', look=DN, dy=TOP, act=[{'t': 0.5, 'pose': 'sit_scared', 'lift': 0.8, 'dur': 0.4}]),
          'MIK': A('MIK', 'jump_joy', 'joy', look=DN, dy=TOP, act=[{'t': 0.6, 'pose': 'sit_ground', 'lift': 0.8, 'dur': 0.4}])},
         wide('SIS', [H[0] + 18.0, 10.0, H[1] - 10.0], [H[0], 4.0, H[1] - 4.0], 56), [], gaze=False, dur=2.5,
         props=[prop('duckring', [H[0], TOP - 0.6, H[1] - 1.0], to=[DN[0], 0, DN[1]], tm=0.6, dur=1.7, scale=RING_S),
                prop('prize', [H[0], TOP, H[1] - 1.0], to=[DN[0], 0.6, DN[1]], tm=0.6, dur=1.7, scale=CHEST_S), HILL],
         fx=[fx('dust', 'SIS', 1.0), fx('dust', 'JJ', 1.5)])
cue(t + 0.6, 'entity/player/attack/sweep3', -4)
for w in ('JJ', 'SIS', 'MIK'):
    for g in ('wall', 'ground', 'slide'):
        accept(f'{g} {w}@27', 'трое запрыгивают в сани на вершине горы')

# 28. side: the lens runs beside them on the flat: the sister laughs, JJ yells without a sound, Mikey paddles with the spade
R0, R1 = (DN[0] + 6.0, -4.0), (DN[0] - 34.0, -4.0)
D = (R1[0] - R0[0], R1[1] - R0[1])
SEAT = {'SIS': (0.0, 0.0), 'JJ': (1.4, 1.0), 'MIK': (2.6, 0.0)}
riders = {w: A(w, 'sit_ground' if w != 'JJ' else 'sit_scared', 'laugh' if w == 'SIS' else ('fear' if w == 'JJ' else 'joy'),
               at=(R0[0] + dx, R0[1] + dz), yaw=90, dy=0.8, act=[{'t': 0.0, 'move': list(D), 'dur': 2.0}],
               **({'props': SPADE} if w == 'MIK' else {})) for w, (dx, dz) in SEAT.items()}
t = beat(riders, wide('SIS', [(R0[0] + R1[0]) / 2 + 6.0, 6.0, R0[1] - 16.0], [(R0[0] + R1[0]) / 2 + 4.0, 1.5, R0[1]], 62),
         [('MIK', 'Faster! Faster!', 0.3)], gaze=False, dur=2.0,
         props=sled((R0[0] + 1.3, R0[1]), (R1[0] + 1.3, R1[1]), 0.0, 2.0), fx=[fx('dust', 'MIK', 0.3), fx('dust', 'MIK', 1.1)])
cue(t, 'entity/player/attack/sweep4', -8)
for w in SEAT:
    for g in ('wall', 'ground', 'slide'):
        accept(f'{g} {w}@28', 'трое едут на санях из круга-уточки')
accept('still MIK', 'Майки сидит в санях, гребёт лопаткой')

# 29. low, as the sled sees it: ahead the volleyball net, growing fast
t = beat({'SIS': A('SIS', 'sit_ground', 'surprise', at=(NET[0] + 14.0, NET[1] - 0.5), yaw=90, dy=0.8, act=[{'t': 0.0, 'move': [-6.0, 0.0], 'dur': 1.5}])},
         wide('SIS', [NET[0] + 18.0, 4.0, NET[1] - 9.0], [NET[0] + 4.0, 2.0, NET[1]], 52), [], gaze=False, dur=1.5,
         props=[prop('vnet', [NET[0], 0, NET[1]], scale=0.06, yaw=90)], back=True)   # (the sheet 26.11: turned to her face, the lens looked away from the net)
cue(t, 'note/bass', -4)
cue(t + 0.6, 'note/bass', -4)
for g in ('wall', 'ground', 'slide'):
    accept(f'{g} SIS@29', 'сестра едет в санях к сетке')

# 31. wide: under the net: the sister ducks, Mikey pulls into his shell, JJ is too late and stays hanging on the net
NP = prop('vnet', [NET[0], 0, NET[1]], scale=0.06, yaw=90)
S0, S1 = (NET[0] + 7.0, NET[1]), (NET[0] - 12.0, NET[1])
t = beat({'SIS': A('SIS', 'sit_scared', 'fear', at=(S0[0], S0[1] - 0.6), yaw=90, dy=0.8, act=[{'t': 0.0, 'move': [S1[0] - S0[0], 0.0], 'dur': 2.0}]),
          'MIK': A('MIK', 'sit_ground', 'fear', at=(S0[0] + 2.6, S0[1] - 0.6), yaw=90, dy=0.8, props=SPADE, act=[{'t': 0.0, 'move': [S1[0] - S0[0], 0.0], 'dur': 2.0}, {'t': 0.5, 'pose': 'sit_scared'}]),
          'JJ': A('JJ', 'sit_scared', 'fear', at=(S0[0] + 1.4, S0[1] + 0.6), yaw=90, dy=0.8,
                  act=[{'t': 0.0, 'move': [NET[0] + 0.8 - S0[0] - 1.4, 0.0], 'dur': 0.7}, {'t': 0.7, 'pose': 'arms_up', 'face': 'shout', 'lift': 1.8, 'dur': 1.6}])},
         wide('SIS', [NET[0] - 2.0, 5.0, NET[1] - 14.0], [NET[0] - 1.0, 2.5, NET[1]], 54), [], gaze=False, dur=2.5,
         props=[NP] + sled((S0[0] + 1.3, S0[1]), (S1[0] + 1.3, S1[1]), 0.0, 2.0), fx=[fx('poof', 'JJ', 0.7)])
cue(t + 0.7, 'random/bow', -4)
for w in ('JJ', 'SIS', 'MIK'):
    for g in ('wall', 'ground', 'slide', 'sight'):
        accept(f'{g} {w}@30', 'сани проезжают под сеткой, JJ повисает на ней')

# 32. JJ slides down the net onto the sand and sits; the volleyball drops on his head and bounces off
JN = (NET[0] + 1.0, NET[1] + 1.2)
POS['JJ'] = JN   # (the sheet 26.11: the lens stood by his old place, 58 studs off, an empty beach)
t = beat({'JJ': A('JJ', 'sit_dizzy', 'dizzy', at=JN, look=(JN[0], JN[1] - 8), act=[{'t': 0.9, 'pose': 'flinch'}, {'t': 1.2, 'pose': 'sit_dizzy'}])},
         lens('JJ', (JN[0], JN[1] - 8), d=7.0, side=30, h=3.8, lh=2.6), [], gaze=False, dur=2.0,
         props=[NP, prop('vball', [JN[0], 9.0, JN[1]], to=[JN[0], 3.2, JN[1]], tm=0.3, dur=0.6, scale=0.035, t0=0.3, t1=0.9),
                prop('vball', [JN[0], 3.2, JN[1]], to=[JN[0] - 4.0, 0.05, JN[1] - 3.0], tm=0.9, dur=0.7, arc=2.0, scale=0.035, t0=0.9)],   # (onto the sand: 0.5 hung)
         fx=[fx('dizzy', 'JJ', 0.1), fx('crit', 'JJ', 0.9)])
cue(t + 0.9, 'random/pop', -4)
accept('wall vball@31', 'мяч отскакивает от головы JJ')

# ================================================================ Г. the boss and the counter
# 33. wide: the strip of sand by the water: the wet boss trudges up from the sea, shaking out his helmet; far off the host
# dives behind the counter of the stand
# (the owner #301: «что-то висит в воздухе»: the low lens took the sea's far edge, a pale wall over the horizon; the
# lens stands higher and looks down at the sand by the water, the horizon is out of the frame)
POS['BOSS'] = BW
t = beat({'BOSS': A('BOSS', 'sad_slump', 'sad', at=(BW[0], BW[1] - 5.0), look=(BW[0], BW[1] + 10), act=[{'t': 0.0, 'walk': [list(BW)], 'dur': 1.4}, {'t': 1.5, 'pose': 'sad_slump'}])},
         wide('BOSS', [BW[0] + 4.5, 8.0, BW[1] + 5.5], [BW[0], 2.4, BW[1] - 4.5], 46), [('BOSS', 'Worst. Day. Ever.', 0.4)], gaze=False, dur=2.4,
         fx=[fx('sweat', 'BOSS', 0.3), fx('sweat', 'BOSS', 1.2), fx('splash', 'BOSS', 0.1)])
steps(t, 1.4, gain=-10)
accept('slide BOSS@32', 'главарь бредёт от воды по песку')

# 34. close: he hears a rustle, turns: round eyes
t = beat({'BOSS': A('BOSS', 'sad_slump', 'sad', look=(BW[0] + 10, BW[1]), act=[{'t': 0.3, 'pose': 'shocked_freeze', 'face': 'surprise'}] + sway(0.05, 3.0))},
         lens('BOSS', (BW[0] + 10, BW[1]), d=7.0, side=35), [], gaze=False, dur=1.3, fx=[fx('emote', 'BOSS', 0.3, icon='exclaim', dur=0.8)])
cue(t + 0.2, 'block/sand/sand14', -6)

# 35. wide: the sled runs right over him; a cloud of dust
B0, B1 = (BW[0] + 14.0, BW[1]), (BW[0] - 16.0, BW[1])
t = beat({'SIS': A('SIS', 'sit_ground', 'laugh', at=(B0[0], B0[1] - 0.6), yaw=90, dy=0.8, act=[{'t': 0.0, 'move': [B1[0] - B0[0], 0.0], 'dur': 1.8}]),
          'MIK': A('MIK', 'sit_ground', 'joy', at=(B0[0] + 2.6, B0[1] - 0.6), yaw=90, dy=0.8, props=SPADE, act=[{'t': 0.0, 'move': [B1[0] - B0[0], 0.0], 'dur': 1.8}]),
          'BOSS': A('BOSS', 'shocked_freeze', 'fear', at=BW, look=B0, act=sway(0.0, 0.5) + busy('flinch', 'scared_hands_up', 0.5, 2.0, 0.25))},
         wide('SIS', [BW[0] + 2.0, 6.0, BW[1] + 14.0], [BW[0], 2.0, BW[1]], 54), [], gaze=False, dur=2.0,
         props=sled((B0[0] + 1.3, B0[1]), (B1[0] + 1.3, B1[1]), 0.0, 1.8), fx=[fx('dust', 'BOSS', 0.8), fx('poof', 'BOSS', 0.85)])
cue(t + 0.8, 'damage/fallsmall', -2)
cue(t + 0.85, 'block/sand/sand17', -4)
for w in ('SIS', 'MIK', 'BOSS'):
    for g in ('wall', 'ground', 'slide', 'sight'):
        accept(f'{g} {w}@34', 'сани проезжают по главарю')

# 36. from above: a boss-shaped pit in the sand, him face down in it; his hand rises and drops
t = beat({'BOSS': A('BOSS', 'lying_face_down', 'dizzy', at=BW, look=(BW[0], BW[1] - 5), act=[{'t': 0.0, 'lift': 0.15, 'dur': 0.4}, {'t': 0.6, 'pose': 'hole_peek'}, {'t': 1.1, 'pose': 'lying_face_down', 'lift': 0.1, 'dur': 0.4}])},
         wide('BOSS', [BW[0] + 1.0, 8.5, BW[1] - 3.0], [BW[0], 0.0, BW[1]], 46), [], gaze=False, dur=1.8,
         props=[prop('sandbody', [BW[0], -0.1, BW[1]], scale=0.35)])
cue(t + 0.6, 'mob/pillager/hurt1', -6)
for g in ('wall', 'ground'):
    accept(f'{g} BOSS@35', 'главарь лежит в яме от саней')

# 37. wide: the sled runs into the counter of the stand and stops; the chest slides off and knocks the counter, its lid
# hops, sparks. The host behind the counter puffs and puts his hat on as if he had stood there all along
K0, K1 = (SX - 1.0, SZ - 18.0), (SX - 1.0, SZ - 8.0)
POS['HOST'] = (SX, SZ)
t = beat({'SIS': A('SIS', 'sit_ground', 'joy', at=(K0[0] - 1.3, K0[1]), look=(SX, SZ), dy=0.8, act=[{'t': 0.0, 'move': [0.0, K1[1] - K0[1]], 'dur': 1.2}]),
          'MIK': A('MIK', 'sit_ground', 'joy', at=(K0[0] + 1.3, K0[1] - 1.2), look=(SX, SZ), dy=0.8, props=SPADE, act=[{'t': 0.0, 'move': [0.0, K1[1] - K0[1]], 'dur': 1.2}]),
          'HOST': A('HOST', 'hand_on_chest', 'worry', look=K1, act=[{'t': 1.4, 'pose': 'stand_smile', 'face': 'joy'}], props=MEGA)},
         wide('SIS', [SX - 14.0, 6.0, SZ - 20.0], [SX, 3.0, SZ - 8.0], 50), [], gaze=False, dur=2.5, back=True,
         props=sled(K0, K1, 0.0, 1.2), fx=[fx('sweat', 'HOST', 0.4), fx('sparkles', 'SIS', 1.3)])
cue(t + 1.2, 'random/chestopen', -6)
cue(t + 1.4, 'random/levelup', -16)
for w in ('SIS', 'MIK'):
    for g in ('wall', 'ground', 'slide'):
        accept(f'{g} {w}@36', 'сани въезжают к прилавку ларька')

# 38. the sister hops off, dusts her hands, hands on hips; Mikey slides off and sits, the bucket still on his head
POS.update(SIS=(SX + 0.6, SZ - 9.0), MIK=(SX + 4.0, SZ - 9.5))
t = beat({'SIS': A('SIS', 'push_hands', 'smug', look='MIK', act=[{'t': 0.6, 'pose': 'proud_hands_hips'}]),
          'MIK': A('MIK', 'sit_dizzy', 'dizzy', look='SIS')},
         two('SIS', 'MIK', lean=0.2, flip=True), [], gaze=False, dur=2.0, props=sled(K1))
accept('ground MIK@37', 'Майки сидит на песке')
cue(t + 0.1, 'block/sand/sand9', -8)
cue(t + 0.6, 'step/cloth2', -8)

# 39. JJ staggers in: a bump on his head, he flops chest first onto the counter 
POS['JJ'] = (SX - 3.4, SZ - 9.0)
t = beat({'JJ': A('JJ', 'dizzy_sway', 'dizzy', at=(SX - 12.0, SZ - 14.0), look=(SX, SZ), act=[{'t': 0.0, 'walk': [list(POS['JJ'])], 'dur': 1.5}, {'t': 1.6, 'pose': 'fall_forward', 'face': 'dizzy'}]),
          'MIK': A('MIK', 'sit_dizzy', 'joy', look='JJ')},
         wide('JJ', [SX - 6.0, 6.0, SZ - 26.0], [SX - 1.0, 3.0, SZ - 10.0], 48), [], gaze=False, dur=2.3,
         props=sled(K1), fx=[fx('dizzy', 'JJ', 0.1)])
steps(t, 1.5, gain=-10)
cue(t + 1.65, 'damage/fallsmall', -6)
accept('slide JJ@38', 'JJ плетётся к ларьку, шатаясь')

# 40. close: the sister lays one emerald on the counter, a smile (part8s takes her «Three watermelon slices, please!»)
t = beat({'SIS': A('SIS', 'hold_out_r', 'joy', look='HOST', act=[{'t': 0.9, 'pose': 'stand_smile'}]),
          'HOST': A('HOST', 'stand_smile', 'joy', look='SIS')},
         lens('SIS', 'HOST', d=7.6, side=50), [], gaze=False, dur=2.0,
         props=[prop('prize', [SX + 0.4, 2.6, SZ - 3.6], scale=0.12, t0=0.6)], fx=[fx('sparkles', 'SIS', 0.6)])
cue(t + 0.6, 'random/orb', -6)
accept('wall SIS@39', 'сестра кладёт изумруд на прилавок')
for k in (1, 3, 4, 5, 17):
    accept(f'wall SIS@{k}', 'сестра тянет и толкает сундук руками')
accept('wall JJ@17', 'JJ толкает сундук в круг')
accept('wall SIS@37', 'сестра спрыгивает с саней')
accept('wall JJ@38', 'JJ падает на сани у прилавка')
accept('wall JJ@31', 'мяч падает JJ на голову, JJ сидит у сетки')
for k in (15, 23, 31, 35):
    for w in ('MIK', 'JJ', 'BOSS'):
        accept(f'slide {w}@{k}', 'герой барахтается в песке')
accept('wall spade_gold@13', 'лопатка-рычаг отскакивает, касаясь песка')
finish()
