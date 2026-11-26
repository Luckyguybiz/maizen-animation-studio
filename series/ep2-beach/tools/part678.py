"""Parts 6, 7 and 8 of the second video (storyboard.md, shots 113-182).

6: the sister's rage raises a great sand castle out of the beach in three steps; one of its towers comes down on the
   pillagers' plot and buries them; the host admires it; Mikey is left alone with his lump.
7: the fin comes again, to Mikey at the water's edge; he bonks it with his spade: under it the boss; the host
   disqualifies the pillagers, they run into the sea; the host goes to Mikey's lump.
8: on the stage Mikey gets the golden spade for honesty, the sister the emeralds; sunset; Mikey falls asleep on his
   ring and drifts out to sea; a real dolphin pushes him back.
"""
from ep2lib import *

C1, C2, C3 = (52.5, 7.5), (77.5, 7.5), (102.5, 7.5)
GREAT = (52.5, 6.0)
GS = 0.85                                     # the great castle: 11 cells x 0.85 blocks, about 23 studs across
JJ_S = (C1[0] - 6.0, C1[1] + 17.0)            # JJ and the sister south of the great castle
SIS_S = (C1[0] + 2.0, C1[1] + 17.0)
MIK_P = (C2[0] - 4.2, C2[1] + 0.5)
HOST_F = (C2[0] - 6.0, C1[1] + 18.0)          # the host on the field
BOSS_H = (C3[0] - 5.5, C3[1] + 5.5)       # beside the pillagers' castle, not in it
RED = [230, 40, 40]
SUN = 'blocky-sunset'


def great(kind, at=None, **kw):
    return prop(kind, at or [GREAT[0], 0, GREAT[1]], scale=GS, **kw)


PILE = prop('pile', [C2[0], 0, C2[1]], scale=0.4)
BAD = prop('castle_bad', [C3[0], 0, C3[1]], scale=0.4)
HEAP = prop('heap', [C3[0], 0, C3[1]], scale=0.6)

# ================================================================ part 6: the great castle
part('part6')

# 113. she floats over the field, the sand rising round her in a whirl
t = shot(2.0, {'DSIS': actor(*SIS_S, 180, 'float_hover', 'anger', act=cast(0.5, 2.0, 'power_spread', 'float_hover', 0.8), dy=3.0)},
         cam('DSIS', [SIS_S[0] + 16, 6.0, SIS_S[1] + 14], [SIS_S[0], 5.5, SIS_S[1]], 50, move='push', amt=0.15), light=SUN,
         fx=[fx('runes', 'DSIS', 0.0, dur=1.9, hand='Right', color=RED), fx('runes', 'DSIS', 0.0, dur=1.9, hand='Left', color=RED),
             fx('crumbs', 'DSIS', 0.3, tex='sand'), fx('crumbs', 'DSIS', 1.1, tex='sand')], establish=True)
cue(t, 'ambient/weather/thunder1', -8)
cue(t + 0.5, 'block/sand/sand11', -4)

accept('ground DSIS@1', 'сестра парит в воздухе')
for k in (2, 3, 5, 7):
    accept(f'ground DSIS@{k}', 'сестра парит в воздухе')
for k, c in ((3, 'castle_great1'), (5, 'castle_great2'), (7, 'castle_great3')):
    accept(f'wall {c}@{k}', 'замок поднимается из песка')

# 114. she flings her arms wide
t = shot(1.0, {'DSIS': actor(*SIS_S, 180, 'float_hover', 'shout', act=[{'t': 0.1, 'pose': 'power_spread', 'lift': 0.4}], dy=3.0)},
         cam('DSIS', [SIS_S[0] + 1, 7.0, SIS_S[1] + 5], [SIS_S[0], 7.3, SIS_S[1]], 38, punch=0.3, punch_t=0.1, shake=0.4, shake_t=0.15), light=SUN,
         fx=[fx('flash', 'DSIS', 0.12, color=[255, 80, 80])])
say(t + 0.1, 'DSIS', 'HAAA!', 0.8)
cue(t + 0.12, 'random/explode2', -8)

# 115. walls of sand rise out of the beach
t = shot(2.2, {'DSIS': actor(*SIS_S, 0, 'power_spread', 'anger', act=cast(0.1, 2.2, every=0.75), dy=3.0)},
         cam('DSIS', [GREAT[0] - 4, 6.0, GREAT[1] + 40], [GREAT[0], 4.0, GREAT[1]], 52), light=SUN,
         props=[great('castle_great1', at=[GREAT[0], -11, GREAT[1]], to=[GREAT[0], 0, GREAT[1]], tm=0.1, dur=1.6, ease='out')],
         fx=[fx('crumbs', 'DSIS', k, tex='sand') for k in (0.3, 0.9, 1.5)], back=True)
for k in (0.2, 0.5, 0.8, 1.1, 1.4):
    cue(t + k, f'block/sand/sand{12 + int(k * 5)}', -2)
cue(t + 0.1, 'note/bassattack', -4)

# 116. JJ's jaw drops
t = shot(1.0, {'JJ': actor(*JJ_S, 20, 'sit_ground', 'surprise', act=shake(0.0, 1.0, 1.0))},
         cam('JJ', [JJ_S[0] - 1.5, 3.0, JJ_S[1] - 5.5], [JJ_S[0], 2.2, JJ_S[1]], 38), light=SUN,
         fx=[fx('emote', 'JJ', 0.1, icon='exclaim', dur=0.8)])
say(t + 0.1, 'JJ', 'Whoa...', 0.7)

# 117. towers burst up at the corners
t = shot(1.8, {'DSIS': actor(*SIS_S, 0, 'power_spread', 'anger', act=cast(0.2, 1.8, every=0.7), dy=3.0)},
         cam('DSIS', [GREAT[0] + 22, 8.0, GREAT[1] + 30], [GREAT[0], 6.0, GREAT[1]], 52), light=SUN,
         props=[great('castle_great1', t1=0.2), great('castle_great2', at=[GREAT[0], -9, GREAT[1]], to=[GREAT[0], 0, GREAT[1]], tm=0.2, dur=1.2, ease='out')],
         fx=[fx('crumbs', 'DSIS', 0.4, tex='sand')])
for k in (0.3, 0.6, 0.9, 1.2):
    cue(t + k, f'block/sand/sand{2 + int(k * 6)}', -2)

# 118. Mikey drops his spade
t = shot(1.0, {'MIK': actor(*MIK_P, 230, 'hold_item_forward', 'surprise', act=[{'t': 0.2, 'pose': 'shocked_freeze'}])},
         cam('MIK', [MIK_P[0] - 4, 4.5, MIK_P[1] + 4], [MIK_P[0], 4.3, MIK_P[1]], 40), light=SUN,
         props=[PILE, prop('shovel', [MIK_P[0] - 1.8, 2.0, MIK_P[1] - 1.4], to=[MIK_P[0] - 2.2, 0.7, MIK_P[1] - 1.6], tm=0.2, dur=0.4, scale=0.035, spin=90)],
         fx=[fx('emote', 'MIK', 0.2, icon='exclaim', dur=0.7)])
cue(t + 0.55, 'random/anvil_land', -14)

# 119. low: the keep shoots up to the sky, the flag on top
t = shot(2.2, {'DSIS': actor(*SIS_S, 0, 'power_spread', 'anger', act=cast(0.15, 2.2, every=0.75), dy=3.0)},
         cam('DSIS', [GREAT[0] - 6, 1.5, GREAT[1] + 34], [GREAT[0], 14.0, GREAT[1]], 56, move='push', amt=0.1), light=SUN,
         props=[great('castle_great2', t1=0.15), great('castle_great3', at=[GREAT[0], -10, GREAT[1]], to=[GREAT[0], 0, GREAT[1]], tm=0.15, dur=1.2, ease='pop')], back=True)
cue(t + 0.2, 'block/sand/sand20', 0)
cue(t + 1.4, 'ui/toast/challenge_complete', -6)

# 120. she floats down; her eyes are blue again
t = shot(1.6, {'SIS': actor(*SIS_S, 180, 'float_hover', 'joy', act=[{'t': 0.3, 'pose': 'stand_smile'}, {'t': 0.9, 'pose': 'hands_hips'}])},
         cam('SIS', [SIS_S[0] + 2, 4.4, SIS_S[1] + 8], [SIS_S[0], 4.0, SIS_S[1]], 42),
         fx=[fx('sparkles', 'SIS', 0.2)])
cue(t + 0.2, 'random/orb', -6)

