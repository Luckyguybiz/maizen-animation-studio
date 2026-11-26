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
MEGA = [hold('megaphone', scale=0.3)]   # (the sheet 26.11: at the scale of the library it stood before the lens as a yellow block, plan 22)
SPADE = [hold('spade_gold', scale=0.03)]
LEFT = [hold('spade_gold', scale=0.03, side='Left')]   # the spade in the hand that does not reach to JJ
prefer(lambda e: abs(e[2] + 2.0))                        # the lens on the land side of the runners, the sea behind them
_talk = talk
NEWACC = []          # the accepted gaps of the added shots, by their numbers now
INS = set()          # the 1-based numbers of the shots added by the scriptwriter's action (action-x.md)


def ins(*a, **k):
    t = beat(*a, **k)
    INS.add(len(S['shots']))
    return t


def old(n):
    """the number now of the shot that was the n-th before the added ones"""
    k = 0
    for i in range(1, len(S['shots']) + 1):
        if i not in INS:
            k += 1
            if k == n:
                return i
    return n


def talk(*a, side=48, **k):
    """the talks of this scene: the lens a little further round to the speaker's side (the others stand close, their
    backs would fill the frame). Not 72 degrees any more: that was the speaker's profile (#257, the owner 26.11: «все
    смотрят не туда»; #250: faces to us); ext_lib.lens brings 48 to its 34 and clear_lenses steps off a back"""
    return _talk(*a, side=side, **k)


# 1. wide: the start line by the pier; the three runners, the host with his megaphone, the sister to the side
# (#256, the owner 26.11: «ничего не происходит»): the runners listen to the host and warm up, a stretch, a hop, a
# kick of the legs, and on «race» they turn to the track all together
def _warm(who, acts):
    y = yaw_to(who, 'HOST')
    return A(who, acts[0][1], acts[0][2], yaw=y, act=[{'t': t_, 'pose': p_, 'face': f_} for t_, p_, f_ in acts[1:]] + [{'t': 2.3, 'turn': round(90 - y, 1), 'dur': 0.4}])


t = beat({'JJ': _warm('JJ', [(0, 'hands_on_hips', 'joy'), (0.3, 'arms_up', 'joy'), (1.0, 'kick_front', 'joy'), (1.6, 'proud_hands_hips', 'smug')]),
          'MIK': dict(_warm('MIK', [(0, 'stand_smile', 'joy'), (0.4, 'jump_joy', 'joy'), (1.1, 'hands_up_small', 'joy'), (1.8, 'stand_smile', 'joy')]), props=SPADE),
          'V1': _warm('V1', [(0, 'arms_crossed_smug', 'smug'), (0.6, 'evil_rub_hands', 'smug'), (1.4, 'kick_wind', 'smug'), (2.0, 'arms_crossed_smug', 'smug')]),
          'HOST': A('HOST', 'open_palms_explain', 'joy', look='MIK', act=[{'t': 1.6, 'pose': 'point_side_happy'}]),
          'SIS': A('SIS', 'wave_hi', 'joy', look='JJ', act=[{'t': 0.3, 'pose': 'wave_hi', 'lift': 0.3, 'dur': 0.3}, {'t': 2.2, 'pose': 'hands_up_small', 'lift': 0.3, 'dur': 0.3}])},
         wide('HOST', [X0 - 16.0, 7.0, -38.0], [X0 - 6.0, 2.5, -12.0], 52, move='push', amt=0.1),
         [('HOST', 'Game two! A race to the lifeguard tower!', 0.3)], gaze=False, establish=True)
cue(t + 0.2, 'note/trumpet', -10)

# 2. the host: the first to touch the tower wins a point
# (action-x #1: the rule is shown, not said: the megaphone points from the line to the tower far away)
t = beat({'HOST': A('HOST', 'point_side_happy', 'joy', look=TOWER, act=[{'t': 0.1, 'pose': 'point_side_happy', 'lift': 0.2, 'dur': 0.3}]),
          'SIS': A('SIS', 'stand_smile', 'joy', look=TOWER)},
         wide('HOST', [POS['HOST'][0] + 7.0, 5.0, POS['HOST'][1] - 6.0], [POS['HOST'][0] - 10.0, 3.8, POS['HOST'][1] - 3.0], 56),
         [], gaze=False, dur=1.5)
cue(t + 0.1, 'note/trumpet', -10)

