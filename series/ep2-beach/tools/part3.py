"""Part 3 of the second video (storyboard.md, shots 26-55): the quiet beach. JJ falls asleep on the towel, Mikey and the
sister bury him and build a strong sand body over him, a chicken lands on his nose, he wakes, flexes, the sand cracks, he
chases Mikey, Mikey trips over a hill of sand; the festival's host comes with a megaphone and a sign: a sandcastle
contest.

Rules of the reference (its beach part, 36 shots): eye level, front or 3/4, medium; one top-down for the gag with the
sleeper; in every shot an action, a gag or a reaction; nobody stands idle (the engine's idle and pause).

The owner's notes of 25.11 (#97-#109, live): JJ lay over the towel and off its middle, the diggers dug with their backs
to him and no sand moved, Mikey had no shovel, JJ was gone from a shot, the bird is the game's chicken now, Mikey trips
over a hill of sand, nobody hangs in the air, everybody looks at who or what the shot is about (yaw_to: the old plan
took a yaw of 90 for +x, the engine's 90 is -x), the host faces the children and shows a sign that says what it is.
"""
import math

from ep2lib import *

part('part3')
# the middle of the pink towel (make-beach: blocks x -38..-37, z -4..-2) with JJ's hips a little to its foot, so that the
# whole of him, head to feet, lies on it (the owner: «лежит не по середине шезлонга»)
X0, Z0 = -92.5, -6.75


def P(dx, dz):
    return (X0 + dx, Z0 + dz)


def E(dx, y, dz):
    return [X0 + dx, y, Z0 + dz]


JJ_BED = P(0, 0)
SIS_AT = P(5.5, 1.5)
MIK_AT = P(-5.5, 1.5)
JJ_MID = P(0, -0.5)                     # the middle of the sleeper's body: what the diggers look at
FACE = E(0, 1.55, 2.25)                 # the tip of JJ's nose, lying on his back: the chicken stands on it, over his face
MOUND = prop('mound', E(0, 0.35, -0.9), scale=0.32)
BODY = prop('sandbody', E(0, 0.35, -0.9), scale=0.26)
MELON = prop('slice', E(-4.2, 0, 3.8), scale=0.04)
# a digger's shovel worn on the forearm as its continuation, the blade down into the sand (held by the fist across the
# forearm, the shovel of a digger whose arm reaches forward pointed up past the face: the coordinator, 25.11)
# a shovel in the right hand, held as the game holds it (the engine, 25.11.2026; before: worn on the forearm by hand)
DIG = lambda kind: {'kind': kind, 'hand': 'Right'}
CHICK = 1 / 34                           # half the game's chicken: it stands on his nose, his face round it
FLAP = ['chicken_flap1', 'chicken_flap2']
PECK = ['chicken', 'chicken_peck']


def mound_grows(t0, t1, s0=0.1, s1=0.32, steps=4):
    """the mound over the sleeper grows in steps (the owner, 25.11: «песок должен потихоньку заполнять»)"""
    out = []
    for k in range(steps):
        a, b = t0 + (t1 - t0) * k / steps, t0 + (t1 - t0) * (k + 1) / steps
        e = {'t0': round(a, 2)} if k else {}
        if k < steps - 1:
            e['t1'] = round(b, 2)
        out.append(dict(MOUND, scale=round(s0 + (s1 - s0) * (k + 1) / steps, 3), **e))
    return out


def piles(at, t0, t1):
    """the sand a digger throws up beside him grows from a handful to a heap"""
    out = []
    for k, kind in enumerate(('sandpile1', 'sandpile2', 'sandpile3')):
        a = t0 + (t1 - t0) * k / 3
        e = {'t0': round(a, 2)} if k else {}
        if k < 2:
            e['t1'] = round(t0 + (t1 - t0) * (k + 1) / 3, 2)
        out.append(prop(kind, at, scale=0.25, **e))
    return out


# 26. the three walk to their towel from the dunes, the sea and the umbrellas ahead of them: the sister leads, Mikey a
# step ahead of JJ, so whoever speaks is ahead of who listens (the standard's gaze: a listener looks at who speaks)
# (the owner, 26.11, #308: JJ vanished in the next shot, and the race to the towel after it began far up the beach
# again) they stop at the top of the beach, where the race starts; the shot as it was, 11.5 further up the beach
RACE = {'JJ': P(0, 15), 'SIS': P(4, 13), 'MIK': P(-4, 14.3)}
t = shot(3.0, {
    'JJ': actor(*P(0, 21.5), 0, 'stand_smile', 'joy', act=[{'t': 0.0, 'walk': [list(RACE['JJ'])], 'dur': 2.8}]),
    'SIS': actor(*P(3.0, 19.5), 0, 'stand_smile', 'joy', act=[{'t': 0.1, 'walk': [list(RACE['SIS'])], 'dur': 2.8}]),
    'MIK': actor(*P(-3.5, 20.5), 0, 'stand_smile', 'joy', act=[{'t': 0.0, 'walk': [list(RACE['MIK'])], 'dur': 2.8}]),
}, cam('JJ', E(-3.0, 5.6, -5.0), E(0, 3.0, 16.5), 40, move='pull', amt=0.1), establish=True)
cue(t, 'ambient/underwater/additions/bubbles2', -20)
for k in (0.2, 0.7, 1.2, 1.7, 2.2):
    cue(t + k, f'block/sand/sand{1 + int(k * 4) % 6}', -12)
