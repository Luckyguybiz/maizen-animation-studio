"""x02 «План разбойников» (after x01, before part3): before the beach huts the three bandits meet. Their grudge comes
out as a sand fight; the boss knocks their heads together, takes the helmet with the cardboard fin out of a barrel and
shows how he was the «shark» of this morning, crawling in the sand. Their plan: win the sandcastle contest and its golden
spade, any way they can. Mikey wanders by with his sandy cake; the three stick in a hut's door, then tiptoe round the
barrel opposite him; Mikey sees only a barrel and walks on; behind him they fall like dominoes. «Phew».

The action inserts A, B, C: series/ep2-beach/script/x02-x04-action.md (the coordinator's order of 25.11: the film to
22 minutes with action, not talk).
"""
import math

from ext_lib import *

part('x02')
BX, BZ = -266.0, 45.0                        # before the fifth beach hut (blocks x -108..-105, z 22..25; its door x -107..-106)
POS.update(BOSS=(BX, BZ + 2.8), P1=(BX + 3.6, BZ + 0.8), P2=(BX - 3.6, BZ + 0.6), MIK=(BX + 2.0, BZ + 1.0))
BARREL = [BX, 0, BZ]
DOOR = (-265.0, 54.2)                        # the hut's open door
prefer(lambda e: e[2])                       # the lens stays on the sea side, the huts behind the three
BAR = prop('barrel', BARREL, scale=0.5)
FIN_HAT = {'kind': 'fin_helmet', 'part': 'Head', 'at': [0, 0.85, 0.1], 'scale': 0.1, 'turn': [0, -90, 0]}   # as part12 wears it
SILENT = []                                  # shots the script names silent (no voice): their silence is accepted


def quiet(why='вставка действия без слов по сценарию x02-x04-action.md'):
    SILENT.append((len(S['shots']), why))


def here(*keys, why):
    for k in keys:
        accept(f'{k}@{len(S["shots"])}', why)


# 1. wide: the bandits sneak in, one after another
# (the owner #146: «странное расположение, странно стоят»: they come in upright in file along the huts, and each stops in
# his own pose round the barrel, facing the boss)
t = beat({'BOSS': A('BOSS', 'stand_smile', 'smug', at=(BX + 12, BZ + 3.5), look='P1',
                    act=[{'t': 0.0, 'walk': [list(POS['BOSS'])], 'dur': 2.4}, {'t': 2.45, 'pose': 'point_side_happy'}, {'t': 3.6, 'pose': 'hands_on_hips'}]),
          'P1': A('P1', 'stand_smile', 'smug', at=(BX + 15, BZ + 3.0), look='BOSS',
                  act=[{'t': 0.3, 'walk': [[BX + 7.0, BZ + 1.5], list(POS['P1'])], 'dur': 2.4}, {'t': 2.75, 'pose': 'arms_crossed_smug'}]),
          'P2': A('P2', 'stand_smile', 'smug', at=(BX + 18, BZ + 2.5), look='BOSS',
                  act=[{'t': 0.6, 'walk': [[BX + 4.0, BZ - 2.6], [BX - 2.0, BZ - 2.6], list(POS['P2'])], 'dur': 2.6}, {'t': 3.25, 'pose': 'evil_rub_hands'}])},
         wide('BOSS', [BX + 6, 7.5, BZ - 19], [BX + 3, 2.8, BZ + 2], 50, move='push', amt=0.1),
         [('BOSS', 'Quiet now... nice and quiet...', 0.4), ('BOSS', 'Over here! Nobody can see us.', 3.0)], gaze=False, establish=True, props=[BAR])
steps(t + 0.2, 2.6, gain=-14)
here('slide BOSS', 'slide P1', 'slide P2', why='разбойники крадутся по песку за домиками')
accept('wall P2@1', 'разбойник проходит вплотную к бочке')

# ---- x02-A «Песочная драка» (in place of the two complaints): the grudge shown by the body
# A1. the first bandit kicks the sand in a rage: «those kids beat us at volleyball!»
t = beat({'P1': A('P1', 'angry_fists', 'anger', look='BOSS', act=[{'t': 0.3, 'pose': 'kick_front'}, {'t': 0.7, 'pose': 'angry_fists'}, {'t': 1.3, 'pose': 'angry_shout_point'}]),
          'BOSS': A('BOSS', 'arms_crossed', 'anger', look='P1'), 'P2': A('P2', 'arms_crossed_annoyed', 'anger', look='P1')},
         lens('P1', 'BOSS', d=8.0, side=50), [('P1', 'Boss, those kids beat us at volleyball!', 0.6)], props=[BAR],
         fx=[fx('crumbs', 'P1', 0.4, tex='sand'), fx('dust', 'P1', 0.45)])
cue(t + 0.4, 'block/sand/sand7', -4)

