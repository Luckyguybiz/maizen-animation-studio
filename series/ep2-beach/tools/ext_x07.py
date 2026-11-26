"""x07 «Игра 3: торт на скорость» (after x06): the cake-eating contest at the snack stand: Mikey against the second
«villager». Mikey eats like the wind; the first «villager» (the boss) sneaks behind him and swaps his last cake for a
cake of sand. Mikey bites into sand again («AGAIN?!»), the villager burps and wins: two to one for the villagers. The
sister sees a bucket of sand in the «villager's» hands, he laughs the boss's laugh: «That laugh... I KNOW that laugh!»
JJ: «The bandits?!»
"""
from ext_lib import *

part('x07')
SX, SZ = -165.0, 14.0                       # the seller behind the counter (as in x01)
CZ = SZ - 3.6                               # the counter's top row, where the cakes stand
POS.update(HOST=(SX, SZ), MIK=(SX + 3.6, 3.2), V2=(SX - 3.6, 3.2), JJ=(SX - 10.0, 1.0), SIS=(SX - 12.5, 0.0),
           V1=(SX + 8.5, 6.0))
prefer(lambda e: e[2])                      # the lens on the sea side of the stand, out from under its awning
HL = dict(d=12.0, fov=28, h=6.2, side=78)            # the host's lens: from far, past the counter
CK = 0.4


def cakes(xs, **kw):
    return [prop('cake', [SX + dx, 3.1, CZ], scale=CK, **kw) for dx in xs]


ROW = [-2.4, -1.2, 1.2, 2.4]                # the cakes left on the counter: two for each eater
SAND = prop('heap', [SX + 1.8, 2.6, CZ - 1.0], scale=0.1)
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


EAT = lambda t0, n, step=0.45: [x for k in range(n) for x in ({'t': round(t0 + k * step, 2), 'pose': 'eat_bite'}, {'t': round(t0 + k * step + 0.12, 2), 'pose': 'hold_item_forward'})]

# 1. wide: the stand, a row of cakes on the counter; the host behind it, the two eaters before it
t = beat({'HOST': A('HOST', 'open_palms_explain', 'joy', look='MIK', act=[{'t': 1.8, 'pose': 'point_side_happy'}]),
          'MIK': A('MIK', 'hands_up_small', 'love', look='HOST', act=[{'t': 0.6, 'pose': 'jump_joy', 'lift': 0.4, 'dur': 0.4}, {'t': 1.1, 'pose': 'hands_up_small'}]),
          'V2': A('V2', 'arms_crossed_smug', 'smug', look='HOST', act=busy('arms_crossed_smug', 'stand_smile', 0.1, 5.0, 0.9)),
          'JJ': A('JJ', 'stand_smile', 'joy', look='MIK'), 'SIS': A('SIS', 'stand_smile', 'joy', look='MIK')},
         wide('HOST', [SX - 4.0, 5.2, SZ - 34.0], [SX - 1.0, 3.6, SZ - 6.0], 46, move='push', amt=0.12),
         [('HOST', 'Game three! The cake-eating contest!', 0.3)], gaze=False, establish=True,
         props=cakes(ROW + [-3.6, 3.6]))
cue(t + 0.3, 'note/trumpet', -10)

# 2. the host: two cakes each, the first to finish wins
# (action-x #1: the rule is shown: the host sets two cakes before each eater and lifts his megaphone)
t = beat({'HOST': A('HOST', 'reach_table', 'joy', look='MIK', act=[{'t': 0.2, 'pose': 'reach_table'}, {'t': 0.6, 'pose': 'push_hands'}, {'t': 1.0, 'pose': 'hands_up_small'}]),
          'MIK': A('MIK', 'hands_up_small', 'love', look=(SX + 1.8, CZ)), 'V2': A('V2', 'arms_crossed_smug', 'smug', look=(SX - 1.8, CZ))},
         lens('HOST', 'V2', **HL), [], gaze=False, dur=1.5,
         props=cakes([-3.6, 3.6]) + cakes([-2.4, 2.4], t0=0.35) + cakes([-1.2, 1.2], t0=0.7))
