"""Part 2v of the second video, between the rescue and the quiet beach: the volleyball match. The pillagers own the net;
the boss calls the three «beach babies» and bets the beach on a game; Mikey referees from a cooler. JJ spikes a point,
the boss's spike knocks the referee over, a pillager trips JJ under the net, and the sister's rocket serve flattens
the boss. «This isn't over, see you at the contest!» sets up the rivalry of parts 4-7.

The court: the net between posts at blocks x -110 and -100, z 8 (studs x -275..-250, z 20); JJ and the sister on the
south side, the pillagers on the north (the sea behind them), Mikey on a cooler at the east end.
"""
from ep2lib import *

part('part2v')
NX, NZ = -262.5, 20.0                 # the middle of the net, studs
NET_TOP = 8.5
JJ_P, SIS_P = (NX - 5.0, NZ + 9.0), (NX + 5.0, NZ + 9.5)
BOSS_P, P1_P, P2_P = (NX, NZ - 8.5), (NX - 6.0, NZ - 10.0), (NX + 6.0, NZ - 9.5)
MIK_P = (NX + 20.0, NZ + 1.0)          # clear of the net's east post (x -250)
COOLER = prop('barrel', [MIK_P[0], 0, MIK_P[1]], scale=0.45)
BALL = 0.3


def ball(a, b, tm=0.0, dur=0.9, arc=7.0, **kw):
    return prop('ball', a, to=b, tm=tm, dur=dur, arc=arc, scale=BALL, spin=500, **kw)


def side_cam(on, push=0.0):
    """the classic side view of a match: from the east, both halves and the net in frame"""
    return cam(on, [NX - 24, 6.0, NZ + 2], [NX + 2, 3.4, NZ], 50, **({'move': 'push', 'amt': push} if push else {}))


def pillagers(face='smug', act_b=None, act_1=None, act_2=None):
    return {'BOSS': actor(*BOSS_P, 180, 'stand_neutral', face, act=act_b or busy('arms_crossed_smug', 'stand_neutral', 0.0, 3.0, 0.8)),
            'P1': actor(*P1_P, 170, 'stand_neutral', face, act=act_1 or busy('stand_neutral', 'hands_up_small', 0.1, 3.0, 0.7)),
            'P2': actor(*P2_P, 190, 'stand_neutral', face, act=act_2 or busy('hands_up_small', 'stand_neutral', 0.2, 3.0, 0.7))}


def team(face='joy', act_j=None, act_s=None):
    return {'JJ': actor(*JJ_P, 0, 'stand_neutral', face, act=act_j or busy('stand_neutral', 'hands_up_small', 0.0, 3.0, 0.6)),
            'SIS': actor(*SIS_P, 0, 'stand_neutral', face, act=act_s or busy('hands_up_small', 'stand_neutral', 0.1, 3.0, 0.6))}


# 1. wide: the court by the snack stand; the pillagers knock a ball about, the three walk up from the dunes
t = shot(3.0, {**pillagers(act_b=busy('hands_up_small', 'jump_joy', 0.0, 3.0, 0.5)),
               'JJ': actor(JJ_P[0], JJ_P[1] + 16, 0, 'stand_smile', 'joy', act=[{'t': 0.0, 'walk': [list(JJ_P)], 'dur': 2.8}]),
               'SIS': actor(SIS_P[0], SIS_P[1] + 16, 0, 'stand_smile', 'joy', act=[{'t': 0.1, 'walk': [list(SIS_P)], 'dur': 2.8}]),
               'MIK': actor(MIK_P[0] - 3, MIK_P[1] + 18, 0, 'stand_smile', 'joy', act=[{'t': 0.0, 'walk': [[MIK_P[0] - 3, MIK_P[1] + 4]], 'dur': 2.8}])},
         cam('BOSS', [NX + 10, 9.0, NZ + 26], [NX, 2.5, NZ - 2], 54, move='push', amt=0.15),
         props=[COOLER, ball([BOSS_P[0], 6, BOSS_P[1]], [P1_P[0], 6, P1_P[1]], tm=0.2, dur=0.8, arc=4),
                ball([P1_P[0], 6, P1_P[1]], [P2_P[0], 6, P2_P[1]], tm=1.0, dur=0.9, arc=4, t0=1.0)], establish=True)
