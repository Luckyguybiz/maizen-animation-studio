"""Contact sheets of the rendered scenes of episode 1: one frame from the middle of every shot, numbered, four in a
row, for a look by eye and for the frame critic (node studio/bin/ai.mjs look).

    python series/tools/sheets.py [s01,s02]   ->  series/episode1/render/sheets/<scene>.jpg
    python series/tools/sheets.py --film FILM.mp4 [s01,s02]   ->  render/sheets/film-<scene>.jpg (by render/film.json)
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def _font():
    """the font of the digits on the frames: the studio's own (studio/fonts: DejaVu Sans Bold, a free licence), not
    Arial of Windows, so that the sheets are made on a Mac too. ffmpeg's drawtext crashes on a font path with Cyrillic
    (the project's folder on the PC; checked 26.11.2026: exit 0xC0000005), so from such a path the font is copied once
    into the system's temp folder; drawtext also wants the colon of a drive letter escaped"""
    src = os.path.join(os.path.dirname(os.path.dirname(HERE)), 'studio', 'fonts', 'DejaVuSans-Bold.ttf')
    if not src.isascii():
        import shutil
        import tempfile
        dst = os.path.join(tempfile.gettempdir(), 'maizen-fonts', 'DejaVuSans-Bold.ttf')
        if not os.path.exists(dst) or os.path.getsize(dst) != os.path.getsize(src):
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copyfile(src, dst)
        src = dst
    return src.replace(os.sep, '/').replace(':', chr(92) + ':')


FONT = _font()
EP = os.path.join(os.path.dirname(HERE), 'episode1')
WORK = os.path.join(EP, 'render')
OUT = os.path.join(WORK, 'sheets')


def sheet(name):
    plan = json.load(open(os.path.join(WORK, f'{name}.json'), encoding='utf-8'))
    mp4 = os.path.join(WORK, f'{name}.mp4')
    if not os.path.exists(mp4):
        return None
    t, mids = 0.0, []
    for s in plan['shots']:
        mids.append(t + s['dur'] * 0.55)
        t += s['dur']
    os.makedirs(OUT, exist_ok=True)
    frames = []
    for i, m in enumerate(mids):
        f = os.path.join(OUT, f'{name}-{i + 1:02d}.jpg')
        subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-ss', f'{m:.2f}', '-i', mp4, '-frames:v', '1',
                        '-vf', f"scale=480:270,drawtext=fontfile='{FONT}':text='{i + 1}':x=8:y=6:fontsize=28:fontcolor=yellow:borderw=2:bordercolor=black", f], check=True)
        frames.append(f)
    cols = 4
    rows = (len(frames) + cols - 1) // cols
    args = []
    for f in frames:
        args += ['-i', f]
    flt = ''.join(f'[{i}]' for i in range(len(frames)))
    # pad to a full grid with black
    out = os.path.join(OUT, f'{name}.jpg')
    layout = '|'.join(f'{(i % cols) * 480}_{(i // cols) * 270}' for i in range(len(frames)))
    subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', *args, '-filter_complex',
                    f'{flt}xstack=inputs={len(frames)}:layout={layout}:fill=black', '-q:v', '4', out], check=True)
    for f in frames:
        os.remove(f)
    return out


if __name__ == '__main__' and not (len(sys.argv) > 1 and sys.argv[1] in ('--film', '--piece')):
    only = set(sys.argv[1].split(',')) if len(sys.argv) > 1 else None
    for f in sorted(os.listdir(WORK)):
        if f.endswith('.json') and (not only or f[:-5] in only):
            r = sheet(f[:-5])
            if r:
                print(r)


