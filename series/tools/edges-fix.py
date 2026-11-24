"""Mends the joins of the scenes where nobody speaks for longer than the norm (2.5 s): a silent opening or closing
beat that has its own length (dur=) is made shorter, never below 1.8 s, so that the tail of one scene and the head of
the next stay within TARGET seconds together. Joins it cannot mend so (a beat without dur=, or one already at 1.8 s)
are printed for the author.

    python series/tools/edges-fix.py [--dry] [--target 2.3]      (after film.py: it reads render/film.json)
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from film import load, seconds_of  # noqa: E402

EP = os.path.join(os.path.dirname(HERE), 'episode1')
SCRIPT = os.path.join(EP, 'script')
a = sys.argv[1:]
TARGET = float(a[a.index('--target') + 1]) if '--target' in a else 2.3
DRY = '--dry' in a
MIN = 1.8


def blocks():
    """scene id -> (file, list of (line number, text) of its beat lines)"""
    out = {}
    for f in sorted(x for x in os.listdir(SCRIPT) if x.endswith('.txt')):
        cur = None
        for n, line in enumerate(open(os.path.join(SCRIPT, f), encoding='utf-8')):
            if line.startswith('==='):
                cur = line[3:].split('|')[0].strip()
                out[cur] = (f, [])
            elif cur and line.startswith('beat '):
                out[cur][1].append((n, line.rstrip('\n')))
    return out


def has_line(beat):
    return any(re.match(r'^\s*[A-Z0-9]+(@[\d.]+)?:', c) for c in beat.split('|')[1:])


def main():
    # the film plan (film.py) knows the voices of the hand-made scenes and the holds at the changes of the music
    film = load(os.path.join(EP, 'render', 'film.json'))
    rows = []
    for s in film['_scenes']:
        ls = [l for l in film['lines'] if s['t0'] - 1e-6 <= l['t'] < s['t1'] and l.get('voice') and os.path.exists(l['voice'])]
        total = s['t1'] - s['t0']
        if not ls:
            rows.append((s['item'], total, total))
            continue
        first = min(l['t'] for l in ls) - s['t0']
        last = max(l['t'] + (l.get('dur') or seconds_of(l['voice'])) for l in ls) - s['t0']
        rows.append((s['item'], first, max(0.0, total - last)))
    sc = blocks()
    edits = {}   # (file, line) -> new text
    left = []
    for (a_, _, tail), (b_, head, _) in zip(rows, rows[1:]):
        excess = tail + head - TARGET
        if excess <= 0:
            continue
        # the longer silent side first: the head of the next scene, then the tail of this one
        for side, scene, idx in (('начало', b_, 0), ('хвост', a_, -1)) if head >= tail else (('хвост', a_, -1), ('начало', b_, 0)):
            if excess <= 0 or scene.startswith('old:') or scene not in sc:
                continue
            f, beats = sc[scene]
            n, beat = beats[idx]
            m = re.search(r'\bdur=([\d.]+)', beat.split('|')[0])
            if not m or has_line(beat):
                continue
            dur = float(m.group(1))
            cut = min(excess, dur - MIN)
            if cut < 0.05:
                continue
            new = beat.replace(f'dur={m.group(1)}', f'dur={dur - cut:.1f}', 1)
            edits[(f, n)] = new
            beats[idx] = (n, new)
            excess -= cut
            print(f'{scene} {side}: dur {dur} -> {dur - cut:.1f}')
        if excess > 0.05:
            left.append(f'{a_} -> {b_}: осталось {excess + TARGET:.1f} с без голоса (хвост {tail:.1f}, начало {head:.1f})')
    if not DRY:
        by = {}
        for (f, n), t in edits.items():
            by.setdefault(f, {})[n] = t
        for f, ch in by.items():
            p = os.path.join(SCRIPT, f)
            lines = open(p, encoding='utf-8').read().split('\n')
            for n, t in ch.items():
                lines[n] = t
            open(p, 'w', encoding='utf-8').write('\n'.join(lines))
    print(f'правок {len(edits)}{" (не записаны)" if DRY else ""}')
    for x in left:
        print('  ', x)


if __name__ == '__main__':
    main()
