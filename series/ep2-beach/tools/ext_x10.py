"""x10 «Награда сестре» (after x09, before part8s): back on the festival's stage the host gives the chest of emeralds of
the beach games to the sister, «for the best throw on the beach». She can hardly believe it. JJ: «my sister, the real
hero». She says sorry for the ring of the morning; a hug, Mikey jumps in with his golden spade; the sister: «who wants
watermelon? I'm buying!» (part8s: the snack stand).
"""
from ext_lib import *

part('x10')

def calm(a, b, t0, t1, step=None, face=None):
    """one change of pose over the time, not a twitch between two (the engine's rule fidget; the owner, 25.11: «если
    персонаж что-то делает, он должен это делать»)"""
    out = [{'t': round(t0, 2), 'pose': a}, {'t': round(t0 + (t1 - t0) * 0.55, 2), 'pose': b}]
    if face:
        out[0]['face'] = face
    return out

ST = (75.0, 61.0)                            # the stage (part678.py): the heroes stand on it facing the field (north)
Y = STAGE_Y
POS.update(HOST=(ST[0] + 5.0, ST[1]), SIS=(ST[0] + 0.5, ST[1] + 0.5), JJ=(ST[0] - 2.8, ST[1] + 0.8), MIK=(ST[0] - 6.0, ST[1] + 0.4))
prefer(lambda e: e[2])                       # the lens on the field's side, in front of the stage
SPADE = [hold('spade_gold', scale=0.03)]
UP = {'dy': Y}


def on_stage(who, pose, face, look, act=None, **kw):
    a = A(who, pose, face, look=look, act=act, dy=Y, **kw)
    return a


# 1. wide from the field: the stage, the chest on it, the three and the host; drums
t = beat({'HOST': on_stage('HOST', 'open_palms_explain', 'joy', (ST[0], ST[1] - 10), act=calm('open_palms_explain', 'point_up', 0.0, 4.0, 0.7), props=[hold('megaphone', scale=0.3)]),
          'SIS': on_stage('SIS', 'stand_smile', 'joy', 'HOST'), 'JJ': on_stage('JJ', 'stand_smile', 'joy', 'HOST'),
          'MIK': on_stage('MIK', 'stand_smile', 'joy', 'HOST', props=SPADE)},
         wide('HOST', [ST[0] - 3, 6.0, ST[1] - 30], [ST[0] - 1, 5.5, ST[1]], 48, move='push', amt=0.15),
         [('HOST', 'What a day! And now... the festival chest of emeralds goes to...', 0.3)], establish=True)
for k in range(0, 12):
    cue(t + 2.2 + k * 0.12, 'note/snare', -10)

# 2. the three wait, holding their breath
t = beat({'MIK': on_stage('MIK', 'hands_up_small', 'love', 'HOST', act=calm('hands_up_small', 'stand_worried', 0.0, 2.0, 0.4), props=SPADE)},
         lens('MIK', 'HOST', d=7.6, side=40, dy=Y),
         [('MIK', 'Me? Is it me again?', 0.2)], gaze=False, fx=[fx('sweat', 'MIK', 0.4), fx('hearts', 'MIK', 1.0)])
for k in range(0, 14):
    cue(t + k * 0.12, 'note/snare', -10)

# 3. the host: ...the girl with the best throw on the beach!
t = talk('HOST', '...the girl with the best throw on the beach! JJ\'s sister!', 'SIS', 'point_side_happy', 'joy', alt='open_palms_explain',
         d=9.0, side=40, dy=Y)
S['shots'][-1]['actors']['HOST']['props'] = [hold('megaphone', scale=0.3)]
for k in (0.0, 0.2, 0.4):
    cue(t + 2.6 + k, 'note/trumpet', -6)

