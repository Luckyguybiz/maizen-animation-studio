"""Part 3 of the second video (storyboard.md, shots 26-55): the quiet beach. JJ falls asleep on the towel, Mikey and the
sister bury him and build a strong sand body over him, a gull lands on his nose, he wakes, flexes, the sand cracks, he
chases Mikey; the festival's host comes with a megaphone and a sign: a sandcastle contest.

Rules of the reference (its beach part, 36 shots): eye level, front or 3/4, medium; one top-down for the gag with the
sleeper; in every shot an action, a gag or a reaction; nobody stands idle (the engine's idle and pause).
"""
from ep2lib import *

part('part3')
X0, Z0 = TOWEL


def P(dx, dz):
    return (X0 + dx, Z0 + dz)


def E(dx, y, dz):
    return [X0 + dx, y, Z0 + dz]


JJ_BED = P(0, 0)
SIS_AT = P(5.5, 1.5)
MIK_AT = P(-5.5, 1.5)
HEAD = E(0, 0.6, 2.0)                  # JJ's head lying on the towel (his feet to the sea)
MOUND = prop('mound', E(0, 0.35, -0.9), scale=0.32)
BODY = prop('sandbody', E(0, 0.35, -0.9), scale=0.26)
MELON = prop('slice', E(-4.2, 0, 3.8), scale=0.35)

# 26. the three walk to their towel from the dunes, the sea and the umbrellas ahead of them
t = shot(3.0, {
    'JJ': actor(*P(0, 10), 0, 'stand_smile', 'joy', act=[{'t': 0.0, 'walk': [list(P(0, 3))], 'dur': 2.8}]),
    'SIS': actor(*P(3, 11), 0, 'stand_smile', 'joy', act=[{'t': 0.1, 'walk': [list(P(4, 4))], 'dur': 2.8}]),
    'MIK': actor(*P(-3, 11), 0, 'stand_smile', 'joy', act=[{'t': 0.0, 'walk': [list(P(-4, 4))], 'dur': 2.8}]),
}, cam('JJ', E(4, 5.0, 24), E(0, 3.0, 2), 46, move='push', amt=0.15), establish=True)
cue(t, 'ambient/underwater/additions/bubbles2', -20)
for k in (0.2, 0.7, 1.2, 1.7, 2.2):
    cue(t + k, f'block/sand/sand{1 + int(k * 4) % 6}', -12)
say(t + 0.5, 'MIK', 'Beach day, baby!', 1.4)

# 27. the sister plants the umbrella, hands on hips
t = shot(2.2, {
    'SIS': actor(*SIS_AT, 160, 'stand_smile', 'joy', act=[{'t': 0.0, 'pose': 'umbrella_up'}, {'t': 1.0, 'pose': 'hands_hips'}, {'t': 1.6, 'pose': 'stand_smile'}]),
}, cam('SIS', E(9.0, 4.6, 8.5), E(5.5, 3.8, 1.5), 44, move='push', amt=0.12),
    fx=[fx('emote', 'SIS', 1.0, icon='like', dur=0.9)])
cue(t + 0.2, 'random/pop', -6)
say(t + 0.05, 'SIS', 'Perfect spot!', 1.0)

# 28. JJ falls back onto the towel with a sigh
t = shot(2.0, {
    'JJ': actor(*JJ_BED, 0, 'stand_smile', 'joy', act=[{'t': 0.1, 'pose': 'lying_back', 'face': 'closed'}] + snore(0.8, 1.2)),
}, cam('JJ', E(6.5, 4.6, 6.5), E(0, 1.6, 0), 46))
say(t + 0.05, 'JJ', 'Aaah... so relaxing...', 1.4)
cue(t + 0.2, 'block/sand/sand3', -6)

# 29-31. Mikey eats watermelon by the sleeper, spits the pips (the slice is a melon block beside him)
t = shot(2.2, {
    'MIK': actor(*MIK_AT, 70, 'stand_smile', 'joy', act=busy('eat_bite', 'stand_smile', 0.1, 2.2, 0.4)),
    'JJ': actor(*JJ_BED, 0, 'lying_back', 'closed', act=snore(0.0, 2.2)),
}, cam('MIK', E(-8.5, 4.8, 4.5), E(-4.0, 3.6, 0.5), 44),
    props=[MELON], fx=[fx('eat', 'MIK', 0.1), fx('eat', 'MIK', 0.9), fx('hearts', 'MIK', 1.5)])
