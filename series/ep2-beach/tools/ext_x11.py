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
# (the sheet check, 26.11: at the board the megaphone sat on his forearm as he wrote and pointed: after the start he
# has put it down; the shots at the board have him with his hands free)
FREE = []

# 1. wide: the board by the stage, the host with a megaphone; the three run up
t = beat({'HOST': A('HOST', 'open_palms_explain', 'joy', look=(H[0], H[1] - 10), props=MEGA, act=[{'t': 0.05, 'pose': 'open_palms_explain'}, {'t': 1.6, 'pose': 'point_up'}]),
          'JJ': A('JJ', 'run_happy', 'joy', at=(H[0] - 6, H[1] - 20), look='HOST', act=[{'t': 0.3, 'walk': [list(POS['JJ'])], 'dur': 2.0, 'run': True}]),
          'SIS': A('SIS', 'run_happy', 'joy', at=(H[0] + 4, H[1] - 21), look='HOST', act=[{'t': 0.4, 'walk': [list(POS['SIS'])], 'dur': 2.0, 'run': True}])},
         wide('HOST', [H[0] - 10, 8.0, H[1] - 30], [H[0], 3.5, H[1] - 4], 50, move='push', amt=0.12),
         [('HOST', 'Sign up for the sandcastle contest! Team names, please!', 0.3)], gaze=False, establish=True, props=[SIGN])
steps(t + 0.3, 2.0, gain=-12)
for w in ('JJ', 'SIS'):
    accept(f'slide {w}@1', 'бегут по песку к доске записи')
accept('wall SIS@1', 'сестра пробегает вплотную к столбику верёвки поля, рукой задевает его')

# 2. JJ first: team JJ!
# (the finals standard: JJ stood 1.1 s still at the start of his own beat): he thumps his chest, then points at the board
talk('JJ', 'Team JJ! Write it down!', 'HOST', 'proud_hands_hips', 'joy', props=[SIGN],
     act=[{'t': 0.0, 'pose': 'proud_chest_out'}, {'t': 0.5, 'pose': 'hand_on_chest'}, {'t': 1.1, 'pose': 'point_side_happy'}],
     others={'SIS': A('SIS', 'stand_smile', 'calm', at=(H[0] + 4.0, H[1] - 6.6), look='JJ')})
# 3. the sister pushes in: excuse me? team SISTER!
t = talk('SIS', 'Excuse me? Team SISTER!', 'JJ', 'hands_on_hips', 'shout', props=[SIGN],
         act=[{'t': 0.0, 'lift': 0.5, 'dur': 0.35}, {'t': 0.4, 'pose': 'angry_shout_point', 'face': 'shout'}, {'t': 1.4, 'pose': 'hands_on_hips', 'face': 'anger'}],
         fx_=[fx('angry', 'SIS', 0.4), fx('angry', 'SIS', 1.3), fx('dust', 'SIS', 0.35)])
cue(t + 0.35, 'damage/fallsmall', -10)
# 4. (the scriptwriter x11 №1) both grab the board and pull it each to his side: noses almost touching
# (#312, the owner 26.11: «тянут не понятно что»: they pulled at the air 1.8 studs before the board): each grips an edge
# of the board itself (5 studs wide at its scale, from the height of 2 to 5) and the board slides with their tug, the
# same way and with the same ease, out of its place toward the field (room for the whirl: the stage begins 2.5 studs
# behind the board); both turned a little to the lens, the lens between them a little above (lower, JJ's arm went
# before his face: pull_back lifts the hands to the head)
import math
SX, SZ = SIGN['at'][0], SIGN['at'][2]
REACH = 1.3                                  # from a body's middle to its hands in pull_back
POS.update(JJ=(SX - 2.5 - REACH, SZ - 0.1), SIS=(SX + 2.5 + REACH, SZ - 0.1))
TUG = [(0.2, -0.6, -0.8), (0.8, 0.9, -0.7), (1.4, -0.3, -0.8)]  # (second, x and z shift) of each tug: x back where it began
OUT = SZ + sum(z for _, _, z in TUG)          # where the board is after the tug, 2.3 studs before its place


def tug_board(dur=0.4):
    out, x, z = [], SX, SZ
    for k, (tt, dx, dz) in enumerate(TUG):
        seg = prop('sign', [x, 0, z], to=[x + dx, 0, z + dz], tm=tt, dur=dur, ease='out', scale=0.4)
        if k:
            seg['t0'] = tt
        if k < len(TUG) - 1:
            seg['t1'] = TUG[k + 1][0]
        out.append(seg)
        x, z = x + dx, z + dz
    return out


