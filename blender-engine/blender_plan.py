"""A sancho plan drawn by Blender, in one command (run it through the GPU queue):

  node studio/bin/gpu.mjs run --session "..." --label "blender b01" -- \\
    python blender-engine/blender_plan.py series/ep10-vampire-city/scenes/b01/plan.json --lib series/ep10-vampire-city/lib \\
      [--out series/ep10-vampire-city/scenes/b01/b01-blender.mp4] [--frames 1-120 | --every 15] [--sheet sheet.jpg]
      [--samples 4] [--fast 1] [--size 1280x720] [--keep: leave the frames]

1. the engine tells every frame as data (render-blocky.ts --cache-plan --dump-states, a second or two);
2. the bodies of the library are boxed as the engine boxes them (sancho_bodies.ts, kept by the library's characters);
3. Blender plays the states back in the zone of the library under the noon or a bright night (sancho_film.py) and
   draws the frames; 4. ffmpeg joins them (no sound: the sound of a scene is its sancho video's, the lengths are the same).
The frames go to E:/maizen-tmp/blender/<plan id> unless BLENDER_WORK says another folder.
"""
import glob
import json
import os
import shutil
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tmpwork  # noqa: E402

ENGINE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(ENGINE)
SANCHO = os.path.join(ROOT, 'sancho-engine')
BLENDER = os.environ.get('BLENDER_EXE', r'D:\Codex-Video-Production\tools\blender-4.5.9-windows-x64\blender.exe')
WORK = os.environ.get('BLENDER_WORK', 'E:/maizen-tmp/blender')
# the watchman of a Blender that hangs (video 8 v03b, night of 4 Dec 2026: frames of 3.7 s instead of 0.3, then no
# frame at all from frame 770 of 1365; 52 minutes of the queue were lost until the coordinator killed it by hand):
# no new frame for HANG_S seconds (HANG_FIRST_S before the first one, the scene's build) -> Blender is killed and drawn
# once more from the frame it stopped at (the frames drawn stay); a second hang fails the scene with the reason
HANG_S = float(os.environ.get('BLENDER_HANG_S', '180'))
HANG_FIRST_S = float(os.environ.get('BLENDER_HANG_FIRST_S', '900'))


def opt(a, k, d=None):
    return a[a.index(k) + 1] if k in a else d


def main(a):
    plan = os.path.abspath(a[0])
    lib = os.path.abspath(opt(a, '--lib'))
    pid = json.load(open(plan, encoding='utf-8'))['id']
    # (the disk E: full at 03:26 of 4 Dec 2026 felled video 6 m13 in the middle: tmpwork.py) what runs of this plan
    # killed from outside left, then the room, then this run's folder, removed after success and after an error
    tmpwork.sweep(os.path.join(WORK, pid))
    tmpwork.need_room([WORK, opt(a, '--out'), opt(a, '--sheet')], f'рендер {pid}')
    # a folder of this run alone: two runs of one plan (a sheet of the animator, a video of the film) never share frames
    work = os.path.join(WORK, pid, time.strftime('%H%M%S') + f'-{os.getpid()}')
    ok = False
    try:
        run(a, plan, lib, work)
        ok = True
    finally:
        if '--keep' not in a:
            # (after an error the log of Blender stays, a few KB, for the reason; the frames and states go)
            tmpwork.remove(work) if ok else tmpwork.remove(os.path.join(work, 'frames'), os.path.join(work, 'frames-2'), os.path.join(work, 'states'),
                                                           os.path.join(work, 'none.mp4'))
            for d in (work, os.path.dirname(work)):  # (and the folders left empty: a run with no log, a plan with no run)
                try:
                    os.rmdir(d)
                except OSError:
                    pass