# A2. the sand flies right into the second one's face: he blinks and spits
t = beat({'P2': A('P2', 'flinch', 'surprise', look='P1', act=[{'t': 0.3, 'pose': 'shocked_freeze', 'face': 'closed'}, {'t': 0.8, 'pose': 'angry_fists', 'face': 'anger'}])},
         lens('P2', 'P1', d=7.6, side=45), dur=1.5, gaze=False, props=[BAR], fx=[fx('crumbs', 'P2', 0.1, tex='sand'), fx('angry', 'P2', 0.9)])
cue(t + 0.15, 'random/pop', -6)
quiet()

# A3. he scoops two handfuls and throws them back; the first ducks
# the scoop is the engine's dig (c59db8b): the hand goes into the sand before him, then the throw (coordinator 26.11: x02 plan 4)
t = beat({'P2': A('P2', 'stand_neutral', 'anger', look='P1', act=[{'t': 0.1, 'dig': dig_spot('P2', 'P1', 1.2), 'dur': 0.6, 'every': 0.55}, {'t': 0.8, 'pose': 'throw_up_r'}, {'t': 1.4, 'pose': 'angry_fists'}]),
          'P1': A('P1', 'angry_fists', 'anger', look='P2', act=[{'t': 0.85, 'pose': 'cower', 'face': 'fear'}, {'t': 1.6, 'pose': 'stand_worried'}])},
         two('P2', 'P1', d=9.5, lean=0.1, flip=True), dur=2.0, gaze=False, props=[BAR],
         fx=[fx('crumbs', 'P2', 0.85, tex='sand')])
cue(t + 0.85, 'random/bow', -8)
here('slide P1', why='разбойник пригибается от песка')
quiet()

# A4. ...over the ducking head and into the boss's face
t = beat({'BOSS': A('BOSS', 'arms_crossed', 'anger', look='P2', act=[{'t': 0.2, 'pose': 'flinch', 'face': 'dizzy'}, {'t': 0.8, 'pose': 'shocked_freeze'}])},
         lens('BOSS', 'P2', d=7.6, side=40), dur=1.5, gaze=False, props=[BAR], fx=[fx('crumbs', 'BOSS', 0.2, tex='sand'), fx('dizzy', 'BOSS', 0.7)])
cue(t + 0.2, 'damage/hit1', -12)
quiet()

# A5. he grabs both by their helmets and knocks their heads together: clang! both sit down in the sand
t = beat({'BOSS': A('BOSS', 'angry_fists', 'anger', look='P1', act=[{'t': 0.4, 'pose': 'push_hands'}, {'t': 1.0, 'pose': 'hands_on_hips', 'face': 'smug'}]),
          'P1': A('P1', 'stand_worried', 'fear', look='BOSS', act=[{'t': 0.5, 'move': [-1.4, 1.4], 'dur': 0.3}, {'t': 0.85, 'pose': 'sit_ground', 'face': 'dizzy'}]),
          'P2': A('P2', 'stand_worried', 'fear', look='BOSS', act=[{'t': 0.5, 'move': [1.4, 1.4], 'dur': 0.3}, {'t': 0.85, 'pose': 'sit_ground', 'face': 'dizzy'}])},
         wide('BOSS', [BX + 1.0, 5.4, BZ - 10.0], [BX, 2.8, BZ + 1.2], 48), dur=2.5, gaze=False, props=[BAR],
         fx=[fx('crit', 'P1', 0.8), fx('dizzy', 'P1', 1.0), fx('dizzy', 'P2', 1.0)])
cue(t + 0.8, 'random/anvil_land', -16)
cue(t + 0.9, 'damage/fallsmall', -6)
here('slide P1', 'slide P2', why='главарь стукает их лбами, оба валятся в песок')
here('bodies BOSS+P2', why='главарь стукает их лбами: ноги главаря и разбойника рядом, пока тот садится в песок (ложная, сверено кадрами координатором)')
quiet()
POS.update(P1=(POS['P1'][0] - 1.4, POS['P1'][1] + 1.4), P2=(POS['P2'][0] + 1.4, POS['P2'][1] + 1.4))

# A6. he dusts his hands, taps his temple («think!») and turns to the barrel
t = beat({'BOSS': A('BOSS', 'hands_on_hips', 'smug', look='P1', act=[{'t': 0.2, 'pose': 'push_hands'}, {'t': 0.8, 'pose': 'thinking_chin'}, {'t': 1.6, 'pose': 'point_side_happy'}]),
          'P1': A('P1', 'sit_ground', 'dizzy', look='BOSS'), 'P2': A('P2', 'sit_ground', 'dizzy', look='BOSS')},
         wide('BOSS', [BX - 2.0, 5.0, BZ - 9.0], [BX, 3.4, BZ + 1.5], 44), dur=2.5, gaze=False, props=[BAR],
         fx=[fx('crumbs', 'BOSS', 0.25, tex='sand')])
cue(t + 0.25, 'block/sand/sand3', -10)
quiet()
here('ground P1', 'ground P2', why='сидят оглушённые в песке')

