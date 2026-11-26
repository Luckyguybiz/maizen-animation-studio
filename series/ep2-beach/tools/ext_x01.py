"""x01 «Герой пляжа» (after part2v, before part3): Mikey is hungry, the three come to the snack stand. The host behind
the counter knows JJ: the boy who saved Mikey from the shark this morning; a hero eats for free, JJ gets a whole cake.
The sister is jealous: she threw the ring! She gets a slice of melon. JJ offers Mikey a piece, Mikey sneezes, the cake
lands in the sand; «five-second rule», Mikey eats it crunching sand; the sister laughs at last. Round the corner of the
stand the bandits watch: «enjoy your cake, little hero».
"""
from ext_lib import *

part('x01')
SX, SZ = -165.0, 14.0                       # the seller behind the counter (the stand: blocks x -70..-62, z 4..9)
CZ = SZ - 3.6                               # the counter's top, where things are put down (part8s)
POS.update(HOST=(SX + 7.5, 0.5), JJ=(SX - 3.4, 3.0), SIS=(SX + 0.6, 2.4), MIK=(SX + 3.8, 3.2),
           BOSS=(SX + 19.0, 14.0), P1=(SX + 22.5, 13.0))
CAKE_ON = [SX - 1.0, 3.1, CZ]
prefer(lambda e: e[2])                      # the lens stays on the sea side of the stand, out from under its awning

# 1. wide: the three come up the sand to the striped stand, Mikey running ahead holding his belly
t = beat({'JJ': A('JJ', 'stand_smile', 'joy', at=(SX - 6, -8), look='HOST', act=[{'t': 0.0, 'walk': [list(POS['JJ'])], 'dur': 2.4}]),
          'SIS': A('SIS', 'stand_smile', 'joy', at=(SX - 1, -9), look='HOST', act=[{'t': 0.15, 'walk': [list(POS['SIS'])], 'dur': 2.4}]),
          'MIK': A('MIK', 'run_happy', 'joy', at=(SX + 5, -10), look='HOST', act=[{'t': 0.0, 'walk': [list(POS['MIK'])], 'dur': 1.5, 'run': True}, {'t': 1.6, 'pose': 'hands_up_small'}]),
          'HOST': A('HOST', 'wave_hi', 'joy', at=(SX + 15.0, 7.0), look='JJ', act=[{'t': 0.3, 'walk': [list(POS['HOST'])], 'dur': 2.0}])},
         wide('MIK', [SX - 16, 9.0, SZ - 32], [SX, 3.0, SZ - 7], 50, move='push', amt=0.12),
         [('MIK', "I'm so hungry! Food, please!", 0.2), ('JJ', 'Slow down, Mikey!', 1.7)], gaze=False, establish=True)
steps(t + 0.1, 2.3)
accept('slide MIK@1', 'Майки бежит к ларьку по песку')

# 2. the host knows JJ
talk('HOST', 'Hey! I know you! You saved Mikey from the shark!', 'JJ', 'point_side_happy', 'surprise', alt='open_palms_explain',
     others={'SIS': ('stand_smile', 'calm'), 'MIK': ('stand_smile', 'joy')}, side=56)
cue(S['T'] - 2.0, 'mob/villager/yes1', -10)

# 3-4. (the cut map: the two lines go; the scriptwriter's action-x.md 2) Mikey tells the morning without words: he paddles,
# grabs his throat, points at JJ, flexes a «muscle»; JJ scratches the back of his head, shy
t = beat({'MIK': A('MIK', 'push_hands', 'joy', look='JJ', act=[{'t': 0.0, 'pose': 'push_hands'}, {'t': 0.6, 'pose': 'scared_hands_up', 'face': 'fear'},
                                                               {'t': 1.2, 'pose': 'point_side_happy', 'face': 'joy'}, {'t': 1.8, 'pose': 'proud_chest_out', 'face': 'laugh', 'lift': 0.25, 'dur': 0.4}]),
          'JJ': A('JJ', 'stand_smile', 'joy', look='MIK', act=[{'t': 1.3, 'pose': 'shrug', 'face': 'love'}, {'t': 2.0, 'pose': 'hand_on_chest'}])},
         two('MIK', 'JJ', lean=0.2), [], gaze=False, dur=2.5, fx=[fx('splash', 'MIK', 0.1), fx('sweat', 'JJ', 1.4), fx('sparkles', 'MIK', 1.9)])
