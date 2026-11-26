# The scenarist's action for part 3 (series/ep2-beach/script/action-parts.md, 25.11): how JJ is buried and given his
# muscles, without words. Exec'd by part3.py before done(), in its names.

# 1, after shot 2: the three race over the sand; the sister plants her shovel in the sand like a flag, JJ runs and drops on
# his back on the towel, arms wide
with after(2):
    F0 = P(-1, 16)
    # (the manager, #186: it did not look like a real run): sand flying from their heels
    t = shot(2.0, {'SIS': actor(*P(4, 14), yaw_to(P(4, 14), P(4.5, 3)), 'run_happy', 'joy', act=[{'t': 0.0, 'walk': [list(P(4.5, 3))], 'dur': 1.3, 'run': True}, {'t': 1.35, 'pose': 'hold_high'}]),
                   'JJ': actor(*P(0, 15), yaw_to(P(0, 15), JJ_BED), 'run_happy', 'joy', act=[{'t': 0.0, 'walk': [list(JJ_BED)], 'dur': 1.4, 'run': True}, {'t': 1.45, 'pose': 'lying_back', 'face': 'joy'}]),
                   'MIK': actor(*P(-4, 16), yaw_to(P(-4, 16), P(-4.5, 4)), 'run_happy', 'joy', act=[{'t': 0.0, 'walk': [list(P(-4.5, 4))], 'dur': 1.6, 'run': True}])},
             cam('JJ', E(9, 4.6, -4), E(0, 2.4, 6), 54),
             props=[prop('spade', E(5.2, 0, 2.6), scale=0.035, t0=1.4)],
             fx=[fx('dust', w, k, tex='sand') for w in ('SIS', 'JJ', 'MIK') for k in (0.2, 0.6, 1.0)])
    for k in (0.2, 0.6, 1.0, 1.4):
        cue(t + k, f'block/sand/sand{2 + int(k * 4)}', -10)
    cue(t + 1.45, 'block/sand/sand3', -6)

# 2-5, after shot 7: Mikey puts a finger to his lips and waves the sister over; she tiptoes up; he throws sand on JJ's legs
# with his shovel, three throws in a beat; her palms pat the heap into a chest; seen from above it grows in three goes
# until only JJ's head shows
MIK_D = P(-3.2, 0)
SIS_D = P(3.2, 0)
with after(7):
    t = shot(1.5, {'MIK': actor(*MIK_D, yaw_to(MIK_D, SIS_D), 'hand_to_mouth', 'smug', act=[{'t': 0.6, 'pose': 'wave_hi'}]),
                   'SIS': actor(*P(6.5, 4), yaw_to(P(6.5, 4), SIS_D), 'sneak', 'joy', act=[{'t': 0.4, 'walk': [list(SIS_D)], 'dur': 1.0}])},
             cam('MIK', E(-1.0, 4.2, 9.0), E(0.5, 2.6, 1.0), 52), keep_hands=True)
    t = shot(2.0, {'JJ': actor(*JJ_BED, 0, 'lying_back', 'closed', act=snore(0.0, 2.0)),
                   'MIK': actor(*MIK_D, yaw_to(MIK_D, JJ_MID), 'dig', 'smug', act=[{'t': 0.1, 'pose': 'push_hands'}, {'t': 0.45, 'pose': 'dig'},
                                                                                      {'t': 0.75, 'pose': 'push_hands'}, {'t': 1.1, 'pose': 'dig'},
                                                                                      {'t': 1.4, 'pose': 'push_hands'}], props=[DIG('spade')])},
             cam('MIK', E(-3.0, 4.0, -7.5), E(-1.5, 1.6, -0.5), 48),
             props=mound_grows(0.2, 1.8, 0.14, 0.155, 3),   # (the manager, #183: the sand jumped between shots) on from the heap the shot before
             fx=[fx('crumbs', 'MIK', k, tex='sand') for k in (0.45, 1.1, 1.75)])
    for k in (0.45, 1.1, 1.75):
        cue(t + k, f'block/sand/sand{5 + int(k * 2)}', -5)
    t = shot(1.5, {'SIS': actor(*SIS_D, yaw_to(SIS_D, JJ_MID), 'dig', 'joy', act=[{'t': 0.1, 'pose': 'push_hands'}, {'t': 0.6, 'pose': 'dig'}, {'t': 1.0, 'pose': 'push_hands'}]),
                   'JJ': actor(*JJ_BED, 0, 'lying_back', 'closed', act=snore(0.0, 1.5))},
             cam('SIS', E(7.5, 5.4, -5.5), E(1.0, 2.2, -0.6), 46), back=True,   # (the sheet: her head was cut off) higher
             props=[dict(MOUND, scale=0.16)], fx=[fx('crumbs', 'SIS', 0.6, tex='sand'), fx('crumbs', 'SIS', 1.0, tex='sand')])
    cue(t + 0.6, 'block/sand/sand6', -5)
    cue(t + 1.0, 'block/sand/sand7', -5)
    t = shot(2.0, {'JJ': actor(*JJ_BED, 0, 'lying_back', 'closed', act=snore(0.0, 2.0))},
             cam('JJ', *top((X0, Z0 - 0.5), 11.0), 46),
             props=[dict(MOUND, scale=0.16, t1=0.6), dict(MOUND, scale=0.17, t0=0.6, t1=1.3), dict(MOUND, scale=0.18, t0=1.3)],   # (#183) the heap grows on to where the next shot takes it up
             fx=[fx('poof', 'JJ', 0.6, color=[230, 215, 160]), fx('poof', 'JJ', 1.3, color=[230, 215, 160])])
    for k in (0.0, 0.6, 1.3):
        cue(t + k, 'random/pop', -7)

