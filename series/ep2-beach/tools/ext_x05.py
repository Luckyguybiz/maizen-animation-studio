"""x05 «Игра 1: клад» (after x04): the first beach game. The host has buried a chest on the open sand between the
pier and the field; everyone digs with a spade, heaps of sand growing. The «villager» boss sends his mate after the
sister (she is smart). Mikey digs so fast with his golden spade that he sinks into his hole and gets stuck; JJ pulls him
out. The sister's spade hits something: the chest comes up. Point for her team. She is proud; JJ: «best digger»; the
fake villager growls in the boss's voice and covers it up. Score: JJ's team 1, the new friends 0.
"""
from ext_lib import *

part('x05')
POS.update(HOST=(2.0, 26.0), JJ=(-5.5, 8.0), SIS=(0.5, 12.5), MIK=(7.0, 5.5), V1=(5.5, 17.0), V2=(9.0, 14.5))
CHEST = (0.5, 9.0)                            # where the host buried the chest: before the sister
HEAP_AT = {'JJ': (-9.0, 6.0), 'SIS': (-3.2, 15.0), 'MIK': (10.5, 4.0), 'V1': (3.0, 20.0), 'V2': (14.0, 17.0)}
SP, GOLD = hold('spade', scale=0.03), hold('spade_gold', scale=0.03)
SPADES = {'JJ': SP, 'SIS': SP, 'MIK': GOLD, 'V1': SP, 'V2': SP, 'HOST': SP}


def heap_at(who, t0=None, grow=None, s=0.28):
    """the heap of sand a digger throws up beside him (rising while he digs from t0, for `grow` seconds)"""
    cx, cz = HEAP_AT[who]
    at = [cx, 0, cz]                         # a heap stands on its middle
    if t0 is None:
        return prop('heap', at, scale=s)
    return prop('heap', [at[0], -1.8, at[2]], to=at, tm=t0, dur=grow, scale=s, ease='out')


def armed(acts):
    """everyone with his spade in his hand"""
    for w, a in acts.items():
        if w in SPADES and 'props' not in a:
            a['props'] = [dict(SPADES[w])]
    return acts


DIG = lambda d0=0.0: busy('dig', 'look_down', d0, 8.0, 0.4)
MEGA = [hold('megaphone', scale=0.3)]


def strokes(who, t0, t1, step=0.55, deep='dig', up='hold_item_forward'):
    """a digger at work (the owner, 25.11: «если персонаж что-то делает, он должен это делать»): the spade goes into
    the sand (deep), comes up with sand (up), sand flies off it, a sound of the sand at every stroke; the strokes differ
    a little in their beat"""
    acts, fxs, sounds, t, k = [], [], [], t0, 0
    while t < t1 - 0.2:
        acts += [{'t': round(t, 2), 'pose': deep, 'work': True}, {'t': round(t + step * 0.5, 2), 'pose': up, 'lift': 0.05, 'dur': 0.2, 'work': True}]
        fxs.append(fx('crumbs', who, round(t + step * 0.5, 2), tex='sand'))
        sounds.append(round(t + step * 0.45, 2))
        t += step * (1.0 + 0.15 * ((k % 3) - 1))
        k += 1
    return acts, fxs, sounds


def sand_cues(t, times, gain=-8):
    for k, x in enumerate(times):
        cue(t + x, f'block/sand/sand{1 + (5 * k) % 21}', gain)

# 1. wide: the open sand by the pier; the host with a spade, everyone in a row before him (establishing)
t = beat(armed({'HOST': A('HOST', 'point_forward', 'joy', look='SIS', act=busy('point_forward', 'open_palms_explain', 0.0, 5.0, 0.7)),
                'JJ': A('JJ', 'stand_smile', 'joy', look='HOST'), 'SIS': A('SIS', 'stand_smile', 'joy', look='HOST'),
                'MIK': A('MIK', 'stand_smile', 'joy', look='HOST'), 'V1': A('V1', 'stand_smile', 'smug', look='HOST'), 'V2': A('V2', 'stand_smile', 'smug', look='HOST')}),
         wide('HOST', [-16.0, 11.0, -14.0], [2.0, 2.0, 14.0], 54, move='push', amt=0.1),
         [('HOST', 'Game one! I buried a treasure chest somewhere right here!', 0.3)], gaze=False, establish=True)
cue(t + 0.2, 'note/trumpet', -10)

