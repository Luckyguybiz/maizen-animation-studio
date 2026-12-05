"""Renders 4 Blender 4.5.9 EEVEE Next verification sheets for all 5 character rigs, all 3D emotions, and all Minecraft props!"""
import json
import math
import os
import sys
import bpy

ROOT = r'E:\Манйкрафт Анимации Майзен'
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

# Import package cleanly via importlib since folder has hyphen
import importlib.util

def _load_pkg():
    import types
    pkg = types.ModuleType('blender_engine')
    pkg.__path__ = [os.path.join(ROOT, 'blender-engine')]
    sys.modules['blender_engine'] = pkg
    for mod in ('__init__', 'render_setup', 'world', 'rig', 'anim'):
        name = 'blender_engine' if mod == '__init__' else f'blender_engine.{mod}'
        spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, 'blender-engine', f'{mod}.py'))
        m = importlib.util.module_from_spec(spec)
        if mod == '__init__':
            m.__path__ = pkg.__path__
        sys.modules[name] = m
        spec.loader.exec_module(m)
    return sys.modules['blender_engine']

be = _load_pkg()
from blender_engine.render_setup import reset_scene, add_light, MaterialLibrary
from blender_engine.world import (
    VoxelWorld, make_prison_toilet, make_minecraft_bed, make_wall_button, make_lever,
    make_hinged_cell_door, make_giant_cake, make_diamond_pickaxe, make_golden_key,
    make_heart_3d, make_star_3d, make_cardboard_box, make_tnt, make_slime_block,
    make_giant_cookie, make_love_crystal, make_minecart, make_comic_text, make_box,
)
from blender_engine.rig import spawn_jj, spawn_mikey, spawn_love_sister, spawn_wolf_warden, spawn_guard
from blender_engine.anim import look_quat

OUT_DIR = r'E:\Манйкрафт Анимации Майзен\series\ep6-prison\assets_blender'
os.makedirs(OUT_DIR, exist_ok=True)


def build_studio_cell(mats: MaterialLibrary):
    """Mini glossy white-tiled Ligabka prison studio with warm lava window behind bars for crisp showcase lighting!"""
    w = VoxelWorld(mats, 'ShowcaseCell')
    tile = mats.prison_tile()
    fl = mats.prison_floor()
    lava = mats.lava()
    # Floor, back wall, side walls, ceiling
    w.box(-4, -4, -0.5, 4, 4, 0.0, fl)
    w.box(-4, 2.2, 0.0, 4, 2.8, 4.5, tile)
    w.box(-4.2, -4, 0.0, -3.6, 4, 4.5, tile)
    w.box(3.6, -4, 0.0, 4.2, 4, 4.5, tile)
    w.box(-4, -4, 4.4, 4, 4, 4.9, tile)
    # Emissive lava window strip on right back wall behind iron bars!
    w.box(1.1, 2.05, 0.8, 3.3, 2.25, 2.6, lava)
    w.iron_bars_wall(1.0, 1.92, 0.7, 3.4, 1.92, 2.7, spacing=0.35)
    w.build()

    add_light('Key', 'AREA', (-1.5, -2.6, 3.4), 160, (1.0, 0.98, 0.96), size=2.4, rot=(0.55, 0.0, -0.45))
    add_light('Fill', 'AREA', (2.2, -2.0, 2.4), 75, (0.86, 0.93, 1.0), size=2.2, rot=(0.8, 0.0, 0.7))
    add_light('LavaBounce', 'POINT', (2.0, 1.5, 1.7), 65, (1.0, 0.48, 0.14), size=0.6)


def make_cam(eye, look, fov=54.0, roll=0.0):
    cd = bpy.data.cameras.new('ShowCam')
    cd.lens_unit = 'FOV'
    cd.sensor_fit = 'VERTICAL'
    cd.angle = math.radians(fov)
    cd.dof.use_dof = True
    cd.dof.focus_distance = max(0.3, (bpy.mathutils.Vector(look) - bpy.mathutils.Vector(eye)).length) if hasattr(bpy, 'mathutils') else 2.2
    cd.dof.aperture_fstop = 4.0
    c = bpy.data.objects.new('ShowCam', cd)
    c.location = eye
    c.rotation_euler = look_quat(eye, look, roll)
    bpy.context.scene.collection.objects.link(c)
    bpy.context.scene.camera = c
    return c


