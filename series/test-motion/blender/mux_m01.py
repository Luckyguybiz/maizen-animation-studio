"""Join the Blender frames of m01 (m01.py) with the plan's takes and game sounds, and build the side-by-side
comparison with Takuto's minute (the right half of series/test-motion/compare.mp4).

  python mux_m01.py <frames dir> [--out m01.mp4] [--compare compare-blender.mp4]
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TM = os.path.dirname(HERE)
PLAN = os.path.join(TM, 'scenes', 'm01', 'plan.json')
REF = os.path.join(TM, 'compare.mp4')          # left: the sancho minute, right: Takuto (Vd2wj48og08), 1920x540


def mux(frames, out):
    plan = json.load(open(PLAN, encoding='utf-8'))
    fps = plan.get('fps', 30)
    sounds = [(l['voice'], l['t'], 0.0) for l in plan['lines'] if l.get('voice')]
    sounds += [(c['file'], c['t'], c.get('gain', 0.0)) for c in plan['audio']['cues']]
    missing = [s for s, _, _ in sounds if not os.path.exists(s)]
    if missing:
        sys.exit('missing sounds: ' + ', '.join(missing))
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(fps), '-i', os.path.join(frames, 'f_%04d.png')]
    chains, labels = [], []
    for k, (path, t, gain) in enumerate(sounds):
        cmd += ['-i', path]
        ms = int(round(t * 1000))
        chains.append(f'[{k + 1}:a]aformat=sample_rates=48000:channel_layouts=stereo,volume={gain}dB,adelay={ms}|{ms}[a{k}]')
        labels.append(f'[a{k}]')
    chains.append(''.join(labels) + f'amix=inputs={len(labels)}:normalize=0:duration=longest,apad[a]')
    cmd += ['-filter_complex', ';'.join(chains), '-map', '0:v', '-map', '[a]', '-shortest',
            '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', '-preset', 'medium', '-c:a', 'aac', '-b:a', '192k', out]
    subprocess.run(cmd, check=True)
    print('written', out)


def compare(m01, out):
    """left: Blender m01 at 960x540, right: Takuto's minute as it stands in compare.mp4; the sound is m01's"""
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-i', m01, '-i', REF, '-filter_complex',
           '[0:v]scale=960:540:flags=lanczos,setsar=1[l];[1:v]crop=960:540:960:0,setsar=1[r];[l][r]hstack=inputs=2[v]',
           '-map', '[v]', '-map', '0:a', '-shortest', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '20',
           '-preset', 'medium', '-c:a', 'aac', '-b:a', '160k', out]
    subprocess.run(cmd, check=True)
    print('written', out)


if __name__ == '__main__':
    a = sys.argv[1:]
    frames = a[0]
    out = a[a.index('--out') + 1] if '--out' in a else os.path.join(HERE, 'm01.mp4')
    mux(frames, out)
    if '--compare' in a:
        compare(out, a[a.index('--compare') + 1])
