"""Two more scenes of the second video (to bring it towards the storyboard's length with story, not padding):

part4m, after the start of the contest: Mikey builds alone and honestly. His first tower falls over, he trips with a
    bucket of water and soaks himself, then makes his lump with a flag; a gull lands on the flag and he shoos it off.
    This is what the host rewards in part 7-8 («you built it yourself»).
part8s, after the prize-giving: the three buy watermelon at the snack stand with an emerald; a gull snatches Mikey's
    slice; he chases it into the sea and flops onto his ring, which is how he is out on the water at sunset (part 8b).
"""
from ep2lib import *

# ================================================================ part 4m: Mikey builds alone
part('part4m')
C2 = (77.5, 7.5)
M = (C2[0] - 4.2, C2[1] + 0.5)
SEA_EDGE = (C2[0] + 2, -21.0)

# 1. Mikey kneels and pats up a little tower: step one
# (the first shot of the part is a wide one, the standard's establishing: the contest field with Mikey alone on it)
t = shot(2.1, {'MIK': actor(*M, 90, 'dig', 'joy', act=busy('dig', 'push_hands', 0.0, 2.1, 0.4))},
         cam('MIK', [M[0] - 12, 10.0, M[1] + 19], [C2[0] - 1, 1.8, C2[1]], 50),
         props=[prop('tower_fall', [C2[0], -3.0, C2[1]], to=[C2[0], 0, C2[1]], tm=0.2, dur=1.2, scale=0.22, ease='out')],
         fx=[fx('crumbs', 'MIK', 0.3, tex='sand'), fx('crumbs', 'MIK', 1.0, tex='sand')])
say(t + 0.3, 'MIK', 'Step one... a tower!', 1.3)
cue(t + 0.3, 'block/sand/sand4', -6)
accept('wall tower_fall@1', 'башенка поднимается из песка, пока Майки её лепит')

# 2. it leans... and falls flat; Mikey: nooo
t = shot(1.6, {'MIK': actor(*M, 90, 'push_hands', 'surprise', act=[{'t': 0.6, 'pose': 'shocked_freeze', 'face': 'cry'}])},
         cam('MIK', [M[0] - 6.5, 4.2, M[1] + 6], [M[0] - 1.8, 2.8, M[1]], 46, shake=0.3, shake_t=0.5),
         props=[prop('tower_fall', [C2[0], 0, C2[1]], to=[C2[0] + 2.4, -1.4, C2[1] + 0.4], tm=0.2, dur=0.35, spin=40, scale=0.22, t1=0.6)],
         fx=[fx('poof', 'MIK', 0.55), fx('tears', 'MIK', 0.7, dur=0.9)], back=True)
say(t + 0.6, 'MIK', 'Nooo!', 0.8)
cue(t + 0.5, 'block/sand/sand12', 0)
accept('wall tower_fall@2', 'башенка падает в песок')

# 3. he thinks: a bulb
t = shot(1.4, {'MIK': actor(*M, 150, 'head_tilt_curious', 'worry', act=[{'t': 0.6, 'pose': 'point_forward', 'face': 'joy'}] + shake(0.0, 0.6, 1.0))},
         cam('MIK', [M[0] - 1.5, 4.6, M[1] + 6], [M[0], 4.4, M[1]], 40), fx=[fx('emote', 'MIK', 0.6, icon='idea', dur=0.8)])
say(t + 0.7, 'MIK', 'Water! Wet sand sticks!', 1.2)
cue(t + 0.6, 'note/pling', -6)

# 4. back from the sea with a full bucket, he trips and drenches himself
t = shot(2.2, {'MIK': actor(SEA_EDGE[0], SEA_EDGE[1], 180, 'carry_front', 'joy', act=[{'t': 0.0, 'walk': [[M[0] + 1, M[1] - 6]], 'dur': 1.3}, {'t': 1.35, 'pose': 'fall_forward', 'face': 'surprise'}])},
         cam('MIK', [M[0] + 13, 6.0, M[1] + 2], [M[0] + 1, 1.6, M[1] - 13], 50),
         props=[prop('water_bucket', [SEA_EDGE[0], 2.4, SEA_EDGE[1] + 1], to=[M[0] + 1, 2.4, M[1] - 5], tm=0.0, dur=1.3, scale=0.035, t1=1.35)],
         fx=[fx('splash', 'MIK', 1.4), fx('sweat', 'MIK', 1.6)])
cue(t + 1.4, 'item/bucket/empty1', -2)
cue(t + 1.45, 'damage/fallsmall', -6)
accept('slide MIK@4', 'Майки спотыкается и падает с ведром')

