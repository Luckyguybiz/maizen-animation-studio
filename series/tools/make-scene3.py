"""The third scene of the first video: 39 seconds, the same night after the second scene, at JJ's house.

Our own story on the pattern of the reference's 7:04-9:02 (the dark sister comes back stronger, a duel of magic, the
bodyguard is knocked down and wakes charmed by her with a pink bow, she tells him her plan): the sister comes back with
a purple aura, fires hearts at Mikey, he dodges and runs at her, she vanishes in a puff and appears behind him, a blown
kiss sends one big heart into him, his glasses fly off and he is charmed (heart eyes, a pink bow); he bows to her, she
tells her plan (to marry JJ tomorrow), JJ wakes, looks out of the window and sees them waving at him: «Noooo!».
Not a copy of their scene: no weapons, our places, our lines, our shots.

Coordinates in studs (1 block = 2.5 studs): JJ's house walls x -55..-32.5, z -40..-17.5 (the south wall z -20..-17.5),
the door x -45..-40, the bedroom's south-west window x -52.5..-47.5 (panes at x -51.25 and -48.75), the street z -5..5.

    python make-scene3.py  ->  ../scenes/scene3/plan.json
"""
import json
import math
import os

import scenekit
from scenekit import with_doors

HERE = os.path.dirname(os.path.abspath(__file__))
SERIES = os.path.dirname(HERE)
OUT = os.path.join(SERIES, 'scenes', 'scene3')
SND = os.path.join(SERIES, 'sounds').replace('\\', '/')


def snd(name):
    return f'{SND}/{name}.ogg'


B = 2.5
BED = (-51.25, -35.0)
BED_TOP = 9 / 16 * B
MOON, HALL = 'blocky-moon', 'blocky-night-hall'
PURPLE, PINK = [150, 60, 200], [255, 110, 190]

GUARD = (-38.3, -15.6)       # Mikey back at his post
P = (-47.0, -5.0)            # where she appears, at the edge of the street
R = (-44.0, -8.4)            # where Mikey stops when she is gone
Q = (-41.8, -11.1)           # where she comes back, behind him
WIN = (-48.75, -21.6)        # JJ inside at the window (the east pane: his arms clear of the west wall)
WAVE_S, WAVE_M = (-50.6, -12.2), (-47.9, -12.6)   # the two under the window, waving at him
SLEEPER = dict(x=BED[0] + 0.65, z=BED[1] + 1.2, dy=BED_TOP + 0.45)


def yaw_to(a, b):
    """the yaw that faces from a to b (yaw 0 looks at -Z, 90 at -X)"""
    dx, dz = b[0] - a[0], b[1] - a[1]
    return round(math.degrees(math.atan2(-dx, -dz)), 1)


def ahead(a, b, d, h=4.4):
    """a point d studs from a towards b, at height h (a lens in front of a hero who looks at b)"""
    dx, dz = b[0] - a[0], b[1] - a[1]
    n = math.hypot(dx, dz)
    return [a[0] + dx / n * d, h, a[1] + dz / n * d]


def actor(x, z, yaw, pose='stand_neutral', face='calm', act=None, dy=0.0, **kw):
    a = {'place': [round(x, 3), round(z, 3), yaw] + ([round(dy, 3)] if dy else []), 'pose': pose, 'face': face}
    if act:
        a['act'] = act
    a.update(kw)
    return a


def cam(on, eye, look, fov=45, **kw):
    c = {'on': on, 'eye': [round(v, 3) for v in eye], 'look': [round(v, 3) for v in look], 'fov': fov}
    c.update(kw)
    return c


shots, lines, cues = [], [], []
T = [0.0]


OUTSIDE = []                            # the night shots outside where JJ sleeps in the window

def shot(dur, actors, c, fx=None, light=MOON, **kw):
    s = {'dur': dur, 'at': [0, 0, 0, 0], 'actors': actors, 'cam': c, 'light': light}
    if fx:
        s['fx'] = fx
    s.update(kw)
    if s.get('light', MOON) == MOON and 'JJP' not in actors:
        actors['JJP'] = scenekit.sleeper()       # JJ still asleep in his bed, seen through the window (note 21)
        OUTSIDE.append(len(shots) + 1)
    shots.append(with_doors(s))
    t0 = T[0]
    T[0] += dur
    return t0


