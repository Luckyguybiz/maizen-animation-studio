# The scenarist's action for part 6 (series/ep2-beach/script/action-parts.md, 25.11): the sister's rage, the castle
# rising shot by shot, without words. Exec'd by part678.py before the part's done(), in its names.
AURA = lambda h=3.0: [fx('spell', 'DSIS', 0.0, dur=4.0, rate=18, color=RED), {'type': 'spell', 't': 0.0, 'dur': 4.0, 'rate': 12, 'color': [255, 140, 60], 'at': [SIS_S[0], 0.4, SIS_S[1]]},
                      fx('smoke', 'DSIS', 0.0, dur=4.0, rate=3, color=[120, 20, 20], size=0.9)]
RING_SAND = lambda t0: [{'type': 'crumbs', 't': round(t0 + k * 0.25, 2), 'at': [SIS_S[0] + dx, 0.3, SIS_S[1] + dz], 'tex': 'sand'}
                        for k, (dx, dz) in enumerate(((2, 0), (0, 2), (-2, 0), (0, -2), (1.4, 1.4), (-1.4, -1.4)))]

# 1, after shot 3: low at her feet, red sparks, the sand round her lifting in a ring
with after(3):
    t = shot(1.5, {'DSIS': actor(*SIS_S, 180, 'power_spread', 'anger', act=cast(0.3, 1.5, 'push_hands', 'power_spread', 0.6), dy=3.0)},
             cam('DSIS', [SIS_S[0] + 2.0, 0.8, SIS_S[1] + 6.0], [SIS_S[0], 4.0, SIS_S[1]], 50), light=SUN,
             fx=AURA() + RING_SAND(0.1) + [fx('spark', 'DSIS', 0.3, color=RED, count=14)])
    cue(t + 0.1, 'random/fizz', -6)

# 2-8, after shot 4: a sand whirlwind round her, JJ and the host shield their faces; a wall grows block by block; the first
# tower pops out of the sand; the second, higher; the gate's arch folds up by itself; the flag snaps up on top; from above
# the dust settles in a ring round the whole great castle
with after(4):
    t = shot(2.0, {'DSIS': actor(*SIS_S, 180, 'power_spread', 'anger', act=[{'t': 0.1, 'turn': 40, 'dur': 1.8}], dy=3.0),   # she turns slowly in the whirl
                   'JJ': actor(JJ_S[0] - 2, JJ_S[1] + 3, yaw_to((JJ_S[0] - 2, JJ_S[1] + 3), SIS_S), 'flinch_cover', 'fear', act=[{'t': 0.4, 'move': [0.0, 1.2], 'dur': 0.8}]),   # a step back from the wind
                   'HOST': actor(HOST_F[0] + 4, HOST_F[1] + 4, yaw_to((HOST_F[0] + 4, HOST_F[1] + 4), SIS_S), 'flinch_cover', 'fear', act=[{'t': 0.6, 'move': [0.8, 0.8], 'dur': 0.8}])},
             cam('DSIS', [SIS_S[0] - 4, 5.0, SIS_S[1] + 18], [SIS_S[0], 4.0, SIS_S[1]], 54), light=SUN,
             fx=AURA() + RING_SAND(0.0) + RING_SAND(0.8) + [fx('smoke', 'DSIS', 0.0, dur=2.0, rate=6, color=[220, 200, 150], size=1.6)])
    cue(t, 'entity/player/attack/sweep3', -6)
    cue(t + 0.9, 'entity/player/attack/sweep2', -8)
    G = (GREAT[0], GREAT[1])
    t = shot(1.0, {'DSIS': actor(*SIS_S, 0, 'power_spread', 'anger', act=thrust(0.05), dy=3.0)},
             cam('DSIS', [G[0] + 10, 5.0, G[1] + 32], [G[0], 3.0, G[1] + 6], 48), light=SUN, back=True,
             props=[great('castle_great1', at=[G[0], -6, G[1]], to=[G[0], 0, G[1]], tm=0.0, dur=0.9, ease='out')],
             fx=[{'type': 'crumbs', 't': k, 'at': [G[0] + 4, 0.5, G[1] + 9], 'tex': 'sand'} for k in (0.1, 0.4, 0.7)])
    cue(t + 0.1, 'block/sand/sand13', -4)
    t = shot(1.0, {'DSIS': actor(*SIS_S, 0, 'power_spread', 'anger', act=thrust(0.3), dy=3.0)},
             cam('DSIS', [G[0] - 24, 2.0, G[1] + 34], [G[0] - 8.5, 7.0, G[1] + 8.5], 50), light=SUN, back=True,
             props=[great('castle_great1'), prop('tower_fall', [G[0] - 8.5, -6, G[1] + 8.5], to=[G[0] - 8.5, 0, G[1] + 8.5], tm=0.0, dur=0.5, ease='out', scale=0.85)],
             fx=[{'type': 'poof', 't': 0.4, 'at': [G[0] - 8.5, 0.5, G[1] + 8.5], 'color': [230, 215, 160]}])
    cue(t + 0.3, 'random/pop', -4)
    t = shot(1.0, {'DSIS': actor(*SIS_S, 0, 'power_spread', 'anger', act=thrust(0.3), dy=3.0)},
             cam('DSIS', [G[0] + 26, 2.0, G[1] + 34], [G[0] + 8.5, 8.0, G[1] + 8.5], 50), light=SUN, back=True,
             props=[great('castle_great1'), prop('tower_fall', [G[0] - 8.5, 0, G[1] + 8.5], scale=0.85),
                    prop('tower_fall', [G[0] + 8.5, -8, G[1] + 8.5], to=[G[0] + 8.5, 0, G[1] + 8.5], tm=0.0, dur=0.5, ease='out', scale=1.1)],
             fx=[{'type': 'poof', 't': 0.4, 'at': [G[0] + 8.5, 0.5, G[1] + 8.5], 'color': [230, 215, 160]}])
    cue(t + 0.3, 'random/pop', -3)
    t = shot(1.0, {'DSIS': actor(*SIS_S, 0, 'power_spread', 'anger', act=thrust(0.15), dy=3.0)},
             cam('DSIS', [G[0] + 3, 5.0, G[1] + 30], [G[0], 5.0, G[1] + 8], 46), light=SUN, back=True,
             props=[great('castle_great2', at=[G[0], -2, G[1]], to=[G[0], 0, G[1]], tm=0.0, dur=0.8, ease='out')],
             fx=[{'type': 'crumbs', 't': 0.2, 'at': [G[0], 1.5, G[1] + 9.5], 'tex': 'sand'}])
    cue(t + 0.2, 'block/sand/sand15', -4)
    t = shot(1.0, {'DSIS': actor(*SIS_S, 0, 'power_spread', 'anger', act=thrust(0.3), dy=3.0)},
             cam('DSIS', [G[0] + 6, 30.0, G[1] + 18], [G[0], 24.0, G[1]], 40), light=SUN, back=True,
             props=[great('castle_great3')])
    cue(t + 0.3, 'note/pling', -4)
    t = shot(1.5, {'DSIS': actor(*SIS_S, 0, 'power_spread', 'anger', act=thrust(0.1, 'push_hands', 'power_spread'), dy=3.0)},
             cam('DSIS', *top(G, 42.0), 56), light=SUN, back=True, props=[great('castle_great3')],
             fx=[{'type': 'poof', 't': 0.1 + k * 0.1, 'at': [G[0] + 12 * dx, 0.5, G[1] + 12 * dz], 'count': 10, 'color': [230, 215, 160]}
                 for k, (dx, dz) in enumerate(((1, 0), (0, 1), (-1, 0), (0, -1), (0.7, 0.7), (-0.7, -0.7), (0.7, -0.7), (-0.7, 0.7)))])
    cue(t + 0.1, 'block/sand/sand20', -8)

