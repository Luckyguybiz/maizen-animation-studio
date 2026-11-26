"""Parts 4 and 5 of the second video (storyboard.md, shots 56-112): the contest is opened on the stage; the three teams
build; the pillagers play three dirty tricks on JJ and the sister (a ball, a crab, a barrel of water) until the
sister's eyes go red.

The field: three plots (JJ and the sister west, Mikey in the middle, the pillagers east), the sea north of it, the
stage south. A castle is a prop of sand on its plot, swapped stage by stage.
"""
from ep2lib import *

C1 = (52.5, 7.5)       # the plot of JJ and the sister
C2 = (77.5, 7.5)       # Mikey's plot
C3 = (102.5, 7.5)      # the pillagers' plot
JJ_P = (C1[0] - 4.6, C1[1] + 0.5)
SIS_P = (C1[0] + 4.6, C1[1] + 0.5)
MIK_P = (C2[0] - 4.2, C2[1] + 0.5)
BOSS_P = (C3[0] - 4.6, C3[1] + 0.5)
P1_P = (C3[0] + 4.6, C3[1] + 0.5)
P2_P = (C3[0], C3[1] + 5.0)
HOST_P = (83.0, 58.5)            # on the stage, beside the prize, facing the field (north)
SC = 0.4                          # the castles' scale: a cell is a block


def castle(kind, c=C1, **kw):
    return prop(kind, [c[0], 0, c[1]], scale=SC, **kw)


BAD = castle('castle_bad', C3)
PILE = castle('pile', C2)
PRIZE = prop('prize', [75.0, STAGE_Y, 55.0], scale=0.5)


def team(face_jj='joy', face_sis='joy', jj=None, sis=None):
    return {'JJ': actor(*JJ_P, 90, 'dig', face_jj, act=jj or busy('dig', 'look_down', 0.0, 3.0, 0.45)),
            'SIS': actor(*SIS_P, -90, 'dig', face_sis, act=sis or busy('look_down', 'dig', 0.1, 3.0, 0.5))}


# ================================================================ part 4: the contest opens
part('part4')
accept('hand HOST@11', 'ведущий вскидывает руку: «Ready... set...», рука на миг перед лицом')
accept('mouth P1@8', 'разбойник говорит на ходу, издалека')

# 56. the stage from the field, a slow push: the arch, the flags, the prize; the host on it
t = shot(2.6, {
    'HOST': actor(*HOST_P, 0, 'open_palms_explain', 'joy', act=busy('point_up', 'open_palms_explain', 0.2, 2.6, 0.6), dy=STAGE_Y),
}, cam('HOST', [70.0, 7.0, 22.0], [76.0, 5.0, 55.0], 50, move='push', amt=0.15), props=[PRIZE], establish=True)
cue(t, 'note/trumpet', -6)
cue(t + 0.3, 'note/trumpet', -6)
cue(t + 0.6, 'note/trumpet', -4)
say(t + 0.2, 'HOST', 'Welcome to the summer festival!', 2.0)

# 57. the host, medium: the rules
t = shot(2.4, {
    'HOST': actor(*HOST_P, 0, 'open_palms_explain', 'joy', act=busy('open_palms_explain', 'point_right', 0.0, 2.4, 0.6), dy=STAGE_Y),
}, cam('HOST', [HOST_P[0] - 3, 6.8, HOST_P[1] - 9], [HOST_P[0], 6.6, HOST_P[1]], 42), props=[PRIZE])
say(t + 0.1, 'HOST', 'One minute on the clock. And remember: no cheating!', 2.2)

# 58. JJ and the sister step up to the red plot, towards us (the owner, 24.11: not from behind, more angles)
t = shot(1.5, {
    'JJ': actor(JJ_P[0], JJ_P[1] + 8, 0, 'stand_smile', 'joy', act=[{'t': 0.0, 'walk': [list(JJ_P)], 'dur': 1.4}]),
    'SIS': actor(SIS_P[0], SIS_P[1] + 8, 0, 'stand_smile', 'joy', act=[{'t': 0.1, 'walk': [list(SIS_P)], 'dur': 1.4}]),
}, cam('JJ', [C1[0] + 3, 4.8, C1[1] - 6], [C1[0], 3.6, C1[1] + 6], 48))
for k in (0.2, 0.6, 1.0):
    cue(t + k, f'block/sand/sand{2 + int(k * 4)}', -12)

# 58b. close: JJ cracks his knuckles and pumps his fist, the sister beside him hands on hips
t = shot(1.2, {
    'JJ': actor(*JJ_P, 0, 'stand_smile', 'joy', act=[{'t': 0.05, 'pose': 'evil_rub_hands'}, {'t': 0.5, 'pose': 'fist_pump', 'lift': 0.3}]),
    'SIS': actor(*SIS_P, 0, 'hands_hips', 'smug', act=busy('hands_hips', 'proud_chest_out', 0.0, 1.2, 0.6)),
}, cam('JJ', [JJ_P[0] + 2.5, 4.6, JJ_P[1] - 6.5], [JJ_P[0] + 1.5, 4.2, JJ_P[1]], 42), fx=[fx('sparkles', 'JJ', 0.5)])
say(t + 0.1, 'JJ', "Let's do this!", 0.8)

# 59. Mikey alone at the green plot, proud
t = shot(1.8, {
    'MIK': actor(*MIK_P, 160, 'proud_hands_hips', 'smug', act=busy('proud_hands_hips', 'proud_chest_out', 0.0, 1.8, 0.6)),
}, cam('MIK', [MIK_P[0] - 2, 4.6, MIK_P[1] + 8], [MIK_P[0], 4.2, MIK_P[1]], 42), props=[PILE])
say(t + 0.1, 'MIK', "I'll build mine all by myself!", 1.6)

# 60. JJ: are you sure?
t = shot(1.4, {
    'JJ': actor(*JJ_P, 70, 'head_tilt_curious', 'worry', act=busy('head_tilt_curious', 'shrug', 0.0, 1.4, 0.6)),
}, cam('JJ', [JJ_P[0] + 4, 4.6, JJ_P[1] + 6], [JJ_P[0], 4.3, JJ_P[1]], 40),
    fx=[fx('emote', 'JJ', 0.1, icon='question', dur=1.0)])