def say(t, who, text, dur):
    # the words stay in the plan (the mouth moves with them) but are not shown (the owner, 24.11)
    lines.append({'t': round(t, 3), 'who': who, 'text': text, 'dur': dur, 'sub': False})


def cue(t, name, gain=-6.0, **kw):
    c = {'t': round(t, 3), 'file': snd(name), 'gain': gain}
    c.update(kw)
    cues.append(c)


def fx(kind, on, at, **kw):
    f = {'type': kind, 'on': on, 't': at}
    f.update(kw)
    return f


M_AT_P = yaw_to(GUARD, P)    # Mikey at his post looking at her on the street
S_AT_M = yaw_to(P, GUARD)    # she looking at him
R_AT_P = yaw_to(R, P)        # Mikey run up, looking where she was
Q_AT_R = yaw_to(Q, R)        # she behind him, looking at him
R_AT_Q = yaw_to(R, Q)        # he turned round to her

# 1. the town at night from above, the house and its guard
t = shot(2.6, {
    'MIKS': actor(*GUARD, 180, 'proud_hands_hips', 'smug', act=[{'t': 0.9, 'turn': 30, 'dur': 0.35}, {'t': 1.8, 'turn': -30, 'dur': 0.35}]),
}, cam('MIKS', [-20.0, 14.0, 14.0], [-42.0, 3.5, -12.0], 46, move='push', amt=0.15), establish=True)
say(t + 0.15, 'MIKS', 'Finally, some peace and quiet.', 1.8)

# 2. a purple swirl on the street: she is back, in a puff
t = shot(1.8, {
    'SIS': actor(*P, S_AT_M, 'arms_crossed_smug', 'smug', grow=0.05, act=[{'t': 0.35, 'grow': 1.0}, {'t': 1.0, 'pose': 'evil_rub_hands'}]),
}, cam('SIS', ahead(P, GUARD, 6.0, 4.3), [P[0], 4.0, P[1]], 44, move='push', amt=0.15),
    fx=[fx('spell', 'SIS', 0.0, dur=0.6, color=PURPLE), fx('poof', 'SIS', 0.35)])
cue(t + 0.35, 'random/pop', -4)
cue(t + 0.4, 'mob/evocation_illager/celebrate', -9)
say(t + 0.15, 'SIS', 'Did you miss me?', 1.2)

# 3. Mikey: you again?!
t = shot(1.4, {
    'MIKS': actor(*GUARD, M_AT_P, 'proud_hands_hips', 'surprise', act=[{'t': 0.15, 'pose': 'jolt_startle', 'lift': 0.3}, {'t': 0.8, 'pose': 'angry_fists', 'face': 'anger'}]),
}, cam('MIKS', ahead(GUARD, P, 5.4, 4.5), [GUARD[0], 4.5, GUARD[1]], 42, punch=0.15, punch_t=0.2),
    fx=[fx('emote', 'MIKS', 0.15, icon='exclaim', dur=0.8), fx('angry', 'MIKS', 0.8)])
say(t + 0.15, 'MIKS', 'You again?!', 0.9)

