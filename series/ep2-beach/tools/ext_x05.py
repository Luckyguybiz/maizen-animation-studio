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
SP, GOLD = hold('spade', scale=0.09), hold('spade_gold', scale=0.09)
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

# 1. wide: the open sand by the pier; the host with a spade, everyone in a row before him (establishing)
t = beat(armed({'HOST': A('HOST', 'point_forward', 'joy', look='SIS', act=busy('point_forward', 'open_palms_explain', 0.0, 5.0, 0.7)),
                'JJ': A('JJ', 'stand_smile', 'joy', look='HOST'), 'SIS': A('SIS', 'stand_smile', 'joy', look='HOST'),
                'MIK': A('MIK', 'stand_smile', 'joy', look='HOST'), 'V1': A('V1', 'stand_smile', 'smug', look='HOST'), 'V2': A('V2', 'stand_smile', 'smug', look='HOST')}),
         wide('HOST', [-16.0, 11.0, -14.0], [2.0, 2.0, 14.0], 54, move='push', amt=0.1),
         [('HOST', 'Game one! I buried a treasure chest somewhere right here!', 0.3)], gaze=False, establish=True)
cue(t + 0.2, 'note/trumpet', -10)

# 1b. the rules, by the score board on its posts: three games, a point each
BOARD = prop('sign', [POS['HOST'][0] + 6.5, 0, POS['HOST'][1] + 0.5], scale=0.45, yaw=180)
t = talk('HOST', 'The rules! Three games, one point each. The score goes on this board!', 'SIS', 'point_side_happy', 'joy',
         alt='open_palms_explain', others={'JJ': ('stand_smile', 'joy'), 'SIS': ('stand_smile', 'joy')}, props=[BOARD], d=9.0)
armed(S['shots'][-1]['actors'])
cue(t + 0.3, 'mob/villager/yes3', -10)
accept('wall sign@2', 'табло стоит на песке рядом с ведущим')

# 2. the host: dig it up! go!
t = talk('HOST', 'Grab a spade and dig it up! Ready... GO!', 'JJ', 'open_palms_explain', 'joy', alt='point_side_happy',
         others={'SIS': ('stand_smile', 'joy')})
armed(S['shots'][-1]['actors'])
cue(S['T'] - 0.8, 'note/didgeridoo', -4)

# 3. JJ and the sister
talk('JJ', "Let's dig, sis!", 'SIS', 'dig', 'joy', alt='look_down', more=[('SIS', 'Dig fast, JJ! Faster!')],
     others={'SIS': A('SIS', 'dig', 'joy', look='JJ', act=DIG(0.1))})
armed(S['shots'][-1]['actors'])

# 4. from above: everyone digs, the heaps of sand growing beside each digger
t = beat(armed({w: A(w, 'dig', 'joy' if w in ('JJ', 'SIS', 'MIK') else 'smug', look=CHEST if w != 'MIK' else (7.0, 2.0), act=DIG(0.1 * k))
                for k, w in enumerate(('JJ', 'SIS', 'MIK', 'V1', 'V2'))}),
         wide('MIK', [2.0, 22.0, -10.0], [2.0, 0.0, 11.0], 56),
         [('MIK', 'Dig dig dig dig dig!', 0.2), ('JJ', 'Where is it?', 1.8)], gaze=False,
         props=[heap_at(w, 0.2, 2.6) for w in ('JJ', 'SIS', 'MIK', 'V1', 'V2')],
         fx=[fx('crumbs', w, 0.2 + 0.4 * k, tex='sand') for k, w in enumerate(('JJ', 'SIS', 'MIK', 'V1', 'V2'))])
for k in range(7):
    cue(t + 0.2 + 0.4 * k, f'block/sand/sand{1 + 3 * k}', -8)
HEAPS = [heap_at(w) for w in ('JJ', 'SIS', 'MIK', 'V1', 'V2')]

# 5. the «villager» boss whispers to his mate: follow the girl, she's smart
talk('V1', 'Follow the girl. She is the smart one.', 'V2', 'arms_crossed_smug', 'smug', alt='evil_rub_hands',
     more=[('V2', 'Got it... neighbor.')], others={'V2': ('dig', 'smug')}, props=HEAPS[3:])
armed(S['shots'][-1]['actors'])

# 5b. a clunk under JJ's spade... a bucket. the sister laughs
J0 = POS['JJ']
t = beat(armed({'JJ': A('JJ', 'dig', 'joy', look=CHEST, act=[{'t': 0.0, 'pose': 'dig'}, {'t': 0.5, 'pose': 'flinch', 'face': 'surprise'},
                                                                 {'t': 1.0, 'pose': 'hold_item_forward', 'face': 'joy'}, {'t': 2.2, 'pose': 'sad_slump', 'face': 'sad'}])}),
         lens('JJ', CHEST, d=7.6, side=-56), [('JJ', 'I found it! I found the trea...', 0.6), ('JJ', 'Oh. A bucket.', 2.3)], gaze=False,
         props=HEAPS[0:1], fx=[fx('crit', 'JJ', 0.5), fx('crumbs', 'JJ', 0.9, tex='sand')])
