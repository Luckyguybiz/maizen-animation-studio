"""Главы ролика по карте монтажа, одной командой в три файла (слово координатора 26.11.2026; холостой прогон монтажа
пляжа: главы правились руками в publish/chapters.txt, description.md и META.md, таймкоды остались от ролика 22:17).

    python series/tools/chapters.py ep2-beach --map series/ep2-beach/edit/ep2-beach-montage.map.json [--dry]
    python series/tools/chapters.py ep2-beach --order [--dry]      без монтажа: сцены целиком по scenes/film-order.txt
    python series/tools/chapters.py episode1 --order [--dry]       без монтажа: сцены по плану фильма render/film.json
    python series/tools/chapters.py episode1 --map series/episode1/edit/<имя>.map.json [--dry]

Какие главы и из каких сцен: таблица «| Время | Глава | Сцены |» в series/<фильм>/publish/META.md (её и правят, когда
меняют главы). Время главы это начало первого клипа монтажа из её сцен (карта cut.py: clips[].src и t0); с --order это
сумма длин роликов сцен до неё. Сцена, которой нет ни в одной главе, остаётся в главе перед собой и называется в
отчёте. Пишет: chapters.txt целиком, строки «М:СС Название» в description.md после «Chapters:», столбец времени в
таблице META.md. --dry только печатает.

Фильм с планом (эпизод 1: один ролик на все сцены, слово координатора 27.11.2026). --order: списка
scenes/film-order.txt нет, порядок и начала сцен берутся из render/film.json (_scenes: id, t0, t1). --map: источник
монтажа это ролик фильма, а не сцена; сцена клипа находится по времени источника (clips[].in, out) в плане, по
которому резал монтаж (лист карты, sources[].plan, его _scenes), а если лист или план не найти, в render/film.json.
Сцена начинается там, где в монтаже впервые показан её кусок.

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


def table(meta):
    """главы таблицы META.md: [(название, [сцены])]"""
    return [(m.group(2), [s.strip() for s in m.group(3).split(',') if s.strip()]) for m in map(ROW.match, meta.splitlines()) if m]


def _load(p):
    p = p.replace('\\', '/')
    f = p if os.path.isabs(p) else os.path.join(ROOT, p)
    return json.load(open(f, encoding='utf-8')) if os.path.exists(f) else None


def times_by_plan(plan):
    """начала сцен по плану фильма: (начала, длина, сцены по порядку)"""
    start, seen, total = {}, [], 0.0
    for s in plan.get('_scenes') or []:
        if s['id'] not in start:
            start[s['id']] = s['t0']
            seen.append(s['id'])
        total = max(total, s['t1'])
    return start, total, seen


def source_scenes(m):
    """сцены источников монтажа, у которых один ролик на много сцен: {источник: _scenes плана, по которому резал монтаж}"""
    edl = _load(m['edl']) if m.get('edl') else None
    out = {}
    for name, src in ((edl or {}).get('sources') or {}).items():
        plan = _load(src['plan']) if isinstance(src, dict) and src.get('plan') else None
        if plan and plan.get('_scenes'):
            out[name] = plan['_scenes']
    return out


def times_by_map(m, named, of_source, fallback=None):
    """начала сцен по карте монтажа. Клип сцены (пляж: источник это сцена) даёт начало своей сцены; клип ролика фильма
    (источника нет среди сцен таблицы глав) раскладывается по сценам плана источника (of_source, иначе fallback): сцена
    начинается там, где в монтаже впервые показан её кусок."""
    start, seen, total = {}, [], 0.0
    for c in m['clips']:
        scenes = of_source.get(c['src']) or (fallback if c['src'] not in named else None)
        if scenes:
            for s in scenes:
                if s['t0'] < c['out'] - 1e-6 and s['t1'] > c['in'] + 1e-6 and s['id'] not in start:
                    start[s['id']] = c['t0'] + max(0.0, s['t0'] - c['in'])
                    seen.append(s['id'])
        elif c['src'] not in start:
            start[c['src']] = c['t0']
            seen.append(c['src'])
        total = max(total, c['t1'])
    return start, total, seen


def chapters_of(rows, start, total, seen):
    """главы по началам сцен: ([[время, название, сцены]], [замечания])"""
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
    return chapters, notes


def main(a=None):
    a = sys.argv[1:] if a is None else list(a)
    if not a or a[0].startswith('--'):
        raise SystemExit(__doc__)
    film, dry = a[0], '--dry' in a
    ep = os.path.join(ROOT, 'series', film)
    pub = os.path.join(ep, 'publish')
    meta_file = os.path.join(pub, 'META.md')
    meta = open(meta_file, encoding='utf-8', newline='').read()
    rows = table(meta)
    if len(rows) < 3:
        raise SystemExit(f'{meta_file}: в таблице глав меньше трёх строк «| Время | Глава | Сцены |»')
    # начала сцен в ролике и его длина
    film_plan = os.path.join(ep, 'render', 'film.json')
    if '--map' in a:
        m = _load(a[a.index('--map') + 1])
        if m is None:
            raise SystemExit(f'карты монтажа нет: {a[a.index("--map") + 1]}')
        plan = _load(film_plan)
        start, total, seen = times_by_map(m, {s for _, ss in rows for s in ss}, source_scenes(m), (plan or {}).get('_scenes'))
        how = 'по карте монтажа'
    elif '--order' in a:
        order_file = os.path.join(ep, 'scenes', 'film-order.txt')
        if os.path.exists(order_file):
            start, total, seen = {}, 0.0, []
            for s in [l.strip() for l in open(order_file, encoding='utf-8') if l.strip() and not l.startswith('#')]:
                start[s] = total
                seen.append(s)
                total += probe(os.path.join(ep, 'scenes', s, f'{s}.mp4'))
            how = 'по роликам сцен (scenes/film-order.txt)'
        elif os.path.exists(film_plan):
            start, total, seen = times_by_plan(_load(film_plan))
            how = 'по плану фильма (render/film.json)'
        else:
            raise SystemExit(f'{film}: нет ни scenes/film-order.txt, ни render/film.json: порядок сцен взять негде')
    else:
        raise SystemExit('нужна карта монтажа (--map FILE) или --order')
    chapters, notes = chapters_of(rows, start, total, seen)
    lines = [f'{stamp(t)} {title}' for t, title, _ in chapters]
    print(f'{film}: ролик {stamp(total)}, глав {len(chapters)}, времена {how}')
    for l in lines:
        print('  ' + l)
    for n in notes:
        print('  ! ' + n)
    if dry:
        return lines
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
    return lines


if __name__ == '__main__':
    main()
