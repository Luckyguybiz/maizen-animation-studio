"""x04 «Переодевание» (after part8, before x05): the host on the stage opens the afternoon beach games: three games,
the grand prize the festival chest of emeralds. JJ can't wait; the sister wants to win something herself this time
(everybody only cheers JJ); Mikey will play with his golden spade. Before a beach hut the two expelled bandits put on
a disguise: a puff of smoke and they are villagers («Good day, neighbor!»). They sign up with the host, who welcomes
his new friends; the sister narrows her eyes.
"""
from ext_lib import *

part('x04')
SY = STAGE_Y
POS.update(HOST=(83.0, 58.5), JJ=(76.5, 43.5), SIS=(80.5, 42.8), MIK=(85.0, 43.8))
# the prize is the stage's own pedestal of emeralds and gold (world: blocks x 29..31, z 22), no prop on it
HUT = (-265.0, 45.0)                         # before the fifth beach hut (x02), its door behind them


def host(text, look='SIS', pose='open_palms_explain', alt='point_up', face='joy', more=(), props=None, fx_=None, side=0, d=13.0):
    """the host up on the stage, seen from the field in front of it (the lens at the edge of the stage, a little up)"""
    others = {w: A(w, 'stand_smile', 'joy', look='HOST') for w in ('JJ', 'SIS', 'MIK')}
    lines = [('HOST', text)] + list(more)
    need = sum(est(l[1]) + 0.15 for l in lines) + 0.4
    acts = {'HOST': A('HOST', pose, face, look=look, dy=SY, act=busy(pose, alt, 0.0, need, 0.7)), **others}
    h = POS['HOST']
    import math
    a = math.radians(-90 + side)             # from the north, turned `side` degrees
    eye = [h[0] + d * math.cos(a) * 0 + d * math.sin(math.radians(side)), SY + 5.0, h[1] - d * math.cos(math.radians(side))]
    kw = {}
    if fx_:
        kw['fx'] = fx_
    return beat(acts, wide('HOST', eye, [h[0], SY + 3.9, h[1]], 30), lines, props=(props or None), **kw)


# 1. wide over the field to the stage: the host calls everybody (establishing: the stage, the arch, the flags)
t = beat({'HOST': A('HOST', 'point_up', 'joy', look='JJ', dy=SY, act=busy('point_up', 'open_palms_explain', 0.0, 4.0, 0.7)),
          'JJ': A('JJ', 'stand_smile', 'joy', at=(70.0, 30.0), look='HOST', act=[{'t': 0.0, 'walk': [list(POS['JJ'])], 'dur': 2.6}]),
          'SIS': A('SIS', 'stand_smile', 'calm', at=(78.0, 29.0), look='HOST', act=[{'t': 0.2, 'walk': [list(POS['SIS'])], 'dur': 2.6}]),
          'MIK': A('MIK', 'stand_smile', 'joy', at=(90.0, 30.0), look='HOST', props=[hold('spade_gold', scale=0.09)],
                   act=[{'t': 0.1, 'walk': [list(POS['MIK'])], 'dur': 2.6}])},
         wide('HOST', [96.0, 11.0, 66.0 + 0.0 - 50.0], [80.0, 4.0, 50.0], 52, move='push', amt=0.12),
         [('HOST', 'Attention, beach friends! The festival is not over yet!', 0.3)], gaze=False, establish=True)
steps(t + 0.2, 2.6, gain=-12)
cue(t + 0.1, 'note/trumpet', -10)
for w in ('JJ', 'SIS', 'MIK'):
    accept(f'slide {w}@1', 'герои идут по песку к сцене')

# 2. the host: this afternoon, the beach games
t = host('This afternoon... the beach games! Three games, one big prize!', look='JJ', side=-15)
cue(t + 0.3, 'mob/villager/yes1', -10)

# 3. the prize: the festival chest of emeralds, sparkling
t = beat({'HOST': A('HOST', 'point_right', 'joy', look=(75.0, 55.0), dy=SY, act=busy('point_right', 'open_palms_explain', 0.0, 4.0, 0.8))},
         wide('HOST', [77.0, SY + 4.6, 45.5], [78.0, SY + 2.4, 56.0], 40),
         [('HOST', 'The winner gets the festival chest of emeralds!', 0.2)],
         fx=[fx('sparkles', 'HOST', 0.4), fx('sparkles', 'HOST', 1.6)])
