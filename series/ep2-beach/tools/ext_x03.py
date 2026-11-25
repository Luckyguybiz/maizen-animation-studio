"""x03 «Жульничество на конкурсе» (after part4m, before part5): at the purple plot the bandits find digging too much
work. «Don't dig. Borrow!» One sneaks a bucket of sand from the festival's heap; the host turns round and he freezes as a
«statue»; the host admires it and walks on. Then the two run buckets faster and faster, crash into each other, and the
sand pours over the boss. «Just... BUILD!» Their neat castle rises (this is the castle of part5).
"""
from ext_lib import *

part('x03')
C3 = (102.5, 7.5)                            # the bandits' plot (part45.py)
POS.update(BOSS=(C3[0] - 4.6, C3[1] + 0.5), P1=(C3[0] + 4.6, C3[1] + 0.5), P2=(C3[0], C3[1] + 5.0),
           HOST=(92.0, 25.0), HEAP=(108.0, 27.0))
HEAP = prop('heap', [POS['HEAP'][0], 0, POS['HEAP'][1]], scale=0.4)          # (a heap stands on its middle)
MOUND = prop('mound', [C3[0], 0, C3[1]], scale=0.4)
SC = 0.4
prefer(lambda e: -e[2])                      # the lens on the stage's side of the field (south), the sea behind the heroes

DIG = lambda w, d0=0.0: busy('dig', 'look_down', d0, 6.0, 0.4)

# 1. wide: the purple plot; the three dig like dogs and have a sad little mound to show for it
t = beat({'BOSS': A('BOSS', 'dig', 'anger', look=C3, act=DIG('BOSS')),
          'P1': A('P1', 'dig', 'worry', look=C3, act=DIG('P1', 0.1)),
          'P2': A('P2', 'dig', 'worry', look=C3, act=DIG('P2', 0.2))},
         wide('BOSS', [C3[0] + 6, 9.0, C3[1] + 24], [C3[0], 1.5, C3[1]], 50, move='push', amt=0.12),
         [('P1', 'Boss... digging is SO much work!', 0.3)], gaze=False, props=[MOUND, HEAP],
         fx=[fx('crumbs', 'BOSS', 0.2, tex='sand'), fx('crumbs', 'P1', 0.8, tex='sand'), fx('crumbs', 'P2', 1.4, tex='sand')])
for k in (0.2, 0.8, 1.4, 2.0):
    cue(t + k, f'block/sand/sand{3 + int(k * 5)}', -8)

# 2. the second: my arms hurt already
talk('P2', 'My arms hurt already. Look at our tiny pile!', 'BOSS', 'sad_slump', 'sad', alt='open_palms_explain',
     others={'BOSS': ('dig', 'anger'), 'P1': ('sad_slump', 'sad')}, props=[MOUND], fx_=[fx('sweat', 'P2', 0.3)])

# 3. the boss stands up: then don't dig. borrow! (he points at the festival's heap of sand)
t = talk('BOSS', "Then don't dig. We'll BORROW some!", 'P2', 'point_side_happy', 'smug', alt='evil_rub_hands',
         others={'P1': ('head_tilt_curious', 'surprise'), 'P2': ('head_tilt_curious', 'surprise')}, props=[MOUND])
cue(t + 0.4, 'mob/pillager/idle2', -12)

# 4. the heap behind the host's back; the first bandit sneaks to it with an empty bucket
P1W = (POS['HEAP'][0] - 1.0, POS['HEAP'][1] - 6.0)
t = beat({'P1': A('P1', 'carry_front', 'smug', look=P1W, props=[hold('bucket', scale=0.35, side='Left')],
                  act=[{'t': 0.0, 'walk': [list(P1W)], 'dur': 2.2}, {'t': 2.3, 'pose': 'dig', 'face': 'smug'}]),
          'HOST': A('HOST', 'hands_on_hips', 'joy', look=(52.5, 7.5), act=busy('hands_on_hips', 'head_tilt_curious', 0.0, 4.0, 0.9))},
         wide('P1', [100.0, 6.5, 40.0], [104.0, 2.5, 22.0], 50),
         [('P1', 'Quietly... quietly... just borrowing...', 0.4)], gaze=False, props=[HEAP])
steps(t + 0.1, 2.1, gain=-14)
for k in (4, 5, 8):
    accept(f'wall P1@{k}', 'разбойник черпает песок из кучи, стоит к ней вплотную')
