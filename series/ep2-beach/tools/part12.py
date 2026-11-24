"""Parts 1 and 2 of the second video (storyboard.md, shots 1-25): the fin comes for Mikey asleep on his float; JJ runs
along the pier to save him, the sister's life ring knocks him into the sea, the fin turns out to be a pillager's
cardboard fin (only we see it), the sister pulls them both ashore.

The engine has no water: the sea is packed ice; a body in the water stands a block deep in it (dy -2.5, the ice hides
the legs), Mikey sits on the surface on his rubber ring.
"""
from ep2lib import *

part('part12')
MX, MZ = SEA_MIK
BEACH = (12.5, -20.0)                 # JJ and the sister on their towels by the pier's root
FIN_FAR, FIN_NEAR = (MX + 45, MZ - 6), (MX + 7, MZ - 1)
PE = PIER_END
WATER_JJ = (PE[0] + 15, PE[1] + 6)    # JJ in the water east of the pier's end, clear of its posts
FIN_SCALE = 0.45

# 1. wide over the sea, a slow push: Mikey asleep on his ring, a fin cutting towards him from the east (the threat at 1 s)
t = shot(2.2, {
    'MIKF': actor(MX, MZ, 160, 'idle_relaxed', 'closed', act=snore(0.0, 2.2), dy=-1.9),
}, cam('MIKF', [MX - 14, 9.0, MZ + 26], [MX + 8, 0.5, MZ - 4], 50, move='push', amt=0.15),
    props=[prop('fin', [FIN_FAR[0], 0, FIN_FAR[1]], to=[FIN_NEAR[0] + 14, 0, FIN_NEAR[1] - 3], tm=0.0, dur=2.2, scale=FIN_SCALE)],
    establish=True)
cue(t, 'ambient/underwater/additions/bubbles1', -14)
cue(t + 0.3, 'note/bass', -6)
cue(t + 1.0, 'note/bass', -5)
cue(t + 1.6, 'note/bass', -4)

# 2. low at the water: the fin straight at us
t = shot(1.3, {
    'MIKF': actor(MX, MZ, 160, 'idle_relaxed', 'closed', act=snore(0.0, 1.3), dy=-1.9),
}, cam('MIKF', [MX + 2, 1.2, MZ + 1], [MX + 14, 1.0, MZ - 2], 40),
    props=[prop('fin', [FIN_NEAR[0] + 14, 0, FIN_NEAR[1] - 3], to=[FIN_NEAR[0] + 6, 0, FIN_NEAR[1] - 2], tm=0.0, dur=1.3, scale=FIN_SCALE)])
cue(t + 0.1, 'note/bassattack', -4)
cue(t + 0.7, 'note/bassattack', -3)

# 3. Mikey opens an eye: the fin beside him
t = shot(1.3, {
    'MIKF': actor(MX, MZ, 160, 'idle_relaxed', 'closed', act=[{'t': 0.4, 'face': 'surprise'}] + shake(0.45, 0.6, 2.0), dy=-1.9),
}, cam('MIKF', [MX - 1.5, 4.0, MZ + 8.5], [MX + 1.5, 2.6, MZ], 42),
    props=[prop('fin', [FIN_NEAR[0] + 6, 0, FIN_NEAR[1] - 2], to=[FIN_NEAR[0] + 3, 0, FIN_NEAR[1] - 1], tm=0.0, dur=1.3, scale=FIN_SCALE)],
    fx=[fx('sweat', 'MIKF', 0.45)])
cue(t + 0.4, 'note/pling', -5)

# 4. a punch in: he screams, arms up, the ring bounces
t = shot(1.1, {
    'MIKF': actor(MX, MZ, 160, 'idle_relaxed', 'shout', act=[{'t': 0.05, 'pose': 'scream_arms_up', 'lift': 0.5}], dy=-1.9),
}, cam('MIKF', [MX - 0.5, 3.8, MZ + 9.5], [MX + 0.5, 3.0, MZ], 42, punch=0.25, punch_t=0.05, shake=0.45, shake_t=0.1),
    fx=[fx('emote', 'MIKF', 0.05, icon='exclaim', dur=0.9), fx('splash', 'MIKF', 0.3)])
say(t + 0.05, 'MIKF', 'AAAH! SHARK!', 1.0)
cue(t + 0.3, 'liquid/splash', -6)

