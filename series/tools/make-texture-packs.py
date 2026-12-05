"""Builds switchable Minecraft texture packs for Maizen Animation Studio (Engine v1 / v2).

Outputs packs into `series/texture-packs/<id>/` with `pack.json` metadata and `block/*.png` tiles:
  1. vanilla-16     — Original Minecraft 16x16 textures (classic Takuto / v1 look)
  2. ligabka-clean  — Clean smooth-shaded lab-tile & refined wood/brick 16x16 pack (modeled on 8PRytF9rUuQ Blender look)
  3. plastic-smooth — Vibrant Bare-Bones / Plastic low-noise 16x16 cartoon pack (ultra-clean under v2 shaders)

Users can also drop any custom Minecraft resource pack (16x16, 32x32, or 64x64) into
`series/texture-packs/<custom-name>/block/` and select it directly from Studio -> Стили!
"""
import json
import os
import shutil
import sys
from PIL import Image, ImageEnhance, ImageFilter

PROJECT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
VANILLA_BLOCK = os.path.join(PROJECT, 'sancho-engine', '.cache', 'blocky', 'textures-26.3', 'block')
PACKS_ROOT = os.path.join(PROJECT, 'series', 'texture-packs')

# Blocks whose textures benefit from crisp tile-border / clean lab-panel smoothing in ligabka-clean
SMOOTH_TILES = {
    'quartz_block_bottom', 'quartz_block_side', 'quartz_block_top', 'quartz_bricks', 'quartz_pillar',
    'smooth_stone', 'polished_andesite', 'polished_deepslate', 'polished_diorite', 'white_terracotta',
    'white_concrete', 'light_gray_concrete', 'gray_concrete', 'pink_concrete', 'iron_block', 'white_wool',
    'pink_wool', 'red_wool', 'light_gray_wool',
}
SKIP_SMOOTH_PREFIXES = ('iron_bars', 'glass', 'lantern', 'torch', 'flower', 'tulip', 'poppy', 'dandelion', 'short_grass', 'fern', 'cobweb', 'cake', 'door', 'trapdoor', 'ladder', 'lever', 'bookshelf')


def box_smooth_16(im: Image.Image, blend: float, sat: float, contrast: float, tile_frame: bool = False) -> Image.Image:
    """Softens harsh high-frequency Minecraft pixel grain while preserving crisp 16x16 pixel readability."""
    rgba = im.convert('RGBA')
    w, h = rgba.size
    # Only transform the first 16x16 frame cleanly (preserve animated strips if any)
    rgb = rgba.crop((0, 0, w, min(h, w))).convert('RGB')
    alpha = rgba.crop((0, 0, w, min(h, w))).getchannel('A')
    blur = rgb.filter(ImageFilter.BoxBlur(1))
    out_rgb = Image.blend(rgb, blur, blend)
    if sat != 1.0:
        out_rgb = ImageEnhance.Color(out_rgb).enhance(sat)
    if contrast != 1.0:
        out_rgb = ImageEnhance.Contrast(out_rgb).enhance(contrast)
    if tile_frame and w == 16 and h == 16:
        # Subtle clean Blender-style lab-tile mortar seam around outer 1px edge (just like Ligabka 8PRytF9rUuQ!)
        px = out_rgb.load()
        for i in range(16):
            for x, y in ((i, 0), (0, i)):
                r, g, b = px[x, y]
                px[x, y] = (int(r * 0.86), int(g * 0.86), int(b * 0.87))
            for x, y in ((i, 15), (15, i)):
                r, g, b = px[x, y]
                px[x, y] = (min(255, int(r * 1.03)), min(255, int(g * 1.03)), min(255, int(b * 1.04)))
    out = out_rgb.convert('RGBA')
    out.putalpha(alpha)
    if h > w:
        full = rgba.copy()
        full.paste(out, (0, 0))
        return full
    return out


def make_plastic_16(im: Image.Image) -> Image.Image:
    """Bare-Bones / Plastic cartoon style: strong grain removal, bold vibrant colors, clean subtle pixel accents."""
    rgba = im.convert('RGBA')
    w, h = rgba.size
    crop_h = min(h, w)
    rgb = rgba.crop((0, 0, w, crop_h)).convert('RGB')
    alpha = rgba.crop((0, 0, w, crop_h)).getchannel('A')
    # Median + box smoothing toward flat vibrant plastic look while keeping structural lines (brick/plank seams)
    sm = rgb.filter(ImageFilter.BoxBlur(1)).filter(ImageFilter.BoxBlur(1))
    out_rgb = Image.blend(rgb, sm, 0.72)
    out_rgb = ImageEnhance.Color(out_rgb).enhance(1.24)
    out_rgb = ImageEnhance.Contrast(out_rgb).enhance(1.08)
    out_rgb = ImageEnhance.Brightness(out_rgb).enhance(1.03)
    out = out_rgb.convert('RGBA')
    out.putalpha(alpha)
    if h > w:
        full = rgba.copy()
        full.paste(out, (0, 0))
        return full
    return out


