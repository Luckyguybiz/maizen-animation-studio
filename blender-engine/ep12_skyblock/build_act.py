"""Builds & renders each of the 10 Skyblock POV Acts (`act 1..10`, ~61s each = 10:08 total @ 30 FPS)
for `ep12-skyblock-pov`: "YOU Got TRAPPED on SKYBLOCK With JJ & MIKEY!"

Usage:
  blender.exe -b -P build_act.py -- --act 1 --still
  blender.exe -b -P build_act.py -- --act 1 --render
"""
import json
import math
import os
import sys
import bpy
import numpy as np

THIS_DIR = os.path.dirname(os.path.abspath(__file__))
if THIS_DIR not in sys.path:
    sys.path.insert(0, THIS_DIR)

from sky_engine import (
    EP12_CACHE, EP12_DIR, EP12_RENDER, FPS, SKINS_DIR,
    KamuiActor, TurboPOV, VanillaMaterials, _make_zombie_skin,
    _save_rgba_png, add_oak_tree, add_sky_clouds, make_obsidian_boss_skin,
    make_tiled_box, make_voxel_item, reset_turbo_workbench, set_sky_color,
)

STILLS_DIR = os.path.join(EP12_DIR, 'stills')
os.makedirs(STILLS_DIR, exist_ok=True)

SKY_DAY    = (0.28, 0.63, 0.99)
SKY_SUNSET = (0.85, 0.42, 0.24)
SKY_NIGHT  = (0.04, 0.06, 0.14)
SKY_CAVE   = (0.07, 0.11, 0.19)
SKY_NETHER = (0.22, 0.05, 0.04)
SKY_ROOM   = (0.86, 0.79, 0.73)
SKY_WHITE  = (1.00, 1.00, 1.00)
SKY_BLACK  = (0.00, 0.00, 0.00)


def yaw_to(src, dst):
    return math.degrees(math.atan2(dst[0] - src[0], -(dst[1] - src[1])))


def set_vis(obj, frame, vis):
    if frame > 1 and obj.animation_data and obj.animation_data.action:
        obj.keyframe_insert('hide_render', frame=frame - 1)
    obj.hide_render = not vis
    obj.hide_viewport = not vis
    obj.keyframe_insert('hide_render', frame=frame)


def key_obj(obj, frame, loc, rot_deg=(0, 0, 0), scale=None, hold_prev=False):
    if hold_prev and frame > 1 and obj.animation_data and obj.animation_data.action:
        obj.keyframe_insert('location', frame=frame - 1)
        obj.keyframe_insert('rotation_euler', frame=frame - 1)
        if scale is not None:
            obj.keyframe_insert('scale', frame=frame - 1)
    obj.location = loc
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    obj.keyframe_insert('location', frame=frame)
    obj.keyframe_insert('rotation_euler', frame=frame)
    if scale is not None:
        obj.scale = scale
        obj.keyframe_insert('scale', frame=frame)


def walk30(actor, f0, f1, p0, p1, run=False):
    """Snappy 30-FPS walk/run cycle for KamuiActor."""
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    yaw = math.degrees(math.atan2(dx, -dy)) if (abs(dx) + abs(dy)) > 1e-4 else 0.0
    actor.place(f0, p0, yaw_deg=yaw)
    actor.place(f1, p1, yaw_deg=yaw, hold_prev=False)
    step_f = 5 if run else 8
    amp = 54 if run else 36
    lean = -10 if run else -3
    k = 0
    for fr in range(f0, f1, step_f):
        sgn = 1 if (k % 2 == 0) else -1
        actor.pose(
            fr,
            head=(4, 0, sgn * 3),
            body=(lean, 0, 0),
            arm_r=(sgn * amp, 0, -4),
            arm_l=(-sgn * amp, 0, 4),
            leg_r=(-sgn * amp, 0, 0),
            leg_l=(sgn * amp, 0, 0),
            dz=0.04 if run else 0.02,
        )
        k += 1
    actor.pose(f1)


def wave_loop(actor, f0, f1, right=True, both=False, jump=False, base_loc=None, yaw=0.0):
    k = 0
    for fr in range(f0, f1 + 1, 6):
        up = (k % 2 == 0)
        ar = (-145 if up else -112, 0, -14 if up else 8) if (right or both) else (-20, 0, 5)
        al = (-145 if up else -112, 0, 14 if up else -8) if (both or not right) else (-20, 0, -5)
        actor.pose(fr, head=(-5 if up else 2, 0, 4 if up else -4), arm_r=ar, arm_l=al, dz=0.04 if up else 0.0)
        if jump and base_loc is not None:
            actor.place(fr, (base_loc[0], base_loc[1], base_loc[2] + (0.28 if up else 0.0)), yaw_deg=yaw, hold_prev=False)
        k += 1


def _portal_tex():
    out = os.path.join(EP12_CACHE, 'sky_portal_swirl.png')
    if os.path.exists(out):
        return out
    h, w = 96, 96
    yy, xx = np.mgrid[0:h, 0:w]
    dx = (xx - 48.0) / 48.0
    dy = (yy - 48.0) / 48.0
    r = np.sqrt(dx * dx + dy * dy)
    ang = np.arctan2(dy, dx)
    sw = 0.5 + 0.5 * np.sin(ang * 3.0 - r * 12.0)
    sw = np.repeat(np.repeat(sw[::4, ::4], 4, axis=0), 4, axis=1)[:h, :w]
    img = np.zeros((h, w, 4), dtype=np.uint8)
    img[:, :, 0] = np.clip(35 + 105 * sw, 0, 255).astype(np.uint8)
    img[:, :, 1] = np.clip(95 + 145 * sw, 0, 255).astype(np.uint8)
    img[:, :, 2] = 255
    img[:, :, 3] = 255
    _save_rgba_png(img, out)
    return out


def _plan_board_tex():
    out = os.path.join(EP12_CACHE, 'mikey_plan_board.png')
    if os.path.exists(out):
        return out
    img = np.full((64, 96, 4), [235, 224, 196, 255], dtype=np.uint8)
    img[:4, :] = img[-4:, :] = img[:, :4] = img[:, -4:] = [116, 78, 38, 255]
    # Funny pixel diagram: Green Mikey -> Gold Crown, Zombie -> Red X, Blue Portal!
    img[12:36, 12:28] = [62, 188, 44, 255]
    img[8:12,  14:26] = [250, 212, 38, 255]
    img[16:36, 42:56] = [74, 116, 58, 255]
    for k in range(14):
        img[17 + k, 43 + k] = [235, 28, 36, 255]
        img[17 + k, 55 - k] = [235, 28, 36, 255]
    img[10:44, 68:86] = [48, 128, 255, 255]
    img[16:38, 72:82] = [148, 225, 255, 255]
    _save_rgba_png(img, out)
    return out


def spawn_cast():
    jj = KamuiActor('JJ', os.path.join(SKINS_DIR, 'jj.png'), slim=False)
    mikey = KamuiActor('Mikey', os.path.join(SKINS_DIR, 'mikey.png'), slim=False)
    sister = KamuiActor('Sister', os.path.join(SKINS_DIR, 'jj_sister.png'), slim=True)
    for a in (jj, mikey, sister):
        a.place(1, (0, 0, -30), yaw_deg=0, hold_prev=False)
        a.pose(1)
    return jj, mikey, sister