say(t + 0.1, 'JJ', 'You sure, Mikey?', 1.0)

# 61. Mikey nods hard
t = shot(1.2, {
    'MIK': actor(*MIK_P, 200, 'proud_chest_out', 'smug', act=[{'t': 0.0, 'cycle': 'shake', 'cdur': 0.6, 'hz': 3.0}, {'t': 0.6, 'pose': 'fist_pump'}]),
}, cam('MIK', [MIK_P[0] - 3, 4.6, MIK_P[1] + 6], [MIK_P[0], 4.3, MIK_P[1]], 40))
say(t + 0.1, 'MIK', 'Totally!', 0.8)

# 62. three pillagers walk to the purple plot, a slow push
t = shot(2.4, {
    'BOSS': actor(BOSS_P[0] + 2, BOSS_P[1] + 14, 0, 'stand_neutral', 'smug', act=[{'t': 0.0, 'walk': [list(BOSS_P)], 'dur': 2.0}, {'t': 2.0, 'pose': 'arms_crossed_smug'}]),
    'P1': actor(P1_P[0], P1_P[1] + 14, 0, 'stand_neutral', 'smug', act=[{'t': 0.1, 'walk': [list(P1_P)], 'dur': 2.0}, {'t': 2.1, 'pose': 'evil_rub_hands'}]),
    'P2': actor(P2_P[0], P2_P[1] + 12, 0, 'stand_neutral', 'smug', act=[{'t': 0.2, 'walk': [list(P2_P)], 'dur': 1.8}, {'t': 2.0, 'pose': 'arms_crossed'}]),
}, cam('BOSS', [C3[0] - 5, 4.4, C3[1] - 9], [C3[0], 3.2, C3[1] + 8], 48, move='push', amt=0.12), back=True)
cue(t + 0.2, 'mob/pillager/idle1', -6)
cue(t + 1.0, 'note/bass', -6)
cue(t + 1.5, 'note/bass', -6)

# 63. the boss rubs his hands
t = shot(1.4, {
    'BOSS': actor(*BOSS_P, 200, 'evil_rub_hands', 'smug', act=busy('evil_rub_hands', 'arms_crossed_smug', 0.0, 1.4, 0.45)),
}, cam('BOSS', [BOSS_P[0] - 2, 4.6, BOSS_P[1] + 6.5], [BOSS_P[0], 4.4, BOSS_P[1]], 40, punch=0.2, punch_t=0.1))
say(t + 0.1, 'BOSS', 'That prize is ours... hehehe.', 1.3)

# 64. the sister narrows her eyes at them
t = shot(1.3, {
    'SIS': actor(*SIS_P, 90, 'arms_crossed', 'anger', act=busy('arms_crossed', 'arms_crossed_annoyed', 0.0, 1.3, 0.5)),
}, cam('SIS', [SIS_P[0] + 5, 4.6, SIS_P[1] + 4], [SIS_P[0], 4.3, SIS_P[1]], 40),
    fx=[fx('emote', 'SIS', 0.1, icon='question', dur=1.0)])
say(t + 0.1, 'SIS', 'Hmm... I know those guys.', 1.2)

# 65. the host lifts his arm: ready...
t = shot(1.4, {
    'HOST': actor(*HOST_P, 0, 'point_up', 'joy', act=shake(0.0, 1.4, 1.2), dy=STAGE_Y),
}, cam('HOST', [HOST_P[0] + 4, 5.4, HOST_P[1] - 8], [HOST_P[0], 6.8, HOST_P[1]], 40), props=[PRIZE])
say(t + 0.1, 'HOST', 'Ready... set...', 1.2)

# 66. ...go: the horn
t = shot(0.9, {
    'HOST': actor(*HOST_P, 0, 'point_up', 'joy', act=[{'t': 0.0, 'pose': 'point_forward', 'lift': 0.4}], dy=STAGE_Y),
}, cam('HOST', [HOST_P[0] + 1, 6.4, HOST_P[1] - 5], [HOST_P[0], 6.6, HOST_P[1]], 38, punch=0.3, punch_t=0.0, shake=0.3, shake_t=0.05))
say(t + 0.05, 'HOST', 'GO!', 0.6)
cue(t + 0.05, 'note/didgeridoo', -2)

# 67. GO (the owner, 24.11: more angles, show what they do): from above, everyone throws himself at the sand...
t = shot(1.1, {**team(),
    'MIK': actor(*MIK_P, 90, 'dig', 'joy', act=busy('dig', 'look_down', 0.0, 1.1, 0.55)),
    'BOSS': actor(*BOSS_P, 90, 'dig', 'smug', act=busy('dig', 'look_down', 0.0, 1.1, 0.55)),
    'P1': actor(*P1_P, -90, 'dig', 'smug', act=busy('look_down', 'dig', 0.0, 1.1, 0.55)),
}, cam('MIK', [C2[0], 24.0, C2[1] + 20], [C2[0], 0, C2[1]], 60),
    fx=[fx('crumbs', w, 0.2, tex='sand') for w in ('JJ', 'MIK', 'BOSS')])
for k in (0.2, 0.7):
    cue(t + k, f'block/sand/sand{1 + int(k * 5)}', -6)

# 67b. ...JJ and the sister, close, scoop the sand into a heap, sand flying
t = shot(1.0, {**team('joy', 'joy', jj=busy('dig', 'push_hands', 0.0, 1.0, 0.5), sis=busy('push_hands', 'dig', 0.0, 1.0, 0.5))},
         cam('JJ', [(JJ_P[0] + SIS_P[0]) / 2, 4.2, (JJ_P[1] + SIS_P[1]) / 2 + 7.5], [(JJ_P[0] + SIS_P[0]) / 2, 2.0, (JJ_P[1] + SIS_P[1]) / 2], 50), back=True,
         fx=[fx('crumbs', 'JJ', 0.1, tex='sand'), fx('crumbs', 'SIS', 0.5, tex='sand')])