def tug(faces):
    return [{'t': tt, 'pose': 'pull_back', 'move': [dx, dz], 'dur': 0.4, **({'face': faces[k]} if faces[k] else {})} for k, (tt, dx, dz) in enumerate(TUG)]


t = beat({'JJ': A('JJ', 'pull_back', 'anger', yaw=-72, act=tug([None, 'shout', 'anger'])),
          'SIS': A('SIS', 'pull_back', 'anger', yaw=72, act=tug([None, 'anger', 'shout']))},
         wide('JJ', [SX, 6.4, SZ - 10.0], [SX, 2.9, OUT + 0.5], 44), [], gaze=False, dur=2.5, props=tug_board(),
         fx=[fx('angry', 'JJ', 0.3), fx('angry', 'SIS', 0.9), fx('sweat', 'JJ', 1.5), fx('crumbs', 'JJ', 0.8, tex='sand'), fx('crumbs', 'SIS', 1.4, tex='sand')])
for k in (0.2, 0.8, 1.4):
    cue(t + k, 'block/wooden_door/close1', -10)
for w in ('JJ', 'SIS'):
    accept(f'slide {w}@{len(S["shots"])}', 'тянут доску каждый к себе')

# 5. (№2) from above: the pull drags them round and round the board
# (#313, the owner 26.11: «девушка проходит через предмет»: they walked a ring round a point before the board, and
# through it): they keep their grip and whirl round once with the board turning on its legs between them, braced, feet
# ploughing the sand; twelve steps of 30 degrees, each a move along the chord and a turn, at an even speed. A yaw turns
# the other way from the angle of a place round the board (yaw 0 looks to -z), so the board spins -360. They whirl where
# the tug left the board (the stage 2.5 studs behind its place), and over the last quarter turn, with JJ already past the
# stage's side, it goes back to its place for the shots that follow. The lens nearly over the middle: both face it the
# whole turn (from the side, the hero passing with his back to it threw his head and arms round in one frame, jerk)
N_SP, T_SP, R_SP = 12, 1.8, 2.5 + REACH
BACK = 0.05 + T_SP * 0.75                    # from here the board goes back to its place


def mid(t_):
    return OUT if t_ <= BACK else OUT + (SZ - OUT) * min(1.0, (t_ - BACK) / (0.05 + T_SP - BACK))


def whirl(a0):
    tk = [0.05 + T_SP / N_SP * k for k in range(N_SP + 1)]
    pts = [(SX + R_SP * math.cos(a0 + 2 * math.pi * k / N_SP), mid(tk[k]) + R_SP * math.sin(a0 + 2 * math.pi * k / N_SP)) for k in range(N_SP + 1)]
    dt = T_SP / N_SP
    acts = [{'t': round(0.05 + dt * k, 3), 'move': [round(pts[k + 1][0] - pts[k][0], 3), round(pts[k + 1][1] - pts[k][1], 3)],
             'turn': -360 / N_SP, 'dur': round(dt, 3), 'ease': 'linear'} for k in range(N_SP)]
    return pts[0], acts


(j0, ja), (s0, sa) = whirl(math.pi), whirl(0.0)
t = beat({'JJ': A('JJ', 'pull_back', 'anger', at=j0, look=(SX, OUT), act=ja + [{'t': 1.9, 'pose': 'angry_fists'}]),
          'SIS': A('SIS', 'pull_back', 'anger', at=s0, look=(SX, OUT), act=sa + [{'t': 1.9, 'pose': 'angry_fists'}])},
         wide('JJ', [SX + 0.3, 16.0, OUT - 1.8], [SX, 0.0, OUT + 0.6], 54), [], gaze=False, dur=2.0,
         props=[prop('sign', [SX, 0, OUT], to=[SX, 0, OUT], tm=0.05, dur=BACK - 0.05, spin=-270, scale=0.4, t1=BACK),
                prop('sign', [SX, 0, OUT], to=[SX, 0, SZ], tm=BACK, dur=0.05 + T_SP - BACK, yaw=-270, spin=-90, scale=0.4, t0=BACK)],
         fx=[fx('dust', 'JJ', 0.4), fx('dust', 'SIS', 0.7), fx('dust', 'JJ', 1.2), fx('dust', 'SIS', 1.5)])
steps(t + 0.05, T_SP, gain=-10)
for w in ('JJ', 'SIS'):
    for g in ('slide', 'wall'):
        accept(f'{g} {w}@{len(S["shots"])}', 'ходят по кругу у доски, перетягивая её')