# ==============================================================================
# ACT 1 (62.0s): COLD OPEN SKY-CITADEL FALL -> WAKING UP ON ONE-BLOCK SKY ISLAND!
# ==============================================================================
def build_act_1():
    scene = reset_turbo_workbench(sky_rgb=SKY_SUNSET, exposure=0.98)
    vm = VanillaMaterials()
    add_sky_clouds(vm, z=17.0)
    pov = TurboPOV(scene)
    jj, mikey, sister = spawn_cast()

    # Cold-Open Citadel ledge at X=80 + Main Starter Skyblock Island at X=0!
    make_tiled_box('CitLedge', 76, -3, -2, 84, 7, 0, vm.block('mossy_cobblestone'))
    make_tiled_box('CitArchL', 77, 5.5, 0, 78, 6.5, 4, vm.block('obsidian'))
    make_tiled_box('CitArchR', 82, 5.5, 0, 83, 6.5, 4, vm.block('obsidian'))
    tnt = make_tiled_box('ColdTNT', -0.4, -0.4, -0.4, 0.4, 0.4, 0.4, vm.block('tnt_top'), vm.block('tnt_side'), vm.block('tnt_bottom'))

    # Starter Skyblock Island (x=-4.5..4.5, y=-3.5..6.5) + Magic One-Block pedestal at (0, 3.2)!
    gt, gs, dirt = vm.block('grass_top'), vm.block('grass_side'), vm.block('dirt')
    make_tiled_box('SkyIsle1', -4.5, -3.5, -2.5, 4.5, 6.5, 0.0, gt, gs, dirt)
    make_tiled_box('SkySubDirt', -3.0, -2.0, -4.2, 3.0, 5.0, -2.5, dirt)
    make_tiled_box('SkyPath', -1.5, -2.5, -0.02, 1.5, 5.2, 0.02, vm.block('dirt_path_top'), dirt)
    add_oak_tree(vm, -3.2, 4.8, 0.0, birch=False, tag='StartTree')
    one_blk = make_tiled_box('MagicOneBlock', -0.5, -0.5, -0.5, 0.5, 0.5, 0.5, vm.block('diamond_ore'))
    melon = make_tiled_box('FlyMelon', -0.42, -0.42, -0.42, 0.42, 0.42, 0.42, vm.block('melon_top'), vm.block('melon_side'))
    key_obj(melon, 1, (0, 0, -30))

    # 1. Cold Open (0..10s): Mikey hits TNT on Citadel -> Explosion -> POV falls off cliff into clouds -> Black!
    f0, f1 = pov.add_shot(3.2, hud=True, item='diamond_sword', hearts=10)
    set_sky_color(scene, f0, SKY_SUNSET)
    pov.set_hands(f0, 'tool_ready')
    pov.equip_r(f0, 'diamond_sword')
    jj.place(f0, (78.6, 3.8, 0), yaw_deg=yaw_to((78.6, 3.8), (80.0, -1.2)))
    jj.pose(f0, arm_r=(-130, 0, -10), arm_l=(-130, 0, 10))
    mikey.place(f0, (81.1, 3.6, 0), yaw_deg=yaw_to((81.1, 3.6), (80.0, 3.6)))
    wave_loop(mikey, f0, f1, right=True)
    key_obj(tnt, f0, (80.0, 3.6, 0.45), scale=(1, 1, 1))
    key_obj(tnt, f1, (80.0, 3.6, 0.52), scale=(1.28, 1.28, 1.28))
    pov.key_cam(f0, (80.0, -1.2, 1.62), (80.0, 3.6, 1.15), hold_prev=True)
    pov.key_cam(f1, (80.0, -0.4, 1.62), (80.0, 3.6, 1.10))
    pov.bubble(f0 + 8, f1 - 6, 'WAIT MIKEY NO!', (0.34, 0.20))
    pov.sfx(f0 + 6, 'tnt_fuse')

    f0, f1 = pov.add_shot(4.6, hud=True, item='diamond_sword', hearts=6)
    pov.sfx(f0 + 2, 'explode', 2.0)
    set_sky_color(scene, f0 + 2, SKY_WHITE)
    set_sky_color(scene, f0 + 10, SKY_DAY)
    pov.set_hands(f0 + 6, 'brace_fall')
    pov.equip_r(f0 + 6, None)
    # Plummet backward off the sky island watching JJ reach out from the cliff above!
    pov.key_cam(f0, (80.0, -0.6, 1.75), (80.0, 3.6, 1.3), roll_deg=-12, fov_deg=76)
    pov.key_cam(f0 + 40, (80.0, -4.8, -3.5), (80.0, 1.5, 1.2), roll_deg=18, fov_deg=84)
    pov.key_cam(f1, (80.0, -7.5, -18.0), (80.0, -1.0, 0.5), roll_deg=-25, fov_deg=88)
    jj.place(f0 + 12, (80.0, -2.4, 0), yaw_deg=0.0, hold_prev=False)
    jj.pose(f0 + 12, head=(32, 0, 0), body=(-28, 0, 0), arm_r=(-95, 0, 0), arm_l=(-95, 0, 0))
    pov.sfx(f0 + 22, 'whoosh')

    f0, f1 = pov.add_shot(1.8, hud=False)
    set_sky_color(scene, f0, SKY_BLACK)
    pov.set_hands(f0, 'hidden')
    pov.key_cam(f0, (0, -20, -20), (0, -19, -20), hold_prev=True)
    pov.key_cam(f1, (0, -20, -20), (0, -19, -20))

    # 2. Awakening on Starter Skyblock Island (9.6..24s): "A few hours earlier..." + Looking over Sky Abyss!
    f0, f1 = pov.add_shot(4.8, hud=True, item=None, hearts=10, caption='A few hours earlier...')
    set_sky_color(scene, f0, SKY_DAY)
    pov.set_hands(f0, 'both_idle')
    pov.set_hands(f0 + 20, 'inspect')
    pov.key_cam(f0, (0.0, -1.6, 1.58), (0.0, 1.2, 0.05), fov_deg=68, hold_prev=True)
    pov.key_cam(f0 + 60, (0.0, -1.6, 1.62), (-0.2, 1.4, 0.25), roll_deg=-2)
    pov.key_cam(f1, (0.0, -1.6, 1.62), (0.2, 1.5, 0.30), roll_deg=2)
    pov.sfx(f0 + 6, 'levelup', -2.0)
    key_obj(one_blk, f0, (0.0, 3.2, 0.5), hold_prev=True)

    # Walk to island edge & look straight down into the dizzying Sky Void!
    f0, f1 = pov.add_shot(5.4, hud=True, item=None, hearts=10)
    pov.walk_bob(f0, f0 + 65, (0.0, -1.6, 1.62), (-3.6, -1.2, 1.62), (-4.5, -1.2, 0.8), (-6.2, -1.2, -5.0), foot_sfx='step_grass')
    pov.set_hands(f0 + 66, 'brace_fall')
    pov.key_cam(f0 + 105, (-3.8, -1.2, 1.55), (-5.8, -1.2, -12.0), fov_deg=76)
    pov.key_cam(f1, (-3.2, -1.2, 1.62), (0.2, 2.2, 1.25), fov_deg=68)
    pov.sfx(f0 + 72, 'pop')
    jj.place(f0, (-1.1, 2.3, 0.0), yaw_deg=yaw_to((-1.1, 2.3), (-3.2, -1.2)))
    mikey.place(f0, (1.2, 2.5, 0.0), yaw_deg=yaw_to((1.2, 2.5), (-3.2, -1.2)))

    # 3. Meeting JJ & Mikey + Magic One-Block Melon Knockdown Gag (20..44s)!
    f0, f1 = pov.add_shot(6.2, hud=True, item=None, hearts=10)
    pov.set_hands(f0, 'both_idle')
    pov.walk_bob(f0, f0 + 55, (-3.2, -1.2, 1.62), (0.0, -0.8, 1.62), (0.0, 2.4, 1.3), (0.0, 2.4, 1.32), foot_sfx='step_grass')
    jj.place(f0 + 55, (-0.95, 2.2, 0.0), yaw_deg=yaw_to((-0.95, 2.2), (0.0, -0.8)), hold_prev=False)
    mikey.place(f0 + 55, (1.05, 2.3, 0.0), yaw_deg=yaw_to((1.05, 2.3), (0.0, -0.8)), hold_prev=False)
    wave_loop(jj, f0 + 56, f0 + 115, right=False)
    pov.bubble(f0 + 58, f0 + 112, 'JJ!', (0.30, 0.20))
    pov.sfx(f0 + 58, 'pop', -2.0)
    wave_loop(mikey, f0 + 116, f1, right=True, jump=True, base_loc=(1.05, 2.3, 0.0), yaw=yaw_to((1.05, 2.3), (0.0, -0.8)))
    pov.bubble(f0 + 118, f1 - 4, 'Mikey!', (0.70, 0.20))
    pov.sfx(f0 + 118, 'pop', -2.0)
    pov.key_cam(f1, (0.0, -0.8, 1.62), (0.1, 2.4, 1.32))

    # Mikey punches the Magic One-Block -> Melon pops out & bonks POV flat onto back!
    f0, f1 = pov.add_shot(5.6, hud=True, item=None, hearts=10)
    walk30(mikey, f0, f0 + 35, (1.05, 2.3, 0.0), (0.75, 3.0, 0.0), run=False)
    mikey.place(f0 + 36, (0.75, 3.0, 0.0), yaw_deg=-90.0, hold_prev=False)
    wave_loop(mikey, f0 + 38, f0 + 80, right=True)
    pov.sfx(f0 + 48, 'dig_stone')
    pov.sfx(f0 + 66, 'dig_stone')
    pov.sfx(f0 + 82, 'pop')
    key_obj(melon, f0 + 82, (0.0, 3.2, 1.2), (0, 0, 0), hold_prev=True)
    key_obj(melon, f1 - 2, (0.0, -0.35, 1.58), (55, 40, 75))
    key_obj(melon, f1 + 2, (0, 0, -30))
    pov.key_cam(f0, (0.0, -0.8, 1.62), (0.3, 3.1, 1.15))
    pov.key_cam(f1, (0.0, -0.8, 1.62), (0.0, 0.6, 1.56))
    pov.sfx(f1 - 2, 'slime_bonk', 2.0)

    # Knockdown onto back + Mikey leaning huge over camera lens & pulling us up!
    f0, f1 = pov.add_shot(8.2, hud=True, item=None, hearts=9)
    pov.set_hands(f0, 'brace_fall')
    pov._set_vis_tree(pov.body_down, f0 + 24, True)
    pov.key_cam(f0, (0.0, -0.8, 1.62), (0.0, 4.0, 2.6), roll_deg=10)
    pov.key_cam(f0 + 26, (0.0, -1.7, 0.30), (0.0, 1.4, 0.25), roll_deg=0)
    pov.sfx(f0 + 22, 'fall_thud', 1.0)
    # Mikey leans right over our lens!
    pov.set_hands(f0 + 75, 'hidden')
    pov._set_vis_tree(pov.body_down, f0 + 75, False)
    mikey.place(f0 + 75, (0.0, -0.95, 0.0), yaw_deg=0.0, hold_prev=False)
    mikey.pose(f0 + 75, head=(30, 0, 0), body=(-36, 0, 0), arm_r=(-84, 0, 12), arm_l=(-84, 0, -12))
    pov.key_cam(f0 + 80, (0.0, -1.65, 0.42), (0.0, -0.95, 1.08))
    pov.bubble(f0 + 88, f0 + 165, 'Oops sorry!!', (0.52, 0.18))
    pov.key_cam(f0 + 170, (0.0, -1.65, 0.44), (0.0, -0.95, 1.10))
    # Pull back up to standing!
    pov.key_cam(f1, (0.0, -1.1, 1.62), (0.0, 2.8, 1.25))
    mikey.place(f1, (1.1, 2.3, 0.0), yaw_deg=yaw_to((1.1, 2.3), (0.0, -1.1)), hold_prev=False)
    mikey.pose(f1)
    pov.sfx(f0 + 185, 'pop')

    # 4. JJ heals POV & hands over 3D Diamond Pickaxe -> POV mines the Magic One-Block! (44..62s)
    f0, f1 = pov.add_shot(6.2, hud=True, item='diamond_pickaxe', hearts=10)
    jj.place(f0, (-0.8, 1.6, 0.0), yaw_deg=yaw_to((-0.8, 1.6), (0.0, -1.1)), hold_prev=False)
    jj.pose(f0 + 12, arm_r=(-85, 0, -10), arm_l=(-25, 0, -5))
    pov.set_hands(f0 + 25, 'tool_ready')
    pov.equip_r(f0 + 25, 'diamond_pickaxe')
    pov.sfx(f0 + 15, 'eat')
    pov.sfx(f0 + 28, 'orb_ding')
    pov.bubble(f0 + 22, f0 + 95, 'Mine the One-Block!', (0.34, 0.20))
    pov.walk_bob(f0 + 95, f1, (0.0, -1.1, 1.62), (0.0, 1.55, 1.62), (0.0, 3.2, 0.7), (0.0, 3.2, 0.65), foot_sfx='step_grass')

    f0, f1 = pov.add_shot(6.0, hud=True, item='diamond_pickaxe', hearts=10)
    jj.place(f0, (-1.6, 2.8, 0.0), yaw_deg=yaw_to((-1.6, 2.8), (0.0, 3.2)), hold_prev=False)
    mikey.place(f0, (1.6, 2.8, 0.0), yaw_deg=yaw_to((1.6, 2.8), (0.0, 3.2)), hold_prev=False)
    pov.key_cam(f0, (0.0, 1.55, 1.62), (0.0, 3.2, 0.65))
    pov.swing_tool_loop(f0 + 6, f0 + 110, period=12, sfx_name='dig_stone')
    # One-Block cycles into Emerald Block with a celebratory ding!
    key_obj(one_blk, f0 + 108, (0.0, 3.2, -30.0), hold_prev=True)
    em_blk = make_tiled_box('PopEmerald', -0.55, -0.55, -0.55, 0.55, 0.55, 0.55, vm.block('emerald_block'))
    key_obj(em_blk, 1, (0, 0, -30))
    key_obj(em_blk, f0 + 109, (0.0, 3.2, 0.55), hold_prev=True)
    pov.sfx(f0 + 110, 'levelup')
    wave_loop(jj, f0 + 112, f1, both=True)
    wave_loop(mikey, f0 + 112, f1, both=True, jump=True, base_loc=(1.6, 2.8, 0.0), yaw=yaw_to((1.6, 2.8, 0.0), (0.0, 1.55)))
    pov.key_cam(f1, (0.0, 1.35, 1.62), (0.0, 3.0, 1.15))

    return scene, pov, 1180