# 4. she charges up: a purple aura, stronger than before (note 49, «как в рефе делают прям много»: the runes gather at
# her hands while she rubs them, then a burst: a flash, stars flying off both hands, a hard shake; swirls rise from both hands
# and dark smoke on both sides of her while she floats up once more, a second flash on her laugh. Her feet are under
# the frame of this low lens, so no dust: the smoke stands beside her where it is seen; nothing lingers on her face)
_back = ahead(P, GUARD, -0.8)
_side = (GUARD[1] - P[1], -(GUARD[0] - P[0]))
_n = math.hypot(*_side)
AURA = [[round(_back[0] + s * 2.4 * _side[0] / _n, 2), 1.2, round(_back[2] + s * 2.4 * _side[1] / _n, 2)] for s in (1, -1)]
_front = ahead(P, GUARD, 0.3)
PALMS = [[round(_front[0] + s * 2.2 * _side[0] / _n, 2), 2.8, round(_front[2] + s * 2.2 * _side[1] / _n, 2)] for s in (1, -1)]   # her hands spread
t = shot(2.0, {
    'SIS': actor(*P, S_AT_M, 'evil_rub_hands', 'joy', act=[{'t': 0.3, 'pose': 'power_spread', 'lift': 0.3}, {'t': 0.85, 'lift': 0.35, 'dur': 0.4},
                                                          {'t': 1.4, 'pose': 'point_laugh', 'face': 'laugh'}]),
}, cam('SIS', ahead(P, GUARD, 5.6, 3.2), [P[0], 4.3, P[1]], 46, shake=0.6, shake_t=0.32, move='push', amt=0.1),
    fx=[fx('runes', 'SIS', 0.0, dur=1.3, hand='Right', color=PURPLE, rate=16), fx('runes', 'SIS', 0.0, dur=1.3, hand='Left', color=PURPLE, rate=16),
        fx('flash', 'SIS', 0.32, color=[200, 140, 255]),
        {'type': 'crit', 't': 0.34, 'at': PALMS[0], 'color': PURPLE, 'count': 8}, {'type': 'crit', 't': 0.36, 'at': PALMS[1], 'color': PURPLE, 'count': 8},
        fx('spell', 'SIS', 0.35, dur=1.5, hand='Right', color=PURPLE), fx('spell', 'SIS', 0.35, dur=1.5, hand='Left', color=PURPLE),
        {'type': 'smoke', 't': 0.35, 'at': AURA[0], 'dur': 1.5, 'rate': 3, 'color': [120, 60, 180]},
        {'type': 'smoke', 't': 0.4, 'at': AURA[1], 'dur': 1.5, 'rate': 3, 'color': [120, 60, 180]},
        fx('sparkles', 'SIS', 0.4, color=PURPLE, count=10), fx('sparkles', 'SIS', 1.0, color=PINK, count=8),
        fx('flash', 'SIS', 1.4, color=[255, 150, 230], size=3)])
cue(t + 0.3, 'mob/evocation_illager/cast2', -5)
cue(t + 0.32, 'random/explode1', -16)
cue(t + 0.35, 'random/levelup', -10)
cue(t + 0.85, 'mob/evocation_illager/cast1', -10)
cue(t + 1.4, 'random/orb', -10)
say(t + 0.15, 'SIS', 'I got stronger! Hehehe!', 1.5)

# 5. he squares up, from below
t = shot(1.4, {
    'MIKS': actor(*GUARD, M_AT_P, 'angry_fists', 'anger', act=[{'t': 0.4, 'pose': 'cop_stop'}]),
}, cam('MIKS', ahead(GUARD, P, 4.8, 2.0), [GUARD[0], 4.6, GUARD[1]], 46))
say(t + 0.15, 'MIKS', 'Bring it on!', 0.9)

# 6. from the side: a volley of hearts; Mikey jumps out of their way, they burst on the wall
t = shot(2.6, {
    'SIS': actor(*P, S_AT_M, 'cast_hearts', 'anger', act=[{'t': 1.2, 'pose': 'angry_fists'}, {'t': 1.9, 'pose': 'cast_hearts'}]),
    'MIKS': actor(*GUARD, M_AT_P, 'cop_stop', 'anger', act=[{'t': 0.75, 'move': [2.0, -0.4], 'dur': 0.4, 'pose': 'flinch'}, {'t': 0.75, 'lift': 0.9, 'dur': 0.4}, {'t': 1.5, 'pose': 'angry_fists'}]),
}, cam('SIS', [-30.2, 5.2, -0.6], [-42.6, 3.8, -10.3], 50),
    fx=[fx('heart_shot', 'SIS', 0.15, to=[GUARD[0], 3.2, GUARD[1] - 1.6], count=5, gap=0.12, flight=0.7, color=PINK),
        fx('land', 'MIKS', 1.15), fx('drag', 'MIKS', 0.75, dur=0.4, tex='dirt')])
cue(t + 0.15, 'mob/evocation_illager/cast1', -6)
for i in range(5):
    cue(t + 0.85 + i * 0.12, 'random/pop', -9)
