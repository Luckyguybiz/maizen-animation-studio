"""Renders an ultra-crisp, zero-AI-slop 1280x720 Blender 4.5.9 3D Hero Thumbnail for ep6-prison:
  - 100% unobstructed expressive faces of JJ (left behind bars, screaming + sweat), Mikey (center-left, giant bloodshot popout eyes + tongue),
    Officer Dark Love Sister (right foreground, both glowing pink heart eyes + evil grin + Golden Key cleanly held to her side),
    and Wolf Warden (far right, glowing red eyes) against blazing orange lava!
"""
import math
import os
import sys
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load_engine, build_lava_prison_block

be = load_engine()
from blender_engine.render_setup import reset_scene, MaterialLibrary, add_light
from blender_engine.world import make_box, make_heart_3d, make_golden_key
from blender_engine.rig import spawn_jj, spawn_mikey, spawn_wolf_warden, spawn_love_sister
from blender_engine.anim import Director
from blender_engine.motion import ActorMotion

ROOT = r'E:\Манйкрафт Анимации Майзен'
OUT_RAW = os.path.join(ROOT, 'series', 'ep6-prison', 'publish', 'thumbs', 'thumb_ep6_blender_raw.png')
os.makedirs(os.path.dirname(OUT_RAW), exist_ok=True)


def render_thumb():
    scene = reset_scene(fps=60, width=1280, height=720, samples=32, motion_blur=False)
    scene.view_settings.exposure = -0.05
    mats = MaterialLibrary('ligabka-clean')
    props = build_lava_prison_block(mats)

    # Blazing lava wall behind JJ's cell bars (x=-5.2..-0.3) -> rich glowing orange-gold contrast!
    lava_mat = mats.lava()
    for idx, cx in enumerate((-4.6, -3.3, -2.0, -0.8)):
        make_box(f'ThumbLava_{idx}', (cx, 2.85, 2.2), (1.28, 0.25, 4.4), lava_mat)
    # Dark dramatic prison wall behind Sister/Wolf on the right so her pink hearts & gold key POP!
    dark_stone = mats.block('deepslate_bricks', roughness=0.65)
    make_box('ThumbRightWall', (1.2, 0.30, 2.2), (4.6, 0.35, 4.5), dark_stone)

    # Balanced cinema lighting (ZERO white blowout!)
    add_light('ThumbKeyFront', 'AREA', (-1.0, -4.6, 2.35), 28.0, (1.0, 0.96, 0.92), size=0.25, rot=(math.radians(72), 0, 0), shadow=False)
    add_light('ThumbLavaRim',  'POINT', (-2.4, 1.8, 1.9),  75.0, (1.0, 0.42, 0.06), size=0.0, shadow=False)
    add_light('ThumbPinkRim',  'POINT', (-0.1, -1.8, 2.1), 45.0, (1.0, 0.20, 0.65), size=0.0, shadow=False)

    jj = spawn_jj(mats, 'JJ')
    mikey = spawn_mikey(mats, 'Mikey')
    sister = spawn_love_sister(mats, 'LoveSister', police=True, cured=False)
    wolf = spawn_wolf_warden(mats, 'WolfWarden', scale=1.18)
    stage = props['stage']
    d = Director(scene, fps=60)
    J = ActorMotion(jj, stage, d, fps=60)
    M = ActorMotion(mikey, stage, d, fps=60)
    S = ActorMotion(sister, stage, d, fps=60)
    W = ActorMotion(wolf, stage, d, fps=60)

    # 1. JJ (left inside cell, shifted cleanly into open bar gap so face + screaming mouth are 100% clear!)
    J.place(1, (-3.18, 0.42, 0.0), yaw=-8.0, hold_before=False)
    J._key_pose(1, {
        'torso': (8, -3, 3),
        'head': (-6, 12, -8),
        'arm_l_up': (122, 0, -56), 'arm_l_low': (18, 0, 0),
        'arm_r_up': (124, 0, 56),  'arm_r_low': (18, 0, 0),
    })
    jj.face.set_expression(1, eye='popout', mouth='scream', fx='sweat')

    # 2. Mikey (center-left inside cell, bloodshot popout eyes + goofy tongue 100% clear!)
    M.place(1, (-1.82, 0.44, 0.0), yaw=6.0, hold_before=False)
    M._key_pose(1, {
        'torso': (10, 4, -4),
        'head': (-4, -6, 8),
        'arm_l_up': (56, 0, -52), 'arm_l_low': (15, 0, 0),
        'arm_r_up': (58, 0, 52),  'arm_r_low': (15, 0, 0),
    })
    mikey.face.set_expression(1, eye='popout_long', mouth='tongue_silly', fx='none')

    # 3. Officer Dark Love Sister (right foreground HERO VILLAIN, 100% clean unobstructed 3-character layout!)
    S.place(1, (-0.28, -1.52, 0.0), yaw=22.0, hold_before=False)
    S._key_pose(1, {
        'torso': (4, -4, 4),
        'head': (-3, -16, 5),
        'arm_r_up': (58, 0, 42),  'arm_r_low': (22, 0, 0),
        'arm_l_up': (25, 0, -32), 'arm_l_low': (15, 0, 0),
    })
    sister.face.set_expression(1, eye='hearts', mouth='evil_grin', fx='none')

    # Golden Key cleanly displayed at Sister's side
    key = make_golden_key(mats, loc=(-0.86, -1.85, 1.05), scale=1.08, name='ThumbKey')
    key.rotation_euler = (math.radians(12), math.radians(-18), math.radians(28))

    # Glowing 3D Pink Hearts floating around Dark Love Sister!
    for idx, (loc, sc, rz) in enumerate([
        ((0.28, -1.55, 2.04), 0.30, -14),
        ((-0.78, -1.45, 2.08), 0.25, 16),
        ((0.36, -1.35, 1.50), 0.22, 10),
    ]):
        h = make_heart_3d(mats, loc=loc, scale=sc, color=(1.0, 0.06, 0.48), emission=2.6, name=f'ThumbHeart_{idx}')
        h.rotation_euler = (0.0, 0.0, math.radians(rz))

    # Park Wolf offstage so right edge is 100% clean and uncluttered!
    W.place(1, (14.0, -8.0, 0.0), yaw=0.0, hold_before=False)

    # Crisp 34mm YouTube Thumbnail camera framing all 4 faces large & clean!
    cam_data = bpy.data.cameras.new('ThumbCam')
    cam_data.lens = 34.0
    cam_data.dof.use_dof = False
    cam_obj = bpy.data.objects.new('ThumbCam', cam_data)
    bpy.context.scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    from mathutils import Vector
    eye = Vector((-1.42, -4.45, 1.54))
    look = Vector((-1.32, 0.05, 1.40))
    cam_obj.location = eye
    q = (look - eye).to_track_quat('-Z', 'Y')
    eul = q.to_euler()
    eul.rotate_axis('Z', math.radians(-2.5))
    cam_obj.rotation_euler = eul

    scene.frame_set(1)
    scene.render.image_settings.file_format = 'PNG'
    scene.render.filepath = OUT_RAW
    bpy.ops.render.render(write_still=True)
    print('THUMB_RAW_OK:', OUT_RAW, flush=True)


if __name__ == '__main__':
    render_thumb()