# 5. the beach: JJ and the sister jump up from their towels, she points at the sea
t = shot(2.0, {
    'JJ': actor(BEACH[0], BEACH[1], 0, 'sit_ground', 'joy', act=[{'t': 0.15, 'pose': 'jolt_startle', 'face': 'fear', 'lift': 0.6}, {'t': 0.9, 'pose': 'scared_hands_up'}]),
    'SIS': actor(BEACH[0] + 4, BEACH[1] + 1, 10, 'sit_ground', 'joy', act=[{'t': 0.25, 'pose': 'jolt_startle', 'face': 'surprise', 'lift': 0.5}, {'t': 0.9, 'pose': 'point_forward'}]),
}, cam('JJ', [BEACH[0] + 3, 4.6, BEACH[1] + 12], [BEACH[0] + 2, 3.4, BEACH[1]], 44),
    fx=[fx('emote', 'SIS', 0.9, icon='exclaim', dur=0.9), fx('dust', 'JJ', 0.15, tex='sand')])
say(t + 0.9, 'SIS', 'Mikey!', 0.8)

# 6. wide from the shore: the fin circles the ring, Mikey spins round crying
t = shot(1.8, {
    'MIKF': actor(MX, MZ, 160, 'idle_relaxed', 'cry', act=[{'t': 0.0, 'pose': 'scared_hands_up'}, {'t': 0.2, 'turn': 200, 'dur': 1.5}], dy=-1.9),
}, cam('MIKF', [MX - 6, 6.0, MZ + 22], [MX, 1.0, MZ], 44),
    props=[prop('fin', [MX + 8, 0, MZ - 7], to=[MX - 8, 0, MZ - 7], tm=0.0, dur=1.8, scale=FIN_SCALE, spin=-160)],
    fx=[fx('tears', 'MIKF', 0.1, dur=1.6)])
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
accept('slide JJ@8', 'бег по доскам пирса: шаги идут быстрее, чем видно по ногам с этого угла')

# 9. wide: he runs along the pier to its end
t = shot(1.5, {
    'JJ': actor(5.0, -60.0, 0, 'run_happy', 'anger', act=[{'t': 0.0, 'walk': [[5.0, -94.0]], 'dur': 1.5, 'run': True}], dy=2.5),
}, cam('JJ', [-12.0, 8.0, -56.0], [5.0, 2.0, -82.0], 48))
for k in range(0, 15, 3):
    cue(t + k / 10, f'step/wood{1 + (k // 3) % 6}', -10)

# 10. the sister grabs the life ring from the lifeguard's post, a bright idea
t = shot(1.3, {
    'SIS': actor(BEACH[0] + 4, BEACH[1] + 1, 0, 'point_forward', 'smug', act=[{'t': 0.2, 'pose': 'hold_item_forward'}, {'t': 0.8, 'pose': 'wind_up_r', 'face': 'joy'}]),
}, cam('SIS', [BEACH[0] + 8, 4.6, BEACH[1] - 5], [BEACH[0] + 4, 4.0, BEACH[1] + 1], 42),
    props=[prop('buoy', [BEACH[0] + 2.4, 3.0, BEACH[1] + 1.8], scale=0.3)],
    fx=[fx('emote', 'SIS', 0.1, icon='idea', dur=1.0)])
cue(t + 0.1, 'random/pop', -6)

# 11. the throw: the ring flies off over the beach in a high arc
t = shot(1.0, {
    'SIS': actor(BEACH[0] + 4, BEACH[1] + 1, 0, 'wind_up_r', 'joy', act=[{'t': 0.15, 'pose': 'throw_up_r'}]),
}, cam('SIS', [BEACH[0] - 6, 4.4, BEACH[1] + 12], [BEACH[0] + 3, 5.5, BEACH[1] - 6], 56),
    props=[prop('buoy', [BEACH[0] + 4.5, 5.0, BEACH[1] - 0.5], to=[BEACH[0] + 2, 12, BEACH[1] - 30], tm=0.2, dur=0.8, arc=6, spin=300, scale=0.5)])
cue(t + 0.2, 'entity/player/attack/sweep1', -6)

# 12. wide over the pier: the ring sails down at JJ standing at the end
t = shot(1.3, {
    'JJ': actor(PE[0], PE[1] + 3, 0, 'stand_worried', 'anger', act=[{'t': 0.0, 'pose': 'look_up'}] + shake(0.3, 0.8, 2.0), dy=2.5),
}, cam('JJ', [PE[0] + 14, 7.0, PE[1] + 16], [PE[0] - 2, 4.0, PE[1] + 2], 46),
    props=[prop('buoy', [PE[0] + 10, 20, PE[1] + 30], to=[PE[0], 7.6, PE[1] + 3], tm=0.0, dur=1.2, arc=3, spin=400, scale=0.5)])
