"""The first scene of the first video: 39 seconds in the town, at JJ's house.

Our own story on the pattern of the reference's bodyguard part (Takuto, 5:27-6:06): JJ is afraid his dark sister will
come for him tonight, Mikey turns up at the window, comes in, has an idea, turns into a bodyguard in a suit, and at night
guards the door while JJ sleeps. Not a copy of their scene: our places, our lines, our shots.

Coordinates in studs (1 block = 2.5 studs), the town's blocks: JJ's house x -22..-13, z -16..-8 (walls), the room
inside x -21..-14, z -15..-9, the door x -18..-17 on the south wall, the bed head (-21, -15) foot (-21, -14).

    python make-scene1.py  ->  ../scenes/scene1/plan.json
"""
import json
import os

from scenekit import doors, sleeper, with_doors

HERE = os.path.dirname(os.path.abspath(__file__))
SERIES = os.path.dirname(HERE)
OUT = os.path.join(SERIES, 'scenes', 'scene1')
SND = os.path.join(SERIES, 'sounds').replace('\\', '/')


def snd(name):
    return f'{SND}/{name}.ogg'


B = 2.5
ROOM = [-52.5, -37.5, -32.5, -20.0]     # the room of JJ's house, studs (x0, z0, x1, z1)
BED = (-51.25, -35.0)                   # the middle of the bed
BED_TOP = 9 / 16 * B                    # the top of a bed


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


shots = []
lines = []
cues = []
T = [0.0]


ACCEPT = []


def shot(dur, actors, c, fx=None, light=None, acc=None, **kw):
    # acc: [(gap, why)] accepted in this shot (gap without the shot's number: 'veil MIK')
    for gap, why in acc or []:
        ACCEPT.append({'gap': f'{gap}@{len(shots) + 1}', 'why': why})
    s = {'dur': dur, 'at': [0, 0, 0, 0], 'actors': actors, 'cam': c}
    if fx:
        s['fx'] = fx
    if light:
        s['light'] = light
    s.update(kw)
    shots.append(with_doors(s))
    t0 = T[0]
    T[0] += dur
    return t0


def say(t, who, text, dur):
    # the words stay in the plan (the mouth moves with them) but are not shown: the owner, 24.11, «текст этот убери пока что»
    lines.append({'t': round(t, 3), 'who': who, 'text': text, 'dur': dur, 'sub': False})


def cue(t, name, gain=-6.0, **kw):
    c = {'t': round(t, 3), 'file': snd(name), 'gain': gain}
    c.update(kw)
    cues.append(c)


def fx(kind, on, at, **kw):
    f = {'type': kind, 'on': on, 't': at}
    f.update(kw)
    return f


# The camera as the reference moves it (the owner, 24.11: «доработай динамику работу камеры»): about 35 cuts a minute,
# a shot of 1.2-2.5 s, a wide shot then the face, over the shoulder in a talk, a punch in on the key word, a shake on a
# scream, a low angle on a reveal, an orbit round a trick, and a hook at the end.
MOON, HALL = 'blocky-moon', 'blocky-night-hall'
JJ_AT, MIK_AT = (-45.0, -29.0), (-40.6, -29.0)

