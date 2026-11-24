"""Part 9 of the second video, the tag after the sunset: that night the pillagers sneak up to Mikey, asleep on the towel
hugging his golden spade; the boss reaches for it... and the crab from the contest pinches his nose again. They run off
screaming into the dark; Mikey smiles in his sleep. A small hook for the next video.
"""
from ep2lib import *

part('part9')
X0, Z0 = TOWEL
MOON = 'blocky-moon'
MIK_B = (X0, Z0)
SPADE = prop('shovel_gold', [X0 + 1.4, 0.6, Z0 - 0.4], scale=0.3)
CRAB_AT = [X0 + 3.0, 0, Z0 - 4.5]


def P(dx, dz):
    return (X0 + dx, Z0 + dz)


# 1. the beach at night, the moon over the sea; the towel and the sleeping Mikey far off, lanterns on the boardwalk
t = shot(3.0, {'MIK': actor(*MIK_B, 0, 'lying_back', 'closed', act=snore(0.0, 3.0))},
         cam('MIK', [X0 + 18, 9.0, Z0 + 26], [X0, 1.0, Z0 - 4], 50, move='push', amt=0.15), light=MOON, props=[SPADE], establish=True)
cue(t + 0.3, 'note/harp', -12)
cue(t + 1.4, 'note/harp', -12)

# 2. close: Mikey asleep, hugging his spade, snoring
t = shot(2.0, {'MIK': actor(*MIK_B, 0, 'lying_back', 'closed', act=snore(0.0, 2.0))},
         cam('MIK', [X0 + 0.6, 4.6, Z0 - 2.2], [X0, 0.6, Z0 + 1.8], 42), light=MOON, props=[SPADE])
say(t + 0.3, 'MIK', 'Zzz... my golden spade...', 1.4)

# 3. three shadows creep in from the dunes, tiptoeing
t = shot(2.6, {'BOSS': actor(*P(-5, -13), 180, 'sneak', 'smug', act=[{'t': 0.0, 'walk': [list(P(-3.0, -4.0))], 'dur': 2.5}]),
               'P1': actor(*P(-9, -14), 180, 'sneak', 'smug', act=[{'t': 0.1, 'walk': [list(P(-6.5, -6.0))], 'dur': 2.5}]),
               'P2': actor(*P(1, -15), 180, 'sneak', 'smug', act=[{'t': 0.2, 'walk': [list(P(0.5, -7.0))], 'dur': 2.4}])},
         cam('BOSS', [X0 + 5, 3.6, Z0 + 7], [X0 - 3, 2.6, Z0 - 8], 50), light=MOON)
for k in (0.3, 0.9, 1.5, 2.1):
    cue(t + k, f'block/sand/sand{2 + int(k * 4)}', -16)
cue(t + 0.4, 'note/pling', -14)
cue(t + 1.2, 'note/pling', -14)

# 4. the boss whispers: the spade is ours
t = shot(1.8, {'BOSS': actor(*P(-3.0, -4.0), 180, 'evil_rub_hands', 'smug', act=busy('evil_rub_hands', 'sneak', 0.0, 1.8, 0.5))},
         cam('BOSS', [X0 - 4.5, 4.4, Z0 + 2.5], [X0 - 3.0, 4.2, Z0 - 4.0], 40), light=MOON)
say(t + 0.1, 'BOSS', "Shh... the golden spade is ours now...", 1.6)

# 5. he reaches for it, slowly, over the sleeper
t = shot(2.0, {'BOSS': actor(*P(-1.2, -2.8), 180, 'sneak', 'smug', act=[{'t': 0.3, 'pose': 'reach_table'}]),
               'MIK': actor(*MIK_B, 0, 'lying_back', 'closed', act=snore(0.0, 2.0))},
         cam('BOSS', [X0 + 4.0, 4.0, Z0 + 4.5], [X0, 1.8, Z0 + 1.0], 44, move='push', amt=0.15), light=MOON,
         props=[SPADE, prop('crab', CRAB_AT, to=[X0 - 0.4, 0, Z0 - 3.6], tm=0.4, dur=1.4, scale=0.3)])
