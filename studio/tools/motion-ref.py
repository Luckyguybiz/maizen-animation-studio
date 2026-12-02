"""Профиль движения мультфильма, одинаковый для референса и для нашего ролика (решение владельца 25.11.2026: «делать как
у референсов, по движениям»). По кадрам считается оптический поток, движение камеры (пан, наезд, тряска) отделяется от
движения героев и предметов; по каждому плану: какая доля времени в движении, сколько длится одно движение (вход,
движение, выход), сколько длятся паузы между ними, как резко движение набирает силу, сколько движется камера.

    python studio/tools/motion-ref.py VIDEO [--name ИМЯ] [--from С] [--to С] [--mask-bottom 0.22] [--out FILE.json]
    python studio/tools/motion-ref.py --compare A.json B.json [C.json ...]
    python studio/tools/motion-ref.py VIDEO|PROFILE.json --check [--out FILE.json]   что вне полосы референсов

Эталон: профили референсов в studio/motion-ref/*.json (Takuto Vd2wj48og08, Marill bNCg-8eWpT0, Chapapa DHNQIdgGDjM,
разобраны 25.11.2026 с разрешения владельца; сами ролики только на этом компьютере, D:/maizen-refs, не в репозитории).

Все ролики разбираются в 30 к/с (референсы бывают в 60) и 192x108. Единицы не зависят от размера кадра: скорость в
долях ширины кадра за секунду (%W/с), время в секундах. Нижняя доля кадра (--mask-bottom, по умолчанию 22%) не
считается: там наши слова реплик, у референсов их почти нет. Склейка: изменение кадра больше чем в 5 раз против соседних
кадров (на нашем черновике находит 24 склейки из 24 по плану). Движение героев и предметов считается только там, где
камера стоит (у движущейся камеры параллакс фона читался бы как движение тел).
"""
import json
import os
import subprocess
import sys

import cv2
import numpy as np

W, H, FPS = 192, 108, 30.0


def probe(path):
    out = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=r_frame_rate:format=duration',
                          '-of', 'json', path], capture_output=True, text=True, check=True).stdout
    j = json.loads(out)
    num, den = j['streams'][0]['r_frame_rate'].split('/')
    return float(num) / float(den), float(j['format']['duration'])


def frames(path, t0, dur, rows):
    cmd = ['ffmpeg', '-v', 'error', *(['-ss', str(t0)] if t0 else []), '-i', path, *(['-t', str(dur)] if dur else []), '-an',
           '-vf', f'fps={FPS:g},scale={W}:{H}:flags=area,format=gray', '-f', 'rawvideo', '-']
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    n = W * H
    while True:
        b = p.stdout.read(n)
        if len(b) < n:
            break
        yield np.frombuffer(b, np.uint8).reshape(H, W)[:rows]
    p.wait()


def find_cuts(path, t0, dur, rows):
    """the frame pairs that are cuts: a change of the picture five times the change of the frames around it"""
    mad, prev = [], None
    for f in frames(path, t0, dur, rows):
        if prev is not None:
            mad.append(float(np.mean(np.abs(f.astype(np.int16) - prev.astype(np.int16)))))
        prev = f
    mad = np.array(mad)
    cuts = set()
    for i, m in enumerate(mad):
        nb = np.r_[mad[max(0, i - 5):i], mad[i + 1:i + 6]]
        if m > 0.8 and m / (np.median(nb) + 1) > 5:
            cuts.add(i)
    return cuts, len(mad)


