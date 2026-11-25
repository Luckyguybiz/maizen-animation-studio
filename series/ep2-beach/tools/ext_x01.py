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
POS.update(HOST=(SX, SZ), JJ=(SX - 3.4, 3.0), SIS=(SX + 0.6, 2.4), MIK=(SX + 3.8, 3.2),
           BOSS=(SX + 19.0, 14.0), P1=(SX + 22.5, 13.0))
CAKE_ON = [SX - 1.0, 3.1, CZ]
prefer(lambda e: e[2])                      # the lens stays on the sea side of the stand, out from under its awning

# 1. wide: the three come up the sand to the striped stand, Mikey running ahead holding his belly
t = beat({'JJ': A('JJ', 'stand_smile', 'joy', at=(SX - 6, -8), look='HOST', act=[{'t': 0.0, 'walk': [list(POS['JJ'])], 'dur': 2.4}]),
          'SIS': A('SIS', 'stand_smile', 'joy', at=(SX - 1, -9), look='HOST', act=[{'t': 0.15, 'walk': [list(POS['SIS'])], 'dur': 2.4}]),
          'MIK': A('MIK', 'run_happy', 'joy', at=(SX + 5, -10), look='HOST', act=[{'t': 0.0, 'walk': [list(POS['MIK'])], 'dur': 1.5, 'run': True}, {'t': 1.6, 'pose': 'hands_up_small'}]),
          'HOST': A('HOST', 'stand_smile', 'joy', look='JJ', act=busy('wave_hi', 'stand_smile', 0.3, 3.0, 0.7))},
         wide('MIK', [SX - 16, 9.0, SZ - 32], [SX, 3.0, SZ - 7], 50, move='push', amt=0.12),
         [('MIK', "I'm so hungry! Food, please!", 0.2), ('JJ', 'Slow down, Mikey!', 1.7)], gaze=False, establish=True)
steps(t + 0.1, 2.3)
accept('slide MIK@1', 'Майки бежит к ларьку по песку')

# 2. the host knows JJ
talk('HOST', 'Hey! I know you! You saved Mikey from the shark!', 'JJ', 'point_side_happy', 'surprise', alt='open_palms_explain',
     others={'SIS': ('stand_smile', 'calm'), 'MIK': ('stand_smile', 'joy')}, side=56, d=15.0, fov=24, h=6.2)
cue(S['T'] - 2.0, 'mob/villager/yes1', -10)

# 3. JJ, shy
talk('JJ', 'Heh... it was nothing, really.', 'HOST', 'shrug', 'joy', alt='stand_smile', fx_=[fx('sweat', 'JJ', 0.4)], side=-56)

# 4. Mikey acts it out
talk('MIK', 'He was SO brave! He jumped right in and saved me!', 'JJ', 'hands_up_small', 'joy', alt='point_side_happy', side=-56,
     fx_=[fx('sparkles', 'MIK', 0.6)])

# 5. a hero eats for free: a cake slides onto the counter
t = talk('HOST', 'A hero eats for free! One chocolate cake for the hero!', 'JJ', 'open_palms_explain', 'joy', alt='reach_table', side=56, d=15.0, fov=24, h=6.2,
         props=[prop('cake', [SX - 3.5, 3.1, CZ], to=CAKE_ON, tm=1.4, dur=0.5, scale=0.4, t0=1.2)])
cue(t + 1.3, 'random/pop', -6)
cue(t + 1.9, 'mob/villager/yes2', -10)
accept('wall HOST@5', 'ведущий ставит торт на прилавок')

# 6. JJ takes it: whoa, thanks! (the cake in his hand from here on)
t = talk('JJ', 'Whoa! A whole cake? Thanks!', 'HOST', 'hold_item_forward', 'joy', alt='stand_smile', side=-56,
         act=[{'t': 0.0, 'pose': 'reach_table'}, {'t': 0.5, 'pose': 'hold_item_forward'}, {'t': 1.4, 'pose': 'stand_smile'}],
         props=[prop('cake', CAKE_ON, t1=0.5, scale=0.4)])
S['shots'][-1]['actors']['JJ']['props'] = [hold('cake', scale=0.4, t0=0.5)]

# 7. the sister, arms crossed: hero? I threw the ring!
talk('SIS', 'Hero? Excuse me? I threw the ring!', 'JJ', 'arms_crossed_annoyed', 'anger', alt='angry_fists',
     others={'JJ': A('JJ', 'hold_item_forward', 'surprise', look='SIS', props=[hold('cake', scale=0.4)])},
     fx_=[fx('angry', 'SIS', 0.3)], side=56)