# 6. nose to nose: JJ! sister! JJ! SISTER!
POS.update(JJ=(H[0] - 1.1, H[1] - 6.0), SIS=(H[0] + 1.1, H[1] - 6.0))
# (#281, the owner 26.11: «не видно лица сестры»: one lens from the side showed JJ's face and the back of her head):
# two shots, each on the face of the one who shouts first in it, the other's shoulder at the edge (from 9 studs with a
# narrow lens: at 6.6 the other's head filled a third of the frame, the sheet check)
# (the second sheet check: a lens in front of one still had the other's head at its edge): from the side, both turned a
# third of the way to the lens (the cheat), both faces seen; the second shot from the same side, drawn to the sister
C6 = two('JJ', 'SIS', d=8.0, lean=0.15, h=4.6, lh=4.0, fov=40)
C7 = dict(two('JJ', 'SIS', d=8.0, lean=-0.05, h=4.6, lh=4.0, fov=40), on='SIS')   # (the sheet check: the board stood at the lens of the other side)
t = beat({'JJ': A('JJ', 'angry_shout_point', 'shout', look=cheat('JJ', 'SIS', C6), act=[{'t': 0.05, 'move': [0.25, 0.0], 'dur': 0.2, 'lift': 0.3}, {'t': 0.75, 'pose': 'angry_fists', 'face': 'anger', 'move': [-0.25, 0.0], 'dur': 0.2}]),
          'SIS': A('SIS', 'angry_fists', 'anger', look=cheat('SIS', 'JJ', C6), act=[{'t': 0.75, 'pose': 'angry_shout_point', 'face': 'shout', 'move': [-0.25, 0.0], 'dur': 0.2, 'lift': 0.3}])},
         C6, [('JJ', 'JJ!', 0.1), ('SIS', 'Sister!', 0.8)],
         gaze=False, props=[SIGN], fx=[fx('angry', 'JJ', 0.2), fx('angry', 'SIS', 0.9)])
for k in (0.1, 0.8):
    cue(t + k, 'note/bass', -10)
t = beat({'SIS': A('SIS', 'angry_fists', 'anger', look=cheat('SIS', 'JJ', C7), act=[{'t': 0.75, 'pose': 'angry_shout_point', 'face': 'shout', 'move': [-0.25, 0.0], 'dur': 0.2, 'lift': 0.3}]),
          'JJ': A('JJ', 'angry_shout_point', 'shout', look=cheat('JJ', 'SIS', C7), act=[{'t': 0.05, 'move': [0.25, 0.0], 'dur': 0.2, 'lift': 0.3}, {'t': 0.75, 'pose': 'angry_fists', 'face': 'anger', 'move': [-0.25, 0.0], 'dur': 0.2}])},
         C7, [('JJ', 'JJ!!', 0.1), ('SIS', 'SISTER!!', 0.8)],
         gaze=False, props=[SIGN], fx=[fx('spark', 'JJ', 0.1), fx('angry', 'SIS', 0.9)])
for k in (0.1, 0.8):
    cue(t + k, 'note/bass', -10)
for k_ in (1, 0):
    for w in ('JJ', 'SIS'):
        accept(f'slide {w}@{len(S["shots"]) - k_}', 'кричат нос к носу, подаются вперёд на полшага')
    accept(f'bodies JJ+SIS@{len(S["shots"]) - k_}', 'нос к носу по сценарию, руки между телами закрыты телом (ложная, сверено кадрами координатором)')

# 7. the host, tired: how about... team JJ and Sister?
t = talk('HOST', 'How about... Team JJ and Sister?', 'JJ', 'shrug', 'calm', alt='open_palms_explain', props=[SIGN], d=9.0,
         fx_=[fx('sweat', 'HOST', 0.2)])
S['shots'][-1]['actors']['HOST']['props'] = FREE