cue(t, 'entity/player/attack/sweep2', -8)

# 13. close: the ring drops over his head, he falls off the pier
t = shot(1.0, {
    'JJ': actor(PE[0], PE[1] + 3, 0, 'look_up', 'dizzy', act=[{'t': 0.15, 'pose': 'fall_back', 'move': [9.0, 0.0], 'dur': 0.5, 'lift': 0.7}], dy=2.5),
}, cam('JJ', [PE[0] + 18, 5.0, PE[1] + 10], [PE[0] + 4, 4.0, PE[1] + 3], 44, shake=0.35, shake_t=0.15),
    props=[prop('buoy', [PE[0], 5.3, PE[1] + 3], to=[PE[0] + 9, 1.0, PE[1] + 3], tm=0.15, dur=0.5, scale=0.5)],
    fx=[fx('dizzy', 'JJ', 0.1, dur=0.8), fx('splash', 'JJ', 0.7)])
cue(t + 0.12, 'random/pop', -2)
cue(t + 0.7, 'liquid/heavy_splash', -3)
accept('slide JJ@13', 'JJ сбит кругом и падает с пирса: его относит вбок')
accept('ground JJ@13', 'JJ падает с пирса в воду')

# 14. the sister: oops (her hand beside her mouth, the face clear)
t = shot(1.3, {
    'SIS': actor(BEACH[0] + 4, BEACH[1] + 1, 0, 'throw_up_r', 'surprise', act=[{'t': 0.2, 'pose': 'shocked_freeze'}] + shake(0.6, 0.6, 1.5)),
}, cam('SIS', [BEACH[0] + 6, 4.6, BEACH[1] - 6.5], [BEACH[0] + 4, 4.2, BEACH[1] + 1], 40),
    fx=[fx('sweat', 'SIS', 0.2)])
say(t + 0.3, 'SIS', 'Oops...', 0.8)

# 15. JJ comes up in the water by the pier, the ring round his neck, spitting water
t = shot(1.8, {
    'JJ': actor(*WATER_JJ, 180, 'angry_fists', 'anger', act=[{'t': 0.0, 'lift': 0.6}] + busy('angry_fists', 'shrug', 0.5, 1.8, 0.5), dy=-2.5),
}, cam('JJ', [WATER_JJ[0] - 2, 3.4, WATER_JJ[1] + 9], [WATER_JJ[0], 2.2, WATER_JJ[1]], 40),
    props=[prop('buoy', [WATER_JJ[0] + 2.6, 0.1, WATER_JJ[1] - 1.0], scale=0.3)],
    fx=[fx('splash', 'JJ', 0.0), fx('angry', 'JJ', 0.5)])
cue(t, 'liquid/splash2', -6)
say(t + 0.5, 'JJ', 'Thanks a lot, sis!', 1.2)
accept('ground JJ@15', 'JJ стоит в воде по пояс: вода из льда, ноги в ней')

# 16. wide: the fin turns to JJ; he freezes
t = shot(1.6, {
    'JJ': actor(*WATER_JJ, 90, 'angry_fists', 'fear', act=[{'t': 0.6, 'pose': 'scared_hands_up'}] + shake(0.7, 0.9, 2.5), dy=-2.5),
}, cam('JJ', [WATER_JJ[0] + 2, 6.0, WATER_JJ[1] + 17], [WATER_JJ[0] + 6, 1.5, WATER_JJ[1]], 46),
    props=[prop('fin', [WATER_JJ[0] + 26, 0, WATER_JJ[1] - 4], to=[WATER_JJ[0] + 9, 0, WATER_JJ[1]], tm=0.0, dur=1.6, scale=FIN_SCALE)])
cue(t + 0.2, 'note/bass', -4)
cue(t + 0.8, 'note/bass', -3)

# 17. close: his eyes huge
t = shot(0.9, {
    'JJ': actor(*WATER_JJ, 90, 'scared_hands_up', 'fear', act=shake(0.0, 0.9, 3.0), dy=-2.5),
}, cam('JJ', [WATER_JJ[0] + 4.5, 2.3, WATER_JJ[1] + 2.5], [WATER_JJ[0], 1.6, WATER_JJ[1]], 40, punch=0.25, punch_t=0.0),
    fx=[fx('sweat', 'JJ', 0.0)])