# 8. JJ: and hit me in the head with it
talk('JJ', 'And you hit me in the head with it, sis.', 'SIS', 'hold_item_forward', 'laugh', alt='stand_smile', side=-56,
     others={'SIS': ('arms_crossed_annoyed', 'anger')})
S['shots'][-1]['actors']['JJ']['props'] = [hold('cake', scale=0.4)]

# 9. the host: and for the young lady... a slice of melon
t = talk('HOST', 'And for the young lady... a slice of melon!', 'JJ', 'hold_out_r', 'joy', alt='open_palms_explain', side=56, d=15.0, fov=24, h=6.2,
         props=[prop('slice', [SX + 1.6, 2.6, CZ], scale=0.25, t0=0.8)])
S['shots'][-1]['actors']['HOST']['place'][2] = yaw_to('HOST', 'SIS')   # he turns to her; the lens stays where the counter does not hide him
cue(t + 0.8, 'random/pop', -8)
accept('wall HOST@9', 'ведущий кладёт дольку на прилавок')

# 10. the sister: a slice?! he gets a whole cake!
talk('SIS', 'A slice?! He gets a whole cake!', 'HOST', 'angry_fists', 'shout', alt='angry_shout_point', side=-56,
     fx_=[fx('angry', 'SIS', 0.2), fx('angry', 'SIS', 1.2)])
cue(S['T'] - 1.6, 'mob/villager/no1', -10)

# 11. JJ offers to share; she turns her nose up and away (her back to him on purpose: she sulks)
t = beat({'JJ': A('JJ', 'hold_item_forward', 'joy', look='SIS', props=[hold('cake', scale=0.4)], act=busy('hold_item_forward', 'stand_smile', 0.0, 2.6, 0.8)),
          'SIS': A('SIS', 'arms_crossed_annoyed', 'anger', yaw=yaw_to('SIS', 'JJ') + 150, act=[{'t': 0.0, 'turn': yaw_to('SIS', 'JJ') + 150, 'dur': 0.4}] + shake(0.5, 2.0, 1.2))},
         two('JJ', 'SIS', lean=0.15, flip=True), [('JJ', 'Want to share, sis?'), ('SIS', 'No, thank you. Keep your cake.')], gaze=False)
cue(t + 1.4, 'step/cloth1', -8)

# 12. Mikey, eyes on the cake: hearts
talk('MIK', 'Can I have a tiny piece? A tiny, tiny one?', 'JJ', 'hands_up_small', 'love', alt='hold_out_r', side=56,
     others={'JJ': A('JJ', 'hold_item_forward', 'joy', look='MIK', props=[hold('cake', scale=0.4)])}, fx_=[fx('hearts', 'MIK', 0.3)])

# 13. JJ holds the cake out to him
talk('JJ', 'Sure, buddy! Here you go.', 'MIK', 'hold_item_forward', 'joy', alt='hold_out_r', side=-56)
S['shots'][-1]['actors']['JJ']['props'] = [hold('cake', scale=0.4)]

# 14. Mikey leans in... ah... ACHOO! the cake flies out of JJ's hands and into the sand
J, M = POS['JJ'], POS['MIK']
LAND = [M[0] - 1.2, 0.35, M[1] - 3.2]
t = beat({'JJ': A('JJ', 'hold_item_forward', 'joy', look='MIK', props=[hold('cake', scale=0.4, t1=1.55)],
                  act=[{'t': 1.55, 'pose': 'flinch', 'face': 'surprise'}, {'t': 2.1, 'pose': 'shocked_freeze'}]),
          'MIK': A('MIK', 'hold_out_r', 'joy', look='JJ', act=[{'t': 0.3, 'pose': 'look_up', 'face': 'closed'}, {'t': 1.5, 'pose': 'jolt_startle', 'face': 'shout', 'lift': 0.3}, {'t': 2.1, 'pose': 'shocked_freeze', 'face': 'surprise'}])},
         two('MIK', 'JJ', lean=0.25), [('MIK', "Oh no... I'm gonna sneeze!", 0.2)], dur=2.8,
         props=[prop('cake', [J[0] + 1.6, 3.3, J[1] + 0.6], to=LAND, tm=1.55, dur=0.55, arc=1.8, spin=220, scale=0.4, t0=1.55)],
         fx=[fx('poof', 'MIK', 1.5), fx('crumbs', 'MIK', 2.1, tex='sand')])