MANIFEST = []

def stitch(tiles, cols, out_path):
    MANIFEST.append({'tiles': tiles, 'cols': cols, 'out': out_path})
    print('QUEUED_SHEET:', out_path, len(tiles), flush=True)


def render_char_sheet(char_type, configs, out_name):
    scene = reset_scene(fps=30, width=640, height=360, samples=12, motion_blur=False)
    scene.render.image_settings.file_format = 'PNG'
    mats = MaterialLibrary('ligabka-clean')
    build_studio_cell(mats)

    if char_type == 'jj':
        ch = spawn_jj(mats, 'JJ')
    else:
        ch = spawn_mikey(mats, 'Mikey')
        make_prison_toilet(mats, (-1.15, 0.35, 0.0), rot_z=0.35, name='ToiletProp')

    from mathutils import Vector
    cam = make_cam((0.0, -1.75, 1.55), (0.0, 0.0, 1.48), fov=56.0)
    tiles = []
    for idx, cfg in enumerate(configs, 1):
        label, eye, mouth, fx, pose, roll, cam_eye, cam_look, fov = cfg
        ch.set_root(idx, loc=(0, 0, 0), yaw=0)
        ch.pose(idx, pose)
        ch.face.set_expression(idx, eye=eye, mouth=mouth, fx=fx if fx else 'none')
        cam.location = cam_eye
        cam.rotation_euler = look_quat(cam_eye, cam_look, roll)
        cam.data.angle = math.radians(fov)
        cam.data.dof.focus_distance = (Vector(cam_look) - Vector(cam_eye)).length
        scene.frame_set(idx)
        fp = os.path.join(OUT_DIR, f'_tmp_{char_type}_{idx}.png')
        scene.render.filepath = fp
        bpy.ops.render.render(write_still=True)
        tiles.append((fp, f'{idx}. {label}'))
    stitch(tiles, 3, os.path.join(OUT_DIR, out_name))


def render_villains_sheet():
    scene = reset_scene(fps=30, width=640, height=360, samples=12, motion_blur=False)
    scene.render.image_settings.file_format = 'PNG'
    mats = MaterialLibrary('ligabka-clean')
    build_studio_cell(mats)
    _, _ = make_wall_button(mats, (-0.85, 0.5, 1.55), rot_z=-math.pi * 0.5, name='DemoBtn')

    from mathutils import Vector
    cam = make_cam((0.35, -2.0, 1.65), (0.0, 0.0, 1.55), fov=54.0)

    wolf = spawn_wolf_warden(mats, 'Wolf', scale=1.22)
    sis_p = spawn_love_sister(mats, 'SisPol', police=True, cured=False)
    sis_d = spawn_love_sister(mats, 'SisDark', police=False, cured=False)
    sis_c = spawn_love_sister(mats, 'SisCure', police=False, cured=True)
    grd = spawn_guard(mats, 'Guard')

    all_chars = [wolf, sis_p, sis_d, sis_c, grd]
    specs = [
        ('WolfWarden: red_glow + evil_grin', wolf, 'red_glow', 'evil_grin', 'none', 'villain_menace', -5, (0.45, -1.95, 1.85), (0.0, -0.1, 1.95), 54),
        ('WolfWarden: press_button', wolf, 'red_glow', 'evil_grin', 'none', 'press_button', -6, (0.95, -1.65, 1.75), (-0.35, 0.15, 1.55), 56),
        ('LoveSister (Police): hearts + evil_grin', sis_p, 'hearts', 'evil_grin', 'hearts', 'villain_menace', 5, (-0.35, -1.75, 1.50), (0.0, 0.0, 1.55), 54),
        ('LoveSister (Dark): red_glow + cast_love', sis_d, 'red_glow', 'evil_grin', 'hearts', 'cast_love', -6, (0.45, -2.10, 1.15), (0.0, 0.0, 1.45), 58),
        ('JJ Sister (Cured): normal + happy_open', sis_c, 'normal', 'happy_open', 'none', 'cheer', 0, (0.20, -2.05, 1.45), (0.0, 0.0, 1.42), 54),
        ('Villager Guard: wide_shock + question', grd, 'wide_shock', 'gasp_o', 'question', 'idle', 4, (-0.30, -1.95, 1.55), (0.0, 0.0, 1.55), 54),
    ]
    tiles = []
    for idx, (lbl, target, eye, mouth, fx, pose, roll, ce, cl, fov) in enumerate(specs, 1):
        for ch in all_chars:
            ch.set_root(idx, loc=(0, 0, 0) if ch is target else (30, 30, 0), yaw=0)
        target.pose(idx, pose)
        target.face.set_expression(idx, eye=eye, mouth=mouth, fx=fx)
        cam.location = ce
        cam.rotation_euler = look_quat(ce, cl, roll)
        cam.data.angle = math.radians(fov)
        cam.data.dof.focus_distance = (Vector(cl) - Vector(ce)).length
        scene.frame_set(idx)
        fp = os.path.join(OUT_DIR, f'_tmp_vil_{idx}.png')
        scene.render.filepath = fp
        bpy.ops.render.render(write_still=True)
        tiles.append((fp, f'{idx}. {lbl}'))
    stitch(tiles, 3, os.path.join(OUT_DIR, 'sheet_3_villains_guard.jpg'))