# ==============================================================================
# ACT 2 (61.0s): BUILDING THE SKY-COTTAGE + MIKEY'S DIRT THRONE + SISTER SPAWNS!
# ==============================================================================
def build_act_2():
    scene = reset_turbo_workbench(sky_rgb=SKY_DAY, exposure=1.00)
    vm = VanillaMaterials()
    add_sky_clouds(vm, z=17.0)
    pov = TurboPOV(scene)
    jj, mikey, sister = spawn_cast()

    gt, gs, dirt = vm.block('grass_top'), vm.block('grass_side'), vm.block('dirt')
    oak, cobble, w_wall = vm.block('oak_planks'), vm.block('cobblestone'), vm.block('white_terracotta')
    log_s, log_t = vm.block('oak_log'), vm.block('oak_log_top')

    # Expanded Skyblock Platform (x=-8..8, y=-4..14)
    make_tiled_box('Isle2', -8.0, -4.0, -2.2, 8.0, 14.0, 0.0, gt, gs, dirt)
    make_tiled_box('Path2', -1.8, -3.0, -0.02, 1.8, 9.0, 0.02, vm.block('dirt_path_top'), dirt)
    add_oak_tree(vm, -6.2, 2.0, 0.0, birch=True, tag='T2L')
    add_oak_tree(vm,  6.2, 2.5, 0.0, birch=False, tag='T2R')

    # Cozy Sky-Cottage at y=8.5..13.2 (appears progressively as we build!)
    h_parts = [
        make_tiled_box('HCobble', -3.6, 8.5, 0.0, 3.6, 13.2, 0.35, cobble),
        make_tiled_box('HWallL',  -3.5, 8.6, 0.35, -1.0, 9.0, 3.3, w_wall),
        make_tiled_box('HWallR',   1.0, 8.6, 0.35,  3.5, 9.0, 3.3, w_wall),
        make_tiled_box('HWallB',  -3.5, 12.8, 0.35, 3.5, 13.2, 3.3, w_wall),
        make_tiled_box('HPilL',   -3.6, 8.5, 0.35, -3.2, 8.9, 3.4, log_t, log_s),
        make_tiled_box('HPilR',    3.2, 8.5, 0.35,  3.6, 8.9, 3.4, log_t, log_s),
        make_tiled_box('HRoof1',  -4.0, 8.2, 3.3,   4.0, 13.5, 3.9, oak),
        make_tiled_box('HRoof2',  -2.8, 8.8, 3.9,   2.8, 12.9, 4.5, oak),
    ]
    for hp in h_parts:
        set_vis(hp, 1, False)

    # Mikey's ridiculous lopsided Dirt Tower on right (x=4.2, y=5.5)
    dirt_tower = [make_tiled_box(f'MDirt_{i}', 3.7 + (i % 2) * 0.22, 5.0, i * 0.95, 4.7 + (i % 2) * 0.22, 6.0, (i + 1) * 0.95, dirt) for i in range(4)]
    for dt in dirt_tower:
        set_vis(dt, 1, False)

    # Distant Elemental Island visible across sky gap at y=28!
    make_tiled_box('DistIsle', -6, 26, 1.0, 6, 34, 3.0, gt, gs, dirt)
    make_tiled_box('DistTower', -1.5, 29, 3.0, 1.5, 32, 9.0, vm.block('gold_block'))

    # 1. Fast Building Montage with JJ (0..18s): Popping house parts into place!
    f0, f1 = pov.add_shot(9.0, hud=True, item='diamond_pickaxe', hearts=10)
    pov.set_hands(f0, 'tool_ready')
    pov.equip_r(f0, 'diamond_pickaxe')
    jj.place(f0, (-1.8, 7.2, 0.0), yaw_deg=180.0)
    mikey.place(f0, (3.2, 5.4, 0.0), yaw_deg=90.0)
    pov.walk_bob(f0, f0 + 60, (0.0, 1.0, 1.62), (0.0, 4.8, 1.62), (0.0, 9.5, 1.8), (0.0, 9.5, 2.0), foot_sfx='step_grass')
    pov.swing_tool_loop(f0 + 65, f1 - 10, period=12, sfx_name='step_wood')
    for idx, hp in enumerate(h_parts):
        fr_pop = f0 + 70 + idx * 22
        set_vis(hp, fr_pop, True)
        pov.sfx(fr_pop, 'pop')
    wave_loop(jj, f0 + 70, f1, right=True)
    pov.key_cam(f1, (0.0, 4.5, 1.62), (0.0, 10.0, 2.1))

    # 2. Pan right to Mikey proudly presenting his crooked Dirt Throne -> It collapses! (9..23s)
    f0, f1 = pov.add_shot(7.0, hud=True, item='diamond_pickaxe', hearts=10)
    for i, dt in enumerate(dirt_tower):
        set_vis(dt, f0 + i * 10, True)
    mikey.place(f0, (2.8, 5.2, 0.0), yaw_deg=yaw_to((2.8, 5.2), (0.0, 4.5)), hold_prev=False)
    wave_loop(mikey, f0 + 15, f0 + 115, both=True, jump=True, base_loc=(2.8, 5.2, 0.0), yaw=yaw_to((2.8, 5.2, 0.0), (0.0, 4.5)))
    pov.key_cam(f0, (0.0, 4.5, 1.62), (0.0, 10.0, 2.1))
    pov.key_cam(f0 + 28, (0.0, 4.5, 1.62), (3.6, 5.4, 1.85))
    pov.bubble(f0 + 30, f0 + 115, 'My Dirt Castle!!', (0.62, 0.20))
    # Dirt tower collapses on frame f0+125!
    for i, dt in enumerate(dirt_tower):
        key_obj(dt, f0 + 125, (3.8, 5.5, i * 0.95 + 0.45), (0, 0, 0), hold_prev=True)
        key_obj(dt, f0 + 155, (3.2 + i * 0.55, 4.6 + i * 0.3, 0.45), (35 * i, 28, 50))
    pov.sfx(f0 + 128, 'crash')
    mikey.pose(f0 + 140, head=(24, 0, 0), arm_r=(-150, 0, -10), arm_l=(-150, 0, 10))
    pov.key_cam(f1, (0.0, 4.5, 1.62), (3.6, 5.2, 1.25))

    # 3. JJ's Sister spawns at the Sky-Cottage doorway with the Portal Compass! (16..38s)
    f0, f1 = pov.add_shot(10.5, hud=True, item=None, hearts=10)
    pov.equip_r(f0, None)
    pov.set_hands(f0, 'both_idle')
    sister.place(f0 + 10, (0.0, 8.4, 0.35), yaw_deg=0.0, hold_prev=False)
    wave_loop(sister, f0 + 15, f0 + 120, right=True)
    pov.sfx(f0 + 10, 'levelup')
    pov.key_cam(f0, (0.0, 4.5, 1.62), (3.6, 5.2, 1.25))
    pov.key_cam(f0 + 30, (0.0, 4.8, 1.62), (0.0, 8.4, 1.68))
    pov.walk_bob(f0 + 35, f0 + 130, (0.0, 4.5, 1.62), (0.0, 5.1, 1.62), (0.0, 8.4, 1.68), (0.0, 8.4, 1.66), foot_sfx='step_stone')
    jj.place(f0 + 40, (-1.4, 7.8, 0.0), yaw_deg=yaw_to((-1.4, 7.8), (0.0, 5.1)), hold_prev=False)
    mikey.place(f0 + 50, (1.4, 7.8, 0.0), yaw_deg=yaw_to((1.4, 7.8), (0.0, 5.1)), hold_prev=False)
    pov.bubble(f0 + 55, f0 + 155, 'Find 3 Sky Eyes!', (0.50, 0.18))
    # Sister hands POV the 3D Compass into Left Hand!
    pov.set_hands(f0 + 165, 'left_hold_wave')
    pov.equip_l(f0 + 165, 'compass_00')
    pov.sfx(f0 + 165, 'orb_ding')
    pov.bubble(f0 + 175, f1 - 10, 'Portal Compass!', (0.50, 0.18))
    pov.key_cam(f1, (0.0, 5.1, 1.62), (0.0, 8.4, 1.66))

    # 4. Team runs to North Cliff Edge & points at Distant Golden Island -> Start Bridging! (26.5..61s)
    f0, f1 = pov.add_shot(11.5, hud=True, item='compass_00', hearts=10)
    walk30(jj, f0, f0 + 85, (-1.3, 7.6, 0.0), (-2.2, 13.0, 0.0), run=True)
    walk30(sister, f0 + 8, f0 + 90, (0.0, 8.4, 0.35), (-0.8, 13.0, 0.0), run=True)
    walk30(mikey, f0 + 12, f0 + 95, (1.3, 7.6, 0.0), (1.8, 13.0, 0.0), run=True)
    pov.walk_bob(f0 + 15, f0 + 125, (0.0, 6.2, 1.62), (0.4, 11.8, 1.62), (0.0, 14.0, 1.6), (0.0, 29.0, 5.2), foot_sfx='step_grass')
    jj.place(f0 + 100, (-1.8, 12.8, 0.0), yaw_deg=180.0, hold_prev=False)
    jj.pose(f0 + 115, arm_r=(-105, 0, 0))
    pov.bubble(f0 + 135, f0 + 235, 'Bridge over there!', (0.35, 0.22))
    pov.key_cam(f0 + 245, (0.4, 12.6, 1.62), (0.0, 29.0, 5.5), fov_deg=56)
    pov.key_cam(f1, (0.0, 12.8, 1.62), (0.0, 16.5, 0.2), fov_deg=68)

    # POV crouch-places first 5 Oak Plank bridge blocks out over the sky abyss!
    f0, f1 = pov.add_shot(12.0, hud=True, item='compass_00', hearts=10)
    pov.equip_l(f0, None)
    pov.set_hands(f0, 'tool_ready')
    for bi in range(5):
        bp = make_tiled_box(f'StartBridge_{bi}', -0.9, 14.0 + bi * 1.5, -0.35, 0.9, 15.5 + bi * 1.5, 0.0, oak)
        set_vis(bp, 1, False)
        fr_p = f0 + 25 + bi * 55
        set_vis(bp, fr_p, True)
        pov.set_hands(fr_p - 6, 'tool_swing')
        pov.set_hands(fr_p + 8, 'tool_ready')
        pov.sfx(fr_p, 'step_wood', 0.0)
    pov.walk_bob(f0 + 20, f1, (0.0, 12.8, 1.52), (0.0, 19.8, 1.52), (0.0, 16.5, -0.2), (0.0, 29.0, 4.2), step_f=10, foot_sfx='step_wood')

    f0, f1 = pov.add_shot(11.0, hud=True, item='compass_00', hearts=10)
    # Turn back to see JJ, Sister & Mikey cheering & running onto our new Sky-Bridge!
    pov.key_cam(f0, (0.0, 19.8, 1.62), (0.0, 13.0, 1.5))
    walk30(mikey, f0 + 15, f0 + 135, (1.2, 13.0, 0.0), (0.0, 17.6, 0.0), run=True)
    walk30(jj, f0 + 35, f0 + 165, (-1.0, 13.0, 0.0), (-0.3, 16.0, 0.0), run=True)
    walk30(sister, f0 + 50, f0 + 185, (-0.4, 12.6, 0.0), (0.3, 14.6, 0.0), run=False)
    wave_loop(mikey, f0 + 140, f1, both=True, jump=True, base_loc=(0.0, 17.6, 0.0), yaw=180.0)
    pov.bubble(f0 + 150, f0 + 255, 'FULL SPEED AHEAD!', (0.52, 0.20))
    pov.key_cam(f0 + 260, (0.0, 19.8, 1.62), (0.0, 17.6, 1.4))
    pov.key_cam(f1, (0.0, 19.8, 1.62), (0.0, 29.5, 4.5))

    return scene, pov, 860