say(t + 0.5, 'MIK', 'Beach day, baby!', 1.4)

# 27. the sister shows the spot down the beach and claims it, hands on hips; the boys beside her look at her (#308: JJ
# was gone from this shot: the three stand where the walk left them, the lens on the towel's side)
t = shot(2.2, {
    'SIS': actor(*RACE['SIS'], yaw_to(RACE['SIS'], JJ_BED), 'stand_smile', 'joy', act=[{'t': 0.0, 'pose': 'umbrella_up'}, {'t': 1.0, 'pose': 'hands_hips'}, {'t': 1.6, 'pose': 'stand_smile'}]),
    'JJ': actor(*RACE['JJ'], yaw_to(RACE['JJ'], JJ_BED), 'stand_smile', 'joy', act=busy('stand_smile', 'head_tilt_curious', 0.3, 2.2, 0.7)),
    'MIK': actor(*RACE['MIK'], yaw_to(RACE['MIK'], JJ_BED), 'stand_smile', 'joy', act=busy('fist_pump', 'stand_smile', 0.4, 2.2, 0.5)),
}, cam('SIS', E(8.0, 4.4, 4.5), E(1.0, 3.2, 14.0), 44, move='push', amt=0.12),
    fx=[fx('emote', 'SIS', 1.0, icon='like', dur=0.9)], gaze={'on': 'SIS', 'who': ['JJ', 'MIK']})
cue(t + 0.2, 'random/pop', -6)
say(t + 0.05, 'SIS', 'Perfect spot!', 1.0)

# 28. JJ falls back onto the middle of the towel with a sigh; (#308: the other two had vanished) the sister, her shovel
# pulled out of the sand, smiles at him, Mikey goes to his watermelon; the lens at JJ's feet: his face the right way up
# and both of them in the shot
SIS_RUN, MIK_RUN = P(4.5, 3), P(-4.5, 4)       # where the race left them
SIS_REST = P(9.0, 5.5)                          # her own towel, off the lenses of the shots till she comes to dig
t = shot(2.0, {
    'JJ': actor(*JJ_BED, 0, 'lying_back', 'joy', act=[{'t': 0.4, 'face': 'closed'}] + snore(0.8, 1.2)),   # (the sheet: he stood up again; he lay down at the end of the shot before) lying from the start, he shuts his eyes
    'SIS': actor(*SIS_RUN, yaw_to(SIS_RUN, JJ_MID), 'stand_smile', 'joy', act=busy('stand_smile', 'head_tilt_curious', 0.3, 2.0, 0.7), props=[DIG('spade_wood')]),
    'MIK': actor(*MIK_RUN, yaw_to(MIK_RUN, MIK_AT), 'stand_smile', 'joy', act=[{'t': 0.2, 'walk': [list(MIK_AT)], 'dur': 1.0}]),
}, cam('JJ', E(1.5, 4.4, -8.0), E(0.5, 1.4, 1.5), 48), gaze={'on': 'JJ', 'who': ['SIS']})
say(t + 0.05, 'JJ', 'Aaah... so relaxing...', 1.4)
cue(t + 0.2, 'block/sand/sand3', -6)

# 29-31. Mikey eats watermelon by the sleeper and offers him some (he looks at JJ)
t = shot(2.2, {
    'MIK': actor(*MIK_AT, yaw_to(MIK_AT, JJ_MID), 'stand_smile', 'joy', act=busy('eat_bite', 'stand_smile', 0.1, 2.2, 0.4), props=[{'kind': 'slice', 'hand': 'Right'}]),
    'JJ': actor(*JJ_BED, 0, 'lying_back', 'closed', act=snore(0.0, 2.2)),
}, cam('MIK', E(-1.5, 4.6, -5.5), E(-3.8, 2.6, 0.5), 46),
    fx=[fx('eat', 'MIK', 0.1), fx('eat', 'MIK', 0.9), fx('hearts', 'MIK', 1.5)])
for k in (0.15, 0.55, 0.95):
    cue(t + k, f'random/eat{1 + int(k * 3) % 3}', -6)