# 4. the boss: volleyball, schmolleyball. look at THIS: the fin comes up out of the barrel; the two get up
t = talk('BOSS', 'Volleyball, schmolleyball. Look at THIS!', 'P1', 'reach_table', 'smug', alt='hold_item_forward',
         others={'P1': A('P1', 'sit_ground', 'surprise', look='BOSS', act=[{'t': 0.9, 'pose': 'stand_worried', 'lift': 0.3}]),
                 'P2': A('P2', 'sit_ground', 'surprise', look='BOSS', act=[{'t': 1.0, 'pose': 'stand_worried', 'lift': 0.3}])},
         props=[BAR],
         act=[{'t': 0.0, 'pose': 'reach_table'}, {'t': 0.6, 'pose': 'hold_item_forward'}, {'t': 1.6, 'pose': 'hold_item_forward'}])
cue(t + 0.6, 'block/wooden_door/open1', -8)
here('wall fin_helmet', 'ground P1', 'ground P2', 'slide P1', 'slide P2', why='главарь достаёт шлем с плавником из бочки, двое поднимаются с песка')
FIN_FROM = len(S['shots'])                   # the fin is in his hand from this shot on

# ---- x02-B «Акула в песке» (in place of the fin talk and the laughter): he shows how he scared Mikey this morning
# B1. he puts the fin on his head and winks
t = beat({'BOSS': A('BOSS', 'hold_item_forward', 'smug', look='P1', act=[{'t': 0.3, 'pose': 'hands_up_small'}, {'t': 0.9, 'pose': 'proud_hands_hips'}],
                    props=[hold('fin_helmet', scale=0.32, t1=0.7)], wear=[dict(FIN_HAT, t0=0.7)]),
          'P1': A('P1', 'stand_worried', 'surprise', look='BOSS'), 'P2': A('P2', 'stand_worried', 'surprise', look='BOSS')},
         lens('BOSS', 'P1', d=8.0, side=60), dur=2.0, gaze=False, props=[BAR], fx=[fx('emote', 'BOSS', 1.0, icon='like', dur=0.8)])
cue(t + 0.7, 'random/pop', -8)
quiet()
FIN_TO = len(S['shots'])                     # in his hand until here; on his head from the next shot


def stroke(t0, t1, step=0.3):
    """the crawl through the sand (#306, the manager: «персонаж залагал»: the boss lay flat and slid with no limb moving):
    he rows with his arms in turn (the swim poses of part8b), his chest up and the fin upright over his head"""
    return [{'t': round(t0 + step * k, 2), 'pose': ('swim_a', 'swim_b')[k % 2], 'dur': 0.25} for k in range(int((t1 - t0) / step + 0.5))]

# B2. he dives flat on the sand and crawls: only the fin shows above it
BO = POS['BOSS']
# (#306) he rows toward the lens, seen from the sea side ahead of him: the barrel beside him, not before him
t = beat({'BOSS': A('BOSS', 'swim_b', 'smug', look='P1', act=[{'t': 0.2, 'move': [2.5, -1.5], 'dur': 1.6}] + stroke(0.2, 1.8))},
         wide('BOSS', [BO[0] + 9.0, 9.5, BO[1] - 12.3], [BO[0] + 1.0, 0.6, BO[1] - 0.8], 44), dur=2.0, gaze=False, props=[BAR],
         fx=[fx('crumbs', 'BOSS', 0.2, tex='sand'), fx('dust', 'BOSS', 0.8), fx('crumbs', 'BOSS', 1.4, tex='sand')])
cue(t + 0.3, 'block/sand/sand9', -6)
cue(t + 1.2, 'block/sand/sand10', -8)
here('slide BOSS', 'ground BOSS', 'wall BOSS', why='главарь ползёт по песку, над песком один плавник')
quiet()

# B3. from above: the fin draws a ring round the first bandit, a furrow behind it
P1P = POS['P1']
R = 3.2
ring = [[P1P[0] + R * dx, P1P[1] + R * dz] for dx, dz in ((0, -1), (1, 0), (0, 1), (-1, 0), (0, -1))]
moves = [{'t': round(0.1 + 0.55 * k, 2), 'move': [ring[k + 1][0] - ring[k][0], ring[k + 1][1] - ring[k][1]], 'dur': 0.55} for k in range(4)]
ys = [yaw_to(ring[k], ring[k + 1]) for k in range(4)]          # (#306) he faces the way he crawls, turning at each corner
turns = [{'t': round(0.05 + 0.55 * k, 2), 'turn': round((ys[k] - ys[k - 1] + 180) % 360 - 180, 1), 'dur': 0.2} for k in range(1, 4)]
t = beat({'BOSS': A('BOSS', 'swim_b', 'smug', at=tuple(ring[0]), yaw=ys[0], act=moves + turns + stroke(0.1, 2.3)),
          'P1': A('P1', 'stand_worried', 'surprise', look='BOSS', act=[{'t': 0.3, 'turn': 90, 'dur': 1.6}])},
         wide('P1', [P1P[0] + 0.5, 15.0, P1P[1] - 4.0], [P1P[0], 0.0, P1P[1]], 50), dur=2.5, gaze=False, props=[BAR],
         fx=[fx('crumbs', 'BOSS', round(0.3 + 0.55 * k, 2), tex='sand') for k in range(4)])