# 3. JJ stretches: the fastest kid on this beach
talk('JJ', "I'm the fastest kid on this beach!", 'MIK', 'proud_hands_hips', 'smug', alt='hands_up_small',
     others={'MIK': A('MIK', 'stand_smile', 'joy', look='JJ', props=SPADE)}, fx_=[fx('sparkles', 'JJ', 0.5)])

# 4. Mikey, the golden spade in his hand: and I'm the fastest turtle... kind of
talk('MIK', "And I'm the fastest turtle! ...Kind of.", 'JJ', 'hands_up_small', 'joy', alt='shrug')
S['shots'][-1]['actors']['MIK']['props'] = SPADE

# 5. the «villager», smug: good luck, little neighbours
# (action-x #2: the warm-up: JJ lunges, Mikey reaches for his toes and cannot, the «villager» cracks his knuckles)
t = beat({'JJ': A('JJ', 'stand_smile', 'joy', yaw=90, act=[{'t': 0.1, 'pose': 'arms_up', 'lift': 0.3, 'dur': 0.4}, {'t': 0.8, 'pose': 'proud_hands_hips'}]),
          'MIK': A('MIK', 'stand_smile', 'joy', yaw=90, props=SPADE, act=[{'t': 0.1, 'pose': 'look_down'}, {'t': 0.5, 'pose': 'reach_table'}, {'t': 1.0, 'pose': 'sad_slump', 'face': 'sad'}]),
          'V1': A('V1', 'arms_crossed_smug', 'smug', yaw=90, act=[{'t': 0.2, 'pose': 'evil_rub_hands'}, {'t': 0.9, 'pose': 'arms_crossed_smug'}])},
         wide('JJ', [X0 - 12.0, 4.5, LANE['MIK'] + 6.0], [X0, 2.6, LANE['MIK']], 50), [], gaze=False, dur=1.5,
         fx=[fx('sweat', 'MIK', 0.9)])
cue(t + 0.1, 'block/sand/sand3', -10)
cue(t + 0.3, 'random/click', -6)
cue(t + 0.5, 'random/click', -6)
cue(t + 1.0, 'mob/turtle/hurt1', -14)

# 6. the sister cheers from the side
t = beat({'SIS': A('SIS', 'wave_hi', 'joy', look='JJ', act=[{'t': 0.0, 'pose': 'wave_hi', 'lift': 0.3, 'dur': 0.3}, {'t': 0.5, 'pose': 'hands_up_small', 'lift': 0.3, 'dur': 0.3}])},
         lens('SIS', 'JJ', d=7.6, side=50), [], gaze=False, dur=1.0, fx=[fx('hearts', 'SIS', 0.2)])
cue(t + 0.2, 'random/orb', -12)

# 7. ready... set...
# (action-x #3: the count is the megaphone going up and down)
t = beat({'HOST': A('HOST', 'stand_smile', 'joy', look='JJ', act=[{'t': 0.1, 'pose': 'hands_up_small'}, {'t': 1.0, 'pose': 'point_side_happy', 'lift': 0.2, 'dur': 0.3}])},
         lens('HOST', 'JJ', d=8.0, side=-45, h=2.6, lh=4.2), [], gaze=False, dur=1.5)
cue(t + 0.2, 'note/bass', -6)
cue(t + 0.6, 'note/bass', -6)
cue(t + 1.0, 'note/pling', -4)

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
         [], gaze=False, dur=1.2,   # (the standard's silence: the run without words held 6.0 s, the norm is under 6)
         fx=[fx('dust', 'JJ', 0.2), fx('dust', 'V1', 0.4), fx('dust', 'MIK', 0.6)])
steps(t, 1.2, gain=-8)
# (action-x #4-6: three angles of the run instead of JJ's shout)
# 9b. side: JJ runs, his arms working
XJ = X0 - 40.0
t = ins({'JJ': A('JJ', 'run_happy', 'anger', at=(XJ + 6, LANE['JJ']), yaw=90, act=[{'t': 0.0, 'walk': [[XJ - 6, LANE['JJ']]], 'dur': 1.0, 'run': True}])},
        wide('JJ', [XJ, 3.6, LANE['JJ'] + 9.0], [XJ, 2.8, LANE['JJ']], 46), [], gaze=False, dur=1.0, fx=[fx('dust', 'JJ', 0.3)], back=True)