# 121. she dusts off her hands
t = shot(1.3, {'SIS': actor(*SIS_S, 180, 'hands_hips', 'smug', act=busy('hands_hips', 'push_hands', 0.0, 1.3, 0.35))},
         cam('SIS', [SIS_S[0] - 2, 4.6, SIS_S[1] + 5.5], [SIS_S[0], 4.4, SIS_S[1]], 38))
say(t + 0.2, 'SIS', 'There. Much better.', 1.1)

# 122. JJ: hearts in his eyes
t = shot(1.3, {'JJ': actor(*JJ_S, 40, 'stand_smile', 'love', act=busy('hand_on_chest', 'jump_joy', 0.0, 1.3, 0.45))},
         cam('JJ', [JJ_S[0] + 1.5, 4.6, JJ_S[1] + 6], [JJ_S[0], 4.4, JJ_S[1]], 40),
         fx=[fx('hearts', 'JJ', 0.1)])
say(t + 0.1, 'JJ', "Sis, you're amazing!", 1.2)

# 123. the pillagers stare up at the castle
t = shot(1.4, {'BOSS': actor(*BOSS_H, -60, 'look_up_at_giant', 'fear', act=shake(0.0, 1.4, 2.0)),
               'P1': actor(BOSS_H[0] + 3.5, BOSS_H[1] + 1.5, -70, 'look_up_at_giant', 'fear', act=shake(0.1, 0.5, 2.0) + [{'t': 0.7, 'pose': 'scared_hands_up'}])},   # his hands go up (a gesture, not knees that shake)
         cam('BOSS', [BOSS_H[0] + 2, 3.0, BOSS_H[1] + 9], [BOSS_H[0], 4.5, BOSS_H[1]], 44), props=[BAD],
         fx=[fx('sweat', 'BOSS', 0.1), fx('sweat', 'P1', 0.2)])

# 124-125. a tower leans over... right at them
t = shot(1.2, {'BOSS': actor(*BOSS_H, -60, 'look_up_at_giant', 'shout', act=[{'t': 0.3, 'pose': 'scream_arms_up'}])},
         cam('BOSS', [BOSS_H[0] - 3, 4.0, BOSS_H[1] + 6], [BOSS_H[0], 4.6, BOSS_H[1]], 40, punch=0.25, punch_t=0.3),
         props=[BAD], fx=[fx('emote', 'BOSS', 0.3, icon='exclaim', dur=0.8)])
say(t + 0.3, 'BOSS', 'Uh-oh.', 0.7)
cue(t + 0.1, 'block/bubble_column/upwards_ambient1', -8)

# 126-127. wide: the tower comes down on their plot in a cloud of sand
t = shot(1.6, {'SIS': actor(*SIS_S, 60, 'hands_hips', 'surprise', act=busy('hands_hips', 'shocked_freeze', 0.0, 1.6, 0.5))},
         cam('SIS', [C3[0] - 26, 9.0, C3[1] + 24], [C3[0] - 6, 4.0, C3[1]], 54, shake=0.5, shake_t=0.8),
         props=[great('castle_great3'), dict(BAD, t1=0.8), dict(HEAP, t0=0.8),
                prop('tower_fall', [GREAT[0] + 10, 6, GREAT[1]], to=[C3[0], 0, C3[1]], tm=0.0, dur=0.8, arc=10, spin=90, scale=0.8, t1=0.85)],
         fx=[fx('flash', 'SIS', 0.8, color=[255, 230, 180])])
cue(t + 0.8, 'random/explode3', -4)
cue(t + 0.85, 'block/sand/sand21', 0)

# 128. three heads sticking out of the heap, dizzy
# (the owner, 26.11, #282: a dull shot): low and close at their faces, the lens pushing in; the chicken's pecks make the
# boss fume and jerk his head, the other two giggle at him
t = shot(2.2, {'BOSS': actor(C3[0] - 1.5, C3[1] + 0.2, 180, 'stand_neutral', 'dizzy', act=[{'t': 1.0, 'face': 'anger'}, {'t': 1.0, 'turn': -25, 'dur': 0.12}, {'t': 1.15, 'turn': 25, 'dur': 0.12},
                                                                                     {'t': 1.4, 'turn': -20, 'dur': 0.12}, {'t': 1.55, 'turn': 20, 'dur': 0.12}], dy=0.7),
               'P1': actor(C3[0] + 1.5, C3[1] - 0.2, 160, 'stand_neutral', 'dizzy', act=[{'t': 1.1, 'face': 'laugh'}, {'t': 1.2, 'turn': -15, 'dur': 0.3}], dy=0.7),
               'P2': actor(C3[0] + 0.1, C3[1] - 1.6, 200, 'stand_neutral', 'dizzy', act=[{'t': 0.5, 'face': 'shout'}, {'t': 1.25, 'face': 'laugh'}], dy=0.7)},
         cam('BOSS', [C3[0] + 1.6, 5.0, C3[1] + 5.2], [C3[0] - 0.4, 4.6, C3[1] - 0.3], 44, move='push', amt=0.15), props=[HEAP]
         # (the owner, #159: the lens was wrong; more effects, funnier that they are stuck): low before the three heads,
         # stars and sweat on all of them, sand spat out, and a chicken strolls over the heap and pecks the boss's helmet
         + critter(['chicken_step1', 'chicken', 'chicken_step2', 'chicken'], [C3[0] + 4.5, C3[1] - 0.5], to=[C3[0] - 0.6, C3[1] - 0.4],
                   t0=0.0, t1=0.9, every=0.12, tm=0.0, dur=0.9, scale=1 / 18, y=4.3)
         + critter(['chicken_peck', 'chicken'], [C3[0] - 0.6, 4.3, C3[1] - 0.4], t0=0.9, every=0.18, scale=1 / 18, yaw=0),
         fx=[fx('dizzy', 'BOSS', 0.1, dur=1.6), fx('dizzy', 'P1', 0.2, dur=1.5), fx('dizzy', 'P2', 0.3, dur=1.4),
             fx('sweat', 'P1', 0.4), fx('sweat', 'P2', 0.6), fx('crumbs', 'P2', 0.5, tex='sand'), fx('poof', 'P2', 0.55, color=[230, 215, 160]),
             fx('crit', 'BOSS', 1.0, count=6), fx('crit', 'BOSS', 1.4, count=6)], yaw_ok=True)
cue(t + 0.3, 'mob/pillager/hurt1', -6)
cue(t + 0.2, 'mob/chicken/say1', -8)
cue(t + 1.0, 'mob/chicken/step1', -6)
cue(t + 1.4, 'mob/chicken/step2', -6)
cue(t + 0.55, 'block/sand/sand4', -6)
accept('hand BOSS@14', 'разбойники закопаны в кучу песка по шею: из неё торчат только головы, это гэг')
for k in (14,):
    for w in ('BOSS', 'P1', 'P2'):
        accept(f'slide {w}@{k}', 'разбойники закопаны в песок по шею, качают головами')
    accept(f'wall BOSS@{k}', 'разбойники закопаны в песок по шею')
    accept(f'wall P1@{k}', 'разбойники закопаны в песок по шею')
    accept(f'wall P2@{k}', 'разбойники закопаны в песок по шею')
    accept(f'ground BOSS@{k}', 'разбойники закопаны в песок по шею')
    accept(f'ground P1@{k}', 'разбойники закопаны в песок по шею')
    accept(f'ground P2@{k}', 'разбойники закопаны в песок по шею')

# 129. the sister: oops... but she smiles
t = shot(1.3, {'SIS': actor(*SIS_S, 70, 'hands_hips', 'smug', act=busy('shrug', 'hands_hips', 0.0, 1.3, 0.5))},
         cam('SIS', [SIS_S[0] + 5, 4.5, SIS_S[1] + 3], [SIS_S[0], 4.3, SIS_S[1]], 38), fx=[fx('sweat', 'SIS', 0.1)])
say(t + 0.1, 'SIS', 'Oops! Hehe.', 0.9)

# 130. JJ laughs and hugs her from the side
t = shot(1.6, {'JJ': actor(SIS_S[0] - 2.4, SIS_S[1], 90, 'laugh_bend', 'laugh', act=[{'t': 0.5, 'pose': 'hug_side_l'}] + shake(0.6, 1.0, 1.0)),
               'SIS': actor(*SIS_S, -90, 'stand_smile', 'joy', act=[{'t': 0.6, 'pose': 'hug_side_r'}] + shake(0.7, 0.9, 1.0))},
         cam('JJ', [SIS_S[0] - 1.2, 4.4, SIS_S[1] + 7], [SIS_S[0] - 1.2, 4.0, SIS_S[1]], 42))