cue(t + 0.1, 'liquid/swim1', -12)
cue(t + 0.6, 'note/bass', -10)
cue(t + 1.8, 'note/pling', -8)

# 5. a hero eats for free: a cake slides onto the counter
t = talk('HOST', 'A hero eats for free! One chocolate cake for the hero!', 'JJ', 'open_palms_explain', 'joy', alt='hold_item_forward', side=56)
S['shots'][-1]['actors']['HOST']['props'] = [hold('cake_item', scale=0.4, t0=1.2)]   # he has brought a cake out from the stand
cue(t + 1.3, 'random/pop', -6)
cue(t + 1.9, 'mob/villager/yes2', -10)

# 6. (the cut map: «Whoa! A whole cake? Thanks!» goes) the host hands JJ the big cake, sparks on it; JJ's knees give
t = beat({'JJ': A('JJ', 'reach_table', 'surprise', look='HOST', props=[hold('cake_item', scale=0.4, t0=0.6)],
                  act=[{'t': 0.6, 'pose': 'hold_item_forward', 'face': 'surprise'}, {'t': 0.7, 'pose': 'sad_slump', 'face': 'surprise'}, {'t': 1.3, 'pose': 'hold_item_forward', 'face': 'joy', 'lift': 0.2, 'dur': 0.3}]),
          'HOST': A('HOST', 'hold_out_r', 'joy', look='JJ', props=[hold('cake_item', scale=0.4, t1=0.6)], act=[{'t': 0.7, 'pose': 'stand_smile'}])},
         lens('JJ', 'HOST', d=7.6, side=75, h=3.8, lh=3.8), [], gaze=False, dur=2.0, fx=[fx('sparkles', 'JJ', 0.3), fx('sparkles', 'JJ', 1.1)])
cue(t + 0.3, 'random/orb', -6)
cue(t + 0.55, 'damage/fallsmall', -12)

# 7. the sister, arms crossed: hero? I threw the ring!
talk('SIS', 'Hero? Excuse me? I threw the ring!', 'JJ', 'arms_crossed_annoyed', 'anger', alt='angry_fists',
     others={'JJ': A('JJ', 'hold_item_forward', 'surprise', look='SIS', props=[hold('cake_item', scale=0.4)])},
     fx_=[fx('angry', 'SIS', 0.3)], side=56)

# 8. JJ: and hit me in the head with it
talk('JJ', 'And you hit me in the head with it, sis.', 'SIS', 'hold_item_forward', 'laugh', alt='stand_smile', side=-56,
     others={'SIS': ('arms_crossed_annoyed', 'anger')})
S['shots'][-1]['actors']['JJ']['props'] = [hold('cake_item', scale=0.4)]

# 9. the host: and for the young lady... a slice of melon
# (#249, the owner: «предмет в руке, а не в кисти»: shown with open palms the slice sat on his forearm; he talks with
# open palms, then holds it out in his fist to her)
t = talk('HOST', 'And for the young lady... a slice of melon!', 'SIS', 'open_palms_explain', 'joy', side=56)
S['shots'][-1]['actors']['HOST']['act'] = [{'t': 0.0, 'pose': 'open_palms_explain'}, {'t': 0.8, 'pose': 'hold_out_r'}]
S['shots'][-1]['actors']['HOST']['props'] = [hold('slice', t0=0.8)]
cue(t + 0.8, 'random/pop', -8)

# 10. the sister: a slice?! he gets a whole cake!
talk('SIS', 'A slice?! He gets a whole cake!', 'HOST', 'angry_fists', 'shout', alt='angry_shout_point', side=-56,
     fx_=[fx('angry', 'SIS', 0.2), fx('angry', 'SIS', 1.2)])