cue(t + 0.1, 'block/sand/sand5', -6)
cue(t + 0.5, 'block/sand/sand6', -6)

# 67c. ...and the pillagers dig like dogs, sand spraying behind them
t = shot(1.0, {'BOSS': actor(*BOSS_P, 0, 'dig', 'smug', act=busy('dig', 'push_hands', 0.0, 1.0, 0.5)),
               'P1': actor(*P1_P, 0, 'dig', 'smug', act=busy('push_hands', 'dig', 0.0, 1.0, 0.5))},
         cam('BOSS', [C3[0] - 2, 3.6, C3[1] - 8], [C3[0], 1.8, C3[1]], 46),
         fx=[fx('crumbs', 'BOSS', 0.1, tex='sand'), fx('crumbs', 'P1', 0.4, tex='sand')])
cue(t + 0.1, 'block/sand/sand8', -6)
cue(t + 0.4, 'mob/pillager/idle2', -10)
exec(action('part4'))
done()

# ================================================================ part 5: building, and three dirty tricks
part('part5')
accept('wall JJ@18', 'краб висит у JJ на ноге')
accept('hand MIK@27', 'Майки на миг вскидывает руку, втыкая флажок')
accept('still P2', 'второй разбойник в кадре 2 секунды, стоит 0,2 с, пока смотрит на краба')

# 68. JJ shapes a wall, the sister fills it
t = shot(2.0, team(), cam('JJ', [C1[0] - 10, 9.0, C1[1] + 22], [C1[0] + 6, 2.6, C1[1] - 2], 48),
         props=[castle('castle_jj1', t0=1.0)], fx=[fx('crumbs', 'JJ', 0.2, tex='sand'), fx('crumbs', 'SIS', 0.9, tex='sand')])
cue(t + 0.2, 'block/sand/sand2', -6)
cue(t + 0.9, 'block/sand/sand3', -6)

# 69. from above: the first walls stand
t = shot(1.8, team(), cam('JJ', [C1[0] + 1, 14.0, C1[1] + 4], [C1[0], 0, C1[1]], 46), props=[castle('castle_jj1')])
cue(t + 0.5, 'random/pop', -10)

# 70. Mikey builds... a crooked lump
t = shot(1.6, {
    'MIK': actor(*MIK_P, 90, 'dig', 'joy', act=busy('dig', 'push_hands', 0.0, 1.6, 0.4)),
}, cam('MIK', [MIK_P[0] - 3, 4.4, MIK_P[1] + 8], [C2[0] - 1, 2.6, C2[1]], 42), props=[PILE],
    fx=[fx('crumbs', 'MIK', 0.3, tex='sand')])
say(t + 0.2, 'MIK', 'Masterpiece!', 1.0)

# 71. the pillagers build a neat castle, three at once
t = shot(1.8, {
    'BOSS': actor(*BOSS_P, 90, 'dig', 'smug', act=busy('dig', 'look_down', 0.0, 1.8, 0.35)),
    'P1': actor(*P1_P, -90, 'dig', 'smug', act=busy('look_down', 'dig', 0.0, 1.8, 0.35)),
    'P2': actor(*P2_P, 180, 'dig', 'smug', act=busy('dig', 'look_down', 0.1, 1.8, 0.35)),
}, cam('BOSS', [C3[0] + 3, 5.0, C3[1] + 14], [C3[0], 2.6, C3[1]], 46),
    props=[dict(BAD, at=[C3[0], -1.5, C3[1]], to=[C3[0], 0, C3[1]], tm=0.0, dur=1.7)],   # the castle grows under their hands (work shown by the thing, not by two poses in turn)
    fx=[fx('crumbs', 'P1', 0.3, tex='sand'), fx('crumbs', 'BOSS', 0.9, tex='sand')])
accept(f'wall castle_bad@{len(S["shots"])}', 'замок разбойников вырастает из песка')

# 72. JJ's castle grows: towers
# (the owner, 26.11, #264: nothing happened, they only waved their arms): under their shovels the towers rise
t = shot(1.8, team(), cam('SIS', [C1[0] + 5, 4.4, C1[1] + 10], [C1[0], 2.8, C1[1]], 44), props=[castle('castle_jj1', t1=0.9), castle('castle_jj2', t0=0.9)],
         fx=[{'type': 'poof', 't': 0.9, 'at': [C1[0], 2.0, C1[1]], 'count': 16, 'color': [230, 215, 160]}, fx('sparkles', 'JJ', 1.0)])
cue(t + 0.9, 'random/pop', -6)
say(t + 0.3, 'SIS', 'Looking good, JJ!', 1.2)

# 73. one pillager picks up a beach ball and looks round
t = shot(1.4, {
    'P1': actor(*P1_P, 200, 'hold_item_forward', 'smug', act=[{'t': 0.0, 'pose': 'look_left'}, {'t': 0.5, 'pose': 'look_right'}, {'t': 1.0, 'pose': 'hold_item_forward'}]),
}, cam('P1', [P1_P[0] + 3, 4.4, P1_P[1] + 7], [P1_P[0], 4.0, P1_P[1]], 40),
    props=[BAD, prop('ball', [P1_P[0] - 0.8, 2.4, P1_P[1] + 1.6], scale=0.3)])

# 74. he winks at the other
t = shot(1.0, {
    'P1': actor(*P1_P, 230, 'hold_item_forward', 'smug', act=shake(0.0, 1.0, 1.5)),
}, cam('P1', [P1_P[0] - 1, 4.4, P1_P[1] + 5], [P1_P[0], 4.3, P1_P[1]], 38),
    props=[prop('ball', [P1_P[0] - 0.8, 2.4, P1_P[1] + 1.6], scale=0.3)],
    fx=[fx('emote', 'P1', 0.1, icon='like', dur=0.8)])
say(t + 0.1, 'P1', 'Heh.', 0.6)

