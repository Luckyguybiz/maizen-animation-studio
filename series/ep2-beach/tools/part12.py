"""Parts 1 and 2 of the second video (storyboard.md, shots 1-25): the fin comes for Mikey asleep on his float; JJ runs
along the pier to save him, the sister's life ring knocks him into the sea, the fin turns out to be a pillager's
cardboard fin (only we see it), the sister pulls them both ashore.

The engine has no water: the sea is packed ice; a body in the water stands a block deep in it (dy -2.5, the ice hides
the legs), Mikey sits on the surface on his rubber ring.
"""
import math
from ep2lib import *

part('part12')
MX, MZ = SEA_MIK
BEACH = (12.5, -20.0)                 # JJ and the sister on their towels by the pier's root
FIN_FAR, FIN_NEAR = (MX + 45, MZ - 6), (MX + 7, MZ - 1)
PE = PIER_END
WATER_JJ = (PE[0] + 15, PE[1] + 6)    # JJ in the water east of the pier's end, clear of its posts
FIN_SCALE = 0.14                      # the fin of fine cells (beach-props.shark_fin), 3.5 studs over the water

FIN1 = swim('fin', FIN_FAR, (FIN_NEAR[0] + 14, FIN_NEAR[1] - 3), 2.2, scale=FIN_SCALE)
# 1. wide over the sea, a slow push: Mikey asleep on his ring, a fin cutting towards him from the east (the threat at 1 s)
t = shot(2.2, {
    'MIKF': actor(MX, MZ, 160, 'idle_relaxed', 'closed', act=snore(0.0, 2.2), dy=-1.9),
}, cam('MIKF', [MX - 14, 9.0, MZ + 26], [MX + 3, 1.0, MZ - 1], 50, move='push', amt=0.15),   # the lens aims at Mikey: the focus holds the aim (#145: he was blurred)
    props=FIN1[0], fx=FIN1[1], establish=True)
cue(t, 'ambient/underwater/additions/bubbles1', -14)
cue(t + 0.3, 'note/bass', -6)
cue(t + 1.0, 'note/bass', -5)
cue(t + 1.6, 'note/bass', -4)

FIN2 = swim('fin', (FIN_NEAR[0] + 14, FIN_NEAR[1] - 3), (FIN_NEAR[0] + 6, FIN_NEAR[1] - 2), 1.3, scale=FIN_SCALE)
# 2. low at the water: the fin straight at us
t = shot(1.3, {
    'MIKF': actor(MX, MZ, 160, 'idle_relaxed', 'closed', act=snore(0.0, 1.3), dy=-1.9),
}, cam('MIKF', [MX + 2, 1.2, MZ + 1], [MX + 14, 1.0, MZ - 2], 40),
    props=FIN2[0], fx=FIN2[1])
cue(t + 0.1, 'note/bassattack', -4)
cue(t + 0.7, 'note/bassattack', -3)

FIN3 = swim('fin', (FIN_NEAR[0] + 6, FIN_NEAR[1] - 2), (FIN_NEAR[0] + 3, FIN_NEAR[1] - 1), 1.3, scale=FIN_SCALE)
# 3. Mikey opens an eye, turns to the splash and sees the fin right beside him (the owner, 24.11: he must look at it): the fin beside him
t = shot(1.3, {
    'MIKF': actor(MX, MZ, 230, 'idle_relaxed', 'closed', act=[{'t': 0.25, 'face': 'calm'}, {'t': 0.55, 'face': 'surprise'}] + shake(0.6, 0.7, 2.0), dy=-1.9),
}, cam('MIKF', [MX - 3.5, 4.2, MZ + 9.5], [MX + 3.5, 2.6, MZ - 1], 46),
    props=FIN3[0], fx=FIN3[1] + [fx('sweat', 'MIKF', 0.8)], gaze={'at': [FIN_NEAR[0] + 4, 3.5, FIN_NEAR[1] - 1.5], 'who': ['MIKF']})
cue(t + 0.4, 'note/pling', -5)

# 4. a punch in: he screams, arms up, the ring bounces
t = shot(1.1, {
    'MIKF': actor(MX, MZ, 160, 'idle_relaxed', 'shout', act=[{'t': 0.05, 'pose': 'scream_arms_up', 'lift': 0.5}], dy=-1.9),
}, cam('MIKF', [MX - 0.5, 3.8, MZ + 9.5], [MX + 0.5, 3.0, MZ], 42, punch=0.25, punch_t=0.05, shake=0.45, shake_t=0.1),
    fx=[fx('emote', 'MIKF', 0.05, icon='exclaim', dur=0.9), fx('splash', 'MIKF', 0.3)])
say(t + 0.05, 'MIKF', 'AAAH! SHARK!', 1.0)
cue(t + 0.3, 'liquid/splash', -6)

