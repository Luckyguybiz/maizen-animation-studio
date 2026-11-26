"""x03 «Жульничество на конкурсе» (after part4m, before part5): at the purple plot the bandits find digging too much
work. «Don't dig. Borrow!» One sneaks a bucket of sand from the festival's heap; the host turns round and he freezes as a
«statue»; the host admires it and walks on. Then the two run buckets in a relay, their pile growing, crash head to head,
and the sand pours over the boss. «Just... BUILD!» Their castle is built step by step (this is the castle of part5).

25.11, the owner's note #155: «во всей сцене должно быть видно, как всё строится (процесс по шагам)»; his rule of the day:
a hero who does a thing does it (the thing changes in steps, sand and a sound at each touch, no two poses in turns).
The scriptwriter's action in place of the lines the cut map takes out: script/action-x.md, x03 №1-9.
"""
from ext_lib import *

part('x03')
C3 = (102.5, 7.5)                            # the bandits' plot (part45.py)
POS.update(BOSS=(C3[0] - 4.6, C3[1] + 0.5), P1=(C3[0] + 4.6, C3[1] + 0.5), P2=(C3[0], C3[1] + 5.0),
           HOST=(92.0, 25.0), HEAP=(108.0, 27.0))
HEAP = prop('heap', [POS['HEAP'][0], 0, POS['HEAP'][1]], scale=0.4)          # the festival's heap (a heap stands on its middle)
SC = 0.4
SP = 0.03                                    # a spade the game's size in the hand
prefer(lambda e: -e[2])                      # the lens on the stage's side of the field (south), the sea behind the heroes


def spade(**kw):
    return [hold('spade', scale=SP, **kw)]


def bucket(side='Right', **kw):
    return [hold('bucket', scale=0.35, side=side, **kw)]


def sand(t, gain=-8):
    cue(round(t, 2), f'block/sand/sand{3 + int(t * 7) % 17}', gain)


def mound(h):
    """the bandits' own sad little mound at height h of 0..1 (it sinks into the sand below 1)"""
    return prop('mound', [C3[0], round(-1.0 * (1 - h), 2), C3[1]], scale=0.4)


# 1. wide: the purple plot; the three dig with spades, and the mound grows by a hand at each scoop: sad and small
t = beat({'BOSS': A('BOSS', 'dig', 'anger', look=C3, props=spade(), act=[{'t': 0.5, 'pose': 'look_down'}, {'t': 1.2, 'pose': 'dig'}, {'t': 2.2, 'pose': 'shrug', 'face': 'sad'}]),
          'P1': A('P1', 'dig', 'worry', look=C3, props=spade(), act=[{'t': 0.9, 'pose': 'look_down'}, {'t': 1.6, 'pose': 'dig'}, {'t': 2.4, 'pose': 'sad_slump'}]),
          'P2': A('P2', 'dig', 'worry', look=C3, props=spade(), act=[{'t': 0.3, 'pose': 'look_down'}, {'t': 1.0, 'pose': 'dig'}, {'t': 2.0, 'pose': 'hand_on_chest', 'face': 'sad'}])},
         wide('BOSS', [C3[0] + 6, 9.0, C3[1] + 24], [C3[0], 1.5, C3[1]], 50, move='push', amt=0.12),
         [('P1', 'Boss... digging is SO much work!', 0.3)], gaze=False,
         props=[prop('mound', [C3[0], -1.0, C3[1]], to=[C3[0], -0.6, C3[1]], tm=0.2, dur=0.2, scale=0.4, t1=1.2),
                prop('mound', [C3[0], -0.6, C3[1]], to=[C3[0], -0.3, C3[1]], tm=1.2, dur=0.2, scale=0.4, t0=1.2), HEAP],
         fx=[fx('crumbs', 'BOSS', 0.2, tex='sand'), fx('crumbs', 'P2', 1.0, tex='sand'), fx('crumbs', 'BOSS', 1.2, tex='sand'), fx('crumbs', 'P1', 1.6, tex='sand')])