def build_packs():
    if not os.path.isdir(VANILLA_BLOCK):
        raise SystemExit(f'Missing vanilla textures at {VANILLA_BLOCK}')
    os.makedirs(PACKS_ROOT, exist_ok=True)
    pngs = sorted(f for f in os.listdir(VANILLA_BLOCK) if f.endswith('.png'))

    # 1. vanilla-16 (metadata pointing to engine cache + preview sample tiles)
    v_dir = os.path.join(PACKS_ROOT, 'vanilla-16')
    os.makedirs(os.path.join(v_dir, 'preview'), exist_ok=True)
    for sample in ('grass_block_side', 'stone_bricks', 'oak_planks', 'quartz_block_bottom', 'iron_bars', 'bricks'):
        src = os.path.join(VANILLA_BLOCK, f'{sample}.png')
        if os.path.exists(src):
            shutil.copyfile(src, os.path.join(v_dir, 'preview', f'{sample}.png'))
    with open(os.path.join(v_dir, 'pack.json'), 'w', encoding='utf-8') as f:
        json.dump({
            'id': 'vanilla-16',
            'name': 'Vanilla Minecraft 16×16',
            'desc': 'Стандартные оригинальные текстуры игры (как в v1 / Takuto).',
            'resolution': 16,
            'engineHint': 'v1',
            'builtin': True,
            'texturesDir': os.path.relpath(VANILLA_BLOCK, PROJECT).replace('\\', '/'),
        }, f, ensure_ascii=False, indent=2)

    # 2. ligabka-clean (clean Blender/Lab-tile look modeled on 8PRytF9rUuQ)
    l_dir = os.path.join(PACKS_ROOT, 'ligabka-clean')
    l_blk = os.path.join(l_dir, 'block')
    os.makedirs(l_blk, exist_ok=True)
    os.makedirs(os.path.join(l_dir, 'preview'), exist_ok=True)
    for fn in pngs:
        stem = fn[:-4]
        src = os.path.join(VANILLA_BLOCK, fn)
        dst = os.path.join(l_blk, fn)
        im = Image.open(src)
        if stem.startswith(SKIP_SMOOTH_PREFIXES):
            out = ImageEnhance.Contrast(im.convert('RGBA')).enhance(1.06) if im.mode != 'P' else im.convert('RGBA')
            # Keep alpha crisp on cutouts
            rgba = im.convert('RGBA')
            rgb = ImageEnhance.Color(ImageEnhance.Contrast(rgba.convert('RGB')).enhance(1.06)).enhance(1.08)
            out = rgb.convert('RGBA')
            out.putalpha(rgba.getchannel('A'))
        elif stem in SMOOTH_TILES:
            out = box_smooth_16(im, blend=0.58, sat=1.08, contrast=1.05, tile_frame=(stem in {'quartz_block_bottom', 'quartz_block_side', 'smooth_stone', 'polished_andesite', 'white_concrete', 'light_gray_concrete'}))
        else:
            out = box_smooth_16(im, blend=0.32, sat=1.10, contrast=1.06, tile_frame=False)
        out.save(dst)
    for sample in ('grass_block_side', 'stone_bricks', 'oak_planks', 'quartz_block_bottom', 'iron_bars', 'bricks'):
        src = os.path.join(l_blk, f'{sample}.png')
        if os.path.exists(src):
            shutil.copyfile(src, os.path.join(l_dir, 'preview', f'{sample}.png'))
    with open(os.path.join(l_dir, 'pack.json'), 'w', encoding='utf-8') as f:
        json.dump({
            'id': 'ligabka-clean',
            'name': 'Ligabka Clean 16×16 (Шейдеры v2)',
            'desc': 'Очищенные от шума блоки, чёткие швы плитки в камерах и сочные цвета под шейдеры Blender/v2 (реф 8PRytF9rUuQ).',
            'resolution': 16,
            'engineHint': 'v2',
            'builtin': True,
            'texturesDir': 'series/texture-packs/ligabka-clean/block',
        }, f, ensure_ascii=False, indent=2)

    # 3. plastic-smooth (Bare Bones / Plastic vibrant smooth style)
    p_dir = os.path.join(PACKS_ROOT, 'plastic-smooth')
    p_blk = os.path.join(p_dir, 'block')
    os.makedirs(p_blk, exist_ok=True)
    os.makedirs(os.path.join(p_dir, 'preview'), exist_ok=True)
    for fn in pngs:
        stem = fn[:-4]
        src = os.path.join(VANILLA_BLOCK, fn)
        dst = os.path.join(p_blk, fn)
        im = Image.open(src)
        if stem.startswith(SKIP_SMOOTH_PREFIXES):
            rgba = im.convert('RGBA')
            rgb = ImageEnhance.Color(rgba.convert('RGB')).enhance(1.18)
            out = rgb.convert('RGBA')
            out.putalpha(rgba.getchannel('A'))
        else:
            out = make_plastic_16(im)
        out.save(dst)
    for sample in ('grass_block_side', 'stone_bricks', 'oak_planks', 'quartz_block_bottom', 'iron_bars', 'bricks'):
        src = os.path.join(p_blk, f'{sample}.png')
        if os.path.exists(src):
            shutil.copyfile(src, os.path.join(p_dir, 'preview', f'{sample}.png'))
    with open(os.path.join(p_dir, 'pack.json'), 'w', encoding='utf-8') as f:
        json.dump({
            'id': 'plastic-smooth',
            'name': 'Plastic / Bare Bones 16×16',
            'desc': 'Ультра-гладкий мультяшный стиль без зерна с яркими насыщенными цветами (идеально для ярких обложек и v2).',
            'resolution': 16,
            'engineHint': 'v2',
            'builtin': True,
            'texturesDir': 'series/texture-packs/plastic-smooth/block',
        }, f, ensure_ascii=False, indent=2)

    print(f'Built 3 texture packs in {PACKS_ROOT} ({len(pngs)} block tiles each)')


if __name__ == '__main__':
    build_packs()