accept('slide P1@4', 'разбойник на цыпочках крадётся к куче песка')

# 5. the host hears something and turns round: the bandit freezes like a statue, the bucket over his head
POS['P1'] = P1W
t = beat({'HOST': A('HOST', 'head_tilt_curious', 'surprise', look='P1', act=[{'t': 0.0, 'turn': yaw_to('HOST', 'P1'), 'dur': 0.4}, {'t': 0.9, 'pose': 'head_tilt_curious'}]),
          'P1': A('P1', 'arms_up', 'surprise', look='HOST', props=[hold('bucket', scale=0.35)], act=[{'t': 0.0, 'pose': 'dig'}, {'t': 0.35, 'pose': 'power_spread', 'face': 'calm'}])},
         two('HOST', 'P1', lean=0.15), [('HOST', 'Hmm? What a lovely... statue!', 0.6)], props=[HEAP],
         fx=[fx('emote', 'HOST', 0.3, icon='question', dur=0.8), fx('sweat', 'P1', 0.5)])
cue(t + 0.35, 'mob/villager/idle1', -10)

# 6. the statue, close: the eyes slide left and right; not a breath
t = beat({'P1': A('P1', 'power_spread', 'calm', look='HOST', props=[hold('bucket', scale=0.35)], act=[{'t': 0.4, 'face': 'worry'}, {'t': 1.2, 'face': 'calm'}] + shake(0.0, 1.9, 0.6)),
          'HOST': A('HOST', 'head_tilt_curious', 'joy', look='P1')},
         lens('P1', 'HOST', d=7.0, side=35), [('P1', '...I am a statue. Statues do not talk.', 0.3)], props=[HEAP],
         fx=[fx('sweat', 'P1', 0.2), fx('sweat', 'P1', 1.2)])

# 7. the host pats the «statue» on the head and walks on, humming
t = beat({'HOST': A('HOST', 'hands_on_hips', 'joy', look='P1', act=[{'t': 0.2, 'pose': 'wave_hi'}, {'t': 1.4, 'walk': [[84.0, 28.0]], 'dur': 1.6}]),
          'P1': A('P1', 'power_spread', 'worry', look='HOST', props=[hold('bucket', scale=0.35)], act=shake(0.0, 3.0, 0.8))},
         two('HOST', 'P1', lean=0.1), [('HOST', 'Such fine art at our festival! Lovely!', 0.2)], props=[HEAP])
steps(t + 1.4, 1.6, gain=-14)
accept('slide HOST@7', 'ведущий уходит по песку дальше вдоль поля')

# 8. the bandit breathes out, scoops the bucket full and runs back
t = beat({'P1': A('P1', 'stand_worried', 'joy', look=(POS['HEAP'][0], POS['HEAP'][1]), props=[hold('bucket', scale=0.35, side='Left')],
                  act=[{'t': 0.2, 'pose': 'dig'}, {'t': 0.8, 'pose': 'carry_front', 'face': 'smug'}, {'t': 1.4, 'walk': [[C3[0] + 4.6, C3[1] + 3.0]], 'dur': 1.4, 'run': True}])},
         wide('P1', [P1W[0] - 8.5, 5.0, P1W[1] - 2.5], [P1W[0] + 1.0, 2.6, P1W[1] - 3.0], 46),
         [('P1', 'Phew! Got it!', 0.1)], gaze=False, props=[HEAP], fx=[fx('crumbs', 'P1', 0.4, tex='sand')])
cue(t + 0.4, 'block/sand/sand11', -6)
steps(t + 1.4, 1.4, gain=-12)
accept('slide P1@8', 'разбойник бежит с ведром песка обратно')

# 9. the boss: more! faster!
POS['P1'] = (C3[0] + 4.6, C3[1] + 0.5)
talk('BOSS', 'Yes! More! FASTER!', 'P2', 'angry_shout_point', 'shout', alt='point_side_happy',
     others={'P2': ('carry_front', 'worry')}, fx_=[fx('angry', 'BOSS', 0.2)], props=[MOUND])

