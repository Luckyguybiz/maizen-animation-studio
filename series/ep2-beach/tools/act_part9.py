# The scenarist's action for part 9 (series/ep2-beach/script/action-parts.md, 25.11): the night hook, without words.
# Exec'd by part9.py before done(), in its names.
GOLD = [{'kind': 'spade_gold', 'hand': 'Right', 'scale': 0.09}]

# 1-3, after shot 2: from above Mikey asleep hugging his golden spade, three shadows creeping in at the edge; in single file
# on tiptoe they freeze like statues whenever Mikey stirs; close: the boss's hand reaches for the spade, a crab climbs out
# of the sand under it
with after(2):
    t = shot(2.0, {'MIK': actor(*MIK_B, 0, 'lying_back', 'closed', act=snore(0.0, 2.0), props=GOLD),
                   'BOSS': actor(*P(-9, -6), yaw_to(P(-9, -6), MIK_B), 'sneak', 'smug', act=[{'t': 0.0, 'walk': [list(P(-6.5, -4))], 'dur': 2.0}]),
                   'P1': actor(*P(-11, -8), yaw_to(P(-11, -8), MIK_B), 'sneak', 'smug', act=[{'t': 0.1, 'walk': [list(P(-8.5, -6))], 'dur': 1.9}])},
             cam('MIK', *top((X0 - 3, Z0 - 2), 13.0), 56), light=MOON)
    for k in (0.25, 0.75, 1.25, 1.7):   # (the standard, 26.11: a shot of action without a sound) their tiptoes in the sand
        cue(t + k, f'block/sand/sand{1 + int(k * 2)}', -16)
    t = shot(2.0, {'BOSS': actor(*P(-6.5, -4), yaw_to(P(-6.5, -4), MIK_B), 'sneak', 'smug', act=[{'t': 0.0, 'walk': [list(P(-4.5, -3))], 'dur': 0.7}, {'t': 0.8, 'pose': 'shocked_freeze'}, {'t': 1.5, 'pose': 'sneak'}]),
                   'P1': actor(*P(-8.5, -5.5), yaw_to(P(-8.5, -5.5), MIK_B), 'sneak', 'smug', act=[{'t': 0.05, 'walk': [list(P(-6.5, -4.5))], 'dur': 0.7}, {'t': 0.8, 'pose': 'scared_hands_up'}, {'t': 1.5, 'pose': 'sneak'}]),
                   'P2': actor(*P(-10.5, -7), yaw_to(P(-10.5, -7), MIK_B), 'sneak', 'smug', act=[{'t': 0.1, 'walk': [list(P(-8.5, -6))], 'dur': 0.7}, {'t': 0.8, 'pose': 'shocked_freeze'}, {'t': 1.5, 'pose': 'sneak'}]),
                   'MIK': actor(*MIK_B, 0, 'lying_back', 'closed', act=snore(0.0, 0.7) + [{'t': 0.75, 'turn': 20, 'dur': 0.3}] + snore(1.2, 0.8), props=GOLD)},
             cam('BOSS', [X0 - 4, 3.6, Z0 + 8], [X0 - 6, 2.6, Z0 - 4], 50), light=MOON)
    for k in (0.1, 0.4, 0.7):
        cue(t + k, 'note/bass', -10)

# 3, after shot 5 (the owner, 26.11, #273, #274: the crab came from nowhere, no attack, it vanished): the crab that
# scuttled in under the boss's reaching hand rears up snapping, then leaps at his face; in the next shot it hangs on his nose
with after(5):
    BH = P(-1.2, -2.8)
    C0 = (X0 - 2.2, Z0 - 2.0)          # beside Mikey's legs, under the boss's hand
    t = shot(1.6, {'BOSS': actor(*BH, 180, 'reach_table', 'smug', act=[{'t': 0.95, 'pose': 'jolt_startle', 'face': 'surprise'}]),
                   'MIK': actor(*MIK_B, 0, 'lying_back', 'closed', act=snore(0.0, 1.6), props=GOLD)},
             cam('BOSS', [X0 + 4.5, 3.2, Z0 - 1.0], [X0 - 1.0, 2.4, Z0 - 2.2], 46), light=MOON,
             props=critter(['crab_snap', 'crab'], C0, t0=0.0, t1=0.6, every=0.12, scale=CRAB, yaw=180)
             + critter(['crab_snap', 'crab'], [C0[0], 0.0, C0[1]], to=[BH[0], 4.4, BH[1] + 0.6], t0=0.6, t1=0.95, tm=0.6, dur=0.35, every=0.08, scale=CRAB, arc=1.2),
             fx=[{'type': 'crumbs', 't': 0.6, 'at': [C0[0], 0.3, C0[1]], 'tex': 'sand', 'count': 10}])
    cue(t + 0.2, 'mob/armadillo/step1', -8)
    cue(t + 0.6, 'entity/player/attack/sweep1', -8)