say(t + 0.15, 'SIS', 'Take this!', 0.8)

# 7. he grins: missed me!
t = shot(1.4, {
    'MIKS': actor(GUARD[0] + 2.0, GUARD[1] - 0.4, M_AT_P, 'angry_fists', 'smug', act=[{'t': 0.3, 'pose': 'point_laugh', 'face': 'laugh'}]),
}, cam('MIKS', ahead((GUARD[0] + 2.0, GUARD[1] - 0.4), P, 5.0, 4.4), [GUARD[0] + 2.0, 4.2, GUARD[1] - 0.4], 42))
say(t + 0.15, 'MIKS', 'Ha! Missed me!', 1.0)

# 8. he runs at her; she shrinks into a puff and is gone
t = shot(2.2, {
    'MIKS': actor(GUARD[0] + 2.0, GUARD[1] - 0.4, M_AT_P, 'angry_fists', 'anger', act=[{'t': 0.05, 'walk': [list(R)], 'dur': 1.5, 'gait': 'run'}]),
    'SIS': actor(*P, S_AT_M, 'cast_hearts', 'smug', act=[{'t': 1.05, 'pose': 'evil_rub_hands', 'face': 'joy'}, {'t': 1.3, 'grow': 0.05}]),
}, cam('MIKS', [-30.2, 5.2, -0.6], [-42.6, 3.8, -9.0], 50),
    fx=[fx('crumbs', 'MIKS', 0.1, tex='dirt'), fx('kick', 'MIKS', 0.2, tex='dirt'), fx('dust', 'MIKS', 1.55, tex='dirt'), fx('poof', 'SIS', 1.35)])
cue(t + 1.35, 'random/pop', -4)
say(t + 0.15, 'MIKS', "You're not getting past me!", 1.3)

# 9. where did she go?
t = shot(1.4, {
    'MIKS': actor(*R, R_AT_P, 'stand_worried', 'surprise', act=[{'t': 0.3, 'turn': 40, 'dur': 0.3}, {'t': 0.8, 'turn': -80, 'dur': 0.4}]),
}, cam('MIKS', ahead(R, P, 4.6, 4.5), [R[0], 4.4, R[1]], 42),
    fx=[fx('emote', 'MIKS', 0.2, icon='question', dur=1.1)])
say(t + 0.15, 'MIKS', "Huh? Where'd she go?", 1.1)

# 10. behind him, out of a puff: boo!
t = shot(1.4, {
    'SIS': actor(*Q, Q_AT_R, 'evil_rub_hands', 'joy', grow=0.05, act=[{'t': 0.15, 'grow': 1.0}, {'t': 0.6, 'pose': 'scream_arms_up'}]),
    'MIKS': actor(*R, R_AT_P, 'stand_worried', 'surprise', act=[{'t': 0.7, 'turn': 180, 'dur': 0.35, 'pose': 'jolt_startle', 'lift': 0.3}]),
}, cam('SIS', [-40.1, 4.6, -3.3], [-42.9, 4.0, -9.75], 46),
    fx=[fx('poof', 'SIS', 0.15), fx('emote', 'MIKS', 0.75, icon='exclaim', dur=0.6)])
cue(t + 0.15, 'random/pop', -4)
say(t + 0.15, 'SIS', 'Boo!', 0.6)

# 11. close: a blown kiss, one big heart
t = shot(1.6, {
    'SIS': actor(*Q, Q_AT_R, 'scream_arms_up', 'joy', act=[{'t': 0.1, 'pose': 'cast_hearts', 'face': 'wink'}]),
}, cam('SIS', ahead(Q, R, 4.4, 4.4), [Q[0], 4.3, Q[1]], 42, move='push', amt=0.15),
    fx=[fx('heart_shot', 'SIS', 0.5, to='MIKS', count=1, flight=0.9, size=5, color=PINK)])
cue(t + 0.5, 'note/bell', -4)
say(t + 0.15, 'SIS', 'Mwah!', 0.6)