def run(a, plan, lib, work):
    states, frames = os.path.join(work, 'states'), os.path.join(work, 'frames')
    for d in (states, frames):
        os.makedirs(d, exist_ok=True)
    t0 = time.time()
    # 1. the states
    size = opt(a, '--size', '1280x720')
    dump_states(['node', '--no-warnings', 'packages/backends/own/tools/render-blocky.ts', plan, os.path.join(work, 'none.mp4'),
                 '--lib', lib, '--cache-plan', '--dump-states', states, '--size', size], plan, states)
    t1 = time.time()
    # the room over the crown (headroom.py, 3 Dec 2026): the frames whose crown the lens cuts, before Blender turns
    # the look up and after; a sheet shows the same counts
    sys.path.insert(0, ENGINE)
    import headroom
    headroom.use_lib(lib)                   # what the heroes wear on their heads: a cap, a crown (video 6 m13)
    S = headroom.read_states(states)
    # the lens inside a body or at it (video 9 c07, 3 Dec 2026): told before Blender draws a frame
    print('LENSBODY', json.dumps(headroom.lens_in_body(S), ensure_ascii=False))
    n0, c0, s0, p0 = headroom.count(S)
    turned = headroom.fix(S)
    n1, c1, s1, _ = headroom.count(S)
    print('HEADROOM', json.dumps({'close_frames': n0, 'cut': c0, 'short': s0, 'cut_after': c1, 'short_after': s1,
                                  'passes': p0, 'turned_deg': turned}, ensure_ascii=False))
    # what hides the hero after the turn (video 3 s44, 4 Dec 2026: a wolf of cells over two thirds of the frame, Dad's
    # crown cut beside the baby): told, not changed
    # (the blocks of the world at the lens, 4 Dec 2026: told only; a fault of this check never stops a render)
    try:
        world = headroom.world_front(S)
    except Exception as e:  # noqa: BLE001
        world = [{'error': str(e)[:200]}]
    # (the hero's head hidden, the hero looking down, 4 Dec 2026: video 4 s14 the trap box, s18 the birdcage); the runs
    # the plan accepts (`hidden DAD@3` in its accept) go apart, as accepted, not as defects
    try:
        headroom.use_plan(plan)
        hidden, hidden_ok = headroom.split_accepted(headroom.hero_hidden(S), 'hidden')
        down, down_ok = headroom.split_accepted(headroom.head_down(S), 'down')
        absent, absent_ok = headroom.split_accepted(headroom.hero_absent(S), 'absent')
    except Exception as e:  # noqa: BLE001
        hidden, down, absent, hidden_ok, down_ok, absent_ok = [{'error': str(e)[:200]}], [], [], [], [], []
    print('FOREGROUND', json.dumps({'front': headroom.foreground(S), 'others_cut': headroom.others_cut(S),
                                    'world': world, 'hidden': hidden, 'down': down, 'absent': absent,
                                    'accepted': hidden_ok + down_ok + absent_ok},
                                   ensure_ascii=False))
    del S
    # 2. the bodies (kept while the characters of the library stay as they are)
    chars = sorted(glob.glob(os.path.join(lib, 'characters', '*.json')))
    stamp = str(sum(int(os.stat(f).st_mtime) + os.stat(f).st_size for f in chars))
    bodies = os.path.join(WORK, f'bodies-{os.path.basename(os.path.dirname(lib))}-{stamp}.json')
    if not os.path.exists(bodies):
        subprocess.run(['node', '--no-warnings', os.path.join(ENGINE, 'sancho_bodies.ts'), lib, bodies], check=True)
    # 3. Blender
    w, h = size.split('x')
    env = dict(os.environ, WIDTH=w, HEIGHT=h, SAMPLES=opt(a, '--samples', os.environ.get('SAMPLES', '4')),
               FAST=opt(a, '--fast', os.environ.get('FAST', '1')))
    sel = []
    if '--frames' in a:
        x, y = opt(a, '--frames').split('-')
        sel = ['--frames', f'{x}-{y}']
    elif '--every' in a:
        sel = ['--every', opt(a, '--every')]
    cmd = [BLENDER, '-b', '--factory-startup', '-P', os.path.join(ENGINE, 'film_blender.py'), '--',
           states, bodies, lib, os.path.join(WORK, 'cache'), frames] + sel
    log = os.path.join(work, 'blender.log')
    hung = []
    for attempt in (1, 2):
        code, text = watched(cmd, env, frames, log, attempt)
        for line in text.splitlines():
            if line.startswith(('SCENE', 'TIMING', 'Traceback', 'Error', 'NO BODY', 'MIXED_LIGHT')) or 'Error' in line[:40]:
                print(line)
        if code != 'hung':
            break
        hung.append(len(glob.glob(os.path.join(frames, 'f_*.png'))))
        print('HUNG', json.dumps({'attempt': attempt, 'frames_done': hung[-1], 'after_s': HANG_S}), flush=True)
        # (the frame Blender was writing may be cut: it goes, and the next run draws the rest only)
        new = drop_cut(frames)
        if new != frames:
            cmd = [new if x == frames else x for x in cmd]
            frames = new
        env = dict(env, KEEP_FRAMES='1')
    if hung and code == 'hung':
        sys.exit(f'blender висел дважды (кадров {hung}), see {log}')
    if code != 0:
        sys.exit(f'blender failed ({code}), see {log}')
    t2 = time.time()
    n = len(glob.glob(os.path.join(frames, 'f_*.png')))
    # 4. the video or the sheet
    out = opt(a, '--out')
    if out and not sel:
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '30', '-start_number', '1', '-i', os.path.join(frames, 'f_%04d.png'),
                        '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', '-preset', 'medium', out], check=True)
        print('written', out)
    sheet = opt(a, '--sheet')
    if sheet:
        make_sheet(sorted(glob.glob(os.path.join(frames, 'f_*.png'))), sheet)
        print('sheet', sheet)
    if '--keep' not in a:                    # the frames are in the video and the sheet now (a scene is ~150 MB of PNG)
        shutil.rmtree(frames, ignore_errors=True)
        shutil.rmtree(states, ignore_errors=True)
    print('TIMES', json.dumps({'states_s': round(t1 - t0, 1), 'blender_s': round(t2 - t1, 1), 'frames': n,
                               's_per_frame': round((t2 - t1) / max(n, 1), 2)}))


