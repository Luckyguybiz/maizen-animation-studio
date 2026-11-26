"""x04 «Переодевание» (after part8, before x05): the host on the stage opens the afternoon beach games; his megaphone
spits sand instead of words. The grand prize is the festival chest of emeralds. JJ can't wait; the sister wants to win
something herself this time (everybody only cheers JJ) and warms up so hard her kick sends a ball off the arch onto
JJ's head; Mikey will play with his golden spade. Before a beach hut the two expelled bandits try a disguise: first a
barrel (it rolls away with the boss), then a puff of smoke and they are villagers, who have to learn to walk like
villagers. They sign up with the host, who welcomes his new friends; the sister narrows her eyes.

The action inserts A, B, C: series/ep2-beach/script/x02-x04-action.md (the coordinator's order of 25.11: the film to
22 minutes with action, not talk).
"""
import math

from ext_lib import *

part('x04')
SY = STAGE_Y
POS.update(HOST=(83.0, 58.5), JJ=(76.5, 43.5), SIS=(80.5, 42.8), MIK=(85.0, 43.8))
# the prize is the stage's own pedestal of emeralds and gold (world: blocks x 29..31, z 22), no prop on it
HUT = (-265.0, 45.0)                         # before the fifth beach hut (x02), its door behind them
GOLD = [hold('spade_gold', scale=0.03)]
MEGA = [hold('megaphone', scale=0.3)]
SILENT = []


def quiet(why='вставка действия без слов по сценарию x02-x04-action.md'):
    SILENT.append((len(S['shots']), why))


def here(*keys, why):
    for k in keys:
        accept(f'{k}@{len(S["shots"])}', why)


def host_lens(side=0, d=13.0):
    """the lens on the host up on the stage, seen from the field in front of it (a little up)"""
    h = POS['HOST']
    eye = [h[0] + d * math.sin(math.radians(side)), SY + 5.0, h[1] - d * math.cos(math.radians(side))]
    return wide('HOST', eye, [h[0], SY + 3.9, h[1]], 30)


def host(text, look='SIS', pose='open_palms_explain', alt='point_up', face='joy', more=(), props=None, fx_=None, side=0, d=13.0):
    """the host up on the stage talking"""
    others = {w: A(w, 'stand_smile', 'joy', look='HOST') for w in ('JJ', 'SIS', 'MIK')}
    lines = [('HOST', text)] + list(more)
    need = sum(est(l[1]) + 0.15 for l in lines) + 0.4
    acts = {'HOST': A('HOST', pose, face, look=look, dy=SY, act=busy(pose, alt, 0.0, need, 0.7)), **others}
    kw = {}
    if fx_:
        kw['fx'] = fx_
    return beat(acts, host_lens(side, d), lines, props=(props or None), **kw)


# 1. wide over the field to the stage: the host calls everybody (establishing: the stage, the arch, the flags)
t = beat({'HOST': A('HOST', 'point_up', 'joy', look='JJ', dy=SY, act=busy('point_up', 'open_palms_explain', 0.0, 4.0, 0.7)),
          'JJ': A('JJ', 'stand_smile', 'joy', at=(70.0, 30.0), look='HOST', act=[{'t': 0.0, 'walk': [list(POS['JJ'])], 'dur': 2.6}]),
          'SIS': A('SIS', 'stand_smile', 'calm', at=(78.0, 29.0), look='HOST', act=[{'t': 0.2, 'walk': [list(POS['SIS'])], 'dur': 2.6}]),
          'MIK': A('MIK', 'stand_smile', 'joy', at=(90.0, 30.0), look='HOST', props=GOLD,
                   act=[{'t': 0.1, 'walk': [list(POS['MIK'])], 'dur': 2.6}])},
         wide('HOST', [96.0, 11.0, 66.0 + 0.0 - 50.0], [80.0, 4.0, 50.0], 52, move='push', amt=0.12),
         [('HOST', 'Attention, beach friends! The festival is not over yet!', 0.3)], gaze=False, establish=True)
steps(t + 0.2, 2.6, gain=-12)
cue(t + 0.1, 'note/trumpet', -10)
here('slide JJ', 'slide SIS', 'slide MIK', why='герои идут по песку к сцене')

# ---- x04-A «Рупор с песком» (in place of the second announcement)
# A2. the host lifts his megaphone to his mouth and takes a big breath
t = beat({'HOST': A('HOST', 'hold_item_forward', 'joy', look='JJ', dy=SY, props=MEGA, act=[{'t': 0.3, 'pose': 'hold_item_forward', 'lift': 0.2}, {'t': 1.2, 'face': 'shout'}])},
         host_lens(side=-15), dur=2.0, gaze=False, fx=[fx('sweat', 'HOST', 0.6)])
