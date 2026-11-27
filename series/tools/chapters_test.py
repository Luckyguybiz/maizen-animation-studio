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


# The music of the description by the map of the montage (the coordinator's word of 27.11.2026): the beach description
# named the tracks of the parts, and the montage laid four more over the cut (Run Amok, Marty Gots a Plan, Spazzmatica
# Polka, Sneaky Adventure). The licence (CC BY 4.0) asks to name every track that plays.
MAP_MUSIC = {'music': [{'track': 'Sneaky Snitch', 't0': 0.0, 't1': 55.0}, {'track': 'Run Amok', 't0': 55.0, 't1': 80.0}, {'track': 'Sneaky Snitch', 't0': 80.0, 't1': 90.0},
                       {'track': 'E:/x/series/sounds/music-km/Carefree.mp3', 't0': 90.0, 't1': 120.0}, {'track': 'Hyperfun', 't0': 120.0, 't1': 120.0}]}
DESC = ['Title', '', 'Chapters:', '0:00 One', '0:15 Two', '1:05 Three', '', 'Music:', C.CREDIT, '"Sneaky Snitch" Kevin MacLeod (incompetech.com)', '"Carefree" Kevin MacLeod (incompetech.com)',
        '"Merry Go" Kevin MacLeod (incompetech.com)', '', 'Fan-made animation.', '']


def test_the_tracks_of_a_montage_in_the_order_they_first_play():
    # (a track twice is named once; a path gives the name of its file; a piece of no length does not play)
    assert C.music_tracks(MAP_MUSIC) == ['Sneaky Snitch', 'Run Amok', 'Carefree']
    assert C.music_tracks({}) == [] and C.music_tracks({'music': []}) == []


def test_the_block_of_music_is_rewritten_only_when_its_tracks_are_not_those_of_the_montage():
    tracks = C.music_tracks(MAP_MUSIC)
    assert C.music_named(DESC) == ['Sneaky Snitch', 'Carefree', 'Merry Go']
    assert C.music_missing('\n'.join(DESC), tracks) == ['Run Amok']
    lib, C.MUSIC = C.MUSIC, os.path.dirname(os.path.abspath(__file__))   # (a library where every track of the test is a file)
    exists, os.path.exists = os.path.exists, lambda f: True
    try:
        ls, did = C.set_music(list(DESC), tracks)
    finally:
        os.path.exists, C.MUSIC = exists, lib
    assert did == 'переписан' and C.music_named(ls) == tracks and C.music_missing('\n'.join(ls), tracks) == [], (did, ls)
    assert ls[:7] == DESC[:7] and ls[-3:] == DESC[-3:], 'the text around the block stays'
    # (the same tracks in another order or another look of the block: not touched)
    same = DESC[:9] + ['"Run Amok" x', '"Carefree" x', '"Sneaky Snitch" x'] + DESC[-3:]
    assert C.set_music(same, tracks) == (same, 'тот же')
    one_line = ['Title', '', 'Music by Kevin MacLeod (incompetech.com): "Carefree", "Sneaky Snitch", "Run Amok".', 'Licensed under Creative Commons: By Attribution 4.0 License', '']
    assert C.set_music(one_line, tracks) == (one_line, 'тот же')


def test_a_description_without_a_block_of_music_gets_one_after_the_chapters():
    tracks = ['Sneaky Snitch', 'Run Amok']
    bare = ['Title', '', 'Chapters:', '0:00 One', '0:15 Two', '', 'Fan-made animation.']
    exists, os.path.exists = os.path.exists, lambda f: True
    try:
        ls, did = C.set_music(list(bare), tracks)
    finally:
        os.path.exists = exists
    assert did == 'добавлен' and ls == bare[:5] + ['', 'Music:', C.CREDIT, '"Sneaky Snitch" Kevin MacLeod (incompetech.com)', '"Run Amok" Kevin MacLeod (incompetech.com)'] + bare[5:], ls
    assert C.set_music(['Title', 'text'], tracks) == (['Title', 'text'], 'негде')


