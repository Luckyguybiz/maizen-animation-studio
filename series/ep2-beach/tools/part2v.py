"""Part 2v of the second video, between the rescue and the quiet beach: the volleyball match. The pillagers own the net;
the boss calls the three «beach babies» and bets the beach on a game; Mikey referees from the umpire's chair. JJ
spikes a point that slams into the sand, the boss's wild spike knocks the referee off his chair, a pillager crawls
under the net and trips JJ, and the sister's rocket serve flattens the boss. «This isn't over, see you at the contest!»
sets up the rivalry of parts 4-7.

Made again after the owner's notes of 24.11 (67-74): more angles in every beat, a real volleyball, the place round the
court built up, the ball's hits shown, the referee on a tall chair, nobody left hanging in the air.

The court: the net between posts at blocks x -110 and -100, z 8 (studs x -275..-250, z 20); JJ and the sister on the
south side, the pillagers on the north (the sea behind them), the umpire's chair east of the net (blocks -97..-96, z 8..9).
"""
from ep2lib import *

part('part2v')
accept('hand SIS@26', 'сестра замахивается для подачи, рука на миг у лица')
NX, NZ = -262.5, 20.0                 # the middle of the net, studs
JJ_P, SIS_P = (NX - 5.0, NZ + 9.0), (NX + 5.0, NZ + 9.5)
BOSS_P, P1_P, P2_P = (NX, NZ - 8.5), (NX - 6.0, NZ - 10.0), (NX + 6.0, NZ - 9.5)
CH = (-240.0, 22.5)                    # the umpire's chair, the middle of its seat
SEAT = 6.25                            # how high Mikey sits on it (the seat's slab, 2.5 blocks over the sand)
VB = 0.035                             # the volleyball's model (game_cells.volleyball: 15 cells), about 1.3 studs across


def k_now():
    return len(S['shots'])


def ball(a, b, tm=0.0, dur=0.9, arc=7.0, **kw):
    return prop('vball', a, to=b, tm=tm, dur=dur, arc=arc, scale=VB, spin=500, **kw)


def side_cam(on, push=0.0):
    """the side view of a match: from the east beyond the chair, both halves and the net in frame"""
    return cam(on, [NX - 26, 7.0, NZ + 3], [NX + 2, 3.4, NZ], 48, **({'move': 'push', 'amt': push} if push else {}))


def pillagers(face='smug', act_b=None, act_1=None, act_2=None):
    return {'BOSS': actor(*BOSS_P, 180, 'stand_neutral', face, act=act_b or busy('arms_crossed_smug', 'stand_neutral', 0.0, 3.0, 0.5)),
            'P1': actor(*P1_P, 170, 'stand_neutral', face, act=act_1 or busy('stand_neutral', 'hands_up_small', 0.1, 3.0, 0.45)),
            'P2': actor(*P2_P, 190, 'stand_neutral', face, act=act_2 or busy('hands_up_small', 'stand_neutral', 0.2, 3.0, 0.45))}


def team(face='joy', act_j=None, act_s=None):
    return {'JJ': actor(*JJ_P, 0, 'stand_neutral', face, act=act_j or busy('stand_neutral', 'hands_up_small', 0.0, 3.0, 0.45)),
            'SIS': actor(*SIS_P, 0, 'stand_neutral', face, act=act_s or busy('hands_up_small', 'stand_neutral', 0.1, 3.0, 0.45))}


def referee(pose='sit_chair', face='joy', act=None):
    return {'MIK': actor(*CH, 90, pose, face, act=act or busy('sit_chair', 'sit_point', 0.0, 3.0, 0.5), dy=SEAT)}


def seat_ok(k, why='Майки сидит на вышке судьи'):
    for g in ('ground', 'wall', 'slide'):
        accept(f'{g} MIK@{k}', why)


# 1. wide over the net (the owner, #67: show who is there): from the south over the net and its white bands, the three
# pillagers on the far side passing the ball with their hands, the sea and the island behind them
t = shot(2.2, {**pillagers(act_b=[{'t': 0.0, 'pose': 'hands_up_small'}, {'t': 0.15, 'lift': 0.5, 'dur': 0.3}, {'t': 0.5, 'pose': 'stand_neutral'}] + busy('stand_neutral', 'hands_up_small', 0.9, 2.2, 0.45),
                   act_1=busy('stand_neutral', 'hands_up_small', 0.0, 0.8, 0.4) + [{'t': 0.85, 'pose': 'push_hands'}, {'t': 1.25, 'pose': 'stand_neutral'}],
                   act_2=busy('stand_neutral', 'hands_up_small', 0.0, 1.7, 0.45) + [{'t': 1.75, 'pose': 'hands_up_small', 'lift': 0.4, 'dur': 0.3}])},
         cam('BOSS', [NX - 10, 17.0, NZ + 22], [NX, 3.0, NZ - 8], 50, move='push', amt=0.1),
         # (the owner, #239: the ball stuck in his head): the mate takes it on his forearms before him, not on his head
         props=[ball([BOSS_P[0], 5.8, BOSS_P[1] + 0.4], [P1_P[0] + 0.2, 3.3, P1_P[1] + 1.3], tm=0.2, dur=0.7, arc=4, t1=0.9),
                ball([P1_P[0] + 0.2, 3.3, P1_P[1] + 1.3], [P2_P[0], 5.9, P2_P[1] + 0.4], tm=0.9, dur=0.85, arc=4.5, t0=0.9)], establish=True)