# 5. the beach (the owner, 24.11: not from behind, more angles): 5a a low wide from the water's edge, the two on their
# towels facing us with the beach behind; 5b JJ close, jolting up; 5c the sister close, pointing out to sea at us
t = shot(0.8, {
    'JJ': actor(BEACH[0], BEACH[1], 0, 'sit_ground', 'joy', act=[{'t': 0.15, 'pose': 'jolt_startle', 'face': 'fear', 'lift': 0.6}]),
    'SIS': actor(BEACH[0] + 4, BEACH[1] + 1, 10, 'sit_ground', 'joy', act=[{'t': 0.25, 'pose': 'jolt_startle', 'face': 'surprise', 'lift': 0.5}]),
}, cam('JJ', [BEACH[0] + 6, 2.2, BEACH[1] - 13], [BEACH[0] + 2, 3.0, BEACH[1]], 46),
    fx=[fx('dust', 'JJ', 0.15, tex='sand')])
cue(t + 0.15, 'note/bass', -5)
t = shot(0.7, {
    'JJ': actor(BEACH[0], BEACH[1], 0, 'jolt_startle', 'fear', act=[{'t': 0.1, 'pose': 'scared_hands_up'}]),
    'SIS': actor(BEACH[0] + 4, BEACH[1] + 1, 10, 'jolt_startle', 'surprise', act=[{'t': 0.1, 'pose': 'scared_hands_up'}] + shake(0.2, 0.5, 2.5)),
}, cam('JJ', [BEACH[0] + 2.0, 4.4, BEACH[1] - 6.5], [BEACH[0] + 0.3, 4.0, BEACH[1]], 40),
    fx=[fx('sweat', 'JJ', 0.1)])
cue(t + 0.1, 'note/bassattack', -5)
t = shot(1.0, {
    'SIS': actor(BEACH[0] + 4, BEACH[1] + 1, 10, 'jolt_startle', 'surprise', act=[{'t': 0.05, 'pose': 'point_forward'}] + shake(0.35, 0.65, 2.2)),
    'JJ': actor(BEACH[0], BEACH[1], 0, 'scared_hands_up', 'fear'),
}, cam('SIS', [BEACH[0] + 6.0, 4.5, BEACH[1] - 6.0], [BEACH[0] + 4, 4.1, BEACH[1] + 1], 40),
    fx=[fx('emote', 'SIS', 0.05, icon='exclaim', dur=0.9)])
say(t + 0.05, 'SIS', 'Mikey!', 0.8)

FIN6 = swim('fin', (MX + 8, MZ - 7), (MX - 8, MZ - 7), 1.8, scale=FIN_SCALE)
# 6. wide from the shore: the fin circles the ring, Mikey spins round crying
t = shot(1.8, {
    'MIKF': actor(MX, MZ, 160, 'idle_relaxed', 'cry', act=[{'t': 0.0, 'pose': 'scared_hands_up'}, {'t': 0.2, 'turn': 200, 'dur': 1.5}], dy=-1.9),
}, cam('MIKF', [MX - 6, 6.0, MZ + 22], [MX, 1.0, MZ], 44),
    props=FIN6[0], fx=FIN6[1] + [fx('tears', 'MIKF', 0.1, dur=1.6)])
say(t + 0.1, 'MIKF', 'Help! Heeelp!', 1.5)

# 7. JJ, close: fists clenched, he sets off
t = shot(1.4, {
    'JJ': actor(BEACH[0], BEACH[1], 0, 'scared_hands_up', 'anger', act=[{'t': 0.15, 'pose': 'fist_pump'}, {'t': 0.9, 'turn': -60, 'dur': 0.3, 'pose': 'run_happy'}]),
}, cam('JJ', [BEACH[0] + 1.5, 4.6, BEACH[1] - 6.5], [BEACH[0], 4.2, BEACH[1]], 40, punch=0.2, punch_t=0.15),
    fx=[fx('emote', 'JJ', 0.1, icon='exclaim', dur=0.8)])
say(t + 0.15, 'JJ', "Hang on, Mikey!", 1.0)

# 8. tracking from the side: JJ runs onto the pier
t = shot(1.8, {
    'JJ': actor(5.0, -24.0, 0, 'run_happy', 'anger', act=[{'t': 0.0, 'walk': [[5.0, -56.0]], 'dur': 1.8, 'run': True}], dy=2.5),
}, cam('JJ', [16.0, 5.0, -34.0], [5.0, 3.8, -40.0], 46, move='pull', amt=0.25))
for k in range(0, 18, 3):
    cue(t + k / 10, f'step/wood{1 + (k // 3) % 6}', -10)
accept('slide JJ@9', 'JJ поворачивается на месте и срывается в бег')
accept('slide JJ@10', 'бег по доскам пирса: шаги идут быстрее, чем видно по ногам с этого угла')

# 9. wide: he runs along the pier to its end
t = shot(1.5, {
    'JJ': actor(5.0, -60.0, 0, 'run_happy', 'anger', act=[{'t': 0.0, 'walk': [[5.0, -94.0]], 'dur': 1.5, 'run': True}], dy=2.5),
    'MIKF': actor(MX, MZ, 160, 'idle_relaxed', 'cry', act=[{'t': 0.0, 'pose': 'scared_hands_up'}], dy=-1.9),
}, cam('JJ', [-6.0, 9.0, -48.0], [22.0, 2.0, -80.0], 50), back=True)   # (the manager, #170: he ran at the lens looking into it, and Mikey was nowhere): from behind him, over the pier, Mikey crying on his duck out to sea at the right, the way JJ runs
for k in range(0, 15, 3):
    cue(t + k / 10, f'step/wood{1 + (k // 3) % 6}', -10)

