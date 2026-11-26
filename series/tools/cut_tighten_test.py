"""A tightened clip never leaves a piece without a whole frame (series/tools/cut.py, tighten).

    python series/tools/cut_tighten_test.py

Episode 1, the rehearsal of the montage of 27.11.2026: the list make-edl.py writes (a clip a scene, the pauses
tightened) did not pass `cut.py --check`: the scene s17c ends half a frame into the next shot, the tightened clip
left a piece 673.05-673.07 s, and «пустой» stopped the check of the whole list.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cut  # noqa: E402

FPS = 30


def source(durs, cues):
    starts, t = [], 0.0
    for d in durs:
        starts.append(t)
        t += d
    return {'id': 'test', 'dur': t, 'starts': starts, 'plan': {'shots': [{'dur': d} for d in durs], 'lines': [], 'audio': {'cues': [{'t': x, 'dur': 0.4} for x in cues]}}}


def frames(piece):
    return cut.clip_range(source([10.0], []), piece, FPS)


def test_half_a_frame_of_the_next_shot_is_dropped():
    # (a shot of 3 s with a sound at 0.1 s: its long silent tail is cut; the clip ends half a frame into the next shot)
    src = source([3.0, 2.0], [0.1])
    clip = {'src': 'test', 'in': 0.0, 'out': 3.0 + 0.5 / FPS, 'tighten': {'min': 0.8, 'before': 0.25, 'after': 0.45}, '_edl_n': 1}
    pieces = cut.tighten(src, clip, FPS)
    assert len(pieces) == 1, pieces
    assert pieces[0]['in'] == 0.0 and abs(pieces[0]['out'] - 1.0) < 0.05, pieces
    for p in pieces:
        f0, f1 = frames(p)      # (raised «пустой» for the second piece before the fix)
        assert f1 - f0 >= 1


def test_whole_pieces_stay():
    # (two shots with a sound each and long silent tails: two pieces, both kept, about a second each)
    src = source([3.0, 3.0], [0.1, 3.1])
    pieces = cut.tighten(src, {'src': 'test', 'in': 0.0, 'out': 6.0, 'tighten': {}, '_edl_n': 1}, FPS)
    assert len(pieces) == 2, pieces
    assert all(0.95 <= p['out'] - p['in'] <= 1.05 for p in pieces), pieces
    # (a shot without a sound is not touched and joins the piece before it when nothing is cut between them)
    whole = cut.tighten(source([1.0, 1.0], []), {'src': 'test', 'in': 0.0, 'out': 2.0, 'tighten': {}, '_edl_n': 1}, FPS)
    assert len(whole) == 1 and whole[0]['in'] == 0.0 and whole[0]['out'] == 2.0, whole


if __name__ == '__main__':
    n = 0
    for name, fn in sorted(globals().items()):
        if name.startswith('test_') and callable(fn):
            fn()
            n += 1
            print('ok', name)
    print(f'{n} тестов прошли')
