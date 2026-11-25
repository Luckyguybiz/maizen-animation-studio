"""x06 «Игра 2: бег до вышки» (after x05): the second game of the afternoon: a race along the beach from the pier to
the lifeguard tower. JJ, Mikey and the «new villager» (the boss in disguise) run; behind an umbrella the second
disguised bandit rolls a beach ball under JJ's feet. JJ falls; Mikey stops to help him instead of running on; the
«villager» runs past laughing and touches the tower first. One to one. JJ: somebody threw a ball at me! The sister
saw a hat behind that umbrella...
"""
from ext_lib import *

part('x06')
LANE = {'JJ': -12.5, 'MIK': -16.0, 'V1': -19.5}          # the lanes of the race (z), on the clear sand above the waterline
X0 = -5.0                                                # the start line, west of the pier's steps
POS.update(JJ=(X0, LANE['JJ']), MIK=(X0, LANE['MIK']), V1=(X0, LANE['V1']), HOST=(-12.0, -7.0), SIS=(-15.5, -8.5),
           V2=(-76.0, -9.5))
TRIP = (-78.0, LANE['JJ'])                               # where the ball meets JJ's feet
TOWER = (-201.0, -13.5)                                  # before the lifeguard tower's legs (blocks x -82..-79, z -4..-1)
MEGA = [hold('megaphone')]
SPADE = [hold('spade_gold', scale=0.09)]
prefer(lambda e: abs(e[2] + 2.0))                        # the lens on the land side of the runners, the sea behind them
_talk = talk


def talk(*a, side=72, **k):
    """the talks of this scene: the lens further round to the speaker's side (the others stand close, their backs
    would fill the frame)"""
    return _talk(*a, side=side, **k)


# 1. wide: the start line by the pier; the three runners, the host with his megaphone, the sister to the side
t = beat({'JJ': A('JJ', 'hands_on_hips', 'joy', yaw=90, act=busy('hands_on_hips', 'arms_up', 0.0, 5.0, 0.8)),
          'MIK': A('MIK', 'stand_smile', 'joy', yaw=90, props=SPADE, act=busy('stand_smile', 'hands_up_small', 0.1, 5.0, 0.9)),
          'V1': A('V1', 'arms_crossed_smug', 'smug', yaw=90, act=busy('arms_crossed_smug', 'evil_rub_hands', 0.0, 5.0, 1.0)),
          'HOST': A('HOST', 'open_palms_explain', 'joy', look='MIK', act=busy('open_palms_explain', 'point_side_happy', 0.0, 5.0, 0.8)),
          'SIS': A('SIS', 'hands_up_small', 'joy', look='JJ', act=busy('hands_up_small', 'stand_smile', 0.2, 5.0, 0.7))},
         wide('HOST', [X0 - 16.0, 7.0, -38.0], [X0 - 6.0, 2.5, -12.0], 52, move='push', amt=0.1),
         [('HOST', 'Game two! A race to the lifeguard tower!', 0.3)], gaze=False, establish=True)
cue(t + 0.2, 'note/trumpet', -10)

# 2. the host: the first to touch the tower wins a point
talk('HOST', 'The first one to touch the tower wins a point!', 'MIK', 'point_side_happy', 'joy', alt='open_palms_explain',
     others={'SIS': ('stand_smile', 'joy')}, props=None, d=8.5)

# 3. JJ stretches: the fastest kid on this beach
talk('JJ', "I'm the fastest kid on this beach!", 'MIK', 'proud_hands_hips', 'smug', alt='hands_up_small',
     others={'MIK': A('MIK', 'stand_smile', 'joy', look='JJ', props=SPADE)}, fx_=[fx('sparkles', 'JJ', 0.5)])

# 4. Mikey, the golden spade in his hand: and I'm the fastest turtle... kind of
talk('MIK', "And I'm the fastest turtle! ...Kind of.", 'JJ', 'hands_up_small', 'joy', alt='shrug')
S['shots'][-1]['actors']['MIK']['props'] = SPADE