steps(t, 1.0, gain=-8)
# 9c. towards the lens: Mikey, puffing, falls behind step by step
XM = X0 - 30.0
t = ins({'MIK': A('MIK', 'run_happy', 'worry', at=(XM, LANE['MIK']), yaw=90, props=SPADE, act=[{'t': 0.0, 'walk': [[XM - 5, LANE['MIK']]], 'dur': 1.0, 'run': True}])},
        wide('MIK', [XM - 12.0, 3.6, LANE['MIK'] + 1.0], [XM - 3.0, 3.0, LANE['MIK']], 44), [], gaze=False, dur=1.0, fx=[fx('sweat', 'MIK', 0.2)])
steps(t, 1.0, gain=-8)
cue(t + 0.5, 'mob/turtle/hurt2', -14)
# 9d. side: the «villager» runs primly like a villager... then forgets himself and tears off like a bandit
XV = X0 - 36.0
t = ins({'V1': A('V1', 'stand_smile', 'smug', at=(XV + 4, LANE['V1']), yaw=90,
                 act=[{'t': 0.0, 'walk': [[XV + 1.5, LANE['V1']]], 'dur': 0.5}, {'t': 0.5, 'pose': 'run_happy', 'face': 'anger'}, {'t': 0.5, 'walk': [[XV - 8, LANE['V1']]], 'dur': 0.5, 'run': True}])},
        wide('V1', [XV, 3.6, LANE['V1'] + 10.0], [XV, 2.8, LANE['V1']], 48), [], gaze=False, dur=1.0, fx=[fx('dust', 'V1', 0.55)], back=True)
steps(t, 1.0, gain=-8)
cue(t + 0.5, 'mob/pillager/idle2', -12)
NEWACC.extend((f'slide {w}@{k}', 'бежит по песку') for w, k in (('JJ', len(S['shots']) - 2), ('MIK', len(S['shots']) - 1), ('V1', len(S['shots']))))
for w in ('JJ', 'MIK', 'V1'):
    accept(f'slide {w}@9', 'бегут по песку')
    for k in (10, 13, 18):
        accept(f'slide {w}@{k}', 'бегут по песку')

# 10. from the side: JJ in front, the «villager» behind him, Mikey puffing at the back
XA = -38.0
t = beat({'MIK': A('MIK', 'run_happy', 'worry', at=(XA + 9, LANE['MIK']), yaw=90, props=[hold('spade_gold', scale=0.03, side='Left')], act=[{'t': 0.0, 'walk': [[XA - 9, LANE['MIK']]], 'dur': 2.4, 'run': True}])},
         wide('MIK', [XA - 14.0, 4.0, -3.0], [XA - 6.0, 2.6, -16.0], 50),
         [('MIK', 'My legs... are so... short!', 0.3)], gaze=False, dur=2.6, fx=[fx('sweat', 'MIK', 0.5)])
steps(t, 2.4, gain=-8)
accept('sight MIK@10', 'Майки бежит позади всех, его на миг закрывают другие бегуны')

# 11. behind an umbrella: the second «villager» crouches with a beach ball
BALL0 = [POS['V2'][0] - 1.6, 0.05, POS['V2'][1] - 2.4]   # (on the sand: at 0.6 it hung over it, float)
# (action-x #7: no words: behind the umbrella the hand takes the ball and sets it rolling)
t = beat({'V2': A('V2', 'sneak', 'smug', look=TRIP, act=[{'t': 0.2, 'pose': 'reach_table'}, {'t': 0.8, 'pose': 'push_hands'}, {'t': 1.2, 'pose': 'evil_rub_hands'}])},
         lens('V2', TRIP, d=6.5, side=50), [], gaze=False, dur=1.5,
         # (the coordinator, 26.11, ADR 0018): his hand takes the ball off the sand and sets it rolling
         props=[{'kind': 'ball', 'at': BALL0, 'into': 'V2', 'tm': 0.2, 'dur': 0.35, 'arc': 0.3, 'scale': 0.3, 't1': 0.8},
                {'kind': 'ball', 'at': BALL0, 'from': 'V2', 'to': [BALL0[0] - 1.5, 0.05, BALL0[2] - 1.5], 'tm': 0.8, 'dur': 0.7, 'arc': 0.1, 'spin': 200, 'scale': 0.3, 't0': 0.8}])
