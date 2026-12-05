"""Generates a 36-frame Full-Movie Audit Contact Sheet + 3 Crisp 3D A/B/C YouTube Thumbnails + SEO Metadata
for `ep12-skyblock-pov` ("YOU Got TRAPPED on SKYBLOCK With JJ & MIKEY!").
"""
import json
import os
import subprocess
from PIL import Image, ImageDraw, ImageFont

ROOT = r'E:\Манйкрафт Анимации Майзен'
EP12_RENDER = os.path.join(ROOT, 'series', 'ep12-skyblock-pov', 'render')
MP4 = os.path.join(EP12_RENDER, 'ep12-skyblock-pov-10min.mp4')
PUB_DIR = r'c:\Users\LUCKY\Desktop\Maizen Анимации\publish_out\03_ep12_skyblock_pov'
ART_DIR = r'C:\Users\LUCKY\.gemini\antigravity\brain\ffd7abd7-9b74-419c-9686-66ac2c611868'
os.makedirs(PUB_DIR, exist_ok=True)


def grab_frame(t_sec, size=(1280, 720)):
    w, h = size
    raw = subprocess.run([
        'ffmpeg', '-v', 'error', '-ss', f'{t_sec:.2f}', '-i', MP4,
        '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}', 'pipe:1',
    ], capture_output=True, check=True).stdout
    return Image.frombytes('RGB', (w, h), raw)


def build_36_audit_sheet():
    dur = float(subprocess.check_output([
        'ffprobe', '-v', 'error', '-show_entries', 'format=duration',
        '-of', 'default=noprint_wrappers=1:nokey=1', MP4,
    ], text=True).strip())

    cw, ch = 320, 180
    sheet = Image.new('RGB', (cw * 6, ch * 6), (14, 16, 22))
    dr = ImageDraw.Draw(sheet)
    try:
        fnt = ImageFont.truetype(r'C:\Windows\Fonts\arialbd.ttf', 15)
    except Exception:
        fnt = ImageFont.load_default()

    for i in range(36):
        t = 1.5 + (dur - 3.0) * (i / 35.0)
        im = grab_frame(t, (cw, ch))
        r, c = i // 6, i % 6
        x0, y0 = c * cw, r * ch
        sheet.paste(im, (x0, y0))
        mm, ss = int(t // 60), t % 60
        dr.rectangle([x0 + 4, y0 + 4, x0 + 96, y0 + 24], fill=(10, 12, 16))
        dr.text((x0 + 8, y0 + 5), f'#{i+1:02d} {mm}:{ss:04.1f}', font=fnt, fill=(138, 245, 168))

    out_p = os.path.join(ART_DIR, 'ep12_full_10min_audit_36.jpg')
    sheet.save(out_p, quality=90)
    print(f'[audit] 36-frame full 10-min sheet ({dur:.1f}s) -> {out_p}')
    return dur


def build_abc_thumbnails():
    # Clean, high-CTR Kamui/Maizen-style 1280x720 thumbnails extracted from crisp rendered 3D moments + vibrant border/arrow
    picks = [
        (46.0,  'thumb_A_oneblock_pov.jpg',   (255, 218, 36)),  # Act 1: Mining Magic One-Block with Diamond Pickaxe + JJ & Mikey!
        (146.0, 'thumb_B_slime_bridge.jpg',   (68, 245, 98)),   # Act 3: Narrow Sky-Bridge Giant Slime Rescue!
        (512.0, 'thumb_C_obsidian_boss.jpg',  (88, 224, 255)),  # Act 9/10: Giant Obsidian Boss & Swirling Sky Portal!
    ]
    for t_sec, fname, border_rgb in picks:
        im = grab_frame(t_sec, (1280, 720))
        dr = ImageDraw.Draw(im)
        dr.rectangle([0, 0, 1279, 719], outline=border_rgb, width=10)
        out_pub = os.path.join(PUB_DIR, fname)
        im.save(out_pub, quality=95)

    seo = {
        'titles_abc': [
            'YOU Got TRAPPED on ONE BLOCK With JJ and MIKEY! - Minecraft Animation',
            'YOU Got SUCKED Into MAIZEN SKYBLOCK! (First Person POV Minecraft Animation)',
            'Surviving 100 SKYBLOCK Traps With JJ & MIKEY! - Minecraft POV Animation',
        ],
        'description': (
            'What happens when YOU get sucked into a floating One-Block Skyblock island in Minecraft with JJ, Mikey, '
            'and Sister?! Watch in First-Person POV as you mine the Magic One-Block, cross narrow sky-bridges over the void, '
            'survive Mikey\'s Giant Cake trapdoor, battle cave zombies, pull off an Ender Pearl lava clutch, and defeat the '
            'Giant Obsidian Titan to open the Sky Portal home!\n\n'
            '#Minecraft #MinecraftAnimation #Maizen #Skyblock #POV'
        ),
        'tags': [
            'minecraft animation', 'maizen', 'jj and mikey', 'mikey and jj', 'you got sucked into minecraft',
            'first person minecraft animation', 'minecraft pov', 'one block', 'skyblock', 'kamui animation style',
        ],
        'category': 'Gaming (Minecraft)',
    }
    with open(os.path.join(PUB_DIR, 'seo_abc_metadata.json'), 'w', encoding='utf-8') as f:
        json.dump(seo, f, indent=2, ensure_ascii=False)
    print(f'[thumbs] Saved 3 A/B/C thumbnails + SEO metadata -> {PUB_DIR}')


if __name__ == '__main__':
    build_36_audit_sheet()
    build_abc_thumbnails()
