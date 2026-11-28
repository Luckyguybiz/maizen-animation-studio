"""Проверка собранного монтажа перед тем, как он идёт владельцу и в выпуск (только читает ролик и файлы фильма).

    python studio/tools/montage_check.py <фильм> [ролик.mp4] [--json]
    код 0: чисто; 7: есть проблемы; 5: проверять нечего (нет ролика или карты)

Скрипт координатора (28.11.2026: им проверялась каждая сборка монтажа пляжа и свадьбы, он находит расхождения быстрее,
чем глазами), сделанный инструментом студии. Монтажёр запускает его последним шагом сборки. Проверяет:
  - ролик: 1920x1080, звук есть, длина против карты монтажа (edit/<фильм>-montage.map.json), до 0,1 с (ролик
    сборки равен карте до миллисекунды; другая длина у ролика старше карты: он от прежней сборки);
    размер ролика против поля bytes карты, если сборка его записала: ролик от этой самой сборки;
  - громкость: -14 LUFS (до 1), пик не выше -1 dBFS;
  - тишина дольше 1 с (ниже -45 дБ), чёрный кадр дольше 0,3 с: проблема;
    стоящая картинка дольше 1,5 с: называется, решает монтажёр (правило хвостов по картинке в cut.py);
  - главы описания (publish/description.md): с 0:00, по возрастанию, не ближе 10 с, до конца ролика; те же, что в
    publish/chapters.txt;
  - каждый трек карты назван в описании (лицензия музыки просит назвать каждый);
  - реплики монтажа (edit/voice-add.json) попали в оставленные куски картинки.
Итог пишется в данные студии (studio/data/montage-check/<фильм>.json, с размером и временем ролика): по нему строка
«Проверка монтажа» в списке выпуска студии знает, что проверен именно этот ролик. В папку монтажа ничего не пишется.
STUDIO_SERIES_DIR, STUDIO_DATA_DIR: другие папки фильмов и данных (пробы).
"""
import datetime
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.dirname(HERE)
PROJECT = os.path.dirname(STUDIO)
SERIES = os.environ.get('STUDIO_SERIES_DIR') or os.path.join(PROJECT, 'series')
DATA = os.environ.get('STUDIO_DATA_DIR') or os.path.join(STUDIO, 'data')


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')


def mmss(s):
    s = int(round(s))
    return f'{s // 60}:{s % 60:02d}'


def tsec(x):
    p = [int(v) for v in x.split(':')]
    return p[0] * 60 + p[1] if len(p) == 2 else p[0] * 3600 + p[1] * 60 + p[2]


def result_file(film):
    return os.path.join(DATA, 'montage-check', f'{film}.json')


