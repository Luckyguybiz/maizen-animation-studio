"""The second scene of the first video: 39 seconds, the night after the first scene, at JJ's house.

Our own story on the pattern of the reference's night part (Takuto, 6:06-7:04: the bodyguard at the house at night, the
dark sister at the window of the sleeping JJ, the bodyguard drives her off): Mikey dozes off standing at his post, the
dark sister sneaks past him to the bedroom window and sends a love spell at the sleeping JJ, Mikey wakes up and runs at
her, she strikes with dark magic, he pushes her off, she falls dizzy and runs away; JJ sleeps on. Not a copy of their
scene: our places, our lines, our shots, no weapon.

Coordinates in studs (1 block = 2.5 studs): JJ's house walls x -55..-32.5, z -40..-17.5 (the south wall z -20..-17.5),
the door x -45..-40, the bedroom's south-west window x -52.5..-47.5 at height 2.5..7.5, the bed by the north wall.

    python make-scene2.py  ->  ../scenes/scene2/plan.json
"""
import json
import os

import scenekit
from scenekit import with_doors

HERE = os.path.dirname(os.path.abspath(__file__))
SERIES = os.path.dirname(HERE)
OUT = os.path.join(SERIES, 'scenes', 'scene2')
SND = os.path.join(SERIES, 'sounds').replace('\\', '/')


def snd(name):
    return f'{SND}/{name}.ogg'


B = 2.5
BED = (-51.25, -35.0)
BED_TOP = 9 / 16 * B
MOON, HALL = 'blocky-moon', 'blocky-night-hall'
PURPLE = [150, 60, 200]

GUARD = (-38.3, -15.6)                  # Mikey's post by the door (the first scene)
S0, S1, S2 = (-62.5, -13.8), (-56.0, -13.4), (-51.25, -15.5)   # S2: her face in the middle of a pane, not behind the bar   # the sister's way: the corner, past the house, the window
FIGHT = (-46.3, -15.0)                  # where Mikey stops in front of her
FIGHT0 = (-41.3, -15.0)                 # where his run is when he starts the slide (B4)
FIGHT2 = (-48.6, -15.1)                 # where his lunge of the push takes him: his hands on her (the owner, 24.11, shot 18)
SLEEPER = dict(x=BED[0] + 0.65, z=BED[1] + 1.2, dy=BED_TOP + 0.45)
DX2, DZ2 = FIGHT2[0] - FIGHT[0], FIGHT2[1] - FIGHT[1]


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
OUTSIDE = []                            # the night shots outside where JJ sleeps in the window
T = [0.0]



ACCEPT = []   # gaps accepted at a shot (the sheets of 26.11)

def shot(dur, actors, c, fx=None, light=MOON, **kw):
    s = {'dur': dur, 'at': [0, 0, 0, 0], 'actors': actors, 'cam': c, 'light': light}
    if fx:
        s['fx'] = fx
    s.update(kw)
    if light == MOON and 'JJP' not in actors:
        actors['JJP'] = scenekit.sleeper()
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


def sleeper(face='calm', act=None):
    # JJ in his pajamas asleep flat in his bed (scenekit): the snore tips the head back, so it lies bent a little forward
    a = scenekit.sleeper(act=act or [{'t': 0.0, 'do': 'snore'}])
    a['face'] = face
    return a


# 1. night: the house in the moonlight, Mikey on guard
t = shot(2.4, {
    'MIKS': actor(*GUARD, 180, 'arms_crossed', 'calm', act=[{'t': 0.8, 'turn': 35, 'dur': 0.35}, {'t': 1.6, 'turn': -35, 'dur': 0.35}]),
}, cam('MIKS', [-34.8, 6.0, -5.6], [-42.0, 4.0, -15.0], 46, move='push', amt=0.12), establish=True)
say(t + 0.15, 'MIKS', 'All quiet.', 1.0)

# 2. he yawns
t = shot(1.8, {
    'MIKS': actor(*GUARD, 180, 'arms_crossed', 'calm', act=[{'t': 0.25, 'pose': 'arms_up', 'face': 'laugh'}, {'t': 1.2, 'pose': 'sad_slump', 'face': 'calm'}]),
}, cam('MIKS', [-37.0, 4.6, -10.0], [-38.3, 4.4, -15.6], 42, move='push', amt=0.1))
say(t + 0.15, 'MIKS', 'Yaaawn...', 1.0)