cue(t + 0.2, 'entity/player/attack/weak1', -8)
cue(t + 1.0, 'entity/player/attack/weak2', -8)
for k in (0.4, 1.0, 1.6, 2.2):
    cue(t + k, f'block/sand/sand{3 + int(k * 3)}', -12)

# 2. the boss turns round, smug
t = shot(1.8, {'BOSS': actor(*BOSS_P, 0, 'stand_neutral', 'smug', act=[{'t': 0.0, 'turn': 180, 'dur': 0.4}, {'t': 0.5, 'pose': 'arms_crossed_smug'}])},
         cam('BOSS', [BOSS_P[0] - 2, 4.6, BOSS_P[1] + 7], [BOSS_P[0], 4.4, BOSS_P[1]], 40))
say(t + 0.4, 'BOSS', 'Well, well... beach babies.', 1.3)

# 3. JJ: who are you calling babies?
t = shot(1.6, {'JJ': actor(*JJ_P, 0, 'stand_neutral', 'anger', act=busy('angry_fists', 'stand_neutral', 0.0, 1.6, 0.5))},
         cam('JJ', [JJ_P[0] + 2, 4.6, JJ_P[1] - 6.5], [JJ_P[0], 4.4, JJ_P[1]], 40), fx=[fx('angry', 'JJ', 0.3)])
say(t + 0.1, 'JJ', 'Who are you calling babies?!', 1.3)

# 4. the boss points: play us; the losers leave the beach
t = shot(2.0, {'BOSS': actor(*BOSS_P, 180, 'angry_shout_point', 'smug', act=busy('angry_shout_point', 'evil_rub_hands', 0.0, 2.0, 0.7))},
         cam('BOSS', [BOSS_P[0] + 2.5, 4.6, BOSS_P[1] + 7], [BOSS_P[0], 4.4, BOSS_P[1]], 40, punch=0.15, punch_t=0.1))
say(t + 0.1, 'BOSS', 'Play us! Losers leave the beach!', 1.6)
cue(t + 0.3, 'note/bass', -6)

# 5. the sister, hands on hips: you're on
t = shot(1.4, {'SIS': actor(*SIS_P, 0, 'hands_hips', 'smug', act=busy('hands_hips', 'proud_chest_out', 0.0, 1.4, 0.5))},
         cam('SIS', [SIS_P[0] - 2, 4.6, SIS_P[1] - 6.5], [SIS_P[0], 4.4, SIS_P[1]], 40))
say(t + 0.1, 'SIS', "You're on!", 0.8)

# 6. Mikey hops onto the cooler with a salute: the referee
t = shot(1.8, {'MIK': actor(MIK_P[0] - 2, MIK_P[1] + 2, -90, 'stand_smile', 'joy', act=[{'t': 0.0, 'move': [2.0, -2.0], 'dur': 0.4, 'lift': 0.8}, {'t': 0.6, 'pose': 'open_palms_explain'}], dy=2.25)},
         cam('MIK', [MIK_P[0] - 6, 4.6, MIK_P[1] + 4], [MIK_P[0], 5.0, MIK_P[1]], 42), props=[COOLER])
say(t + 0.5, 'MIK', "I'll be the referee!", 1.2)
cue(t + 0.4, 'block/wooden_door/close1', -10)
accept('slide MIK@6', 'Майки запрыгивает на холодильник')
accept('ground MIK@6', 'Майки запрыгивает на холодильник')

# 7. wide from the side: both teams in place; Mikey's whistle (a flute note)
t = shot(1.8, {**pillagers('anger'), **team(), 'MIK': actor(*MIK_P, -90, 'point_up', 'joy', act=shake(0.4, 1.0, 1.5), dy=2.25)},
         side_cam('BOSS', 0.1), props=[COOLER])
cue(t + 0.4, 'note/flute', -2)
cue(t + 0.55, 'note/flute', -2)
accept('ground MIK@7', 'Майки стоит на холодильнике')

