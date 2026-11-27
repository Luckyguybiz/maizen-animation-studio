"""Подбор перебивок картинкой для длинных планов с репликой (Монтажёр, 25.11.2026): в плане монтажа длиннее --long с
реплика говорящего идёт дальше, а на --len с посередине на экране слушающий из той же сцены. Кадры перебивки берутся
из тихого места той же сцены (никто не говорит, рты закрыты), где камера на другом герое, ближайшего по времени.

    python series/tools/inserts.py series/ep2-beach/edit/edl.json --src x05,x07 [--long 3.2] [--len 1.0] [--near 6] [--write]
    python series/tools/inserts.py series/ep2-beach/edit/edl.json --src all --still 1.5 [--write]

--still N (заметка владельца №314, 27.11.2026: картинка стоит, пока звучит реплика): цель не длинный план, а кусок плана
монтажа, где картинка стоит (cut.last_action: ни героя, ни камеры) под репликой не меньше N с. Перебивка ставится через
0.4 с от начала куска; прежние перебивки листа остаются, новые с ними не пересекаются. --src all: все источники.

Без --write печатает предложения и пишет лист кадров (кадр до перебивки | перебивка) в edit/cache/inserts-<src>.jpg для
просмотра глазами. С --write дописывает их в "inserts" листа (старые перебивки этих источников заменяются).
"""
import importlib.util
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('cut', os.path.join(HERE, 'cut.py'))
cut = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cut)


def still_runs(s, k, st, en, a0, b0, fps, minrun, lines, act=14.0, pan=2.0):
    """куски [x, y) плана k (st-en) внутри [a0, b0), где картинка стоит, а реплика звучит, не короче minrun: (x, y, кто)"""
    import numpy as np
    blk = cut.motion(s)
    F0, F1 = round(st * fps), round(en * fps)
    B = blk[F0:F1 - 1]
    if len(B) < 3:
        return []
    ex = (B - np.median(B, axis=0)).max(axis=1)
    moving = (ex >= act) | (B.mean(axis=1) >= pan)
    talk = [(x, cut.voiced_end(ln), ln['who']) for x, y, ln in lines]
    out, run = [], None
    for f in range(round(a0 * fps), round(b0 * fps) + 1):
        t, i = f / fps, f - F0
        who = next((w for x, y, w in talk if x <= t < y), None)
        if t < b0 and 0 <= i < len(moving) and not moving[i] and who:
            run = run or (t, who)
        else:
            if run and t - run[0] >= minrun:
                out.append((run[0], t, run[1]))
            run = None
    return out