# 1a. the street in the afternoon: JJ comes home along the path, worried
t = shot(2.2, {
    'JJ': actor(-41.5, 3.5, 0, 'stand_worried', 'worry', act=[
        {'t': 0.05, 'walk': [[-41.5, -4.5]], 'dur': 2.1},
        {'t': 1.1, 'pose': 'look_over_shoulder'},
    ]),
}, cam('JJ', [-40.0, 5.6, -10.5], [-41.5, 4.2, 0.0], 44, move='push', amt=0.15), establish=True)
say(t + 0.1, 'JJ', "Oh no, she's coming tonight!", 2.0)
# 1c. the hook at the second second (the owner, 24.11: «хук: на 2 секунде вампир хитро посмотрел бы»): meanwhile on
# the street the dark sister from below, rubbing her hands
t = shot(1.2, {
    'SIS': actor(-72.0, 1.5, -70, 'arms_crossed_smug', 'smug', act=[{'t': 0.3, 'pose': 'evil_rub_hands'}, {'t': 0.55, 'lift': 0.3}, {'t': 0.8, 'turn': 25, 'dur': 0.3}]),
}, cam('SIS', [-67.2, 1.7, 3.6], [-72.0, 3.9, 1.5], 50, move='push', amt=0.15))
cue(t + 0.1, 'note/bass', -3)
cue(t + 0.45, 'note/bass', -3)
# 4b. her face, very close: the laugh
t = shot(1.3, {
    'SIS': actor(-72.0, 1.5, -70, 'evil_rub_hands', 'joy', act=[{'t': 0.35, 'pose': 'laugh_bend', 'face': 'laugh'}, {'t': 0.5, 'lift': 0.35}]),
}, cam('SIS', [-66.2, 4.3, 2.1], [-72.0, 4.0, 1.5], 40, move='push', amt=0.2, shake=0.25, shake_t=0.4),
    fx=[fx('sparkles', 'SIS', 0.35, color=[150, 60, 200])])
cue(t + 0.3, 'note/bassattack', -5)

# 1b. he comes at the lens, close
t = shot(1.3, {
    'JJ': actor(-41.5, -4.5, 0, 'stand_worried', 'worry', act=[{'t': 0.0, 'walk': [[-41.5, -9.0]], 'dur': 1.2}]),
}, cam('JJ', [-41.0, 4.4, -13.5], [-41.5, 4.2, -6.5], 40))

# 2a. the room: JJ paces, a wide shot
t = shot(1.8, {
    'JJ': actor(-46.5, -28.5, -90, 'stand_worried', 'worry', act=[
        {'t': 0.0, 'walk': [[-40.0, -28.5]], 'dur': 1.2},
        {'t': 1.2, 'turn': 180, 'dur': 0.6},
    ]),
}, cam('JJ', [-48.5, 5.0, -21.6], [-42.5, 3.6, -29.5], 50, move='drift_r', amt=0.2))
# 2b. ... and back, close; he turns to us with a shrug («what do I do?!»; not the arms spread wide of a T-pose, note 52)
t = shot(1.7, {
    'JJ': actor(-40.0, -28.5, 90, 'stand_worried', 'worry', act=[
        {'t': 0.0, 'walk': [[-45.0, -28.5]], 'dur': 1.0},
        {'t': 1.0, 'turn': 90, 'dur': 0.3, 'pose': 'shrug'},
    ]),
}, cam('JJ', [-42.6, 4.5, -23.0], [-43.4, 4.2, -28.5], 42, move='push', amt=0.12))
say(t + 0.15, 'JJ', 'What do I do?!', 1.2)

# А1 (the scriptwriter's cut, 25.11: action for the words): a shadow passes the east window, JJ ducks down and only his
# eyes look over the sill
t = shot(2.0, {
    'JJ': actor(-41.0, -31.0, -90, 'stand_worried', 'worry', act=[
        {'t': 0.5, 'pose': 'sit_scared', 'face': 'fear', 'dur': 0.3},
        {'t': 1.3, 'pose': 'hide_peek', 'dur': 0.35},
    ]),
    'SIS': actor(-27.4, -35.5, 0, 'vamp_creep', 'smug', act=[{'t': 0.1, 'walk': [[-27.4, -26.5]], 'dur': 1.8}]),
}, cam('JJ', [-46.5, 5.2, -27.5], [-31.0, 3.8, -31.5], 52, move='push', amt=0.1),
    fx=[fx('sweat', 'JJ', 0.6), fx('sparkles', 'SIS', 0.3, color=[150, 60, 200])],
    acc=[('slide JJ', 'JJ приседает за подоконник: ступни сдвигаются вместе с телом')])
cue(t + 0.4, 'note/bass', -4)