for k in (0.2, 1.0, 1.2, 1.6):
    sand(t + k)
accept('wall mound@1', 'кучка песка растёт из-под лопат')
MND = mound(0.7)

# 2. (action №1, in place of «my arms hurt»): the second throws his spade down, rubs his hands, points at their tiny mound,
# then far off at the neighbours' big castle; the boss slaps his forehead
BIG = (52.5, 7.5)                            # JJ and the sister's plot, far west
t = beat({'P2': A('P2', 'hold_item_forward', 'sad', look=C3, props=spade(t1=0.4),
                  act=[{'t': 0.4, 'pose': 'shrug'}, {'t': 0.9, 'pose': 'point_side_happy', 'face': 'anger'}, {'t': 1.4, 'turn': yaw_to('P2', BIG), 'dur': 0.3}, {'t': 1.5, 'pose': 'angry_shout_point'}]),
          'BOSS': A('BOSS', 'stand_worried', 'anger', look='P2', props=spade(), act=[{'t': 1.6, 'pose': 'flinch', 'face': 'closed'}])},
         two('P2', 'BOSS', lean=0.2), dur=2.0, gaze=False,
         props=[MND, prop('spade', [POS['P2'][0] + 0.6, 2.0, POS['P2'][1] - 0.8], to=[POS['P2'][0] + 1.2, 0.2, POS['P2'][1] - 1.4], tm=0.4, dur=0.3, spin=120, scale=SP, t0=0.4)],
         fx=[fx('crumbs', 'P2', 0.7, tex='sand'), fx('sweat', 'P2', 0.2)])
cue(t + 0.7, 'block/sand/sand4', -8)
cue(t + 1.6, 'damage/hit2', -12)
accept('wall spade@2', 'брошенная лопата падает в песок')

# 3. the boss: then don't dig. borrow! (he points at the festival's heap of sand)
t = talk('BOSS', "Then don't dig. We'll BORROW some!", 'P2', 'point_side_happy', 'smug', alt='evil_rub_hands',
         others={'P1': ('head_tilt_curious', 'surprise'), 'P2': ('head_tilt_curious', 'surprise')}, props=[MND])
cue(t + 0.4, 'mob/pillager/idle2', -12)

# (the sheet, 26.11: the host stood 15 studs off the heap, the statue gag was two specks: he works near it now)
# (the sheet 26.11 again: 7.6 studs from the bandit the pair's lenses stood 16 studs off: he stands 4 from where the
# bandit freezes)
POS['HOST'] = (POS['HEAP'][0] - 4.6, POS['HEAP'][1] - 4.5)
# 4. (action №2, in place of «quietly... borrowing»): side, the lens going with him: the first bandit tiptoes to the
# festival's heap with an empty bucket, scoops it full (sand, a sound) and sneaks back a step
P1W = (POS['HEAP'][0] - 1.0, POS['HEAP'][1] - 6.0)
t = beat({'P1': A('P1', 'sneak', 'smug', at=(P1W[0] - 6.0, P1W[1] - 2.0), look=P1W, props=bucket('Left'),
                  act=[{'t': 0.0, 'walk': [list(P1W)], 'dur': 1.3}, {'t': 1.35, 'pose': 'reach_table'}, {'t': 1.8, 'pose': 'carry_front', 'face': 'smug'}]),
          'HOST': A('HOST', 'hands_on_hips', 'joy', look=(52.5, 7.5))},
         wide('P1', [P1W[0] - 4.0, 4.5, P1W[1] - 9.0], [P1W[0] - 2.0, 2.4, P1W[1]], 48, move='drift_l', amt=0.3), dur=2.5, gaze=False, props=[HEAP],
         fx=[fx('crumbs', 'P1', 1.5, tex='sand')])
steps(t + 0.1, 1.2, gain=-16)
sand(t + 1.5, -6)
for k in (4, 5):
    accept(f'wall P1@{k}', 'разбойник черпает песок из кучи, стоит к ней вплотную')
accept('slide P1@4', 'разбойник на цыпочках крадётся к куче песка')