for k in range(4):
    cue(t + 0.15 + 0.55 * k, 'note/bass', -6)
here('slide BOSS', 'ground BOSS', 'wall BOSS', why='главарь ползёт по песку кругом, над песком один плавник')
quiet()

# B4. the first bandit plays along: he is Mikey, hands up, mouth open
t = beat({'P1': A('P1', 'hands_up_small', 'surprise', look=tuple(ring[0]), act=[{'t': 0.3, 'pose': 'scared_hands_up', 'face': 'shout', 'lift': 0.3, 'dur': 0.3}])},
         lens('P1', tuple(ring[0]), d=7.6, side=50), dur=1.5, gaze=False, props=[BAR], fx=[fx('sweat', 'P1', 0.3)])
cue(t + 0.2, 'mob/pillager/idle4', -10)
quiet()

# B5. he runs round in little steps away from the fin; the second bends double laughing
rp = [[P1P[0] + 1.8 * dx, P1P[1] + 1.8 * dz] for dx, dz in ((1, 0), (0, 1), (-1, 0), (0, -1), (1, 0))]
t = beat({'P1': A('P1', 'run_scared', 'fear', at=tuple(rp[0]), look=tuple(rp[1]), act=[{'t': 0.1, 'walk': rp[1:], 'dur': 2.2, 'run': True}]),
          'P2': A('P2', 'point_laugh', 'laugh', look='P1', act=[{'t': 1.2, 'pose': 'laugh_bend'}]),
          'BOSS': A('BOSS', 'swim_b', 'smug', at=(P1P[0] - 3.5, P1P[1] - 1.0), look=(P1P[0] - 2.0, P1P[1] + 1.5), act=[{'t': 0.2, 'move': [1.5, 2.5], 'dur': 2.0}] + stroke(0.2, 2.2))},
         wide('P2', [P1P[0] - 2.0, 6.0, P1P[1] - 13.0], [P1P[0] - 1.5, 2.0, P1P[1]], 50), dur=2.5, gaze=False, props=[BAR])
cue(t + 0.3, 'mob/pillager/celebrate2', -10)
steps(t + 0.1, 2.2, gain=-14)
here('slide BOSS', 'ground BOSS', 'wall BOSS', why='главарь ползёт по песку, над песком один плавник')
here('slide P1', 'wall P1', why='разбойник бегает мелкими шажками по кругу мимо бочки')
quiet()

# B6. the boss jumps up out of the sand, arms wide, sand pouring off the fin: the shark was ME
POS['BOSS'] = (P1P[0] - 2.0, P1P[1] + 1.5)
t = beat({'BOSS': A('BOSS', 'power_spread', 'laugh', look='P1', act=[{'t': 0.0, 'lift': 0.8, 'dur': 0.4}, {'t': 1.2, 'pose': 'laugh_bend'}, {'t': 2.4, 'pose': 'power_spread'}]),
          'P1': A('P1', 'shocked_freeze', 'surprise', look='BOSS'), 'P2': A('P2', 'laugh_bend', 'laugh', look='BOSS')},
         lens('BOSS', 'P1', d=7.0, side=-75, h=2.6, lh=4.3, fov=46), [('BOSS', 'This morning, the shark was ME! The turtle screamed like a baby!', 0.4)],
         props=[BAR], fx=[fx('crumbs', 'BOSS', 0.1, tex='sand'), fx('dust', 'BOSS', 0.05)])
cue(t + 0.4, 'mob/pillager/celebrate1', -10)
here('ground BOSS', 'wall BOSS', why='главарь выпрыгивает из песка у бочки')
S['shots'][-1]['actors'].pop('P2', None)     # (the low angle on him alone: the two react in the next shot, #157)

# B6b. (the owner #157: more angles) the two, their faces: the first stunned, the second doubling up
t = beat({'P1': A('P1', 'shocked_freeze', 'surprise', look='BOSS', act=[{'t': 0.5, 'pose': 'hands_up_small', 'face': 'worry'}]),
          'P2': A('P2', 'laugh_bend', 'laugh', look='BOSS', act=[{'t': 0.6, 'pose': 'point_laugh'}]),
          'BOSS': A('BOSS', 'laugh_bend', 'laugh', look='P1')},
         two('P2', 'P1', d=8.5, lean=0.15, flip=True), dur=1.6, gaze=False, props=[BAR])
cue(t + 0.6, 'mob/pillager/celebrate2', -12)
quiet()