# 18. the reveal, for us only: the fin rises on a pillager's helmet; he winks at the lens
BX, BZ = WATER_JJ[0] + 9, WATER_JJ[1] + 1
t = shot(2.0, {
    'BOSS': actor(BX, BZ, 160, 'evil_rub_hands', 'smug', act=busy('evil_rub_hands', 'arms_crossed_smug', 0.0, 2.0, 0.5), dy=-2.5),
}, cam('BOSS', [BX - 2, 3.2, BZ + 7.5], [BX, 2.8, BZ], 40, move='push', amt=0.15),
    props=[prop('fin', [BX - 0.7, 5.4, BZ + 0.3], scale=FIN_SCALE * 0.7)],
    fx=[fx('emote', 'BOSS', 0.8, icon='like', dur=1.0)])
say(t + 0.4, 'BOSS', 'Hehehe...', 1.2)
cue(t + 0.1, 'mob/pillager/idle1', -4)
accept('ground BOSS@18', 'разбойник в воде по пояс')

# 19. wide: he ducks, the fin slides off to the rocks
t = shot(1.3, {
    'JJ': actor(*WATER_JJ, 90, 'scared_hands_up', 'fear', act=shake(0.0, 1.3, 2.0), dy=-2.5),
}, cam('JJ', [WATER_JJ[0] + 3, 6.0, WATER_JJ[1] + 16], [WATER_JJ[0] + 8, 1.5, WATER_JJ[1]], 46),
    props=[prop('fin', [BX, 0, BZ], to=[BX + 30, 0, BZ - 6], tm=0.1, dur=1.2, scale=FIN_SCALE)])
cue(t + 0.1, 'liquid/swim1', -6)

# 20. JJ looks round: nobody; a shrug
t = shot(1.4, {
    'JJ': actor(*WATER_JJ, 120, 'scared_hands_up', 'worry', act=[{'t': 0.1, 'pose': 'look_left'}, {'t': 0.6, 'pose': 'look_right'}, {'t': 1.0, 'pose': 'shrug'}], dy=-2.5),
}, cam('JJ', [WATER_JJ[0] + 5, 3.4, WATER_JJ[1] + 7], [WATER_JJ[0], 2.6, WATER_JJ[1]], 40),
    fx=[fx('emote', 'JJ', 0.9, icon='question', dur=0.6)])
say(t + 0.9, 'JJ', 'Huh?', 0.5)

# 21. Mikey paddles over and hugs him, crying with joy
t = shot(1.8, {
    'JJ': actor(*WATER_JJ, 90, 'shrug', 'surprise', act=[{'t': 0.9, 'pose': 'hug_side_r', 'face': 'joy'}], dy=-2.5),
    'MIKF': actor(WATER_JJ[0] + 7, WATER_JJ[1], 215, 'idle_relaxed', 'cry', act=[{'t': 0.0, 'move': [-4.6, 0.0], 'dur': 0.8}, {'t': 0.8, 'pose': 'hug_tight'}], dy=-1.9),
}, cam('JJ', [WATER_JJ[0] + 2.5, 3.6, WATER_JJ[1] + 8.5], [WATER_JJ[0] + 2.0, 2.4, WATER_JJ[1]], 42),
    fx=[fx('tears', 'MIKF', 0.0, dur=1.6), fx('hearts', 'MIKF', 1.0)])
say(t + 0.8, 'MIKF', 'JJ! You saved me!', 1.0)
accept('slide MIKF@21', 'Майки подплывает на кольце: скользит по воде, не идёт')

# 22. from above: the sister pulls both ashore on the ring's rope
t = shot(1.6, {
    'JJ': actor(WATER_JJ[0] + 2, -48.0, 180, 'hug_side_r', 'joy', act=[{'t': 0.0, 'move': [0.0, 8.0], 'dur': 1.6}], dy=-2.5),
    'MIKF': actor(WATER_JJ[0] + 4.6, -48.0, 180, 'idle_relaxed', 'joy', act=[{'t': 0.0, 'move': [0.0, 6.0], 'dur': 1.6}], dy=-1.9),
    'SIS': actor(WATER_JJ[0] + 3, -18.0, 180, 'pull_back', 'joy', act=busy('pull_back', 'stand_smile', 0.0, 1.6, 0.4)),
}, cam('SIS', [WATER_JJ[0] + 16, 11.0, -6.0], [WATER_JJ[0] + 3, 0, -32.0], 54))
cue(t + 0.1, 'liquid/swim3', -8)
accept('slide JJ@22', 'JJ и Майки едут к берегу на верёвке')
accept('slide MIKF@22', 'JJ и Майки едут к берегу на верёвке')
accept('ground JJ@22', 'JJ в воде по пояс')

