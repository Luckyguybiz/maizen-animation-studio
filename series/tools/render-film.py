"""The film of episode 1 drawn by the engine from render/film.json, piece by piece through the studio's GPU queue: every
piece (about two minutes of the film) is a job of its own in the queue, so the other sessions' jobs go between them;
the engine keeps every drawn shot in its cache (sancho-engine/.cache/segments, the key by what the shot shows), so the
last run over the whole film only joins the shots, lays the words over them and mixes the sound (-14 LUFS).

    python series/tools/render-film.py [--piece 3600] [--only 3] [--final-only] [--quality final|draft]
        ->  series/episode1/render/film-4k.mp4 (the whole), render/pieces/piece-NN.mp4 (the pieces, to look at)

--quality draft draws the drafts of the engine (NVENC cq 21, the standard not asked); final (the default) asks the
standard and refuses a plan with misses (render-blocky --final).
"""
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SERIES = os.path.dirname(HERE)
ROOT = os.path.dirname(SERIES)
ENGINE = os.path.join(ROOT, 'sancho-engine')
WORK = os.path.join(SERIES, 'episode1', 'render')
LIB = os.path.join(SERIES, 'tests', 'town', 'lib')
SESSION = 'Minecraft Maizen видео генератор'


def log(*a):
    print(time.strftime('%H:%M:%S'), *a, flush=True)


def job(label, args, need=3):
    cmd = ['node', os.path.join(ROOT, 'studio', 'bin', 'gpu.mjs'), 'run', '--session', SESSION, '--label', label,
           '--stage', 'render', '--scene', 'episode1', '--need-vram', str(need), '--',
           'node', 'packages/backends/own/tools/render-blocky.ts', *args]
    t = time.time()
    r = subprocess.run(cmd, cwd=ENGINE, capture_output=True, text=True, encoding='utf-8', errors='replace')
    out = r.stdout + r.stderr
    return r.returncode, out, time.time() - t


def main():
    a = sys.argv[1:]
    piece = float(a[a.index('--piece') + 1]) if '--piece' in a else 3600
    only = int(a[a.index('--only') + 1]) if '--only' in a else None
    quality = a[a.index('--quality') + 1] if '--quality' in a else 'final'
    flag = ['--final'] if quality == 'final' else []
    # the background blur of the reference look at half (the owner: «слишком размыто, размытие фона слабее»)
    flag += ['--tune', json.dumps({'dof': 1})]
    plan = os.path.join(WORK, 'film.json')
    film = json.load(open(plan, encoding='utf-8'))
    fps = film['fps']
    # pieces of whole shots, about `piece` frames each
    pieces, start, frames = [], 1, 0
    for i, s in enumerate(film['shots'], 1):
        frames += round(s['dur'] * fps)
        if frames >= piece or i == len(film['shots']):
            pieces.append((start, i, frames))
            start, frames = i + 1, 0
    os.makedirs(os.path.join(WORK, 'pieces'), exist_ok=True)
    log(f'фильм {film["width"]}x{film["height"]}, {len(film["shots"])} планов, кусков {len(pieces)}, качество {quality}')
    if '--final-only' not in a:
        for k, (s0, s1, n) in enumerate(pieces, 1):
            if only and k != only:
                continue
            out = os.path.join(WORK, 'pieces', f'piece-{k:02d}.mp4')
            for attempt in range(3):
                code, said, sec = job(f'рендер фильма эпизода 1: кусок {k} из {len(pieces)} (планы {s0}-{s1})', [plan, out, '--lib', LIB, *flag, '--shots', f'{s0}-{s1}'])
                # a file of the cache held for a moment by another program (an antivirus scan): the piece again, its
                # drawn shots stay in the cache
                if code == 0 or not any(x in said for x in ('EPERM', 'EBUSY', 'EACCES')):
                    break
                log(f'кусок {k}: файл кэша занят другой программой, ещё раз ({attempt + 2})')
                time.sleep(20)
            open(out.replace('.mp4', '.log'), 'w', encoding='utf-8').write(said)
            ok = code == 0 and os.path.exists(out)
            log(f'кусок {k}/{len(pieces)} планы {s0}-{s1}, {n} кадров: {"готово" if ok else f"ОШИБКА {code}"} за {sec / 60:.1f} мин ({n / max(sec, 1):.1f} к/с)')
            if not ok:
                log(said[-1500:])
                sys.exit(1)
    if only:
        return
    out = os.path.join(WORK, 'film-4k.mp4')
    for attempt in range(3):
        code, said, sec = job('рендер фильма эпизода 1: весь фильм (сборка из кэша, звук)', [plan, out, '--lib', LIB, *flag], need=2)
        if code == 0 or not any(x in said for x in ('EPERM', 'EBUSY', 'EACCES')):
            break
        log(f'весь фильм: файл кэша занят другой программой, ещё раз ({attempt + 2})')
        time.sleep(20)
    open(os.path.join(WORK, 'film-4k.log'), 'w', encoding='utf-8').write(said)
    ok = code == 0 and os.path.exists(out)
    log(f'весь фильм: {"готово" if ok else f"ОШИБКА {code}"} за {sec / 60:.1f} мин')
    if not ok:
        log(said[-2500:])
        sys.exit(1)
    i = said.find('{')
    log(said[i:i + 900] if i >= 0 else said[-900:])


if __name__ == '__main__':
    main()