# 5. the host hears something and turns round: the bandit freezes like a statue, the bucket held up high
POS['P1'] = P1W
t = beat({'HOST': A('HOST', 'head_tilt_curious', 'surprise', look='P1', act=[{'t': 0.0, 'turn': yaw_to('HOST', 'P1'), 'dur': 0.4}, {'t': 0.9, 'pose': 'head_tilt_curious'}]),
          'P1': A('P1', 'arms_up', 'surprise', look='HOST', props=bucket(), act=[{'t': 0.0, 'pose': 'carry_front'}, {'t': 0.35, 'pose': 'power_spread', 'face': 'calm'}])},
         two('HOST', 'P1', lean=0.15), [('HOST', 'Hmm? What a lovely... statue!', 0.6)], props=[HEAP],
         fx=[fx('emote', 'HOST', 0.3, icon='question', dur=0.8), fx('sweat', 'P1', 0.5)])
cue(t + 0.35, 'mob/villager/idle1', -10)

# 6. the statue, close: the eyes slide left and right; not a breath
t = beat({'P1': A('P1', 'power_spread', 'calm', look='HOST', props=bucket(), life=False, act=[{'t': 0.4, 'face': 'worry'}, {'t': 1.2, 'face': 'calm'}]),
          'HOST': A('HOST', 'head_tilt_curious', 'joy', look='P1')},
         lens('P1', 'HOST', d=7.0, side=35), [('P1', '...I am a statue. Statues do not talk.', 0.3)], props=[HEAP],
         fx=[fx('sweat', 'P1', 0.2), fx('sweat', 'P1', 1.2)])

# 7. (action №3, in place of the host's «fine art»): wide: the host lifts his hat to the «statue», nods and walks on
# along the plots, hands behind his back
t = beat({'HOST': A('HOST', 'salute', 'joy', look='P1', act=[{'t': 0.6, 'pose': 'stand_smile'}, {'t': 0.8, 'walk': [[84.0, 28.0]], 'dur': 1.2}]),
          'P1': A('P1', 'power_spread', 'worry', look='HOST', props=bucket(), life=False)},
         two('P1', 'HOST', lean=0.2), dur=2.0, gaze=False, props=[HEAP])   # (#265, #280: from afar the gag did not read: the two close, the statue and the host who salutes it)
steps(t + 0.8, 1.2, gain=-14)
cue(t + 0.1, 'mob/villager/yes2', -12)
accept('slide HOST@7', 'ведущий уходит по песку дальше вдоль поля')

# 8. (action №4, in place of «phew»): close: he lets his breath out, the bucket comes down from over his head
t = beat({'P1': A('P1', 'power_spread', 'worry', look=(POS['HEAP'][0], POS['HEAP'][1]), props=bucket(),
                  act=[{'t': 0.2, 'pose': 'sad_slump', 'face': 'joy'}, {'t': 0.6, 'pose': 'carry_front'}])},
         lens('P1', (POS['HEAP'][0], POS['HEAP'][1]), d=7.0, side=-40), dur=1.0, gaze=False, props=[HEAP], fx=[fx('sweat', 'P1', 0.2)])
cue(t + 0.25, 'random/pop', -8)
for k in (6, 7):
    accept(f'frozen P1@{k}', 'разбойник притворяется статуей: замер задуман')
    accept(f'idle P1@{k}', 'разбойник притворяется статуей: замер задуман')

# 9. the boss: more! faster!
POS['P1'] = (C3[0] + 4.6, C3[1] + 0.5)
talk('BOSS', 'Yes! More! FASTER!', 'P2', 'angry_shout_point', 'shout', alt='point_side_happy',
     others={'P2': A('P2', 'carry_front', 'worry', look='BOSS', props=bucket())}, fx_=[fx('angry', 'BOSS', 0.2)], props=[MND])