# 75. a kick
t = shot(0.9, {
    'P1': actor(*P1_P, -90, 'wind_up_r', 'smug', act=[{'t': 0.25, 'pose': 'punch_r'}]),
}, cam('P1', [P1_P[0] - 2, 4.2, P1_P[1] + 8.5], [P1_P[0] - 2, 3.2, P1_P[1]], 48),   # (the sheet: his head was cut off)
    props=[prop('ball', [P1_P[0] - 1.8, 0.4, P1_P[1]], to=[P1_P[0] - 14, 8, P1_P[1] - 2], tm=0.25, dur=0.6, scale=0.3, spin=400)])
cue(t + 0.25, 'entity/player/attack/strong1', -4)

# 76. wide: the ball flies over the field in an arc
t = shot(1.3, {**team()}, cam('JJ', [C2[0], 10.0, C2[1] + 26], [C2[0], 4.0, C2[1]], 56),
              props=[castle('castle_jj2'), PILE, BAD, prop('ball', [C3[0] - 10, 6, C3[1] - 2], to=[C1[0] + 1, 2.4, C1[1] - 1], tm=0.0, dur=1.3, arc=10, scale=0.3, spin=600)])
cue(t, 'entity/player/attack/sweep1', -6)

# 77. close: the tower is gone
t = shot(0.9, team(), cam('JJ', [C1[0] - 1, 3.4, C1[1] + 7], [C1[0], 2.0, C1[1]], 40, shake=0.4, shake_t=0.05),
         props=[castle('castle_jj2', t1=0.08), castle('castle_jj1', t0=0.08)], fx=[fx('poof', 'JJ', 0.05), fx('crumbs', 'JJ', 0.1, tex='sand')])
cue(t + 0.05, 'block/sand/sand8', 0)
cue(t + 0.05, 'random/explode1', -14)

# 78. JJ frozen, sand in his hands: the vein of anger
t = shot(1.4, {
    'JJ': actor(*JJ_P, 120, 'hold_item_forward', 'anger', act=shake(0.2, 1.0, 3.0)),
}, cam('JJ', [JJ_P[0] + 3, 4.5, JJ_P[1] + 6], [JJ_P[0], 4.3, JJ_P[1]], 40, punch=0.2, punch_t=0.2),
    fx=[fx('angry', 'JJ', 0.2)])
say(t + 0.3, 'JJ', 'My tower!', 0.9)

# 79. the pillager shrugs: oops, sorry
t = shot(1.4, {
    'P1': actor(*P1_P, 240, 'shrug', 'smug', act=busy('shrug', 'open_palms_explain', 0.0, 1.4, 0.5)),
}, cam('P1', [P1_P[0] - 3, 4.5, P1_P[1] + 6], [P1_P[0], 4.3, P1_P[1]], 40))
say(t + 0.1, 'P1', 'Oops! Sorry-y!', 1.0)

# 80. the sister glares at him
t = shot(1.2, {
    'SIS': actor(*SIS_P, 80, 'angry_fists', 'anger', act=busy('angry_fists', 'arms_crossed_annoyed', 0.0, 1.2, 0.5)),
}, cam('SIS', [SIS_P[0] + 4, 4.5, SIS_P[1] + 5], [SIS_P[0], 4.3, SIS_P[1]], 40),
    fx=[fx('angry', 'SIS', 0.2)])

# 81. JJ sighs and builds it again
t = shot(1.8, team(face_jj='sad'), cam('JJ', [C1[0] - 4, 4.4, C1[1] + 10], [C1[0], 2.6, C1[1]], 44),
         props=[castle('castle_jj1', t1=1.2), castle('castle_jj2', t0=1.2)], fx=[fx('crumbs', 'JJ', 0.3, tex='sand'), fx('poof', 'JJ', 1.2)])
say(t + 0.1, 'JJ', 'Sigh... again.', 1.0)

# 82. the second pillager takes a crab out of his bucket
t = shot(1.4, {
    # the crab in his hand, snapping (#132: it hung in the air beside him)
    'P2': actor(*P2_P, 200, 'hold_item_forward', 'smug', act=busy('hold_item_forward', 'evil_rub_hands', 0.0, 1.4, 0.5),
                wear=worn_crab('Right Arm', (0, -1.25, -0.35), (0, 0, 0))),
}, cam('P2', [P2_P[0] - 3, 4.2, P2_P[1] + 6], [P2_P[0], 3.6, P2_P[1]], 40))
cue(t + 0.3, 'mob/armadillo/step1', -4)

# 83. the crab scuttles across the sand
CR0 = (JJ_P[0] + 14, JJ_P[1] + 4)
t = shot(1.4, {'JJ': actor(*JJ_P, 90, 'dig', 'joy', act=busy('dig', 'look_down', 0.0, 1.4, 0.4))}, cam('JJ', [(CR0[0] + JJ_P[0]) / 2 + 1, 2.6, CR0[1] + 9], [(CR0[0] + JJ_P[0]) / 2, 0.6, CR0[1] - 1], 46),
         props=[prop('crab', [CR0[0], 0, CR0[1]], to=[JJ_P[0] + 1.2, 0, JJ_P[1] + 0.8], tm=0.0, dur=1.4, scale=0.3)])
for k in (0.1, 0.4, 0.7, 1.0):
    cue(t + k, 'mob/armadillo/step2', -8)

# 84. JJ on his knees, happily building
t = shot(1.2, {'JJ': actor(*JJ_P, 90, 'dig', 'joy', act=busy('dig', 'look_down', 0.0, 1.2, 0.4))},
         cam('JJ', [JJ_P[0] - 1, 4.0, JJ_P[1] + 6], [JJ_P[0], 3.0, JJ_P[1]], 42),
         props=[castle('castle_jj2')] + critter(['crab_snap', 'crab'], (JJ_P[0] + 1.6, JJ_P[1] + 1.7), every=0.14, scale=1 / 18, yaw=200))   # the crab at his heel, he does not see it (#276)

# 85. snap: the crab on his foot
t = shot(0.8, {'JJ': actor(*JJ_P, 90, 'dig', 'joy')},
         cam('JJ', [JJ_P[0] + 3.5, 2.6, JJ_P[1] + 6.5], [JJ_P[0], 1.2, JJ_P[1] + 0.5], 42),
         props=[prop('crab', [JJ_P[0] + 0.6, 0, JJ_P[1] + 0.9], scale=0.3)])