cue(t + 0.4, 'random/levelup', -14)

# 4. JJ, all fired up
O = {'SIS': ('stand_smile', 'calm'), 'MIK': ('stand_smile', 'joy')}
talk('JJ', 'Beach games? YES! Let\'s go, sis!', 'SIS', 'hands_up_small', 'joy', alt='proud_hands_hips',
     others={'SIS': ('arms_crossed', 'calm'), 'MIK': A('MIK', 'stand_smile', 'joy', look='JJ', props=[hold('spade_gold', scale=0.09)])},
     fx_=[fx('sparkles', 'JJ', 0.3)])

# 5. the sister: this time *I* win something
talk('SIS', 'This time I win something. Everybody only cheers for YOU, JJ.', 'JJ', 'arms_crossed_annoyed', 'sad', alt='hands_on_hips',
     others={'JJ': ('stand_smile', 'surprise')}, fx_=[fx('sweat', 'SIS', 0.6)])

# 6. JJ: you won the castle contest! she: that was the castle
talk('JJ', 'Hey! You won the castle contest!', 'SIS', 'open_palms_explain', 'joy', alt='shrug',
     more=[('SIS', 'That was the castle. I want a prize of my OWN.')],
     others={'SIS': ('arms_crossed_annoyed', 'sad')})

# 7. the sister, a fist: a prize of my own
talk('SIS', 'Just watch me, little brother!', 'JJ', 'proud_hands_hips', 'smug', alt='hands_on_hips',
     others={'JJ': ('stand_smile', 'joy')}, fx_=[fx('sparkles', 'SIS', 0.4)])

# 8. Mikey, his golden spade held up: shiny!
t = talk('MIK', 'And I will play with my golden spade! Shiny!', 'JJ', 'hold_item_forward', 'joy', alt='stand_smile',
         others={'JJ': ('stand_smile', 'laugh')}, fx_=[fx('sparkles', 'MIK', 0.3), fx('sparkles', 'MIK', 1.5)])
S['shots'][-1]['actors']['MIK']['props'] = [hold('spade_gold', scale=0.09)]
cue(t + 0.3, 'random/orb', -12)

# ---------------------------------------------------------------- before the beach hut: the disguise
POS.update(BOSS=(HUT[0] - 1.8, HUT[1]), P1=(HUT[0] + 1.8, HUT[1]))
prefer(lambda e: e[2])                       # the lens on the sea side, the huts behind the two

# 9. wide: the huts; the two kicked-out bandits sulk before a door
t = beat({'BOSS': A('BOSS', 'arms_crossed_annoyed', 'anger', look='P1', act=busy('arms_crossed_annoyed', 'angry_fists', 0.0, 5.0, 0.8)),
          'P1': A('P1', 'sad_slump', 'sad', look='BOSS', act=busy('sad_slump', 'stand_worried', 0.0, 5.0, 0.8))},
         wide('BOSS', [HUT[0] + 9.0, 9.0, HUT[1] - 22.0], [HUT[0], 2.5, HUT[1] + 3.0], 50, move='push', amt=0.1),
         [('BOSS', 'They kicked us out of the contest...', 0.3), ('P1', 'No more prizes for us, boss.')], gaze=False)
cue(t + 0.3, 'mob/pillager/idle3', -12)

# 10. the boss gets an idea: villagers can still play
talk('BOSS', 'Villagers can still play the games. So... we will be villagers!', 'P1', 'point_side_happy', 'smug', alt='evil_rub_hands',
     others={'P1': ('head_tilt_curious', 'surprise')}, fx_=[fx('emote', 'BOSS', 0.2, icon='idea', dur=0.9)])
cue(S['T'] - 2.5, 'note/pling', -8)

# 11. the other: but we are not villagers. the boss: we are NOW
talk('P1', 'But boss... we are not villagers.', 'BOSS', 'shrug', 'worry', alt='head_tilt_curious',
     more=[('BOSS', 'We are NOW!')], others={'BOSS': ('evil_rub_hands', 'smug')})

