# the shots of part 3 (storyboard.md, 26-48), read by make-part3.py; every shot says why its angle is not dull
# the spot: the pink towel between the red and the yellow umbrella (blocks -38..-37, -4..-2); the sea north
X0, Z0 = -93.75, -7.5


def P(dx, dz):
    """a point beside the towel, studs"""
    return (X0 + dx, Z0 + dz)


def E(dx, y, dz):
    return [X0 + dx, y, Z0 + dz]


def busy(a, b, t0, t1, step=0.5, face=None):
    """the engine's rule against a body standing idle (more than about 1.5 s with nothing to do): two poses in turn
    from t0 to t1, every `step` seconds (digging is a dig and a look down, laughing a bend and a straightening)"""
    out, t, k = [], t0, 0
    while t < t1 - 0.05:
        e = {'t': round(t, 2), 'pose': a if k % 2 == 0 else b}
        if face and k == 0:
            e['face'] = face
        out.append(e)
        t += step; k += 1
    return out


def snore(t0, dur):
    return [{'t': t0, 'do': 'snore', 'ddur': dur}]


JJ_BED = P(0, 0)
SIS_AT = P(5.5, 1.5)
MIK_AT = P(-5.5, 1.5)

# 26. establishing, from high over the dunes: umbrellas in a row, the sea and the pier behind, the three walking to
# their towel; a slow drift (the reference opens a place wide and high, then cuts in)
shot(3.0, {
    'JJ': actor(*P(0, 10), 0, 'stand_smile', 'joy', act=[{'t': 0.0, 'walk': [list(P(0, 3))], 'dur': 2.8}]),
    'SIS': actor(*P(3, 11), 0, 'stand_smile', 'joy', act=[{'t': 0.1, 'walk': [list(P(4, 4))], 'dur': 2.8}]),
    'MIK': actor(*P(-3, 11), 0, 'stand_smile', 'joy', act=[{'t': 0.0, 'walk': [list(P(-4, 4))], 'dur': 2.8}]),
}, cam('JJ', E(4, 5.0, 24), E(0, 3.0, 2), 46, move='push', amt=0.15), establish=True)

# 27. low, the sea behind her: the sister plants the umbrella and puts her hands on her hips (a low angle: her beat)
t = shot(2.4, {
    'SIS': actor(*SIS_AT, 160, 'stand_smile', 'joy', act=[{'t': 0.15, 'pose': 'umbrella_up'}, {'t': 1.4, 'pose': 'hands_hips'}]),
}, cam('SIS', E(9.0, 4.6, 8.5), E(5.5, 3.8, 1.5), 44, move='push', amt=0.12),
    fx=[fx('emote', 'SIS', 1.4, icon='like', dur=0.9)])
cue(t + 0.3, 'random/pop', -6)

# 28. from above, JJ falls back onto the towel, arms out: the towel's pink fills the frame
t = shot(2.2, {
    'JJ': actor(*JJ_BED, 0, 'stand_smile', 'joy', act=[{'t': 0.35, 'pose': 'lying_back', 'face': 'closed'}] + snore(0.9, 1.3)),
}, cam('JJ', E(6.5, 4.6, 6.5), E(0, 1.6, 0), 46))

# 29-31. Mikey eats, over his shoulder to JJ asleep (a slice in his hand is a prop to come)
t = shot(2.0, {
    'MIK': actor(*MIK_AT, 70, 'stand_smile', 'joy', act=busy('eat_bite', 'stand_smile', 0.2, 2.0, 0.45)),
    'JJ': actor(*JJ_BED, 0, 'lying_back', 'closed', act=snore(0.0, 2.0)),
}, cam('MIK', E(-8.5, 4.8, 4.5), E(-4.0, 3.6, 0.5), 44),
    fx=[fx('eat', 'MIK', 0.3), fx('hearts', 'MIK', 0.9)])
cue(t + 0.35, 'random/pop', -6)

# 32. JJ asleep, his face from straight above, close: snoring
t = shot(1.8, {
    'JJ': actor(*JJ_BED, 0, 'lying_back', 'closed', act=[{'t': 0.0, 'do': 'snore', 'ddur': 1.8}]),
}, cam('JJ', E(3.0, 3.6, 5.5), E(0, 0.8, 1.0), 42))

# 33. Mikey's idea, close from a little below, a push in
t = shot(1.8, {
    'MIK': actor(*MIK_AT, 150, 'stand_smile', 'joy', act=busy('evil_rub_hands', 'head_tilt_curious', 0.25, 1.8, 0.6, face='smug')),
}, cam('MIK', E(-3.5, 4.6, 7.5), E(-5.5, 4.3, 1.5), 40, move='push', amt=0.2),
    fx=[fx('emote', 'MIK', 0.2, icon='idea', dur=1.2)])
cue(t + 0.2, 'note/pling', -5)

# 34. top-down: Mikey digs beside the sleeper, sand flies (a gag from above reads at a glance)
t = shot(2.6, {
    'JJ': actor(*JJ_BED, 0, 'lying_back', 'closed', act=[{'t': 0.0, 'do': 'snore', 'ddur': 2.6}]),
    'MIK': actor(*P(-3.2, 0), 90, 'dig', 'joy', act=busy('dig', 'look_down', 0.0, 2.6, 0.4)),
}, cam('MIK', E(-1.4, 10.0, 0.6), E(-1.4, 0, 0), 46),
    fx=[fx('crumbs', 'MIK', 0.2, tex='sand'), fx('crumbs', 'MIK', 1.0, tex='sand'), fx('crumbs', 'MIK', 1.8, tex='sand')])