# 10. a run of buckets, faster and faster: the two pass each other between the heap and the plot
A1, A2 = (C3[0] + 3.0, C3[1] + 6.0), (POS['HEAP'][0] - 1.0, POS['HEAP'][1] - 6.0)
t = beat({'P1': A('P1', 'run_happy', 'worry', at=A2, look=A1, props=[hold('bucket', scale=0.35)],
                  act=[{'t': 0.0, 'walk': [list(A1), list(A2), list(A1)], 'dur': 3.0, 'run': True}]),
          'P2': A('P2', 'run_happy', 'worry', at=A1, look=A2, props=[hold('bucket', scale=0.35)],
                  act=[{'t': 0.0, 'walk': [[A1[0] - 2.0, A1[1]], [A2[0] - 2.0, A2[1]], [A1[0] - 2.0, A1[1]]], 'dur': 3.0, 'run': True}])},
         wide('P1', [C3[0] - 9.0, 7.0, C3[1] + 22.0], [C3[0] + 4.0, 2.4, C3[1] + 13.0], 52),
         [('P2', 'Faster! Faster! Faster!', 0.2), ('P1', 'Out of my way!', 1.8)], gaze=False, props=[HEAP, MOUND],
         fx=[fx('sweat', 'P1', 0.5), fx('sweat', 'P2', 1.5), fx('dust', 'P1', 1.0), fx('dust', 'P2', 2.0)])
steps(t, 3.0, gain=-10)
for w in ('P1', 'P2'):
    accept(f'slide {w}@10', 'разбойники бегом носят вёдра с песком')

# 11. crash: they run into each other right by the boss; both buckets fly up and the sand comes down on him
BO = POS['BOSS']
CR = (BO[0] + 2.2, BO[1] + 2.0)
t = beat({'P1': A('P1', 'run_happy', 'surprise', at=(CR[0] + 5, CR[1]), look=CR, act=[{'t': 0.0, 'walk': [[CR[0] + 0.9, CR[1]]], 'dur': 0.6, 'run': True}, {'t': 0.65, 'pose': 'fall_back', 'face': 'dizzy'}]),
          'P2': A('P2', 'run_happy', 'surprise', at=(CR[0], CR[1] + 5), look=CR, act=[{'t': 0.0, 'walk': [[CR[0], CR[1] + 0.9]], 'dur': 0.6, 'run': True}, {'t': 0.65, 'pose': 'fall_back', 'face': 'dizzy'}]),
          'BOSS': A('BOSS', 'arms_crossed_smug', 'smug', look='P2', act=[{'t': 0.8, 'pose': 'look_up', 'face': 'surprise'}, {'t': 1.3, 'pose': 'shocked_freeze', 'face': 'dizzy'}])},
         wide('BOSS', [BO[0] - 3.0, 6.0, BO[1] + 11.0], [BO[0] + 1.5, 2.6, BO[1] + 1.0], 50),
         [('BOSS', 'Hey, careful wi- ...', 0.5)], gaze=False, dur=2.6,
         props=[MOUND, prop('bucket', [CR[0], 3.0, CR[1]], to=[BO[0] + 0.3, 7.5, BO[1]], tm=0.65, dur=0.5, arc=1.5, spin=200, scale=0.35, t0=0.65, t1=1.25),
                prop('heap', [BO[0], 7.0, BO[1] - 1.8], to=[BO[0], 0, BO[1] - 1.8], tm=1.2, dur=0.3, scale=0.32, t0=1.2)],
         fx=[fx('crit', 'P1', 0.65), fx('poof', 'BOSS', 1.45), fx('crumbs', 'BOSS', 1.5, tex='sand'), fx('dust', 'BOSS', 1.5)])
cue(t + 0.65, 'damage/hit1', -4)
cue(t + 1.45, 'block/sand/sand15', 0)
cue(t + 1.5, 'block/sand/sand16', -2)
for w in ('P1', 'P2', 'BOSS'):
    accept(f'slide {w}@11', 'разбойники сталкиваются, песок высыпается на главаря')
    accept(f'wall {w}@11', 'главаря засыпает песком из вёдер')
accept('wall heap@11', 'песок падает на главаря и ложится кучей')
accept('sight BOSS@11', 'главаря на миг накрывает песком')

# 12. the boss, up to his chest in sand, spits: pfft! sorry boss
SANDY = prop('heap', [BO[0], 0, BO[1] - 1.8], scale=0.32)   # behind him from the lens: sand to his waist, his face clear
POS.update(P1=(CR[0] + 2.2, CR[1] + 1.0), P2=(CR[0] - 0.5, CR[1] + 3.0))
talk('BOSS', 'Ugh! Sand... in my... helmet...', 'P1', 'shocked_freeze', 'dizzy', alt='angry_fists', dy=-1.2,
     others={'P1': A('P1', 'sit_dizzy', 'worry', look='BOSS'), 'P2': A('P2', 'sit_dizzy', 'worry', look='BOSS')},
     props=[SANDY], fx_=[fx('crumbs', 'BOSS', 0.2, tex='sand'), fx('dizzy', 'BOSS', 0.5)])