for k in (0.15, 0.55, 0.95):
    cue(t + k, f'random/eat{1 + int(k * 3) % 3}', -6)

# 32. JJ asleep, snoring
t = shot(1.6, {
    'JJ': actor(*JJ_BED, 0, 'lying_back', 'closed', act=snore(0.0, 1.6)),
}, cam('JJ', E(3.0, 3.6, 5.5), E(0, 0.8, 1.0), 42))

# 33. Mikey's idea: he rubs his hands
t = shot(1.6, {
    'MIK': actor(*MIK_AT, 150, 'stand_smile', 'joy', act=busy('evil_rub_hands', 'head_tilt_curious', 0.1, 1.6, 0.5, face='smug')),
}, cam('MIK', E(-3.5, 4.6, 7.5), E(-5.5, 4.3, 1.5), 40, move='push', amt=0.2),
    fx=[fx('emote', 'MIK', 0.1, icon='idea', dur=1.2)])
cue(t + 0.1, 'note/pling', -5)
say(t + 0.3, 'MIK', 'Hehehe...', 1.0)

# 34. top-down: Mikey digs beside the sleeper, sand flies
t = shot(2.4, {
    'JJ': actor(*JJ_BED, 0, 'lying_back', 'closed', act=snore(0.0, 2.4)),
    'MIK': actor(*P(-3.2, 0), 90, 'dig', 'joy', act=busy('dig', 'look_down', 0.0, 2.4, 0.4)),
}, cam('MIK', E(-1.4, 10.0, 0.6), E(-1.4, 0, 0), 46),
    fx=[fx('crumbs', 'MIK', k, tex='sand') for k in (0.0, 0.8, 1.6)])
for k in (0.0, 0.8, 1.6):
    cue(t + k, f'block/sand/sand{4 + int(k)}', -5)

# 35. the sister joins in; the mound grows over him
t = shot(2.6, {
    'JJ': actor(*JJ_BED, 0, 'lying_back', 'closed', act=snore(0.0, 2.6)),
    'MIK': actor(*P(-3.2, 0), 90, 'dig', 'laugh', act=busy('dig', 'look_down', 0.0, 2.6, 0.4)),
    'SIS': actor(*P(3.2, 0), -90, 'dig', 'laugh', act=busy('look_down', 'dig', 0.1, 2.6, 0.45)),
}, cam('SIS', E(-0.5, 4.2, -10.0), E(0, 1.6, 0.5), 48, move='push', amt=0.1),
    props=[dict(MOUND, t0=1.0)],
    fx=[fx('crumbs', 'MIK', 0.3, tex='sand'), fx('crumbs', 'SIS', 0.8, tex='sand'), fx('crumbs', 'MIK', 1.6, tex='sand'), fx('crumbs', 'SIS', 2.2, tex='sand')])
for k in (0.3, 0.8, 1.6, 2.2):
    cue(t + k, f'block/sand/sand{2 + int(k * 2)}', -6)
say(t + 1.2, 'SIS', 'Shhh! Hihihi...', 1.2)

# 36. from above, Mikey pats a strong sand body onto the mound
t = shot(2.4, {
    'JJ': actor(*JJ_BED, 0, 'lying_back', 'closed', act=snore(0.0, 2.4)),
    'MIK': actor(*P(-4.6, -1), 90, 'dig', 'smug', act=busy('push_hands', 'dig', 0.0, 2.4, 0.35)),
}, cam('MIK', E(1.5, 9.0, 3.5), E(0, 0, -1.0), 46),
    props=[dict(MOUND, t1=1.0), dict(BODY, t0=1.0)],
    fx=[fx('crumbs', 'MIK', 0.2, tex='sand'), fx('poof', 'MIK', 1.0)])
cue(t + 0.2, 'block/sand/sand7', -5)
cue(t + 1.0, 'random/pop', -4)

# 37. she bends laughing, Mikey pumps his fist
t = shot(1.8, {
    'SIS': actor(*P(3.0, 2.5), 200, 'laugh_bend', 'laugh', act=busy('laugh_bend', 'stand_smile', 0.0, 1.8, 0.4)),
    'MIK': actor(*P(-3.0, 2.5), 160, 'fist_pump', 'laugh', act=busy('fist_pump', 'arms_up', 0.0, 1.8, 0.45)),
}, cam('SIS', E(0, 4.4, 10.5), E(0, 3.8, 2.0), 42), props=[BODY])
say(t + 0.1, 'MIK', 'Look at those muscles!', 1.4)