cue(t + 0.2, 'entity/player/attack/weak1', -8)
cue(t + 0.9, 'entity/player/attack/weak2', -8)
cue(t + 1.75, 'entity/player/attack/weak3', -8)

# 1b. a second angle (#67): low from the side of the court, the pillagers in profile, the ball off the boss's hands, a
# bump from his mate's forearms, a set over his head; the net at the edge of the frame
t = shot(1.8, {**pillagers(act_b=[{'t': 0.0, 'pose': 'hands_up_small'}, {'t': 0.1, 'lift': 0.6, 'dur': 0.3}, {'t': 0.45, 'pose': 'arms_crossed_smug'}],
                   act_1=[{'t': 0.0, 'pose': 'stand_neutral'}, {'t': 0.55, 'pose': 'push_hands'}, {'t': 0.95, 'pose': 'hands_up_small'}, {'t': 1.4, 'pose': 'stand_neutral'}],
                   act_2=busy('stand_neutral', 'hands_up_small', 0.0, 1.8, 0.4))},
         cam('P1', [NX + 8, 3.8, NZ - 1.5], [NX - 3, 3.8, NZ - 9.5], 50),
         props=[ball([BOSS_P[0], 6.0, BOSS_P[1] + 0.4], [P1_P[0] + 0.3, 3.3, P1_P[1] + 1.3], tm=0.1, dur=0.5, arc=2.5, t1=0.6),
                ball([P1_P[0] + 0.3, 3.3, P1_P[1] + 1.3], [P1_P[0] + 0.2, 6.2, P1_P[1] + 0.2], tm=0.6, dur=0.45, arc=1.5, t0=0.6, t1=1.05),
                ball([P1_P[0] + 0.2, 6.2, P1_P[1] + 0.2], [BOSS_P[0] + 1, 9.0, BOSS_P[1] - 1], tm=1.05, dur=0.75, arc=2.0, t0=1.05)])
cue(t + 0.1, 'entity/player/attack/weak2', -8)
cue(t + 0.6, 'entity/player/attack/weak1', -8)
cue(t + 1.05, 'entity/player/attack/weak3', -8)
for g in ('wall',):
    accept(f'{g} P1@1', 'мяч отскакивает от рук разбойника')
    accept(f'{g} P1@2', 'мяч отскакивает от рук разбойника')

# 2. the three walk up to the court, their faces to us
t = shot(1.6, {'JJ': actor(JJ_P[0], JJ_P[1] + 14, 0, 'stand_smile', 'joy', act=[{'t': 0.0, 'walk': [[JJ_P[0], JJ_P[1] + 4]], 'dur': 1.5}]),
               'SIS': actor(SIS_P[0], SIS_P[1] + 14, 0, 'stand_smile', 'joy', act=[{'t': 0.05, 'walk': [[SIS_P[0], SIS_P[1] + 4]], 'dur': 1.5}]),
               'MIK': actor(NX, JJ_P[1] + 17, 0, 'stand_smile', 'joy', act=[{'t': 0.0, 'walk': [[NX, JJ_P[1] + 7]], 'dur': 1.5}])},
         cam('JJ', [NX - 1, 4.4, JJ_P[1] - 3], [NX, 3.6, JJ_P[1] + 10], 50))
for k in (0.2, 0.6, 1.0, 1.4):
    cue(t + k, f'block/sand/sand{3 + int(k * 5)}', -12)

# 3. the boss catches the ball and turns round, smug
# (the manager, #116: the ball stood still in the air): it comes in an arc from his mate into his hands, he catches it
# and holds it in his hand as he turns round
t = shot(1.8, {'BOSS': actor(*BOSS_P, 0, 'hands_up_small', 'smug', act=[{'t': 0.35, 'turn': 180, 'dur': 0.4}, {'t': 0.8, 'pose': 'stand_neutral'}],
                             props=[{'kind': 'vball', 'hand': 'Right', 'scale': VB, 't0': 0.35}])},
         cam('BOSS', [BOSS_P[0] - 2, 4.6, BOSS_P[1] + 7], [BOSS_P[0], 4.4, BOSS_P[1]], 40),
         props=[ball([P1_P[0], 6.0, P1_P[1] - 1], [BOSS_P[0] + 0.3, 5.6, BOSS_P[1] - 0.6], tm=0.0, dur=0.35, arc=2.0, t1=0.35)])
cue(t + 0.35, 'entity/player/attack/weak1', -8)
say(t + 0.4, 'BOSS', 'Well, well... beach babies.', 1.3)
accept(f'wall BOSS@{k_now()}', 'главарь держит мяч в руке')

