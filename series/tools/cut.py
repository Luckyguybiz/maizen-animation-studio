"""Монтаж по готовому материалу (решение владельца 25.11.2026: аниматор сдаёт нарисованное в монтаж, монтажёр берёт
материал и монтирует; перерисовки нет). Лист монтажных решений (EDL) -> смонтированный ролик.

    python series/tools/cut.py series/ep2-beach/edit/edl.json [--out NAME] [--check] [--plan-out FILE]
    python series/tools/cut.py series/ep2-beach/edit/edl.json --freeze      заморозить планы сданных роликов

EDL (series/<фильм>/edit/edl.json):
  {"film": "ep2-beach", "fps": 30, "size": [1920, 1080],
   "sources": {"part12": "series/ep2-beach/scenes/part12", ...},      папка с <id>.mp4 и plan.json, или
                                                                       {"video": ..., "plan": ..., "stems": {"voices": ..., "cues": ...}}
   "clips": [{"src": "part12", "in": 0.0, "out": 60.0},              секунды источника, по кадрам
             {"src": "part3", "shots": [3, 9], "trim_in": 0.2, "trim_out": 0.4, "note": "почему"},
             {"src": "x05", "tighten": {"min": 0.8, "before": 0.25, "after": 0.45}}],   паузы в планах сжаты
   "music": [{"at": 0.0 | "clip": 1, "track": "Carefree", "from": 0.0, "gain": -16}, ...],   поверх монтажа;
                                                         «clip» ставит смену трека на начало клипа N
   "inserts": [{"over": {"src": "x05", "t": 34.2}, "src": "x05", "in": 50.1, "out": 51.1, "note": "реакция"}],
                 перебивка картинкой: звук монтажа идёт дальше, на экране кадры другого места
   "duck": 8, "lufs": -14}

Что делает:
- реплики не режутся посреди слова: каждый вход и выход клипа сверяется с репликами плана источника (время реплики и
  длина её дубля); рез внутри реплики допустим только в паузе дубля (тишина от 0.12 с по silencedetect), иначе ошибка;
  `"cut_line": true` у клипа разрешает рез внутри реплики (явно, с причиной в note);
- звук собирается из плана источника заново, раздельными дорожками: голоса (дубли реплик) и звуки (cues), как сводит
  движок (render-blocky), но без музыки части; музыка кладётся поверх всего монтажа одним проходом (EDL music),
  уступает голосу (sidechain, duck), громкость -14 LUFS, истинный пик до -1 дБ;
- картинка: каждый клип вырезается по кадрам (точное число кадров), склейка встык;
- рядом с роликом карта монтажа <NAME>.map.json (время монтажа -> источник, время в источнике, планы) и, с --plan-out,
  план монтажа (планы с обрезанными длинами, реплики со сдвигом): по нему считает темп studio/bin/tempo.mjs.
--check только сверяет EDL (источники, кадры, резы по репликам) и печатает длину, ничего не собирает.
Ворота (правило владельца 25.11.2026: монтаж только после принятого финального рендера анимации): без --check сначала
`node studio/bin/review.mjs gate --ep <film> --for montage`; код 6 (финал анимации не принят): причина, выход с кодом 6,
ничего не собрано и не записано. Сверка --check работает всегда.
Ролик пишется во временный файл и подменяется готовым (урок студии: менеджер смотрит ролик, пока идёт сборка).
"""
import hashlib
import json
import math
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
MUSIC = os.path.join(ROOT, 'series', 'sounds', 'music-km')
STEREO = 'aresample=48000,aformat=channel_layouts=stereo'
GAP = 0.12        # пауза в дубле, в которой можно резать реплику, с
FADE = 0.006      # микрозатухание на резе звука, чтобы не щёлкало


def run(args, **kw):
    r = subprocess.run(args, capture_output=True, text=True, encoding='utf-8', errors='replace', **kw)
    if r.returncode:
        raise SystemExit(f'ошибка {args[0]}: {r.stderr[-800:]}')
    return r


def probe_dur(f):
    return float(run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f]).stdout.strip())


def frames_of(f):
    out = run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-count_packets', '-show_entries', 'stream=nb_read_packets', '-of', 'csv=p=0', f]).stdout
    return int(out.strip())


def rel(p):
    return p if os.path.isabs(p) else os.path.join(ROOT, p)


def load_sources(edl):
    out = {}
    # (все источники сверяются за один проход: лист от 25.11 на частях 26.11 падал на первом источнике и молчал про
    # остальные 22, монтажёр узнавал о них по одному за запуск; холостой прогон 26.11.2026)
    bad = []
    for sid, spec in edl['sources'].items():
        if isinstance(spec, str):
            d = rel(spec)
            spec = {'video': os.path.join(d, f'{sid}.mp4'), 'plan': os.path.join(d, 'plan.json')}
        video, plan = rel(spec['video']), rel(spec['plan']) if spec.get('plan') else None
        if not os.path.exists(video):
            bad.append(f'источник {sid}: нет ролика {video}')
            continue
        p = json.load(open(plan, encoding='utf-8')) if plan and os.path.exists(plan) else None
        starts, t = [], 0.0
        for s in (p or {}).get('shots', []):
            starts.append(t)
            t += s['dur']
        vlen = probe_dur(video)
        if p and abs(t - vlen) > 2.5 / 30:
            bad.append(f'источник {sid}: план {t:.2f} с ({len(starts)} планов), а ролик {vlen:.2f} с: план не тот, по которому '
                       f'нарисован ролик (аниматор уже переставил сцену?); заморозь план сданного ролика в edit/plans/{sid}.json')
            continue
        out[sid] = {'id': sid, 'video': video, 'plan_file': plan, 'plan': p, 'starts': starts, 'plan_len': t,
                    'dur': probe_dur(video), 'stems': spec.get('stems')}
    if bad:
        raise SystemExit('\n'.join(bad) + f'\nисточников с расхождением: {len(bad)} из {len(edl["sources"])}')
    return out


_gaps = {}


def take_gaps(f):
    """паузы внутри дубля (начало, конец), с от начала дубля"""
    if f not in _gaps:
        r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', f, '-af', f'silencedetect=n=-38dB:d={GAP}', '-f', 'null', '-'],
                           capture_output=True, text=True, encoding='utf-8', errors='replace')
        st = [float(x) for x in re.findall(r'silence_start: ([\d.]+)', r.stderr)]
        en = [float(x) for x in re.findall(r'silence_end: ([\d.]+)', r.stderr)]
        _gaps[f] = list(zip(st, en))
    return _gaps[f]


_len = {}


def take_len(f):
    if f not in _len:
        _len[f] = probe_dur(f)
    return _len[f]


def est_len(ln):
    """расчётная длина реплики без дубля (черновик до голосов: 0.4 с + 0.07 с на знак, речь дубля чуть быстрее)"""
    return ln.get('dur') or 0.4 + 0.07 * len(ln.get('text', ''))


def speech(src):
    """реплики источника: (начало, конец, реплика) по длине дубля; реплика без дубля (черновик эпизода 1 до голосов
    v4, 27.11: 178 из 408) по расчётной длине est_len, иначе правила монтажа считали бы её план немым"""
    p = src['plan'] or {}
    out = []
    for ln in p.get('lines', []):
        f = ln.get('voice')
        if not f or not os.path.exists(f):
            out.append((ln['t'], ln['t'] + est_len(ln), ln))
            continue
        dur = ln['stop'] if ln.get('stop') is not None else take_len(f)
        out.append((ln['t'], ln['t'] + dur, ln))
    return out


def cut_problem(src, t):
    """рез в момент t источника: None, если не режет слово; иначе что режет"""
    for a, b, ln in speech(src):
        if filler(ln):   # пустое «Hmm» жителя убирается вместе с планом: рез по нему не держит (№327)
            continue
        if a + 0.02 < t < b - 0.02:
            inside = t - a
            if ln.get('voice') and os.path.exists(ln['voice']) and any(g0 - 0.01 <= inside <= g1 + 0.01 for g0, g1 in take_gaps(ln['voice'])):
                return None
            return f'рез на {t:.2f} с внутри реплики {ln["who"]}: «{ln["text"][:50]}» ({a:.2f}-{b:.2f} с)'
    return None


def clip_range(src, c, fps):
    if 'shots' in c:
        a, b = c['shots']
        if not src['starts']:
            raise SystemExit(f'клип {c}: у источника {src["id"]} нет плана, планы не найти')
        t0 = src['starts'][a - 1]
        t1 = src['starts'][b - 1] + src['plan']['shots'][b - 1]['dur']
    else:
        t0, t1 = c.get('in', 0.0), c.get('out', src['dur'])
    t0 += c.get('trim_in', 0.0)
    t1 -= c.get('trim_out', 0.0)
    f0, f1 = round(t0 * fps), round(t1 * fps)
    f1 = min(f1, round(src['dur'] * fps))
    if f1 <= f0:
        raise SystemExit(f'клип {c}: пустой ({t0:.2f}-{t1:.2f} с)')
    return f0, f1


_AS = None


def action_module():
    """series/tools/action-sounds.py (звуки игры по действию, задача владельца №72)"""
    global _AS
    if _AS is None:
        import importlib.util
        spec = importlib.util.spec_from_file_location('action_sounds', os.path.join(HERE, 'action-sounds.py'))
        _AS = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(_AS)
    return _AS


VOICE_ADD_DIR = {'ep2-beach': 'E:/ai-voice/work/ep2-11labs'}   # дубли реплик монтажа: куда их пишет заказ фильма


def attach_voice_add(edl, src, edit):
    """реплики монтажа (заметки владельца №319, №320, 27.11.2026: сонное бормотание, «Huh?!» на значок без своей
    реплики): edit/voice-add.json (или "voice_add" листа), список {id, src, t, who, voice, text, gain}. Реплика с готовым
    дублем (series/tools/voice-add.py заказывает их через ворота ElevenLabs) встаёт в реплики плана источника в памяти:
    её слышно в голосах, её не режут резы и хвосты. План аниматора не меняется. Без дубля реплика ждёт и не мешает"""
    f = rel(edl['voice_add']) if edl.get('voice_add') else os.path.join(edit, 'voice-add.json')
    if not os.path.exists(f):
        return
    have, wait = 0, []
    for x in json.load(open(f, encoding='utf-8')):
        s = src.get(x['src'])
        if not s or not s.get('plan') or x.get('t') is None:   # реплика крючка ставится клипом ("say"), не в план
            continue
        take = rel(x['take']) if x.get('take') else os.path.join(edl.get('voice_add_dir') or VOICE_ADD_DIR.get(edl.get('film'), edit), f'{x["id"]}.wav')
        if not os.path.exists(take):
            wait.append(x['id'])
            continue
        s['plan'].setdefault('lines', []).append({'t': x['t'], 'who': x['who'], 'text': x['text'], 'voice': take.replace('\\', '/'),
                                                 'gain': x.get('gain', 0), '_montage': x['id']})
        have += 1
    print(f'  реплики монтажа ({os.path.relpath(f, ROOT)}): с дублем {have}' + (f', ждут дубля {len(wait)} ({", ".join(wait)})' if wait else ''))