# 32. JJ asleep, snoring; Mikey munches his watermelon beside him (#308: the lens sees his place)
t = shot(1.6, {
    'JJ': actor(*JJ_BED, 0, 'lying_back', 'closed', act=snore(0.0, 1.6)),
    'MIK': actor(*MIK_AT, yaw_to(MIK_AT, JJ_MID), 'stand_smile', 'joy', act=busy('eat_bite', 'stand_smile', 0.1, 1.6, 0.4), props=[{'kind': 'slice', 'hand': 'Right'}]),
}, cam('JJ', E(4.0, 4.6, 6.5), E(-1.8, 1.6, 0.8), 46))

# 33. Mikey's idea: he looks at the sleeper and rubs his hands
t = shot(1.6, {
    'MIK': actor(*MIK_AT, yaw_to(MIK_AT, JJ_MID) - 35, 'stand_smile', 'joy', act=busy('evil_rub_hands', 'head_tilt_curious', 0.1, 1.6, 0.5, face='smug')),
}, cam('MIK', E(-1.5, 4.6, 6.5), E(-5.5, 4.0, 1.5), 40, move='push', amt=0.2),
    fx=[fx('emote', 'MIK', 0.1, icon='idea', dur=1.2)])
cue(t + 0.1, 'note/pling', -5)
say(t + 0.3, 'MIK', 'Hehehe...', 1.0)

# 34. Mikey digs with his shovel beside the sleeper, facing him; the sand he throws heaps up beside him and the first of
# it lands on JJ's legs (the owner, #98-#100: no digging was seen, no sand, Mikey had no shovel; #310, 26.11: from above
# Mikey was a green blot and nothing could be told: the lens beyond JJ, low, on Mikey's sly face, his shovel, the heap
# behind him and the sand landing on JJ)
MIK_DIG = P(-3.2, 0)
t = shot(2.4, {
    'JJ': actor(*JJ_BED, 0, 'lying_back', 'closed', act=snore(0.0, 2.4)),
    'MIK': actor(*MIK_DIG, yaw_to(MIK_DIG, JJ_MID), 'dig', 'smug', act=busy('dig', 'push_hands', 0.0, 2.4, 0.4), props=[DIG('spade')]),
}, cam('MIK', E(4.8, 3.4, -3.0), E(-2.0, 1.6, -0.4), 46),
    props=piles(E(-7.0, 0, -2.6), 0.2, 1.6) + mound_grows(1.2, 2.4, 0.06, 0.14, 2),
    fx=[fx('crumbs', 'MIK', k, tex='sand') for k in (0.0, 0.4, 0.8, 1.2, 1.6, 2.0)] + [fx('dust', 'MIK', k, tex='sand') for k in (0.5, 1.5)]
    + [fx('crumbs', 'JJ', k, tex='sand') for k in (0.55, 1.35, 2.15)],
    gaze={'on': 'JJ', 'who': ['MIK']})
for k in (0.0, 0.4, 0.8, 1.2, 1.6, 2.0):
    cue(t + k, f'block/sand/sand{4 + int(k * 2) % 6}', -5)

# 35. the sister joins in with her own shovel, the two face each other over him and the mound grows over him bit by bit
SIS_DIG = P(3.2, 0)
t = shot(2.6, {
    'JJ': actor(*JJ_BED, 0, 'lying_back', 'closed', act=snore(0.0, 2.6)),
    'MIK': actor(*MIK_DIG, yaw_to(MIK_DIG, JJ_MID), 'dig', 'laugh', act=busy('dig', 'push_hands', 0.0, 2.6, 0.4), props=[DIG('spade')]),
    'SIS': actor(*SIS_DIG, yaw_to(SIS_DIG, JJ_MID), 'dig', 'laugh', act=busy('push_hands', 'dig', 0.1, 2.6, 0.45), props=[DIG('spade_wood')]),
}, cam('SIS', E(-0.5, 4.2, -10.0), E(0, 1.6, 0.5), 48, move='push', amt=0.1),
    props=mound_grows(0.0, 2.4, 0.14, 0.32, 4) + [prop('sandpile3', E(-7.0, 0, -2.6), scale=0.25)],
    fx=[fx('crumbs', 'MIK', 0.3, tex='sand'), fx('crumbs', 'SIS', 0.8, tex='sand'), fx('crumbs', 'MIK', 1.4, tex='sand'),
        fx('crumbs', 'SIS', 1.9, tex='sand'), fx('dust', 'JJ', 1.2, tex='sand')],
    gaze={'on': 'JJ', 'who': ['MIK', 'SIS']})
for k in (0.3, 0.8, 1.4, 1.9):
    cue(t + k, f'block/sand/sand{2 + int(k * 2)}', -6)
say(t + 1.2, 'SIS', 'Shhh! Hihihi...', 1.2)