# 38. a gull glides down onto JJ's nose
t = shot(1.8, {
    'JJ': actor(*JJ_BED, 0, 'lying_back', 'closed', act=snore(0.0, 1.8)),
}, cam('JJ', E(3.5, 3.4, 6.0), E(0, 0.8, 1.2), 42),
    props=[BODY, prop('gull', E(10, 8, -6), to=E(0.8, 1.6, 0.2), tm=0.0, dur=1.3, scale=0.3, spin=200, arc=2)])
cue(t + 0.4, 'mob/parrot/idle1', -6)

# 39. he wrinkles his nose and sneezes
t = shot(1.3, {
    'JJ': actor(*JJ_BED, 0, 'lying_back', 'closed', act=snore(0.0, 0.6) + [{'t': 0.6, 'face': 'surprise', 'cycle': 'shake', 'cdur': 0.5, 'hz': 3.0}]),
}, cam('JJ', E(-2.5, 3.4, 5.5), E(0, 0.8, 1.0), 40, shake=0.3, shake_t=0.65),
    props=[BODY, prop('gull', E(0.8, 1.6, 0.2), scale=0.3)])
say(t + 0.55, 'JJ', 'Ah... ah... ACHOO!', 0.75)

# 40. the gull flaps off
t = shot(1.2, {
    'JJ': actor(*JJ_BED, 0, 'lying_back', 'surprise', act=shake(0.0, 1.2, 1.2)),
}, cam('JJ', E(5.5, 5.0, 6.0), E(0, 1.5, 0), 46),
    props=[BODY, prop('gull', E(0.8, 1.6, 0.2), to=E(-12, 12, -8), tm=0.0, dur=1.1, scale=0.3, arc=2)])
cue(t, 'mob/parrot/idle2', -6)

# 41. his eyes open: what?
t = shot(1.6, {
    'JJ': actor(*JJ_BED, 0, 'lying_back', 'surprise', act=shake(0.2, 1.3, 0.8)),
}, cam('JJ', E(0.8, 6.8, 3.6), E(0, 0.5, 1.4), 42), props=[BODY],
    fx=[fx('emote', 'JJ', 0.2, icon='question', dur=1.2)])
say(t + 0.2, 'JJ', 'Huh?', 0.6)

# 42. he sees his new body: he likes it
t = shot(1.8, {
    'JJ': actor(*JJ_BED, 0, 'lying_back', 'joy', act=shake(0.2, 1.5, 0.7)),
}, cam('JJ', E(4.5, 3.2, 3.0), E(0, 0.8, -1.5), 44), props=[BODY],
    fx=[fx('sparkles', 'JJ', 0.3)])
say(t + 0.2, 'JJ', 'Whoa! Look at me!', 1.2)

# 43. he flexes: the sand cracks and falls apart
t = shot(1.8, {
    'JJ': actor(*JJ_BED, 0, 'lying_back', 'joy', act=[{'t': 0.0, 'cycle': 'shake', 'cdur': 0.8, 'hz': 3.0}, {'t': 0.9, 'face': 'fear'}]),
}, cam('JJ', E(-4.0, 4.2, 5.0), E(0, 0.8, -1.0), 44, shake=0.3, shake_t=0.85),
    props=[dict(BODY, t1=0.85), dict(MOUND, t0=0.85)],
    fx=[fx('poof', 'JJ', 0.85), fx('crumbs', 'JJ', 0.9, tex='sand'), fx('sweat', 'JJ', 1.0)])
cue(t + 0.85, 'block/sand/sand9', -2)
say(t + 0.1, 'JJ', 'Hnnngh!', 0.7)

# 44. he springs up, angry, sand bursting off him
t = shot(1.6, {
    'JJ': actor(*JJ_BED, 180, 'lying_back', 'anger', act=[{'t': 0.1, 'pose': 'jump_joy', 'lift': 0.9}, {'t': 0.8, 'pose': 'angry_fists'}]),
}, cam('JJ', E(0, 4.4, 9.5), E(0, 3.6, 0), 46, shake=0.3, shake_t=0.2),
    fx=[fx('dust', 'JJ', 0.15, tex='sand'), fx('angry', 'JJ', 0.8)])
cue(t + 0.15, 'block/sand/sand10', -2)
say(t + 0.8, 'JJ', 'MIKEY!', 0.7)

