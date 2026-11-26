# The scenarist's action for part 8s (series/ep2-beach/script/action-parts.md, 25.11): the watermelon stand, without
# words. Exec'd by part4m8s.py before the part's done(), in its names.

# 1, after shot 4: the seller pushes three slices along the counter; JJ bites, juice flying, his eyes shut
with after(4):
    t = shot(1.5, {'HOST': actor(*SELLER, yaw_to(SELLER, JJ_A), 'reach_table', 'joy', act=[{'t': 0.6, 'pose': 'open_palms_explain'}]),
                   'JJ': actor(*JJ_A, yaw_to(JJ_A, SELLER), 'stand_smile', 'joy', act=[{'t': 0.7, 'pose': 'eat_bite', 'face': 'closed'}])},
             cam('JJ', *lens(JJ_A, SELLER, 5.5, 4.4, -1.5), 46),
             props=[prop('slice', [SX + dx, 3.0, SZ - 3.6], to=[SX + dx - 1.2, 3.0, SZ - 4.6], tm=0.1, dur=0.5, scale=0.035) for dx in (-1.6, 0.0, 1.6)],
             fx=[fx('eat', 'JJ', 0.75), fx('splash', 'JJ', 0.8, count=6)])
    cue(t + 0.1, 'random/click', -8)
    cue(t + 0.75, 'random/eat1', -4)

# 2, after shot 8: Mikey runs over the sand with his duck on his shoulder, belly-flops onto the water and paddles after the
# chicken with both hands
with after(7):   # (the sheet, 26.11: it came after he was already swimming) the run and the flop before he paddles
    R0 = (WX, -14.0)
    t = shot(2.5, {'MIKF': actor(*R0, 180, 'run_happy', 'anger', act=[{'t': 0.0, 'walk': [[WX, -30.0]], 'dur': 1.2, 'run': True}, {'t': 1.25, 'pose': 'swim_a', 'lift': 0.5, 'dur': 0.4},
                                                                     {'t': 1.65, 'move': [0.0, -5.0], 'dur': 0.85}] + [{'t': round(1.7 + k * 0.25, 2), 'pose': 'swim_b' if k % 2 else 'swim_a'} for k in range(3)],
                                 wear=[{'kind': 'duckring', 'part': 'Torso', 'at': [0, -0.45, 0], 'scale': 0.09, 'turn': [0, 0, 0]}])},
             cam('MIKF', [WX + 9, 4.5, -21.0], [WX, 1.2, -24.0], 56),   # (the check, 26.11: from high behind he came in big at the lens, ran over the rock and hid behind it) from his east side (the rock beyond him): the run, the flop into the water   # (the sheet: the rocks hid him once he was in the water) high, down his way
             fx=[{'type': 'splash', 't': 1.6, 'at': [WX, SEA_Y + 0.2, -31.0], 'count': 24}] + [fx('splash', 'MIKF', round(1.9 + k * 0.25, 2)) for k in range(3)])
    for k in (0.2, 0.5, 0.8, 1.1):
        cue(t + k, f'block/sand/sand{1 + int(k * 4)}', -10)
    cue(t + 1.6, 'liquid/splash', -4)
for g in ('slide', 'wall', 'ground'):
    accept_final(f'{g} MIKF@9', 'Майки бежит в море и плюхается на воду в уточке')
accept_final('wall HOST@5', 'ведущий тянется через прилавок с дольками')
accept_final('sight MIKF@9', 'Майки пробегает мимо столбика')
accept_final('hand MIKF@9', 'Майки гребёт руками')