# 3. close: the worry turns to fear, a punch in (the owner, 24.11, note 52: «странно стоит в т позе», note 53: «анимацию
# рта… можно сделать лучше»): no arms spread wide; he talks with his hands in front of him and his face to us the whole
# line, a frightened glance aside, a jump of fright with the arms up before the chest on «finds me»
t = shot(2.5, {
    'JJ': actor(-45.0, -28.5, 180, 'shrug', 'worry', act=[
        {'t': 0.25, 'pose': 'hands_up_small'},
        {'t': 0.75, 'pose': 'look_left', 'face': 'fear'},
        {'t': 1.1, 'pose': 'flinch', 'lift': 0.4},
        {'t': 1.75, 'pose': 'hand_on_chest'},
    ]),
}, cam('JJ', [-45.0, 4.5, -22.2], [-45.0, 4.2, -28.5], 38, punch=0.3, punch_t=1.1),
    fx=[fx('sweat', 'JJ', 0.75), fx('sweat', 'JJ', 1.1)])
cue(t + 1.1, 'note/bass', -4)

# 5. JJ in a panic: a punch in and a shake on the scream
ACCEPT.append({'gap': f'empty@{len(shots)}', 'why': 'страх JJ без слов: жесты, прыжок испуга и звук баса, лицо читается весь план'})
t = shot(2.5, {
    'JJ': actor(-45.0, -28.5, 180, 'scared_hands_up', 'fear', act=[
        {'t': 0.6, 'pose': 'scream_arms_up', 'face': 'cry', 'lift': 0.6},
        {'t': 1.5, 'pose': 'sad_slump'},
        {'t': 2.1, 'pose': 'cry_standing'},
    ]),
}, cam('JJ', [-44.2, 4.3, -23.2], [-45.0, 4.0, -28.5], 42, punch=0.2, punch_t=0.6, shake=0.4, shake_t=0.65),
    fx=[fx('emote', 'JJ', 0.1, icon='exclaim', dur=0.8), fx('tears', 'JJ', 0.6, dur=1.8), fx('land', 'JJ', 0.82)])
say(t + 0.1, 'JJ', "I'm doomed! Totally doomed!", 2.2)
cue(t + 0.1, 'note/bell', -6)

# А2: JJ runs to the door, locks it, presses his back to it and slides down to the floor
t = shot(2.5, {
    'JJ': actor(-45.0, -28.5, 0, 'scared_hands_up', 'fear', act=[
        {'t': 0.05, 'walk': [[-43.2, -22.6]], 'dur': 0.8, 'gait': 'run'},
        {'t': 0.9, 'turn': 180, 'dur': 0.3, 'pose': 'push_hands'},
        {'t': 1.4, 'pose': 'sit_scared', 'face': 'cry', 'dur': 0.6},
    ]),
}, cam('JJ', [-45.5, 4.8, -31.5], [-42.5, 3.4, -22.5], 50, move='push', amt=0.12),
    fx=[fx('sweat', 'JJ', 0.3), fx('tears', 'JJ', 1.5, dur=0.9)],
    acc=[('slide JJ', 'JJ бросается к двери, разворачивается и сползает по ней на пол: бег с места и посадка')])
cue(t + 1.0, 'block/wooden_door/close1', -5)
cue(t + 1.5, 'note/bass', -6)

# 6a. a knock on the east window: Mikey waves through the glass
t = shot(1.5, {
    'MIK': actor(-27.6, -31.25, 90, 'wave_hi', 'joy', act=[{'t': 0.05, 'cycle': 'wave', 'cdur': 1.4}]),
}, cam('MIK', [-41.5, 4.6, -31.25], [-30.0, 4.3, -31.25], 40, move='push', amt=0.25),
    acc=[('veil MIK', 'вид сквозь окно, заданный в постановке сцены: стекло между объективом и героем по замыслу')])