def k_now():
    return len(S['shots'])


RING = 0.09                            # the duck float (beach-props.duckring: the owner, 25.11, #89: «круг сделать как уточку»), about 4 studs across
# the float worn round JJ's waist once it has landed on him (#89, #90: it stays on him, he swims in it): on his body, so it
# goes where he goes; the duck's head at his left side, clear of his face (the lenses of these shots are on his right)
DUCK = {'kind': 'duckring', 'part': 'Torso', 'at': [0, -0.45, 0], 'scale': RING, 'turn': [0, 0, 0]}
DUCK_WET = {'kind': 'duckring', 'part': 'Torso', 'at': [0, 0.15, 0], 'scale': RING, 'turn': [0, 0, 0]}   # in the water: at the waterline
NECK = [PE[0], 5.5, PE[1] + 3]         # where the ring sits round JJ's neck at the pier's end

# 10. the sister grabs the life ring from the lifeguard's post, a bright idea
t = shot(1.3, {
    'SIS': actor(BEACH[0] + 4, BEACH[1] + 1, 0, 'stand_smile', 'smug', act=[{'t': 0.85, 'pose': 'wind_up_r', 'face': 'joy'}],
                 props=[{'kind': 'duckring', 'hand': 'Right', 'scale': 0.07}]),
}, cam('SIS', [BEACH[0] + 9.0, 4.2, BEACH[1] - 5.5], [BEACH[0] + 4.4, 3.4, BEACH[1] + 1], 46),
    fx=[fx('emote', 'SIS', 0.1, icon='idea', dur=1.0)])
cue(t + 0.1, 'random/pop', -6)
accept(f'wall SIS@{k_now()}', 'сестра держит спасательный круг у руки')

# 11. the throw: the ring spins off over the beach in a high arc; far off on the pier's end JJ looks out to sea for Mikey
# (the owner, 24.11: JJ was gone from the pier in this shot; the manager, #171: he stood in a pose nobody could read)
t = shot(1.0, {
    'SIS': actor(BEACH[0] + 4, BEACH[1] + 1, 0, 'wind_up_r', 'joy', act=[{'t': 0.15, 'pose': 'throw_up_r'}]),
    'JJ': actor(PE[0], PE[1] + 3, 0, 'stand_worried', 'worry', dy=2.5, life=False),
}, cam('SIS', [BEACH[0] - 4, 5.0, BEACH[1] + 9], [BEACH[0] - 2, 5.0, BEACH[1] - 30], 50), back=True,   # over her shoulder to the pier: the throw and JJ far off (the lens had gone round to her face, the pier behind it)
    gaze={'at': [MX, 1.0, MZ], 'who': ['JJ']},
    props=[prop('duckring', [BEACH[0] + 4.5, 5.0, BEACH[1] - 0.5], to=[BEACH[0] + 2, 13, BEACH[1] - 30], tm=0.2, dur=0.8, arc=6, spin=720, scale=RING)])
cue(t + 0.2, 'entity/player/attack/sweep1', -6)

# 12. the ring whirls down at JJ standing at the end
# (the manager, 26.11, #66: «he must look the other way, at the water, looking for Mikey; he must not know yet that
# something flies at him»; #91: «no shark in the background»): from behind him over his shoulder to the sea, Mikey crying
# on his duck far off and the fin circling him; JJ peers out for him, the ring coming down on him from over the lens.
# (#114: no shake, no breathing nod of the head)
_J12 = (PE[0], PE[1] + 3)
_D12 = (SEA_MIK[0] - _J12[0], SEA_MIK[1] - _J12[1])
_U12 = (_D12[0] / math.hypot(*_D12), _D12[1] / math.hypot(*_D12))
FIN12 = swim('fin', (MX + 7, MZ + 1), (MX + 1, MZ + 7), 1.3, scale=FIN_SCALE)
# (the owner, 26.11, #297: «не понятно зачем этот кадр, он смотрит в бок»: JJ stood still with his back to us for the
# whole shot and the duck flew above the frame from start to end, 1.8 s with nothing seen to happen. Now the line he
# says over it, «Mikey? Where are you?», is acted: he looks left, then right, then spots Mikey and points at him, and the
# duck is seen: it comes in at the top of the frame from the beach side at 0.7 s and falls to just over his head at the
# cut to the bonk. The lens further back and a little up, for the sky the duck falls through.)
t = shot(1.3, {
    'JJ': actor(*_J12, yaw_to(_J12, SEA_MIK), 'stand_worried', 'worry', dy=2.5, life=False,
                act=[{'t': 0.1, 'pose': 'look_left', 'dur': 0.4}, {'t': 0.7, 'pose': 'look_right', 'dur': 0.45},   # (glances of 0.25 s: the check's jerk)
                     {'t': 1.3, 'pose': 'point_forward', 'face': 'surprise', 'dur': 0.2}]),
    'MIKF': actor(MX, MZ, 160, 'idle_relaxed', 'cry', act=[{'t': 0.0, 'pose': 'scared_hands_up'}], dy=-1.9),
}, cam('JJ', [_J12[0] - 16 * _U12[0] - 4 * _U12[1], 5.0, _J12[1] - 16 * _U12[1] + 4 * _U12[0]], [_J12[0] + 0.3 * _D12[0], 8.5, _J12[1] + 0.3 * _D12[1]], 50, back=True), back=True, yaw_ok=True,   # behind him on the line to Mikey: JJ's back low left of the middle, Mikey and the fin beyond, the sky over him for the duck
    # (the `back` of the lens too: the engine turns the hero of a shot to the lens unless its lens says `back`, and the
    # shot's `back` is only ep2lib's; he stood half turned to us with his head over his shoulder to the sea, #297)
    keep_hands=True,                  # (he points straight out at Mikey: from behind the hand is not before his face)
    props=[prop('duckring', [PE[0] + 9, 28, PE[1] + 22], to=[PE[0], 10.2, PE[1] + 3], tm=0.0, dur=1.3, arc=0.5, spin=900, scale=RING)] + FIN12[0],
    fx=FIN12[1])