# 3. ... and falls asleep standing
t = shot(2.0, {
    'MIKS': actor(*GUARD, 180, 'sad_slump', 'closed', act=[{'t': 0.0, 'do': 'snore'}]),
    # the sister already waits round the corner where shot 4 finds her (the vanish check, 26.11: her place is in frame)
    'SIS': actor(-62.5, -13.8, -115, 'hide_peek', 'smug'),
}, cam('MIKS', [-30.5, 6.4, -11.0], [-38.3, 4.2, -15.6], 40, move='push', amt=0.12))
say(t + 0.15, 'MIKS', 'Mmm, five more minutes.', 1.7)

# 4. the dark sister peeks round the corner, giggles with a hop and tiptoes on: a slow run bent forward (the steps of a
#    run lift the knees high and leave the ground between them: the bounce of a cartoon sneak), one arm before her and
#    one behind (the owner, 24.11: the walk wanted more life and character than a glide in one pose)
t = shot(2.4, {
    'SIS': actor(*S0, -115, 'hide_peek', 'smug', act=[
        {'t': 0.3, 'pose': 'evil_rub_hands', 'face': 'laugh', 'lift': 0.3, 'dur': 0.28},
        # the bent legs of the sneak only while the steps carry her: standing on them, the feet would slide
        {'t': 0.72, 'walk': [list(S1)], 'dur': 1.4, 'gait': 'run'},
        {'t': 0.74, 'pose': 'sneak', 'face': 'smug', 'dur': 0.2},
        {'t': 1.85, 'pose': 'vamp_creep', 'face': 'joy', 'dur': 0.25},
    ]),
}, cam('SIS', [-50.0, 3.0, -10.4], [-59.0, 3.8, -12.4], 44, move='pull', amt=0.1),
    fx=[fx('sparkles', 'SIS', 0.3, color=PURPLE), fx('crumbs', 'SIS', 0.77, tex='dirt'), fx('kick', 'SIS', 0.87, tex='dirt'), fx('dust', 'SIS', 2.12, tex='dirt')])
cue(t + 0.3, 'note/bass', -8)   # her giggle with a hop, in place of the cut line (the scenarist 25.11)

# 5. she hushes us with a wink
t = shot(1.4, {
    'SIS': actor(*S1, -67, 'vamp_creep', 'joy', act=[
        {'t': 0.1, 'pose': 'look_left', 'face': 'worry'},
        {'t': 0.45, 'pose': 'look_right'},
        {'t': 0.8, 'pose': 'evil_rub_hands', 'face': 'wink'},
    ]),
}, cam('SIS', [-51.6, 4.2, -15.2], [-56.0, 4.1, -13.4], 40, move='push', amt=0.18))
say(t + 0.2, 'SIS', 'Shhh...', 0.8)

# B1 (the scenarist 25.11, in place of the cut "he's asleep" and "Sweet dreams, bodyguard"): she tiptoes up to the
#    guard asleep on his feet and waves her hand before his dark glasses: nothing
NEAR = (-39.6, -13.0)                   # the sister before the sleeping Mikey, a little to his right
t = shot(2.5, {
    'MIKS': actor(*GUARD, 180, 'sad_slump', 'closed', act=[{'t': 0.0, 'do': 'snore'}]),
    'SIS': actor(-45.0, -13.2, -90, 'sneak', 'smug', act=[
        {'t': 0.05, 'walk': [list(NEAR)], 'dur': 0.9, 'gait': 'run'},
        {'t': 1.0, 'pose': 'evil_rub_hands', 'dur': 0.2},
        {'t': 1.05, 'turn': 55, 'dur': 0.3},
        {'t': 1.4, 'pose': 'wave_hi', 'face': 'joy', 'dur': 0.2},
        {'t': 2.1, 'pose': 'evil_rub_hands', 'face': 'smug', 'dur': 0.2},
    ]),
}, cam('SIS', [-31.0, 5.6, -5.5], [-40.0, 3.8, -14.4], 46, move='push', amt=0.08),
    fx=[fx('crumbs', 'SIS', 0.1, tex='dirt'), fx('kick', 'SIS', 0.2, tex='dirt'), fx('dust', 'SIS', 0.95, tex='dirt')])
cue(t + 1.4, 'note/bass', -6)
cue(t + 1.9, 'note/bass', -8)

