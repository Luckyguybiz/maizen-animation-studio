# The scenarist's action for part 8s (series/ep2-beach/script/action-parts.md, 25.11): the watermelon stand, without
# words. Exec'd by part4m8s.py before the part's done(), in its names.

# 1, after shot 4: the seller pushes three slices along the counter; JJ bites, juice flying, his eyes shut
with after(4):
    t = shot(1.5, {'HOST': actor(*SELLER, yaw_to(SELLER, JJ_A), 'reach_table', 'joy', act=[{'t': 0.6, 'pose': 'open_palms_explain'}]),
                   'JJ': actor(*JJ_A, yaw_to(JJ_A, SELLER), 'stand_smile', 'joy', act=[{'t': 0.7, 'pose': 'eat_bite', 'face': 'closed'}])},
             cam('JJ', *lens(JJ_A, SELLER, 5.5, 4.4, -1.5), 46),
             # (the sheet's «висит в воздухе», 26.11: pushed to SZ - 4.6 they left the counter, which ends at z 10, and hung
             # over the sand; behind the lens here, but pushed along it they stay on its top)
             props=[prop('slice', [SX + dx, 3.0, SZ - 3.6], to=[SX + dx - 1.2, 3.0, SZ - 3.7], tm=0.1, dur=0.5, scale=0.035) for dx in (-1.6, 0.0, 1.6)],
             fx=[fx('eat', 'JJ', 0.75), fx('splash', 'JJ', 0.8, count=6)])
    cue(t + 0.1, 'random/click', -8)
    cue(t + 0.75, 'random/eat1', -4)

# 2, after shot 8: Mikey runs over the sand with his duck on his shoulder, belly-flops onto the water and paddles after the
# chicken with both hands
with after(7):   # (the sheet, 26.11: it came after he was already swimming) the run and the flop before he paddles
    # (the owner, 26.11, #303: «висит над водой»: he ran on over the sea, flopped onto its top and paddled lying on it, the
    # engine's sea being solid blocks at its top; a body cannot go down inside a shot. Now he runs over the sand to the
    # edge of the water (the sea begins at z -20.5 on his lane) and leaps belly first into it: the shot ends as he comes
    # down in a burst of spray, and the next shot has him in the water to the waist, paddling)
    R0 = (WX, -14.0)
    t = shot(1.4, {'MIKF': actor(*R0, 180, 'run_happy', 'anger', act=[{'t': 0.0, 'walk': [[WX, -19.5]], 'dur': 0.75, 'run': True},
                                                                     {'t': 0.8, 'pose': 'swim_a', 'lift': 1.0, 'dur': 0.55}, {'t': 0.8, 'move': [0.0, -4.0], 'dur': 0.55}],
                                 wear=[{'kind': 'duckring', 'part': 'Torso', 'at': [0, -0.45, 0], 'scale': 0.09, 'turn': [0, 0, 0]}])},
             cam('MIKF', [WX + 9, 4.5, -21.0], [WX, 1.2, -22.0], 56),   # from his east side: the run and the leap into the water
             fx=[{'type': 'splash', 't': 1.3, 'at': [WX, SEA_Y + 0.2, -23.5], 'count': 30}, {'type': 'splash', 't': 1.35, 'at': [WX, SEA_Y + 0.2, -23.5], 'count': 16}])
    for k in (0.15, 0.4, 0.65):
        cue(t + k, f'block/sand/sand{1 + int(k * 4)}', -10)
    cue(t + 1.3, 'liquid/splash', -4)
accept_final('slide MIKF@9', 'Майки бежит по песку к воде')
accept_final('wall HOST@5', 'ведущий тянется через прилавок с дольками')
accept_final('sight MIKF@9', 'Майки пробегает мимо столбика')
accept_final('hand MIKF@9', 'Майки прыгает в воду руками вперёд: рука на миг перед лицом')

# (the engine's vanish, the tool vanish-fix.mjs, 27.11: the lines it left to the animator, looked at shot by shot)
accept_final('vanish HOST@4', 'место ведущего у стены навеса: он за ней')
accept_final('vanish MIK@8', 'Майки уже убежал за кадр, сестра смеётся ему вслед')

# (vanish-fix, 2nd run 27.11: what the tool would not put back, by its own reason)
accept_final('vanish JJ@2', 'наполовину за сестрой')
accept_final('vanish SIS@6', 'наполовину за Майки')