# 5. the «villager», smug: good luck, little neighbours
t = talk('V1', 'Good luck, little neighbors.', 'MIK', 'arms_crossed_smug', 'smug', alt='evil_rub_hands',
         others={'MIK': A('MIK', 'head_tilt_curious', 'worry', look='V1', props=SPADE)})
cue(t + 0.3, 'mob/villager/idle2', -12)

# 6. the sister cheers from the side
talk('SIS', 'Go, JJ! Go, Mikey! You can do it!', 'JJ', 'hands_up_small', 'joy', alt='point_side_happy',
     others={'JJ': A('JJ', 'stand_smile', 'joy', look='SIS')}, fx_=[fx('hearts', 'SIS', 0.6)])

# 7. ready... set...
talk('HOST', 'Ready... set...', 'JJ', 'hands_up_small', 'joy', alt='stand_smile', d=8.5, act=[{'t': 0.1, 'pose': 'hands_up_small'}])

# 8. the three crouch at the line, low from the front
t = beat({'JJ': A('JJ', 'sneak', 'anger', yaw=90, act=shake(0.0, 1.6, 2.0)),
          'MIK': A('MIK', 'sneak', 'anger', yaw=90, props=SPADE, act=shake(0.0, 1.6, 2.2)),
          'V1': A('V1', 'sneak', 'smug', yaw=90, act=shake(0.0, 1.6, 1.8))},
         wide('JJ', [X0 - 11.0, 3.4, LANE['MIK'] + 3.0], [X0, 2.6, LANE['MIK']], 50),
         [('HOST', 'GO!', 1.0)], gaze=False, dur=1.8)
cue(t + 1.0, 'note/didgeridoo', -2)

# 9. wide: they shoot off along the sand, dust flying
D9 = 30.0
t = beat({w: A(w, 'run_happy', 'joy' if w != 'V1' else 'smug', yaw=90, props=SPADE if w == 'MIK' else None,
               act=[{'t': 0.0, 'walk': [[X0 - D9 * (1.0 if w == 'JJ' else 0.85 if w == 'V1' else 0.7), LANE[w]]], 'dur': 2.0, 'run': True}])
          for w in ('JJ', 'MIK', 'V1')},
         wide('JJ', [X0 - 34.0, 6.0, -1.0], [X0 - 14.0, 2.0, -17.0], 54),
         [('JJ', 'Hyaaa! See you at the tower!', 0.1)], gaze=False, dur=2.4,
         fx=[fx('dust', 'JJ', 0.2), fx('dust', 'V1', 0.4), fx('dust', 'MIK', 0.6)])
steps(t, 2.0, gain=-8)
for w in ('JJ', 'MIK', 'V1'):
    accept(f'slide {w}@9', 'бегут по песку')
    for k in (10, 13, 18):
        accept(f'slide {w}@{k}', 'бегут по песку')

# 10. from the side: JJ in front, the «villager» behind him, Mikey puffing at the back
XA = -38.0
t = beat({'MIK': A('MIK', 'run_happy', 'worry', at=(XA + 9, LANE['MIK']), yaw=90, props=[hold('spade_gold', scale=0.09, side='Left')], act=[{'t': 0.0, 'walk': [[XA - 9, LANE['MIK']]], 'dur': 2.4, 'run': True}])},
         wide('MIK', [XA - 14.0, 4.0, -3.0], [XA - 6.0, 2.6, -16.0], 50),
         [('MIK', 'My legs... are so... short!', 0.3)], gaze=False, dur=2.6, fx=[fx('sweat', 'MIK', 0.5)])
steps(t, 2.4, gain=-8)
accept('sight MIK@10', 'Майки бежит позади всех, его на миг закрывают другие бегуны')

# 11. behind an umbrella: the second «villager» crouches with a beach ball
BALL0 = [POS['V2'][0] - 1.6, 0.6, POS['V2'][1] - 2.4]
t = beat({'V2': A('V2', 'sneak', 'smug', look=TRIP, act=busy('sneak', 'evil_rub_hands', 0.0, 4.0, 0.7))},
         lens('V2', TRIP, d=7.0, side=50), [('V2', 'Here comes the little hero...', 0.2)],
         props=[prop('ball', BALL0, scale=0.3)])