# B2: close, from his side: her finger pokes his cheek; he only snores and his head nods
t = shot(1.5, {
    'MIKS': actor(*GUARD, 180, 'sad_slump', 'closed', act=[{'t': 0.0, 'do': 'snore'}, {'t': 0.45, 'lift': 0.1, 'dur': 0.3}]),
    'SIS': actor(*NEAR, -35, 'evil_rub_hands', 'smug', act=[{'t': 0.2, 'pose': 'point_forward', 'face': 'joy', 'dur': 0.2},
                                                           {'t': 0.9, 'pose': 'hand_to_mouth', 'face': 'laugh', 'dur': 0.2}]),
}, cam('MIKS', [-34.6, 4.8, -11.2], [-38.6, 4.3, -15.0], 40, move='push', amt=0.1),
    fx=[fx('note', 'MIKS', 0.6, dur=0.6)])
cue(t + 0.4, 'random/pop', -8)

# 6. she tiptoes past the sleeping guard to the bedroom window, the same bouncing sneak, snickering
ACCEPT.append({'gap': f'empty@{len(shots)}', 'why': 'немая реакция лица 1.5 с со сменой выражения: ночная пауза сцены'})
t = shot(2.2, {
    'SIS': actor(*NEAR, 78, 'evil_rub_hands', 'wink', act=[
        {'t': 0.1, 'walk': [list(S2)], 'dur': 1.6, 'gait': 'run'},
        {'t': 0.12, 'pose': 'sneak', 'face': 'smug', 'dur': 0.2},
        {'t': 0.75, 'face': 'laugh'},
        {'t': 1.35, 'face': 'smug'},
        # straight legs again before the turn: a turn on the spot is stepped only on them (bent ones slid round)
        {'t': 1.42, 'pose': 'evil_rub_hands', 'dur': 0.25},
        {'t': 1.75, 'turn': -78, 'dur': 0.3},
    ]),
    'MIKS': actor(*GUARD, 180, 'sad_slump', 'closed', act=[{'t': 0.0, 'do': 'snore'}]),
}, cam('SIS', [-46.0, 6.5, 2.0], [-46.0, 3.5, -15.0], 50, move='push', amt=0.08),
    fx=[fx('crumbs', 'SIS', 0.12, tex='dirt'), fx('kick', 'SIS', 0.2, tex='dirt'), fx('kick', 'SIS', 0.8, tex='dirt'), fx('dust', 'SIS', 1.7, tex='dirt')])
cue(t + 0.75, 'note/bass', -10)

# 7. inside: her face comes up at the window, her eyes turn to hearts
t = shot(1.8, {
    'SIS': actor(*S2, 0, 'evil_rub_hands', 'smug', act=[{'t': 0.4, 'face': 'love', 'lift': 0.25}, {'t': 1.0, 'pose': 'hide_peek'}]),
}, cam('SIS', [-51.25, 4.4, -24.0], [-51.25, 4.3, -16.0], 40, move='push', amt=0.15), light=HALL,
    fx=[fx('hearts', 'SIS', 0.4, dur=1.2, rate=3)])
cue(t + 0.4, 'note/bass', -3)
cue(t + 0.8, 'note/bass', -4)
WINDOW_IN = len(shots)                  # the shot through the glass (accepted below; was film.py OLD_PATCH 'accept' veil SIS@7)

# B3 (the scenarist 25.11, in place of "Hello, my sweet JJ..."): full, outside by the window: she leans in to the glass
#    towards the sleeping JJ, a ball of pink hearts grows in her palms
t = shot(2.0, {
    'SIS': actor(*S2, 0, 'hide_peek', 'love', act=[{'t': 0.2, 'pose': 'lean_in', 'face': 'love', 'dur': 0.3},
                                                   {'t': 0.9, 'pose': 'cast_hearts', 'face': 'joy', 'dur': 0.3},
                                                   {'t': 1.5, 'face': 'laugh', 'lift': 0.15, 'dur': 0.3}]),
    # the guard still asleep at the door, far right (the vanish check, 26.11: his place is in frame)
    'MIKS': actor(*GUARD, 180, 'sad_slump', 'closed', act=[{'t': 0.0, 'do': 'snore'}]),
}, cam('SIS', [-56.5, 4.6, -10.0], [-51.25, 3.6, -15.8], 46, move='push', amt=0.1),
    fx=[fx('runes', 'SIS', 0.9, dur=1.0, hand='Right', color=[255, 120, 200]), fx('hearts', 'SIS', 0.5, dur=1.4, rate=4)])
