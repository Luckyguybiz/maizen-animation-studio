"""What the scenes of the first video share: JJ's front door as two leaves (props of the town, make-town.py) and JJ
asleep in his bed, seen through the window in every night shot (the owner's notes 21 and 35, notes-review-1.md).

    from scenekit import doors, sleeper
"""

B = 2.5
BED = (-51.25, -35.0)                   # the middle of JJ's bed (its head block z -37.5..-35, its foot -35..-32.5)
BED_TOP = 9 / 16 * B                    # the top of a bed
DOOR_Z = -20.0 + 1.5 / 16 * B           # the hinges of the two leaves: along the north side of the door's blocks
DOOR_W, DOOR_E = -44.75, -40.25         # the hinges a tenth of a block in from the doorway's edges (make-town.py)


def doors(burst=None, dur=0.34, open_=False):
    """The two leaves of JJ's door. `burst` (seconds into the shot): flung open inward with an overshoot (a push from the
    street); `open_`: standing open from the start of the shot (after the burst)."""
    w = {'kind': 'jj_door_w', 'at': [DOOR_W, 0, round(DOOR_Z, 4)]}
    e = {'kind': 'jj_door_e', 'at': [DOOR_E, 0, round(DOOR_Z, 4)]}
    if open_:
        w['yaw'], e['yaw'] = 96, -96
    elif burst is not None:
        w.update({'to': list(w['at']), 'tm': burst, 'dur': dur, 'spin': 100, 'ease': 'pop'})
        e.update({'to': list(e['at']), 'tm': burst, 'dur': dur, 'spin': -100, 'ease': 'pop'})
    return [w, e]


def with_doors(s):
    """a shot without the door leaves of its own gets them closed (the doorway is empty without them)"""
    props = s.setdefault('props', [])
    if not any(p['kind'].startswith('jj_door') for p in props):
        props.extend(doors())
    return s


def sleeper(act=None, neck=None):
    """JJ in his pyjamas asleep on his back in his bed: flat on the mattress, the arms along his body, the head on the
    pillow, the eyes closed (notes 17 and 24)"""
    a = {'place': [BED[0], round(BED[1] + 1.05, 3), 180, round(BED_TOP + 0.2, 3)], 'pose': 'sleep_back', 'face': 'calm', 'eyes': 'closed',
         # the head is thicker than the body: bent a little forward its back lies on the pillow, not in it
         'neck': [30, 0, 0]}
    if act:
        # a snore of who lies on its back lifts the chin, the head never goes back into the pillow (the engine's `lying`)
        a['act'] = [dict(x, lying=True) if x.get('do') == 'snore' else x for x in act]
    if neck:
        a['neck'] = neck   # a snore tips the head back: a head bent a little forward stays on the pillow, not in it
    return a