# 4, after shot 7: the three dart off in three directions, bump into each other and run off the same way
with after(7):
    # (the engine's bodies, 27.11: the boss and the first ran to the same point and stood one inside the other) they bump
    # in a row across the lens, 1.6 apart round the stars (seen end-on two read as one), and run off in that row
    t = shot(1.5, {'BOSS': actor(*P(-1.2, -2.8), 0, 'run_scared', 'cry', act=[{'t': 0.0, 'walk': [list(P(-4, -6)), list(P(-4.25, -4.05))], 'dur': 0.8, 'run': True}, {'t': 0.8, 'pose': 'flinch'}, {'t': 1.0, 'walk': [list(P(-14.25, -9.05))], 'dur': 0.5, 'run': True}], wear=nose_crab()),
                   'P1': actor(*P(-6.5, -6.0), 0, 'run_scared', 'cry', act=[{'t': 0.0, 'walk': [list(P(-6.95, -2.35))], 'dur': 0.8, 'run': True}, {'t': 0.8, 'pose': 'flinch'}, {'t': 1.0, 'walk': [list(P(-16.95, -7.35))], 'dur': 0.5, 'run': True}]),
                   'P2': actor(*P(0.5, -7.0), 0, 'run_scared', 'cry', act=[{'t': 0.0, 'walk': [list(P(-5.6, -3.2))], 'dur': 0.8, 'run': True}, {'t': 0.8, 'pose': 'flinch'}, {'t': 1.0, 'walk': [list(P(-15.6, -8.2))], 'dur': 0.5, 'run': True}]),
                   'MIK': actor(*MIK_B, 0, 'lying_back', 'closed', act=snore(0.0, 1.5), props=GOLD)},
             cam('BOSS', [X0 + 6, 6.0, Z0 + 6], [X0 - 6, 1.6, Z0 - 4], 54), light=MOON,
             fx=[{'type': 'crit', 't': 0.8, 'at': [P(-5.6, -3.2)[0], 4.0, P(-5.6, -3.2)[1]], 'count': 10}])
    cue(t + 0.8, 'damage/fallsmall', -4)
    for k in (0.2, 0.5, 1.1, 1.3):
        cue(t + k, f'block/sand/sand{1 + int(k * 7)}', -10)

# 5, after shot 9: Mikey smiles in his sleep and hugs his spade tighter; the crab sits down beside him like a guard
with after(9):
    t = shot(1.0, {'MIK': actor(*MIK_B, 0, 'lying_back', 'joy', act=snore(0.0, 1.0), props=GOLD)},
             cam('MIK', [X0 + 2.2, 2.6, Z0 + 4.0], [X0 + 0.6, 0.8, Z0 + 1.2], 40), light=MOON,
             props=critter(['crab', 'crab_snap'], [X0 + 1.8, Z0 + 0.4], t0=0.0, every=0.45, scale=CRAB, yaw=210))
for g in ('slide', 'wall', 'ground'):
    for k in (3, 4, 5, 11):
        for w in ('BOSS', 'P1', 'P2'):
            accept_final(f'{g} {w}@{k}', 'разбойники крадутся на цыпочках и сталкиваются')
accept_final('hand BOSS@11', 'краб вцепился главарю в нос')
for c in ('crab', 'crab_snap'):
    accept_final(f'wall {c}@8', 'краб прыгает главарю в лицо')
accept_final('wall BOSS@8', 'краб прыгает главарю в лицо и вцепляется в нос')