cue(t + 0.9, 'mob/evocation_illager/cast1', -14)

# 8. from the side: she sends a volley of hearts through the glass
t = shot(1.8, {
    'SIS': actor(*S2, 0, 'cast_hearts', 'love', act=[{'t': 1.0, 'lift': 0.3, 'face': 'laugh'}]),
}, cam('SIS', [-57.0, 4.4, -15.2], [-51.25, 4.2, -16.0], 44),
    fx=[fx('heart_shot', 'SIS', 0.2, to=[-51.0, 3.5, -30.0], count=6, gap=0.12, flight=0.8, size=1.8)])
say(t + 0.1, 'SIS', 'Fall in love with ME, JJ!', 1.6)
cue(t + 0.15, 'mob/evocation_illager/cast1', -8)
cue(t + 0.6, 'note/pling', -8)

# 8b. ... and inside, from beside the bed: the hearts come in through the window and fall on the sleeping JJ
t = shot(1.8, {
    'JJP': sleeper('calm'),
    'SIS': actor(*S2, 0, 'cast_hearts', 'joy', act=[{'t': 0.5, 'pose': 'evil_rub_hands', 'face': 'smug', 'lift': 0.25}, {'t': 1.1, 'pose': 'cast_hearts', 'face': 'laugh'}]),
}, cam('JJP', [-41.0, 6.5, -34.5], [-51.0, 2.4, -30.5], 58, move='push', amt=0.1, back=True), light=HALL,
    fx=[fx('heart_shot', 'SIS', 0.0, to=[-51.25, 2.6, -33.6], count=7, gap=0.14, flight=0.9, size=2.0)])
cue(t + 0.1, 'note/pling', -8)
cue(t + 0.9, 'note/icechime', -10)

# 9. inside: the hearts float over the sleeping JJ, he smiles in his sleep (the line «Mmm... hehe...» cut, the scenarist
#    25.11). The owner (#54): his eyes stay shut while the sister charms him; the face «closed», «joy» has no picture
#    with the eyes shut (was film.py OLD_PATCH 'set' 10)
t = shot(1.8, {
    # he stirs in his dream: the scenarist's «turns over» as a shrug and a wriggle in the bed (the sleep pose has no side)
    'JJP': dict(sleeper('closed', act=[{'t': 0.0, 'do': 'snore'}, {'t': 0.3, 'lift': 0.15, 'dur': 0.3}, {'t': 0.8, 'lift': 0.18, 'dur': 0.35},
                                       {'t': 1.35, 'lift': 0.12, 'dur': 0.3}]), eyes='closed'),
}, cam('JJP', [-45.5, 6.4, -28.0], [-50.8, 2.0, -34.6], 44, move='push', amt=0.12, back=True), light=HALL,
    fx=[fx('hearts', 'JJP', 0.0, dur=1.8, rate=3), fx('note', 'JJP', 0.8, dur=0.6, color=[255, 120, 200])])
cue(t + 0.8, 'note/harp2', -10)

# 10. Mikey wakes with a start
t = shot(1.4, {
    'MIKS': actor(*GUARD, 180, 'sad_slump', 'closed', act=[{'t': 0.25, 'pose': 'jolt_startle', 'face': 'surprise', 'lift': 0.45}]),
}, cam('MIKS', [-40.0, 4.6, -10.85], [-38.3, 4.6, -15.6], 40, punch=0.15, punch_t=0.3),
    fx=[fx('emote', 'MIKS', 0.3, icon='exclaim', dur=1.0)])
cue(t + 0.25, 'random/orb', -6)
say(t + 0.15, 'MIKS', 'Huh?!', 0.6)

# 11. what he sees: the sister at the window, casting
t = shot(1.4, {
    'SIS': actor(*S2, 0, 'cast_hearts', 'joy', act=[{'t': 0.2, 'face': 'laugh'}, {'t': 0.7, 'pose': 'evil_rub_hands', 'face': 'smug'}]),
}, cam('SIS', [-41.0, 4.8, -12.4], [-51.25, 4.2, -15.5], 40, move='push', amt=0.25),
    fx=[fx('spell', 'SIS', 0.0, dur=1.4, hand='Right')])
cue(t + 0.2, 'mob/evocation_illager/cast1', -12)   # her giggle on the face only (the line cut, the scenarist 25.11)