cue(t + 0.3, 'entity/player/attack/strong2', -6)

# 86. his eyes go huge
# (the manager, #208: the crab was gone and he did not jump): it hangs on his foot, he leaps up in fright
t = shot(0.9, {'JJ': actor(*JJ_P, 120, 'dig', 'shout', act=[{'t': 0.0, 'pose': 'scared_hands_up', 'lift': 0.9, 'dur': 0.4}],
                           wear=worn_crab('Right Leg', (0, -1.55, -0.6), (0, 0, 0), scale=1 / 18))},
         cam('JJ', [JJ_P[0] + 4.5, 3.6, JJ_P[1] + 6.5], [JJ_P[0], 2.8, JJ_P[1]], 44, punch=0.3, punch_t=0.0),
         fx=[fx('emote', 'JJ', 0.0, icon='exclaim', dur=0.8)])
say(t + 0.05, 'JJ', 'OWWW!', 0.7)

# 87. he hops round the sand on one foot, the crab hanging on
t = shot(2.2, {'JJ': actor(*JJ_P, 120, 'jump_joy', 'cry', act=[{'t': 0.0, 'move': [-6.0, 4.0], 'dur': 2.0}] + [{'t': k / 10, 'lift': 0.6} for k in range(0, 22, 4)] + [{'t': 0.0, 'pose': 'scream_arms_up'}], wear=worn_crab('Right Leg', (0, -1.55, -0.6), (0, 0, 0), scale=1 / 18))},   # the crab on his foot the whole hop (#208, #276: big enough to see)
         cam('JJ', [JJ_P[0] - 3, 4.6, JJ_P[1] + 13], [JJ_P[0] - 3, 3.0, JJ_P[1] + 2], 46),
         fx=[fx('tears', 'JJ', 0.0, dur=2.0)])
for k in range(0, 22, 4):
    cue(t + k / 10, 'note/bit', -8)
say(t + 0.1, 'JJ', 'Get it off! Get it off!', 1.6)

# 88. Mikey stops building and stares
t = shot(1.2, {'MIK': actor(*MIK_P, 250, 'dig', 'surprise', act=busy('stand_worried', 'shocked_freeze', 0.0, 1.2, 0.6))},
         cam('MIK', [MIK_P[0] - 4, 4.5, MIK_P[1] + 5], [MIK_P[0], 4.3, MIK_P[1]], 40), fx=[fx('sweat', 'MIK', 0.1)])

# 89. the sister pulls the crab off and throws it over the rope
JJ_HOP = (JJ_P[0] - 6, JJ_P[1] + 4)
# (the engine's bodies, 27.11: 2.6 off, her head went into his as she bent) 3.4 off, the crab from her hand there
t = shot(1.4, {
    'JJ': actor(*JJ_HOP, 90, 'cry_standing', 'cry'),
    'SIS': actor(JJ_HOP[0] + 3.4, JJ_HOP[1], -90, 'reach_table', 'anger', act=[{'t': 0.3, 'pose': 'throw_up_r'}, {'t': 0.9, 'pose': 'hands_hips'}]),   # (#277) she bends to his foot, yanks the crab off and flings it
}, cam('SIS', [JJ_HOP[0] + 1.4, 4.4, JJ_HOP[1] + 8], [JJ_HOP[0] + 1.7, 3.6, JJ_HOP[1]], 44, back=True),   # (and turned to the lens her head came round in front of his)
    # (the manager, #209: it flew off from somewhere above): from her hand at his foot, up and away to the pillagers
    props=[prop('crab', [JJ_HOP[0] + 3.1, 0.6, JJ_HOP[1] + 0.2], to=[JJ_HOP[0] + 3.2, 3.4, JJ_HOP[1] - 0.2], tm=0.0, dur=0.35, scale=0.3, t1=0.35),
           prop('crab', [JJ_HOP[0] + 3.2, 3.4, JJ_HOP[1] - 0.2], to=[JJ_HOP[0] + 20, 12, JJ_HOP[1] - 6], tm=0.35, dur=0.9, arc=3, scale=0.3, spin=600, t0=0.35)])
cue(t + 0.35, 'entity/player/attack/sweep2', -6)
say(t + 0.1, 'SIS', 'Shoo!', 0.6)

# 90. wide: the crab flies right onto the pillagers' plot...
t = shot(1.3, {
    'BOSS': actor(*BOSS_P, 90, 'dig', 'smug', act=busy('dig', 'look_down', 0.0, 1.3, 0.4), wear=worn_crab(t0=1.0)),   # (#209) it holds on to his head from where it lands
}, cam('BOSS', [C3[0] - 12, 6.0, C3[1] + 12], [C3[0] - 4, 3.0, C3[1]], 46),
    props=[BAD, prop('crab', [C3[0] - 30, 14, C3[1] - 4], to=[BOSS_P[0], 5.4, BOSS_P[1]], tm=0.0, dur=1.0, scale=0.3, spin=400, t1=1.0)])   # (#209) it comes down on his head

# 91. ...and grabs the boss by the nose
# (the owner, #132: the crab hung in the air over him): it hangs on by his nose, worn on his head, snapping
t = shot(1.3, {'BOSS': actor(*BOSS_P, 160, 'scream_arms_up', 'cry', act=busy('scream_arms_up', 'scared_hands_up', 0.0, 1.3, 0.3), wear=worn_crab())},
         cam('BOSS', [BOSS_P[0] - 1, 4.4, BOSS_P[1] + 5.5], [BOSS_P[0], 4.4, BOSS_P[1]], 38, shake=0.3, shake_t=0.05),
         fx=[fx('tears', 'BOSS', 0.1, dur=1.1)])
say(t + 0.1, 'BOSS', 'YEOWCH!', 0.9)
accept(f'hand BOSS@{len(S["shots"])}', 'краб вцепился главарю в нос: это и есть шутка')