# 4. (the scriptwriter's action-x.md, x10 №1, in place of the lines cut by the editor's map) the host mimes the throw:
# a wind-up, a turn on his heel, the throw; he points at her. She points at herself and looks behind her: is it me?
t = beat({'HOST': on_stage('HOST', 'wind_up_r', 'joy', 'SIS', act=[{'t': 0.15, 'turn': 360, 'dur': 0.6}, {'t': 0.8, 'pose': 'throw_up_r'}, {'t': 1.2, 'pose': 'point_side_happy'}]),
          'SIS': on_stage('SIS', 'stand_smile', 'surprise', 'HOST', act=[{'t': 1.2, 'pose': 'hand_on_chest', 'face': 'surprise'}, {'t': 1.6, 'turn': 150, 'dur': 0.3}, {'t': 1.95, 'turn': -150, 'dur': 0.3}])},
         two('HOST', 'SIS', lean=0.2, dy=Y), [], gaze=False, dur=2.4,
         fx=[fx('emote', 'SIS', 1.3, icon='question', dur=0.9)])
cue(t + 0.8, 'entity/player/attack/sweep2', -6)
cue(t + 1.6, 'step/wood1', -10)
accept(f'slide HOST@{len(S["shots"])}', 'ведущий крутится на месте, изображая бросок')
accept(f'hand HOST@{len(S["shots"])}', 'ведущий изображает бросок: рука проходит над головой')
accept(f'slide SIS@{len(S["shots"])}', 'сестра оглядывается через плечо')

# 6. she jumps for joy: I won! I actually won something!
t = talk('SIS', 'I WON! I actually won something!', 'JJ', 'jump_joy', 'laugh', alt='hands_up_small', dy=Y,
         act=[{'t': k, 'lift': 0.5} for k in (0.1, 0.7)] + [{'t': 0.0, 'pose': 'jump_joy'}, {'t': 1.25, 'pose': 'cheer_arms_up'},
                                                            {'t': 1.9, 'pose': 'hand_on_chest', 'face': 'love'}, {'t': 2.5, 'pose': 'point_laugh', 'face': 'laugh'}],   # (the engine's fidget: two poses in turn)
         fx_=[fx('hearts', 'SIS', 0.3), fx('sparkles', 'SIS', 1.0)])
cue(t + 0.1, 'random/orb', -8)
accept(f'ground SIS@{len(S["shots"])}', 'сестра прыгает от радости на сцене')

# 7. (action-x №2) JJ throws open the lid of the chest of emeralds before her: green light on her face; he bows with a
# sweep of his hand
PED = (ST[0], ST[1] - 6.0)                   # the stage's pedestal of emeralds and gold (make-beach.py), the prize
t = beat({'JJ': on_stage('JJ', 'reach_table', 'joy', PED, act=[{'t': 0.3, 'pose': 'hands_up_small'}, {'t': 0.9, 'pose': 'point_side_happy', 'face': 'smug'}, {'t': 1.4, 'pose': 'look_down', 'lift': 0.1, 'dur': 0.4}]),
          'SIS': on_stage('SIS', 'stand_smile', 'surprise', PED, act=[{'t': 0.5, 'pose': 'hand_on_chest', 'face': 'love'}])},
         wide('SIS', [ST[0] - 1.0, Y + 2.6, ST[1] - 8.5], [ST[0] - 1.0, Y + 4.0, ST[1] + 0.5], 50), [], gaze=False, dur=2.2,
         fx=[fx('sparkles', 'SIS', 0.35, color=[60, 230, 90]), fx('sparkles', 'JJ', 0.5, color=[60, 230, 90]), fx('hearts', 'SIS', 1.0)])
cue(t + 0.3, 'random/chestopen', -6)
cue(t + 0.45, 'random/orb', -8)

# 8. she looks down, shy: sorry about the ring
talk('SIS', "You're not so bad either. And sorry about the ring this morning.", 'JJ', 'look_down', 'love', alt='hand_on_chest',
     dy=Y, fx_=[fx('hearts', 'SIS', 1.2)])

# 9. JJ: just don't throw anything at my head again; both laugh
t = beat({'JJ': on_stage('JJ', 'point_laugh', 'laugh', 'SIS', act=calm('point_laugh', 'laugh_bend', 0.0, 4.0, 0.5)),
          'SIS': on_stage('SIS', 'laugh_bend', 'laugh', 'JJ', act=calm('laugh_bend', 'stand_smile', 0.1, 4.0, 0.5))},
         two('JJ', 'SIS', lean=0.15, dy=Y, flip=True), [('JJ', "Just don't throw anything at my head again!"), ('SIS', 'No promises!')],
         gaze=False)