say(t + 0.1, 'JJ', 'Hahaha! Serves them right!', 1.4)

accept('slide JJ@10', 'JJ обнимает сестру сбоку, переступает')

# 131-132. the host comes with his notepad and feels the castle's wall: perfect
# (the manager, #213: he did something odd): he runs up, stops dead and looks up at the great castle, amazed
t = shot(2.2, {'HOST': actor(HOST_F[0] + 6, HOST_F[1], -90, 'run_happy', 'surprise', act=[{'t': 0.0, 'walk': [[GREAT[0] + 14.5, GREAT[1] + 4]], 'dur': 1.4, 'run': True},
                                                                                    {'t': 1.45, 'pose': 'look_up_at_giant', 'face': 'surprise'}, {'t': 1.85, 'pose': 'hands_to_face_shock', 'face': 'joy'},
                                                                                    {'t': 2.45, 'pose': 'look_up_at_giant'}, {'t': 2.95, 'pose': 'hands_to_face_shock'}])},   # (the fit: 3.35 s) his awe on through the tail
         cam('HOST', [GREAT[0] + 24, 5.0, GREAT[1] + 12], [GREAT[0] + 12, 4.0, GREAT[1] + 4], 46), props=[great('castle_great3')],
         fx=[fx('emote', 'HOST', 1.2, icon='exclaim', dur=0.8)])
accept(f'slide HOST@{len(S["shots"])}', 'ведущий бегом подбегает к замку по песку')
say(t + 1.4, 'HOST', 'Magnificent!', 0.8)

# 133-134. he turns, and everyone looks at Mikey's plot, where Mikey stands alone
t = shot(2.0, {'MIK': actor(*MIK_P, 180, 'sad_slump', 'sad', act=busy('sad_slump', 'stand_worried', 0.0, 2.0, 0.7))},
         cam('MIK', [MIK_P[0] + 4, 7.0, MIK_P[1] + 16], [MIK_P[0] + 1, 2.0, MIK_P[1]], 48), props=[PILE, great('castle_great3')])
cue(t + 0.2, 'note/harp', -8)

# 135-137. Mikey small by his lump with its flag; he straightens the flag sadly
t = shot(1.8, {'MIK': actor(*MIK_P, 110, 'sad_slump', 'sad', act=busy('reach_table', 'sad_slump', 0.2, 1.8, 0.6))},
         cam('MIK', [MIK_P[0] - 3, 4.2, MIK_P[1] + 6], [MIK_P[0] + 1, 3.0, MIK_P[1]], 40), props=[PILE], fx=[fx('sweat', 'MIK', 0.3)])
say(t + 0.4, 'MIK', 'Mine is... kinda small.', 1.3)

# 138. JJ notices and feels sorry for him
t = shot(1.3, {'JJ': actor(*JJ_S, 60, 'stand_smile', 'worry', act=busy('stand_worried', 'head_tilt_curious', 0.0, 1.3, 0.6))},
         cam('JJ', [JJ_S[0] + 4.5, 4.6, JJ_S[1] + 4], [JJ_S[0], 4.4, JJ_S[1]], 40))
say(t + 0.2, 'JJ', 'Poor Mikey...', 0.9)

# 139-140. far out at sea behind Mikey, the fin again
# (the owner, #161: «ничего не кинул в акулу, просто протянул руку»): he sees the fin, winds up and throws his bucket at it:
# it flies in an arc and lands on the fin with a splash; the fin ducks and swims on
FIN6_TO = (MIK_P[0] + 4, -38)
t = shot(2.2, {'MIK': actor(*MIK_P, yaw_to(MIK_P, FIN6_TO), 'sad_slump', 'surprise',
                            act=[{'t': 0.3, 'pose': 'wind_up_r', 'face': 'anger'}, {'t': 0.8, 'pose': 'throw_up_r'}],
                            props=[{'kind': 'bucket', 'hand': 'Right', 'scale': 0.35, 't1': 0.85}])},
         cam('MIK', [MIK_P[0] - 7, 4.4, MIK_P[1] + 5], [MIK_P[0] + 1, 3.0, MIK_P[1] - 6], 58),   # over his shoulder: he, the arc of the bucket, the fin
         props=[PILE, prop('bucket', [MIK_P[0] + 0.6, 4.2, MIK_P[1] - 0.8], to=[FIN6_TO[0], 1.0, FIN6_TO[1] + 1], tm=0.85, dur=0.9, arc=6, spin=540, scale=0.035, t0=0.85, t1=1.8)]
         + swim('fin', (MIK_P[0] + 30, -62), FIN6_TO, 2.2, scale=0.14)[0],
         fx=swim('fin', (MIK_P[0] + 30, -62), FIN6_TO, 2.2, scale=0.14)[1] + [{'type': 'splash', 't': 1.75, 'at': [FIN6_TO[0], SEA_Y + 0.2, FIN6_TO[1] + 1], 'count': 24},
                                                                             fx('emote', 'MIK', 0.1, icon='exclaim', dur=0.6)], yaw_ok=True, back=True)
cue(t + 0.85, 'entity/player/attack/sweep1', -6)
cue(t + 1.75, 'liquid/splash', -4)
cue(t + 0.3, 'note/bass', -4)
cue(t + 1.1, 'note/bass', -4)

# 141-142. the sister sees it
t = shot(1.2, {'SIS': actor(*SIS_S, 20, 'stand_smile', 'surprise', act=[{'t': 0.1, 'pose': 'point_forward'}, {'t': 1.3, 'pose': 'angry_fists', 'face': 'anger'}])},   # then her fists clench (the shot grows with its line)
         cam('SIS', [SIS_S[0] + 2, 4.6, SIS_S[1] - 5.5], [SIS_S[0], 4.4, SIS_S[1]], 38),
         fx=[fx('emote', 'SIS', 0.1, icon='exclaim', dur=0.9)])
say(t + 0.2, 'SIS', 'That fin again!', 0.9)
exec(action('part6'))
# the sister's rage holds her up in the air (the owner, 25.11, #86, #87: «девушка левитирует», «нужно эффекты добавить»):
# whenever she floats, the power that lifts her is seen: red sparks of magic round her body, a column of them under her
# feet down to the sand, sand whirling up from the ground under her, red sparks bursting off her now and then
for sh in S['shots']:
    for who, a in sh['actors'].items():
        pl = a['place']
        if who != 'DSIS' or len(pl) < 4 or pl[3] <= 0.5:
            continue
        x, z, h = pl[0], pl[1], pl[3]
        d = sh['dur'] + 2.0                       # to the end of the shot, however long its lines make it
        sh.setdefault('fx', []).extend([
            fx('spell', 'DSIS', 0.0, dur=d, rate=18, color=RED),
            {'type': 'spell', 't': 0.0, 'dur': d, 'rate': 14, 'color': RED, 'at': [x, h * 0.55, z]},
            {'type': 'spell', 't': 0.0, 'dur': d, 'rate': 10, 'color': [255, 140, 60], 'at': [x, 0.4, z]},
            fx('smoke', 'DSIS', 0.0, dur=d, rate=3, color=[120, 20, 20], size=0.9),
        ] + [{'type': 'crumbs', 't': round(k * 0.5, 2), 'at': [x, 0.3, z], 'tex': 'sand'} for k in range(int(d / 0.5))]
          + [fx('spark', 'DSIS', round(0.3 + k * 0.7, 2), color=RED, count=10) for k in range(int(d / 0.7))])
# (the manager, #212: the castle of the last shot was gone in the next): once whole, the great castle is a prop of every
# later shot of the part (a prop exists only in the shots that list it)
_whole = False
for sh in S['shots']:
    kinds = [q.get('kind') for q in sh.get('props', [])]
    if 'castle_great3' in kinds:
        _whole = True
    elif _whole and not any(str(k).startswith('castle_great') for k in kinds):
        sh.setdefault('props', []).append(great('castle_great3'))
done()