cue(t + 0.7, 'entity/player/attack/sweep2', -8)   # (as the duck comes into the frame)

# 13. BONK (the owner, 24.11: the ring should hit him funnier, bounce off him): it smacks his head, he squashes, the ring
# bounces up off him, spins and drops round his neck
t = shot(1.0, {
    'JJ': actor(PE[0], PE[1] + 3, 0, 'look_up', 'surprise', act=[{'t': 0.2, 'pose': 'jolt_startle', 'face': 'dizzy', 'lift': 0.3}] + shake(0.45, 0.55, 3.0), dy=2.5,
                wear=[dict(DUCK, t0=0.85)]),
}, cam('JJ', [PE[0] + 5.5, 7.6, PE[1] + 10], [PE[0], 7.0, PE[1] + 3], 42, punch=0.3, punch_t=0.2, shake=0.4, shake_t=0.2),
    props=[prop('duckring', [PE[0], 14, PE[1] + 3], to=[PE[0], 8.2, PE[1] + 3], tm=0.0, dur=0.2, spin=200, scale=RING, t1=0.2),
           prop('duckring', [PE[0], 8.2, PE[1] + 3], to=[PE[0] + 0.6, 11.5, PE[1] + 3.4], tm=0.2, dur=0.3, ease='out', spin=300, scale=RING, t0=0.2, t1=0.5),
           prop('duckring', [PE[0] + 0.6, 11.5, PE[1] + 3.4], to=NECK, tm=0.5, dur=0.35, ease='in', spin=200, scale=RING, t0=0.5, t1=0.85)],
    fx=[fx('crit', 'JJ', 0.2, count=12), fx('dizzy', 'JJ', 0.3, dur=0.7)])
cue(t + 0.2, 'random/anvil_land', -8)
cue(t + 0.85, 'random/pop', -4)
k = k_now()
accept(f'wall lifering@{k}', 'круг отскакивает от головы JJ и падает ему на шею')
accept(f'wall JJ@{k}', 'круг падает JJ на шею')

# 14. he teeters at the edge, arms whirling, and falls back off the pier, the ring round his neck
t = shot(1.3, {
    'JJ': actor(PE[0], PE[1] + 3, 0, 'jolt_startle', 'dizzy', act=busy('scared_hands_up', 'hands_up_small', 0.0, 0.65, 0.15) +
                [{'t': 0.7, 'pose': 'fall_back', 'face': 'fear', 'move': [9.0, 0.0], 'dur': 0.5, 'lift': 0.7}], dy=2.5, wear=[DUCK]),
}, cam('JJ', [PE[0] + 18, 5.0, PE[1] + 10], [PE[0] + 4, 4.0, PE[1] + 3], 44, shake=0.35, shake_t=0.75),
    fx=[fx('sweat', 'JJ', 0.1)])
cue(t + 0.1, 'note/didgeridoo', -8)
k = k_now()
accept(f'slide JJ@{k}', 'JJ крутит руками на краю и падает с пирса: его относит вбок')
accept(f'ground JJ@{k}', 'JJ падает с пирса в воду')
accept(f'wall JJ@{k}', 'JJ падает с пирса в воду')
accept(f'wall lifering@{k}', 'круг падает с JJ в воду')

# 15. low at the water (the owner, 24.11: a funny fall with the effects of a splash): a tower of spray, the ring bobbing
SPL = [PE[0] + 9, SEA_Y + 0.2, PE[1] + 3]
t = shot(1.1, {
    # (the manager, #115: the duck must stay on him, it floated off): he bobs up in the spray, the duck round him
    'JJ': actor(PE[0] + 9, PE[1] + 3, 0, 'tread_a', 'fear', act=busy('tread_a', 'tread_b', 0.0, 3.0, 0.3), dy=-2.6, wear=[DUCK_WET]),
}, cam('JJ', [PE[0] + 17, 3.6, PE[1] + 12], [PE[0] + 9, 3.0, PE[1] + 3], 44, shake=0.5, shake_t=0.05),
    fx=[{'type': 'splash', 't': 0.05, 'at': SPL, 'count': 30, 'fall': 0}, {'type': 'splash', 't': 0.25, 'at': SPL, 'count': 20},
        {'type': 'poof', 't': 0.1, 'at': [SPL[0], SPL[1] + 1.5, SPL[2]], 'count': 12, 'color': [235, 245, 255]},
        {'type': 'splash', 't': 0.6, 'at': SPL, 'count': 10}])