# 45. the chase along the waterline, the lens backing ahead of them
t = shot(2.4, {
    'MIK': actor(*P(-6, -10), -90, 'run_scared', 'laugh', act=[{'t': 0.0, 'walk': [list(P(-26, -10))], 'dur': 2.3, 'run': True}]),
    'JJ': actor(*P(1, -7), -90, 'angry_fists', 'anger', act=[{'t': 0.1, 'walk': [list(P(-19, -7))], 'dur': 2.3, 'run': True}]),
}, cam('JJ', E(-34, 4.4, -8.5), E(-14, 3.6, -10), 30, move='pull', amt=0.2))
for k in range(0, 23, 3):
    cue(t + k / 10, f'block/sand/sand{1 + k % 12}', -12)
say(t + 0.3, 'MIK', 'Hahaha! Catch me!', 1.4)

# 46. Mikey trips and falls on his face
t = shot(1.3, {
    'MIK': actor(*P(-26, -10), -90, 'run_scared', 'laugh', act=[{'t': 0.2, 'pose': 'fall_forward', 'face': 'dizzy'}]),
}, cam('MIK', E(-31, 1.6, -5.5), E(-26, 1.6, -10), 44, shake=0.25, shake_t=0.35),
    fx=[fx('dust', 'MIK', 0.35, tex='sand'), fx('dizzy', 'MIK', 0.5, dur=0.8)])
cue(t + 0.35, 'damage/fallsmall', -4)

# 47. Mikey lifts his head, his face all sand
t = shot(1.4, {
    'MIK': actor(*P(-26, -10), -90, 'sit_ground', 'sad', act=shake(0.1, 1.2, 1.0)),
}, cam('MIK', E(-31.0, 2.8, -9.0), E(-26, 2.0, -10), 40),
    fx=[fx('sweat', 'MIK', 0.2)])
say(t + 0.3, 'MIK', 'Pfft... sand...', 1.0)

# 48. JJ laughs at him, the sister too
t = shot(1.8, {
    'MIK': actor(*P(-26, -10), -90, 'fall_forward', 'dizzy', act=shake(0.0, 1.8, 0.9)),
    'JJ': actor(*P(-20, -10), -90, 'point_laugh', 'laugh', act=busy('point_laugh', 'laugh_bend', 0.0, 1.8, 0.45)),
    'SIS': actor(*P(-17, -7), -110, 'laugh_bend', 'laugh', act=busy('laugh_bend', 'stand_smile', 0.15, 1.8, 0.45)),
}, cam('JJ', E(-26.5, 4.4, -1.5), E(-19.5, 3.4, -9.0), 46), side=True)
say(t + 0.1, 'JJ', 'Hahaha! Gotcha!', 1.2)

# 49. far down the beach the host comes with a megaphone
HX, HZ = P(-10, 6)
t = shot(2.0, {
    'HOST': actor(HX + 14, HZ, -90, 'stand_smile', 'joy', act=[{'t': 0.0, 'walk': [[HX + 4, HZ]], 'dur': 1.9}]),
    'JJ': actor(*P(-20, -10), 60, 'laugh_bend', 'laugh', act=busy('stand_smile', 'laugh_bend', 0.0, 2.0, 0.6)),
    'SIS': actor(*P(-17, -7), 40, 'stand_smile', 'joy', act=busy('stand_smile', 'hands_hips', 0.0, 2.0, 0.7)),
}, cam('HOST', E(-2, 4.6, 16), E(-6, 3.4, 4), 50))
cue(t + 0.2, 'block/bell/bell_use01', -8)

# 50. the host shouts into the megaphone
t = shot(1.8, {
    'HOST': actor(HX + 4, HZ, -110, 'point_up', 'joy', act=busy('open_palms_explain', 'point_right', 0.0, 1.8, 0.6)),
}, cam('HOST', [HX + 9, 4.6, HZ + 4], [HX + 4, 4.4, HZ], 40, punch=0.2, punch_t=0.0),
    props=[prop('megaphone', [HX + 3.0, 4.2, HZ - 0.8], scale=0.3)])
say(t + 0.05, 'HOST', 'Attention, everyone!', 1.4)