# 4. JJ: who are you calling babies?
MIK_UP = (NX, JJ_P[1] + 7)            # where Mikey walked up to in the shot before (the engine's vanish, 27.11: he had gone)
t = shot(1.6, {'JJ': actor(*JJ_P, 0, 'stand_neutral', 'anger', act=busy('angry_fists', 'stand_neutral', 0.0, 1.6, 0.5)),
               'MIK': actor(*MIK_UP, yaw_to(MIK_UP, JJ_P), 'stand_neutral', 'anger', act=busy('stand_neutral', 'angry_fists', 0.2, 1.6, 0.55))},
         cam('JJ', [JJ_P[0] + 2, 4.6, JJ_P[1] - 6.5], [JJ_P[0], 4.4, JJ_P[1]], 40), fx=[fx('angry', 'JJ', 0.3)],
         gaze={'on': 'JJ', 'who': ['MIK']})
say(t + 0.1, 'JJ', 'Who are you calling babies?!', 1.3)

# 5. the boss points: play us; the losers leave the beach
t = shot(2.0, {'BOSS': actor(*BOSS_P, 180, 'angry_shout_point', 'smug', act=busy('angry_shout_point', 'evil_rub_hands', 0.0, 2.0, 0.7))},
         cam('BOSS', [BOSS_P[0] + 2.5, 4.6, BOSS_P[1] + 7], [BOSS_P[0], 4.4, BOSS_P[1]], 40, punch=0.15, punch_t=0.1))
say(t + 0.1, 'BOSS', 'Play us! Losers leave the beach!', 1.6)
cue(t + 0.3, 'note/bass', -6)

# 6. the sister, hands on hips, the sea and the net behind her: you're on
t = shot(1.4, {'SIS': actor(*SIS_P, 0, 'hands_hips', 'smug', act=busy('hands_hips', 'proud_chest_out', 0.0, 1.4, 0.5))},
         cam('SIS', [SIS_P[0] - 2.5, 4.8, SIS_P[1] - 6.5], [SIS_P[0], 4.3, SIS_P[1]], 40))
say(t + 0.1, 'SIS', "You're on!", 0.8)

# 7. Mikey climbs onto the umpire's chair and sits down with a salute: the referee
t = shot(1.8, {'MIK': actor(CH[0] - 3, CH[1] + 1, 90, 'stand_smile', 'joy', act=[{'t': 0.0, 'move': [3.0, -1.0], 'dur': 0.45, 'lift': 1.6},
                                                                                   {'t': 0.5, 'pose': 'sit_chair'}, {'t': 0.8, 'pose': 'sit_wave'}], dy=SEAT)},
         cam('MIK', [CH[0] - 8, 7.2, CH[1] + 5], [CH[0], 7.6, CH[1]], 46))   # (the sheet: his head went out of the top as he jumped up)
say(t + 0.5, 'MIK', "I'll be the referee!", 1.2)
cue(t + 0.4, 'step/wood1', -6)
seat_ok(k_now(), 'Майки забирается на вышку судьи')

# 8. wide from the side: both teams in place, the referee up on his chair; his whistle (a flute note)
t = shot(1.8, {**pillagers('anger'), **team(), **referee('sit_point', act=shake(0.4, 1.0, 1.5))}, side_cam('BOSS', 0.1))
cue(t + 0.4, 'note/flute', -2)
cue(t + 0.55, 'note/flute', -2)
seat_ok(k_now())

# 9. close on the sister's serve: the wind-up, the smack
t = shot(1.0, {'SIS': actor(*SIS_P, 0, 'wind_up_r', 'smug', act=[{'t': 0.45, 'pose': 'point_side_happy', 'lift': 0.3}])},
         cam('SIS', [SIS_P[0] + 3.5, 4.0, SIS_P[1] - 4.5], [SIS_P[0], 4.6, SIS_P[1]], 40, punch=0.15, punch_t=0.45),
         props=[ball([SIS_P[0] + 0.6, 5.2, SIS_P[1] - 0.6], [SIS_P[0] - 1, 9.5, SIS_P[1] - 6], tm=0.45, dur=0.5, arc=1, t0=0.0)],
         fx=[fx('crit', 'SIS', 0.45)])
cue(t + 0.45, 'entity/player/attack/strong3', -6)

# 10. high and wide: the ball sails over the net, the pillagers scramble under it
t = shot(1.2, {**pillagers('surprise', act_1=[{'t': 0.0, 'walk': [[P1_P[0] + 1.5, P1_P[1] + 1]], 'dur': 1.0, 'run': True}]), **team()},
         cam('P1', [NX - 14, 11.0, NZ - 26], [NX - 3, 3.0, NZ - 6], 52),
         props=[ball([SIS_P[0] - 1, 9.5, SIS_P[1] - 6], [P1_P[0] + 1.5, 5.5, P1_P[1] + 1], tm=0.0, dur=1.2, arc=5)])
cue(t + 0.1, 'entity/player/attack/sweep1', -12)

# 11. a pillager bumps it up to the boss: the first touch of three (the manager, 26.11, #294: it came into his hands twice,
# here and close in the next shot; the close bump is out, the boss sets, the third spikes)
t = shot(1.4, {**pillagers(act_1=[{'t': 0.0, 'pose': 'hands_up_small'}, {'t': 0.2, 'pose': 'push_hands', 'lift': 0.3}]), **team()},
         cam('P1', [P1_P[0] + 5, 4.0, P1_P[1] - 6], [P1_P[0], 4.4, P1_P[1]], 44),
         props=[ball([P1_P[0] + 0.3, 5.0, P1_P[1]], [BOSS_P[0], 10.0, BOSS_P[1]], tm=0.2, dur=1.1, arc=3)])