# ==============================================================================
# ACT 3 (61.0s): NARROW SKY-BRIDGE SLIME AMBUSH & MIKEY CLIFF-HANGER RESCUE!
# ==============================================================================
def build_act_3():
    scene = reset_turbo_workbench(sky_rgb=SKY_DAY, exposure=1.00)
    vm = VanillaMaterials()
    add_sky_clouds(vm, z=16.0)
    pov = TurboPOV(scene)
    jj, mikey, sister = spawn_cast()

    oak = vm.block('oak_planks')
    gt, gs, dirt = vm.block('grass_top'), vm.block('grass_side'), vm.block('dirt')
    slime_mat = vm.block('slime_block')

    # Long narrow Oak Sky-Bridge (y=-6..22, width x=-1.1..1.1) leading to Lush Island #2 (y=22..34)!
    make_tiled_box('SkyBridgeLong', -1.1, -6.0, -0.35, 1.1, 22.0, 0.0, oak)
    make_tiled_box('Isle2Dest', -7.5, 22.0, -2.5, 7.5, 34.0, 0.0, gt, gs, dirt)
    add_oak_tree(vm, -5.0, 28.0, 0.0, birch=False, tag='I2T1')
    add_oak_tree(vm,  5.0, 27.5, 0.0, birch=True,  tag='I2T2')

    slime1 = make_tiled_box('GiantSlime1', -0.85, -0.85, 0.0, 0.85, 0.85, 1.7, slime_mat)
    slime2 = make_tiled_box('GiantSlime2', -0.65, -0.65, 0.0, 0.65, 0.65, 1.3, slime_mat)
    key_obj(slime1, 1, (0, 25, 0))
    key_obj(slime2, 1, (0, 28, 0))

    # 1. Crossing the dizzying narrow Sky-Bridge (0..14s)
    f0, f1 = pov.add_shot(14.0, hud=True, item='diamond_sword', hearts=10)
    pov.set_hands(f0, 'tool_ready')
    pov.equip_r(f0, 'diamond_sword')
    walk30(mikey, f0, f0 + 210, (0.0, 2.5, 0.0), (0.0, 13.5, 0.0), run=False)
    jj.place(f0, (-0.4, -2.5, 0.0), yaw_deg=180.0)
    sister.place(f0, (0.4, -4.0, 0.0), yaw_deg=180.0)
    pov.walk_bob(f0, f0 + 220, (0.0, -0.5, 1.62), (0.0, 9.8, 1.62), (0.0, 14.0, 1.2), (0.0, 20.0, 1.2), foot_sfx='step_wood')
    # Giant Slime1 bounces down from the sky onto the bridge at y=17.5!
    key_obj(slime1, f0 + 215, (0.0, 17.5, 9.0), hold_prev=True)
    key_obj(slime1, f0 + 245, (0.0, 17.5, 0.0))
    pov.sfx(f0 + 245, 'slime_bonk', 2.0)
    for b in range(4):
        fb = f0 + 260 + b * 36
        key_obj(slime1, fb, (0.0, 17.0 - b * 0.6, 2.2 if b % 2 == 0 else 0.0))
        if b % 2 == 1:
            pov.sfx(fb, 'slime_bonk')
    pov.bubble(f0 + 255, f1 - 10, 'GIANT SLIME!!', (0.50, 0.20))
    pov.key_cam(f1, (0.0, 9.8, 1.62), (0.0, 15.8, 1.4))

    # 2. Slime bumps Mikey -> Mikey slips off the right edge dangling over the clouds! (14..32s)
    f0, f1 = pov.add_shot(18.0, hud=True, item='diamond_sword', hearts=10)
    key_obj(slime1, f0 + 35, (0.0, 13.8, 0.0))
    pov.sfx(f0 + 35, 'slime_bonk', 1.5)
    # Mikey knocked right to edge x=1.25, z=-0.95 dangling by left arm!
    mikey.place(f0 + 40, (1.22, 13.2, -0.92), yaw_deg=-90.0, hold_prev=False)
    for k, fr in enumerate(range(f0 + 42, f0 + 280, 8)):
        mikey.pose(fr, head=(-22, 0, 0), arm_l=(-165, 0, 0), arm_r=(-130 if k % 2 == 0 else -85, 0, 0),
                   leg_r=(35 if k % 2 == 0 else -35, 0, 0), leg_l=(-35 if k % 2 == 0 else 35, 0, 0))
    pov.walk_bob(f0 + 42, f0 + 135, (0.0, 9.8, 1.62), (0.55, 12.6, 1.55), (1.2, 13.2, 0.2), (1.22, 13.2, -0.3), foot_sfx='step_wood')
    pov.bubble(f0 + 95, f0 + 225, 'SAVE ME!!', (0.68, 0.30))
    # POV slashes Slime1 off the bridge first, then grabs Mikey's hand!
    pov.key_cam(f0 + 235, (0.4, 12.8, 1.58), (0.0, 14.8, 1.0))
    pov.swing_tool_loop(f0 + 240, f0 + 320, period=10, sfx_name='sweep')
    key_obj(slime1, f0 + 305, (0.0, 15.0, 0.5), hold_prev=True)
    key_obj(slime1, f0 + 365, (-8.5, 18.0, -14.0), (45, 30, 60))
    pov.sfx(f0 + 308, 'explode', 0.5)
    # Pull Mikey back onto the bridge!
    pov.set_hands(f0 + 375, 'brace_fall')
    pov.equip_r(f0 + 375, None)
    pov.key_cam(f0 + 390, (0.65, 13.0, 1.35), (1.22, 13.2, -0.25))
    mikey.place(f0 + 455, (0.0, 14.2, 0.0), yaw_deg=0.0, hold_prev=False)
    wave_loop(mikey, f0 + 460, f1, both=True, jump=True, base_loc=(0.0, 14.2, 0.0), yaw=0.0)
    pov.sfx(f0 + 455, 'pop')
    pov.bubble(f0 + 465, f1 - 8, 'MY HERO!!', (0.50, 0.20))
    pov.key_cam(f1, (0.0, 12.8, 1.62), (0.0, 14.5, 1.35))

    # 3. Second Slime Ambush + Final Sprint onto Lush Island #2! (32..61s)
    f0, f1 = pov.add_shot(15.0, hud=True, item='diamond_sword', hearts=9)
    pov.set_hands(f0, 'tool_ready')
    pov.equip_r(f0, 'diamond_sword')
    key_obj(slime2, f0 + 10, (0.0, 20.5, 0.0), hold_prev=True)
    for b in range(6):
        key_obj(slime2, f0 + 20 + b * 24, (0.0, 20.5 - b * 0.5, 1.8 if b % 2 == 0 else 0.0))
    pov.walk_bob(f0 + 20, f0 + 165, (0.0, 12.8, 1.62), (0.0, 17.0, 1.62), (0.0, 20.0, 1.1), (0.0, 18.5, 1.0), foot_sfx='step_wood')
    pov.swing_tool_loop(f0 + 168, f0 + 255, period=10, sfx_name='sweep')
    key_obj(slime2, f0 + 245, (0.0, 18.2, 0.4), hold_prev=True)
    key_obj(slime2, f0 + 305, (9.0, 21.0, -14.0), (50, 40, 20))
    pov.sfx(f0 + 248, 'slime_bonk', 2.0)
    pov.walk_bob(f0 + 280, f1, (0.0, 17.0, 1.62), (0.0, 24.5, 1.62), (0.0, 27.0, 1.5), (0.0, 28.5, 1.5), foot_sfx='step_grass')

    f0, f1 = pov.add_shot(14.0, hud=True, item='golden_apple', hearts=10)
    pov.equip_r(f0 + 15, 'golden_apple')
    pov.sfx(f0 + 30, 'eat')
    pov.sfx(f0 + 55, 'levelup')
    jj.place(f0 + 20, (-1.4, 27.5, 0.0), yaw_deg=yaw_to((-1.4, 27.5), (0.0, 24.5)), hold_prev=False)
    sister.place(f0 + 20, (0.0, 28.0, 0.0), yaw_deg=yaw_to((0.0, 28.0), (0.0, 24.5)), hold_prev=False)
    mikey.place(f0 + 20, (1.4, 27.5, 0.0), yaw_deg=yaw_to((1.4, 27.5), (0.0, 24.5)), hold_prev=False)
    wave_loop(jj, f0 + 25, f1, right=True)
    wave_loop(sister, f0 + 25, f1, right=False)
    wave_loop(mikey, f0 + 25, f1, both=True, jump=True, base_loc=(1.4, 27.5, 0.0), yaw=yaw_to((1.4, 27.5), (0.0, 24.5)))
    pov.bubble(f0 + 65, f0 + 210, 'Island #2 Cleared!', (0.50, 0.18))
    pov.key_cam(f0, (0.0, 24.5, 1.62), (0.0, 27.8, 1.45))
    pov.key_cam(f0 + 220, (-0.8, 25.0, 1.62), (0.5, 27.8, 1.48))
    pov.key_cam(f1, (0.0, 25.2, 1.62), (0.0, 27.8, 1.45))

    return scene, pov, 660


# ==============================================================================
# ACT 4 (61.0s): FARM & WATERFALL SKY-ISLAND — MIKEY'S GIANT CAKE TRAPDOOR!
# ==============================================================================
def build_act_4():
    scene = reset_turbo_workbench(sky_rgb=SKY_DAY, exposure=1.02)
    vm = VanillaMaterials()
    add_sky_clouds(vm, z=17.0)
    pov = TurboPOV(scene)
    jj, mikey, sister = spawn_cast()

    gt, gs, dirt = vm.block('grass_top'), vm.block('grass_side'), vm.block('dirt')
    make_tiled_box('FarmIsle', -9.0, -4.0, -2.5, 9.0, 15.0, 0.0, gt, gs, dirt)
    # Waterfall Fountain left + Hay stack right + Giant Cake Table center!
    make_tiled_box('FountB', -7.2, 5.0, 0.0, -3.6, 8.6, 0.8, vm.block('cobblestone'))
    make_tiled_box('FountW', -6.4, 5.8, 0.8, -4.4, 7.8, 3.8, vm.block('water_still'))
    make_tiled_box('HayA', 4.2, 6.0, 0.0, 6.2, 8.0, 1.0, vm.block('hay_block_top'), vm.block('hay_block_side'))
    make_tiled_box('HayB', 4.7, 6.5, 1.0, 5.7, 7.5, 2.0, vm.block('hay_block_top'), vm.block('hay_block_side'))
    make_tiled_box('CakeTable', -1.2, 6.2, 0.0, 1.2, 7.8, 0.95, vm.block('oak_planks'))
    cake = make_tiled_box('GiantCake', -0.75, -0.75, 0.0, 0.75, 0.75, 0.75, vm.block('cake_top'), vm.block('cake_side'))
    key_obj(cake, 1, (0.0, 7.0, 0.95), scale=(1, 1, 1))
    trapdoor = make_tiled_box('TrapFloor', -2.2, 2.5, -0.05, 2.2, 5.8, 0.05, vm.block('iron_block'))

    # 1. Discovering the Giant Sky-Cake & Waterfall (0..18s)
    f0, f1 = pov.add_shot(18.0, hud=True, item=None, hearts=10)
    pov.set_hands(f0, 'both_idle')
    jj.place(f0, (-1.8, 6.8, 0.0), yaw_deg=yaw_to((-1.8, 6.8), (0.0, 1.5)))
    sister.place(f0, (-3.0, 6.4, 0.0), yaw_deg=yaw_to((-3.0, 6.4), (0.0, 1.5)))
    mikey.place(f0, (1.8, 6.8, 0.0), yaw_deg=yaw_to((1.8, 6.8), (0.0, 7.0)))
    pov.walk_bob(f0, f0 + 140, (0.0, -1.5, 1.62), (0.0, 3.6, 1.62), (0.0, 7.0, 1.35), (0.0, 7.0, 1.35), foot_sfx='step_grass')
    wave_loop(jj, f0 + 145, f0 + 270, right=True)
    pov.bubble(f0 + 150, f0 + 275, 'Guard the Cake, Mikey!', (0.32, 0.20))
    # POV walks left with JJ & Sister to inspect the Waterfall Fountain
    walk30(jj, f0 + 290, f0 + 410, (-1.8, 6.8, 0.0), (-3.2, 4.5, 0.0))
    pov.walk_bob(f0 + 295, f1, (0.0, 3.6, 1.62), (-2.6, 2.8, 1.62), (-5.4, 6.8, 1.8), (-5.4, 6.8, 2.0), foot_sfx='step_grass')
    pov.sfx(f0 + 360, 'water_splash')

    # 2. Whip-pan back — Mikey eats the ENTIRE Giant Cake in 3 chomps! (18..40s)
    f0, f1 = pov.add_shot(22.0, hud=True, item=None, hearts=10)
    pov.key_cam(f0, (-2.6, 2.8, 1.62), (-5.4, 6.8, 2.0))
    pov.key_cam(f0 + 25, (-2.6, 2.8, 1.62), (0.4, 7.0, 1.35))
    mikey.place(f0 + 20, (0.85, 7.0, 0.0), yaw_deg=-90.0, hold_prev=False)
    for c in range(3):
        fc = f0 + 60 + c * 75
        mikey.pose(fc, head=(22, 0, 0), body=(-16, 0, 0), arm_r=(-95, 0, 0), arm_l=(-95, 0, 0))
        mikey.pose(fc + 30, head=(-12, 0, 0), body=(6, 0, 0), arm_r=(-40, 0, 0), arm_l=(-40, 0, 0))
        s = max(0.01, 1.0 - (c + 1) * 0.33)
        key_obj(cake, fc + 18, (0.0, 7.0, 0.95), scale=(s, s, s), hold_prev=True)
        pov.sfx(fc + 18, 'eat', 1.5)
    set_vis(cake, f0 + 295, False)
    # Mikey turns around stuffed & happy -> JJ facepalms!
    mikey.place(f0 + 310, (0.0, 5.4, 0.0), yaw_deg=0.0, hold_prev=False)
    wave_loop(mikey, f0 + 315, f0 + 490, both=True, jump=True, base_loc=(0.0, 5.4, 0.0), yaw=0.0)
    pov.walk_bob(f0 + 320, f0 + 450, (-2.6, 2.8, 1.62), (0.0, 3.2, 1.62), (0.0, 5.4, 1.35), (0.0, 5.4, 1.35), foot_sfx='step_stone')
    pov.bubble(f0 + 350, f0 + 495, 'YUMMY CAKE!!', (0.54, 0.20))
    jj.place(f0 + 340, (-1.5, 5.0, 0.0), yaw_deg=yaw_to((-1.5, 5.0), (0.0, 5.4)), hold_prev=False)
    jj.pose(f0 + 360, head=(18, 0, 0), arm_r=(-115, 0, -20))
    pov.key_cam(f1, (0.0, 3.2, 1.62), (0.0, 5.4, 1.35))

    # 3. Mikey's jump triggers Iron Piston Trapdoor -> Whole team drops into the Crystal Cavern! (40..61s)
    f0, f1 = pov.add_shot(21.0, hud=True, item=None, hearts=10)
    pov.sfx(f0 + 20, 'click', 1.5)
    pov.bubble(f0 + 25, f0 + 135, 'UH OH... TRAPDOOR?!', (0.50, 0.20))
    pov.key_cam(f0, (0.0, 3.2, 1.62), (0.0, 5.4, 1.35))
    pov.key_cam(f0 + 95, (0.0, 3.2, 1.55), (0.0, 4.5, 0.05))
    set_vis(trapdoor, f0 + 150, False)
    pov.sfx(f0 + 150, 'crash', 1.5)
    pov.set_hands(f0 + 152, 'brace_fall')
    # Exciting vertical water-shaft plunge down into glowing blue cavern!
    mikey.place(f0 + 155, (0.4, 5.0, -8.0), yaw_deg=0.0, hold_prev=False)
    pov.key_cam(f0 + 155, (0.0, 3.6, 1.4), (0.0, 4.8, -6.0), roll_deg=12, fov_deg=82)
    pov.key_cam(f0 + 380, (0.0, 3.6, -18.0), (0.0, 4.5, -28.0), roll_deg=-15, fov_deg=86)
    set_sky_color(scene, f0 + 420, SKY_CAVE)
    pov.sfx(f0 + 450, 'water_splash', 2.0)
    pov.key_cam(f1, (0.0, 3.6, -22.0), (0.0, 6.0, -22.0), roll_deg=0, fov_deg=68)

    return scene, pov, 420