# 12. it hits him: a pink flash, his glasses fly off
t = shot(1.2, {
    'MIKS': actor(*R, R_AT_Q, 'jolt_startle', 'surprise', act=[{'t': 0.25, 'pose': 'flung_back', 'face': 'dizzy', 'lift': 0.4}]),
}, cam('MIKS', ahead(R, Q, 4.6, 4.5), [R[0], 4.4, R[1]], 44, shake=0.5, shake_t=0.25),
    fx=[fx('flash', 'MIKS', 0.2, color=[255, 150, 210]), fx('hearts', 'MIKS', 0.25, dur=0.9, rate=4), fx('poof', 'MIKS', 0.3), fx('dizzy', 'MIKS', 0.25, dur=0.9)])
cue(t + 0.2, 'random/successful_hit', -4)
cue(t + 0.3, 'random/orb', -6)
say(t + 0.1, 'MIKS', 'Wha-?!', 0.5)

# 12b. from above: he lies on his back, dazed, hearts and stars over his head
t = shot(1.6, {
    'MIKC': actor(*R, R_AT_Q + 180, 'lying_back', 'dizzy', act=[{'t': 0.4, 'lift': 0.2}, {'t': 0.6, 'face': 'love'}, {'t': 1.0, 'lift': 0.2}]),
}, cam('MIKC', [R[0] + 2.4, 7.5, R[1] + 3.2], [R[0], 0.6, R[1]], 46, move='push', amt=0.12, back=True),
    fx=[fx('dizzy', 'MIKC', 0.0, dur=1.6), fx('hearts', 'MIKC', 0.6, dur=1.0, rate=2.5)])
cue(t + 0.05, 'damage/fallsmall', -4)
say(t + 0.15, 'MIKC', 'Ugh... hearts... everywhere...', 1.3)

# 13. charmed: heart eyes, a pink bow, hearts round his head
t = shot(2.2, {
    'MIKC': actor(*R, R_AT_Q, 'dizzy_sway', 'love', act=[{'t': 0.7, 'pose': 'proud_chest_out'}, {'t': 1.5, 'turn': 15, 'dur': 0.3}]),
}, cam('MIKC', ahead(R, Q, 5.2, 4.5), [R[0], 4.5, R[1]], 44, move='push', amt=0.1),
    fx=[fx('hearts', 'MIKC', 0.0, dur=2.2, rate=2.5), fx('sparkles', 'MIKC', 0.2, color=PINK)])
cue(t + 0.1, 'note/harp', -8)
cue(t + 0.6, 'note/harp2', -8)
say(t + 0.15, 'MIKC', "Ooh... she's so... pretty...", 1.8)

# 14. she laughs
t = shot(1.6, {
    'SIS': actor(*Q, Q_AT_R, 'evil_rub_hands', 'joy', act=[{'t': 0.2, 'pose': 'laugh_bend', 'face': 'laugh'}, {'t': 1.0, 'pose': 'evil_rub_hands'}]),
}, cam('SIS', ahead(Q, R, 4.6, 4.3), [Q[0], 4.1, Q[1]], 42),
    fx=[fx('sparkles', 'SIS', 0.2, color=PURPLE)])
say(t + 0.15, 'SIS', 'Hehehe! Now you work for ME!', 1.4)

# 15. he bows to her, from the side
t = shot(1.6, {
    'MIKC': actor(*R, R_AT_Q, 'hand_on_chest', 'love', act=[{'t': 0.2, 'pose': 'bow_low'}]),
    'SIS': actor(*Q, Q_AT_R, 'evil_rub_hands', 'joy', act=[{'t': 0.7, 'pose': 'proud_hands_hips', 'face': 'smug'}]),
}, cam('MIKC', [-36.6, 5.0, -4.7], [-42.9, 3.8, -9.75], 46),
    fx=[fx('hearts', 'MIKC', 0.0, dur=1.6, rate=1.5)])
say(t + 0.15, 'MIKC', 'Yes... my queen...', 1.2)