S['shots'][-1]['actors']['JJ']['props'] = [hold('bucket', scale=0.35, t0=1.0)]
cue(t + 0.5, 'random/anvil_land', -16)
cue(t + 2.3, 'note/bass', -6)

talk('SIS', 'Nice treasure, JJ! Keep digging!', 'JJ', 'laugh_bend', 'laugh', alt='point_laugh',
     others={'JJ': A('JJ', 'sad_slump', 'sad', look='SIS')}, props=HEAPS[0:2])
armed(S['shots'][-1]['actors'])
S['shots'][-1]['actors']['JJ']['props'] = [hold('bucket', scale=0.35)]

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
t = beat(armed({'SIS': A('SIS', 'dig', 'calm', look=CHEST, act=busy('dig', 'look_down', 0.0, 1.3, 0.45) + [{'t': 1.35, 'pose': 'stand_worried'}]),
                'V2': A('V2', 'sneak', 'smug', at=(V20[0], V20[1] + 1.0), look='SIS', props=[], act=[{'t': 0.0, 'walk': [list(POS['V2'])], 'dur': 1.6}, {'t': 1.7, 'pose': 'head_tilt_curious'}])}),
         wide('SIS', [SIS0[0] + 2.0, 5.4, SIS0[1] - 9.5], [SIS0[0] + 0.8, 3.2, SIS0[1] + 1.2], 46),
         [('SIS', 'Come on, treasure... where are you hiding?', 0.3)], gaze=False, props=HEAPS[1:2],
         fx=[fx('crumbs', 'SIS', 0.4, tex='sand'), fx('crumbs', 'SIS', 1.6, tex='sand')])
S['shots'][-1]['actors']['SIS']['props'] = []   # she digs with her hands here: the spade before her face from this lens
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
t = beat(armed({'JJ': A('JJ', 'dig', 'joy', look='SIS', act=busy('dig', 'throw_up_r', 0.0, 4.0, 0.4)),
                'SIS': A('SIS', 'dig', 'joy', look=CHEST, act=busy('dig', 'look_down', 0.1, 4.0, 0.4))}),
         two('JJ', 'SIS', lean=0.2, flip=True), [('JJ', 'Sis! You dig, I throw the sand away!', 0.2), ('SIS', 'Teamwork! Go go go!')], gaze=False,
         props=HEAPS[0:2], fx=[fx('crumbs', 'JJ', 0.4 + 0.8 * k, tex='sand') for k in range(4)] + [fx('crumbs', 'SIS', 0.8 + 0.8 * k, tex='sand') for k in range(3)])
for k in range(5):
    cue(t + 0.3 + 0.7 * k, f'block/sand/sand{4 + 3 * k}', -8)
POS['JJ'] = J0

# 6. Mikey digs like a machine with his golden spade, sand spraying, sinking lower and lower
t = beat({'MIK': A('MIK', 'dig', 'joy', look=(M[0], M[1] - 3), props=[dict(GOLD)],
                   act=busy('dig', 'look_down', 0.0, 3.0, 0.2))},
         lens('MIK', (M[0], M[1] - 3), d=7.6, side=50, h=4.2, lh=3.2),
         [('MIK', 'Faster! FASTER! Golden spade power!', 0.2)], gaze=False, props=[heap_at('MIK', 0.0, 2.8, s=0.36)],
         fx=[fx('crumbs', 'MIK', k * 0.4, tex='sand') for k in range(7)] + [fx('sparkles', 'MIK', 0.5)])
for k in range(8):
    cue(t + k * 0.35, f'block/sand/sand{2 + 2 * k}', -6)
accept(f'ground MIK@{len(S["shots"])}', 'Майки закапывается в свою яму')
accept(f'wall MIK@{len(S["shots"])}', 'Майки закапывается в свою яму')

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
t = beat({'JJ': A('JJ', 'push_hands', 'anger', look='MIK', act=busy('push_hands', 'stand_worried', 0.0, 1.9, 0.3) + [{'t': 2.1, 'pose': 'sit_ground', 'face': 'surprise'}]),
          'MIK': A('MIK', 'hole_peek', 'worry', look='JJ', dy=-1.9, at=(M[0] + 0.6, M[1] + 0.4), act=[{'t': 2.0, 'pose': 'arms_up', 'face': 'joy', 'lift': 2.8, 'dur': 0.5}])},
         two('JJ', 'MIK', lean=0.35, d=9.5, flip=True), [('JJ', "Hang on, Mikey! I've got you... pull!", 0.1), ('JJ', 'There you go!', 2.0)], gaze=False, dur=3.0,
         props=rim(skip=('w',)), fx=[fx('sweat', 'JJ', 0.3), fx('poof', 'MIK', 2.05), fx('crumbs', 'MIK', 2.1, tex='sand')])