cue(t + 0.6, 'mob/armadillo/step1', -8)
cue(t + 1.2, 'mob/armadillo/step2', -8)
accept('wall BOSS@5', 'главарь тянется к лопатке над спящим Майки')
for k in (4, 5):
    accept(f'slide BOSS@{k}', 'главарь крадётся на цыпочках')

# 6. snap: the crab again, on his nose
t = shot(1.2, {'BOSS': actor(*P(-1.2, -2.8), 180, 'reach_table', 'shout', act=[{'t': 0.05, 'pose': 'scream_arms_up', 'lift': 0.5}])},
         cam('BOSS', [X0 - 1.5, 4.6, Z0 + 3.0], [X0 - 1.2, 4.6, Z0 - 2.8], 38, shake=0.5, shake_t=0.05),
         light=MOON, props=[prop('crab', [X0 - 1.2, 6.4, Z0 - 2.8], scale=0.3)], fx=[fx('emote', 'BOSS', 0.05, icon='exclaim', dur=0.8)])
say(t + 0.05, 'BOSS', 'YEEEOWCH!', 1.0)
cue(t + 0.05, 'entity/player/attack/strong2', -2)

# 7. all three run off screaming into the dark
t = shot(2.2, {'BOSS': actor(*P(-1.2, -2.8), -90, 'run_scared', 'cry', act=[{'t': 0.0, 'walk': [list(P(-24, -11))], 'dur': 2.0, 'run': True}]),
               'P1': actor(*P(-6.5, -6.0), -90, 'run_scared', 'cry', act=[{'t': 0.1, 'walk': [list(P(-28, -13))], 'dur': 2.0, 'run': True}]),
               'P2': actor(*P(0.5, -7.0), -90, 'run_scared', 'cry', act=[{'t': 0.15, 'walk': [list(P(-23, -15))], 'dur': 2.0, 'run': True}])},
         cam('BOSS', [X0 + 6, 4.4, Z0 + 6], [X0 - 10, 2.6, Z0 - 10], 50), light=MOON,
         props=[prop('crab', [X0 - 1.2, 6.4, Z0 - 2.8], to=[X0 - 24, 6.4, Z0 - 11], tm=0.0, dur=2.0, scale=0.3)],
         fx=[fx('tears', 'BOSS', 0.0, dur=2.0), fx('dust', 'P1', 0.2, tex='sand')])
say(t + 0.2, 'P1', 'Run! RUUUN!', 1.2)
for k in range(0, 20, 3):
    cue(t + k / 10, f'block/sand/sand{1 + k % 12}', -10)
for w in ('BOSS', 'P1', 'P2'):
    accept(f'slide {w}@7', 'разбойники убегают по песку')

# 8. Mikey, still asleep, smiles and hugs his spade tighter
t = shot(2.2, {'MIK': actor(*MIK_B, 0, 'lying_back', 'joy', act=snore(0.2, 2.0))},
         cam('MIK', [X0 + 0.4, 4.2, Z0 - 1.6], [X0, 0.6, Z0 + 1.8], 40, move='push', amt=0.2), light=MOON, props=[SPADE],
         fx=[fx('hearts', 'MIK', 0.6)])
say(t + 0.4, 'MIK', 'Zzz... hehe... mine...', 1.4)

# 9. pull up into the night sky over the beach: the end
t = shot(3.2, {'MIK': actor(*MIK_B, 0, 'lying_back', 'closed', act=snore(0.0, 3.2))},
         cam('MIK', [X0 + 4, 10.0, Z0 + 12], [X0, 0.0, Z0 - 6], 52, move='pull', amt=0.5), light=MOON, props=[SPADE])
cue(t + 0.3, 'note/harp', -10)
cue(t + 1.3, 'note/harp', -11)
cue(t + 2.3, 'note/bell', -12)
done()
