"""Who stands with his back to everybody else in a shot (the owner, 25.11: «смотрят не в ту сторону, стоят спинами»): for
every shot of a part with two heroes or more, every hero who does not walk, does not lie and has no gaze of the shot is
flagged when the nearest of the others is more than `away` degrees off the way he faces (the engine's yaw 0 faces -z,
90 faces -x). A list to look at, not a rule: a hero may look at a thing, at the sea, at the lens.

    python facing-audit.py [part ...] [--away 100]
"""
import json
import math
import os
import sys

EP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
a = sys.argv[1:]
away = float(a[a.index('--away') + 1]) if '--away' in a else 100.0
parts = [x for x in a if x.startswith('part')] or ['part12', 'part2v', 'part3', 'part4', 'part4m', 'part5', 'part6', 'part7', 'part8', 'part8s', 'part8b', 'part9']
LIE = ('lying', 'sleep', 'sit_ground', 'fall')
for p in parts:
    plan = json.load(open(os.path.join(EP, 'scenes', p, 'plan.json'), encoding='utf-8'))
    for k, sh in enumerate(plan['shots'], 1):
        acts = sh['actors']
        if len(acts) < 2:
            continue
        g = sh.get('gaze') or {}
        for who, x in acts.items():
            if who in g.get('who', []) or any('walk' in e or 'move' in e for e in x.get('act', [])) or any(w in str(x.get('pose')) for w in LIE):
                continue
            px, pz, yaw = x['place'][:3]
            f = (-math.sin(math.radians(yaw)), -math.cos(math.radians(yaw)))
            best = None
            for o, y in acts.items():
                if o == who:
                    continue
                dx, dz = y['place'][0] - px, y['place'][1] - pz
                d = math.hypot(dx, dz)
                if d < 0.3 or d > 25:
                    continue
                ang = math.degrees(math.acos(max(-1, min(1, (dx * f[0] + dz * f[1]) / d))))
                if best is None or ang < best[0]:
                    best = (ang, o, d)
            if best and best[0] > away:
                print(f'{p} план {k}: {who} отвернулся от всех (ближе всех {best[1]}: {best[0]:.0f} градусов от взгляда, {best[2]:.1f} стада)')
