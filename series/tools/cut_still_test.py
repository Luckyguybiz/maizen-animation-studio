"""A shot's tail where the picture stands still is cut, a moving tail and a tail under a line are not
(series/tools/cut.py, tighten, the owner's note 314 of 27.11.2026).

    python series/tools/cut_still_test.py

The motion of the picture is given as numbers (`_motion`: a row per frame step, a column per block of the frame),
so the test needs no video.
"""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cut  # noqa: E402

FPS = 30
TIGHT = {'min': 0.8, 'before': 0.25, 'after': 0.45, 'voice': {'speed': 1.0}}   # (ускорение проверяется отдельно)


def motion(dur, moving_until, blocks=16):
    """water-like ripple everywhere (0.4-0.6), one block jumps by 30 while something happens (to moving_until s)"""
    rows = []
    for f in range(round(dur * FPS) - 1):
        row = [0.4 + 0.2 * ((f * 7 + b * 3) % 5) / 4 for b in range(blocks)]
        if f / FPS < moving_until:
            row[3] += 30.0
        rows.append(row)
    return rows


def source(dur, moving_until, lines=()):
    return {'id': 'test', 'dur': dur, 'starts': [0.0], '_motion': motion(dur, moving_until),
            'plan': {'shots': [{'dur': dur}], 'lines': list(lines), 'audio': {'cues': []}}}


def end_of(src):
    pieces = cut.tighten(src, {'src': 'test', 'in': 0.0, 'out': src['dur'], 'tighten': dict(TIGHT), '_edl_n': 1}, FPS)
    assert len(pieces) == 1, pieces
    return pieces[0]['out']


def test_still_tail_is_cut():
    # (something happens for 1 s, then the picture stands 2 s: the shot ends 0.4 s after the last action)
    out = end_of(source(3.0, 1.0))
    assert abs(out - (1.0 + 1 / FPS + 0.4)) < 0.05, out


def test_moving_tail_stays():
    # (the action goes to the very end of the shot: nothing is cut)
    assert end_of(source(3.0, 2.95)) == 3.0


def test_tail_under_a_line_stays():
    # (the picture stands from 1 s, but a line is spoken to 2.7 s: the shot keeps the line and 0.3 s after it)
    voice = tempfile.NamedTemporaryFile(suffix='.wav', delete=False)
    voice.close()
    try:
        line = {'t': 0.2, 'stop': 2.5, 'who': 'JJ', 'text': 'Uh oh... nice sharky...', 'voice': voice.name}
        assert end_of(source(3.0, 1.0, [line])) == 3.0
    finally:
        os.remove(voice.name)


def test_rule_can_be_switched_off():
    src = source(3.0, 1.0)
    pieces = cut.tighten(src, {'src': 'test', 'in': 0.0, 'out': 3.0, 'tighten': {**TIGHT, 'still': False}, '_edl_n': 1}, FPS)
    assert pieces[0]['out'] == 3.0, pieces


def test_without_a_video_the_rule_is_silent():
    # (a source without a video and without numbers: no cut by picture, no error)
    src = source(3.0, 1.0)
    del src['_motion']
    assert end_of(src) == 3.0


def voice_source(acts, fx=()):
    # (a shot of 3 s with actors, a line spoken 0.2-1.2 s by the take, no picture: only the rule of the voice works)
    voice = tempfile.NamedTemporaryFile(suffix='.wav', delete=False)
    voice.close()
    line = {'t': 0.2, 'stop': 1.0, 'who': 'MIK', 'text': 'AAAH! SHARK!', 'voice': voice.name}
    shot = {'dur': 3.0, 'actors': {'MIK': {'act': list(acts)}}, 'fx': list(fx)}
    return {'id': 'test', 'dur': 3.0, 'starts': [0.0], 'plan': {'shots': [shot], 'lines': [line], 'audio': {'cues': []}}}, voice.name


def test_tail_after_the_voice_is_cut():
    # (the owner's note 317: after the voice only the sway and the bob on the water: the shot ends 0.25 s after the voice)
    src, f = voice_source([{'t': 0.05, 'turn': 3, 'dur': 0.72, 'sway': True}, {'t': 0.9, 'lift': 0.2, 'dur': 0.9, 'ease': 'smooth'}])
    try:
        assert abs(end_of(src) - 1.45) < 0.02, end_of(src)
    finally:
        os.remove(f)