# 9, after shot 8: her palm slaps in the last block; the red goes out of her eyes; she blows a strand off her face and
# dusts off her hands
with after(8):
    t = shot(1.5, {'SIS': actor(*SIS_S, 180, 'push_hands', 'anger', act=[{'t': 0.4, 'face': 'joy', 'pose': 'stand_smile'}, {'t': 0.8, 'pose': 'push_hands'}, {'t': 1.1, 'pose': 'hands_hips'}])},
             cam('SIS', [SIS_S[0] + 2, 4.4, SIS_S[1] + 7], [SIS_S[0], 4.2, SIS_S[1]], 42),
             fx=[fx('poof', 'SIS', 0.1, color=[230, 215, 160]), fx('sparkles', 'SIS', 0.4), fx('crumbs', 'SIS', 0.9, tex='sand')])
    cue(t + 0.1, 'block/sand/sand4', -6)

# 10, after shot 16: the top of a tower comes down on the pillagers, they vanish in the sand; three helmets stick out
with after(16):
    t = shot(1.5, {'BOSS': actor(C3[0] - 1.5, C3[1] + 0.2, 180, 'stand_neutral', 'fear', act=[{'t': 0.7, 'pose': 'stand_neutral'}], dy=0.0),
                   'P1': actor(C3[0] + 1.5, C3[1] - 0.2, 180, 'stand_neutral', 'fear', dy=0.0)},
             cam('BOSS', [C3[0] + 0.3, 6.0, C3[1] + 12], [C3[0], 3.0, C3[1]], 50),
             props=[prop('tower_fall', [C3[0] - 6, 14, C3[1] - 3], to=[C3[0], 0, C3[1]], tm=0.0, dur=0.6, spin=90, scale=0.85, t1=0.65),
                    prop('heap', [C3[0], 0, C3[1]], scale=0.6, t0=0.65)],
             fx=[{'type': 'poof', 't': 0.62, 'at': [C3[0], 1.5, C3[1]], 'count': 24, 'color': [230, 215, 160]}])
    cue(t + 0.62, 'block/sand/sand18', -2)

for g in ('slide', 'wall', 'ground'):
    for k in (4, 6, 7, 8, 9, 10, 11, 12, 26):
        for w in ('DSIS', 'JJ', 'HOST', 'BOSS', 'P1', 'castle_great1', 'castle_great2', 'tower_fall'):
            accept_final(f'{g} {w}@{k}', 'сестра парит, замок растёт из песка, разбойников засыпает башней')
accept_final('hand BOSS@26', 'верхушка башни падает на разбойников')

# (the engine's vanish, the tool vanish-fix.mjs, 27.11: the lines it left to the animator, looked at shot by shot)
accept_final('vanish MIK@15', 'Майки далеко, 14% высоты кадра')

# (vanish-fix, 2nd run 27.11: what the tool would not put back, by its own reason)
accept_final('vanish JJ@8', 'встал бы перед сестрой и закрыл её')
accept_final('vanish JJ@9', 'у края кадра: была бы видна полоска тела')
accept_final('vanish MIK@27', 'у края кадра: была бы видна полоска тела')
accept_final('vanish BOSS@22', 'их накрывает падающая башня, в плане 23 они уже в куче')
accept_final('vanish P1@22', 'их накрывает падающая башня, в плане 23 они уже в куче')