# ================================================================ part 7: the fin unmasked
# Staged anew on 25.11 (the owner, #162: «полностью переработать сцену, сделать качественной максимально»; #147: they
# ran through the rocks): every body turned to what the shot is about (yaw_to), the things in hands and on heads worn
# (the spade, the fin), actions with things instead of two poses in turn, the lenses on the faces, the pillagers' way
# into the sea clear of the rocks. The order of the lines is kept: the takes are named by it.
part('part7')
EDGE = (MIK_P[0] + 2, -21.0)          # Mikey at the water's edge, on the wet sand
FIN_AT = (EDGE[0] + 1.5, -29.0)       # the fin in the water right before him
BW = (FIN_AT[0], FIN_AT[1] - 1.5)     # the boss under it, standing up in the sea
HERE = (EDGE[0], EDGE[1] + 2.5)       # where the others come to stand, on the sand behind Mikey (clear of the row of posts at z -13.5)
JJ7, SIS7, HOST7 = (HERE[0] - 4.0, HERE[1] + 1.0), (HERE[0] - 1.0, HERE[1] + 2.0), (HERE[0] + 3.0, HERE[1] + 1.5)
SPADE7 = {'kind': 'spade', 'hand': 'Right', 'scale': 0.07}
FIN_HEAD = {'kind': 'fin_helmet', 'part': 'Head', 'at': [0, 0.85, 0.1], 'scale': 0.1, 'turn': [0, -90, 0]}
FIN_HAND = {'kind': 'fin_helmet', 'part': 'Right Arm', 'at': [0, -1.3, -0.3], 'scale': 0.08, 'turn': [0, -90, 0]}


def front(who_at, look_at, dist=7.0, h=4.4, side=2.0, aim=None):
    """a lens before a body that faces `look_at`: `dist` studs out along its gaze, `side` to its right"""
    import math
    dx, dz = look_at[0] - who_at[0], look_at[1] - who_at[1]
    n = math.hypot(dx, dz) or 1
    fx_, fz_ = dx / n, dz / n
    eye = [who_at[0] + dist * fx_ - side * fz_, h, who_at[1] + dist * fz_ + side * fx_]
    return eye, [who_at[0], aim if aim is not None else h - 0.2, who_at[1]]


# 143. wide: Mikey walks down to the water with his spade; far out, the fin turns towards him
# (the manager, 26.11, #307: «у него не должно быть ведра, когда он подходит, он уже выкинул его в прошлой сцене»: his
# bucket went at the fin at the end of part 6, the owner's #161; he comes down to the water with his spade, to fight it)
M0 = (EDGE[0] - 1, EDGE[1] + 12)
t = shot(2.2, {'MIK': actor(*M0, yaw_to(M0, EDGE), 'stand_worried', 'anger',
                            act=[{'t': 0.0, 'walk': [list(EDGE)], 'dur': 1.8}, {'t': 1.9, 'pose': 'look_down'}],
                            props=[SPADE7])},
         cam('MIK', [EDGE[0] + 13, 6.5, EDGE[1] + 10], [EDGE[0] + 1, 1.8, EDGE[1] - 6], 50),
         props=swim('fin', (EDGE[0] + 30, -62), FIN_AT, 2.2, scale=0.14)[0], fx=swim('fin', (EDGE[0] + 30, -62), FIN_AT, 2.2, scale=0.14)[1],
         establish=True, yaw_ok=True)
for k in (0.3, 0.8, 1.3):
    cue(t + k, f'block/sand/sand{3 + int(k * 3)}', -12)
cue(t + 0.6, 'note/bass', -4)
cue(t + 1.5, 'note/bass', -3)

# 144. he looks up from the water at his feet: the fin is right before him (over the fin, on his face)
t = shot(1.2, {'MIK': actor(*EDGE, yaw_to(EDGE, FIN_AT), 'look_down', 'fear', act=[{'t': 0.15, 'pose': 'jolt_startle', 'lift': 0.3}], props=[SPADE7])},   # (#307: the spade he came down with, as in the shots either side)
         cam('MIK', [FIN_AT[0] + 1.5, 3.4, FIN_AT[1] - 2.0], [EDGE[0], 4.0, EDGE[1]], 42, punch=0.25, punch_t=0.15),
         props=fin_bob('fin_helmet', FIN_AT, 1.4, scale=0.14, yaw=90),   # the fin bobs and wags (#254)
         fx=[fx('sweat', 'MIK', 0.15), fx('emote', 'MIK', 0.15, icon='exclaim', dur=0.8)], yaw_ok=True)
say(t + 0.1, 'MIK', 'Eep!', 0.6)                      # (cut by the editor's map; said here to keep the takes' names)
cue(t + 0.15, 'note/bassattack', -4)

# 145. eyes shut, he swings his spade at it: BONG, a ring of crits
t = shot(1.3, {'MIK': actor(*EDGE, yaw_to(EDGE, FIN_AT), 'wind_up_r', 'closed', act=[{'t': 0.35, 'pose': 'punch_r', 'face': 'shout'}], props=[SPADE7])},
         cam('MIK', [EDGE[0] - 7.0, 4.0, EDGE[1] - 3.0], [EDGE[0] + 0.8, 2.6, EDGE[1] - 4.5], 48, shake=0.5, shake_t=0.4),   # from his side: the spade and the fin
         props=fin_bob('fin_helmet', FIN_AT, 1.4, scale=0.14, yaw=90),   # the fin bobs and wags (#254)
         fx=[fx('crit', 'MIK', 0.4, count=14), fx('flash', 'MIK', 0.4, color=[255, 255, 255])], yaw_ok=True)
say(t + 0.35, 'MIK', 'Take THAT!', 0.8)
cue(t + 0.4, 'block/bell/bell_use01', 0)

# 146-147. the fin flies off his head: under it, the boss's helmet; he stands up out of the sea, dizzy, stars round him
t = shot(1.9, {'BOSS': actor(*BW, yaw_to(BW, EDGE), 'dizzy_sway', 'dizzy', act=[{'t': 0.0, 'lift': 0.6, 'dur': 0.4}], dy=-2.5,
                             wear=[dict(FIN_HEAD, t1=0.2)])},
         cam('BOSS', [BW[0] - 4.5, 3.6, BW[1] + 7.0], [BW[0], 3.0, BW[1]], 42),
         props=[prop('fin_helmet', [BW[0], 3.4, BW[1]], to=[BW[0] + 9, 9, BW[1] - 7], tm=0.2, dur=0.8, spin=600, scale=0.1, t0=0.2, t1=1.0)],
         fx=[fx('dizzy', 'BOSS', 0.3, dur=1.5), {'type': 'splash', 't': 0.0, 'on': 'BOSS', 'count': 14}, fx('crit', 'BOSS', 0.2, count=8)], yaw_ok=True)
cue(t, 'liquid/splash', -4)
cue(t + 0.4, 'mob/pillager/hurt2', -6)
for g in ('wall', 'ground'):
    accept(f'{g} BOSS@4', 'главарь стоит в воде по пояс')
accept('hand MIK@1', 'Майки идёт к воде с лопатой в руке')
accept('hand MIK@5', 'Майки опускает лопату после удара')
accept('hand HOST@10', 'ведущий поднимает отобранный плавник')

# 148. Mikey opens one eye: a pillager?
t = shot(1.1, {'MIK': actor(*EDGE, yaw_to(EDGE, BW), 'punch_r', 'surprise', act=[{'t': 0.3, 'pose': 'stand_worried'}], props=[SPADE7])},
         cam('MIK', *front(EDGE, BW, 5.5, 4.4, 1.5), 40), fx=[fx('emote', 'MIK', 0.2, icon='question', dur=0.8)], yaw_ok=True)
say(t + 0.1, 'MIK', 'Huh?', 0.5)                      # (cut)

# 149. JJ, the sister and the host run up from the field behind him, their faces to us
t = shot(1.9, {'JJ': actor(JJ7[0], JJ7[1] + 16, 0, 'run_happy', 'surprise', act=[{'t': 0.0, 'walk': [list(JJ7)], 'dur': 1.6, 'run': True}]),
               'SIS': actor(SIS7[0], SIS7[1] + 17, 0, 'run_happy', 'surprise', act=[{'t': 0.1, 'walk': [list(SIS7)], 'dur': 1.6, 'run': True}]),
               'HOST': actor(HOST7[0], HOST7[1] + 15, 0, 'stand_neutral', 'surprise', act=[{'t': 0.2, 'walk': [list(HOST7)], 'dur': 1.6}])},
         cam('JJ', [HERE[0] + 1, 4.2, HERE[1] - 7], [HERE[0], 3.2, HERE[1] + 8], 52), yaw_ok=True)
for k in range(0, 16, 3):
    cue(t + k / 10, f'block/sand/sand{1 + k % 12}', -12)

