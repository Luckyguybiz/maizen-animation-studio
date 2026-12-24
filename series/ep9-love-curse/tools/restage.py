"""The staging of 24 December 2026 for the scenes where a face or an action was not seen, written into fix/<scene>.json.

    python series/ep9-love-curse/tools/restage.py [c09,c10]     then stage.mjs, then preview.py

Each beat here takes the place of the lens, the acts and the places the older fix gave it; what is not named stays as it
was. A lens stands by numbers of the place (`point`), so that it does not turn with a hero's body, and it does not move:
the owner's rule is a standing lens and a cut. A long line gets an action of its own (a look, a gesture, a step) instead
of a held pose, and the air after the last line of a scene shows the next thing that happens."""
import json
import math
import os
import sys

FIX = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'fix')


def lens(eye, look, fov=42, **more):
    return {'lens': 'point', 'eye': list(eye), 'look': list(look), 'fov': fov, 'auto': False, 'cut': False, **more}


def front(place, az=0, d=5.4, fov=40, h=4.5, ly=3.8, side=0.0, **more):
    """A lens in front of a hero standing at (x, z, yaw[, y]): az turns it to the hero's side, `side` moves what it looks at."""
    x, z, yaw = place[:3]
    y = place[3] if len(place) > 3 else 0
    a = math.radians(yaw + az)
    fx, fz = -math.sin(a), -math.cos(a)
    r = lambda v: round(v, 3)
    return lens((r(x + fx * d), h + y, r(z + fz * d)), (r(x - fz * side), ly + y, r(z + fx * side)), fov, **more)


def cut(at, on, L):
    """The same as a second angle of a beat, from second `at`."""
    return {'at': at, 'on': on, 'lens': 'point', 'eye': L['eye'], 'look': L['look'], 'fov': L['fov'], 'cam': {'auto': False}}


def pose(t, name, dur=0.3, **more):
    return {'t': t, 'pose': name, 'dur': dur, 'ease': 'smooth', **more}


def face(t, name):
    return {'t': t, 'face': name}


def walk(t, dur, *points, run=False):
    return {'t': t, 'walk': [list(p) for p in points], 'dur': dur, **({'gait': 'run'} if run else {})}


def still(who):
    """The listeners keep the way they stand: a body turned to the speaker shows the lens its back."""
    return {'gaze': {'on': who, 'who': []}}


def at(place, name, mood=None, hold=None):
    held = {} if hold is None else {'props': [{'kind': hold, 'hand': 'Right'}] if hold else []}
    return {'place': list(place), 'pose': name, **({'face': mood} if mood else {}), **held}


def c09():
    jj, mik = (-112.2, 16.5, 160), (-109, 16.8, -160)
    out = (-91, -11, 180)
    return {
        '_put': {'JJ': [*jj], 'MIK': [*mik], 'VIL2': [-121.5, 21.5, -100], 'VIL4': [-99.5, 22.5, 80]},
        0: {**lens((-110.6, 4.7, 29.5), (-110.6, 2.8, 17), 40),
            'acts': {'VIL2': [walk(0, 2.1, (-116.4, 18.8))], 'VIL4': [walk(0, 2.1, (-104.6, 19.2))],
                     'JJ': [pose(0.9, 'flinch'), pose(1.4, 'scared_hands_up')],
                     'MIK': [pose(0.8, 'look_up'), face(0.9, 'worry')]}},
        1: {**front(mik, 14, 5.2, 40),
            'acts': {'MIK': [pose(0, 'stand_worried'), face(0.1, 'worry'), pose(1.0, 'hand_to_mouth'), pose(1.75, 'head_tilt_curious'), pose(2.7, 'look_up', 0.5)]}},
        2: {**front(mik, -10, 4.2, 40, ly=4.0),
            'acts': {'MIK': [pose(0.05, 'look_up'), face(0.2, 'closed'), pose(0.7, 'wind_up_r', 0.5)]}},
        3: {**lens((-109, 4.6, 30.5), (-109, 3, 18), 42), 'touch': None,
            'set': {'MIK': at((-109, 17.4, 180), 'wind_up_r', 'closed'), 'VIL4': at((-114, 20, -120), 'trance_walk', 'love'), 'VIL3': at((-104, 20, 120), 'trance_walk', 'love'), 'COP': at((-105.6, 16.2, 90), 'trance_walk', 'love')},
            'acts': {'MIK': [pose(0.15, 'kneel_shout', 0.12), pose(0.95, 'push_hands'), pose(1.4, 'stand_worried')],
                     'VIL4': [{'t': 0.28, 'fly': [[-119, 21.5, 2.4], [-123, 22.5, 0]], 'dur': 0.9, 'flail': True}],
                     'VIL3': [{'t': 0.28, 'fly': [[-99, 21.5, 2.6], [-94.5, 22.5, 0]], 'dur': 0.95, 'flail': True}],
                     'COP': [{'t': 0.34, 'fly': [[-101, 15.4, 2.2], [-97, 14.8, 0]], 'dur': 0.9, 'flail': True}]}},
        4: {**lens((-109.4, 3.6, 29.6), (-109.4, 1.8, 20), 38),
            'set': {'VIL4': at((-113.4, 19.6, -160), 'sit_dizzy', 'love'), 'COP': at((-109.4, 20.4, 180), 'sit_dizzy', 'love'), 'VIL3': at((-105.4, 19.6, 160), 'sit_dizzy', 'love')}},
        5: {**still('JJ'), **lens((-110.6, 4.5, 23.6), (-110.6, 3.4, 16.7), 40), 'cast': ['JJ', 'MIK'],
            'set': {'JJ': at(jj, 'shocked_freeze', 'surprise'), 'MIK': at(mik, 'stand_worried', 'worry')},
            'acts': {'JJ': [face(0.2, 'joy'), pose(0.25, 'point_side_happy'), pose(1.7, 'cheer_arms_up'), {'t': 1.8, 'lift': 0.9, 'dur': 0.45}],
                     'MIK': [face(1.2, 'joy'), pose(1.3, 'hands_hips'), pose(2.4, 'fist_pump')]}},
        6: {**lens((-92.2, 4.4, -19), (-96.8, 2.7, 4), 44), 'cast': ['JJ', 'MIK'],
            'set': {'JJ': at((-98.6, 13, 0), 'run_scared', 'joy'), 'MIK': at((-95.6, 15.5, 0), 'run_scared', 'joy')},
            'acts': {'JJ': [walk(0, 1.9, (-98.4, 2), (-96.8, -10), run=True)], 'MIK': [walk(0, 1.9, (-95.7, -6.4), (-94, -10), run=True)]}},
        7: {**front((-138, -18, -90), 18, 6.4, 42, ly=3.4)},
        8: {**front(out, 16, 5.4, 40), 'set': {'MIK': at(out, 'stand_worried', 'worry'), 'VIL5': at((-138, -16.4, -90), 'trance_walk', 'love'), 'VIL3': at((-142, -12.6, -90), 'trance_walk', 'love'), 'VIL4': at((-142.8, -19.4, -90), 'trance_walk', 'love')}, 'cast': ['MIK', 'VIL3', 'VIL4', 'VIL5'],
            'cut': [cut(3.5, 'VIL5', lens((-126, 4.6, -20.5), (-139, 2.7, -17.4), 38))],
            'acts': {'VIL5': [walk(3.3, 2.2, (-131.5, -16.4))], 'VIL3': [walk(3.5, 2.0, (-134.6, -12.8))], 'VIL4': [walk(3.4, 2.1, (-135, -19.6))],
                     'MIK': [pose(0.5, 'look_over_shoulder', 0.4), pose(1.3, 'stand_worried'), pose(1.7, 'open_palms_explain'), face(2.4, 'fear'), pose(2.5, 'scared_hands_up')]}},
    }


def c10():
    # (the stall: a counter 2.5 high along z -22.5..-20, thin posts at its corners, the roof over 7.5; who hides stands
    # behind the counter in a row, faces to the lens: Mikey, JJ, the vendor asleep between the goods)
    mik, jj, vil = (-90.2, -25.6, 180), (-87.4, -25.2, 180), (-84.2, -25.4, 180)
    row = lens((-86.6, 4.9, -13.6), (-87.1, 2.9, -25.4), 34)
    near = lambda who, az, d=5.6, **k: front(who, az, d, 40, **k)
    sleep = [{'t': 0.1, 'do': 'snore'}, {'t': 0, 'eyes': 'closed'}]
    return {
        '_put': {'VIL': [*vil], 'JJ': [-101, -25.6, -90], 'MIK': [-105.5, -26.6, -90], 'VIL2': [-97.8, -9, -150]},
        0: {**lens((-86, 5.2, -9.8), (-89.4, 2.8, -25.4), 40),
            'acts': {'JJ': [walk(0, 1.15, jj[:2], run=True), {'t': 1.2, 'turn': -90, 'dur': 0.3}, pose(1.45, 'duck_peek')],
                     'MIK': [walk(0.1, 1.25, mik[:2], run=True), {'t': 1.4, 'turn': -90, 'dur': 0.3}, pose(1.65, 'duck_peek')], 'VIL': sleep}, 'dur': 2.4},
        1: {**still('MIK'), **near(mik, -30, 5.2), 'cast': ['MIK', 'JJ', 'VIL'], 'set': {'MIK': at(mik, 'duck_peek', 'worry'), 'JJ': at(jj, 'duck_peek', 'worry')},
            'acts': {'MIK': [pose(0.2, 'hands_up_small'), pose(1.1, 'point_side_happy'), pose(2.2, 'lean_in')], 'VIL': sleep}},
        2: {**row, 'cast': ['VIL', 'JJ', 'MIK'], 'touch': None, 'set': {'JJ': at((*jj[:2], -170), 'duck_peek', 'worry'), 'VIL': at((*vil[:2], 160), 'sit_ground')}},
        3: {**still('JJ'), **lens((-85.4, 4.5, -18.4), (-86.2, 3.6, -25.3), 40), 'cast': ['JJ', 'VIL'],
            'set': {'JJ': at(jj, 'stand_worried', 'fear'), 'VIL': at((*vil[:2], 150), 'hug_side_r')},
            'acts': {'JJ': [pose(0.3, 'hands_up_small'), pose(1.6, 'recoil_back'), pose(2.7, 'squeezed'), face(2.7, 'surprise'), pose(3.6, 'stand_worried')], 'VIL': sleep}},
        4: {**row, 'cast': ['MIK', 'JJ', 'VIL'], 'set': {'MIK': at(mik, 'stand_worried', 'worry')},
            'acts': {'MIK': [{'t': 0.1, 'turn': 80, 'dur': 0.3}, pose(0.5, 'pull_back')], 'JJ': [pose(0.6, 'squeezed'), {'t': 0.7, 'shake': 0.06, 'dur': 0.8}], 'VIL': sleep}},
        5: {**still('MIK'), **near(mik, -30, 5.2), 'cast': ['MIK', 'JJ', 'VIL'], 'set': {'MIK': at(mik, 'stand_worried', 'worry')},
            'acts': {'MIK': [pose(0.1, 'hands_up_small'), pose(1.2, 'lean_in'), pose(1.9, 'open_palms_explain')], 'VIL': sleep}},
        6: {**row, 'cast': ['JJ', 'VIL', 'MIK'],
            'acts': {'JJ': [pose(0.1, 'sneak'), walk(0.25, 0.6, (-87.8, -26.8)), {'t': 0.9, 'turn': 180, 'dur': 0.2}, pose(1.2, 'stand_neutral'), face(1.3, 'joy')], 'VIL': [*sleep, pose(0.9, 'hug')]}},
        7: {**lens((-85.6, 4.7, -23.4), (-92.6, 2.9, -13), 46), 'cast': ['VIL2'], 'acts': {'VIL2': [walk(0, 1.7, (-92, -17.2)), pose(1.7, 'head_tilt_curious')]}},
        8: {**still('JJ'), **front(jj, -12, 5.6, 40), 'cast': ['JJ', 'MIK', 'VIL2'], 'set': {'JJ': at(jj, 'stand_worried', 'fear'), 'MIK': at(mik, 'stand_worried', 'fear')},
            'cut': [cut(3.0, 'JJ', lens((-107.5, 4.5, -23.6), (-94, 2.8, -25.8), 42))],
            'acts': {'JJ': [pose(0.2, 'jolt_startle'), pose(0.8, 'scared_hands_up'), pose(1.9, 'open_palms_explain'), walk(2.9, 1.5, (-101.5, -27), run=True)],
                     'MIK': [pose(0.5, 'flinch'), walk(2.9, 1.3, (-102.4, -24.2), run=True)]}},
    }