cue(t + 0.4, 'mob/villager/idle3', -12)

# 12. he rolls the ball out across the sand
t = beat({'V2': A('V2', 'sneak', 'smug', look=TRIP, act=[{'t': 0.2, 'pose': 'push_hands'}, {'t': 0.8, 'pose': 'evil_rub_hands'}])},
         wide('V2', [POS['V2'][0] - 6.0, 4.0, -2.0], [POS['V2'][0] - 1.0, 1.0, -12.0], 50),
         [('V2', 'Roll, little ball. Roll!', 0.2)],
         props=[prop('ball', BALL0, to=[TRIP[0] + 1.0, 0.6, TRIP[1]], tm=0.4, dur=1.2, spin=540, scale=0.3)])
cue(t + 0.4, 'block/sand/sand7', -10)
accept('wall ball@12', 'мяч катится по песку')

# 13. JJ at full speed: the ball under his feet: he flies forward into the sand
t = beat({'JJ': A('JJ', 'run_happy', 'joy', at=(TRIP[0] + 9, TRIP[1]), yaw=90,
                  act=[{'t': 0.0, 'walk': [[TRIP[0] + 0.5, TRIP[1]]], 'dur': 0.8, 'run': True},
                       {'t': 0.85, 'pose': 'fall_forward', 'face': 'surprise', 'move': [-2.5, 0.0], 'dur': 0.5, 'lift': 0.6}])},
         wide('JJ', [TRIP[0] + 2.0, 3.6, TRIP[1] + 9.0], [TRIP[0] + 1.5, 1.6, TRIP[1]], 52),
         [('JJ', 'Whoa-oa-oa!', 0.75)], gaze=False, dur=2.2,
         props=[prop('ball', [TRIP[0] + 1.0, 0.6, TRIP[1]], to=[TRIP[0] - 6.0, 0.6, TRIP[1] - 4.0], tm=0.85, dur=1.0, spin=400, scale=0.3)],
         fx=[fx('crit', 'JJ', 0.85), fx('dust', 'JJ', 1.35), fx('crumbs', 'JJ', 1.4, tex='sand')])
steps(t, 0.8, gain=-8)
cue(t + 0.85, 'entity/player/attack/knockback1', -6)
cue(t + 1.35, 'damage/fallsmall', -4)
cue(t + 1.4, 'block/sand/sand12', 0)
accept('ground JJ@13', 'JJ спотыкается о мяч и падает лицом в песок')
accept('wall JJ@13', 'JJ падает в песок')

# 14. JJ, face down in the sand: ow... my nose
JJD = (TRIP[0] - 2.5, TRIP[1])
POS['JJ'] = JJD
t = beat({'JJ': A('JJ', 'lying_face_down', 'dizzy', yaw=90, act=[{'t': 1.0, 'pose': 'sit_dizzy'}] + shake(0.0, 2.6, 1.0))},
         wide('JJ', [JJD[0] - 4.5, 3.4, JJD[1] + 5.0], [JJD[0], 1.2, JJD[1]], 46),
         [('JJ', 'Ow... my nose... sand everywhere...', 0.3)], gaze=False, fx=[fx('dizzy', 'JJ', 0.3)])
accept('ground JJ@14', 'JJ лежит на песке и садится')

# 15. Mikey runs up and stops: JJ! are you okay?
POS['MIK'] = (JJD[0] + 1.5, JJD[1] - 3.0)
t = talk('MIK', 'JJ! Are you okay?', 'JJ', 'stand_worried', 'worry', alt='hands_up_small', side=-72,
         others={'JJ': A('JJ', 'sit_dizzy', 'dizzy', look='MIK')}, fx_=[fx('sweat', 'MIK', 0.2)])
S['shots'][-1]['actors']['MIK']['props'] = SPADE
accept('ground JJ@15', 'JJ сидит на песке')

# 16. JJ, sitting: go, Mikey, go! win it!
talk('JJ', 'Go, Mikey, go! Win it for us!', 'MIK', 'sit_relaxed', 'joy', alt='sit_ground', side=72,
     others={'MIK': A('MIK', 'stand_worried', 'worry', look='JJ', props=SPADE)})