cue(t + 2.05, 'random/pop', -2)
cue(t + 2.1, 'block/sand/sand18', -4)
for w in ('wall', 'ground'):
    accept(f'{w} MIK@{len(S["shots"])}', 'JJ вытягивает Майки из ямы')
accept(f'slide JJ@{len(S["shots"])}', 'JJ тянет Майки и падает на спину')

# 9. Mikey, sitting in the sand, dizzy: thanks, it was dark down there
POS['MIK'] = (M[0] - 0.4, M[1] + 3.2)
talk('MIK', 'Thanks, JJ! It was dark down there!', 'JJ', 'sit_dizzy', 'dizzy', alt='sit_relaxed',
     others={'JJ': A('JJ', 'sit_ground', 'laugh', look='MIK')}, fx_=[fx('dizzy', 'MIK', 0.2)], props=[heap_at('MIK', s=0.36)])
S['shots'][-1]['actors']['MIK']['props'] = [dict(GOLD)]

# 10. the sister's spade hits something: clunk
POS['SIS'] = (CHEST[0], CHEST[1] + 2.6)
t = talk('SIS', 'Wait... I hit something!', 'V2', 'dig', 'surprise', alt='look_down', side=56,
         act=[{'t': 0.0, 'pose': 'dig'}, {'t': 0.3, 'pose': 'flinch', 'face': 'surprise'}, {'t': 0.8, 'pose': 'look_down'}],
         others={'V2': ('dig', 'surprise')}, props=HEAPS[1:2], fx_=[fx('crit', 'SIS', 0.3)])
armed(S['shots'][-1]['actors'])
cue(t + 0.3, 'random/anvil_land', -14)

# 11. the chest comes up out of the sand
t = beat(armed({'SIS': A('SIS', 'dig', 'joy', look=CHEST, act=[{'t': 0.0, 'pose': 'dig'}, {'t': 1.0, 'pose': 'hands_up_small', 'face': 'joy'}])}),
         wide('SIS', [CHEST[0] - 4.0, 6.0, CHEST[1] - 7.5], [CHEST[0], 1.8, CHEST[1] + 1.5], 46),
         [('SIS', 'I found it! The treasure!', 1.0)], gaze=False,
         props=[prop('prize', [CHEST[0] - 0.6, -2.4, CHEST[1]], to=[CHEST[0] - 0.6, 0, CHEST[1]], tm=0.2, dur=0.8, scale=0.4, ease='out')],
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

# 13. the sister, proud, to JJ: did you see that? JJ: the best digger
POS.update(JJ=(CHEST[0] - 3.6, CHEST[1] + 3.6))
talk('SIS', 'Did you see that, JJ?', 'JJ', 'proud_hands_hips', 'smug', alt='hands_on_hips',
     more=[('JJ', "You're the best digger, sis!")], others={'JJ': ('hands_up_small', 'joy')}, props=[CH],
     fx_=[fx('sparkles', 'SIS', 0.2), fx('hearts', 'SIS', 1.6)])

# 14. the fake villager growls... in the boss's voice
POS.update(V1=(CHEST[0] + 7.0, CHEST[1] + 4.0), V2=(CHEST[0] + 9.5, CHEST[1] + 1.8))
t = talk('V1', 'That little girl... argh!', 'V2', 'angry_fists', 'anger', alt='arms_crossed_annoyed', more=[('V2', 'Boss! Your voice!')],
         others={'V2': ('stand_worried', 'fear')}, fx_=[fx('angry', 'V1', 0.1)])
cue(t + 0.1, 'mob/pillager/idle4', -10)

# 15. he coughs: ahem... congratulations!
talk('V1', 'I mean... congratulations, neighbor!', 'SIS', 'wave_hi', 'joy', alt='stand_smile',
     others={'SIS': ('arms_crossed', 'anger')}, fx_=[fx('sweat', 'V1', 0.3)])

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
for k in (5, 15, 16, 17, 20):
    accept(f'wall heap@{k}', 'куча песка растёт из песка, пока копают')
for k in (15, 16, 17):
    accept(f'slide MIK@{k}', 'Майки копает и проваливается в яму')
for k, w in ((17, 'MIK'),):
    S['shots'][k - 1]['actors'][w].setdefault('act', []).append({'t': 0.05, 'cycle': 'shake', 'cdur': round(S['shots'][k - 1]['dur'] - 0.1, 2), 'hz': 1.3})
finish()
