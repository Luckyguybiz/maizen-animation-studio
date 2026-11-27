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

Музыка описания (слово координатора 27.11.2026: лицензия CC BY 4.0 просит назвать каждый трек, который звучит). С
--map блок «Music:» в description.md пишется по трекам карты монтажа (cut.py: music[].track), а не по плану фильма и
не по списку частей: в пляже так не хватало четырёх треков, которые монтаж положил поверх. Блок переписывается, только
если треки в нём не те, что в карте. После записи описание сверяется с картой: трек карты, которого в описании нет,
это отказ с названием трека (код 1). Та же сверка без записи:

    python series/tools/chapters.py ep2-beach --map <карта> --check
"""
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ROW = re.compile(r'^\|\s*(\d+:\d\d(?::\d\d)?)\s*\|\s*(.+?)\s*\|\s*([^|]+?)\s*\|\s*$')
MUSIC = os.path.join(ROOT, 'series', 'sounds', 'music-km')   # (библиотека треков владельца: Kevin MacLeod, CC BY 4.0)
CREDIT = 'Music by Kevin MacLeod (incompetech.com), licensed under Creative Commons: By Attribution 4.0, http://creativecommons.org/licenses/by/4.0/'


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
        hook = re.match(r'крючок (\w+)', c.get('note', ''))
        if hook:   # крючок (заметка владельца №328): короткие куски со всего фильма засчитываются только своей сцене (s00)
            if hook.group(1) not in start:
                start[hook.group(1)] = c['t0']
                seen.append(hook.group(1))
            total = max(total, c['t1'])
            continue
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


def music_tracks(m):
    """треки, которые звучат в монтаже, по порядку первого звучания (карта cut.py: music[].track, t0, t1)"""
    out = []
    for p in m.get('music') or []:
        t = p.get('track') or ''
        if os.path.isabs(t) or '/' in t or '\\' in t:   # (cut.py пускает и путь к файлу)
            t = os.path.splitext(os.path.basename(t.replace('\\', '/')))[0]
        if t and p.get('t1', 1) > p.get('t0', 0) and t not in out:
            out.append(t)
    return out


def music_block(tracks):
    """блок музыки описания, как у пляжа; трек не из библиотеки владельца под именем её автора не пишется"""
    return ['Music:', CREDIT] + [f'"{t}" Kevin MacLeod (incompetech.com)' for t in tracks if os.path.exists(os.path.join(MUSIC, t + '.mp3'))]


def music_missing(text, tracks):
    """треки, которых описание не называет (название в кавычках, как в блоке музыки)"""
    return [t for t in tracks if f'"{t}"' not in text]


def _music_at(ls):
    """блок музыки в строках описания: (первая строка, строка за последней) или None; блок идёт до пустой строки"""
    k = next((i for i, l in enumerate(ls) if re.match(r'music\b', l.strip(), re.I)), None)
    if k is None:
        return None
    j = k
    while j < len(ls) and ls[j].strip():
        j += 1
    return k, j


def music_named(ls):
    """треки, названные в блоке музыки описания"""
    at = _music_at(ls)
    return re.findall(r'"([^"]+)"', '\n'.join(ls[at[0]:at[1]])) if at else []


def set_music(ls, tracks):
    """строки описания с блоком музыки по трекам монтажа: (строки, что сделано). Блок с теми же треками не трогается
    (каким бы ни был его вид); блока нет: он встаёт после глав."""
    at = _music_at(ls)
    block = music_block(tracks)
    if at:
        if set(music_named(ls)) == set(music_named(block)):
            return ls, 'тот же'
        return ls[:at[0]] + block + ls[at[1]:], 'переписан'
    k = next((i for i, l in enumerate(ls) if l.strip().lower().startswith('chapters')), None)
    if k is None:
        return ls, 'негде'
    j = k + 1
    while j < len(ls) and re.match(r'^\d+:\d\d(:\d\d)? ', ls[j]):
        j += 1
    return ls[:j] + [''] + block + ls[j:], 'добавлен'


def main(a=None):
    a = sys.argv[1:] if a is None else list(a)
    if not a or a[0].startswith('--'):
        raise SystemExit(__doc__)
    film, check = a[0], '--check' in a
    dry = '--dry' in a or check
    ep = os.path.join(ROOT, 'series', film)
    pub = os.path.join(ep, 'publish')
    meta_file = os.path.join(pub, 'META.md')
    meta = open(meta_file, encoding='utf-8', newline='').read()
    rows = table(meta)
    if len(rows) < 3:
        raise SystemExit(f'{meta_file}: в таблице глав меньше трёх строк «| Время | Глава | Сцены |»')
    # начала сцен в ролике и его длина
    film_plan = os.path.join(ep, 'render', 'film.json')
    tracks = None   # (треки монтажа: знает только карта)
    if '--map' in a:
        m = _load(a[a.index('--map') + 1])
        if m is None:
            raise SystemExit(f'карты монтажа нет: {a[a.index("--map") + 1]}')
        plan = _load(film_plan)
        start, total, seen = times_by_map(m, {s for _, ss in rows for s in ss}, source_scenes(m), (plan or {}).get('_scenes'))
        how = 'по карте монтажа'
        tracks = music_tracks(m)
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
    # музыка: что звучит в монтаже и что называет описание
    desc_file = os.path.join(pub, 'description.md')
    desc = open(desc_file, encoding='utf-8', newline='').read() if os.path.exists(desc_file) else None
    if tracks:
        lost = music_missing(desc or '', tracks)
        extra = [t for t in music_named((desc or '').splitlines()) if t not in tracks]
        alien = [t for t in tracks if not os.path.exists(os.path.join(MUSIC, t + '.mp3'))]
        print(f'  музыка монтажа: треков {len(tracks)}, в описании названо {len(tracks) - len(lost)}')
        if lost:
            print('  ! описание не называет треки монтажа: ' + ', '.join(lost))
        if extra:
            print('  ! описание называет треки, которых в монтаже нет: ' + ', '.join(extra))
        if alien:
            print('  ! треки не из библиотеки series/sounds/music-km (автора инструмент не знает, в описание не пишет): ' + ', '.join(alien))
        if check and lost:
            raise SystemExit('ОТКАЗ: в описании нет треков, которые звучат в монтаже (CC BY 4.0 просит назвать каждый): ' + ', '.join(f'«{t}»' for t in lost))
    elif tracks is not None:
        print('  музыка монтажа: в карте треков нет, блок музыки описания не трогаю')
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
            if tracks:
                ls, did = set_music(ls, tracks)
                print(f'  блок музыки описания: {did}')
            open(f, 'w', encoding='utf-8', newline='').write(e.join(ls))
    # META.md: столбец времени
    by = {title: stamp(t) for t, title, _ in chapters}
    out = []
    for l in meta.split(eol):
        m = ROW.match(l)
        out.append(f'| {by[m.group(2)]} | {m.group(2)} | {m.group(3)} |' if m and m.group(2) in by else l)
    open(meta_file, 'w', encoding='utf-8', newline='').write(eol.join(out))
    print(f'записано: {os.path.relpath(pub, ROOT)}/chapters.txt, description.md, META.md')
    # сверка после записи: каждый трек монтажа назван в описании (блока музыки и строки «Chapters:» нет, трек не из
    # библиотеки: назвать было негде или нечем)
    if tracks:
        lost = music_missing(open(desc_file, encoding='utf-8').read() if os.path.exists(desc_file) else '', tracks)
        if lost:
            raise SystemExit('ОТКАЗ: в описании нет треков, которые звучат в монтаже (CC BY 4.0 просит назвать каждый): ' + ', '.join(f'«{t}»' for t in lost))
    return lines


if __name__ == '__main__':
    main()
