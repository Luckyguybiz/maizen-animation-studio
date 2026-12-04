"""All the scenes of a film drawn by Blender in the order of the film, one GPU ticket a scene (other work of the queue
goes between them). A scene whose video is newer than its plan is skipped unless --redo.

  python blender-engine/blender_film.py series/ep10-vampire-city --session "Инженер студии" [--scenes b01,b05-b07] [--redo]
      [--samples 4] [--fast 1]

Out: <film>/film-blender/<scene>.mp4 and <scene>.jpg (a sheet of 24 frames); no sound (the coordinator lays the sound
of the scene's sancho video under it, the lengths are the same). A log line a scene: seconds and seconds a frame.
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import time

ENGINE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(ENGINE)
sys.path.insert(0, ENGINE)


def scenes_of(film):
    lst = os.path.join(film, 'scenes', 'film-list.txt')
    if os.path.exists(lst):
        names = re.findall(r'scenes/([^/]+)/[^/]+\.mp4', open(lst, encoding='utf-8').read())
        if names:
            return names
    return sorted(d for d in os.listdir(os.path.join(film, 'scenes')) if os.path.exists(os.path.join(film, 'scenes', d, 'plan.json')))


def pick(names, spec):
    if not spec:
        return names
    out = []
    for part in spec.split(','):
        if '-' in part:
            a, b = part.split('-')
            out += [n for n in names if a <= n <= b]
        else:
            out.append(part)
    return [n for n in names if n in out]


def main(a):
    film = os.path.abspath(a[0])
    opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    session = opt('--session', 'Инженер студии')
    out_dir = os.path.join(film, 'film-blender')
    os.makedirs(out_dir, exist_ok=True)
    log = open(os.path.join(out_dir, 'render-log.jsonl'), 'a', encoding='utf-8')
    for name in pick(scenes_of(film), opt('--scenes')):
        plan = os.path.join(film, 'scenes', name, 'plan.json')
        out = os.path.join(out_dir, f'{name}.mp4')
        if '--redo' not in a and os.path.exists(out) and os.path.getmtime(out) > os.path.getmtime(plan):
            print(name, 'готово раньше, план не новее: пропуск')
            continue
        t0 = time.time()
        # the plan the scene is drawn by, its sha256 into the log: the studio tells a plan changed after the film by its
        # content, not by the time of its file (lib/review.mjs planChanged; the coordinator, 4 Dec 2026: 28 plans of video
        # 4 touched to be drawn again with nothing changed)
        with open(plan, 'rb') as fh:
            plan_sha = hashlib.sha256(fh.read()).hexdigest()
        # --stage render: the film is production (an engineer's ticket on the default stage 'gpu' is an experiment and
        # waits until the queue has no production at all: 03.12 the light checks waited 45 min behind the sheets)
        cmd = ['node', os.path.join(ROOT, 'studio', 'bin', 'gpu.mjs'), 'run', '--session', session, '--label', f'blender {name}',
               '--stage', 'render', '--scene', f'{os.path.basename(film)}/{name}', '--',
               sys.executable, os.path.join(ENGINE, 'blender_plan.py'), plan, '--lib', os.path.join(film, 'lib'),
               '--samples', opt('--samples', '4'), '--fast', opt('--fast', '1'), '--out', out, '--sheet', os.path.join(out_dir, f'{name}.jpg')]
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding='utf-8', errors='replace')
        # (the disk is full: blender_plan did not start the scene, tmpwork.NO_ROOM; the next ones would fail the same
        # way, so the film stops here with the reason, and a run after the room is freed takes it from this scene)
        if r.returncode == 28 and 'МАЛО МЕСТА' in r.stderr + r.stdout:
            msg = next((l for l in (r.stderr + r.stdout).splitlines() if 'МАЛО МЕСТА' in l), 'МАЛО МЕСТА')
            log.write(json.dumps({'scene': name, 'ok': False, 'at': time.strftime('%Y-%m-%d %H:%M:%S'), 'error': msg}, ensure_ascii=False) + '\n')
            log.flush()
            print(name, 'ОСТАНОВЛЕН:', msg)
            sys.exit(28)
        times = next((l[6:] for l in r.stdout.splitlines() if l.startswith('TIMES ')), '{}')
        scene = next((l[6:] for l in r.stdout.splitlines() if l.startswith('SCENE ')), '{}')
        room = next((l[9:] for l in r.stdout.splitlines() if l.startswith('HEADROOM ')), '{}')
        lens = next((l[9:] for l in r.stdout.splitlines() if l.startswith('LENSBODY ')), '[]')
        front = next((l[11:] for l in r.stdout.splitlines() if l.startswith('FOREGROUND ')), '{}')
        hung = [json.loads(l[5:]) for l in r.stdout.splitlines() if l.startswith('HUNG ')]
        stuck = [json.loads(l[13:]) for l in r.stdout.splitlines() if l.startswith('STATES_STUCK ')]
        rec = {'scene': name, 'ok': r.returncode == 0, 'wall_s': round(time.time() - t0, 1), 'at': time.strftime('%Y-%m-%d %H:%M:%S'), 'plan_sha': plan_sha,
               'times': json.loads(times), 'scene_info': json.loads(scene), 'headroom': json.loads(room), 'lens_in_body': json.loads(lens), 'foreground': json.loads(front)}
        if hung:                     # Blender hung and was killed by blender_plan's watchman (причина «висел»)
            rec['hung'] = hung
            rec['reason'] = 'висел'
        if stuck:                    # the engine's step of the states did not exit (blender_plan.dump_states)
            rec['states_stuck'] = stuck
        if r.returncode != 0:
            rec['error'] = (r.stdout + r.stderr)[-1500:]
        # the drawn video looked at (frame_scan.py): one flat thing over the frame, what the checks on the plan missed
        # (video 3, 4 Dec 2026: s04, s12, s23, s45); told, not changed, outside the GPU ticket
        flat = []
        if r.returncode == 0:
            try:
                import frame_scan
                flat = frame_scan.scan(out, plan=plan)
            except Exception as e:  # noqa: BLE001
                flat = [{'error': str(e)[:200]}]
            # (the runs inside a shot the plan accepts go apart: a list in frame_scan stays a defect)
            rec['frame_scan'] = [f for f in flat if not f.get('why')]
            if any(f.get('why') for f in flat):
                rec['frame_scan_accepted'] = [f for f in flat if f.get('why')]
        log.write(json.dumps(rec, ensure_ascii=False) + '\n')
        log.flush()
        print(name, 'готово' if r.returncode == 0 else 'ОШИБКА', json.dumps(rec['times']))
        if flat and 'error' not in flat[0] and frame_scan.line(name, flat):
            print(frame_scan.line(name, flat))


if __name__ == '__main__':
    main(sys.argv[1:])
