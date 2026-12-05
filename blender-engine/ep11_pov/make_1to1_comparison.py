"""Generates a crisp side-by-side 1-to-1 visual comparison sheet:
Left column = Reference Kamui Animation (`e3RTbJomStQ` from `sheet_min1_dense.jpg`)
Right column = Our rendered 60fps POV episode (`ep11-pov-pilot-60fps.mp4`)
across 8 iconic shots (Night Camp, POV Sword, Desk Monitor, Vortex Portal, Wake Hands, Knockdown/Mikey Lean, Speech Bubble, House Interior).
"""
import os
import subprocess
from PIL import Image, ImageDraw, ImageFont

ROOT = r'E:\Манйкрафт Анимации Майзен'
REF_SHEET = os.path.join(ROOT, 'references', 'ref_e3RTbJomStQ', 'sheet_min1_dense.jpg')
OUR_MP4 = os.path.join(ROOT, 'series', 'ep11-pov-isekai', 'render', 'ep11-pov-pilot-60fps.mp4')
OUT_JPG = r'C:\Users\LUCKY\.gemini\antigravity\brain\ffd7abd7-9b74-419c-9686-66ac2c611868\kamui_vs_ours_1to1.jpg'


def extract_frame(mp4, t_sec):
    raw = subprocess.run([
        'ffmpeg', '-v', 'error', '-ss', f'{t_sec:.3f}', '-i', mp4,
        '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '640x360', 'pipe:1',
    ], capture_output=True, check=True).stdout
    return Image.frombytes('RGB', (640, 360), raw)


def main():
    ref = Image.open(REF_SHEET).convert('RGB')
    rw, rh = ref.size
    # sheet_min1_dense.jpg is a 4x8 grid (32 cells)
    cw, ch = rw // 4, rh // 8

    def get_ref_cell(cell_1based):
        idx = cell_1based - 1
        r, c = idx // 4, idx % 4
        return ref.crop((c * cw, r * ch, (c + 1) * cw, (r + 1) * ch)).resize((640, 360), Image.LANCZOS)

    pairs = [
        (1,   1.10, '01. Cold Open: Night Camp & Hostile Mob'),
        (4,   7.10, '02. POV Right Hand Draws 3D Sword + HUD'),
        (8,  14.10, '03. Flashback: Bedroom PC Monitor ("A few hours earlier...")'),
        (10, 18.20, '04. Monitor Turns Into Swirling Portal Vortex'),
        (12, 22.40, '05. Waking Up on Village Path + White POV Hands'),
        (19, 36.80, '06. Knockdown Tumble -> Mikey Leaning Over Lens'),
        (22, 43.10, '07. JJ & Mikey Intro + 2D Comic Speech Bubble'),
        (31, 65.50, '08. Inside Cozy House + Sister Quest Compass'),
    ]

    pad = 16
    hdr_h = 42
    row_h = 360 + hdr_h
    canvas_w = 640 * 2 + pad * 3
    canvas_h = row_h * len(pairs) + pad * (len(pairs) + 1)
    out = Image.new('RGB', (canvas_w, canvas_h), (18, 20, 26))
    dr = ImageDraw.Draw(out)
    try:
        fnt = ImageFont.truetype(r'C:\Windows\Fonts\arialbd.ttf', 15)
    except Exception:
        fnt = ImageFont.load_default()

    for i, (ref_idx, our_t, label) in enumerate(pairs):
        y0 = pad + i * (row_h + pad)
        dr.text((pad, y0 + 8), f'REFERENCE (e3RTbJomStQ #{ref_idx:02d}) — {label}', font=fnt, fill=(168, 212, 255))
        dr.text((pad * 2 + 640, y0 + 8), f'OUR 1-TO-1 RENDER (t={our_t:.1f}s, New Situation)', font=fnt, fill=(138, 245, 168))
        out.paste(get_ref_cell(ref_idx), (pad, y0 + hdr_h))
        out.paste(extract_frame(OUR_MP4, our_t), (pad * 2 + 640, y0 + hdr_h))

    out.save(OUT_JPG, quality=92)
    print(f'[1to1_sheet] Saved -> {OUT_JPG}')


if __name__ == '__main__':
    main()