# 1b. the score board (action-x.md x05 №1, in place of the cut rules): the host plants the board on its posts and
# knocks on it with his megaphone; its plate reads the score
BOARD = prop('sign', [POS['HOST'][0] + 6.5, 0, POS['HOST'][1] + 0.5], scale=0.45, yaw=180)
HB = (POS['HOST'][0] + 4.0, POS['HOST'][1] - 0.5)
t = beat({'HOST': A('HOST', 'reach_table', 'joy', at=HB, look=(HB[0] + 3, HB[1] + 1), props=MEGA,
                    act=[{'t': 0.7, 'pose': 'push_hands'}, {'t': 0.95, 'pose': 'hold_item_forward'}, {'t': 1.2, 'pose': 'push_hands'}, {'t': 1.45, 'pose': 'point_side_happy'}])},
         wide('HOST', [HB[0] + 1.0, 5.0, HB[1] - 11.0], [HB[0] + 1.5, 3.0, HB[1] + 1.0], 46), [], gaze=False, dur=2.2,
         props=[prop('sign', [POS['HOST'][0] + 6.5, 4.0, POS['HOST'][1] + 0.5], to=[POS['HOST'][0] + 6.5, 0, POS['HOST'][1] + 0.5], tm=0.1, dur=0.5, scale=0.45, yaw=180)],
         fx=[fx('dust', 'HOST', 0.6)])
cue(t + 0.6, 'block/sand/sand10', -6)
cue(t + 0.75, 'random/click', -4)
cue(t + 1.25, 'random/click', -4)
S['captions'].append({'t0': round(t + 0.8, 2), 't1': round(t + 2.2, 2), 'text': 'KIDS 0 : 0 NEIGHBORS', 'color': '#ffd75f'})
accept('wall sign@{}'.format(len(S['shots'])), 'ведущий ставит табло на песок')
accept('wall HOST@{}'.format(len(S['shots'])), 'ведущий стучит рупором по табло')

# 2. the host: dig it up! go!
t = talk('HOST', 'Grab a spade and dig it up! Ready... GO!', 'JJ', 'open_palms_explain', 'joy', alt='point_side_happy',
         others={'SIS': ('stand_smile', 'joy')})
armed(S['shots'][-1]['actors'])
cue(S['T'] - 0.8, 'note/didgeridoo', -4)

# 3. (action-x.md x05 №2) at the host's megaphone down, all drive their spades into the sand at once; the sister:
# dig fast, JJ
ALL = ('JJ', 'SIS', 'MIK', 'V1', 'V2')
acts3, fx3, snd3 = {}, [], []
for k, w in enumerate(ALL):
    a_, f_, s_ = strokes(w, 0.3 + 0.05 * k, 3.0, step=0.6)
    acts3[w] = A(w, 'hold_item_forward', 'joy' if w in ('JJ', 'SIS', 'MIK') else 'smug', look=CHEST if w != 'MIK' else 'SIS', act=a_)
    fx3 += f_
    snd3 += s_[:2]
t = beat(armed(acts3), wide('SIS', [-6.0, 7.0, -6.0], [2.0, 1.5, 10.0], 52), [('SIS', 'Dig fast, JJ! Faster!', 1.2)], gaze=False, dur=3.0,
         props=[heap_at(w, 0.4, 2.6) for w in ALL], fx=fx3)
sand_cues(t, sorted(snd3)[:8], -8)
accept(f'wall heap@{len(S["shots"])}', 'кучи песка растут у копающих')

# 4. from above: everyone digs, stroke by stroke, the heaps of sand growing beside each digger
acts4, fx4, snd4 = {}, [], []
for k, w in enumerate(ALL):
    a_, f_, s_ = strokes(w, 0.1 * k, 2.6, step=0.5 + 0.05 * k)
    acts4[w] = A(w, 'dig', 'joy' if w in ('JJ', 'SIS', 'MIK') else 'smug', look=CHEST if w != 'MIK' else (7.0, 2.0), act=a_)
    fx4 += f_
    snd4 += s_
t = beat(armed(acts4), wide('MIK', [2.0, 22.0, -10.0], [2.0, 0.0, 11.0], 56), [], gaze=False, dur=2.6,
         props=[heap_at(w, 0.2, 2.6) for w in ALL], fx=fx4)
sand_cues(t, sorted(snd4)[::2], -10)
accept(f'wall heap@{len(S["shots"])}', 'кучи песка растут у копающих')
HEAPS = [heap_at(w) for w in ALL]