cue(t + 0.8, 'block/sand/sand7', -8)
accept('wall ball@11', 'житель толкает мяч по песку')
accept('wall V2@11', 'мяч в руке жителя (бросок движка)')

# 12. he rolls the ball out across the sand
t = beat({'V2': A('V2', 'sneak', 'smug', look=TRIP, act=[{'t': 0.2, 'pose': 'push_hands'}, {'t': 0.8, 'pose': 'evil_rub_hands'}])},
         wide('V2', [POS['V2'][0] - 6.0, 4.0, -2.0], [POS['V2'][0] - 1.0, 1.0, -12.0], 50),
         [('V2', 'Roll, little ball. Roll!', 0.2)],
         props=[prop('ball', BALL0, to=[TRIP[0] + 1.0, 0.05, TRIP[1]], tm=0.4, dur=1.2, spin=540, scale=0.3)])
cue(t + 0.4, 'block/sand/sand7', -10)
accept('wall ball@12', 'мяч катится по песку')

# 13. JJ at full speed: the ball under his feet: he flies forward into the sand
t = beat({'JJ': A('JJ', 'run_happy', 'joy', at=(TRIP[0] + 9, TRIP[1]), yaw=90,
                  act=[{'t': 0.0, 'walk': [[TRIP[0] + 1.0, TRIP[1]]], 'dur': 0.7, 'run': True},
                       {'t': 0.7, 'pose': 'hands_up_small', 'face': 'surprise', 'move': [-2.4, 0.0], 'dur': 0.9, 'lift': 0.9},
                       {'t': 1.6, 'pose': 'fall_forward', 'face': 'fear', 'move': [-2.6, 0.0], 'dur': 0.5, 'lift': 0.6}])},
         wide('JJ', [TRIP[0] + 0.5, 3.6, TRIP[1] + 10.0], [TRIP[0] - 1.0, 1.6, TRIP[1]], 54),
         [], gaze=False, dur=2.6,
         props=[prop('ball', [TRIP[0] + 1.0, 0.05, TRIP[1]], to=[TRIP[0] - 1.4, 0.05, TRIP[1]], tm=0.7, dur=0.9, spin=720, scale=0.3, t1=1.6),
                prop('ball', [TRIP[0] - 1.4, 0.05, TRIP[1]], to=[TRIP[0] - 8.0, 0.05, TRIP[1] - 4.0], tm=1.6, dur=1.0, spin=400, scale=0.3, t0=1.6)],
         fx=[fx('crit', 'JJ', 1.6), fx('dust', 'JJ', 2.1), fx('crumbs', 'JJ', 2.15, tex='sand')])
steps(t, 0.8, gain=-8)
for k in (0.75, 1.05, 1.35):
    cue(t + k, 'random/pop', -12)
cue(t + 1.6, 'entity/player/attack/knockback1', -6)
cue(t + 2.1, 'damage/fallsmall', -4)
# (vanish-fix 27.11 put the «villager» back where he rolled the ball, between the lens and JJ's run: he covered JJ in the
# middle of his fall): he stays out of this lens
accept('vanish V2@13', 'житель, пустивший мяч, остаётся за этим объективом: на своём месте он закрывал бегущего JJ')
cue(t + 2.15, 'block/sand/sand12', 0)
accept('ground JJ@13', 'JJ спотыкается о мяч и падает лицом в песок')
accept('wall JJ@13', 'JJ падает в песок')

# 14. JJ, face down in the sand: ow... my nose
JJD = (TRIP[0] - 2.5, TRIP[1])
POS['JJ'] = JJD
t = beat({'JJ': A('JJ', 'lying_face_down', 'dizzy', yaw=90, act=shake(0.0, 2.6, 1.0))},
         wide('JJ', [JJD[0] - 4.5, 3.4, JJD[1] + 5.0], [JJD[0], 1.2, JJD[1]], 46),
         [('JJ', 'Ow... my nose... sand everywhere...', 0.3)], gaze=False, fx=[fx('dizzy', 'JJ', 0.3)])
accept('ground JJ@14', 'JJ лежит лицом в песке')

