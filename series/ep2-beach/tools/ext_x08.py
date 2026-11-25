"""x08 «Финал: царь горы» (after x07, before x09): the last game of the afternoon. On the field stands a big hill of
sand; the last one on top wins the festival chest. JJ, the sister, Mikey and the two «villagers» (the bandits in
disguise) scramble up and push. Mikey slides down and climbs back with his golden spade; it flashes in the sun; the
«villager» boss sees it: «The golden spade! Grab it!». The other snatches it from Mikey; the sister pulls at them, a
puff of smoke: the disguise is gone, it is the bandits again. «Run!» — «Not this time!» — «After them!»
"""
from ext_lib import *

part('x08')
H = (75.0, 25.0)                             # the middle of the hill, on the open field between the plots and the stage
HS = 1.0                                     # its scale: 12.5 studs across, a flat top 7.5 studs up (smaller, sand on sand did not read)
TOP = 7.5
HILL = prop('heap', [H[0], 0, H[1]], scale=HS)            # a prop stands centred on its point
PRIZE = prop('prize', [H[0] - 19.0, 0, H[1] + 2.0], scale=0.45)
MEGA = {'kind': 'megaphone', 'hand': 'Right', 'scale': 0.3}
SPADE = dict(kind='spade_gold', scale=0.03)
prefer(lambda e: -e[2])                      # the lens on the stage's side of the field, the sea behind the heroes

import math
DUO = []