# 4b. (№3) close: Mikey's golden spade a blur, sand flying in a fan
a_, f_, s_ = strokes('MIK', 0.0, 1.2, step=0.22)
t = beat({'MIK': A('MIK', 'dig', 'joy', look=(POS['MIK'][0], POS['MIK'][1] - 3), props=[dict(GOLD)], act=a_)},
         lens('MIK', (POS['MIK'][0], POS['MIK'][1] - 3), d=7.0, side=60, h=4.0, lh=3.0), [], gaze=False, dur=1.2,
         props=[heap_at('MIK')], fx=f_ + [fx('sparkles', 'MIK', 0.4)])
sand_cues(t, s_, -6)

# 4c. (№4) JJ pulls a ball out of his hole, shrugs, tosses it over his shoulder
JB = POS['JJ']
t = beat({'JJ': A('JJ', 'dig', 'joy', look=CHEST, act=[{'t': 0.3, 'pose': 'hold_item_forward'}, {'t': 0.65, 'pose': 'shrug', 'face': 'calm'}, {'t': 0.9, 'pose': 'point_side_happy'}])},
         lens('JJ', CHEST, d=7.6, side=55), [], gaze=False, dur=1.4, props=[heap_at('JJ'),
         prop('ball', [JB[0] + 1.6, 0.2, JB[1] - 1.2], to=[JB[0] + 1.6, 2.2, JB[1] - 1.0], tm=0.2, dur=0.4, scale=0.3, t1=0.9),
         prop('ball', [JB[0] + 1.6, 2.2, JB[1] - 1.0], to=[JB[0] + 7.0, 0.3, JB[1] - 3.0], tm=0.9, dur=0.5, arc=1.0, scale=0.3, t0=0.9)],
         fx=[fx('crumbs', 'JJ', 0.2, tex='sand')])
cue(t + 0.3, 'random/pop', -6)
cue(t + 0.95, 'entity/player/attack/sweep1', -10)
accept('wall ball@{}'.format(len(S['shots'])), 'JJ вынимает мяч из ямы')
accept('wall JJ@{}'.format(len(S['shots'])), 'JJ берёт мяч в руки')

# 4d. (№5) the second «villager» pulls up a bucket and holds it up, proud
VB = POS['V2']
t = beat({'V2': A('V2', 'dig', 'smug', look=CHEST, act=[{'t': 0.35, 'pose': 'hold_out_r', 'face': 'joy', 'lift': 0.1, 'dur': 0.3}], props=[hold('bucket', scale=0.35, t0=0.35)])},
         lens('V2', CHEST, d=7.6, side=-55), [], gaze=False, dur=1.2, props=[heap_at('V2')], fx=[fx('crumbs', 'V2', 0.3, tex='sand'), fx('sparkles', 'V2', 0.5)])
cue(t + 0.35, 'block/sand/sand12', -6)

# 5. the «villager» boss whispers to his mate: follow the girl, she's smart
talk('V1', 'Follow the girl. She is the smart one.', 'V2', 'arms_crossed_smug', 'smug', alt='evil_rub_hands', side=-56,
     more=[('V2', 'Got it... neighbor.')], others={'V2': ('dig', 'smug')}, props=HEAPS[3:])
armed(S['shots'][-1]['actors'])

# 5a. (№6) the boss knocks the bucket out of his mate's hands and points down: dig on!
t = beat({'V1': A('V1', 'arms_crossed_smug', 'anger', look='V2', act=[{'t': 0.3, 'pose': 'push_hands'}, {'t': 0.8, 'pose': 'point_side_happy'}]),
          'V2': A('V2', 'hold_out_r', 'joy', look='V1', props=[hold('bucket', scale=0.35, t1=0.45)], act=[{'t': 0.45, 'pose': 'flinch', 'face': 'surprise'}, {'t': 1.0, 'pose': 'dig', 'face': 'sad'}])},
         two('V1', 'V2', lean=0.2), [], gaze=False, dur=1.6,
         props=HEAPS[3:] + [prop('bucket', [VB[0], 5.0, VB[1]], to=[VB[0] + 4.0, 0.3, VB[1] + 3.0], tm=0.45, dur=0.6, arc=2.0, spin=360, scale=0.035, t0=0.45)],
         fx=[fx('crit', 'V2', 0.45)])
cue(t + 0.45, 'random/pop', -4)
cue(t + 1.05, 'item/bucket/empty1', -10)
accept('wall bucket@{}'.format(len(S['shots'])), 'ведро вылетает из рук жителя')
accept('wall V2@{}'.format(len(S['shots'])), 'ведро вылетает из рук жителя: на миг у его тела')