# 23. the three on the sand; water drips off JJ
SH = (WATER_JJ[0] + 3, -22.0)
t = shot(1.8, {
    'JJ': actor(SH[0], SH[1], 180, 'sad_slump', 'sad', act=busy('sad_slump', 'shrug', 0.2, 1.8, 0.6)),
    'MIKF': actor(SH[0] - 3.4, SH[1] + 0.5, 160, 'stand_smile', 'joy', act=busy('fist_pump', 'stand_smile', 0.0, 1.8, 0.5)),
    'SIS': actor(SH[0] + 3.4, SH[1] + 0.5, 200, 'stand_smile', 'joy', act=busy('hands_hips', 'stand_smile', 0.3, 1.8, 0.6)),
}, cam('JJ', [SH[0] + 1, 4.6, SH[1] + 11], [SH[0], 3.6, SH[1]], 44),
    fx=[fx('sweat', 'JJ', 0.2), fx('tears', 'JJ', 0.4, dur=1.0)])
cue(t + 0.2, 'block/beehive/drip1', -4)
cue(t + 0.8, 'block/beehive/drip2', -4)

# 24. the sister smiles awkwardly: sorry
t = shot(1.3, {
    'SIS': actor(SH[0] + 3.4, SH[1] + 0.5, 200, 'stand_smile', 'joy', act=busy('hand_on_chest', 'stand_smile', 0.1, 1.3, 0.5)),
}, cam('SIS', [SH[0] + 2.0, 4.5, SH[1] + 7.5], [SH[0] + 3.4, 4.3, SH[1] + 0.5], 40),
    fx=[fx('sweat', 'SIS', 0.1)])
say(t + 0.1, 'SIS', 'Hehe... sorry, JJ!', 1.1)

# 25. JJ glares, then laughs; she laughs too
t = shot(1.9, {
    'JJ': actor(SH[0], SH[1], 160, 'angry_fists', 'anger', act=[{'t': 0.7, 'pose': 'laugh_bend', 'face': 'laugh'}, {'t': 1.2, 'pose': 'stand_smile'}, {'t': 1.5, 'pose': 'laugh_bend'}]),
    'SIS': actor(SH[0] + 3.4, SH[1] + 0.5, 200, 'stand_smile', 'joy', act=[{'t': 0.8, 'pose': 'laugh_bend', 'face': 'laugh'}, {'t': 1.3, 'pose': 'stand_smile'}]),
}, cam('JJ', [SH[0] - 3.0, 4.6, SH[1] + 9.0], [SH[0] + 1.6, 3.8, SH[1]], 42),
    fx=[fx('angry', 'JJ', 0.0)])
say(t + 0.75, 'JJ', 'Hahaha!', 0.9)
cue(t + 0.8, 'random/levelup', -16)

for k in (5, 7):
    accept(f'slide JJ@{k}', 'JJ вскакивает с полотенца и разворачивается к пирсу')
accept('slide SIS@5', 'сестра вскакивает с полотенца')
for k in (4, 6):
    accept(f'slide MIKF@{k}', 'Майки сидит на надувном кольце на воде, его крутит и подбрасывает')
for k in (15, 16, 17, 19, 20, 21, 22):
    accept(f'wall JJ@{k}', 'JJ стоит в воде по пояс: вода из блоков льда')
    accept(f'ground JJ@{k}', 'JJ стоит в воде по пояс')
accept('wall BOSS@18', 'разбойник в воде по пояс')

for k in (1, 2, 3, 4, 6, 21, 22):
    accept(f'wall MIKF@{k}', 'Майки в воде по пояс на кольце')
    accept(f'ground MIKF@{k}', 'Майки в воде по пояс на кольце')

accept('wall SIS@10', 'сестра держит спасательный круг у руки')
accept('wall JJ@13', 'круг сбивает JJ с пирса, он падает через перила')
accept('wall buoy@13', 'круг падает с JJ через перила в воду')

done()