def c12():
    jj, mik = (179, -203.5, 180), (174.6, -200.6, 180)
    return {
        '_put': {'JJ': [178, -176, 0], 'MIK': [174, -174.5, 0], 'CHK1': [185.5, -187, 60], 'CHK2': [169.5, -184, -60], 'CHK3': [188, -190, 90]},
        0: {**lens((177.4, 3.9, -212.5), (176.8, 2.5, -194), 40),
            'acts': {'JJ': [walk(0, 1.25, (178.8, -197.6), run=True), {'t': 1.25, 'move': [0.2, -5.9], 'dur': 0.5}, {'t': 1.2, 'lift': 3.8, 'dur': 0.6}, {'t': 1.8, 'turn': 180, 'dur': 0.35}],
                     'MIK': [walk(0.05, 1.75, mik[:2], run=True), {'t': 0.5, 'lift': 1.2, 'dur': 0.5}, {'t': 1.85, 'turn': 180, 'dur': 0.35}]}},
        1: {**front(jj, -16, 5.2, 40), 'set': {'JJ': at(jj, 'duck_peek', 'worry')},
            'acts': {'JJ': [pose(0.3, 'hands_up_small'), pose(1.3, 'look_over_shoulder', 0.4), pose(2.2, 'duck_peek'), face(2.3, 'calm'), pose(2.6, 'arms_crossed_smug')]}},
        2: {**lens((179.6, 2.5, -195.4), (184.6, 1.0, -187.2), 40), 'cast': ['CHK1', 'CHK2', 'CHK3']},
        3: {**lens((178.4, 4.4, -183.6), (178, 2.5, -196.8), 42), 'set': {'JJ': at((176.2, -198.8, 180), 'sneak', 'worry')},
            'acts': {'JJ': [walk(0.1, 1.9, (177.4, -194.6))], 'CHK1': [walk(0.3, 1.7, (180.6, -195.6))], 'CHK2': [walk(0.4, 1.7, (173.8, -195))], 'CHK3': [walk(0.5, 1.7, (185.4, -194.6))]}},
        4: {**front(mik, 14, 5.2, 40), 'set': {'MIK': at(mik, 'stand_smile', 'laugh')},
            'acts': {'MIK': [pose(0.2, 'hands_up_small'), pose(1.3, 'point_side_happy'), pose(2.7, 'laugh_bend')]}},
        5: {**lens((180.6, 4.4, -186.2), (174.6, 2.4, -192), 44), 'dist': 1, 'set': {'JJ': at((177.4, -194.6, 140), 'stand_worried', 'worry'), 'FARM': at((163.5, -186.5, -60), 'stand_neutral', 'calm', 'pumpkin')},
            'acts': {'FARM': [walk(0, 1.2, (173, -191.2)), pose(1.2, 'kneel_beg'), face(0.5, 'love')], 'JJ': [pose(1.0, 'recoil_back')]}},
        6: {**front((177.4, -194.6, 140), -16, 5.3, 40), 'set': {'JJ': at((177.4, -194.6, 140), 'stand_worried', 'fear')},
            'acts': {'JJ': [pose(0.1, 'push_hands'), pose(1.1, 'hands_up_small'), pose(2.0, 'recoil_back')]}},
        8: {**front(mik, 10, 5.0, 40), 'set': {'MIK': at(mik, 'stand_worried', 'surprise')},
            'acts': {'MIK': [pose(0.1, 'jolt_startle'), face(0.6, 'joy'), pose(0.7, 'point_up'), pose(1.9, 'point_side_happy'), pose(3.0, 'fist_pump')]}},
        9: {**lens((189.4, 4.5, -217), (188.8, 2.6, -200), 40), 'set': {'JJ': at((187.4, -194, 0), 'run_scared', 'fear'), 'MIK': at((191, -195, 0), 'run_scared', 'joy')},
            'acts': {'JJ': [walk(0, 2.1, (187, -209.6), run=True), {'t': 1.1, 'lift': 1.2, 'dur': 0.5}],
                     'MIK': [walk(0.1, 2.0, (190.8, -208.2), run=True), {'t': 1.3, 'lift': 1.2, 'dur': 0.5}],
                     'CHK1': [walk(0.4, 1.7, (194, -204), run=True)]}},
    }


def c13():
    jj, mik = (1172.4, 46.25, -170), (1175.6, 46.25, 172)
    two = lens((1174.6, 4.6, 52.2), (1174, 3.6, 46.25), 46)
    away = (1169, 43.6, -90)
    return {
        0: {**lens((1183.5, 5.2, 49.6), (1168.5, 2.5, 45), 42),
            'acts': {'JJ': [walk(0, 1.3, away[:2], run=True), pose(1.4, 'point_side_happy'), face(1.4, 'joy')], 'MIK': [walk(0.1, 1.3, (1166.6, 48), run=True), pose(1.6, 'stand_neutral')]}},
        1: {**front(away, -46, 5.2, 40), 'set': {'JJ': at(away, 'stand_smile', 'joy')}, 'cut': False,
            'acts': {'JJ': [pose(0.1, 'point_forward'), pose(1.2, 'cheer_arms_up'), pose(2.0, 'hands_up_small')]}},
        2: {**lens((1183, 5.4, 50.8), (1172.6, 2.5, 45.6), 38), 'set': {'JJ': at(away, 'run_scared', 'joy'), 'MIK': at((1166.6, 48, -90), 'run_scared', 'fear')},
            'acts': {'JJ': [walk(0.1, 0.55, jj[:2]), {'t': 0.1, 'lift': 1.9, 'dur': 0.55}, {'t': 0.75, 'turn': -60, 'dur': 0.25}, pose(1.2, 'duck_peek')],
                     'MIK': [walk(0.45, 0.65, mik[:2]), {'t': 0.45, 'lift': 1.9, 'dur': 0.65}, {'t': 1.15, 'turn': -60, 'dur': 0.25}, pose(1.5, 'duck_peek')]}, 'dur': 2.0},
        3: {**still('JJ'), **lens((1175.2, 4.9, 52.3), (1174, 3.0, 46.25), 54), 'set': {'JJ': at(jj, 'duck_low', 'joy'), 'MIK': at(mik, 'duck_low', 'fear')},
            'acts': {'JJ': [pose(0.3, 'duck_peek'), pose(1.0, 'head_tilt_curious')], 'MIK': [pose(0.6, 'duck_peek'), face(1.1, 'calm')]}},
        4: {**still('MIK'), **two, 'set': {'JJ': at(jj, 'duck_peek', 'joy'), 'MIK': at(mik, 'stand_smile', 'smug')},
            'acts': {'MIK': [pose(0.1, 'open_palms_explain'), pose(1.5, 'arms_crossed_smug'), pose(2.9, 'laugh_bend')], 'JJ': [pose(1.9, 'stand_smile'), pose(2.7, 'laugh_bend')]}},
        5: {**lens((1170.5, 4.9, 50), (1157, 2.7, 46.3), 40)},
        6: {**still('JJ'), **two, 'cast': ['JJ', 'MIK'], 'set': {'JJ': at(jj, 'stand_worried', 'anger'), 'MIK': at(mik, 'stand_worried', 'worry')},
            'acts': {'JJ': [pose(0.1, 'angry_fists'), pose(0.9, 'open_palms_explain')], 'MIK': [pose(0.4, 'recoil_back')]}},
        7: {**lens((1203, 4.4, 49.8), (1181, 2.6, 46), 34), 'set': {'JJ': at((1173.1, 46.25, -90), 'jolt_startle', 'fear'), 'MIK': at((1174.9, 46.25, -90), 'jolt_startle', 'fear')},
            'acts': {'JJ': [{'t': 0.1, 'lift': 1.7, 'dur': 0.45}, walk(0.2, 1.9, (1184, 44.4), (1194, 44.4), run=True)], 'MIK': [{'t': 0.05, 'lift': 1.7, 'dur': 0.45}, walk(0.1, 1.9, (1186, 48.6), (1193.4, 48.8), run=True)]}},
        8: {**lens((1201.5, 4.3, 50.4), (1180, 2.6, 46.3), 36)},
    }


def c14():
    end, back = (1248.5, 47, -90), (1244.5, 46, -90)
    return {
        1: {**lens((1252.1, 4.5, 46.4), (1248.5, 3.9, 47), 54), 'set': {'JJ': at(end, 'stand_worried', 'worry')},
            'acts': {'JJ': [pose(0.3, 'head_tilt_curious'), pose(1.2, 'lean_in'), face(1.9, 'fear'), pose(2.1, 'jolt_startle'), pose(2.8, 'scared_hands_up')]}},
        2: {**front(back, -14, 4.8, 40), 'set': {'MIK': at(back, 'shocked_freeze', 'worry')}, 'acts': {'MIK': [face(0.2, 'fear'), pose(0.3, 'scared_hands_up')]}},
        3: {'acts': {'JJ': [walk(0.1, 1.1, (1248.75, 63), run=True), {'t': 1.15, 'lift': 0.9, 'dur': 0.5}, pose(0.6, 'scream_arms_up')],
                     'MIK': [walk(0.2, 1.1, (1251.2, 63.6), run=True), {'t': 1.25, 'lift': 0.9, 'dur': 0.5}, pose(0.7, 'shocked_freeze')]},
            **lens((1249.6, 3.4, 74), (1249.7, 3.1, 60), 50)},
        4: lens((1250.4, 5.4, 82), (1250.4, 2.4, 69), 52),
        5: {**lens((1251.8, 2.2, 84.2), (1251.5, 0.5, 74), 40),
            'acts': {'JJ': [pose(0.3, 'dizzy_sway'), {'t': 0.4, 'turn': -30, 'dur': 0.4}, {'t': 1.1, 'turn': 30, 'dur': 0.4}], 'MIK': [{'t': 0.7, 'turn': 25, 'dur': 0.4}, {'t': 1.4, 'turn': -25, 'dur': 0.4}]}},
        7: {**lens((1254.6, 2.2, 82.4), (1251.4, 0.9, 74), 40)},
    }