def film_sheets(video, only=None, width=480):
    """contact sheets of the drawn film by its scenes (render/film.json): the middle of every shot of a scene, numbered
    by the shot of the scene, four in a row -> render/sheets/film-<scene>.jpg"""
    film = json.load(open(os.path.join(WORK, 'film.json'), encoding='utf-8'))
    starts, t = [], 0.0
    for s in film['shots']:
        starts.append(t)
        t += s['dur']
    os.makedirs(OUT, exist_ok=True)
    h = width * 9 // 16
    made = []
    for sc in film['_scenes']:
        if only and sc['id'] not in only:
            continue
        frames = []
        for k, n in enumerate(range(sc['shot0'], sc['shot1'] + 1)):
            m = starts[n - 1] + film['shots'][n - 1]['dur'] * 0.55
            f = os.path.join(OUT, f'film-{sc["id"]}-{k + 1:02d}.jpg')
            subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-ss', f'{m:.3f}', '-i', video, '-frames:v', '1',
                            '-vf', f"scale={width}:{h},drawtext=fontfile='{FONT}':text='{k + 1}':x=8:y=6:fontsize=28:fontcolor=yellow:borderw=2:bordercolor=black", f], check=True)
            frames.append(f)
        cols = 4
        args = []
        for f in frames:
            args += ['-i', f]
        out = os.path.join(OUT, f'film-{sc["id"]}.jpg')
        if len(frames) == 1:
            os.replace(frames[0], out)
        else:
            layout = '|'.join(f'{(i % cols) * width}_{(i // cols) * h}' for i in range(len(frames)))
            subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', *args, '-filter_complex',
                            ''.join(f'[{i}]' for i in range(len(frames))) + f'xstack=inputs={len(frames)}:layout={layout}:fill=black', '-q:v', '4', out], check=True)
            for f in frames:
                os.remove(f)
        made.append(out)
        print(out, flush=True)
    return made


if __name__ == '__main__' and len(sys.argv) > 2 and sys.argv[1] == '--film':
    film_sheets(sys.argv[2], set(sys.argv[3].split(',')) if len(sys.argv) > 3 else None)


def piece_bounds(piece=3600):
    """the pieces of render-film.py: (first shot, last shot) by about `piece` frames"""
    film = json.load(open(os.path.join(WORK, 'film.json'), encoding='utf-8'))
    out, start, frames = [], 1, 0
    for i, s in enumerate(film['shots'], 1):
        frames += round(s['dur'] * film['fps'])
        if frames >= piece or i == len(film['shots']):
            out.append((start, i))
            start, frames = i + 1, 0
    return out


def piece_sheets(k, width=480):
    """sheets of the scenes drawn in piece k (render/pieces/piece-KK.mp4): the middle of every shot of a scene that
    lies in the piece -> render/sheets/piece-KK-<scene>.jpg"""
    film = json.load(open(os.path.join(WORK, 'film.json'), encoding='utf-8'))
    s0, s1 = piece_bounds()[k - 1]
    video = os.path.join(WORK, 'pieces', f'piece-{k:02d}.mp4')
    starts, t = [], 0.0
    for s in film['shots']:
        starts.append(t)
        t += s['dur']
    base = starts[s0 - 1]
    os.makedirs(OUT, exist_ok=True)
    h = width * 9 // 16
    made = []
    for sc in film['_scenes']:
        shots = [n for n in range(sc['shot0'], sc['shot1'] + 1) if s0 <= n <= s1]
        if not shots:
            continue
        frames = []
        for n in shots:
            m = starts[n - 1] - base + film['shots'][n - 1]['dur'] * 0.55
            f = os.path.join(OUT, f'p{k:02d}-{sc["id"]}-{n:03d}.jpg')
            subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-ss', f'{m:.3f}', '-i', video, '-frames:v', '1',
                            '-vf', f"scale={width}:{h},drawtext=fontfile='{FONT}':text='{n - sc['shot0'] + 1}':x=8:y=6:fontsize=28:fontcolor=yellow:borderw=2:bordercolor=black", f], check=True)
            frames.append(f)
        out = os.path.join(OUT, f'piece-{k:02d}-{sc["id"]}.jpg')
        if len(frames) == 1:
            os.replace(frames[0], out)
        else:
            cols = 4
            args = []
            for f in frames:
                args += ['-i', f]
            layout = '|'.join(f'{(i % cols) * width}_{(i // cols) * h}' for i in range(len(frames)))
            subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', *args, '-filter_complex',
                            ''.join(f'[{i}]' for i in range(len(frames))) + f'xstack=inputs={len(frames)}:layout={layout}:fill=black', '-q:v', '4', out], check=True)
            for f in frames:
                os.remove(f)
        made.append(out)
        print(out, flush=True)
    return made


if __name__ == '__main__' and len(sys.argv) > 2 and sys.argv[1] == '--piece':
    piece_sheets(int(sys.argv[2]))
