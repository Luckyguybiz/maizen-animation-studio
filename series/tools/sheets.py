"""Contact sheets of the rendered scenes of episode 1: one frame from the middle of every shot, numbered, four in a
row, for a look by eye and for the frame critic (node studio/bin/ai.mjs look).

    python series/tools/sheets.py [s01,s02]   ->  series/episode1/render/sheets/<scene>.jpg
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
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
                        '-vf', f"scale=480:270,drawtext=text='{i + 1}':x=8:y=6:fontsize=28:fontcolor=yellow:borderw=2:bordercolor=black", f], check=True)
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


if __name__ == '__main__':
    only = set(sys.argv[1].split(',')) if len(sys.argv) > 1 else None
    for f in sorted(os.listdir(WORK)):
        if f.endswith('.json') and (not only or f[:-5] in only):
            r = sheet(f[:-5])
            if r:
                print(r)
