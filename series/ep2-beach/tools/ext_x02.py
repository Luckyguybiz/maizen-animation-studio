"""x02 «План разбойников» (after x01, before part3): behind the beach huts the three bandits meet. The boss takes the
helmet with the cardboard fin out of a barrel: the «shark» of this morning was him. Their plan: win the sandcastle
contest and its golden spade, any way they can. Mikey wanders by with his sandy cake; the boss drops the fin back into
the barrel and the three dive behind the hut; Mikey sees only a barrel and walks on. «Phew».
"""
from ext_lib import *

part('x02')
BX, BZ = -266.0, 45.0                        # before the fifth beach hut (blocks x -108..-105, z 22..25; its door x -107..-106)
POS.update(BOSS=(BX, BZ + 2.8), P1=(BX + 3.6, BZ + 0.8), P2=(BX - 3.6, BZ + 0.6), MIK=(BX + 2.0, BZ + 1.0))
BARREL = [BX, 0, BZ]
HIDE = (-265.0, 57.0)                        # inside the hut, behind its open door
prefer(lambda e: e[2])                       # the lens stays on the sea side, the huts behind the three
BAR = prop('barrel', BARREL, scale=0.5)

# 1. wide: the bandits sneak in behind the huts, one after another
t = beat({'BOSS': A('BOSS', 'sneak', 'smug', at=(BX + 14, BZ + 3), look='P1', act=[{'t': 0.0, 'walk': [list(POS['BOSS'])], 'dur': 2.6}]),
          'P1': A('P1', 'sneak', 'smug', at=(BX + 18, BZ + 5), act=[{'t': 0.3, 'walk': [list(POS['P1'])], 'dur': 2.3}]),
          'P2': A('P2', 'sneak', 'smug', at=(BX + 20, BZ - 1), act=[{'t': 0.5, 'walk': [[BX - 5.5, BZ - 1.2], list(POS['P2'])], 'dur': 2.6}])},
         wide('BOSS', [BX + 8, 10.0, BZ - 22], [BX + 3, 2.5, BZ + 4], 50, move='push', amt=0.1),
         [('BOSS', 'Quiet now... nice and quiet...', 0.4), ('BOSS', 'Over here! Nobody can see us.', 3.0)], gaze=False, establish=True, props=[BAR])
steps(t + 0.2, 2.6, gain=-14)
for w in ('BOSS', 'P1', 'P2'):
    accept(f'slide {w}@1', 'разбойники крадутся по песку за домиками')

O3 = {'P1': ('stand_worried', 'worry'), 'P2': ('arms_crossed_annoyed', 'anger')}

# 2. the first bandit complains
talk('P1', 'Boss, those kids beat us at volleyball!', 'BOSS', 'angry_fists', 'anger', alt='open_palms_explain',
     others={'BOSS': ('arms_crossed', 'anger'), 'P2': ('arms_crossed_annoyed', 'anger')}, props=[BAR])
# 3. the second: and now everyone loves JJ
talk('P2', 'And now everybody loves that JJ. He got a free cake!', 'BOSS', 'open_palms_explain', 'anger', alt='angry_fists',
     others={'BOSS': ('arms_crossed', 'anger'), 'P1': ('stand_worried', 'worry')}, props=[BAR])
# 4. the boss: volleyball, schmolleyball. look at THIS: the fin comes up out of the barrel
t = talk('BOSS', 'Volleyball, schmolleyball. Look at THIS!', 'P1', 'reach_table', 'smug', alt='hold_item_forward',
         others={'P1': ('stand_worried', 'surprise'), 'P2': ('stand_worried', 'surprise')},
         props=[BAR],
         act=[{'t': 0.0, 'pose': 'reach_table'}, {'t': 0.6, 'pose': 'hold_item_forward'}, {'t': 1.6, 'pose': 'hold_item_forward'}])
cue(t + 0.6, 'block/wooden_door/open1', -8)
accept('wall fin_helmet@4', 'главарь достаёт шлем с плавником из бочки')
HELD = [hold('fin_helmet', scale=0.32)]

# 5. the first bandit: a shark fin? ooh!
talk('P1', 'A shark fin? Wow!', 'BOSS', 'hands_up_small', 'surprise', alt='head_tilt_curious',
     others={'BOSS': ('hold_item_forward', 'smug'), 'P2': ('head_tilt_curious', 'surprise')}, props=[BAR], fx_=[fx('emote', 'P1', 0.3, icon='exclaim', dur=0.8)])

# 6. the boss: the shark this morning was ME
t = talk('BOSS', 'This morning, the shark was ME! The turtle screamed like a baby!', 'P2', 'hold_item_forward', 'laugh', alt='laugh_bend',
         others={'P1': ('laugh_bend', 'laugh'), 'P2': ('laugh_bend', 'laugh')}, props=[BAR])