cue(S['T'] - 1.6, 'mob/villager/no1', -10)

# 11. JJ offers to share; she turns her nose up and away (her back to him on purpose: she sulks)
t = beat({'JJ': A('JJ', 'hold_item_forward', 'joy', look='SIS', props=[hold('cake_item', scale=0.4)], act=[{'t': 0.0, 'pose': 'hold_item_forward'}, {'t': 1.50, 'pose': 'stand_smile'}]),
          'SIS': A('SIS', 'arms_crossed_annoyed', 'anger', yaw=yaw_to('SIS', 'JJ') + 150, act=[{'t': 0.0, 'turn': yaw_to('SIS', 'JJ') + 150, 'dur': 0.4}] + shake(0.5, 2.0, 1.2))},
         two('JJ', 'SIS', lean=0.15, flip=True), [('JJ', 'Want to share, sis?'), ('SIS', 'No, thank you. Keep your cake.')], gaze=False)
cue(t + 1.4, 'step/cloth1', -8)

# 12. Mikey, eyes on the cake: hearts
talk('MIK', 'Can I have a tiny piece? A tiny, tiny one?', 'JJ', 'hands_up_small', 'love', alt='hold_out_r', side=56,
     others={'JJ': A('JJ', 'hold_item_forward', 'joy', look='MIK', props=[hold('cake_item', scale=0.4)])}, fx_=[fx('hearts', 'MIK', 0.3)])

# 13. (the cut map: «Sure, buddy! Here you go.» goes) JJ holds the cake out; Mikey's nose twitches: three short sniffs
t = beat({'JJ': A('JJ', 'hold_out_r', 'joy', look='MIK', props=[hold('cake_item', scale=0.4)]),
          'MIK': A('MIK', 'hold_out_r', 'love', look='JJ', act=[{'t': 0.2, 'face': 'closed', 'lift': 0.08, 'dur': 0.2}, {'t': 0.55, 'face': 'surprise', 'lift': 0.1, 'dur': 0.2},
                                                                {'t': 0.9, 'face': 'closed', 'pose': 'look_up', 'lift': 0.12, 'dur': 0.2}])},
         lens('MIK', 'JJ', d=7.0, side=50), [], gaze=False, dur=1.5)
for k in (0.2, 0.55, 0.9):
    cue(t + k, 'note/hat', -6)

# 14. Mikey leans in... ah... ACHOO! the cake flies out of JJ's hands and into the sand
J, M = POS['JJ'], POS['MIK']
LAND = [M[0] - 1.2, 0.35, M[1] - 3.2]
# (#253, the owner: «он не передал и даже не пытался поймать торт»: the hand-off and the catch are actions: JJ holds
# the cake out, Mikey's hand goes to it; the sneeze knocks it out of JJ's hand; both lunge for it in the air and miss)
CAKE0 = [J[0] + 1.6, 3.3, J[1] + 0.6]
MIDC = [round((CAKE0[0] + LAND[0]) / 2, 2), 3.4, round((CAKE0[2] + LAND[2]) / 2, 2)]
# (the coordinator, 26.11, on the engine's throw and catch, ADR 0018): the cake really goes from JJ's hand into Mikey's;
# then the sneeze throws it out of Mikey's own hand onto the sand; both lunge for it and miss
HAND = {'kind': 'cake_item', 'at': CAKE0, 'from': 'JJ', 'into': 'MIK', 'tm': 0.45, 'dur': 0.3, 'arc': 0.4, 't1': 1.55, 'scale': 0.36}
FALL = {'kind': 'cake_item', 'at': CAKE0, 'from': 'MIK', 'to': LAND, 'tm': 1.55, 'dur': 0.9, 'arc': 2.6, 'spin': 180, 't0': 1.55, 'scale': 0.36}
t = beat({'JJ': A('JJ', 'hold_out_r', 'joy', look='MIK',
                  act=[{'t': 0.75, 'pose': 'stand_smile'}, {'t': 1.55, 'pose': 'flinch', 'face': 'surprise'}, {'t': 1.75, 'reach': MIDC, 'dur': 0.4},
                       {'t': 2.2, 'reach': [LAND[0], 1.2, LAND[2]], 'dur': 0.35}, {'t': 2.6, 'pose': 'shocked_freeze'}]),
          'MIK': A('MIK', 'hold_out_r', 'joy', look='JJ', act=[{'t': 0.1, 'reach': CAKE0, 'dur': 0.4}, {'t': 0.7, 'pose': 'hold_item_forward', 'face': 'love'},
                                                              {'t': 1.0, 'pose': 'look_up', 'face': 'closed'},
                                                              {'t': 1.5, 'pose': 'jolt_startle', 'face': 'shout', 'lift': 0.3},
                                                              {'t': 1.85, 'reach': MIDC, 'dur': 0.35, 'face': 'surprise'}, {'t': 2.35, 'pose': 'shocked_freeze', 'face': 'surprise'}])},
         two('MIK', 'JJ', lean=0.25), [('MIK', "Oh no... I'm gonna sneeze!", 0.2)], dur=2.8,
         props=[HAND, FALL],
         fx=[fx('poof', 'MIK', 1.5), fx('crumbs', 'MIK', 2.1, tex='sand')])