# 51. the three turn their heads
t = shot(1.2, {
    'JJ': actor(*P(-20, -10), 60, 'stand_smile', 'surprise', act=[{'t': 0.0, 'turn': 60, 'dur': 0.25}]),
    'SIS': actor(*P(-17, -7), 40, 'stand_smile', 'surprise', act=[{'t': 0.05, 'turn': 70, 'dur': 0.25}]),
    'MIK': actor(*P(-26, -10), 60, 'fall_forward', 'surprise', act=[{'t': 0.1, 'pose': 'stand_smile', 'turn': 60, 'dur': 0.25}]),
}, cam('JJ', E(-15, 4.6, -19.0), E(-21, 3.8, -8.5), 46),
    fx=[fx('emote', 'JJ', 0.2, icon='exclaim', dur=0.9)])
cue(t + 0.1, 'note/pling', -6)

# 52. the host holds up the sign of the contest
t = shot(2.2, {
    'HOST': actor(HX + 4, HZ, -110, 'open_palms_explain', 'joy', act=busy('point_right', 'open_palms_explain', 0.2, 2.2, 0.6)),
}, cam('HOST', [HX - 1, 4.8, HZ - 11], [HX + 3, 4.0, HZ + 0.5], 48),
    props=[prop('sign', [HX + 10.0, 0, HZ + 1.0], yaw=0, scale=0.45)])
say(t + 0.1, 'HOST', 'The great sandcastle contest starts now!', 2.0)
S['captions'].append({'t0': round(t + 0.3, 2), 't1': round(t + 2.2, 2), 'text': 'SANDCASTLE CONTEST!', 'color': '#ffd75f'})

# 53. the prize: the golden spade and a chest of emeralds (on the stage far behind him)
t = shot(1.8, {
    'HOST': actor(HX + 4, HZ, -110, 'point_right', 'joy', act=busy('open_palms_explain', 'point_right', 0.0, 1.8, 0.6)),
}, cam('HOST', [HX + 9, 3.8, HZ + 5], [HX + 3, 4.0, HZ], 42),
    props=[prop('prize', [HX + 1.5, 0, HZ - 2.0], scale=0.45), prop('shovel_gold', [HX + 0.2, 0, HZ - 1.0], scale=0.45)])
say(t + 0.1, 'HOST', 'The winner gets the golden spade!', 1.6)
cue(t + 0.4, 'random/levelup', -10)

# 54. Mikey: heart eyes
t = shot(1.3, {
    'MIK': actor(*P(-26, -10), 60, 'stand_smile', 'love', act=busy('fist_pump', 'stand_smile', 0.1, 1.3, 0.4)),
}, cam('MIK', E(-23.5, 4.6, -4.5), E(-26, 4.3, -10), 40, punch=0.2, punch_t=0.1),
    fx=[fx('hearts', 'MIK', 0.2)])
say(t + 0.1, 'MIK', 'Golden spade?! I want it!', 1.2)

# 55. Mikey dashes off to the contest, the other two after him
t = shot(1.8, {
    'MIK': actor(*P(-26, -10), 90, 'run_happy', 'joy', act=[{'t': 0.0, 'walk': [list(P(-6, -4))], 'dur': 1.7, 'run': True}]),
    'JJ': actor(*P(-20, -10), 90, 'run_happy', 'joy', act=[{'t': 0.3, 'walk': [list(P(-4, -7))], 'dur': 1.5, 'run': True}]),
    'SIS': actor(*P(-17, -7), 90, 'run_happy', 'joy', act=[{'t': 0.4, 'walk': [list(P(-2, -4))], 'dur': 1.4, 'run': True}]),
}, cam('JJ', E(4, 4.6, -1), E(-12, 3.2, -7), 46))
for k in range(0, 18, 3):
    cue(t + k / 10, f'block/sand/sand{1 + k % 12}', -12)

for k in range(8, 17):
    accept(f'wall JJ@{k}', 'JJ закопан в песок: песчаная горка и песчаное тело лежат на нём')
accept('slide MIK@20', 'Майки бежит по песку')
accept('slide JJ@17', 'JJ вскакивает из песка')
accept('slide MIK@27', 'Майки прыгает от радости')
for k, who in ((3, 'JJ'), (12, 'JJ'), (14, 'MIK'), (15, 'MIK'), (16, 'MIK'), (22, 'MIK'), (24, 'MIK'), (21, 'MIK'), (21, 'JJ')):
    accept(f'slide {who}@{k}', 'переходы «лёг», «вскочил», «упал», «встал с песка»: ноги идут вместе с телом')

accept('slide MIK@19', 'Майки падает лицом в песок')
accept('wall HOST@23', 'ведущий говорит в мегафон у самого рта')

done()