def check(film, video=None):
    """{'ok', 'problems': [...], 'notes': [...], 'facts': {...}, 'video', 'size', 'mtime'} или None (нет ролика или карты)"""
    edit = os.path.join(SERIES, film, 'edit')
    own = video is None   # ролик монтажа фильма, а не другой, названный вторым словом
    video = video or os.path.join(edit, f'{film}-montage.mp4')
    map_file = os.path.join(edit, f'{film}-montage.map.json')
    if not os.path.exists(video) or not os.path.exists(map_file):
        return None
    desc_file = os.path.join(SERIES, film, 'publish', 'description.md')
    chap_file = os.path.join(SERIES, film, 'publish', 'chapters.txt')
    add_file = os.path.join(edit, 'voice-add.json')
    bad, notes, facts = [], [], {}
    m = json.load(open(map_file, encoding='utf-8'))
    st = os.stat(video)

    # ролик против карты
    pr = json.loads(run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration:stream=codec_type,codec_name,width,height,r_frame_rate,sample_rate,channels', '-of', 'json', video]).stdout or '{}')
    streams = pr.get('streams') or []
    v = next((s for s in streams if s.get('codec_type') == 'video'), None)
    a = next((s for s in streams if s.get('codec_type') == 'audio'), None)
    if not v or 'format' not in pr:
        return {'ok': False, 'problems': ['ролик не читается (ffprobe не нашёл видео)'], 'notes': [], 'facts': {}, 'video': os.path.basename(video), 'size': st.st_size, 'mtime': st.st_mtime}
    dur = float(pr['format']['duration'])
    facts.update({'seconds': round(dur, 1), 'size': f'{v["width"]}x{v["height"]}', 'gb': round(st.st_size / 1024 ** 3, 2), 'clips': len(m.get('clips') or []), 'mapSeconds': m.get('seconds')})
    if (v['width'], v['height']) != (1920, 1080):
        bad.append(f'размер {v["width"]}x{v["height"]}, нужен 1920x1080')
    if not a:
        bad.append('в ролике нет звука')
    # Длина ролика сборки равна длине карты до миллисекунды (пляж 1288,467 и свадьба 1148,367 с у обоих). Допуск 0,1 с:
    # прежний допуск 0,5 с пропустил ролик прошлой сборки, который был короче на 0,4 с (монтажёр, 28.11.2026: новый
    # ролик свадьбы ждал в .tmp.mp4, старый держал открытым сервер студии). Время файла само по себе ничего не говорит:
    # карта может быть переписана позже ролика, а подменённый с опозданием ролик хранит время своей сборки.
    if m.get('seconds') is not None and abs(dur - float(m['seconds'])) > 0.1:
        older = os.stat(map_file).st_mtime - st.st_mtime
        bad.append(f'длина ролика {dur:.2f} с, по карте {float(m["seconds"]):.2f} с'
                   + (f'; ролик старше карты на {older / 60:.0f} мин: он от прежней сборки, новый не подменил старый' if own and older > 60 else ''))

    # Размер ролика против карты: сборка пишет в карту размер готового ролика в байтах (поле bytes, cut.py с 28.11.2026).
    # Это точная сверка «ролик от этой самой сборки»: ролик прежней сборки той же длины длиной не отличить.
    if own and isinstance(m.get('bytes'), int) and m['bytes'] != st.st_size:
        bad.append(f'ролик не от этой сборки: его размер {st.st_size} байт, по карте {m["bytes"]}')

    # громкость и тишина (только звук, быстро)
    if a:
        r = run(['ffmpeg', '-hide_banner', '-nostats', '-i', video, '-vn', '-af', 'ebur128=peak=true,silencedetect=noise=-45dB:d=1.0', '-f', 'null', '-'])
        i_all = re.findall(r'I:\s+(-?[\d.]+) LUFS', r.stderr)
        p_all = re.findall(r'Peak:\s+(-?[\d.]+) dBFS', r.stderr)
        lufs = float(i_all[-1]) if i_all else None
        peak = float(p_all[-1]) if p_all else None
        facts.update({'lufs': lufs, 'peak': peak})
        if lufs is None:
            bad.append('громкость не измерена')
        elif abs(lufs + 14) > 1:
            bad.append(f'громкость {lufs} LUFS, нужна -14')
        if peak is not None and peak > -1.0:
            bad.append(f'пик {peak} dBFS, выше -1')
        sil = [(float(x), float(y)) for x, y in re.findall(r'silence_start: ([\d.]+).*?silence_end: ([\d.]+)', r.stderr, re.S)]
        facts['silences'] = [[round(x, 2), round(y - x, 2)] for x, y in sil]
        if sil:
            bad.append(f'тишина дольше 1 с, мест {len(sil)}: ' + ', '.join(f'{mmss(x)} ({y - x:.1f} с)' for x, y in sil[:12]))

    # картинка: чёрное и стоящее, на уменьшенных кадрах
    r = run(['ffmpeg', '-hide_banner', '-nostats', '-i', video, '-an', '-vf', 'scale=320:-2,blackdetect=d=0.3:pix_th=0.08,freezedetect=n=0.002:d=1.5', '-f', 'null', '-'])
    blk = [(float(x), float(y)) for x, y in re.findall(r'black_start:([\d.]+) black_end:([\d.]+)', r.stderr)]
    frz = [(float(x), float(d)) for x, d in re.findall(r'freeze_start: ([\d.]+).*?freeze_duration: ([\d.]+)', r.stderr, re.S)]
    facts.update({'black': [[round(x, 2), round(y - x, 2)] for x, y in blk], 'still': [[round(x, 2), round(d, 2)] for x, d in frz]})
    if blk:
        bad.append(f'чёрный кадр дольше 0,3 с, мест {len(blk)}: ' + ', '.join(mmss(x) for x, _ in blk[:10]))
    if frz:
        notes.append(f'картинка стоит дольше 1,5 с, мест {len(frz)}: ' + ', '.join(f'{mmss(x)} ({d:.1f} с)' for x, d in frz[:15]) + (' ...' if len(frz) > 15 else ''))

    # главы и музыка описания против карты
    try:
        desc = open(desc_file, encoding='utf-8').read()
    except OSError:
        desc = None
        bad.append('нет описания publish/description.md')
    if desc is not None:
        block = desc.split('Chapters:')[1].split('\n\n')[0] if 'Chapters:' in desc else ''
        ch = re.findall(r'^(\d+:\d{2}(?::\d{2})?) (.+)$', block, re.M)
        times = [tsec(t) for t, _ in ch]
        facts['chapters'] = len(ch)
        if not ch or times[0] != 0 or times != sorted(times) or any(b - x < 10 for x, b in zip(times, times[1:])) or times[-1] >= dur:
            bad.append('главы описания: не с 0:00, не по возрастанию, ближе 10 с друг к другу или после конца ролика')
        try:
            ct = re.findall(r'^(\d+:\d{2}(?::\d{2})?) (.+)$', open(chap_file, encoding='utf-8').read(), re.M)
            if ct != ch:
                bad.append(f'chapters.txt (глав {len(ct)}) расходится с описанием (глав {len(ch)})')
        except OSError:
            bad.append('нет publish/chapters.txt')
        tracks = []
        for x in m.get('music') or []:
            if x.get('track') and x['track'] not in tracks:
                tracks.append(x['track'])
        lost = [t for t in tracks if f'"{t}"' not in desc]
        facts.update({'tracks': len(tracks), 'tracksMissing': lost})
        if lost:
            bad.append('в описании не названы треки, которые звучат: ' + ', '.join(lost))

    # реплики монтажа (edit/voice-add.json): попали ли в оставленные куски картинки
    if os.path.exists(add_file):
        add = json.load(open(add_file, encoding='utf-8'))
        lines = add.get('lines', add) if isinstance(add, dict) else add
        placed, cut = [], []
        for ln in lines or []:
            if not isinstance(ln, dict):
                continue
            if ln.get('t') is None:
                # реплика поставлена по времени монтажа (хук), а не источника: она в монтаже своим местом
                placed.append(ln.get('id'))
                continue
            at = [c['t0'] + (ln['t'] - c['in']) for c in m.get('clips') or [] if c.get('src') == ln.get('src') and c['in'] <= ln['t'] < c['out']]
            (placed if at else cut).append(ln.get('id'))
        facts.update({'montageLines': len(placed) + len(cut), 'montageLinesCut': cut})
        if cut:
            bad.append(f'реплики монтажа попали в вырезанную картинку ({len(cut)}): ' + ', '.join(str(x) for x in cut))
    return {'ok': not bad, 'problems': bad, 'notes': notes, 'facts': facts, 'video': os.path.basename(video), 'size': st.st_size, 'mtime': st.st_mtime}


def tell(film, res):
    f = res['facts']
    out = [f"{film}: {res['video']}, {f.get('gb', '?')} ГБ, {mmss(f['seconds']) if f.get('seconds') else '?'}, {f.get('size', '?')}; карта: клипов {f.get('clips', '?')}, {f.get('mapSeconds', '?')} с"]
    if 'lufs' in f:
        out.append(f"  громкость {f['lufs']} LUFS, пик {f['peak']} dBFS; тишины дольше 1 с: {len(f.get('silences') or [])}")
    out.append(f"  чёрного дольше 0,3 с: {len(f.get('black') or [])}; картинка стоит дольше 1,5 с: {len(f.get('still') or [])}")
    if 'chapters' in f:
        out.append(f"  глав в описании {f['chapters']}; треков звучит {f.get('tracks', '?')}, не названо в описании {len(f.get('tracksMissing') or [])}")
    if 'montageLines' in f:
        out.append(f"  реплик монтажа {f['montageLines']}, в вырезанной картинке {len(f.get('montageLinesCut') or [])}")
    out += [f'  заметка: {n}' for n in res['notes']]
    out += [f'  ПРОБЛЕМА: {b}' for b in res['problems']]
    out.append('ИТОГ: ' + ('монтаж чист' if res['ok'] else f"проблем {len(res['problems'])}"))
    return '\n'.join(out)


def main(argv):
    args = [x for x in argv if not x.startswith('--')]
    if not args:
        print(__doc__)
        return 2
    film, video = args[0], (args[1] if len(args) > 1 else None)
    res = check(film, video)
    if res is None:
        print(f'{film}: проверять нечего: нет ролика монтажа или его карты (series/{film}/edit/{film}-montage.mp4 и .map.json)')
        return 5
    res = {'film': film, 'at': datetime.datetime.now(datetime.timezone.utc).isoformat().replace('+00:00', 'Z'), **res}
    # (итог другого ролика, названного вторым словом, строку выпуска не меняет: она про ролик монтажа фильма)
    if video is None:
        os.makedirs(os.path.dirname(result_file(film)), exist_ok=True)
        tmp = result_file(film) + '.tmp'
        json.dump(res, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        os.replace(tmp, result_file(film))
    print(json.dumps(res, ensure_ascii=False, indent=1) if '--json' in argv else tell(film, res))
    return 0 if res['ok'] else 7


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