# 5b. a clunk under JJ's spade... a bucket. the sister laughs
J0 = POS['JJ']
t = beat(armed({'JJ': A('JJ', 'dig', 'joy', look=CHEST, act=[{'t': 0.0, 'pose': 'dig'}, {'t': 0.5, 'pose': 'flinch', 'face': 'surprise'},
                                                                 {'t': 1.0, 'pose': 'hold_item_forward', 'face': 'joy'}, {'t': 2.2, 'pose': 'sad_slump', 'face': 'sad'}])}),
         lens('JJ', CHEST, d=7.6, side=-56), [('JJ', 'I found it! I found the trea...', 0.6), ('JJ', 'Oh. A bucket.', 2.3)], gaze=False,
         props=HEAPS[0:1], fx=[fx('crit', 'JJ', 0.5), fx('crumbs', 'JJ', 0.9, tex='sand')])
S['shots'][-1]['actors']['JJ']['props'] = [hold('bucket', scale=0.35, t0=1.0)]
cue(t + 0.5, 'random/anvil_land', -16)
cue(t + 2.3, 'note/bass', -6)

# 5c. Mikey heaves up something big: an old barrel. it stinks
M = POS['MIK']
OLD = (M[0] - 0.2, M[1] - 3.0)
t = beat({'MIK': A('MIK', 'dig', 'joy', look=OLD, props=[dict(GOLD)],
                   act=[{'t': 0.0, 'pose': 'dig'}, {'t': 0.6, 'pose': 'look_down', 'face': 'joy'}, {'t': 1.6, 'pose': 'hands_up_small', 'face': 'joy'}, {'t': 2.6, 'pose': 'flinch', 'face': 'worry'}])},
         wide('MIK', [OLD[0] + 5.5, 5.0, OLD[1] - 6.5], [OLD[0] + 0.2, 2.4, OLD[1] + 1.6], 46), [('MIK', 'Treasure! Treasure!', 0.3), ('MIK', 'Ewww... an old barrel. It smells like socks!', 2.2)], gaze=False,
         props=[prop('barrel', [OLD[0], -2.4, OLD[1]], to=[OLD[0], 0, OLD[1]], tm=0.7, dur=0.9, scale=0.35, ease='out'), heap_at('MIK')],
         fx=[fx('crumbs', 'MIK', 0.7, tex='sand'), fx('sweat', 'MIK', 2.7), fx('dust', 'MIK', 1.5)])
cue(t + 0.8, 'block/sand/sand7', -4)
cue(t + 2.6, 'mob/turtle/hurt2', -10)
accept('wall barrel@{}'.format(len(S['shots'])), 'старая бочка поднимается из песка')

# 5d. the fake villager creeps right up behind the sister, too close
SIS0, V20 = POS['SIS'], POS['V2']
POS['V2'] = (SIS0[0] + 1.3, SIS0[1] + 2.6)
t = beat(armed({'SIS': A('SIS', 'look_down', 'calm', look=CHEST, act=[{'t': 0.2, 'pose': 'dig'}, {'t': 0.7, 'pose': 'reach_table'}, {'t': 1.2, 'pose': 'push_hands'},
                                                                         {'t': 1.45, 'pose': 'head_tilt_curious', 'face': 'surprise'}]),
                'V2': A('V2', 'sneak', 'smug', at=(V20[0], V20[1] + 1.0), look='SIS', props=[], act=[{'t': 0.0, 'walk': [list(POS['V2'])], 'dur': 1.6}, {'t': 1.7, 'pose': 'head_tilt_curious'}])}),
         wide('SIS', [SIS0[0] + 2.0, 5.4, SIS0[1] - 9.5], [SIS0[0] + 0.8, 3.2, SIS0[1] + 1.2], 46),
         [('SIS', 'Come on, treasure... where are you hiding?', 0.3)], gaze=False, props=HEAPS[1:2],
         fx=[fx('crumbs', 'SIS', 0.25, tex='sand'), fx('crumbs', 'SIS', 0.75, tex='sand'), fx('crumbs', 'SIS', 1.25, tex='sand')], dur=2.2)
S['shots'][-1]['actors']['SIS']['props'] = []   # she taps with her hand on the sand here: the spade before her face from this lens
for k in (0.25, 0.75, 1.25):
    cue(t + k, 'random/click', -6)