# 12. Mikey, angry, points and shouts
t = shot(1.6, {
    # the hop at the end (was film.py OLD_PATCH 'acts' 13)
    'MIKS': actor(*GUARD, 90, 'angry_fists', 'anger', act=[{'t': 0.15, 'pose': 'angry_shout_point'}, {'t': 1.1, 'lift': 0.14, 'dur': 0.35}]),
}, cam('MIKS', [-42.6, 4.6, -14.0], [-38.3, 4.5, -15.6], 42, shake=0.3, shake_t=0.2))
say(t + 0.1, 'MIKS', 'HEY! Get away from JJ!', 1.4)

# 13. she spins round, caught: from her giggle over the spell to the start of the surprise to a guilty "uh-oh" (the
#     owner, 24.11: her eyes stayed the same all through the scene)
t = shot(1.4, {
    'SIS': actor(*S2, 0, 'cast_hearts', 'laugh', act=[{'t': 0.05, 'turn': -90, 'dur': 0.3}, {'t': 0.33, 'face': 'surprise'},
                                                      {'t': 0.4, 'pose': 'jolt_startle', 'lift': 0.4},
                                                      {'t': 0.95, 'pose': 'stand_worried', 'face': 'worry', 'dur': 0.3}]),
}, cam('SIS', [-47.0, 4.4, -14.6], [-51.25, 4.3, -15.5], 42),
    fx=[fx('emote', 'SIS', 0.45, icon='exclaim', dur=0.9)])
say(t + 0.15, 'SIS', 'Uh-oh!', 0.7)

# 14. Mikey runs at her; she squares up and charges her magic with a wicked grin
t = shot(2.4, {
    'MIKS': actor(*GUARD, 90, 'angry_fists', 'anger', act=[{'t': 0.1, 'walk': [list(FIGHT0)], 'dur': 1.2, 'gait': 'run'}]),
    'SIS': actor(*S2, -90, 'stand_worried', 'worry', act=[{'t': 0.5, 'pose': 'angry_fists', 'face': 'anger'}, {'t': 1.5, 'pose': 'power_spread', 'face': 'smug'}]),
}, cam('MIKS', [-44.0, 6.0, -3.0], [-46.0, 3.6, -15.6], 56, move='drift_l', amt=0.1),
    fx=[fx('runes', 'SIS', 1.5, dur=0.9, hand='Right', color=PURPLE), fx('crumbs', 'MIKS', 0.15, tex='dirt'), fx('kick', 'MIKS', 0.25, tex='dirt'),
        fx('dust', 'MIKS', 1.5, tex='dirt'), fx('angry', 'SIS', 0.5)])
cue(t + 1.5, 'mob/evocation_illager/cast2', -6)

# B4 (the scenarist 25.11, in place of "You're not getting JJ!"): wide: the last steps of his run, he slides along the
#    ground and plants himself before her, arms out: nobody gets to JJ
t = shot(2.5, {
    'MIKS': actor(*FIGHT0, 90, 'angry_fists', 'anger', act=[{'t': 0.05, 'walk': [[FIGHT[0] + 1.2, FIGHT[1]]], 'dur': 0.3, 'gait': 'run'},
                                                           {'t': 0.4, 'move': [-1.2, 0.0], 'dur': 0.35},
                                                           {'t': 0.45, 'pose': 'cop_stop', 'face': 'anger', 'dur': 0.2},
                                                           {'t': 1.0, 'pose': 'power_spread', 'face': 'anger', 'dur': 0.25},
                                                           {'t': 1.9, 'lift': 0.12, 'dur': 0.3}]),
    'SIS': actor(*S2, -90, 'power_spread', 'smug', act=[{'t': 0.5, 'face': 'surprise', 'lift': 0.2, 'dur': 0.25}, {'t': 0.9, 'turn': 15, 'dur': 0.25},
                                                       {'t': 1.4, 'pose': 'angry_fists', 'face': 'anger', 'dur': 0.2}, {'t': 1.8, 'turn': -15, 'dur': 0.25},
                                                       {'t': 2.1, 'pose': 'power_spread', 'dur': 0.25}]),
}, cam('MIKS', [-47.5, 6.6, -2.5], [-48.2, 3.4, -15.4], 54),
    fx=[fx('crumbs', 'MIKS', 0.07, tex='dirt'), fx('drag', 'MIKS', 0.35, dur=0.4, tex='dirt'), fx('dust', 'MIKS', 0.4, tex='dirt'),
        fx('dust', 'MIKS', 0.75, tex='dirt'), fx('angry', 'MIKS', 1.0), fx('angry', 'SIS', 1.4)])
