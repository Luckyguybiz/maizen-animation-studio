# The scenarist's action for part 4 (series/ep2-beach/script/action-parts.md, 25.11): the start of the contest and the
# digging, without words. Exec'd by part45.py before the part's done(), in its names.

# 1-2, after shot 11: low behind the teams crouched at the start line, the host far off on the stage raises his megaphone like
# a flag; it drops: everyone rushes to his plot, the sand flying
START = {k: (v[0], v[1] + 6.0) for k, v in (('JJ', JJ_P), ('SIS', SIS_P), ('MIK', MIK_P), ('BOSS', BOSS_P), ('P1', P1_P))}
with after(11):
    # (the sheet after the re-render of 26.11 14:16: `crouch_hide` hung 0.9 over the sand, its legs out level before it,
    # and a plan's lower place did not bring it down (the engine's floor lifted it back): ready on their feet, fists clenched)
    t = shot(1.5, {w: actor(*START[w], 180, 'angry_fists', 'anger') for w in ('JJ', 'SIS', 'MIK')},
             cam('MIK', [C2[0] - 9, 2.8, C2[1] - 2], [C2[0], 3.0, C2[1] + 14], 52), back=True)   # (the sheet: Mikey's back filled the frame) further behind: the three at the line
    cue(t + 0.5, 'note/bass', -8)
    for k, n in ((0.55, 1), (1.05, 4)):   # Mikey lands from his two bounces at the start (beats.py): the sand under him
        cue(t + k, f'block/sand/sand{n}', -12)
    goal ={'JJ': JJ_P, 'SIS': SIS_P, 'MIK': MIK_P, 'BOSS': BOSS_P, 'P1': P1_P}
    t = shot(1.5, {w: actor(*START[w], 0, 'run_happy', 'joy' if w in ('JJ', 'SIS', 'MIK') else 'smug',
                            act=[{'t': 0.1 + 0.05 * i, 'walk': [list(goal[w])], 'dur': 1.1, 'run': True}, {'t': 1.3, 'pose': 'dig'}])
                   for i, w in enumerate(('JJ', 'SIS', 'MIK', 'BOSS', 'P1'))},
             cam('MIK', [C2[0], 9.0, C2[1] + 26], [C2[0], 1.5, C2[1] + 2], 60), back=True,
             fx=[fx('dust', w, 0.2, tex='sand') for w in ('JJ', 'SIS', 'MIK', 'BOSS', 'P1')])
    cue(t + 0.1, 'note/pling', -6)
    for k in (0.3, 0.6, 0.9):
        cue(t + k, f'block/sand/sand{1 + int(k * 10) % 6}', -10)

# 3-5, after shot 14: JJ's shovel bites into the sand; the sister fills her bucket and slaps it; Mikey turns his bucket over:
# a neat little tower; he lifts the bucket, the tower slumps
with after(14):
    t = shot(1.0, {'JJ': actor(*JJ_P, yaw_to(JJ_P, C1), 'dig', 'anger', act=[{'t': 0.3, 'pose': 'push_hands'}, {'t': 0.6, 'pose': 'dig'}], props=[{'kind': 'spade', 'hand': 'Right'}])},
             cam('JJ', *lens(JJ_P, C1, 7.0, 3.6, 3.0, aim=1.6), 46),
             fx=[fx('crumbs', 'JJ', 0.3, tex='sand'), fx('dust', 'JJ', 0.3, tex='sand')])
    cue(t + 0.3, 'block/sand/sand4', -4)
    t = shot(1.0, {'SIS': actor(*SIS_P, yaw_to(SIS_P, C1), 'dig', 'joy', act=[{'t': 0.45, 'pose': 'push_hands'}],
                                props=[{'kind': 'bucket', 'hand': 'Right', 'scale': 0.35}])},
             cam('SIS', *lens(SIS_P, C1, 3.0, 2.4, -4.5, aim=1.8), 46), fx=[fx('crumbs', 'SIS', 0.2, tex='sand'), fx('poof', 'SIS', 0.5, color=[230, 215, 160])])   # (the sheet: only the top of her head as she bent) from her side, low
    cue(t + 0.2, 'block/sand/sand6', -6)
    cue(t + 0.5, 'random/pop', -8)
    TW = (MIK_P[0] + 1.6, MIK_P[1] - 1.0)
    t = shot(1.0, {'MIK': actor(*MIK_P, yaw_to(MIK_P, TW), 'dig', 'joy', act=[{'t': 0.5, 'pose': 'hands_up_small', 'face': 'surprise'}])},
             cam('MIK', *lens(MIK_P, TW, 5.5, 3.6, 2.0), 44),
             props=[prop('bucket', [TW[0], 0.6, TW[1]], to=[TW[0], 3.2, TW[1]], tm=0.3, dur=0.3, scale=0.035, t1=0.7),   # (the sheet: at 1.2 it hung over the sand) upside down on the sand till lifted
                    prop('tower_fall', [TW[0], 0, TW[1]], scale=0.18, t0=0.35, t1=0.75), prop('sandpile2', [TW[0], 0, TW[1]], scale=0.22, t0=0.75)],
             fx=[fx('poof', 'MIK', 0.75, color=[230, 215, 160])])
    cue(t + 0.35, 'random/pop', -6)
    cue(t + 0.75, 'block/sand/sand9', -6)