def attach_actions(edl, src, edit):
    """слой звуков по действию каждого источника: "action_sounds" у источника (файл) или edit/action-sounds/<id>.json;
    "action_sounds": false у листа выключает все. Слой по другому плану (plan_sha) не берётся: перестрой его"""
    if edl.get('action_sounds') is False:
        return
    for sid, s in src.items():
        spec = edl['sources'][sid]
        f = spec.get('action_sounds') if isinstance(spec, dict) else None
        f = rel(f) if f else os.path.join(edit, 'action-sounds', f'{sid}.json')
        if not os.path.exists(f) or not s.get('plan'):
            continue
        layer = json.load(open(f, encoding='utf-8'))
        if layer.get('plan_sha') != action_module().plan_sha(s['plan']):
            print(f'  внимание: звуки по действию {os.path.relpath(f, ROOT)} сделаны по другому плану {sid}: не взяты '
                  f'(python series/tools/action-sounds.py {s["plan_file"] and os.path.relpath(s["plan_file"], ROOT)} --id {sid})')
            continue
        s['actions'] = layer
        print(f'  {sid}: звуки по действию: замен {len(layer.get("replace", []))}, добавок {len(layer.get("add", []))}')


def cue_items(cues):
    """звуки (cues) как входы ffmpeg: (файл, фильтр со временем, отрезком и громкостью)"""
    items = []
    for c in cues:
        if not os.path.exists(c['file']):
            raise SystemExit(f'звук: нет файла {c["file"]}')
        ms = round(c['t'] * 1000)
        cut = ''
        if c.get('from') is not None or c.get('dur') is not None:
            fr = c.get('from', 0)
            cut = f'atrim={fr:.3f}' + (f':{fr + c["dur"]:.3f}' if c.get('dur') is not None else '') + ',asetpts=PTS-STARTPTS,'
            if c.get('dur') is not None:
                cut += f'afade=t=out:st={max(0, c["dur"] - 0.08):.3f}:d=0.08,'
        items.append((c['file'], f'{STEREO},{cut}volume={c.get("gain", 0)}dB,adelay={ms}|{ms}'))
    return items


def mix_items(items, L, f):
    """входы в одну дорожку длиной L (тишина, если входов нет), пачками по 40"""
    if not items:
        run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=stereo', '-t', f'{L:.3f}', '-c:a', 'pcm_f32le', f])
        return
    parts = []
    for b in range(0, len(items), 40):
        batch = items[b:b + 40]
        fo = f + f'.{len(parts)}.wav'
        fc = ';'.join(f'[{i}:a]{flt}[s{i}]' for i, (_, flt) in enumerate(batch)) + ';' + ''.join(f'[s{i}]' for i in range(len(batch))) + \
            f'amix=inputs={len(batch)}:normalize=0:duration=longest,atrim=0:{L:.3f},apad=whole_dur={L:.3f}[a]'
        run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', *sum((['-i', x] for x, _ in batch), []), '-filter_complex', fc, '-map', '[a]', '-ar', '48000', '-ac', '2', '-c:a', 'pcm_f32le', fo])
        parts.append(fo)
    if len(parts) == 1:
        os.replace(parts[0], f)
        return
    run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', *sum((['-i', x] for x in parts), []), '-filter_complex',
         ''.join(f'[{i}:a]' for i in range(len(parts))) + f'amix=inputs={len(parts)}:normalize=0:duration=longest[a]', '-map', '[a]', '-c:a', 'pcm_f32le', f])
    for x in parts:
        os.remove(x)


def stems(src, cache):
    """голоса и звуки источника отдельно, длиной в источник, как их сводит движок, без музыки. Если у источника
    в EDL есть "stems": {"voices": файл или список, "cues": ...} (дорожки движка, render-blocky --stems), берутся они:
    так в монтаж попадают и шаги, которые движок считает сам (audio.steps); список склеивается по порядку.
    Слой звуков по действию (src["actions"], action-sounds.py): в звуках из плана замены и добавки, к дорожке движка
    подмешиваются добавки"""
    out = engine_stems(src, cache) if src.get('stems') else None
    layer = src.get('actions')
    if out is not None:
        if layer and layer.get('add'):
            key = hashlib.sha1(json.dumps([out['cues'], os.path.getmtime(out['cues']), layer['add']], sort_keys=True).encode()).hexdigest()[:12]
            f = os.path.join(cache, f'{src["id"]}.cues.actions.{key}.wav')
            if not os.path.exists(f):
                extra = f + '.add.wav'
                mix_items(cue_items(layer['add']), src['dur'], extra)
                run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', out['cues'], '-i', extra, '-filter_complex',
                     f'[0:a]{STEREO}[x];[1:a]{STEREO}[y];[x][y]amix=inputs=2:normalize=0:duration=first[a]', '-map', '[a]', '-c:a', 'pcm_f32le', f])
                os.remove(extra)
            out['cues'] = f
        added = [ln for ln in ((src['plan'] or {}).get('lines') or []) if ln.get('_montage')]
        if added:   # реплики монтажа (edit/voice-add.json) подмешиваются к голосам движка (до 28.11 у эпизода 1 их не было слышно)
            key = hashlib.sha1(json.dumps([out['voices'], os.path.getmtime(out['voices']), [[ln['voice'], ln['t'], ln.get('gain', 0)] for ln in added]],
                                          sort_keys=True).encode()).hexdigest()[:12]
            f = os.path.join(cache, f'{src["id"]}.voices.montage.{key}.wav')
            if not os.path.exists(f):
                extra = f + '.add.wav'
                mix_items([(ln['voice'], f'{STEREO},volume={ln.get("gain", 0)}dB,adelay={round(ln["t"] * 1000)}|{round(ln["t"] * 1000)}') for ln in added],
                          src['dur'], extra)
                run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', out['voices'], '-i', extra, '-filter_complex',
                     f'[0:a]{STEREO}[x];[1:a]{STEREO}[y];[x][y]amix=inputs=2:normalize=0:duration=first[a]', '-map', '[a]', '-c:a', 'pcm_f32le', f])
                os.remove(extra)
            out['voices'] = f
        return out
    return plan_stems(src, cache, action_module().apply((((src['plan'] or {}).get('audio') or {}).get('cues', [])), layer) if layer else None)


def engine_stems(src, cache):
    if src.get('stems'):
        out = {}
        for name in ('voices', 'cues'):
            given = src['stems'][name]
            files = [rel(x) for x in (given if isinstance(given, list) else [given])]
            if len(files) == 1:
                out[name] = files[0]
                continue
            key = hashlib.sha1('|'.join(f'{x}:{os.path.getmtime(x)}' for x in files).encode()).hexdigest()[:12]
            f = os.path.join(cache, f'{src["id"]}.{name}.engine.{key}.wav')
            if not os.path.exists(f):
                run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', *sum((['-i', x] for x in files), []), '-filter_complex',
                     ''.join(f'[{i}:a]' for i in range(len(files))) + f'concat=n={len(files)}:v=0:a=1[a]', '-map', '[a]', '-c:a', 'pcm_f32le', f])
            out[name] = f
        return out
    return None


def plan_stems(src, cache, cues=None):
    """дорожки голосов и звуков, собранные из плана источника (cues: звуки вместо звуков плана, со слоем по действию)"""
    p = src['plan'] or {}
    if (p.get('audio') or {}).get('steps'):
        print(f'  внимание: у источника {src["id"]} есть шаги (audio.steps), из плана их не собрать: нужны дорожки движка ("stems" в EDL)')
    audio = p.get('audio') or {}
    cues = audio.get('cues', []) if cues is None else cues
    key = hashlib.sha1(json.dumps([p.get('lines', []), cues, src['dur']], sort_keys=True).encode()).hexdigest()[:12]
    out = {}
    for name in ('voices', 'cues'):
        f = os.path.join(cache, f'{src["id"]}.{name}.{key}.wav')
        out[name] = f
        if os.path.exists(f):
            continue
        items = []
        if name == 'voices':
            for ln in p.get('lines', []):
                v = ln.get('voice')
                if not v or not os.path.exists(v):
                    continue
                ms = round(ln['t'] * 1000)
                broken = f'atrim=0:{ln["stop"]:.3f},afade=t=out:st={max(0, ln["stop"] - 0.05):.3f}:d=0.05,' if ln.get('stop') is not None else ''
                items.append((v, f'{broken}{STEREO},volume={ln.get("gain", 0)}dB,adelay={ms}|{ms}'))
        else:
            items = cue_items(cues)
        mix_items(items, src['dur'], f)
    return out


def music_bed(edl, total, out):
    """музыка поверх монтажа: куски по EDL, смена со скрещиванием music_xfade (0.4 с; пляж 27.11: 2.5 с), первый с
    нарастанием, последний с затуханием"""
    pieces = sorted(edl.get('music', []), key=lambda m: m['at'])
    if not pieces:
        run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=stereo', '-t', f'{total:.3f}', '-c:a', 'pcm_f32le', out])
        return []
    xf, inputs, chain, used = edl.get('music_xfade', 0.4), [], [], []
    for i, m in enumerate(pieces):
        a0 = m['at']
        b0 = pieces[i + 1]['at'] if i + 1 < len(pieces) else total
        if b0 <= a0:
            continue
        f = m['track'] if os.path.isabs(m['track']) else os.path.join(MUSIC, m['track'] + '.mp3')
        if not os.path.exists(f):
            raise SystemExit(f'музыка: нет трека {f} (только библиотека series/sounds/music-km)')
        last = i + 1 >= len(pieces)
        dur = b0 - a0 + (0 if last else xf)
        if m.get('from', 0) + dur > probe_dur(f) + 0.05:   # (stream_loop: трек начнётся снова посреди куска)
            print(f'  внимание: трек «{m["track"]}» короче своего куска {a0:.0f}-{b0:.0f} с на {m.get("from", 0) + dur - probe_dur(f):.1f} с: пойдёт по кругу')
        fi = m.get('fade_in', 0.8 if i == 0 else xf)
        fo = 2.5 if last else xf
        ms = round(a0 * 1000)
        inputs += ['-stream_loop', '-1', '-i', f]
        k = len(used)
        chain.append(f'[{k}:a]{STEREO},atrim={m.get("from", 0):.3f}:{m.get("from", 0) + dur:.3f},asetpts=PTS-STARTPTS,volume={m.get("gain", -16)}dB,'
                     f'afade=t=in:d={fi},afade=t=out:st={max(0, dur - fo):.3f}:d={fo},adelay={ms}|{ms}[m{k}]')
        used.append((m['track'], a0, b0))
    chain.append(''.join(f'[m{k}]' for k in range(len(used))) + f'amix=inputs={len(used)}:normalize=0:duration=longest,atrim=0:{total:.3f},apad=whole_dur={total:.3f}[a]')
    run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', *inputs, '-filter_complex', ';'.join(chain), '-map', '[a]', '-ar', '48000', '-ac', '2', '-c:a', 'pcm_f32le', out])
    return used


