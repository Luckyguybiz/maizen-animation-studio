"""Where a part of the second video is silent longer than the standard lets (2.5 s): its shots with their actors and
lines, the silent stretches marked, to write the lines that fill them (extra_lines.py).

    python silences.py part5
"""
import json
import os
import sys

EP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for pid in sys.argv[1:]:
    plan = json.load(open(os.path.join(EP, 'scenes', pid, 'plan.json'), encoding='utf-8'))
    lines = sorted(plan['lines'], key=lambda l: l['t'])
    total = sum(s['dur'] for s in plan['shots'])
    words = sum(len(l['text'].split()) for l in lines)
    iv = []
    for l in lines:
        a, b = l['t'], l['t'] + l['dur']
        if iv and a <= iv[-1][1] + 0.05:
            iv[-1][1] = max(iv[-1][1], b)
        else:
            iv.append([a, b])
    cover = sum(b - a for a, b in iv)
    print(f'== {pid}: {total:.1f} s, words {words} ({words / total * 60:.0f}/min, need {70 * total / 60:.0f}), speech {cover / total:.0%}')
    t = 0.0
    for k, s in enumerate(plan['shots'], 1):
        inside = [l for l in lines if t - 1e-6 <= l['t'] < t + s['dur']]
        acts = ','.join(s['actors'])
        print(f"{k:3d} {t:6.1f} {s['dur']:4.1f}  on={s['cam'].get('on', '')} [{acts}]")
        for l in inside:
            print(f"        {l['t'] - t:4.1f} +{l['dur']:.1f} {l['who']}: {l['text']}")
        t += s['dur']
    prev = 0.0
    for a, b in iv + [[total, total]]:
        if a - prev > 2.5:
            print(f'   SILENCE {prev:.1f}..{a:.1f} ({a - prev:.1f} s)')
        prev = max(prev, b)
