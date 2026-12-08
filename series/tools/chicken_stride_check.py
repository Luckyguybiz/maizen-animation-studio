"""Does a creature of a plan (a chicken, a wolf, a panda, a turtle) walk by a swap of two poses? (the owner's «Куры лагают», 9 Dec 2026)

A creature of the game's model is a prop with one mesh a frame. A walk written as `chicken_step1`, `chicken_step2`, `chicken_step1` ...
every 0.2 s moves the legs 60 degrees at 5 Hz: the chicken twitches. The stagers (series/ep3-wolves/tools/stage.mjs,
series/ep9-love-curse/tools/stage.mjs) walk it now through eight poses of a stride (step1, qa, stand, qb, step2, qb, stand, qa), 20 a second;
a script that writes the `prop chicken_step1 ... to=` segments by hand (ep10 b19) must do the same.

  python series/tools/chicken_stride_check.py [series/ep9-love-curse ...]     (no argument: every film of the series)

Prints every shot where three or more segments in a row, each 0.1 s or longer, alternate step1 and step2 (or two frames of a creature
whose frames the library has no in-between of), and exits with 1 if there is one.
"""
import glob
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LONG = 0.1
RUN = 3


def frame(kind):
    return kind.rsplit('_', 1)[1] if kind.endswith(('_step1', '_step2')) else 'stand'


def scan(plan_path):
    plan = json.load(open(plan_path, encoding='utf-8'))
    out = []
    for i, s in enumerate(plan.get('shots', [])):
        segs = sorted((p for p in s.get('props', []) if str(p.get('kind', '')).endswith(('_step1', '_step2')) and 'to' in p),
                      key=lambda p: p.get('t0', 0))
        run = []
        for p in segs:
            f = frame(p['kind'])
            long = p.get('t1', 1e9) - p.get('t0', 0) >= LONG
            if long and f in ('step1', 'step2') and (not run or (run[-1] != f and abs(p.get('t0', 0) - last) < 1e-3)):
                run.append(f)
            else:
                if len(run) >= RUN:
                    out.append((i + 1, len(run)))
                run = [f] if long and f in ('step1', 'step2') else []
            last = p.get('t1', 0)
        if len(run) >= RUN:
            out.append((i + 1, len(run)))
    return out


def main(films):
    bad = 0
    for film in films:
        for pj in sorted(glob.glob(os.path.join(film, 'scenes', '*', 'plan.json'))):
            for shot, n in scan(pj):
                bad += 1
                print(f'{pj}: shot {shot}: {n} long segments swap step1 and step2')
    print('chickens walk by a swap of two poses:', bad, 'shot(s)')
    return 1 if bad else 0


if __name__ == '__main__':
    films = sys.argv[1:] or sorted(glob.glob(os.path.join(ROOT, 'series', 'ep*')))
    sys.exit(main(films))