# 12. a spin and a puff of smoke round both of them
t = beat({'BOSS': A('BOSS', 'power_spread', 'smug', look='P1', act=[{'t': 0.1, 'turn': 340, 'dur': 0.7}, {'t': 0.9, 'pose': 'hands_up_small'}]),
          'P1': A('P1', 'power_spread', 'surprise', look='BOSS', act=[{'t': 0.15, 'turn': 20, 'dur': 0.7}, {'t': 0.9, 'pose': 'hands_up_small'}])},
         wide('BOSS', [HUT[0], 5.6, HUT[1] - 10.5], [HUT[0], 3.2, HUT[1]], 48),
         [('BOSS', 'Disguise... ON!', 0.1)], gaze=False, dur=1.6,
         fx=[fx('poof', 'BOSS', 0.85), fx('poof', 'P1', 0.9), fx('sparkles', 'BOSS', 0.9), fx('sparkles', 'P1', 1.0)])
cue(t + 0.85, 'random/fizz', -4)
cue(t + 0.9, 'entity/player/attack/sweep3', -8)

# 13. the smoke clears: two villagers. «good day, neighbor!»
POS.update(V1=POS['BOSS'], V2=POS['P1'])
# (each in his own lens: listening, a head turns to the speaker, so a shared lens showed one of them in profile)
t = talk('V1', "Good day, neighbor! Lovely day, isn't it?", 'V2', 'proud_hands_hips', 'joy', alt='hands_up_small',
         others={'V2': ('hands_up_small', 'joy')}, fx_=[fx('poof', 'V1', 0.0), fx('poof', 'V2', 0.05)])
cue(t + 0.4, 'mob/villager/idle2', -8)
t = talk('V2', 'Hrrm! Lovely weather, neighbor!', 'V1', 'hands_up_small', 'joy', alt='stand_smile',
         others={'V1': ('proud_hands_hips', 'joy')})
cue(t + 0.3, 'mob/villager/idle3', -8)

# 14. they snicker... in the bandits' voice
talk('V1', 'Nobody will ever know! Ha ha!', 'V2', 'evil_rub_hands', 'smug', alt='laugh_bend',
     more=[('V2', 'Quiet! Villagers do not laugh like bandits!')], others={'V2': ('stand_worried', 'worry')})

# ---------------------------------------------------------------- back at the stage: the sign-up
POS.update(V1=(90.5, 46.0), V2=(94.0, 46.5))
prefer(None)

# 15. the two «villagers» walk up to the stage
t = beat({'V1': A('V1', 'stand_smile', 'joy', at=(101.0, 39.0), look='HOST', act=[{'t': 0.0, 'walk': [list(POS['V1'])], 'dur': 1.8}, {'t': 1.9, 'pose': 'hands_up_small'}]),
          'V2': A('V2', 'stand_smile', 'joy', at=(104.5, 40.0), look='HOST', act=[{'t': 0.1, 'walk': [list(POS['V2'])], 'dur': 1.8}, {'t': 2.0, 'pose': 'stand_smile'}]),
          'HOST': A('HOST', 'stand_smile', 'joy', look='V1', dy=SY, act=busy('stand_smile', 'head_tilt_curious', 0.0, 4.0, 0.8))},
         wide('V1', [104.0, 6.5, 53.0], [93.0, 3.5, 42.0], 50),
         [('V1', 'Good day! We would like to play the games!', 0.4)], gaze=False)
steps(t, 1.8, gain=-12)
for w in ('V1', 'V2'):
    accept(f'slide {w}@15', 'переодетые разбойники идут к сцене')

# 16. the host: welcome, new friends!
POS['HOST'] = (83.0, 58.5)
host('Welcome, new friends! The more the merrier!', look='V1', pose='open_palms_explain', alt='wave_hi', side=20)
S['shots'][-1]['actors'].update({'V1': A('V1', 'stand_smile', 'joy', look='HOST'), 'V2': A('V2', 'stand_smile', 'joy', look='HOST')})

# 17. the sister narrows her eyes at them
talk('SIS', "New friends? I don't think so...", 'V1', 'head_tilt_curious', 'anger', alt='arms_crossed',
     others={'JJ': ('stand_smile', 'joy')}, fx_=[fx('emote', 'SIS', 0.2, icon='question', dur=1.0)])

# 18. JJ: what is it, sis? — nothing... yet
talk('JJ', 'What is it, sis?', 'SIS', 'head_tilt_curious', 'surprise', alt='stand_smile',
     more=[('SIS', 'Nothing... yet.')], others={'SIS': ('arms_crossed', 'anger')})
accept('slide SIS@6', 'сестра переминается на месте')
accept('slide BOSS@12', 'главарь переминается на месте')
accept('slide JJ@6', 'JJ переминается на месте')
finish()