# 8. the sister serves: the ball sails over the net
t = shot(1.6, {**team(act_s=[{'t': 0.0, 'pose': 'wind_up_r'}, {'t': 0.45, 'pose': 'point_forward'}, {'t': 1.0, 'pose': 'stand_neutral'}]), **pillagers()},
         side_cam('SIS'), props=[ball([SIS_P[0], 5.5, SIS_P[1] - 1], [P1_P[0], 5.0, P1_P[1]], tm=0.45, dur=1.1, arc=7)])
cue(t + 0.45, 'entity/player/attack/strong3', -6)

# 9. a pillager bumps it back
t = shot(1.4, {**pillagers(act_1=[{'t': 0.0, 'pose': 'hands_up_small'}, {'t': 0.2, 'pose': 'push_hands', 'lift': 0.3}]), **team()},
         side_cam('P1'), props=[ball([P1_P[0], 5.0, P1_P[1]], [JJ_P[0] + 1, 7.0, JJ_P[1] - 2], tm=0.2, dur=1.1, arc=7)])
cue(t + 0.2, 'entity/player/attack/weak3', -6)

# 10. JJ leaps and spikes it: a low angle, a shake
t = shot(1.2, {'JJ': actor(*JJ_P, 0, 'stand_neutral', 'shout', act=[{'t': 0.0, 'pose': 'wind_up_r', 'lift': 1.4}, {'t': 0.35, 'pose': 'punch_r'}])},
         cam('JJ', [JJ_P[0] + 4, 2.0, JJ_P[1] + 4], [JJ_P[0], 6.0, JJ_P[1] - 2], 46, shake=0.4, shake_t=0.38),
         props=[ball([JJ_P[0] + 0.5, 8.5, JJ_P[1] - 1.5], [P2_P[0] - 2, 0.4, P2_P[1] + 3], tm=0.35, dur=0.4, arc=0)],
         fx=[fx('crit', 'JJ', 0.36)])
say(t + 0.3, 'JJ', 'HYAAA!', 0.6)
cue(t + 0.36, 'entity/player/attack/crit1', -2)

# 11. the ball slams into the sand by a cowering pillager
t = shot(1.3, {'P2': actor(*P2_P, 190, 'stand_neutral', 'fear', act=[{'t': 0.0, 'pose': 'shocked_freeze'}])},
         cam('P2', [P2_P[0] + 3, 3.2, P2_P[1] + 8], [P2_P[0] - 1, 1.6, P2_P[1] + 2], 42, shake=0.5, shake_t=0.05),
         props=[prop('ball', [P2_P[0] - 2, 0.4, P2_P[1] + 3], scale=BALL)], fx=[fx('dust', 'P2', 0.05, tex='sand'), fx('sweat', 'P2', 0.3)])
cue(t + 0.05, 'block/sand/sand15', 0)

# 12. Mikey: point to JJ
t = shot(1.4, {'MIK': actor(*MIK_P, -100, 'point_forward', 'joy', act=busy('point_forward', 'open_palms_explain', 0.0, 1.4, 0.5), dy=2.25)},
         cam('MIK', [MIK_P[0] - 5, 5.0, MIK_P[1] + 3], [MIK_P[0], 5.2, MIK_P[1]], 40), props=[COOLER])
say(t + 0.1, 'MIK', 'Point, JJ!', 0.8)
accept('ground MIK@12', 'Майки стоит на холодильнике')

# 13. the boss: a vein of anger
t = shot(1.2, {'BOSS': actor(*BOSS_P, 180, 'angry_fists', 'anger', act=shake(0.1, 1.0, 2.5))},
         cam('BOSS', [BOSS_P[0] - 1.5, 4.6, BOSS_P[1] + 6], [BOSS_P[0], 4.4, BOSS_P[1]], 38, punch=0.2, punch_t=0.1), fx=[fx('angry', 'BOSS', 0.1)])
say(t + 0.2, 'BOSS', 'Grrr...', 0.8)