def c16():
    jj, mik = (1290, 86, 180), (1290, 71, 40)
    return {
        '_put': {'MIKC': [1257, 67.5, 180, -2.5], 'VIL2': [1254, 64.1, -90], 'VIL4': [1249, 63.9, -90], 'COP': [1244, 64.2, -90]},
        0: {**lens((1268.5, 2.6, 78.5), (1256.6, 0.6, 69.6), 36), 'acts': {'JJ': [walk(0.1, 2.2, (1256, 73.4), (1263.2, 75), run=True)], 'MIKC': [{'t': 0.9, 'turn': -70, 'dur': 0.35}]}},
        2: {**lens((1291.6, 4.7, 97), (1290, 2.8, 77), 38), 'set': {'JJ': at((1290, 66, 180), 'run_scared', 'fear')}, 'acts': {'JJ': [walk(0, 2.3, (1290, 87), run=True)]}},
        4: {**lens((1288.2, 4.7, 80), (1290, 2.9, 69), 40), 'set': {'MIKC': at((1290.4, 61, 180), 'trance_walk', 'love')},
            'acts': {'MIKC': [walk(0, 1.3, (1290, 71)), pose(1.35, 'head_tilt_curious'), face(1.3, 'love')]}},
        5: {**front(mik, 14, 7.0, 40, h=4.9, ly=3.3), 'set': {'MIKC': at(mik, 'hand_to_mouth', 'love')},
            'cut': [cut(2.1, 'MIKC', front(mik, -16, 5.2, 40, h=4.7))],
            'acts': {'MIKC': [pose(0.1, 'kneel_shout'), pose(1.5, 'wave_hi'), pose(2.4, 'point_side_happy'), pose(3.5, 'cheer_arms_up')]}},
        6: {**lens((1282.5, 4.9, 68.6), (1262, 2.5, 64), 40),
            'acts': {'VIL2': [walk(0, 2.15, (1275.6, 67.4), run=True)], 'VIL4': [walk(0, 2.15, (1272, 64.2), run=True)], 'COP': [walk(0, 2.15, (1268, 67), run=True)]}},
        8: {**lens((1301, 4.6, 118), (1294, 2.6, 99), 40), 'set': {'JJ': at((1291.4, 93, 180), 'run_scared', 'anger')}, 'acts': {'JJ': [walk(0, 1.95, (1293.4, 100), (1297.6, 109.4), run=True)]}},
    }


def c20():
    # (the hut: the cauldron at 1101.25, -173.75, the table in the north-west corner, the door in the south wall)
    jj, sis, witch = (1104, -169, 0), (1107, -168, 0), (1097, -177, -143)
    give = (1100.4, -169.8, -90)
    return {
        0: {**lens((1108.6, 5.2, -187.4), (1100.8, 2.7, -174.4), 47),
            'acts': {'WITCH': [pose(0.1, 'reach_table'), {'t': 0.9, 'turn': 130, 'dur': 0.5}, pose(1.5, 'point_up'), face(1.4, 'joy')], 'JJ': [pose(1.5, 'lean_in')], 'SIS': [pose(1.7, 'head_tilt_curious')]}},
        1: {**lens((1105.4, 4.9, -170.8), (1098.6, 3.1, -176.2), 44), 'cast': ['WITCH'],
            'props': [{'kind': 'flower', 'at': [1097.9, 4.2, -176.4], 'yaw': 0, 'scale': 0.5, 'to': [1101.2, 2.1, -173.8], 'tm': 0.8, 'dur': 0.45, 'arc': 2, 't0': 0.8, 't1': 1.3}]},
        3: {**front(jj, 14, 5.0, 40), 'acts': {'JJ': [face(0.2, 'joy'), pose(0.2, 'lean_in'), pose(1.4, 'fist_pump')]}},
        4: {**lens((1107, 4.7, -177.6), (1102.6, 3, -169.4), 42), 'set': {'WITCH': at((1097.6, -172.6, -120), 'stand_neutral', 'laugh', 'spellbook'), 'JJ': at(jj, 'stand_smile', 'joy')},
            'acts': {'WITCH': [walk(0.1, 0.9, (1098.4, -170), give[:2]), pose(1.05, 'hold_item_forward')], 'JJ': [{'t': 0.9, 'turn': 25, 'dur': 0.3}]}},
        5: {**still('JJ'), **front(jj, 16, 4.9, 40), 'set': {'JJ': at(jj, 'stand_neutral', 'calm', 'spellbook'), 'WITCH': at(give, 'stand_neutral', 'calm', '')},
            'acts': {'JJ': [pose(0.1, 'lean_in'), pose(1.3, 'head_tilt_curious'), face(1.3, 'worry'), pose(2.2, 'lean_in')]}},
        6: {**still('JJ'), **front(jj, -16, 4.5, 40), 'set': {'JJ': at(jj, 'stand_neutral', 'calm', 'spellbook')},
            'acts': {'JJ': [pose(0.1, 'stand_neutral'), face(0.4, 'surprise'), {'t': 1.2, 'turn': -40, 'dur': 0.35}, pose(1.7, 'recoil_back')]}},
        8: {**still('SIS'), **front(sis, 22, 4.7, 40), 'cast': ['SIS', 'JJ', 'WITCH'],
            'set': {'SIS': at(sis, 'stand_neutral', 'surprise'), 'JJ': at((*jj[:2], -45), 'stand_neutral', 'worry', 'spellbook'), 'WITCH': at((*give[:2], -60), 'stand_neutral', 'calm', '')},
            'cut': [cut(1.35, 'JJ', lens((1108.6, 4.6, -174.6), (1102.6, 3.6, -169.4), 40)), cut(2.6, 'SIS', front(sis, 14, 4.4, 40))],
            'acts': {'SIS': [pose(0.1, 'recoil_back'), pose(0.8, 'stand_worried'), pose(1.4, 'stand_worried'), pose(2.7, 'hands_up_small'), pose(3.4, 'recoil_back')], 'WITCH': [pose(1.6, 'point_forward')], 'JJ': [pose(1.7, 'lean_in')]}},
    }


def c21():
    sis, jj, witch = (1101.6, -177.6, 180), (1106, -172.6, 55), (1096.2, -175, -110)
    return {
        '_put': {'SIS': [*sis], 'JJ': [*jj], 'WITCH': [*witch]},
        0: {**lens((1100.6, 5.3, -163.6), (1101, 2.6, -176), 42),
            'acts': {'SIS': [pose(0.2, 'lean_in'), face(0.7, 'closed'), pose(0.8, 'angry_fists'), {'t': 0.9, 'cycle': 'shake', 'cdur': 1.2}]}},
        1: {**still('SIS'), **front(sis, 12, 5.2, 40), 'cast': ['SIS', 'JJ'], 'set': {'SIS': at(sis, 'stand_worried', 'worry')},
            'cut': [cut(2.9, 'JJ', front(jj, -20, 4.8, 40))],
            'acts': {'SIS': [pose(0.1, 'open_palms_explain'), face(0.8, 'anger'), pose(1.1, 'arms_crossed_annoyed'), pose(2.3, 'power_spread')], 'JJ': [pose(3.1, 'head_tilt_curious')]}},
        2: {**front(jj, -10, 4.9, 40), 'acts': {'JJ': [pose(0.1, 'head_tilt_curious'), pose(1.0, 'point_up'), face(1.0, 'joy')]}},
        3: {**still('JJ'), **front(jj, 12, 5.0, 40), 'cast': ['JJ', 'SIS'], 'set': {'JJ': at(jj, 'point_up', 'joy'), 'SIS': at(sis, 'arms_crossed', 'calm')},
            'cut': [cut(2.5, 'SIS', front(sis, 34, 4.8, 40))],
            'acts': {'JJ': [pose(0.5, 'open_palms_explain'), pose(1.4, 'sad_slump'), pose(2.2, 'open_palms_explain')], 'SIS': [pose(2.7, 'head_tilt_curious'), face(3.2, 'smug')]}},
        4: {**front(sis, 16, 4.8, 40), 'set': {'SIS': at(sis, 'stand_neutral', 'calm')}, 'acts': {'SIS': [pose(0.1, 'head_tilt_curious'), face(0.7, 'laugh')]}},
        5: {**still('SIS'), **front(sis, 12, 5.2, 40), 'cast': ['SIS', 'JJ'], 'set': {'SIS': at(sis, 'stand_neutral', 'laugh'), 'JJ': at(jj, 'stand_neutral', 'joy')},
            'cut': [cut(2.5, 'JJ', front(jj, -14, 4.8, 40))],
            'acts': {'SIS': [pose(0.05, 'point_laugh'), pose(1.5, 'arms_crossed_smug')], 'JJ': [face(2.7, 'worry'), pose(3.0, 'arms_crossed_annoyed')]}},
        6: {**front(witch, -14, 6.4, 40, ly=3.4)},
        7: {**still('JJ'), **front(jj, 10, 4.9, 40), 'cast': ['JJ', 'SIS'], 'set': {'JJ': at(jj, 'stand_worried', 'fear'), 'SIS': at((1104.4, -177.4, 180), 'stand_worried', 'worry')},
            'cut': [cut(2.7, 'JJ', lens((1099.6, 4.5, -160.6), (1103.4, 2.7, -172), 42))],
            'acts': {'JJ': [pose(0.1, 'jolt_startle'), pose(0.9, 'point_side_happy'), pose(1.8, 'scared_hands_up'), pose(2.65, 'stand_worried', 0.1), walk(2.75, 1.3, (1103, -168), (1099.8, -165), run=True)],
                     'SIS': [walk(2.7, 1.5, (1106.4, -172), (1104, -165.6), run=True)]}},
    }


def c22():
    door, sis = (1100, -162, 180), (1107.4, -170.4, 20)
    return {
        '_put': {'SIS': [*sis]},
        0: {**lens((1108.6, 5.2, -187.4), (1100.8, 2.7, -174.4), 47)},
        5: {**front(sis, 12, 4.9, 40), 'set': {'SIS': at(sis, 'stand_worried', 'surprise')}, 'acts': {'SIS': [pose(0.2, 'recoil_back'), pose(1.1, 'stand_worried'), pose(1.8, 'arms_crossed_annoyed'), pose(2.7, 'open_palms_explain')]}},
        4: {**lens((1107.8, 4.7, -170.6), (1101, 3, -163), 38), 'cast': ['JJ'], 'set': {'JJ': at((1102.8, -167.4, 150), 'run_scared', 'fear')},
            'acts': {'JJ': [walk(0, 0.7, door[:2], run=True), pose(0.75, 'pull_back'), {'t': 0.85, 'cycle': 'shake', 'cdur': 0.7}, {'t': 1.55, 'turn': -140, 'dur': 0.35}, pose(1.7, 'scared_hands_up')]}},
        6: {**lens((1105.8, 4.7, -174.2), (1100.6, 2.7, -165.4), 42), 'set': {'JJ': at((1100, -162.2, -10), 'stand_worried', 'fear'), 'WITCH': at((1096.6, -170.6, -150), 'stand_neutral', 'love', 'ring')},
            'acts': {'WITCH': [walk(0, 0.7, (1097.4, -166.4)), {'t': 0.7, 'turn': 50, 'dur': 0.25}, pose(0.9, 'kneel_beg')], 'JJ': [pose(0.9, 'recoil_back'), pose(1.3, 'scared_hands_up')]}},
        7: {**front((1100, -162.2, 0), 12, 5.4, 40), 'set': {'JJ': at((1100, -162.2, 0), 'scared_hands_up', 'fear')},
            'acts': {'JJ': [pose(0.1, 'scream_arms_up'), {'t': 0.2, 'lift': 0.5, 'dur': 0.3}, {'t': 0.8, 'lift': 0.4, 'dur': 0.3}, {'t': 1.2, 'turn': 35, 'dur': 0.3}, {'t': 1.8, 'turn': -55, 'dur': 0.4}, pose(1.3, 'jolt_startle')]}},
    }


