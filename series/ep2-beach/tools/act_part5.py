# The scenarist's action for part 5 (series/ep2-beach/script/action-parts.md, 25.11): the three dirty tricks, without
# words. Exec'd by part45.py before the part's done(), in its names.
DIGW = {'kind': 'spade', 'hand': 'Right'}     # held as the game holds it
TOWER = (C1[0] + 2.2, C1[1] - 2.4)          # JJ's tower at the corner of his plot

# 1, after shot 5: they build in a beat, he throws sand with his shovel, she pats it down; thumbs up to each other
with after(5):
    t = shot(2.0, {'JJ': actor(*JJ_P, yaw_to(JJ_P, C1), 'dig', 'joy', act=[{'t': 0.1, 'pose': 'push_hands'}, {'t': 0.5, 'pose': 'dig'}, {'t': 0.9, 'pose': 'push_hands'}, {'t': 1.4, 'pose': 'hold_out_r'}], props=[dict(DIGW, t1=1.35)]),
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
             cam('P1', [K0[0] - 6.5, 3.8, K0[1] + 6.0], [K0[0] - 1.2, 2.4, K0[1] - 0.6], 48),   # (the sheet: only his legs) his smug face and his foot at the ball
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
             props=[prop('bucket', [TOWER[0], 0.6, TOWER[1]], to=[TOWER[0], 3.0, TOWER[1]], tm=1.2, dur=0.3, scale=0.035, t0=0.9, t1=1.6),   # (the sheet: at 1.0 it hung over the sand till lifted) upside down on the sand
                    prop('tower_fall', [TOWER[0], 0, TOWER[1]], scale=0.2, t0=1.25)])
    cue(t + 1.25, 'random/pop', -6)
    t = shot(1.5, {'JJ': actor(*JJ_P, yaw_to(JJ_P, C1), 'dig', 'joy', act=[{'t': 0.2, 'pose': 'push_hands'}, {'t': 0.8, 'pose': 'dig'}, {'t': 1.4, 'pose': 'push_hands'}])}, cam('JJ', [CR[0] + 3.5, 3.6, CR[1] + 4.5], [CR[0] - 0.4, 1.4, CR[1] - 0.6], 46),   # (the sheet: JJ's head was cut off) the crab and JJ above it
             props=[prop('sandpile1', [CR[0] - 0.5, 0, CR[1] - 0.6], scale=0.2)]
             + critter(['crab_step1', 'crab', 'crab_step2', 'crab'], [CR[0] - 0.8, CR[1] - 0.8], to=[CR[0] + 0.6, CR[1]], t0=0.0, every=0.11, tm=0.3, dur=1.0, scale=1 / 26, yaw=60))
    cue(t + 0.5, 'block/sand/sand1', -12)
    # (the owner, 26.11, #276: the crab came and went): low at his heel, the crab snapping right behind him; he pats
    # his tower, unaware
    HEEL = (JJ_P[0] + 1.6, JJ_P[1] + 1.7)
    t = shot(1.3, {'JJ': actor(*JJ_P, yaw_to(JJ_P, TOWER), 'dig', 'joy')},
             cam('JJ', [HEEL[0] + 2.6, 1.1, HEEL[1] + 2.8], [HEEL[0] - 0.4, 1.0, HEEL[1] - 0.6], 42),
             props=critter(['crab_snap', 'crab'], HEEL, t0=0.0, every=0.14, scale=1 / 18, yaw=200))
    cue(t + 0.3, 'mob/armadillo/step1', -10)

# 8, after shot 25: JJ hops round shaking his hand with the crab on it; Mikey covers his eyes; the sister knocks the crab off
# with her shovel and it flies off towards the boss
with after(25):
    HOP = (JJ_P[0] + 2, JJ_P[1] + 3)
    t = shot(2.0, {'JJ': actor(*HOP, 0, 'scared_hands_up', 'shout', act=[{'t': 0.0, 'walk': [[HOP[0] + 2, HOP[1] + 2], [HOP[0], HOP[1] + 4], [HOP[0] - 2, HOP[1] + 2]], 'dur': 1.3, 'run': True}] + [{'t': round(0.1 + k * 0.3, 2), 'lift': 0.5, 'dur': 0.25} for k in range(4)],
                               ),   # (the crab is on the boss's head by now: the manager, #208, #209) he hops on his sore foot
                   'SIS': actor(HOP[0] - 3.5, HOP[1] + 2.5, yaw_to((HOP[0] - 3.5, HOP[1] + 2.5), (HOP[0] - 2, HOP[1] + 2)), 'hands_hips', 'worry', act=[{'t': 1.3, 'pose': 'hold_out_r', 'face': 'joy'}]),
                   'MIK': actor(HOP[0] + 5, HOP[1] + 4, yaw_to((HOP[0] + 5, HOP[1] + 4), HOP), 'hands_cover_eyes', 'fear', act=[{'t': 1.2, 'pose': 'laugh_bend', 'face': 'laugh'}])},
             cam('JJ', [HOP[0], 4.8, HOP[1] + 13], [HOP[0], 3.0, HOP[1] + 2], 54), keep_hands=True)

# 9, after shot 29: the two who carry the barrel swing it back and thrust it forward like a ram, before their run
# (the owner, 26.11, #298: «не понятно что они вообще держат в руках»: two others lifted it up to their heads, in another
# place, and ran with it on top of a head like a hat. Now the boss and P1 where shot 36 brought it and shot 39 runs it
# off, B2, holding it between them at their hands as there; the lens before them, both faces and the barrel in the middle)
with after(29):
    _B2 = (C3[0] - 21, C3[1] - 6)                # = part45's B2: where the boss stands in shot 37 and starts the run of 39
    _BL = [_B2[0] + 1, 1.4, _B2[1] + 0.8]         # the barrel between the two, as at the end of 36 and the start of 39
    _GO = yaw_to(_B2, (C1[0] + 9, C1[1] - 4))     # the way of their run (shot 39)
    _SW = [{'t': 0.1, 'move': [0.8, 0.0], 'dur': 0.35}, {'t': 0.55, 'move': [-1.6, 0.0], 'dur': 0.3}]   # back, then the thrust
    t = shot(1.6, {'BOSS': actor(*_B2, _GO, 'carry_box', 'anger', act=_SW + [{'t': 0.55, 'face': 'shout'}]),
                   'P1': actor(_B2[0] + 2, _B2[1] + 1.6, _GO, 'carry_box', 'anger', act=list(_SW))},
             # (square to the line between the two, before them at three quarters: from before the boss he hid P1 and
             # the barrel)
             cam('BOSS', [_BL[0] - 0.625 * 9.5, 3.6, _BL[2] + 0.78 * 9.5], [_BL[0], 2.0, _BL[2]], 48),
             props=[prop('barrel', _BL, to=[_BL[0] + 0.8, _BL[1], _BL[2]], tm=0.1, dur=0.35, scale=0.6, t1=0.45),
                    prop('barrel', [_BL[0] + 0.8, _BL[1], _BL[2]], to=[_BL[0] - 0.8, _BL[1], _BL[2]], tm=0.55, dur=0.3, scale=0.6, t0=0.45)],
             fx=[{'type': 'splash', 't': 0.85, 'at': [_BL[0] - 0.8, 3.0, _BL[2]], 'count': 10}])   # (the sea water slops out of it at the thrust)
    cue(t + 0.55, 'mob/pillager/idle2', -6)
    cue(t + 0.85, 'liquid/splash', -10)

# 10, after shot 35: the barrel goes straight through the castle: blocks fly, a cloud of dust
with after(35):
    t = shot(2.0, {'JJ': actor(C1[0] - 7, C1[1] + 6, yaw_to((C1[0] - 7, C1[1] + 6), C1), 'stand_worried', 'fear', act=[{'t': 0.6, 'pose': 'scared_hands_up'}]), 'SIS': actor(C1[0] - 4.5, C1[1] + 7.5, yaw_to((C1[0] - 4.5, C1[1] + 7.5), C1), 'stand_worried', 'fear', act=[{'t': 0.65, 'pose': 'hands_to_face_shock'}])}, cam('JJ', [C1[0] + 12, 5.0, C1[1] + 12], [C1[0], 2.4, C1[1]], 52, shake=0.4, shake_t=0.6),
             # (the manager, #211: nobody could tell what went on; the castle was gone already): the empty barrel rolls
             # away over the puddle where the castle stood, the last of its water splashing out
             props=[castle('puddle', C1), prop('barrel', [C1[0] + 6, 1.2, C1[1] - 4], to=[C1[0] - 12, 1.2, C1[1] + 2], tm=0.1, dur=1.8, scale=0.6, spin=-540)],
             fx=[{'type': 'splash', 't': round(0.2 + k * 0.4, 2), 'at': [round(C1[0] + 6 - 18 * (0.1 + k * 0.4) / 1.8, 2), 0.4, round(C1[1] - 4 + 6 * (0.1 + k * 0.4) / 1.8, 2)], 'count': 10} for k in range(4)])
    cue(t + 0.3, 'item/bucket/empty1', -6)
    cue(t + 1.2, 'liquid/splash2', -8)

# 11, after shot 37: on the ruins a flag sinks slowly; JJ on his knees, his lip shaking; Mikey puts a hand on his shoulder
with after(37):
    K = (C1[0] - 2.5, C1[1] + 3.0)
    t = shot(1.5, {'JJ': actor(*K, yaw_to(K, C1), 'kneel_cry', 'sad'),
                   'MIK': actor(K[0] + 1.6, K[1] + 1.2, yaw_to((K[0] + 1.6, K[1] + 1.2), K), 'stand_worried', 'sad', act=[{'t': 0.5, 'pose': 'hold_out_r'}])},
             cam('JJ', *lens(K, C1, -6.0, 3.4, 2.0), 46),
             props=[castle('puddle', C1), prop('pile', [C1[0], 1.6, C1[1]], to=[C1[0] + 0.4, 0.0, C1[1] + 0.3], tm=0.1, dur=1.3, spin=40, scale=0.3)],
             fx=[fx('tears', 'JJ', 0.2, dur=1.2)])

for g in ('slide', 'wall', 'ground'):
    for k, ws in ((6, ('JJ', 'SIS')), (10, ('P1',)), (23, ('JJ',)), (33, ('JJ', 'SIS', 'MIK')), (38, ('BOSS', 'P1')), (48, ('JJ', 'MIK'))):
        for w in ws:
            accept_final(f'{g} {w}@{k}', 'строят, пинают мяч, скачут с крабом, несут бочку, стоят на коленях у развалин')
for k in (11, 12, 45):
    accept_final(f'wall vball@{k}', 'мяч катится в башню')
    accept_final(f'wall barrel@{k}', 'бочка проходит сквозь замок')
accept_final('wall tower_fall@12', 'верх башни съезжает в песок')

# (the engine's vanish, the tool vanish-fix.mjs, 27.11: the lines it left to the animator, looked at shot by shot)
accept_final('vanish SIS@20', 'сестра у самого объектива: в кадр попали бы одни её ноги без головы')
accept_final('vanish BOSS@54', 'главарь внизу у края кадра под парящей сестрой: в кадр попала бы одна его макушка')
accept_final('vanish BOSS@40', 'место главаря заняла стена замка: он за ней')
accept_final('vanish BOSS@42', 'место главаря заняла стена замка: он за ней')
accept_final('vanish P1@51', 'разбойник говорит за кадром, сестра смотрит на замок')

# (vanish-fix, 2nd run 27.11: what the tool would not put back, by its own reason)
accept_final('vanish JJ@17', 'у края кадра: была бы видна полоска тела')
accept_final('vanish JJ@40', 'у края кадра: была бы видна полоска тела')
accept_final('vanish BOSS@50', 'наполовину за сестрой')
