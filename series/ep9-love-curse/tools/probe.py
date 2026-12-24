"""One short ticket of the queue for several looks at the film: every line of probe.txt is a scene and its frames, read
when the ticket's turn comes, so the plans may go on changing while it waits.

    node studio/bin/gpu.mjs run --session "love-curse-20261224" --label "..." -- python series/ep9-love-curse/tools/probe.py [list]

A line: c15 every=20   or   c02 frames=1-60 size=960x540. The sheets go to .cache/probe/<scene>.jpg
"""
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
EP = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(EP))
OUT = os.path.join(ROOT, '.cache', 'probe')
os.makedirs(OUT, exist_ok=True)
env = dict(os.environ, BLENDER_WORK=os.path.join(ROOT, '.cache', 'blender'))
lst = sys.argv[1] if len(sys.argv) > 1 else os.path.join(OUT, 'probe.txt')
bad = 0
for line in open(lst, encoding='utf-8'):
    w = line.split('#')[0].split()
    if not w:
        continue
    o = dict(x.split('=', 1) for x in w[1:])
    cmd = [sys.executable, os.path.join(ROOT, 'blender-engine', 'blender_plan.py'), os.path.join(EP, 'scenes', w[0], 'plan.json'),
           '--lib', os.path.join(EP, 'lib'), '--size', o.get('size', '640x360'), '--sheet', os.path.join(OUT, f'{o.get("name", w[0])}.jpg')]
    cmd += ['--frames', o['frames'], '--out', os.path.join(OUT, f'{o.get("name", w[0])}.mp4')] if 'frames' in o else ['--every', o.get('every', '20')]
    t = time.time()
    r = subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True, text=True, encoding='utf-8', errors='replace')
    with open(os.path.join(OUT, f'{o.get("name", w[0])}.log'), 'w', encoding='utf-8') as f:
        f.write(r.stdout + '\n' + r.stderr)
    print(w[0], 'готово' if r.returncode == 0 else f'ОШИБКА {r.returncode}', f'{time.time() - t:.0f} с', flush=True)
    bad += r.returncode != 0
sys.exit(1 if bad else 0)