cue(t + 0.05, 'random/click', -2)
cue(t + 0.27, 'random/click', -2)
say(t + 0.1, 'MIK', "Knock knock! It's Mikey!", 1.6)
# 6b. JJ's face: the fright gives way to joy
t = shot(1.5, {
    'JJ': actor(-37.6, -33.0, -90, 'startle', 'surprise', act=[
        {'t': 0.5, 'pose': 'stand_smile', 'face': 'joy'},
        {'t': 1.0, 'pose': 'point_forward'},
    ]),
}, cam('JJ', [-34.2, 4.6, -34.0], [-37.6, 4.3, -33.0], 50, move='push', amt=0.1),
    fx=[fx('sparkles', 'JJ', 0.5)])

# 7. outside, as in the films (the owner, 24.11: «с ноги надо, чтобы открыла, как в фильмах»): Mikey runs up to the
# door, draws his leg back and kicks it in; the two leaves fly inward
t = shot(1.4, {
    'MIK': actor(-42.5, -14.0, 0, 'stand_neutral', 'joy', act=[
        {'t': 0.0, 'walk': [[-42.5, -16.6]], 'dur': 0.6, 'gait': 'run'},
        {'t': 0.6, 'pose': 'kick_wind', 'face': 'smug'},
        {'t': 0.85, 'pose': 'kick_front', 'face': 'joy'},
    ]),
    # JJ stays where shot 6b left him, inside behind the wall (the vanish check, 26.11: his place is in this frame)
    'JJ': actor(-37.6, -33.0, -90, 'point_forward', 'joy'),
}, cam('MIK', [-35.5, 3.6, -9.5], [-42.5, 3.4, -17.5], 46, punch=0.25, punch_t=0.88, shake=0.5, shake_t=0.9),
    fx=[fx('poof', 'MIK', 0.9), fx('crumbs', 'MIK', 0.05, tex='dirt')],
    props=doors(burst=0.88, dur=0.3), acc=[('slide MIK', 'Майки с разбега бьёт дверь ногой: ступни сдвигаются на долю шага')])
cue(t + 0.88, 'random/door_open', -1)
cue(t + 0.9, 'random/explode1', -14)

# 7a. Mikey bursts in (the owner, 24.11: «смешную анимацию, как Майки входит в дом с распашкой двери, выбивает почти»):
# both leaves fly open with a bang, dust, the lens shakes, JJ jumps. They meet each other, not the lens (note 42: «смотрят
# они в камеру, нет взаимодействия»): JJ's eyes follow Mikey from the bang on, he steps up to him and waves; Mikey waves
# to him as he comes in, stops in front of him and turns to him. A two-shot from the back of the room, the door between
# them; the lens is on JJ (the subject of a shot turns to the lens, his eyes go to Mikey by the gaze)
t = shot(2.0, {
    'JJ': actor(-47.8, -28.2, -120, 'stand_smile', 'joy', act=[
        {'t': 0.15, 'pose': 'jolt_startle', 'face': 'surprise', 'lift': 0.5},
        # (the critic: Mikey asks «why do you look so scared?»: JJ stays worried, glad of a friend but afraid)
        {'t': 0.7, 'pose': 'stand_worried', 'face': 'worry'},
        {'t': 0.85, 'walk': [list(JJ_AT)], 'dur': 0.55},
        {'t': 1.35, 'pose': 'wave_hi', 'cycle': 'wave', 'cdur': 0.65},
    ]),
    'MIK': actor(-42.5, -16.6, 0, 'kick_front', 'joy', act=[
        {'t': 0.12, 'pose': 'stand_neutral'},
        {'t': 0.2, 'walk': [[-42.3, -23.8], [-41.0, -28.2], [-40.45, -28.95]], 'dur': 1.25},
        {'t': 0.45, 'pose': 'wave_hi', 'cycle': 'wave', 'cdur': 1.0},
        # the last little step turns him to JJ on the spot (a `turn` after a walk is lost to the planted steps)
        {'t': 1.48, 'walk': [list(MIK_AT)], 'dur': 0.3, 'pose': 'stand_smile'},
    ]),
}, cam('JJ', [-39.0, 5.0, -36.0], [-44.0, 3.8, -25.5], 50, move='push', amt=0.08, shake=0.5, shake_t=0.04),
    fx=[fx('poof', 'MIK', 0.04), fx('emote', 'JJ', 0.2, icon='exclaim', dur=0.8), fx('land', 'JJ', 0.37), fx('sparkles', 'JJ', 0.7)],
    props=doors(burst=0.0, dur=0.3), gaze={'on': 'MIK', 'who': ['JJ']})