def render_props_sheet():
    scene = reset_scene(fps=30, width=640, height=360, samples=12, motion_blur=False)
    scene.render.image_settings.file_format = 'PNG'
    mats = MaterialLibrary('ligabka-clean')
    w = VoxelWorld(mats, 'PropsStage')
    w.box(-12, -4, -0.5, 22, 5, 0.0, mats.prison_floor())
    w.box(-12, 3.0, 0.0, 22, 3.6, 4.5, mats.prison_tile())
    w.box(-12, -4, 4.4, 22, 5, 4.9, mats.prison_tile())
    # Panel 1: Lava wall behind bars + bright glowing doorway!
    w.box(-10.5, 2.85, 0.2, -6.5, 3.05, 3.4, mats.lava())
    w.iron_bars_wall(-10.6, 2.60, 0.0, -6.4, 2.60, 3.6, spacing=0.36)
    w.box(-5.5, 2.90, 0.0, -4.0, 3.05, 2.8, mats.bright_door_glow())
    w.build()

    for lx in (-8, -2, 4, 10, 16):
        add_light(f'L_{lx}', 'AREA', (lx, -1.8, 3.6), 140, (1.0, 0.98, 0.96), size=2.4, rot=(0.45, 0, 0))
    add_light('LavaP', 'POINT', (-8.5, 1.8, 1.6), 80, (1.0, 0.46, 0.12), size=0.6)

    # Panel 1 (x=-8): Toilet + Red Bed + Lava Bars + Bright Door
    make_prison_toilet(mats, (-9.4, 1.1, 0.0), rot_z=0.35, name='P_Toilet')
    make_minecraft_bed(mats, (-7.2, 0.9, 0.0), rot_z=0.0, color='red', name='P_Bed')

    # Panel 2 (x=-2): Hinged Iron Cell Door + Lever + Wall Button
    door = make_hinged_cell_door(mats, (-3.0, 1.2, 0.0), width=1.6, height=2.5, name='P_Door')
    door.rotation_euler = (0, 0, -0.35)
    make_lever(mats, (-0.8, 2.95, 1.4), rot_z=math.pi, name='P_Lever')
    make_wall_button(mats, (-0.1, 2.95, 1.4), rot_z=math.pi, name='P_Btn')

    # Panel 3 (x=4): Giant Cake + Smashed Cake + Pickaxe + Golden Key
    make_giant_cake(mats, (3.1, 0.6, 0.0), scale=1.0, smashed=False, name='P_Cake')
    make_giant_cake(mats, (4.7, 0.7, 0.0), scale=0.95, smashed=True, name='P_SmashedCake')
    pk = make_diamond_pickaxe(mats, (3.8, 0.3, 0.85), name='P_Pick')
    pk.rotation_euler = (0.2, 0.45, 0.3)
    ky = make_golden_key(mats, (4.7, 0.3, 1.15), scale=1.1, name='P_Key')
    ky.rotation_euler = (0.1, 0.25, 0.2)

    # Panel 4 (x=10): TNT + SlimeBlock + GiantCookie + CardboardBox
    make_tnt(mats, (8.8, 0.8, 0.0), scale=0.9, name='P_TNT')
    make_slime_block(mats, (10.0, 0.9, 0.0), scale=0.95, name='P_Slime')
    make_cardboard_box(mats, (11.3, 0.9, 0.0), name='P_Box')
    ck = make_giant_cookie(mats, (9.9, 0.0, 0.05), scale=0.9, name='P_Cookie')
    ck.rotation_euler = (0.35, 0, 0.2)

    # Panel 5 (x=15): Pink Lasers + Love Crystal + 3D Hearts + Stars
    for lz in (0.6, 1.2, 1.8):
        make_box(f'Laser_{lz}', (14.5, 1.2, lz), (2.6, 0.06, 0.06), mats.neon_pink_laser())
    make_love_crystal(mats, (15.2, 0.4, 1.3), scale=0.95, name='P_Crystal')
    make_heart_3d(mats, (14.0, 0.2, 1.6), scale=0.7, name='P_Heart')
    make_star_3d(mats, (14.0, 0.2, 0.9), scale=1.1, name='P_Star')

    # Panel 6 (x=19): Minecart + Pink Minecart + 3D Comic Text HEEELP!!!
    make_minecart(mats, (18.4, 0.8, 0.0), pink=False, name='P_Cart1')
    make_minecart(mats, (19.9, 0.9, 0.0), pink=True, name='P_Cart2')
    make_comic_text(mats, 'HEEELP!!!', (19.1, 0.5, 1.75), size=0.52, name='P_Text')

    from mathutils import Vector
    cam = make_cam((-8, -2.5, 1.6), (-8, 1.0, 1.2), fov=56.0)
    shots = [
        ('Glossy Lava Prison Cell + Toilet + Bed + Doorway', (-7.8, -2.4, 1.75), (-8.0, 1.6, 1.25), 58),
        ('Hinged Cell Door + Working Lever + Wall Button', (-1.8, -1.8, 1.45), (-1.4, 1.8, 1.35), 54),
        ('Giant Cake + Smashed Cake + Diamond Pickaxe + Key', (4.0, -1.8, 1.35), (4.0, 0.6, 0.72), 54),
        ('TNT + Translucent Slime + Stealth Box + Cookie', (10.0, -2.0, 1.35), (10.0, 0.7, 0.65), 54),
        ('Neon Pink Lasers + Love Crystal + 3D Hearts/Stars', (14.6, -2.1, 1.35), (14.6, 0.7, 1.25), 56),
        ('Minecarts + 3D Outlined Comic Text (HEEELP!!!)', (19.1, -2.4, 1.45), (19.1, 0.7, 1.05), 56),
    ]
    tiles = []
    for idx, (lbl, ce, cl, fov) in enumerate(shots, 1):
        cam.location = ce
        cam.rotation_euler = look_quat(ce, cl, 0.0)
        cam.data.angle = math.radians(fov)
        cam.data.dof.focus_distance = (Vector(cl) - Vector(ce)).length
        scene.frame_set(idx)
        fp = os.path.join(OUT_DIR, f'_tmp_prp_{idx}.png')
        scene.render.filepath = fp
        bpy.ops.render.render(write_still=True)
        tiles.append((fp, f'{idx}. {lbl}'))
    stitch(tiles, 3, os.path.join(OUT_DIR, 'sheet_4_props_world.jpg'))