# the step of the states (video 3 s28, 4 Dec 2026, 08:12: the 14 shot files were written in a second and the engine did
# not exit for 6 minutes, 2 s of processor; the queue stood until the coordinator killed it; video 8 v06b and video 6
# m04 waited 90-100 s there): the shots written and still for STATES_STILL_S, the engine gets STATES_GRACE_S more to
# exit and is killed then (what it does after the states, the sound's key, is not used here); nothing whole in
# STATES_MAX_S: killed and run once more
STATES_STILL_S, STATES_GRACE_S, STATES_MAX_S = 5.0, 20.0, 300.0


def kill_tree(p):
    if os.name == 'nt':
        subprocess.run(['taskkill', '/PID', str(p.pid), '/T', '/F'], capture_output=True)
    p.kill()
    p.wait()


def dump_states(cmd, plan, states):
    with open(plan, encoding='utf-8') as fh:
        want = len(json.load(fh).get('shots') or [])
    for attempt in (1, 2):
        for f in glob.glob(os.path.join(states, 'shot-*.jsonl')):
            os.remove(f)
        p = subprocess.Popen(cmd, cwd=SANCHO, stdout=subprocess.DEVNULL)
        t0, sig, still = time.time(), None, None
        while p.poll() is None:
            time.sleep(1)
            files = glob.glob(os.path.join(states, 'shot-*.jsonl'))
            now = (len(files), sum(os.path.getsize(f) for f in files))
            if want and now[0] >= want:
                if now != sig:
                    sig, still = now, time.time()
                elif time.time() - still > STATES_STILL_S + STATES_GRACE_S:
                    kill_tree(p)
                    print('STATES_STUCK', json.dumps({'attempt': attempt, 'shots': now[0], 'after_s': round(time.time() - t0, 1),
                                                      'kept': True}), flush=True)
                    return
            if time.time() - t0 > STATES_MAX_S:
                kill_tree(p)
                print('STATES_STUCK', json.dumps({'attempt': attempt, 'shots': now[0], 'after_s': round(time.time() - t0, 1),
                                                  'kept': False}), flush=True)
                break
        else:
            if p.returncode == 0:
                return
            raise subprocess.CalledProcessError(p.returncode, cmd)
    sys.exit('состояния движка не записались дважды (висел шаг состояний)')


