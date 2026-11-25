# The scenarist's action for part 8 (series/ep2-beach/script/action-parts.md, 25.11). Exec'd by part678.py before the
# part's done(), in its names.

# 1, after shot 6: the three jump together, the emeralds glinting
with after(6):
    t = shot(1.0, {'JJ': actor(*JJ_ST, 0, 'hands_up_small', 'joy', act=[{'t': 0.1, 'lift': 1.2, 'dur': 0.6}], dy=STAGE_Y),
                   'SIS': actor(*SIS_ST, 0, 'hands_up_small', 'joy', act=[{'t': 0.15, 'lift': 1.2, 'dur': 0.6}], dy=STAGE_Y),
                   'MIK': actor(*MIK_ST, 0, 'hands_up_small', 'joy', act=[{'t': 0.05, 'lift': 1.4, 'dur': 0.65}], dy=STAGE_Y, props=[{'kind': 'spade_gold', 'hand': 'Right', 'scale': 0.09}])},
             cam('MIK', [ST[0] - 3, 4.0, ST[1] - 18], [ST[0] - 2.5, 5.6, ST[1]], 50), fx=[fx('sparkles', w, 0.2) for w in ('JJ', 'SIS', 'MIK')])
    cue(t + 0.2, 'random/levelup', -14)
for g in ('slide', 'wall', 'ground'):
    for w in ('JJ', 'SIS', 'MIK'):
        accept_final(f'{g} {w}@7', 'прыгают от радости на сцене')