# 5. soaked, dripping, he sits up: a sigh
t = shot(1.6, {'MIK': actor(M[0] + 1, M[1] - 5, 180, 'sit_ground', 'sad', act=shake(0.0, 1.6, 1.0) + [{'t': 0.35, 'pose': 'sit_look_left'}, {'t': 1.1, 'pose': 'sit_wave'}, {'t': 2.0, 'pose': 'sit_ground_sad'}])},   # (the fit: his line runs 2.3 s) he looks himself over, waves it off, slumps
         cam('MIK', [M[0] + 1.5, 2.8, M[1] - 0.5], [M[0] + 1, 2.0, M[1] - 5], 40), fx=[fx('sweat', 'MIK', 0.1), fx('tears', 'MIK', 0.4, dur=1.0)])
say(t + 0.3, 'MIK', 'Well... at least I\'m wet.', 1.3)
cue(t + 0.2, 'block/beehive/drip1', -4)
cue(t + 0.8, 'block/beehive/drip2', -4)

# 6. he tries again (the owner, 24.11: it was unclear what he does): close and low, his wet hands pat the sand up into a
# lump, sand and drops flying...
t = shot(1.1, {'MIK': actor(*M, 90, 'dig', 'joy', act=busy('dig', 'push_hands', 0.0, 1.1, 0.5))},
         cam('MIK', [M[0] - 5.5, 4.4, M[1] - 4.0], [M[0] + 1.2, 2.2, M[1]], 46),   # (the sheet, 26.11: his head was cut off) higher and further: he squats over his lump
         props=[prop('pile', [C2[0], -1.6, C2[1]], to=[C2[0], -0.4, C2[1]], tm=0.0, dur=1.1, scale=0.4, ease='out')],
         fx=[fx('crumbs', 'MIK', 0.1, tex='sand'), fx('crumbs', 'MIK', 0.6, tex='sand'), fx('sweat', 'MIK', 0.3, color=[90, 160, 255])])
cue(t + 0.1, 'block/sand/sand9', -6)
cue(t + 0.6, 'block/sand/sand10', -6)
accept('wall pile@6', 'горка поднимается из песка, пока Майки её лепит')

# 6b. ...the lump stands with its flag; he gets up, hands on hips, proud
t = shot(1.3, {'MIK': actor(*M, 120, 'dig', 'smug', act=[{'t': 0.1, 'pose': 'proud_hands_hips'}, {'t': 0.7, 'pose': 'proud_chest_out'}])},
         cam('MIK', [M[0] - 4, 4.4, M[1] - 5], [M[0] + 0.5, 3.4, M[1]], 44),
         props=[prop('pile', [C2[0], 0, C2[1]], scale=0.4)],
         fx=[fx('sparkles', 'MIK', 0.2)])
say(t + 0.1, 'MIK', 'Perfect!', 0.7)
cue(t + 0.15, 'random/levelup', -14)

# 7. a gull lands on the flag; Mikey waves it off; the flag stays
t = shot(2.2, {'MIK': actor(*M, 90, 'proud_hands_hips', 'anger', act=[{'t': 0.8, 'pose': 'push_hands'}] + busy('push_hands', 'point_forward', 1.0, 2.2, 0.3))},
         cam('MIK', [M[0] + 2, 4.0, M[1] + 8], [C2[0], 3.0, C2[1]], 44),
         props=[prop('pile', [C2[0], 0, C2[1]], scale=0.4),
                prop('gull', [C2[0] + 12, 9, C2[1] - 8], to=[C2[0] + 1.0, 2.4, C2[1]], tm=0.0, dur=0.7, arc=2, scale=0.25, t1=1.2),
                prop('gull', [C2[0] + 1.0, 2.4, C2[1]], to=[C2[0] - 10, 10, C2[1] - 6], tm=1.2, dur=0.9, arc=2, scale=0.25, t0=1.2)])
say(t + 0.8, 'MIK', 'Shoo! Shoo! My flag!', 1.2)
cue(t + 0.6, 'mob/parrot/idle3', -6)
accept('wall MIK@4', 'Майки несёт ведро и падает с ним')
exec(action('part4m'))
done()

# ================================================================ part 8s: the snack stand
part('part8s')
# the stand: blocks x -70..-62, z 4..9, its counter open to the north; the seller (the host, in his straw hat) behind it
SX, SZ = -165.0, 14.0
SELLER = (SX, SZ)
JJ_A, SIS_A, MIK_A = (SX - 4.0, SZ - 10.0), (SX + 0.5, SZ - 10.5), (SX + 4.5, SZ - 10.0)
SLICES = [prop('slice', [SX + dx, 3.0, SZ - 3.6], scale=0.035) for dx in (-1.6, 0.0, 1.6)]