# 150. the sister sees it all and points at the boss in the water
t = shot(1.4, {'SIS': actor(*SIS7, yaw_to(SIS7, BW), 'angry_shout_point', 'anger'),
               'JJ': actor(*JJ7, yaw_to(JJ7, BW), 'stand_worried', 'surprise')},
         cam('SIS', *front(SIS7, BW, 6.5, 4.6, 3.0), 44), gaze={'on': 'SIS', 'who': ['JJ']}, yaw_ok=True)
say(t + 0.1, 'SIS', "You're the shark!", 1.2)

# 151. a white flash of memory: this morning, the fin at Mikey's ring
MX, MZ = SEA_MIK
t = shot(1.6, {'MIKF': actor(MX, MZ, 160, 'idle_relaxed', 'closed', act=snore(0.0, 1.6), dy=-1.9)},
         cam('MIKF', [MX - 10, 7.0, MZ + 18], [MX + 6, 0.5, MZ - 3], 48),
         props=swim('fin', (MX + 30, MZ - 5), (MX + 12, MZ - 3), 1.6, scale=0.14)[0],
         fx=[fx('flash', 'MIKF', 0.0, color=[255, 255, 255])] + swim('fin', (MX + 30, MZ - 5), (MX + 12, MZ - 3), 1.6, scale=0.14)[1], light='blocky-golden', yaw_ok=True)
cue(t, 'entity/player/attack/sweep3', -4)
for g in ('wall', 'ground'):
    accept(f'{g} MIKF@8', 'Майки в воде по пояс на кольце')

# 152. JJ folds his arms and glares at the boss
t = shot(1.2, {'JJ': actor(*JJ7, yaw_to(JJ7, BW), 'angry_fists', 'anger', act=[{'t': 0.3, 'pose': 'arms_crossed_annoyed'}])},
         cam('JJ', *front(JJ7, BW, 5.5, 4.6, 1.5), 40), fx=[fx('angry', 'JJ', 0.3)], yaw_ok=True)
say(t + 0.1, 'JJ', 'You faked it!', 1.0)              # (cut)

# 153. the boss wades out with his fin in his hand; the host takes it from him and holds it up: cheaters
BOSS_OUT = (EDGE[0] + 4.5, EDGE[1] - 1.0)
t = shot(1.8, {'HOST': actor(*HOST7, yaw_to(HOST7, BOSS_OUT), 'reach_table', 'anger', act=[{'t': 0.7, 'pose': 'hold_high'}],
                             wear=[dict(FIN_HAND, t0=0.7)]),
               'BOSS': actor(*BOSS_OUT, yaw_to(BOSS_OUT, HOST7), 'hold_out_r', 'sad', act=[{'t': 0.7, 'pose': 'sad_slump'}],
                             wear=[dict(FIN_HAND, t1=0.7)])},
         cam('HOST', [(HOST7[0] + BOSS_OUT[0]) / 2 + 6.5, 4.4, (HOST7[1] + BOSS_OUT[1]) / 2 - 3.5], [(HOST7[0] + BOSS_OUT[0]) / 2, 3.8, (HOST7[1] + BOSS_OUT[1]) / 2], 48),   # from the sea side: both in profile, the fin between them
         gaze={'on': 'BOSS', 'who': ['HOST']}, yaw_ok=True)
say(t + 0.2, 'HOST', 'Cheaters! You are out!', 1.3)
cue(t + 0.7, 'random/pop', -6)

# 154. close: the host points off the beach, the boss flinches
t = shot(1.2, {'HOST': actor(*HOST7, yaw_to(HOST7, BOSS_OUT), 'stand_neutral', 'anger', act=[{'t': 0.05, 'pose': 'point_right'}], wear=[FIN_HAND]),   # the point is a move, not a pose that stands
               'BOSS': actor(*BOSS_OUT, yaw_to(BOSS_OUT, HOST7), 'sad_slump', 'fear', act=[{'t': 0.3, 'pose': 'flinch', 'lift': 0.2}])},
         cam('HOST', *front(HOST7, BOSS_OUT, 6.0, 4.8, -2.5), 42), yaw_ok=True)
cue(t + 0.2, 'note/bassattack', -6)

# 155-156. the three pillagers run off crying, straight into the sea (a lane clear of the rocks: #147), splash
PL = (C3[0] + 20, -12.0)
# (the owner's #304 in part 8b, the same here by the check of who walks on the sea: the boss ran on over the sea for its
# last 0.4 s, the engine's sea being solid blocks at its top): they run to the stones at the edge (the sea begins at z
# -30.5 on the boss's lane, -33 on the others') and leap in head first, the shot ending as they come down in the spray
def _flee(x, z0, t0):
    return [{'t': t0, 'walk': [[x, -29.0]], 'dur': 1.75, 'run': True},
            {'t': t0 + 1.8, 'pose': 'swim_a', 'lift': 1.0, 'dur': 2.28 - t0 - 1.8}, {'t': t0 + 1.8, 'move': [0.0, -4.5], 'dur': 2.28 - t0 - 1.8}]
t = shot(2.3, {'BOSS': actor(PL[0] - 6, PL[1] + 8, 0, 'run_scared', 'cry', act=_flee(PL[0] - 6, PL[1] + 8, 0.0)),
               'P1': actor(PL[0], PL[1] + 10, 0, 'run_scared', 'cry', act=_flee(PL[0], PL[1] + 10, 0.05)),
               'P2': actor(PL[0] + 6, PL[1] + 9, 0, 'run_scared', 'cry', act=_flee(PL[0] + 6, PL[1] + 9, 0.1))},
         cam('BOSS', [PL[0] - 20, 6.0, PL[1] - 2], [PL[0], 2.0, PL[1] - 12], 52),
         fx=[{'type': 'splash', 't': k, 'at': [x, SEA_Y + 0.2, -33.5], 'count': 22} for k, x in ((2.22, PL[0] - 6), (2.25, PL[0]), (2.27, PL[0] + 6))]
         + [fx('tears', 'BOSS', 0.0, dur=1.6)], yaw_ok=True)
say(t + 0.2, 'BOSS', 'Waaah! Run!', 1.0)
for k in (2.22, 2.25, 2.27):
    cue(t + k, 'liquid/splash2', -4)
for w in ('BOSS', 'P1', 'P2'):
    for g in ('slide', 'wall', 'ground'):
        accept(f'{g} {w}@12', 'разбойники убегают в море и плюхаются в воду')

# 157. everyone laughs, turned to each other, Mikey with his spade up
t = shot(1.4, {'JJ': actor(*JJ7, yaw_to(JJ7, EDGE), 'laugh_bend', 'laugh', act=[{'t': 0.5, 'pose': 'point_laugh'}]),
               'SIS': actor(*SIS7, yaw_to(SIS7, EDGE), 'point_laugh', 'laugh', act=[{'t': 0.6, 'pose': 'laugh_bend'}]),
               'MIK': actor(*EDGE, yaw_to(EDGE, (EDGE[0] + 2, EDGE[1] - 8)) + 0, 'hands_up_small', 'laugh', act=[{'t': 0.0, 'lift': 0.5, 'dur': 0.4}], props=[SPADE7])},
         cam('MIK', [EDGE[0] + 2, 4.4, EDGE[1] - 8], [EDGE[0] - 1, 3.6, (EDGE[1] + JJ7[1]) / 2], 54),   # from the water: all three faces
         fx=[fx('sparkles', 'MIK', 0.1)], yaw_ok=True)
say(t + 0.1, 'MIK', 'Hahaha!', 0.8)                   # (cut)

# 158. the host walks over to Mikey's little lump on his plot and studies it, a hand on his chin
LUMP_H = (C2[0] + 3.0, C2[1] + 1.5)
H0 = (C2[0] + 8, C2[1] - 4)
t = shot(2.0, {'HOST': actor(*H0, yaw_to(H0, LUMP_H), 'stand_neutral', 'surprise',
                             act=[{'t': 0.0, 'walk': [list(LUMP_H)], 'dur': 0.9}, {'t': 1.0, 'pose': 'thinking_chin'}])},
         cam('HOST', [C2[0] + 2.0, 4.0, C2[1] + 10], [C2[0] + 1.5, 2.6, C2[1]], 46), props=[PILE], yaw_ok=True)
cue(t + 1.0, 'note/pling', -8)

# 159. Mikey waits by his lump, his hands together
MIK7 = (C2[0] - 3.0, C2[1] + 1.5)
t = shot(1.2, {'MIK': actor(*MIK7, yaw_to(MIK7, LUMP_H), 'stand_worried', 'worry', act=[{'t': 0.4, 'pose': 'hand_on_chest'}])},
         cam('MIK', *front(MIK7, LUMP_H, 5.5, 4.6, -1.5), 40), props=[PILE], fx=[fx('sweat', 'MIK', 0.2)], yaw_ok=True)