accept('ground BOSS@12', 'главарь по грудь в куче песка')
accept('wall BOSS@12', 'главарь по грудь в куче песка')

# 13. the two: sorry, boss!
t = beat({'P1': A('P1', 'sit_dizzy', 'worry', look='BOSS', act=busy('sit_dizzy', 'sit_scared', 0.0, 3.0, 0.6)),
          'P2': A('P2', 'sit_scared', 'worry', look='BOSS', act=busy('sit_scared', 'sit_dizzy', 0.1, 3.0, 0.6)),
          'BOSS': A('BOSS', 'angry_fists', 'anger', look='P1', dy=-1.2)},
         two('P1', 'P2', d=8.0, lean=0.0), [('P1', 'Sorry, boss!'), ('P2', 'So sorry, boss!')], gaze=False, props=[SANDY])
accept('ground BOSS@13', 'главарь по грудь в куче песка')
accept('wall BOSS@13', 'главарь по грудь в куче песка')

# 14. the boss, furious: just... BUILD!
talk('BOSS', 'Just... BUILD!', 'P1', 'angry_shout_point', 'shout', alt='angry_fists', dy=-1.2,
     others={'P1': A('P1', 'sit_scared', 'fear', look='BOSS'), 'P2': A('P2', 'sit_scared', 'fear', look='BOSS')},
     props=[SANDY], fx_=[fx('angry', 'BOSS', 0.1), fx('crumbs', 'BOSS', 0.3, tex='sand')])
accept('ground BOSS@14', 'главарь по грудь в куче песка')
accept('wall BOSS@14', 'главарь по грудь в куче песка')

# 15. a wipe of sand: their castle rises from the heap of borrowed sand, neat and tall
POS.update(BOSS=(C3[0] - 4.6, C3[1] + 0.5), P1=(C3[0] + 4.6, C3[1] + 0.5), P2=(C3[0], C3[1] + 5.0))
t = beat({'BOSS': A('BOSS', 'dig', 'smug', look=C3, act=busy('dig', 'push_hands', 0.0, 3.0, 0.35)),
          'P1': A('P1', 'push_hands', 'smug', look=C3, act=busy('push_hands', 'dig', 0.0, 3.0, 0.35)),
          'P2': A('P2', 'dig', 'smug', look=C3, act=busy('dig', 'push_hands', 0.1, 3.0, 0.35))},
         wide('P2', [C3[0] + 2, 9.5, C3[1] + 17], [C3[0], 2.0, C3[1]], 48),
         [('P2', 'Look at it grow!', 0.3)], gaze=False,
         props=[prop('castle_bad', [C3[0], -4.0, C3[1]], to=[C3[0], 0, C3[1]], tm=0.2, dur=2.2, scale=SC, ease='out')],
         fx=[fx('crumbs', 'BOSS', 0.3, tex='sand'), fx('crumbs', 'P1', 0.9, tex='sand'), fx('crumbs', 'P2', 1.5, tex='sand'), fx('sparkles', 'P2', 2.2)])
for k in (0.3, 0.9, 1.5):
    cue(t + k, f'block/sand/sand{2 + int(k * 6)}', -6)
accept('wall castle_bad@15', 'замок разбойников растёт из песка')

# 16. the boss, hands on hips before the finished castle: now THAT is a castle
t = talk('BOSS', 'Now THAT is a castle.', 'P1', 'proud_hands_hips', 'smug', alt='evil_rub_hands',
         others={'P1': ('evil_rub_hands', 'smug'), 'P2': ('evil_rub_hands', 'smug')},
         props=[prop('castle_bad', [C3[0], 0, C3[1]], scale=SC)], fx_=[fx('sparkles', 'BOSS', 0.4)])
cue(t + 0.3, 'mob/pillager/celebrate3', -12)
accept('slide HOST@5', 'ведущий поворачивается на месте к «статуе»')
for k in (6, 7):
    accept(f'frozen P1@{k}', 'разбойник притворяется статуей: замер задуман')
    accept(f'idle P1@{k}', 'разбойник притворяется статуей: замер задуман')
finish()
