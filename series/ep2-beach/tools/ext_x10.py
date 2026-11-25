"""x10 «Награда сестре» (after x09, before part8s): back on the festival's stage the host gives the chest of emeralds of
the beach games to the sister, «for the best throw on the beach». She can hardly believe it. JJ: «my sister, the real
hero». She says sorry for the ring of the morning; a hug, Mikey jumps in with his golden spade; the sister: «who wants
watermelon? I'm buying!» (part8s: the snack stand).
"""
from ext_lib import *

part('x10')
ST = (75.0, 61.0)                            # the stage (part678.py): the heroes stand on it facing the field (north)
Y = STAGE_Y
POS.update(HOST=(ST[0] + 5.0, ST[1]), SIS=(ST[0] + 0.5, ST[1] + 0.5), JJ=(ST[0] - 2.8, ST[1] + 0.8), MIK=(ST[0] - 6.0, ST[1] + 0.4))
prefer(lambda e: e[2])                       # the lens on the field's side, in front of the stage
SPADE = [hold('spade_gold', scale=0.03)]
UP = {'dy': Y}


def on_stage(who, pose, face, look, act=None, **kw):
    a = A(who, pose, face, look=look, act=act, dy=Y, **kw)
    return a


# 1. wide from the field: the stage, the chest on it, the three and the host; drums
t = beat({'HOST': on_stage('HOST', 'open_palms_explain', 'joy', (ST[0], ST[1] - 10), act=busy('open_palms_explain', 'point_up', 0.0, 4.0, 0.7), props=[hold('megaphone', scale=0.3)]),
          'SIS': on_stage('SIS', 'stand_smile', 'joy', 'HOST'), 'JJ': on_stage('JJ', 'stand_smile', 'joy', 'HOST'),
          'MIK': on_stage('MIK', 'stand_smile', 'joy', 'HOST', props=SPADE)},
         wide('HOST', [ST[0] - 3, 6.0, ST[1] - 30], [ST[0] - 1, 5.5, ST[1]], 48, move='push', amt=0.15),
         [('HOST', 'What a day! And now... the festival chest of emeralds goes to...', 0.3)], establish=True)
for k in range(0, 12):
    cue(t + 2.2 + k * 0.12, 'note/snare', -10)

# 2. the three wait, holding their breath
t = beat({'MIK': on_stage('MIK', 'hands_up_small', 'love', 'HOST', act=busy('hands_up_small', 'stand_worried', 0.0, 2.0, 0.4), props=SPADE)},
         lens('MIK', 'HOST', d=7.6, side=40, dy=Y),
         [('MIK', 'Me? Is it me again?', 0.2)], gaze=False, fx=[fx('sweat', 'MIK', 0.4), fx('hearts', 'MIK', 1.0)])
for k in range(0, 14):
    cue(t + k * 0.12, 'note/snare', -10)

# 3. the host: ...the girl with the best throw on the beach!
t = talk('HOST', '...the girl with the best throw on the beach! JJ\'s sister!', 'SIS', 'point_side_happy', 'joy', alt='open_palms_explain',
         d=9.0, side=40, dy=Y)
S['shots'][-1]['actors']['HOST']['props'] = [hold('megaphone', scale=0.3)]
for k in (0.0, 0.2, 0.4):
    cue(t + 2.6 + k, 'note/trumpet', -6)

# 4. the sister: me? really?!
talk('SIS', 'Me? Really?! Me?!', 'HOST', 'hands_up_small', 'surprise', alt='hand_on_chest', dy=Y,
     others={'JJ': ('stand_smile', 'joy')}, fx_=[fx('sparkles', 'SIS', 0.3), fx('emote', 'SIS', 0.1, icon='exclaim', dur=0.8)])

# 5. the host pushes the chest over to her
t = beat({'HOST': on_stage('HOST', 'push_hands', 'joy', 'SIS', act=busy('push_hands', 'open_palms_explain', 0.0, 3.0, 0.6)),
          'SIS': on_stage('SIS', 'stand_smile', 'joy', 'HOST', act=[{'t': 1.0, 'pose': 'jump_joy', 'lift': 0.5, 'dur': 0.5}, {'t': 1.55, 'pose': 'hands_up_small'}])},
         two('HOST', 'SIS', lean=0.2, dy=Y), [('HOST', 'For the throw that caught the bandits!', 0.2)], gaze=False,
         fx=[fx('sparkles', 'SIS', 1.1), fx('sparkles', 'HOST', 0.4)])
cue(t + 0.3, 'block/chest/open', -8)
cue(t + 1.1, 'random/levelup', -10)

# 6. she jumps for joy: I won! I actually won something!
t = talk('SIS', 'I WON! I actually won something!', 'JJ', 'jump_joy', 'laugh', alt='hands_up_small', dy=Y,
         act=[{'t': k, 'lift': 0.5} for k in (0.1, 0.7, 1.3)] + busy('jump_joy', 'hands_up_small', 0.0, 2.6, 0.6),
         fx_=[fx('hearts', 'SIS', 0.3), fx('sparkles', 'SIS', 1.0)])
cue(t + 0.1, 'random/orb', -8)
accept('ground SIS@6', 'сестра прыгает от радости на сцене')