# 160. the host turns to him, nods and puts a hand on his shoulder: you built it yourself (#162: the two face each other,
# the lump between them, the lens to the side of both)
t = shot(1.8, {'HOST': actor(*LUMP_H, yaw_to(LUMP_H, MIK7), 'head_tilt_curious', 'joy', act=[{'t': 0.9, 'pose': 'hold_out_r'}]),
               'MIK': actor(*MIK7, yaw_to(MIK7, LUMP_H), 'stand_worried', 'worry', act=[{'t': 1.0, 'face': 'surprise'}])},
         cam('MIK', [(LUMP_H[0] + MIK7[0]) / 2, 4.4, C2[1] + 10], [(LUMP_H[0] + MIK7[0]) / 2, 3.8, C2[1] + 1.5], 44), props=[PILE],
         gaze={'on': 'HOST', 'who': ['MIK']}, yaw_ok=True)
say(t + 0.3, 'HOST', 'Young man... you built it yourself. Honestly.', 1.6)

# 161. Mikey: me? (his hand to his chest, a question)
t = shot(1.1, {'MIK': actor(*MIK7, yaw_to(MIK7, LUMP_H), 'hand_on_chest', 'surprise', act=[{'t': 0.0, 'lift': 0.3, 'dur': 0.3}])},
         cam('MIK', *front(MIK7, LUMP_H, 5.0, 4.6, -1.5), 38), fx=[fx('emote', 'MIK', 0.1, icon='question', dur=0.8)], yaw_ok=True)
say(t + 0.1, 'MIK', 'Me?!', 0.6)

# 162. the host points at the stage behind him: up you come
t = shot(1.4, {'HOST': actor(*LUMP_H, yaw_to(LUMP_H, MIK7), 'point_forward', 'joy', act=[{'t': 0.2, 'pose': 'point_right'}, {'t': 1.3, 'pose': 'wave_hi'}, {'t': 1.9, 'turn': -70, 'dur': 0.6, 'pose': 'stand_smile'}])},   # then he waves them up and turns to the stage
         cam('HOST', *front(LUMP_H, MIK7, 6.0, 4.6, 2.0), 42), yaw_ok=True)
say(t + 0.1, 'HOST', 'To the stage!', 0.9)
cue(t + 0.3, 'note/trumpet', -6)
for _k in (2, 3):
    accept(f'wall fin_helmet@{_k}', 'плавник покачивается в воде, его низ под водой')
exec(action('part7'))
done()

# ================================================================ part 8: the end
part('part8')
accept('wall MIK@2', 'Майки прижимает золотую лопатку к груди')
accept('slide MIK@6', 'Майки прыгает от радости на сцене')
ST = (75.0, 61.0)
MIK_ST = (ST[0], ST[1])
HOST_ST = (ST[0] + 3.4, ST[1])
JJ_ST, SIS_ST = (ST[0] - 6.0, ST[1] + 0.5), (ST[0] - 3.2, ST[1] + 0.5)
SAND = (C2[0], -18.0)                  # the three on the sand by the water at sunset, facing the sea

# 163. the stage, wide and low: the host, Mikey, JJ and the sister; fanfare
t = shot(2.4, {'HOST': actor(*HOST_ST, 0, 'open_palms_explain', 'joy', act=busy('open_palms_explain', 'point_up', 0.0, 2.4, 0.6), dy=STAGE_Y),
               'MIK': actor(*MIK_ST, 0, 'stand_worried', 'joy', act=busy('stand_smile', 'hand_on_chest', 0.0, 2.4, 0.7), dy=STAGE_Y),
               'JJ': actor(*JJ_ST, 0, 'stand_smile', 'joy', act=busy('stand_smile', 'fist_pump', 0.2, 2.4, 0.7), dy=STAGE_Y),
               'SIS': actor(*SIS_ST, 0, 'stand_smile', 'joy', act=busy('hands_hips', 'stand_smile', 0.3, 2.4, 0.7), dy=STAGE_Y)},
         cam('MIK', [ST[0] - 4, 4.0, ST[1] - 26], [ST[0] - 1, 6.0, ST[1]], 48, move='push', amt=0.15), establish=True)
for k in (0.0, 0.25, 0.5, 0.9):
    cue(t + k, 'note/trumpet', -6)
say(t + 0.3, 'HOST', 'The golden spade goes to... Mikey! For honesty!', 2.0)

# 164. the host hands Mikey the golden spade
# (the golden spade of the game, held: in the host's hand, then in Mikey's, clear of his face)
t = shot(1.8, {'HOST': actor(*HOST_ST, -45, 'hold_out_r', 'joy', act=busy('hold_out_r', 'stand_smile', 0.0, 1.8, 0.8), dy=STAGE_Y,
                             props=[{'kind': 'spade_gold', 'hand': 'Right', 'scale': 0.09, 't1': 0.6}]),
               'MIK': actor(*MIK_ST, 45, 'stand_smile', 'surprise', act=[{'t': 0.6, 'pose': 'stand_smile', 'face': 'joy'}], dy=STAGE_Y,
                            props=[{'kind': 'spade_gold', 'hand': 'Right', 'scale': 0.09, 't0': 0.6}])},
         cam('MIK', [ST[0] + 1.7, 7.0, ST[1] - 8], [ST[0] + 1.7, 6.6, ST[1]], 42), fx=[fx('sparkles', 'MIK', 0.6)])
cue(t + 0.6, 'random/levelup', -8)

# 165. Mikey holds the spade up, crying with joy
# (the sheet, 26.11: the golden spade hung over his raised fist: it was a prop standing in the air): in his hand
t = shot(1.8, {'MIK': actor(*MIK_ST, 0, 'hold_up_trophy', 'cry', act=[{'t': 0.9, 'pose': 'jump_joy', 'lift': 0.5, 'dur': 0.4}], dy=STAGE_Y, props=[{'kind': 'spade_gold', 'hand': 'Right'}])},
         cam('MIK', [ST[0] - 2.0, 6.8, ST[1] - 8.5], [ST[0], 7.4, ST[1]], 42),
         fx=[fx('tears', 'MIK', 0.1, dur=1.6), fx('hearts', 'MIK', 0.6), fx('sparkles', 'MIK', 0.2)])
say(t + 0.2, 'MIK', "I won! I really won!", 1.3)
cue(t + 0.1, 'mob/pillager/celebrate1', -40)

# 166. the emeralds go to the sister, for the great castle
# (the sheet, 26.11: the host spoke with the back of his head to us): both turned to the hall, the lens before them
t = shot(1.6, {'HOST': actor(*HOST_ST, yaw_to(HOST_ST, (ST[0] - 3, ST[1] - 10)), 'point_right', 'joy', act=[{'t': 0.7, 'pose': 'open_palms_explain'}], dy=STAGE_Y),
               'SIS': actor(*SIS_ST, yaw_to(SIS_ST, (ST[0] + 1, ST[1] - 10)), 'stand_smile', 'surprise', act=[{'t': 0.5, 'pose': 'jump_joy', 'face': 'joy', 'lift': 0.4}], dy=STAGE_Y),
               # (the engine's vanish, 27.11: the winner had gone from the middle of the stage) he claps her on with his spade
               'MIK': actor(*MIK_ST, yaw_to(MIK_ST, HOST_ST), 'stand_smile', 'joy', act=busy('stand_smile', 'fist_pump', 0.3, 1.6, 0.6), dy=STAGE_Y, props=[{'kind': 'spade_gold', 'hand': 'Right'}])},
         cam('SIS', [ST[0], 7.0, ST[1] - 10], [ST[0], 6.0, ST[1]], 44), yaw_ok=True, gaze={'on': 'HOST', 'who': ['MIK']},
         props=[prop('prize', [ST[0] - 7.5, STAGE_Y, ST[1] - 2.6], scale=0.5)])
say(t + 0.1, 'HOST', 'And the emeralds for the greatest castle!', 1.5)

