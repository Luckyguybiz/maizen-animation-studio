# The scenarist's action for part 7 (series/ep2-beach/script/action-parts.md, 25.11): the unmasking, without words.
# Exec'd by part678.py before the part's done(), in its names (the part staged anew on 25.11).

# 1, after shot 2: Mikey's eyes, close: over the water the fin rises right before him; his fingers tighten on the spade
with after(2):
    # (the owner, 26.11, #254: he threw nothing at the shark, the fin stood like a freeze-frame): the fin rises before him
    # in a splash and wags; he starts back, then shakes his finger at it and raises his spade for the blow of the next shot
    # (the manager, 26.11, #307: he had his bucket here and hurled it at the fin, but it went at the fin at the end of part
    # 6 already, the owner's #161: no bucket in this part)
    t = shot(2.0, {'MIK': actor(*EDGE, yaw_to(EDGE, FIN_AT), 'stand_worried', 'fear', act=[{'t': 0.15, 'pose': 'jolt_startle', 'dur': 0.15},
                                                                                         {'t': 0.6, 'pose': 'angry_shout_point', 'face': 'anger', 'dur': 0.2},
                                                                                         {'t': 1.3, 'pose': 'wind_up_r', 'dur': 0.25}],
                                props=[SPADE7])},
             cam('MIK', [EDGE[0] - 6.5, 4.0, EDGE[1] - 2.5], [EDGE[0] + 0.8, 2.8, EDGE[1] - 4.0], 48),   # from his side: he, his spade, the fin
             props=[prop('fin_helmet', [FIN_AT[0], SEA_Y - 1.4, FIN_AT[1]], to=[FIN_AT[0], SEA_Y - 0.4, FIN_AT[1]], tm=0.1, dur=0.5, scale=0.14, yaw=90, t1=0.6)]
             + fin_bob('fin_helmet', FIN_AT, 1.4, t0=0.6, scale=0.14, yaw=90, wag=10.0),
             fx=[fx('sweat', 'MIK', 0.2), {'type': 'splash', 't': 0.15, 'at': [FIN_AT[0], SEA_Y + 0.2, FIN_AT[1]], 'count': 16}])
    cue(t + 0.15, 'liquid/splash', -6)
    cue(t + 0.2, 'note/bass', -4)
    cue(t + 1.3, 'entity/player/attack/sweep1', -10)
    accept_final('wall fin_helmet@3', 'плавник покачивается в воде, его низ под водой')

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

# (the engine's vanish, the tool vanish-fix.mjs, 27.11: the lines it left to the animator, looked at shot by shot)
accept_final('vanish HOST@8', 'объектив стоит на месте ведущего: он за объективом')
accept_final('vanish SIS@10', 'объектив стоит на месте сестры: она за объективом')
accept_final('vanish MIK@19', 'Майки далеко, 15% высоты кадра')

# (vanish-fix, 2nd run 27.11: what the tool would not put back, by its own reason)
accept_final('vanish JJ@13', 'наполовину за главарём')