cue(t + 0.45, 'random/bow', -6)
cue(t + 1.0, 'note/bass', -8)

# 15. face to face, from the side: she strikes with dark magic
t = shot(1.6, {
    'MIKS': actor(*FIGHT, 90, 'cop_stop', 'anger', act=[{'t': 0.6, 'pose': 'flinch', 'face': 'surprise'}]),
    'SIS': actor(*S2, -90, 'power_spread', 'anger', act=[{'t': 0.1, 'face': 'shout'}, {'t': 0.5, 'pose': 'push_hands'}]),
}, cam('SIS', [-48.8, 4.6, -9.4], [-48.8, 4.0, -15.6], 48),
    fx=[fx('spell', 'SIS', 0.0, dur=1.0, hand='Right', color=PURPLE), fx('spell', 'SIS', 0.0, dur=1.0, hand='Left', color=PURPLE)])
say(t + 0.1, 'SIS', 'Stay out of this, turtle!', 1.5)
cue(t + 0.5, 'random/fizz', -6)

# 16. a flash: Mikey leans back under it. Seen from her side (over her shoulder, the lens south of the two as in every
#     shot of the fight: she on the left, he on the right), so the next shot, from his side, is a clear change of view
#     and not a jump (the owner, 24.11, shot 18: «резко как-то меняется кадр не очень понятно»)
t = shot(1.0, {
    'MIKS': actor(*FIGHT, 90, 'flinch', 'surprise', act=[{'t': 0.1, 'pose': 'recoil_back', 'face': 'fear', 'lift': 0.3}]),
    'SIS': actor(*S2, -90, 'push_hands', 'shout', act=[{'t': 0.5, 'face': 'laugh'}]),
}, cam('MIKS', [-55.4, 5.4, -10.6], [-47.0, 3.8, -15.0], 46, shake=0.5, shake_t=0.1),
    fx=[fx('flash', 'SIS', 0.08, color=[200, 140, 255]), fx('sweat', 'MIKS', 0.1), fx('smoke', 'MIKS', 0.2)])
cue(t + 0.08, 'random/explode1', -14)

# B5 (the scenarist 25.11, in place of "Whoa!"): close: a volley of her hearts hits his dark glasses and bounces off up
#    into the sky, the glasses clink
EYES = [FIGHT[0] - 0.3, 4.5, FIGHT[1]]
t = shot(1.5, {
    'MIKS': actor(*FIGHT, 90, 'recoil_back', 'fear', act=[{'t': 0.28, 'pose': 'flinch', 'lift': 0.15, 'dur': 0.15}, {'t': 0.9, 'face': 'surprise'},
                                                          {'t': 1.1, 'pose': 'recoil_back', 'face': 'anger', 'dur': 0.25}]),
}, cam('MIKS', [-49.6, 4.9, -11.6], [-46.3, 4.2, -15.0], 38),
    # (a volley from a point: the field «at» of the effect, set after fx() whose own «at» is the time)
    fx=[dict(fx('heart_shot', 'MIKS', 0.0, to=EYES, count=4, gap=0.1, flight=0.3, size=1.6), at=[S2[0] + 1.0, 4.4, S2[1]]),
        dict(fx('heart_shot', 'MIKS', 0.35, to=[FIGHT[0] - 1.0, 11.0, FIGHT[1] + 1.0], count=4, gap=0.1, flight=0.5, size=1.4), at=EYES),
        fx('sparkles', 'MIKS', 0.35), fx('angry', 'MIKS', 1.1)])
cue(t + 0.3, 'random/orb', -4)
cue(t + 0.5, 'random/orb', -8)