cue(t + 0.2, 'entity/player/attack/weak3', -6)

# 12. JJ leaps and spikes it: a low angle, a shake
t = shot(1.2, {'JJ': actor(*JJ_P, 0, 'stand_neutral', 'shout', act=[{'t': 0.0, 'pose': 'wind_up_r', 'lift': 1.4}, {'t': 0.35, 'pose': 'punch_r'}])},
         cam('JJ', [JJ_P[0] + 6, 2.4, JJ_P[1] + 0.5], [JJ_P[0], 6.0, JJ_P[1] - 1], 46, shake=0.4, shake_t=0.38),
         props=[ball([JJ_P[0] + 0.5, 8.5, JJ_P[1] - 1.5], [P2_P[0], 4.6, P2_P[1] + 0.3], tm=0.35, dur=0.4, arc=0)],
         fx=[fx('crit', 'JJ', 0.36)])
say(t + 0.3, 'JJ', 'HYAAA!', 0.6)
cue(t + 0.36, 'entity/player/attack/crit1', -2)

# 13. (the owner, 26.11, #242: it must fly into him, funny, and then into the ground): BONK, the ball smacks the
# pillager on the head, bounces up off it and drops into the sand with a burst; he reels, stars round his head, and sits
HEAD = [P2_P[0], 4.6, P2_P[1] + 0.3]
HIT = [P2_P[0] + 1.5, 0.4, P2_P[1] - 2.5]
UP = [P2_P[0] + 0.8, 6.8, P2_P[1] - 1.0]
t = shot(1.4, {'P2': actor(*P2_P, 190, 'stand_neutral', 'surprise', act=[{'t': 0.15, 'pose': 'jolt_startle', 'face': 'dizzy'}, {'t': 0.6, 'pose': 'sit_scared', 'face': 'dizzy'}])},
         cam('P2', [P2_P[0] + 4, 2.6, P2_P[1] + 9], [P2_P[0] - 1, 1.8, P2_P[1] + 2], 44, shake=0.6, shake_t=0.15),
         props=[ball([HEAD[0] - 6, 7.0, HEAD[2] + 8], HEAD, tm=0.0, dur=0.15, arc=0, t1=0.15),
                ball(HEAD, UP, tm=0.15, dur=0.35, arc=0, t0=0.15, t1=0.5),
                ball(UP, HIT, tm=0.5, dur=0.4, arc=0, t0=0.5)],
         fx=[fx('crit', 'P2', 0.15, count=10), fx('dizzy', 'P2', 0.3, dur=1.0), fx('emote', 'P2', 0.2, icon='exclaim', dur=0.6),
             {'type': 'crumbs', 't': 0.9, 'at': HIT, 'tex': 'sand', 'count': 22, 'speed': 4, 'up': 7},
             {'type': 'dust', 't': 0.9, 'at': HIT, 'tex': 'sand', 'count': 8}])
cue(t + 0.15, 'entity/player/attack/knockback1', -2)
cue(t + 0.2, 'mob/pillager/hurt2', -6)
cue(t + 0.9, 'block/sand/sand15', 0)
accept(f'wall P2@{k_now()}', 'мяч отскакивает от головы разбойника')
for g in ('slide', 'ground'):
    accept(f'{g} P2@{k_now()}', 'разбойник отпрыгивает от мяча и садится в песок')

# 14. Mikey up on his chair points: point to JJ
t = shot(1.4, referee('sit_point', 'laugh', act=busy('sit_point', 'sit_wave', 0.0, 1.4, 0.45)),
         cam('MIK', [CH[0] - 4.2, 7.6, CH[1] + 2.0], [CH[0], 8.2, CH[1]], 40), fx=[fx('emote', 'MIK', 0.1, icon='exclaim', dur=1.0), fx('sparkles', 'MIK', 0.3)])
say(t + 0.1, 'MIK', 'Point, JJ!', 0.8)
seat_ok(k_now())

# 15. the boss: a vein of anger
t = shot(1.2, {'BOSS': actor(*BOSS_P, 180, 'angry_fists', 'anger', act=shake(0.1, 1.0, 2.5))},
         cam('BOSS', [BOSS_P[0] - 1.5, 4.6, BOSS_P[1] + 6], [BOSS_P[0], 4.4, BOSS_P[1]], 38, punch=0.2, punch_t=0.1), fx=[fx('angry', 'BOSS', 0.1)])
say(t + 0.2, 'BOSS', 'Grrr...', 0.8)