# 16. her plan: she points at the house
t = shot(2.6, {
    'SIS': actor(*Q, Q_AT_R, 'proud_hands_hips', 'smug', act=[{'t': 0.3, 'turn': -100, 'dur': 0.35, 'pose': 'point_forward'}, {'t': 1.6, 'turn': 100, 'dur': 0.3, 'pose': 'evil_rub_hands', 'face': 'joy'}]),
    'MIKC': actor(*R, R_AT_Q, 'bow_low', 'love', act=[{'t': 0.6, 'pose': 'proud_chest_out'}, {'t': 1.6, 'pose': 'hands_hips'}, {'t': 2.2, 'lift': 0.25}]),
}, cam('SIS', [-35.0, 4.6, -10.5], [-42.9, 4.0, -9.75], 46, move='push', amt=0.1),
    fx=[fx('hearts', 'MIKC', 0.0, dur=2.6, rate=1.5)])
say(t + 0.15, 'SIS', "Tomorrow I marry JJ. And you'll help me!", 2.0)

# 17. inside: JJ wakes up
t = shot(1.6, {
    'JJP': scenekit.sleeper(act=[{'t': 0.35, 'eyes': 'open', 'face': 'surprise', 'lift': 0.25}, {'t': 1.0, 'face': 'worry'}]),
}, cam('JJP', [-47.0, 5.2, -31.0], [-50.6, 2.0, -34.6], 46, move='push', amt=0.12, back=True), light=HALL,
    fx=[fx('emote', 'JJP', 0.5, icon='question', dur=1.0)])
say(t + 0.15, 'JJP', 'Huh? Voices?', 1.0)

# 18. at the window: he looks out, through the glass
t = shot(2.4, {
    'JJP': actor(*WIN, 180, 'stand_worried', 'worry', act=[{'t': 0.5, 'pose': 'lean_in'}, {'t': 1.4, 'face': 'fear', 'pose': 'scared_hands_up', 'lift': 0.3}]),
}, cam('JJP', [WIN[0], 4.5, -14.6], [WIN[0], 4.4, WIN[1]], 40, punch=0.2, punch_t=1.4), light=HALL,
    fx=[fx('emote', 'JJP', 1.4, icon='exclaim', dur=0.8), fx('sweat', 'JJP', 1.4)])
cue(t + 1.4, 'note/bass', -3)
say(t + 0.15, 'JJP', 'MIKEY?!', 0.9)

# 19. what he sees: the two under the window, waving up at him (note 50, «более качественно надо рукой помахать
# интересней»: the whole body waves, not the arm alone: both look at JJ in the window, rock from side to side and hop;
# Mikey bounces twice and lands in a puff, she ends the wave with a hand on her heart, hearts over her. She stands half a
# stud farther from him than before: her waving arm went behind his back. A wave ends where its arm passes the middle
# (a cycle of 0.2232 s a half), so the arm goes on into the next pose without a jump)
t = shot(1.6, {
    'SIS': actor(WAVE_S[0] - 0.5, WAVE_S[1], 0, 'wave_hi', 'joy', act=[{'t': 0.0, 'cycle': 'wave', 'cdur': 1.116}, {'t': 0.1, 'lift': 0.3, 'dur': 0.3},
                                                   {'t': 0.1, 'turn': -10, 'dur': 0.3}, {'t': 0.45, 'turn': 18, 'dur': 0.35}, {'t': 0.85, 'turn': -8, 'dur': 0.3},
                                                   {'t': 1.116, 'pose': 'hand_on_chest', 'face': 'love', 'dur': 0.3}, {'t': 1.15, 'lift': 0.2, 'dur': 0.3}]),
    # (his bigger turns happen in the air, on his hops: turned on the ground his soles would slide)
    'MIKC': actor(*WAVE_M, 0, 'wave_hi', 'love', act=[{'t': 0.0, 'cycle': 'wave', 'cdur': 1.6}, {'t': 0.1, 'turn': 8, 'dur': 0.3},
                                                     {'t': 0.55, 'lift': 0.45, 'dur': 0.35}, {'t': 0.58, 'turn': -16, 'dur': 0.28},
                                                     {'t': 1.1, 'lift': 0.3, 'dur': 0.3}, {'t': 1.13, 'turn': 14, 'dur': 0.24}]),
}, cam('SIS', [-48.75, 4.6, -21.2], [-49.2, 3.9, -12.4], 46), light=HALL,
    gaze={'at': [WIN[0], 4.5, WIN[1]], 'who': ['SIS', 'MIKC']},
    fx=[fx('hearts', 'MIKC', 0.0, dur=1.6, rate=2), fx('land', 'MIKC', 0.9, power=0.6), fx('land', 'MIKC', 1.4, power=0.5),
        fx('hearts', 'SIS', 1.15, dur=0.45, rate=3), fx('sparkles', 'SIS', 1.15, color=PINK, count=6)])