# 15. Mikey runs up and stops: JJ! are you okay?
POS['MIK'] = (JJD[0] - 1.6, JJD[1] - 0.4)
# (action-x #10: Mikey runs back and pulls JJ's head out of the sand like a carrot)
t = beat({'MIK': A('MIK', 'run_happy', 'worry', at=(JJD[0] - 6.0, JJD[1] - 2.0), look=JJD, props=[hold('spade_gold', scale=0.03, side='Left')],
                   # (the engine's rule bodies, the coordinator 27.11: «Майки стоит в спине JJ»: he stopped 1.6 off JJ, on his
                   # shoulders; at 3.2 still on the top of his head, which lies 2.75 off his place): he stops past JJ's head to pull it, falls back, and steps up to him again as JJ sits up
                   act=[{'t': 0.0, 'walk': [[JJD[0] - 4.0, JJD[1] - 0.4]], 'dur': 0.6, 'run': True}, {'t': 0.65, 'pose': 'pull_back', 'face': 'anger'},
                        {'t': 1.2, 'pose': 'fall_back', 'face': 'surprise', 'move': [-0.8, 0.0], 'dur': 0.3}, {'t': 1.6, 'pose': 'push_hands', 'face': 'joy', 'move': [1.8, 0.0], 'dur': 0.35}]),
          'JJ': A('JJ', 'lying_face_down', 'dizzy', yaw=90, act=[{'t': 1.2, 'pose': 'sit_dizzy', 'lift': 0.6, 'dur': 0.3}])},
         wide('MIK', [JJD[0] - 6.0, 4.0, JJD[1] + 7.0], [JJD[0] - 0.8, 1.6, JJD[1]], 48), [], gaze=False, dur=2.0,
         fx=[fx('poof', 'JJ', 1.2), fx('crumbs', 'JJ', 1.25, tex='sand'), fx('dust', 'JJ', 1.7)])
cue(t + 1.2, 'random/pop', -4)
cue(t + 1.7, 'step/cloth3', -8)
accept('slide MIK@15', 'Майки бежит назад к JJ')
accept('wall JJ@15', 'Майки выдёргивает JJ из песка')
accept('slide JJ@15', 'Майки выдёргивает JJ из песка')
accept('ground JJ@15', 'JJ сидит на песке')

# 16. JJ, sitting: go, Mikey, go! win it!
talk('JJ', 'Go, Mikey, go! Win it for us!', 'MIK', 'sit_relaxed', 'joy', alt='sit_ground', side=72,
     others={'MIK': A('MIK', 'stand_worried', 'worry', look='JJ', props=LEFT)})
c = S['shots'][-1]['cam']; c['look'][1] = 2.4; c['eye'][1] = 3.6
accept('ground JJ@16', 'JJ сидит на песке')

# 17. Mikey shakes his head and holds out his hand: you're my buddy
t = talk('MIK', "No way! You're my buddy! Up you get!", 'JJ', 'hold_out_r', 'joy', alt='stand_worried', side=-72,
         others={'JJ': A('JJ', 'sit_dizzy', 'love', look='MIK', act=[{'t': 1.6, 'pose': 'stand_smile', 'lift': 0.3}])},
         fx_=[fx('hearts', 'JJ', 1.6)])
# (the standard's hand: the right hand held out to JJ had the spade in it, its blade 75% over Mikey's face; he holds it
# in his left from the run back to JJ on)
S['shots'][-1]['actors']['MIK']['props'] = LEFT
accept('ground JJ@17', 'JJ сидит на песке, Майки помогает ему встать')
accept('wall JJ@17', 'JJ поднимается с песка, ноги на миг в песке')
accept('bodies JJ+MIK@17', 'Майки подаёт руку JJ, руки между телами закрыты телом (ложная, сверено кадрами координатором)')

# 18. the «villager» runs right past the two, laughing
POS['JJ'] = (JJD[0] + 0.5, JJD[1] + 1.5)
t = beat({'V1': A('V1', 'run_happy', 'laugh', at=(JJD[0] + 12, LANE['V1']), yaw=90,
                  act=[{'t': 0.0, 'walk': [[JJD[0] - 14, LANE['V1']]], 'dur': 2.0, 'run': True}]),
          'JJ': A('JJ', 'stand_worried', 'surprise', look=(JJD[0], LANE['V1'])),
          'MIK': A('MIK', 'stand_worried', 'surprise', look=(JJD[0], LANE['V1']), props=LEFT)},
         wide('V1', [JJD[0] - 2.0, 4.6, -31.0], [JJD[0], 2.6, -16.0], 54),
         [('V1', 'Sorry! Bye-bye, slowpokes!', 0.3)], gaze=False, dur=2.3, fx=[fx('dust', 'V1', 0.6)])
