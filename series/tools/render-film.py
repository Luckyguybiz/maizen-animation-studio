"""The film of episode 1 drawn by the engine from render/film.json, piece by piece through the studio's GPU queue: every
piece (about two minutes of the film) is a job of its own in the queue, so the other sessions' jobs go between them;
the engine keeps every drawn shot in its cache (sancho-engine/.cache/segments, the key by what the shot shows), so the
last run over the whole film only joins the shots, lays the words over them and mixes the sound (-14 LUFS).

    python series/tools/render-film.py [--quality draft|final] [--size 1280x720] [--fps 30] [--piece 3600] [--only 3] [--final-only]
        draft (the default) ->  render/film-draft.mp4 in 1280x720, render/pieces-draft/piece-NN.mp4
        final               ->  render/film-4k.mp4 in the plan's size, render/pieces/piece-NN.mp4
        final --only K      ->  render/pieces/piece-KK.mp4 alone, as soon as all the scenes of piece K are approved and
                                have their takes (the piece's gate, studio/bin/review.mjs gate --for piece: the engineer
                                list of 26.11.2026, item 12, the coordinator's word); the whole final keeps the film's gate

The order of the studio (studio/lib/review.mjs): a draft first, the owner watches it in the studio (the tab «Эпизод»)
and approves it or writes notes, only then the 4K. --quality final asks `node studio/bin/review.mjs gate` and does not
start while the owner has not approved the draft of this very film.json (a plan changed after the approval needs a new
draft: only its changed shots are drawn again, the rest come from the cache).

draft: the engine's drafts (NVENC, the standard told, not asked) of a copy of film.json in 1280x720 (render/film-draft.json;
--size and --fps draw another draft, the default is the same; the measures of 25.11.2026 found 854x480 no faster for this
film: the renderer's pages are bound by the processor, not by pixels). A piece of the draft is not queued again when it is
the very video this run would make: render-blocky --cache-plan (no video card) lays the piece against the cache, and its
signature (the keys of all its segments, the key of its sound, its frames) is the one written beside piece-NN.mp4 when it
was drawn (piece-NN.sig.json), with nothing left to draw. A piece whose shots moved (a scene put in before it) or whose
sound changed is made again (from the cache where its segments are there). The final is drawn as before;
render/film-draft.src keeps the print of what it shows (film_print.py: the plan, tune.json, the library, the voices),
render/film-draft.shown.json the plan it was drawn from. final draws render/film-final.json, the approved bytes. final asks the standard and refuses a plan with
misses (render-blocky --final).
"""
from film_print import film_print
import hashlib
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
DRAFT = (1280, 720)


def gate(print_):
    return subprocess.run(['node', os.path.join(ROOT, 'studio', 'bin', 'review.mjs'), 'gate', '--ep', 'episode1', '--print', print_],
                          capture_output=True, text=True, encoding='utf-8', errors='replace')


def piece_gate(scenes):
    # the gate of one piece's final: its scenes approved (with notes too, fitted by their takes) and every line voiced
    return subprocess.run(['node', os.path.join(ROOT, 'studio', 'bin', 'review.mjs'), 'gate', '--ep', 'episode1', '--for', 'piece', '--scenes', ','.join(scenes)],
                          capture_output=True, text=True, encoding='utf-8', errors='replace', creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))


def log(*a):
    print(time.strftime('%H:%M:%S'), *a, flush=True)


def job(label, args, need=3, stage='draft'):
    cmd = ['node', os.path.join(ROOT, 'studio', 'bin', 'gpu.mjs'), 'run', '--session', SESSION, '--label', label,
           '--stage', stage, '--scene', 'episode1', '--need-vram', str(need), '--',
           'node', 'packages/backends/own/tools/render-blocky.ts', *args]
    t = time.time()
    r = subprocess.run(cmd, cwd=ENGINE, capture_output=True, text=True, encoding='utf-8', errors='replace')
    out = r.stdout + r.stderr
    return r.returncode, out, time.time() - t


def cache_plan(args):
    """what a run of render-blocky would draw and take from the cache, without the video card: the report of --cache-plan
    --keys, or None (an engine that does not know the key would take it for nothing and draw the video outside the
    queue, so it is not asked)"""
    tool = os.path.join(ENGINE, 'packages', 'backends', 'own', 'tools', 'render-blocky.ts')
    if "'--cache-plan'" not in open(tool, encoding='utf-8').read():
        return None
    try:
        r = subprocess.run(['node', 'packages/backends/own/tools/render-blocky.ts', *args, '--cache-plan', '--keys'], cwd=ENGINE,
                           capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=900,
                           creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))   # (no console window on the owner's screen)
        return json.loads(r.stdout[r.stdout.index('{'):r.stdout.rindex('}') + 1]) if r.returncode == 0 else None
    except Exception:
        return None