for k in (0.35, 0.7):
    cue(t + k, 'random/pop', -8)
accept('wall HOST@2', 'ведущий ставит торты на прилавок')

# 3. Mikey: finally, a game I was born for
talk('MIK', 'Finally! A game I was BORN for!', 'V2', 'proud_chest_out', 'love', alt='hands_up_small',
     fx_=[fx('hearts', 'MIK', 0.3), fx('sparkles', 'MIK', 1.0)])

# 4. the second «villager»: a very hungry villager
t = talk('V2', 'Hrrm. I am a very... hungry... villager.', 'MIK', 'arms_crossed_smug', 'smug', alt='evil_rub_hands')
cue(t + 0.2, 'mob/villager/idle1', -12)

# 5. JJ cheers: eat like the wind
# (action-x #2: Mikey cracks his knuckles and opens his mouth wide)
t = beat({'MIK': A('MIK', 'evil_rub_hands', 'smug', look='V2', act=[{'t': 0.5, 'pose': 'hands_up_small', 'face': 'shout'}])},
         lens('MIK', 'V2', d=7.6, side=60), [], gaze=False, dur=1.0)
cue(t + 0.1, 'random/click', -6)
cue(t + 0.3, 'random/click', -6)

# 6. the host: ready... set... EAT!
t = talk('HOST', 'Ready... set... EAT!', 'V2', 'hands_up_small', 'joy', alt='stand_smile', **HL,
         props=cakes(ROW + [-3.6, 3.6]))
cue(S['T'] - 0.6, 'note/bell', -6)

# 7. Mikey: a blur of bites, crumbs flying
t = beat({'MIK': A('MIK', 'hold_item_forward', 'joy', look='V2', props=[hold('cake_item', scale=CK)], act=EAT(0.1, 5, 0.42))},
         lens('MIK', 'V2', d=7.6, side=88), [], gaze=False, dur=1.6,
         fx=[fx('eat', 'MIK', 0.1), fx('crumbs', 'MIK', 0.6, tex='sand'), fx('eat', 'MIK', 1.0), fx('eat', 'MIK', 1.8)],
         props=cakes([-2.4, -1.2, 2.4]))
for k in (0.1, 0.5, 0.9, 1.3):
    cue(t + k, f'random/eat{1 + int(k * 5) % 3}', -6)
# 7b. (action-x #5) the counter: Mikey's first cake is gone in a puff of crumbs
t = ins({'MIK': A('MIK', 'hold_item_forward', 'joy', look=(SX + 1.8, CZ), act=[{'t': 0.2, 'pose': 'eat_bite'}, {'t': 0.35, 'pose': 'hands_up_small'}])},
        lens('MIK', (SX + 1.8, CZ), d=7.0, side=45), [], gaze=False, dur=1.0,
        props=cakes([-2.4, -1.2]) + cakes([2.4], t1=0.35) + cakes([1.2]), fx=[fx('crumbs', 'MIK', 0.35, tex='sand'), fx('poof', 'MIK', 0.35)])
cue(t + 0.35, 'random/pop', -6)

# 8. the «villager» chews and chews, slowly
t = beat({'V2': A('V2', 'hold_item_forward', 'worry', look='MIK', props=[hold('cake_item', scale=CK)], act=EAT(0.3, 2, 1.1))},
         lens('V2', 'MIK', d=7.6, side=-70), [('V2', 'Mmm... chew... chew... so... much... cake...', 0.2)],
         fx=[fx('eat', 'V2', 0.3), fx('sweat', 'V2', 1.2)], props=cakes([-2.4, -1.2, 2.4]))
cue(t + 0.3, 'random/eat2', -8)
cue(t + 1.4, 'random/eat3', -8)