steps(t, 1.6, gain=-16)
accept('slide V2@{}'.format(len(S['shots'])), 'переодетый разбойник крадётся за сестрой')

# 5e. she turns round: can I help you? he looks up at the sky: just admiring that cloud
talk('SIS', 'Um... can I help you, neighbor?', 'V2', 'hands_on_hips', 'anger', alt='arms_crossed', others={'V2': ('stand_worried', 'surprise')})
talk('V2', 'Oh! Me? I am just... admiring that lovely cloud. So fluffy!', 'SIS', 'look_up', 'joy', alt='point_up',
     others={'SIS': ('arms_crossed', 'anger')}, fx_=[fx('sweat', 'V2', 0.6)])
talk('SIS', 'Uh-huh. That cloud is shaped like a liar.', 'V2', 'arms_crossed_annoyed', 'smug', alt='hands_on_hips',
     others={'V2': ('stand_worried', 'worry')}, fx_=[fx('emote', 'SIS', 0.3, icon='question', dur=0.9)])
POS['V2'] = V20

# 5f. JJ and the sister as a team: she digs, he throws the sand away
POS['JJ'] = (SIS0[0] - 3.4, SIS0[1] - 1.8)
VJ = (POS['JJ'][0] - 2.6, POS['JJ'][1] + 2.6)   # the boss in disguise, sneaking up behind JJ
aj, fj, sj = strokes('JJ', 0.1, 3.2, step=0.7, deep='dig', up='throw_up_r')
asi, fsi, ssi = strokes('SIS', 0.3, 3.2, step=0.6)
t = beat(armed({'JJ': A('JJ', 'dig', 'joy', look='SIS', act=aj),
                'SIS': A('SIS', 'dig', 'joy', look=CHEST, act=asi),
                'V1': A('V1', 'sneak', 'smug', at=VJ, look='JJ', props=[], act=[{'t': 1.2, 'pose': 'shocked_freeze', 'face': 'surprise'}, {'t': 2.0, 'pose': 'stand_worried', 'face': 'dizzy'}])}),
         two('JJ', 'SIS', lean=0.2, flip=True), [('SIS', 'Teamwork! Go go go!', 1.0)], gaze=False, dur=3.2,
         props=HEAPS[0:2] + [prop('pile', [VJ[0], 4.6, VJ[1]], to=[VJ[0], 5.3, VJ[1]], tm=0.8, dur=2.0, scale=0.1, ease='out', t0=0.8)],
         fx=fj + fsi + [fx('crumbs', 'V1', 0.9, tex='sand'), fx('crumbs', 'V1', 1.6, tex='sand'), fx('crumbs', 'V1', 2.3, tex='sand')])
sand_cues(t, sj + ssi, -8)
accept('wall pile@{}'.format(len(S['shots'])), 'песок от JJ падает «жителю» на голову и растёт горкой')
accept('wall V1@{}'.format(len(S['shots'])), 'горка песка на голове жителя')
accept('slide V1@{}'.format(len(S['shots'])), 'житель крадётся за JJ')
POS['JJ'] = J0

# 6. (№9) Mikey goes down into his hole in three jerks, a fountain of sand at each
HOLE0 = (M[0] + 0.6, M[1] + 0.4)
for k, dy in enumerate((-0.6, -1.3, -2.0)):
    a_, f_, s_ = strokes('MIK', 0.0, 0.75, step=0.2)
    t = beat({'MIK': A('MIK', 'dig', 'joy', at=HOLE0, look=(M[0], M[1] - 3), props=[dict(GOLD)], act=a_, dy=dy)},
             lens('MIK', (M[0], M[1] - 3), d=7.6, side=50 - 20 * k, h=3.6, lh=2.4 + dy), [], gaze=False, dur=0.75,
             props=[heap_at('MIK', s=0.36)], fx=f_ + [fx('dust', 'MIK', 0.1)])
    sand_cues(t, s_, -5)
    for g in ('ground', 'wall', 'slide', 'hand'):
        accept(f'{g} MIK@{len(S["shots"])}', 'Майки закапывается в свою яму рывками')
    if k == 1:
        for w in ('V1', 'V2'):
            accept(f'vanish {w}@{len(S["shots"])}', 'Майки в яме, «жители» ушли из этого места (ложная, координатор 27.11)')

