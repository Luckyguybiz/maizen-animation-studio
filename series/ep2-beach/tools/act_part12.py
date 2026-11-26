# The scenarist's action for part 12 (series/ep2-beach/script/action-parts.md, 25.11): in place of the lines the editor's
# cut map takes out. Exec'd by part12.py before done(), in its names.
import math as _m

# 1-3, after shot 2: the fin comes in at the edge of a top shot, circles the sleeper twice, the second time tighter: the
# duck turns on the wave, Mikey slides over to one side and sleeps on
with after(2):
    F1 = swim('fin', (MX + 16, MZ - 4), (MX + 7, MZ - 2), 2.5, scale=FIN_SCALE)
    t = shot(2.5, {'MIKF': actor(MX, MZ, 160, 'idle_relaxed', 'closed', act=snore(0.0, 2.5), dy=-1.9)},
             cam('MIKF', *top((MX + 3, MZ - 1), 15.0), 56), props=F1[0], fx=F1[1])
    cue(t + 0.2, 'ambient/underwater/additions/bubbles2', -14)
    cue(t + 1.4, 'liquid/swim1', -10)
    circle = [(MX + 7 * _m.cos(_m.radians(a)), MZ + 7 * _m.sin(_m.radians(a))) for a in range(0, 361, 45)]
    props, fxs = [], []
    for i in range(len(circle) - 1):
        p_, f_ = swim('fin', circle[i], circle[i + 1], 2.5 / 8, t0=i * 2.5 / 8, scale=FIN_SCALE, seg=2.5 / 8, splash=0.6)
        if i:
            p_[0]['t0'] = round(i * 2.5 / 8, 3)
        if i < len(circle) - 2:
            p_[0]['t1'] = round((i + 1) * 2.5 / 8, 3)
        props += p_
        fxs += f_
    t = shot(2.5, {'MIKF': actor(MX, MZ, 160, 'idle_relaxed', 'closed', act=snore(0.0, 2.5), dy=-1.9)},
             cam('MIKF', [MX - 16, 7.0, MZ + 14], [MX, 0.5, MZ], 50), props=props, fx=fxs)
    for k in (0.2, 0.9, 1.6, 2.3):
        cue(t + k, 'note/bass', -6)
    # (the owner, #236: one more shot with his face, a question: what is that?): close on Mikey, one eye opens, «?»,
    # the fin slides by behind him, he shrugs it off and sleeps on
    F2 = swim('fin', (MX - 7, MZ - 5), (MX + 7, MZ - 6), 2.4, scale=FIN_SCALE)
    t = shot(2.4, {'MIKF': actor(MX, MZ, 160, 'idle_relaxed', 'closed', act=snore(0.0, 0.6) + [{'t': 0.7, 'face': 'surprise'}, {'t': 1.7, 'face': 'closed'}] + snore(1.8, 0.6), dy=-1.9)},
             cam('MIKF', [MX + 3.6, 2.8, MZ + 4.6], [MX, 1.9, MZ], 36), props=F2[0], fx=F2[1] + [fx('emote', 'MIKF', 0.8, icon='question', dur=0.9)])
    cue(t + 0.75, 'random/pop', -12)
    cue(t + 1.1, 'liquid/swim1', -12)
    tight = [(MX + 4 * _m.cos(_m.radians(a)), MZ + 4 * _m.sin(_m.radians(a))) for a in range(180, 180 + 361, 60)]
    props, fxs = [], []
    for i in range(len(tight) - 1):
        p_, f_ = swim('fin', tight[i], tight[i + 1], 2.0 / 6, t0=i * 2.0 / 6, scale=FIN_SCALE, seg=2.0 / 6, splash=0.5)
        if i:
            p_[0]['t0'] = round(i * 2.0 / 6, 3)
        if i < len(tight) - 2:
            p_[0]['t1'] = round((i + 1) * 2.0 / 6, 3)
        props += p_
        fxs += f_
    t = shot(2.0, {'MIKF': actor(MX, MZ, 160, 'idle_relaxed', 'closed', act=snore(0.0, 2.0) + [{'t': 0.3, 'turn': 70, 'dur': 1.2}, {'t': 0.9, 'tip': 18, 'dur': 0.6}], dy=-1.9)},
             cam('MIKF', [MX + 7.0, 9.5, MZ + 7.0], [MX, 0.6, MZ], 50), props=props, fx=fxs + [{'type': 'splash', 't': 0.35, 'on': 'MIKF', 'count': 12}])   # (the sheet: straight from above his mask read as a black stripe over his eyes) high and slant
    cue(t + 0.35, 'liquid/splash2', -8)