# 1. wide: the three walk up to the striped stand, the host behind the counter in an apron of a smile
t = shot(2.4, {'JJ': actor(JJ_A[0] - 2, JJ_A[1] - 8, 180, 'stand_smile', 'joy', act=[{'t': 0.0, 'walk': [list(JJ_A)], 'dur': 2.2}]),
               'SIS': actor(SIS_A[0], SIS_A[1] - 8, 180, 'stand_smile', 'joy', act=[{'t': 0.1, 'walk': [list(SIS_A)], 'dur': 2.2}]),
               'MIK': actor(MIK_A[0] + 2, MIK_A[1] - 8, 180, 'stand_smile', 'joy', act=[{'t': 0.0, 'walk': [list(MIK_A)], 'dur': 2.2}]),
               'HOST': actor(*SELLER, 0, 'stand_smile', 'joy', act=busy('wave_hi', 'stand_smile', 0.4, 2.4, 0.7))},
         cam('JJ', [SX + 12, 7.0, SZ - 28], [SX, 3.0, SZ - 4], 48, move='push', amt=0.15), establish=True)
for k in (0.3, 0.9, 1.5):
    cue(t + k, f'block/sand/sand{2 + int(k * 4)}', -12)

# 2. the sister holds out an emerald: three slices, please
t = shot(1.8, {'SIS': actor(*SIS_A, 180, 'hold_out_r', 'joy', act=busy('hold_out_r', 'stand_smile', 0.0, 1.8, 0.8))},
         cam('SIS', [SIS_A[0] + 2, 4.6, SIS_A[1] - 6], [SIS_A[0], 4.3, SIS_A[1]], 40),
         props=[prop('prize', [SIS_A[0] - 0.8, 2.6, SIS_A[1] + 1.4], scale=0.12)], side=True)
say(t + 0.1, 'SIS', 'Three watermelon slices, please!', 1.6)

# 3. the seller: coming right up! three slices slide onto the counter
t = shot(1.8, {'HOST': actor(*SELLER, 0, 'open_palms_explain', 'joy', act=busy('reach_table', 'open_palms_explain', 0.0, 1.8, 0.5))},
         cam('HOST', [SX + 1, 4.8, SZ - 9], [SX, 4.2, SZ - 1], 42),
         props=[dict(s, t0=0.3 + 0.3 * i) for i, s in enumerate(SLICES)])
say(t + 0.1, 'HOST', 'Coming right up!', 1.0)
for i in range(3):
    cue(t + 0.3 + 0.3 * i, 'random/pop', -8)

# 4. they eat: crunch, hearts
t = shot(2.0, {'JJ': actor(*JJ_A, 20, 'eat_bite', 'joy', act=[{'t': 0.7, 'pose': 'stand_smile'}, {'t': 1.2, 'pose': 'eat_bite'}]),   # a bite, he chews, the next bite
               'SIS': actor(*SIS_A, -20, 'stand_smile', 'joy', act=[{'t': 0.4, 'pose': 'eat_bite'}, {'t': 1.0, 'pose': 'stand_smile'}])},
         cam('JJ', [SX - 3.2, 5.8, SZ - 17.5], [SX - 1.7, 3.9, SZ - 10], 42),
         fx=[fx('eat', 'JJ', 0.1), fx('eat', 'SIS', 0.6), fx('hearts', 'SIS', 1.2)])
for k in (0.1, 0.5, 0.9, 1.3):
    cue(t + k, f'random/eat{1 + int(k * 3) % 3}', -6)
say(t + 0.9, 'JJ', 'Mmm! So sweet!', 1.0)

# 5. Mikey opens wide... and a gull swoops down and snatches his slice
t = shot(1.6, {'MIK': actor(*MIK_A, 180, 'hold_item_forward', 'joy', act=[{'t': 0.0, 'face': 'shout'}, {'t': 0.3, 'pose': 'hands_up_small'}, {'t': 0.7, 'pose': 'shocked_freeze', 'face': 'surprise'}])},
         cam('MIK', [MIK_A[0] - 4.5, 6.3, MIK_A[1] - 6.0], [MIK_A[0], 4.0, MIK_A[1]], 40, shake=0.3, shake_t=0.6),
         props=[prop('slice', [MIK_A[0] + 0.2, 4.4, MIK_A[1] - 2.2], to=[MIK_A[0] - 8, 12, MIK_A[1] - 10], tm=0.6, dur=0.8, arc=2, scale=0.035),
                prop('gull', [MIK_A[0] + 10, 10, MIK_A[1] - 4], to=[MIK_A[0] + 0.2, 5.2, MIK_A[1] - 1.2], tm=0.0, dur=0.6, scale=0.25, t1=0.6),
                prop('gull', [MIK_A[0] + 0.2, 5.2, MIK_A[1] - 1.2], to=[MIK_A[0] - 8, 12.8, MIK_A[1] - 10], tm=0.6, dur=0.8, arc=2, scale=0.25, t0=0.6)], side=True)