# 16. his spike: hard, wild, straight off the court towards the chair
t = shot(1.2, {**pillagers(act_b=[{'t': 0.0, 'pose': 'wind_up_r', 'lift': 1.2}, {'t': 0.35, 'pose': 'punch_r'}]), **team('surprise')},
         cam('BOSS', [BOSS_P[0] + 4, 9.0, BOSS_P[1] + 12], [BOSS_P[0] + 2, 5.5, BOSS_P[1] + 2], 50),   # (the sheet: a mate's head at the lens) from before him, high over the net: his face, the spike, the ball off to the chair
         props=[ball([BOSS_P[0], 8.0, BOSS_P[1] + 1], [BOSS_P[0] + 16, 9.0, BOSS_P[1] + 10], tm=0.35, dur=0.85, arc=1)],
         fx=[fx('crit', 'BOSS', 0.36)])
cue(t + 0.35, 'entity/player/attack/strong4', -2)

# 17. the referee's chair (the owner: Mikey should sit up on the tower and get hit): the ball smacks his head, he
# flips back off the chair
# (26.11 15:40: flung 5 blocks off the chair he hung in the air at the seat's height to the end of the shot, 1.2 s, while
# he said «Ow! My head!»: the engine has no way down inside a shot. He reels on the chair through his line and tips over
# backwards off its open back at the end; the cut to him on the sand is the fall)
t = shot(1.4, referee('sit_point', 'joy', act=[{'t': 0.25, 'pose': 'sit_scared', 'face': 'dizzy', 'dur': 0.15},
                                               {'t': 1.25, 'tip': 70, 'move': [1.0, 0.0], 'dur': 0.5}]),
         cam('MIK', [CH[0] - 9, 5.5, CH[1] + 6], [CH[0] + 1, 6.0, CH[1]], 44, shake=0.5, shake_t=0.25),
         props=[ball([CH[0] - 14, 9.0, CH[1] - 4], [CH[0] - 0.4, SEAT + 2.6, CH[1]], tm=0.0, dur=0.25, arc=0, t1=0.25),
                ball([CH[0] - 0.4, SEAT + 2.6, CH[1]], [CH[0] - 7, 11, CH[1] + 3], tm=0.25, dur=0.7, arc=3, t0=0.25)],
         fx=[fx('crit', 'MIK', 0.25, count=12), fx('dizzy', 'MIK', 0.35, dur=1.0)])
cue(t + 0.25, 'random/anvil_land', -10)
cue(t + 1.75, 'damage/fallsmall', -4)   # (the thud as he goes over the back of the chair: the fall is at the end now)
seat_ok(k_now(), 'мяч сбивает Майки с вышки судьи')

# 18. behind the chair: Mikey lands flat on the sand in a puff, then sits up dizzy
LAND = (CH[0] + 5.0, CH[1])
# (the manager, #118: he hung in the air as he began to fall): the shot opens as he hits the sand, a puff and a shake
t = shot(1.4, {'MIK': actor(*LAND, 90, 'lying_back', 'dizzy', act=[{'t': 0.7, 'pose': 'sit_dizzy'}] + shake(0.8, 0.6, 1.5))},
         cam('MIK', [LAND[0] + 4, 3.0, LAND[1] + 5], [LAND[0], 1.2, LAND[1]], 42, shake=0.4, shake_t=0.0),
         fx=[fx('dust', 'MIK', 0.0, tex='sand'), fx('crumbs', 'MIK', 0.05, tex='sand'), fx('dizzy', 'MIK', 0.3, dur=1.0)])
cue(t + 0.0, 'block/sand/sand17', 0)
cue(t + 0.0, 'damage/fallsmall', -4)
accept(f'wall MIK@{k_now()}', 'Майки падает спиной на песок')

# 19. JJ and the sister on their side of the net wince, both turned to the chair (the sister on the near side of him)
t = shot(1.2, {'SIS': actor(NX + 4, JJ_P[1], -90, 'shocked_freeze', 'fear', act=shake(0.3, 0.8, 2.0)),
               'JJ': actor(NX + 8, JJ_P[1] - 1, -90, 'shocked_freeze', 'fear', act=shake(0.35, 0.8, 2.0))},
         cam('JJ', [NX + 9, 4.4, JJ_P[1] - 4.5], [NX + 6, 4.0, JJ_P[1]], 46), fx=[fx('sweat', 'JJ', 0.1), fx('sweat', 'SIS', 0.15)])

# 20. Mikey sits by his chair, stars round his head: point... for nobody
t = shot(1.6, {'MIK': actor(*LAND, 90, 'sit_dizzy', 'dizzy', act=shake(0.0, 1.6, 1.2))},
         cam('MIK', [LAND[0] - 3, 2.8, LAND[1] + 3.5], [LAND[0], 2.0, LAND[1]], 40), fx=[fx('dizzy', 'MIK', 0.0, dur=1.5)])
say(t + 0.2, 'MIK', 'Point... for... nobody...', 1.3)

# 21. the next rally (the owner: it was not clear what happened): low at the net, a pillager slithers under it on his
# belly, grinning
# (the owner, 26.11, #245, #246: he must crawl, a real crawl, and then catch JJ's foot): on his belly under the net,
# arm over arm (the strokes of a swim on the sand), grinning
t = shot(1.2, {'P2': actor(NX + 1, NZ - 2, 180, 'swim_a', 'smug', act=[{'t': 0.0, 'move': [0.0, 4.0], 'dur': 1.1}] + [{'t': round(0.15 + k * 0.25, 2), 'pose': 'swim_b' if k % 2 == 0 else 'swim_a'} for k in range(4)])},
         cam('P2', [NX + 6, 3.2, NZ + 12], [NX + 1, 2.2, NZ + 1], 48), back=True, fx=[fx('emote', 'P2', 0.6, icon='like', dur=0.6)])   # he comes out from under the net at us