# 167. she shares them out among the three
t = shot(1.6, {'SIS': actor(*SIS_ST, 0, 'hold_out_r', 'joy', act=busy('hold_out_r', 'stand_smile', 0.0, 1.6, 0.5), dy=STAGE_Y),
               'JJ': actor(*JJ_ST, 20, 'stand_smile', 'joy', act=busy('fist_pump', 'stand_smile', 0.2, 1.6, 0.6), dy=STAGE_Y),
               'MIK': actor(*MIK_ST, yaw_to(MIK_ST, SIS_ST), 'stand_smile', 'joy', act=busy('stand_smile', 'fist_pump', 0.4, 1.6, 0.6), dy=STAGE_Y, props=[{'kind': 'spade_gold', 'hand': 'Right'}])},   # (vanish) he gets his share
         cam('SIS', [ST[0] - 4.6, 7.0, ST[1] - 7], [ST[0] - 4.6, 6.4, ST[1]], 42), gaze={'on': 'SIS', 'who': ['MIK']},   # (the standard's gaze: the part's yaws are mirrored, his turned him away from her)
         props=[prop('prize', [ST[0] - 8.0, STAGE_Y, ST[1] - 2.6], scale=0.4)])
say(t + 0.1, 'SIS', 'One for you, one for me, one for Mikey!', 1.5)
cue(t + 0.5, 'random/orb', -6)
cue(t + 0.9, 'random/orb', -6)

# 168. all three jump for joy
t = shot(1.6, {'MIK': actor(*MIK_ST, 0, 'jump_joy', 'laugh', act=[{'t': k, 'lift': 0.6} for k in (0.0, 0.5, 1.0)] + busy('jump_joy', 'fist_pump', 0.0, 1.6, 0.5), dy=STAGE_Y, props=[{'kind': 'spade_gold', 'hand': 'Right'}]),   # (the spade in his hand on: the standard's continuity)
               'JJ': actor(*JJ_ST, 0, 'jump_joy', 'laugh', act=[{'t': k, 'lift': 0.6} for k in (0.1, 0.6, 1.1)] + busy('fist_pump', 'jump_joy', 0.0, 1.6, 0.5), dy=STAGE_Y),
               'SIS': actor(*SIS_ST, 0, 'jump_joy', 'laugh', act=[{'t': k, 'lift': 0.6} for k in (0.2, 0.7, 1.2)] + busy('jump_joy', 'stand_smile', 0.0, 1.6, 0.5), dy=STAGE_Y)},
         cam('JJ', [ST[0] - 3, 5.0, ST[1] - 16], [ST[0] - 3, 6.0, ST[1]], 46),
         gaze={'at': [ST[0] - 3, 5.0, ST[1] - 16], 'who': ['MIK', 'JJ', 'SIS']},   # (the coordinator 27.11: her line ran into the jump and turned her head and Mikey's from the lens) to the lens
         fx=[fx('sparkles', 'MIK', 0.2), fx('hearts', 'SIS', 0.6)])
say(t + 0.1, 'JJ', 'Woo-hoo!', 0.8)
cue(t, 'ui/toast/challenge_complete', -6)

for k in (3, 6):
    accept(f'ground MIK@{k}', 'Майки прыгает от радости на сцене')

accept('slide MIK@3', 'Майки прыгает на сцене с лопаткой')
accept('slide JJ@6', 'прыжки от радости на сцене')
accept('slide SIS@6', 'прыжки от радости на сцене')

exec(action('part8'))
done()

# ================================================================ part 8b: the sunset (after the snack stand, part8s)
part('part8b')

accept('sight MIKF@11', 'дельфин проплывает между Майки и объективом')
for _d in ('dolphin', 'dolphin_up', 'dolphin_down'):
    accept(f'wall {_d}@11', 'дельфин ныряет в воду и плывёт у поверхности')
    accept(f'ground {_d}@11', 'дельфин ныряет в воду и плывёт у поверхности')

# 169. the sunset over the sea, a slow drift
t = shot(3.0, {'JJ': actor(SAND[0] - 2, SAND[1], 0, 'sit_ground', 'joy', act=busy('sit_ground', 'sit_relaxed', 0.0, 3.0, 1.0)),
               'SIS': actor(SAND[0] + 1, SAND[1], 0, 'sit_ground', 'joy', act=busy('sit_relaxed', 'sit_ground', 0.3, 3.0, 1.0))},
         cam('JJ', [SAND[0] + 10, 5.0, SAND[1] + 14], [SAND[0], 3.0, SAND[1] - 30], 50, move='drift_l', amt=0.2), light=SUN, establish=True)
cue(t + 0.2, 'note/harp', -10)

# 170. the three on the sand watching the sea, from the water
t = shot(2.4, {'JJ': actor(SAND[0] - 2, SAND[1], 0, 'sit_ground', 'joy', act=busy('sit_relaxed', 'sit_ground', 0.0, 2.4, 0.8)),
               'SIS': actor(SAND[0] + 1, SAND[1], 0, 'sit_ground', 'joy', act=busy('sit_ground', 'sit_relaxed', 0.2, 2.4, 0.8)),
               'MIKF': actor(SAND[0] + 5, SAND[1] - 10, 0, 'idle_relaxed', 'joy', act=[{'t': 0.8, 'pose': 'hold_up_trophy'}], dy=-1.9)},   # (the owner, #268: he sat legless on the sand): out in the water
         cam('JJ', [SAND[0] + 2, 4.6, SAND[1] - 24], [SAND[0] + 1.5, 2.2, SAND[1] - 3], 46), light=SUN,
         props=[prop('shovel_gold', [SAND[0] + 5.6, 3.6, SAND[1] - 10.6], scale=0.04)])
accept('wall MIKF@2', 'Майки по пояс в воде на кольце')
accept('ground MIKF@2', 'Майки по пояс в воде на кольце')

# 171. JJ smiles at his sister
t = shot(1.6, {'JJ': actor(SAND[0] - 2, SAND[1], 30, 'sit_ground', 'joy', act=busy('sit_relaxed', 'sit_point', 0.0, 1.6, 0.6))},
         cam('JJ', [SAND[0] - 1, 2.6, SAND[1] - 5], [SAND[0] - 2, 2.4, SAND[1]], 38), light=SUN)
say(t + 0.2, 'JJ', 'Thanks for today, sis.', 1.2)

# 172. she smiles back, blushing
t = shot(1.6, {'SIS': actor(SAND[0] + 1, SAND[1], -30, 'sit_ground', 'joy', act=busy('sit_relaxed', 'sit_ground', 0.0, 1.6, 0.6))},
         cam('SIS', [SAND[0], 2.6, SAND[1] - 5], [SAND[0] + 1, 2.4, SAND[1]], 38), light=SUN, fx=[fx('hearts', 'SIS', 0.6)])
say(t + 0.2, 'SIS', 'Anytime, JJ.', 1.0)

# 173. Mikey on his ring by the shore, hugging his golden spade, dozes off
t = shot(2.0, {'MIKF': actor(SAND[0] + 5, SAND[1] - 10, 180, 'idle_relaxed', 'closed', act=snore(0.2, 1.8), dy=-1.9)},
         cam('MIKF', [SAND[0] + 6, 3.2, SAND[1] + 2], [SAND[0] + 5, 2.0, SAND[1] - 4], 40), light=SUN)
accept('wall MIKF@5', 'Майки по пояс в воде на кольце')
accept('ground MIKF@5', 'Майки по пояс в воде на кольце')

# 174. the ring drifts quietly out to sea
t = shot(2.4, {'MIKF': actor(SAND[0] + 5, SAND[1] - 10, 180, 'idle_relaxed', 'closed', act=[{'t': 0.0, 'move': [6.0, -18.0], 'dur': 2.4}] + snore(0.0, 2.4), dy=-1.9)},
         cam('MIKF', [SAND[0] - 4, 6.0, SAND[1] + 6], [SAND[0] + 8, 1.0, SAND[1] - 20], 50), light=SUN)
accept('slide MIKF@6', 'кольцо уносит в море')
accept('wall MIKF@6', 'Майки по пояс в воде на кольце')
accept('ground MIKF@6', 'Майки по пояс в воде на кольце')

# 175. JJ notices: Mikey?
t = shot(1.2, {'JJ': actor(SAND[0] - 2, SAND[1], 10, 'sit_ground', 'surprise', act=[{'t': 0.1, 'pose': 'sit_point'}])},
         cam('JJ', [SAND[0] - 2.5, 2.8, SAND[1] - 5], [SAND[0] - 2, 2.4, SAND[1]], 38), light=SUN,
         fx=[fx('emote', 'JJ', 0.1, icon='question', dur=0.9)])
say(t + 0.2, 'JJ', 'Mikey...?', 0.8)