# 7. JJ, clapping: my sister, the real hero of the beach
talk('JJ', 'My sister... the real hero of the beach!', 'SIS', 'proud_hands_hips', 'joy', alt='hands_up_small', dy=Y)

# 8. she looks down, shy: sorry about the ring
talk('SIS', "You're not so bad either. And sorry about the ring this morning.", 'JJ', 'look_down', 'love', alt='hand_on_chest',
     dy=Y, fx_=[fx('hearts', 'SIS', 1.2)])

# 9. JJ: just don't throw anything at my head again; both laugh
t = beat({'JJ': on_stage('JJ', 'point_laugh', 'laugh', 'SIS', act=busy('point_laugh', 'laugh_bend', 0.0, 4.0, 0.5)),
          'SIS': on_stage('SIS', 'laugh_bend', 'laugh', 'JJ', act=busy('laugh_bend', 'stand_smile', 0.1, 4.0, 0.5))},
         two('JJ', 'SIS', lean=0.15, dy=Y, flip=True), [('JJ', "Just don't throw anything at my head again!"), ('SIS', 'No promises!')],
         gaze=False)

# 10. a hug; Mikey runs in: group hug!
MH = (POS['JJ'][0] - 2.0, POS['JJ'][1])
t = beat({'JJ': on_stage('JJ', 'hug_side_r', 'love', 'SIS', act=busy('hug_side_r', 'hug_tight', 0.0, 3.5, 0.9)),
          'SIS': on_stage('SIS', 'hug_side_l', 'love', 'JJ', act=busy('hug_side_l', 'hug_tight', 0.0, 3.5, 0.9)),
          'MIK': on_stage('MIK', 'run_happy', 'laugh', 'JJ', props=SPADE, act=[{'t': 0.2, 'walk': [list(MH)], 'dur': 0.9, 'run': True}, {'t': 1.2, 'pose': 'hug_side_l', 'lift': 0.4}])},
         wide('JJ', [ST[0] - 2.0, 6.8, ST[1] - 11.0], [ST[0] - 2.4, 5.6, ST[1] + 0.5], 46),
         [('SIS', 'Thanks, little brother.', 0.2), ('JJ', 'Mikey! You squished us!', 1.7)], gaze=False,
         fx=[fx('hearts', 'JJ', 0.3), fx('hearts', 'MIK', 1.4)])
steps(t + 0.2, 0.9, base='step/wood', gain=-10)
for w in ('JJ', 'SIS', 'MIK'):
    accept(f'wall {w}@10', 'трое обнимаются на сцене')
accept('slide MIK@10', 'Майки с разбегу влетает в объятия')
accept('ground MIK@10', 'Майки подпрыгивает в объятия')

# 11. Mikey holds up his spade: and I still have my golden spade!
POS['MIK'] = MH
talk('MIK', 'Group hug! And I still have my golden spade!', 'JJ', 'hold_item_forward', 'laugh', alt='hands_up_small', dy=Y,
     fx_=[fx('sparkles', 'MIK', 0.2), fx('sparkles', 'MIK', 1.2)])
S['shots'][-1]['actors']['MIK']['props'] = SPADE
cue(S['T'] - 2.0, 'random/levelup', -12)

# 12. the host: a big hand for our winners!
t = talk('HOST', 'A big hand for our winners!', 'SIS', 'point_up', 'joy', alt='open_palms_explain', d=9.0, side=40, dy=Y)
S['shots'][-1]['actors']['HOST']['props'] = [hold('megaphone', scale=0.3)]
for k in (0.0, 0.25, 0.5, 0.9):
    cue(t + k, 'note/trumpet', -8)

# 13. the sister: now... who wants watermelon? I'm buying! JJ and Mikey: me! me!
t = beat({'SIS': on_stage('SIS', 'point_side_happy', 'joy', 'JJ', act=busy('point_side_happy', 'hands_hips', 0.0, 4.0, 0.7)),
          'JJ': on_stage('JJ', 'hands_up_small', 'laugh', 'SIS', act=[{'t': 1.9, 'pose': 'jump_joy', 'lift': 0.5, 'dur': 0.5}, {'t': 2.45, 'pose': 'hands_up_small'}]),
          'MIK': on_stage('MIK', 'hands_up_small', 'laugh', 'SIS', props=SPADE, act=[{'t': 2.0, 'pose': 'jump_joy', 'lift': 0.5, 'dur': 0.5}, {'t': 2.55, 'pose': 'hands_up_small'}])},
         wide('SIS', [ST[0] - 4.0, 6.6, ST[1] - 14.0], [ST[0] - 2.5, 5.8, ST[1]], 48),
         [('SIS', 'Now... who wants watermelon? I\'m buying!', 0.2), ('JJ', 'Me! Me! Me!', 2.6)],
         fx=[fx('hearts', 'MIK', 2.2)])
for w in ('JJ', 'MIK'):
    accept(f'ground {w}@13', 'прыгают от радости на сцене')
accept('slide SIS@5', 'сестра подпрыгивает от радости на месте')
accept('slide JJ@13', 'JJ подпрыгивает от радости на месте')
finish()