for k in (0.1, 0.5, 0.9):
    cue(t + k, f'block/sand/sand{6 + int(k * 5)}', -10)
for g in ('slide', 'wall', 'ground'):
    accept(f'{g} P2@{k_now()}', 'разбойник ползёт на животе под сеткой')
accept(f'hand P2@{k_now()}', 'разбойник пролезает под сеткой: она идёт по его лицу')

# 22. JJ runs for the ball; the pillager's leg shoots out; JJ trips and slams face down into the sand
TRIP = (NX + 1, NZ + 3)
# (the owner, 26.11, #246, #247: he must catch JJ's foot; JJ fell strangely, onto him): the pillager lies beside JJ's way,
# his hand shoots out to JJ's foot; JJ falls forward, flat on the sand, clear of him
FOOT = (TRIP[0] + 0.6, TRIP[1] + 0.4)
_d = (-0.687, -0.727)                       # JJ's way (from TRIP + (4, 4) to FOOT)
HEELS = (round(FOOT[0] - 1.8 * _d[0], 2), round(FOOT[1] - 1.8 * _d[1], 2))   # where JJ's feet lie once he is down (his body lies back from his step)
P2_T = (round(HEELS[0] + 3.8 * 0.727, 2), round(HEELS[1] - 3.8 * 0.687, 2))   # (the sheet: JJ ran over his head and fell on him) beside JJ's way, his reach at JJ's heels
t = shot(1.8, {'P2': actor(*P2_T, yaw_to(P2_T, HEELS), 'swim_a', 'smug', act=[{'t': 0.35, 'pose': 'swim_b'}, {'t': 0.9, 'pose': 'lying_face_down', 'face': 'laugh'}]),
               'JJ': actor(TRIP[0] + 4, TRIP[1] + 4, 315, 'run_happy', 'joy', act=[{'t': 0.0, 'walk': [list(FOOT)], 'dur': 0.5, 'run': True},
                                                                                    {'t': 0.5, 'pose': 'fall_forward', 'face': 'surprise', 'lift': 0.8, 'move': [round(3.0 * _d[0], 2), round(3.0 * _d[1], 2)], 'dur': 0.45},
                                                                                    {'t': 0.95, 'pose': 'lying_face_down', 'face': 'dizzy'}])},
         cam('JJ', [round(FOOT[0] + 1.2 * _d[0] - 6.5 * 0.727, 2), 8.5, round(FOOT[1] + 1.2 * _d[1] + 6.5 * 0.687, 2)], [round(FOOT[0] + 1.2 * _d[0] + 1.0 * 0.727, 2), 0.8, round(FOOT[1] + 1.2 * _d[1] - 1.0 * 0.687, 2)], 50, shake=0.4, shake_t=0.95),   # (the sheet: from the side the two lay in one heap) high from JJ's side: he falls flat, the pillager beside him holding his foot
         gaze={'at': [FOOT[0], 1.0, FOOT[1]], 'who': ['P2']},
         fx=[fx('dust', 'JJ', 0.95, tex='sand'), fx('crumbs', 'JJ', 0.95, tex='sand'), fx('dizzy', 'JJ', 1.1, dur=0.6)])
cue(t + 0.45, 'entity/player/attack/knockback1', -6)
cue(t + 0.95, 'damage/fallsmall', -4)
for w in ('slide', 'wall', 'ground'):
    accept(f'{w} JJ@{k_now()}', 'JJ спотыкается о ногу разбойника и падает лицом в песок')
    accept(f'{w} P2@{k_now()}', 'разбойник лежит на песке и хватает JJ за ногу')
accept(f'blocked JJ@{k_now()}', 'JJ падает за разбойником, который держит его за ногу')

S['shots'][-1]['yaw_ok'] = True       # staged in the engine's way of yaw (25.11)
# 23. the pillagers laugh: our point
t = shot(1.4, {**pillagers('laugh', act_b=busy('point_laugh', 'laugh_bend', 0.0, 1.4, 0.4), act_1=busy('laugh_bend', 'point_laugh', 0.0, 1.4, 0.4),
                           act_2=busy('laugh_bend', 'stand_neutral', 0.0, 1.4, 0.4))},
         cam('BOSS', [NX + 3, 4.6, NZ - 1], [NX, 4.0, BOSS_P[1]], 46))
say(t + 0.1, 'BOSS', 'Hahaha! Our point!', 1.0)

# 24. the sister's eyes flash; a vein; she picks the ball up
t = shot(1.4, {'SIS': actor(*SIS_P, 0, 'angry_fists', 'anger', act=shake(0.0, 1.4, 2.5))},
         cam('SIS', [SIS_P[0] - 1, 4.6, SIS_P[1] - 5.5], [SIS_P[0], 4.4, SIS_P[1]], 38, punch=0.25, punch_t=0.1),
         fx=[fx('angry', 'SIS', 0.1), fx('flash', 'SIS', 0.1, color=[255, 120, 120])])