def analyse(path, name, t0=0.0, t1=None, mask_bottom=0.22):
    src_fps, total = probe(path)
    dur = (t1 or total) - t0
    rows = int(H * (1 - mask_bottom))
    cuts, n = find_cuts(path, t0, dur, rows)
    ys, xs = np.mgrid[4:rows - 4:6, 4:W - 4:6]
    pts = np.stack([xs.ravel(), ys.ravel()], 1).astype(np.float32)
    gy, gx = np.mgrid[0:rows, 0:W].astype(np.float32)
    corners = np.array([[0, 0, 1], [W, 0, 1], [0, rows, 1], [W, rows, 1]], np.float32)
    out, prev, i = [], None, -1
    for f in frames(path, t0, dur, rows):
        if prev is None:
            prev = f
            continue
        i += 1
        if i in cuts:
            out.append(None)
            prev = f
            continue
        flow = cv2.calcOpticalFlowFarneback(prev, f, None, 0.5, 3, 13, 3, 5, 1.1, 0)
        d = flow[pts[:, 1].astype(int), pts[:, 0].astype(int)]
        M, _ = cv2.estimateAffinePartial2D(pts, pts + d, method=cv2.RANSAC, ransacReprojThreshold=0.6)
        if M is None:
            M = np.array([[1, 0, 0], [0, 1, 0]], np.float32)
        cam = float(np.mean(np.linalg.norm(corners @ M.T - corners[:, :2], axis=1)))
        model = np.stack([M[0, 0] * gx + M[0, 1] * gy + M[0, 2] - gx, M[1, 0] * gx + M[1, 1] * gy + M[1, 2] - gy], -1)
        res = np.linalg.norm(flow - model, axis=2)
        out.append((cam, float(np.mean(res)), float(np.mean(res > 0.35))))
        prev = f
    return summarize(name, path, src_fps, t0, out)


def runs(seq):
    """[(value, length)] of the runs of a sequence"""
    r = []
    for v in seq:
        if r and r[-1][0] == v:
            r[-1][1] += 1
        else:
            r.append([v, 1])
    return r


def pct(xs, q):
    return round(float(np.percentile(xs, q)), 3) if len(xs) else None


CAM_STILL = 1.0    # %W/s: slower than this the camera stands (the fit's own noise is ~0.3)
MOVE_E, MOVE_AREA = 0.35, 0.004