# 92. JJ and the sister give each other five
# (the owner, 26.11, #279: no faces at all): they turn to each other a quarter towards the lens, which is before them
_S92 = (JJ_HOP[0] + 2.6, JJ_HOP[1])
_F92 = (JJ_HOP[0] + 1.3, JJ_HOP[1] + 4)
t = shot(1.4, {
    'JJ': actor(*JJ_HOP, yaw_to(JJ_HOP, ((JJ_HOP[0] + _S92[0]) / 2 + 0.6, JJ_HOP[1] + 1.4)), 'stand_smile', 'laugh', act=[{'t': 0.2, 'pose': 'hold_out_r'}, {'t': 0.7, 'pose': 'laugh_bend'}]),
    'SIS': actor(*_S92, yaw_to(_S92, ((JJ_HOP[0] + _S92[0]) / 2 - 0.6, JJ_HOP[1] + 1.4)), 'stand_smile', 'laugh', act=[{'t': 0.2, 'pose': 'hold_out_r'}, {'t': 0.7, 'pose': 'laugh_bend'}]),
}, cam('JJ', [JJ_HOP[0] + 1.3, 4.2, JJ_HOP[1] + 7.5], [JJ_HOP[0] + 1.3, 3.8, JJ_HOP[1]], 42), yaw_ok=True)
cue(t + 0.45, 'entity/player/attack/knockback1', -6)
say(t + 0.7, 'SIS', 'Hahaha!', 0.7)

# 93. the castle almost done: three towers, a keep, a flag
t = shot(1.8, team(), cam('JJ', [C1[0] + 2, 3.6, C1[1] + 9], [C1[0], 2.8, C1[1]], 44), props=[castle('castle_jj2', t1=0.6), castle('castle_jj3', t0=0.6)],
         fx=[{'type': 'poof', 't': 0.6, 'at': [C1[0], 2.4, C1[1]], 'count': 16, 'color': [230, 215, 160]}, fx('sparkles', 'JJ', 0.7), fx('sparkles', 'SIS', 1.0)])
cue(t + 0.4, 'random/levelup', -14)
say(t + 0.3, 'JJ', "It's beautiful!", 1.0)

# 94. Mikey plants a flag on his lump, proud
t = shot(1.4, {'MIK': actor(*MIK_P, 90, 'proud_hands_hips', 'joy', act=busy('salute', 'proud_hands_hips', 0.0, 1.4, 0.5))},
         cam('MIK', [MIK_P[0] - 1, 4.0, MIK_P[1] + 7], [C2[0] - 1, 2.6, C2[1]], 42), props=[PILE])

# 95. the pillagers drag a barrel of seawater over, furious (the boss's nose still red)
BR = (C3[0] - 12, C3[1] - 10)
t = shot(1.8, {
    'BOSS': actor(BR[0] + 3, BR[1], -90, 'carry_box', 'anger', act=[{'t': 0.0, 'walk': [[BR[0] - 9, BR[1] + 4]], 'dur': 1.8}]),
    'P1': actor(BR[0] + 5, BR[1] + 1.6, -90, 'carry_box', 'anger', act=[{'t': 0.0, 'walk': [[BR[0] - 7, BR[1] + 5.6]], 'dur': 1.8}]),
}, cam('BOSS', [BR[0] - 4, 4.4, BR[1] + 13], [BR[0] - 3, 3.0, BR[1] + 2], 46),
    # (the manager, #210: the barrel went on its own): carried between the two at their hands, water slopping
    props=[prop('barrel', [BR[0] + 4, 1.4, BR[1] + 0.8], to=[BR[0] - 8, 1.4, BR[1] + 4.8], tm=0.0, dur=1.8, scale=0.6)],
    fx=[{'type': 'splash', 't': round(0.3 + k * 0.5, 2), 'at': [round(BR[0] + 4 - 12 * (0.3 + k * 0.5) / 1.8, 2), 3.0, round(BR[1] + 0.8 + 4 * (0.3 + k * 0.5) / 1.8, 2)], 'count': 8} for k in range(3)])
cue(t + 0.2, 'mob/pillager/idle2', -6)
say(t + 0.2, 'BOSS', 'Hmph! Let\'s see them beat THIS!', 1.5)

# 96. the boss points at JJ's castle
B2 = (BR[0] - 9, BR[1] + 4)
t = shot(1.2, {'BOSS': actor(*B2, -120, 'angry_fists', 'anger', act=[{'t': 0.15, 'pose': 'angry_shout_point'}, {'t': 0.75, 'pose': 'evil_rub_hands', 'face': 'smug'}])},   # he points, then rubs his hands (a pause had nothing in it)
         cam('BOSS', [B2[0] - 3, 4.4, B2[1] + 5], [B2[0], 4.3, B2[1]], 40))

# 97. they run at the castle with the barrel
t = shot(1.0, {
    'BOSS': actor(*B2, -120, 'carry_box', 'anger', act=[{'t': 0.0, 'walk': [[C1[0] + 9, C1[1] - 4]], 'dur': 1.0, 'run': True}]),
    'P1': actor(B2[0] + 2, B2[1] + 1.6, -120, 'carry_box', 'anger', act=[{'t': 0.0, 'walk': [[C1[0] + 11, C1[1] - 2.4]], 'dur': 1.0, 'run': True}]),
}, cam('BOSS', [C1[0] + 4, 3.8, C1[1] + 6], [C1[0] + 14, 3.0, C1[1] - 4], 46),
    props=[prop('barrel', [B2[0] + 1, 1.4, B2[1] + 0.8], to=[C1[0] + 10, 1.4, C1[1] - 3.2], tm=0.0, dur=1.0, scale=0.6)])   # (#210) between the two
accept(f'ground P1@{len(S["shots"])}', 'разбойник с бочкой добегает до края участка: один кадр')
for k in (0.1, 0.4, 0.7):
    cue(t + k, 'block/sand/sand5', -8)

# 98. the sister turns round
t = shot(0.9, {'SIS': actor(*SIS_P, 40, 'dig', 'surprise', act=[{'t': 0.0, 'turn': 60, 'dur': 0.25, 'pose': 'jolt_startle'}])},
         cam('SIS', [SIS_P[0] + 3, 4.4, SIS_P[1] + 5], [SIS_P[0], 4.3, SIS_P[1]], 38), fx=[fx('emote', 'SIS', 0.1, icon='exclaim', dur=0.8)])