cue(t + 0.4, 'mob/pillager/celebrate1', -10)

# 7. the two laugh
t = beat({'P1': A('P1', 'laugh_bend', 'laugh', look='P2', act=busy('laugh_bend', 'point_laugh', 0.0, 2.4, 0.4)),
          'P2': A('P2', 'point_laugh', 'laugh', look='P1', act=busy('point_laugh', 'laugh_bend', 0.1, 2.4, 0.45)),
          'BOSS': A('BOSS', 'hold_item_forward', 'laugh', look='P1')},
         wide('P1', [BX, 5.0, BZ - 8.5], [BX, 3.4, BZ + 1.2], 46), [('P2', 'Like a baby! That is so funny!'), ('P1', 'Help me! A shark! That is what he yelled!')], gaze=False, props=[BAR])
cue(t + 0.3, 'mob/pillager/celebrate2', -12)

# 8. the second: so what now, boss?
talk('P2', 'So what now, boss?', 'BOSS', 'head_tilt_curious', 'calm', alt='stand_worried',
     others={'BOSS': ('hold_item_forward', 'smug'), 'P1': ('stand_smile', 'joy')}, props=[BAR])

# 9. the boss: the contest; we win the golden spade, any way we can
talk('BOSS', 'The sandcastle contest. We win the golden spade... any way we can.', 'P2', 'evil_rub_hands', 'smug', alt='point_side_happy',
     others={'P1': ('evil_rub_hands', 'smug'), 'P2': ('evil_rub_hands', 'smug')}, props=[BAR], fx_=[fx('sparkles', 'BOSS', 1.2)])

# 10. the three rub their hands: hehehe
t = beat({'BOSS': A('BOSS', 'evil_rub_hands', 'smug', look='P1', act=busy('evil_rub_hands', 'arms_crossed_smug', 0.0, 2.2, 0.5)),
          'P1': A('P1', 'evil_rub_hands', 'smug', look='BOSS', act=busy('evil_rub_hands', 'laugh_bend', 0.1, 2.2, 0.5)),
          'P2': A('P2', 'evil_rub_hands', 'smug', look='BOSS', act=busy('laugh_bend', 'evil_rub_hands', 0.0, 2.2, 0.5))},
         wide('BOSS', [BX + 1.5, 5.2, BZ - 9.0], [BX, 3.4, BZ + 1.5], 48), [('BOSS', 'Oh, this is going to be good.')],
         gaze={'on': 'BOSS', 'who': ['P1', 'P2']}, props=[BAR])

# 11. a voice round the corner: Mikey wanders up with his cake
MW = (BX + 16, BZ + 1.0)
t = beat({'MIK': A('MIK', 'hold_item_forward', 'calm', at=MW, look='BOSS', props=[hold('cake', scale=0.4)],
                   act=[{'t': 0.0, 'walk': [[BX + 11, BZ + 1.0]], 'dur': 1.4}, {'t': 1.5, 'pose': 'head_tilt_curious'}])},
         wide('MIK', [BX + 6.0, 4.8, BZ - 6.5], [BX + 12.5, 3.8, BZ + 1.0], 40), [('MIK', 'Hello? Is somebody there?', 0.3)], gaze=False)
steps(t, 1.4, gain=-14)

# 12. the bandits panic: the fin into the barrel, all three dive round the corner of the hut
t = beat({'BOSS': A('BOSS', 'shocked_freeze', 'fear', look='MIK', act=[{'t': 0.2, 'pose': 'reach_table'}, {'t': 0.6, 'walk': [[HIDE[0] + 0.3, HIDE[1] - 1.2]], 'dur': 0.9, 'run': True}]),
          'P1': A('P1', 'shocked_freeze', 'fear', look='MIK', act=[{'t': 0.4, 'walk': [[HIDE[0] + 0.3, HIDE[1] - 3], [HIDE[0] + 0.9, HIDE[1] + 1.2]], 'dur': 0.9, 'run': True}]),
          'P2': A('P2', 'shocked_freeze', 'fear', look='MIK', act=[{'t': 0.5, 'walk': [[HIDE[0] - 0.3, HIDE[1] - 3], [HIDE[0] - 1.2, HIDE[1] + 1.4]], 'dur': 0.9, 'run': True}])},
         wide('BOSS', [BX + 3.0, 6.0, BZ - 11.0], [BX + 0.5, 2.8, BZ + 5.0], 50),
         [('P2', 'Hide! HIDE!', 0.15)], gaze=False,
         props=[BAR],
         fx=[fx('dust', 'BOSS', 0.7), fx('dust', 'P1', 0.6), fx('sweat', 'BOSS', 0.1)], back=True)
cue(t + 0.3, 'block/wooden_door/close1', -6)
steps(t + 0.5, 1.0, gain=-10)
for w in ('BOSS', 'P1', 'P2'):
    accept(f'slide {w}@12', 'разбойники бегом прячутся за домик')
    accept(f'wall {w}@12', 'разбойники ныряют за угол домика')