# B7. the first sits back on the barrel in surprise and goes down beside it; the two laugh harder still
t = beat({'P1': A('P1', 'shocked_freeze', 'surprise', at=(BX + 1.8, BZ + 0.2), look='BOSS', act=[{'t': 0.3, 'pose': 'fall_back', 'face': 'surprise'}, {'t': 0.8, 'pose': 'sit_ground', 'face': 'dizzy'}]),
          'P2': A('P2', 'laugh_bend', 'laugh', look='P1', act=[{'t': 1.0, 'pose': 'point_laugh'}]),
          'BOSS': A('BOSS', 'point_laugh', 'laugh', look='P1', act=[{'t': 1.3, 'pose': 'laugh_bend'}])},
         wide('P2', [BX + 1.0, 5.4, BZ - 10.0], [BX, 2.6, BZ + 1.0], 48), dur=2.5, gaze=False, props=[BAR],
         fx=[fx('dust', 'P1', 0.8), fx('dizzy', 'P1', 1.0)])
cue(t + 0.3, 'block/wooden_door/open1', -8)
cue(t + 0.8, 'damage/fallsmall', -6)
cue(t + 0.9, 'mob/pillager/celebrate3', -12)
here('wall P1', 'slide P1', 'ground P1', why='разбойник садится на бочку и валится рядом с ней')
quiet()
POS.update(P1=(BX + 1.8, BZ + 0.2))

# 8. the second pulls the first up: so what now, boss?
talk('P2', 'So what now, boss?', 'BOSS', 'shrug', 'calm', alt='open_palms_explain', dur=2.0,
     act=[{'t': 0.1, 'pose': 'shrug'}, {'t': 1.0, 'pose': 'open_palms_explain'}],
     others={'BOSS': A('BOSS', 'hold_item_forward', 'smug', look='P2', act=[{'t': 0.9, 'pose': 'point_up'}, {'t': 1.5, 'pose': 'hold_item_forward'}]),
             'P1': A('P1', 'sit_ground', 'joy', look='P2', act=[{'t': 0.3, 'pose': 'stand_smile', 'lift': 0.3}])}, props=[BAR], side=85, d=6.8, fov=36)
cue(S['T'] - 1.0, 'note/hat', -8)
quiet('реплика «So what now, boss?» снята по карте сокращений: вместо неё жест «что теперь?» и ответ главаря жестом (action-x.md)')
here('ground P1', 'wall P1', 'slide P1', why='разбойник поднимается с песка у бочки')
POS.update(P1=(BX + 3.6, BZ + 0.8), P2=(BX - 3.6, BZ + 0.6))   # (between the shots the two step back to their places)

# 9. the boss: the contest; we win the golden spade, any way we can
talk('BOSS', 'The sandcastle contest. We win the golden spade... any way we can.', 'P2', 'evil_rub_hands', 'smug', alt='point_side_happy',
     others={'P1': ('evil_rub_hands', 'smug'), 'P2': ('evil_rub_hands', 'smug')}, props=[BAR], fx_=[fx('sparkles', 'BOSS', 1.2)],
     d=6.4, side=20, fov=34)   # (#157: the boss alone in his frame, the listeners' heads out of its edges)

# 10. the three rub their hands
t = beat({'BOSS': A('BOSS', 'evil_rub_hands', 'smug', look='P1', act=[{'t': 1.2, 'pose': 'arms_crossed_smug'}]),
          'P1': A('P1', 'evil_rub_hands', 'smug', look='BOSS', act=[{'t': 1.0, 'pose': 'laugh_bend', 'face': 'laugh'}]),
          'P2': A('P2', 'laugh_bend', 'smug', look='BOSS', act=[{'t': 0.8, 'pose': 'evil_rub_hands'}])},
         wide('BOSS', [BX + 1.5, 5.2, BZ - 9.0], [BX, 3.4, BZ + 1.5], 48), [('BOSS', 'Oh, this is going to be good.')], dur=2.2,
         gaze={'on': 'BOSS', 'who': ['P1', 'P2']}, props=[BAR])
cue(t + 0.4, 'mob/pillager/idle3', -12)

# 11. a voice round the corner: Mikey wanders up with his cake
MW = (BX + 16, BZ + 1.0)
t = beat({'MIK': A('MIK', 'hold_item_forward', 'calm', at=MW, look='BOSS', props=[hold('cake_item', scale=0.4)],
                   act=[{'t': 0.0, 'walk': [[BX + 11, BZ + 1.0]], 'dur': 1.4}, {'t': 1.5, 'pose': 'head_tilt_curious'}])},
         wide('MIK', [BX + 6.0, 4.8, BZ - 6.5], [BX + 12.5, 3.8, BZ + 1.0], 40), [('MIK', 'Hello? Is somebody there?', 0.3)], gaze=False)
steps(t, 1.4, gain=-14)
WEAR_TO = len(S['shots'])                    # the fin on his head until here; C1 throws it into the barrel