c = S['shots'][-1]['cam']; c['look'][1] = 2.4; c['eye'][1] = 3.6
accept('ground JJ@16', 'JJ сидит на песке')

# 17. Mikey shakes his head and holds out his hand: you're my buddy
t = talk('MIK', "No way! You're my buddy! Up you get!", 'JJ', 'hold_out_r', 'joy', alt='stand_worried', side=-72,
         others={'JJ': A('JJ', 'sit_dizzy', 'love', look='MIK', act=[{'t': 1.6, 'pose': 'stand_smile', 'lift': 0.3}])},
         fx_=[fx('hearts', 'JJ', 1.6)])
accept('ground JJ@17', 'JJ сидит на песке, Майки помогает ему встать')
accept('wall JJ@17', 'JJ поднимается с песка, ноги на миг в песке')

# 18. the «villager» runs right past the two, laughing
POS['JJ'] = (JJD[0] + 0.5, JJD[1] + 1.5)
t = beat({'V1': A('V1', 'run_happy', 'laugh', at=(JJD[0] + 12, LANE['V1']), yaw=90,
                  act=[{'t': 0.0, 'walk': [[JJD[0] - 14, LANE['V1']]], 'dur': 2.0, 'run': True}]),
          'JJ': A('JJ', 'stand_worried', 'surprise', look=(JJD[0], LANE['V1'])),
          'MIK': A('MIK', 'stand_worried', 'surprise', look=(JJD[0], LANE['V1']), props=SPADE)},
         wide('V1', [JJD[0] - 2.0, 4.6, -31.0], [JJD[0], 2.6, -16.0], 54),
         [('V1', 'Sorry! Bye-bye, slowpokes!', 0.3)], gaze=False, dur=2.3, fx=[fx('dust', 'V1', 0.6)])
steps(t, 2.0, gain=-10)
cue(t + 0.3, 'mob/pillager/celebrate4', -12)

prefer(lambda e: e[2])                                   # at the tower: the lens on the sea side, the tower behind them

# 19. at the tower: the host and the sister wait; the «villager» slaps the tower's leg: I win!
POS.update(HOST=(-189.0, -8.0), SIS=(-191.5, -12.0), V1=TOWER)
t = beat({'V1': A('V1', 'run_happy', 'joy', at=(TOWER[0] + 14, TOWER[1]), look=(TOWER[0] - 3, TOWER[1] + 3),
                  act=[{'t': 0.0, 'walk': [list(TOWER)], 'dur': 1.2, 'run': True}, {'t': 1.25, 'pose': 'push_hands'}, {'t': 1.7, 'pose': 'jump_joy', 'lift': 0.5}]),
          'HOST': A('HOST', 'stand_smile', 'surprise', look='V1', props=MEGA),
          'SIS': A('SIS', 'stand_worried', 'surprise', look='V1')},
         wide('V1', [TOWER[0] + 6.0, 6.0, TOWER[1] - 14.0], [TOWER[0] + 1.0, 3.5, TOWER[1] + 1.0], 52),
         [('V1', 'I touched it! I WIN!', 1.3)], gaze=False, dur=2.8, fx=[fx('dust', 'V1', 0.4), fx('sparkles', 'V1', 1.7)])
steps(t, 1.2, gain=-10)
cue(t + 1.3, 'step/wood1', -4)
accept('slide V1@19', 'житель добегает до вышки')

# 20. the host: a point for our new villager friend
t = talk('HOST', 'A point for... our new villager friend!', 'V1', 'point_side_happy', 'joy', alt='open_palms_explain', d=8.5,
         others={'V1': A('V1', 'proud_hands_hips', 'smug', look='HOST')})
cue(t + 0.4, 'mob/villager/yes3', -12)

# 21. the sister, arms crossed, eyes narrow
talk('SIS', 'That was a very fast villager.', 'V1', 'arms_crossed_annoyed', 'worry', alt='head_tilt_curious',
     others={'V1': A('V1', 'proud_hands_hips', 'smug', look='SIS')})