# 6, after shot 10: Mikey draws the six-pack with a finger on the sand body, dots a belly button, compares it to his arm
with after(10):
    t = shot(1.5, {'MIK': actor(*P(-2.6, -1), yaw_to(P(-2.6, -1), P(0, -1)), 'reach_table', 'smug', act=[{'t': 0.9, 'pose': 'proud_chest_out'}]),
                   'JJ': actor(*JJ_BED, 0, 'lying_back', 'closed', act=snore(0.0, 1.5))},
             cam('MIK', E(2.5, 5.6, -7.2), E(-1.0, 2.2, -1.0), 48), props=[BODY],   # (the sheet: his head was cut off) higher and further
             fx=[fx('crumbs', 'MIK', 0.2, tex='sand'), fx('crumbs', 'MIK', 0.5, tex='sand'), fx('sparkles', 'MIK', 0.95)])
    cue(t + 0.2, 'block/sand/sand2', -10)
    cue(t + 0.95, 'note/pling', -8)

# 7, after shot 16: JJ wakes, looks down at his «muscles», tries to get up: the sand cracks
with after(16):
    t = shot(1.5, {'JJ': actor(*JJ_BED, 0, 'lying_back', 'surprise', act=[{'t': 0.2, 'face': 'joy'}, {'t': 0.8, 'lift': 0.25, 'dur': 0.3}])},
             cam('JJ', E(2.0, 3.8, -6.0), E(0, 1.0, 0.5), 44), props=[dict(BODY, t1=0.9), dict(MOUND, t0=0.9)],
             fx=[fx('crumbs', 'JJ', 0.9, tex='sand'), fx('poof', 'JJ', 0.9, color=[230, 215, 160])])
    cue(t + 0.9, 'block/sand/sand8', -4)

for g in ('wall', 'ground', 'slide'):
    for k in (3, 10, 11, 12, 16, 23):
        for w in ('JJ', 'MIK', 'SIS'):
            accept_final(f'{g} {w}@{k}', 'JJ закопан в песок, Майки и сестра у самой кучи, бегут и падают на полотенце')
accept_final('hand MIK@9', 'Майки прикладывает палец к губам: тише')
accept_final('hand JJ@23', 'JJ под песчаным телом, оно у подбородка')
