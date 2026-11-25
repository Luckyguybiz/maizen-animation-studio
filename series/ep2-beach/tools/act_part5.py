# The scenarist's action for part 5 (series/ep2-beach/script/action-parts.md, 25.11): the three dirty tricks, without
# words. Exec'd by part45.py before the part's done(), in its names.
DIGW = {'kind': 'spade', 'part': 'Right Arm', 'at': [0, -0.9, -0.1], 'scale': 0.07, 'turn': [180, 0, 0]}
TOWER = (C1[0] + 2.2, C1[1] - 2.4)          # JJ's tower at the corner of his plot

# 1, after shot 5: they build in a beat, he throws sand with his shovel, she pats it down; thumbs up to each other
with after(5):
    t = shot(2.0, {'JJ': actor(*JJ_P, yaw_to(JJ_P, C1), 'dig', 'joy', act=[{'t': 0.1, 'pose': 'push_hands'}, {'t': 0.5, 'pose': 'dig'}, {'t': 0.9, 'pose': 'push_hands'}, {'t': 1.4, 'pose': 'hold_out_r'}], wear=[dict(DIGW, t1=1.35)]),
                   'SIS': actor(*SIS_P, yaw_to(SIS_P, C1), 'dig', 'joy', act=[{'t': 0.3, 'pose': 'push_hands'}, {'t': 0.7, 'pose': 'dig'}, {'t': 1.1, 'pose': 'push_hands'}, {'t': 1.45, 'pose': 'hold_out_r'}])},
             cam('JJ', [C1[0], 5.0, C1[1] + 11], [C1[0], 2.2, C1[1]], 50), props=[castle('castle_jj1', C1)],
             fx=[fx('crumbs', 'JJ', k, tex='sand') for k in (0.1, 0.9)] + [fx('crumbs', 'SIS', k, tex='sand') for k in (0.3, 1.1)])
    for k in (0.1, 0.3, 0.9, 1.1):
        cue(t + k, f'block/sand/sand{2 + int(k * 5)}', -8)

# 2-4, after shot 8: the pillager's foot «happens» to nudge the ball; low at the sand the ball rolls to JJ's tower, the lens
# rolling after it; it hits: a crack, the top of the tower slides off
K0 = (P1_P[0] - 1.0, P1_P[1] + 1.0)
with after(8):
    t = shot(1.5, {'P1': actor(*K0, yaw_to(K0, TOWER), 'stand_neutral', 'smug', act=[{'t': 0.5, 'pose': 'kick_front'}, {'t': 0.9, 'pose': 'stand_neutral'}])},
             cam('P1', [K0[0] - 5.5, 2.4, K0[1] + 4.5], [K0[0] - 1.5, 1.0, K0[1] - 1.0], 46),
             props=[prop('vball', [K0[0] - 0.6, 0, K0[1] - 0.8], to=[K0[0] - 6, 0, K0[1] - 3], tm=0.6, dur=0.9, scale=0.035, spin=500)])
    cue(t + 0.6, 'random/pop', -6)
    t = shot(2.0, {'JJ': actor(*JJ_P, yaw_to(JJ_P, C1), 'dig', 'joy', act=[{'t': 0.2, 'pose': 'push_hands'}, {'t': 0.8, 'pose': 'dig'}, {'t': 1.4, 'pose': 'push_hands'}])}, cam('JJ', [TOWER[0] + 14, 0.8, TOWER[1] + 2], [TOWER[0] + 4, 0.6, TOWER[1]], 50, move='push', amt=0.4),
             props=[prop('vball', [TOWER[0] + 12, 0, TOWER[1] + 1.5], to=[TOWER[0] + 0.8, 0, TOWER[1]], tm=0.0, dur=2.0, scale=0.035, spin=1200),
                    prop('tower_fall', [TOWER[0], 0, TOWER[1]], scale=0.2), castle('castle_jj1', C1)])
    t = shot(1.2, {'JJ': actor(*JJ_P, yaw_to(JJ_P, C1), 'dig', 'joy', act=[{'t': 0.2, 'pose': 'push_hands'}, {'t': 0.8, 'pose': 'dig'}, {'t': 1.4, 'pose': 'push_hands'}])}, cam('JJ', [TOWER[0] + 5.0, 3.0, TOWER[1] + 6.5], [TOWER[0] - 0.5, 1.4, TOWER[1]], 46, shake=0.3, shake_t=0.1),
             props=[prop('vball', [TOWER[0] + 0.8, 0, TOWER[1]], to=[TOWER[0] + 2.0, 0, TOWER[1] + 1.0], tm=0.1, dur=0.4, scale=0.035, t1=0.6),
                    prop('tower_fall', [TOWER[0], 0, TOWER[1]], scale=0.2, t1=0.2),
                    prop('tower_fall', [TOWER[0], 0, TOWER[1]], to=[TOWER[0] - 2.5, 0.0, TOWER[1] - 0.5], tm=0.2, dur=0.6, spin=60, scale=0.2, t0=0.2, t1=0.9),
                    prop('sandpile2', [TOWER[0] - 1.0, 0, TOWER[1]], scale=0.25, t0=0.8)],
             fx=[{'type': 'crumbs', 't': 0.15, 'at': [TOWER[0], 2.0, TOWER[1]], 'tex': 'sand'}, {'type': 'poof', 't': 0.8, 'at': [TOWER[0] - 1, 0.8, TOWER[1]], 'color': [230, 215, 160]}])
    cue(t + 0.12, 'block/sand/sand8', -4)
    cue(t + 0.8, 'block/sand/sand9', -4)