cue(t + 0.5, 'note/flute', -12)
quiet()

# A3. low: out of the megaphone comes not a voice but a jet of sand, right at the lens
H = POS['HOST']
MOUTH = [H[0], SY + 4.6, H[1] - 1.6]
t = beat({'HOST': A('HOST', 'hold_item_forward', 'surprise', look='JJ', dy=SY, props=MEGA)},
         wide('HOST', [H[0] + 1.0, SY + 2.6, H[1] - 6.0], [H[0], SY + 4.2, H[1]], 42), dur=1.5, gaze=False,
         props=[prop('heap', MOUTH, to=[H[0] + 1.0, SY + 2.8, H[1] - 5.6], tm=0.2 + 0.25 * k, dur=0.4, scale=0.06, spin=180, t0=0.2 + 0.25 * k, t1=0.6 + 0.25 * k) for k in range(4)],
         fx=[fx('crumbs', 'HOST', 0.2, tex='sand'), fx('crumbs', 'HOST', 0.6, tex='sand'), fx('dust', 'HOST', 0.4)])
cue(t + 0.2, 'block/sand/sand12', -2)
cue(t + 0.5, 'random/fizz', -8)
here('wall heap', 'ground heap', 'hand HOST', why='из рупора летит струя песка прямо в объектив')
quiet()

# A4. the sand rains on the three: JJ and the sister shield their heads, Mikey catches it in his mouth and chews
t = beat({'JJ': A('JJ', 'scared_hands_up', 'surprise', look='HOST', act=busy('scared_hands_up', 'hands_up_small', 0.0, 2.0, 0.6)),
          'SIS': A('SIS', 'scared_hands_up', 'anger', look='HOST', act=busy('hands_up_small', 'scared_hands_up', 0.1, 2.0, 0.6)),
          'MIK': A('MIK', 'look_up', 'joy', look='HOST', props=GOLD, act=[{'t': 0.6, 'pose': 'eat_bite'}, {'t': 0.8, 'pose': 'stand_smile'}, {'t': 1.3, 'pose': 'eat_bite'}, {'t': 1.5, 'pose': 'stand_smile'}])},
         # (the sheet 26.11: from behind the three Mikey stood his back to the lens and his gag, the sand caught in his
         # mouth, was not seen: the reverse shot from the host's side, the three look up at him and at the lens)
         wide('SIS', [81.0, 6.6, 52.5], [81.0, 3.2, 43.4], 52), dur=2.0, gaze=False,
         fx=[fx('crumbs', 'JJ', 0.1, tex='sand'), fx('crumbs', 'SIS', 0.2, tex='sand'), fx('crumbs', 'MIK', 0.3, tex='sand'), fx('eat', 'MIK', 0.6), fx('eat', 'MIK', 1.3)])
cue(t + 0.1, 'block/sand/sand4', -6)
cue(t + 0.6, 'random/eat2', -6)
KEEP_LENS.add(len(S['shots']))   # (the reverse shot stands in front of the stage, nobody between it and the three)
quiet()

# A5. he turns the megaphone over and shakes it: a little heap of sand pours out, a ball plops on top. A shrug; he points to the prize
FEET = [H[0] - 0.6, SY, H[1] - 1.4]
t = beat({'HOST': A('HOST', 'hold_item_forward', 'surprise', look='JJ', dy=SY, props=MEGA,
                    act=busy('hold_item_forward', 'push_hands', 0.0, 1.4, 0.25) + [{'t': 1.5, 'pose': 'shrug', 'face': 'calm'}, {'t': 2.1, 'pose': 'point_right', 'face': 'joy'}])},
         host_lens(side=15, d=11.0), dur=2.5, gaze=False,
         props=[prop('heap', [FEET[0], FEET[1] - 0.6, FEET[2]], to=FEET, tm=0.1, dur=1.2, scale=0.08),
                # (the coordinator, 26.11: a throw by the engine, ADR 0018): the ball drops out of the megaphone in his hand onto the sand
                {'kind': 'ball', 'at': [FEET[0], SY + 4.4, FEET[2]], 'from': 'HOST', 'to': [FEET[0], SY + 0.25, FEET[2]], 'tm': 1.2, 'dur': 0.35, 'arc': 0.4, 'spin': 200, 'scale': 0.2, 't0': 1.2}],
         fx=[fx('crumbs', 'HOST', 0.2, tex='sand'), fx('crumbs', 'HOST', 0.7, tex='sand')])
cue(t + 0.2, 'block/sand/sand13', -6)
cue(t + 1.5, 'random/pop', -6)
here('wall heap', 'wall ball', 'ground heap', 'wall HOST', why='из рупора высыпается горка песка, сверху падает мячик')
quiet()