cue(t + 0.05, 'liquid/heavy_splash', -2)
accept(f'wall lifering@{k_now()}', 'круг качается на воде')
accept(f'hand JJ@{k_now()}', 'JJ в воде в своей уточке, брызги')
for g in ('wall', 'ground', 'slide'):
    accept(f'{g} JJ@{k_now()}', 'JJ в воде по грудь в уточке')
cue(t + 0.4, 'liquid/splash2', -8)

# 16. the sister: oops (her hand beside her mouth, the face clear)
t = shot(1.3, {
    'SIS': actor(BEACH[0] + 4, BEACH[1] + 1, 0, 'throw_up_r', 'surprise', act=[{'t': 0.2, 'pose': 'shocked_freeze'}] + shake(0.6, 0.6, 1.5)),
}, cam('SIS', [BEACH[0] + 6, 4.6, BEACH[1] - 6.5], [BEACH[0] + 4, 4.2, BEACH[1] + 1], 40),
    fx=[fx('sweat', 'SIS', 0.2)])
say(t + 0.3, 'SIS', 'Oops...', 0.8)

# 17. JJ bursts up in the water by the pier, the ring round his neck, spitting a jet of water, dripping wet
HEAD = [WATER_JJ[0], 5.4, WATER_JJ[1] - 0.6]
t = shot(1.8, {
    'JJ': actor(*WATER_JJ, 180, 'angry_fists', 'anger', act=[{'t': 0.0, 'lift': 0.6}] + busy('angry_fists', 'shrug', 0.5, 1.8, 0.5), dy=-2.5, wear=[DUCK_WET]),
}, cam('JJ', [WATER_JJ[0] - 2, 5.6, WATER_JJ[1] + 8], [WATER_JJ[0], 2.4, WATER_JJ[1]], 42),
    fx=[{'type': 'splash', 't': 0.0, 'at': [WATER_JJ[0], SEA_Y + 0.2, WATER_JJ[1]], 'count': 16},
        {'type': 'splash', 't': 0.35, 'at': HEAD, 'count': 8, 'fall': 3},
        fx('sweat', 'JJ', 0.3, color=[90, 160, 255], count=7), fx('sweat', 'JJ', 1.0, color=[90, 160, 255], count=6),
        fx('angry', 'JJ', 0.5)])
cue(t, 'liquid/splash2', -6)
cue(t + 0.35, 'liquid/splash', -10)
say(t + 0.5, 'JJ', 'Thanks a lot, sis!', 1.2)
accept(f'wall lifering@{k_now()}', 'круг на шее JJ')

# 18. wide: the fin turns to JJ; he freezes
FIN16 = swim('fin', (WATER_JJ[0] + 26, WATER_JJ[1] - 4), (WATER_JJ[0] + 9, WATER_JJ[1]), 1.6, scale=FIN_SCALE)
t = shot(1.6, {
    'JJ': actor(*WATER_JJ, -90, 'angry_fists', 'fear', act=[{'t': 0.6, 'pose': 'scared_hands_up'}] + shake(0.7, 0.9, 2.5), dy=-2.5, wear=[DUCK_WET]),
}, cam('JJ', [WATER_JJ[0] + 2, 6.0, WATER_JJ[1] + 17], [WATER_JJ[0] + 6, 1.5, WATER_JJ[1]], 46),
    props=FIN16[0], fx=FIN16[1])
cue(t + 0.2, 'note/bass', -4)
cue(t + 0.8, 'note/bass', -3)

S['shots'][-1]['yaw_ok'] = True       # staged in the engine's way of yaw (25.11)
# 19. close: his eyes huge
t = shot(0.9, {
    'JJ': actor(*WATER_JJ, -90, 'scared_hands_up', 'fear', act=shake(0.0, 0.9, 3.0), dy=-2.5, wear=[DUCK_WET]),
}, cam('JJ', [WATER_JJ[0] + 4.5, 2.3, WATER_JJ[1] + 2.5], [WATER_JJ[0], 1.6, WATER_JJ[1]], 40, punch=0.25, punch_t=0.0),
    fx=[fx('sweat', 'JJ', 0.0)])

S['shots'][-1]['yaw_ok'] = True       # staged in the engine's way of yaw (25.11)
# 20. the chase (the owner, 24.11: he sees the shark and swims off, they go round in a circle after him; 25.11, #91: the
# shark never vanishes, it moves all the time; #94: they swim): from above, JJ swims crawl round in a ring in his duck
# float, the fin one step behind him the whole shot
import math as _m
CC, CR = (WATER_JJ[0] + 4, WATER_JJ[1] - 5), 7.0
ring_pts = [(CC[0] + CR * _m.cos(_m.radians(a)), CC[1] + CR * _m.sin(_m.radians(a))) for a in range(135, 135 + 361, 45)]
CHASE = 2.8
step = CHASE / (len(ring_pts) - 1)
fin_way = [(CC[0] + CR * _m.cos(_m.radians(a)), CC[1] + CR * _m.sin(_m.radians(a))) for a in range(90, 90 + 361, 45)]
fin_props, fin_fx = [], []
for i in range(len(fin_way) - 1):
    p_, f_ = swim('fin', fin_way[i], fin_way[i + 1], step, t0=i * step, scale=FIN_SCALE, seg=step, arc=0.05, splash=0.35)
    if i:
        p_[0]['t0'] = round(i * step, 3)
    if i < len(fin_way) - 2:
        p_[0]['t1'] = round((i + 1) * step, 3)
    else:
        p_[0].pop('t1', None)             # the last piece stays where it ends: the fin never leaves the shot
    fin_props += p_
    fin_fx += f_
