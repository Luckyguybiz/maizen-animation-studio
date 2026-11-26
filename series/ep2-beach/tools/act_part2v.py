# The scenarist's action for part 2v (series/ep2-beach/script/action-parts.md, 25.11): the rally without words. Exec'd
# by part2v.py before done(), in its names.

# 1-2, after shot 10: the referee chops the air, the sister tosses the ball up out of the frame; her jump serve sends it off
with after(10):
    t = shot(1.5, {'SIS': actor(*SIS_P, 0, 'hold_high', 'smug', act=[{'t': 0.3, 'pose': 'hands_up_small'}])},
             cam('SIS', [SIS_P[0] + 3.0, 1.6, SIS_P[1] + 4.5], [SIS_P[0], 6.0, SIS_P[1]], 50),
             props=[ball([SIS_P[0] + 0.3, 5.4, SIS_P[1] - 0.3], [SIS_P[0] + 0.3, 14.0, SIS_P[1] - 0.6], tm=0.3, dur=1.1, arc=0)])
    cue(t + 0.3, 'random/pop', -6)
    t = shot(1.5, {'SIS': actor(*SIS_P, 0, 'hands_up_small', 'anger', act=[{'t': 0.0, 'lift': 1.2, 'dur': 0.6}, {'t': 0.35, 'pose': 'punch_r'}, {'t': 0.9, 'pose': 'stand_smile'}])},
             cam('SIS', [SIS_P[0] + 5.5, 4.4, SIS_P[1] + 2.0], [SIS_P[0] - 1, 5.0, SIS_P[1] - 2], 48),
             props=[ball([SIS_P[0] + 0.3, 9.0, SIS_P[1] - 0.6], [SIS_P[0] + 0.3, 7.2, SIS_P[1] - 0.6], tm=0.0, dur=0.35, arc=0, t1=0.35),
                    ball([SIS_P[0] + 0.3, 7.2, SIS_P[1] - 0.6], [P1_P[0], 6.5, P1_P[1]], tm=0.35, dur=0.5, arc=1.0, t0=0.35)],
             fx=[fx('crit', 'SIS', 0.35, count=8)])
    cue(t + 0.35, 'random/bow', -6)

# 3-6, after shot 12: (the bump is shot 11) a set and a spike over the net, JJ's dive saves it over the sand, and the ball
# flies over the net three times, the heads of the players turning after it
with after(12):
    # (the close bump is out: the bump is shot 11, the manager, #294)
    t = shot(1.5, {'BOSS': actor(*BOSS_P, 180, 'hands_up_small', 'smug'),
                   'P2': actor(*P2_P, 180, 'hands_up_small', 'anger', act=[{'t': 0.55, 'lift': 1.0, 'dur': 0.5}, {'t': 0.75, 'pose': 'punch_r'}])},
             cam('P2', [NX + 14, 6.0, NZ - 2], [NX + 2, 4.0, NZ - 9], 50),
             props=[ball([BOSS_P[0], 10, BOSS_P[1]], [BOSS_P[0], 6.0, BOSS_P[1] + 0.4], tm=0.0, dur=0.2, arc=0, t1=0.2),
                    ball([BOSS_P[0], 6.0, BOSS_P[1] + 0.4], [P2_P[0], 8.0, P2_P[1] + 0.4], tm=0.2, dur=0.55, arc=2.5, t0=0.2, t1=0.75),
                    ball([P2_P[0], 8.0, P2_P[1] + 0.4], [JJ_P[0], 1.0, JJ_P[1] - 1], tm=0.75, dur=0.6, arc=0.5, t0=0.75)])
    cue(t + 0.2, 'random/pop', -8)
    cue(t + 0.75, 'random/bow', -6)
    t = shot(1.3, {'JJ': actor(JJ_P[0] + 2, JJ_P[1], 90, 'run_happy', 'anger', act=[{'t': 0.0, 'pose': 'fall_forward', 'lift': 0.6, 'move': [-2.4, -0.6], 'dur': 0.45},
                                                                                  {'t': 0.5, 'pose': 'lying_face_down'}])},
             cam('JJ', [JJ_P[0] - 1.0, 1.4, JJ_P[1] + 5.0], [JJ_P[0] - 0.5, 1.0, JJ_P[1] - 0.6], 50),
             props=[ball([JJ_P[0] - 1, 3.0, JJ_P[1] - 3], [JJ_P[0] - 0.4, 0.6, JJ_P[1] - 0.6], tm=0.0, dur=0.45, arc=0, t1=0.45),
                    ball([JJ_P[0] - 0.4, 0.6, JJ_P[1] - 0.6], [JJ_P[0] + 2, 9.0, JJ_P[1] - 8], tm=0.45, dur=0.85, arc=1.0, t0=0.45)],
             fx=[fx('dust', 'JJ', 0.45, tex='sand'), fx('crumbs', 'JJ', 0.45, tex='sand')])
    cue(t + 0.45, 'block/sand/sand5', -4)
    over = [(NX - 3, NZ + 8), (NX + 3, NZ - 8), (NX - 2, NZ + 7), (NX + 2, NZ - 9)]
    props = [ball([over[i][0], 5.5, over[i][1]], [over[i + 1][0], 5.5, over[i + 1][1]], tm=i * 0.66, dur=0.66, arc=5,
                  **({'t0': round(i * 0.66, 2)} if i else {}), **({'t1': round((i + 1) * 0.66, 2)} if i < 2 else {})) for i in range(3)]
    t = shot(2.0, {**team(act_j=[{'t': 0.0, 'pose': 'hands_up_small'}], act_s=[{'t': 0.0, 'pose': 'hands_up_small'}]),
                   **pillagers(act_b=[{'t': 0.0, 'pose': 'hands_up_small'}], act_1=[{'t': 0.0, 'pose': 'hands_up_small'}], act_2=[{'t': 0.0, 'pose': 'hands_up_small'}])},
             cam('BOSS', [NX + 1, 26.0, NZ + 2], [NX, 0.0, NZ], 56), props=props,
             gaze={'at': [NX, 5.5, NZ], 'who': ['JJ', 'SIS', 'BOSS', 'P1', 'P2']})
    for k in (0.0, 0.66, 1.32):
        cue(t + k, 'random/pop', -7)