# 6b. (№10) from above: over the rim of the hole only the tip of the golden spade, flinging sand, round and round
t = beat({'MIK': A('MIK', 'dig', 'joy', at=HOLE0, look=(M[0], M[1] - 3), dy=-4.6, act=[{'t': 0.05, 'turn': 300, 'dur': 1.4}])},
         wide('MIK', [HOLE0[0] + 1.0, 9.0, HOLE0[1] - 4.0], [HOLE0[0], 0.0, HOLE0[1]], 44), [], gaze=False, dur=1.5,
         props=[prop('spade_gold', [HOLE0[0] + 0.6, 0.6, HOLE0[1]], to=[HOLE0[0] - 0.6, 0.6, HOLE0[1]], tm=0.0, dur=1.4, spin=720, scale=0.03),
                heap_at('MIK', s=0.36)],
         fx=[fx('crumbs', 'MIK', k * 0.3, tex='sand') for k in range(5)])
sand_cues(t, [0.1, 0.4, 0.7, 1.0, 1.3], -8)
for g in ('ground', 'wall', 'sight'):
    accept(f'{g} MIK@{len(S["shots"])}', 'Майки целиком в яме, видна только лопатка')

# the rim of his hole: heaps of sand round him that hide his legs (the body down in the hole); `skip` leaves a side open
HOLE = (M[0] + 0.6, M[1] + 0.4)


def rim(skip=()):
    s_, half = 0.36, 2.5 * 2.5 * 0.36
    out = []
    for name, (dx, dz) in {'n': (0, -2.9), 's': (0, 2.9), 'e': (2.9, 0), 'w': (-2.9, 0)}.items():
        if name not in skip:
            out.append(prop('heap', [HOLE[0] + dx, 0, HOLE[1] + dz], scale=s_))
    return out


# 7. stuck: only his head and arms out of the hole
t = beat({'MIK': A('MIK', 'hole_peek', 'worry', look='JJ', dy=-1.9, at=(M[0] + 0.6, M[1] + 0.4), props=[dict(GOLD)], act=shake(0.0, 3.0, 1.2))},
         lens('MIK', 'JJ', d=8.0, side=45, h=5.2, lh=3.4), [('MIK', 'Uh... guys? I think I am stuck.', 0.3)], gaze=False,
         props=rim(), fx=[fx('sweat', 'MIK', 0.4), fx('emote', 'MIK', 1.2, icon='exclaim', dur=0.8)])
accept(f'ground MIK@{len(S["shots"])}', 'Майки застрял в яме, видны голова и руки')
accept(f'wall MIK@{len(S["shots"])}', 'Майки застрял в яме, видны голова и руки')

# 8. JJ runs over and pulls him out by the hands: hnnngh... POP!
POS['JJ'] = (HOLE[0] - 3.9, HOLE[1])
t = beat({'JJ': A('JJ', 'push_hands', 'anger', look='MIK', act=[{'t': 0.0, 'pose': 'push_hands'}, {'t': 0.5, 'move': [-0.3, 0.0], 'dur': 0.4}, {'t': 1.0, 'pose': 'hands_up_small'}, {'t': 1.3, 'move': [-0.3, 0.0], 'dur': 0.4}, {'t': 2.1, 'pose': 'sit_ground', 'face': 'surprise', 'move': [-0.6, 0.0], 'dur': 0.3}]),
          'MIK': A('MIK', 'hole_peek', 'worry', look='JJ', dy=-1.9, at=(M[0] + 0.6, M[1] + 0.4), act=[{'t': 2.0, 'pose': 'arms_up', 'face': 'joy', 'lift': 2.8, 'dur': 0.5}])},
         two('JJ', 'MIK', lean=0.35, d=9.5, flip=True), [('JJ', "Hang on, Mikey! I've got you... pull!", 0.1), ('JJ', 'There you go!', 2.0)], gaze=False, dur=4.2,
         props=rim(skip=('w',)), fx=[fx('sweat', 'JJ', 0.3), fx('poof', 'MIK', 2.05), fx('crumbs', 'MIK', 2.1, tex='sand'),
                                     fx('crumbs', 'MIK', 3.0, tex='sand'), fx('crumbs', 'MIK', 3.4, tex='sand'), fx('dizzy', 'MIK', 2.9)])
S['shots'][-1]['actors']['MIK']['act'] += [{'t': 2.6, 'pose': 'sit_dizzy', 'face': 'dizzy'}, {'t': 2.9, 'turn': 25, 'dur': 0.25}, {'t': 3.15, 'turn': -50, 'dur': 0.25}, {'t': 3.4, 'turn': 25, 'dur': 0.25}]
cue(t + 3.0, 'block/sand/sand16', -8)
cue(t + 3.4, 'block/sand/sand17', -8)
cue(t + 2.05, 'random/pop', -2)
cue(t + 2.1, 'block/sand/sand18', -4)
for w in ('wall', 'ground'):
    accept(f'{w} MIK@{len(S["shots"])}', 'JJ вытягивает Майки из ямы')
