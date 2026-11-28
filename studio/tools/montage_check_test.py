"""Проверка собранного монтажа (studio/tools/montage_check.py) на выдуманном фильме в песочнице.

    python studio/tools/montage_check_test.py

Ролики делает ffmpeg (12 секунд, 1920x1080, движущаяся картинка и тон): чистый монтаж, и монтаж с тишиной, чёрным
кадром, чужой длиной в карте, неназванным треком, расходящимися главами и репликой монтажа в вырезанной картинке.
"""
import importlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
box = tempfile.mkdtemp(prefix='mcheck-')
os.environ['STUDIO_SERIES_DIR'] = os.path.join(box, 'series')
os.environ['STUDIO_DATA_DIR'] = os.path.join(box, 'data')
sys.path.insert(0, HERE)
mc = importlib.import_module('montage_check')

FILM = 'toy'
EDIT = os.path.join(box, 'series', FILM, 'edit')
PUB = os.path.join(box, 'series', FILM, 'publish')
VIDEO = os.path.join(EDIT, f'{FILM}-montage.mp4')
LEN = 12.0


def ff(args):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', *args], capture_output=True, text=True, encoding='utf-8', errors='replace')
    assert r.returncode == 0, r.stderr[-400:]


def make(out, gain=0.0, audio_filter='', video_filter=''):
    """ролик: testsrc2 движется, тон 440 Гц в двух каналах; gain дБ поверх; добавки к фильтрам звука и картинки"""
    ff(['-f', 'lavfi', '-i', f'testsrc2=size=1920x1080:rate=30:duration={LEN}', '-f', 'lavfi', '-i', f'sine=frequency=440:sample_rate=48000:duration={LEN}',
        '-vf', 'format=yuv420p' + (',' + video_filter if video_filter else ''), '-af', f'pan=stereo|c0=c0|c1=c0,volume={gain}dB' + (',' + audio_filter if audio_filter else ''),
        '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '30', '-c:a', 'aac', '-b:a', '128k', '-shortest', out])


def lufs_of(f):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', f, '-vn', '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True, encoding='utf-8', errors='replace')
    return float(re.findall(r'I:\s+(-?[\d.]+) LUFS', r.stderr)[-1])


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, 'w', encoding='utf-8').write(text)


def films(seconds=LEN, tracks=('Sneaky Snitch', 'Fluffing a Duck'), desc_tracks=('Sneaky Snitch', 'Fluffing a Duck'), chapters_txt=None, lines=None):
    m = {'seconds': seconds, 'clips': [{'n': 1, 'src': 'p1', 'in': 0.0, 'out': 5.0, 't0': 0.0, 't1': 5.0}, {'n': 2, 'src': 'p1', 'in': 8.0, 'out': 15.0, 't0': 5.0, 't1': 12.0}],
         'music': [{'track': t, 't0': 0, 't1': 6} for t in tracks]}
    write(os.path.join(EDIT, f'{FILM}-montage.map.json'), json.dumps(m))
    ch = '0:00 Intro\n0:11 The End'
    write(os.path.join(PUB, 'description.md'), 'A film.\n\nChapters:\n' + ch + '\n\nMusic:\n' + '\n'.join(f'"{t}" Kevin MacLeod' for t in desc_tracks) + '\n')
    write(os.path.join(PUB, 'chapters.txt'), (chapters_txt or ch) + '\n')
    add = os.path.join(EDIT, 'voice-add.json')
    if lines is None:
        if os.path.exists(add):
            os.remove(add)
    else:
        write(add, json.dumps({'lines': lines}))


def has(res, word):
    return any(word in p for p in res['problems'])