def loud(f):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', f, '-vn', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'],
                       capture_output=True, text=True, encoding='utf-8', errors='replace')
    m = re.search(r'\{[^{}]*"input_i"[^{}]*\}', r.stderr)
    j = json.loads(m.group(0))
    return float(j['input_i']), float(j['input_tp'])


MOTION_DIR = None   # edit/cache/motion: движение картинки источников (main ставит)
STILL_LOG = []      # хвосты, срезанные по картинке: (источник, план, было, стало), для замера в --check
STILL_OFF = False   # --no-still: без правил хвостов по картинке и по голосу (замер до и после)
VOICE_LOG = []      # хвосты, срезанные по голосу и событиям плана: (источник, план, было, стало)
VOICE_EXT = []      # хвосты, где событие плана (реакция, ход) держит план дольше правила тишины звука
DROP_LOG = []       # немые планы-повторы между репликами, убранные целиком: (источник, план, начало, конец)
RUN_LOG = []        # немые ряды реакций между репликами, убранные целиком: (источник, первый план, последний, начало, конец)
GAP_LOG = []        # немые паузы между репликами внутри плана, вырезанные (№324): (источник, план, начало, конец)
SPEED_LOG = []      # немое движение, ускоренное (№327): (источник, план, начало, конец)
FILLER_LOG = []     # планы пустых «Hmm» жителей, убранные (№327): (источник, план, начало, конец)


def filler(ln):
    """реплика-звук жителя без смысла: «Hmm», «Hmm-hmm!», «Hm?» (заметка владельца №327)"""
    return str(ln.get('who', '')).startswith('VIL') and bool(re.fullmatch(r'[\W_]*(h+m+[\W_]*)+', str(ln.get('text', '')).lower()))


def repeats_faces(prev, sh):
    """у каждого героя плана sh лица (начальное и по ходу) уже были у него в плане prev: реакция повторяет показанную"""
    def faces(shot):
        out = {}
        for who, a in (shot.get('actors') or {}).items():
            out[who] = {a.get('face')} | {x.get('face') for x in a.get('act', []) or [] if x.get('face')}
        return out
    was, now = faces(prev), faces(sh)
    return bool(now) and all(who in was and (f - {None}) <= (was[who] - {None}) for who, f in now.items())


# «живые» позы движка: стоит, улыбается, руки в боки, наклон головы, объясняет ладонями, грозит пальцем. Сами по себе это
# жест, а не событие (заметка владельца №324, 27.11.2026, свадьба: «женщина в свадебном платье просто махает руками,
# ничего не происходит, ничего не говорят… супер скучно»)
GESTURE_POSES = {'arms_crossed', 'arms_crossed_smug', 'hands_on_hips', 'hands_hips', 'head_tilt_curious', 'stand_smile',
                 'stand_neutral', 'idle_relaxed', 'open_palms_explain', 'angry_shout_point', 'point_forward', 'stand_worried',
                 'hand_on_chest', 'proud_hands_hips', 'look_down', 'look_left', 'look_right', 'shrug', 'thinking_chin'}
MOVE_KEYS = ('walk', 'move', 'dig', 'cycle')


def plan_events(sh, st):
    """события плана в кадре (время источника): (начало, конец, 'move' | 'react'). Ход, перенос, копание, цикл и
    летящий предмет это движение; поза, лицо, наклон, поворот, прыжок, значок, эффект, удар камеры это реакция.
    Не события (заметки владельца №317, №324): покачивание (sway), качание на воде и дыхание (lift с ease smooth), храп;
    жест-петля (у героя три и больше смены позы в плане: движок держит его «живым» по кругу) и «живая» поза
    (GESTURE_POSES) без нового лица; мелкие подпрыгивания по кругу (три и больше lift до 0.35 без позы); эффект-следствие
    («auto»: крошки, пыль от шага, пот к лицу)"""
    out = []
    for a in (sh.get('actors') or {}).values():
        acts = [x for x in a.get('act', []) or [] if not x.get('sway') and not x.get('do')]
        poses = [x for x in acts if isinstance(x.get('pose'), str) and not any(k in x for k in MOVE_KEYS)]
        loop = len(poses) >= 3
        hops = [x for x in acts if 'lift' in x and 'pose' not in x and not any(k in x for k in MOVE_KEYS) and x.get('ease') != 'smooth']
        bounce = len(hops) >= 3 and all((x.get('lift') or 0) <= 0.35 for x in hops)
        for x in acts:
            t, d = x.get('t', 0.0), x.get('dur', x.get('cdur', 0.0)) or 0.0
            if any(k in x for k in MOVE_KEYS):
                out.append((st + t, st + t + d, 'move'))
                continue
            if isinstance(x.get('pose'), str) and (loop or x['pose'] in GESTURE_POSES) and not x.get('face')                     and not any(k in x for k in ('tip', 'reach', 'lift')):
                continue
            if 'lift' in x and not any(k in x for k in ('pose', 'face', 'tip', 'reach', 'turn')) and (x.get('ease') == 'smooth' or bounce):
                continue
            if any(k in x for k in ('pose', 'face', 'tip', 'reach', 'turn')) or ('lift' in x and x.get('ease') != 'smooth'):
                out.append((st + t, st + t + max(d, 0.35), 'react'))
    for x in sh.get('fx') or []:
        if x.get('auto'):
            continue
        t = x.get('t', 0.0)
        out.append((st + t, st + t + max(x.get('dur', 0.0) or 0.0, 0.4), 'react'))
    for x in sh.get('props') or []:
        if x.get('to'):
            t = x.get('tm', 0.0)
            out.append((st + t, st + t + (x.get('dur', 0.5) or 0.5), 'move'))
    cam = sh.get('cam') or {}
    for k in ('punch_t', 'shake_t'):
        if cam.get(k) is not None:
            out.append((st + cam[k], st + cam[k] + 0.3, 'react'))
    # движение цепочкой (мышь машет крыльями шагами по 0.12 с с паузами) это одно движение; одиночный короткий рывок
    # (письмо пролетело 0.35 с, мышь дёрнулась на 0.12 с) не держит план как ход, это реакция (заметка владельца №327:
    # «держит предмет и молчит» до ~0.5 с; часть 1 эпизода 1, пл.31-32 держались по 1.1-1.6 с)
    mv = sorted((a, b) for a, b, kind in out if kind == 'move')
    chains = []
    for a, b in mv:
        if chains and a <= chains[-1][1] + 0.35:
            chains[-1][1] = max(chains[-1][1], b)
        else:
            chains.append([a, b])
    out = [e for e in out if e[2] != 'move'] + [(a, b, 'move' if b - a >= 0.6 else 'react') for a, b in chains]
    return out


def voiced_end(ln):
    """конец голоса реплики в секундах источника: длина дубля без тишины в конце файла (silencedetect)"""
    if ln.get('stop') is not None:
        return ln['t'] + ln['stop']
    if not ln.get('voice') or not os.path.exists(ln['voice']):
        return ln['t'] + est_len(ln)
    dur = take_len(ln['voice'])
    tail = [g0 for g0, g1 in take_gaps(ln['voice']) if g1 >= dur - 0.02 and g0 < dur]
    return ln['t'] + (min(tail) if tail else dur)