for k in (0.2, 1.0, 1.8):
    cue(t + k, 'step/gravel1', -6)

# 35. low across the sand, the sea and the pier behind: the sister joins in, both bury him, giggling
t = shot(2.8, {
    'JJ': actor(*JJ_BED, 0, 'lying_back', 'closed', act=[{'t': 0.0, 'do': 'snore', 'ddur': 2.8}]),
    'MIK': actor(*P(-3.2, 0), 90, 'dig', 'laugh', act=busy('dig', 'look_down', 0.0, 2.8, 0.4)),
    'SIS': actor(*P(3.2, 0), -90, 'dig', 'laugh', act=busy('look_down', 'dig', 0.1, 2.8, 0.45)),
}, cam('SIS', E(-0.5, 4.2, -10.0), E(0, 1.6, 0.5), 48, move='push', amt=0.1),
    fx=[fx('crumbs', 'MIK', 0.3, tex='sand'), fx('crumbs', 'SIS', 0.8, tex='sand'), fx('crumbs', 'MIK', 1.6, tex='sand'), fx('crumbs', 'SIS', 2.2, tex='sand')])
cue(t + 0.4, 'step/gravel2', -6)
cue(t + 1.2, 'step/gravel3', -6)

# 37. two shot at eye level, the sea behind: she bends laughing, Mikey pumps his fist
t = shot(1.8, {
    'SIS': actor(*P(3.0, 2.5), 200, 'laugh_bend', 'laugh', act=busy('laugh_bend', 'stand_smile', 0.0, 1.8, 0.4)),
    'MIK': actor(*P(-3.0, 2.5), 160, 'fist_pump', 'laugh', act=busy('fist_pump', 'arms_up', 0.0, 1.8, 0.45)),
}, cam('SIS', E(0, 4.4, 10.5), E(0, 3.8, 2.0), 42))

# 39. extreme close on the sleeper's face from above, a jolt: he sneezes (the gull of 38 is a prop to come)
t = shot(1.4, {
    'JJ': actor(*JJ_BED, 0, 'lying_back', 'closed', act=snore(0.0, 0.6) + [{'t': 0.6, 'face': 'surprise', 'cycle': 'shake', 'cdur': 0.5, 'hz': 3.0}]),
}, cam('JJ', E(-2.5, 3.4, 5.5), E(0, 0.8, 1.0), 40, shake=0.3, shake_t=0.65))

# 41. his eyes open: from above at an angle
t = shot(1.8, {
    'JJ': actor(*JJ_BED, 0, 'lying_back', 'surprise', act=[{'t': 0.2, 'cycle': 'shake', 'cdur': 1.4, 'hz': 0.8}]),
}, cam('JJ', E(0.8, 6.8, 3.6), E(0, 0.5, 1.4), 42),
    fx=[fx('emote', 'JJ', 0.3, icon='question', dur=1.2)])

# 44. he springs up into the lens, angry, sand bursting off him: a low angle
t = shot(1.8, {
    'JJ': actor(*JJ_BED, 180, 'lying_back', 'anger', act=[{'t': 0.15, 'pose': 'jump_joy', 'lift': 0.9}, {'t': 0.9, 'pose': 'angry_fists'}]),
}, cam('JJ', E(0, 4.4, 9.5), E(0, 3.6, 0), 46, shake=0.3, shake_t=0.25),
    fx=[fx('dust', 'JJ', 0.2, tex='sand'), fx('angry', 'JJ', 0.9)])
cue(t + 0.2, 'step/gravel4', -4)

# 45. the chase: tracking from the side along the waterline, both running west, the sea filling the back
t = shot(2.4, {
    'MIK': actor(*P(-6, -10), -90, 'run_scared', 'laugh', act=[{'t': 0.0, 'walk': [list(P(-26, -10))], 'dur': 2.3, 'run': True}]),
    'JJ': actor(*P(1, -7), -90, 'angry_fists', 'anger', act=[{'t': 0.1, 'walk': [list(P(-19, -7))], 'dur': 2.3, 'run': True}]),
}, cam('JJ', E(-34, 4.4, -8.5), E(-14, 3.6, -10), 30, move='pull', amt=0.2))
cue(t + 0.1, 'step/gravel1', -8)

# 46. Mikey trips and falls on his face, low at the sand
t = shot(1.4, {
    'MIK': actor(*P(-26, -10), -90, 'run_scared', 'laugh', act=[{'t': 0.25, 'pose': 'fall_forward', 'face': 'dizzy'}]),
}, cam('MIK', E(-31, 1.6, -5.5), E(-26, 1.6, -10), 44, shake=0.25, shake_t=0.4),
    fx=[fx('dust', 'MIK', 0.4, tex='sand'), fx('dizzy', 'MIK', 0.55, dur=0.8)])
cue(t + 0.4, 'damage/fallsmall', -6)

# 48. over Mikey on the sand: JJ points and laughs, the sister behind him laughs too
t = shot(2.0, {
    'MIK': actor(*P(-26, -10), -90, 'fall_forward', 'dizzy', act=[{'t': 0.0, 'cycle': 'shake', 'cdur': 2.0, 'hz': 0.9}]),
    'JJ': actor(*P(-20, -10), -90, 'point_laugh', 'laugh', act=busy('point_laugh', 'laugh_bend', 0.0, 2.0, 0.5)),
    'SIS': actor(*P(-17, -7), -110, 'laugh_bend', 'laugh', act=busy('laugh_bend', 'stand_smile', 0.15, 2.0, 0.45)),
}, cam('JJ', E(-26.5, 4.4, -1.5), E(-19.5, 3.4, -9.0), 46))
