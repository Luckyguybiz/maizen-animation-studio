#!/usr/bin/env python3
"""Compare restaged plans with the committed ones: shot totals and the time/speaker/text of every line.

    python series/tools/plan_same.py series/ep4-pandas/scenes/s45/plan.json [more plan.json ...]

Run it after every `stage.mjs` that follows a script edit (a director pass, a gesture, a camera). A staging change may
add, merge or re-cut shots, but it must not move a line or change the scene length: the voices are ordered on those.
Exit code 1 when a scene differs, 2 when a plan has no committed copy.
"""
import json
import subprocess
import sys


def info(plan):
    total = round(sum(s.get('dur', 0) for s in plan['shots']), 3)
    lines = [(round(l['t'], 2), l['who'], l['text']) for l in plan.get('lines', [])]
    return total, lines


def main(paths):
    code = 0
    for f in paths:
        new = json.load(open(f, encoding='utf-8'))
        r = subprocess.run(['git', 'show', 'HEAD:' + f.replace(chr(92), '/')], capture_output=True)
        if r.returncode:
            print(f, 'no committed copy')
            code = max(code, 2)
            continue
        old = json.loads(r.stdout.decode('utf-8'))
        a, la = info(old)
        b, lb = info(new)
        ok = abs(a - b) < 0.01 and la == lb
        if not ok:
            code = max(code, 1)
        print(f, f'{a} -> {b} s', f'shots {len(old["shots"])} -> {len(new["shots"])}', 'OK' if ok else 'DIFFERENT')
    return code


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