# 10. (action №5, in place of «faster! out of my way!»): from above: the relay of buckets, the two to and fro; at each
# tip their pile grows a step (sandpile1, 2, 3)
PL = (C3[0] + 8.0, C3[1] - 4.0)              # their pile, off the plot's middle (where they crash and the boss stands)
A1, A2 = (PL[0] - 1.0, PL[1] + 5.0), (POS['HEAP'][0] - 1.0, POS['HEAP'][1] - 6.0)


def pile(k, **kw):
    return prop(f'sandpile{k}', [PL[0], 0, PL[1]], scale=0.4, **kw)


# (the manager #200, 26.11: «двигаются слишком просто ... более качественную анимацию перекладывания песка»): a whole
# cycle each, half a cycle apart: at the heap he squats and scoops with the bucket (the engine's dig: the bucket goes
# into the sand), runs with it held before him, at the pile he lifts it and tips it out (the pile grows a step), runs
# back; while one scoops the other tips. Runs of a second over the 12 studs between (the engineer: no run under 0.6 s).
A2b = (A2[0] - 2.0, A2[1])
SC1 = [A2[0] + 0.2, 0.6, A2[1] + 1.4]        # where the bucket goes into the heap
SC2 = [A2b[0] + 0.2, 0.6, A2b[1] + 1.4]
t = beat({'P1': A('P1', 'stand_neutral', 'worry', at=A2, look=POS['HEAP'], props=bucket(),
                  act=[{'t': 0.05, 'dig': SC1, 'dur': 0.75, 'every': 0.7},
                       {'t': 0.85, 'pose': 'carry_front'}, {'t': 0.9, 'walk': [list(A1)], 'dur': 1.0, 'run': True},
                       {'t': 1.95, 'pose': 'hold_high'}, {'t': 2.25, 'pose': 'throw_up_r', 'face': 'joy'},
                       {'t': 2.6, 'pose': 'carry_front', 'face': 'worry'}, {'t': 2.65, 'walk': [list(A2)], 'dur': 1.0, 'run': True},
                       {'t': 3.7, 'dig': SC1, 'dur': 0.75, 'every': 0.7}]),
          'P2': A('P2', 'hold_high', 'worry', at=(A1[0] - 2.0, A1[1]), look=PL, props=bucket(),
                  act=[{'t': 0.15, 'pose': 'throw_up_r'}, {'t': 0.5, 'pose': 'carry_front'},
                       {'t': 0.55, 'walk': [list(A2b)], 'dur': 1.0, 'run': True},
                       {'t': 1.6, 'dig': SC2, 'dur': 0.75, 'every': 0.7},
                       {'t': 2.4, 'pose': 'carry_front'}, {'t': 2.45, 'walk': [[A1[0] - 2.0, A1[1]]], 'dur': 1.0, 'run': True},
                       {'t': 3.5, 'pose': 'hold_high'}, {'t': 3.8, 'pose': 'throw_up_r', 'face': 'joy'}, {'t': 4.2, 'pose': 'carry_front', 'face': 'worry'}])},
         wide('P1', [(A1[0] + A2[0]) / 2 - 15.0, 9.0, (A1[1] + A2[1]) / 2 + 4.0], [(A1[0] + A2[0]) / 2, 1.0, (A1[1] + A2[1]) / 2 - 1.0], 60), dur=4.8, gaze=False,
         props=[HEAP, MND, pile(1, t0=0.25, t1=2.35), pile(2, t0=2.35, t1=3.9), pile(3, t0=3.9)],
         fx=[fx('crumbs', 'P2', 0.25, tex='sand'), fx('crumbs', 'P1', 2.35, tex='sand'), fx('crumbs', 'P2', 3.9, tex='sand'), fx('sweat', 'P2', 1.7)])
for k in (0.25, 2.35, 3.9):
    sand(t + k, -4)
steps(t + 0.9, 1.0, gain=-12)
steps(t + 2.45, 1.2, gain=-12)
for w in ('P1', 'P2'):
    accept(f'slide {w}@10', 'разбойники бегом носят вёдра с песком')
    accept(f'wall {w}@10', 'разбойники высыпают вёдра в свою кучу')
    accept(f'hand {w}@10', 'разбойник разворачивается на бегу, ведро на миг перед лицом')