cue(t + 1.15, 'note/harp', -10)
say(t + 0.15, 'SIS', 'Good night, my future husband!', 1.4)

# 20. JJ: noooo! (note 51, «можно больше эмоций слез добавить»: he screams with his arms up and the wailing face, streams
# down both cheeks, panic drops fly off his head, then he breaks down, his shoulders heaving with each sob, two fountains
# of tears; he keeps looking at the two below, so his bowed head does not hide his face; the lens creeps in on his face
# instead of backing away)
t = shot(2.6, {
    'JJP': actor(*WIN, 180, 'scared_hands_up', 'cry2', act=[{'t': 0.05, 'pose': 'scream_arms_up', 'lift': 0.3}, {'t': 1.0, 'pose': 'cry_standing', 'dur': 0.35},
                                                        {'t': 1.45, 'lift': 0.12, 'dur': 0.25}, {'t': 1.8, 'lift': 0.12, 'dur': 0.25}, {'t': 2.15, 'lift': 0.12, 'dur': 0.25}]),
}, cam('JJP', [WIN[0], 4.5, -14.6], [WIN[0], 4.6, WIN[1]], 44, shake=0.5, shake_t=0.3, move='push', amt=0.15), light=HALL,
    gaze={'at': [-49.2, 4.0, -12.4], 'who': ['JJP']},
    fx=[fx('tears', 'JJP', 0.1, dur=2.5, rate=14, color=[150, 215, 255]), fx('tears', 'JJP', 0.9, dur=1.7, rate=10, color=[150, 215, 255]),
        fx('sweat', 'JJP', 0.25)])
say(t + 0.1, 'JJP', 'Noooooo!', 1.0)

plan = {
    'id': 'scene3-charmed',
    'fps': 30, 'width': 1280, 'height': 720,
    'steps': {'look': 'reference'},
    'life': True,
    'cast': {
        'MIKS': {'role': 'mikey_suit', 'outfit': 1},
        'MIKC': {'role': 'mikey_charmed', 'outfit': 1},
        'SIS': {'role': 'jj_sister_dark', 'outfit': 1},
        'JJP': {'role': 'jj_pajama', 'outfit': 1},
    },
    'speakers': {'JJP': {'color': '#5fc8ff'}, 'MIKS': {'color': '#9be15d'}, 'MIKC': {'color': '#ff8fc8'}, 'SIS': {'color': '#c88cff'}},
    'shots': shots,
    'lines': lines,
    'audio': {
        'cues': cues,
        'steps': {'grass': [snd(f'step/grass{i}') for i in range(1, 7)], 'wood': [snd(f'step/wood{i}') for i in range(1, 7)],
                  'woodIn': [[-52.5, -37.5, -32.5, -20.0]], 'gain': -12},
        'sources': {'game': SND},
    },
    'accept': [{'gap': 'slide SIS@8', 'why': 'она сжимается в облачко дыма: ступни сходятся к середине, это трюк'},
               {'gap': 'slide SIS@10', 'why': 'она вырастает из облачка дыма за его спиной: ступни расходятся, это трюк'}]
              + [{'gap': f'{k} JJP@{i}', 'why': 'JJ спит в кровати, его видно в окно с улицы: фон, не действие'} for i in OUTSIDE for k in ('idle', 'frozen')],
}
os.makedirs(OUT, exist_ok=True)
with open(os.path.join(OUT, 'plan.json'), 'w', encoding='utf-8') as f:
    json.dump(plan, f, ensure_ascii=False, indent=1)
print(f'scene3: {len(shots)} shots, {T[0]:.1f} s, {len(lines)} lines, {len(cues)} sounds -> {OUT}')
