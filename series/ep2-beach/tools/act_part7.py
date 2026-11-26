# The scenarist's action for part 7 (series/ep2-beach/script/action-parts.md, 25.11): the unmasking, without words.
# Exec'd by part678.py before the part's done(), in its names (the part staged anew on 25.11).

# 1, after shot 2: Mikey's eyes, close: over the water the fin rises right before him; his fingers tighten on the spade
with after(2):
    # (the owner, 26.11, #254: he threw nothing at the shark, the fin stood like a freeze-frame): the fin rises before him
    # and wags; he hurls his bucket at it: BONK, it bounces off the fin into the sea, the fin shakes
    t = shot(2.0, {'MIK': actor(*EDGE, yaw_to(EDGE, FIN_AT), 'stand_worried', 'fear', act=[{'t': 0.5, 'pose': 'wind_up_r', 'face': 'anger'}, {'t': 0.8, 'pose': 'throw_up_r'}, {'t': 1.5, 'pose': 'stand_worried', 'face': 'surprise'}],
                                props=[{'kind': 'bucket', 'hand': 'Right', 'scale': 0.35, 't1': 0.8}])},
             cam('MIK', [EDGE[0] - 6.5, 4.0, EDGE[1] - 2.5], [EDGE[0] + 0.8, 2.8, EDGE[1] - 4.0], 48),   # from his side: he, the bucket's arc, the fin
             props=[prop('fin_helmet', [FIN_AT[0], SEA_Y - 1.4, FIN_AT[1]], to=[FIN_AT[0], SEA_Y - 0.4, FIN_AT[1]], tm=0.1, dur=0.5, scale=0.14, yaw=90, t1=0.6)]
             + fin_bob('fin_helmet', FIN_AT, 1.4, t0=0.6, scale=0.14, yaw=90, wag=10.0)
             + [prop('bucket', [EDGE[0] + 1.3, 4.8, EDGE[1] - 1.3], to=[FIN_AT[0], 2.0, FIN_AT[1]], tm=0.8, dur=0.4, arc=1.5, spin=540, scale=0.035, t0=0.8, t1=1.2),
                prop('bucket', [FIN_AT[0], 2.0, FIN_AT[1]], to=[FIN_AT[0] + 2.5, SEA_Y, FIN_AT[1] - 2.0], tm=1.2, dur=0.5, arc=1.2, spin=-400, scale=0.035, t0=1.2, t1=1.7)],
             fx=[fx('sweat', 'MIK', 0.2), {'type': 'crit', 't': 1.2, 'at': [FIN_AT[0], 2.4, FIN_AT[1]], 'count': 10},
                 {'type': 'splash', 't': 1.7, 'at': [FIN_AT[0] + 2.5, SEA_Y + 0.2, FIN_AT[1] - 2.0], 'count': 14}])
    cue(t + 0.2, 'note/bass', -4)
    cue(t + 0.8, 'entity/player/attack/sweep1', -6)
    accept_final('wall fin_helmet@3', 'плавник покачивается в воде, его низ под водой')
    cue(t + 1.2, 'random/anvil_land', -14)
    cue(t + 1.7, 'liquid/splash', -8)

# 2-3, after shot 9: low, the spade hooks the fin: it is on a helmet, the helmet slides back, the boss's eyes under it; the
# cardboard fin keels over on the sand, dripping
# (the sheet's «висит в воздухе», 26.11: at 0.4 the knocked-off fin hung over the sand, a gap and its shadow under it) on the sand
FIN_LIE = 0.0
with after(9):
    t = shot(1.5, {'BOSS': actor(BOSS_OUT[0], BOSS_OUT[1] - 2.0, yaw_to((BOSS_OUT[0], BOSS_OUT[1] - 2.0), EDGE), 'sad_slump', 'surprise', act=[{'t': 0.5, 'pose': 'flinch'}], dy=-1.0,
                                wear=[dict(FIN_HEAD, t1=0.5)]),
                   'MIK': actor(*EDGE, yaw_to(EDGE, BOSS_OUT), 'wind_up_r', 'anger', act=[{'t': 0.4, 'pose': 'punch_r'}], props=[SPADE7])},
             cam('BOSS', [BOSS_OUT[0] + 4.5, 1.4, BOSS_OUT[1] + 1.0], [BOSS_OUT[0], 3.6, BOSS_OUT[1] - 2.0], 46),
             props=[prop('fin_helmet', [BOSS_OUT[0], 4.0, BOSS_OUT[1] - 2.0], to=[BOSS_OUT[0] + 2.0, FIN_LIE, BOSS_OUT[1] + 0.5], tm=0.5, dur=0.6, spin=300, arc=1.5, scale=0.1, t0=0.5)],
             fx=[fx('crit', 'BOSS', 0.5, count=8)])
    cue(t + 0.5, 'damage/hit1', -4)
    t = shot(1.5, {'BOSS': actor(BOSS_OUT[0], BOSS_OUT[1] - 2.0, yaw_to((BOSS_OUT[0], BOSS_OUT[1] - 2.0), EDGE), 'sad_slump', 'sad', act=[{'t': 0.2, 'cycle': 'shake', 'cdur': 0.9}], dy=-1.0)},   # (the standard, 26.11: he stood frozen) dazed by the blow, he shakes his bare head
             cam('BOSS', [BOSS_OUT[0] + 4.0, 1.0, BOSS_OUT[1] + 2.5], [BOSS_OUT[0] + 2.0, 0.4, BOSS_OUT[1] + 0.5], 38),
             props=[prop('fin_helmet', [BOSS_OUT[0] + 2.0, FIN_LIE, BOSS_OUT[1] + 0.5], scale=0.1, yaw=30)],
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