PILE3 = pile(3)

# 11. (action №6; the manager #197: all three seen from the side and above): they run into each other head first, full buckets in their hands: the helmets clang
BO = POS['BOSS']
CR = (BO[0] + 2.2, BO[1] + 2.0)
t = beat({'P1': A('P1', 'run_happy', 'surprise', at=(CR[0] + 4.0, CR[1]), look=CR, props=bucket(t1=0.65),
                  act=[{'t': 0.0, 'walk': [[CR[0] + 0.9, CR[1]]], 'dur': 0.6, 'run': True}, {'t': 0.65, 'pose': 'flinch', 'face': 'dizzy'}]),
          'P2': A('P2', 'run_happy', 'surprise', at=(CR[0], CR[1] + 4.0), look=CR, props=bucket(t1=0.65),
                  act=[{'t': 0.0, 'walk': [[CR[0], CR[1] + 0.9]], 'dur': 0.6, 'run': True}, {'t': 0.65, 'pose': 'flinch', 'face': 'dizzy'}])},
         wide('P1', [CR[0] + 7.0, 8.5, CR[1] - 6.5], [CR[0] - 0.5, 2.4, CR[1] + 0.5], 50), dur=1.5, back=True, gaze=False, props=[PILE3],
         fx=[fx('crit', 'P1', 0.65), fx('dizzy', 'P2', 0.8)])
cue(t + 0.65, 'damage/hit1', -2)
cue(t + 0.7, 'random/anvil_land', -18)
for w in ('P1', 'P2'):
    accept(f'slide {w}@11', 'разбойники бегом сталкиваются лбами')
    accept(f'wall {w}@11', 'разбойники сталкиваются шлемами')

# 12. (action №7): wide: both buckets fly up and empty over the boss: sand to his brows; a hand with a pointing finger
# sticks out of it
t = beat({'P1': A('P1', 'fall_back', 'dizzy', at=(CR[0] + 0.9, CR[1]), look=CR),
          'P2': A('P2', 'fall_back', 'dizzy', at=(CR[0], CR[1] + 0.9), look=CR),
          'BOSS': A('BOSS', 'arms_crossed_smug', 'smug', look='P2', act=[{'t': 0.4, 'pose': 'look_up', 'face': 'surprise'}, {'t': 1.0, 'pose': 'point_up', 'face': 'dizzy'}])},
         wide('BOSS', [BO[0] + 8.0, 9.0, BO[1] - 6.5], [BO[0] + 1.0, 2.2, BO[1] + 1.0], 52),
         [('BOSS', 'Hey, careful wi- ...', 0.2)], gaze=False, dur=2.2,
         props=[PILE3, prop('bucket', [CR[0], 3.0, CR[1]], to=[BO[0] + 0.3, 7.5, BO[1]], tm=0.1, dur=0.5, arc=1.5, spin=200, scale=0.035, t1=0.7),
                prop('heap', [BO[0], 7.0, BO[1] - 1.8], to=[BO[0], 0, BO[1] - 1.8], tm=0.7, dur=0.3, scale=0.32, t0=0.7)],
         fx=[fx('poof', 'BOSS', 0.95), fx('crumbs', 'BOSS', 1.0, tex='sand'), fx('dust', 'BOSS', 1.0)], back=True)
cue(t + 0.95, 'block/sand/sand15', 0)
cue(t + 1.0, 'block/sand/sand16', -2)
for w in ('P1', 'P2', 'BOSS'):
    accept(f'slide {w}@12', 'разбойники сталкиваются, песок высыпается на главаря')
    accept(f'wall {w}@12', 'главаря засыпает песком из вёдер')
    accept(f'ground {w}@12', 'разбойники падают на песок')
accept('wall heap@12', 'песок падает на главаря и ложится кучей')
accept('sight BOSS@12', 'главаря на миг накрывает песком')
accept('hand BOSS@12', 'из песка торчит рука главаря с поднятым пальцем: так задумано')