# 17. his turn, from his side: out of the lean he lunges in and his hands land on her; she still laughs, then the blow
#     wipes the grin off her face
ACCEPT.append({'gap': f'empty@{len(shots)}', 'why': 'немая реакция лица 1.5 с со сменой выражения: ночная пауза сцены'})
t = shot(1.6, {
    'MIKS': actor(*FIGHT, 90, 'recoil_back', 'fear', act=[{'t': 0.1, 'face': 'anger'},
                                                          {'t': 0.18, 'pose': 'push_hands', 'face': 'shout', 'dur': 0.2},
                                                          {'t': 0.18, 'walk': [list(FIGHT2)], 'dur': 0.32, 'gait': 'run'}]),
    'SIS': actor(*S2, -90, 'push_hands', 'laugh', act=[{'t': 0.45, 'pose': 'flinch', 'face': 'surprise', 'lift': 0.25}]),
}, cam('MIKS', [-46.8, 4.7, -7.8], [-49.0, 3.8, -15.3], 48, punch=0.15, punch_t=0.45),
    fx=[fx('angry', 'MIKS', 0.1), fx('crumbs', 'MIKS', 0.2, tex='dirt'), fx('kick', 'MIKS', 0.25, tex='dirt'), fx('sweep', 'MIKS', 0.42),
        fx('crit', 'SIS', 0.47), fx('dust', 'MIKS', 0.5, tex='dirt')])
cue(t + 0.45, 'random/successful_hit', -4)
say(t + 0.1, 'MIKS', 'Not on my watch!', 1.2)

# 18. she flies back and falls
t = shot(1.6, {
    'SIS': actor(*S2, -90, 'push_hands', 'surprise', act=[{'t': 0.0, 'pose': 'flung_back', 'move': [-2.5, 0.2], 'dur': 0.45, 'face': 'dizzy'},
                                                      {'t': 0.0, 'lift': 0.8, 'dur': 0.45}, {'t': 0.45, 'tip': 80, 'dur': 0.3}]),
    'MIKS': actor(*FIGHT2, 90, 'push_hands', 'anger', act=[{'t': 0.6, 'pose': 'fist_pump', 'face': 'smug'}]),
}, cam('SIS', [-48.2, 7.2, -4.0], [-50.2, 2.6, -15.2], 56, shake=0.3, shake_t=0.75),
    fx=[fx('crit', 'SIS', 0.05), fx('drag', 'SIS', 0.0, dur=0.45, tex='dirt'), fx('dizzy', 'SIS', 0.0, dur=1.6), fx('land', 'SIS', 0.45), fx('dust', 'SIS', 0.75, tex='dirt')])
cue(t + 0.05, 'damage/hit1', -4)
cue(t + 0.75, 'damage/fallsmall', -4)

# 19. she gets up, dizzy
t = shot(1.6, {
    'SIS': actor(S2[0] - 2.5, S2[1] + 0.2, -90, 'dizzy_sway', 'dizzy', act=[{'t': 0.4, 'turn': 20, 'dur': 0.3}, {'t': 0.9, 'turn': -30, 'dur': 0.35},
                                                                         {'t': 1.3, 'face': 'anger'}, {'t': 1.35, 'turn': 10, 'dur': 0.2}]),
}, cam('SIS', [-49.0, 4.5, -14.7], [-53.75, 4.1, -15.3], 42),
    fx=[fx('dizzy', 'SIS', 0.0, dur=1.3), fx('angry', 'SIS', 1.3)])
say(t + 0.2, 'SIS', 'Ugh... my head...', 1.1)

# 20. over Mikey's shoulder (he stands his ground in the front, hands on hips): she shakes her fist at him and yells,
#     then runs away into the night and grows small in the dark, all the time in the frame (the owner, 24.11, shot 21:
#     the wide shot was strange, both of them small, and the run left the frame)
t = shot(2.0, {
    'SIS': actor(S2[0] - 2.5, S2[1] + 0.2, -90, 'angry_fists', 'anger', act=[
        {'t': 0.08, 'pose': 'angry_shout_point', 'face': 'shout', 'dur': 0.15},
        {'t': 0.36, 'pose': 'angry_fists', 'lift': 0.18, 'dur': 0.18},
        {'t': 0.55, 'pose': 'angry_shout_point', 'dur': 0.12},
        {'t': 0.8, 'pose': 'angry_fists', 'dur': 0.15},
        {'t': 0.8, 'walk': [[-64.5, -9.0]], 'dur': 1.15, 'gait': 'run'}]),
    # he laughs at her, his shoulders bob, his head follows her run (gaze)
    'MIKS': actor(*FIGHT2, 90, 'proud_hands_hips', 'smug', act=[{'t': 0.35, 'face': 'laugh', 'lift': 0.14, 'dur': 0.22},
                                                                {'t': 0.65, 'lift': 0.12, 'dur': 0.22}, {'t': 0.95, 'lift': 0.1, 'dur': 0.22},
                                                                {'t': 1.4, 'face': 'smug'}]),
}, cam('SIS', [-43.4, 5.0, -11.2], [-60.0, 3.4, -15.8], 44, move='push', amt=0.06),
    fx=[fx('angry', 'SIS', 0.1), fx('crumbs', 'SIS', 0.85, tex='dirt'), fx('kick', 'SIS', 1.1, tex='dirt'), fx('dust', 'SIS', 1.85, tex='dirt')],
    gaze={'on': 'SIS', 'who': ['MIKS']})
