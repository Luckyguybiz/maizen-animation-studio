"""Clean 1-to-1 Takuto/Ligabka 2D finishing pass for ep6-prison 3D engine renders (ZERO AI slop, ZERO MS-Paint clutter).

Takes crisp 1920x1080 renders from sancho-engine (render-blocky.ts --stills) and adds:
  - Punchy YouTube cinema grade (clean vibrance, contrast, crispness)
  - Subtle iconic Takuto outer edge glow vignette (magenta/crimson/gold)
  - Crisp Takuto bold '?!' with thick white + black stroke in top-left
  - Authentic Minecraft 16x16 pixel-art red hearts (NEAREST scale + soft drop shadow)
"""
import glob
import math
import os
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
EP = os.path.dirname(HERE)
PROJECT = os.path.dirname(os.path.dirname(EP))
THUMBS = os.path.join(EP, 'publish', 'thumbs')
RAW = os.path.join(THUMBS, 'raw')
PARTICLES = os.path.join(PROJECT, 'sancho-engine', '.cache', 'blocky', 'textures-26.3', 'particle')
FONTS = os.path.join(PROJECT, 'studio', 'fonts')


def load_font(size):
    for p in (
        'C:/Windows/Fonts/ariblk.ttf',
        'C:/Windows/Fonts/impact.ttf',
        os.path.join(FONTS, 'DejaVuSans-Bold.ttf'),
    ):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def dutch_tilt(im, angle):
    if not angle:
        return im.resize((1280, 720), Image.LANCZOS)
    rot = im.rotate(angle, resample=Image.BICUBIC, expand=False)
    w, h = rot.size
    zoom = 1.0 + abs(math.sin(math.radians(angle))) * 1.85
    cw, ch = int(w / zoom), int(h / zoom)
    x0, y0 = (w - cw) // 2, (h - ch) // 2
    return rot.crop((x0, y0, x0 + cw, y0 + ch)).resize((1280, 720), Image.LANCZOS)


def add_edge_glow(im, color=(255, 34, 148), strength=0.36):
    w, h = im.size
    mask = Image.new('L', (w, h), 255)
    d = ImageDraw.Draw(mask)
    pad_x, pad_y = int(w * 0.06), int(h * 0.08)
    d.rounded_rectangle([pad_x, pad_y, w - pad_x, h - pad_y], radius=int(h * 0.16), fill=0)
    mask = mask.filter(ImageFilter.GaussianBlur(radius=int(h * 0.095)))
    mask = mask.point(lambda p: int(p * strength))
    glow = Image.new('RGBA', (w, h), (*color, 255))
    glow.putalpha(mask)
    return Image.alpha_composite(im.convert('RGBA'), glow)


def draw_outlined_symbol(im, text, pos, size=146, fill=(242, 26, 44), white_w=12, black_w=20, angle=7):
    font = load_font(size)
    canvas = Image.new('RGBA', (420, 280), (0, 0, 0, 0))
    d = ImageDraw.Draw(canvas)
    cx, cy = 80, 45
    d.text((cx, cy), text, font=font, fill=(14, 10, 16, 255), stroke_width=black_w, stroke_fill=(14, 10, 16, 255))
    d.text((cx, cy), text, font=font, fill=(255, 255, 255, 255), stroke_width=white_w, stroke_fill=(255, 255, 255, 255))
    d.text((cx, cy), text, font=font, fill=(*fill, 255))
    rot = canvas.rotate(angle, resample=Image.BICUBIC, expand=True)
    im.alpha_composite(rot, pos)
    return im


def paste_pixel_heart(im, x, y, size=72, angle=0):
    hp = os.path.join(PARTICLES, 'heart.png')
    if not os.path.exists(hp):
        return im
    h = Image.open(hp).convert('RGBA').resize((size, size), Image.NEAREST)
    if angle:
        h = h.rotate(angle, resample=Image.BICUBIC, expand=True)
    shadow = Image.new('RGBA', (h.width + 20, h.height + 20), (0, 0, 0, 0))
    sa = h.getchannel('A').point(lambda p: int(p * 0.50))
    dark = Image.new('RGBA', h.size, (30, 0, 20, 255))
    dark.putalpha(sa)
    shadow.paste(dark, (10, 12))
    shadow = shadow.filter(ImageFilter.GaussianBlur(6))
    im.alpha_composite(shadow, (x - 10, y - 10))
    im.alpha_composite(h, (x, y))
    return im


def color_grade(im, sat=1.18, contrast=1.10, bright=1.06, sharp=1.22):
    im = ImageEnhance.Color(im).enhance(sat)
    im = ImageEnhance.Contrast(im).enhance(contrast)
    im = ImageEnhance.Brightness(im).enhance(bright)
    im = ImageEnhance.Sharpness(im).enhance(sharp)
    return im


def main():
    raws = sorted(glob.glob(os.path.join(RAW, '*.png')))
    if len(raws) < 3:
        raise SystemExit(f'Need 3 raw renders in {RAW}, found {len(raws)}')

    configs = [
        ('thumb_A.jpg', -4.0, (255, 32, 148), 0.38, '?!', (242, 26, 44), [(1060, 95, 76, -10), (1140, 195, 58, 12)]),
        ('thumb_B.jpg',  4.0, (255, 28, 60),  0.35, '?!', (255, 34, 48), [(1075, 85, 72, 10), (1145, 185, 56, -12)]),
        ('thumb_C.jpg', -3.5, (255, 178, 22), 0.30, '?!', (255, 206, 26), [(1095, 95, 64, 12)]),
    ]

    for src, (out_name, tilt, glow_col, glow_str, sym, sym_col, hearts) in zip(raws[:3], configs):
        im = Image.open(src).convert('RGB')
        im = dutch_tilt(im, tilt)
        im = color_grade(im)
        im = add_edge_glow(im, color=glow_col, strength=glow_str)
        for hx, hy, hsz, hang in hearts:
            im = paste_pixel_heart(im, hx, hy, hsz, hang)
        im = draw_outlined_symbol(im, sym, (8, -12), size=144, fill=sym_col, white_w=11, black_w=19, angle=7)
        out_path = os.path.join(THUMBS, out_name)
        im.convert('RGB').save(out_path, quality=95, subsampling=0)
        print(f'Saved {out_path} ({os.path.getsize(out_path) // 1024} KB)')


if __name__ == '__main__':
    main()