accept(f'slide JJ@{len(S["shots"])}', 'JJ тянет Майки и падает на спину')

# 10. the sister's spade hits something: clunk
POS['SIS'] = (CHEST[0], CHEST[1] + 2.6)
t = talk('SIS', 'Wait... I hit something!', 'V2', 'dig', 'surprise', alt='look_down', side=56,
         act=[{'t': 0.0, 'pose': 'dig'}, {'t': 0.3, 'pose': 'flinch', 'face': 'surprise'}, {'t': 0.8, 'pose': 'look_down'}],
         others={'V2': ('dig', 'surprise')}, props=HEAPS[1:2], fx_=[fx('crit', 'SIS', 0.3), fx('spark', 'SIS', 0.35)])
armed(S['shots'][-1]['actors'])
cue(t + 0.3, 'random/anvil_land', -14)
cue(t + 0.4, 'random/orb', -10)

# 11. the chest comes up out of the sand
t = beat({'SIS': A('SIS', 'dig', 'joy', look=CHEST, act=[{'t': 0.0, 'pose': 'dig'}, {'t': 1.0, 'pose': 'hold_up_trophy', 'face': 'joy', 'lift': 0.2, 'dur': 0.3}],
                   props=[hold('prize', scale=0.25, t0=1.0)])},
         wide('SIS', [CHEST[0] - 4.0, 6.0, CHEST[1] - 7.5], [CHEST[0], 1.8, CHEST[1] + 1.5], 46),
         [('SIS', 'I found it! The treasure!', 1.0)], gaze=False,
         props=[prop('prize', [CHEST[0] - 0.6, -2.4, CHEST[1]], to=[CHEST[0] - 0.6, 0, CHEST[1]], tm=0.2, dur=0.8, scale=0.4, ease='out', t1=1.0)],
         fx=[fx('crumbs', 'SIS', 0.2, tex='sand'), fx('sparkles', 'SIS', 1.0)])
cue(t + 0.3, 'block/sand/sand20', -4)
cue(t + 1.0, 'block/chest/open', -4)
cue(t + 1.1, 'random/levelup', -12)
accept(f'wall prize@{len(S["shots"])}', 'сундук поднимается из песка')
CH = prop('prize', [CHEST[0] - 0.6, 0, CHEST[1]], scale=0.4)

# 12. the host: point for her team!
POS['HOST'] = (CHEST[0] + 4.5, CHEST[1] + 7.0)
talk('HOST', 'The girl found the treasure! Point for her team!', 'SIS', 'point_side_happy', 'joy', alt='open_palms_explain',
     others={'SIS': ('hands_up_small', 'joy')}, props=[CH])
cue(S['T'] - 1.6, 'mob/villager/yes2', -10)

# 12b. (№14) the host turns the board round: 1 : 0
HB2 = (POS['HOST'][0] + 2.0, POS['HOST'][1] + 1.0)
t = beat({'HOST': A('HOST', 'reach_table', 'joy', at=HB2, look=(HB2[0] + 3, HB2[1]), props=MEGA, act=[{'t': 0.4, 'pose': 'push_hands'}, {'t': 0.8, 'pose': 'point_side_happy'}])},
         wide('HOST', [HB2[0] + 1.0, 5.0, HB2[1] - 10.0], [HB2[0] + 2.0, 3.0, HB2[1] + 1.0], 46), [], gaze=False, dur=1.5,
         props=[prop('sign', [HB2[0] + 3.0, 0, HB2[1] + 0.5], scale=0.45, yaw=180, spin=180)])
cue(t + 0.4, 'note/pling', -6)
cue(t + 0.45, 'random/click', -6)
S['captions'].append({'t0': round(t + 0.5, 2), 't1': round(t + 1.5, 2), 'text': 'KIDS 1 : 0 NEIGHBORS', 'color': '#ffd75f'})
accept('wall HOST@{}'.format(len(S['shots'])), 'ведущий переворачивает табло')