# 36. Mikey pats a strong sand body onto the mound (#310, #311: from above the two were blots, her head the biggest of
# them) seen from high at JJ's feet, the two at it from either side
MIK_PAT = P(-3.0, -1)
t = shot(2.4, {
    'JJ': actor(*JJ_BED, 0, 'lying_back', 'closed', act=snore(0.0, 2.4)),
    'MIK': actor(*MIK_PAT, yaw_to(MIK_PAT, P(0, -1)), 'dig', 'smug', act=busy('push_hands', 'dig', 0.0, 2.4, 0.35)),
    'SIS': actor(*SIS_DIG, yaw_to(SIS_DIG, P(0, -1)), 'dig', 'laugh', act=busy('dig', 'push_hands', 0.15, 2.4, 0.4)),   # (#311: she had vanished) she shapes it with him
}, cam('MIK', E(4.5, 6.5, -7.0), E(-0.3, 1.0, -0.3), 46),
    props=[dict(MOUND, t1=1.0), dict(BODY, t0=1.0)],
    fx=[fx('crumbs', 'MIK', 0.2, tex='sand'), fx('crumbs', 'SIS', 0.6, tex='sand'), fx('poof', 'MIK', 1.0)],
    gaze={'on': 'JJ', 'who': ['MIK', 'SIS']})
cue(t + 0.2, 'block/sand/sand7', -5)
cue(t + 1.0, 'random/pop', -4)

# 37. over the buried sleeper (he is still there: #101), she bends laughing, Mikey pumps his fist; the lens at JJ's feet
SIS_L, MIK_L = P(2.8, 2.8), P(-2.8, 2.8)
t = shot(1.8, {
    'JJ': actor(*JJ_BED, 0, 'lying_back', 'closed', act=snore(0.0, 1.8)),
    'SIS': actor(*SIS_L, yaw_to(SIS_L, JJ_MID), 'laugh_bend', 'laugh', act=busy('laugh_bend', 'stand_smile', 0.0, 1.8, 0.4)),
    'MIK': actor(*MIK_L, yaw_to(MIK_L, JJ_MID), 'fist_pump', 'laugh', act=busy('fist_pump', 'arms_up', 0.0, 1.8, 0.45)),
}, cam('MIK', E(0.5, 4.2, -9.0), E(0, 2.4, 1.5), 46), props=[BODY], back=True,
    gaze={'on': 'JJ', 'who': ['SIS', 'MIK']})
say(t + 0.1, 'MIK', 'Look at those muscles!', 1.4)

# (#311, 26.11: the two pranksters were gone from every shot from here on) they have crept off towards the sea and crouch
# there to watch him wake: the shots that look past him to the sea see them peeking and giggling
MIK_W, SIS_W = P(-3.5, -7.5), P(3.0, -8.5)


def watchers(dur):
    return {'MIK': actor(*MIK_W, yaw_to(MIK_W, JJ_MID), 'sneak', 'smug', act=busy('sneak', 'hand_to_mouth', 0.0, dur, 0.6)),
            'SIS': actor(*SIS_W, yaw_to(SIS_W, JJ_MID), 'hand_to_mouth', 'laugh', act=busy('hand_to_mouth', 'laugh_bend', 0.2, dur, 0.6))}


# 38. a chicken of the game flutters down out of the sky onto JJ's face (#102: the bird is the game's chicken)
t = shot(1.8, {
    'JJ': actor(*JJ_BED, 0, 'lying_back', 'closed', act=snore(0.0, 1.8)), **watchers(1.8),
}, cam('JJ', E(3.5, 3.4, 6.5), E(0, 1.6, 0.4), 44),
    props=[BODY] + critter(FLAP, E(9, 7.5, -3), to=FACE, t0=0.0, t1=1.3, every=0.1, tm=0.0, dur=1.3, scale=CHICK, arc=1.5)
    + critter(PECK, FACE, t0=1.3, every=0.25, scale=CHICK, yaw=180))
cue(t + 0.2, 'mob/chicken/say1', -6)
cue(t + 1.3, 'mob/chicken/step1', -8)

# 39. it pecks his nose; he wrinkles it and sneezes, the chicken jumps
t = shot(1.3, {
    'JJ': actor(*JJ_BED, 0, 'lying_back', 'closed', act=snore(0.0, 0.6) + [{'t': 0.6, 'face': 'surprise', 'lift': 0.2, 'dur': 0.2}]),   # (the sheet: a sliver of the sister at the frame's edge) the two by the sea are off this lens
}, cam('JJ', E(-5.5, 5.0, 2.2), E(0, 1.0, 1.2), 44, shake=0.3, shake_t=0.65),   # (the manager, #185: nobody could tell what happened) wider: the chicken at his nose and his face both clear; the sneeze a jolt of the body, not the head's jerk
    props=[BODY] + critter(PECK, FACE, t0=0.0, t1=0.65, every=0.16, scale=CHICK, yaw=180)
    + critter(FLAP, FACE, to=[FACE[0], FACE[1] + 1.2, FACE[2]], t0=0.65, every=0.08, tm=0.65, dur=0.3, scale=CHICK, yaw=180, arc=0.5))