say(t + 0.3, 'SIS', 'Oh, now I\'m mad.', 1.0)
cue(t + 0.1, 'note/bassattack', -4)

# 25. her serve: a wind-up, red sparks round the ball
t = shot(1.4, {'SIS': actor(*SIS_P, 0, 'wind_up_r', 'anger', act=[{'t': 0.6, 'pose': 'point_side_happy', 'lift': 0.6}])},
         cam('SIS', [SIS_P[0] + 4, 3.0, SIS_P[1] + 3], [SIS_P[0], 5.0, SIS_P[1] - 2], 44, shake=0.4, shake_t=0.62),
         props=[ball([SIS_P[0] + 0.6, 6.0, SIS_P[1] - 0.8], [SIS_P[0] - 3, 6.5, SIS_P[1] - 12], tm=0.6, dur=0.3, arc=0)],
         fx=[fx('spark', 'SIS', 0.2, color=[255, 60, 60]), fx('flash', 'SIS', 0.6, color=[255, 220, 200])])
cue(t + 0.6, 'random/explode1', -10)
cue(t + 0.62, 'entity/player/attack/strong5', 0)

# 26. the rocket ball hits the boss square: he is flung back and lands flat on his back in the sand (the owner: he was
# left hanging in the air)
t = shot(1.4, {'BOSS': actor(*BOSS_P, 180, 'stand_neutral', 'surprise', act=[{'t': 0.2, 'pose': 'flung_back', 'move': [0.0, -5.0], 'dur': 0.4, 'face': 'dizzy', 'lift': 0.9},
                                                                            {'t': 0.62, 'pose': 'lying_back'}]),
               'P1': actor(*P1_P, 170, 'stand_neutral', 'surprise', act=[{'t': 0.4, 'pose': 'shocked_freeze'}])},
         cam('BOSS', [BOSS_P[0] + 9, 4.2, BOSS_P[1] + 4], [BOSS_P[0], 3.0, BOSS_P[1] - 2], 46, shake=0.6, shake_t=0.2),
         props=[ball([BOSS_P[0], 6, BOSS_P[1] + 14], [BOSS_P[0], 4.2, BOSS_P[1]], tm=0.0, dur=0.2, arc=0, t1=0.2),
                ball([BOSS_P[0], 4.2, BOSS_P[1]], [BOSS_P[0] + 4, 0.4, BOSS_P[1] + 5], tm=0.2, dur=0.6, arc=3, t0=0.2)],
         fx=[fx('crit', 'BOSS', 0.2), fx('dust', 'BOSS', 0.62, tex='sand'), fx('poof', 'BOSS', 0.62)])
cue(t + 0.2, 'random/explode2', -6)
cue(t + 0.62, 'block/sand/sand18', -2)
for w in ('slide', 'ground', 'wall'):
    accept(f'{w} BOSS@{k_now()}', 'мяч сбивает главаря в песок')

# 27. the boss flat in the sand, dizzy; the two others stare
t = shot(1.6, {'BOSS': actor(BOSS_P[0], BOSS_P[1] - 5, 180, 'lying_back', 'dizzy', act=shake(0.0, 1.6, 1.0)),
               'P1': actor(*P1_P, 150, 'shocked_freeze', 'surprise', act=busy('shocked_freeze', 'scared_hands_up', 0.0, 1.6, 0.4)),
               'P2': actor(*P2_P, 210, 'shocked_freeze', 'surprise', act=busy('scared_hands_up', 'shocked_freeze', 0.1, 1.6, 0.4))},
         cam('BOSS', [BOSS_P[0] + 2, 5.0, BOSS_P[1] + 3], [BOSS_P[0], 1.0, BOSS_P[1] - 5], 48), fx=[fx('dizzy', 'BOSS', 0.0, dur=1.5)],
         gaze={'on': 'BOSS', 'who': ['P1', 'P2']})
cue(t + 0.2, 'mob/pillager/hurt1', -6)

# 28. Mikey, back up on his chair: game, JJ's team wins
t = shot(1.6, referee('sit_wave', 'laugh', act=busy('sit_wave', 'sit_point', 0.0, 1.6, 0.4)),
         cam('MIK', [CH[0] - 4.2, 7.6, CH[1] + 2.0], [CH[0], 8.2, CH[1]], 40), fx=[fx('sparkles', 'MIK', 0.2), fx('hearts', 'MIK', 0.6)])
say(t + 0.1, 'MIK', "Game! JJ's team wins!", 1.3)
cue(t + 0.1, 'note/flute', -2)
seat_ok(k_now())

# 29. JJ and the sister give each other five, laughing
t = shot(1.5, {'JJ': actor(NX - 1.4, JJ_P[1], -90, 'stand_smile', 'laugh', act=[{'t': 0.2, 'pose': 'hold_out_r'}, {'t': 0.7, 'pose': 'laugh_bend'}, {'t': 1.1, 'pose': 'stand_smile'}]),
               'SIS': actor(NX + 1.4, JJ_P[1], 90, 'stand_smile', 'laugh', act=[{'t': 0.2, 'pose': 'hold_out_r'}, {'t': 0.7, 'pose': 'laugh_bend'}, {'t': 1.1, 'pose': 'stand_smile'}])},
         cam('JJ', [NX, 4.4, JJ_P[1] + 6.5], [NX, 4.0, JJ_P[1]], 42))
