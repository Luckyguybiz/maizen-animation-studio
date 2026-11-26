"""Главы ролика по карте монтажа, одной командой в три файла (слово координатора 26.11.2026; холостой прогон монтажа
пляжа: главы правились руками в publish/chapters.txt, description.md и META.md, таймкоды остались от ролика 22:17).

    python series/tools/chapters.py ep2-beach --map series/ep2-beach/edit/ep2-beach-montage.map.json [--dry]
    python series/tools/chapters.py ep2-beach --order [--dry]      без монтажа: сцены целиком по scenes/film-order.txt

Какие главы и из каких сцен: таблица «| Время | Глава | Сцены |» в series/<фильм>/publish/META.md (её и правят, когда
меняют главы). Время главы это начало первого клипа монтажа из её сцен (карта cut.py: clips[].src и t0); с --order это
сумма длин роликов сцен до неё. Сцена, которой нет ни в одной главе, остаётся в главе перед собой и называется в
отчёте. Пишет: chapters.txt целиком, строки «М:СС Название» в description.md после «Chapters:», столбец времени в
таблице META.md. --dry только печатает.
Правила YouTube и студии, о которых говорит отчёт: первая глава с 0:00, глав не меньше трёх, глава не короче 10 с;
глава длиннее 4 минут (MONTAGE.md: длинную главу стоит разбить).
"""
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ROW = re.compile(r'^\|\s*(\d+:\d\d(?::\d\d)?)\s*\|\s*(.+?)\s*\|\s*([^|]+?)\s*\|\s*$')


def stamp(t):
    t = int(t)   # (глава начинается не раньше своей сцены: секунда вниз)
    return f'{t // 3600}:{t % 3600 // 60:02d}:{t % 60:02d}' if t >= 3600 else f'{t // 60}:{t % 60:02d}'


def probe(f):
    return float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f],
                                capture_output=True, text=True).stdout.strip())


def main():
    a = sys.argv[1:]
    if not a or a[0].startswith('--'):
        raise SystemExit(__doc__)
    film, dry = a[0], '--dry' in a
    ep = os.path.join(ROOT, 'series', film)
    pub = os.path.join(ep, 'publish')
    meta_file = os.path.join(pub, 'META.md')
    meta = open(meta_file, encoding='utf-8', newline='').read()
    rows = [(m.group(2), [s.strip() for s in m.group(3).split(',') if s.strip()]) for m in map(ROW.match, meta.splitlines()) if m]
    if len(rows) < 3:
        raise SystemExit(f'{meta_file}: в таблице глав меньше трёх строк «| Время | Глава | Сцены |»')
    # начала сцен в ролике и его длина
    start, total, seen = {}, 0.0, []
    if '--map' in a:
        m = json.load(open(os.path.join(ROOT, a[a.index('--map') + 1]) if not os.path.isabs(a[a.index('--map') + 1]) else a[a.index('--map') + 1], encoding='utf-8'))
        for c in m['clips']:
            if c['src'] not in start:
                start[c['src']] = c['t0']
                seen.append(c['src'])
            total = max(total, c['t1'])
    elif '--order' in a:
        order = [l.strip() for l in open(os.path.join(ep, 'scenes', 'film-order.txt'), encoding='utf-8') if l.strip() and not l.startswith('#')]
        for s in order:
            start[s] = total
            seen.append(s)
            total += probe(os.path.join(ep, 'scenes', s, f'{s}.mp4'))
    else:
        raise SystemExit('нужна карта монтажа (--map FILE) или --order')
    named = {s for _, ss in rows for s in ss}
    notes = []
    loose = [s for s in seen if s not in named]
    if loose:
        notes.append(f'сцены вне глав (остаются в главе перед собой): {", ".join(loose)}')
    gone = [s for s in named if s not in start]
    if gone:
        notes.append(f'сцен из таблицы глав в ролике нет: {", ".join(gone)}')
    chapters = []
    for title, ss in rows:
        ts = [start[s] for s in ss if s in start]
        if not ts:
            notes.append(f'глава «{title}»: ни одной её сцены в ролике, пропущена')
            continue
        chapters.append([min(ts), title, ss])
    chapters.sort(key=lambda c: c[0])
    if chapters and chapters[0][0] > 0.5:
        notes.append(f'первая глава начинается с {stamp(chapters[0][0])}, а должна с 0:00: поставлена на 0:00')
    if chapters:
        chapters[0][0] = 0.0
    for (t0, title, _), nxt in zip(chapters, chapters[1:] + [[total, '', []]]):
        d = nxt[0] - t0
        if d < 10:
            notes.append(f'глава «{title}» короче 10 с ({d:.1f} с)')
        if d > 240:
            notes.append(f'глава «{title}» идёт {d / 60:.1f} мин: длинную главу стоит разбить')
    lines = [f'{stamp(t)} {title}' for t, title, _ in chapters]
    print(f'{film}: ролик {stamp(total)}, глав {len(chapters)}')
    for l in lines:
        print('  ' + l)
    for n in notes:
        print('  ! ' + n)
    if dry:
        return
    eol = '\r\n' if '\r\n' in meta else '\n'
    # chapters.txt
    f = os.path.join(pub, 'chapters.txt')
    old = open(f, encoding='utf-8', newline='').read() if os.path.exists(f) else ''
    e = '\r\n' if '\r\n' in old else '\n'
    open(f, 'w', encoding='utf-8', newline='').write(e.join(lines) + e)
    # description.md: строки глав после «Chapters:»
    f = os.path.join(pub, 'description.md')
    if os.path.exists(f):
        text = open(f, encoding='utf-8', newline='').read()
        e = '\r\n' if '\r\n' in text else '\n'
        ls = text.split(e)
        k = next((i for i, l in enumerate(ls) if l.strip().lower().startswith('chapters')), None)
        if k is None:
            notes.append('description.md: строки «Chapters:» нет, файл не тронут')
        else:
            j = k + 1
            while j < len(ls) and re.match(r'^\d+:\d\d(:\d\d)? ', ls[j]):
                j += 1
            ls[k + 1:j] = lines
            open(f, 'w', encoding='utf-8', newline='').write(e.join(ls))
    # META.md: столбец времени
    by = {title: stamp(t) for t, title, _ in chapters}
    out = []
    for l in meta.split(eol):
        m = ROW.match(l)
        out.append(f'| {by[m.group(2)]} | {m.group(2)} | {m.group(3)} |' if m and m.group(2) in by else l)
    open(meta_file, 'w', encoding='utf-8', newline='').write(eol.join(out))
    print(f'записано: {os.path.relpath(pub, ROOT)}/chapters.txt, description.md, META.md')


if __name__ == '__main__':
    main()
