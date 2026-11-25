"""Крупность, ракурс и размер героя в кадре у референса и у нашего ролика: локальная модель с глазами размечает листы
кадров (решение владельца 25.11.2026: «делать как у референсов»). Кадры берутся равномерно по ролику (без первых и
последних 30 с), по 16 на лист 4x4; модель отвечает JSON по каждому кадру в порядке чтения.

    python studio/tools/framing-ref.py VIDEO --name ИМЯ [--sheets 4] [--out FILE.json] [--session ИМЯ]
    python studio/tools/framing-ref.py --compare A.json B.json ...

Нужна модель с глазами студии (studio/bin/ai.mjs ask --image), идёт через очередь видеокарты.
"""
import collections
import json
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PROMPT = """The picture is a grid of 16 frames of a Minecraft cartoon, 4 rows of 4, read left to right, top to bottom (frame 1 is top left, frame 16 bottom right).
For EVERY frame answer with an object:
 "size": the shot size by the main character: "xclose" (a face or a hand fills most of the frame), "close" (head and shoulders), "medium" (from the waist or knees up), "wide" (whole bodies, small in the frame), "none" (no character: a place, an object, an effect, black);
 "angle": "eye", "low" (camera below, looking up), "high" (camera above, looking down), "top" (straight down), "dutch" (the horizon tilted), "over" (over a shoulder: a big blurred body or head in the foreground);
 "head": how much of the frame's height the biggest head takes, a number from 0 to 1 (0 if no head);
 "chars": how many characters are seen;
 "action": one of "talk", "react", "walk", "run", "fight", "fall", "gesture", "object", "still", "effect".
Answer only one JSON object {"frames": [ ...exactly 16 such objects, in order... ]}."""


def sheets(video, n, tmp):
    dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', video], capture_output=True, text=True).stdout)
    t0, t1 = 30.0, max(31.0, dur - 30.0)
    total = 16 * n
    times = [t0 + (i + 0.5) * (t1 - t0) / total for i in range(total)]
    out = []
    for s in range(n):
        cells = []
        for k, t in enumerate(times[s * 16:(s + 1) * 16]):
            f = os.path.join(tmp, f's{s}-{k:02d}.png')
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{t:.2f}', '-i', video, '-frames:v', '1', '-vf', 'scale=480:270', f], check=True)
            cells.append(f)
        sheet = os.path.join(tmp, f'sheet-{s}.jpg')
        inputs = sum((['-i', c] for c in cells), [])
        layout = '|'.join(f'{(k % 4) * 480}_{(k // 4) * 270}' for k in range(16))
        subprocess.run(['ffmpeg', '-v', 'error', '-y', *inputs, '-filter_complex', f'xstack=inputs=16:layout={layout}', '-q:v', '3', sheet], check=True)
        out.append((sheet, times[s * 16:(s + 1) * 16]))
    return out


def ask(sheet, session):
    r = subprocess.run(['node', os.path.join(ROOT, 'studio', 'bin', 'ai.mjs'), 'ask', '--image', sheet, '--json', '--keep', '--max', '2500', '--temp', '0',
                        '--session', session, '--quiet', PROMPT], capture_output=True, text=True, encoding='utf-8', errors='replace')
    text = r.stdout.strip()
    try:
        j = json.loads(text[text.index('['):text.rindex(']') + 1])
    except Exception:
        try:
            j = json.loads(text)
            j = j.get('frames') or j.get('items') or next(v for v in j.values() if isinstance(v, list))
        except Exception:
            sys.stderr.write(f'нет ответа модели: {r.stderr[-300:]} {text[:300]}\n')
            return []
    return j if isinstance(j, list) else []


def summarize(name, rows):
    n = len(rows)
    share = lambda key: {k: round(v / n, 3) for k, v in collections.Counter(str(r.get(key)) for r in rows).most_common()}
    heads = sorted(float(r.get('head') or 0) for r in rows if float(r.get('head') or 0) > 0)
    return {'name': name, 'frames': n, 'size': share('size'), 'angle': share('angle'), 'action': share('action'),
            'headMedian': heads[len(heads) // 2] if heads else None, 'headP75': heads[int(len(heads) * 0.75)] if heads else None,
            'charsMedian': sorted(int(r.get('chars') or 0) for r in rows)[n // 2] if n else None, 'rows': rows}


def compare(files):
    js = [json.load(open(f, encoding='utf-8')) for f in files]
    for key in ('size', 'angle', 'action'):
        cats = sorted({c for j in js for c in j[key]})
        print(f'\n{key}:' + ''.join(f'{j["name"][:12]:>13s}' for j in js))
        for c in cats:
            print(f'  {c[:10]:10s}' + ''.join(f'{j[key].get(c, 0):>13.2f}' for j in js))
    print('\nголова, медиана доли высоты кадра:' + ''.join(f'{(j["headMedian"] or 0):>8.2f}' for j in js))
    print('голова, p75:' + ''.join(f'{(j["headP75"] or 0):>8.2f}' for j in js))


def main():
    a = sys.argv[1:]
    if not a or a[0] in ('-h', '--help'):
        print(__doc__); return
    if a[0] == '--compare':
        compare(a[1:]); return
    opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    video, name = a[0], opt('--name', os.path.basename(a[0]))
    session = opt('--session', 'Инженер рендера')
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        for sheet, times in sheets(video, int(opt('--sheets', 4)), tmp):
            ans = ask(sheet, session)
            for t, r in zip(times, ans[:16]):
                if isinstance(r, dict):
                    rows.append({'t': round(t, 1), **r})
            sys.stderr.write(f'{name}: лист готов, ответов {len(ans)}\n')
    s = summarize(name, rows)
    if opt('--out'):
        os.makedirs(os.path.dirname(os.path.abspath(opt('--out'))), exist_ok=True)
        json.dump(s, open(opt('--out'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(json.dumps({k: v for k, v in s.items() if k != 'rows'}, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