def signature(laid):
    """what makes a piece's video: the keys of its segments (states, library, renderer, size, words), the key of its sound
    and its frames in the film"""
    if not laid or not laid.get('keys'):
        return None
    body = json.dumps({'keys': laid['keys'], 'sound': laid.get('sound'), 'from': laid.get('from'), 'to': laid.get('to'), 'size': laid.get('size'), 'fps': laid.get('fps')}, sort_keys=True)
    return hashlib.sha256(body.encode('utf-8')).hexdigest()[:24]


def main():
    a = sys.argv[1:]
    piece = float(a[a.index('--piece') + 1]) if '--piece' in a else 3600
    only = int(a[a.index('--only') + 1]) if '--only' in a else None
    quality = a[a.index('--quality') + 1] if '--quality' in a else 'draft'
    if quality not in ('draft', 'final'):
        sys.exit('--quality draft или final')
    flag = ['--final'] if quality == 'final' else []
    # the look constants of the film (render/tune.json, part of the print the owner approves): the background blur of
    # the reference look at half (the owner: «слишком размыто, размытие фона слабее»)
    tune_file = os.path.join(WORK, 'tune.json')
    if os.path.exists(tune_file):
        flag += ['--tune', json.dumps(json.load(open(tune_file, encoding='utf-8')))]
    plan = os.path.join(WORK, 'film.json')
    raw = open(plan, 'rb').read()
    # the print of what the film shows (the plan, tune.json, the library, the voices and sounds it names)
    print_ = film_print(raw, WORK, LIB)
    film = json.loads(raw.decode('utf-8'))
    # the final of one piece (--only K): its own gate below, once the pieces are known; the whole final keeps the film's
    piece_final = quality == 'final' and only is not None
    if quality == 'final':
        if not piece_final:
            # the owner's approval of the draft of this very print (studio/bin/review.mjs gate: code 6 = not approved)
            g = gate(print_)
            if g.returncode != 0:
                log((g.stdout + g.stderr).strip())
                sys.exit(6)
            log(g.stdout.strip())
        # the approved bytes are drawn, whatever film.json becomes during the hours of the final (a piece's final has a
        # snapshot of its own, written once its gate passes: two pieces queued at once never draw each other's plan)
        plan = os.path.join(WORK, f'film-final-piece-{only:02d}.json' if piece_final else 'film-final.json')
        if not piece_final:
            open(plan, 'wb').write(raw)
        pieces_dir, whole = os.path.join(WORK, 'pieces'), os.path.join(WORK, 'film-4k.mp4')
    else:
        size = a[a.index('--size') + 1] if '--size' in a else f'{DRAFT[0]}x{DRAFT[1]}'
        film['width'], film['height'] = (int(x) for x in size.split('x'))
        if '--fps' in a:
            film['fps'] = int(a[a.index('--fps') + 1])
        plan = os.path.join(WORK, 'film-draft.json')
        json.dump(film, open(plan, 'w', encoding='utf-8'), ensure_ascii=False)
        pieces_dir, whole = os.path.join(WORK, 'pieces-draft'), os.path.join(WORK, 'film-draft.mp4')
        # a new draft is drawn: the old one stops being the one to approve until this one is whole
        if not only:
            try:
                os.remove(os.path.join(WORK, 'film-draft.src'))
            except OSError:
                pass
    # the print of the plan the pieces are drawn by (the first 16 hex of sha256 of its bytes): written into piece-NN.sig.json
    # of every piece drawn or kept as the same video by this run, so the studio takes the scene sheets from the pieces of
    # this very plan (studio/lib/sheets.mjs) without waiting for the whole draft
    draft_stamp = hashlib.sha256(open(plan, 'rb').read()).hexdigest()[:16] if quality == 'draft' else None
    # (the final: the print of the film.json bytes a piece was drawn by, in its piece-NN.sig.json too)
    final_stamp = hashlib.sha256(raw).hexdigest()[:16] if quality == 'final' else None
    stage = 'final' if quality == 'final' else 'draft'

    def same():
        # the 4K stops when what the film shows changed after the approval (the drawn shots stay in the cache)
        # (the plan is the snapshot film-final.json; the voices, the library and tune.json are read live)
        # (a piece's final is held by its own gate: another scene's voices or plan do not stop it)
        if quality == 'final' and not piece_final and film_print(raw, WORK, LIB) != print_:
            log('чистовой остановлен: голоса, библиотека или tune.json изменились после одобрения; нужен новый черновик и новое одобрение')
            sys.exit(6)
    fps = film['fps']
    # pieces of whole shots, about `piece` frames each
    pieces, start, frames = [], 1, 0
    for i, s in enumerate(film['shots'], 1):
        frames += round(s['dur'] * fps)
        if frames >= piece or i == len(film['shots']):
            pieces.append((start, i, frames))
            start, frames = i + 1, 0
    os.makedirs(pieces_dir, exist_ok=True)
    log(f'фильм {film["width"]}x{film["height"]}, {len(film["shots"])} планов, кусков {len(pieces)}, качество {quality}')
    if piece_final:
        if not 1 <= only <= len(pieces):
            sys.exit(f'--only {only}: у фильма кусков {len(pieces)}')
        p0, p1, _ = pieces[only - 1]
        scenes = [s['id'] for s in film.get('_scenes', []) if s['shot0'] <= p1 and s['shot1'] >= p0]
        g = piece_gate(scenes)
        if g.returncode != 0:
            log((g.stdout + g.stderr).strip())
            sys.exit(6)
        log(g.stdout.strip())
        open(plan, 'wb').write(raw)
    if '--final-only' not in a:
        for k, (s0, s1, n) in enumerate(pieces, 1):
            if only and k != only:
                continue
            out = os.path.join(pieces_dir, f'piece-{k:02d}.mp4')
            same()
            # (a piece already drawn from these very segments and this very sound is not queued again: the draft and,
            # since the finals of pieces (item 12), the final, so the whole final draws only what the pieces did not)
            sig, sig_file = None, out.replace('.mp4', '.sig.json')
            if True:
                laid = cache_plan([plan, out, '--lib', LIB, *flag, '--shots', f'{s0}-{s1}'])
                sig = signature(laid)
                try:
                    was = json.load(open(sig_file, encoding='utf-8')) if os.path.exists(out) else None
                except Exception:
                    was = None
                if sig and laid.get('todo') == 0 and was and was.get('sig') == sig:
                    log(f'кусок {k}/{len(pieces)} планы {s0}-{s1}: тот же ролик (все {laid["shots"]} планов в кэше, звук и границы те же), в очередь не ставится')
                    if quality == 'draft' and was.get('draft') != draft_stamp:
                        json.dump({**was, 'draft': draft_stamp}, open(sig_file, 'w', encoding='utf-8'))
                    if quality == 'final' and was.get('final') != final_stamp:
                        json.dump({**was, 'final': final_stamp}, open(sig_file, 'w', encoding='utf-8'))
                    continue
            for attempt in range(3):
                code, said, sec = job(f'{"черновик" if quality == "draft" else "чистовой 4K"} фильма эпизода 1: кусок {k} из {len(pieces)} (планы {s0}-{s1})', [plan, out, '--lib', LIB, *flag, '--shots', f'{s0}-{s1}'], stage=stage)
                # a file of the cache held for a moment by another program (an antivirus scan): the piece again, its
                # drawn shots stay in the cache
                if code == 0 or not any(x in said for x in ('EPERM', 'EBUSY', 'EACCES')):
                    break
                log(f'кусок {k}: файл кэша занят другой программой, ещё раз ({attempt + 2})')
                time.sleep(20)
            open(out.replace('.mp4', '.log'), 'w', encoding='utf-8').write(said)
            ok = code == 0 and os.path.exists(out)
            if ok and sig:
                json.dump({'sig': sig, 'shots': f'{s0}-{s1}', 'at': time.strftime('%Y-%m-%d %H:%M:%S'), 'draft': draft_stamp, 'final': final_stamp}, open(sig_file, 'w', encoding='utf-8'))
            elif not ok:
                try:
                    os.remove(sig_file)
                except OSError:
                    pass
            log(f'кусок {k}/{len(pieces)} планы {s0}-{s1}, {n} кадров: {"готово" if ok else f"ОШИБКА {code}"} за {sec / 60:.1f} мин ({n / max(sec, 1):.1f} к/с)')
            if not ok:
                log(said[-1500:])
                sys.exit(1)
    if only:
        return
    same()
    if quality == 'draft' and '--whole-render' not in a:
        # The whole draft is its pieces joined by stream copy: seconds and no video card (the coordinator, 26.11.2026,
        # the engineer list R13: the old way drew the whole film again from the cache and mixed its sound anew, 15-26 min
        # and 89 min of the card over 5 joins). The pieces carry the words and their own sound, mixed from their takes,
        # cues and the slice of the music. Every piece must be drawn by this very film-draft.json (stamped draft, or drawn
        # after it): a piece that is not is an error to fix, not a silent redraw. --whole-render: the old way.
        pst = os.path.getmtime(plan)
        files, stale = [], []
        for k in range(1, len(pieces) + 1):
            out_k = os.path.join(pieces_dir, f'piece-{k:02d}.mp4')
            try:
                sj = json.load(open(out_k.replace('.mp4', '.sig.json'), encoding='utf-8'))
            except Exception:
                sj = {}
            if not os.path.exists(out_k) or not (sj.get('draft') == draft_stamp or os.path.getmtime(out_k) >= pst):
                stale.append(k)
            files.append(out_k)
        if stale:
            log(f'черновик целиком не собран: куски {stale} нарисованы не по нынешнему film-draft.json; перерисуй их (--only N) и запусти снова')
            sys.exit(1)
        out = whole.replace('.mp4', '.tmp.mp4')
        lst = os.path.join(pieces_dir, 'join.txt')
        open(lst, 'w', encoding='utf-8').write(''.join("file '" + f.replace(chr(92), '/') + "'\n" for f in files))
        t = time.time()
        r = subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', '-movflags', '+faststart', out],
                           capture_output=True, text=True, encoding='utf-8', errors='replace', creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        want = sum(round(s['dur'] * fps) for s in film['shots']) / fps
        try:
            got = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', out], capture_output=True, text=True,
                                       creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0)).stdout.strip() or 0)
        except Exception:
            got = 0
        if r.returncode != 0 or abs(got - want) > 0.5:
            log(f'склейка кусков не вышла: код {r.returncode}, длина {got:.2f} с из {want:.2f} с по плану: {(r.stderr or "")[-400:]}')
            sys.exit(1)
        for attempt in range(10):
            try:
                os.replace(out, whole)
                break
            except OSError:
                time.sleep(3)
        else:
            log(f'не переименовал {out} в {whole}: файл занят')
            sys.exit(1)
        open(os.path.join(WORK, 'film-draft.shown.json'), 'wb').write(raw)
        open(os.path.join(WORK, 'film-draft.src'), 'w', encoding='utf-8').write(print_)
        log(f'черновик целиком: {len(files)} кусков склеены копированием за {time.time() - t:.1f} с, {got:.1f} с видео; владелец смотрит его на вкладке «Эпизод» и одобряет')
        return
    # the whole is made under a name of its own and takes the real name only when it is whole
    out = whole.replace('.mp4', '.tmp.mp4')
    for attempt in range(3):
        code, said, sec = job(f'{"черновик" if quality == "draft" else "чистовой 4K"} фильма эпизода 1: весь фильм (сборка из кэша, звук)', [plan, out, '--lib', LIB, *flag], need=2, stage=stage)
        if code == 0 or not any(x in said for x in ('EPERM', 'EBUSY', 'EACCES')):
            break
        log(f'весь фильм: файл кэша занят другой программой, ещё раз ({attempt + 2})')
        time.sleep(20)
    open(whole.replace('.mp4', '.log'), 'w', encoding='utf-8').write(said)
    ok = code == 0 and os.path.exists(out)
    log(f'весь фильм: {"готово" if ok else f"ОШИБКА {code}"} за {sec / 60:.1f} мин')
    if not ok:
        log(said[-2500:])
        sys.exit(1)
    for attempt in range(10):
        try:
            os.replace(out, whole)
            break
        except OSError:
            time.sleep(3)
    else:
        log(f'не переименовал {out} в {whole}: файл занят')
        sys.exit(1)
    if quality == 'draft':
        # what this draft shows: its print (the studio offers it to the owner only while the print is the same) and its
        # plan (the studio maps a time of the draft to its scene by this plan, not by a film.json changed since)
        open(os.path.join(WORK, 'film-draft.shown.json'), 'wb').write(raw)
        open(os.path.join(WORK, 'film-draft.src'), 'w', encoding='utf-8').write(print_)
        log('черновик готов: владелец смотрит его на вкладке «Эпизод» студии и одобряет; чистовой 4K после одобрения')
    i = said.find('{')
    log(said[i:i + 900] if i >= 0 else said[-900:])


if __name__ == '__main__':
    main()
