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
# (the standard's hand: pointing with the right hand, the megaphone in it stood 47% over his face: he points with
# the free hand, the megaphone in his left)
MEGA_L = {'kind': 'megaphone', 'hand': 'Left', 'scale': 0.3}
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
t = beat({'HOST': A('HOST', 'stand_smile', 'joy', look=H, props=[MEGA], act=[{'t': 0.25, 'pose': 'open_palms_explain'}, {'t': 1.8, 'pose': 'point_side_happy'}]),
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
accept(f'wall MIK@{len(S["shots"])}', 'Майки у склона горы, рука с лопатой касается песка')

# 3. the two «villagers», side by side: the top is ours, neighbour
t = beat({'V1': A('V1', 'evil_rub_hands', 'smug', look='V2', act=[{'t': 0.05, 'pose': 'evil_rub_hands'}, {'t': 1.6, 'pose': 'arms_crossed_smug'}]),
          'V2': A('V2', 'stand_smile', 'smug', look='V1', act=[{'t': 0.05, 'pose': 'stand_smile'}, {'t': 1.6, 'pose': 'evil_rub_hands'}])},
         duo('V1', 'V2', dy=0.0), [('V1', 'The top is ours, neighbor.'), ('V2', 'Yes, neighbor.')], gaze=False, props=[HILL])
accept(f'wall V1@{len(S["shots"])}', 'житель у склона горы, рука касается песка')

# 4. the sister to JJ, low: watch those two
# (#286, the owner 26.11: «персонажи просто стоят, лиц не видно, больше раскадровок»): she leans in to JJ and
# whispers, then points with her chin and finger at the two «villagers»; JJ looks over his shoulder at them, narrows
# his eyes and nods (ext_split gives JJ's line its own lens on his face)
talk('SIS', 'Watch those two, JJ. Something smells fishy.', 'JJ', 'lean_in', 'anger',
     act=[{'t': 0.0, 'pose': 'lean_in'}, {'t': 1.0, 'pose': 'point_right', 'face': 'smug'}, {'t': 2.0, 'pose': 'arms_crossed_annoyed', 'face': 'anger'}],
     others={'JJ': A('JJ', 'stand_worried', 'worry', look='SIS', act=[{'t': 1.1, 'pose': 'look_over_shoulder'}, {'t': 2.0, 'pose': 'thinking_chin', 'face': 'anger'}]),
             # (the coordinator 27.11: vanish-fix put Mikey back facing her, and her pointing hand met his spade's blade):
             # turned to the lens, the spade down in his far hand (his left, away from her); the hill behind him leaves no room
             # further back, and further right is the frame's edge
             'MIK': A('MIK', 'stand_smile', 'joy', at=(H[0] + 1.3, H[1] + 8.5), look=(H[0] - 5.5, H[1] + 15.5), props=[hold(side='Left', **SPADE)])},
     more=[('JJ', "I'm watching them, sis!")], props=[HILL])

# 5. the host: ready... set... CLIMB!
t = talk('HOST', 'Ready... set... CLIMB!', 'JJ', 'point_side_happy', 'joy', alt='open_palms_explain', props=[HILL])
S['shots'][-1]['actors']['HOST']['props'] = [MEGA_L]
cue(S['T'] - 0.6, 'note/didgeridoo', -4)

# 6. (the owner #151: «нет действия в процессе»; the scriptwriter x08 №2) up the slope on all fours, the four of them:
# a step up, the sand gives, half a step back, and up again; sand pours down under them
SLOPE = {'JJ': (H[0] - 7.0, H[1] + 3.0), 'SIS': (H[0] - 2.0, H[1] + 8.0), 'V1': (H[0] + 7.0, H[1] + 3.0), 'V2': (H[0] + 4.0, H[1] + 7.0)}


def climb(dy, f0, f1, lens_eye, lens_look, n, hero='SIS'):
    acts = {}
    for k, (w, p) in enumerate(SLOPE.items()):
        a = (p[0] + (H[0] - p[0]) * f0, p[1] + (H[1] - p[1]) * f0)
        d = ((H[0] - p[0]) * (f1 - f0), (H[1] - p[1]) * (f1 - f0))
        t0 = 0.12 * k
        acts[w] = A(w, 'dig', 'anger' if w in ('V1', 'V2') else 'joy', at=a, look=H, dy=dy,
                    act=[{'t': t0, 'move': [round(d[0] * 0.7, 2), round(d[1] * 0.7, 2)], 'dur': 0.6, 'lift': 0.5},
                         {'t': t0 + 0.7, 'pose': 'fall_forward', 'face': 'surprise', 'move': [round(-d[0] * 0.3, 2), round(-d[1] * 0.3, 2)], 'dur': 0.35},
                         {'t': t0 + 1.1, 'pose': 'dig', 'face': 'anger', 'move': [round(d[0] * 0.6, 2), round(d[1] * 0.6, 2)], 'dur': 0.6, 'lift': 0.5}])
    t = beat(acts, wide(hero, lens_eye, lens_look, 52), [], gaze=False, props=[HILL], back=True, dur=2.2,
             fx=[fx('crumbs', w, 0.3 + 0.12 * k, tex='sand') for k, w in enumerate(SLOPE)] + [fx('dust', w, 0.8 + 0.12 * k) for k, w in enumerate(SLOPE)])
    for k in range(4):
        cue(t + 0.3 + 0.12 * k, f'block/sand/sand{2 + 3 * k + n}', -8)
        cue(t + 0.8 + 0.12 * k, f'block/sand/sand{3 + 3 * k + n}', -10)
    for w in SLOPE:
        for g in ('ground', 'wall', 'slide'):
            accept(f'{g} {w}@{len(S["shots"])}', 'карабкается по склону кучи песка, песок едет под ногами')
    accept(f'hand {hero}@{len(S["shots"])}', 'съезжая на полшага, герой на миг прижимается к склону: лицо за песком')


climb(3.6, 0.0, 0.35, [H[0] + 22.0, 6.0, H[1] + 12.0], [H[0], 2.5, H[1] + 4.0], 0, 'V1')   # from the side: the climb in profile
climb(6.2, 0.35, 0.75, [H[0] - 20.0, 9.0, H[1] + 10.0], [H[0], 5.5, H[1] + 2.0], 1, 'JJ')

# on the top: the five pushed together on the flat of the hill
POS.update(JJ=(H[0] - 1.6, H[1] + 0.6), V2=(H[0] + 0.6, H[1] - 1.0), SIS=(H[0] - 0.4, H[1] + 2.0), V1=(H[0] + 1.8, H[1] + 0.8), MIK=(H[0] + 0.4, H[1] + 2.4))


def top(w, pose, face, look, act=None, **kw):
    return A(w, pose, face, look=look, act=act, dy=TOP, **kw)


# 7. on top: JJ and the first «villager» shove each other, hands to hands
JV = (POS['V2'][0] - POS['JJ'][0], POS['V2'][1] - POS['JJ'][1])
JV = (JV[0] / math.hypot(*JV) * 0.6, JV[1] / math.hypot(*JV) * 0.6)
t = beat({'JJ': top('JJ', 'push_hands', 'anger', 'V2', act=[{'t': 0.3, 'pose': 'push_hands', 'move': list(JV), 'dur': 0.25},
                                                          {'t': 1.0, 'pose': 'flinch', 'face': 'surprise', 'move': [-JV[0] * 1.6, -JV[1] * 1.6], 'dur': 0.3},
                                                          {'t': 1.6, 'pose': 'push_hands', 'face': 'anger', 'move': [JV[0] * 1.6, JV[1] * 1.6], 'dur': 0.3}]),
          'V2': top('V2', 'push_hands', 'anger', 'JJ', act=[{'t': 0.32, 'pose': 'flinch', 'face': 'surprise', 'move': list(JV), 'dur': 0.3},
                                                          {'t': 1.0, 'pose': 'push_hands', 'face': 'anger', 'move': [-JV[0] * 1.6, -JV[1] * 1.6], 'dur': 0.3},
                                                          {'t': 1.62, 'pose': 'fall_back', 'face': 'dizzy', 'move': [JV[0] * 1.6, JV[1] * 1.6], 'dur': 0.3}])},
         duo('JJ', 'V2'), [('V2', 'Out of my way, boy!'), ('JJ', 'No way! Push!')], gaze=False, props=[HILL],
         fx=[fx('crit', 'V2', 0.32), fx('crit', 'JJ', 1.0), fx('crit', 'V2', 1.62), fx('crumbs', 'JJ', 1.0, tex='sand'), fx('crumbs', 'V2', 1.62, tex='sand')])
cue(t + 0.32, 'entity/player/attack/weak1', -6)
cue(t + 1.0, 'entity/player/attack/weak2', -6)
cue(t + 1.62, 'entity/player/attack/knockback1', -6)
for w in ('JJ', 'V2'):
    accept(f'slide {w}@{len(S["shots"])}', 'толкаются на вершине, отступают по песку')

# 8. the sister shoves the boss «villager»: you first, mister villager!
t = beat({'SIS': top('SIS', 'push_hands', 'anger', 'V1', act=[{'t': 0.5, 'pose': 'push_hands', 'lift': 0.2}] + shake(0.0, 3.0, 1.4)),
          'V1': top('V1', 'stand_worried', 'surprise', 'SIS', act=[{'t': 0.65, 'pose': 'flinch', 'face': 'surprise', 'move': [0.8, -0.3], 'dur': 0.3}] + shake(1.0, 2.0, 2.0))},
         duo('SIS', 'V1'), [('SIS', 'Ladies first, MISTER villager!', 0.1), ('V1', 'Whoa! Rude!')], gaze=False, props=[HILL],
         fx=[fx('crit', 'V1', 0.65)])
cue(t + 0.65, 'entity/player/attack/knockback1', -6)
accept(f'slide V1@{len(S["shots"])}', 'сестра отталкивает «жителя», его сдвигает по песку')

# 8b. JJ and the sister back to back on the top: these villagers push like... bandits
# (the owner #151, this very shot: «просто стоят»): JJ shoves the villager off the top, he slides down the slope; the
# sister braces JJ's back with hers; then they speak
VO = (POS['V2'][0] + 1.2, POS['V2'][1] - 1.8)
t = beat({'JJ': top('JJ', 'push_hands', 'anger', 'V2', act=[{'t': 0.4, 'pose': 'push_hands', 'move': [0.6, -0.6], 'dur': 0.3}, {'t': 1.2, 'pose': 'stand_worried', 'face': 'surprise'}]),
          # (the engine's rule bodies, the coordinator 27.11: «головы JJ и сестры слиплись»: 1.8 apart, her hands in his
          # back from the first frame): she stands 2.3 off him, still on the top
          'SIS': top('SIS', 'push_hands', 'anger', 'JJ', at=(H[0] - 0.1, H[1] + 2.4), act=[{'t': 0.0, 'pose': 'push_hands'}, {'t': 1.0, 'pose': 'hands_on_hips', 'face': 'smug'}]),
          'V2': top('V2', 'push_hands', 'anger', 'JJ', at=VO, act=[{'t': 0.45, 'pose': 'fall_back', 'face': 'surprise', 'move': [2.5, -3.5], 'dur': 0.8, 'lift': 0.6}])},
         duo('JJ', 'SIS'), [('JJ', 'These villagers push really hard, sis!', 1.2), ('SIS', 'Villagers? I am not so sure.')], gaze=False, props=[HILL],
         fx=[fx('crit', 'V2', 0.45), fx('dust', 'V2', 0.9), fx('crumbs', 'V2', 1.0, tex='sand')])
cue(t + 0.45, 'entity/player/attack/knockback2', -6)
cue(t + 1.0, 'block/sand/sand12', -6)
for g in ('slide', 'ground', 'wall'):
    accept(f'{g} V2@{len(S["shots"])}', '«житель» съезжает с вершины по склону')

# 9. Mikey squeezes between them... a bump and he teeters on the edge
t = beat({'MIK': top('MIK', 'hold_item_forward', 'joy', 'V1', props=[hold(**SPADE)],
                     act=[{'t': 0.1, 'move': [0.4, -0.4], 'dur': 0.3}, {'t': 0.55, 'pose': 'flinch', 'face': 'surprise', 'move': [-0.3, 0.0], 'dur': 0.15},
                          {'t': 0.9, 'pose': 'flinch', 'face': 'fear', 'move': [0.3, 0.0], 'dur': 0.15},
                          {'t': 1.2, 'pose': 'fall_forward', 'face': 'dizzy', 'move': [0.6, 5.0], 'dur': 0.8, 'lift': 0.4}]),
          'V1': top('V1', 'push_hands', 'anger', 'MIK', act=[{'t': 0.5, 'pose': 'push_hands', 'lift': 0.2}, {'t': 1.3, 'pose': 'point_laugh', 'face': 'laugh'}])},
         duo('MIK', 'V1'), [('MIK', 'Excuse me, coming through! Whoa-oa-oa!', 0.1)], gaze=False, props=[HILL],
         fx=[fx('crit', 'MIK', 0.55), fx('crit', 'MIK', 0.9), fx('dust', 'MIK', 1.4), fx('crumbs', 'MIK', 1.5, tex='sand')])
cue(t + 0.55, 'entity/player/attack/weak3', -6)
cue(t + 0.9, 'entity/player/attack/weak1', -6)
cue(t + 1.3, 'damage/fallsmall', -6)
cue(t + 1.5, 'block/sand/sand15', -6)
for g in ('slide', 'ground', 'wall'):
    accept(f'{g} MIK@{len(S["shots"])}', 'Майки получает с двух сторон и катится вниз')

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
t = beat({'MIK': A('MIK', 'hold_item_forward', 'anger', at=(H[0] + 2.0, H[1] + 8.0), look=H, dy=3.5, props=[hold(**SPADE)],
                   act=[{'t': 0.1, 'pose': 'reach_table', 'face': 'anger'}, {'t': 0.4, 'pose': 'dig', 'move': [-0.4, -1.2], 'dur': 0.5, 'lift': 0.6},
                        {'t': 1.0, 'pose': 'reach_table'}, {'t': 1.3, 'pose': 'dig', 'move': [-0.4, -1.2], 'dur': 0.5, 'lift': 0.6}])},
         wide('MIK', [H[0] + 4.0, TOP + 3.2, H[1] + 2.0], [H[0] + 2.0, 4.6, H[1] + 7.5], 50), [("MIK", "I'm coming back up! With my golden spade!", 0.2)], gaze=False,
         props=[HILL], fx=[fx('sparkles', 'MIK', 0.6), fx('flash', 'MIK', 1.0), fx('crumbs', 'MIK', 0.4, tex='sand'), fx('crumbs', 'MIK', 1.3, tex='sand')])
cue(t + 1.0, 'random/orb', -8)
cue(t + 0.4, 'block/sand/sand6', -8)
cue(t + 1.3, 'block/sand/sand7', -8)
accept(f'slide MIK@{len(S["shots"])}', 'Майки лезет по склону, втыкая лопатку')
accept(f'hand MIK@{len(S["shots"])}', 'Майки прижимается к склону, втыкая лопатку: лицо на миг за песком')
accept(f'ground MIK@{len(S["shots"])}', 'Майки лезет обратно по склону кучи песка')
accept(f'wall MIK@{len(S["shots"])}', 'Майки лезет обратно по склону кучи песка')

# 12. the boss «villager» on top sees it shine: his eyes go big. the golden spade! grab it!
POS['MIK'] = (H[0] + 0.4, H[1] + 2.4)
t = beat({'V1': top('V1', 'stand_worried', 'love', 'MIK', act=[{'t': 0.4, 'pose': 'point_side_happy', 'face': 'smug'}] + shake(0.8, 2.6, 1.2)),
          'V2': top('V2', 'push_hands', 'anger', 'V1', act=[{'t': 0.9, 'pose': 'head_tilt_curious', 'face': 'surprise'}])},
         duo('V1', 'V2'), [('V1', 'Ooh... shiny! The golden spade! GRAB IT!', 0.3)],
         gaze={'on': 'V1', 'who': ['V2']}, props=[HILL], fx=[fx('emote', 'V1', 0.2, icon='exclaim', dur=0.8)])
cue(t + 0.3, 'random/orb', -10)
accept(f'vanish MIK@{len(S["shots"])}', 'Майки ещё лезет на гору, наверх он выходит в следующем плане (ложная, координатор 27.11)')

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
          'P1': top('P1', 'stand_worried', 'fear', 'BOSS', props=[hold(**SPADE)]),
          'SIS': top('SIS', 'angry_fists', 'anger', 'BOSS')},
         duo('BOSS', 'SIS', d=10.0), [('BOSS', 'Uh... surprise?', 0.5)], gaze={'on': 'BOSS', 'who': ['P1']}, props=[HILL],
         fx=[fx('poof', 'BOSS', 0.0), fx('poof', 'P1', 0.05), fx('sweat', 'BOSS', 0.8)])