# 3. the prize: the festival chest of emeralds, sparkling
t = beat({'HOST': A('HOST', 'point_right', 'joy', look=(75.0, 55.0), dy=SY, act=busy('point_right', 'open_palms_explain', 0.0, 4.0, 0.8))},
         wide('HOST', [77.0, SY + 4.6, 45.5], [78.0, SY + 2.4, 56.0], 40),
         [('HOST', 'The winner gets the festival chest of emeralds!', 0.2)],
         fx=[fx('sparkles', 'HOST', 0.4), fx('sparkles', 'HOST', 1.6)])
cue(t + 0.4, 'random/levelup', -14)

# 4. (its line is cut: action-x.md x04 №1) JJ jumps with both fists up and grabs his sister's hand; she pulls it free
# and crosses her arms
t = beat({'JJ': A('JJ', 'hands_up_small', 'joy', look='SIS', act=[{'t': 0.1, 'pose': 'jump_joy', 'lift': 0.7, 'dur': 0.45}, {'t': 0.6, 'pose': 'hold_out_r'}]),
          'SIS': A('SIS', 'stand_smile', 'calm', look='JJ', act=[{'t': 0.75, 'pose': 'pull_back', 'face': 'anger'}, {'t': 1.05, 'pose': 'arms_crossed'}]),
          'MIK': A('MIK', 'stand_smile', 'joy', look='JJ', props=GOLD)},
         two('JJ', 'SIS', lean=0.15), [], gaze=False, dur=1.6, fx=[fx('sparkles', 'JJ', 0.2)])
cue(t + 0.1, 'entity/player/attack/sweep1', -10)
cue(t + 0.75, 'step/cloth3', -8)
here('ground JJ', 'slide SIS', why='JJ подпрыгивает от радости, сестра выдёргивает руку')

# 5. the sister: this time *I* win something
talk('SIS', 'This time I win something. Everybody only cheers for YOU, JJ.', 'JJ', 'arms_crossed_annoyed', 'sad', alt='hands_on_hips',
     others={'JJ': ('stand_smile', 'surprise')}, fx_=[fx('sweat', 'SIS', 0.6)])

# ---- x04-B «Разминка сестры» (in place of the argument «you won the castle contest»)
SP = POS['SIS']
SW = (SP[0] + 2.0, SP[1] - 1.5)              # she steps aside to warm up
# B1. she steps aside and stretches: left, right, hands locked over her head
t = beat({'SIS': A('SIS', 'arms_up', 'smug', at=SW, look='JJ', act=[{'t': 0.0, 'turn': -25, 'dur': 0.5}, {'t': 0.6, 'turn': 50, 'dur': 0.6}, {'t': 1.3, 'turn': -25, 'dur': 0.4}, {'t': 1.4, 'pose': 'hands_on_hips'}])},
         lens('SIS', 'JJ', d=8.5, side=40, at=SW), dur=2.0, gaze=False)
for k in (0.1, 0.7, 1.3):
    cue(t + k, 'note/harp', -10)
here('hand SIS', why='сестра потягивается, руки в замок над головой (по сценарию)')
quiet()

# B2. JJ and Mikey trade a look; Mikey taps his temple, JJ giggles
t = beat({'JJ': A('JJ', 'laugh_bend', 'laugh', look='MIK', act=busy('laugh_bend', 'stand_smile', 0.3, 2.0, 0.5)),
          'MIK': A('MIK', 'thinking_chin', 'smug', look='JJ', props=GOLD, act=busy('thinking_chin', 'head_tilt_curious', 0.0, 2.0, 0.5))},
         two('MIK', 'JJ', lean=0.1), dur=2.0, gaze=False)
cue(t + 0.4, 'mob/turtle/idle1', -14)
here('hand MIK', why='Майки крутит пальцем у виска')
quiet()

# B3. shadow boxing: two quick punches, a jump with a full turn
t = beat({'SIS': A('SIS', 'punch_r', 'anger', at=SW, look='JJ', act=[{'t': 0.2, 'pose': 'wind_up_r'}, {'t': 0.4, 'pose': 'punch_r', 'move': [0.0, -0.4], 'dur': 0.2}, {'t': 0.7, 'pose': 'kick_front'}, {'t': 0.95, 'pose': 'push_hands', 'move': [0.0, -0.4], 'dur': 0.2},
                                                                   {'t': 1.3, 'pose': 'jump_joy', 'lift': 1.0, 'dur': 0.6}, {'t': 1.3, 'turn': 360, 'dur': 0.6}, {'t': 2.0, 'pose': 'proud_hands_hips'}])},
         lens('SIS', 'JJ', d=9.0, side=55, at=SW), dur=2.5, gaze=False, fx=[fx('crit', 'SIS', 0.45), fx('crit', 'SIS', 0.95), fx('land', 'SIS', 1.9)])