cue(t + 0.0, 'random/door_open', -1)
cue(t + 0.03, 'random/explode1', -14)
cue(t + 0.36, 'block/wooden_door/close2', -8)
say(t + 0.1, 'MIK', 'Hey JJ! Why do you look so scared?', 2.4)
# 7b. over JJ's shoulder: Mikey turns to him and asks
t = shot(1.9, {
    'JJ': actor(*JJ_AT, -90, 'stand_worried', 'worry', act=[{'t': 1.0, 'pose': 'sad_slump'}]),
    'MIK': actor(*MIK_AT, 72, 'stand_smile', 'joy', act=[
        {'t': 0.0, 'turn': 18, 'dur': 0.3},
        {'t': 0.5, 'pose': 'open_palms_explain', 'face': 'surprise'},
        {'t': 1.4, 'pose': 'head_tilt_curious'},
    ]),
}, cam('MIK', [-43.6, 4.8, -33.6], [-40.6, 4.4, -29.0], 38, move='push', amt=0.1), props=doors(open_=True))

# 8a. over Mikey's shoulder: JJ tells (note 43: «все эмоции как-то размыты»): small frightened hands, then he points
# out to the street where she is with a face of fear, then a hand on his chest: «me!»
t = shot(2.5, {
    'JJ': actor(*JJ_AT, -90, 'hands_up_small', 'worry', props=[{'kind': 'letter', 'hand': 'Right', 'scale': 0.34}], act=[
        {'t': 0.2, 'pose': 'hold_item_forward', 'face': 'fear'},
        {'t': 0.4, 'lift': 0.25},
        {'t': 1.2, 'lift': 0.2},
        {'t': 1.7, 'turn': -20, 'dur': 0.3},
        {'t': 2.1, 'turn': 20, 'dur': 0.3},
    ]),
    'MIK': actor(*MIK_AT, 90, 'head_tilt_curious', 'surprise', act=[
        {'t': 0.6, 'pose': 'hold_item_forward'},
        {'t': 1.0, 'turn': -15, 'dur': 0.35},
        {'t': 1.4, 'turn': 30, 'dur': 0.4},
        {'t': 1.9, 'turn': -15, 'dur': 0.35},
    ]),
}, cam('JJ', [-41.6, 4.8, -23.6], [-43.0, 4.3, -29.0], 42, move='push', amt=0.12),
    fx=[fx('sweat', 'JJ', 0.3)], props=doors(open_=True))
cue(t + 0.3, 'random/pop', -16)
cue(t + 1.0, 'random/pop', -18)
# А4: close on Mikey: his eyes go round
t = shot(1.0, {
    'JJ': actor(*JJ_AT, -90, 'hold_item_forward', 'fear'),
    'MIK': actor(*MIK_AT, 90, 'hold_item_forward', 'surprise', act=[{'t': 0.15, 'face': 'fear', 'pose': 'jolt_startle', 'lift': 0.3}]),
}, cam('MIK', [-44.6, 4.7, -32.4], [-40.6, 4.3, -29.0], 40, move='push', amt=0.12),
    fx=[fx('emote', 'MIK', 0.15, icon='exclaim', dur=0.8)], props=doors(open_=True))