# 15b. the two look at each other: your disguise is gone! so is yours!
# (#139, the manager: «лопата в теле, а не в руке»: held before him the spade crossed his own body and face in the lens
# of the two; it hangs down in his worried hand, he flinches at the boss's shout)
# (#139 again, the coordinator 26.11: the flinch crossed both arms before him, 60 degrees up, and the spade went to the
# boss's chest two studs away): he starts back with a little hop, his arms a little out at his sides, the spade low
t = beat({'P1': top('P1', 'stand_worried', 'fear', 'BOSS', props=[hold(**SPADE)], act=[{'t': 0.05, 'pose': 'stand_worried'}, {'t': 0.7, 'pose': 'shocked_freeze', 'face': 'surprise', 'lift': 0.25, 'dur': 0.3}, {'t': 1.6, 'pose': 'stand_worried', 'face': 'fear'}]),
          'BOSS': top('BOSS', 'angry_fists', 'anger', 'P1', act=[{'t': 0.05, 'pose': 'angry_fists'}, {'t': 1.6, 'pose': 'shrug'}])},
         duo('P1', 'BOSS'), [('P1', 'Boss! Your disguise... it is gone!'), ('BOSS', 'So is yours, genius!')], gaze=False, props=[HILL])

# 16. the host down below through his megaphone: the bandits! again?!
t = talk('HOST', 'The bandits! AGAIN?!', 'BOSS', 'stand_smile', 'joy', props=[HILL, PRIZE],
         others={'BOSS': top('BOSS', 'shrug', 'worry', 'HOST')}, fx_=[fx('emote', 'HOST', 0.35, icon='exclaim', dur=0.8)], d=9.0,
         act=[{'t': 0.3, 'pose': 'shocked_freeze', 'face': 'surprise'}, {'t': 1.0, 'pose': 'scared_hands_up', 'face': 'fear'}])