def c23():
    jj, witch, mik = (1101, -167, 0), (1098, -167, -90), (1104, -167, 90)
    sis = (1105, -177.4, 180)
    tug = lens((1104.8, 4.8, -176.4), (1101, 2.9, -167), 40)
    # (the three go left and right together, nobody turns: a step (`walk`) would turn them where they go)
    drag = lambda t0, n: [{'t': round(t0 + 0.55 * k, 2), 'move': [(0.6 if k == 0 else 1.2) * (1 if k % 2 else -1), 0], 'dur': 0.42} for k in range(n)]
    return {
        '_put': {'JJ': [1101, -167, -30], 'WITCH': [1097.4, -167.6, -90], 'SIS': [*sis]},
        0: {**lens((1107.2, 4.9, -176.6), (1100.2, 2.8, -165), 42),
            'set': {'WITCH': at((1097.4, -167.6, -90), 'kneel_beg', 'love', 'ring'), 'MIKC': at((1100.4, -160.6, 0), 'kick_front', 'anger', 'bouquet'), 'JJ': at((1101, -167, -30), 'scared_hands_up', 'fear')},
            'acts': {'JJ': [pose(0.15, 'jolt_startle'), {'t': 0.7, 'turn': -110, 'dur': 0.4}, face(1.0, 'surprise')], 'MIKC': [pose(0.6, 'stand_neutral')], 'WITCH': [face(0.4, 'surprise'), pose(0.5, 'recoil_back')]}},
        1: {**front((1104, -164.4, 0), -12, 5.2, 40), 'set': {'MIKC': at((1103, -161.6, 0), 'stand_neutral', 'anger', 'bouquet')},
            'acts': {'MIKC': [walk(0, 0.4, (1104, -164.4), run=True), pose(0.45, 'angry_shout_point'), pose(1.6, 'hands_hips'), pose(2.4, 'angry_fists')]}},
        2: {**tug, 'touch': None, 'set': {'JJ': at(jj, 'stand_worried', 'fear'), 'WITCH': at((1096.6, -168.6, -90), 'stand_neutral', 'love', ''), 'MIKC': at((1105.4, -165.6, 90), 'stand_neutral', 'anger', '')},
            'acts': {'WITCH': [walk(0, 0.45, (1096.6, -166.4)), {'t': 0.45, 'turn': -20, 'dur': 0.1}, pose(0.5, 'pull_back'), *drag(0.75, 3)], 'MIKC': [walk(0, 0.45, mik[:2]), pose(0.5, 'pull_back'), *drag(0.75, 3)],
                     'JJ': [pose(0.55, 'squeezed'), *drag(0.75, 3)]}},
        3: {**still('JJ'), **front(jj, 8, 5.4, 42), 'cast': ['JJ', 'WITCH', 'MIKC'], 'set': {'JJ': at(jj, 'squeezed', 'fear'), 'WITCH': at(witch, 'pull_back', 'love', ''), 'MIKC': at(mik, 'pull_back', 'anger', '')},
            'acts': {'JJ': [{'t': round(0.1 + 0.55 * k, 2), 'move': [(0.35 if k == 0 else 0.7) * (1 if k % 2 else -1), 0], 'dur': 0.42} for k in range(6)],
                     'WITCH': [pose(round(0.1 + 0.55 * k, 2), 'pull_back' if k % 2 == 0 else 'lean_in', 0.3) for k in range(6)],
                     'MIKC': [pose(round(0.1 + 0.55 * k, 2), 'lean_in' if k % 2 == 0 else 'pull_back', 0.3) for k in range(6)]}},
        4: {**front(sis, 14, 5.0, 40), 'set': {'SIS': at(sis, 'arms_crossed', 'anger')}, 'acts': {'SIS': [face(0.3, 'surprise'), pose(0.5, 'recoil_back'), face(1.2, 'sad'), pose(1.2, 'stand_worried')]}},
        5: {**still('SIS'), **front(sis, -12, 5.0, 40), 'set': {'SIS': at(sis, 'stand_worried', 'fear')}, 'acts': {'SIS': [pose(0.1, 'angry_shout_point'), pose(1.1, 'open_palms_explain'), pose(2.1, 'stand_worried')]}},
        6: {**still('SIS'), **front(sis, 10, 4.3, 40, h=4.0, ly=3.8), 'set': {'SIS': at(sis, 'stand_worried', 'sad')}, 'acts': {'SIS': [face(0.2, 'cry'), pose(0.3, 'head_tilt_curious'), pose(1.7, 'sad_slump')]}},
        7: {**lens((1099, 5.6, -168.9), (1101.6, 3.1, -175.6), 38), 'set': {'SIS': at((1104.2, -177.4, 90), 'stand_worried', 'cry')},
            'acts': {'SIS': [walk(0, 0.6, (1101.6, -176.6)), {'t': 0.6, 'turn': 90, 'dur': 0.25}, pose(0.9, 'lean_in'), face(1.6, 'surprise'), pose(1.7, 'recoil_back')]}},
        8: {'gaze': {'at': [1101.25, 2.5, -173.75], 'who': ['MIKC', 'WITCH', 'SIS']}, **front(jj, 8, 5.0, 40), 'cast': ['JJ', 'MIKC', 'WITCH', 'SIS'],
            'set': {'JJ': at(jj, 'stand_worried', 'surprise'), 'MIKC': at((1104.2, -167, 20), 'stand_neutral', 'surprise', ''), 'WITCH': at((1097.8, -167, -20), 'stand_neutral', 'surprise', ''), 'SIS': at((1101.6, -178, 180), 'stand_worried', 'surprise')},
            'cut': [cut(1.3, 'SIS', lens((1098.8, 6.2, -168.4), (1101.4, 2.9, -175), 40)), cut(2.6, 'JJ', tug)],
            'acts': {'JJ': [pose(0.1, 'jolt_startle'), pose(0.7, 'point_forward'), face(2.4, 'joy'), pose(2.7, 'cheer_arms_up'), {'t': 2.8, 'lift': 0.9, 'dur': 0.45}],
                     'MIKC': [pose(2.9, 'head_tilt_curious')], 'WITCH': [pose(3.0, 'open_palms_explain')]}},
    }


def c25():
    jj, sis, man = (1.6, 25.8, 180), (6.6, 25.6, 180), (5, 36.25, 0, 1.25)
    return {
        '_put': {'VIL5': [5, 36.25, 0, 1.25], 'JJ': [30, 6.5, 90], 'SIS': [31, 1.5, 90]},
        0: {**lens((3.6, 4.7, 10.4), (18, 2.7, 6), 40), 'acts': {'JJ': [walk(0, 2.2, (12.6, 8.6))], 'SIS': [walk(0.1, 2.2, (14, 4.6))]}},
        1: {**lens((-15.5, 4.6, 5), (-30, 2.6, -0.4), 38)},
        4: {**front(jj, 14, 5.2, 40), 'set': {'JJ': at(jj, 'duck_peek', 'fear')},
            'acts': {'JJ': [pose(0.1, 'hands_up_small'), pose(1.1, 'look_over_shoulder', 0.4), pose(1.9, 'duck_peek'), pose(2.7, 'shocked_freeze')]}},
        5: {**lens((6.6, 6.2, 28.4), (5, 4.9, 36.2), 34)},
        6: {**lens((8.6, 6.2, 27.6), (4.8, 4.2, 36.2), 38), 'cast': ['VIL5', 'JJ', 'SIS'], 'set': {'VIL5': at(man, 'head_tilt_curious', 'love'), 'JJ': at((*jj[:2], -170), 'hide_peek', 'fear'), 'SIS': at((*sis[:2], 170), 'stand_worried', 'worry')},
            'cut': [cut(0.95, 'JJ', lens((4.1, 4.8, 31.6), (4.1, 3.4, 25.6), 44))],
            'acts': {'JJ': [pose(0.3, 'flinch'), pose(1.0, 'jolt_startle'), pose(1.5, 'stand_worried')], 'SIS': [pose(1.05, 'jolt_startle'), pose(1.6, 'recoil_back')], 'VIL5': [pose(0.1, 'cheer_arms_up'), {'t': 0.2, 'lift': 0.5, 'dur': 0.35}]}},
        7: {**front(jj, -12, 5.0, 40), 'set': {'JJ': at(jj, 'stand_worried', 'anger')}, 'acts': {'JJ': [pose(0.1, 'angry_fists'), pose(1.0, 'open_palms_explain'), pose(2.0, 'point_side_happy'), pose(2.8, 'arms_crossed_annoyed')]}},
        8: {**lens((7.5, 4.7, 13.6), (-7, 2.7, 5), 40),
            'set': {'VIL2': at((-13, 2, -100), 'trance_walk', 'love', 'bouquet'), 'VIL4': at((-17, -0.4, -100), 'trance_walk', 'love', 'bouquet'), 'COP': at((-18.5, 4.2, -100), 'trance_walk', 'love', 'flower')},
            'acts': {'VIL2': [walk(0.1, 2.0, (0.6, 9.4), run=True)], 'VIL4': [walk(0.2, 1.9, (-1.6, 6.2), run=True)], 'COP': [walk(0.3, 1.8, (-5.4, 11), run=True)]}},
    }