# ==============================================================================
# ACT 5 (61.0s): CRYSTAL DIAMOND & LAVA CAVERN — MINING SKY EYE #1!
# ==============================================================================
def build_act_5():
    scene = reset_turbo_workbench(sky_rgb=SKY_CAVE, exposure=1.05)
    vm = VanillaMaterials()
    pov = TurboPOV(scene)
    jj, mikey, sister = spawn_cast()
    zombie = KamuiActor('CaveZombie', _make_zombie_skin(), slim=False)

    cobble, obs = vm.block('cobblestone'), vm.block('obsidian')
    d_ore, d_blk = vm.block('diamond_ore'), vm.block('diamond_block')
    em_blk, lava = vm.block('emerald_block'), vm.block('lava_still')

    # Cavern Floor + Bubbling Lava River + Stepping Stones + Emerald Pedestal with Sky Eye #1!
    make_tiled_box('CaveStart', -8.0, -4.0, -2.0, 8.0, 9.0, 0.0, cobble)
    make_tiled_box('LavaPit',   -8.0,  9.0, -2.2, 8.0, 18.0, -0.35, lava)
    make_tiled_box('CaveEnd',   -8.0, 18.0, -2.0, 8.0, 29.0, 0.0, cobble)
    make_tiled_box('CaveWallL', -8.5, -4.0, 0.0, -7.5, 29.0, 6.5, cobble)
    make_tiled_box('CaveWallR',  7.5, -4.0, 0.0,  8.5, 29.0, 6.5, cobble)
    for i, sy in enumerate((10.2, 12.8, 15.4)):
        make_tiled_box(f'StepStone_{i}', -1.3, sy - 0.9, -0.4, 1.3, sy + 0.9, 0.05, obs)

    vein1 = make_tiled_box('DiamondVein1', -3.6, 4.5, 0.0, -1.6, 6.5, 2.0, d_ore)
    vein2 = make_tiled_box('DiamondVein2',  1.8, 5.0, 0.0,  3.8, 7.0, 2.0, d_blk)
    make_tiled_box('EyePedestal', -1.2, 23.0, 0.0, 1.2, 25.4, 1.1, em_blk)
    eye1 = make_voxel_item('SkyEye1', 'ender_eye', pixel_size=0.05, depth=0.06)
    key_obj(eye1, 1, (0.0, 24.2, 1.65))

    # 1. Mining Sparkling Diamond Ore Vein + Fighting Cave Zombie! (0..22s)
    f0, f1 = pov.add_shot(22.0, hud=True, item='diamond_pickaxe', hearts=10)
    pov.set_hands(f0, 'tool_ready')
    pov.equip_r(f0, 'diamond_pickaxe')
    jj.place(f0, (1.2, 4.2, 0.0), yaw_deg=yaw_to((1.2, 4.2), (0.0, -1.0)))
    mikey.place(f0, (2.5, 3.8, 0.0), yaw_deg=yaw_to((2.5, 3.8), (2.8, 6.0)))
    sister.place(f0, (-0.8, 3.5, 0.0), yaw_deg=180.0)
    zombie.place(f0, (0.0, 22.0, 0.0), yaw_deg=0.0)
    pov.walk_bob(f0, f0 + 110, (0.0, -1.5, 1.62), (-2.2, 2.8, 1.62), (-2.6, 5.5, 1.1), (-2.6, 5.5, 1.0), foot_sfx='step_stone')
    pov.swing_tool_loop(f0 + 115, f0 + 275, period=12, sfx_name='dig_stone')
    set_vis(vein1, f0 + 275, False)
    pov.sfx(f0 + 276, 'orb_ding', 1.5)
    pov.bubble(f0 + 280, f0 + 410, 'DIAMONDS!!', (0.64, 0.20))
    # Cave Zombie charges across stepping stones -> POV switches to Diamond Sword!
    pov.equip_r(f0 + 420, 'diamond_sword')
    walk30(zombie, f0 + 410, f0 + 560, (0.0, 15.4, 0.05), (0.0, 7.2, 0.0), run=True)
    pov.walk_bob(f0 + 430, f0 + 540, (-2.2, 2.8, 1.62), (0.0, 5.2, 1.62), (0.0, 10.0, 1.2), (0.0, 7.2, 1.25), foot_sfx='step_stone')
    pov.swing_tool_loop(f0 + 545, f1 - 10, period=10, sfx_name='sweep')
    key_obj(zombie.root, f1 - 12, (3.8, 11.5, -3.0), (45, 0, 30))
    pov.sfx(f1 - 14, 'lava_pop', 1.5)

    # 2. First-Person Parkour Jumps Across Bubbling Lava Stepping Stones! (22..42s)
    f0, f1 = pov.add_shot(20.0, hud=True, item='diamond_sword', hearts=10)
    hops = [(0.0, 8.2, 1.62), (0.0, 10.2, 1.67), (0.0, 12.8, 1.67), (0.0, 15.4, 1.67), (0.0, 18.8, 1.62)]
    for hi in range(len(hops) - 1):
        ha, hb = hops[hi], hops[hi + 1]
        fa = f0 + 20 + hi * 115
        fm = fa + 48
        fb = fa + 95
        pov.key_cam(fa, ha, (0.0, hb[1] + 2.5, 0.4))
        pov.key_cam(fm, (0.0, (ha[1] + hb[1]) * 0.5, 2.55), (0.0, hb[1] + 1.5, 0.2), fov_deg=74)
        pov.key_cam(fb, hb, (0.0, 24.2, 1.5), fov_deg=68)
        pov.sfx(fa + 4, 'whoosh', -2.0)
        pov.sfx(fb, 'step_stone', 0.5)
    pov.key_cam(f1, (0.0, 19.5, 1.62), (0.0, 24.2, 1.55))

    # 3. Claiming Sky Eye #1 from Emerald Pedestal & Team Celebration! (42..61s)
    f0, f1 = pov.add_shot(19.0, hud=True, item='ender_eye', hearts=10)
    pov.walk_bob(f0, f0 + 130, (0.0, 19.5, 1.62), (0.0, 22.1, 1.62), (0.0, 24.2, 1.6), (0.0, 24.2, 1.65), foot_sfx='step_stone')
    set_vis(eye1, f0 + 145, False)
    pov.equip_r(f0 + 145, None)
    pov.set_hands(f0 + 145, 'left_hold_wave')
    pov.equip_l(f0 + 145, 'ender_eye')
    pov.sfx(f0 + 145, 'levelup', 2.0)
    jj.place(f0 + 160, (-1.5, 25.8, 0.0), yaw_deg=yaw_to((-1.5, 25.8), (0.0, 22.1)), hold_prev=False)
    sister.place(f0 + 160, (0.0, 26.2, 0.0), yaw_deg=yaw_to((0.0, 26.2), (0.0, 22.1)), hold_prev=False)
    mikey.place(f0 + 160, (1.5, 25.8, 0.0), yaw_deg=yaw_to((1.5, 25.8), (0.0, 22.1)), hold_prev=False)
    wave_loop(jj, f0 + 165, f1, both=True)
    wave_loop(sister, f0 + 165, f1, right=True)
    wave_loop(mikey, f0 + 165, f1, both=True, jump=True, base_loc=(1.5, 25.8, 0.0), yaw=yaw_to((1.5, 25.8), (0.0, 22.1)))
    pov.bubble(f0 + 175, f0 + 380, 'SKY EYE #1 GOT!! (1/3)', (0.50, 0.18))
    pov.key_cam(f0 + 160, (0.0, 22.1, 1.62), (0.0, 26.0, 1.5))
    pov.key_cam(f1, (0.0, 22.1, 1.62), (0.0, 26.0, 1.52))

    return scene, pov, 480