def summarize(name, path, src_fps, t0, out):
    k = FPS / W * 100     # px a frame -> % of the frame's width a second
    shots, cur, starts, at = [], [], [], 0
    for j, r in enumerate(out):
        if r is None:
            if cur:
                shots.append(cur); starts.append(at)
            cur, at = [], j + 1
        else:
            cur.append(r)
    if cur:
        shots.append(cur); starts.append(at)
    S, bursts, holds, rises, peaks, moving_e, cam_speeds = [], [], [], [], [], [], []
    # the bodies against the frame on every frame, the camera's own move taken out (the coordinator, 2 Dec 2026: a lens
    # that rides beside a runner left the runner out of the measures «camera standing», and a cut chase showed no gain)
    all_e, moving_all = [], []
    for s, at in zip(shots, starts):
        if len(s) < FPS * 0.5:
            continue
        cam = np.array([x[0] for x in s]) * k
        e = np.array([x[1] for x in s]) * k
        area = np.array([x[2] for x in s])
        still = cam < CAM_STILL
        mv = (area > MOVE_AREA) & (e > MOVE_E)
        # the motions and pauses of the bodies, counted where the camera stands (a run broken by the camera's move ends)
        state = np.where(still, mv.astype(int), -1)
        i = 0
        for v, n in runs(list(state)):
            if v == 1 and n >= 2:
                bursts.append(n / FPS)
                seg = e[i:i + n]
                if n >= 3:
                    rises.append(int(np.argmax(seg)) / FPS)
                    peaks.append(float(seg.max() / max(1e-6, seg.mean())))
            elif v == 0 and n >= 2:
                holds.append(n / FPS)
            i += n
        moving_e += list(e[still & mv])
        all_e += list(e)
        moving_all += list(e[mv])
        cam_speeds += list(cam[~still])
        S.append({'t0': round(t0 + (at + 1) / FPS, 2), 'p90': round(float(np.percentile(e[still], 90)), 3) if still.any() else None, 'len': len(s) / FPS, 'still': float(still.mean()), 'move': float(mv[still].mean()) if still.any() else None,
                  'energy': float(e[still].mean()) if still.any() else None,
                  'bursts': sum(1 for v, n in runs(list(state)) if v == 1 and n >= 2) / max(1e-9, still.sum() / FPS) if still.any() else None})
    lens = np.array([s['len'] for s in S]) if S else np.array([1.0])
    def wavg(key, weight='len'):
        xs = [(s[key], s['len'] * (s['still'] if weight == 'still' else 1)) for s in S if s.get(key) is not None]
        return round(sum(v * w for v, w in xs) / max(1e-9, sum(w for _, w in xs)), 3) if xs else None
    return {
        'name': name, 'video': os.path.basename(path), 'sourceFps': round(src_fps, 2), 'from': t0, 'seconds': round(len(out) / FPS, 1),
        'shots': len(S), 'shotMedian': pct(lens, 50), 'cutsPerMin': round(len(shots) / max(1e-9, len(out) / FPS / 60), 1),
        'cameraShare': round(1 - wavg('still'), 3) if S else None,          # share of the time the camera moves
        'cameraSpeed': pct(cam_speeds, 50),                                 # how fast, while it moves (%W/s)
        'moveShare': wavg('move', 'still'),                                 # camera standing: share of the time a body moves
        'stillShots': round(float(np.mean([(s['move'] or 0) < 0.1 for s in S])), 3) if S else None,
        'energy': wavg('energy', 'still'),                                  # camera standing: how much moves on average (%W/s)
        'energyMoving': pct(moving_e, 50), 'energyMovingP90': pct(moving_e, 90),
        'energyAll': round(float(np.mean(all_e)), 3) if all_e else None,           # every frame: how much moves against the frame
        'energyAllP90': pct(moving_all, 90),                                       # every frame: the fastest moves against the frame
        'burstsPerSec': wavg('bursts', 'still'),                            # how often a motion starts
        'burstMedian': pct(bursts, 50), 'burstP90': pct(bursts, 90),        # how long one motion lasts
        'holdMedian': pct(holds, 50), 'holdP90': pct(holds, 90),            # how long the bodies keep still between motions
        'riseMedian': pct(rises, 50),                                       # from the start of a motion to its fastest moment
        'peakToMean': pct(peaks, 50),                                       # how sharp a motion is
        'perShot': S,
    }


KEYS = [('sourceFps', 'кадров в секунду у ролика'), ('cutsPerMin', 'склеек в минуту'), ('shotMedian', 'план, медиана, с'),
        ('cameraShare', 'доля времени, когда движется камера'), ('cameraSpeed', 'скорость камеры, медиана %W/с'),
        ('moveShare', 'камера стоит: доля времени, когда тело движется'), ('stillShots', 'доля планов почти без движения тел'),
        ('energy', 'камера стоит: движение в среднем, %W/с'), ('energyMoving', 'скорость тела в движении, медиана %W/с'),
        ('energyMovingP90', 'скорость тела в движении, p90 %W/с'), ('energyAll', 'все кадры: движение тел против кадра, %W/с'),
        ('energyAllP90', 'все кадры: самые быстрые движения против кадра, p90 %W/с'), ('burstsPerSec', 'движений в секунду'),
        ('burstMedian', 'одно движение, медиана, с'), ('burstP90', 'одно движение, p90, с'), ('holdMedian', 'пауза, медиана, с'),
        ('holdP90', 'пауза, p90, с'), ('riseMedian', 'от начала движения до пика, с'), ('peakToMean', 'резкость: пик к среднему')]