# 13. the boss, up to his chest in sand, spits: sand in my helmet
SANDY = prop('heap', [BO[0], 0, BO[1] - 1.8], scale=0.32)   # behind him from the lens: sand to his waist, his face clear
POS.update(P1=(CR[0] + 2.2, CR[1] + 1.0), P2=(CR[0] - 0.5, CR[1] + 3.0))
talk('BOSS', 'Ugh! Sand... in my... helmet...', 'P1', 'shocked_freeze', 'dizzy', alt='angry_fists', dy=-1.2,
     others={'P1': A('P1', 'sit_dizzy', 'worry', look='BOSS'), 'P2': A('P2', 'sit_dizzy', 'worry', look='BOSS')},
     props=[SANDY, PILE3], fx_=[fx('crumbs', 'BOSS', 0.2, tex='sand'), fx('dizzy', 'BOSS', 0.5)])
accept('ground BOSS@13', 'главарь по грудь в куче песка')
accept('wall BOSS@13', 'главарь по грудь в куче песка')

# 14. the first: sorry, boss!
# (the standard's hand, on the v4 take 27.11: a gesture the pass put in his longer line, a hand raised over his face):
# he points, then shrinks back into his scared sit, his own motion through the line
t = beat({'P1': A('P1', 'sit_scared', 'worry', look='BOSS', act=[{'t': 0.4, 'pose': 'sit_point'}, {'t': 1.05, 'pose': 'sit_scared'}]),
          'BOSS': A('BOSS', 'angry_fists', 'anger', look='P1', dy=-1.2)},
         two('P1', 'BOSS', d=11.0, lean=0.2, h=4.6, lh=2.4, fov=46), [('P1', 'Sorry, boss!')], gaze=False, props=[SANDY, PILE3])   # (the sheet: from 8 studs the two low heads were cut at the edges)
accept('ground BOSS@14', 'главарь по грудь в куче песка')
accept('wall BOSS@14', 'главарь по грудь в куче песка')

# 15. (action №8, in place of «so sorry»): the second digs the boss's face free with his fingers, sand flying, and
# salutes awkwardly
POS['P2'] = (BO[0] + 3.0, BO[1] - 2.6)
t = beat({'P2': A('P2', 'reach_table', 'worry', look='BOSS', act=[{'t': 0.2, 'pose': 'dig'}, {'t': 0.8, 'pose': 'salute', 'face': 'joy'}]),
          'BOSS': A('BOSS', 'angry_fists', 'anger', look='P2', dy=-1.2, act=[{'t': 0.6, 'face': 'dizzy'}])},
         two('P2', 'BOSS', d=10.0, lean=0.15, h=4.6, lh=2.6, fov=46), dur=1.5, gaze=False, props=[SANDY],   # (the sheet: the two heads cut at the edges)
         fx=[fx('crumbs', 'BOSS', 0.25, tex='sand'), fx('crumbs', 'BOSS', 0.55, tex='sand')])
sand(t + 0.25, -6)
sand(t + 0.55, -6)
for g in ('ground', 'wall'):
    accept(f'{g} BOSS@15', 'главарь по грудь в куче песка')
accept('wall P2@15', 'разбойник откапывает главарю лицо')
accept('hand P2@15', 'разбойник неловко отдаёт честь: так задумано')

# 16. the boss, furious: just... BUILD!
talk('BOSS', 'Just... BUILD!', 'P2', 'angry_shout_point', 'shout', alt='angry_fists', dy=-1.2,
     others={'P1': A('P1', 'sit_scared', 'fear', look='BOSS'), 'P2': A('P2', 'salute', 'fear', look='BOSS')},
     props=[SANDY], fx_=[fx('angry', 'BOSS', 0.1), fx('crumbs', 'BOSS', 0.3, tex='sand')])
accept('ground BOSS@16', 'главарь по грудь в куче песка')
accept('wall BOSS@16', 'главарь по грудь в куче песка')