# 7, after shot 28: the boss backs under a high ball, his feet tangle, he falls flat; the ball lands on his belly and bounces,
# his mate peers down at him
with after(28):
    t = shot(2.0, {'BOSS': actor(BOSS_P[0], BOSS_P[1] - 1.0, 180, 'hands_up_small', 'surprise', act=[{'t': 0.0, 'move': [0.0, -2.2], 'dur': 0.8},
                                                                                                    {'t': 0.8, 'pose': 'fall_back', 'face': 'dizzy'},
                                                                                                    {'t': 1.15, 'pose': 'sleep_back'}]),
                   'P1': actor(BOSS_P[0] - 2.4, BOSS_P[1] - 4.2, yaw_to((BOSS_P[0] - 2.4, BOSS_P[1] - 4.2), (BOSS_P[0], BOSS_P[1] - 3.2)), 'look_down', 'surprise')},
             cam('BOSS', [BOSS_P[0] + 7.0, 3.6, BOSS_P[1] - 2.0], [BOSS_P[0], 2.0, BOSS_P[1] - 3.0], 50),
             props=[ball([BOSS_P[0], 14.0, BOSS_P[1] - 3.4], [BOSS_P[0], 1.2, BOSS_P[1] - 3.4], tm=0.4, dur=0.9, arc=0, t1=1.3),
                    ball([BOSS_P[0], 1.2, BOSS_P[1] - 3.4], [BOSS_P[0] + 2.0, 0.5, BOSS_P[1] - 6.0], tm=1.3, dur=0.6, arc=1.6, t0=1.3)],
             fx=[fx('dust', 'BOSS', 1.15, tex='sand'), fx('dizzy', 'BOSS', 1.3, dur=0.7)])
    cue(t + 1.15, 'damage/fallsmall', -4)
    cue(t + 1.3, 'random/pop', -6)
for g in ('slide', 'wall', 'ground'):
    accept_final(f'{g} JJ@16', 'JJ в броске падает на песок')
    accept_final(f'{g} BOSS@34', 'главарь пятится и падает на спину')
accept_final('wall P2@1', 'разбойник ловит мяч и держит его перед собой: руки в мяче, как в хвате игры')
# (the referee goes over the back of his chair at the end of the shot (ec834b59): for its last half second he is behind
# the seat, on purpose; the cut to him on the sand is the fall)
accept_final('sight MIK@23', 'судья опрокидывается за спинку вышки и последние полсекунды скрыт сиденьем; падение показывает склейка на песок')

# (the engine's vanish, the tool vanish-fix.mjs, 27.11: the lines it left to the animator, looked at shot by shot)
accept_final('vanish P1@24', 'разбойник далеко за сеткой, 15% высоты кадра')

# (vanish-fix, 2nd run 27.11: what the tool would not put back, by its own reason)
accept_final('vanish MIK@7', 'у края кадра: была бы видна полоска тела')
accept_final('vanish SIS@38', 'встала бы перед JJ и закрыла его')
accept_final('vanish JJ@12', 'наполовину за сестрой: торсы накладываются в кадре')
accept_final('vanish P2@16', 'наполовину за JJ: торсы накладываются в кадре')
accept_final('vanish BOSS@36', 'лежащего главаря видно только тёмным пятном между лицами JJ и сестры')