def c27():
    jj, mik = (-111.25, 17, 180), (-107.6, 22.4, 180)
    away = lens((-104.4, 4.6, 28.6), (-109.6, 3.1, 20), 42)
    rain = lens((-110.4, 7.4, 34.5), (-110.4, 2.7, 18.4), 42)
    return {
        0: {**lens((-119.4, 4.7, 26), (-110.6, 2.8, 20.4), 48)},
        2: {**front(jj, -38, 6.4, 42, ly=3.4)},
        3: {**away, 'set': {'MIKC': at((-111, 19.6, 0), 'reach_window', 'love', 'potion'), 'JJ': at(jj, 'wind_up_r', 'surprise', '')},
            'acts': {'JJ': [pose(0.1, 'jolt_startle'), pose(0.9, 'point_forward')], 'MIKC': [walk(0.15, 0.7, mik[:2], run=True), {'t': 0.85, 'turn': -30, 'dur': 0.2}, pose(0.5, 'hand_behind', 0.25)]}},
        4: {**still('MIKC'), **front(mik, 12, 5.2, 40), 'cast': ['MIKC', 'JJ'], 'set': {'MIKC': at(mik, 'hand_behind', 'cry', 'potion'), 'JJ': at(jj, 'stand_worried', 'surprise', '')},
            'cut': [cut(2.3, 'JJ', front(jj, 16, 4.9, 40))],
            'acts': {'MIKC': [pose(0.8, 'recoil_back'), pose(1.6, 'stand_worried')], 'JJ': [pose(2.4, 'hands_up_small'), face(2.6, 'sad'), pose(3.2, 'stand_worried')]}},
        5: {**still('JJ'), **front(jj, 24, 5.0, 40), 'cast': ['JJ', 'MIKC'], 'set': {'JJ': at(jj, 'stand_worried', 'sad', ''), 'MIKC': at(mik, 'stand_worried', 'cry', 'potion')},
            'cut': [cut(2.9, 'MIKC', front(mik, -14, 4.6, 40))],
            'acts': {'JJ': [pose(0.8, 'hand_on_chest'), face(1.2, 'joy'), pose(2.2, 'open_palms_explain')], 'MIKC': [face(3.2, 'sad'), pose(3.4, 'head_tilt_curious'), pose(4.2, 'hand_on_chest')]}},
        6: {**front(mik, 8, 4.4, 40), 'set': {'MIKC': at(mik, 'stand_worried', 'sad', 'potion')}, 'acts': {'MIKC': [pose(0.4, 'look_up')]}},
        7: {**still('MIKC'), **front(mik, 14, 5.0, 40), 'cast': ['MIKC', 'JJ'], 'set': {'MIKC': at(mik, 'stand_worried', 'sad', 'potion'), 'JJ': at(jj, 'stand_worried', 'joy', '')},
            'cut': [cut(2.2, 'JJ', front(jj, 14, 4.8, 40)), cut(3.2, 'MIKC', front(mik, -10, 4.4, 40))],
            'acts': {'MIKC': [pose(0.3, 'hand_on_chest'), pose(1.4, 'look_up'), face(2.0, 'closed'), pose(3.3, 'wind_up_r', 0.6)], 'JJ': [face(2.4, 'surprise'), pose(2.5, 'jolt_startle')]}},
        8: {**lens((-109.4, 3.6, 31.4), (-109.6, 4.3, 20), 44), 'set': {'MIKC': at(mik, 'wind_up_r', 'closed', ''), 'JJ': at(jj, 'jolt_startle', 'surprise', '')},
            'props': [{'kind': 'potion', 'at': [-107.4, 5.4, 22], 'yaw': 0, 'scale': 0.8, 'to': [-111, 7.4, 6], 'tm': 0.2, 'dur': 1.2, 'spin': 720, 'arc': 9, 't0': 0.2, 't1': 1.45}],
            'acts': {'MIKC': [pose(0.05, 'kneel_shout', 0.12), pose(1.1, 'stand_worried')], 'JJ': [pose(0.3, 'flinch'), pose(0.8, 'look_up')]}},
        9: {**rain, 'set': {'JJ': at(jj, 'stand_worried', 'surprise', ''), 'MIKC': at(mik, 'stand_worried', 'surprise', ''), 'VIL2': at((-103.6, 20.4, 160), 'stand_neutral', 'love'), 'VIL3': at((-117, 20.6, -160), 'stand_neutral', 'love')}},
        10: {**front(jj, -8, 4.8, 40, h=5.0, ly=4.0)},
        11: {**still('JJ'), **lens((-109.6, 4.7, 29.4), (-109.6, 3.2, 19.6), 38), 'cast': ['JJ', 'MIKC'], 'set': {'JJ': at((-111.6, 19.4, 170), 'stand_smile', 'laugh', ''), 'MIKC': at((-107.6, 20, -170), 'look_up', 'joy', '')},
             'cut': [cut(2.4, 'MIKC', front((-107.6, 20, -170), 8, 4.8, 40))],
             'acts': {'JJ': [pose(0.2, 'cheer_arms_up'), {'t': 0.9, 'lift': 1, 'dur': 0.45}, pose(1.6, 'point_up'), {'t': 1.8, 'lift': 0.8, 'dur': 0.45}],
                      'MIKC': [pose(0.8, 'hands_up_small'), pose(2.5, 'dizzy_sway'), face(2.6, 'dizzy'), pose(3.4, 'stand_worried'), face(3.4, 'surprise')]}},
    }


def c01():
    # (JJ's room: the door x -45 to -40 in the south wall, z -20; the lens looks from the north, the heroes come at it)
    door, mik, side = (-42.5, -23.2, 0), (-47.4, -26.4, -20), (-46, -23.6, -13)
    crash = {'COP': [walk(0.6, 0.5, (-43.4, -23.5), run=True), pose(1.1, 'fall_forward')], 'VIL2': [walk(0.45, 0.55, (-41.6, -24.5), run=True), pose(1.0, 'fall_forward')]}
    return {
        '_put': {'JJ': [*door], 'MIK': [*mik]},
        0: {**lens((-42.2, 4.8, -33.6), (-43.6, 2.9, -23), 40),
            'acts': {'JJ': [face(0, 'fear'), pose(0, 'power_spread', 0.05), {'t': 0.15, 'cycle': 'shake', 'cdur': 0.6}, walk(0.9, 0.3, (-42.6, -25.4)), pose(0.95, 'jolt_startle'), {'t': 1.25, 'turn': 170, 'dur': 0.3}],
                     'MIK': [face(0, 'fear'), pose(0.3, 'flinch'), pose(1.0, 'scared_hands_up')]}},
        2: {**lens((-42.5, 4.4, -17), (-42.6, 3.7, -24.4), 42), 'set': {'JJ': at((-42.5, -24.2, 180), 'stand_worried', 'fear')},
            'acts': {'JJ': [pose(0.1, 'recoil_back'), pose(1.1, 'open_palms_explain'), pose(2.2, 'scared_hands_up')]}},
        3: {**lens((-41.8, 4.6, -31.4), (-43.8, 2.9, -23.2), 40), 'set': {'JJ': at(door, 'power_spread', 'fear'), 'MIK': at(side, 'squeezed', 'fear')},
            'acts': {'JJ': [{'t': 0.65, 'cycle': 'shake', 'cdur': 0.7}], 'MIK': [pose(0.1, 'push_hands'), {'t': 0.7, 'cycle': 'shake', 'cdur': 0.6}, pose(0.9, 'flinch')]}},
        4: {**still('MIK'), **front(side, 8, 5.0, 46), 'cast': ['MIK', 'JJ'], 'set': {'MIK': at(side, 'squeezed', 'fear'), 'JJ': at(door, 'power_spread', 'fear')},
            'acts': {'MIK': [pose(0.3, 'flinch'), pose(1.0, 'open_palms_explain'), pose(2.1, 'jolt_startle')], 'JJ': [{'t': 0.4, 'cycle': 'shake', 'cdur': 0.6}, {'t': 1.7, 'cycle': 'shake', 'cdur': 0.6}]}},
        5: {**lens((-42.6, 4.9, -36), (-43.2, 2.5, -24.6), 48), 'set': {'JJ': at(door, 'power_spread', 'fear'), 'MIK': at(side, 'squeezed', 'fear')},
            'acts': {'JJ': [walk(0.25, 0.7, (-40.6, -30.6), run=True), pose(1.0, 'scared_hands_up')], 'MIK': [walk(0.25, 0.7, (-45.4, -30.4), run=True), pose(1.0, 'scared_hands_up')], **crash}},
    }


def c02():
    sis = (46, -30, -90)
    return {
        0: {**lens((57, 6, -25.6), (47.4, 2.7, -30), 40), 'acts': {'SIS': [pose(0.3, 'reach_table'), pose(1.3, 'evil_rub_hands')]}},
        3: {**front(sis, 26, 6.4, 42, h=4.4, ly=3.5), 'cut': [cut(1.7, 'SIS', front(sis, -14, 4.6, 40)), cut(3.3, 'SIS', front(sis, 18, 4.9, 40))],
            'acts': {'SIS': [pose(0.2, 'hold_item_forward'), face(0.2, 'smug'), pose(1.8, 'hold_up_trophy'), face(3.2, 'joy'), pose(3.4, 'hand_on_chest')]}},
    }


def c03():
    jj, mik = (-44.5, -12, -145), (-40, -12, 145)
    return {
        '_put': {'JJ': [*jj], 'MIK': [*mik]},
        0: {**lens((-42.2, 4.5, -2), (-42.2, 2.9, -12), 40)},
        1: {**front(mik, 14, 5.0, 40), 'cut': [cut(2.1, 'MIK', front(mik, -10, 4.4, 40)), cut(3.7, 'MIK', front(mik, 16, 4.9, 40))],
            'acts': {'MIK': [face(0.1, 'closed'), pose(0.1, 'look_up'), pose(0.75, 'kneel_shout', 0.12), pose(1.5, 'stand_worried'), face(1.6, 'sad'), pose(2.4, 'open_palms_explain'), pose(3.9, 'head_tilt_curious')]}},
        5: {**front((-31, -14, 90), -24, 6.4, 42)},
        6: {**lens((-42.2, 4.5, -2.8), (-42.2, 2.9, -12), 40)},
        7: {**front(jj, -10, 5.0, 40), 'cut': [cut(1.1, 'JJ', front(jj, 12, 4.4, 40))], 'set': {'JJ': at(jj, 'dizzy_sway', 'dizzy')},
            'acts': {'JJ': [pose(0.1, 'dizzy_sway'), pose(1.0, 'stand_worried'), face(1.1, 'surprise'), pose(1.4, 'open_palms_explain'), face(2.3, 'worry'), pose(2.4, 'head_tilt_curious')]}},
    }


def c04():
    jj, mik, sis = (-44.5, -12, -145), (-40, -12, 145), (-36.2, -11.4, 160)
    return {
        '_put': {'JJ': [*jj], 'MIK': [*mik], 'SIS': [-28, -11.4, 90]},
        0: {**still('SIS'), **lens((-40.4, 4.7, -0.6), (-40, 2.8, -11.8), 44), 'acts': {'SIS': [walk(0.1, 0.9, sis[:2], run=True), {'t': 1.0, 'turn': 70, 'dur': 0.2}, pose(1.15, 'cheer_arms_up'), {'t': 1.3, 'lift': 0.7, 'dur': 0.4}]}},
        1: {**front(sis, 12, 5.0, 40), 'set': {'SIS': at(sis, 'cheer_arms_up', 'joy')}, 'acts': {'SIS': [pose(0.2, 'open_palms_explain'), pose(1.4, 'hug')]}},
        2: {**still('JJ'), **front(jj, -12, 5.0, 40), 'cast': ['JJ'], 'set': {'JJ': at(jj, 'stand_worried', 'worry')}},
        3: {**front(jj, 14, 4.6, 40), 'set': {'JJ': at(jj, 'head_tilt_curious', 'worry')}, 'acts': {'JJ': [pose(0.2, 'recoil_back'), pose(1.1, 'hands_up_small')]}},
        4: {**front(mik, 16, 5.6, 40), 'set': {'MIK': at(mik, 'stand_neutral', 'calm')}, 'acts': {'MIK': [pose(0.2, 'bow_low'), pose(0.95, 'lean_in'), face(1.1, 'surprise')]}},
        5: {**still('MIK'), **front(mik, -28, 4.9, 40), 'cast': ['MIK', 'JJ'], 'set': {'MIK': at(mik, 'lean_in', 'calm', 'potion_love'), 'JJ': at(jj, 'stand_neutral', 'calm')},
            'cut': [cut(2.0, 'JJ', front(jj, 28, 4.9, 40)), cut(3.4, 'MIK', front(mik, -12, 4.4, 40))],
            'acts': {'MIK': [face(1.0, 'surprise'), pose(1.2, 'stand_worried'), pose(3.4, 'recoil_back')], 'JJ': [pose(2.1, 'head_tilt_curious'), face(2.4, 'surprise')]}},
        6: {**still('MIK'), **front(mik, -16, 4.9, 40), 'cast': ['MIK', 'JJ'], 'set': {'MIK': at(mik, 'lean_in', 'worry', 'potion_love'), 'JJ': at(jj, 'stand_worried', 'surprise')},
            'cut': [cut(2.3, 'JJ', front(jj, 30, 4.8, 40)), cut(3.7, 'MIK', front(mik, -20, 4.4, 40)), cut(5.4, 'JJ', front(jj, 14, 4.6, 40))],
            'acts': {'MIK': [pose(0.3, 'stand_neutral'), pose(1.2, 'open_palms_explain'), face(3.6, 'fear'), pose(3.55, 'recoil_back'), pose(5.4, 'stand_worried')], 'JJ': [pose(2.4, 'lean_in'), face(5.3, 'fear'), pose(5.6, 'scared_hands_up')]}},
        7: {**front(sis, 10, 5.0, 40), 'set': {'SIS': at(sis, 'stand_neutral', 'anger')}, 'cut': [cut(2.9, 'SIS', lens((-29.6, 4.6, 3), (-34, 2.9, -8), 40))],
            'acts': {'SIS': [pose(0.2, 'angry_fists'), pose(1.0, 'angry_shout_point'), pose(2.0, 'power_spread'), walk(3.0, 1.6, (-31.4, -3.4), run=True)]}},
    }


