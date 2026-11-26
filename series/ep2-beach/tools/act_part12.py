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

# 4-5 and 6-7 (JJ races along the pier and leaps to its end; the sister whirls the duck and throws it, JJ looks out to sea)
# are out (the manager, 26.11, #290-#293: he had already run to the pier's end and ran there again; she had thrown it and
# threw it again; a wide of the pier twice): the run is shot 9, the throw shot 11, JJ at the end looking out shot 12
