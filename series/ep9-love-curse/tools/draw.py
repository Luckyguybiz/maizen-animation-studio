"""Several scenes of the film drawn by Blender inside ONE ticket of the shared queue (blender_film.py puts a ticket a
scene, and with long jobs of other sessions in between every scene would wait for the whole queue again).

  node studio/bin/gpu.mjs run --session love-curse-20261224 --label "..." --stage render --scene ep9-love-curse/c01-c10 -- \
      python series/ep9-love-curse/tools/draw.py c01-c10 [--redo]

Run it only through the queue. A scene whose video is newer than its plan and than the engine's film code is skipped.
Out: film-blender/<scene>.mp4 and .jpg, a line a scene in film-blender/render-log.jsonl.
"""
import hashlib
import json
import os
import subprocess
import sys
import time

FILM = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(FILM))
ENGINE = os.path.join(ROOT, 'blender-engine')
sys.path.insert(0, ENGINE)
from blender_film import pick, scenes_of  # noqa: E402


def main(a):
    out_dir = os.path.join(FILM, 'film-blender')
    os.makedirs(out_dir, exist_ok=True)
    code = max(os.path.getmtime(os.path.join(ENGINE, f)) for f in ('sancho_film.py', 'blender_plan.py'))
    bad = []
    for name in pick(scenes_of(FILM), a[0] if a and not a[0].startswith('--') else None):
        plan, out = os.path.join(FILM, 'scenes', name, 'plan.json'), os.path.join(out_dir, name + '.mp4')
        if '--redo' not in a and os.path.exists(out) and os.path.getmtime(out) > max(code, os.path.getmtime(plan)):
            print(name, 'drawn already', flush=True)
            continue
        sha = hashlib.sha256(open(plan, 'rb').read()).hexdigest()
        t0 = time.time()
        r = subprocess.run([sys.executable, os.path.join(ENGINE, 'blender_plan.py'), plan, '--lib', os.path.join(FILM, 'lib'),
                            '--samples', '4', '--fast', '1', '--out', out, '--sheet', os.path.join(out_dir, name + '.jpg')],
                           cwd=ROOT, capture_output=True, text=True, encoding='utf-8', errors='replace')
        said = lambda tag, d='{}': json.loads(next((l[len(tag) + 1:] for l in r.stdout.splitlines() if l.startswith(tag + ' ')), d))
        rec = {'scene': name, 'ok': r.returncode == 0, 'wall_s': round(time.time() - t0, 1), 'at': time.strftime('%Y-%m-%d %H:%M:%S'),
               'plan_sha': sha, 'times': said('TIMES'), 'scene_info': said('SCENE'), 'headroom': said('HEADROOM'),
               'lens_in_body': said('LENSBODY', '[]'), 'foreground': said('FOREGROUND')}
        if r.returncode:
            rec['error'] = (r.stdout + r.stderr)[-1500:]
            bad.append(name)
        with open(os.path.join(out_dir, 'render-log.jsonl'), 'a', encoding='utf-8') as log:
            log.write(json.dumps(rec, ensure_ascii=False) + '\n')
        print(name, 'ok' if r.returncode == 0 else 'FAILED', rec['wall_s'], 's', rec.get('error', '')[-300:], flush=True)
        if r.returncode == 28:      # no room on the disk: the next ones would fail the same way
            break
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