cue(t + 1.5, 'entity/player/attack/sweep2', -6)
cue(t + 2.1, 'block/sand/sand6', 0)

# 15. from above: the cake upside down in the sand, the two look down at it
t = beat({'JJ': A('JJ', 'look_down', 'sad', look=(LAND[0], LAND[2])), 'MIK': A('MIK', 'look_down', 'worry', look=(LAND[0], LAND[2]))},
         wide('JJ', [LAND[0] + 2.0, 7.5, LAND[2] - 6.5], [LAND[0], 1.0, LAND[2] + 1.0], 46),
         [('JJ', 'Oh no... my cake!')], gaze=False, props=[prop('cake', LAND, scale=0.4)], dur=1.8)
accept('ground cake@15', 'торт упал и лежит в песке')

# 16. Mikey: five-second rule! he snatches it up
t = talk('MIK', 'Five-second rule!', 'JJ', 'dig', 'joy', side=56,
         act=[{'t': 0.0, 'pose': 'dig'}, {'t': 0.45, 'pose': 'hold_item_forward', 'lift': 0.2}],
         props=[prop('cake', LAND, t1=0.45, scale=0.4)])
S['shots'][-1]['actors']['MIK']['props'] = [hold('cake', scale=0.4, t0=0.45)]
cue(t + 0.4, 'block/sand/sand9', -6)

# 17. he bites: crunch, sand flies
t = talk('MIK', 'Yum... a little crunchy!', 'JJ', 'eat_bite', 'joy', alt='hold_item_forward', side=-75,
         act=[{'t': 0.0, 'pose': 'hold_item_forward'}, {'t': 0.5, 'pose': 'eat_bite'}, {'t': 0.62, 'pose': 'hold_item_forward'}, {'t': 1.2, 'pose': 'eat_bite'}, {'t': 1.32, 'pose': 'hold_item_forward'}], fx_=[fx('eat', 'MIK', 0.1), fx('crumbs', 'MIK', 0.5, tex='sand'), fx('eat', 'MIK', 0.9)],
         dur=2.0)
S['shots'][-1]['actors']['MIK']['props'] = [hold('cake', scale=0.4)]
for k in (0.1, 0.5, 0.9):
    cue(t + k, f'random/eat{1 + int(k * 3) % 3}', -6)
cue(t + 0.6, 'block/sand/sand13', -8)

# 18. the sister laughs at last
talk('SIS', "A hero cake with extra sand! That's so funny!", 'MIK', 'laugh_bend', 'laugh', alt='point_laugh', side=56,
     others={'JJ': ('laugh_bend', 'laugh')})

# 19. JJ laughs too
talk('JJ', 'Enjoy your sandy cake, Mikey!', 'SIS', 'laugh_bend', 'laugh', alt='point_laugh', side=-56,
     others={'SIS': ('laugh_bend', 'laugh')})

# 20. the host, arms crossed: that was the last free cake
talk('HOST', 'Hero or not... that was the LAST free cake!', 'JJ', 'arms_crossed_smug', 'smug', alt='hands_on_hips', side=56, d=15.0, fov=24, h=6.2)
cue(S['T'] - 1.5, 'mob/villager/haggle1', -10)

# 21. round the corner of the stand: the bandits watch
BO, PO = POS['BOSS'], POS['P1']
t = beat({'BOSS': A('BOSS', 'arms_crossed_smug', 'smug', look='JJ', act=busy('arms_crossed_smug', 'evil_rub_hands', 0.0, 7.0, 0.6)),
          'P1': A('P1', 'evil_rub_hands', 'smug', look='BOSS', act=busy('evil_rub_hands', 'arms_crossed_smug', 0.1, 7.0, 0.55))},
         wide('BOSS', [BO[0] - 1.0, 4.9, BO[1] - 9.5], [BO[0] + 1.0, 3.8, BO[1] + 1.2], 42),
         [('BOSS', 'Enjoy your cake, little hero. Enjoy it while you can.')], gaze={'on': 'BOSS', 'who': ['P1']})
cue(t + 0.3, 'mob/pillager/idle1', -12)
S['shots'][-1]['actors']['JJ'] = A('JJ', 'laugh_bend', 'laugh', look='MIK')
finish()