def main():
    a = sys.argv[1:]
    edl_file = cut.rel(a[0])
    edl = json.load(open(edl_file, encoding='utf-8'))
    fps = edl.get('fps', 30)
    want = set(a[a.index('--src') + 1].split(','))
    if want == {'all'}:
        want = set(edl['sources'])
    STILL = float(a[a.index('--still') + 1]) if '--still' in a else None
    cut.MOTION_DIR = os.path.join(os.path.dirname(edl_file), 'cache', 'motion')
    LONG = float(a[a.index('--long') + 1]) if '--long' in a else 3.2
    LEN = float(a[a.index('--len') + 1]) if '--len' in a else 1.0
    NEAR = float(a[a.index('--near') + 1]) if '--near' in a else 6.0   # кадры не дальше NEAR с: иначе другое время сцены
    src = cut.load_sources(edl)
    pieces = []
    for i, c in enumerate(edl['clips']):
        if c['src'] not in want:
            continue
        c = {**c, '_edl_n': i + 1}
        for p in (cut.tighten(src[c['src']], c, fps) if c.get('tighten') else [c]):
            f0, f1 = cut.clip_range(src[p['src']], p, fps)
            pieces.append((p['src'], f0 / fps, f1 / fps))
    found = []
    for sid in sorted(want):
        s = src[sid]
        p = s['plan']
        lines = cut.speech(s)
        talk = [(x, y) for x, y, _ in lines]
        # тихие места: внутри плана, никто не говорит, не короче LEN; камера на ком (cam.on)
        quiet = []
        for k, st in enumerate(s['starts']):
            en = st + p['shots'][k]['dur']
            on = (p['shots'][k].get('cam') or {}).get('on')
            pos = st
            for x, y in sorted(talk) + [(en, en)]:
                if y <= pos or x >= en and pos >= en:
                    continue
                gap_end = min(x, en)
                if gap_end - pos >= LEN + 0.2 and on:
                    quiet.append({'t0': pos + 0.1, 't1': gap_end - 0.1, 'on': on, 'shot': k + 1})
                pos = max(pos, y)
                if pos >= en:
                    break
        used = set()
        for psrc, A, B in pieces:
            if psrc != sid:
                continue
            for k, st in enumerate(s['starts']):
                en = st + p['shots'][k]['dur']
                a0, b0 = max(st, A), min(en, B)
                if STILL is not None:
                    runs = still_runs(s, k, st, en, a0, b0, fps, STILL, lines)
                    if not runs:
                        continue
                    x0, x1, who = runs[0]
                    speakers = {who}
                    at = round((x0 + 0.4) * fps) / fps
                    if at + LEN > b0 - 0.1:
                        continue
                    held = [x for x in edl.get('inserts', []) if x['over']['src'] == sid and abs(x['over']['t'] - at) < LEN + 0.3]
                    if held:
                        continue
                else:
                    if b0 - a0 < LONG:
                        continue
                    inside = [ln for x, y, ln in lines if a0 <= x < b0]
                    if not inside:
                        continue
                    speakers = {ln['who'] for ln in inside}
                    at = round((a0 + (b0 - a0 - LEN) / 2) * fps) / fps
                actors = set((p['shots'][k].get('actors') or {}).keys())
                cands = [q for q in quiet if q['on'] not in speakers and q['on'] in actors and q['shot'] != k + 1
                         and q['t1'] - q['t0'] >= LEN and (q['shot'], round(q['t0'], 1)) not in used
                         and min(abs(q['t0'] - at), abs(q['t1'] - LEN - at)) <= NEAR]
                if not cands:
                    continue
                best = min(cands, key=lambda q: abs(q['t0'] - at))
                used.add((best['shot'], round(best['t0'], 1)))
                i0 = round(best['t0'] * fps) / fps
                why = f'картинка стоит {x1 - x0:.1f} с' if STILL is not None else f'говорит {b0 - a0:.1f} с'
                found.append({'over': {'src': sid, 't': at}, 'src': sid, 'in': i0, 'out': round(i0 + LEN, 4),
                              'note': f'пл.{k + 1} ({", ".join(sorted(speakers))} {why}): {best["on"]} из пл.{best["shot"]}'})
    for f in found:
        print(f'{f["src"]} {f["over"]["t"]:7.2f} с <- {f["in"]:7.2f}-{f["out"]:7.2f}: {f["note"]}')
    print(f'перебивок: {len(found)}')
    cache = os.path.join(os.path.dirname(edl_file), 'cache')
    os.makedirs(cache, exist_ok=True)
    for sid in sorted(want):
        mine = [f for f in found if f['src'] == sid]
        if not mine:
            continue
        frames = []
        for j, f in enumerate(mine):
            for tag, t in (('a', f['over']['t'] - 0.3), ('b', (f['in'] + f['out']) / 2)):
                o = os.path.join(cache, f'_ins-{sid}-{j}{tag}.jpg')
                subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-ss', f'{t:.3f}', '-i', src[sid]['video'], '-frames:v', '1', '-vf', 'scale=320:-2', o], check=True)
                frames.append(o)
        n = len(frames)
        layout = '|'.join(f'{(i % 4) * 320}_{(i // 4) * 180}' for i in range(n))
        sheet = os.path.join(cache, f'inserts-{sid}.jpg')
        subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', *sum((['-i', x] for x in frames), []), '-filter_complex',
                        ''.join(f'[{i}]' for i in range(n)) + f'xstack=inputs={n}:layout={layout}:fill=black', sheet], check=True)
        for x in frames:
            os.remove(x)
        print('лист:', sheet)
    if '--write' in a:
        keep = edl.get('inserts', []) if STILL is not None else [x for x in edl.get('inserts', []) if x['src'] not in want]
        edl['inserts'] = keep + found
        b = open(edl_file, 'rb').read()
        txt = json.dumps(edl, indent=1, ensure_ascii=False) + '\n'
        open(edl_file, 'wb').write((txt.replace('\n', '\r\n') if b'\r\n' in b else txt).encode('utf-8'))
        print('записано в', edl_file)


if __name__ == '__main__':
    main()