def main():
    jj_cfgs = [
        ('JJ: normal + smile',               'normal',     'smile',      None,     'idle',            0,  (0.0, -1.55, 1.65), (0.0, 0.0, 1.62), 54),
        ('JJ: normal + happy_open',          'normal',     'happy_open', None,     'cheer',           3,  (0.0, -1.65, 1.60), (0.0, 0.0, 1.62), 56),
        ('JJ: scream_arms_out (wide FOV!)',  'panic_blue', 'scream',     None,     'scream_arms_out', -7, (0.0, -1.35, 1.62), (0.0, 0.0, 1.62), 64),
        ('JJ: hands_on_head panic',          'panic_blue', 'scream',     'sweat',  'hands_on_head',   6,  (0.25, -1.65, 1.85), (0.0, 0.0, 1.58), 58),
        ('JJ: star eyes amazed',             'stars',      'happy_open', None,     'star_amazed',     -5, (0.0, -1.50, 1.52), (0.0, 0.0, 1.65), 58),
        ('JJ: popout bloodshot shock',       'popout',     'scream',     'exclaim','scream_arms_out', 6,  (-0.20, -1.55, 1.65), (0.0, 0.0, 1.68), 58),
        ('JJ: love curse hearts',            'hearts',     'smile',      'hearts', 'love_float',      -4, (0.15, -1.85, 1.65), (0.0, 0.0, 1.62), 56),
        ('JJ: dizzy + 3 golden stars',       'wide_shock', 'scream',     'stars',  'dizzy_stumble',   5,  (0.0, -1.75, 1.72), (0.0, 0.0, 1.72), 56),
        ('JJ: angry + sweat/anger vein',     'normal',     'angry',      'anger',  'karate',          -4, (0.35, -1.75, 1.55), (0.0, 0.0, 1.55), 56),
    ]
    render_char_sheet('jj', jj_cfgs, 'sheet_1_jj_emotions.jpg')

    mik_cfgs = [
        ('Mikey: normal + tongue_silly',     'normal',     'tongue_silly', None,          'idle',            0,  (0.0, -1.55, 1.65), (0.0, 0.0, 1.62), 54),
        ('Mikey: >< squint sit_toilet!',     'squint',     'scream',       None,          'sit_toilet',      -6, (0.65, -2.05, 1.35), (0.0, 0.0, 1.15), 58),
        ('Mikey: HUGE yellow star eyes!',    'stars',      'tongue_silly', None,          'star_amazed',     6,  (0.0, -1.35, 1.52), (0.0, 0.0, 1.66), 62),
        ('Mikey: POPOUT bloodshot eyes!',    'popout',     'tongue_silly', None,          'poke_bars',       -6, (-0.15, -1.35, 1.62), (0.0, 0.0, 1.65), 62),
        ('Mikey: popout + IRON BAR COLLAR!', 'popout',     'tongue_silly', 'bar_collar',  'idle',            5,  (0.25, -1.85, 1.55), (0.0, 0.0, 1.48), 58),
        ('Mikey: love curse heart eyes',     'hearts',     'happy_open',   'hearts',      'love_float',      -5, (0.15, -1.85, 1.65), (0.0, 0.0, 1.62), 56),
        ('Mikey: dizzy X + 3 golden stars',  'dizzy',      'gasp_o',       'stars',       'dizzy_stumble',   5,  (0.0, -1.75, 1.72), (0.0, 0.0, 1.72), 56),
        ('Mikey: karate action stance',      'normal',     'angry',        'anger',       'karate',          -5, (0.45, -2.05, 1.35), (0.0, 0.0, 1.35), 58),
        ('Mikey: wide_shock + exclaim',      'wide_shock', 'scream',       'exclaim',     'hands_on_head',   6,  (0.0, -1.75, 1.72), (0.0, 0.0, 1.66), 56),
    ]
    render_char_sheet('mikey', mik_cfgs, 'sheet_2_mikey_emotions.jpg')

    render_villains_sheet()
    render_props_sheet()

    with open(os.path.join(OUT_DIR, '_manifest.json'), 'w', encoding='utf-8') as f:
        json.dump(MANIFEST, f, indent=1, ensure_ascii=False)
    print('ALL_SHOWCASE_DONE', flush=True)


if __name__ == '__main__':
    main()