cue(t + 0.15, 'note/pling', -5)
# 8b. Mikey thinks (note 43: «все эмоции как-то размыты»): first a start of surprise, eyes wide, a little hop and the
# head on one side under the question mark; then the arms crossed, the chin up and one eye screwed up: he thinks. A step
# wider than before, so the head and the arms read as well as the face
t = shot(1.4, {
    'JJ': actor(*JJ_AT, -90, 'hand_on_chest', 'fear'),
    'MIK': actor(*MIK_AT, 90, 'head_tilt_curious', 'surprise', neck=[-10, 0, 0], act=[
        {'t': 0.05, 'lift': 0.3},
        {'t': 0.6, 'pose': 'arms_crossed', 'face': 'wink'},
    ]),
}, cam('MIK', [-44.6, 4.7, -32.4], [-40.6, 4.3, -29.0], 42, move='push', amt=0.12),
    fx=[fx('emote', 'MIK', 0.05, icon='question', dur=1.2)], props=doors(open_=True))
cue(t + 0.05, 'note/harp2', -8)

# А5: Mikey thinks on his feet: three steps there and three back, a finger to his head
t = shot(2.0, {
    'JJ': actor(*JJ_AT, -90, 'stand_worried', 'worry', act=[{'t': 0.8, 'turn': 30, 'dur': 0.4}, {'t': 1.5, 'turn': -30, 'dur': 0.4}]),
    'MIK': actor(*MIK_AT, 180, 'arms_crossed', 'calm', act=[
        {'t': 0.05, 'walk': [[-40.6, -32.5]], 'dur': 0.8},
        {'t': 0.95, 'walk': [list(MIK_AT)], 'dur': 0.8, 'pose': 'head_tilt_curious'},
        {'t': 1.8, 'turn': 90, 'dur': 0.2},
    ]),
}, cam('MIK', [-45.0, 5.0, -33.0], [-40.6, 4.0, -30.5], 48, move='push', amt=0.1),
    fx=[fx('emote', 'MIK', 0.3, icon='question', dur=1.4)], props=doors(open_=True))
cue(t + 1.0, 'note/pling', -8)

# 9a. the idea: a punch in on Mikey from below
t = shot(1.5, {
    'JJ': actor(*JJ_AT, -90, 'stand_worried', 'worry'),
    'MIK': actor(*MIK_AT, 90, 'arms_crossed', 'calm', act=[{'t': 0.2, 'pose': 'point_up', 'face': 'joy', 'lift': 0.4}, {'t': 1.0, 'pose': 'fist_pump'}]),
}, cam('MIK', [-43.0, 4.0, -24.6], [-40.6, 4.7, -29.0], 44, punch=0.2, punch_t=0.2),
    fx=[fx('emote', 'MIK', 0.2, icon='idea', dur=1.2), fx('sparkles', 'MIK', 0.2)], props=doors(open_=True))
cue(t + 0.2, 'note/pling', -5)
say(t + 0.1, 'MIK', "I know! I'll be your bodyguard!", 2.3)
# 9b. JJ's face lights up
t = shot(1.5, {
    'JJ': actor(*JJ_AT, -90, 'stand_worried', 'worry', act=[
        {'t': 0.3, 'face': 'surprise', 'pose': 'head_tilt_curious'},
        {'t': 0.9, 'pose': 'stand_smile', 'face': 'joy'},
    ]),
    'MIK': actor(*MIK_AT, 90, 'fist_pump', 'joy'),
}, cam('JJ', [-41.6, 4.6, -32.4], [-45.0, 4.3, -29.0], 42, move='push', amt=0.1),
    fx=[fx('sparkles', 'JJ', 0.9)], props=doors(open_=True))

# 10. Mikey spins round and vanishes in a puff: the lens goes round them
t = shot(1.6, {
    'JJ': actor(*JJ_AT, -90, 'stand_smile', 'surprise', act=[{'t': 0.2, 'pose': 'startle'}, {'t': 1.0, 'pose': 'flinch'}]),
    'MIK': actor(*MIK_AT, 90, 'proud_chest_out', 'joy', act=[{'t': 0.15, 'turn': 720, 'dur': 0.85, 'pose': 'power_spread'}]),
}, cam('MIK', [-42.8, 4.4, -21.6], [-42.8, 3.8, -29.0], 44, orbit=20, punch=0.2, punch_t=1.0),
    fx=[fx('poof', 'MIK', 1.0)], props=doors(open_=True))
