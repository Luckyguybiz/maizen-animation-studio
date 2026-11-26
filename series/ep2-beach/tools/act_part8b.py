# The scenarist's action for part 8b (series/ep2-beach/script/action-parts.md, 25.11): the sunset, without words.
# Exec'd by part678.py before the part's done(), in its names.

# 1-2, after shot 8: from above, Mikey asleep on his duck, a watermelon rind on his belly, the ring turning slowly; a
# dolphin comes up beside him and noses the duck out to sea, Mikey sleeping on
with after(8):
    t = shot(2.0, {'MIKF': actor(*FAR, 180, 'idle_relaxed', 'closed', act=snore(0.0, 2.0) + [{'t': 0.1, 'turn': 60, 'dur': 1.8}], dy=-1.9,
                                 wear=[{'kind': 'slice', 'part': 'Torso', 'at': [0, 0.2, -0.7], 'scale': 0.25, 'turn': [0, 0, 0]}])},
             cam('MIKF', *top(FAR, 10.0), 44), light=SUN)
    cue(t + 0.3, 'ambient/underwater/additions/bubbles2', -16)
    t = shot(2.5, {'MIKF': actor(*FAR, 240, 'idle_relaxed', 'closed', act=snore(0.0, 2.5) + [{'t': 1.0, 'move': [4.0, -6.0], 'dur': 1.5}], dy=-1.9)},
             cam('MIKF', [FAR[0] + 10, 4.0, FAR[1] + 6], [FAR[0] + 0.5, 1.0, FAR[1] - 1], 50), light=SUN,
             # (the check, 26.11: the prop kept the scale 0.5 of the old dolphin of five blocks; the game's dolphin is 18 times
             # finer, and it went over the lens filling the frame, through Mikey): the game's dolphin at its size, its tail
             # beating, comes up behind him on the far side and noses the ring out to sea alongside him
             props=critter(['dolphin_up', 'dolphin', 'dolphin_down', 'dolphin'], [FAR[0] - 5.0, -1.5, FAR[1] + 3.0], to=[FAR[0] - 2.5, -0.6, FAR[1] + 1.5], t0=0.0, t1=1.0, every=0.08, tm=0.2, dur=0.8, scale=1 / 11, arc=1.5)
             + critter(['dolphin_up', 'dolphin', 'dolphin_down', 'dolphin'], [FAR[0] - 2.5, -0.6, FAR[1] + 1.5], to=[FAR[0] + 1.5, -0.6, FAR[1] - 4.5], t0=1.0, every=0.12, tm=1.0, dur=1.5, scale=1 / 11),
             fx=[{'type': 'splash', 't': 0.4, 'at': [FAR[0] - 2, SEA_Y + 0.2, FAR[1] + 2], 'count': 20}, {'type': 'splash', 't': 2.3, 'at': [FAR[0] + 2.5, SEA_Y + 0.2, FAR[1] - 3], 'count': 14}])
    cue(t + 0.4, 'liquid/splash', -8)
    cue(t + 2.3, 'liquid/splash2', -8)

# (the owner, 26.11, #304: they were to dive in and swim) after shot 10, their dive: the two swim crawl out after the ring,
# the spray flying, low over the water before them (in the water to the chest, as JJ swims in part 12)
with after(10):
    _S1, _S2 = (SAND[0], SAND[1] - 9.0), (SAND[0] + 3.0, SAND[1] - 8.5)
    _W = (1.0, -5.0)                               # their way out, towards the ring far off
    t = shot(1.6, {'JJ': actor(*_S1, yaw_to(_S1, (_S1[0] + _W[0], _S1[1] + _W[1])), 'swim_a', 'shout',
                               act=[{'t': 0.0, 'move': list(_W), 'dur': 1.6}] + busy('swim_a', 'swim_b', 0.0, 1.6, 0.27), dy=-2.0),
                   'SIS': actor(*_S2, yaw_to(_S2, (_S2[0] + _W[0], _S2[1] + _W[1])), 'swim_b', 'shout',
                                act=[{'t': 0.0, 'move': list(_W), 'dur': 1.6}] + busy('swim_b', 'swim_a', 0.1, 1.6, 0.27), dy=-2.0)},
             cam('JJ', [SAND[0] + 3.5, 2.6, SAND[1] - 23], [SAND[0] + 1.5, 0.6, SAND[1] - 11], 46), light=SUN,
             fx=[fx('splash', w, round(k0 + 0.4 * i, 2), count=8) for w, k0 in (('JJ', 0.15), ('SIS', 0.3)) for i in range(4)])
    for k, n in ((0.15, 1), (0.55, 3), (0.95, 5), (1.35, 7)):
        cue(t + k, f'liquid/swim{n}', -8)

