"""The chapters of a film that is one clip of many scenes (episode 1): by its plan and by the map of its montage.

    python series/tools/chapters_test.py

The coordinator's word of 27.11.2026: `chapters.py episode1 --order` stopped (episode 1 has no scenes/film-order.txt),
the order and the starts of its scenes are in render/film.json; --map after the montage must work too.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chapters as C  # noqa: E402

SCENES = [{'id': 's00', 't0': 0.0, 't1': 15.0}, {'id': 's01', 't0': 15.0, 't1': 40.0}, {'id': 's02', 't0': 40.0, 't1': 65.0}, {'id': 's03', 't0': 65.0, 't1': 300.0}]
ROWS = [('What Happened?!', ['s00']), ('The Book', ['s01', 's02']), ('The Town', ['s03'])]
META = '''# Заметки

| Время | Глава | Сцены |
|---|---|---|
| 0:00 | What Happened?! | s00 |
| 0:15 | The Book | s01, s02 |
| 1:05 | The Town | s03 |
'''


def test_the_table_of_chapters():
    assert C.table(META) == ROWS


def test_a_film_by_its_plan():
    start, total, seen = C.times_by_plan({'_scenes': SCENES})
    assert seen == ['s00', 's01', 's02', 's03'] and total == 300.0 and start['s02'] == 40.0
    chapters, notes = C.chapters_of(ROWS, start, total, seen)
    assert [(C.stamp(t), title) for t, title, _ in chapters] == [('0:00', 'What Happened?!'), ('0:15', 'The Book'), ('1:05', 'The Town')], chapters
    assert notes == [], notes


def test_a_montage_of_one_clip_of_the_film_by_the_time_of_its_source():
    named = {s for _, ss in ROWS for s in ss}
    # (the film whole, one clip a scene: the same starts as by the plan)
    whole = {'clips': [{'src': 'final', 'in': s['t0'], 'out': s['t1'], 't0': s['t0'], 't1': s['t1']} for s in SCENES]}
    assert C.times_by_map(whole, named, {'final': SCENES}) == C.times_by_plan({'_scenes': SCENES})
    # (the teaser cut to 10 s, s01 dropped, s02 from its fourth second, one clip over the joint of s02 and s03)
    cut = {'clips': [{'src': 'final', 'in': 0.0, 'out': 10.0, 't0': 0.0, 't1': 10.0}, {'src': 'final', 'in': 44.0, 'out': 80.0, 't0': 10.0, 't1': 46.0}]}
    start, total, seen = C.times_by_map(cut, named, {'final': SCENES})
    assert seen == ['s00', 's02', 's03'] and total == 46.0, (seen, total)
    assert start == {'s00': 0.0, 's02': 10.0, 's03': 10.0 + (65.0 - 44.0)}, start
    chapters, notes = C.chapters_of(ROWS, start, total, seen)
    assert [(C.stamp(t), title) for t, title, _ in chapters] == [('0:00', 'What Happened?!'), ('0:10', 'The Book'), ('0:31', 'The Town')], chapters
    assert any('s01' in n for n in notes) and any('короче 10 с' not in n for n in notes), notes
    # (the plan the montage cut by is not found: the plan of the film stands in)
    assert C.times_by_map(cut, named, {}, SCENES) == (start, total, seen)


def test_the_beach_as_before_a_clip_is_a_scene():
    named = {'part12', 'x01'}
    m = {'clips': [{'src': 'part12', 'in': 0.0, 'out': 18.9, 't0': 0.0, 't1': 18.9}, {'src': 'x01', 'in': 3.0, 'out': 30.0, 't0': 18.9, 't1': 45.9}, {'src': 'part12', 'in': 20.0, 'out': 25.0, 't0': 45.9, 't1': 50.9}]}
    start, total, seen = C.times_by_map(m, named, {}, SCENES)
    assert start == {'part12': 0.0, 'x01': 18.9} and seen == ['part12', 'x01'] and total == 50.9, (start, seen, total)


if __name__ == '__main__':
    n = 0
    for name, fn in sorted(globals().items()):
        if name.startswith('test_') and callable(fn):
            fn()
            n += 1
            print('ok', name)
    print(f'{n} тестов прошли')