cue(t + 0.4, 'entity/player/attack/sweep3', -8)
cue(t + 0.9, 'entity/player/attack/sweep4', -8)
here('ground SIS', 'slide SIS', why='сестра прыгает с разворотом')
quiet()

# B4. low: she winds up and kicks a volleyball lying on the sand
BALL = [SW[0] - 1.2, 0.05, SW[1] - 1.2]   # (on the sand: at 0.45 it hung over it, the standard's float)
t = beat({'SIS': A('SIS', 'wind_up_r', 'anger', at=SW, look=(BALL[0], BALL[2]), act=[{'t': 0.6, 'pose': 'kick_front'}, {'t': 0.95, 'pose': 'proud_hands_hips', 'face': 'smug'}])},
         wide('SIS', [SW[0] - 4.5, 1.8, SW[1] - 3.8], [SW[0], 2.6, SW[1]], 48), dur=2.0, gaze=False,
         props=[prop('ball', BALL, to=[BALL[0] - 3.0, 9.0, BALL[2] + 16.0], tm=0.65, dur=0.8, arc=3.0, spin=400, scale=0.2)],
         fx=[fx('crit', 'SIS', 0.65), fx('dust', 'SIS', 0.65)])
cue(t + 0.65, 'random/bow', -6)
here('wall SIS', why='сестра бьёт ногой по мячу')
quiet()

# B5. the ball flies to the stage's arch, rings off it and comes down on JJ's forehead; JJ sits down
ARCH = [75.0, SY + 18.0, 64.0]
JP = POS['JJ']
t = beat({'JJ': A('JJ', 'laugh_bend', 'laugh', look='MIK', act=[{'t': 1.4, 'pose': 'flinch', 'face': 'dizzy'}, {'t': 1.6, 'pose': 'sit_dizzy'}]),
          'SIS': A('SIS', 'proud_hands_hips', 'smug', at=SW, look=(ARCH[0], ARCH[2]), act=[{'t': 1.5, 'pose': 'scared_hands_up', 'face': 'surprise'}])},
         wide('JJ', [JP[0] - 12.0, 9.0, JP[1] - 22.0], [JP[0] + 1.0, 6.0, JP[1] + 8.0], 56), dur=2.6, gaze=False,
         props=[prop('ball', [BALL[0] - 3.0, 9.0, BALL[2] + 16.0], to=ARCH, tm=0.0, dur=0.6, scale=0.2, spin=300, t1=0.6),
                prop('ball', ARCH, to=[JP[0], 5.4, JP[1]], tm=0.6, dur=0.8, arc=2.0, spin=300, scale=0.2, t0=0.6, t1=1.45),
                prop('ball', [JP[0], 5.4, JP[1]], to=[JP[0] - 2.5, 0.05, JP[1] - 2.0], tm=1.45, dur=0.5, arc=1.0, spin=200, scale=0.2, t0=1.45)],
         fx=[fx('crit', 'JJ', 1.45), fx('dizzy', 'JJ', 1.7)])
cue(t + 0.6, 'random/anvil_land', -18)
cue(t + 1.45, 'random/pop', -4)
cue(t + 1.65, 'damage/fallsmall', -6)
here('wall ball', 'ground JJ', 'wall JJ', 'slide JJ', why='мяч отскакивает от арки сцены и падает JJ на лоб, JJ садится')
quiet()

# B6. Mikey taps his temple no more: he hides his golden spade behind his back and takes a step back
MP = POS['MIK']
t = beat({'MIK': A('MIK', 'stand_worried', 'fear', look='SIS', props=[hold('spade_gold', scale=0.03, side='Left')], act=[{'t': 0.3, 'move': [1.2, 0.6], 'dur': 0.5}, {'t': 0.9, 'pose': 'stand_worried'}]),
          'JJ': A('JJ', 'sit_dizzy', 'dizzy', look='SIS')},
         lens('MIK', 'SIS', d=8.0, side=-50), dur=2.5, gaze=False, fx=[fx('sweat', 'MIK', 0.5)])
cue(t + 0.4, 'block/sand/sand5', -12)
here('ground JJ', why='JJ сидит на песке после удара мячом')
quiet()
POS['MIK'] = (MP[0] + 1.2, MP[1] + 0.6)