# 6-7, after shot 15: the boss points, his two mates dig like dogs and the sand flies back straight at him; from above the
# three plots, something growing on each
with after(15):
    t = shot(1.0, {'BOSS': actor(BOSS_P[0] - 2.5, BOSS_P[1] - 1.5, yaw_to((BOSS_P[0] - 2.5, BOSS_P[1] - 1.5), C3), 'angry_shout_point', 'anger', act=[{'t': 0.55, 'pose': 'flinch', 'face': 'surprise'}]),
                   'P1': actor(C3[0] - 1.0, C3[1] - 0.5, yaw_to((C3[0] - 1.0, C3[1] - 0.5), (C3[0] + 4, C3[1])), 'dig', 'smug', act=[{'t': 0.2, 'pose': 'push_hands'}, {'t': 0.5, 'pose': 'dig'}]),
                   'P2': actor(C3[0] + 1.0, C3[1] + 0.8, yaw_to((C3[0] + 1.0, C3[1] + 0.8), (C3[0] + 4, C3[1] + 3)), 'dig', 'smug', act=[{'t': 0.3, 'pose': 'push_hands'}, {'t': 0.6, 'pose': 'dig'}])},
             cam('BOSS', [C3[0] - 3, 4.6, C3[1] + 9], [C3[0] - 1, 2.6, C3[1]], 52),
             fx=[fx('crumbs', 'P1', 0.2, tex='sand'), fx('crumbs', 'P2', 0.3, tex='sand'), fx('dust', 'BOSS', 0.55, tex='sand'), fx('crumbs', 'BOSS', 0.55, tex='sand')])
    cue(t + 0.25, 'block/sand/sand10', -6)
    cue(t + 0.55, 'block/sand/sand11', -4)
    t = shot(1.0, {'JJ': actor(*JJ_P, yaw_to(JJ_P, C1), 'dig', 'joy'), 'SIS': actor(*SIS_P, yaw_to(SIS_P, C1), 'dig', 'joy'),
                   'MIK': actor(*MIK_P, yaw_to(MIK_P, C2), 'dig', 'joy'), 'BOSS': actor(*BOSS_P, yaw_to(BOSS_P, C3), 'dig', 'smug')},
             cam('MIK', [C2[0], 30.0, C2[1] + 6], [C2[0], 0.0, C2[1]], 62),
             props=[castle('castle_jj1', C1), PILE, prop('castle_bad', [C3[0], 0, C3[1]], scale=0.25)])
for g in ('slide', 'wall', 'ground'):
    for k in (13, 19, 21):
        for w in ('JJ', 'SIS', 'MIK', 'BOSS', 'P1', 'P2'):
            accept_final(f'{g} {w}@{k}', 'бросаются к участкам и роют')
for k, w in ((12, 'MIK'), (18, 'SIS'), (19, 'MIK')):
    accept_final(f'hand {w}@{k}', 'рука с ведром или лопатой у лица в низком старте и за работой')

# (vanish-fix, 2nd run 27.11: what the tool would not put back, by its own reason)
accept_final('vanish MIK@18', 'у края кадра: была бы видна полоска тела')