def c05():
    jj, mik = (-42.5, -8, 180), (-39, -8, 180)
    return {
        0: {**lens((-46.5, 4.7, 2.6), (-30, 2.6, -1.6), 40)},
        2: {**lens((-48, 4.6, 3.2), (-41.2, 2.6, -6.8), 40)},
        4: {**lens((-38.4, 4.6, 5.4), (-50, 2.7, 0.2), 42)},
        7: {**lens((-41.8, 4.6, -16.8), (-41.6, 2.9, -7), 48), 'set': {'JJ': at(jj, 'recoil_back', 'fear'), 'MIK': at(mik, 'stand_neutral', 'surprise')},
            'acts': {'JJ': [{'t': 0, 'turn': 180, 'dur': 0.2}, walk(0.2, 1.2, (-43.4, -13), run=True)], 'MIK': [{'t': 0.1, 'turn': 180, 'dur': 0.2}, walk(0.35, 1.2, (-39.8, -12.6), run=True)], 'COP': [walk(0.4, 1.4, (-42.4, -6.4), run=True)]}},
    }


def c06():
    door, mik = (-42.5, -23.2, 0), (-47.4, -25.4, -14)
    far = (-41, -31, 0), (-45, -31, -20)
    return {
        '_put': {'JJ': [*door], 'MIK': [*mik]},
        0: {**lens((-46.6, 4.8, -33.4), (-44, 2.9, -24), 42), 'acts': {'JJ': [face(0, 'fear'), pose(0.1, 'squeezed'), {'t': 0.9, 'cycle': 'shake', 'cdur': 1.1}], 'MIK': [pose(0.9, 'flinch'), pose(1.6, 'scared_hands_up')]}},
        1: {**front(mik, 12, 5.0, 40), 'acts': {'MIK': [pose(0.1, 'stand_worried'), pose(0.6, 'open_palms_explain'), pose(1.8, 'squeezed')]}},
        2: {**front(door, -10, 4.9, 40), 'set': {'JJ': at(door, 'squeezed', 'worry')}, 'acts': {'JJ': [pose(0.5, 'stand_neutral'), face(1.1, 'joy'), pose(1.2, 'hands_hips')]}},
        3: {**front(door, 14, 5.2, 42), 'set': {'JJ': at(door, 'hands_hips', 'joy')}, 'acts': {'JJ': [pose(0.3, 'flinch', 0.12), face(0.35, 'surprise'), pose(0.75, 'jolt_startle', 0.12), face(0.9, 'fear'), pose(1.1, 'stand_worried')]}},
        4: {**lens((-43.4, 4.9, -36), (-43.2, 2.5, -24.6), 48), 'cast': ['JJ', 'MIK', 'COP', 'VIL2', 'VIL3'], 'set': {'JJ': at(door, 'stand_worried', 'fear'), 'MIK': at(mik, 'stand_worried', 'fear')},
            'acts': {'JJ': [walk(0.2, 0.75, far[0][:2], run=True), pose(1.0, 'scared_hands_up')], 'MIK': [walk(0.25, 0.75, far[1][:2], run=True), pose(1.05, 'scared_hands_up')],
                     'COP': [walk(0.6, 0.5, (-43.4, -23.5), run=True), pose(1.1, 'fall_forward')], 'VIL2': [walk(0.45, 0.55, (-41.6, -24.5), run=True), pose(1.0, 'fall_forward')],
                     'VIL3': [walk(0.6, 0.4, (-41.8, -17.4), run=True), pose(1.0, 'fall_forward')]}},
        6: {**still('MIK'), **front(far[1], 8, 4.8, 42), 'cast': ['MIK', 'VIL2', 'COP'], 'set': {'MIK': at(far[1], 'scared_hands_up', 'fear')},
            'acts': {'MIK': [pose(0.2, 'stand_worried'), pose(0.6, 'point_up'), pose(1.4, 'jolt_startle')]}},
        7: {**lens((-43, 4.5, -7.6), (-42.4, 2.8, -20), 42), 'set': {'JJ': at((-41.6, -30, 180), 'run_scared', 'fear'), 'MIK': at((-44.6, -30.4, 180), 'run_scared', 'fear')},
            'acts': {'JJ': [walk(0, 1.5, (-42.2, -20), (-41.6, -11.6), run=True), {'t': 0.3, 'lift': 1.4, 'dur': 0.5}], 'MIK': [walk(0.25, 1.6, (-43.2, -20), (-45, -12.4), run=True), {'t': 0.6, 'lift': 1.4, 'dur': 0.5}]}},
    }


def c07():
    mik = (-81, 7.5, 90)
    return {
        3: {**lens((-93, 4.6, -5.4), (-77, 2.7, -2), 40), 'acts': {'JJ': [walk(0, 1.95, (-85, 0), run=True)], 'MIK': [walk(0, 1.95, (-82.6, -4), run=True)]}},
        4: {**lens((-71, 4.6, 5), (-57, 2.6, 0), 42)},
        6: {**front(mik, 16, 5.4, 40), 'set': {'MIK': at(mik, 'stand_worried', 'worry')}, 'acts': {'MIK': [pose(0.1, 'stand_worried'), pose(0.6, 'open_palms_explain'), pose(1.7, 'hands_hips'), pose(2.4, 'head_tilt_curious')]}},
    }


def c08():
    jj, mik = (-112, 16, -150), (-108.6, 16, 170)
    return {
        0: {**lens((-117.6, 4.6, 22.4), (-108.4, 2.9, 16), 44)},
        1: {**lens((-107.6, 4.7, 15.8), (-106.4, 2.8, 30), 44)},
        4: {**still('MIK'), **front(mik, 12, 5.4, 42), 'cast': ['MIK', 'JJ'], 'set': {'JJ': at(jj, 'stand_worried', 'fear'), 'MIK': at(mik, 'stand_worried', 'fear')},
            'cut': [cut(2.0, 'MIK', front(mik, -30, 4.5, 40))], 'acts': {'MIK': [pose(0.2, 'scared_hands_up'), pose(1.4, 'open_palms_explain'), pose(2.8, 'head_tilt_curious')], 'JJ': [pose(0.4, 'flinch'), pose(1.2, 'stand_worried')]}},
        5: {**lens((-108.6, 10.5, 32), (-110.8, 1.8, 17.4), 44), 'cast': ['JJ', 'MIK', 'VIL4', 'VIL2', 'COP'],
            'set': {'JJ': at(jj, 'stand_worried', 'fear'), 'MIK': at(mik, 'stand_worried', 'fear'), 'VIL4': at((-114, 27, -20), 'trance_walk', 'love'), 'COP': at((-95, 21, 80), 'trance_walk', 'love')},
            'acts': {'VIL4': [walk(0, 2.0, (-114.6, 21))], 'VIL2': [walk(0, 2.0, (-118, 17))], 'COP': [walk(0, 2.0, (-103, 18.4))], 'JJ': [pose(0.6, 'scared_hands_up')], 'MIK': [pose(0.8, 'scared_hands_up')]}},
        6: {**still('JJ'), **front(jj, 8, 4.5, 40), 'cast': ['JJ', 'MIK'], 'set': {'JJ': at(jj, 'scared_hands_up', 'fear'), 'MIK': at(mik, 'scared_hands_up', 'fear')},
            'cut': [cut(1.5, 'JJ', lens((-110.4, 4.6, 25.4), (-110.4, 3.1, 16), 38))],
            'acts': {'JJ': [pose(0.2, 'stand_worried'), pose(0.9, 'open_palms_explain'), pose(2.2, 'squeezed')], 'MIK': [pose(1.6, 'head_tilt_curious'), face(1.8, 'surprise'), pose(2.6, 'look_up'), face(2.7, 'closed')]}},
    }


def c11():
    sis = (-62, -2, 160)
    crowd = {'VIL2': (-65.2, -2.6, -110), 'VIL3': (-58.8, -2.2, 110), 'COP': (-61.6, -5, 180)}
    return {
        0: {**lens((-74.5, 4.7, -6), (-86, 2.7, -15.5), 42), 'set': {'JJ': at((-95.2, -17.4, -115), 'run_scared', 'fear'), 'MIK': at((-91.6, -16.4, -115), 'run_scared', 'fear')},
            'acts': {'JJ': [walk(0, 1.3, (-82, -13), run=True), pose(1.4, 'scared_hands_up')], 'MIK': [walk(0, 1.25, (-79, -13), run=True), pose(1.4, 'flinch')]}},
        4: {**lens((-87, 4.7, -5), (-100, 2.7, -12.6), 42)},
        7: {**still('SIS'), **lens((-64.4, 4.8, 8), (-62, 2.9, -2.4), 42), 'set': {'SIS': at(sis, 'stand_worried', 'fear', 'potion_love')},
            'acts': {'SIS': [pose(0.2, 'jolt_startle'), pose(0.9, 'scream_arms_up')], 'VIL2': [walk(0, 0.8, crowd['VIL2'][:2], run=True), pose(0.85, 'hug')],
                     'VIL3': [walk(0.1, 0.9, (-66, 1.5), (-58.8, -0.8), run=True), {'t': 1.0, 'turn': 150, 'dur': 0.2}, pose(1.2, 'hug')], 'COP': [walk(0.2, 0.9, crowd['COP'][:2], run=True), pose(1.1, 'cheer_arms_up')]}},
        8: {**still('SIS'), **front(sis, 4, 5.6, 42), 'cast': ['SIS', 'VIL2', 'VIL3', 'COP'], 'set': {'SIS': at(sis, 'scream_arms_up', 'anger', 'potion_love'), **{k: at(v, 'hug', 'love') for k, v in crowd.items()}},
            'cut': [cut(2.1, 'SIS', front(sis, -14, 4.6, 40))],
            'acts': {'SIS': [pose(0.3, 'squeezed'), pose(1.2, 'push_hands'), pose(2.2, 'angry_fists'), pose(2.8, 'angry_shout_point')], 'VIL2': [pose(1.3, 'recoil_back'), pose(1.9, 'hug')], 'VIL3': [pose(1.4, 'recoil_back'), pose(2.0, 'hug')]}},
        9: {'acts': {'MIK': [pose(0.1, 'hands_up_small'), pose(1.2, 'stand_worried'), face(1.6, 'fear'), pose(2.4, 'head_tilt_curious'), pose(3.2, 'duck_peek')]}},
    }