# 7. the sister, a fist: a prize of my own
talk('SIS', 'Just watch me, little brother!', 'JJ', 'proud_hands_hips', 'smug', alt='hands_on_hips',
     others={'JJ': A('JJ', 'sit_dizzy', 'dizzy', look='SIS', act=[{'t': 0.5, 'pose': 'stand_smile', 'lift': 0.3}])}, fx_=[fx('sparkles', 'SIS', 0.4)])
here('ground JJ', 'slide JJ', 'wall JJ', why='JJ поднимается с песка')

# 8. Mikey, his golden spade held up: shiny!
# (the standard's hand: held forward, the spade's blade stood 73% over his face: he holds it up high, a trophy)
t = talk('MIK', 'And I will play with my golden spade! Shiny!', 'JJ', 'hold_up_trophy', 'joy', alt='stand_smile',
         others={'JJ': ('stand_smile', 'laugh')}, fx_=[fx('sparkles', 'MIK', 0.3), fx('sparkles', 'MIK', 1.5)])
S['shots'][-1]['actors']['MIK']['props'] = GOLD
cue(t + 0.3, 'random/orb', -12)

# ---------------------------------------------------------------- before the beach hut: the disguise
POS.update(BOSS=(HUT[0] - 1.8, HUT[1]), P1=(HUT[0] + 1.8, HUT[1]))
prefer(lambda e: e[2])                       # the lens on the sea side, the huts behind the two

# 9. (#289, the owner 26.11: «слишком мало действий, больше раскадровок»): the huts; the boss kicks the sand in a rage,
# a cloud of it; then the other, close, scoops a handful and lets it run out of his fist: no more prizes
t = beat({'BOSS': A('BOSS', 'arms_crossed_annoyed', 'anger', look='P1', act=[{'t': 0.2, 'pose': 'kick_front'}, {'t': 0.6, 'pose': 'angry_fists'},
                                                                              {'t': 1.4, 'pose': 'kick_front'}, {'t': 1.8, 'pose': 'arms_crossed_annoyed'}]),
          'P1': A('P1', 'sad_slump', 'sad', look='BOSS', act=[{'t': 0.3, 'pose': 'flinch'}, {'t': 0.8, 'pose': 'sad_slump'}])},
         wide('BOSS', [HUT[0] + 5.0, 6.0, HUT[1] - 12.0], [HUT[0], 2.8, HUT[1] + 1.0], 48, move='push', amt=0.1),   # (the sheet: from 24 studs the kicks were specks)
         [('BOSS', 'They kicked us out of the contest...', 0.3)], gaze=False,
         fx=[fx('crumbs', 'BOSS', 0.25, tex='sand'), fx('dust', 'BOSS', 0.3), fx('crumbs', 'BOSS', 1.45, tex='sand'), fx('angry', 'BOSS', 0.5)])
cue(t + 0.3, 'mob/pillager/idle3', -12)
cue(t + 0.25, 'block/sand/sand5', -6)
cue(t + 1.45, 'block/sand/sand8', -6)
t = beat({'P1': A('P1', 'stand_neutral', 'sad', look='BOSS', act=[{'t': 0.1, 'dig': dig_spot('P1', 'BOSS', 1.2), 'dur': 0.6, 'every': 0.55},
                                                                  {'t': 0.8, 'pose': 'hold_out_r'}, {'t': 1.5, 'pose': 'sad_slump', 'face': 'sad'}]),
          'BOSS': A('BOSS', 'arms_crossed_annoyed', 'anger', look='P1')},
         lens('P1', 'BOSS', d=7.0, side=34), [('P1', 'No more prizes for us, boss.', 0.6)], gaze=False,
         fx=[fx('crumbs', 'P1', 1.0, tex='sand'), fx('crumbs', 'P1', 1.3, tex='sand')])

# 10. the boss gets an idea: villagers can still play
talk('BOSS', 'Villagers can still play the games. So... we will be villagers!', 'P1', 'point_side_happy', 'smug', alt='evil_rub_hands',
     others={'P1': ('head_tilt_curious', 'surprise')}, fx_=[fx('emote', 'BOSS', 0.2, icon='idea', dur=0.9)])
cue(S['T'] - 2.5, 'note/pling', -8)

# ---- x04-C «Походка жителя» (in place of «we are not villagers / we are NOW» and of the weather talk)
# C1. the boss tries it the simple way first: he gets into the barrel from x02 and walks off in it, helmet and legs out
BP = POS['BOSS']
BW = (BP[0] - 4.0, BP[1] - 1.0)
t = beat({'BOSS': A('BOSS', 'stand_smile', 'smug', look=BW, act=[{'t': 0.2, 'walk': [list(BW)], 'dur': 2.0}]),
          'P1': A('P1', 'stand_worried', 'worry', look='BOSS')},
         wide('BOSS', [HUT[0] - 2.0, 5.0, HUT[1] - 11.0], [HUT[0] - 2.5, 2.6, HUT[1]], 48), dur=2.5, gaze=False,
         props=[prop('barrel', [BP[0], 0.9, BP[1]], to=[BW[0], 0.9, BW[1]], tm=0.2, dur=2.0, scale=0.6)])