# 3, after shot 13: (the owner, 26.11, #305: «скучная сцена»: JJ waved his arms, the sister laughed, nothing else) a splash
# fight knee-deep: JJ throws a sheet of water at his sister, she squeals and throws one back into his face, both double up
with after(13):
    _J, _S = (SAND[0] - 2, SAND[1] - 10), (SAND[0] + 1.5, SAND[1] - 9.5)
    t = shot(1.8, {'JJ': actor(*_J, yaw_to(_J, _S), 'stand_smile', 'laugh', act=[{'t': 0.15, 'pose': 'push_hands', 'dur': 0.15}, {'t': 0.55, 'pose': 'laugh_bend', 'dur': 0.2},
                                                                              {'t': 1.0, 'pose': 'jolt_startle', 'face': 'surprise', 'dur': 0.1}, {'t': 1.45, 'pose': 'laugh_bend', 'face': 'laugh', 'dur': 0.2}], dy=-1.0),
                   'SIS': actor(*_S, yaw_to(_S, _J), 'stand_smile', 'joy', act=[{'t': 0.35, 'pose': 'jolt_startle', 'face': 'surprise', 'dur': 0.1},
                                                                             {'t': 0.8, 'pose': 'push_hands', 'face': 'laugh', 'dur': 0.15}, {'t': 1.3, 'pose': 'laugh_bend', 'dur': 0.2}], dy=-1.0)},
             cam('JJ', [_S[0] + 3.0, 3.6, _S[1] - 6.5], [_J[0] + 1.2, 2.0, _J[1]], 46), light=SUN,   # over her shoulder to his face
             fx=[{'type': 'splash', 't': 0.15, 'at': [_J[0] + 1.0, SEA_Y + 0.3, _J[1] + 0.1], 'count': 14}, fx('splash', 'SIS', 0.35, count=16),
                 fx('sweat', 'SIS', 0.4, color=[90, 160, 255], count=6),
                 {'type': 'splash', 't': 0.8, 'at': [_S[0] - 1.0, SEA_Y + 0.3, _S[1] - 0.1], 'count': 14}, fx('splash', 'JJ', 1.0, count=16),
                 fx('sweat', 'JJ', 1.05, color=[90, 160, 255], count=6)])
    for k, s in ((0.15, 'liquid/splash'), (0.35, 'liquid/swim3'), (0.8, 'liquid/splash2'), (1.0, 'liquid/swim5')):
        cue(t + k, s, -8)
for g in ('slide', 'wall', 'ground'):
    for k in (9, 10, 13, 17):                      # (13: the swim put in after the dive; the splash fight is 17 since)
        for w in ('MIKF', 'JJ', 'SIS'):
            accept_final(f'{g} {w}@{k}', 'в воде у берега и на уточке')
for _d in ('dolphin', 'dolphin_up', 'dolphin_down'):
    for g in ('wall', 'ground'):
        accept_final(f'{g} {_d}@10', 'дельфин выныривает из воды и плывёт у поверхности')

# (the engine's vanish, the tool vanish-fix.mjs, 27.11: the lines it left to the animator, looked at shot by shot)
accept_final('vanish SIS@3', 'объектив стоит на месте сестры: она за объективом')
accept_final('vanish JJ@4', 'объектив стоит на месте JJ: он за объективом')

# (vanish-fix, 2nd run 27.11: what the tool would not put back, by its own reason)
accept_final('vanish SIS@7', 'у края кадра: была бы видна полоска тела')