t = shot(CHASE + 0.3, {
    'JJ': actor(ring_pts[0][0], ring_pts[0][1], 90, 'swim_a', 'fear',
                act=[{'t': 0.0, 'walk': [list(p) for p in ring_pts[1:]], 'dur': CHASE, 'run': True}] + busy('swim_a', 'swim_b', 0.0, CHASE + 0.3, 0.28),
                dy=-2.0, wear=[DUCK_WET]),
}, cam('JJ', [CC[0] + 6, 16.0, CC[1] + 15], [CC[0], 1.0, CC[1]], 50),
    props=fin_props, fx=fin_fx + [{'type': 'splash', 't': round(0.1 + q * 0.3, 2), 'on': 'JJ', 'count': 7} for q in range(10)])
for q in range(7):
    cue(t + 0.2 + q * 0.4, f'liquid/swim{1 + q % 4}', -9)
k = k_now()
for g in ('slide', 'wall', 'ground'):
    accept(f'{g} JJ@{k}', 'JJ плывёт кругами в воде, ноги в воде')
accept(f'wall fin@{k}', 'пена следа плавника')
accept(f'hand JJ@{k}', 'плавник проплывает между JJ и объективом')
accept(f'sight JJ@{k}', 'плавник проплывает между JJ и объективом')

# 20b. (the owner, #237: show him coming up out of the water, so it is clear it was him): only the fin cuts the water
# towards the lens and stops; in the next shot he bursts up under it
B_FROM = (BX0 := WATER_JJ[0] + 9) + 6, WATER_JJ[1] + 1 + 3
t = shot(1.4, {
    'BOSSW': actor(*B_FROM, yaw_to(B_FROM, (WATER_JJ[0] + 9, WATER_JJ[1] + 1)), 'swim_a', 'smug', act=[{'t': 0.0, 'move': [-6.0, -3.0], 'dur': 1.0}], dy=-4.6,
                   wear=[{'kind': 'fin_helmet', 'part': 'Head', 'at': [0, 0.85, 0.1], 'scale': 0.1, 'turn': [0, -90, 0]}]),
}, cam('BOSSW', [WATER_JJ[0] + 9 - 4.0, 2.2, WATER_JJ[1] + 1 - 5.4], [WATER_JJ[0] + 9 + 3, 0.8, WATER_JJ[1] + 1 + 1.5], 44), back=True,   # three quarters ahead of the fin: it comes at us side on
    fx=[{'type': 'splash', 't': round(0.1 + q * 0.3, 2), 'on': 'BOSSW', 'count': 6} for q in range(4)])
cue(t + 0.1, 'liquid/swim2', -8)
cue(t + 1.1, 'ambient/underwater/additions/bubbles4', -10)
k = k_now()
for g in ('slide', 'wall', 'ground'):
    accept(f'{g} BOSSW@{k}', 'главарь плывёт под водой, над водой только плавник на шлеме')
accept(f'sight BOSSW@{k}', 'главарь под водой, видно только плавник на шлеме')
S['shots'][-1]['yaw_ok'] = True       # staged in the engine's way of yaw

# 21. the reveal, for us only: the boss comes up out of the water, the fin fixed on the top of his helmet (#92: worn on
# his head, so it is clear the fin was him all along), a snorkel and a ring; he winks at the lens
BX, BZ = WATER_JJ[0] + 9, WATER_JJ[1] + 1
FIN_HAT = {'kind': 'fin_helmet', 'part': 'Head', 'at': [0, 0.85, 0.1], 'scale': 0.1, 'turn': [0, -90, 0]}
t = shot(2.0, {
    'BOSSW': actor(BX, BZ, 160, 'evil_rub_hands', 'smug', act=[{'t': 0.0, 'lift': 0.8, 'dur': 0.5}] + busy('evil_rub_hands', 'arms_crossed_smug', 0.3, 2.0, 0.5),
                   dy=-2.5, wear=[FIN_HAT]),
}, cam('BOSSW', *lens((BX, BZ), (BX - 0.34, BZ + 0.94), 6.5, 2.6, 2.0, aim=2.6), 42, move='push', amt=0.15),   # (the manager, #173: it was not clear what happened) before him, he in the middle of the frame, the fin on his helmet against the sky
    fx=[fx('emote', 'BOSSW', 0.8, icon='like', dur=1.0), {'type': 'splash', 't': 0.0, 'on': 'BOSSW', 'count': 12}, {'type': 'splash', 't': 0.3, 'on': 'BOSSW', 'count': 6}])