# ==============================================================================
# ACT 6 (61.0s): SUNSET BIRCH CAMPFIRE ISLAND & MIKEY'S 0-IQ PLAN BOARD!
# ==============================================================================
def build_act_6():
    scene = reset_turbo_workbench(sky_rgb=SKY_SUNSET, exposure=0.98)
    vm = VanillaMaterials()
    add_sky_clouds(vm, z=17.0)
    pov = TurboPOV(scene)
    jj, mikey, sister = spawn_cast()

    gt, gs, dirt = vm.block('grass_top'), vm.block('grass_side'), vm.block('dirt')
    make_tiled_box('CampIsle', -9.0, -4.0, -2.5, 9.0, 16.0, 0.0, gt, gs, dirt)
    add_oak_tree(vm, -6.5, 11.0, 0.0, birch=True, tag='CB1')
    add_oak_tree(vm,  6.5, 11.5, 0.0, birch=False, tag='CB2')

    # Pitched Blue Explorer Tent left + Glowing Campfire center + Mikey's Plan Board right!
    tent = vm.block('blue_wool')
    make_tiled_box('TentL', -5.2, 5.5, 0.0, -2.6, 9.0, 2.1, tent)
    make_tiled_box('Campfire6', -0.6, 6.2, 0.0, 0.6, 7.4, 0.45, vm.block('campfire_log_lit'))
    board_mat = vm.tex_mat('MikeyBoard', _plan_board_tex(), roughness=0.8)
    board = make_tiled_box('PlanBoard', 2.4, 7.2, 0.8, 5.2, 7.4, 2.7, board_mat)
    # Normalize front (-Y) UV of PlanBoard
    me = board.data
    uvl = me.uv_layers.active.data
    for poly in me.polygons:
        if poly.normal.y < -0.8:
            xs = [me.vertices[me.loops[li].vertex_index].co.x for li in poly.loop_indices]
            zs = [me.vertices[me.loops[li].vertex_index].co.z for li in poly.loop_indices]
            x0, x1, z0, z1 = min(xs), max(xs), min(zs), max(zs)
            for li in poly.loop_indices:
                co = me.vertices[me.loops[li].vertex_index].co
                uvl[li].uv = ((co.x - x0) / max(1e-5, x1 - x0), (co.z - z0) / max(1e-5, z1 - z0))

    # 1. Sunset Campfire & Mikey Presenting His Master Plan Board! (0..25s)
    f0, f1 = pov.add_shot(25.0, hud=True, item='compass_00', hearts=10)
    pov.set_hands(f0, 'both_idle')
    jj.place(f0, (-1.4, 7.8, 0.0), yaw_deg=yaw_to((-1.4, 7.8), (0.0, 2.5)))
    sister.place(f0, (-0.2, 8.2, 0.0), yaw_deg=yaw_to((-0.2, 8.2), (0.0, 2.5)))
    mikey.place(f0, (2.0, 6.8, 0.0), yaw_deg=yaw_to((2.0, 6.8), (0.5, 3.2)))
    pov.walk_bob(f0, f0 + 130, (0.0, -1.0, 1.62), (0.8, 3.4, 1.62), (0.0, 7.2, 1.3), (3.6, 7.2, 1.75), foot_sfx='step_grass')
    wave_loop(mikey, f0 + 135, f0 + 380, right=True)
    pov.bubble(f0 + 150, f0 + 340, 'MIKEY = GENIUS BOSS!', (0.62, 0.20))
    pov.sfx(f0 + 150, 'pop')
    # Pan left to JJ & Sister laughing/shaking heads at Mikey's drawing!
    pov.key_cam(f0 + 410, (0.8, 3.4, 1.62), (-0.8, 8.0, 1.45))
    wave_loop(sister, f0 + 415, f0 + 580, right=True)
    pov.bubble(f0 + 430, f0 + 590, 'Time to sleep, team!', (0.42, 0.20))
    pov.key_cam(f1, (0.8, 3.4, 1.62), (-3.5, 7.2, 1.3))

    # 2. Night Falls — Team Enters Tent While POV Stands Midnight Guard! (25..61s)
    f0, f1 = pov.add_shot(36.0, hud=True, item='diamond_sword', hearts=10)
    set_sky_color(scene, f0 + 60, SKY_NIGHT)
    walk30(jj, f0, f0 + 95, (-1.4, 7.8, 0.0), (-3.8, 7.2, 0.0))
    walk30(sister, f0 + 10, f0 + 105, (-0.2, 8.2, 0.0), (-3.8, 7.8, 0.0))
    walk30(mikey, f0 + 20, f0 + 120, (2.0, 6.8, 0.0), (-3.8, 6.6, 0.0))
    pov.set_hands(f0 + 130, 'tool_ready')
    pov.equip_r(f0 + 130, 'diamond_sword')
    pov.sfx(f0 + 135, 'fire')
    # POV patrols slowly around campfire scanning the dark sky-bridge at y=16!
    pov.walk_bob(f0 + 150, f0 + 450, (0.8, 3.4, 1.62), (0.0, 9.2, 1.62), (-2.0, 9.0, 1.3), (0.0, 16.0, 1.2), step_f=12, foot_sfx='step_grass')
    # Glowing Zombie silhouettes step onto north edge at y=15.5!
    z_scout = KamuiActor('NightScout', _make_zombie_skin(), slim=False)
    z_scout.place(1, (0, 0, -30), hold_prev=False)
    walk30(z_scout, f0 + 520, f0 + 780, (0.0, 15.6, 0.0), (0.0, 12.2, 0.0), run=False)
    z_scout.pose(f0 + 790, arm_r=(-88, 0, 0), arm_l=(-88, 0, 0))
    pov.sfx(f0 + 600, 'zombie_step')
    pov.bubble(f0 + 720, f0 + 950, 'WAKE UP! ZOMBIES!!', (0.50, 0.20))
    pov.key_cam(f0 + 700, (0.0, 9.2, 1.62), (0.0, 12.6, 1.35), fov_deg=60)
    pov.key_cam(f1, (0.0, 8.6, 1.62), (0.0, 12.2, 1.35), fov_deg=68)

    return scene, pov, 320


# ==============================================================================
# ACT 7 (61.0s): MIDNIGHT ZOMBIE SIEGE & TNT DEFLECT FOR SKY EYE #2!
# ==============================================================================
def build_act_7():
    scene = reset_turbo_workbench(sky_rgb=SKY_NIGHT, exposure=0.95)
    vm = VanillaMaterials()
    pov = TurboPOV(scene)
    jj, mikey, sister = spawn_cast()
    z1 = KamuiActor('Z1', _make_zombie_skin())
    z2 = KamuiActor('Z2', _make_zombie_skin())

    gt, gs, dirt = vm.block('grass_top'), vm.block('grass_side'), vm.block('dirt')
    make_tiled_box('SiegeIsle', -9.0, -4.0, -2.5, 9.0, 18.0, 0.0, gt, gs, dirt)
    make_tiled_box('SiegeTent', -5.2, 4.5, 0.0, -2.6, 8.0, 2.1, vm.block('blue_wool'))
    make_tiled_box('SiegeFire', -0.6, 5.5, 0.0, 0.6, 6.7, 0.45, vm.block('campfire_log_lit'))
    spawner = make_tiled_box('ZombieCage', -1.4, 14.5, 0.0, 1.4, 17.3, 2.4, vm.block('obsidian'))
    tnt = make_tiled_box('SiegeTNT', -0.4, -0.4, -0.4, 0.4, 0.4, 0.4, vm.block('tnt_top'), vm.block('tnt_side'), vm.block('tnt_bottom'))
    eye2 = make_voxel_item('SkyEye2', 'ender_eye', pixel_size=0.05, depth=0.06)
    key_obj(eye2, 1, (0, 0, -30))

    # 1. Back-to-Back First-Person Sword Defense with JJ & Sister! (0..26s)
    f0, f1 = pov.add_shot(26.0, hud=True, item='diamond_sword', hearts=10)
    pov.set_hands(f0, 'tool_ready')
    pov.equip_r(f0, 'diamond_sword')
    jj.place(f0, (-1.8, 8.5, 0.0), yaw_deg=180.0)
    sister.place(f0, (1.8, 8.5, 0.0), yaw_deg=180.0)
    mikey.place(f0, (-3.6, 3.2, 0.0), yaw_deg=180.0)
    walk30(z1, f0, f0 + 180, (-1.2, 14.0, 0.0), (-0.8, 9.2, 0.0), run=True)
    walk30(z2, f0 + 30, f0 + 220, (1.2, 14.2, 0.0), (0.9, 9.6, 0.0), run=True)
    key_obj(tnt, f0, (0.0, 15.8, 2.8))
    pov.walk_bob(f0, f0 + 170, (0.0, 5.2, 1.62), (0.0, 7.2, 1.62), (0.0, 11.5, 1.3), (-0.6, 9.4, 1.3), foot_sfx='step_grass')
    pov.swing_tool_loop(f0 + 175, f0 + 360, period=10, sfx_name='sweep')
    key_obj(z1.root, f0 + 340, (-7.5, 12.0, -5.0), (50, 20, 40))
    pov.sfx(f0 + 340, 'slime_bonk', 1.5)
    pov.key_cam(f0 + 390, (0.0, 7.4, 1.62), (0.9, 9.6, 1.3))
    pov.swing_tool_loop(f0 + 400, f0 + 580, period=10, sfx_name='sweep')
    key_obj(z2.root, f0 + 565, (7.5, 12.5, -5.0), (45, -30, 30))
    pov.sfx(f0 + 565, 'slime_bonk', 1.5)
    pov.key_cam(f1, (0.0, 7.6, 1.62), (0.0, 15.5, 1.6))

    # 2. Batting Primed TNT Straight Back Into the Obsidian Spawner -> Explosion -> Sky Eye #2! (26..61s)
    f0, f1 = pov.add_shot(35.0, hud=True, item='diamond_sword', hearts=9)
    key_obj(tnt, f0 + 15, (0.0, 15.2, 2.2), hold_prev=True)
    key_obj(tnt, f0 + 115, (0.0, 8.8, 1.45), (30, 20, 40))
    pov.sfx(f0 + 25, 'tnt_fuse', 1.5)
    pov.bubble(f0 + 35, f0 + 115, 'HIT IT BACK!!', (0.34, 0.20))
    # POV bats TNT right back into spawner!
    pov.set_hands(f0 + 112, 'tool_swing')
    pov.sfx(f0 + 115, 'sweep', 2.0)
    key_obj(tnt, f0 + 210, (0.0, 15.8, 1.3), (120, 80, 90))
    set_sky_color(scene, f0 + 212, SKY_WHITE)
    set_sky_color(scene, f0 + 225, SKY_DAY)  # Sunrise breaks as spawner explodes!
    set_vis(spawner, f0 + 214, False)
    set_vis(tnt, f0 + 214, False)
    key_obj(eye2, f0 + 215, (0.0, 15.8, 1.45), hold_prev=True)
    pov.sfx(f0 + 212, 'explode', 2.5)
    # Dawn celebration + picking up Sky Eye #2!
    pov.walk_bob(f0 + 260, f0 + 480, (0.0, 7.6, 1.62), (0.0, 13.6, 1.62), (0.0, 15.8, 1.4), (0.0, 15.8, 1.45), foot_sfx='step_grass')
    set_vis(eye2, f0 + 500, False)
    pov.equip_r(f0 + 500, None)
    pov.set_hands(f0 + 500, 'left_hold_wave')
    pov.equip_l(f0 + 500, 'ender_eye')
    pov.sfx(f0 + 500, 'levelup', 2.0)
    jj.place(f0 + 520, (-1.5, 16.2, 0.0), yaw_deg=yaw_to((-1.5, 16.2), (0.0, 13.6)), hold_prev=False)
    sister.place(f0 + 520, (0.0, 16.6, 0.0), yaw_deg=yaw_to((0.0, 16.6), (0.0, 13.6)), hold_prev=False)
    mikey.place(f0 + 520, (1.5, 16.2, 0.0), yaw_deg=yaw_to((1.5, 16.2), (0.0, 13.6)), hold_prev=False)
    wave_loop(jj, f0 + 525, f1, both=True)
    wave_loop(sister, f0 + 525, f1, right=True)
    wave_loop(mikey, f0 + 525, f1, both=True, jump=True, base_loc=(1.5, 16.2, 0.0), yaw=yaw_to((1.5, 16.2), (0.0, 13.6)))
    pov.bubble(f0 + 540, f0 + 820, 'SKY EYE #2 GOT!! (2/3)', (0.50, 0.18))
    pov.key_cam(f0 + 520, (0.0, 13.6, 1.62), (0.0, 16.4, 1.48))
    pov.key_cam(f1, (0.0, 13.6, 1.62), (0.0, 16.4, 1.50))

    return scene, pov, 1350