cue(t + 0.1, 'block/wooden_door/open1', -8)
steps(t + 0.2, 2.0, base='step/wood', gain=-12)
here('wall BOSS', 'wall barrel', 'sight BOSS', 'slide BOSS', 'hand BOSS', why='главарь идёт, надев на себя бочку')
quiet()
POS['BOSS'] = BW

# C2. the other slowly shakes his head: no
t = beat({'P1': A('P1', 'arms_crossed', 'calm', look='BOSS', act=[{'t': 0.1, 'pose': 'look_left'}, {'t': 0.5, 'pose': 'look_right'}, {'t': 0.9, 'pose': 'look_left'}, {'t': 1.2, 'pose': 'arms_crossed'}])},
         lens('P1', 'BOSS', d=7.6, side=40), dur=1.5, gaze=False)
cue(t + 0.3, 'mob/pillager/idle2', -14)
quiet()

# C3. the boss in the barrel trips, the barrel rolls away across the sand and throws him out flat
BR = (BW[0] - 5.0, BW[1] - 1.5)
t = beat({'BOSS': A('BOSS', 'stand_worried', 'surprise', look=BR, act=[{'t': 0.4, 'pose': 'fall_forward', 'face': 'dizzy', 'move': [-1.5, -0.4], 'dur': 0.4}]),
          'P1': A('P1', 'arms_crossed', 'calm', look='BOSS')},
         wide('BOSS', [BW[0] + 1.0, 5.0, BW[1] - 10.0], [BW[0] - 2.0, 1.8, BW[1]], 50), dur=2.0, gaze=False,
         props=[prop('barrel', [BW[0], 0.9, BW[1]], to=[BR[0], 0.6, BR[1]], tm=0.4, dur=1.2, spin=540, scale=0.6)],
         fx=[fx('dust', 'BOSS', 0.8), fx('dizzy', 'BOSS', 1.0)])
cue(t + 0.8, 'damage/fallsmall', -6)
cue(t + 1.0, 'block/wooden_door/close1', -10)
here('wall BOSS', 'wall barrel', 'ground BOSS', 'slide BOSS', why='главарь в бочке спотыкается, бочка укатывается')
quiet()
POS['BOSS'] = (HUT[0] - 1.8, HUT[1])          # (he gets up and comes back between the shots)

# 12. a spin and a puff of smoke round both of them
t = beat({'BOSS': A('BOSS', 'power_spread', 'smug', look='P1', act=[{'t': 0.1, 'turn': 340, 'dur': 0.7}, {'t': 0.9, 'pose': 'hands_up_small'}]),
          'P1': A('P1', 'power_spread', 'surprise', look='BOSS', act=[{'t': 0.15, 'turn': 20, 'dur': 0.7}, {'t': 0.9, 'pose': 'hands_up_small'}])},
         wide('BOSS', [HUT[0], 5.6, HUT[1] - 10.5], [HUT[0], 3.2, HUT[1]], 48),
         [('BOSS', 'Disguise... ON!', 0.1)], gaze=False, dur=2.4,
         # (the owner, #163: a richer change: the cloud builds in puffs, a flash, sparks, bits of the old clothes fly off)
         fx=[fx('poof', 'BOSS', 0.6), fx('poof', 'P1', 0.7), fx('poof', 'BOSS', 0.9), fx('poof', 'P1', 1.0), fx('flash', 'BOSS', 1.05),
             fx('crit', 'BOSS', 1.1), fx('crit', 'P1', 1.15), fx('runes', 'BOSS', 0.8, dur=1.2, color=[90, 90, 110]), fx('runes', 'P1', 0.85, dur=1.2, color=[90, 90, 110]),
             fx('sparkles', 'BOSS', 1.3), fx('sparkles', 'P1', 1.4), fx('poof', 'BOSS', 1.6), fx('poof', 'P1', 1.7)],
         props=[prop('pile', [HUT[0] - 2.4, 5.5, HUT[1] - 1.5], to=[HUT[0] - 5.0, 0.2, HUT[1] - 4.0], tm=1.1, dur=0.9, arc=2.5, spin=400, scale=0.12, t0=1.1),
                prop('pile', [HUT[0] + 2.4, 5.5, HUT[1] - 1.5], to=[HUT[0] + 5.5, 0.2, HUT[1] - 3.0], tm=1.15, dur=0.9, arc=2.5, spin=-400, scale=0.12, t0=1.15)])