cue(t + 0.1, 'mob/chicken/say2', -6)
cue(t + 0.65, 'mob/chicken/hurt1', -6)
say(t + 0.55, 'JJ', 'Ah... ah...', 0.75)   # (eleven_v4, 27.11: the sneeze is the game's sound, not said)

# 40. the chicken flaps off, clucking
t = shot(1.2, {
    'JJ': actor(*JJ_BED, 0, 'lying_back', 'surprise', act=shake(0.0, 1.2, 1.2)), **watchers(1.2),
}, cam('JJ', E(5.5, 5.0, 6.0), E(0.7, 1.5, -0.7), 46),   # (#311) a little to the right: the sister by the sea whole in the frame
    props=[BODY] + critter(FLAP, [FACE[0], FACE[1] + 1.2, FACE[2]], to=E(-12, 11, -8), t0=0.0, every=0.08, tm=0.0, dur=1.1, scale=CHICK, arc=2))
cue(t, 'mob/chicken/say3', -6)

# 41. his eyes open: what?
t = shot(1.6, {
    'JJ': actor(*JJ_BED, 0, 'lying_back', 'surprise', act=shake(0.2, 1.3, 0.8)), **watchers(1.6),
}, cam('JJ', E(0.8, 6.8, 3.6), E(0, 0.5, 1.4), 42), props=[BODY],
    fx=[fx('emote', 'JJ', 0.2, icon='question', dur=1.2)])
say(t + 0.2, 'JJ', 'Huh?', 0.6)

# 42. he sees his new body: he likes it
t = shot(1.8, {
    'JJ': actor(*JJ_BED, 0, 'lying_back', 'joy', act=shake(0.2, 1.5, 0.7)), **watchers(1.8),
}, cam('JJ', E(1.8, 4.6, -5.5), E(0, 0.8, 0.8), 46), props=[BODY],  # from his feet: his face and the new body (the owner could not see his face)
    fx=[fx('sparkles', 'JJ', 0.3)])
say(t + 0.2, 'JJ', 'Whoa! Look at me!', 1.2)

# 43. he flexes: the sand cracks and falls apart
t = shot(1.8, {
    'JJ': actor(*JJ_BED, 0, 'lying_back', 'joy', act=[{'t': 0.0, 'cycle': 'shake', 'cdur': 0.8, 'hz': 3.0}, {'t': 0.9, 'face': 'fear'}]), **watchers(1.8),
}, cam('JJ', E(-4.0, 4.2, 5.0), E(0, 1.6, -1.0), 44, shake=0.3, shake_t=0.85),
    props=[dict(BODY, t1=0.85), dict(MOUND, t0=0.85)],
    fx=[fx('poof', 'JJ', 0.85), fx('crumbs', 'JJ', 0.9, tex='sand'), fx('sweat', 'JJ', 1.0)])
cue(t + 0.85, 'block/sand/sand9', -2)
say(t + 0.1, 'JJ', 'Hnnngh!', 0.7)

# 44. he springs up, angry, sand bursting off him; behind him by the sea the sister doubles up laughing and Mikey, caught,
# jumps up and makes off along the water (#311)
MIK_FLEE = P(-6, -10)
t = shot(1.6, {
    'JJ': actor(*JJ_BED, 180, 'lying_back', 'anger', act=[{'t': 0.1, 'pose': 'jump_joy', 'lift': 0.9}, {'t': 0.8, 'pose': 'angry_fists'}]),
    'MIK': actor(*MIK_W, yaw_to(MIK_W, JJ_MID), 'sneak', 'laugh', act=[{'t': 0.2, 'pose': 'stand_smile', 'face': 'surprise'},
                                                                      {'t': 0.55, 'pose': 'run_scared', 'face': 'laugh'}, {'t': 0.55, 'walk': [list(MIK_FLEE)], 'dur': 1.0, 'run': True}]),
    'SIS': actor(*SIS_W, yaw_to(SIS_W, JJ_MID), 'hand_to_mouth', 'laugh', act=busy('laugh_bend', 'hand_to_mouth', 0.25, 1.6, 0.45)),
}, cam('JJ', E(0, 4.4, 9.5), E(0, 3.6, 0), 46, shake=0.3, shake_t=0.2),
    fx=[fx('dust', 'JJ', 0.15, tex='sand'), fx('angry', 'JJ', 0.8)])
cue(t + 0.15, 'block/sand/sand10', -2)
say(t + 0.8, 'JJ', 'MIKEY!', 0.7)