accept(f'wall cake_item@{len(S["shots"])}', 'торт падает в песок')
for w_ in ('JJ', 'MIK'):
    accept(f'wall {w_}@{len(S["shots"])}', 'торт в руке (бросок движка: рука держит его у себя)')
cue(t + 1.5, 'entity/player/attack/sweep2', -6)
cue(t + 2.1, 'block/sand/sand6', 0)

# 15. from above: the cake upside down in the sand, the two look down at it
t = beat({'JJ': A('JJ', 'look_down', 'sad', look=(LAND[0], LAND[2])), 'MIK': A('MIK', 'look_down', 'worry', look=(LAND[0], LAND[2]))},
         wide('JJ', [LAND[0] + 3.0, 6.2, LAND[2] - 9.5], [LAND[0], 2.0, LAND[2] + 1.0], 50),   # (the sheet: from right above their heads were cut off)
         [('JJ', 'Oh no... my cake!')], gaze=False, props=[prop('cake_item', LAND, scale=0.04)], dur=1.8)
accept('ground cake_item@15', 'торт упал и лежит в песке')

# 16. Mikey: five-second rule! he snatches it up
t = talk('MIK', 'Five-second rule!', 'JJ', 'dig', 'joy', side=56,
         act=[{'t': 0.0, 'pose': 'dig'}, {'t': 0.45, 'pose': 'hold_item_forward', 'lift': 0.2}],
         props=[{'kind': 'cake_item', 'at': LAND, 'into': 'MIK', 'tm': 0.3, 'dur': 0.25, 'arc': 0.3, 'scale': 0.36}])   # (ADR 0018: from the sand into his hand)
accept(f'wall MIK@{len(S["shots"])}', 'торт в руке (бросок движка: рука держит его у себя)')
# (the sheet: bent down to the cake, his head went out of the bottom of the lens): the lens further back, looking lower
_c = S['shots'][-1]['cam']
_m = POS['MIK']
_c['eye'] = [round(_m[0] + (_c['eye'][0] - _m[0]) * 1.35, 3), 4.0, round(_m[1] + (_c['eye'][2] - _m[1]) * 1.35, 3)]
_c['look'] = [_m[0], 2.4, _m[1]]
_c['fov'] = 46
cue(t + 0.4, 'block/sand/sand9', -6)

# 17. he bites: crunch, sand flies
t = talk('MIK', 'Yum... a little crunchy!', 'JJ', 'eat_bite', 'joy', alt='hold_item_forward', side=-95,
         act=[{'t': 0.0, 'pose': 'hold_item_forward'}, {'t': 0.5, 'pose': 'eat_bite'}, {'t': 0.62, 'pose': 'hold_item_forward'}, {'t': 1.2, 'pose': 'eat_bite'}, {'t': 1.32, 'pose': 'hold_item_forward'}], fx_=[fx('eat', 'MIK', 0.1), fx('crumbs', 'MIK', 0.5, tex='sand'), fx('eat', 'MIK', 0.9)],
         dur=2.0)