try:
    os.makedirs(EDIT, exist_ok=True)
    assert mc.check(FILM) is None, 'нет ролика и карты: проверять нечего'
    # громкость подгоняется под -14 LUFS замером первого ролика
    make(VIDEO, gain=0.0)
    gain = round(-14.0 - lufs_of(VIDEO), 2)
    make(VIDEO, gain=gain)
    films(lines=[{'id': 'hook', 'text': 'Hi!', 'at': 1.0}, {'id': 'a1', 'src': 'p1', 't': 9.0, 'text': 'Kept.'}])
    res = mc.check(FILM)
    assert res['ok'], res['problems']
    assert abs(res['facts']['lufs'] + 14) <= 1 and res['facts']['chapters'] == 2 and res['facts']['tracks'] == 2 and res['facts']['montageLines'] == 2, res['facts']
    # команда пишет итог в данные студии с размером и временем ролика
    assert mc.main([FILM]) == 0
    saved = json.load(open(mc.result_file(FILM), encoding='utf-8'))
    st = os.stat(VIDEO)
    assert saved['ok'] and saved['size'] == st.st_size and abs(saved['mtime'] - st.st_mtime) < 1 and saved['film'] == FILM, saved

    # карта другой длины, неназванный трек, главы в chapters.txt другие, реплика монтажа в вырезанной картинке
    films(seconds=LEN + 3, tracks=('Sneaky Snitch', 'Monkeys Spinning Monkeys'), chapters_txt='0:00 Intro\n0:10 The End', lines=[{'id': 'a2', 'src': 'p1', 't': 6.5, 'text': 'Cut away.'}])
    res = mc.check(FILM)
    assert not res['ok'] and has(res, 'длина ролика') and has(res, 'Monkeys Spinning Monkeys') and has(res, 'chapters.txt') and has(res, 'a2'), res['problems']
    assert not has(res, 'тишина') and not has(res, 'чёрный') and not has(res, 'громкость'), res['problems']
    assert mc.main([FILM]) == 7

    # ролик старше карты на пять минут и короче её на 0,4 с: он от прежней сборки (прежний допуск 0,5 с это пропускал);
    # тот же по длине ролик старше карты не проблема: карту могли переписать позже
    films(seconds=LEN + 0.4)
    was = os.stat(VIDEO)
    os.utime(VIDEO, (was.st_atime, os.stat(os.path.join(EDIT, f'{FILM}-montage.map.json')).st_mtime - 300))
    res = mc.check(FILM)
    assert has(res, 'он от прежней сборки') and len(res['problems']) == 1, res['problems']
    assert not has(mc.check(FILM, VIDEO), 'от прежней сборки'), 'другой ролик, названный вторым словом, по времени с картой не сверяется'
    films()
    os.utime(VIDEO, (was.st_atime, os.stat(os.path.join(EDIT, f'{FILM}-montage.map.json')).st_mtime - 300))
    assert mc.check(FILM)['ok'], mc.check(FILM)['problems']
    os.utime(VIDEO, (was.st_atime, was.st_mtime))

    # карта называет размер ролика (поле bytes): тот же размер чисто, другой это ролик не от этой сборки
    mp = os.path.join(EDIT, f'{FILM}-montage.map.json')
    mm = json.load(open(mp, encoding='utf-8'))
    json.dump({**mm, 'bytes': os.stat(VIDEO).st_size}, open(mp, 'w', encoding='utf-8'))
    assert mc.check(FILM)['ok'], mc.check(FILM)['problems']
    json.dump({**mm, 'bytes': os.stat(VIDEO).st_size + 1}, open(mp, 'w', encoding='utf-8'))
    res = mc.check(FILM)
    assert has(res, 'ролик не от этой сборки: его размер') and len(res['problems']) == 1, res['problems']

    # тишина две секунды и чёрный кадр секунду; громкость мимо нормы
    films()
    make(VIDEO, gain=gain, audio_filter="volume=enable='between(t,4,6.2)':volume=0", video_filter="drawbox=enable='between(t,8,9.2)':color=black:t=fill")
    res = mc.check(FILM)
    assert has(res, 'тишина дольше 1 с') and has(res, 'чёрный кадр'), res['problems']
    make(VIDEO, gain=gain + 14)
    res = mc.check(FILM)
    assert has(res, 'громкость') and has(res, 'пик'), res['problems']
    print('montage_check_test: прошёл (чистый монтаж; длина, трек, главы, реплика монтажа; тишина и чёрное; громкость и пик)')
finally:
    shutil.rmtree(box, ignore_errors=True)