def motion(src):
    """движение картинки источника по кадрам: ролик в сером 192x108, разбит на 16x12 блоков, у каждого блока средняя
    разница с прошлым кадром. Строка f: разница кадров f и f+1. Кэш edit/cache/motion/<id>-<размер>-<время>.npy:
    тот же ролик не декодируется второй раз (1-2 с на минуту ролика)."""
    import numpy as np
    if src.get('_motion') is not None:   # тест: движение задано числами
        return np.asarray(src['_motion'], np.float32)
    st = os.stat(src['video'])
    f = os.path.join(MOTION_DIR, f'{src["id"]}-{st.st_size}-{st.st_mtime_ns}.npy') if MOTION_DIR else None
    if f and os.path.exists(f):
        return np.load(f).astype(np.float32)
    W, H, BX, BY = 192, 108, 16, 12
    r = subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-i', src['video'], '-an', '-vf',
                        f'scale={W}:{H}:flags=area,format=gray', '-f', 'rawvideo', '-'], capture_output=True)
    if r.returncode:
        raise SystemExit(f'движение картинки {src["id"]}: ffmpeg {r.stderr[-300:]!r}')
    a = np.frombuffer(r.stdout, np.uint8).reshape(-1, H, W).astype(np.int16)
    d = np.abs(np.diff(a, axis=0)).astype(np.float32)
    blk = d.reshape(len(d), BY, H // BY, BX, W // BX).mean(axis=(2, 4)).reshape(len(d), -1)
    if f:
        os.makedirs(MOTION_DIR, exist_ok=True)
        for old in os.listdir(MOTION_DIR):
            if old.startswith(src['id'] + '-'):
                os.remove(os.path.join(MOTION_DIR, old))
        np.save(f, blk.astype(np.float16))
    return blk


def last_action(src, st, en, fps, act, pan):
    """момент (с), когда в плане [st, en) в последний раз что-то происходит в картинке; None: план стоит весь.
    Действие в кадре: какой-то блок изменился сильнее своего обычного уровня в этом плане на act (герой двинулся, сменил
    позу или лицо, брызги, частицы) или изменился весь кадр (камера едет: средняя разница от pan). Рябь воды, дыхание и
    медленный дрейф героя ниже порога: такой хвост для зрителя стоит («зависание», заметка владельца №314)."""
    import numpy as np
    blk = motion(src)
    F0, F1 = round(st * fps), min(round(en * fps), len(blk) + 1)
    B = blk[F0:F1 - 1]          # разницы внутри плана (без склейки на входе и выходе)
    if len(B) < 3:
        return None
    ex = (B - np.median(B, axis=0)).max(axis=1)
    on = np.nonzero((ex >= act) | (B.mean(axis=1) >= pan))[0]
    return (F0 + on[-1] + 2) / fps if len(on) else None


def still_runs(s, k, st, en, a0, b0, fps, minrun, lines=None, act=14.0, pan=2.0):
    """куски [x, y) плана k (st-en) внутри [a0, b0), где картинка стоит (last_action: ни героя, ни камеры), а реплика
    звучит, не короче minrun: (x, y, кто)"""
    import numpy as np
    blk = motion(s)
    F0, F1 = round(st * fps), round(en * fps)
    B = blk[F0:F1 - 1]
    if len(B) < 3:
        return []
    ex = (B - np.median(B, axis=0)).max(axis=1)
    moving = (ex >= act) | (B.mean(axis=1) >= pan)
    talk = [(x, voiced_end(ln), ln['who']) for x, y, ln in (speech(s) if lines is None else lines)]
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


def tighten(src, c, fps):
    """клип с "tighten": {"min": 0.8, "before": 0.25, "after": 0.45} режется по планам: у каждого плана тишина в начале
    и в конце (нет реплики и нет звука игры) длиннее min укорачивается до before перед первым звуком и after после
    последнего. Планы без единого звука (немое действие) не трогаются; план не короче 1.0 с. Соседние куски без среза
    между ними сливаются. Звук: реплики по длине дубля, звуки игры по моменту (фоновые длиннее 2 с не считаются).
    Хвост по картинке (заметка владельца №314, 27.11.2026: «моменты зависания 1-2 секунды, где ничего не происходит…
    заканчивания кадра или сцены можно» вырезать): если в конце плана картинка стоит дольше still.min (0.7 с) и реплики
    там нет, план кончается через still.after (0.4 с) после последнего действия в кадре (last_action), не раньше конца
    реплики + after и не короче shortest; звук игры в срезанном хвосте уходит вместе с ним (плеск, храп при стоящей
    картинке тоже «зависание»), а звук, начатый в последние 0.25 с, дозвучивает 0.3 с. Начало плана по картинке не
    режется. "still": false у tighten выключает правило; порог действия still.act (14), камеры still.pan (2.0)."""
    tg = c['tighten'] if isinstance(c['tighten'], dict) else {}
    MIN, BEF, AFT, SHORT = tg.get('min', 0.8), tg.get('before', 0.25), tg.get('after', 0.45), tg.get('shortest', 1.0)
    sv = tg.get('still', {})
    sv = None if sv is False or STILL_OFF else {'min': 0.7, 'after': 0.4, 'line': 0.3, 'gain': 0.15, 'act': 14.0, 'pan': 2.0,
                                                 **(sv if isinstance(sv, dict) else {})}
    p = src['plan']
    sp = speech(src)
    lines = [(a, voiced_end(ln)) for a, b, ln in sp]   # конец реплики по голосу дубля, не по длине файла (№317)
    busy = list(lines)
    pv = tg.get('voice', {})
    pv = None if pv is False or STILL_OFF else {'after': 0.25, 'move': 0.3, 'react': 0.6, 'gain': 0.1, 'establish': 1.5, 'silent': 0.7, 'end': 0.5, 'head': 0.1, 'hold': 1.5, 'gap': 0.85, 'speed': 1.6, 'speed_min': 0.6,
                                                 **(pv if isinstance(pv, dict) else {})}
    cues = (p.get('audio') or {}).get('cues', [])
    if src.get('actions'):   # звуки по действию (шаги, удары) тоже звук: тишина режется только вокруг них
        cues = action_module().apply(cues, src['actions'])
    short = []
    for q in cues:
        d = q.get('dur')
        if d is None or d <= 2:
            busy.append((q['t'], q['t'] + min(d or 0.4, 0.6)))
            short.append(q['t'])
    f0, f1 = clip_range(src, c, fps)
    A, B = f0 / fps, f1 / fps
    # без ролика (источник без картинки, тест) правило картинки молчит, а не падает
    has_picture = src.get('_motion') is not None or bool(src.get('video') and os.path.exists(src['video']))
    def guard(pb, floor):
        """рез не обрывает звук игры, начатый перед ним: рез переходит перед последним таким звуком (если не раньше floor), иначе
        звук один раз дозвучивает 0.3 с. Без цепочки: частые звуки (шаги, мокрые шлепки через 0.15 с) не тянут рез до
        конца плана (part12 пл.32, 27.11)"""
        near = [x for x in short if pb - 0.25 < x < pb]
        if not near:
            return pb
        ok = [x - 0.03 for x in near if x - 0.03 >= floor]
        return max(ok) if ok else max(near) + 0.3

    # немая каша (владелец 27.11 к x02, 3:13: «непонятно, что происходит… смело вырезать, если неинтересно»): ряд
    # планов без реплик между репликами клипа, который правило немого плана порезало бы на куски по 0.7 с, теряет
    # смысл; такой ряд убирается целиком, монтаж идёт от реплики к реплике. Ряд, где действие (ход, бросок,
    # падение) больше половины планов или летит предмет (мяч в игре, бросок), а немых реакций подряд нет, остаётся
    mute = set()
    # пустые «Hmm, hmm» жителей (заметка владельца №327, 28.11.2026: «пустые реакции без смысла»): план, где говорит
    # только житель таким звуком, убирается целиком
    if pv:
        for k, st in enumerate(src['starts']):
            sh = p['shots'][k]
            en = st + sh['dur']
            said = [ln for x, y, ln in sp if st <= x < en]
            if said and all(filler(ln) for ln in said) and not sh.get('establish') and A - 1e-6 <= st and en <= B + 1e-6 \
                    and not any(not filler(ln) and x < en and voiced_end(ln) > st for x, y, ln in sp):   # чужой голос через план: не трогать
                mute.add(k)
                FILLER_LOG.append((src['id'], k + 1, round(st, 3), round(en, 3)))
    if pv:
        def lineless(k):
            sh, st = p['shots'][k], src['starts'][k]
            en = st + sh['dur']
            return ('actors' in sh and not sh.get('establish') and A - 1e-6 <= st and en <= B + 1e-6
                    and not any(x < en and voiced_end(ln) > st for x, y, ln in sp))

        def quiet(k):
            return not any(kind == 'move' for _, _, kind in plan_events(p['shots'][k], src['starts'][k]))
        # ряд: подряд планы без реплик; каша, если в нём два немых плана реакций подряд или (от трёх планов) немых
        # реакций не меньше половины: x02 пл.3-7, потасовка, где реакции по 0.7 с перемежаются броском 0.6 с и
        # толчком 0.3 с (владелец: «непонятно, что происходит»)
        k = 0
        while k < len(src['starts']):
            j = k
            while j < len(src['starts']) and lineless(j):
                j += 1
            q = [quiet(i) for i in range(k, j)]
            flies = any(pr.get('to') for i in range(k, j) for pr in p['shots'][i].get('props') or [])   # мяч, бросок
            mushy = (any(x and y for x, y in zip(q, q[1:])) or (j - k >= 3 and 2 * sum(q) >= j - k)) and not flies
            if j - k >= 2 and mushy:
                r0, r1 = src['starts'][k], src['starts'][j - 1] + p['shots'][j - 1]['dur']
                if any(A <= x and voiced_end(ln) <= r0 + 0.05 for x, y, ln in sp) and any(r1 - 0.05 <= x < B for x, y, ln in sp):
                    mute.update(range(k, j))
                    RUN_LOG.append((src['id'], k + 1, j, round(r0, 3), round(r1, 3)))
            k = max(j, k + 1)
    pieces = []
    for k, st in enumerate(src['starts']):
        en = st + p['shots'][k]['dur']
        a0, b0 = max(st, A), min(en, B)
        if b0 - a0 <= 0.5 / fps or k in mute:
            continue
        inside = [(max(x, a0), min(y, b0)) for x, y in busy if y > a0 and x < b0]
        na, nb = a0, b0
        if inside:
            first, last = min(x for x, _ in inside), max(y for _, y in inside)
            na = first - BEF if first - a0 > MIN else a0
            nb = last + AFT if b0 - last > MIN else b0
        pic = b0
        if sv and b0 == en and has_picture:   # хвост плана по картинке (план кончается в этом клипе)
            la = last_action(src, st, en, fps, sv['act'], sv['pan'])
            la = na if la is None else la
            if b0 - la > sv['min']:
                # реплика в хвосте: конец по голосу дубля (тишина в конце файла не в счёт) + still.line (0.3 с)
                floor = max([la + 0.1, na + SHORT] + [voiced_end(ln) + 0.1 for x, y, ln in speech(src) if x < b0 and y > a0])
                pb = guard(max([la + sv['after'], na + SHORT] + [voiced_end(ln) + sv['line'] for x, y, ln in speech(src) if x < b0 and y > a0]), floor)
                pic = min(pb, b0)
        sh = p['shots'][k]
        low = SHORT   # нижняя граница длины этого плана
        if pv and 'actors' in sh:
            # Правила владельца 27.11.2026 (заметки №317, №321: «всё, где нет голоса или нового действия, скучно»):
            # пауза между репликами около 0.3 с (хвост voice.after 0.25 с + начало voice.head 0.1 с), немая реакция
            # после голоса до voice.react (0.6 с), немой план из одних реакций voice.silent (0.7 с), последний немой план
            # сцены voice.end (0.5 с). Ход и полёт предмета держатся до конца + voice.move (0.3 с). Покачивание (sway),
            # качание на воде и дыхание (lift с ease smooth), храп действием не считаются (plan_events)
            evs = [e for e in plan_events(sh, st) if e[0] < en]
            V = [voiced_end(ln) for x, y, ln in sp if x < b0 and voiced_end(ln) > a0]
            Vm = max(V) if V else None
            starts_line = [x for x, y, ln in sp if a0 - 1e-6 <= x < b0]
            silent = Vm is None and not any(kind == 'move' for _, _, kind in evs) and not sh.get('establish')
            # немой план-повтор между репликами убирается целиком (владелец 27.11 по пробе №4, «на 19 секунде тоже можно
            # обрезать», part12 пл.10: JJ и сестра снова вздрагивают, испуг уже был в пл.9; между голосами ~1.1 с):
            # немой план из одних реакций стоит между двумя репликами (голос кончился не раньше 1.5 с до него, следующий
            # начинается не позже 1.2 с после) и ни у кого нет нового лица против прошлого плана. Ход, падение, удар
            # (движение плана) и новое лицо (смех после испуга) остаются
            if silent and a0 == st and b0 == en and 0 < k < len(p['shots']) - 1 and en < B - 0.5 / fps \
                    and any(st - 1.5 <= voiced_end(ln) <= st + 0.05 for x, y, ln in sp) \
                    and any(en - 0.05 <= x <= en + 1.2 for x, y, ln in sp) and repeats_faces(p['shots'][k - 1], sh):
                DROP_LOG.append((src['id'], k + 1, round(st, 3), round(en, 3)))
                continue
            # начало плана: за voice.head до первой реплики, действия или звука, если голос не идёт через склейку
            if a0 == st and not sh.get('establish') and (starts_line or silent) \
                    and not any(x < a0 + 0.05 and y > a0 for x, y in lines):
                firsts = starts_line + [e0 for e0, e1, kind in evs if e0 > st + 0.02] + [x for x in short if a0 <= x < b0]
                if firsts:
                    na = max(a0, min(firsts) - pv['head'])
            if b0 == en:
                if silent:
                    # немой план из одних реакций: самая первая, самая смешная часть (заметка №321: part12 пл.33, три
                    # реакции подряд 1.8 с без голоса); в конце сцены ещё короче
                    low = pv['end'] if en >= B - 1.5 / fps else pv['silent']
                    pb = na + low
                else:
                    keep = [Vm + pv['after']] if V else []
                    for e0, e1, kind in evs:   # держит только действие, начатое после голоса (под голосом его уже видели)
                        if Vm is not None and e0 < Vm - 0.05:
                            continue
                        if kind == 'move':   # немое действие после голоса не дольше voice.hold (1.5 с) от голоса (№324)
                            keep.append(min(e1 + pv['move'], Vm + pv['hold']) if Vm is not None else e1 + pv['move'])
                        else:
                            keep.append(min(e1 + pv['move'], e0 + pv['react']))
                    low = pv['establish'] if sh.get('establish') else SHORT
                    pb = guard(max(keep + [na + low]), max([na + low] + ([Vm + 0.1] if V else [])))
                    if Vm is None:
                        pb = min(pb, nb)
                pb = min(pb, b0)
                if pb < nb - pv['gain']:
                    VOICE_LOG.append((src['id'], k + 1, round(nb, 3), round(pb, 3)))
                elif pb > nb + pv['gain']:
                    VOICE_EXT.append((src['id'], k + 1, round(nb, 3), round(pb, 3)))
                nb = pb
        if pic < nb - (sv['gain'] if sv else 0):   # срез меньше still.gain (0.15 с) не стоит склейки
            STILL_LOG.append((src['id'], k + 1, round(nb, 3), round(pic, 3)))
            nb = pic
        if (na, nb) != (a0, b0):
            if nb - na < low:   # не короче low (1 с; немой план 0.7, в конце сцены 0.5): добираем поровну в пределах плана
                pad = (low - (nb - na)) / 2
                na, nb = max(a0, na - pad), min(b0, nb + pad)
            a0, b0 = na, nb
        # немая пауза между двумя репликами внутри плана (заметка владельца №324: «махает руками, ничего не происходит,
        # ничего не говорят»): от голоса до следующей реплики дольше voice.gap (0.85 с), в паузе ни хода, ни настоящей
        # реакции (жест-петля не в счёт): пауза вырезается, остаётся voice.after (0.25 с) после голоса и voice.head
        # (0.1 с) до реплики; кусок после реза идёт с наездом ×1.1 (наезд через раз), чтобы скачок в плане был склейкой
        cuts = []
        if pv and 'actors' in sh:
            evs = plan_events(sh, st)
            own = sorted((x, voiced_end(ln)) for x, y, ln in sp if a0 <= x < b0)
            for (x1, e1), (x2, _) in zip(own, own[1:]):
                g0 = e1 + pv['after']
                for q0, q1, kind in evs:
                    if kind == 'react' and e1 - 0.05 <= q0 < x2:
                        g0 = max(g0, min(q1 + pv['move'], q0 + pv['react']))
                g1 = x2 - pv['head']
                moving = any(kind == 'move' and q0 < g1 and q1 > g0 for q0, q1, kind in evs)
                talking = any(x < g1 and voiced_end(ln) > g0 for x, y, ln in sp)
                if x2 - e1 >= pv['gap'] and g1 - g0 >= 0.4 and not moving and not talking and a0 < g0 < g1 < b0:
                    cuts.append((g0, g1))
        segs, pos = [], a0
        for g0, g1 in cuts:
            segs.append([pos, g0])
            pos = g1
            GAP_LOG.append((src['id'], k + 1, round(g0, 3), round(g1, 3)))
        segs.append([pos, b0])
        # немое движение без голоса (заметка владельца №327, 28.11.2026: «летучая мышь как-то медленно прилетает…
        # моменты, в которых ничего не происходит, можно ускорить»): ход, подход, полёт предмета в куске без голоса
        # (голос плана ± 0.15 с) от voice.speed_min (0.6 с) идёт быстрее в voice.speed (1.6) раза; голос никогда (C2)
        fast = []
        if pv and pv.get('speed', 1) > 1 and 'actors' in sh:
            mv = sorted((max(q0, a0), min(q1, b0)) for q0, q1, kind in plan_events(sh, st) if kind == 'move' and q1 > a0 and q0 < b0)
            busy_v = [(x - 0.15, voiced_end(ln) + 0.15) for x, y, ln in sp if x < b0 and voiced_end(ln) > a0]
            for m0, m1 in mv:
                if fast and m0 <= fast[-1][1] + 0.1:
                    fast[-1][1] = max(fast[-1][1], m1)
                else:
                    fast.append([m0, m1])
            out_f = []
            for m0, m1 in fast:
                cur = [[m0, m1]]
                for v0, v1 in busy_v:
                    nxt = []
                    for u0, u1 in cur:
                        if v1 <= u0 or v0 >= u1:
                            nxt.append([u0, u1])
                        else:
                            if v0 > u0:
                                nxt.append([u0, v0])
                            if v1 < u1:
                                nxt.append([v1, u1])
                    cur = nxt
                out_f += [u for u in cur if u[1] - u[0] >= pv['speed_min']]
            fast = out_f
        for i_, (x0, x1) in enumerate(segs):
            parts_ = [[x0, x1, 1.0]]
            for f0_, f1_ in fast:
                nxt = []
                for u0, u1, sp_ in parts_:
                    if sp_ != 1.0 or f1_ <= u0 or f0_ >= u1:
                        nxt.append([u0, u1, sp_])
                        continue
                    if f0_ > u0:
                        nxt.append([u0, f0_, 1.0])
                    nxt.append([max(u0, f0_), min(u1, f1_), pv['speed']])
                    if f1_ < u1:
                        nxt.append([f1_, u1, 1.0])
                parts_ = nxt
            for j_, (u0, u1, sp_) in enumerate(parts_):
                z_ = i_ % 2 == 1
                if sp_ != 1.0:
                    SPEED_LOG.append((src['id'], k + 1, round(u0, 3), round(u1, 3)))
                if pieces and abs(pieces[-1][1] - u0) < 0.5 / fps and pieces[-1][2] == z_ and pieces[-1][3] == sp_ and (i_ == 0 or j_ > 0):
                    pieces[-1][1] = u1
                else:
                    pieces.append([u0, u1, z_, sp_])
    # (a piece that holds no whole frame is dropped: a scene that ends half a frame into the next shot left a piece of
    # 0.017 s, «пустой» stopped the check of the whole list; half a frame of picture is nothing to keep)
    pieces = [(x, y, z, v) for x, y, z, v in pieces if round(y * fps) - round(x * fps) >= (2 if v != 1.0 else 1)]
    note = c.get('note', '')
    return [{'src': c['src'], 'in': x, 'out': y, 'note': (note + ' ' if note else '') + 'сжато', '_edl_n': c['_edl_n'], **({'_zoom': True} if z else {}),
             **({'_speed': v} if v != 1.0 else {})} for x, y, z, v in pieces]


def freeze(edl_file, edl):
    """--freeze: план каждого источника из папки сцены (источник строкой или {"scene": ...}) замораживается в
    edit/plans/<id>.json, если ролик нарисован по нему (длины сходятся до 2.5 кадра); источник в листе становится
    {"scene", "video", "plan"} (прочие ключи источника остаются). Разошлись (перерисовка идёт): прежний замороженный план
    остаётся, это сказано, код 1. Повторный --freeze после правки аниматора берёт новый план той же папки сам."""
    fps = edl.get('fps', 30)
    edit = os.path.dirname(edl_file)
    os.makedirs(os.path.join(edit, 'plans'), exist_ok=True)
    bad, new, same = [], [], 0
    for sid, spec in edl['sources'].items():
        d = spec if isinstance(spec, str) else spec.get('scene')
        if not d:
            continue
        video, plan = os.path.join(rel(d), f'{sid}.mp4'), os.path.join(rel(d), 'plan.json')
        if not os.path.exists(video) or not os.path.exists(plan):
            bad.append(f'{sid}: нет {video if not os.path.exists(video) else plan}')
            continue
        raw = open(plan, 'rb').read()
        p = json.loads(raw.decode('utf-8'))
        t, vlen = sum(s['dur'] for s in p.get('shots', [])), probe_dur(video)
        if abs(t - vlen) > 2.5 / fps:
            bad.append(f'{sid}: план {t:.2f} с, ролик {vlen:.2f} с: ролик нарисован не по нынешнему плану (перерисовка идёт?), '
                       f'замороженный план не тронут')
            continue
        fz = os.path.join(edit, 'plans', f'{sid}.json')
        if os.path.exists(fz) and open(fz, 'rb').read() == raw:
            same += 1
        else:
            open(fz, 'wb').write(raw)
            new.append(sid)
        spec = {} if isinstance(spec, str) else dict(spec)
        spec.update({'scene': d, 'video': os.path.relpath(video, ROOT).replace('\\', '/'), 'plan': os.path.relpath(fz, ROOT).replace('\\', '/')})
        edl['sources'][sid] = spec
    b = open(edl_file, 'rb').read()
    s = json.dumps(edl, indent=1, ensure_ascii=False) + '\n'
    open(edl_file, 'wb').write((s.replace('\n', '\r\n') if b'\r\n' in b else s).encode('utf-8'))
    print(f'заморожено заново {len(new)} ({", ".join(new) or "-"}), без изменений {same}, не заморожено {len(bad)}')
    for x in bad:
        print('  ', x)
    return 1 if bad else 0


def gate(film):
    """Ворота монтажа (правило владельца 25.11.2026: монтаж только после принятого финального рендера анимации):
    review.mjs gate --for montage, код 0 можно, иначе причина и выход с тем же кодом (6), ничего не собрано."""
    r = subprocess.run(['node', os.path.join(ROOT, 'studio', 'bin', 'review.mjs'), 'gate', '--ep', film, '--for', 'montage'],
                       cwd=ROOT, capture_output=True, text=True, encoding='utf-8', errors='replace')
    if r.returncode != 0:
        sys.stderr.write((r.stdout + r.stderr).strip() + '\n')
        sys.stderr.write('cut.py: монтаж не собран (сверка листа без сборки: --check)\n')
        raise SystemExit(r.returncode)


def main():
    a = sys.argv[1:]
    if not a or a[0].startswith('--'):
        raise SystemExit(__doc__)
    edl_file = rel(a[0])
    edl = json.load(open(edl_file, encoding='utf-8'))
    if '--freeze' in a:
        raise SystemExit(freeze(edl_file, edl))
    if '--check' not in a:
        if not edl.get('film'):
            raise SystemExit(f'{edl_file}: нет "film" (по нему ворота монтажа ищут решение об анимации)')
        gate(edl['film'])
    fps = edl.get('fps', 30)
    W, H = edl.get('size', [1920, 1080])
    edit = os.path.dirname(edl_file)
    name = a[a.index('--out') + 1] if '--out' in a else edl.get('name', 'montage')
    cache = os.path.join(edit, 'cache')
    os.makedirs(cache, exist_ok=True)
    global MOTION_DIR, STILL_OFF
    MOTION_DIR = os.path.join(cache, 'motion')
    STILL_OFF = '--no-still' in a
    src = load_sources(edl)
    attach_actions(edl, src, edit)
    attach_voice_add(edl, src, edit)   # после звуков по действию: слой сверяется с планом аниматора без реплик монтажа

    # 1. клипы по кадрам и сверка резов с репликами; клип с "tighten" раскладывается на сжатые куски
    wanted = []
    for i, c in enumerate(edl['clips']):
        c = {**c, '_edl_n': i + 1}
        wanted += tighten(src[c['src']], c, fps) if c.get('tighten') else [c]
    # J-склейка (координатор 28.11.2026 к заметке владельца №327, «летучая мышь медленно прилетает»): "jcut": [{"src",
    # "t": начало куска в источнике, "lead": с}]: картинка куска начинается на lead позже (мышь уже близко), его звук
    # (реплика) на lead раньше, поверх конца прошлого куска; длины не меняются, голос не ускоряется и не режется
    for j in edl.get('jcut', []):
        i_ = next((i for i, c in enumerate(wanted) if c['src'] == j['src'] and abs(c.get('in', -1) - j['t']) < 0.05), None)
        if i_ is None or i_ == 0 or wanted[i_ - 1]['src'] != j['src'] or wanted[i_ - 1].get('_speed') or wanted[i_].get('_speed'):
            raise SystemExit(f'J-склейка {j}: нет куска с началом {j["t"]} с после куска того же источника (без ускорения)')
        prev, cur = wanted[i_ - 1], wanted[i_]
        wanted[i_ - 1] = {**prev, '_aout': prev['out'] - j['lead']}
        wanted[i_] = {**cur, 'in': cur['in'] + j['lead'], '_ain': cur['in'], 'cut_line': True}   # (вход картинки внутри реплики, звук цел)
    first_of = {}
    clips, problems, t = [], [], 0.0
    ranges = [clip_range(src[c['src']], c, fps) for c in wanted]
    for i, c in enumerate(wanted):
        first_of.setdefault(c['_edl_n'], i)
        s = src[c['src']]
        f0, f1 = ranges[i]
        # стык с соседним клипом того же источника встык (выход одного = вход другого) звук не режет: не проверяется
        joined_in = i > 0 and wanted[i - 1]['src'] == c['src'] and ranges[i - 1][1] == f0
        joined_out = i + 1 < len(wanted) and wanted[i + 1]['src'] == c['src'] and ranges[i + 1][0] == f1
        for edge, fr in (('вход', f0), ('выход', f1)):
            if fr in (0, round(s['dur'] * fps)) or c.get('cut_line') or (edge == 'вход' and joined_in) or (edge == 'выход' and joined_out):
                continue
            p = cut_problem(s, fr / fps)
            if p:
                problems.append(f'клип {c["_edl_n"]} ({c["src"]}) {edge}: {p}')
        n = f1 - f0 if not c.get('_speed') else max(1, int((f1 - f0) / c['_speed']))   # кадров в монтаже
        clips.append({'n': i + 1, 'edl': c['_edl_n'], 'src': c['src'], 'f0': f0, 'f1': f1, 'in': f0 / fps, 'out': f1 / fps, 't0': t, 't1': t + n / fps, 'note': c.get('note', ''),
                      'mf': n, **({'zoom': True} if c.get('_zoom') else {}), **({'speed': c['_speed']} if c.get('_speed') else {}),
                      **({'ain': c['_ain']} if c.get('_ain') is not None else {}), **({'aout': c['_aout']} if c.get('_aout') is not None else {}),
                      **({'mute': True} if c.get('mute') else {}), **({'say': c['say']} if c.get('say') else {})})   # "mute": кадр-вспышка без голоса своего плана (крючок, №328)
        t += n / fps
    total = t
    # музыка может стоять на начале клипа («clip»: номер клипа с 1): после срезов её время пересчитывается само;
    # «clip» и «src_t» (секунда источника клипа): смена внутри клипа, в срезанной паузе на начале следующего куска
    # смена трека по центру склейки ("music_center": true): новый трек входит за music_xfade/2 до склейки, старый уходит
    # через столько же после неё, рез сцены не звучит обрывом музыки (владелец 27.11: «резко меняется музыка… нужно, чтобы
    # все органично было, это же один видос»)
    half = edl.get('music_xfade', 0.4) / 2 if edl.get('music_center') else 0.0
    for m in edl.get('music', []):
        if 'clip' in m:
            t0 = clips[first_of[m['clip']]]['t0']
            m['at'] = round(max(0.0, t0 - half) if t0 > 0 else 0.0, 3)
            if m.get('src_t') is not None:
                k = next((c for c in clips if c['edl'] == m['clip'] and c['out'] > m['src_t']), None)
                if k is None:
                    raise SystemExit(f'музыка {m}: секунда {m["src_t"]} за концом клипа {m["clip"]}')
                m['at'] = round(k['t0'] + max(0.0, m['src_t'] - k['in']) / k.get('speed', 1.0), 3)
    print(f'клипов {len(clips)}, длина {int(total // 60)}:{total % 60:04.1f} ({total:.1f} с), источников {len(src)}')
    if SPEED_LOG:
        print(f'немого движения ускорено ×1.6 (№327): {len(SPEED_LOG)} мест, {sum(y - x for _, _, x, y in SPEED_LOG):.1f} с источника, '
              f'выиграно {sum((y - x) * (1 - 1 / 1.6) for _, _, x, y in SPEED_LOG):.1f} с')
    if FILLER_LOG:
        print(f'планов с пустым «Hmm» жителей убрано (№327): {len(FILLER_LOG)}, {sum(y - x for _, _, x, y in FILLER_LOG):.1f} с'
              + (': ' + ', '.join(f'{sid} пл.{k}' for sid, k, _, _ in FILLER_LOG) if '--still' in a else ''))
    if GAP_LOG:
        print(f'немых пауз между репликами внутри плана вырезано (№324): {len(GAP_LOG)}, {sum(y - x for _, _, x, y in GAP_LOG):.1f} с')
    if RUN_LOG:
        print(f'немых рядов реакций между репликами убрано (каша): {len(RUN_LOG)}, {sum(y - x for _, _, _, x, y in RUN_LOG):.1f} с'
              + (': ' + ', '.join(f'{sid} пл.{k0}-{k1}' for sid, k0, k1, _, _ in RUN_LOG) if '--still' in a else ''))
    if DROP_LOG:
        print(f'немых планов-повторов между репликами убрано: {len(DROP_LOG)}, {sum(y - x for _, _, x, y in DROP_LOG):.1f} с'
              + (': ' + ', '.join(f'{sid} пл.{k}' for sid, k, _, _ in DROP_LOG) if '--still' in a else ''))
    if VOICE_LOG:
        print(f'хвостов, срезанных по голосу и событиям плана (№317): {len(VOICE_LOG)}, срезано {sum(x - y for _, _, x, y in VOICE_LOG):.1f} с')
        if '--still' in a:
            for sid, k, x, y in VOICE_LOG:
                print(f'   {sid} план {k}: по голосу {x:.2f} -> {y:.2f} с (-{x - y:.2f})')
    if STILL_LOG:
        cut_s = sum(x - y for _, _, x, y in STILL_LOG)
        print(f'хвостов, срезанных по картинке (стоит, реплики нет): {len(STILL_LOG)}, срезано {cut_s:.1f} с')
        if '--still' in a:
            for sid, k, x, y in STILL_LOG:
                print(f'   {sid} план {k}: конец {x:.2f} -> {y:.2f} с (-{x - y:.2f})')
    for p in problems:
        print('  РЕЗ ПО СЛОВУ:', p)
    if problems:
        raise SystemExit(f'{len(problems)} резов посреди реплики: сдвинь вход/выход в паузу или поставь "cut_line": true с причиной')

    # план монтажа: планы источников в пределах клипов (обрезанные), реплики со сдвигом
    plan_out = {'id': f'{edl.get("film", "film")}-montage', 'fps': fps, 'width': W, 'height': H, 'shots': [], 'lines': [], '_scenes': [], '_clips': clips}
    for c in clips:
        s = src[c['src']]
        p = s['plan'] or {}
        first = len(plan_out['shots']) + 1
        for k, st in enumerate(s['starts']):
            a0, b0 = max(st, c['in']), min(st + p['shots'][k]['dur'], c['out'])
            if b0 - a0 > 0.5 / fps:   # кусочек соседнего плана меньше полукадра от округления по кадрам не считается
                d_ = (b0 - a0) / c.get('speed', 1.0)
                last = plan_out['shots'][-1] if plan_out['shots'] else None
                if last and last.get('_src') == [c['src'], k + 1] and last.get('_f1') == c['f0'] and a0 == c['in']:
                    last['dur'] = round(last['dur'] + d_, 4)   # тот же план встык (смена скорости): не склейка
                    last['_f1'] = c['f1']
                    continue
                sh = {kk: vv for kk, vv in p['shots'][k].items() if kk in ('cam', 'dur')}
                sh['dur'] = round(d_, 4)
                sh['_src'] = [c['src'], k + 1]
                sh['_f1'] = c['f1']
                plan_out['shots'].append(sh)
        if not s['starts']:
            plan_out['shots'].append({'dur': round(c['out'] - c['in'], 4), '_src': [c['src'], 0]})
        for ln in p.get('lines', []):
            if c['in'] - 1e-3 <= ln['t'] < c['out']:
                plan_out['lines'].append({**{k: v for k, v in ln.items() if k in ('who', 'text', 'voice')}, 't': round((ln['t'] - c['in']) / c.get('speed', 1.0) + c['t0'], 3)})
        plan_out['_scenes'].append({'id': f'{c["n"]}:{c["src"]}', 't0': round(c['t0'], 3), 't1': round(c['t1'], 3), 'shot0': first, 'shot1': len(plan_out['shots'])})
    # перебивки картинкой (J/L-склейка): кадры другого места источника поверх монтажа, звук монтажа не меняется.
    # "inserts": [{"over": {"src": "x05", "t": 34.2}, "src": "x05", "in": 50.1, "out": 51.1, "note": "реакция Майки"}]:
    # с момента 34.2 с источника x05 (там, где он стоит в монтаже) на 1.0 с идёт картинка x05 50.1-51.1
    inserts = []
    for k, ins in enumerate(edl.get('inserts', []), 1):
        o = ins['over']
        host = next((c for c in clips if c['src'] == o['src'] and c['in'] - 1e-6 <= o['t'] < c['out'] and not c.get('speed')), None)
        if not host:
            raise SystemExit(f'перебивка {k}: момент {o["src"]} {o["t"]} с не вошёл в монтаж')
        F = round((host['t0'] + o['t'] - host['in']) * fps)
        n = round((ins['out'] - ins['in']) * fps)
        if F + n > round(host['t1'] * fps):
            raise SystemExit(f'перебивка {k}: длиннее остатка клипа {host["n"]} ({host["src"]})')
        if ins['src'] not in src:
            raise SystemExit(f'перебивка {k}: нет источника {ins["src"]}')
        inserts.append({'k': k, 'F': F, 'n': n, 'src': ins['src'], 'f0': round(ins['in'] * fps), 'note': ins.get('note', '')})
    inserts.sort(key=lambda x: x['F'])
    for x, y in zip(inserts, inserts[1:]):
        if x['F'] + x['n'] > y['F']:
            raise SystemExit(f'перебивки {x["k"]} и {y["k"]} накладываются')
    if inserts:
        # в плане монтажа перебивка режет план, поверх которого стоит: склейки для темпа считаются по картинке
        shots, t = [], 0.0
        for sh in plan_out['shots']:
            a0, b0 = t, t + sh['dur']
            cuts = [x for x in inserts if a0 - 1e-6 <= x['F'] / fps < b0]
            pos = a0
            for x in cuts:
                s0, s1 = x['F'] / fps, (x['F'] + x['n']) / fps
                if s0 - pos > 0.5 / fps:
                    shots.append({**sh, 'dur': round(s0 - pos, 4)})
                shots.append({'dur': round(s1 - s0, 4), 'cam': {'rig': 'close'}, '_src': [x['src'], 'перебивка']})
                pos = s1
            if b0 - pos > 0.5 / fps:
                shots.append({**sh, 'dur': round(b0 - pos, 4)})
            t = b0
        plan_out['shots'] = shots
        plan_out['_inserts'] = inserts
        print(f'перебивок картинкой: {len(inserts)}')
    # наезд ×1.1 на стоящую картинку под репликой (координатор 27.11.2026 к заметке владельца №314: картинка стоит,
    # пока звучит реплика, «зависание»): у куска плана, где картинка стоит под репликой от punch.min (1.5 с), через
    # punch.lead (0.5 с) после начала стоянки кадр резко кадрируется на ×1.1 до конца плана (больше ×1.1 1080p мылится,
    # заметка владельца №6). Не трогаются: место под перебивкой, надпись на экране (captions плана), кусок короче
    # punch.shortest (0.6 с). "punch": false у листа выключает; --no-still тоже.
    PZ = edl.get('punch', {})   # {"zoom", "min", "lead", "shortest", "long": 3.0, "every": 2.2}
    punches = []
    if PZ is not False and not STILL_OFF:
        PZ = {'zoom': 1.1, 'min': 1.5, 'lead': 0.5, 'shortest': 0.6, 'long': 3.0, 'every': 2.2, **(PZ if isinstance(PZ, dict) else {})}
        for c in clips:
            s = src[c['src']]
            if c.get('speed'):   # ускоренный кусок без наезда
                continue
            if c.get('zoom'):   # кусок после вырезанной немой паузы внутри плана (№324): весь с наездом, скачок как склейка
                M0 = round(c['t0'] * fps)
                if not any(x['F'] < M0 + c['f1'] - c['f0'] and M0 < x['F'] + x['n'] for x in inserts):
                    punches.append({'clip': c['n'], 'src': c['src'], 'shot': None, 'f0': c['f0'], 'f1': c['f1'], 'M0': M0,
                                    'M1': M0 + c['f1'] - c['f0'], 'who': '', 'still': 0.0, 'gap': True})
                continue
            if not s.get('plan') or not os.path.exists(s['video']):
                continue
            caps = [(x['t0'] - 0.2, x['t1'] + 0.2) for x in s['plan'].get('captions', []) or []]
            lines = speech(s)
            for k, st in enumerate(s['starts']):
                en = st + s['plan']['shots'][k]['dur']
                a0, b0 = max(st, c['in']), min(en, c['out'])
                if b0 - a0 < PZ['min']:
                    continue
                for x0, x1, who in still_runs(s, k, st, en, a0, b0, fps, PZ['min'], lines):
                    p0, p1 = round((x0 + PZ['lead']) * fps), min(round(b0 * fps), c['f1'])
                    if (p1 - p0) / fps < PZ['shortest'] or any(y0 < p1 / fps and p0 / fps < y1 for y0, y1 in caps):
                        continue
                    M0 = round(c['t0'] * fps) + p0 - c['f0']
                    M1 = M0 + p1 - p0
                    if any(x['F'] < M1 and M0 < x['F'] + x['n'] for x in inserts):
                        continue
                    punches.append({'clip': c['n'], 'src': c['src'], 'shot': k + 1, 'f0': p0, 'f1': p1, 'M0': M0, 'M1': M1,
                                    'who': who, 'still': round(x1 - x0, 2)})
                    break
        # длинный план под репликой (координатор 28.11.2026 к заметке владельца №327: «темп даём картинкой… смена картинки
        # примерно каждые 2 с»): кусок плана с голосом дольше punch.long (3 с) делится на доли по ~punch.every (2.2 с), каждая
        # вторая доля с наездом ×1.1; голос не трогается, склейка по картинке. Не там, где уже наезд или перебивка
        if PZ.get('long', 3.0):
            for c in clips:
                s = src[c['src']]
                if c.get('speed') or c.get('zoom') or not s.get('plan'):
                    continue
                lines = speech(s)
                for k, st in enumerate(s['starts']):
                    en = st + s['plan']['shots'][k]['dur']
                    a0, b0 = max(st, c['in']), min(en, c['out'])
                    if b0 - a0 < PZ.get('long', 3.0) or not any(x < b0 and voiced_end(ln) > a0 for x, y, ln in lines):
                        continue
                    n = max(2, round((b0 - a0) / PZ.get('every', 2.2)))
                    edges = [round((a0 + (b0 - a0) * j / n) * fps) for j in range(n + 1)]
                    for j in range(1, n, 2):
                        p0, p1 = edges[j], edges[j + 1]
                        M0 = round(c['t0'] * fps) + p0 - c['f0']
                        M1 = M0 + p1 - p0
                        if p1 - p0 < round(0.6 * fps) or any(z['clip'] == c['n'] and z['f0'] < p1 and p0 < z['f1'] for z in punches) \
                                or any(x['F'] < M1 and M0 < x['F'] + x['n'] for x in inserts):
                            continue
                        punches.append({'clip': c['n'], 'src': c['src'], 'shot': k + 1, 'f0': p0, 'f1': p1, 'M0': M0, 'M1': M1,
                                        'who': '', 'still': 0.0, 'long': True})
            punches.sort(key=lambda z: (z['clip'], z['f0']))
        if punches:
            shots, t = [], 0.0
            for sh in plan_out['shots']:
                a0, b0 = t, t + sh['dur']
                if (sh.get('_src') or [None, None])[1] == 'перебивка':
                    shots.append(sh)
                    t = b0
                    continue
                cuts_ = sorted({e / fps for z in punches for e in (z['M0'], z['M1']) if a0 + 0.5 / fps < e / fps < b0 - 0.5 / fps})
                pos = a0
                for e in cuts_ + [b0]:
                    zoomed = any(z['M0'] / fps <= pos + 1e-6 < z['M1'] / fps for z in punches)
                    shots.append({**sh, 'dur': round(e - pos, 4), **({'_src': [sh.get('_src', [None])[0], 'наезд']} if zoomed else {})})
                    pos = e
                t = b0
            plan_out['shots'] = shots
            plan_out['_punches'] = punches
            still = [z for z in punches if not z.get('gap') and not z.get('long')]
            if any(z.get('long') for z in punches):
                print(f'наездов в длинных планах под репликой (смена картинки ~2 с): {sum(1 for z in punches if z.get("long"))}')
            print(f'наездов ×{PZ["zoom"]} на стоящую картинку под репликой: {len(still)} (стоит {sum(z["still"] for z in still):.1f} с)'
                  + (f', на кусках после вырезанной паузы: {sum(1 for z in punches if z.get("gap"))}' if any(z.get('gap') for z in punches) else ''))
            if '--still' in a:
                for z in [z for z in punches if not z.get('gap') and not z.get('long')]:
                    print(f'   {z["src"]} план {z["shot"]}: {z["f0"] / fps:.2f}-{z["f1"] / fps:.2f} с ({z["who"]}, стоит {z["still"]} с)')
    if '--plan-out' in a:
        po = rel(a[a.index('--plan-out') + 1])
        json.dump(plan_out, open(po, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
        print('план монтажа:', po)
    if '--check' in a:
        return

    # 2. картинка: клипы по кадрам (с перебивками поверх), склейка встык
    def segment(sid, f0, f1, zoom=None, speed=None, mf=None):
        s = src[sid]
        zk = f'|z{zoom}' if zoom else ''   # (кэш прежних кусков без наезда не сбрасывается)
        zk += f'|v{speed}|{mf}' if speed else ''
        key = hashlib.sha1(f'{s["video"]}|{os.path.getmtime(s["video"])}|{f0}|{f1}|{W}x{H}{zk}'.encode()).hexdigest()[:12]
        f = os.path.join(cache, f'clip-{sid}-{f0}-{f1}-{key}.mp4')
        if not os.path.exists(f):
            crop = f'crop=trunc(iw/{zoom}/2)*2:trunc(ih/{zoom}/2)*2,' if zoom else ''
            fast = f'setpts=(PTS-STARTPTS)/{speed},' if speed else ''
            run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-ss', f'{f0 / fps:.4f}', '-i', s['video'], '-frames:v', str(mf if speed else f1 - f0), '-an',
                 '-vf', f'{fast}{crop}scale={W}:{H}:flags=lanczos,fps={fps},format=yuv420p', '-c:v', 'libx264', '-preset', 'medium', '-crf', '16', '-r', str(fps), f + '.tmp.mp4'])
            os.replace(f + '.tmp.mp4', f)
        return f

    def pieces_of(c, a, b):
        """кадры источника [a, b) клипа c кусками: с наездом и без"""
        out, pos = [], a
        for z in punches:
            z0, z1 = max(z['f0'], pos), min(z['f1'], b)
            if z['clip'] != c['n'] or z1 <= z0:
                continue
            if z0 > pos:
                out.append(segment(c['src'], pos, z0))
            out.append(segment(c['src'], z0, z1, PZ['zoom']))
            pos = z1
        if b > pos:
            out.append(segment(c['src'], pos, b))
        return out

    parts = []
    for c in clips:
        if c.get('speed'):   # ускоренный кусок целиком одним отрезком (перебивок и наездов на нём нет)
            parts.append(segment(c['src'], c['f0'], c['f1'], speed=c['speed'], mf=c['mf']))
            continue
        M0 = round(c['t0'] * fps)
        pos = c['f0']
        for x in inserts:
            if M0 <= x['F'] < M0 + (c['f1'] - c['f0']):
                at = c['f0'] + (x['F'] - M0)
                if at > pos:
                    parts += pieces_of(c, pos, at)
                parts.append(segment(x['src'], x['f0'], x['f0'] + x['n']))
                pos = at + x['n']
        if c['f1'] > pos:
            parts += pieces_of(c, pos, c['f1'])
    lst = os.path.join(cache, f'{name}.concat.txt')
    open(lst, 'w', encoding='utf-8').write(''.join(f"file '{p.replace(os.sep, '/')}'\n" for p in parts))
    video = os.path.join(cache, f'{name}.video.mp4')
    run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', video])
    nf = frames_of(video)
    want = sum(c['mf'] for c in clips)
    if nf != want:
        raise SystemExit(f'в склейке {nf} кадров вместо {want}')

    # 3. звук: голоса и звуки по клипам, музыка поверх, громкость
    tracks = {}
    # (дорожка каждого источника подключается один раз и делится asplit, фильтр пишется в файл: 27.11 лист в 444
    # куска дал командную строку длиннее предела Windows, WinError 206, после 8 минут сборки картинки)
    for kind in ('voices', 'cues'):
        ins, fc, idx = [], [], {}
        for c in clips:
            if c['src'] not in idx:
                idx[c['src']] = len(idx)
                ins += ['-i', stems(src[c['src']], cache)[kind]]
        uses = {sid: [i for i, c in enumerate(clips) if c['src'] == sid] for sid in idx}
        says = {}   # "say": {"take", "at"} клипа: свой дубль поверх заглушённых голосов плана (обрыв крючка, №329)
        if kind == 'voices':
            for i, c in enumerate(clips):
                if c.get('say'):
                    says[i] = len(idx) + len(says)
                    ins += ['-i', rel(c['say']['take'])]
        for sid, k in idx.items():
            fc.append(f'[{k}:a]asplit={len(uses[sid])}' + ''.join(f'[r{i}]' for i in uses[sid]) if len(uses[sid]) > 1 else f'[{k}:a]anull[r{uses[sid][0]}]')
        for i, c in enumerate(clips):
            d = c['out'] - c['in']
            if c.get('speed'):   # ускоренный кусок: звуки игры сжаты atempo по новому времени, голоса нет (C2: голос не ускоряется)
                d2 = c['mf'] / fps
                mute = ',volume=0' if kind == 'voices' else ''
                fc.append(f'[r{i}]atrim={c["in"]:.4f}:{c["out"]:.4f},asetpts=PTS-STARTPTS,atempo={c["speed"]}{mute},atrim=0:{d2:.4f},apad=whole_dur={d2:.4f},'
                          f'afade=t=in:d={FADE},afade=t=out:st={max(0, d2 - FADE):.4f}:d={FADE}[c{i}]')
                continue
            ai, ao = c.get('ain', c['in']), c.get('aout', c['out'])   # J-склейка: звук куска сдвинут против картинки
            hush = ',volume=0' if kind == 'voices' and c.get('mute') else ''
            if i in says:
                ms = round(c['say'].get('at', 0.0) * 1000)
                fc.append(f'[r{i}]atrim={ai:.4f}:{ao:.4f},asetpts=PTS-STARTPTS,volume=0[q{i}]')
                fc.append(f'[{says[i]}:a]{STEREO},volume={c["say"].get("gain", 0)}dB,adelay={ms}|{ms},apad=whole_dur={ao - ai:.4f},atrim=0:{ao - ai:.4f}[w{i}]')
                fc.append(f'[q{i}][w{i}]amix=inputs=2:normalize=0:duration=first,afade=t=in:d={FADE},afade=t=out:st={max(0, ao - ai - FADE):.4f}:d={FADE}[c{i}]')
                continue
            fc.append(f'[r{i}]atrim={ai:.4f}:{ao:.4f},asetpts=PTS-STARTPTS{hush},afade=t=in:d={FADE},afade=t=out:st={max(0, ao - ai - FADE):.4f}:d={FADE}[c{i}]')
        fc.append(''.join(f'[c{i}]' for i in range(len(clips))) + f'concat=n={len(clips)}:v=0:a=1[a]')
        out = os.path.join(cache, f'{name}.{kind}.wav')
        script = os.path.join(cache, f'{name}.{kind}.filter.txt')
        open(script, 'w', encoding='utf-8').write(';\n'.join(fc))
        run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', *ins, '-/filter_complex', script, '-map', '[a]', '-c:a', 'pcm_f32le', out])
        tracks[kind] = out
    bed = os.path.join(cache, f'{name}.music.wav')
    used = music_bed(edl, total, bed)
    duck = edl.get('duck', 8)
    ratio = min(20, max(1.2, 1 / (1 - min(0.95, duck / 22))))
    raw = os.path.join(cache, f'{name}.mix.wav')
    run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', tracks['voices'], '-i', tracks['cues'], '-i', bed, '-filter_complex',
         f'[0:a]asplit=2[v][key];[2:a][key]sidechaincompress=threshold=0.02:ratio={ratio:.2f}:attack=40:release=450[m];'
         f'[v][1:a][m]amix=inputs=3:normalize=0:duration=longest,atrim=0:{total:.4f},apad=whole_dur={total:.4f}[a]',
         '-map', '[a]', '-ar', '48000', '-ac', '2', '-c:a', 'pcm_s24le', raw])
    lufs = edl.get('lufs', -14)
    before, _ = loud(raw)
    gain, ceiling = lufs - before, -2.0
    master = os.path.join(cache, f'{name}.master.wav')
    out = os.path.join(edit, f'{name}.mp4')
    tmp = out + '.tmp.mp4'
    for attempt in range(4):
        for _ in range(3):
            run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', raw, '-af', f'volume={gain:.2f}dB,aresample=192000,alimiter=limit={10 ** (ceiling / 20):.4f}:level=false:attack=4:release=60,aresample=48000',
                 '-ar', '48000', '-ac', '2', '-c:a', 'pcm_s24le', master])
            i_, tp = loud(master)
            if abs(lufs - i_) <= 0.3:
                break
            gain += lufs - i_
        run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', video, '-i', master, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '320k', '-movflags', '+faststart', tmp])
        i_, tp = loud(tmp)
        if tp <= -1.0:
            break
        ceiling -= tp - (-1.0) + 0.3
    # карта до подмены ролика: главы считаются и тогда, когда ролик занят (28.11: подмена упала, карта осталась старой)
    json.dump({'edl': os.path.relpath(edl_file, ROOT), 'video': os.path.relpath(out, ROOT), 'seconds': round(total, 3), 'lufs': round(i_, 1), 'true_peak': round(tp, 1),
               'bytes': os.path.getsize(tmp),   # размер ролика этой сборки: проверка монтажа отличит прежний ролик той же длины
               'music': [{'track': m, 't0': round(x, 2), 't1': round(y, 2)} for m, x, y in used], 'clips': clips},
              open(os.path.join(edit, f'{name}.map.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    # ролик могут смотреть (браузер держит файл без права удаления): подмена повторяется 10 раз через 3 с, иначе готовый
    # ролик остаётся рядом (.tmp.mp4) и это сказано (28.11.2026: WinError 5 после 10 минут сборки)
    for k_ in range(10):
        try:
            os.replace(tmp, out)
            break
        except PermissionError:
            if k_ == 9:
                raise SystemExit(f'ролик {out} занят (его смотрят): новый готов и лежит в {tmp}; закрой просмотр и подмени его, карта монтажа уже записана')
            import time
            time.sleep(3)
    print(f'готово: {out}, {int(total // 60)}:{total % 60:04.1f}, {i_:.1f} LUFS, пик {tp:.1f} дБ, музыка: ' + ', '.join(f'{m} {x:.0f}-{y:.0f} с' for m, x, y in used))


if __name__ == '__main__':
    main()