# 10. a hug; Mikey runs in: group hug!
MH = (POS['JJ'][0] - 2.0, POS['JJ'][1])
t = beat({'JJ': on_stage('JJ', 'hug_side_r', 'love', 'SIS', act=calm('hug_side_r', 'hug_tight', 0.0, 3.5, 0.9)),
          'SIS': on_stage('SIS', 'hug_side_l', 'love', 'JJ', act=calm('hug_side_l', 'hug_tight', 0.0, 3.5, 0.9)),
          'MIK': on_stage('MIK', 'run_happy', 'laugh', 'JJ', props=SPADE, act=[{'t': 0.2, 'walk': [list(MH)], 'dur': 0.9, 'run': True}, {'t': 1.2, 'pose': 'hug_side_l', 'lift': 0.4}])},
         wide('JJ', [ST[0] - 2.0, 6.8, ST[1] - 11.0], [ST[0] - 2.4, 5.6, ST[1] + 0.5], 46),
         [('JJ', 'Mikey! You squished us!', 1.7)], gaze=False,   # (the sister's «Thanks, little brother.» cut by the editor's map)
         fx=[fx('hearts', 'JJ', 0.3), fx('hearts', 'MIK', 1.4)])
steps(t + 0.2, 0.9, base='step/wood', gain=-10)
for w in ('JJ', 'SIS', 'MIK'):
    accept(f'wall {w}@{len(S["shots"])}', 'трое обнимаются на сцене')
accept(f'slide MIK@{len(S["shots"])}', 'Майки с разбегу влетает в объятия')
accept(f'ground MIK@{len(S["shots"])}', 'Майки подпрыгивает в объятия')

# 10b. (action-x №3) close: she ruffles his hair; he knocks her hand away and grins
t = beat({'SIS': on_stage('SIS', 'stand_smile', 'joy', 'JJ', act=[{'t': 0.1, 'pose': 'hold_out_r', 'face': 'laugh'}, {'t': 0.8, 'pose': 'stand_smile'}]),
          'JJ': on_stage('JJ', 'stand_smile', 'sad', 'SIS', act=[{'t': 0.15, 'face': 'closed'}, {'t': 0.7, 'pose': 'push_hands', 'face': 'anger'}, {'t': 1.05, 'pose': 'stand_smile', 'face': 'laugh'}])},
         two('SIS', 'JJ', d=7.0, lean=0.1, dy=Y), [], gaze=False, dur=1.6)
cue(t + 0.2, 'step/cloth3', -8)
cue(t + 0.7, 'step/cloth1', -6)

# 11. Mikey holds up his spade: and I still have my golden spade!
POS['MIK'] = MH
talk('MIK', 'Group hug! And I still have my golden spade!', 'JJ', 'hold_item_forward', 'laugh', alt='hands_up_small', dy=Y,
     fx_=[fx('sparkles', 'MIK', 0.2), fx('sparkles', 'MIK', 1.2)])
S['shots'][-1]['actors']['MIK']['props'] = SPADE
cue(S['T'] - 2.0, 'random/levelup', -12)

# 12. (action-x №4) wide: the host claps, the megaphone under his arm; Mikey runs in and hugs the two from behind,
# lifting them off their feet
HUG = (ST[0] - 1.2, ST[1] + 0.6)
POS.update(SIS=(HUG[0] + 1.2, HUG[1]), JJ=(HUG[0] - 1.2, HUG[1]), MIK=(HUG[0], HUG[1] + 1.6))
CLAPS = (0.1, 0.6)
t = beat({'HOST': on_stage('HOST', 'hands_up_small', 'laugh', 'SIS', props=[hold('megaphone', scale=0.3, side='Left')],
                           act=[{'t': k, 'pose': 'hands_up_small' if i % 2 else 'open_palms_explain'} for i, k in enumerate(CLAPS)]),
          'SIS': on_stage('SIS', 'stand_smile', 'joy', 'HOST', act=[{'t': 1.3, 'pose': 'hands_up_small', 'face': 'laugh', 'lift': 0.6, 'dur': 0.8}]),
          'JJ': on_stage('JJ', 'stand_smile', 'joy', 'HOST', act=[{'t': 1.3, 'pose': 'hands_up_small', 'face': 'laugh', 'lift': 0.6, 'dur': 0.8}]),
          'MIK': on_stage('MIK', 'run_happy', 'laugh', 'JJ', at=(HUG[0] - 6.0, HUG[1] + 2.0), props=SPADE,
                          act=[{'t': 0.2, 'walk': [list(POS['MIK'])], 'dur': 1.0, 'run': True}, {'t': 1.25, 'pose': 'hug_tight', 'lift': 0.3, 'dur': 0.8}])},
         wide('HOST', [ST[0] - 8.0, 8.0, ST[1] - 10.0], [ST[0] + 0.5, 5.0, ST[1] + 0.5], 48), [], gaze=False, dur=2.6,
         fx=[fx('hearts', 'MIK', 1.3)])
