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
TIGHT = {'min': 0.8, 'before': 0.25, 'after': 0.45}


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


if __name__ == '__main__':
    n = 0
    for name, fn in sorted(globals().items()):
        if name.startswith('test_') and callable(fn):
            fn()
            n += 1
            print('ok', name)
    print(f'{n} тестов прошли')