say(t + 0.4, 'BOSSW', 'Hehehe...', 1.2)
cue(t + 0.1, 'mob/pillager/idle1', -4)
cue(t + 0.0, 'liquid/splash', -8)
accept(f'wall BOSSW@{k_now()}', 'главарь в воде по пояс')
S['shots'][-1]['yaw_ok'] = True       # staged in the engine's way of yaw (25.11)

# 22. wide: he swims off to the rocks, only his head and the fin over the water, turned the way he swims, JJ staring
# after him (the fin goes with him: it is his)
BOSS_TO = (BX + 26, BZ - 5)
t = shot(1.4, {
    'JJ': actor(*WATER_JJ, -90, 'scared_hands_up', 'fear', act=shake(0.0, 1.3, 2.0), dy=-2.5, wear=[DUCK_WET]),
    'BOSSW': actor(BX, BZ, yaw_to((BX, BZ), BOSS_TO), 'swim_a', 'smug', act=[{'t': 0.05, 'walk': [list(BOSS_TO)], 'dur': 1.35, 'run': True}] + busy('swim_a', 'swim_b', 0.0, 1.4, 0.3),
                   dy=-2.6, wear=[FIN_HAT]),
}, cam('JJ', [WATER_JJ[0] + 3, 6.0, WATER_JJ[1] + 16], [WATER_JJ[0] + 9, 1.5, WATER_JJ[1]], 48),
    fx=[{'type': 'splash', 't': round(0.1 + q * 0.25, 2), 'on': 'BOSSW', 'count': 6} for q in range(6)])
cue(t + 0.1, 'liquid/swim1', -6)
cue(t + 0.7, 'liquid/swim2', -8)
k = k_now()
for g in ('slide', 'wall', 'ground'):
    accept(f'{g} BOSSW@{k}', 'главарь плывёт, в воде видны голова и плавник')
accept(f'sight JJ@{k}', 'главарь проплывает между JJ и объективом')

S['shots'][-1]['yaw_ok'] = True       # staged in the engine's way of yaw (25.11)
# 23. JJ looks round: nobody; a shrug
t = shot(1.4, {
    'JJ': actor(*WATER_JJ, -120, 'scared_hands_up', 'worry', act=[{'t': 0.1, 'pose': 'look_left'}, {'t': 0.6, 'pose': 'look_right'}, {'t': 1.0, 'pose': 'shrug'}], dy=-2.5, wear=[DUCK_WET]),
}, cam('JJ', [WATER_JJ[0] + 5, 3.4, WATER_JJ[1] + 7], [WATER_JJ[0], 2.6, WATER_JJ[1]], 40),
    fx=[fx('emote', 'JJ', 0.9, icon='question', dur=0.6)])
say(t + 0.9, 'JJ', 'Huh?', 0.5)

S['shots'][-1]['yaw_ok'] = True       # staged in the engine's way of yaw (25.11)
# 24. Mikey paddles over and hugs him, crying with joy; the two look at each other (the owner, 24.11)
t = shot(1.8, {
    'JJ': actor(*WATER_JJ, -90, 'shrug', 'surprise', act=[{'t': 0.9, 'pose': 'hug_side_r', 'face': 'joy'}], dy=-2.5, wear=[DUCK_WET]),
    'MIKF': actor(WATER_JJ[0] + 7, WATER_JJ[1], 90, 'idle_relaxed', 'cry', act=[{'t': 0.0, 'move': [-4.6, 0.0], 'dur': 0.8}, {'t': 0.8, 'pose': 'hug_tight'}], dy=-1.9),
}, cam('JJ', [WATER_JJ[0] + 1.2, 3.6, WATER_JJ[1] + 7.5], [WATER_JJ[0] + 1.6, 2.6, WATER_JJ[1]], 44),
    fx=[fx('tears', 'MIKF', 0.0, dur=1.6), fx('hearts', 'MIKF', 1.0)], gaze={'on': 'JJ', 'who': ['MIKF']})
say(t + 0.8, 'MIKF', 'JJ! You saved me!', 1.0)
accept(f'slide MIKF@{k_now()}', 'Майки подплывает на кольце: скользит по воде, не идёт')

S['shots'][-1]['yaw_ok'] = True       # staged in the engine's way of yaw (25.11)
# 25. from above: the sister pulls both ashore on the ring's rope
t = shot(1.6, {
    'JJ': actor(WATER_JJ[0] + 2, -48.0, 180, 'swim_a', 'joy', act=[{'t': 0.0, 'move': [0.0, 8.5], 'dur': 1.6}] + busy('swim_a', 'swim_b', 0.0, 1.6, 0.27), dy=-2.0, wear=[DUCK_WET]),
    'MIKF': actor(WATER_JJ[0] + 4.8, -47.0, 165, 'idle_relaxed', 'joy', act=[{'t': 0.15, 'move': [0.0, 5.5], 'dur': 1.45}] + busy('dig', 'idle_relaxed', 0.0, 1.6, 0.4), dy=-1.9),
    # (the manager, #189: she looked away from the water): she faces the sea and hauls the rope, hand over hand
    'SIS': actor(WATER_JJ[0] + 3, -18.0, 0, 'pull_back', 'joy'),
}, cam('JJ', [WATER_JJ[0] + 16, 11.0, -6.0], [WATER_JJ[0] + 3, 0, -32.0], 54), back=True)   # the lens on JJ coming in: the engine turns the hero of a shot to the lens, and she must face the sea   # over her shoulder: the two coming in to her
cue(t + 0.1, 'liquid/swim3', -8)
k = k_now()
for w in ('JJ', 'MIKF'):
    accept(f'slide {w}@{k}', 'JJ и Майки едут к берегу на верёвке')