# 14. his spike: hard, wild, straight off the court...
t = shot(1.2, {**pillagers(act_b=[{'t': 0.0, 'pose': 'wind_up_r', 'lift': 1.2}, {'t': 0.35, 'pose': 'punch_r'}]), **team('surprise')},
         side_cam('BOSS'), props=[ball([BOSS_P[0], 8.0, BOSS_P[1] + 1], [MIK_P[0], 7.4, MIK_P[1]], tm=0.35, dur=0.85, arc=1)])
cue(t + 0.35, 'entity/player/attack/strong4', -2)

# 15. ...into the referee's head: Mikey topples off his cooler
t = shot(1.4, {'MIK': actor(*MIK_P, -100, 'point_forward', 'dizzy', act=[{'t': 0.05, 'pose': 'fall_back', 'move': [2.6, 0.0], 'dur': 0.4}], dy=2.25)},
         cam('MIK', [MIK_P[0] - 5, 4.4, MIK_P[1] + 4], [MIK_P[0] + 1, 3.6, MIK_P[1]], 42, shake=0.5, shake_t=0.05),
         props=[COOLER, ball([MIK_P[0] - 0.3, 6.6, MIK_P[1]], [MIK_P[0] - 6, 9, MIK_P[1] + 3], tm=0.05, dur=0.6, arc=3)],
         fx=[fx('dizzy', 'MIK', 0.2, dur=1.1), fx('crit', 'MIK', 0.05)])
cue(t + 0.05, 'random/anvil_land', -10)
cue(t + 0.5, 'damage/fallsmall', -4)
for w in ('slide', 'ground', 'wall'):
    accept(f'{w} MIK@15', 'мяч сбивает Майки с холодильника')

# 16. JJ and the sister wince
t = shot(1.1, {**team('fear', act_j=[{'t': 0.0, 'pose': 'shocked_freeze'}], act_s=[{'t': 0.05, 'pose': 'shocked_freeze'}])},
         cam('JJ', [NX, 4.4, JJ_P[1] - 7], [NX, 4.0, JJ_P[1]], 46), fx=[fx('sweat', 'JJ', 0.1), fx('sweat', 'SIS', 0.15)])

# 17. Mikey sits up, dizzy: point... for nobody
t = shot(1.6, {'MIK': actor(MIK_P[0] + 3, MIK_P[1], -90, 'sit_dizzy', 'dizzy', act=shake(0.0, 1.6, 1.2))},
         cam('MIK', [MIK_P[0] - 2, 2.6, MIK_P[1] + 3], [MIK_P[0] + 3, 2.0, MIK_P[1]], 40), props=[COOLER],
         fx=[fx('dizzy', 'MIK', 0.0, dur=1.5)])
say(t + 0.2, 'MIK', 'Point... for... nobody...', 1.3)

# 18. the next rally: a pillager crawls under the net and trips JJ
t = shot(1.8, {'P2': actor(NX + 1, NZ + 3, 200, 'crouch_hide', 'smug', act=[{'t': 0.3, 'pose': 'sneak'}]),
               'JJ': actor(NX - 0.5, NZ + 6, 0, 'run_happy', 'joy', act=[{'t': 0.6, 'pose': 'fall_forward', 'face': 'surprise'}])},
         cam('JJ', [NX + 8, 3.0, NZ + 9], [NX, 1.8, NZ + 4.5], 44, shake=0.3, shake_t=0.75),
         fx=[fx('dust', 'JJ', 0.75, tex='sand')])
cue(t + 0.6, 'entity/player/attack/knockback1', -6)
cue(t + 0.75, 'damage/fallsmall', -4)
for w in ('slide', 'wall'):
    accept(f'{w} JJ@18', 'JJ спотыкается о ногу разбойника и падает')
    accept(f'{w} P2@18', 'разбойник ползёт под сеткой')

# 19. the pillagers laugh: our point
t = shot(1.4, {**pillagers('laugh', act_b=busy('point_laugh', 'laugh_bend', 0.0, 1.4, 0.4), act_1=busy('laugh_bend', 'point_laugh', 0.0, 1.4, 0.4),
                           act_2=busy('laugh_bend', 'stand_neutral', 0.0, 1.4, 0.4))},
         cam('BOSS', [NX + 3, 4.6, NZ - 1], [NX, 4.0, BOSS_P[1]], 46))