accept('wall fin_helmet@12', 'шлем с плавником падает обратно в бочку')

# 13. Mikey comes round: only a barrel
POS['MIK'] = (BX + 4.0, BZ + 1.0)
t = beat({'MIK': A('MIK', 'head_tilt_curious', 'calm', look=(BX, BZ), props=[hold('cake', scale=0.4)],
                   act=[{'t': 0.0, 'walk': [list(POS['MIK'])], 'dur': 0.9}, {'t': 1.0, 'pose': 'head_tilt_curious'}, {'t': 1.8, 'pose': 'shrug'}])},
         lens('MIK', (BX, BZ), d=7.5, side=40), [('MIK', 'Huh. Nobody here. Just a barrel.', 0.6)], props=[BAR], gaze=False,
         fx=[fx('emote', 'MIK', 1.0, icon='question', dur=0.9)])
steps(t, 0.9, gain=-14)

# 14. he takes a bite and wanders on: crunchy
t = beat({'MIK': A('MIK', 'eat_bite', 'joy', look=(BX - 12, BZ + 1), props=[hold('cake', scale=0.4)],
                   act=[{'t': 0.0, 'pose': 'hold_item_forward'}, {'t': 0.3, 'pose': 'eat_bite'}, {'t': 0.45, 'pose': 'hold_item_forward'},
                        {'t': 1.4, 'walk': [[BX + 10, BZ + 3]], 'dur': 1.4}])},
         lens('MIK', (BX - 12, BZ + 1), d=7.5, side=30), [('MIK', 'Still a little crunchy.', 0.5)], props=[BAR], gaze=False,
         fx=[fx('eat', 'MIK', 0.3), fx('crumbs', 'MIK', 0.4, tex='sand')])
cue(t + 0.3, 'random/eat2', -6)
steps(t + 1.4, 1.4, gain=-14)

# 15. round the corner: the three peek out: phew
POS.update(BOSS=(HIDE[0] + 0.3, HIDE[1] - 1.2), P1=(HIDE[0] + 0.9, HIDE[1] + 1.2), P2=(HIDE[0] - 1.2, HIDE[1] + 1.4))
t = beat({'BOSS': A('BOSS', 'hole_peek', 'worry', look=(BX + 14, BZ - 2), act=[{'t': 0.5, 'pose': 'stand_worried'}, {'t': 1.2, 'pose': 'hands_on_hips', 'face': 'smug'}]),
          'P1': A('P1', 'stand_worried', 'worry', look='BOSS', act=busy('stand_worried', 'hands_up_small', 0.0, 7.0, 0.6)),
          'P2': A('P2', 'cower', 'fear', look='BOSS', act=busy('hands_up_small', 'stand_worried', 0.0, 7.0, 0.6))},
         wide('BOSS', [HIDE[0] - 1.5, 5.0, HIDE[1] - 9.5], [HIDE[0], 3.6, HIDE[1]], 44), [('BOSS', 'Phew... that was close.', 0.3)],
         gaze={'on': 'BOSS', 'who': ['P1', 'P2']}, fx=[fx('sweat', 'BOSS', 0.2)])

# 16. out at the door, the two hold on to each other
POS.update(P1=(HIDE[0] + 1.4, HIDE[1] - 9.0), P2=(HIDE[0] - 1.4, HIDE[1] - 9.0))
t = beat({'P1': A('P1', 'hug_side_l', 'fear', look='P2', act=busy('hug_side_l', 'stand_worried', 0.0, 4.0, 0.5)),
          'P2': A('P2', 'hug_side_r', 'fear', look='P1', act=busy('stand_worried', 'hug_side_r', 0.0, 4.0, 0.5))},
         wide('P2', [HIDE[0], 5.0, HIDE[1] - 17.0], [HIDE[0], 3.6, HIDE[1] - 9.0], 44), [('P2', 'Too close, boss!'), ('P1', 'My heart is beating so fast!')], gaze=False,
         fx=[fx('sweat', 'P1', 0.3), fx('sweat', 'P2', 1.2)])

accept('wall P2@1', 'разбойник проходит вплотную к бочке')
accept('slide BOSS@15', 'главарь выглядывает из двери и выпрямляется')
accept('slide P2@15', 'разбойник жмётся в домике')

# the fin in the boss's hand from shot 4 (when it is out of the barrel) until he drops it back in shot 12
for k, sh in enumerate(S['shots'], 1):
    b = sh['actors'].get('BOSS')
    if b and 4 <= k <= 12:
        b['props'] = [hold('fin_helmet', scale=0.32, **({'t0': 0.6} if k == 4 else {'t1': 0.3} if k == 12 else {}))]
finish()
