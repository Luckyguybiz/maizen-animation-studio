"""Renders Variant B (Giant Cake + Diamond Pickaxe + Wolf Warden) and Variant C (Hypnotized Heart-Eyes Mikey + Pink Love Beam Chase)
as 100% pure zero-AI-slop 32-sample Blender 4.5.9 3D Hero Thumbnails for YouTube A/B/C Test & Compare!
"""
import math
import os
import sys
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load_engine, build_lava_prison_block

be = load_engine()
from blender_engine.render_setup import reset_scene, MaterialLibrary, add_light
from blender_engine.world import make_box, make_heart_3d, make_giant_cake, make_diamond_pickaxe
from blender_engine.rig import spawn_jj, spawn_mikey, spawn_wolf_warden, spawn_love_sister
from blender_engine.anim import Director
from blender_engine.motion import ActorMotion

ROOT = r'E:\Манйкрафт Анимации Майзен'
OUT_DIR = os.path.join(ROOT, 'series', 'ep6-prison', 'publish', 'thumbs')
os.makedirs(OUT_DIR, exist_ok=True)


def _setup_cam(scene, eye, look, lens=34.0, roll_deg=-2.5):
    cam_data = bpy.data.cameras.new('ThumbCam')
    cam_data.lens = lens
    cam_data.dof.use_dof = False
    cam_obj = bpy.data.objects.new('ThumbCam', cam_data)
    bpy.context.scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    cam_obj.location = Vector(eye)
    q = (Vector(look) - Vector(eye)).to_track_quat('-Z', 'Y')
    eul = q.to_euler()
    eul.rotate_axis('Z', math.radians(roll_deg))
    cam_obj.rotation_euler = eul
    return cam_obj


def render_thumb_b():
    """Variant B: Giant Cake + Glowing Diamond Pickaxe + Star-Eyes Mikey + Shocked JJ + Looming Wolf Warden!"""
    scene = reset_scene(fps=60, width=1280, height=720, samples=32, motion_blur=False)
    scene.view_settings.exposure = -0.04
    mats = MaterialLibrary('ligabka-clean')
    props = build_lava_prison_block(mats)

    lava_mat = mats.lava()
    for idx, cx in enumerate((-4.6, -3.2, -1.8, -0.4)):
        make_box(f'LavaB_{idx}', (cx, 4.4, 2.2), (1.30, 0.25, 4.4), lava_mat)

    add_light('KeyB',  'AREA', (-2.4, -1.6, 2.4), 34.0, (1.0, 0.96, 0.92), size=0.25, rot=(math.radians(68), 0, 0), shadow=False)
    add_light('RimB1', 'POINT', (-2.6, 3.2, 2.1), 85.0, (1.0, 0.45, 0.08), size=0.0, shadow=False)
    add_light('RimB2', 'POINT', (-2.6, 1.0, 1.3), 45.0, (0.15, 0.95, 1.0), size=0.0, shadow=False)

    jj = spawn_jj(mats, 'JJ')
    mikey = spawn_mikey(mats, 'Mikey')
    wolf = spawn_wolf_warden(mats, 'WolfWarden', scale=1.22)
    stage = props['stage']
    d = Director(scene, fps=60)
    J = ActorMotion(jj, stage, d, fps=60)
    M = ActorMotion(mikey, stage, d, fps=60)
    W = ActorMotion(wolf, stage, d, fps=60)

    # Giant Minecraft Cake + Glowing Diamond Pickaxe right in front center-bottom (ZERO bars between camera & scene!)
    cake = make_giant_cake(mats, loc=(-2.55, 2.35, 0.0), name='ThumbCake')
    cake.scale = (1.05, 1.05, 1.05)
    pick = make_diamond_pickaxe(mats, loc=(-2.55, 2.30, 0.85), name='ThumbPick')
    pick.scale = (0.95, 0.95, 0.95)
    pick.rotation_euler = (math.radians(8), math.radians(-22), math.radians(10))

    # Mikey (right of cake, HUGE glowing yellow star-eyes + happy grin, arms wide OUT low so face is 100% clear!)
    M.place(1, (-1.45, 2.75, 0.0), yaw=-18.0, hold_before=False)
    M._key_pose(1, {
        'torso': (10, 4, -4),
        'head': (-4, -12, 6),
        'arm_l_up': (35, 0, -58), 'arm_r_up': (35, 0, 58),
    })
    mikey.face.set_expression(1, eye='stars', mouth='happy_open', fx='none')

    # JJ (left of cake, shocked popout eyes + sweat drop, arms OUT to sides so face is 100% clear!)
    J.place(1, (-3.65, 2.78, 0.0), yaw=18.0, hold_before=False)
    J._key_pose(1, {
        'torso': (6, -4, 4),
        'head': (-4, 12, -6),
        'arm_l_up': (40, 0, -64), 'arm_r_up': (40, 0, 64),
    })
    jj.face.set_expression(1, eye='popout', mouth='scream', fx='sweat')

    # Wolf Warden looming menacingly right behind the cake in center-back (full head cleanly inside frame!)
    W.place(1, (-2.55, 3.85, 0.0), yaw=0.0, hold_before=False)
    W._key_pose(1, {
        'torso': (10, 0, 0),
        'head': (-4, 0, 0),
        'arm_l_up': (45, 0, -52), 'arm_r_up': (45, 0, 52),
    })
    wolf.face.set_expression(1, eye='red_glow', mouth='evil_grin', fx='none')

    # Wide 26mm camera INSIDE the cell -> ALL 3 faces + Giant Cake + Diamond Pickaxe 100% framed & unobstructed!
    _setup_cam(scene, (-2.55, 0.30, 1.56), (-2.55, 2.85, 1.48), lens=26.0, roll_deg=2.0)
    out = os.path.join(OUT_DIR, 'thumb_B_raw.png')
    scene.frame_set(1)
    scene.render.image_settings.file_format = 'PNG'
    scene.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print('THUMB_B_RAW_OK:', out, flush=True)