REF_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'motion-ref')
# what is checked against the references, and why it matters to a picture (the measures of 25.11.2026: the camera of
# episode 1 moved 94% of the time against 28-66%, the bodies' fastest motions were 3-4 times slower)
CHECK = [
    ('cameraShare', 'камера движется', 'доли времени'),
    ('cameraSpeed', 'скорость камеры', '%W/с'),
    ('moveShare', 'тела в движении (камера стоит)', 'доли времени'),
    ('energy', 'сколько движутся тела в среднем', '%W/с'),
    ('energyMoving', 'скорость тела в движении, медиана', '%W/с'),
    ('energyMovingP90', 'самые быстрые движения тел (p90)', '%W/с'),
    ('energyAll', 'все кадры: движение тел против кадра', '%W/с'),
    ('energyAllP90', 'все кадры: самые быстрые движения против кадра (p90)', '%W/с'),
    ('holdMedian', 'пауза между движениями', 'с'),
    ('holdP90', 'длинные паузы (p90)', 'с'),
    ('sourceFps', 'кадров в секунду', 'к/с'),
]


def band():
    refs = [json.load(open(os.path.join(REF_DIR, f), encoding='utf-8')) for f in sorted(os.listdir(REF_DIR)) if f.endswith('.json')]
    out = {}
    for key, _, _ in CHECK:
        vs = [r[key] for r in refs if r.get(key) is not None]
        if vs:
            out[key] = (min(vs), max(vs))
    return out, [r['name'] for r in refs]


def check(s):
    """what of a profile lies outside the band of the references (with a fifth of slack on each side)"""
    b, names = band()
    rows = []
    for key, label, unit in CHECK:
        v = s.get(key)
        if v is None or key not in b:
            continue
        lo, hi = b[key]
        slack = (hi - lo) * 0.2 + abs(hi) * 0.05
        verdict = 'ниже' if v < lo - slack else 'выше' if v > hi + slack else 'в норме'
        rows.append({'key': key, 'what': label, 'value': round(v, 3), 'refMin': round(lo, 3), 'refMax': round(hi, 3), 'unit': unit, 'verdict': verdict})
    return {'refs': names, 'checks': rows, 'off': [r for r in rows if r['verdict'] != 'в норме']}


def print_check(name, c):
    print(f'{name}: движение против референсов ({", ".join(c["refs"])})')
    for r in c['checks']:
        mark = '  ' if r['verdict'] == 'в норме' else '!!'
        print(f' {mark} {r["what"]}: {r["value"]} {r["unit"]} (референсы {r["refMin"]}-{r["refMax"]}){"" if r["verdict"] == "в норме" else " — " + r["verdict"]}')


def compare(files):
    js = [json.load(open(f, encoding='utf-8')) for f in files]
    print(f'{"":46s}' + ''.join(f'{j["name"][:13]:>14s}' for j in js))
    for key, label in KEYS:
        vals = []
        for j in js:
            v = j.get(key)
            vals.append('-' if v is None else f'{v:.3f}' if isinstance(v, float) and abs(v) < 10 else f'{v:.1f}' if isinstance(v, float) else str(v))
        print(f'{label[:46]:46s}' + ''.join(f'{v:>14s}' for v in vals))


def main():
    a = sys.argv[1:]
    if not a or a[0] in ('-h', '--help'):
        print(__doc__)
        return
    if a[0] == '--compare':
        compare(a[1:])
        return
    opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    path = a[0]
    name = opt('--name', os.path.splitext(os.path.basename(path))[0])
    if path.endswith('.json'):
        s = json.load(open(path, encoding='utf-8'))
    else:
        s = analyse(path, name, float(opt('--from', 0)), float(opt('--to')) if opt('--to') else None, float(opt('--mask-bottom', 0.22)))
    if '--check' in a:
        s['check'] = check(s)
        if opt('--out'):
            os.makedirs(os.path.dirname(os.path.abspath(opt('--out'))), exist_ok=True)
            open(opt('--out'), 'w', encoding='utf-8').write(json.dumps(s, ensure_ascii=False, indent=1) + '\n')
        print_check(s['name'], s['check'])
        return
    text = json.dumps(s, ensure_ascii=False, indent=1)
    if opt('--out'):
        os.makedirs(os.path.dirname(os.path.abspath(opt('--out'))), exist_ok=True)
        open(opt('--out'), 'w', encoding='utf-8').write(text + '\n')
    print(json.dumps({k: v for k, v in s.items() if k != 'perShot'}, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