# 22. JJ limps in with Mikey under his arm: we made it... second
POS.update(JJ=(-184.0, -15.0), MIK=(-181.5, -16.0))
t = beat({'JJ': A('JJ', 'hug_side_r', 'dizzy', at=(-172.0, -15.0), look='SIS', act=[{'t': 0.0, 'walk': [list(POS['JJ'])], 'dur': 2.0}]),
          'MIK': A('MIK', 'hug_side_l', 'joy', at=(-169.5, -16.0), look='JJ', props=SPADE, act=[{'t': 0.0, 'walk': [list(POS['MIK'])], 'dur': 2.0}]),
          'SIS': A('SIS', 'stand_worried', 'worry', look='JJ')},
         wide('MIK', [-192.0, 5.0, -24.0], [-180.0, 2.8, -15.0], 48),
         [('JJ', 'We made it... second. Ow, ow, ow...', 0.4)], gaze=False)
steps(t, 2.0, gain=-12)
for w in ('JJ', 'MIK'):
    accept(f'slide {w}@22', 'JJ хромает к вышке, держась за Майки')

# 23. JJ: somebody threw a ball at me!
talk('JJ', 'Somebody threw a ball at me! On purpose!', 'SIS', 'angry_fists', 'anger', alt='open_palms_explain',
     others={'MIK': A('MIK', 'stand_worried', 'worry', look='JJ', props=SPADE)}, fx_=[fx('angry', 'JJ', 0.4)])

# 24. the sister: a ball? I saw a hat behind that umbrella...
talk('SIS', 'A ball? I saw a hat behind that umbrella...', 'JJ', 'head_tilt_curious', 'worry', alt='point_side_happy',
     fx_=[fx('emote', 'SIS', 0.5, icon='question', dur=1.0)])

# 25. the «villager» whistles and looks at the sky
POS['V1'] = (TOWER[0] + 2.0, TOWER[1] + 1.0)
t = beat({'V1': A('V1', 'look_up', 'smug', look=(TOWER[0] + 2.0, TOWER[1] - 5.0), act=busy('look_up', 'arms_crossed_smug', 0.0, 3.0, 0.8)),
          'SIS': A('SIS', 'arms_crossed_annoyed', 'worry', look='V1')},
         lens('V1', 'SIS', d=7.6, side=-40), [('V1', 'No idea. Nice weather today.', 0.2)],
         gaze={'on': 'V1', 'who': ['SIS']}, fx=[fx('sweat', 'V1', 0.6)])
cue(t + 0.2, 'note/flute', -14)

# 26. the host: one to one! next game: cake
POS['MIK'] = (-183.0, -14.0)
talk('HOST', 'One to one! Next game... the cake-eating contest!', 'MIK', 'open_palms_explain', 'joy', alt='point_side_happy', d=8.5)

# 27. Mikey: cake?! did somebody say CAKE?!
t = talk('MIK', 'Cake?! Did somebody say CAKE?!', 'HOST', 'hands_up_small', 'love', alt='jump_joy',
         fx_=[fx('hearts', 'MIK', 0.3), fx('sparkles', 'MIK', 1.0)])
S['shots'][-1]['actors']['MIK']['props'] = SPADE
cue(t + 0.3, 'random/levelup', -16)
for w, k, why in (('JJ', 8, 'бегуны пригнулись на старте и дрожат от нетерпения'), ('MIK', 8, 'бегуны пригнулись на старте'), ('V1', 8, 'бегуны пригнулись на старте'),
                  ('V2', 11, 'житель крадётся за зонтиком'), ('V2', 12, 'житель толкает мяч по песку'), ('JJ', 14, 'JJ садится на песке после падения'),
                  ('JJ', 17, 'Майки поднимает JJ с песка')):
    accept(f'slide {w}@{k}', why)
for k, w in ((15, 'JJ'),):
    S['shots'][k - 1]['actors'][w].setdefault('act', []).append({'t': 0.05, 'cycle': 'shake', 'cdur': round(S['shots'][k - 1]['dur'] - 0.1, 2), 'hz': 1.3})
finish()