cue(t + 0.6, 'random/fizz', -6)
cue(t + 0.9, 'entity/player/attack/sweep3', -8)
cue(t + 1.05, 'random/pop', -4)
cue(t + 1.3, 'random/levelup', -16)
here('slide BOSS', why='главарь крутится на месте')
here('wall pile', why='клочья старой одежды разлетаются в облаке')

# 12b. a pause in the thinning cloud: two villagers blink at each other, then a slow, shared grin
POS.update(V1=POS['BOSS'], V2=POS['P1'])
t = beat({'V1': A('V1', 'shocked_freeze', 'surprise', look='V2', act=[{'t': 0.5, 'face': 'closed'}, {'t': 0.65, 'face': 'surprise'}, {'t': 1.2, 'pose': 'evil_rub_hands', 'face': 'smug'}]),
          'V2': A('V2', 'shocked_freeze', 'surprise', look='V1', act=[{'t': 0.55, 'face': 'closed'}, {'t': 0.7, 'face': 'surprise'}, {'t': 1.3, 'pose': 'evil_rub_hands', 'face': 'smug'}])},
         two('V1', 'V2', d=8.0, lean=0.0), [], gaze=False, dur=2.0,
         fx=[fx('poof', 'V1', 0.0), fx('poof', 'V2', 0.1), fx('sparkles', 'V1', 1.2)])
cue(t + 0.5, 'random/click', -10)
cue(t + 1.2, 'mob/villager/haggle2', -10)

# C4. the smoke clears: two villagers. They look themselves over, feel their noses
POS.update(V1=POS['BOSS'], V2=POS['P1'])
t = beat({'V1': A('V1', 'look_down', 'surprise', look='V2', act=[{'t': 0.6, 'pose': 'head_tilt_curious'}, {'t': 1.2, 'pose': 'look_down'}]),
          'V2': A('V2', 'look_down', 'surprise', look='V1', act=[{'t': 0.5, 'pose': 'head_tilt_curious', 'face': 'joy'}, {'t': 1.3, 'pose': 'look_down'}])},
         wide('V1', [HUT[0], 5.0, HUT[1] - 9.5], [HUT[0], 3.4, HUT[1]], 46), dur=2.0, gaze=False,
         fx=[fx('poof', 'V1', 0.0), fx('poof', 'V2', 0.05)])
cue(t + 0.4, 'mob/villager/idle2', -8)
quiet()

# C5. the first «villager» tries a walk and walks like a bandit: crouched, sneaking, looking round
VW = (POS['V1'][0] - 5.0, POS['V1'][1] - 1.0)
t = beat({'V1': A('V1', 'sneak', 'smug', look=VW, act=[{'t': 0.1, 'walk': [list(VW)], 'dur': 2.0}, {'t': 2.15, 'pose': 'look_left'}])},
         wide('V1', [HUT[0] - 3.0, 4.6, HUT[1] - 10.0], [HUT[0] - 3.5, 2.6, HUT[1] - 0.5], 46), dur=2.5, gaze=False)
steps(t + 0.1, 2.0, gain=-14)
here('slide V1', why='житель крадётся на полусогнутых')
quiet()
POS['V1'] = VW

# C6. the second slaps the back of his head and shows how: arms folded, back straight
# (the engine's rule bodies, the coordinator 27.11: «двухголовый житель»: 2.0 apart, both leaning in, their heads were one):
# 2.7 apart, the slap a shove at the back of his head
POS['V2'] = (VW[0] + 2.7, VW[1] + 0.4)
t = beat({'V2': A('V2', 'push_hands', 'anger', look='V1', act=[{'t': 0.5, 'pose': 'arms_crossed', 'face': 'smug'}]),
          'V1': A('V1', 'sneak', 'surprise', look='V2', act=[{'t': 0.25, 'pose': 'flinch'}, {'t': 0.7, 'pose': 'stand_worried'}])},
         two('V2', 'V1', d=8.0, lean=0.15), dur=1.5, gaze=False, fx=[fx('crit', 'V1', 0.25)])
cue(t + 0.25, 'random/pop', -6)
quiet()

# C7. the model villager's walk: little steps, body rocking, nose forward («Hrrm» is the villager's own sound here)
VS = (POS['V2'][0] - 4.0, POS['V2'][1] - 1.0)
t = beat({'V2': A('V2', 'arms_crossed', 'smug', look=VS, act=[{'t': 0.1, 'walk': [list(VS)], 'dur': 2.2}] + shake(0.1, 2.2))},
         wide('V2', [POS['V2'][0] - 2.0, 4.6, POS['V2'][1] - 9.0], [POS['V2'][0] - 2.0, 3.0, POS['V2'][1]], 44), dur=2.5, gaze=False)