def duo(a, b, d=9.0, dy=None, h=EYE, lh=HEAD - 0.3, fov=42):
    """a lens square in front of two who face each other (on the stage's side), both turned towards it a little after the
    shot is made (turn_toward): their faces to the lens, not the backs of their heads"""
    dy = TOP if dy is None else dy
    pa, pb = where(a), where(b)
    sep = max(0.5, math.hypot(pb[0] - pa[0], pb[1] - pa[1]))
    nx, nz = -(pb[1] - pa[1]) / sep, (pb[0] - pa[0]) / sep
    if nz < 0:
        nx, nz = -nx, -nz
    mx, mz = (pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2
    eye = [mx + nx * d, h + dy, mz + nz * d]
    DUO.append(len(S['shots']) + 1)
    return cam(a, eye, [mx, lh + dy, mz], fov)


def turn_toward(most=30):
    """the bodies of a duo shot turn to its lens by at most `most` degrees from whom they face"""
    for k in DUO:
        sh = S['shots'][k - 1]
        e = sh['cam']['eye']
        for a in sh['actors'].values():
            pl = a['place']
            want = math.degrees(math.atan2(-(e[0] - pl[0]), -(e[2] - pl[1])))
            off = (want - pl[2] + 540) % 360 - 180
            pl[2] = round(pl[2] + max(-most, min(most, off)), 1)



# at the foot of the hill (before the game)
POS.update(HOST=(H[0] - 14.0, H[1] + 6.0), JJ=(H[0] - 6.5, H[1] + 7.5), SIS=(H[0] - 3.0, H[1] + 8.3), MIK=(H[0] + 1.0, H[1] + 8.4),
           V1=(H[0] + 5.0, H[1] + 8.0), V2=(H[0] + 8.5, H[1] + 7.0))
FOOT = dict(POS)

# 1. wide: the hill of sand in the middle of the field, the five at its foot, the host with his megaphone
t = beat({'HOST': A('HOST', 'stand_smile', 'joy', look=H, props=[MEGA], act=busy('open_palms_explain', 'point_side_happy', 0.2, 6.0, 0.8)),
          'JJ': A('JJ', 'look_up', 'joy', look=H), 'SIS': A('SIS', 'look_up', 'joy', look=H), 'MIK': A('MIK', 'look_up', 'surprise', look=H, props=[hold('spade_gold', scale=0.03)]),
          'V1': A('V1', 'arms_crossed_smug', 'smug', look=H), 'V2': A('V2', 'arms_crossed', 'calm', look=H)},
         wide('HOST', [H[0] - 6, 12.0, H[1] + 38], [H[0], 3.5, H[1] + 3], 50, move='push', amt=0.12),
         [('HOST', 'Final game! King of the sand hill!', 0.3), ('HOST', 'The last one on top wins the chest!')], gaze=False,
         establish=True, props=[HILL, PRIZE])
cue(t + 0.2, 'note/trumpet', -10)

# 2. Mikey, the golden spade in his hand: I'll climb with this
talk('MIK', "I'm taking my golden spade up there!", 'JJ', 'hold_item_forward', 'joy', alt='hands_up_small',
     others={'JJ': ('stand_smile', 'joy')}, props=[HILL], fx_=[fx('sparkles', 'MIK', 0.4)])
S['shots'][-1]['actors']['MIK']['props'] = [hold(**SPADE)]

# 3. the two «villagers», side by side: the top is ours, neighbour
t = beat({'V1': A('V1', 'evil_rub_hands', 'smug', look='V2', act=busy('evil_rub_hands', 'arms_crossed_smug', 0.0, 5.0, 0.6)),
          'V2': A('V2', 'stand_smile', 'smug', look='V1', act=busy('stand_smile', 'evil_rub_hands', 0.0, 5.0, 0.6))},
         duo('V1', 'V2', dy=0.0), [('V1', 'The top is ours, neighbor.'), ('V2', 'Yes, neighbor.')], gaze=False, props=[HILL])

# 4. the sister to JJ, low: watch those two
talk('SIS', 'Watch those two, JJ. Something smells fishy.', 'JJ', 'arms_crossed_annoyed', 'anger', alt='point_side_happy',
     others={'JJ': ('stand_worried', 'worry')}, more=[('JJ', "I'm watching them, sis!")], props=[HILL])

# 5. the host: ready... set... CLIMB!
t = talk('HOST', 'Ready... set... CLIMB!', 'JJ', 'point_side_happy', 'joy', alt='open_palms_explain', props=[HILL])
S['shots'][-1]['actors']['HOST']['props'] = [MEGA]
cue(S['T'] - 0.6, 'note/didgeridoo', -4)

# 6. wide: everybody scrambles up the slopes, sand pouring down
SLOPE = {'JJ': (H[0] - 7.0, H[1] + 3.0), 'SIS': (H[0] - 2.0, H[1] + 8.0), 'MIK': (H[0] + 3.0, H[1] + 7.0), 'V1': (H[0] + 7.0, H[1] + 3.0), 'V2': (H[0] + 6.0, H[1] - 4.0)}
acts = {}
for k, (w, p) in enumerate(SLOPE.items()):
    a = A(w, 'dig', 'anger' if w in ('V1', 'V2') else 'joy', at=p, look=H, dy=2.5,
          act=busy('dig', 'push_hands', 0.05 * k, 4.0, 0.3) + [{'t': 0.4 + 0.3 * k, 'lift': 0.6, 'dur': 0.4}])
    if w == 'MIK':
        a['props'] = [hold(**SPADE)]
    acts[w] = a
t = beat(acts, wide('SIS', [H[0] - 4, 13.0, H[1] + 26], [H[0], 4.0, H[1] + 2], 52),
         [('SIS', 'Almost there! Keep climbing!', 0.2)], gaze=False, props=[HILL], back=True,
         fx=[fx('crumbs', w, 0.3 + 0.4 * k, tex='sand') for k, w in enumerate(SLOPE)] + [fx('dust', 'V1', 1.0)])
for k in range(6):
    cue(t + 0.3 * k, f'block/sand/sand{2 + 3 * k}', -8)
for w in SLOPE:
    accept(f'ground {w}@6', 'карабкается по склону кучи песка (модель кучи)')
    accept(f'wall {w}@6', 'карабкается по склону кучи песка, ноги в песке')

# on the top: the five pushed together on the flat of the hill
POS.update(JJ=(H[0] - 1.6, H[1] + 0.6), V2=(H[0] + 0.6, H[1] - 1.0), SIS=(H[0] - 0.4, H[1] + 2.0), V1=(H[0] + 1.8, H[1] + 0.8), MIK=(H[0] + 0.4, H[1] + 2.4))


def top(w, pose, face, look, act=None, **kw):
    return A(w, pose, face, look=look, act=act, dy=TOP, **kw)


# 7. on top: JJ and the first «villager» shove each other, hands to hands
t = beat({'JJ': top('JJ', 'push_hands', 'anger', 'V2', act=busy('push_hands', 'hands_up_small', 0.0, 4.0, 0.35)),
          'V2': top('V2', 'push_hands', 'anger', 'JJ', act=busy('pull_back', 'push_hands', 0.0, 4.0, 0.35))},
         duo('JJ', 'V2'), [('V2', 'Out of my way, boy!'), ('JJ', 'No way! Push!')], gaze=False, props=[HILL],
         fx=[fx('crumbs', 'JJ', 0.4, tex='sand'), fx('sweat', 'V2', 1.2)])
cue(t + 0.4, 'entity/player/attack/weak1', -8)
cue(t + 1.2, 'entity/player/attack/weak2', -8)

# 8. the sister shoves the boss «villager»: you first, mister villager!
t = beat({'SIS': top('SIS', 'push_hands', 'anger', 'V1', act=[{'t': 0.5, 'pose': 'push_hands', 'lift': 0.2}] + shake(0.0, 3.0, 1.4)),
          'V1': top('V1', 'stand_worried', 'surprise', 'SIS', act=[{'t': 0.65, 'pose': 'flinch', 'face': 'surprise', 'move': [0.8, -0.3], 'dur': 0.3}] + shake(1.0, 2.0, 2.0))},
         duo('SIS', 'V1'), [('SIS', 'Ladies first, MISTER villager!', 0.1), ('V1', 'Whoa! Rude!')], gaze=False, props=[HILL],
         fx=[fx('crit', 'V1', 0.65)])
cue(t + 0.65, 'entity/player/attack/knockback1', -6)
accept('slide V1@8', 'сестра отталкивает «жителя», его сдвигает по песку')

# 8b. JJ and the sister back to back on the top: these villagers push like... bandits
t = beat({'JJ': top('JJ', 'push_hands', 'anger', 'SIS', act=busy('push_hands', 'stand_worried', 0.0, 5.0, 0.5)),
          'SIS': top('SIS', 'arms_crossed_annoyed', 'anger', 'JJ', act=busy('arms_crossed_annoyed', 'point_side_happy', 0.0, 5.0, 0.7))},
         duo('JJ', 'SIS'), [('JJ', 'These villagers push really hard, sis!'), ('SIS', 'Villagers? I am not so sure.')], gaze=False, props=[HILL])

# 9. Mikey squeezes between them... a bump and he teeters on the edge
t = beat({'MIK': top('MIK', 'hold_item_forward', 'joy', 'V1', props=[hold(**SPADE)], act=[{'t': 0.6, 'pose': 'scared_hands_up', 'face': 'fear'}, {'t': 1.0, 'pose': 'hands_up_small'}] + shake(0.6, 1.6, 3.0)),
          'V1': top('V1', 'push_hands', 'anger', 'MIK', act=[{'t': 0.5, 'pose': 'push_hands', 'lift': 0.2}] + shake(0.8, 1.6, 1.4))},
         duo('MIK', 'V1'), [('MIK', 'Excuse me, coming through! Whoa-oa-oa!', 0.1)], gaze=False, props=[HILL],
         fx=[fx('sweat', 'MIK', 0.7)])
cue(t + 0.6, 'entity/player/attack/weak3', -6)

# 10. at the foot: Mikey has slid all the way down on his belly, sand everywhere
BOT = (H[0] + 1.0, H[1] + 7.6)
t = beat({'MIK': A('MIK', 'lying_face_down', 'dizzy', at=BOT, look=H, act=[{'t': 0.0, 'move': [0.0, 0.4], 'dur': 0.5}, {'t': 0.9, 'pose': 'sit_dizzy'}] + shake(1.0, 2.0, 1.0),
                   props=[hold(**SPADE)])},
         wide('MIK', [BOT[0] - 5.5, 4.0, BOT[1] + 7.0], [BOT[0], 1.8, BOT[1] + 1.0], 44),
         [('MIK', 'Ow. Sand in my shell.', 0.3)], gaze=False, props=[HILL],
         fx=[fx('dust', 'MIK', 0.1), fx('crumbs', 'MIK', 0.3, tex='sand'), fx('dizzy', 'MIK', 1.0)])
cue(t + 0.1, 'block/sand/sand18', -2)
cue(t + 0.5, 'damage/fallsmall', -8)
accept(f'slide MIK@{len(S["shots"])}', 'Майки съезжает с кучи на животе')
accept(f'wall MIK@{len(S["shots"])}', 'Майки лежит у подножия кучи, головой на её склоне')

# 11. he climbs straight back up, the golden spade held high: it flashes in the sun
t = beat({'MIK': A('MIK', 'hold_item_forward', 'anger', at=(H[0] + 2.0, H[1] + 8.0), look=H, dy=2.5, props=[hold(**SPADE)],
                   act=[{'t': 0.1, 'lift': 0.8, 'dur': 0.5}, {'t': 0.9, 'pose': 'hands_up_small'}])},
         wide('MIK', [H[0] + 12.0, 7.0, H[1] + 11.0], [H[0] + 2.0, 5.2, H[1] + 8.0], 44), [("MIK", "I'm coming back up! With my golden spade!", 0.2)], gaze=False,
         props=[HILL], fx=[fx('sparkles', 'MIK', 0.6), fx('flash', 'MIK', 1.0)])
cue(t + 1.0, 'random/orb', -8)
accept(f'ground MIK@{len(S["shots"])}', 'Майки лезет обратно по склону кучи песка')
accept(f'wall MIK@{len(S["shots"])}', 'Майки лезет обратно по склону кучи песка')

# 12. the boss «villager» on top sees it shine: his eyes go big. the golden spade! grab it!
POS['MIK'] = (H[0] + 0.4, H[1] + 2.4)
t = beat({'V1': top('V1', 'stand_worried', 'love', 'MIK', act=[{'t': 0.4, 'pose': 'point_side_happy', 'face': 'smug'}] + shake(0.8, 2.6, 1.2)),
          'V2': top('V2', 'push_hands', 'anger', 'V1', act=[{'t': 0.9, 'pose': 'head_tilt_curious', 'face': 'surprise'}])},
         duo('V1', 'V2'), [('V1', 'Ooh... shiny! The golden spade! GRAB IT!', 0.3)],
         gaze={'on': 'V1', 'who': ['V2']}, props=[HILL], fx=[fx('emote', 'V1', 0.2, icon='exclaim', dur=0.8)])
cue(t + 0.3, 'random/orb', -10)

# 13. the other «villager» snatches the spade out of Mikey's hand
# (the owner, #138: what happens must read without words: the yank, Mikey falls on his bottom, then he shouts)
t = beat({'V2': top('V2', 'reach_table', 'smug', 'MIK', act=[{'t': 0.3, 'pose': 'reach_table'}, {'t': 0.6, 'pose': 'pull_back', 'face': 'laugh'}, {'t': 1.3, 'pose': 'hold_item_forward'}], props=[hold(t0=0.6, **SPADE)]),
          'MIK': top('MIK', 'hold_item_forward', 'joy', 'V2', act=[{'t': 0.6, 'pose': 'fall_back', 'face': 'surprise'}, {'t': 0.95, 'pose': 'sit_point', 'face': 'anger'}],
                     props=[hold(t1=0.6, **SPADE)])},
         duo('MIK', 'V2'), [('MIK', 'HEY! That is MY golden spade!', 1.0)], gaze=False, props=[HILL],
         fx=[fx('crit', 'MIK', 0.6), fx('dust', 'MIK', 0.95), fx('angry', 'MIK', 1.2)])
cue(t + 0.95, 'damage/fallsmall', -6)
cue(t + 0.6, 'entity/player/attack/sweep3', -6)

# 14. the sister grabs the «villager» by the hat: puff! the disguise is gone
# (the owner, #138: a cause the eye sees: she splashes a bucket of seawater over them and their «villager» faces wash off)
VA, SA = POS['V1'], POS['SIS']
t = beat({'SIS': top('SIS', 'carry_front', 'anger', 'V1', props=[hold('bucket', scale=0.35, t1=0.7)], act=[{'t': 0.5, 'pose': 'throw_up_r'}, {'t': 1.1, 'pose': 'angry_fists'}]),
          'V1': top('V1', 'shocked_freeze', 'fear', 'SIS', act=[{'t': 1.0, 'pose': 'scared_hands_up'}]),
          'V2': top('V2', 'hold_item_forward', 'fear', 'SIS', props=[hold(**SPADE)], act=[{'t': 1.0, 'pose': 'cower'}])},
         duo('SIS', 'V1', d=10.5), [('SIS', 'I KNEW it! Show your real faces!', 0.1)], gaze=False, props=[HILL],
         fx=[fx('splash', 'V1', 0.95), fx('splash', 'V2', 1.0), fx('poof', 'V1', 1.6), fx('poof', 'V2', 1.7), fx('flash', 'V1', 1.6)])
cue(t + 0.6, 'entity/player/attack/sweep2', -6)
cue(t + 0.95, 'liquid/splash', -2)
cue(t + 1.6, 'random/fizz', -4)
cue(t + 1.7, 'random/pop', -6)

# 15. the smoke clears: the bandits, the boss's eye patch and all; the first still has the spade
POS.update(BOSS=POS['V1'], P1=POS['V2'])
t = beat({'BOSS': top('BOSS', 'shocked_freeze', 'fear', 'SIS', act=[{'t': 0.6, 'pose': 'shrug', 'face': 'worry'}]),
          'P1': top('P1', 'hold_item_forward', 'fear', 'BOSS', props=[hold(**SPADE)]),
          'SIS': top('SIS', 'angry_fists', 'anger', 'BOSS')},
         duo('BOSS', 'SIS', d=10.0), [('BOSS', 'Uh... surprise?', 0.5)], gaze={'on': 'BOSS', 'who': ['P1']}, props=[HILL],
         fx=[fx('poof', 'BOSS', 0.0), fx('poof', 'P1', 0.05), fx('sweat', 'BOSS', 0.8)])

# 15b. the two look at each other: your disguise is gone! so is yours!
t = beat({'P1': top('P1', 'hold_item_forward', 'fear', 'BOSS', props=[hold(**SPADE)], act=busy('hold_item_forward', 'stand_worried', 0.0, 5.0, 0.5)),
          'BOSS': top('BOSS', 'angry_fists', 'anger', 'P1', act=busy('angry_fists', 'shrug', 0.0, 5.0, 0.6))},
         duo('P1', 'BOSS'), [('P1', 'Boss! Your disguise... it is gone!'), ('BOSS', 'So is yours, genius!')], gaze=False, props=[HILL])

# 16. the host down below through his megaphone: the bandits! again?!
t = talk('HOST', 'The bandits! AGAIN?!', 'BOSS', 'angry_shout_point', 'shout', alt='angry_fists', props=[HILL, PRIZE],
         others={'BOSS': top('BOSS', 'shrug', 'worry', 'HOST')}, fx_=[fx('angry', 'HOST', 0.2)], d=9.0)
S['shots'][-1]['actors']['HOST']['props'] = [MEGA]
cue(S['T'] - 1.2, 'mob/villager/no2', -8)

# 16b. the host, to everybody: stop them! they have the golden spade!
talk('HOST', 'Somebody stop them! They have the golden spade!', 'BOSS', 'point_side_happy', 'shout', alt='angry_shout_point', props=[HILL, PRIZE],
     others={'BOSS': top('BOSS', 'shrug', 'worry', 'HOST')}, d=9.0, side=-56)
S['shots'][-1]['actors']['HOST']['props'] = [MEGA]

# 17. the boss: RUN! the two leap off the back of the hill and run for the beach, the spade with them
RUNTO = (H[0] - 2.0, H[1] - 24.0)
t = beat({'BOSS': top('BOSS', 'run_scared', 'fear', RUNTO, act=[{'t': 0.5, 'move': [-1.0, -6.0], 'dur': 0.6, 'lift': 1.2}, {'t': 1.2, 'move': [-1.0, -14.0], 'dur': 1.2}]),
          'P1': top('P1', 'run_scared', 'fear', RUNTO, props=[hold(side='Left', **SPADE)], act=[{'t': 0.7, 'move': [0.0, -6.0], 'dur': 0.6, 'lift': 1.2}, {'t': 1.4, 'move': [0.0, -14.0], 'dur': 1.2}])},
         wide('P1', [H[0] + 17, 9.5, H[1] - 4], [H[0] - 1, 5.0, H[1] - 8], 54), [('BOSS', 'RUN!', 0.15), ('BOSS', 'Run, run, RUN!', 0.9)], gaze=False,
         props=[HILL], fx=[fx('dust', 'BOSS', 1.1), fx('dust', 'P1', 1.3)])
steps(t + 1.2, 1.4, gain=-8)
for w in ('BOSS', 'P1'):
    for g in ('slide', 'ground', 'wall'):
        accept(f'{g} {w}@{len(S["shots"])}', 'разбойники спрыгивают с кучи песка и убегают к морю')

# 18. the sister, furious, sparks in her eyes: not this time!
t = beat({'SIS': top('SIS', 'angry_fists', 'anger', 'JJ', act=busy('angry_fists', 'angry_shout_point', 0.0, 4.0, 0.6)),
          'JJ': top('JJ', 'stand_worried', 'surprise', 'SIS')},
         duo('SIS', 'JJ'), [('SIS', "Oh no you DON'T! Not this time!")], props=[HILL],
         fx=[fx('angry', 'SIS', 0.1), fx('angry', 'SIS', 1.0)])
cue(t + 0.1, 'note/bass', -6)

# 19. JJ points the way: after them! Mikey at his side
t = beat({'JJ': top('JJ', 'point_side_happy', 'anger', RUNTO, act=busy('point_side_happy', 'angry_fists', 0.0, 4.0, 0.6)),
          'MIK': top('MIK', 'angry_fists', 'anger', 'JJ', act=busy('angry_fists', 'angry_shout_point', 0.1, 4.0, 0.5))},
         duo('JJ', 'MIK'),
         [('JJ', 'After them, guys! Get that spade back!'), ('JJ', 'GO GO GO!', 2.7)], gaze={'on': 'JJ', 'who': ['MIK']}, props=[HILL])

# 20. the three slide down the hill and run after them, sand flying
t = beat({w: A(w, 'run_happy', 'anger', at=(H[0] + dx, H[1] - 10.0), look=RUNTO,
               act=[{'t': 0.1 + 0.15 * k, 'walk': [[H[0] + dx, H[1] - 26.0]], 'dur': 1.6, 'run': True}])   # (the owner #152: a run, legs and all, not a slide)
          for k, (w, dx) in enumerate((('JJ', -2.0), ('SIS', 0.0), ('MIK', 2.0)))},
         wide('JJ', [H[0] - 22, 6.0, H[1] - 22], [H[0] - 1, 3.0, H[1] - 15], 54), [], dur=1.8, gaze=False,
         props=[HILL], fx=[fx('dust', 'JJ', 0.3), fx('dust', 'SIS', 0.5), fx('dust', 'MIK', 0.7)])
steps(t + 0.2, 1.6, gain=-8)
for w in ('JJ', 'SIS', 'MIK'):
    for g in ('slide', 'ground', 'wall'):
        accept(f'{g} {w}@{len(S["shots"])}', 'герои съезжают с кучи песка и бегут за разбойниками')

turn_toward()
for k in range(7, len(S['shots'])):
    for w in ('JJ', 'SIS', 'MIK', 'V1', 'V2', 'BOSS', 'P1'):
        if w in S['shots'][k - 1]['actors'] and len(S['shots'][k - 1]['actors'][w]['place']) > 3:
            accept(f'ground {w}@{k}', 'стоит на вершине кучи песка (модель кучи)')
            accept(f'wall {w}@{k}', 'стоит на вершине кучи песка, ноги в песке')
finish()