# 5-7, after shot 16: JJ's shoulders rise and fall (a sigh), the bucket over: the second tower stands; a crab sidles out of a
# hole by his hand; its claw shuts on his finger, his cheeks puff out
CR = (TOWER[0] - 0.6, TOWER[1] + 2.2)
with after(16):
    t = shot(2.0, {'JJ': actor(*JJ_P, yaw_to(JJ_P, TOWER), 'sad_slump', 'sad', act=[{'t': 0.2, 'lift': 0.15, 'dur': 0.6}, {'t': 0.9, 'pose': 'dig', 'face': 'joy'}, {'t': 1.5, 'pose': 'hands_up_small'}])},
             cam('JJ', *lens(JJ_P, TOWER, 6.0, 4.0, 2.5), 46),
             props=[prop('bucket', [TOWER[0], 1.0, TOWER[1]], to=[TOWER[0], 3.0, TOWER[1]], tm=1.2, dur=0.3, scale=0.35, t0=0.9, t1=1.6),
                    prop('tower_fall', [TOWER[0], 0, TOWER[1]], scale=0.2, t0=1.25)])
    cue(t + 1.25, 'random/pop', -6)
    t = shot(1.5, {'JJ': actor(*JJ_P, yaw_to(JJ_P, C1), 'dig', 'joy', act=[{'t': 0.2, 'pose': 'push_hands'}, {'t': 0.8, 'pose': 'dig'}, {'t': 1.4, 'pose': 'push_hands'}])}, cam('JJ', [CR[0] + 2.5, 1.2, CR[1] + 2.0], [CR[0], 0.4, CR[1]], 40),
             props=[prop('sandpile1', [CR[0] - 0.5, 0, CR[1] - 0.6], scale=0.2)]
             + critter(['crab_step1', 'crab', 'crab_step2', 'crab'], [CR[0] - 0.8, CR[1] - 0.8], to=[CR[0] + 0.6, CR[1]], t0=0.0, every=0.11, tm=0.3, dur=1.0, scale=1 / 26, yaw=60))
    cue(t + 0.5, 'block/sand/sand1', -12)
    t = shot(1.3, {'JJ': actor(*JJ_P, yaw_to(JJ_P, TOWER), 'reach_table', 'joy', act=[{'t': 0.4, 'face': 'shout', 'pose': 'jolt_startle'}],
                               wear=worn_crab('Right Arm', (0, -1.25, -0.35), (0, 0, 0)))},
             cam('JJ', *lens(JJ_P, TOWER, 4.5, 4.2, 1.5), 40), fx=[fx('crit', 'JJ', 0.4, count=6), fx('sweat', 'JJ', 0.5)])
    cue(t + 0.4, 'random/pop', -4)

# 8, after shot 25: JJ hops round shaking his hand with the crab on it; Mikey covers his eyes; the sister knocks the crab off
# with her shovel and it flies off towards the boss
with after(25):
    HOP = (JJ_P[0] + 2, JJ_P[1] + 3)
    t = shot(2.0, {'JJ': actor(*HOP, 0, 'scared_hands_up', 'shout', act=[{'t': 0.0, 'walk': [[HOP[0] + 2, HOP[1] + 2], [HOP[0], HOP[1] + 4], [HOP[0] - 2, HOP[1] + 2]], 'dur': 1.3, 'run': True}] + [{'t': round(0.1 + k * 0.3, 2), 'lift': 0.5, 'dur': 0.25} for k in range(4)],
                               wear=worn_crab('Right Arm', (0, -1.25, -0.35), (0, 0, 0), t1=1.45)),
                   'SIS': actor(HOP[0] - 3.5, HOP[1] + 2.5, yaw_to((HOP[0] - 3.5, HOP[1] + 2.5), (HOP[0] - 2, HOP[1] + 2)), 'wind_up_r', 'anger', act=[{'t': 1.3, 'pose': 'punch_r'}], props=[{'kind': 'spade', 'hand': 'Right', 'scale': 0.07}]),
                   'MIK': actor(HOP[0] + 5, HOP[1] + 4, yaw_to((HOP[0] + 5, HOP[1] + 4), HOP), 'hands_cover_eyes', 'fear')},
             cam('JJ', [HOP[0], 4.8, HOP[1] + 13], [HOP[0], 3.0, HOP[1] + 2], 54),
             props=[prop('crab', [HOP[0] - 2, 3.6, HOP[1] + 2], to=[C3[0] - 10, 9, C3[1] - 4], tm=1.45, dur=0.55, spin=700, arc=3, scale=0.3, t0=1.45)],
             fx=[fx('crit', 'SIS', 1.4, count=8)], keep_hands=True)
    cue(t + 1.4, 'random/bow', -6)