cue(t + 0.3, 'mob/villager/idle3', -6)
steps(t + 0.1, 2.2, n=9, gain=-14)
here('slide V2', why='житель семенит мелкими шажками')
quiet()
POS['V2'] = VS

# C8. now both walk in step, rocking together; the first overdoes it, rocking twice as hard
WE = (VS[0] - 6.0, VS[1])
t = beat({'V2': A('V2', 'arms_crossed', 'smug', look=WE, act=[{'t': 0.1, 'walk': [list(WE)], 'dur': 1.8}]),
          'V1': A('V1', 'arms_crossed', 'joy', at=(VS[0] + 0.5, VS[1] + 2.2), look=WE, act=[{'t': 0.1, 'walk': [[WE[0] + 0.5, WE[1] + 2.2]], 'dur': 1.8}] + [
              {'t': round(0.1 + 0.3 * k, 2), 'turn': 18 if k % 2 == 0 else -18, 'dur': 0.28} for k in range(6)])},
         wide('V2', [WE[0] + 3.0, 4.8, WE[1] - 11.0], [WE[0] + 3.0, 2.8, WE[1] + 1.0], 48), dur=2.0, gaze=False)
steps(t + 0.1, 1.8, n=6, gain=-12)
here('slide V1', 'slide V2', why='двое жителей идут в ногу')
quiet()
POS.update(V2=WE, V1=(WE[0] + 0.5, WE[1] + 2.2))

# 14. they snicker... in the bandits' voice
talk('V1', 'Nobody will ever know! Ha ha!', 'V2', 'evil_rub_hands', 'smug', alt='laugh_bend',
     more=[('V2', 'Quiet! Villagers do not laugh like bandits!')], others={'V2': ('stand_worried', 'worry')})
# (the sheet: villagers are taller than the talk's lens height: their heads went out of the top)
for _k in ('eye', 'look'):
    S['shots'][-1]['cam'][_k][1] += 0.9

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
here('slide V1', 'slide V2', why='переодетые разбойники идут к сцене')

# 16. the host: welcome, new friends!
POS['HOST'] = (83.0, 58.5)
host('Welcome, new friends! The more the merrier!', look='V1', pose='open_palms_explain', alt='wave_hi', side=20)
S['shots'][-1]['actors'].update({'V1': A('V1', 'stand_smile', 'joy', look='HOST'), 'V2': A('V2', 'stand_smile', 'joy', look='HOST')})

# 17. the sister narrows her eyes at them
talk('SIS', "New friends? I don't think so...", 'V1', 'head_tilt_curious', 'anger', alt='arms_crossed',
     others={'JJ': ('stand_smile', 'joy')}, fx_=[fx('emote', 'SIS', 0.2, icon='question', dur=1.0)])

# 18. JJ: what is it, sis? — nothing... yet
talk('JJ', 'What is it, sis?', 'SIS', 'head_tilt_curious', 'surprise', alt='stand_smile',
     more=[('SIS', 'Nothing... yet.')], others={'SIS': ('arms_crossed', 'anger')}, nosplit=True)   # (the sheet: the second angle showed her from behind; the side lens shows both)

for k, why in SILENT:
    accept(f'empty@{k}', why)
accept('silence', 'вставки действия без слов по сценарию x02-x04-action.md: тишину называет сценарий, под ней музыка и звуки игры')
accept('speech', 'вставки действия без слов по сценарию x02-x04-action.md (заказ координатора 25.11: добрать длину действием)')
accept('wpm', 'вставки действия без слов по сценарию x02-x04-action.md')
def calm_gestures():
    """no twitching between two poses as a stand-in for doing something (the owner, 25.11: «просто дёргается, а само
    действие никак не показано»; the engine's rule fidget): where a body of a shot only goes back and forth between
    two poses (a talker's gesture, a listener's), it keeps its first change and the rest goes; the body lives by its
    sway. A stroke of work (marked `work`) is left alone"""
    for sh in S['shots']:
        for a in sh['actors'].values():
            acts = a.get('act', [])
            pure = [x for x in acts if 'pose' in x and not x.get('work') and not (set(x) - {'t', 'pose', 'face'})]
            names = {x['pose'] for x in pure} | {a.get('pose')}
            if len(pure) >= 3 and len(names) <= 2:
                keep = sorted(pure, key=lambda x: x.get('t', 0))[:1]
                a['act'] = [x for x in acts if x not in pure or x in keep]


calm_gestures()
finish()