say(t + 0.05, 'SIS', "I'll be back, JJ!", 1.1)

# 21. Mikey dusts his hands
t = shot(1.6, {
    'MIKS': actor(*FIGHT2, 90, 'proud_hands_hips', 'smug', act=[{'t': 0.6, 'pose': 'arms_crossed_smug'}]),
}, cam('MIKS', [-49.5 + DX2, 4.6, -11.7 + DZ2], [-46.3 + DX2, 4.4, -15.0 + DZ2], 42, move='push', amt=0.08))
say(t + 0.1, 'MIKS', 'And stay away from my best friend!', 1.4)

# 22. inside: JJ sleeps on, the hearts gone
#     (1.9 s: the next scene speaks sooner, the norm of silence; was film.py OLD_PATCH 'durs' 23)
t = shot(1.9, {
    'JJP': sleeper('calm'),
}, cam('JJP', [-47.0, 5.2, -31.0], [-50.6, 2.0, -34.6], 46, move='push', amt=0.1, back=True), light=HALL)
say(t + 0.2, 'JJP', 'Mmm...', 1.0)

# 23. Mikey turns to us: all safe
t = shot(1.0, {
    'MIKS': actor(*FIGHT2, 180, 'arms_crossed_smug', 'smug', act=[{'t': 0.3, 'pose': 'fist_pump', 'face': 'wink'}]),
}, cam('MIKS', [-46.3 + DX2, 4.6, -10.45 + DZ2], [-46.3 + DX2, 4.5, -15.0 + DZ2], 42, move='push', amt=0.08),
    fx=[fx('emote', 'MIKS', 0.3, icon='like', dur=0.7), fx('sparkles', 'MIKS', 0.3)])
cue(t + 0.3, 'random/levelup', -12)

plan = {
    'id': 'scene2-night-guard',
    'fps': 30, 'width': 1280, 'height': 720,
    'steps': {'look': 'reference'},
    'life': True,
    'cast': {
        'MIKS': {'role': 'mikey_suit', 'outfit': 1},
        'SIS': {'role': 'jj_sister_dark', 'outfit': 1},
        'JJP': {'role': 'jj_pajama', 'outfit': 1},
    },
    'speakers': {'JJP': {'color': '#5fc8ff'}, 'MIKS': {'color': '#9be15d'}, 'SIS': {'color': '#c88cff'}},
    'shots': shots,
    'lines': lines,
    'audio': {
        'cues': cues,
        'steps': {'grass': [snd(f'step/grass{i}') for i in range(1, 7)], 'wood': [snd(f'step/wood{i}') for i in range(1, 7)],
                  'woodIn': [[-52.5, -37.5, -32.5, -20.0]], 'gain': -12},
        'sources': {'game': SND},
    },
    'accept': ACCEPT + [{'gap': f'{k} JJP@{i}', 'why': 'JJ спит в кровати, его видно в окно с улицы: фон, не действие'} for i in OUTSIDE for k in ('idle', 'frozen')]
    + [{'gap': f'veil SIS@{WINDOW_IN}', 'why': 'сестра заглядывает в окно снаружи, кадр из комнаты: стекло между объективом и ней по замыслу'}]
    + [{'gap': 'slide SIS@6', 'why': 'сестра на цыпочках подкрадывается к Майки: ступни сдвигаются на 0,36 стада за 6 стад пути'}],
}
os.makedirs(OUT, exist_ok=True)
with open(os.path.join(OUT, 'plan.json'), 'w', encoding='utf-8') as f:
    json.dump(plan, f, ensure_ascii=False, indent=1)
print(f'scene2: {len(shots)} shots, {T[0]:.1f} s, {len(lines)} lines, {len(cues)} sounds -> {OUT}')
