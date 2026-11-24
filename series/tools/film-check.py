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


def main():
    a = sys.argv[1:]
    only = set(a[a.index('--kinds') + 1].split(',')) if '--kinds' in a else None
    film = json.load(open(os.path.join(WORK, 'film.json'), encoding='utf-8'))
    r = subprocess.run(['node', 'packages/backends/own/tools/render-blocky.ts', os.path.join(WORK, 'film.json'), 'x.mp4', '--lib', LIB, '--check'],
                       cwd=ENGINE, capture_output=True, text=True, encoding='utf-8', errors='replace')
    out = r.stdout + r.stderr
    open(os.path.join(WORK, 'film-check.txt'), 'w', encoding='utf-8').write(out)
    items = parse(out)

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
    for it in items:
        if only and it['kind'] not in only:
            continue
        at = ' '.join(f"{w['scene']}#{w['shot']}(бит {w['beat']})" for w in it['at'] if w)
        print(f"[{it['mode']}] {at:28s} {it['text'][:190]}")


if __name__ == '__main__':
    main()