# 8. the two, arms crossed: fine. — fine. but sister first.
# rock, paper, scissors: the fists shake three times on the beat (a lift of the arms, not a change of pose), then the throw
RPS = [{'t': 0.1 + 0.6 * k, 'lift': 0.15, 'dur': 0.3} for k in range(3)] + [{'t': 1.9, 'pose': 'push_hands'}]
C9 = two('SIS', 'JJ', d=8.0, lean=0.1)   # (the sheet check: the back of her head: both turned a third to the lens)
t = beat({'JJ': A('JJ', 'push_hands', 'anger', look=cheat('JJ', 'SIS', C9), act=[{'t': 0.0, 'pose': 'angry_fists'}] + RPS + [{'t': 2.3, 'pose': 'sad_slump', 'face': 'sad'}]),
          'SIS': A('SIS', 'push_hands', 'smug', look=cheat('SIS', 'JJ', C9), act=[{'t': 0.0, 'pose': 'angry_fists'}] + RPS + [{'t': 2.3, 'pose': 'jump_joy', 'face': 'laugh', 'lift': 0.7, 'dur': 0.5}, {'t': 2.9, 'pose': 'proud_hands_hips', 'face': 'smug'}])},
         C9, [('JJ', '...Fine.', 3.0), ('SIS', 'Fine. But Sister goes first.', 3.5)], gaze=False, props=[SIGN],
         fx=[fx('hearts', 'SIS', 2.4), fx('tears', 'JJ', 2.5, dur=0.8)])
for k in range(3):
    cue(t + 0.1 + 0.6 * k, 'note/pling', -8)
cue(t + 2.3, 'random/levelup', -14)

# 9. Mikey hops in: team Mikey! party of one!
MW = POS['MIK']
POS['MIK'] = (H[0] + 3.5, H[1] - 6.5)
t = beat({'MIK': A('MIK', 'run_happy', 'joy', at=MW, look='HOST', act=[{'t': 0.0, 'walk': [list(POS['MIK'])], 'dur': 0.6}, {'t': 0.7, 'pose': 'proud_chest_out', 'lift': 0.3},
                                                                                       {'t': 1.3, 'pose': 'point_up'}, {'t': 2.0, 'pose': 'hands_up_small', 'face': 'laugh'}]),   # (the standard: 1.3 s still in his own beat)
          'HOST': A('HOST', 'stand_smile', 'calm', look='MIK')},
         lens('MIK', 'HOST', d=7.6, side=50), [('MIK', 'Team Mikey! Just me! Party of one!', 0.7)], gaze=False, props=[SIGN],
         fx=[fx('sparkles', 'MIK', 0.8)])
accept(f'slide MIK@{len(S["shots"])}', 'Майки вприпрыжку подскакивает к доске')
accept(f'ground MIK@{len(S["shots"])}', 'Майки подпрыгивает')

# 10. the host writes: party of one. got it.
# (the model of the sheet check: «житель просто стоит»): he writes it on the board, three strokes of his hand
SG = [SIGN['at'][0], SIGN['at'][1] + 3.2, SIGN['at'][2]]
talk('HOST', 'Party of one. Got it.', 'MIK', 'reach_table', 'joy', props=[SIGN], d=9.0,
     act=[{'t': 0.1, 'reach': [SG[0] - 0.5, SG[1] + 0.3, SG[2]], 'dur': 0.35}, {'t': 0.5, 'reach': [SG[0] + 0.5, SG[1], SG[2]], 'dur': 0.3},
          {'t': 0.85, 'reach': [SG[0], SG[1] - 0.3, SG[2]], 'dur': 0.3}, {'t': 1.3, 'pose': 'stand_smile'}])
S['shots'][-1]['actors']['HOST']['props'] = FREE
# (the rebuild of ccf2214, a near listener seen from the side: the lens went round to the host's back and hid the board
# he writes on, he leaned over nothing): the lens the owner saw on 26.11 (3ee44b5), before him with the board at his
# side, the two turned to each other as then
S['shots'][-1]['cam'] = wide('HOST', [H[0] - 0.894, EYE, H[1] - 8.956], [H[0], HEAD, H[1]], 40)
for w_, o_ in (('HOST', 'MIK'), ('MIK', 'HOST')):
    S['shots'][-1]['actors'][w_]['place'][2] = round(yaw_to(POS[w_], POS[o_]), 1)
KEEP_LENS.add(len(S['shots']))
cue(S['T'] - 1.2, 'random/click', -8)

# 11. the bandits step up, all smiles: team totally not bandits
POS.update(BOSS=(H[0] + 0.5, H[1] - 6.0), P1=(H[0] + 3.4, H[1] - 7.6), P2=(H[0] - 2.6, H[1] - 7.8))
t = talk('BOSS', 'Write us down as... Team Totally Not Bandits.', 'HOST', 'evil_rub_hands', 'smug', alt='stand_smile', props=[SIGN],
         others={'P1': ('stand_smile', 'smug'), 'P2': ('stand_smile', 'smug')})
