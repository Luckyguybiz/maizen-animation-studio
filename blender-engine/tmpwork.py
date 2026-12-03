"""The temporary folders of the Blender pass and its checks (blender_plan.py, headroom.py, blender_film.py).

4 Dec 2026, 03:26: the disk E: came to 0 bytes in the night render and Blender of video 6 m13 fell with OSError 28
(No space left on device). headroom.py left a folder of states for every scene it checked (926 folders, 5.8 GB in
E:/maizen-tmp/headroom), and a scene that fell left its frames in E:/maizen-tmp/blender/<scene>. Now:

- every run removes its own folder after success and after an error (try/finally);
- `sweep` removes what a run killed from outside left (a crash runs no finally): folders older than SWEEP_HOURS;
- `need_room` stops a render or a check before it starts when the disk has less than MIN_FREE_GB (5 GB) free, with
  a plain message and the exit code NO_ROOM (28, the errno of a full disk), instead of a fall in the middle of a scene.
"""
import os
import shutil
import sys
import time

MIN_FREE_GB = float(os.environ.get('MIN_FREE_GB', '5'))
SWEEP_HOURS = float(os.environ.get('SWEEP_HOURS', '6'))
NO_ROOM = 28


def free_gb(path):
    """the free room of the disk a path is on (the nearest folder that exists), GB"""
    p = os.path.abspath(path)
    while not os.path.exists(p) and os.path.dirname(p) != p:
        p = os.path.dirname(p)
    return shutil.disk_usage(p).free / 2 ** 30


def need_room(paths, what):
    """stop with NO_ROOM when a disk of these paths has less than MIN_FREE_GB free"""
    for p in paths:
        if not p:
            continue
        f = free_gb(p)
        if f < MIN_FREE_GB:
            drive = os.path.splitdrive(os.path.abspath(p))[0] or p
            print(f'МАЛО МЕСТА: на диске {drive} свободно {f:.1f} ГБ, нужно не меньше {MIN_FREE_GB:g} ГБ; {what} не начат. '
                  f'Освободи место (E:/maizen-tmp) и запусти снова', file=sys.stderr, flush=True)
            sys.exit(NO_ROOM)


def sweep(folder, hours=SWEEP_HOURS):
    """remove the entries of a work folder older than `hours` (left by runs killed from outside); returns how many"""
    if not os.path.isdir(folder):
        return 0
    old, n = time.time() - hours * 3600, 0
    for e in os.scandir(folder):
        try:
            if e.stat().st_mtime < old:
                shutil.rmtree(e.path, ignore_errors=True) if e.is_dir() else os.remove(e.path)
                n += 1
        except OSError:
            pass
    return n


def remove(*paths):
    for p in paths:
        if os.path.isdir(p):
            shutil.rmtree(p, ignore_errors=True)
        elif os.path.exists(p):
            try:
                os.remove(p)
            except OSError:
                pass