# 9. Mikey, empty hands up: one! and he grabs the next one
t = beat({'MIK': A('MIK', 'hands_up_small', 'joy', look='JJ', act=[{'t': 0.9, 'pose': 'reach_table'}, {'t': 1.4, 'pose': 'hold_item_forward'}])},
         lens('MIK', 'JJ', d=7.6, side=-56), [('MIK', 'ONE! Next!', 0.1)], dur=2.0,
         props=cakes([-2.4, -1.2, 1.2], t1=1.4) + cakes([-2.4, -1.2], t0=1.4) + [SAND] * 0)
S['shots'][-1]['actors']['MIK']['props'] = [hold('cake_item', scale=CK, t0=1.4)]
cue(t + 0.1, 'random/orb', -10)

# 10. the sister: wow, look at him go!
# (action-x #7: no words: their heads follow Mikey's hands, JJ counts on his fingers)
t = beat({'SIS': A('SIS', 'look_left', 'surprise', look='MIK', act=[{'t': 0.4, 'pose': 'look_right'}, {'t': 0.8, 'pose': 'look_left'}, {'t': 1.2, 'pose': 'look_right'}]),
          'JJ': A('JJ', 'look_right', 'joy', look='MIK', act=[{'t': 0.3, 'pose': 'hold_out_r'}, {'t': 0.7, 'pose': 'open_palms_explain'}, {'t': 1.1, 'pose': 'hold_out_r'}])},
         two('SIS', 'JJ', lean=0.1, flip=True), [], gaze=False, dur=1.5)
for k in (0.2, 0.6, 1.0, 1.4):
    cue(t + k, f'random/eat{1 + int(k * 5) % 3}', -14)

# 11. behind Mikey's back: the first «villager» sneaks up with a bucket and a lump of sand
t = beat({'V1': A('V1', 'sneak', 'smug', at=(SX + 13.0, 6.5), look='MIK', props=[hold('heap', scale=0.1)],
                  act=[{'t': 0.0, 'walk': [list(POS['V1'])], 'dur': 1.6}, {'t': 1.7, 'pose': 'hold_item_forward'}]),
          'MIK': A('MIK', 'hold_item_forward', 'joy', look='V2', props=[hold('cake_item', scale=CK)], act=EAT(0.2, 4, 0.5))},
         wide('V1', [SX + 12.0, 4.8, -5.0], [SX + 7.0, 3.0, 5.0], 46),
         [('MIK', 'So good... more cake... more!', 0.3)],
         props=cakes([-2.4, -1.2]), fx=[fx('eat', 'MIK', 0.2), fx('eat', 'MIK', 1.2)])
steps(t, 1.6, gain=-16)
accept('slide V1@11', 'житель крадётся за спиной у Майки')

# 12. close on the counter: the hand sets the lump of sand where Mikey's next cake would be
# (#284, #285, the owner 26.11: «ничего не происходит, просто стоят», «нет анимации, как ставят торт с песком»): he
# looks over his shoulder, his hand with the lump of sand goes over the counter and sets it down where Mikey's next
# cake would be; he pats it into shape, wipes his hands and rubs them
POS['V1'] = (SX + 5.0, 7.2)
SPOT = [SX + 1.8, 3.0, CZ - 1.0]
t = beat({'V1': A('V1', 'hold_item_forward', 'smug', look=(SPOT[0], SPOT[2]), props=[hold('heap', scale=0.1, t1=0.75)],
                  act=[{'t': 0.0, 'pose': 'look_over_shoulder'}, {'t': 0.3, 'reach': SPOT, 'dur': 0.45},
                       {'t': 0.85, 'reach': [SPOT[0], 3.3, SPOT[2]], 'dur': 0.25}, {'t': 1.15, 'reach': [SPOT[0], 3.2, SPOT[2]], 'dur': 0.25},
                       {'t': 1.5, 'pose': 'evil_rub_hands'}])},
         lens('V1', (SPOT[0], SPOT[2]), d=9.5, side=75, fov=44),   # (sheet check: from in front his head and his reaching arm came at the lens; from the side the hand goes across the counter)
         [('V1', 'A special cake for you, turtle. Enjoy!', 0.4)], gaze=False,
         props=cakes([-2.4, -1.2]) + [dict(SAND, t0=0.75)], fx=[fx('crumbs', 'V1', 0.8, tex='sand'), fx('crumbs', 'V1', 1.2, tex='sand')])