# 45. the chase along the waterline, the lens backing ahead of them; a hill of sand lies ahead of Mikey
HILL = P(-27.2, -10)
MIKX = P(-31.8, -10)                    # where Mikey lies after he trips over it
HILLP = prop('sandhill', [HILL[0], 0, HILL[1]], scale=0.17, yaw=90)
t = shot(2.4, {
    'MIK': actor(*MIK_FLEE, 90, 'run_scared', 'laugh', act=[{'t': 0.0, 'walk': [list(P(-24.5, -10))], 'dur': 2.3, 'run': True}]),
    'JJ': actor(*P(0.5, -2.5), 90, 'angry_fists', 'anger', act=[{'t': 0.1, 'walk': [list(P(-17, -7))], 'dur': 2.3, 'run': True}]),   # (#311) from his towel
    'SIS': actor(*SIS_W, yaw_to(SIS_W, P(-10, -8)), 'run_happy', 'laugh', act=[{'t': 0.3, 'walk': [list(P(-10, -8))], 'dur': 2.0, 'run': True}]),   # (#311) she runs after them
}, cam('JJ', E(-36, 4.4, -8.5), E(-14, 3.0, -10), 30, move='pull', amt=0.2), props=[HILLP],
    fx=[fx('dust', w, k, tex='sand') for w in ('MIK', 'JJ', 'SIS') for k in (0.3, 0.9, 1.5, 2.1)])   # (#186) sand from their heels
for k in range(0, 23, 3):
    cue(t + k / 10, f'block/sand/sand{1 + k % 12}', -12)
say(t + 0.3, 'MIK', 'Hahaha! Catch me!', 1.4)

# 46. Mikey looks back laughing, his foot catches the hill of sand and he falls flat on his face beyond it (#103, #104:
# he lies on the sand, not over it)
t = shot(1.3, {
    'MIK': actor(*P(-24.5, -10), 90, 'run_look_back', 'laugh', act=[{'t': 0.0, 'walk': [list(MIKX)], 'dur': 0.55, 'run': True},
                                                                 {'t': 0.3, 'pose': 'fall_forward', 'face': 'surprise'},
                                                                 {'t': 0.6, 'pose': 'lying_face_down', 'face': 'dizzy'}]),
}, cam('MIK', E(-27.5, 1.8, -3.5), E(-28.0, 1.2, -10), 50, shake=0.25, shake_t=0.6), props=[HILLP], side=True,
    fx=[fx('dust', 'MIK', 0.6, tex='sand'), fx('crumbs', 'MIK', 0.35, tex='sand'), fx('dizzy', 'MIK', 0.7, dur=0.6)])
cue(t + 0.35, 'block/sand/sand3', -4)
cue(t + 0.6, 'damage/fallsmall', -4)

# 47. Mikey sits up, his face all sand, looking at JJ who comes
t = shot(1.4, {
    'MIK': actor(*MIKX, yaw_to(MIKX, P(-20, -10)), 'sit_ground', 'sad', act=shake(0.1, 1.2, 1.0)),
}, cam('MIK', E(-26.0, 2.8, -8.6), E(-30, 1.9, -10), 40), props=[HILLP],
    fx=[fx('sweat', 'MIK', 0.2), fx('crumbs', 'MIK', 0.1, tex='sand')])
say(t + 0.3, 'MIK', 'Ugh... sand everywhere!', 1.0)

# 48. JJ laughs at him, the sister too: they look at Mikey on the sand (#105), the lens beyond Mikey on their faces
JJ_L, SIS_L2 = P(-21, -10), P(-18, -7)
t = shot(1.8, {
    'MIK': actor(*MIKX, 90, 'lying_face_down', 'dizzy', act=shake(0.0, 1.8, 0.9)),
    'JJ': actor(*JJ_L, yaw_to(JJ_L, MIKX), 'point_laugh', 'laugh', act=busy('point_laugh', 'laugh_bend', 0.0, 1.8, 0.45)),
    'SIS': actor(*SIS_L2, yaw_to(SIS_L2, MIKX), 'laugh_bend', 'laugh', act=busy('laugh_bend', 'stand_smile', 0.15, 1.8, 0.45)),
}, cam('JJ', E(-38.5, 5.0, -5.0), E(-25.0, 1.8, -9.5), 46), props=[HILLP],
    gaze={'on': 'MIK', 'who': ['JJ', 'SIS']})
say(t + 0.1, 'JJ', 'Hahaha! Gotcha!', 1.2)