# 176. far away against the sun: Mikey asleep on his ring
FAR = (SAND[0] + 11, SAND[1] - 28)
t = shot(1.6, {'MIKF': actor(*FAR, 180, 'idle_relaxed', 'closed', act=snore(0.0, 1.6), dy=-1.9)},
         cam('MIKF', [SAND[0], 4.0, SAND[1] + 2], [FAR[0], 1.0, FAR[1]], 30), light=SUN)
accept('wall MIKF@8', 'Майки по пояс в воде на кольце')
accept('ground MIKF@8', 'Майки по пояс в воде на кольце')

# 177. JJ and the sister look at each other: sweat drops
# (the engine's bodies, 27.11: turned 40 to each other 3 apart, their legs crossed at the frame's foot) a little wider
# apart and turned less, their faces still to each other
t = shot(1.2, {'JJ': actor(SAND[0] - 2, SAND[1], 28, 'sit_point', 'surprise', act=shake(0.1, 1.0, 1.5)),
               'SIS': actor(SAND[0] + 1.6, SAND[1], -28, 'sit_ground', 'surprise', act=shake(0.1, 1.0, 1.5))},
         cam('JJ', [SAND[0] - 0.5, 3.0, SAND[1] - 6], [SAND[0] - 0.5, 2.4, SAND[1]], 40), light=SUN,
         fx=[fx('sweat', 'JJ', 0.1), fx('sweat', 'SIS', 0.2)])

# 178. both run into the water after him
# (the owner, 26.11, #304: «идут по воде, когда должны были запрыгнуть в воду и плыть»: they ran on over the sea, the
# engine's sea being solid blocks at its top; a body cannot go down inside a shot. Now they run over the sand to the
# stones at the edge (the sea begins at z -23 here) and dive in head first, JJ shouting; the shot ends as they come down
# in the spray, and the next one (act_part8b) has them swimming crawl)
_DIVE = [(SAND[0] - 2, SAND[0] - 0.5, 0.0), (SAND[0] + 1, SAND[0] + 2.5, 0.1)]
# (2.1 s: his line's take runs to 2.08 with its breath; a shot grown for a line stretches a move to its new end but not
# a leap, and they would come down at 1.75 and slide on over the sea)
t = shot(2.1, {w: actor(x0, SAND[1], 0, 'run_happy', 'shout', act=[{'t': t0, 'walk': [[x1, SAND[1] - 4.5]], 'dur': 1.3, 'run': True},
                                                                  {'t': t0 + 1.4, 'pose': 'swim_a', 'lift': 1.0, 'dur': 0.65 - t0}, {'t': t0 + 1.4, 'move': [0.5, -3.5], 'dur': 0.65 - t0}])
               for w, (x0, x1, t0) in zip(('JJ', 'SIS'), _DIVE)},
         cam('JJ', [SAND[0] + 3, 4.2, SAND[1] - 27], [SAND[0] + 2, 2.6, SAND[1] - 8], 48), light=SUN,   # (the sheet: they ran out of the frame) from the water: they run at us and dive in
         fx=[{'type': 'splash', 't': k, 'at': [x1 + 0.5, SEA_Y + 0.2, SAND[1] - 8.0], 'count': 24} for k, (x0, x1, t0) in zip((2.0, 2.02), _DIVE)])
say(t + 0.1, 'JJ', 'MIKEY! Come back!', 1.2)
cue(t + 2.0, 'liquid/splash', -6)

# 179. from above: a real dolphin leaps beside the ring and nudges it back
t = shot(2.4, {'MIKF': actor(*FAR, 180, 'idle_relaxed', 'closed', act=[{'t': 0.8, 'move': [-6.0, 18.0], 'dur': 1.6}] + snore(0.0, 2.4), dy=-1.9)},
         cam('MIKF', [FAR[0] + 10, 6.0, FAR[1] + 10], [FAR[0], 0.6, FAR[1] + 5], 50), light=SUN,   # (the sheet: from high above the dolphin was a speck) low over the water, the leap beside the ring
         # (the owner, 26.11, #269): the game's dolphin, its tail beating: it leaps in an arc beside the ring, dives, and
         # swims the ring back to the shore, its back over the water
         props=critter(['dolphin_up', 'dolphin', 'dolphin_down', 'dolphin'], [FAR[0] + 10, -1.2, FAR[1] - 6], to=[FAR[0] + 1.5, -0.6, FAR[1] - 1.2], t0=0.0, t1=0.85, every=0.08, tm=0.0, dur=0.85, scale=1 / 11, arc=5)
         + critter(['dolphin_up', 'dolphin', 'dolphin_down', 'dolphin'], [FAR[0] + 1.5, -0.5, FAR[1] - 1.2], to=[FAR[0] - 4.5, -0.5, FAR[1] + 16.8], t0=0.85, every=0.12, tm=0.85, dur=1.55, scale=1 / 11),
         fx=[fx('splash', 'MIKF', 0.8)])
cue(t + 0.1, 'mob/dolphin/play1', -4)
cue(t + 0.8, 'liquid/splash2', -6)
for w in ('wall', 'ground', 'slide'):
    accept(f'{w} MIKF@11', 'дельфин толкает кольцо с Майки к берегу')

# 180. still asleep, Mikey floats back to JJ's legs
BACK = (SAND[0] + 3, SAND[1] - 12)
t = shot(1.8, {'MIKF': actor(BACK[0] + 1, BACK[1] - 6, 180, 'idle_relaxed', 'closed', act=[{'t': 0.0, 'move': [-1.0, 4.6], 'dur': 1.5}] + snore(0.0, 1.8), dy=-1.9),
               'JJ': actor(BACK[0] - 1.4, BACK[1] + 1, 0, 'stand_worried', 'surprise', act=busy('stand_worried', 'head_tilt_curious', 0.0, 1.8, 0.6), dy=-1.2)},
         cam('JJ', [BACK[0] + 6, 4.0, BACK[1] + 6], [BACK[0], 2.0, BACK[1] - 1], 44), light=SUN)
cue(t + 1.4, 'liquid/swim5', -6)
for w in ('wall', 'ground', 'slide'):
    accept(f'{w} MIKF@12', 'Майки на кольце приплывает к ногам JJ')
    accept(f'{w} JJ@12', 'JJ стоит по колено в воде')

# 181. JJ and the sister laugh
t = shot(1.8, {'JJ': actor(BACK[0] - 1.4, BACK[1] + 1, 160, 'laugh_bend', 'laugh', act=[{'t': 0.8, 'pose': 'point_laugh'}], dy=-1.2),   # doubled up, then he points
               'SIS': actor(BACK[0] + 1.8, BACK[1] + 1.5, 200, 'laugh_bend', 'laugh', act=[{'t': 0.4, 'pose': 'stand_smile'}, {'t': 1.1, 'pose': 'laugh_bend'}], dy=-1.2)},   # she straightens and doubles up again
         cam('JJ', [BACK[0], 3.4, BACK[1] + 9], [BACK[0], 2.6, BACK[1]], 42), light=SUN)
say(t + 0.1, 'SIS', 'Hahaha! Silly Mikey!', 1.3)
for k, n in ((0.3, 3), (0.9, 7)):   # (the standard, 26.11: with her line cut the shot was silent) they double up knee-deep: the water splashes
    cue(t + k, f'liquid/swim{n}', -12)
for w in ('wall', 'ground'):
    accept(f'{w} JJ@13', 'JJ стоит по колено в воде')
    accept(f'{w} SIS@13', 'сестра стоит по колено в воде')

# 182. pull up and away: the beach at sunset; the end
t = shot(3.4, {'JJ': actor(BACK[0] - 1.4, BACK[1] + 1, 160, 'stand_smile', 'joy', act=busy('stand_smile', 'wave_hi', 0.2, 3.4, 0.9), dy=-1.2),
               'SIS': actor(BACK[0] + 1.8, BACK[1] + 1.5, 200, 'stand_smile', 'joy', act=busy('wave_hi', 'stand_smile', 0.4, 3.4, 0.9), dy=-1.2),
               'MIKF': actor(BACK[0], BACK[1] - 1.4, 180, 'idle_relaxed', 'closed', act=snore(0.0, 3.4), dy=-1.9)},
         cam('JJ', [BACK[0] + 6, 9.0, BACK[1] + 16], [BACK[0], 0.0, BACK[1] - 6], 54, move='pull', amt=0.5), light=SUN)
cue(t + 0.2, 'note/harp', -8)
cue(t + 1.0, 'note/harp', -9)
for w in ('wall', 'ground'):
    for who in ('JJ', 'SIS', 'MIKF'):
        accept(f'{w} {who}@14', 'герои стоят в воде на закате')
exec(action('part8b'))
done()