# ---- the castle, step by step (the owner #155): sand tipped, walls patted up, a tower pushed up, the top laid
POS.update(BOSS=(C3[0] - 4.6, C3[1] + 0.5), P1=(C3[0] + 4.6, C3[1] + 0.5), P2=(C3[0] + 0.5, C3[1] + 5.2))


def castle(y, **kw):
    return prop('castle_bad', [C3[0], y, C3[1]], scale=SC, **kw)


# 17. wide: the two tip their buckets on the plot: the sand comes down in a heap where the castle will stand
t = beat({'P1': A('P1', 'carry_front', 'joy', look=C3, props=bucket(t1=0.6), act=[{'t': 0.3, 'pose': 'throw_up_r'}, {'t': 1.0, 'pose': 'dig'}]),
          'P2': A('P2', 'carry_front', 'joy', look=C3, props=bucket(t1=1.0), act=[{'t': 0.7, 'pose': 'throw_up_r'}, {'t': 1.4, 'pose': 'dig'}]),
          'BOSS': A('BOSS', 'dig', 'smug', look=C3, props=spade(), act=[{'t': 0.9, 'pose': 'look_down'}, {'t': 1.4, 'pose': 'dig'}])},
         wide('P2', [C3[0] + 1.0, 8.5, C3[1] + 16.0], [C3[0], 1.0, C3[1]], 50), dur=2.0, gaze=False,
         props=[prop('heap', [C3[0], -2.4, C3[1]], to=[C3[0], -1.4, C3[1]], tm=0.35, dur=0.25, scale=0.4, t1=0.75),
                prop('heap', [C3[0], -1.4, C3[1]], to=[C3[0], -0.4, C3[1]], tm=0.75, dur=0.25, scale=0.4, t0=0.75)],
         fx=[fx('crumbs', 'P1', 0.4, tex='sand'), fx('crumbs', 'P2', 0.8, tex='sand'), fx('dust', 'P2', 0.85)])
sand(t + 0.4, -4)
sand(t + 0.8, -4)
accept('wall heap@17', 'песок из вёдер ложится кучей на участок')

# 18. medium: the boss pats the walls up out of the heap with his spade, a stroke at a time: the walls rise with each
t = beat({'BOSS': A('BOSS', 'dig', 'smug', look=C3, props=spade(),
                    act=[{'t': 0.15, 'pose': 'look_down'}, {'t': 0.45, 'pose': 'dig'}, {'t': 0.9, 'pose': 'reach_table'}, {'t': 1.3, 'pose': 'dig'}, {'t': 1.75, 'pose': 'look_down'}])},
         wide('BOSS', [C3[0] - 3.0, 5.0, C3[1] + 9.0], [C3[0] - 2.0, 2.2, C3[1] + 0.3], 46), dur=2.2, gaze=False,
         props=[castle(-3.4, t1=0.45), castle(-2.6, t0=0.45, t1=1.3), castle(-1.8, t0=1.3, t1=1.75), castle(-1.3, t0=1.75),
                prop('heap', [C3[0], -0.4, C3[1]], to=[C3[0], -1.6, C3[1]], tm=0.4, dur=1.6, scale=0.4)],
         fx=[fx('crumbs', 'BOSS', 0.45, tex='sand'), fx('crumbs', 'BOSS', 1.3, tex='sand'), fx('crumbs', 'BOSS', 1.75, tex='sand')])
for k in (0.45, 1.3, 1.75):
    sand(t + k, -5)
accept('wall castle_bad@18', 'стены замка поднимаются из песка под лопатой')
accept('wall heap@18', 'куча песка уходит в стены замка')
accept('wall BOSS@18', 'главарь лепит стены вплотную к замку')

