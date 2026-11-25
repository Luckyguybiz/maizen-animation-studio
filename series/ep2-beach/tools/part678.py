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
t = shot(2.0, {'DSIS': actor(*SIS_S, 180, 'float_hover', 'anger', act=busy('float_hover', 'power_spread', 0.0, 2.0, 0.5), dy=3.0)},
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
t = shot(2.2, {'DSIS': actor(*SIS_S, 0, 'power_spread', 'anger', act=busy('power_spread', 'push_hands', 0.0, 2.2, 0.4), dy=3.0)},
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
t = shot(1.8, {'DSIS': actor(*SIS_S, 0, 'power_spread', 'anger', act=busy('push_hands', 'power_spread', 0.0, 1.8, 0.4), dy=3.0)},
         cam('DSIS', [GREAT[0] + 22, 8.0, GREAT[1] + 30], [GREAT[0], 6.0, GREAT[1]], 52), light=SUN,
         props=[great('castle_great1', t1=0.2), great('castle_great2', at=[GREAT[0], -9, GREAT[1]], to=[GREAT[0], 0, GREAT[1]], tm=0.2, dur=1.2, ease='out')],
         fx=[fx('crumbs', 'DSIS', 0.4, tex='sand')])
for k in (0.3, 0.6, 0.9, 1.2):
    cue(t + k, f'block/sand/sand{2 + int(k * 6)}', -2)

# 118. Mikey drops his spade
t = shot(1.0, {'MIK': actor(*MIK_P, 230, 'hold_item_forward', 'surprise', act=[{'t': 0.2, 'pose': 'shocked_freeze'}])},
         cam('MIK', [MIK_P[0] - 4, 4.5, MIK_P[1] + 4], [MIK_P[0], 4.3, MIK_P[1]], 40), light=SUN,
         props=[PILE, prop('shovel', [MIK_P[0] - 1.8, 2.0, MIK_P[1] - 1.4], to=[MIK_P[0] - 2.2, 0, MIK_P[1] - 1.6], tm=0.2, dur=0.4, scale=0.35, spin=90)],
         fx=[fx('emote', 'MIK', 0.2, icon='exclaim', dur=0.7)])
cue(t + 0.55, 'random/anvil_land', -14)

# 119. low: the keep shoots up to the sky, the flag on top
t = shot(2.2, {'DSIS': actor(*SIS_S, 0, 'power_spread', 'anger', act=busy('power_spread', 'push_hands', 0.0, 2.2, 0.45), dy=3.0)},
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
               'P1': actor(BOSS_H[0] + 3.5, BOSS_H[1] + 1.5, -70, 'look_up_at_giant', 'fear', act=shake(0.1, 1.3, 2.0))},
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
t = shot(1.8, {'BOSS': actor(C3[0] - 1.2, C3[1], 180, 'hole_peek', 'dizzy', act=shake(0.0, 1.8, 1.0), dy=-1.8),
               'P1': actor(C3[0] + 1.4, C3[1] + 0.6, 160, 'hole_peek', 'dizzy', act=shake(0.1, 1.7, 1.2), dy=-1.8),
               'P2': actor(C3[0], C3[1] + 2.2, 200, 'hole_peek', 'dizzy', act=shake(0.2, 1.6, 0.9), dy=-1.8)},
         cam('BOSS', [C3[0] - 1, 7.5, C3[1] + 8], [C3[0], 1.2, C3[1] + 0.5], 42), props=[HEAP],
         fx=[fx('dizzy', 'BOSS', 0.1, dur=1.6), fx('dizzy', 'P1', 0.2, dur=1.5)])
cue(t + 0.3, 'mob/pillager/hurt1', -6)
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
t = shot(2.2, {'HOST': actor(HOST_F[0] + 6, HOST_F[1], -90, 'stand_neutral', 'surprise', act=[{'t': 0.0, 'walk': [[GREAT[0] + 14.5, GREAT[1] + 4]], 'dur': 1.4}, {'t': 1.5, 'pose': 'reach_table', 'face': 'joy'}])},
         cam('HOST', [GREAT[0] + 24, 5.0, GREAT[1] + 12], [GREAT[0] + 12, 4.0, GREAT[1] + 4], 46), props=[great('castle_great3')])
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
t = shot(2.0, {'MIK': actor(*MIK_P, 180, 'sad_slump', 'sad', act=busy('sad_slump', 'stand_worried', 0.0, 2.0, 0.7))},
         cam('MIK', [MIK_P[0] - 2, 4.0, MIK_P[1] + 12], [MIK_P[0], 3.0, MIK_P[1] - 20], 46),
         props=[PILE] + swim('fin', (MIK_P[0] + 30, -62), (MIK_P[0] + 4, -38), 2.0, scale=0.14)[0],
         fx=swim('fin', (MIK_P[0] + 30, -62), (MIK_P[0] + 4, -38), 2.0, scale=0.14)[1])
cue(t + 0.3, 'note/bass', -4)
cue(t + 1.1, 'note/bass', -4)

# 141-142. the sister sees it
t = shot(1.2, {'SIS': actor(*SIS_S, 20, 'stand_smile', 'surprise', act=[{'t': 0.1, 'pose': 'point_forward'}])},
         cam('SIS', [SIS_S[0] + 2, 4.6, SIS_S[1] - 5.5], [SIS_S[0], 4.4, SIS_S[1]], 38),
         fx=[fx('emote', 'SIS', 0.1, icon='exclaim', dur=0.9)])
say(t + 0.2, 'SIS', 'That fin again!', 0.9)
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
done()

# ================================================================ part 7: the fin unmasked
part('part7')
EDGE = (MIK_P[0] + 2, -22.0)          # Mikey at the water's edge
FIN_AT = (EDGE[0] + 4, -30.0)

# 143. wide: Mikey goes down to the water with his bucket; the fin heads straight at him
t = shot(2.0, {'MIK': actor(MIK_P[0], -6, 0, 'carry_front', 'sad', act=[{'t': 0.0, 'walk': [list(EDGE)], 'dur': 1.6}, {'t': 1.7, 'pose': 'look_down'}])},
         cam('MIK', [EDGE[0] + 14, 6.0, EDGE[1] + 14], [EDGE[0] + 2, 1.5, EDGE[1] - 4], 48),
         props=swim('fin', (EDGE[0] + 26, -60), FIN_AT, 2.0, scale=0.14)[0], fx=swim('fin', (EDGE[0] + 26, -60), FIN_AT, 2.0, scale=0.14)[1], establish=True)
accept('wall HOST@10', 'ведущий держит плавник в руках')
accept('wall HOST@16', 'ведущий наклоняется к куче Майки и задевает её край')
accept('wall fin@1', 'пена следа плавника у самой кромки ложится на мокрый песок')
cue(t + 0.4, 'note/bass', -4)
cue(t + 1.2, 'note/bass', -3)

# 144. Mikey looks up: the fin right before him
t = shot(1.0, {'MIK': actor(*EDGE, 0, 'look_down', 'fear', act=[{'t': 0.1, 'pose': 'jolt_startle', 'lift': 0.3}])},
         cam('MIK', [EDGE[0] - 3, 4.4, EDGE[1] - 6], [EDGE[0], 4.2, EDGE[1]], 40, punch=0.25, punch_t=0.1),
         props=[prop('fin_helmet', [FIN_AT[0], SEA_Y - 0.4, FIN_AT[1]], scale=0.14)], fx=[fx('sweat', 'MIK', 0.1)])
say(t + 0.1, 'MIK', 'Eep!', 0.6)

# 145. eyes shut, he swings his spade: BONG
t = shot(1.2, {'MIK': actor(*EDGE, 20, 'wind_up_r', 'closed', act=[{'t': 0.3, 'pose': 'punch_r', 'face': 'shout'}])},
         cam('MIK', [EDGE[0] - 6, 3.4, EDGE[1] - 2], [EDGE[0] + 2, 2.6, EDGE[1] - 4], 44, shake=0.5, shake_t=0.35),
         props=[prop('fin_helmet', [FIN_AT[0], SEA_Y - 0.4, FIN_AT[1]], scale=0.14)], fx=[fx('crit', 'MIK', 0.35), fx('flash', 'MIK', 0.35, color=[255, 255, 255])])
say(t + 0.3, 'MIK', 'Take THAT!', 0.8)
cue(t + 0.35, 'block/bell/bell_use01', 0)

# 146-147. the fin flies off: under it, the boss's helmet; he stands up in the water, dizzy
BW = (FIN_AT[0], FIN_AT[1] + 1)
t = shot(1.8, {'BOSS': actor(*BW, 200, 'dizzy_sway', 'dizzy', act=shake(0.0, 1.8, 1.0), dy=-2.5)},
         cam('BOSS', [BW[0] - 3, 3.6, BW[1] + 8], [BW[0], 2.8, BW[1]], 42),
         props=[prop('fin_helmet', [BW[0], 2.9, BW[1]], to=[BW[0] + 8, 8, BW[1] - 6], tm=0.0, dur=0.7, spin=500, scale=0.13, t1=0.75)],
         fx=[fx('dizzy', 'BOSS', 0.2, dur=1.5), fx('splash', 'BOSS', 0.0)])
cue(t, 'liquid/splash', -4)
cue(t + 0.4, 'mob/pillager/hurt2', -6)
for k in (4, 10):
    accept(f'wall BOSS@{k}', 'главарь стоит в воде по пояс')
    accept(f'ground BOSS@{k}', 'главарь стоит в воде по пояс')

# 148. Mikey opens one eye
t = shot(1.0, {'MIK': actor(*EDGE, 20, 'punch_r', 'surprise', act=shake(0.2, 0.8, 1.5))},
         cam('MIK', [EDGE[0] - 3, 4.5, EDGE[1] + 5], [EDGE[0], 4.3, EDGE[1]], 38), fx=[fx('emote', 'MIK', 0.2, icon='question', dur=0.7)])
say(t + 0.1, 'MIK', 'Huh?', 0.5)

# 149. JJ, the sister and the host run up
RUN = [(EDGE[0] - 6, EDGE[1] + 3), (EDGE[0] - 3, EDGE[1] + 5), (EDGE[0] + 3, EDGE[1] + 5)]
t = shot(1.8, {'JJ': actor(RUN[0][0], RUN[0][1] + 18, 0, 'run_happy', 'surprise', act=[{'t': 0.0, 'walk': [list(RUN[0])], 'dur': 1.5, 'run': True}]),
               'SIS': actor(RUN[1][0], RUN[1][1] + 18, 0, 'run_happy', 'surprise', act=[{'t': 0.1, 'walk': [list(RUN[1])], 'dur': 1.5, 'run': True}]),
               'HOST': actor(RUN[2][0], RUN[2][1] + 16, 0, 'stand_neutral', 'surprise', act=[{'t': 0.2, 'walk': [list(RUN[2])], 'dur': 1.5}])},
         cam('JJ', [EDGE[0] - 2, 4.2, EDGE[1] - 8], [EDGE[0] - 2, 3.0, EDGE[1] + 8], 50))
for k in range(0, 16, 3):
    cue(t + k / 10, f'block/sand/sand{1 + k % 12}', -12)

accept('wall JJ@6', 'JJ пробегает мимо столбика ограды поля')

# 150. the sister understands and points
t = shot(1.4, {'SIS': actor(*RUN[1], -20, 'angry_shout_point', 'anger', act=shake(0.3, 1.0, 1.5))},
         cam('SIS', [RUN[1][0] - 2, 4.6, RUN[1][1] - 5.5], [RUN[1][0], 4.4, RUN[1][1]], 38))
say(t + 0.1, 'SIS', "You're the shark!", 1.2)

# 151. a white flash of memory: the fin at Mikey's ring this morning
MX, MZ = SEA_MIK
t = shot(1.6, {'MIKF': actor(MX, MZ, 160, 'idle_relaxed', 'closed', act=snore(0.0, 1.6), dy=-1.9)},
         cam('MIKF', [MX - 10, 7.0, MZ + 18], [MX + 6, 0.5, MZ - 3], 48),
         props=swim('fin', (MX + 30, MZ - 5), (MX + 12, MZ - 3), 1.6, scale=0.14)[0],
         fx=[fx('flash', 'MIKF', 0.0, color=[255, 255, 255])] + swim('fin', (MX + 30, MZ - 5), (MX + 12, MZ - 3), 1.6, scale=0.14)[1], light='blocky-golden')
cue(t, 'entity/player/attack/sweep3', -4)
accept('wall MIKF@8', 'Майки в воде по пояс на кольце')
accept('ground MIKF@8', 'Майки в воде по пояс на кольце')

# 152. JJ folds his arms
t = shot(1.2, {'JJ': actor(*RUN[0], -10, 'arms_crossed_annoyed', 'anger', act=busy('arms_crossed_annoyed', 'angry_fists', 0.0, 1.2, 0.5))},
         cam('JJ', [RUN[0][0] + 1.5, 4.6, RUN[0][1] - 5.5], [RUN[0][0], 4.4, RUN[0][1]], 38), fx=[fx('angry', 'JJ', 0.2)])
say(t + 0.1, 'JJ', 'You faked it!', 1.0)

# 153. the host takes the cardboard fin from him
t = shot(1.6, {'HOST': actor(*RUN[2], -30, 'reach_table', 'anger', act=busy('reach_table', 'hold_item_forward', 0.0, 1.6, 0.6)),
               'BOSS': actor(BW[0] - 1, BW[1] + 4, 160, 'sad_slump', 'sad', act=busy('sad_slump', 'shrug', 0.0, 1.6, 0.6), dy=-1.0)},
         cam('HOST', [RUN[2][0] + 7, 4.6, RUN[2][1] - 3], [RUN[2][0] - 1, 3.6, RUN[2][1] - 4], 44),
         props=[prop('fin_helmet', [RUN[2][0] - 1.2, 1.6, RUN[2][1] - 1.0], scale=0.1)])
say(t + 0.2, 'HOST', 'Cheaters! You are out!', 1.3)
accept('ground BOSS@11', 'главарь выходит из воды на мелководье')

# 154. close: the host points the way off the beach
t = shot(1.2, {'HOST': actor(*RUN[2], -30, 'point_right', 'anger', act=shake(0.2, 1.0, 1.5))},
         cam('HOST', [RUN[2][0] - 2.5, 4.8, RUN[2][1] - 6], [RUN[2][0], 4.6, RUN[2][1]], 38))
cue(t + 0.2, 'note/bassattack', -6)

# 155-156. the three pillagers run off crying, straight into the sea: splash
PL = (C3[0], -10.0)
t = shot(2.2, {'BOSS': actor(PL[0] - 6, PL[1] + 6, 0, 'run_scared', 'cry', act=[{'t': 0.0, 'walk': [[PL[0] - 6, PL[1] - 18]], 'dur': 2.0, 'run': True}]),
               'P1': actor(PL[0], PL[1] + 8, 0, 'run_scared', 'cry', act=[{'t': 0.1, 'walk': [[PL[0], PL[1] - 16]], 'dur': 2.0, 'run': True}]),
               'P2': actor(PL[0] + 6, PL[1] + 7, 0, 'run_scared', 'cry', act=[{'t': 0.2, 'walk': [[PL[0] + 6, PL[1] - 17]], 'dur': 2.0, 'run': True}])},
         cam('BOSS', [PL[0] - 22, 6.0, PL[1] + 2], [PL[0], 2.0, PL[1] - 10], 52),
         fx=[fx('splash', 'BOSS', 1.6), fx('splash', 'P1', 1.7), fx('splash', 'P2', 1.8), fx('tears', 'BOSS', 0.0, dur=1.5)])
say(t + 0.2, 'BOSS', 'Waaah! Run!', 1.0)
for k in (1.6, 1.7, 1.8):
    cue(t + k, 'liquid/splash2', -4)
for w in ('BOSS', 'P1', 'P2'):
    for g in ('slide', 'wall', 'ground'):
        accept(f'{g} {w}@12', 'разбойники убегают в море и плюхаются в воду')

# 157. everyone laughs
t = shot(1.4, {'JJ': actor(*RUN[0], 30, 'laugh_bend', 'laugh', act=busy('laugh_bend', 'point_laugh', 0.0, 1.4, 0.4)),
               'SIS': actor(*RUN[1], 10, 'laugh_bend', 'laugh', act=busy('point_laugh', 'laugh_bend', 0.0, 1.4, 0.45)),
               'MIK': actor(*EDGE, 160, 'laugh_bend', 'laugh', act=busy('laugh_bend', 'fist_pump', 0.0, 1.4, 0.4))},
         cam('JJ', [EDGE[0] - 3, 4.6, EDGE[1] + 14], [EDGE[0] - 3, 3.6, EDGE[1] + 3], 46))
say(t + 0.1, 'MIK', 'Hahaha!', 0.8)

# 158. the host walks to Mikey's lump and studies it
t = shot(2.0, {'HOST': actor(C2[0] + 6, C2[1] - 6, -90, 'stand_neutral', 'surprise', act=[{'t': 0.0, 'walk': [[C2[0] + 4.5, C2[1] - 1]], 'dur': 0.9}, {'t': 1.0, 'pose': 'thinking_chin'}, {'t': 1.6, 'pose': 'head_tilt_curious'}])},
         cam('HOST', [C2[0] + 4, 4.4, C2[1] + 9], [C2[0] + 1.5, 3.0, C2[1]], 44), props=[PILE])
cue(t + 1.0, 'note/pling', -8)

# 159. Mikey waits, hands together
t = shot(1.2, {'MIK': actor(C2[0] - 3, C2[1] + 1, 70, 'stand_worried', 'worry', act=busy('stand_worried', 'hand_on_chest', 0.0, 1.2, 0.5))},
         cam('MIK', [C2[0] - 1, 4.6, C2[1] + 6], [C2[0] - 3, 4.4, C2[1] + 1], 38), fx=[fx('sweat', 'MIK', 0.2)])

# 160. the host nods and puts a hand on Mikey's shoulder
t = shot(1.8, {'HOST': actor(C2[0] + 0.2, C2[1] + 1, -90, 'head_tilt_curious', 'joy', act=[{'t': 0.3, 'cycle': 'shake', 'cdur': 0.5, 'hz': 2.0}, {'t': 0.9, 'pose': 'hold_out_r'}]),
               'MIK': actor(C2[0] - 3, C2[1] + 1, 90, 'stand_worried', 'worry', act=busy('stand_worried', 'hand_on_chest', 0.0, 1.8, 0.6))},
         cam('MIK', [C2[0] - 1.4, 4.4, C2[1] + 8], [C2[0] - 1.4, 4.0, C2[1] + 1], 42), props=[PILE])
say(t + 0.3, 'HOST', 'Young man... you built it yourself. Honestly.', 1.6)

# 161. Mikey: me?
t = shot(1.1, {'MIK': actor(C2[0] - 3, C2[1] + 1, 110, 'hand_on_chest', 'surprise', act=shake(0.1, 0.9, 1.5))},
         cam('MIK', [C2[0] - 1, 4.6, C2[1] + 5.5], [C2[0] - 3, 4.4, C2[1] + 1], 38), fx=[fx('emote', 'MIK', 0.1, icon='question', dur=0.8)])
say(t + 0.1, 'MIK', 'Me?!', 0.6)

# 162. the host points at the stage: up you come
t = shot(1.4, {'HOST': actor(C2[0] + 0.2, C2[1] + 1, 160, 'point_forward', 'joy', act=busy('point_forward', 'open_palms_explain', 0.0, 1.4, 0.6))},
         cam('HOST', [C2[0] + 2.5, 4.6, C2[1] - 4.5], [C2[0] + 0.2, 4.4, C2[1] + 1], 40))
say(t + 0.1, 'HOST', 'To the stage!', 0.9)
cue(t + 0.3, 'note/trumpet', -6)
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
t = shot(1.8, {'MIK': actor(*MIK_ST, 0, 'hold_up_trophy', 'cry', act=busy('hold_up_trophy', 'jump_joy', 0.0, 1.8, 0.6), dy=STAGE_Y)},
         cam('MIK', [ST[0] - 1.5, 6.4, ST[1] - 7], [ST[0], 7.0, ST[1]], 40),
         props=[prop('shovel_gold', [ST[0] + 0.9, 9.0, ST[1] - 0.6], scale=0.3)],
         fx=[fx('tears', 'MIK', 0.1, dur=1.6), fx('hearts', 'MIK', 0.6), fx('sparkles', 'MIK', 0.2)])
say(t + 0.2, 'MIK', "I won! I really won!", 1.3)
cue(t + 0.1, 'mob/pillager/celebrate1', -40)

# 166. the emeralds go to the sister, for the great castle
t = shot(1.6, {'HOST': actor(*HOST_ST, -110, 'point_right', 'joy', act=busy('point_right', 'open_palms_explain', 0.0, 1.6, 0.6), dy=STAGE_Y),
               'SIS': actor(*SIS_ST, 60, 'stand_smile', 'surprise', act=[{'t': 0.5, 'pose': 'jump_joy', 'face': 'joy', 'lift': 0.4}], dy=STAGE_Y)},
         cam('SIS', [ST[0], 7.0, ST[1] - 10], [ST[0], 6.0, ST[1]], 44),
         props=[prop('prize', [ST[0] - 7.5, STAGE_Y, ST[1] - 2.6], scale=0.5)])
say(t + 0.1, 'HOST', 'And the emeralds for the greatest castle!', 1.5)

# 167. she shares them out among the three
t = shot(1.6, {'SIS': actor(*SIS_ST, 0, 'hold_out_r', 'joy', act=busy('hold_out_r', 'stand_smile', 0.0, 1.6, 0.5), dy=STAGE_Y),
               'JJ': actor(*JJ_ST, 20, 'stand_smile', 'joy', act=busy('fist_pump', 'stand_smile', 0.2, 1.6, 0.6), dy=STAGE_Y)},
         cam('SIS', [ST[0] - 4.6, 7.0, ST[1] - 7], [ST[0] - 4.6, 6.4, ST[1]], 42),
         props=[prop('prize', [ST[0] - 8.0, STAGE_Y, ST[1] - 2.6], scale=0.4)])
say(t + 0.1, 'SIS', 'One for you, one for me, one for Mikey!', 1.5)
cue(t + 0.5, 'random/orb', -6)
cue(t + 0.9, 'random/orb', -6)

# 168. all three jump for joy
t = shot(1.6, {'MIK': actor(*MIK_ST, 0, 'jump_joy', 'laugh', act=[{'t': k, 'lift': 0.6} for k in (0.0, 0.5, 1.0)] + busy('jump_joy', 'fist_pump', 0.0, 1.6, 0.5), dy=STAGE_Y),
               'JJ': actor(*JJ_ST, 0, 'jump_joy', 'laugh', act=[{'t': k, 'lift': 0.6} for k in (0.1, 0.6, 1.1)] + busy('fist_pump', 'jump_joy', 0.0, 1.6, 0.5), dy=STAGE_Y),
               'SIS': actor(*SIS_ST, 0, 'jump_joy', 'laugh', act=[{'t': k, 'lift': 0.6} for k in (0.2, 0.7, 1.2)] + busy('jump_joy', 'stand_smile', 0.0, 1.6, 0.5), dy=STAGE_Y)},
         cam('JJ', [ST[0] - 3, 5.0, ST[1] - 16], [ST[0] - 3, 6.0, ST[1]], 46),
         fx=[fx('sparkles', 'MIK', 0.2), fx('hearts', 'SIS', 0.6)])
say(t + 0.1, 'JJ', 'Woo-hoo!', 0.8)
cue(t, 'ui/toast/challenge_complete', -6)

for k in (3, 6):
    accept(f'ground MIK@{k}', 'Майки прыгает от радости на сцене')

accept('slide MIK@3', 'Майки прыгает на сцене с лопаткой')
accept('slide JJ@6', 'прыжки от радости на сцене')
accept('slide SIS@6', 'прыжки от радости на сцене')

done()

# ================================================================ part 8b: the sunset (after the snack stand, part8s)
part('part8b')

accept('wall dolphin@11', 'дельфин ныряет в воду')

# 169. the sunset over the sea, a slow drift
t = shot(3.0, {'JJ': actor(SAND[0] - 2, SAND[1], 0, 'sit_ground', 'joy', act=busy('sit_ground', 'sit_relaxed', 0.0, 3.0, 1.0)),
               'SIS': actor(SAND[0] + 1, SAND[1], 0, 'sit_ground', 'joy', act=busy('sit_relaxed', 'sit_ground', 0.3, 3.0, 1.0))},
         cam('JJ', [SAND[0] + 10, 5.0, SAND[1] + 14], [SAND[0], 3.0, SAND[1] - 30], 50, move='drift_l', amt=0.2), light=SUN, establish=True)
cue(t + 0.2, 'note/harp', -10)

# 170. the three on the sand watching the sea, from the water
t = shot(2.4, {'JJ': actor(SAND[0] - 2, SAND[1], 0, 'sit_ground', 'joy', act=busy('sit_relaxed', 'sit_ground', 0.0, 2.4, 0.8)),
               'SIS': actor(SAND[0] + 1, SAND[1], 0, 'sit_ground', 'joy', act=busy('sit_ground', 'sit_relaxed', 0.2, 2.4, 0.8)),
               'MIKF': actor(SAND[0] + 5, SAND[1] - 4, 0, 'idle_relaxed', 'joy', act=busy('idle_relaxed', 'hold_up_trophy', 0.0, 2.4, 0.8), dy=-1.9)},
         cam('JJ', [SAND[0], 3.4, SAND[1] - 12], [SAND[0] + 1, 2.2, SAND[1]], 46), light=SUN,
         props=[prop('shovel_gold', [SAND[0] + 5.6, 3.6, SAND[1] - 4.6], scale=0.25)])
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
t = shot(2.0, {'MIKF': actor(SAND[0] + 5, SAND[1] - 4, 180, 'idle_relaxed', 'closed', act=snore(0.2, 1.8), dy=-1.9)},
         cam('MIKF', [SAND[0] + 6, 3.2, SAND[1] + 2], [SAND[0] + 5, 2.0, SAND[1] - 4], 40), light=SUN)
accept('wall MIKF@5', 'Майки по пояс в воде на кольце')
accept('ground MIKF@5', 'Майки по пояс в воде на кольце')

# 174. the ring drifts quietly out to sea
t = shot(2.4, {'MIKF': actor(SAND[0] + 5, SAND[1] - 4, 180, 'idle_relaxed', 'closed', act=[{'t': 0.0, 'move': [6.0, -24.0], 'dur': 2.4}] + snore(0.0, 2.4), dy=-1.9)},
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
t = shot(1.2, {'JJ': actor(SAND[0] - 2, SAND[1], 40, 'sit_point', 'surprise', act=shake(0.1, 1.0, 1.5)),
               'SIS': actor(SAND[0] + 1, SAND[1], -40, 'sit_ground', 'surprise', act=shake(0.1, 1.0, 1.5))},
         cam('JJ', [SAND[0] - 0.5, 3.0, SAND[1] - 6], [SAND[0] - 0.5, 2.4, SAND[1]], 40), light=SUN,
         fx=[fx('sweat', 'JJ', 0.1), fx('sweat', 'SIS', 0.2)])

# 178. both run into the water after him
t = shot(1.8, {'JJ': actor(SAND[0] - 2, SAND[1], 0, 'run_happy', 'shout', act=[{'t': 0.0, 'walk': [[SAND[0] + 2, SAND[1] - 14]], 'dur': 1.7, 'run': True}]),
               'SIS': actor(SAND[0] + 1, SAND[1], 0, 'run_happy', 'shout', act=[{'t': 0.1, 'walk': [[SAND[0] + 5, SAND[1] - 13]], 'dur': 1.7, 'run': True}])},
         cam('JJ', [SAND[0] - 6, 4.4, SAND[1] + 6], [SAND[0] + 2, 2.6, SAND[1] - 10], 48), light=SUN,
         fx=[fx('splash', 'JJ', 1.2), fx('splash', 'SIS', 1.3)])
say(t + 0.1, 'JJ', 'MIKEY! Come back!', 1.2)
cue(t + 1.2, 'liquid/splash', -6)

# 179. from above: a real dolphin leaps beside the ring and nudges it back
t = shot(2.4, {'MIKF': actor(*FAR, 180, 'idle_relaxed', 'closed', act=[{'t': 0.8, 'move': [-6.0, 18.0], 'dur': 1.6}] + snore(0.0, 2.4), dy=-1.9)},
         cam('MIKF', [FAR[0] - 12, 14.0, FAR[1] + 14], [FAR[0] - 2, 0, FAR[1] + 4], 50), light=SUN,
         props=[prop('dolphin', [FAR[0] + 10, -2, FAR[1] - 6], to=[FAR[0] + 1, -1, FAR[1] - 1.5], tm=0.0, dur=0.8, arc=6, scale=0.5)],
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
t = shot(1.8, {'JJ': actor(BACK[0] - 1.4, BACK[1] + 1, 160, 'laugh_bend', 'laugh', act=busy('laugh_bend', 'stand_smile', 0.0, 1.8, 0.45), dy=-1.2),
               'SIS': actor(BACK[0] + 1.8, BACK[1] + 1.5, 200, 'laugh_bend', 'laugh', act=busy('stand_smile', 'laugh_bend', 0.1, 1.8, 0.45), dy=-1.2)},
         cam('JJ', [BACK[0], 3.4, BACK[1] + 9], [BACK[0], 2.6, BACK[1]], 42), light=SUN)
say(t + 0.1, 'SIS', 'Hahaha! Silly Mikey!', 1.3)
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
done()