# 9, after shot 29: two pillagers heave the barrel onto their shoulders like a ram and start their run
with after(29):
    B0 = (C3[0] - 6, C3[1] + 6)
    t = shot(2.0, {'P1': actor(B0[0] - 1.0, B0[1], yaw_to(B0, C1), 'hold_high', 'anger', act=[{'t': 1.0, 'walk': [[B0[0] - 7, B0[1] - 1]], 'dur': 1.0, 'run': True}]),
                   'P2': actor(B0[0] + 1.0, B0[1] + 0.3, yaw_to(B0, C1), 'hold_high', 'anger', act=[{'t': 1.0, 'walk': [[B0[0] - 5, B0[1] - 0.7]], 'dur': 1.0, 'run': True}])},
             cam('P1', *lens(B0, C1, 9.0, 4.4, 3.0), 50),
             props=[prop('barrel', [B0[0], 1.0, B0[1]], to=[B0[0], 4.6, B0[1]], tm=0.2, dur=0.6, scale=0.8, t1=1.0),
                    prop('barrel', [B0[0], 4.6, B0[1]], to=[B0[0] - 6, 4.6, B0[1] - 0.8], tm=1.0, dur=1.0, scale=0.8, t0=1.0)])
    for k in (1.1, 1.4, 1.7):
        cue(t + k, f'block/sand/sand{3 + int(k * 3)}', -8)

# 10, after shot 35: the barrel goes straight through the castle: blocks fly, a cloud of dust
with after(35):
    t = shot(2.0, {'JJ': actor(C1[0] - 7, C1[1] + 6, yaw_to((C1[0] - 7, C1[1] + 6), C1), 'stand_worried', 'fear', act=[{'t': 0.6, 'pose': 'scared_hands_up'}]), 'SIS': actor(C1[0] - 4.5, C1[1] + 7.5, yaw_to((C1[0] - 4.5, C1[1] + 7.5), C1), 'stand_worried', 'fear', act=[{'t': 0.65, 'pose': 'hands_to_face_shock'}])}, cam('JJ', [C1[0] + 12, 5.0, C1[1] + 12], [C1[0], 2.4, C1[1]], 52, shake=0.4, shake_t=0.6),
             props=[castle('castle_jj3', C1, t1=0.6),
                    prop('barrel', [C1[0] + 14, 3.0, C1[1] + 2], to=[C1[0] - 14, 3.0, C1[1] - 2], tm=0.0, dur=1.6, scale=0.8, spin=720),
                    castle('castle_jj1', C1, t0=0.6)]
             + [prop('sandpile1', [C1[0] + dx, 2.0, C1[1] + dz], to=[C1[0] + dx * 3, 0, C1[1] + dz * 3], tm=0.6, dur=0.7, arc=3, spin=200, scale=0.25, t0=0.6)
                for dx, dz in ((1.5, 1.0), (-1.2, 1.4), (1.0, -1.6), (-1.6, -0.8))],
             fx=[{'type': 'poof', 't': 0.6, 'at': [C1[0], 2.0, C1[1]], 'count': 20, 'color': [230, 215, 160]},
                 {'type': 'crumbs', 't': 0.6, 'at': [C1[0], 2.5, C1[1]], 'tex': 'sand', 'count': 20}])
    cue(t + 0.6, 'block/sand/sand12', -2)
    cue(t + 0.9, 'damage/fallsmall', -4)

# 11, after shot 37: on the ruins a flag sinks slowly; JJ on his knees, his lip shaking; Mikey puts a hand on his shoulder
with after(37):
    K = (C1[0] - 2.5, C1[1] + 3.0)
    t = shot(1.5, {'JJ': actor(*K, yaw_to(K, C1), 'kneel_cry', 'sad'),
                   'MIK': actor(K[0] + 1.6, K[1] + 1.2, yaw_to((K[0] + 1.6, K[1] + 1.2), K), 'stand_worried', 'sad', act=[{'t': 0.5, 'pose': 'hold_out_r'}])},
             cam('JJ', *lens(K, C1, -6.0, 3.4, 2.0), 46),
             props=[castle('puddle', C1), prop('pile', [C1[0], 1.6, C1[1]], to=[C1[0] + 0.4, 0.0, C1[1] + 0.3], tm=0.1, dur=1.3, spin=40, scale=0.3)],
             fx=[fx('tears', 'JJ', 0.2, dur=1.2)])

for g in ('slide', 'wall', 'ground'):
    for k, ws in ((6, ('JJ', 'SIS')), (10, ('P1',)), (23, ('JJ',)), (33, ('JJ', 'SIS', 'MIK')), (38, ('P1', 'P2')), (48, ('JJ', 'MIK'))):
        for w in ws:
            accept_final(f'{g} {w}@{k}', 'строят, пинают мяч, скачут с крабом, несут бочку, стоят на коленях у развалин')
for k in (11, 12, 45):
    accept_final(f'wall vball@{k}', 'мяч катится в башню')
    accept_final(f'wall barrel@{k}', 'бочка проходит сквозь замок')
accept_final('wall tower_fall@12', 'верх башни съезжает в песок')