# ---- x02-C «Дверь и бочка» (in place of the run to the hut, Mikey at the barrel and the two at the door)
# C1. the three freeze; the boss flings the fin helmet into the barrel: hide!
t = beat({'BOSS': A('BOSS', 'shocked_freeze', 'fear', look='MIK', act=[{'t': 0.4, 'pose': 'throw_up_r'}], wear=[dict(FIN_HAT, t1=0.45)]),
          'P1': A('P1', 'shocked_freeze', 'fear', look='MIK'), 'P2': A('P2', 'shocked_freeze', 'fear', look='MIK')},
         wide('BOSS', [BX + 3.0, 5.4, BZ - 10.0], [BX + 0.5, 2.8, BZ + 2.0], 48),
         [('P2', 'Hide! HIDE!', 0.1)], gaze=False, dur=1.5,
         props=[BAR, prop('fin_helmet', [BX + 0.8, 7.6, BZ + 4.0], to=[BX, 1.2, BZ], tm=0.45, dur=0.4, arc=1.5, spin=200, scale=0.1, t0=0.45, t1=0.9)],
         fx=[fx('sweat', 'BOSS', 0.1), fx('sweat', 'P2', 0.2)])
cue(t + 0.85, 'block/wooden_door/close1', -8)
here('wall fin_helmet', 'wall P1', why='шлем с плавником летит в бочку мимо разбойника')

# C2. all three rush the hut's door at once and stick in it, shoulder to shoulder, feet churning
# (#295, the manager: «персонажи застыли, а должны начать прятаться»): they run from where they froze to the door, then
# shove in, get pushed back, shove again, the boss elbowing between the two
def _jam(w, spot, d0, poses):
    acts = [{'t': d0, 'walk': [list(spot)], 'dur': 0.7, 'run': True}]
    k = 0
    for tt in (0.85, 1.2, 1.55, 1.9, 2.2):
        acts.append({'t': round(tt + d0, 2), 'pose': poses[k % len(poses)], 'move': [0.0, 0.25 if k % 2 == 0 else -0.25], 'dur': 0.2})
        k += 1
    return acts


# (the engine's rule bodies, the coordinator 27.11: «три тела слиты в одну фигуру»: 1.6 apart, less than a body with its
# arms): 2.2 apart, the two at the sides pressed into the door's frame
JAM = 2.2
SPOTS = {'BOSS': (DOOR[0], DOOR[1] - 0.6), 'P1': (DOOR[0] + JAM, DOOR[1] - 0.9), 'P2': (DOOR[0] - JAM, DOOR[1] - 0.9)}
t = beat({'BOSS': A('BOSS', 'run_scared', 'fear', at=POS['BOSS'], look=SPOTS['BOSS'], act=_jam('BOSS', SPOTS['BOSS'], 0.0, ['push_hands', 'pull_back', 'angry_fists'])),
          'P1': A('P1', 'run_scared', 'fear', at=POS['P1'], look=SPOTS['P1'], act=_jam('P1', SPOTS['P1'], 0.1, ['push_hands', 'flinch', 'pull_back'])),
          'P2': A('P2', 'run_scared', 'fear', at=POS['P2'], look=SPOTS['P2'], act=_jam('P2', SPOTS['P2'], 0.05, ['push_hands', 'cower', 'pull_back']))},
         wide('BOSS', [DOOR[0] + 7.0, 6.5, DOOR[1] - 14.0], [DOOR[0] - 0.5, 3.0, DOOR[1] - 3.0], 50), dur=2.7, gaze=False, back=True,
         fx=[fx('dust', 'P1', 0.9), fx('dust', 'P2', 1.3), fx('dust', 'BOSS', 1.7), fx('sweat', 'BOSS', 0.5), fx('angry', 'BOSS', 1.9)])
cue(t + 0.8, 'block/wooden_door/open1', -6)
steps(t, 0.8, gain=-10)
KEEP_LENS.add(len(S['shots']))   # (the lens from behind them, the door ahead: clear_lenses had turned it into the hut's wall)
for w in ('BOSS', 'P1', 'P2'):
    here(f'wall {w}', f'slide {w}', f'sight {w}', why='трое бегут к двери домика и застревают в ней плечом к плечу')
quiet()

# C3. the boss, squeezed in the middle, heaves, and all three pop inside
# (bodies: they popped in to one spot and were one body): one after another, each to his own depth in the hut
t = beat({'BOSS': A('BOSS', 'push_hands', 'anger', at=SPOTS['BOSS'], yaw=180, act=[{'t': 0.6, 'move': [0.0, 6.4], 'dur': 0.3}]),
          'P1': A('P1', 'push_hands', 'fear', at=SPOTS['P1'], yaw=180, act=[{'t': 0.68, 'move': [-(JAM - 0.6), 4.7], 'dur': 0.3}]),
          'P2': A('P2', 'push_hands', 'fear', at=SPOTS['P2'], yaw=180, act=[{'t': 0.76, 'move': [JAM - 0.6, 2.9], 'dur': 0.3}])},
         wide('BOSS', [DOOR[0] - 4.0, 5.0, DOOR[1] - 7.0], [DOOR[0], 3.6, DOOR[1]], 44), dur=1.5, gaze=False, back=True,
         fx=[fx('poof', 'BOSS', 0.8), fx('angry', 'BOSS', 0.2)])