HP = POS['HOST']
S['shots'][-1]['actors']['HOST']['props'] = [dict(MEGA, t1=0.4)]
S['shots'][-1].setdefault('props', []).append(prop('megaphone', [HP[0] + 0.6, 3.2, HP[1] - 0.6], to=[HP[0] + 1.0, 0.3, HP[1] - 1.2], tm=0.4, dur=0.4, spin=200, scale=0.3, t0=0.4))
cue(S['T'] - 2.0, 'random/pop', -6)
accept(f'wall HOST@{len(S["shots"])}', 'рупор выпадает из руки ведущего')
cue(S['T'] - 1.2, 'mob/villager/no2', -8)

# 16b. the host, to everybody: stop them! they have the golden spade!
talk('HOST', 'Somebody stop them! They have the golden spade!', 'BOSS', 'point_side_happy', 'shout', alt='angry_shout_point', props=[HILL, PRIZE],
     others={'BOSS': top('BOSS', 'shrug', 'worry', 'HOST')}, d=9.0, side=-56)
S['shots'][-1]['actors']['HOST']['props'] = [MEGA_L]

# 17. the boss: RUN! the two leap off the back of the hill and run for the beach, the spade with them
RUNTO = (H[0] - 2.0, H[1] - 24.0)
# (the manager #230: they ran on air off the top: the engine does not take a body down a slope; they run off the hill's foot)
t = beat({'BOSS': A('BOSS', 'run_scared', 'fear', at=(H[0] - 1.5, H[1] - 8.0), look=RUNTO, act=[{'t': 0.3, 'walk': [[RUNTO[0] - 1.0, RUNTO[1]]], 'dur': 2.0, 'run': True}]),
          'P1': A('P1', 'run_scared', 'fear', at=(H[0] + 1.5, H[1] - 7.0), look=RUNTO, props=[hold(side='Left', **SPADE)], act=[{'t': 0.45, 'walk': [[RUNTO[0] + 1.0, RUNTO[1]]], 'dur': 2.0, 'run': True}])},
         wide('P1', [H[0] + 17, 9.5, H[1] - 4], [H[0] - 1, 5.0, H[1] - 8], 54), [('BOSS', 'RUN!', 0.15), ('BOSS', 'Run, run, RUN!', 0.9)], gaze=False,
         props=[HILL], fx=[fx('dust', 'BOSS', 1.1), fx('dust', 'P1', 1.3)])