# 19. close: the second pushes a tower up at the corner with both hands, sand trickling off it
TW = (C3[0] + 2.0, C3[1] + 2.0)
t = beat({'P2': A('P2', 'push_hands', 'anger', at=(TW[0] + 0.5, TW[1] + 2.6), look=TW,
                  act=[{'t': 0.4, 'pose': 'arms_up', 'face': 'joy'}, {'t': 1.0, 'pose': 'push_hands'}, {'t': 1.4, 'pose': 'hands_up_small'}])},
         wide('P2', [TW[0] + 5.0, 5.0, TW[1] + 8.0], [TW[0] + 0.3, 2.6, TW[1] + 1.0], 46), dur=1.8, gaze=False,
         props=[castle(-1.3), prop('tower_fall', [TW[0], -4.0, TW[1]], to=[TW[0], -1.4, TW[1]], tm=0.3, dur=1.0, scale=0.22, ease='out')],
         fx=[fx('crumbs', 'P2', 0.4, tex='sand'), fx('crumbs', 'P2', 1.0, tex='sand'), fx('sweat', 'P2', 0.6)])
sand(t + 0.4, -5)
sand(t + 1.0, -5)
for g in ('wall',):
    accept(f'{g} tower_fall@19', 'башня поднимается из песка в руках разбойника')
    accept(f'{g} P2@19', 'разбойник выталкивает башню вверх')
accept('hand P2@19', 'разбойник поднимает руки, выталкивая башню: так задумано')

# 20. the first lays the top on, patting it with his spade: the castle stands at full height (the last step)
t = beat({'P1': A('P1', 'reach_table', 'joy', look=C3, props=spade(), act=[{'t': 0.3, 'pose': 'dig'}, {'t': 0.8, 'pose': 'reach_table'}, {'t': 1.3, 'pose': 'proud_chest_out'}])},
         wide('P1', [C3[0] + 3.0, 5.5, C3[1] + 10.0], [C3[0] + 3.5, 2.5, C3[1] + 0.3], 46), dur=1.8, gaze=False,
         props=[castle(-1.3, t1=0.3), castle(-0.6, t0=0.3, t1=0.8), castle(0.0, t0=0.8), prop('tower_fall', [TW[0], -1.4, TW[1]], scale=0.22)],
         fx=[fx('crumbs', 'P1', 0.3, tex='sand'), fx('crumbs', 'P1', 0.8, tex='sand'), fx('sparkles', 'P1', 1.3)])
sand(t + 0.3, -5)
sand(t + 0.8, -5)
accept('wall castle_bad@20', 'верх замка кладут лопатой')
accept('wall P1@20', 'разбойник прихлопывает верх замка вплотную')
accept('hand P1@20', 'разбойник на миг наклоняется к верху замка, прихлопывая его: так задумано')
accept('wall tower_fall@20', 'башня стоит в стене замка')

# 21. (action №9, in place of «look at it grow»): wide: their castle stands tall, the flag a little crooked; the three
# rub their hands
FULL = [castle(0.0), prop('tower_fall', [TW[0], -1.4, TW[1]], scale=0.22)]
t = beat({'BOSS': A('BOSS', 'evil_rub_hands', 'smug', look=C3), 'P1': A('P1', 'evil_rub_hands', 'smug', look=C3), 'P2': A('P2', 'evil_rub_hands', 'smug', look=C3)},
         wide('P2', [C3[0] + 1.0, 6.5, C3[1] + 12.0], [C3[0], 2.0, C3[1]], 46), dur=1.2, gaze=False, props=FULL,
         fx=[fx('sparkles', 'P2', 0.3)])
cue(t + 0.2, 'mob/pillager/celebrate2', -14)
accept('wall tower_fall@21', 'башня стоит в стене замка')

# 22. the boss, hands on hips before the finished castle: now THAT is a castle
t = talk('BOSS', 'Now THAT is a castle.', 'P1', 'proud_hands_hips', 'smug', alt='evil_rub_hands',
         others={'P1': ('evil_rub_hands', 'smug'), 'P2': ('evil_rub_hands', 'smug')}, props=FULL, fx_=[fx('sparkles', 'BOSS', 0.4)])
cue(t + 0.3, 'mob/pillager/celebrate3', -12)
accept('wall tower_fall@22', 'башня стоит в стене замка')
accept('slide HOST@5', 'ведущий поворачивается на месте к «статуе»')
finish()
