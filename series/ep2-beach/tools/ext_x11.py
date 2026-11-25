"""x11 «Записываемся на конкурс» (after part3, before part4): at the sign-up board by the stage the host asks for team
names. JJ: «Team JJ!», the sister: «Team SISTER!»; they argue nose to nose until the host writes «Team JJ and Sister».
Mikey: «Team Mikey! Party of one!». The bandits sign up as «Team Totally Not Bandits»; the host: «lovely name!»; the
sister watches them go: «totally not bandits... hmm».
"""
from ext_lib import *

part('x11')
H = (60.0, 46.5)                             # the host at the sign-up board, in front of the stage (blocks z 20..26), facing the field
POS.update(HOST=H, JJ=(H[0] - 2.0, H[1] - 6.0), SIS=(H[0] + 2.0, H[1] - 6.2), MIK=(H[0] + 5.5, H[1] - 7.5),
           BOSS=(H[0] + 0.5, H[1] - 6.0), P1=(H[0] + 3.4, H[1] - 7.6), P2=(H[0] - 2.6, H[1] - 7.8))
SIGN = prop('sign', [H[0] + 5.0, 0, H[1] + 1.0], scale=0.4)
prefer(lambda e: e[2])                       # the lens on the field's side
MEGA = [hold('megaphone', scale=0.3)]

# 1. wide: the board by the stage, the host with a megaphone; the three run up
t = beat({'HOST': A('HOST', 'open_palms_explain', 'joy', look=(H[0], H[1] - 10), props=MEGA, act=busy('open_palms_explain', 'point_up', 0.0, 4.0, 0.7)),
          'JJ': A('JJ', 'run_happy', 'joy', at=(H[0] - 6, H[1] - 20), look='HOST', act=[{'t': 0.3, 'walk': [list(POS['JJ'])], 'dur': 2.0, 'run': True}]),
          'SIS': A('SIS', 'run_happy', 'joy', at=(H[0] + 4, H[1] - 21), look='HOST', act=[{'t': 0.4, 'walk': [list(POS['SIS'])], 'dur': 2.0, 'run': True}])},
         wide('HOST', [H[0] - 10, 8.0, H[1] - 30], [H[0], 3.5, H[1] - 4], 50, move='push', amt=0.12),
         [('HOST', 'Sign up for the sandcastle contest! Team names, please!', 0.3)], gaze=False, establish=True, props=[SIGN])
steps(t + 0.3, 2.0, gain=-12)
for w in ('JJ', 'SIS'):
    accept(f'slide {w}@1', 'бегут по песку к доске записи')
accept('wall SIS@1', 'сестра пробегает вплотную к столбику верёвки поля, рукой задевает его')

# 2. JJ first: team JJ!
talk('JJ', 'Team JJ! Write it down!', 'HOST', 'proud_hands_hips', 'joy', alt='point_side_happy', props=[SIGN],
     others={'SIS': A('SIS', 'stand_smile', 'calm', at=(H[0] + 4.0, H[1] - 6.6), look='JJ')})
# 3. the sister pushes in: excuse me? team SISTER!
talk('SIS', 'Excuse me? Team SISTER!', 'JJ', 'hands_on_hips', 'anger', alt='angry_shout_point', props=[SIGN],
     fx_=[fx('angry', 'SIS', 0.4)])
# 4. JJ: team JJ sounds cooler
talk('JJ', 'Team JJ sounds way cooler!', 'SIS', 'arms_crossed_smug', 'smug', alt='point_side_happy', props=[SIGN])
# 5. the sister: team sister builds better
talk('SIS', 'Team Sister builds better castles!', 'JJ', 'angry_fists', 'anger', alt='hands_on_hips', props=[SIGN],
     fx_=[fx('angry', 'SIS', 0.3)])

# 6. nose to nose: JJ! sister! JJ! SISTER!
POS.update(JJ=(H[0] - 1.1, H[1] - 6.0), SIS=(H[0] + 1.1, H[1] - 6.0))
t = beat({'JJ': A('JJ', 'angry_shout_point', 'shout', look='SIS', act=busy('angry_shout_point', 'angry_fists', 0.0, 4.0, 0.45)),
          'SIS': A('SIS', 'angry_fists', 'shout', look='JJ', act=busy('angry_fists', 'angry_shout_point', 0.2, 4.0, 0.45))},
         two('JJ', 'SIS', d=7.0, lean=0.0), [('JJ', 'JJ!', 0.1), ('SIS', 'Sister!', 0.8), ('JJ', 'JJ!!', 1.5), ('SIS', 'SISTER!!', 2.2)],
         gaze=False, props=[SIGN], fx=[fx('angry', 'JJ', 0.2), fx('angry', 'SIS', 0.9), fx('spark', 'JJ', 1.6)])
