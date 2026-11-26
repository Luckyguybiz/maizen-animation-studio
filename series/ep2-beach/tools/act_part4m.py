# The scenarist's action for part 4m (series/ep2-beach/script/action-parts.md, 25.11): Mikey builds alone, without words.
# Exec'd by part4m8s.py before the part's done(), in its names.

# 1, after shot 3: he taps his head, grabs the bucket and runs to the water
with after(3):
    t = shot(1.5, {'MIK': actor(*M, yaw_to(M, SEA_EDGE), 'head_tilt_curious', 'joy', act=[{'t': 0.1, 'pose': 'point_up'}, {'t': 0.5, 'pose': 'carry_front'},
                                                                                         {'t': 0.6, 'walk': [[M[0] + 1, M[1] - 9]], 'dur': 0.9, 'run': True}],
                                props=[{'kind': 'bucket', 'hand': 'Right', 'scale': 0.35, 't0': 0.5}])},
             cam('MIK', [M[0] + 9.0, 5.0, M[1] - 4.5], [M[0] + 0.5, 2.6, M[1] - 4.5], 52), fx=[fx('emote', 'MIK', 0.1, icon='idea', dur=0.6)])   # (the sheet: he ran out of the frame) from the side, his way to the sea in the frame
    for k in (0.7, 1.0, 1.3):
        cue(t + k, f'block/sand/sand{2 + int(k * 3)}', -10)

# 2, after shot 4: he comes back with the full bucket, the water slopping left and right, the bucket pulling him about, he
# stumbles
with after(4):
    W0 = (SEA_EDGE[0] - 1, SEA_EDGE[1] + 2)
    t = shot(2.0, {'MIK': actor(*W0, yaw_to(W0, M), 'carry_front', 'joy', act=[{'t': 0.0, 'walk': [[W0[0] + 1.5, W0[1] + 4], [W0[0] - 1.0, W0[1] + 8], [M[0] + 1, M[1] - 6]], 'dur': 1.8},
                                                                             {'t': 1.4, 'pose': 'fall_forward', 'face': 'surprise', 'lift': 0.3}],
                                props=[{'kind': 'water_bucket', 'hand': 'Right'}])},   # the bucket full of sea water
             cam('MIK', [(W0[0] + M[0] + 1) / 2 + 16, 6.0, (W0[1] + M[1] - 6) / 2], [(W0[0] + M[0] + 1) / 2, 2.4, (W0[1] + M[1] - 6) / 2], 60),   # (the sheet: he walked out of the frame) from the side of his whole way
             fx=[fx('splash', 'MIK', k) for k in (0.4, 0.9, 1.4)])
    for k in (0.4, 0.9, 1.4):
        cue(t + k, 'liquid/swim2', -10)

# 3, after shot 7: he pats the last handful, steps back, hands on hips; a chicken settles on the flag
with after(7):
    FL = (C2[0] + 1.0, C2[1])
    t = shot(1.5, {'MIK': actor(*M, yaw_to(M, FL), 'dig', 'joy', act=[{'t': 0.3, 'pose': 'push_hands'}, {'t': 0.6, 'move': [-0.8, 0.6], 'dur': 0.3, 'pose': 'proud_hands_hips', 'face': 'smug'}])},
             cam('MIK', [M[0] + 5.5, 3.4, M[1] + 5.5], [M[0] + 0.8, 3.0, M[1]], 50),   # (the sheet: his head was cut off) all of him, the lump, the flag and the chicken
             props=[prop('pile', [C2[0], 0, C2[1]], scale=0.4)] + critter(['chicken_flap1', 'chicken_flap2'], [FL[0] + 6, 8.0, FL[1] - 4], to=[FL[0], 2.4, FL[1]], t0=0.4, t1=1.1, every=0.09, tm=0.4, dur=0.7, scale=1 / 18)
             + critter(['chicken'], [FL[0], 2.4, FL[1]], t0=1.1, every=1.0, scale=1 / 18, yaw=-60),
             fx=[fx('crumbs', 'MIK', 0.3, tex='sand')])
    cue(t + 0.3, 'block/sand/sand5', -8)
    cue(t + 1.1, 'mob/chicken/say2', -8)
for g in ('slide', 'wall', 'ground'):
    for k in (4, 6, 10):
        accept_final(f'{g} MIK@{k}', 'Майки бежит с ведром, его водит за ведром, лепит кучу')
accept_final('hand MIK@10', 'Майки прихлопывает последнюю горсть')