say(t + 0.1, 'BOSS', 'Hahaha! Our point!', 1.0)

# 20. the sister's eyes flash; a vein; she picks the ball up
t = shot(1.4, {'SIS': actor(*SIS_P, 0, 'angry_fists', 'anger', act=shake(0.0, 1.4, 2.5))},
         cam('SIS', [SIS_P[0] - 1, 4.6, SIS_P[1] - 5.5], [SIS_P[0], 4.4, SIS_P[1]], 38, punch=0.25, punch_t=0.1),
         fx=[fx('angry', 'SIS', 0.1), fx('flash', 'SIS', 0.1, color=[255, 120, 120])])
say(t + 0.3, 'SIS', 'Oh, now I\'m mad.', 1.0)
cue(t + 0.1, 'note/bassattack', -4)

# 21. her serve: a wind-up, red sparks round the ball
t = shot(1.4, {'SIS': actor(*SIS_P, 0, 'wind_up_r', 'anger', act=[{'t': 0.6, 'pose': 'point_forward', 'lift': 0.6}])},
         cam('SIS', [SIS_P[0] + 4, 3.0, SIS_P[1] + 3], [SIS_P[0], 5.0, SIS_P[1] - 2], 44, shake=0.4, shake_t=0.62),
         props=[ball([SIS_P[0] + 0.6, 6.0, SIS_P[1] - 0.8], [SIS_P[0] - 3, 6.5, SIS_P[1] - 12], tm=0.6, dur=0.3, arc=0)],
         fx=[fx('spark', 'SIS', 0.2, color=[255, 60, 60]), fx('flash', 'SIS', 0.6, color=[255, 220, 200])])
cue(t + 0.6, 'random/explode1', -10)
cue(t + 0.62, 'entity/player/attack/strong5', 0)

# 22. the rocket ball hits the boss square: he is flung back into the sand
t = shot(1.4, {'BOSS': actor(*BOSS_P, 180, 'stand_neutral', 'surprise', act=[{'t': 0.2, 'pose': 'flung_back', 'move': [0.0, -5.0], 'dur': 0.4, 'face': 'dizzy', 'lift': 0.5}]),
               'P1': actor(*P1_P, 170, 'stand_neutral', 'surprise', act=[{'t': 0.4, 'pose': 'shocked_freeze'}])},
         cam('BOSS', [BOSS_P[0] + 9, 4.2, BOSS_P[1] + 4], [BOSS_P[0], 3.0, BOSS_P[1] - 2], 46, shake=0.6, shake_t=0.2),
         props=[ball([BOSS_P[0], 6, BOSS_P[1] + 14], [BOSS_P[0], 4.2, BOSS_P[1]], tm=0.0, dur=0.2, arc=0, t1=0.25)],
         fx=[fx('crit', 'BOSS', 0.2), fx('dust', 'BOSS', 0.6, tex='sand'), fx('poof', 'BOSS', 0.6)])
cue(t + 0.2, 'random/explode2', -6)
cue(t + 0.6, 'block/sand/sand18', -2)
for w in ('slide', 'ground'):
    accept(f'{w} BOSS@22', 'мяч сбивает главаря в песок')

# 23. the boss in the sand, dizzy; the two others stare
t = shot(1.6, {'BOSS': actor(BOSS_P[0], BOSS_P[1] - 5, 180, 'lying_back', 'dizzy', act=shake(0.0, 1.6, 1.0)),
               'P1': actor(*P1_P, 150, 'shocked_freeze', 'surprise', act=busy('shocked_freeze', 'scared_hands_up', 0.0, 1.6, 0.6)),
               'P2': actor(*P2_P, 210, 'shocked_freeze', 'surprise', act=busy('scared_hands_up', 'shocked_freeze', 0.1, 1.6, 0.6))},
         cam('BOSS', [BOSS_P[0] + 2, 5.0, BOSS_P[1] + 3], [BOSS_P[0], 1.0, BOSS_P[1] - 5], 48), fx=[fx('dizzy', 'BOSS', 0.0, dur=1.5)])