def test_a_whole_run_a_track_of_the_map_the_description_does_not_name_is_a_refusal():
    import io
    import json
    import tempfile
    box = tempfile.mkdtemp(prefix='chapters-music-')
    pub = os.path.join(box, 'series', 'toy', 'publish')
    lib = os.path.join(box, 'series', 'sounds', 'music-km')
    os.makedirs(pub)
    os.makedirs(lib)
    for t in ('Sneaky Snitch', 'Run Amok', 'Carefree'):
        open(os.path.join(lib, t + '.mp3'), 'w').close()
    meta = '| Время | Глава | Сцены |\n|---|---|---|\n| 0:00 | One | a |\n| 0:09 | Two | b |\n| 0:09 | Three | c |\n'
    io.open(os.path.join(pub, 'META.md'), 'w', encoding='utf-8', newline='').write(meta)
    io.open(os.path.join(pub, 'description.md'), 'w', encoding='utf-8', newline='').write('\r\n'.join(DESC))
    m = dict(music=list(MAP_MUSIC['music']), clips=[{'src': s, 'in': 0.0, 'out': 40.0, 't0': 40.0 * i, 't1': 40.0 * (i + 1)} for i, s in enumerate('abc')])
    mf = os.path.join(box, 'toy.map.json')
    json.dump(m, io.open(mf, 'w', encoding='utf-8'))
    root, music, C.ROOT, C.MUSIC = C.ROOT, C.MUSIC, box, lib
    try:
        before = io.open(os.path.join(pub, 'description.md'), encoding='utf-8', newline='').read()
        try:
            C.main(['toy', '--map', mf, '--check'])
            raise AssertionError('the check must refuse: Run Amok plays and is not named')
        except SystemExit as e:
            assert 'Run Amok' in str(e) and 'Carefree' not in str(e), e
        assert io.open(os.path.join(pub, 'description.md'), encoding='utf-8', newline='').read() == before, 'the check writes nothing'
        assert C.main(['toy', '--map', mf]) == ['0:00 One', '0:40 Two', '1:20 Three']
        after = io.open(os.path.join(pub, 'description.md'), encoding='utf-8', newline='').read()
        assert '\r\n' in after and '\n' not in after.replace('\r\n', ''), 'the line ends of the file stay'
        assert C.music_named(after.split('\r\n')) == ['Sneaky Snitch', 'Run Amok', 'Carefree'] and '0:40 Two' in after and 'Fan-made animation.' in after, after
        C.main(['toy', '--map', mf, '--check'])   # (now the check passes)
        again = io.open(os.path.join(pub, 'description.md'), encoding='utf-8', newline='').read()
        C.main(['toy', '--map', mf])
        assert io.open(os.path.join(pub, 'description.md'), encoding='utf-8', newline='').read() == again == after, 'a second run changes nothing'
        # (a track that is not in the owner's library is not written under the name of its author: a refusal by its name)
        m['music'].append({'track': 'Somebody Else', 't0': 120.0, 't1': 130.0})
        json.dump(m, io.open(mf, 'w', encoding='utf-8'))
        try:
            C.main(['toy', '--map', mf])
            raise AssertionError('a track out of the library must stop the run')
        except SystemExit as e:
            assert 'Somebody Else' in str(e), e
        assert '"Somebody Else"' not in io.open(os.path.join(pub, 'description.md'), encoding='utf-8').read()
        # (--order knows no montage: the music is not touched and not checked)
        os.makedirs(os.path.join(box, 'series', 'toy', 'render'))
        json.dump({'_scenes': [{'id': s, 't0': 40.0 * i, 't1': 40.0 * (i + 1)} for i, s in enumerate('abc')]}, io.open(os.path.join(box, 'series', 'toy', 'render', 'film.json'), 'w', encoding='utf-8'))
        C.main(['toy', '--order'])
    finally:
        C.ROOT, C.MUSIC = root, music
        import shutil
        shutil.rmtree(box, ignore_errors=True)


if __name__ == '__main__':
    n = 0
    for name, fn in sorted(globals().items()):
        if name.startswith('test_') and callable(fn):
            fn()
            n += 1
            print('ok', name)
    print(f'{n} тестов прошли')