cue(t + 0.15, 'mob/bat/takeoff', -10)
cue(t + 1.0, 'random/pop', -2)
say(t + 0.05, 'MIK', 'Watch this!', 0.9)

# 11a. the reveal from below: a suit and dark glasses
t = shot(1.6, {
    'MIKS': actor(*MIK_AT, 90, 'proud_hands_hips', 'smug', act=[{'t': 0.8, 'pose': 'fist_pump'}]),
    'JJ': actor(*JJ_AT, -90, 'flinch', 'surprise'),
}, cam('MIKS', [-43.6, 1.7, -27.4], [-40.6, 4.5, -29.0], 50, move='push', amt=0.12),
    fx=[fx('poof', 'MIKS', 0.0), fx('sparkles', 'MIKS', 0.15)], props=doors(open_=True))
cue(t + 0.1, 'item/armor/equip_iron1', -6)
cue(t + 0.2, 'random/levelup', -9)
say(t + 0.1, 'MIKS', 'Bodyguard Mikey, reporting for duty!', 1.8)
# 11b. JJ cheers and jumps
t = shot(1.8, {
    'JJ': actor(*JJ_AT, -90, 'look_up', 'surprise', act=[
        # (his raised right arm crossed his face from this lens: he points and puffs his chest, film.py's patch of 24.11)
        {'t': 0.3, 'pose': 'point_side_happy', 'face': 'joy'},
        {'t': 0.9, 'pose': 'proud_chest_out', 'lift': 0.6},
    ]),
    'MIKS': actor(*MIK_AT, 90, 'fist_pump', 'smug', act=[{'t': 0.7, 'pose': 'arms_crossed_smug'}, {'t': 1.4, 'pose': 'proud_chest_out'}]),
}, cam('JJ', [-42.8, 4.8, -21.4], [-42.8, 4.3, -29.0], 48, move='push', amt=0.08),
    fx=[fx('sparkles', 'JJ', 0.3), fx('emote', 'JJ', 0.5, icon='like', dur=1.2), fx('land', 'JJ', 1.1)], props=doors(open_=True))
say(t + 0.4, 'JJ', 'Whoa! So cool!', 1.2)

# А6: from below: the bodyguard in his suit takes his stance; JJ cheers
t = shot(2.0, {
    'MIKS': actor(*MIK_AT, 90, 'proud_chest_out', 'smug', act=[
        {'t': 0.2, 'pose': 'kick_wind'},
        {'t': 0.8, 'pose': 'power_spread', 'lift': 0.3},
        {'t': 1.4, 'pose': 'arms_crossed_smug'},
    ]),
    'JJ': actor(*JJ_AT, -90, 'proud_chest_out', 'joy', act=[{'t': 0.9, 'pose': 'fist_pump', 'lift': 0.3}]),
}, cam('MIKS', [-43.6, 1.7, -27.4], [-40.6, 4.5, -29.0], 50, move='push', amt=0.1),
    fx=[fx('sparkles', 'MIKS', 0.8), fx('land', 'MIKS', 1.05)], props=doors(open_=True),
    acc=[('slide MIKS', 'Майки встаёт в стойку с подскоком: ступни сдвигаются на долю шага')])
cue(t + 0.8, 'random/orb', -8)

# 12a. night: the house in the moonlight, Mikey at the door
t = shot(1.5, {
    'MIKS': actor(-38.3, -15.6, 180, 'arms_crossed', 'calm', act=[{'t': 0.7, 'turn': 40, 'dur': 0.35}]),
    'JJP': sleeper(),
}, cam('MIKS', [-28.0, 8.5, 5.0], [-41.0, 4.0, -14.0], 46, move='push', amt=0.12), light=MOON)
say(t + 0.1, 'MIKS', 'Nobody gets past me tonight.', 1.9)
# 12b. closer: he looks up and down the street
t = shot(2.0, {
    'MIKS': actor(-38.3, -15.6, -140, 'arms_crossed', 'calm', act=[
        {'t': 0.5, 'pose': 'hands_on_hips'},
        {'t': 0.9, 'turn': -80, 'dur': 0.45},
        {'t': 1.6, 'turn': 40, 'dur': 0.3, 'pose': 'arms_crossed'},
    ]),
    'JJP': sleeper(),
}, cam('MIKS', [-37.0, 4.6, -9.5], [-38.3, 4.3, -15.6], 42, move='pull', amt=0.1), light=MOON)