cue(t + 0.75, 'block/sand/sand5', -8)
cue(t + 1.15, 'block/sand/sand9', -10)
cue(t + 0.3, 'mob/pillager/idle3', -14)
accept('wall V1@12', 'житель тянется через прилавок')

# 13. Mikey, eyes shut with joy, grabs the «cake» without looking: last one!
t = beat({'MIK': A('MIK', 'reach_table', 'closed', look='HOST', act=[{'t': 0.3, 'pose': 'hold_item_forward', 'face': 'joy'}, {'t': 1.1, 'pose': 'eat_bite'}, {'t': 1.25, 'pose': 'hold_item_forward', 'face': 'surprise'}])},
         lens('MIK', 'HOST', d=7.6, side=-60), [('MIK', 'Last one! Om n-', 0.2)], dur=1.9,
         props=cakes([-2.4, -1.2]) + [dict(SAND, t1=0.3)])
S['shots'][-1]['actors']['MIK']['props'] = [hold('heap', scale=0.1, t0=0.3)]
cue(t + 1.1, 'block/sand/sand13', 0)
# 13b. (action-x #10) he chews slower and slower, his eyes cross, sand trickles from the corner of his mouth
t = ins({'MIK': A('MIK', 'hold_item_forward', 'surprise', look='V2', props=[hold('heap', scale=0.1)],
                  act=[{'t': 0.0, 'pose': 'eat_bite'}, {'t': 0.2, 'pose': 'hold_item_forward'}, {'t': 0.7, 'pose': 'eat_bite', 'face': 'dizzy'}, {'t': 1.0, 'pose': 'shocked_freeze'}])},
        lens('MIK', 'V2', d=7.6, side=70), [], gaze=False, dur=1.5,
        fx=[fx('crumbs', 'MIK', 0.3, tex='sand'), fx('crumbs', 'MIK', 0.9, tex='sand'), fx('dizzy', 'MIK', 1.0)])
cue(t + 0.1, 'block/sand/sand4', -8)
cue(t + 0.7, 'block/sand/sand6', -10)

# 14. ...crunch. Pfft! PFFT! sand! AGAIN?!
t = beat({'MIK': A('MIK', 'shocked_freeze', 'dizzy', look='V2', act=[{'t': 0.4, 'pose': 'angry_fists', 'face': 'shout'}] + shake(0.0, 2.6, 2.5))},
         lens('MIK', 'V2', d=7.6, side=60), [('MIK', 'Ugh! Sand! AGAIN?!', 0.2)],
         fx=[fx('crumbs', 'MIK', 0.2, tex='sand'), fx('crumbs', 'MIK', 0.8, tex='sand'), fx('dizzy', 'MIK', 1.2)],
         props=cakes([-2.4, -1.2]))
cue(t + 0.2, 'block/sand/sand14', -4)
cue(t + 0.8, 'block/sand/sand15', -4)

# 15. the second «villager» swallows the last bite: done! burp!
t = beat({'V2': A('V2', 'hold_item_forward', 'joy', look='HOST', act=[{'t': 0.1, 'pose': 'eat_bite'}, {'t': 0.3, 'pose': 'hands_up_small', 'face': 'joy'}, {'t': 1.3, 'pose': 'proud_hands_hips'}])},
         lens('V2', 'HOST', d=7.6, side=60), [('V2', 'Done! I win!', 0.4)], dur=2.0,
         fx=[fx('sparkles', 'V2', 0.4)])
cue(t + 1.0, 'random/burp', -2)

# 16. the host: the villager wins! two to one
t = talk('HOST', 'The villager wins! Point for the villagers! Two to one!', 'V2', 'point_side_happy', 'joy', alt='open_palms_explain', **HL)
cue(t + 0.5, 'mob/villager/yes1', -12)