# 49. down the beach the host comes with a megaphone and rings his bell; JJ and the sister turn to him: the lens off to
# the side of both, the children in three quarters, the host walking in (#106: nobody's back, it is clear who is where)
HX, HZ = P(-10, 6)
HOST_AT = (HX + 4, HZ)
mid = ((JJ_L[0] + HOST_AT[0]) / 2, (JJ_L[1] + HOST_AT[1]) / 2)
dx, dz = HOST_AT[0] - JJ_L[0], HOST_AT[1] - JJ_L[1]
n = math.hypot(dx, dz)
ux, uz = dx / n, dz / n
eye = (mid[0] - 0.62 * n * uz + -0.15 * n * ux, mid[1] + 0.62 * n * ux + -0.15 * n * uz)
t = shot(2.0, {
    'HOST': actor(HX + 14, HZ, 90, 'stand_smile', 'joy', act=[{'t': 0.0, 'walk': [list(HOST_AT)], 'dur': 1.9}], props=[{'kind': 'megaphone', 'hand': 'Right', 'scale': 0.3}]),
    'JJ': actor(*JJ_L, yaw_to(JJ_L, HOST_AT), 'stand_smile', 'surprise', act=busy('stand_smile', 'head_tilt_curious', 0.3, 2.0, 0.6)),
    'SIS': actor(*SIS_L2, yaw_to(SIS_L2, HOST_AT), 'stand_smile', 'surprise', act=busy('stand_smile', 'hands_hips', 0.2, 2.0, 0.7)),
    'MIK': actor(*MIKX, 90, 'lying_face_down', 'dizzy', act=shake(0.0, 2.0, 0.8)),
}, cam('HOST', [eye[0], 4.6, eye[1]], [mid[0], 3.2, mid[1]], 58), props=[HILLP],
    gaze={'on': 'HOST', 'who': ['JJ', 'SIS']})
cue(t + 0.2, 'block/bell/bell_use01', -8)

# 50. the host shouts into his megaphone, to the children (he faces them)
HY = yaw_to(HOST_AT, JJ_L)
fx_, fz_ = -math.sin(math.radians(HY)), -math.cos(math.radians(HY))
t = shot(1.8, {
    'HOST': actor(*HOST_AT, HY, 'point_up', 'joy', act=busy('open_palms_explain', 'point_up', 0.0, 1.8, 0.6), props=[{'kind': 'megaphone', 'hand': 'Right', 'scale': 0.3}]),
}, cam('HOST', [HOST_AT[0] + 8.5 * fx_ + 2.5 * fz_, 4.6, HOST_AT[1] + 8.5 * fz_ - 2.5 * fx_], [HOST_AT[0], 4.2, HOST_AT[1]], 40, punch=0.2, punch_t=0.0))
say(t + 0.05, 'HOST', 'Attention, everyone!', 1.4)

# 51. the three turn to the voice (#107): from where they looked at Mikey's fall round to the host, the lens on the host's
# side so their faces come round to it; Mikey gets up from the sand
JJ_T = yaw_to(JJ_L, HOST_AT) - yaw_to(JJ_L, MIKX)
SIS_T = yaw_to(SIS_L2, HOST_AT) - yaw_to(SIS_L2, MIKX)
MIK_T = yaw_to(MIKX, HOST_AT) - 90
wrap = lambda a: (a + 540) % 360 - 180
t = shot(1.2, {
    'JJ': actor(*JJ_L, yaw_to(JJ_L, MIKX), 'stand_smile', 'surprise', act=[{'t': 0.0, 'turn': wrap(JJ_T), 'dur': 0.3}]),
    'SIS': actor(*SIS_L2, yaw_to(SIS_L2, MIKX), 'stand_smile', 'surprise', act=[{'t': 0.05, 'turn': wrap(SIS_T), 'dur': 0.3}]),
    'MIK': actor(*MIKX, 90, 'sit_ground', 'surprise', act=[{'t': 0.1, 'pose': 'stand_smile', 'turn': wrap(MIK_T), 'dur': 0.3}]),
}, cam('JJ', [JJ_L[0] + 0.5 * dx + 7 * uz, 4.4, JJ_L[1] + 0.5 * dz - 7 * ux], [JJ_L[0] - 1.0, 3.2, JJ_L[1] + 1.0], 50), props=[HILLP],
    fx=[fx('emote', 'JJ', 0.2, icon='exclaim', dur=0.9)], back=True)   # they turn round to the lens: no lens move by their first yaw
cue(t + 0.1, 'note/pling', -6)

# 52. the host by the sign of the contest: a sand castle painted on it (#108), he faces the lens and points at it
SIGN = (HOST_AT[0] - 7.6 * fz_, HOST_AT[1] + 7.6 * fx_)
t = shot(2.2, {
    'HOST': actor(*HOST_AT, HY, 'open_palms_explain', 'joy', act=busy('point_right', 'open_palms_explain', 0.2, 2.2, 0.6)),
}, cam('HOST', [HOST_AT[0] + 11 * fx_ - 1.6 * fz_, 4.4, HOST_AT[1] + 11 * fz_ + 1.6 * fx_], [(HOST_AT[0] + SIGN[0]) / 2, 3.6, (HOST_AT[1] + SIGN[1]) / 2], 46),
    props=[prop('contest_sign', [SIGN[0], 0, SIGN[1]], yaw=HY, scale=0.38)])