steps(t + 1.2, 1.4, gain=-8)
for w in ('BOSS', 'P1'):
    for g in ('slide', 'ground', 'wall'):
        accept(f'{g} {w}@{len(S["shots"])}', 'разбойники спрыгивают с кучи песка и убегают к морю')

# 18. the sister, furious, sparks in her eyes: not this time!
t = beat({'SIS': top('SIS', 'angry_fists', 'anger', 'JJ', act=[{'t': 0.05, 'pose': 'angry_fists'}, {'t': 1.6, 'pose': 'angry_shout_point'}]),
          'JJ': top('JJ', 'stand_worried', 'surprise', 'SIS')},
         duo('SIS', 'JJ'), [('SIS', "Oh no you DON'T! Not this time!")], props=[HILL],
         fx=[fx('angry', 'SIS', 0.1), fx('angry', 'SIS', 1.0)])
cue(t + 0.1, 'note/bass', -6)

# 19. JJ points the way: after them! Mikey at his side
t = beat({'JJ': top('JJ', 'point_side_happy', 'anger', RUNTO, act=[{'t': 0.05, 'pose': 'point_side_happy'}, {'t': 1.6, 'pose': 'angry_fists'}]),
          'MIK': top('MIK', 'angry_fists', 'anger', 'JJ', act=[{'t': 0.15000000000000002, 'pose': 'angry_fists'}, {'t': 1.7, 'pose': 'angry_shout_point'}])},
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
for w in ('BOSS', 'P1'):
    accept(f'vanish {w}@{len(S["shots"])}', 'разбойники удрали («Run!»), их уже нет на месте, координатор 27.11')

turn_toward()
for k in range(7, len(S['shots'])):
    for w in ('JJ', 'SIS', 'MIK', 'V1', 'V2', 'BOSS', 'P1'):
        if w in S['shots'][k - 1]['actors'] and len(S['shots'][k - 1]['actors'][w]['place']) > 3:
            accept(f'ground {w}@{k}', 'стоит на вершине кучи песка (модель кучи)')
            accept(f'wall {w}@{k}', 'стоит на вершине кучи песка, ноги в песке')
finish()