def c15():
    jj, mik = (1250, 73, 180, -2.5), (1257, 67.5, 180, -2.5)
    dunk = lambda t: [pose(t, 'bow_low', 0.2), pose(t + 0.75, 'stand_neutral', 0.2), {'t': t + 0.8, 'cycle': 'shake', 'cdur': 0.7}]
    return {
        0: {**lens((1247.6, 3.4, 83.4), (1251.6, 0.9, 74), 40), 'acts': {'JJ': [face(0.1, 'worry'), pose(0.3, 'open_palms_explain'), pose(1.3, 'head_tilt_curious')], 'MIK': [pose(0.8, 'head_tilt_curious')]}},
        2: {**front(jj, -16, 5.4, 40), 'acts': {'JJ': [face(0.1, 'closed'), *dunk(0.1), face(1.3, 'surprise')]}},
        3: {**front(jj, 12, 5.0, 40), 'cut': [cut(1.4, 'JJ', front(jj, -12, 4.4, 40))], 'acts': {'JJ': [pose(0.1, 'stand_smile'), pose(0.9, 'open_palms_explain'), pose(1.8, 'cheer_arms_up')]}},
        4: {**lens((1256.6, 3.4, 79.5), (1255.4, 1.0, 70.5), 42), 'set': {'MIK': at((1254.2, 73.2, 180, -2.5), 'head_tilt_curious', 'calm')}, 'acts': {'MIK': [walk(0, 0.9, (1256.2, 70.6)), {'t': 1.0, 'turn': -142, 'dur': 0.25}, {'t': 1.25, 'cycle': 'shake', 'cdur': 0.6}, pose(1.8, 'head_tilt_curious')]}},
        5: {**front(mik, -14, 5.2, 40), 'cut': [cut(2.0, 'MIK', front(mik, 12, 4.6, 40))], 'set': {'MIK': at(mik, 'stand_neutral', 'calm')},
            'acts': {'MIK': [pose(0.2, 'head_tilt_curious'), face(0.9, 'surprise'), pose(1.2, 'look_up'), pose(2.1, 'cheer_arms_up'), face(2.1, 'joy')]}},
        7: {**front(mik, 12, 5.0, 40), 'cut': [cut(2.2, 'MIK', front(mik, -8, 4.2, 40))], 'set': {'MIK': at(mik, 'stand_neutral', 'joy')},
            'acts': {'MIK': [face(0.1, 'surprise'), pose(0.3, 'lean_in'), face(0.9, 'love'), pose(1.4, 'stand_neutral'), pose(2.3, 'hand_on_chest'), pose(3.3, 'open_palms_explain')]}},
        8: {**front(mik, 10, 6.0, 42)},
        9: {**front(jj, -10, 4.9, 40), 'cast': ['JJ', 'MIKC'], 'set': {'JJ': at(jj, 'stand_smile', 'fear'), 'MIKC': at(mik, 'hold_item_forward', 'love', 'bouquet')},
            'cut': [cut(2.3, 'JJ', lens((1247.4, 4.4, 86), (1252.4, 1.2, 74), 42))],
            'acts': {'JJ': [pose(0.1, 'recoil_back'), pose(0.9, 'scared_hands_up'), walk(2.5, 1.5, (1249, 79.6), run=True)], 'MIKC': [walk(2.3, 1.7, (1252.6, 73.4))]}},
    }


def c17():
    jj, sis = (8.8, -233, -55), (9, -237, -120)
    return {
        '_put': {'JJ': [9.4, -218, 0]},
        0: {**lens((8.2, 4.6, -243), (9.2, 2.7, -228), 40), 'acts': {'JJ': [walk(0, 1.5, (8.8, -233.8), run=True), pose(1.55, 'hide_peek')]}},
        2: {**still('SIS'), **lens((13.3, 4.7, -235.2), (8.6, 3.2, -235.2), 52), 'set': {'JJ': at((8.8, -233.4, -20), 'hide_peek', 'fear')},
            'acts': {'SIS': [walk(0.2, 0.6, sis[:2]), {'t': 0.8, 'turn': 124, 'dur': 0.2}, pose(1.0, 'arms_crossed_smug')], 'JJ': [pose(1.0, 'jolt_startle'), {'t': 1.05, 'turn': -35, 'dur': 0.2}]}},
        3: {**front(sis, 10, 4.9, 40), 'set': {'SIS': at(sis, 'arms_crossed_smug', 'smug')}, 'acts': {'SIS': [pose(0.6, 'head_tilt_curious')]}},
        4: {**front(jj, -10, 4.9, 40), 'set': {'JJ': at(jj, 'stand_worried', 'anger')}, 'cut': [cut(1.6, 'JJ', front(jj, 14, 4.5, 40))], 'acts': {'JJ': [pose(0.1, 'recoil_back'), pose(0.8, 'angry_shout_point'), pose(2.2, 'angry_fists')]}},
        5: {**front(sis, -12, 5.0, 40), 'set': {'SIS': at(sis, 'stand_neutral', 'smug')}},
        6: {**still('SIS'), **front(sis, -22, 5.0, 40), 'cast': ['SIS', 'JJ'], 'set': {'SIS': at(sis, 'stand_neutral', 'smug'), 'JJ': at(jj, 'angry_fists', 'anger')}, 'cut': [cut(2.2, 'JJ', front(jj, 18, 4.9, 40))],
            'acts': {'SIS': [pose(0.3, 'open_palms_explain'), pose(1.5, 'hands_hips')], 'JJ': [pose(2.3, 'arms_crossed_annoyed')]}},
        7: {**front(jj, -12, 4.6, 40), 'set': {'JJ': at(jj, 'arms_crossed_annoyed', 'worry')}, 'acts': {'JJ': [pose(0.2, 'lean_in'), pose(0.9, 'open_palms_explain')]}},
        8: {**front(sis, -10, 5.0, 40), 'set': {'SIS': at(sis, 'stand_neutral', 'joy')}, 'cut': [cut(1.8, 'SIS', front(sis, 14, 4.5, 40))], 'acts': {'SIS': [pose(0.2, 'power_spread'), pose(1.9, 'hands_hips'), pose(2.7, 'lean_in')]}},
        9: {**still('JJ'), **lens((8.6, 5, -246), (8.4, 2.7, -233), 46), 'set': {'JJ': at((8.8, -234.4, -10), 'stand_worried', 'worry'), 'SIS': at((12.4, -236, 10), 'hands_hips', 'joy')},
            'acts': {'JJ': [pose(0.6, 'jolt_startle'), face(0.7, 'fear'), pose(1.4, 'scared_hands_up')], 'SIS': [pose(0.9, 'arms_crossed_smug')]}},
    }


def c18():
    jj, sis = (8.8, -233.8, 0), (10.8, -231.6, -161)
    return {
        0: {**lens((7.8, 4.7, -243.6), (7.8, 2.7, -230), 42), 'set': {'VIL2': at((4.2, -226.6, 180), 'trance_walk', 'love')}, 'acts': {'VIL2': [walk(0, 2.0, (5, -232.4))]}},
        1: {**still('JJ'), **front(jj, 8, 5.6, 42, h=3.6, ly=2.9), 'cast': ['JJ', 'VIL2', 'VIL4', 'COP'], 'set': {'JJ': at(jj, 'stand_worried', 'fear')},
            'cut': [cut(2.0, 'JJ', front(jj, -10, 7.6, 42, h=4.4, ly=2.7))],
            'acts': {'JJ': [pose(0.2, 'kneel_beg'), pose(2.2, 'kneel_shout')], 'VIL2': [walk(2.0, 1.8, (4.8, -233.2))], 'VIL4': [walk(2.0, 1.8, (12.4, -232.4))]}},
        3: {**front(sis, -24, 5.4, 42, h=4.0), 'set': {'SIS': at(sis, 'power_spread', 'anger')}, 'acts': {'SIS': [pose(0.1, 'power_spread'), pose(1.2, 'angry_shout_point'), pose(2.2, 'wind_up_r')]}},
        5: {**lens((7.6, 4.6, -240.4), (7.4, 1.6, -231), 46)},
        6: {**front(jj, 14, 5.2, 40), 'set': {'JJ': at(jj, 'stand_worried', 'surprise')}, 'acts': {'JJ': [pose(0.4, 'stand_neutral'), pose(1.2, 'open_palms_explain'), pose(2.4, 'stand_smile'), face(2.4, 'joy')]}},
        7: {**lens((12.6, 4.7, -249), (11.4, 2.8, -237), 42), 'acts': {'JJ': [pose(0.1, 'fist_pump'), walk(0.5, 1.3, (9.8, -241.4), run=True), pose(1.85, 'stand_smile')], 'SIS': [pose(0.1, 'point_forward'), walk(0.4, 1.4, (13.4, -241), run=True), pose(1.85, 'hands_hips')]}},
    }


def c19():
    jj, sis, door = (1097, -62, 0), (1103, -60, 0), (1100, -78, -140)
    return {
        '_put': {'JJ': [1097, -49, 0], 'SIS': [1103, -48, 0]},
        0: {**lens((1100, 4.4, -72.4), (1100, 2.8, -58), 44), 'acts': {'JJ': [walk(0, 1.8, jj[:2]), pose(1.9, 'head_tilt_curious')], 'SIS': [walk(0.2, 1.8, sis[:2]), pose(2.0, 'hands_hips')]}},
        1: {**front(jj, -14, 5.0, 40), 'cut': [cut(1.7, 'JJ', lens((1092.6, 3.4, -53), (1099.6, 6.4, -80), 56)), cut(3.3, 'JJ', front(jj, 12, 4.5, 40))], 'cast': ['JJ', 'SIS'],
            'set': {'JJ': at(jj, 'stand_worried', 'worry'), 'SIS': at(sis, 'stand_neutral', 'calm')},
            'acts': {'JJ': [pose(0.2, 'head_tilt_curious'), pose(1.2, 'stand_worried'), pose(3.3, 'open_palms_explain'), pose(4.3, 'hands_hips')]}},
        2: {**lens((1106.4, 5, -72), (1100, 3.6, -78), 44)},
        4: {**front(sis, -12, 5.0, 40), 'set': {'SIS': at(sis, 'arms_crossed_annoyed', 'smug')}, 'acts': {'SIS': [pose(0.3, 'open_palms_explain'), pose(1.4, 'arms_crossed_smug'), pose(2.5, 'head_tilt_curious')]}},
        5: {**still('WITCH'), **lens((1100.6, 4.7, -70), (1101.8, 2.9, -57.6), 40), 'cast': ['WITCH', 'SIS'], 'set': {'WITCH': at((1100, -55.4, 0), 'stand_neutral', 'calm'), 'SIS': at(sis, 'arms_crossed_smug', 'smug')},
            'acts': {'SIS': [face(0.45, 'surprise'), pose(0.5, 'jolt_startle'), {'t': 0.7, 'turn': 55, 'dur': 0.3}, pose(1.2, 'recoil_back')], 'WITCH': [pose(0.9, 'head_tilt_curious')]}},
        6: {**still('WITCH'), **lens((1108.6, 5.4, -73), (1100.4, 3.9, -75.6), 40), 'set': {'JJ': at(door, 'jolt_startle', 'worry'), 'WITCH': at((1101, -66, 0), 'stand_neutral', 'calm')},
            'acts': {'WITCH': [walk(0, 1.0, (1100.2, -72.6)), {'t': 1.0, 'turn': -40, 'dur': 0.2}, pose(1.2, 'hold_item_forward')], 'JJ': [pose(0.4, 'stand_worried'), pose(1.3, 'recoil_back')]}},
        7: {**front(door, -20, 5.2, 40), 'cut': [cut(1.3, 'JJ', front(door, -36, 4.6, 40)), cut(3.2, 'JJ', front(door, -10, 4.9, 40))], 'cast': ['JJ', 'WITCH'], 'acts': {'JJ': [pose(0.1, 'stand_worried'), pose(0.8, 'wave_hi'), pose(2.0, 'hand_behind'), pose(3.6, 'hands_up_small')]}},
    }