# ==============================================================================
# ACT 8 (60.0s): FIERY NETHER FORTRESS SKY-ISLAND & ENDER PEARL CLUTCH!
# ==============================================================================
def build_act_8():
    scene = reset_turbo_workbench(sky_rgb=SKY_NETHER, exposure=1.02)
    vm = VanillaMaterials()
    pov = TurboPOV(scene)
    jj, mikey, sister = spawn_cast()

    nb, nr = vm.block('nether_bricks'), vm.block('netherrack')
    gold, iron, lava = vm.block('gold_block'), vm.block('iron_block'), vm.block('lava_still')

    make_tiled_box('NethStart', -6.5, -4.0, -2.5, 6.5, 8.0, 0.0, nb, nb, nr)
    make_tiled_box('LavaSea',   -16.0, 8.0, -5.0, 16.0, 22.0, -3.2, lava)
    frag_bridge = make_tiled_box('FragBridge', -1.2, 8.0, -0.35, 1.2, 20.0, 0.0, nr)
    iron_bridge = make_tiled_box('IronBridge', -1.8, 8.0, -0.30, 1.8, 22.0, 0.05, iron)
    set_vis(iron_bridge, 1, False)
    make_tiled_box('GoldTowerIsle', -7.0, 22.0, -2.5, 7.0, 33.0, 0.0, nb)
    make_tiled_box('GoldAltar', -2.2, 26.5, 0.0, 2.2, 30.5, 1.6, gold)
    pearl_proj = make_voxel_item('ThrownPearl', 'ender_pearl', pixel_size=0.04, depth=0.04)
    key_obj(pearl_proj, 1, (0, 0, -30))

    # 1. Entering Nether Sky-Fortress -> Cracked Bridge Collapses into Lava! (0..22s)
    f0, f1 = pov.add_shot(22.0, hud=True, item='ender_pearl', hearts=10)
    pov.set_hands(f0, 'tool_ready')
    pov.equip_r(f0, 'ender_pearl')
    jj.place(f0, (-1.6, 5.5, 0.0), yaw_deg=180.0)
    sister.place(f0, (0.0, 5.2, 0.0), yaw_deg=180.0)
    mikey.place(f0, (1.6, 5.5, 0.0), yaw_deg=180.0)
    pov.walk_bob(f0, f0 + 180, (0.0, -1.5, 1.62), (0.0, 6.8, 1.62), (0.0, 18.0, 1.0), (0.0, 26.0, 1.8), foot_sfx='step_stone')
    # Fragile Netherrack bridge shatters & plunges into the Lava Sea!
    key_obj(frag_bridge, f0 + 210, (0.0, 14.0, -0.18), hold_prev=True)
    key_obj(frag_bridge, f0 + 280, (0.0, 14.0, -4.5), (25, 18, 12))
    set_vis(frag_bridge, f0 + 285, False)
    pov.sfx(f0 + 215, 'crash', 2.0)
    pov.sfx(f0 + 275, 'lava_pop', 1.5)
    pov.bubble(f0 + 295, f0 + 480, 'THROW ENDER PEARL!!', (0.36, 0.20))
    pov.key_cam(f0 + 285, (0.0, 6.8, 1.62), (0.0, 15.0, -2.5))
    pov.key_cam(f1, (0.0, 7.2, 1.62), (0.0, 26.5, 2.2))

    # 2. First-Person Ender Pearl Throw Across the Lava Chasm + Teleport Flash! (22..40s)
    f0, f1 = pov.add_shot(18.0, hud=True, item='ender_pearl', hearts=9)
    pov.set_hands(f0 + 35, 'tool_swing')
    pov.equip_r(f0 + 42, None)
    pov.sfx(f0 + 38, 'whoosh', 2.0)
    key_obj(pearl_proj, f0 + 40, (0.2, 7.8, 1.65), hold_prev=True)
    key_obj(pearl_proj, f0 + 115, (0.0, 16.0, 5.2))
    key_obj(pearl_proj, f0 + 190, (0.0, 24.5, 0.8))
    pov.key_cam(f0, (0.0, 7.2, 1.62), (0.0, 26.5, 2.2))
    pov.key_cam(f0 + 185, (0.0, 7.2, 1.62), (0.0, 24.5, 1.5), fov_deg=58)
    # Teleport flash!
    set_sky_color(scene, f0 + 192, SKY_WHITE)
    set_sky_color(scene, f0 + 204, SKY_NETHER)
    set_vis(pearl_proj, f0 + 192, False)
    pov.sfx(f0 + 192, 'portal_trigger', 2.0)
    pov.key_cam(f0 + 194, (0.0, 23.2, 1.62), (0.0, 28.5, 1.8), fov_deg=74, hold_prev=True)
    pov.key_cam(f1, (0.0, 23.5, 1.62), (0.0, 28.5, 1.8), fov_deg=68)

    # 3. Extending the Iron Sky-Bridge for JJ, Sister & Mikey! (40..60s)
    f0, f1 = pov.add_shot(20.0, hud=True, item='golden_apple', hearts=10)
    pov.set_hands(f0 + 20, 'tool_swing')
    pov.sfx(f0 + 25, 'click', 1.5)
    set_vis(iron_bridge, f0 + 30, True)
    pov.sfx(f0 + 32, 'door_open', 1.5)
    # Turn around to watch Mikey, JJ & Sister sprint happily across the Iron Bridge!
    pov.key_cam(f0 + 45, (0.0, 24.8, 1.62), (0.0, 12.0, 1.4))
    walk30(mikey, f0 + 55, f0 + 260, (0.8, 7.0, 0.05), (1.3, 22.8, 0.0), run=True)
    walk30(jj, f0 + 75, f0 + 285, (-0.8, 7.0, 0.05), (-1.3, 22.8, 0.0), run=True)
    walk30(sister, f0 + 95, f0 + 310, (0.0, 6.5, 0.05), (0.0, 22.4, 0.0), run=True)
    wave_loop(mikey, f0 + 265, f1, both=True, jump=True, base_loc=(1.3, 22.8, 0.0), yaw=180.0)
    wave_loop(jj, f0 + 290, f1, right=True)
    pov.bubble(f0 + 315, f0 + 520, 'CLUTCH TELEPORT!!', (0.50, 0.20))
    pov.key_cam(f1, (0.0, 25.4, 1.62), (0.0, 22.6, 1.45))

    return scene, pov, 1180


# ==============================================================================
# ACT 9 (60.0s): ANCIENT SKY-CITADEL & GIANT OBSIDIAN GUARDIAN BOSS (SKY EYE #3)!
# ==============================================================================
def build_act_9():
    scene = reset_turbo_workbench(sky_rgb=SKY_DAY, exposure=1.00)
    vm = VanillaMaterials()
    add_sky_clouds(vm, z=18.0)
    pov = TurboPOV(scene)
    jj, mikey, sister = spawn_cast()

    # 2.2x Giant Obsidian Titan Boss!
    boss = KamuiActor('ObsidianTitan', make_obsidian_boss_skin(), slim=False)
    boss.root.scale = (2.15, 2.15, 2.15)

    moss, obs, gold = vm.block('mossy_cobblestone'), vm.block('obsidian'), vm.block('gold_block')
    lode_s, lode_t = vm.block('lodestone_side'), vm.block('lodestone_top')
    make_tiled_box('CitArena', -11.0, -4.0, -2.5, 11.0, 24.0, 0.0, moss)
    for px in (-8.5, 7.5):
        for py in (4.0, 12.0, 19.0):
            make_tiled_box(f'CitPillar_{px}_{py}', px, py, 0.0, px + 1.2, py + 1.2, 5.5, obs)
    make_tiled_box('BossAltar', -2.5, 17.5, 0.0, 2.5, 21.5, 1.2, lode_t, lode_s)
    eye3 = make_voxel_item('SkyEye3', 'ender_eye', pixel_size=0.055, depth=0.065)
    key_obj(eye3, 1, (0.0, 19.5, 1.9))

    # 1. Facing the 2.2x Giant Obsidian Titan + Mikey's Hilarious Charge & Bonk! (0..22s)
    f0, f1 = pov.add_shot(22.0, hud=True, item='diamond_sword', hearts=10)
    pov.set_hands(f0, 'tool_ready')
    pov.equip_r(f0, 'diamond_sword')
    boss.place(f0, (0.0, 14.5, 0.0), yaw_deg=0.0)
    boss.pose(f0, arm_r=(-45, 0, 12), arm_l=(-45, 0, -12))
    jj.place(f0, (-2.2, 4.0, 0.0), yaw_deg=180.0)
    sister.place(f0, (-3.4, 3.6, 0.0), yaw_deg=180.0)
    mikey.place(f0, (1.8, 4.0, 0.0), yaw_deg=180.0)
    pov.walk_bob(f0, f0 + 120, (0.0, -1.5, 1.62), (0.0, 3.8, 1.62), (0.0, 14.5, 2.4), (0.0, 14.5, 2.5), foot_sfx='step_stone')
    pov.bubble(f0 + 125, f0 + 250, 'LEAVE HIM TO MIKEY!!', (0.66, 0.22))
    walk30(mikey, f0 + 255, f0 + 380, (1.8, 4.0, 0.0), (0.6, 11.8, 0.0), run=True)
    # Boss swings huge arm & bonks Mikey sliding back to x=5.5!
    boss.pose(f0 + 385, arm_r=(-135, 0, 0), arm_l=(-135, 0, 0))
    boss.pose(f0 + 405, arm_r=(-25, 0, 0), arm_l=(-25, 0, 0))
    pov.sfx(f0 + 402, 'crash', 2.0)
    mikey.place(f0 + 455, (5.2, 6.0, 0.0), yaw_deg=-45.0, hold_prev=False)
    mikey.pose(f0 + 455, head=(25, 0, 0), arm_r=(-140, 0, 0), arm_l=(-140, 0, 0))
    pov.key_cam(f0 + 415, (0.0, 3.8, 1.62), (4.8, 6.0, 1.2))
    pov.bubble(f0 + 460, f0 + 590, 'Okay YOUR turn!!', (0.68, 0.24))
    pov.key_cam(f1, (0.0, 3.8, 1.62), (0.0, 14.5, 2.4))

    # 2. Team Combo Distraction + First-Person Diving Sword Critical Strike! (22..44s)
    f0, f1 = pov.add_shot(22.0, hud=True, item='diamond_sword', hearts=8)
    walk30(jj, f0, f0 + 130, (-2.2, 4.0, 0.0), (-4.5, 13.5, 0.0), run=True)
    walk30(sister, f0 + 15, f0 + 145, (-3.4, 3.6, 0.0), (4.5, 13.5, 0.0), run=True)
    # Boss turns sideways distracted by JJ!
    boss.place(f0 + 140, (0.0, 13.8, 0.0), yaw_deg=-75.0, hold_prev=False)
    pov.walk_bob(f0 + 120, f0 + 280, (0.0, 3.8, 1.62), (0.0, 10.6, 1.62), (0.0, 13.8, 2.2), (0.0, 13.8, 2.3), step_f=6, foot_sfx='step_stone')
    # Epic high jump & rapid sword combo!
    pov.key_cam(f0 + 315, (0.0, 11.8, 3.35), (0.0, 13.8, 2.1), fov_deg=76)
    pov.swing_tool_loop(f0 + 290, f0 + 490, period=8, sfx_name='sweep')
    pov.key_cam(f0 + 375, (0.0, 11.6, 1.62), (0.0, 13.8, 2.0), fov_deg=68)
    # Boss defeated & knocked off the Citadel!
    key_obj(boss.root, f0 + 485, (0.0, 14.2, 0.0), (0, 0, 0), scale=(2.15, 2.15, 2.15), hold_prev=True)
    key_obj(boss.root, f0 + 575, (0.0, 26.5, -12.0), (-65, 20, 35), scale=(2.15, 2.15, 2.15))
    pov.sfx(f0 + 490, 'explode', 2.5)
    pov.key_cam(f1, (0.0, 12.5, 1.62), (0.0, 19.5, 1.8))

    # 3. Grabbing Final Sky Eye #3 (`3/3`)! (44..60s)
    f0, f1 = pov.add_shot(16.0, hud=True, item='ender_eye', hearts=10)
    pov.walk_bob(f0, f0 + 135, (0.0, 12.5, 1.62), (0.0, 16.8, 1.62), (0.0, 19.5, 1.8), (0.0, 19.5, 1.9), foot_sfx='step_stone')
    set_vis(eye3, f0 + 150, False)
    pov.equip_r(f0 + 150, None)
    pov.set_hands(f0 + 150, 'left_hold_wave')
    pov.equip_l(f0 + 150, 'ender_eye')
    pov.sfx(f0 + 150, 'levelup', 2.5)
    jj.place(f0 + 165, (-1.6, 19.5, 1.2), yaw_deg=0.0, hold_prev=False)
    sister.place(f0 + 165, (0.0, 20.2, 1.2), yaw_deg=0.0, hold_prev=False)
    mikey.place(f0 + 165, (1.6, 19.5, 1.2), yaw_deg=0.0, hold_prev=False)
    wave_loop(jj, f0 + 170, f1, both=True)
    wave_loop(sister, f0 + 170, f1, both=True)
    wave_loop(mikey, f0 + 170, f1, both=True, jump=True, base_loc=(1.6, 19.5, 1.2), yaw=0.0)
    pov.bubble(f0 + 180, f0 + 420, 'ALL 3 SKY EYES!!', (0.50, 0.18))
    pov.key_cam(f0 + 170, (0.0, 16.5, 1.62), (0.0, 19.8, 2.4))
    pov.key_cam(f1, (0.0, 16.5, 1.62), (0.0, 19.8, 2.45))

    return scene, pov, 1180


