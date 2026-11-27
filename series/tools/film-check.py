"""The check of the engine over the whole film (render-blocky --check on series/episode1/render/film.json), every gap
and miss of the standard told by its scene, the shot of the scene and the beat of the script it comes from.

    python series/tools/film-check.py            ->  series/episode1/render/film-check.txt, film-report.json
    python series/tools/film-check.py --kinds silence,empty   (only those kinds in the print)
"""
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SERIES = os.path.dirname(HERE)
ROOT = os.path.dirname(SERIES)
ENGINE = os.path.join(ROOT, 'sancho-engine')
WORK = os.path.join(SERIES, 'episode1', 'render')
LIB = os.path.join(SERIES, 'tests', 'town', 'lib')
TWO = {'face pair', 'fx source', 'face art', 'empty black', 'wpm minute', 'held prop', 'music loop', 'music quiet', 'effect run', 'effect brake'}


def parse(out):
    items, mode = [], None
    for line in out.splitlines():
        if re.match(r'^план \S+: пропуски', line):
            mode = 'gap'
            continue
        if line.startswith('стандарт: промахи'):
            mode = 'norm'
            continue
        if line.startswith('ступни:') or not line.startswith('  '):
            if not line.startswith('  '):
                mode = None if not line.startswith('план') else mode
            continue
        if not mode:
            continue
        m = re.match(r'^\s+([^:]+):(.*)$', line)
        if not m:
            continue
        words = m.group(1).split()
        kind = ' '.join(words[:2]) if ' '.join(words[:2]) in TWO else words[0]
        who = ' '.join(words[len(kind.split()):])
        shots = [int(x) for x in re.findall(r'план[ау]? (\d+)', m.group(2))] + [int(x) for x in re.findall(r'планы (\d+) и (\d+)', m.group(2)) for x in x]
        items.append({'mode': mode, 'kind': kind, 'who': who, 'shots': shots, 'text': line.strip()})
    return items


NOTES = os.path.join(ROOT, 'studio', 'data', 'notes.json')


def open_notes(film=None):
    """the notes of the owner and of the manager (the review site) still open: on a scene of the film, or on no scene (the whole series)"""
    try:
        notes = json.load(open(NOTES, encoding='utf-8'))
    except Exception:  # noqa: BLE001
        return []
    ids = {s['id'] for s in film['_scenes']} if film else None
    out = []
    for n in notes if isinstance(notes, list) else notes.get('notes', []):
        if n.get('status') not in ('open', 'in_progress', 'в работе'):
            continue
        if n.get('author') not in ('owner', 'manager'):
            continue
        if ids is not None and n.get('scene') and n['scene'] not in ids and not str(n['scene']).startswith('episode1'):
            continue
        out.append(n)
    return out


def stale_scenes(film):
    """the scenes whose plan on disk is not the one the film plan was built from (a scene was changed and film.py was
    not run after it): the check tells of the old film then (27.11.2026, episode 1 after the takes: fix.mjs mended
    the scenes and said they were clean, the film check went on telling the old gaps). By content, shot by shot: the
    time of a file says it was written, not that it differs. The last shot of a scene is left out (film.py holds it
    for the air at a change of the music), the hand-made scenes too (film.py patches them)"""
    out = []
    for s in film.get('_scenes', []):
        if str(s.get('item', '')).startswith('old:'):
            continue
        try:
            plan = json.load(open(os.path.join(SERIES, 'episode1', 'scenes', s['id'], 'plan.json'), encoding='utf-8'))
        except Exception:  # noqa: BLE001
            continue
        now, was = plan.get('shots', []), film['shots'][s['shot0'] - 1:s['shot1']]
        if len(now) != len(was) or now[:-1] != was[:-1]:
            out.append(s['id'])
    return out


def main():
    a = sys.argv[1:]
    only = set(a[a.index('--kinds') + 1].split(',')) if '--kinds' in a else None
    film = json.load(open(os.path.join(WORK, 'film.json'), encoding='utf-8'))
    r = subprocess.run(['node', 'packages/backends/own/tools/render-blocky.ts', os.path.join(WORK, 'film.json'), 'x.mp4', '--lib', LIB, '--check'],
                       cwd=ENGINE, capture_output=True, text=True, encoding='utf-8', errors='replace')
    out = r.stdout + r.stderr
    open(os.path.join(WORK, 'film-check.txt'), 'w', encoding='utf-8').write(out)
    items = parse(out)
    old = stale_scenes(film)
    if old:
        print(f"ВНИМАНИЕ: film.json собран не из нынешних планов сцен ({len(old)}): {' '.join(old)}. Проверка ниже говорит о старом "
              f"фильме: сначала python series/tools/film.py --size {film.get('width')}x{film.get('height')}")

    def where(n):
        for s in film['_scenes']:
            if s['shot0'] <= n <= s['shot1']:
                local = n - s['shot0'] + 1
                beat = s['beatOf'][local - 1] if s.get('beatOf') else None
                return {'scene': s['id'], 'shot': local, 'beat': beat}
        return None

    for it in items:
        it['at'] = [where(n) for n in it['shots']]
    json.dump(items, open(os.path.join(WORK, 'film-report.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    by = {}
    for it in items:
        by[(it['mode'], it['kind'])] = by.get((it['mode'], it['kind']), 0) + 1
    print('пропуски:', {k[1]: v for k, v in by.items() if k[0] == 'gap'})
    print('стандарт:', {k[1]: v for k, v in by.items() if k[0] == 'norm'})
    # the owner's open notes in the studio (studio/data/notes.json) on the scenes of the film: a film with them is not
    # finished (they are told here, film.py --finish refuses the master while they are open)
    notes = open_notes(film)
    print(f'заметки владельца и менеджера открыты: {len(notes)}')
    for n in notes:
        print(f"[note #{n['id']}]{' менеджер ' + str(n.get('by') or '') if n.get('author') == 'manager' else ''} {n.get('scene') or 'общая'} {n.get('time') or ''} план {n.get('shot') or ''}: {n['text'][:180]}")
    for it in items:
        if only and it['kind'] not in only:
            continue
        at = ' '.join(f"{w['scene']}#{w['shot']}(бит {w['beat']})" for w in it['at'] if w)
        print(f"[{it['mode']}] {at:28s} {it['text'][:190]}")


if __name__ == '__main__':
    main()