# 17. Mikey sits down in the sand and cries: my mouth is a beach
POS['MIK'] = (SX + 4.0, 2.2)
talk('MIK', 'My mouth... is a BEACH...', 'JJ', 'sit_dizzy', 'cry', alt='sit_relaxed', side=-56,
     fx_=[fx('tears', 'MIK', 0.2, dur=2.0)])
accept('ground MIK@17', 'Майки сидит на песке и плачет')

# 18. JJ: hey! that was no cake!
# (action-x #11: JJ points at the sand cake, then at the «villager»; the «villager» looks at the sky and whistles)
t = beat({'JJ': A('JJ', 'angry_shout_point', 'anger', look=(SX + 1.8, CZ), act=[{'t': 0.6, 'pose': 'angry_fists'}, {'t': 0.9, 'pose': 'angry_shout_point'}]),
          'V2': A('V2', 'look_up', 'smug', look='JJ', act=[{'t': 0.8, 'pose': 'arms_crossed_smug'}])},
         two('JJ', 'V2', lean=0.2, flip=True), [], gaze=False, dur=1.5, fx=[fx('angry', 'JJ', 0.3)])
cue(t + 0.8, 'note/flute', -10)
cue(t + 1.1, 'note/flute', -10)

# 19. the sister looks past them: the first «villager», bucket of sand in his hands
talk('SIS', 'Wait... why does THAT villager have a bucket of sand?', 'V1', 'point_side_happy', 'worry', alt='head_tilt_curious',
     side=-56, fx_=[fx('emote', 'SIS', 0.4, icon='question', dur=1.0)])

# 20. the «villager» hides the bucket behind his back and laughs: the boss's own laugh
t = beat({'V1': A('V1', 'arms_crossed_smug', 'laugh', look='SIS', props=[hold('bucket', scale=0.35, side='Left', t1=0.5)],
                  act=[{'t': 0.5, 'pose': 'laugh_bend'}, {'t': 1.6, 'pose': 'shocked_freeze', 'face': 'fear'}, {'t': 2.1, 'pose': 'arms_crossed_smug', 'face': 'smug'}])},
         wide('V1', [POS['V1'][0] - 2.5, 5.0, POS['V1'][1] - 8.5], [POS['V1'][0], 4.0, POS['V1'][1]], 42), [('V1', 'Hehehe! I mean... hrrm. La la la...', 0.3)], fx=[fx('sweat', 'V1', 1.7)])
cue(t + 0.3, 'mob/pillager/celebrate1', -10)

# 21. the sister's eyes go narrow: that laugh... I KNOW that laugh!
t = talk('SIS', 'That laugh... I KNOW that laugh!', 'V1', 'arms_crossed_annoyed', 'anger', alt='angry_fists',
         fx_=[fx('angry', 'SIS', 0.3), fx('angry', 'SIS', 1.5)], d=7.0)
cue(t + 0.2, 'note/bass', -6)

# 22. JJ, the penny drops: the bandits?!
# (the sheet check 26.11: the lens on JJ turned to his sister showed the back of her head): both turn to the
# «villager» they have just seen through, side by side, their faces to the lens
t = talk('JJ', 'The... the bandits?!', 'V1', 'shocked_freeze', 'surprise', alt='jolt_startle', side=-34,
         act=[{'t': 0.1, 'pose': 'jolt_startle', 'lift': 0.3}, {'t': 0.6, 'pose': 'shocked_freeze'}],
         others={'SIS': A('SIS', 'angry_fists', 'anger', look='V1')},
         fx_=[fx('emote', 'JJ', 0.1, icon='exclaim', dur=1.0)], dur=2.2)
S['shots'][-1]['cam'].update(punch=0.3, punch_t=0.1)
cue(t + 0.1, 'note/bassattack', -4)
import re as _re
for a in S['accept']:
    m = _re.match(r'^(.*)@(\d+)$', a['gap'])
    if m:
        a['gap'] = f"{m.group(1)}@{old(int(m.group(2)))}"
for g, why in NEWACC:
    accept(g, why)
finish()