# (the rebuild of ccf2214 put this lens into the sign board: the side lens of a near listener had P2 at its edge and the
# pass that clears lenses walked it round the boss into the board): the lens the owner saw on 26.11 (3ee44b5), on the
# host's side of the boss, kept where it is
S['shots'][-1]['cam'] = wide('BOSS', [H[0] - 4.26, EYE, H[1] - 0.07], [POS['BOSS'][0], HEAD, POS['BOSS'][1]], 40)
KEEP_LENS.add(len(S['shots']))
cue(t + 0.3, 'mob/pillager/idle3', -12)

# 12. the host, beaming: lovely name! welcome!
LR = lambda d0: [{'t': d0, 'pose': 'look_left'}, {'t': d0 + 0.45, 'pose': 'look_right'}, {'t': d0 + 0.9, 'pose': 'look_left'}, {'t': d0 + 1.35, 'pose': 'evil_rub_hands', 'face': 'smug'}]
talk('HOST', 'What a lovely name! Welcome, boys!', 'BOSS', 'wave_hi', 'joy', props=[SIGN], d=9.0, dur=2.2,
     act=[{'t': 0.3, 'pose': 'proud_hands_hips', 'face': 'joy'}],
     others={'BOSS': A('BOSS', 'stand_smile', 'smug', look='HOST', act=LR(0.1)), 'P1': A('P1', 'stand_smile', 'smug', look='HOST', act=LR(0.2)),
             'P2': A('P2', 'stand_smile', 'smug', look='HOST', act=LR(0.15))}, fx_=[fx('sparkles', 'HOST', 0.4)])
# the three and the host in one frame, from the side (behind the host his back filled it, the sheet check), all turned a
# third of the way to the lens
C12 = two('HOST', 'BOSS', d=12.0, lean=0.2, h=5.5, lh=3.6, fov=48)
S['shots'][-1]['cam'] = C12
for w_ in ('BOSS', 'P1', 'P2'):
    a_ = S['shots'][-1]['actors'][w_]
    a_['place'][2] = yaw_to(w_, cheat(w_, 'HOST', C12))
S['shots'][-1]['actors']['HOST']['place'][2] = yaw_to('HOST', cheat('HOST', 'BOSS', C12))
for k in (0.1, 0.55, 1.0):
    cue(S['T'] - 2.2 + k, 'mob/pillager/idle4', -14)
cue(S['T'] - 1.9, 'random/levelup', -16)
S['shots'][-1]['actors']['HOST']['props'] = FREE

# 13. the sister watches them walk off: totally not bandits... hmm
POS.update(JJ=(H[0] - 9.0, H[1] - 12.0), SIS=(H[0] - 6.5, H[1] - 12.5))
t = talk('SIS', "Totally not bandits... I don't believe it.", 'BOSS', 'head_tilt_curious', 'anger', props=[SIGN],
         act=[{'t': 0.0, 'pose': 'head_tilt_curious'}, {'t': 1.2, 'pose': 'arms_crossed_annoyed', 'face': 'anger', 'lift': 0.25, 'dur': 0.3}],
         fx_=[fx('emote', 'SIS', 0.6, icon='question', dur=0.9)])   # (JJ stood behind her, only his arm seen: the sheet check; he is in the next shot)
# 14. JJ: come on, sis, let's build! (the lens further back: in the sheet check they walked into it)
GO = (H[0] - 14.0, H[1] - 24.0)
t = beat({'JJ': A('JJ', 'hold_out_r', 'joy', look='SIS', act=[{'t': 0.2, 'pose': 'pull_back', 'face': 'laugh'}, {'t': 0.6, 'walk': [list(GO)], 'dur': 1.6}]),
          'SIS': A('SIS', 'head_tilt_curious', 'surprise', look='JJ', act=[{'t': 0.4, 'pose': 'hands_up_small', 'face': 'joy'}, {'t': 0.7, 'walk': [[GO[0] + 1.6, GO[1] + 0.8]], 'dur': 1.6}]),
          'MIK': A('MIK', 'proud_chest_out', 'joy', at=(H[0] - 3.0, H[1] - 9.0), look=GO, act=[{'t': 0.5, 'walk': [[GO[0] + 4.0, GO[1] + 3.0]], 'dur': 2.0}])},
         wide('JJ', [H[0] - 20.0, 8.0, H[1] - 38.0], [H[0] - 11.0, 2.5, H[1] - 18.0], 48), [], gaze=False, dur=2.6, props=[SIGN],
         fx=[fx('hearts', 'SIS', 0.5)])
steps(t + 0.6, 1.8, gain=-10)
for w in ('JJ', 'SIS', 'MIK'):
    accept(f'slide {w}@{len(S["shots"])}', 'уходят к участку')
finish()