cue(t + 0.8, 'random/pop', -4)
for w in ('BOSS', 'P1', 'P2'):
    here(f'wall {w}', f'slide {w}', f'sight {w}', why='трое проталкиваются в дверь домика')
quiet()

# C4. Mikey comes round with his cake and tilts his head at the barrel
POS['MIK'] = (BX + 4.0, BZ + 1.0)
t = beat({'MIK': A('MIK', 'head_tilt_curious', 'calm', at=(BX + 8.0, BZ + 3.0), look=(BX, BZ), props=[hold('cake_item', scale=0.4)],   # (he walked to where he stood: 1.5 s still, the finals standard)
                   act=[{'t': 0.0, 'walk': [list(POS['MIK'])], 'dur': 0.9}, {'t': 1.0, 'pose': 'head_tilt_curious'}, {'t': 1.8, 'pose': 'shrug'}])},
         lens('MIK', (BX, BZ), d=7.5, side=40), [('MIK', 'Huh. Nobody here. Just a barrel.', 0.6)], props=[BAR], gaze=False,
         fx=[fx('emote', 'MIK', 1.0, icon='question', dur=0.9)])
steps(t, 0.9, gain=-14)

# C5. from above: Mikey walks round the barrel peeking behind it; the three tiptoe round it the other side, opposite him
RR = 3.6


def round_path(start_deg, n=5):
    return [[BX + RR * math.cos(math.radians(start_deg - 90 * k)), BZ + RR * math.sin(math.radians(start_deg - 90 * k))] for k in range(n)]


mp, bp = round_path(0), round_path(180)
t = beat({'MIK': A('MIK', 'head_tilt_curious', 'calm', at=tuple(mp[0]), look=(BX, BZ), props=[hold('cake_item', scale=0.4)], act=[{'t': 0.1, 'walk': mp[1:], 'dur': 2.8}]),
          'BOSS': A('BOSS', 'sneak', 'fear', at=tuple(bp[0]), look=(BX, BZ), act=[{'t': 0.1, 'walk': bp[1:], 'dur': 2.8}]),
          'P1': A('P1', 'sneak', 'fear', at=(bp[0][0] - 1.4, bp[0][1] + 1.0), act=[{'t': 0.15, 'walk': [[x - 1.4, z + 1.0] for x, z in bp[1:]], 'dur': 2.8}]),
          'P2': A('P2', 'sneak', 'fear', at=(bp[0][0] - 1.4, bp[0][1] - 1.0), act=[{'t': 0.2, 'walk': [[x - 1.4, z - 1.0] for x, z in bp[1:]], 'dur': 2.8}])},
         wide('MIK', [BX + 0.5, 17.0, BZ - 5.0], [BX, 0.0, BZ], 52), dur=3.0, gaze=False, props=[BAR])
for k in range(6):
    cue(t + 0.2 + 0.5 * k, 'note/bass', -8)
steps(t + 0.1, 2.8, gain=-16)
for w in ('MIK', 'BOSS', 'P1', 'P2'):
    here(f'slide {w}', f'wall {w}', why='обходят бочку кругом друг напротив друга')
quiet()

# C6. Mikey spins round: nobody. A shrug
POS['MIK'] = tuple(mp[-1])
t = beat({'MIK': A('MIK', 'head_tilt_curious', 'surprise', look=(BX, BZ), props=[hold('cake_item', scale=0.4)],
                   act=[{'t': 0.2, 'turn': 180, 'dur': 0.35}, {'t': 0.8, 'pose': 'shrug', 'face': 'calm'}])},
         lens('MIK', (BX, BZ), d=7.5, side=-40), dur=2.0, gaze=False, props=[BAR], fx=[fx('emote', 'MIK', 0.9, icon='question', dur=0.9)])
cue(t + 0.25, 'entity/player/attack/sweep1', -12)
here('vanish P1', why='прятки: трое крадутся по ту сторону бочки, Майки их не видит (ложная, координатор 27.11)')
quiet()