def drop_cut(frames, wait_s=30):
    """remove the newest frame (the one a killed Blender was writing); the folder the next run draws into. The file
    may stay locked a while after the kill (video 6 m07, 4 Dec 2026: WinError 32 on f_0306.png felled the scene): the
    removal is tried for wait_s seconds; still locked, the drawn frames but that one are linked into a new folder"""
    done = sorted(glob.glob(os.path.join(frames, 'f_*.png')), key=os.path.getmtime)
    if not done:
        return frames
    t0 = time.time()
    while True:
        try:
            os.remove(done[-1])
            return frames
        except FileNotFoundError:
            return frames
        except PermissionError:
            if time.time() - t0 > wait_s:
                break
            time.sleep(1)
    new = frames + '-2'
    os.makedirs(new, exist_ok=True)
    for f in done[:-1]:
        dst = os.path.join(new, os.path.basename(f))
        try:
            os.link(f, dst)
        except OSError:
            shutil.copy2(f, dst)
    print('CUT_LOCKED', json.dumps({'frame': os.path.basename(done[-1]), 'moved_to': new}), flush=True)
    return new


def watched(cmd, env, frames, log, attempt):
    """run Blender with its output in the log; (exit code | 'hung', the output). 'hung': no new frame for HANG_S
    seconds (HANG_FIRST_S before the first frame of this run), Blender and its children are killed"""
    with open(log, 'a' if attempt > 1 else 'w', encoding='utf-8', errors='replace') as fh:
        fh.write(f'--- run {attempt}\n')
        fh.flush()
        p = subprocess.Popen(cmd, env=env, stdout=fh, stderr=subprocess.STDOUT)
        n0 = len(glob.glob(os.path.join(frames, 'f_*.png')))
        seen, since = n0, time.time()
        while p.poll() is None:
            time.sleep(5)
            n = len(glob.glob(os.path.join(frames, 'f_*.png')))
            if n != seen:
                seen, since = n, time.time()
            elif time.time() - since > (HANG_S if seen > n0 else HANG_FIRST_S):
                if os.name == 'nt':
                    subprocess.run(['taskkill', '/PID', str(p.pid), '/T', '/F'], capture_output=True)
                p.kill()
                p.wait()
                fh.write(f'--- killed: no new frame for {time.time() - since:.0f} s after frame {seen}\n')
                break
    with open(log, encoding='utf-8', errors='replace') as fh:
        text = fh.read().split(f'--- run {attempt}\n')[-1]
    return ('hung' if '--- killed:' in text else p.returncode), text


def make_sheet(files, out, cols=4, tile=480):
    from PIL import Image, ImageDraw
    if len(files) > 24:
        step = len(files) / 24
        files = [files[int(i * step)] for i in range(24)]
    th = tile * 9 // 16
    rows = (len(files) + cols - 1) // cols
    S = Image.new('RGB', (cols * tile, rows * th), 'black')
    for i, f in enumerate(files):
        im = Image.open(f).convert('RGB').resize((tile, th))
        ImageDraw.Draw(im).text((6, 4), os.path.basename(f), fill=(255, 255, 0))
        S.paste(im, ((i % cols) * tile, (i // cols) * th))
    S.save(out, quality=85)


if __name__ == '__main__':
    main(sys.argv[1:])