# ==============================================================================
# ACT 10 (59.0s): IGNITING THE GIANT SKY-PORTAL & REAL-WORLD DESK SURPRISE!
# ==============================================================================
def build_act_10():
    scene = reset_turbo_workbench(sky_rgb=SKY_DAY, exposure=1.02)
    vm = VanillaMaterials()
    add_sky_clouds(vm, z=18.0)
    pov = TurboPOV(scene)
    jj, mikey, sister = spawn_cast()

    obs, gold, moss = vm.block('obsidian'), vm.block('gold_block'), vm.block('mossy_cobblestone')
    make_tiled_box('PortalPlaza', -10.0, -4.0, -2.5, 10.0, 20.0, 0.0, moss)
    # Giant Obsidian & Gold Portal Arch at y=14.0 (x=-3.2..3.2, z=0..6.2)
    make_tiled_box('PFrameB', -3.2, 13.6, 0.0,  3.2, 14.6, 0.8, gold)
    make_tiled_box('PFrameL', -3.2, 13.6, 0.8, -2.2, 14.6, 6.2, obs)
    make_tiled_box('PFrameR',  2.2, 13.6, 0.8,  3.2, 14.6, 6.2, obs)
    make_tiled_box('PFrameT', -3.2, 13.6, 5.4,  3.2, 14.6, 6.4, gold)

    pmat = vm.tex_mat('GiantPortalSwirl', _portal_tex(), roughness=0.3)
    portal_fill = make_tiled_box('PortalSwirlQuad', -2.2, 14.0, 0.8, 2.2, 14.2, 5.4, pmat)
    me = portal_fill.data
    uvl = me.uv_layers.active.data
    for poly in me.polygons:
        if abs(poly.normal.y) > 0.8:
            xs = [me.vertices[me.loops[li].vertex_index].co.x for li in poly.loop_indices]
            zs = [me.vertices[me.loops[li].vertex_index].co.z for li in poly.loop_indices]
            x0, x1, z0, z1 = min(xs), max(xs), min(zs), max(zs)
            for li in poly.loop_indices:
                co = me.vertices[me.loops[li].vertex_index].co
                uvl[li].uv = ((co.x - x0) / max(1e-5, x1 - x0), (co.z - z0) / max(1e-5, z1 - z0))
    set_vis(portal_fill, 1, False)

    # Real-World Gaming PC Desk at X=140 for the Final Twist Ending!
    ox = 140.0
    make_tiled_box('EndWall', ox - 4.0, 1.45, 0.0, ox + 4.0, 1.65, 3.2, vm.block('white_terracotta'))
    make_tiled_box('EndDesk', ox - 2.4, 0.20, 0.78, ox + 2.4, 1.45, 0.88, vm.block('oak_planks'))
    make_tiled_box('EndBezel', ox - 0.78, 1.00, 1.08, ox + 0.78, 1.08, 1.98, obs)
    mon_tex = os.path.join(os.path.dirname(EP12_DIR), 'ep11-pov-isekai', '_tex_cache', 'monitor_maizen_video.png')
    if os.path.exists(mon_tex):
        mmat = vm.tex_mat('EndMonVid', mon_tex, roughness=0.4)
    else:
        mmat = pmat
    mon_scr = make_tiled_box('EndMonScr', ox - 0.71, 0.99, 1.14, ox + 0.71, 0.998, 1.92, mmat)
    me2 = mon_scr.data
    uvl2 = me2.uv_layers.active.data
    for poly in me2.polygons:
        if poly.normal.y < -0.8:
            xs = [me2.vertices[me2.loops[li].vertex_index].co.x for li in poly.loop_indices]
            zs = [me2.vertices[me2.loops[li].vertex_index].co.z for li in poly.loop_indices]
            x0, x1, z0, z1 = min(xs), max(xs), min(zs), max(zs)
            for li in poly.loop_indices:
                co = me2.vertices[me2.loops[li].vertex_index].co
                uvl2[li].uv = ((co.x - x0) / max(1e-5, x1 - x0), (co.z - z0) / max(1e-5, z1 - z0))
    desk_diamond = make_voxel_item('DeskSouvenirDiamond', 'diamond', pixel_size=0.025, depth=0.035)
    key_obj(desk_diamond, 1, (ox + 0.55, 0.58, 1.06), (75, 0, -25))

    # 1. Igniting the Giant Sky-Portal & Heartfelt Farewell with JJ, Sister & Mikey! (0..36s)
    f0, f1 = pov.add_shot(36.0, hud=True, item='diamond', hearts=10)
    pov.set_hands(f0, 'left_hold_wave')
    pov.equip_l(f0, 'ender_eye')
    jj.place(f0, (-2.0, 11.2, 0.0), yaw_deg=yaw_to((-2.0, 11.2), (0.0, 7.5)))
    sister.place(f0, (0.0, 11.5, 0.0), yaw_deg=yaw_to((0.0, 11.5), (0.0, 7.5)))
    mikey.place(f0, (2.0, 11.2, 0.0), yaw_deg=yaw_to((2.0, 11.2), (0.0, 7.5)))
    pov.walk_bob(f0, f0 + 135, (0.0, 2.0, 1.62), (0.0, 8.2, 1.62), (0.0, 13.8, 3.0), (0.0, 13.8, 3.2), foot_sfx='step_stone')
    # Portal ignites in a royal-blue swirl!
    set_vis(portal_fill, f0 + 150, True)
    pov.sfx(f0 + 150, 'portal_trigger', 2.0)
    pov.sfx(f0 + 165, 'levelup', 2.0)
    pov.equip_l(f0 + 180, 'diamond')
    # Farewell waves & comic speech bubbles from all 3 heroes!
    wave_loop(jj, f0 + 180, f0 + 850, both=True)
    wave_loop(sister, f0 + 180, f0 + 850, right=True)
    wave_loop(mikey, f0 + 180, f0 + 850, both=True, jump=True, base_loc=(2.0, 11.2, 0.0), yaw=yaw_to((2.0, 11.2), (0.0, 8.2)))
    pov.bubble(f0 + 200, f0 + 390, 'PORTAL OPEN!!', (0.50, 0.16))
    pov.bubble(f0 + 410, f0 + 610, 'Best friend ever!', (0.30, 0.20))
    pov.bubble(f0 + 625, f0 + 830, 'Come back soon!!', (0.70, 0.20))
    # POV walks right into the Giant Swirling Portal!
    jj.place(f0 + 855, (-2.8, 11.2, 0.0), yaw_deg=90.0, hold_prev=False)
    sister.place(f0 + 855, (-1.8, 12.2, 0.0), yaw_deg=90.0, hold_prev=False)
    mikey.place(f0 + 855, (2.4, 11.2, 0.0), yaw_deg=-90.0, hold_prev=False)
    pov.walk_bob(f0 + 860, f1 - 12, (0.0, 8.2, 1.62), (0.0, 13.7, 1.62), (0.0, 14.2, 2.8), (0.0, 14.2, 2.8), foot_sfx='step_stone')
    set_sky_color(scene, f1 - 10, SKY_WHITE)
    pov.sfx(f1 - 12, 'portal_trigger', 2.0)

    # 2. Waking Up Back at the Real-World Gaming PC Desk + Souvenir Diamond Twist! (36..59s)
    f0, f1 = pov.add_shot(23.0, hud=False, caption='Back in the real world...')
    pov.set_hands(f0, 'hidden')
    pov.equip_l(f0, None)
    set_sky_color(scene, f0 + 18, SKY_ROOM)
    pov.key_cam(f0, (ox, -0.05, 1.50), (ox, 1.00, 1.50), fov_deg=72, hold_prev=True)
    pov.key_cam(f0 + 180, (ox, -0.85, 1.48), (ox, 1.00, 1.48), fov_deg=64)
    # Look down-right at the sparkling 3D Minecraft Diamond sitting right on our real-world desk!
    pov.key_cam(f0 + 360, (ox, -0.75, 1.48), (ox + 0.55, 0.58, 1.06), fov_deg=54)
    pov.sfx(f0 + 365, 'orb_ding', 1.5)
    pov.bubble(f0 + 380, f0 + 560, 'IT WAS REAL?!', (0.50, 0.22))
    pov.key_cam(f1, (ox, -0.78, 1.48), (ox + 0.12, 0.95, 1.42), fov_deg=62)

    return scene, pov, 480


ACT_BUILDERS = {
    1: build_act_1,
    2: build_act_2,
    3: build_act_3,
    4: build_act_4,
    5: build_act_5,
    6: build_act_6,
    7: build_act_7,
    8: build_act_8,
    9: build_act_9,
    10: build_act_10,
}


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    act_num = int(argv[argv.index('--act') + 1]) if '--act' in argv else 1
    do_render = '--render' in argv

    scene, pov, still_frame = ACT_BUILDERS[act_num]()
    total_frames = pov.cur_frame - 1
    scene.frame_start = 1
    scene.frame_end = total_frames

    meta = {
        'act': act_num,
        'fps': FPS,
        'total_frames': total_frames,
        'duration_sec': round(total_frames / float(FPS), 3),
        'shots': pov.shots,
        'hud_state': pov.hud_state,
        'bubbles': pov.bubbles,
        'sfx_events': pov.sfx_events,
    }
    meta_p = os.path.join(EP12_RENDER, f'act_{act_num:02d}_meta.json')
    with open(meta_p, 'w', encoding='utf-8') as f:
        json.dump(meta, f, indent=2)

    if do_render:
        out_mp4 = os.path.join(EP12_RENDER, f'act_{act_num:02d}_raw.mp4')
        scene.render.image_settings.file_format = 'FFMPEG'
        scene.render.ffmpeg.format = 'MPEG4'
        scene.render.ffmpeg.codec = 'H264'
        scene.render.ffmpeg.constant_rate_factor = 'HIGH'
        scene.render.ffmpeg.ffmpeg_preset = 'REALTIME'
        scene.render.filepath = out_mp4
        print(f'[Act {act_num:02d}] Rendering {total_frames}f ({meta["duration_sec"]}s) -> {out_mp4}')
        bpy.ops.render.render(animation=True)
        print(f'[Act {act_num:02d}] DONE -> {out_mp4}')
    else:
        scene.frame_set(min(total_frames, max(1, still_frame)))
        scene.render.image_settings.file_format = 'PNG'
        out_png = os.path.join(STILLS_DIR, f'act_{act_num:02d}.png')
        scene.render.filepath = out_png
        bpy.ops.render.render(write_still=True)
        print(f'[Act {act_num:02d}] Still frame {still_frame}/{total_frames} ({meta["duration_sec"]}s) -> {out_png}')


if __name__ == '__main__':
    main()