for k in CLAPS:
    cue(t + k, 'step/cloth2', -8)
cue(t + 1.3, 'random/levelup', -16)
steps(t + 0.2, 1.0, base='step/wood', gain=-10)
for w in ('JJ', 'SIS', 'MIK'):
    for g in ('wall', 'ground', 'slide'):
        accept(f'{g} {w}@{len(S["shots"])}', 'Майки с разбегу обнимает двоих сзади и приподнимает')

# 12b. (action-x №5) from above: the three in a hug turn round on the spot; the spade and the chest glint
t = beat({w: on_stage(w, 'hug_tight' if w == 'MIK' else 'hands_up_small', 'laugh', 'JJ' if w != 'JJ' else 'SIS',
                      act=[{'t': 0.1, 'turn': 300, 'dur': 1.7}], **({'props': SPADE} if w == 'MIK' else {})) for w in ('JJ', 'SIS', 'MIK')},
         wide('MIK', [HUG[0] + 0.5, Y + 11.0, HUG[1] - 5.0], [HUG[0], Y + 1.0, HUG[1] + 0.5], 50), [], gaze=False, dur=2.0,
         fx=[fx('sparkles', 'MIK', 0.3), fx('sparkles', 'SIS', 1.0, color=[60, 230, 90]), fx('hearts', 'JJ', 1.4)])
for k in (0.2, 0.8, 1.4):
    cue(t + k, 'step/wood2', -10)
cue(t + 0.3, 'random/orb', -10)
for w in ('JJ', 'SIS', 'MIK'):
    for g in ('wall', 'slide'):
        accept(f'{g} {w}@{len(S["shots"])}', 'трое в обнимку поворачиваются на месте')
accept(f'hand MIK@{len(S["shots"])}', 'Майки в обнимку поворачивается с лопаткой в руке')

# 13. the sister: now... who wants watermelon? I'm buying! JJ and Mikey: me! me!
t = beat({'SIS': on_stage('SIS', 'point_side_happy', 'joy', 'JJ', act=calm('point_side_happy', 'hands_hips', 0.0, 4.0, 0.7)),
          'JJ': on_stage('JJ', 'hands_up_small', 'laugh', 'SIS', act=[{'t': 1.9, 'pose': 'jump_joy', 'lift': 0.5, 'dur': 0.5}, {'t': 2.45, 'pose': 'hands_up_small'}]),
          'MIK': on_stage('MIK', 'hands_up_small', 'laugh', 'SIS', props=SPADE, act=[{'t': 2.0, 'pose': 'jump_joy', 'lift': 0.5, 'dur': 0.5}, {'t': 2.55, 'pose': 'hands_up_small'}])},
         wide('SIS', [ST[0] - 4.0, 6.6, ST[1] - 14.0], [ST[0] - 2.5, 5.8, ST[1]], 48),
         [('SIS', 'Now... who wants watermelon? I\'m buying!', 0.2), ('JJ', 'Me! Me! Me!', 2.6)],
         fx=[fx('hearts', 'MIK', 2.2)], nosplit=True)   # (the coordinator: a second lens here showed the sister's head; the wide shows all three)
for w in ('JJ', 'MIK'):
    accept(f'ground {w}@{len(S["shots"])}', 'прыгают от радости на сцене')
accept(f'slide JJ@{len(S["shots"])}', 'JJ подпрыгивает от радости на месте')
accept(f'bodies JJ+MIK@{len(S["shots"])}', 'стоят рядом на сцене, руки между телами закрыты телом (ложная, сверено кадрами координатором)')
finish()
