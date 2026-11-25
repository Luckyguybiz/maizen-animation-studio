# The scenarist's action for part 7 (series/ep2-beach/script/action-parts.md, 25.11): the unmasking, without words.
# Exec'd by part678.py before the part's done(), in its names (the part staged anew on 25.11).

# 1, after shot 2: Mikey's eyes, close: over the water the fin rises right before him; his fingers tighten on the spade
with after(2):
    t = shot(1.5, {'MIK': actor(*EDGE, yaw_to(EDGE, FIN_AT), 'stand_worried', 'fear', act=[{'t': 0.7, 'pose': 'wind_up_r', 'face': 'anger'}], props=[SPADE7])},
             cam('MIK', [FIN_AT[0] + 1.0, 3.6, FIN_AT[1] - 1.5], [EDGE[0], 4.2, EDGE[1]], 36),
             props=[prop('fin_helmet', [FIN_AT[0], SEA_Y - 1.4, FIN_AT[1]], to=[FIN_AT[0], SEA_Y - 0.4, FIN_AT[1]], tm=0.1, dur=0.6, scale=0.14, yaw=90)],
             fx=[fx('sweat', 'MIK', 0.2)])
    cue(t + 0.2, 'note/bass', -4)

# 2-3, after shot 9: low, the spade hooks the fin: it is on a helmet, the helmet slides back, the boss's eyes under it; the
# cardboard fin keels over on the sand, dripping
with after(9):
    t = shot(1.5, {'BOSS': actor(BOSS_OUT[0], BOSS_OUT[1] - 2.0, yaw_to((BOSS_OUT[0], BOSS_OUT[1] - 2.0), EDGE), 'sad_slump', 'surprise', act=[{'t': 0.5, 'pose': 'flinch'}], dy=-1.0,
                                wear=[dict(FIN_HEAD, t1=0.5)]),
                   'MIK': actor(*EDGE, yaw_to(EDGE, BOSS_OUT), 'wind_up_r', 'anger', act=[{'t': 0.4, 'pose': 'punch_r'}], props=[SPADE7])},
             cam('BOSS', [BOSS_OUT[0] + 4.5, 1.4, BOSS_OUT[1] + 1.0], [BOSS_OUT[0], 3.6, BOSS_OUT[1] - 2.0], 46),
             props=[prop('fin_helmet', [BOSS_OUT[0], 4.0, BOSS_OUT[1] - 2.0], to=[BOSS_OUT[0] + 2.0, 0.4, BOSS_OUT[1] + 0.5], tm=0.5, dur=0.6, spin=300, arc=1.5, scale=0.1, t0=0.5)],
             fx=[fx('crit', 'BOSS', 0.5, count=8)])
    cue(t + 0.5, 'damage/hit1', -4)
    t = shot(1.5, {'BOSS': actor(BOSS_OUT[0], BOSS_OUT[1] - 2.0, yaw_to((BOSS_OUT[0], BOSS_OUT[1] - 2.0), EDGE), 'sad_slump', 'sad', dy=-1.0)},
             cam('BOSS', [BOSS_OUT[0] + 4.0, 1.0, BOSS_OUT[1] + 2.5], [BOSS_OUT[0] + 2.0, 0.4, BOSS_OUT[1] + 0.5], 38),
             props=[prop('fin_helmet', [BOSS_OUT[0] + 2.0, 0.4, BOSS_OUT[1] + 0.5], scale=0.1, yaw=30)],
             fx=[{'type': 'splash', 't': k, 'at': [BOSS_OUT[0] + 2.0, 1.6, BOSS_OUT[1] + 0.5], 'count': 3} for k in (0.2, 0.6, 1.0)])

# 4, after shot 11: the host's megaphone points the way out like a hand; a whistle
with after(11):
    t = shot(1.3, {'HOST': actor(*HOST7, yaw_to(HOST7, (PL[0], PL[1])), 'point_right', 'anger', props=[{'kind': 'megaphone', 'hand': 'Right', 'scale': 0.3}])},
             cam('HOST', *lens(HOST7, (PL[0], PL[1]), 6.0, 4.6, 2.0), 42))
    cue(t + 0.2, 'note/flute', -4)

# 5, after shot 13: Mikey waves after them, the helmet with the fin now on his own head
with after(13):
    t = shot(1.2, {'MIK': actor(*EDGE, yaw_to(EDGE, (PL[0], PL[1] - 10)), 'wave_hi', 'laugh', wear=[FIN_HEAD])},
             cam('MIK', *lens(EDGE, (PL[0], PL[1] - 10), 6.0, 4.4, -2.0), 44), fx=[fx('sparkles', 'MIK', 0.2)])
for g in ('slide', 'wall', 'ground'):
    for k in (11, 12):
        accept_final(f'{g} BOSS@{k}', 'главарь в воде по пояс')
accept_final('wall fin_helmet@3', 'плавник поднимается из воды')
accept_final('hand BOSS@11', 'плавник слетает с головы главаря')