steps(t, 2.0, gain=-10)
cue(t + 0.3, 'mob/pillager/celebrate4', -12)

prefer(lambda e: e[2])                                   # at the tower: the lens on the sea side, the tower behind them

# 19. at the tower: the host and the sister wait; the «villager» slaps the tower's leg: I win!
POS.update(HOST=(-189.0, -8.0), SIS=(-191.5, -12.0), V1=TOWER)
t = beat({'V1': A('V1', 'run_happy', 'joy', at=(TOWER[0] + 14, TOWER[1]), look=(TOWER[0] - 3, TOWER[1] + 3),
                  act=[{'t': 0.0, 'walk': [list(TOWER)], 'dur': 1.2, 'run': True}, {'t': 1.25, 'pose': 'push_hands'},
                       {'t': 1.6, 'pose': 'fist_pump', 'lift': 0.4, 'dur': 0.3}, {'t': 2.0, 'pose': 'punch_r', 'face': 'laugh'}, {'t': 2.3, 'pose': 'jump_joy', 'lift': 0.5, 'dur': 0.4}]),
          'HOST': A('HOST', 'stand_smile', 'surprise', look='V1', props=MEGA),
          'SIS': A('SIS', 'stand_worried', 'surprise', look='V1')},
         wide('V1', [TOWER[0] + 6.0, 6.0, TOWER[1] - 14.0], [TOWER[0] + 1.0, 3.5, TOWER[1] + 1.0], 52),
         [], gaze=False, dur=2.9, fx=[fx('dust', 'V1', 0.4), fx('sparkles', 'V1', 1.7)])
cue(t + 1.6, 'mob/pillager/celebrate3', -10)
cue(t + 2.3, 'random/levelup', -16)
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
# (action-x #12: no words: they limp up, touch the tower together and slide down to sit)
t = beat({'JJ': A('JJ', 'hug_side_r', 'dizzy', at=(-172.0, -15.0), look='SIS', act=[{'t': 0.0, 'walk': [list(POS['JJ'])], 'dur': 1.6},
                                                                                     {'t': 1.65, 'pose': 'push_hands'}, {'t': 2.1, 'pose': 'sit_dizzy'}]),
          'MIK': A('MIK', 'hug_side_l', 'joy', at=(-169.5, -16.0), look='JJ', props=SPADE, act=[{'t': 0.0, 'walk': [list(POS['MIK'])], 'dur': 1.6},
                                                                                                 {'t': 1.7, 'pose': 'push_hands'}, {'t': 2.15, 'pose': 'sit_dizzy'}]),
          'SIS': A('SIS', 'stand_worried', 'worry', look='JJ')},
         wide('MIK', [-192.0, 5.0, -24.0], [-180.0, 2.8, -15.0], 48),
         [], gaze=False, dur=2.6)
cue(t + 1.65, 'step/wood2', -8)
cue(t + 2.1, 'damage/fallsmall', -12)
for w in ('JJ', 'MIK'):
    accept(f'ground {w}@22', 'JJ и Майки сползают сидеть у вышки')
# 22b. (action-x #13) the score board turns over to «1 : 1»
SB = (TOWER[0] + 6.0, TOWER[1] + 6.0)
t = ins({'HOST': A('HOST', 'stand_smile', 'joy', at=(SB[0] + 5.5, SB[1] + 1.0), look=SB, act=[{'t': 0.2, 'pose': 'reach_table'}, {'t': 0.6, 'pose': 'point_side_happy'}])},
        wide('HOST', [SB[0] + 9.5, 4.5, SB[1] - 6.0], [SB[0] + 3.0, 3.2, SB[1]], 46), [], gaze=False, dur=1.2,
        props=[prop('sign', [SB[0], 0, SB[1]], scale=0.45)], fx=[fx('sparkles', 'HOST', 0.4)])
cue(t + 0.35, 'note/pling', -4)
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
t = beat({'V1': A('V1', 'look_up', 'smug', look=(TOWER[0] + 2.0, TOWER[1] - 5.0), act=[{'t': 1.2, 'pose': 'arms_crossed_smug'}]),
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
import re as _re
for a in S['accept']:
    m = _re.match(r'^(.*)@(\d+)$', a['gap'])
    if m:
        a['gap'] = f"{m.group(1)}@{old(int(m.group(2)))}"
for g, why in NEWACC:
    accept(g, why)
finish()
