"""Assembles all 10 muxed Blender Acts into the complete 8+ minute ep6-prison movie + extracts 36-frame visual audit sheet."""
import json
import os
import subprocess
import sys
from PIL import Image, ImageDraw

ROOT = r'E:\Манйкрафт Анимации Майзен'
EP6_RENDER = os.path.join(ROOT, 'series', 'ep6-prison', 'render')
ACTS_OUT = os.path.join(EP6_RENDER, 'blender_acts')
ALL_ACTS = ['act1', 'act2', 'act2b', 'act3', 'act4', 'act5', 'act6', 'act7', 'act8', 'act9']
OUT_MOVIE = os.path.join(EP6_RENDER, 'ep6-prison-blender-full.mp4')
AUDIT_SHEET = os.path.join(ACTS_OUT, 'full_movie_audit_36.jpg')


def probe(path):
    out = subprocess.check_output(
        ['ffprobe', '-v', 'error', '-show_format', '-show_streams', '-of', 'json', path],
        text=True,
    )
    return json.loads(out)


def main():
    files = []
    tot_shots = 0
    for act in ALL_ACTS:
        mp4 = os.path.join(ACTS_OUT, f'{act}_muxed.mp4')
        meta_p = os.path.join(ACTS_OUT, f'{act}_meta.json')
        if not os.path.exists(mp4):
            raise SystemExit(f'MISSING ACT: {mp4}')
        files.append(mp4)
        if os.path.exists(meta_p):
            tot_shots += len(json.load(open(meta_p, encoding='utf-8'))['shots'])

    # Build ffmpeg filter_complex concat for 100% gapless A/V sync across all 10 acts!
    cmd = ['ffmpeg', '-y']
    for f in files:
        cmd += ['-i', f]
    n = len(files)
    v_in = ''.join(f'[{i}:v:0]' for i in range(n))
    a_in = ''.join(f'[{i}:a:0]' for i in range(n))
    fc = (
        f'{v_in}concat=n={n}:v=1:a=0,fps=60,format=yuv420p[v];'
        f'{a_in}concat=n={n}:v=0:a=1,loudnorm=I=-14:TP=-1.5:LRA=11[a]'
    )
    cmd += [
        '-filter_complex', fc,
        '-map', '[v]', '-map', '[a]',
        '-c:v', 'libx264', '-preset', 'medium', '-crf', '18',
        '-c:a', 'aac', '-b:a', '192k', '-ar', '48000',
        '-movflags', '+faststart',
        OUT_MOVIE,
    ]
    print('ASSEMBLING:', OUT_MOVIE, flush=True)
    subprocess.run(cmd, check=True)

    info = probe(OUT_MOVIE)
    dur = float(info['format']['duration'])
    mb = os.path.getsize(OUT_MOVIE) / (1024 * 1024)
    print(f'MOVIE_READY: {OUT_MOVIE} | duration={dur:.2f}s ({int(dur//60)}:{dur%60:05.2f}) | size={mb:.1f} MB | shots={tot_shots} ({tot_shots/(dur/60):.1f} cuts/min)', flush=True)

    # Extract 36 evenly spaced frames across the full 8+ minute movie into one crisp audit contact sheet!
    tmp = os.path.join(ACTS_OUT, '_full_audit_frames')
    os.makedirs(tmp, exist_ok=True)
    n_samp = 36
    tw, th, cols = 320, 180, 6
    rows = (n_samp + cols - 1) // cols
    sheet = Image.new('RGB', (cols * tw, rows * th), (14, 14, 18))
    draw = ImageDraw.Draw(sheet)
    for i in range(n_samp):
        ts = max(0.3, min(dur - 0.5, (i + 0.5) * dur / n_samp))
        fp = os.path.join(tmp, f'f_{i:02d}.jpg')
        subprocess.run(
            ['ffmpeg', '-y', '-ss', f'{ts:.2f}', '-i', OUT_MOVIE, '-frames:v', '1', '-q:v', '3', fp],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        im = Image.open(fp).convert('RGB').resize((tw, th), Image.Resampling.LANCZOS)
        r, c = divmod(i, cols)
        sheet.paste(im, (c * tw, r * th))
        mm, ss = divmod(int(ts), 60)
        draw.rectangle([c * tw, r * th, c * tw + 95, r * th + 18], fill=(0, 0, 0))
        draw.text((c * tw + 5, r * th + 3), f'#{i+1:02d} {mm}:{ss:02d}', fill=(255, 240, 100))
    sheet.save(AUDIT_SHEET, quality=90)
    print('FULL_AUDIT_SHEET:', AUDIT_SHEET, flush=True)


if __name__ == '__main__':
    main()