# 13a. JJ asleep in his pajamas, safe; he says thanks in his sleep
t = shot(2.5, {
    'JJP': sleeper(act=[{'t': 0.0, 'do': 'snore', 'ddur': 2.5}]),
}, cam('JJP', [-45.5, 6.4, -28.0], [-50.8, 2.0, -34.6], 44, move='push', amt=0.15, back=True), light=HALL)
say(t + 0.1, 'JJP', 'Mmm, thanks, Mikey...', 1.6)
# 13b. the hook: the sister close in the moonlight. She hides (note 44: «она в зоне майки что не логично она же вроде
# как прячется»): round the west corner of JJ's house, the wall between her and Mikey, who guards the door and looks
# away down the street; she leans out from behind the wall, grins at us and rubs her hands
SIS_HIDE = (-56.9, -19.0)
t = shot(1.0, {
    'SIS': actor(*SIS_HIDE, 145, 'evil_rub_hands', 'smug', act=[
        {'t': 0.0, 'pose': 'hide_peek', 'dur': 0.3},
        {'t': 0.45, 'pose': 'evil_rub_hands', 'face': 'joy'},
    ]),
    'MIKS': actor(-38.3, -15.6, 180, 'arms_crossed', 'calm', act=[{'t': 0.3, 'turn': 25, 'dur': 0.4}]),
    'JJP': sleeper(),
}, cam('SIS', [-63.5, 4.3, -12.0], [-54.5, 3.9, -18.0], 44, move='push', amt=0.2), light=MOON,
    fx=[fx('sparkles', 'SIS', 0.35, color=[150, 60, 200])])
cue(t + 0.05, 'note/bass', -3)
cue(t + 0.35, 'note/bassattack', -4)
plan = {
    'id': 'scene1-bodyguard',
    'fps': 30, 'width': 1280, 'height': 720,
    'steps': {'look': 'reference'},
    'life': True,
    'cast': {
        'JJ': {'role': 'jj', 'outfit': 1},
        'JJP': {'role': 'jj_pajama', 'outfit': 1},
        'MIK': {'role': 'mikey', 'outfit': 1},
        'MIKS': {'role': 'mikey_suit', 'outfit': 1},
        'SIS': {'role': 'jj_sister_dark', 'outfit': 1},
    },
    'speakers': {'JJ': {'color': '#5fc8ff'}, 'JJP': {'color': '#5fc8ff'}, 'MIK': {'color': '#9be15d'}, 'MIKS': {'color': '#9be15d'}, 'SIS': {'color': '#c88cff'}},
    'shots': shots,
    'lines': lines,
    'audio': {
        'cues': cues,
        'steps': {'grass': [snd(f'step/grass{i}') for i in range(1, 7)], 'wood': [snd(f'step/wood{i}') for i in range(1, 7)],
                  'woodIn': [ROOM], 'gain': -12},
        'sources': {'game': SND},
    },
    'accept': [{'gap': f'{k} JJP@{i + 1}', 'why': 'JJ спит в кровати, его видно в окно с улицы: фон, не действие'}
               for i, sh in enumerate(shots) if sh.get('light') == MOON and 'JJP' in sh['actors'] for k in ('idle', 'frozen')] + ACCEPT,
}
os.makedirs(OUT, exist_ok=True)
with open(os.path.join(OUT, 'plan.json'), 'w', encoding='utf-8') as f:
    json.dump(plan, f, ensure_ascii=False, indent=1)
print(f'scene1: {len(shots)} shots, {T[0]:.1f} s, {len(lines)} lines, {len(cues)} sounds -> {OUT}')