for k in (0.1, 0.8, 1.5, 2.2):
    cue(t + k, 'note/bass', -10)

# 7. the host, tired: how about... team JJ and Sister?
t = talk('HOST', 'How about... Team JJ and Sister?', 'JJ', 'shrug', 'calm', alt='open_palms_explain', props=[SIGN], d=9.0,
         fx_=[fx('sweat', 'HOST', 0.2)])
S['shots'][-1]['actors']['HOST']['props'] = MEGA

# 8. the two, arms crossed: fine. — fine. but sister first.
t = beat({'JJ': A('JJ', 'arms_crossed_annoyed', 'anger', look='SIS', act=busy('arms_crossed_annoyed', 'shrug', 0.0, 4.0, 0.8)),
          'SIS': A('SIS', 'arms_crossed_smug', 'smug', look='JJ', act=busy('arms_crossed_smug', 'hands_on_hips', 0.1, 4.0, 0.8))},
         two('SIS', 'JJ', d=8.0, lean=0.1), [('JJ', '...Fine.', 0.2), ('SIS', 'Fine. But Sister goes first.', 1.0)], gaze=False, props=[SIGN])

# 9. Mikey hops in: team Mikey! party of one!
MW = POS['MIK']
POS['MIK'] = (H[0] + 3.5, H[1] - 6.5)
t = beat({'MIK': A('MIK', 'run_happy', 'joy', at=MW, look='HOST', act=[{'t': 0.0, 'walk': [list(POS['MIK'])], 'dur': 0.6}, {'t': 0.7, 'pose': 'proud_chest_out', 'lift': 0.3}]),
          'HOST': A('HOST', 'stand_smile', 'calm', look='MIK', props=MEGA)},
         lens('MIK', 'HOST', d=7.6, side=50), [('MIK', 'Team Mikey! Just me! Party of one!', 0.7)], gaze=False, props=[SIGN],
         fx=[fx('sparkles', 'MIK', 0.8)])
accept('slide MIK@9', 'Майки вприпрыжку подскакивает к доске')
accept('ground MIK@9', 'Майки подпрыгивает')

# 10. the host writes: party of one. got it.
talk('HOST', 'Party of one. Got it.', 'MIK', 'reach_table', 'joy', alt='stand_smile', props=[SIGN], d=9.0)
S['shots'][-1]['actors']['HOST']['props'] = MEGA
cue(S['T'] - 1.2, 'random/click', -8)

# 11. the bandits step up, all smiles: team totally not bandits
POS.update(BOSS=(H[0] + 0.5, H[1] - 6.0), P1=(H[0] + 3.4, H[1] - 7.6), P2=(H[0] - 2.6, H[1] - 7.8))
t = talk('BOSS', 'Write us down as... Team Totally Not Bandits.', 'HOST', 'evil_rub_hands', 'smug', alt='stand_smile', props=[SIGN],
         others={'P1': ('stand_smile', 'smug'), 'P2': ('stand_smile', 'smug')})
cue(t + 0.3, 'mob/pillager/idle3', -12)

# 12. the host, beaming: lovely name! welcome!
talk('HOST', 'What a lovely name! Welcome, boys!', 'BOSS', 'wave_hi', 'joy', alt='open_palms_explain', props=[SIGN], d=9.0,
     others={'P1': ('stand_smile', 'smug'), 'P2': ('stand_smile', 'smug')})
S['shots'][-1]['actors']['HOST']['props'] = MEGA

# 13. the sister watches them walk off: totally not bandits... hmm
POS.update(JJ=(H[0] - 9.0, H[1] - 12.0), SIS=(H[0] - 6.5, H[1] - 12.5))
t = talk('SIS', "Totally not bandits... I don't believe it.", 'BOSS', 'head_tilt_curious', 'anger', alt='arms_crossed', props=[SIGN],
         others={'JJ': A('JJ', 'stand_smile', 'joy', look='SIS')}, fx_=[fx('emote', 'SIS', 0.6, icon='question', dur=0.9)])
# 14. JJ: come on, sis, let's build!
talk('JJ', "Come on, sis! Let's go build!", 'SIS', 'point_side_happy', 'joy', alt='wave_hi', props=[SIGN],
     others={'SIS': ('head_tilt_curious', 'calm')})
finish()