cue(t + 0.45, 'entity/player/attack/knockback2', -6)
say(t + 0.7, 'SIS', 'Easy!', 0.6)

S['shots'][-1]['yaw_ok'] = True       # staged in the engine's way of yaw (25.11)
# 30. the boss staggers up and points: this isn't over
t = shot(2.2, {'BOSS': actor(BOSS_P[0], BOSS_P[1] - 3, 180, 'angry_shout_point', 'anger', act=busy('angry_shout_point', 'angry_fists', 0.0, 2.2, 0.7))},
         cam('BOSS', [BOSS_P[0] - 2, 4.6, BOSS_P[1] + 4], [BOSS_P[0], 4.4, BOSS_P[1] - 3], 40), fx=[fx('angry', 'BOSS', 0.1)])
say(t + 0.1, 'BOSS', "This isn't over! See you at the contest!", 2.0)
cue(t + 0.1, 'mob/pillager/idle3', -6)

# 31. the pillagers stomp off along the beach; Mikey's stomach rumbles: I'm hungry
t = shot(2.4, {'BOSS': actor(BOSS_P[0], BOSS_P[1] - 3, 90, 'angry_fists', 'anger', act=[{'t': 0.0, 'walk': [[BOSS_P[0] + 24, BOSS_P[1] - 6]], 'dur': 2.3}]),
               'P1': actor(*P1_P, 90, 'stand_neutral', 'sad', act=[{'t': 0.1, 'walk': [[P1_P[0] + 24, P1_P[1] - 4]], 'dur': 2.3}]),
               'MIK': actor(NX + 4, JJ_P[1] + 2, 0, 'stand_smile', 'joy', act=[{'t': 1.0, 'pose': 'hand_on_chest', 'face': 'sad'}] + shake(1.2, 1.0, 2.0)),
               'JJ': actor(NX - 1.4, JJ_P[1], 30, 'stand_smile', 'joy', act=[{'t': 1.9, 'pose': 'shrug'}])},   # one shrug as they go (in place of two poses in turn)
         cam('MIK', [NX + 6, 4.6, JJ_P[1] + 10], [NX + 2, 3.6, JJ_P[1] - 6], 50))
say(t + 1.1, 'MIK', "I'm hungry...", 1.0)
cue(t + 1.0, 'random/burp', -14)
for k in range(1, k_now() + 1):
    accept(f'wall vball@{k}', 'мяч пролетает над сеткой и сквозь её прутья')

accept('hand BOSS@4', 'главарь ловит мяч у лица')
exec(action('part2v'))
for sh in S['shots']:
    sh.setdefault('props', []).append(prop('vnet', [NX, 0, NZ], scale=0.125))


# The ball in the hands (the owner, 26.11, #240, #241, #243, #248: «мяч не в руках, а в нём», «мяч левитирует, надо
# сначала дать в руки»): a ball that waits in the air for its hit is held in both hands before the chest of who hits it
# (the nearest body within 3 studs) until the moment of the hit; a ball that comes from far off is already flying
# from the first frame. A ball held in one fist (in the body) is held in both hands too.
def balls_in_hands():
    import math
    for sh in S['shots']:
        for who, a in sh['actors'].items():
            keep = []
            for q in a.get('props', []):
                if q.get('kind') == 'vball':
                    a.setdefault('wear', []).append({'kind': 'vball', 'part': 'Torso', 'at': [0, 0.1, -1.05], 'scale': VB, 'turn': [0, 0, 0],
                                                     't0': q.get('t0', 0.0), 't1': q.get('t1', 99.0)})
                    a.setdefault('act', []).append({'t': q.get('t0', 0.0), 'pose': 'hold_item_forward'})
                else:
                    keep.append(q)
            a['props'] = keep
        for p in sh.get('props', []):
            if p.get('kind') != 'vball' or not p.get('to') or (p.get('tm') or 0) < 0.15 or p.get('t0'):
                continue
            tm = p['tm']
            near = sorted(((math.hypot(a['place'][0] - p['at'][0], a['place'][1] - p['at'][2]), w) for w, a in sh['actors'].items()), key=lambda x: x[0])
            if near and near[0][0] < 3.0:
                a = sh['actors'][near[0][1]]
                a.setdefault('wear', []).append({'kind': 'vball', 'part': 'Torso', 'at': [0, 0.1, -1.05], 'scale': VB, 'turn': [0, 0, 0], 't0': 0.0, 't1': tm})
                acts = a.setdefault('act', [])
                if not any(x.get('pose') and x.get('t', 0) < tm - 0.05 for x in acts):
                    acts.insert(0, {'t': 0.0, 'pose': 'hold_item_forward'})
                p['t0'] = tm
            else:
                p['dur'] = round(p.get('dur', 0.9) + tm, 2)
                p['tm'] = 0.0


balls_in_hands()

done()