say(t + 0.1, 'HOST', 'The great sandcastle contest starts now!', 2.0)
S['captions'].append({'t0': round(t + 0.3, 2), 't1': round(t + 2.2, 2), 'text': 'SANDCASTLE CONTEST!', 'color': '#ffd75f'})

# 53. the prize: he holds up the golden spade, the chest of emeralds at his feet
t = shot(1.8, {
    'HOST': actor(*HOST_AT, HY, 'hold_up_trophy', 'joy', act=busy('hold_up_trophy', 'hold_high', 0.0, 1.8, 0.6), props=[{'kind': 'spade_gold', 'hand': 'Right', 'scale': 0.09}]),
}, cam('HOST', [HOST_AT[0] + 8 * fx_ + 2 * fz_, 3.8, HOST_AT[1] + 8 * fz_ - 2 * fx_], [HOST_AT[0], 3.6, HOST_AT[1]], 42),
    props=[prop('prize', [HOST_AT[0] + 1.6 * fx_ - 1.6 * fz_, 0, HOST_AT[1] + 1.6 * fz_ + 1.6 * fx_], yaw=HY, scale=0.45)],
    fx=[fx('sparkles', 'HOST', 0.3)], keep_hands=True)
say(t + 0.1, 'HOST', 'The winner gets the golden spade!', 1.6)
cue(t + 0.4, 'random/levelup', -10)

# 54. Mikey: heart eyes, looking at the host's spade
t = shot(1.3, {
    'MIK': actor(*MIKX, yaw_to(MIKX, HOST_AT), 'stand_smile', 'love', act=busy('fist_pump', 'stand_smile', 0.1, 1.3, 0.4)),
}, cam('MIK', [MIKX[0] + 0.25 * (HOST_AT[0] - MIKX[0]), 4.4, MIKX[1] + 0.25 * (HOST_AT[1] - MIKX[1])], [MIKX[0], 4.2, MIKX[1]], 44, punch=0.2, punch_t=0.1),
    fx=[fx('hearts', 'MIK', 0.2)])
say(t + 0.1, 'MIK', 'Golden spade?! I want it!', 1.2)

# 55. Mikey dashes off to the contest, the other two after him: they run at the lens, their faces to it (#109)
RUN_TO = [P(-7, -6), P(-8.5, -9), P(-6, -11)]
t = shot(1.8, {
    'MIK': actor(*MIKX, -60, 'run_happy', 'joy', act=[{'t': 0.0, 'walk': [list(RUN_TO[0])], 'dur': 1.7, 'run': True}]),
    'JJ': actor(*JJ_L, -60, 'run_happy', 'joy', act=[{'t': 0.3, 'walk': [list(RUN_TO[1])], 'dur': 1.5, 'run': True}]),
    'SIS': actor(*SIS_L2, -60, 'run_happy', 'joy', act=[{'t': 0.4, 'walk': [list(RUN_TO[2])], 'dur': 1.4, 'run': True}]),
}, cam('JJ', E(1.0, 3.8, -9.0), E(-16, 3.0, -9.0), 46), props=[HILLP],
    fx=[fx('dust', w, k, tex='sand') for w in ('MIK', 'JJ', 'SIS') for k in (0.3, 0.8, 1.3)])   # (#186) sand from their heels
for k in range(0, 18, 3):
    cue(t + k / 10, f'block/sand/sand{1 + k % 12}', -12)

for k in range(7, 17):
    accept(f'wall JJ@{k}', 'JJ закопан в песок: песчаная горка и песчаное тело лежат на нём')
accept('slide MIK@20', 'Майки бежит по песку')
accept('slide JJ@17', 'JJ вскакивает из песка')
accept('slide MIK@27', 'Майки прыгает от радости')
for k, who in ((3, 'JJ'), (12, 'JJ'), (14, 'MIK'), (15, 'MIK'), (16, 'MIK'), (22, 'MIK'), (24, 'MIK'), (21, 'MIK'), (21, 'JJ')):
    accept(f'slide {who}@{k}', 'переходы «лёг», «вскочил», «упал», «встал с песка»: ноги идут вместе с телом')
accept('slide MIK@19', 'Майки спотыкается о горку песка и падает лицом в песок')
accept('wall MIK@19', 'нога Майки цепляет горку песка: он о неё спотыкается')
accept('ground MIK@19', 'Майки перелетает через горку песка')
accept('wall MIK@28', 'Майки перепрыгивает горку песка на бегу')
for w in ('JJ', 'SIS'):
    accept(f'slide {w}@24', 'разворот на месте к ведущему')

exec(action('part3'))
done()