for g in ('wall', 'ground', 'slide'):
    for k in (3, 4, 5, 6):
        accept_final(f'{g} MIKF@{k}', 'Майки спит на уточке в воде')

# 4-5, after shot 11: JJ races along the pier, the lens travelling beside him; a leap over the last planks to its end
with after(11):
    # (the manager, #170: he must run to the water where Mikey is): Mikey crying on his duck out at sea, JJ's eyes on him
    t = shot(2.5, {'JJ': actor(5.0, -62.0, 0, 'run_happy', 'anger', act=[{'t': 0.0, 'walk': [[5.0, -90.0]], 'dur': 2.45, 'run': True}], dy=2.5),
                   'MIKF': actor(MX, MZ, 160, 'idle_relaxed', 'cry', act=[{'t': 0.0, 'pose': 'scared_hands_up'}], dy=-1.9)},
             cam('JJ', [15.0, 4.6, -70.0], [5.0, 3.6, -80.0], 50, move='push', amt=0.2))
    for k in range(0, 25, 3):
        cue(t + k / 10, f'step/wood{1 + (k // 3) % 6}', -10)
    t = shot(1.5, {'JJ': actor(5.0, -90.0, 0, 'run_happy', 'anger', act=[{'t': 0.0, 'walk': [[5.0, -95.0]], 'dur': 0.9, 'run': True}, {'t': 0.2, 'lift': 1.4, 'dur': 0.7, 'pose': 'hands_up_small'}, {'t': 0.95, 'pose': 'stand_worried'}], dy=2.5)},
             cam('JJ', [17.0, 8.0, -101.0], [5.0, 5.4, -93.0], 52))   # (the sheet: the barrel at the pier's end hid him to the chest) higher, over the barrel   # low over the water past the pier's end, up at his leap
    cue(t + 0.2, 'random/bow', -8)
    cue(t + 0.9, 'step/wood3', -6)
for g in ('slide', 'ground'):
    accept_final(f'{g} JJ@16', 'JJ прыжком добегает до конца пирса')

# 6-7, after shot 13: the sister whirls the duck over her head, a turn on the spot, the throw; it flies a long arc over the
# water and comes down round JJ at the pier's end
SIS0 = (BEACH[0] + 4, BEACH[1] + 1)
with after(13):
    t = shot(2.0, {'SIS': actor(*SIS0, 0, 'hold_high', 'smug', act=[{'t': 0.1, 'turn': 360, 'dur': 1.0}, {'t': 1.2, 'pose': 'throw_up_r', 'face': 'joy'}],
                                props=[{'kind': 'duckring', 'hand': 'Right', 'scale': 0.07, 't1': 1.25}])},
             cam('SIS', [SIS0[0] + 5.0, 4.4, SIS0[1] - 7.0], [SIS0[0], 4.6, SIS0[1]], 46),
             props=[prop('duckring', [SIS0[0] + 0.5, 6.0, SIS0[1] - 1.0], to=[SIS0[0] - 2, 16, SIS0[1] - 30], tm=1.25, dur=0.75, arc=4, spin=900, scale=RING, t0=1.25)])
    cue(t + 0.3, 'entity/player/attack/sweep3', -6)
    cue(t + 1.25, 'entity/player/attack/sweep1', -6)
    # (the manager, #172: he must not know what flies at him): he looks out to sea for Mikey, the jolt only when it lands
    t = shot(2.0, {'JJ': actor(PE[0], PE[1] + 3, 0, 'stand_worried', 'worry', act=[{'t': 1.5, 'pose': 'jolt_startle', 'face': 'surprise'}], dy=2.5)},
             cam('JJ', [PE[0] + 22, 9.0, PE[1] + 26], [PE[0] + 2, 5.0, PE[1] + 6], 54), gaze={'at': [MX, 1.0, MZ], 'who': ['JJ']},
             props=[prop('duckring', [PE[0] + 14, 20, PE[1] + 40], to=[PE[0], 8.0, PE[1] + 3], tm=0.0, dur=1.5, arc=6, spin=1100, scale=RING)])
    cue(t + 1.5, 'random/pop', -4)
accept_final('slide SIS@19', 'сестра раскручивается на месте')
accept_final('hand SIS@19', 'сестра раскручивает уточку над головой')