cue(t + 0.2, 'mob/pillager/hurt1', -6)

# 24. Mikey, back on his cooler: game, JJ's team wins
t = shot(1.6, {'MIK': actor(*MIK_P, -100, 'arms_up', 'joy', act=busy('open_palms_explain', 'point_forward', 0.0, 1.6, 0.4), dy=2.25)},
         cam('MIK', [MIK_P[0] - 5, 5.0, MIK_P[1] + 3], [MIK_P[0], 5.2, MIK_P[1]], 40), props=[COOLER],
         fx=[fx('sparkles', 'MIK', 0.2)])
say(t + 0.1, 'MIK', "Game! JJ's team wins!", 1.3)
cue(t + 0.1, 'note/flute', -2)
accept('ground MIK@24', 'Майки стоит на холодильнике')

# 25. JJ and the sister give each other five, laughing
t = shot(1.5, {'JJ': actor(NX - 1.4, JJ_P[1], 90, 'stand_smile', 'laugh', act=[{'t': 0.2, 'pose': 'hold_out_r'}, {'t': 0.7, 'pose': 'laugh_bend'}, {'t': 1.1, 'pose': 'stand_smile'}]),
               'SIS': actor(NX + 1.4, JJ_P[1], -90, 'stand_smile', 'laugh', act=[{'t': 0.2, 'pose': 'hold_out_r'}, {'t': 0.7, 'pose': 'laugh_bend'}, {'t': 1.1, 'pose': 'stand_smile'}])},
         cam('JJ', [NX, 4.4, JJ_P[1] + 6.5], [NX, 4.0, JJ_P[1]], 42))
cue(t + 0.45, 'entity/player/attack/knockback2', -6)
say(t + 0.7, 'SIS', 'Easy!', 0.6)

# 26. the boss staggers up and points: this isn't over
t = shot(2.2, {'BOSS': actor(BOSS_P[0], BOSS_P[1] - 3, 180, 'angry_shout_point', 'anger', act=busy('angry_shout_point', 'angry_fists', 0.0, 2.2, 0.7))},
         cam('BOSS', [BOSS_P[0] - 2, 4.6, BOSS_P[1] + 4], [BOSS_P[0], 4.4, BOSS_P[1] - 3], 40), fx=[fx('angry', 'BOSS', 0.1)])
say(t + 0.1, 'BOSS', "This isn't over! See you at the contest!", 2.0)
cue(t + 0.1, 'mob/pillager/idle3', -6)

# 27. the pillagers stomp off along the beach; Mikey's stomach rumbles: I'm hungry
t = shot(2.4, {'BOSS': actor(BOSS_P[0], BOSS_P[1] - 3, 90, 'angry_fists', 'anger', act=[{'t': 0.0, 'walk': [[BOSS_P[0] + 24, BOSS_P[1] - 6]], 'dur': 2.3}]),
               'P1': actor(*P1_P, 90, 'stand_neutral', 'sad', act=[{'t': 0.1, 'walk': [[P1_P[0] + 24, P1_P[1] - 4]], 'dur': 2.3}]),
               'MIK': actor(NX + 4, JJ_P[1] + 2, 0, 'stand_smile', 'joy', act=[{'t': 1.0, 'pose': 'hand_on_chest', 'face': 'sad'}] + shake(1.2, 1.0, 2.0)),
               'JJ': actor(NX - 1.4, JJ_P[1], 30, 'stand_smile', 'joy', act=busy('stand_smile', 'shrug', 0.0, 2.4, 0.8))},
         cam('MIK', [NX + 6, 4.6, JJ_P[1] + 10], [NX + 2, 3.6, JJ_P[1] - 6], 50))
say(t + 1.1, 'MIK', "I'm hungry...", 1.0)
cue(t + 1.0, 'random/burp', -14)
for k in (10, 15, 21, 22):
    accept(f'wall ball@{k}', 'мяч пролетает над сеткой и сквозь её прутья')
accept('wall BOSS@22', 'мяч попадает в главаря')
for k in (6, 7, 12, 24):
    accept(f'wall MIK@{k}', 'Майки стоит на холодильнике')

done()