# 99-100. the barrel tips: a wave washes over the castle and it melts
t = shot(1.8, {**team(face_jj='fear', face_sis='surprise', jj=busy('scared_hands_up', 'flinch', 0.0, 1.8, 0.4), sis=busy('flinch', 'scared_hands_up', 0.0, 1.8, 0.45)),
               'BOSS': actor(C1[0] + 10.5, C1[1] - 5, -120, 'push_hands', 'smug', act=busy('push_hands', 'point_laugh', 0.0, 1.8, 0.5))},
         cam('JJ', [C1[0] - 3, 6.0, C1[1] + 12], [C1[0] + 2, 2.0, C1[1] - 1], 48, shake=0.3, shake_t=0.3),
         props=[castle('castle_jj3', t1=0.7), castle('puddle', t0=0.7), prop('barrel', [C1[0] + 6.0, 0, C1[1] - 5.4], scale=0.6),
                prop('wave', [C1[0] + 6, 0, C1[1] - 3], to=[C1[0] - 1, 0, C1[1] + 0.5], tm=0.1, dur=0.6, scale=0.5, t1=0.9)],
         fx=[fx('splash', 'JJ', 0.6), fx('splash', 'SIS', 0.65)] + [{'type': 'splash', 't': round(0.1 + k * 0.1, 2), 'at': [round(C1[0] + 6 - k * 1.2, 2), 1.2, round(C1[1] - 5 + k * 0.8, 2)], 'count': 16} for k in range(5)])   # (#211) the sea water pours out of the barrel onto the castle
cue(t + 0.1, 'item/bucket/empty1', -2)
cue(t + 0.6, 'liquid/heavy_splash', -2)
cue(t + 0.9, 'random/fizz', -8)

# 101. wet, they stand by a puddle where the castle was
t = shot(1.5, {'JJ': actor(*JJ_P, 160, 'sad_slump', 'sad', act=busy('sad_slump', 'cry_standing', 0.3, 1.5, 0.6) + shake(0.0, 1.5, 1.6)),
               'SIS': actor(*SIS_P, 200, 'sad_slump', 'sad', act=busy('sad_slump', 'stand_worried', 0.2, 1.5, 0.6))},
         cam('JJ', [C1[0], 4.4, C1[1] + 10], [C1[0], 3.0, C1[1]], 44), props=[castle('puddle')],
         fx=[fx('sweat', 'JJ', 0.1)])
cue(t + 0.3, 'block/beehive/drip3', -4)

# 102. the pillagers laugh and point
t = shot(1.5, {
    'BOSS': actor(C1[0] + 11.5, C1[1] - 9, -120, 'point_laugh', 'laugh', act=busy('point_laugh', 'laugh_bend', 0.0, 1.5, 0.4)),
    'P1': actor(C1[0] + 14, C1[1] - 7, -120, 'laugh_bend', 'laugh', act=busy('laugh_bend', 'point_laugh', 0.0, 1.5, 0.4)),
}, cam('BOSS', [C1[0] + 6, 4.4, C1[1] + 4], [C1[0] + 10, 4.0, C1[1] - 3], 42))
say(t + 0.1, 'BOSS', 'Hahaha! Bye-bye castle!', 1.3)

# 103. JJ sits down in the sand and cries
t = shot(1.4, {'JJ': actor(*JJ_P, 160, 'sad_slump', 'cry', act=[{'t': 0.0, 'pose': 'sit_ground'}] + shake(0.2, 1.2, 1.6))},  # (crying with his face clear: the tears show it)
         cam('JJ', [JJ_P[0] + 1, 2.8, JJ_P[1] + 6], [JJ_P[0], 1.8, JJ_P[1]], 40), fx=[fx('tears', 'JJ', 0.2, dur=1.2)])
say(t + 0.3, 'JJ', 'Our castle...', 1.0)
accept(f"slide JJ@{len(S['shots'])}", 'JJ садится на песок и плачет')

# 104-105. the host looks at his watch: one minute left
t = shot(1.6, {'HOST': actor(*HOST_P, 0, 'look_at_phone', 'joy', act=[{'t': 0.6, 'pose': 'point_up'}], dy=STAGE_Y,
                             props=[{'kind': 'clock', 'hand': 'Right'}])},   # (the owner, 26.11, #275): his stopwatch, the game's clock, in his hand
         cam('HOST', [HOST_P[0] - 3, 6.8, HOST_P[1] - 8], [HOST_P[0], 6.6, HOST_P[1]], 40), props=[PRIZE])
say(t + 0.5, 'HOST', 'One minute left!', 1.0)
cue(t + 0.5, 'block/bell/bell_use02', -6)

# 106. Mikey looks over at crying JJ
t = shot(1.2, {'MIK': actor(*MIK_P, -110, 'stand_worried', 'sad', act=[{'t': 0.5, 'pose': 'sad_slump'}])},   # his shoulders drop once
         cam('MIK', [MIK_P[0] - 5, 4.5, MIK_P[1] + 4], [MIK_P[0], 4.3, MIK_P[1]], 40))

# 107. the sister lowers her head; the music drops away
t = shot(1.5, {'SIS': actor(*SIS_P, 150, 'sad_slump', 'anger', act=shake(0.4, 1.0, 0.8) + [{'t': 0.3, 'pose': 'angry_fists'}, {'t': 1.0, 'pose': 'sad_slump'}, {'t': 1.6, 'pose': 'angry_shout_point'}, {'t': 2.3, 'pose': 'angry_fists'}])},   # (the fit: her line runs 3 s: the standard's hang) her anger in her hands through it
         cam('SIS', [SIS_P[0] - 1, 4.2, SIS_P[1] + 5], [SIS_P[0], 4.2, SIS_P[1]], 38, move='push', amt=0.2))
cue(t + 0.2, 'note/bass', -4)