S['shots'][-1]['actors']['MIK']['props'] = [hold('cake_item', scale=0.4)]
for k in (0.1, 0.5, 0.9):
    cue(t + k, f'random/eat{1 + int(k * 3) % 3}', -6)
cue(t + 0.6, 'block/sand/sand13', -8)

# 18-19. (the cut map: both lines go) the loud crunch: the sister and JJ wince together, then laugh without a sound
t = beat({'MIK': A('MIK', 'hold_item_forward', 'joy', look='JJ', props=[hold('cake_item', scale=0.4)], act=[{'t': 0.3, 'pose': 'eat_bite'}, {'t': 0.45, 'pose': 'hold_item_forward', 'face': 'laugh'}]),
          'SIS': A('SIS', 'stand_smile', 'calm', look='MIK', act=[{'t': 0.4, 'pose': 'flinch', 'face': 'worry'}, {'t': 1.2, 'pose': 'laugh_bend', 'face': 'laugh'}]),
          'JJ': A('JJ', 'stand_smile', 'calm', look='MIK', act=[{'t': 0.45, 'pose': 'flinch', 'face': 'worry'}, {'t': 1.25, 'pose': 'laugh_bend', 'face': 'laugh'}])},
         wide('MIK', [POS['MIK'][0] - 3.0, 5.5, POS['MIK'][1] - 11.0], [POS['MIK'][0] - 3.0, 3.6, POS['MIK'][1]], 46), [], gaze=False, dur=2.5,
         fx=[fx('eat', 'MIK', 0.3), fx('crumbs', 'MIK', 0.35, tex='sand'), fx('sweat', 'SIS', 0.5), fx('sweat', 'JJ', 0.5)])
cue(t + 0.3, 'random/eat2', -2)
cue(t + 0.35, 'block/sand/sand13', -4)
cue(t + 1.2, 'note/pling', -10)

# 20. (the cut map: «...that was the LAST free cake!» goes) the host shakes his head, wags a finger and sets a sign on the counter
t = beat({'HOST': A('HOST', 'arms_crossed_smug', 'smug', look='JJ', act=[{'t': 0.2, 'pose': 'head_tilt_curious'}, {'t': 0.8, 'pose': 'point_side_happy', 'face': 'anger'}, {'t': 1.5, 'pose': 'reach_table', 'face': 'smug'}, {'t': 2.0, 'pose': 'arms_crossed_smug'}])},
         lens('HOST', 'JJ', d=7.6, side=56), [], gaze=False, dur=2.5, props=[prop('sign', [SX + 4.0, 0, SZ - 5.5], scale=0.3, t0=1.6)])
cue(t + 1.6, 'random/click', -6)
cue(t + 0.9, 'mob/villager/no1', -12)

# 21. round the corner of the stand: the bandits watch
BO, PO = POS['BOSS'], POS['P1']
t = beat({'BOSS': A('BOSS', 'arms_crossed_smug', 'smug', look='JJ', act=[{'t': 0.0, 'pose': 'arms_crossed_smug'}, {'t': 1.50, 'pose': 'evil_rub_hands'}]),
          'P1': A('P1', 'evil_rub_hands', 'smug', look='BOSS', act=[{'t': 0.1, 'pose': 'evil_rub_hands'}, {'t': 1.60, 'pose': 'arms_crossed_smug'}])},
         wide('BOSS', [BO[0] - 1.0, 4.9, BO[1] - 9.5], [BO[0] + 1.0, 3.8, BO[1] + 1.2], 42),
         [('BOSS', 'Enjoy your cake, little hero. Enjoy it while you can.')], gaze={'on': 'BOSS', 'who': ['P1']})
cue(t + 0.3, 'mob/pillager/idle1', -12)
S['shots'][-1]['actors']['JJ'] = A('JJ', 'laugh_bend', 'laugh', look='MIK')
accept('slide JJ@5', 'у JJ подгибаются колени под тяжёлым тортом')
finish()