# C7. low: behind the barrel the three stand pressed together, not breathing
# (#309, the owner 26.11: «стоят все в друг друге»: they stood 1.3 studs apart, less than a body is wide with its arms,
# and the lens walked round to see them along their line): shoulder to shoulder in a row behind the barrel, a body's
# width and a little between them (2.3), the two at the sides half a step back (so the lens keeps its place); low, in
# front, the barrel before the boss, the three scared faces over it. C8 topples the same row.
HZ = BZ + 2.2
POS.update(BOSS=(BX - 0.2, HZ), P1=(BX + 2.1, HZ + 0.8), P2=(BX - 2.5, HZ + 0.8))
t = beat({'BOSS': A('BOSS', 'stand_worried', 'fear', look='MIK', act=shake(0.0, 2.0)),
          'P1': A('P1', 'stand_worried', 'fear', look='MIK', act=shake(0.1, 2.0)),
          'P2': A('P2', 'stand_worried', 'fear', look='MIK', act=shake(0.2, 2.0)),
          # (the engine's new rule vanish, 26.11: Mikey's place of C6 was in this lens and he was not there): he stands
          # where he shrugged, the cake in his hand, his back half to the barrel, looking round the other way
          'MIK': A('MIK', 'head_tilt_curious', 'calm', look=(BX + 12.0, BZ - 4.0), props=[hold('cake_item', scale=0.4)],
                   act=[{'t': 0.3, 'pose': 'look_left'}, {'t': 1.1, 'pose': 'look_right'}, {'t': 1.7, 'pose': 'head_tilt_curious'}])},
         # (with Mikey in it, a step back: at 6 studs he filled a quarter of the frame, crowd)
         wide('BOSS', [BX + 0.5, 2.6, BZ - 8.0], [BX - 0.2, 3.0, HZ + 0.3], 44), dur=2.0, gaze=False, props=[BAR],
         fx=[fx('sweat', 'BOSS', 0.2), fx('sweat', 'P1', 0.8), fx('sweat', 'P2', 1.3)])
KEEP_LENS.add(len(S['shots']))
cue(t + 0.3, 'note/bass', -10)
quiet()

# 14 + C8. Mikey takes a bite and wanders on; behind him the three breathe out and topple like dominoes
t = beat({'MIK': A('MIK', 'eat_bite', 'joy', look=(BX - 12, BZ + 1), props=[hold('cake_item', scale=0.4)],
                   act=[{'t': 0.0, 'pose': 'hold_item_forward'}, {'t': 0.3, 'pose': 'eat_bite'}, {'t': 0.45, 'pose': 'hold_item_forward'},
                        {'t': 1.4, 'walk': [[BX + 10, BZ + 3]], 'dur': 1.4}]),
          'BOSS': A('BOSS', 'stand_worried', 'fear', look='MIK', act=[{'t': 1.8, 'pose': 'fall_forward', 'face': 'dizzy'}]),
          'P1': A('P1', 'stand_worried', 'fear', look='MIK', act=[{'t': 2.05, 'pose': 'fall_forward', 'face': 'dizzy'}]),
          'P2': A('P2', 'stand_worried', 'fear', look='MIK', act=[{'t': 2.3, 'pose': 'fall_forward', 'face': 'dizzy'}])},
         wide('MIK', [BX + 3.0, 5.5, BZ - 14.0], [BX + 4.0, 2.6, BZ + 1.0], 52), [('MIK', 'Still a little crunchy.', 0.5)], props=[BAR], gaze=False,   # (the sheet: in his own lens he walked into it; from the side the dominoes are seen too)
         fx=[fx('eat', 'MIK', 0.3), fx('crumbs', 'MIK', 0.4, tex='sand')], dur=3.0)
cue(t + 0.3, 'random/eat2', -6)
steps(t + 1.4, 1.4, gain=-14)
for k in (1.85, 2.1, 2.35):
    cue(t + k, 'damage/fallsmall', -8)
for w in ('BOSS', 'P1', 'P2'):
    here(f'ground {w}', f'wall {w}', f'slide {w}', why='трое падают друг на друга, как костяшки домино')
here('bodies BOSS+P1', 'bodies P1+P2', 'bodies BOSS+P2', why='трое падают друг на друга, как костяшки домино: падающий валится на соседа')

# the fin: in the boss's hand from the shot he takes it out of the barrel to B1, on his head from B2 until C1 throws it
for k, sh in enumerate(S['shots'], 1):
    b = sh['actors'].get('BOSS')
    if not b:
        continue
    if FIN_FROM <= k < FIN_TO:
        b['props'] = [hold('fin_helmet', scale=0.32, **({'t0': 0.6} if k == FIN_FROM else {}))]
    elif FIN_TO < k <= WEAR_TO and 'wear' not in b:
        b['wear'] = [dict(FIN_HAT)]
for k, why in SILENT:
    accept(f'empty@{k}', why)
accept('silence', 'вставки действия без слов по сценарию x02-x04-action.md: тишину называет сценарий, под ней музыка и звуки игры')
accept('speech', 'вставки действия без слов по сценарию x02-x04-action.md (заказ координатора 25.11: добрать длину действием)')
accept('wpm', 'вставки действия без слов по сценарию x02-x04-action.md')
KEEP_LENS.add(27)   # the domino at the hut: a lens moved round it went into the hut
finish()
