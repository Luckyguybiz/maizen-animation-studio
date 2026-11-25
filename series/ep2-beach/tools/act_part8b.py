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
             props=[prop('dolphin', [FAR[0] - 3, -1.5, FAR[1] + 3], to=[FAR[0] + 2.5, SEA_Y, FAR[1] - 3], tm=0.2, dur=2.2, arc=2.5, scale=0.5)],
             fx=[{'type': 'splash', 't': 0.4, 'at': [FAR[0] - 2, SEA_Y + 0.2, FAR[1] + 2], 'count': 20}, {'type': 'splash', 't': 2.3, 'at': [FAR[0] + 2.5, SEA_Y + 0.2, FAR[1] - 3], 'count': 14}])
    cue(t + 0.4, 'liquid/splash', -8)
    cue(t + 2.3, 'liquid/splash2', -8)

# 3, after shot 13: on the shore JJ waves both arms, the sister shakes her head laughing, the lens slowly pulls back
with after(13):
    t = shot(1.5, {'JJ': actor(SAND[0] - 2, SAND[1] - 10, 180, 'arms_up', 'joy', act=[{'t': 0.1, 'pose': 'hands_up_small'}, {'t': 0.5, 'pose': 'arms_up'}, {'t': 0.9, 'pose': 'hands_up_small'}], dy=-1.0),
                   'SIS': actor(SAND[0] + 1.5, SAND[1] - 9.5, 200, 'laugh_bend', 'laugh', act=[{'t': 0.5, 'pose': 'stand_smile'}], dy=-1.0)},
             cam('JJ', [SAND[0], 4.0, SAND[1] - 20], [SAND[0], 2.4, SAND[1] - 10], 46, move='pull', amt=0.35), light=SUN)
for g in ('slide', 'wall', 'ground'):
    for k in (9, 10, 16):
        for w in ('MIKF', 'JJ', 'SIS'):
            accept_final(f'{g} {w}@{k}', 'в воде у берега и на уточке')
accept_final('wall dolphin@10', 'дельфин выныривает из воды')