# 13. the sister, proud, shows JJ two thumbs; JJ: the best digger
POS.update(JJ=(CHEST[0] - 3.6, CHEST[1] + 3.6))
# (#283, the owner 26.11: «скучный кадр»): she lifts the little chest over her head and jumps twice for joy; then JJ,
# on his own lens, jumps and claps for her (each face to us, no back in the foreground)
t = beat({'SIS': A('SIS', 'hold_up_trophy', 'joy', look='JJ', props=[hold('prize', scale=0.25)],
                   act=[{'t': 0.15, 'lift': 0.9, 'dur': 0.4}, {'t': 0.7, 'lift': 0.9, 'dur': 0.4}, {'t': 1.3, 'pose': 'proud_hands_hips', 'face': 'smug'}]),
          'JJ': A('JJ', 'hands_up_small', 'joy', look='SIS')},
         # (the standard's hand: from her right the lifted right arm crossed her face, 77%: the pair is shot from her left,
         # the lens looking higher so the chest over her head is in the frame)
         lens('SIS', 'JJ', d=8.0, side=-34, lh=HEAD + 1.0), [('SIS', 'Did you see that, JJ?', 0.3)], gaze=False, props=[CH],
         fx=[fx('sparkles', 'SIS', 0.2), fx('sparkles', 'SIS', 0.8), fx('hearts', 'SIS', 1.4)])
cue(t + 0.15, 'random/levelup', -14)
t = beat({'JJ': A('JJ', 'hands_up_small', 'joy', look='SIS', act=[{'t': 0.1, 'pose': 'jump_joy', 'lift': 0.8, 'dur': 0.4}, {'t': 0.6, 'pose': 'cheer_arms_up'},
                                                                  {'t': 1.4, 'pose': 'point_side_happy'}]),
          'SIS': A('SIS', 'proud_hands_hips', 'smug', look='JJ', props=[hold('prize', scale=0.25)])},
         lens('JJ', 'SIS', d=7.4, side=34), [('JJ', "You're the best digger, sis!", 0.4)], gaze=False, props=[CH],
         fx=[fx('hearts', 'JJ', 0.7)])

# 14. the fake villager growls... in the boss's voice
POS.update(V1=(CHEST[0] + 7.0, CHEST[1] + 4.0), V2=(CHEST[0] + 9.5, CHEST[1] + 1.8))
t = talk('V1', 'That little girl... argh!', 'V2', 'angry_fists', 'anger', alt='arms_crossed_annoyed', more=[('V2', 'Boss! Your voice!')],
         others={'V2': ('stand_worried', 'fear')}, fx_=[fx('angry', 'V1', 0.1)])
cue(t + 0.1, 'mob/pillager/idle4', -10)

# 15. he coughs: ahem... congratulations!
talk('V1', 'I mean... congratulations, neighbor!', 'SIS', 'wave_hi', 'joy', alt='stand_smile',
     others={'SIS': ('arms_crossed', 'anger')}, fx_=[fx('sweat', 'V1', 0.3)])
# (the coordinator 27.11: vanish-fix put the second «villager» back near him, and the engine turns a speaker's head to the
# nearest one: he waved to his mate, not to the sister): the mate is out of this lens
accept(f'vanish V2@{len(S["shots"])}', 'житель машет сестре: с напарником рядом движок поворачивал его к напарнику (координатор 27.11)')

# 16. the host: the score
t = talk('HOST', "The score: JJ's team one, our new friends zero!", 'JJ', 'open_palms_explain', 'joy', alt='point_side_happy', props=[CH])
cue(t + 0.4, 'note/bell', -10)

# 17. the second growl: the «villager» boss cannot help it, his mate nudges him, he turns it into a... meow
POS.update(V1=(CHEST[0] + 7.0, CHEST[1] + 4.0), V2=(CHEST[0] + 9.5, CHEST[1] + 1.8))
t = talk('V1', 'Zero?! Zero points?! Argh!', 'V2', 'angry_fists', 'anger', alt='arms_crossed_annoyed',
         more=[('V1', "I mean... meow? I'm a happy villager!")], others={'V2': ('push_hands', 'fear')}, fx_=[fx('angry', 'V1', 0.1), fx('sweat', 'V1', 1.6)])
cue(t + 0.2, 'mob/pillager/idle1', -10)

# 18. the sister, arms crossed: since when do villagers meow?
talk('SIS', 'Since when do villagers meow?', 'V1', 'arms_crossed_annoyed', 'smug', alt='head_tilt_curious',
     others={'JJ': ('stand_smile', 'laugh')}, props=[CH],
     fx_=[fx('emote', 'SIS', 0.2, icon='question', dur=1.0)])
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