def c24():
    jj, sis = (1098, -65, 175), (1102.4, -64.6, 180)
    return {
        0: {**lens((1097.4, 4.7, -53), (1099.8, 2.9, -67), 44)},
        1: {**still('SIS'), **front(sis, 10, 5.0, 40), 'cast': ['SIS', 'JJ'], 'set': {'SIS': at(sis, 'look_down', 'calm', 'letter'), 'JJ': at(jj, 'stand_worried', 'joy', 'potion')},
            'cut': [cut(1.7, 'SIS', front(sis, -14, 4.6, 40)), cut(3.3, 'JJ', front(jj, 10, 4.8, 40))],
            'acts': {'SIS': [pose(0.7, 'lean_in'), pose(1.8, 'stand_neutral'), face(1.9, 'surprise'), pose(2.6, 'open_palms_explain')], 'JJ': [face(3.4, 'surprise'), pose(3.6, 'head_tilt_curious')]}},
        2: {**front(jj, -10, 4.9, 40), 'cut': [cut(1.8, 'JJ', front(jj, 14, 4.4, 40))], 'set': {'JJ': at(jj, 'head_tilt_curious', 'surprise', 'potion')}, 'acts': {'JJ': [pose(0.2, 'recoil_back'), pose(1.2, 'open_palms_explain'), pose(2.6, 'stand_worried')]}},
        3: {**front(sis, 12, 5.0, 40), 'set': {'SIS': at(sis, 'stand_neutral', 'calm', 'letter')}, 'acts': {'SIS': [pose(0.1, 'head_tilt_curious'), pose(1.0, 'point_up'), face(1.0, 'smug')]}},
        4: {**front(sis, -10, 4.9, 40), 'cut': [cut(2.2, 'SIS', front(sis, 14, 4.4, 40))], 'set': {'SIS': at(sis, 'point_up', 'smug', 'letter')}, 'acts': {'SIS': [pose(0.4, 'arms_crossed_smug'), pose(1.4, 'power_spread'), pose(2.8, 'point_forward')]}},
        5: {**front(jj, 14, 5.4, 42, h=4.0), 'set': {'JJ': at(jj, 'stand_worried', 'worry', 'potion')}, 'acts': {'JJ': [pose(0.2, 'look_up'), pose(1.1, 'stand_worried'), face(1.2, 'fear')]}},
        6: {**front(jj, -12, 4.9, 40), 'cut': [cut(1.9, 'JJ', front(jj, 12, 4.4, 40))], 'set': {'JJ': at(jj, 'stand_worried', 'fear', 'potion')}, 'acts': {'JJ': [pose(0.1, 'recoil_back'), pose(1.0, 'open_palms_explain'), face(2.0, 'anger'), pose(2.1, 'angry_fists'), pose(3.2, 'wind_up_r')]}},
        7: {**lens((1099, 4.8, -35), (1099.6, 2.9, -60), 38), 'set': {'JJ': at(jj, 'run_scared', 'fear', 'potion'), 'SIS': at(sis, 'run_scared', 'smug', 'letter'), 'MIKC': at((1101, -78, 180), 'trance_walk', 'love', 'bouquet'), 'WITCH': at((1099, -79, 180), 'trance_walk', 'love', 'ring')},
            'acts': {'JJ': [walk(0, 1.9, (1096.8, -43), run=True)], 'SIS': [walk(0.1, 1.9, (1102, -43.6), run=True)], 'MIKC': [walk(0.4, 1.8, (1101.8, -62))], 'WITCH': [walk(0.5, 1.7, (1097.6, -63))]}},
    }


def c26():
    jj, sis = (-111.25, 16.5, 180), (-107, 17.6, -170)
    return {
        0: {**lens((-119, 4.7, 26), (-103, 2.7, 14.5), 46)},
        1: {**lens((-93, 4.7, -3.6), (-76, 2.7, -1.4), 42), 'acts': {'VIL2': [walk(0, 1.95, (-85.4, -1.2), run=True)], 'VIL4': [walk(0, 1.95, (-82.6, -5), run=True)], 'COP': [walk(0, 1.95, (-80, 1.4), run=True)]}},
        2: {**front(jj, 14, 5.4, 42), 'cut': [cut(2.2, 'JJ', front(jj, -12, 4.7, 42))], 'acts': {'JJ': [{'t': 0.3, 'lift': 0.8, 'dur': 0.4}, pose(1.1, 'open_palms_explain'), pose(1.9, 'scream_arms_up'), {'t': 2.4, 'lift': 0.8, 'dur': 0.4}]}},
        3: {**lens((-119.6, 4.7, 27.6), (-131.6, 2.7, 19.6), 42), 'cast': ['VIL3', 'VIL5']},
        8: {**lens((-107.6, 9.4, 32.6), (-110, 2, 18.4), 42), 'set': {'JJ': at(jj, 'stand_worried', 'surprise', 'potion'), 'SIS': at(sis, 'hands_hips', 'joy'), 'VIL2': at((-94, 22, 90), 'trance_walk', 'love', 'bouquet'), 'VIL3': at((-126, 21, -90), 'trance_walk', 'love', 'bouquet')},
            'acts': {'JJ': [pose(0.7, 'jolt_startle'), face(0.8, 'fear')], 'SIS': [pose(1.0, 'cop_stop')], 'VIL2': [walk(0, 2.3, (-102.4, 20))], 'VIL3': [walk(0, 2.3, (-117.4, 19.4))]}},
    }


def c28():
    jj, mik, cop = (-111.25, 17, 180), (-107.4, 21.6, 170), (-114.6, 22.6, 165)
    return {
        '_put': {'COP': [*cop]},
        1: {**front(cop, 10, 5.8, 42), 'cast': ['COP'], 'acts': {'COP': [pose(0.1, 'hold_item_forward'), pose(0.7, 'recoil_back'), pose(1.2, 'head_tilt_curious')]}},
        3: {**lens((-112.6, 4.7, 29.5), (-113, 2.9, 19), 42), 'cast': ['VIL3', 'VIL2'], 'set': {'VIL3': at((-116.4, 19.6, -165), 'stand_neutral', 'surprise', ''), 'VIL2': at((-109.8, 20.2, 165), 'stand_neutral', 'surprise', '')},
            'acts': {'VIL3': [pose(0.1, 'shrug'), pose(1.0, 'head_tilt_curious')], 'VIL2': [pose(0.3, 'look_down'), pose(1.0, 'shrug')]}},
        4: {**lens((-109, 4.6, 31), (-109, 3, 20), 38), 'set': {'MIKC': at(mik, 'dizzy_sway', 'dizzy', 'bouquet'), 'JJ': at(jj, 'stand_smile', 'joy')}},
        5: {**lens((-109, 4.6, 31), (-109, 3, 20), 38), 'set': {'MIK': at(mik, 'dizzy_sway', 'dizzy', 'bouquet'), 'JJ': at(jj, 'stand_smile', 'joy')}},
        6: {**front(mik, -10, 4.9, 40), 'set': {'MIK': at(mik, 'dizzy_sway', 'dizzy', 'bouquet')}, 'cut': [cut(1.3, 'MIK', front(mik, 12, 4.5, 40))],
            'acts': {'MIK': [face(0.3, 'surprise'), pose(0.3, 'hold_item_forward'), pose(1.3, 'head_tilt_curious'), pose(2.0, 'open_palms_explain')]}},
        7: {**still('JJ'), **front(jj, 14, 4.9, 40), 'set': {'JJ': at(jj, 'stand_smile', 'joy'), 'MIK': at(mik, 'stand_worried', 'surprise', 'bouquet')}, 'cut': [cut(1.9, 'JJ', lens((-109, 4.6, 30.4), (-109, 3.1, 20), 38))],
            'acts': {'JJ': [face(0.1, 'laugh'), pose(0.2, 'open_palms_explain'), pose(1.4, 'point_side_happy'), pose(2.6, 'point_laugh'), face(4.1, 'fear'), pose(4.1, 'scared_hands_up')],
                     'MIK': [pose(2.0, 'head_tilt_curious'), pose(3.2, 'look_up'), face(3.3, 'closed'), pose(4.6, 'stand_smile'), face(4.6, 'joy')]}},
    }


def c29():
    jj, mik, sis = (-44.5, -12, -145), (-40, -12, 145), (-35.4, -10.8, 150)
    three = lens((-40.4, 4.0, -0.6), (-40.4, 1.9, -11.6), 42)
    low = dict(h=3.0, ly=2.3)
    return {
        '_put': {'JJ': [*jj], 'MIK': [*mik], 'SIS': [-29.4, -10, 90]},
        0: {**lens((-41, 4.4, 0), (-40.2, 2.3, -11), 42), 'acts': {'SIS': [walk(0.3, 1.1, sis[:2]), {'t': 1.4, 'turn': 53, 'dur': 0.25}, pose(1.65, 'hand_behind')], 'MIK': [face(0.1, 'joy'), pose(1.2, 'sit_wave'), face(1.5, 'surprise')]}},
        2: {**front(jj, 10, 5.0, 40, **low), 'cut': [cut(1.2, 'JJ', front(jj, -12, 4.5, 40, **low))], 'set': {'JJ': at(jj, 'sit_ground', 'joy')}, 'acts': {'JJ': [face(0.1, 'laugh'), pose(0.6, 'sit_wave')]}},
        3: {**still('JJ'), **three, 'set': {'JJ': at(jj, 'sit_ground', 'laugh'), 'MIK': at(mik, 'sit_ground', 'joy')},
            'acts': {'JJ': [pose(0.1, 'sit_wave')], 'SIS': [face(0.2, 'joy'), {'t': 0.3, 'lift': 0.6, 'dur': 0.4}, pose(0.8, 'sit_ground')], 'MIK': [face(0.3, 'laugh'), pose(0.9, 'sit_wave')]}},
        4: {**front(jj, -16, 6.4, 42, **low)},
        5: {**front(mik, 12, 5.2, 40, **low), 'cut': [cut(2.2, 'MIK', front(mik, -12, 4.5, 40, **low))], 'set': {'MIK': at(mik, 'sit_ground', 'surprise')}},
        6: {**still('JJ'), **front(jj, -8, 4.8, 40, **low), 'cast': ['JJ', 'MIK', 'SIS', 'CHK1'], 'set': {'JJ': at(jj, 'sit_ground', 'joy'), 'MIK': at(mik, 'sit_ground', 'joy'), 'SIS': at(sis, 'sit_ground', 'laugh')},
            'cut': [cut(1.7, 'JJ', three)], 'acts': {'JJ': [pose(0.4, 'sit_wave'), face(1.8, 'laugh')], 'MIK': [face(1.8, 'laugh'), pose(2.2, 'sit_wave')], 'SIS': [pose(2.8, 'sit_wave')]}},
    }


SCENES = {k: v for k, v in list(globals().items()) if len(k) == 3 and k[0] == 'c' and k[1:].isdigit()}


def write(name):
    path = os.path.join(FIX, name + '.json')
    fix = json.load(open(path, encoding='utf-8')) if os.path.exists(path) else {}
    for k, v in SCENES[name]().items():
        key = str(k)
        if key.startswith('_'):
            fix[key] = {**fix.get(key, {}), **v}
            continue
        old = {a: b for a, b in fix.get(key, {}).items() if a not in ('az', 'dist', 'crowd', '_try', 'eye', 'look', 'fov', 'lens', 'cut', 'auto', 'acts', 'set')}
        fix[key] = {**old, **({'acts': fix[key]['acts']} if 'acts' in fix.get(key, {}) and 'acts' not in v else {}), **({'set': fix[key]['set']} if 'set' in fix.get(key, {}) and 'set' not in v else {}), **v}
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(fix, f, ensure_ascii=False, indent=1)


if __name__ == '__main__':
    for s in (sys.argv[1].split(',') if len(sys.argv) > 1 else SCENES):
        write(s)
        print('fix', s)