def test_walk_after_the_voice_stays_and_a_reaction_is_short():
    src, f = voice_source([{'t': 1.3, 'walk': [[5, 0]], 'dur': 1.2}])
    try:
        assert abs(end_of(src) - 2.7) < 0.02, end_of(src)     # (the walk to its end + 0.3 s, silent no longer than 1.5 s)
    finally:
        os.remove(f)
    src, f = voice_source([{'t': 1.4, 'pose': 'scared_hands_up', 'dur': 2.0}])
    try:
        assert abs(end_of(src) - 2.0) < 0.02, end_of(src)     # (a silent reaction after the voice no longer than 0.6 s)
    finally:
        os.remove(f)


def test_silent_gap_between_two_lines_is_cut():
    # (note 324: two lines in one shot, 1.6 s of gestures between them: the gap goes, the second piece is punched in)
    voice = tempfile.NamedTemporaryFile(suffix='.wav', delete=False)
    voice.close()
    try:
        lines = [{'t': 0.2, 'stop': 1.0, 'who': 'SIS', 'text': 'You little brother!', 'voice': voice.name},
                 {'t': 2.8, 'stop': 1.0, 'who': 'JJ', 'text': 'Hi, sis...', 'voice': voice.name}]
        shot = {'dur': 4.0, 'actors': {'SISB': {'act': [{'t': 1.5 + 0.65 * i, 'pose': p, 'dur': 0.39} for i, p in
                                                         enumerate(['arms_crossed', 'stand_smile', 'head_tilt_curious'])]}}}
        src = {'id': 'test', 'dur': 4.0, 'starts': [0.0], 'plan': {'shots': [shot], 'lines': lines, 'audio': {'cues': []}}}
        pieces = cut.tighten(src, {'src': 'test', 'in': 0.0, 'out': 4.0, 'tighten': dict(TIGHT), '_edl_n': 1}, FPS)
        assert len(pieces) == 2, pieces
        assert abs(pieces[0]['out'] - 1.45) < 0.02 and abs(pieces[1]['in'] - 2.7) < 0.02, pieces
        assert pieces[1].get('_zoom') and not pieces[0].get('_zoom'), pieces
    finally:
        os.remove(voice.name)


def test_gesture_loop_is_no_action():
    # (the owner's note 324: the bride only waves her arms after the voice, a loop of idle poses: 0.25 s after the voice)
    loop = [{'t': 1.3 + 0.65 * i, 'pose': p, 'dur': 0.39} for i, p in enumerate(['arms_crossed', 'stand_smile', 'head_tilt_curious'])]
    src, f = voice_source(loop)
    try:
        assert abs(end_of(src) - 1.45) < 0.02, end_of(src)
    finally:
        os.remove(f)


def test_silent_walk_is_sped_up():
    # (note 327: a walk with no voice in the frame plays 1.6 times faster; the line stays at its own speed)
    src, f = voice_source([{'t': 1.3, 'walk': [[5, 0]], 'dur': 1.2}])
    try:
        pieces = cut.tighten(src, {'src': 'test', 'in': 0.0, 'out': 3.0, 'tighten': {**TIGHT, 'voice': {}}, '_edl_n': 1}, FPS)
        fast = [x for x in pieces if x.get('_speed')]
        assert len(fast) == 1 and fast[0]['_speed'] == 1.6 and fast[0]['in'] >= 1.35 - 0.01, pieces
        assert all(not x.get('_speed') for x in pieces if x['in'] < 1.2), pieces   # (the line 0.2-1.2 s is never sped up)
    finally:
        os.remove(f)


def test_villager_hum_is_filler():
    assert cut.filler({'who': 'VIL2', 'text': 'Hmm, hmm, hmm...'}) and cut.filler({'who': 'VIL', 'text': 'Hmm! Hmm-hmm!'})
    assert not cut.filler({'who': 'JJ', 'text': 'Hmm?'}) and not cut.filler({'who': 'VIL', 'text': 'Hmm, the cake!'})


if __name__ == '__main__':
    n = 0
    for name, fn in sorted(globals().items()):
        if name.startswith('test_') and callable(fn):
            fn()
            n += 1
            print('ok', name)
    print(f'{n} тестов прошли')