cue(t + 0.55, 'mob/parrot/idle4', -4)
cue(t + 0.6, 'entity/player/attack/sweep4', -6)

# 6. Mikey: HEY!
t = shot(1.0, {'MIK': actor(*MIK_A, 200, 'shocked_freeze', 'shout', act=[{'t': 0.05, 'pose': 'angry_shout_point', 'lift': 0.3}])},
         cam('MIK', [MIK_A[0] - 1, 4.6, MIK_A[1] - 5], [MIK_A[0], 4.4, MIK_A[1]], 38, punch=0.3, punch_t=0.05),
         fx=[fx('angry', 'MIK', 0.1)])
say(t + 0.05, 'MIK', 'HEY! My slice!', 0.9)

# 7. he chases the gull down the beach to the sea; JJ and the sister laugh
# (Mikey has run off between the shots: the two laugh after him, the gull flying off with his slice over them)
t = shot(2.2, {'JJ': actor(*JJ_A, 20, 'laugh_bend', 'laugh', act=[{'t': 0.7, 'pose': 'point_laugh'}, {'t': 1.4, 'pose': 'laugh_bend'}]),   # doubled up, he points, doubles up again
               'SIS': actor(*SIS_A, 0, 'point_laugh', 'laugh', act=[{'t': 0.5, 'pose': 'laugh_bend'}, {'t': 1.3, 'pose': 'point_laugh'}])},
         cam('JJ', [SX - 3, 6.5, SZ - 22], [SX - 1, 3.6, SZ - 10], 50),
         props=[prop('gull', [MIK_A[0] - 4, 9, MIK_A[1] - 14], to=[MIK_A[0] + 10, 12, -50], tm=0.0, dur=2.2, scale=0.25)])
say(t + 0.3, 'SIS', 'Hahaha! Run, Mikey, run!', 1.4)
for k in range(0, 21, 3):
    cue(t + k / 10, f'block/sand/sand{1 + k % 12}', -12)
accept('slide MIK@7', 'Майки бежит по песку за чайкой')
accept('wall MIK@7', 'Майки с разбега забегает в воду')
accept('ground MIK@7', 'Майки с разбега забегает в воду')
accept('wall HOST@3', 'продавец кладёт дольки на прилавок')
accept('wall SIS@2', 'сестра протягивает изумруд через прилавок')

# 8. at the water he flops onto his rubber ring and paddles after it
# (the check, 26.11: at MIK_A + 4 his lane went through the rock at the water, blocks x -66..-62, z -13..-9: he ran
# over it and paddled out of it, hidden by it): east of the rock, open sand into open water
WX = MIK_A[0] + 11.5
# (the sheet, 26.11: he flopped twice and swam out of the frame) in the water already: he paddles after it, seen from his side
t = shot(2.0, {'MIKF': actor(WX, -32.0, 0, 'idle_relaxed', 'anger', act=[{'t': 0.2, 'move': [0.0, -6.0], 'dur': 1.7}, {'t': 0.2, 'pose': 'push_hands'}, {'t': 1.0, 'pose': 'point_forward'}], dy=-1.9)},
         cam('MIKF', [WX + 9, 6.0, -35.0], [WX, 1.0, -35.0], 50),
         fx=[fx('splash', 'MIKF', 0.1)])
say(t + 0.4, 'MIKF', 'Come back with my slice!', 1.3)
cue(t + 0.1, 'liquid/splash', -4)
cue(t + 0.9, 'liquid/swim2', -8)
accept('sight MIKF@8', 'брызги на миг закрывают Майки, когда он плюхается в воду')
for w in ('wall', 'ground', 'slide'):
    accept(f'{w} MIKF@8', 'Майки плюхается на кольцо в воде и гребёт')

# 9. the sun is low: a slow drift over the sea, the three far off; the evening comes
t = shot(2.6, {'MIKF': actor(WX, -40.0, 180, 'idle_relaxed', 'joy', act=busy('idle_relaxed', 'hold_item_forward', 0.0, 2.6, 0.8) + [{'t': 4.5, 'pose': 'wave_hi'}], dy=-1.9)},   # (the fit: the take made it 5.9 s) he waves to the shore at its end
         cam('MIKF', [WX + 10, 7.0, -22.0], [WX, 1.0, -40.0], 50, move='drift_l', amt=0.2), light='blocky-golden')
cue(t + 0.4, 'note/harp', -10)
for w in ('wall', 'ground'):
    accept(f'{w} MIKF@9', 'Майки на кольце в воде')
exec(action('part8s'))
done()