# 26. the three on the sand, all turned to JJ, who drips (the owner, 24.11: they talk to each other, they look at him)
SH = (WATER_JJ[0] + 3, -22.0)
t = shot(1.8, {
    'JJ': actor(SH[0], SH[1], 180, 'sad_slump', 'sad', act=[{'t': 0.3, 'turn': 25, 'dur': 0.25}, {'t': 0.6, 'turn': -25, 'dur': 0.25}, {'t': 1.1, 'pose': 'shrug'}]),   # he shakes the water off, then shrugs
    'MIKF': actor(SH[0] - 3.4, SH[1] + 0.5, 110, 'stand_smile', 'joy', act=[{'t': 0.3, 'pose': 'fist_pump'}, {'t': 1.2, 'pose': 'stand_smile'}]),   # Mikey cheers once
    'SIS': actor(SH[0] + 3.4, SH[1] + 0.5, 250, 'stand_smile', 'joy', act=[{'t': 0.5, 'pose': 'hand_to_mouth', 'face': 'laugh'}]),   # she hides a laugh
}, cam('JJ', [SH[0] + 1, 4.6, SH[1] + 11], [SH[0], 3.6, SH[1]], 44),
    fx=[fx('sweat', 'JJ', 0.2, color=[90, 160, 255], count=6), fx('sweat', 'JJ', 0.9, color=[90, 160, 255], count=6), fx('tears', 'JJ', 0.4, dur=1.0)],
    gaze={'on': 'JJ', 'who': ['MIKF', 'SIS']})
cue(t + 0.2, 'block/beehive/drip1', -4)
cue(t + 0.8, 'block/beehive/drip2', -4)

# 27. the sister smiles awkwardly at him: sorry
t = shot(1.3, {
    'SIS': actor(SH[0] + 3.4, SH[1] + 0.5, 200, 'stand_smile', 'joy', act=busy('hand_on_chest', 'stand_smile', 0.1, 1.3, 0.5)),
}, cam('SIS', [SH[0] + 2.0, 4.5, SH[1] + 7.5], [SH[0] + 3.4, 4.3, SH[1] + 0.5], 40),
    fx=[fx('sweat', 'SIS', 0.1)])
say(t + 0.1, 'SIS', 'Hehe... sorry, JJ!', 1.1)

# 28. (the owner, 26.11, #238: a strange little scene, not interesting): JJ, dripping, shakes the water off like a dog,
# the spray flies all over the sister; she squeals and shields herself, then the two of them burst out laughing
t = shot(2.6, {
    'JJ': actor(SH[0], SH[1], 160, 'angry_fists', 'anger', act=[{'t': 0.2, 'turn': 30, 'dur': 0.12}, {'t': 0.32, 'turn': -60, 'dur': 0.16}, {'t': 0.48, 'turn': 60, 'dur': 0.16}, {'t': 0.64, 'turn': -30, 'dur': 0.12},
                                                              {'t': 1.0, 'pose': 'laugh_bend', 'face': 'laugh'}]),
    'SIS': actor(SH[0] + 3.4, SH[1] + 0.5, 230, 'stand_smile', 'joy', act=[{'t': 0.3, 'pose': 'flinch_cover', 'face': 'surprise'}, {'t': 1.1, 'pose': 'laugh_bend', 'face': 'laugh'}]),
}, cam('JJ', [SH[0] - 3.0, 4.6, SH[1] + 9.0], [SH[0] + 1.6, 3.8, SH[1]], 42),
    fx=[{'type': 'splash', 't': round(0.2 + k * 0.15, 2), 'on': 'JJ', 'count': 14} for k in range(4)] + [fx('sweat', 'SIS', 0.45, color=[90, 160, 255], count=10)],
    gaze={'on': 'JJ', 'who': ['SIS']})
cue(t + 0.2, 'liquid/splash', -10)
cue(t + 0.4, 'block/beehive/drip1', -6)
say(t + 1.0, 'JJ', 'Hahaha!', 0.9)
cue(t + 0.8, 'random/levelup', -16)

for k in (5, 7):
    accept(f'slide JJ@{k}', 'JJ вскакивает с полотенца и разворачивается к пирсу')
accept('slide SIS@5', 'сестра вскакивает с полотенца')
for k in (4, 8):
    accept(f'slide MIKF@{k}', 'Майки сидит на надувном кольце на воде, его крутит и подбрасывает')

exec(action('part12'))
accept('hand SIS@12', 'сестра замахивается уточкой для броска: уточка на миг у лица')
accept('hand BOSSW@23', 'плавник надет на шлем главаря: он над лицом, лицо видно')
done()