# 108. her eyes turn red
t = shot(1.3, {'DSIS': actor(*SIS_P, 150, 'angry_fists', 'anger', act=shake(0.0, 1.3, 2.5))},
         cam('DSIS', [SIS_P[0] - 0.6, 4.4, SIS_P[1] + 3.6], [SIS_P[0], 4.4, SIS_P[1]], 36, punch=0.3, punch_t=0.0),
         fx=[fx('flash', 'DSIS', 0.0, color=[255, 60, 60]), fx('spark', 'DSIS', 0.2, color=[255, 40, 40])])
cue(t, 'ambient/weather/thunder1', -4)

# 109. wide: the sky goes dark round her, red sparks
t = shot(1.6, {'DSIS': actor(*SIS_P, 150, 'power_spread', 'anger', act=shake(0.0, 1.6, 2.0)),
               'JJ': actor(*JJ_P, 90, 'sit_cry_ground', 'surprise', act=shake(0.0, 1.6, 1.0))},
         cam('DSIS', [C1[0], 7.0, C1[1] + 16], [C1[0] + 2, 3.6, C1[1]], 50), light='blocky-sunset', props=[castle('puddle')],
         fx=[fx('runes', 'DSIS', 0.1, dur=1.4, hand='Right', color=[230, 40, 40]), fx('runes', 'DSIS', 0.1, dur=1.4, hand='Left', color=[230, 40, 40])])
cue(t + 0.1, 'ambient/weather/thunder2', -6)

# 110. the pillagers stop laughing
t = shot(1.0, {'BOSS': actor(C1[0] + 11.5, C1[1] - 9, -120, 'laugh_bend', 'fear', act=[{'t': 0.1, 'pose': 'scared_hands_up'}]),
               'P1': actor(C1[0] + 14, C1[1] - 7, -120, 'laugh_bend', 'fear', act=[{'t': 0.2, 'pose': 'cower'}])},
         cam('BOSS', [C1[0] + 6, 4.4, C1[1] + 4], [C1[0] + 10, 4.0, C1[1] - 3], 40), light='blocky-sunset',
         fx=[fx('sweat', 'BOSS', 0.1), fx('sweat', 'P1', 0.2)])

# 111. JJ looks up
t = shot(0.9, {'JJ': actor(*JJ_P, 180, 'sit_cry_ground', 'surprise', act=[{'t': 0.1, 'pose': 'look_up'}])},
         cam('JJ', [JJ_P[0] + 1.5, 3.8, JJ_P[1] + 7.0], [JJ_P[0], 3.6, JJ_P[1]], 40), light='blocky-sunset')
say(t + 0.2, 'JJ', 'Sis...?', 0.6)

# 112. low: she rises into the air
# (the owner, #158: «в кадре почти ничего нет»): low and close before her, she fills the middle of the frame, the power
# that lifts her seen (red magic round her, a column under her, sand whirling, sparks), the sky dark red
t = shot(1.8, {'DSIS': actor(*SIS_P, 180, 'power_spread', 'anger', act=[{'t': 0.0, 'pose': 'float_hover'}, {'t': 0.3, 'pose': 'power_spread'}, {'t': 2.2, 'pose': 'angry_fists'}, {'t': 3.0, 'pose': 'power_spread'}], dy=1.5)},   # (the fit: the take made it 3.8 s) her fury on through the tail
         cam('DSIS', [SIS_P[0] + 1.5, 2.2, SIS_P[1] + 7.0], [SIS_P[0], 5.4, SIS_P[1]], 46, move='push', amt=0.2), light='blocky-sunset',
         fx=[fx('runes', 'DSIS', 0.0, dur=1.7, hand='Right', color=[230, 40, 40]), fx('runes', 'DSIS', 0.0, dur=1.7, hand='Left', color=[230, 40, 40]),
             fx('crumbs', 'DSIS', 0.4, tex='sand'), fx('spell', 'DSIS', 0.0, dur=4.0, rate=18, color=[230, 40, 40]),
             {'type': 'spell', 't': 0.0, 'dur': 4.0, 'rate': 12, 'color': [255, 140, 60], 'at': [SIS_P[0], 0.4, SIS_P[1]]},
             fx('smoke', 'DSIS', 0.0, dur=4.0, rate=3, color=[120, 20, 20], size=0.9), fx('spark', 'DSIS', 0.5, color=[230, 40, 40], count=12),
             fx('spark', 'DSIS', 1.2, color=[230, 40, 40], count=12)], yaw_ok=True)
say(t + 0.4, 'DSIS', "You'll pay for our castle!", 1.8)
cue(t + 0.2, 'ambient/weather/thunder3', -6)
for k in (28, 29, 30):
    accept(f'wall BOSS@{k}', 'разбойники несут бочку в руках')
    accept(f'wall P1@{k}', 'разбойники несут бочку в руках')
    accept(f'wall barrel@{k}', 'бочку несут и опрокидывают')
accept('ground BOSS@30', 'главарь бежит с бочкой')
for k in (6, 7):
    accept(f'wall P1@{k}', 'разбойник держит и пинает мяч')
for k, w in ((15, 'P2'), (16, 'JJ'), (22, 'SIS'), (23, 'BOSS'), (32, 'JJ'), (32, 'SIS'), (32, 'BOSS')):
    accept(f'wall {w}@{k}', 'краб в руке и на ноге, волна обдаёт героев: так и задумано')
accept('slide JJ@20', 'JJ скачет на одной ноге с крабом')
accept('slide P1@41', 'разбойник пятится в страхе')
accept('slide JJ@42', 'JJ сидит на песке и поднимает голову')
accept('ground DSIS@45', 'сестра в ярости парит над песком')
# the builders face their castles now (the yaw of the old staging mirrored, ep2lib.mirror_legacy_yaw): the lenses that
# looked at them across their castle go round to their side, the castle beside them, not before their faces
for k, eye, look in ((4, [96.0, 5.2, 19.0], [100.5, 2.8, 7.5]), (23, [96.4, 5.4, 18.5], [99.5, 3.0, 7.5]), (26, [46.6, 3.8, 17.0], [51.0, 2.8, 7.5])):
    S['shots'][k - 1]['cam'].update(eye=eye, look=look)
exec(action('part5'))
done()