def render_thumb_c():
    """Variant C: Hypnotized Heart-Eyes Mikey Floating + Panicking JJ + Dark Love Sister Pink Heart Beam!"""
    scene = reset_scene(fps=60, width=1280, height=720, samples=32, motion_blur=False)
    scene.view_settings.exposure = -0.04
    mats = MaterialLibrary('ligabka-clean')
    props = build_lava_prison_block(mats)

    lava_mat = mats.lava()
    for idx, cx in enumerate((-4.6, -3.2, -1.8, -0.4)):
        make_box(f'LavaC_{idx}', (cx, 4.4, 2.2), (1.30, 0.25, 4.4), lava_mat)

    add_light('KeyC',  'AREA', (-2.4, -1.5, 2.3), 32.0, (1.0, 0.96, 0.94), size=0.25, rot=(math.radians(70), 0, 0), shadow=False)
    add_light('PinkC', 'POINT', (-2.3, 1.2, 1.8), 85.0, (1.0, 0.14, 0.62), size=0.0, shadow=False)
    add_light('LavaC', 'POINT', (-3.2, 3.2, 2.0), 75.0, (1.0, 0.45, 0.08), size=0.0, shadow=False)

    jj = spawn_jj(mats, 'JJ')
    mikey = spawn_mikey(mats, 'Mikey')
    sister = spawn_love_sister(mats, 'LoveSister', police=True, cured=False)
    stage = props['stage']
    d = Director(scene, fps=60)
    J = ActorMotion(jj, stage, d, fps=60)
    M = ActorMotion(mikey, stage, d, fps=60)
    S = ActorMotion(sister, stage, d, fps=60)

    # JJ foreground-left screaming in sheer terror (arms wide OUT, full face 100% inside frame!)
    J.place(1, (-3.48, 2.65, 0.0), yaw=14.0, hold_before=False)
    J._key_pose(1, {
        'torso': (8, -4, 4),
        'head': (-4, 12, -8),
        'arm_l_up': (45, 0, -64), 'arm_r_up': (45, 0, 64),
    })
    jj.face.set_expression(1, eye='panic_blue', mouth='scream', fx='sweat')

    # Hypnotized Floating Mikey center with HUGE PINK HEART EYES (arms wide OUT, face 100% clear!)
    M.place(1, (-2.50, 3.15, 0.28), yaw=6.0, hold_before=False)
    M._key_pose(1, {
        'torso': (10, 4, -4),
        'head': (-4, -6, 8),
        'arm_l_up': (42, 0, -60), 'arm_r_up': (42, 0, 60),
    })
    mikey.face.set_expression(1, eye='hearts', mouth='happy_open', fx='none')

    # Dark Love Sister right foreground casting giant glowing Pink Heart (full face 100% inside frame!)
    S.place(1, (-1.45, 2.65, 0.0), yaw=-18.0, hold_before=False)
    S._key_pose(1, {
        'torso': (6, -4, 4),
        'head': (-4, -14, 6),
        'arm_r_up': (45, 0, 58), 'arm_l_up': (32, 0, -52),
    })
    sister.face.set_expression(1, eye='hearts', mouth='evil_grin', fx='none')

    # Glowing 3D Pink Hearts floating cleanly between characters!
    for idx, (loc, sc, rz) in enumerate([
        ((-1.95, 2.65, 1.38), 0.34, -12),
        ((-3.02, 2.75, 2.15), 0.26, 18),
        ((-2.02, 2.85, 2.25), 0.24, -16),
    ]):
        h = make_heart_3d(mats, loc=loc, scale=sc, color=(1.0, 0.05, 0.48), emission=2.8, name=f'HeartC_{idx}')
        h.rotation_euler = (0.0, 0.0, math.radians(rz))

    # Wide 26mm camera INSIDE cell -> ALL 3 faces 100% unobstructed & centered!
    _setup_cam(scene, (-2.50, 0.25, 1.54), (-2.50, 2.85, 1.48), lens=26.0, roll_deg=-2.0)
    out = os.path.join(OUT_DIR, 'thumb_C_raw.png')
    scene.frame_set(1)
    scene.render.image_settings.file_format = 'PNG'
    scene.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print('THUMB_C_RAW_OK:', out, flush=True)


if __name__ == '__main__':
    render_thumb_b()
    render_thumb_c()
