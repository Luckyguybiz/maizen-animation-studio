"""1-to-1 Kamui Animation First-Person POV Episode Builder (`ep11-pov-isekai`).

Matches https://www.youtube.com/watch?v=e3RTbJomStQ shot-for-shot in:
  - Camera blocking, FOV (68 deg), head-pans, 60fps walk step-bob, knockdown tumble & pull-up
  - First-Person blocky white-sleeved POV hands + 3D voxel handheld items (Diamond Sword, Compass)
  - Rigid Mine-imator 64x64 characters (JJ, Mikey, JJ's Sister, TNT Zombie)
  - Vanilla 16x16 Minecraft textures + original gags/situations (Blue Tent TNT Camp, Maizen Diamond Statue video -> Vortex Portal, Flying Melon bonk, Golden Apple heal, Enchanted Portal Compass quest!).

Usage:
  blender.exe -b -P build_ep11_pov.py -- --stills
  blender.exe -b -P build_ep11_pov.py -- --full
"""
import json
import math
import os
import sys
import bpy

THIS_DIR = os.path.dirname(os.path.abspath(__file__))
if THIS_DIR not in sys.path:
    sys.path.insert(0, THIS_DIR)

from kamui_engine import (
    EP11_DIR, FPS, SKINS_DIR, FirstPersonPOV, KamuiActor, VanillaMaterials,
    _make_zombie_skin, make_voxel_item, reset_kamui_scene,
)
from sets_kamui import (
    build_desk_portal_set, build_night_camp_set, build_sunny_village_set,
    setup_dynamic_sky_and_sun,
)

RENDER_DIR = os.path.join(EP11_DIR, 'render')
STILLS_DIR = os.path.join(EP11_DIR, 'stills_check')
os.makedirs(RENDER_DIR, exist_ok=True)
os.makedirs(STILLS_DIR, exist_ok=True)


def yaw_to(src, dst):
    """Exact yaw (degrees) for KamuiActor (front = -Y) at `src` to face `dst`."""
    return math.degrees(math.atan2(dst[0] - src[0], -(dst[1] - src[1])))


def set_vis(obj, frame, vis):
    if frame > 1:
        obj.keyframe_insert('hide_render', frame=frame - 1)
    obj.hide_render = not vis
    obj.hide_viewport = not vis
    obj.keyframe_insert('hide_render', frame=frame)


def key_loc_rot(obj, frame, loc, rot_deg=(0, 0, 0), scale=None, hold_prev=False):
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


def pov_walk_bob(pov, f0, f1, p0, p1, look0, look1, step_frames=16, bob_z=0.055, sway_x=0.03, foot_sfx='step_grass'):
    """Animates authentic 60fps Minecraft First-Person walking step-bob + synced footstep SFX."""
    n = max(1, f1 - f0)
    k = 0
    for fr in range(f0, f1 + 1, step_frames // 2):
        u = (fr - f0) / float(n)
        ex = p0[0] + (p1[0] - p0[0]) * u
        ey = p0[1] + (p1[1] - p0[1]) * u
        ez = p0[2] + (p1[2] - p0[2]) * u
        lx = look0[0] + (look1[0] - look0[0]) * u
        ly = look0[1] + (look1[1] - look0[1]) * u
        lz = look0[2] + (look1[2] - look0[2]) * u
        up_phase = (k % 2 == 1)
        dz = bob_z if up_phase else -bob_z * 0.35
        roll = (1.1 if ((k // 2) % 2 == 0) else -1.1) if up_phase else 0.0
        pov.key_cam(fr, (ex + (sway_x if up_phase else -sway_x), ey, ez + dz), (lx, ly, lz), roll_deg=roll)
        if not up_phase and fr < f1 - 4:
            pov.sfx(fr, foot_sfx, gain_db=-3.0)
        k += 1
    pov.key_cam(f1, p1, look1, roll_deg=0.0)


def build_all(width=1280, height=720, samples=12):
    scene = reset_kamui_scene(width=width, height=height, samples=samples)
    set_lighting = setup_dynamic_sky_and_sun(scene)
    vm = VanillaMaterials()

    camp = build_night_camp_set(vm, ox=120.0, oy=0.0)
    desk = build_desk_portal_set(vm, ox=240.0, oy=0.0)
    vil = build_sunny_village_set(vm)

    pov = FirstPersonPOV(scene)

    # Spawn Rigid Classic Mine-imator Cast
    jj = KamuiActor('JJ', os.path.join(SKINS_DIR, 'jj.png'), slim=False)
    mikey = KamuiActor('Mikey', os.path.join(SKINS_DIR, 'mikey.png'), slim=False)
    sister = KamuiActor('Sister', os.path.join(SKINS_DIR, 'jj_sister.png'), slim=True)
    zombie = KamuiActor('Zombie', _make_zombie_skin(), slim=False)

    # 3D Golden Apple held by JJ in Shots 21-24 (fresh twist on ref #21-#24!)
    gapple = make_voxel_item('JJ_GoldenApple', 'golden_apple', pixel_size=0.024, depth=0.035, emission=0.35, parent=jj.arm_r)
    gapple.location = (0.0, -0.14, -0.58)
    gapple.rotation_euler = (math.radians(75), 0.0, 0.0)
    set_vis(gapple, 1, False)

    # Park off-stage characters initially
    sister.place(1, (0.0, 14.8, 0.22), yaw_deg=0.0, hold_prev=False)
    sister.pose(1)

    voice_events = []
    def vox(frame, char, tag):
        voice_events.append({'t': round((frame - 1) / float(FPS), 3), 'char': char, 'tag': tag})

    ox_c = camp['ox']
    ox_d = desk['ox']
    tnt = camp['tnt']
    boom = camp['boom_sphere']
    melon = vil['melon']
    door_l = vil['door_l']
    door_r = vil['door_r']

    # ==================================================================
    # ACT 1: COLD OPEN — NIGHT EXPLORER CAMP AMBUSH (0:00 - 0:11, Shots 1-6)
    # Ref #01-#06: Tent left, JJ spotting mob -> pan to mob -> Mikey bolts -> POV draws sword -> Explosion -> Black!
    # ==================================================================
    # S1 (0:00.0 - 0:02.2, ref #01): Tent on left, glowing campfire, JJ backing away alert!
    f0, f1 = pov.add_shot(2.2, hud=True, item='diamond_sword', hearts=10)
    set_lighting(f0, 'night')
    pov.set_hands(f0, 'hidden')
    pov._set_vis(pov.sword, f0, False)
    pov.key_cam(f0, (ox_c - 0.8, -0.6, 1.62), (ox_c - 1.3, 4.8, 1.30), hold_prev=True)
    pov.key_cam(f1, (ox_c - 0.6, -0.4, 1.62), (ox_c - 0.4, 5.0, 1.32))
    jj.place(f0, (ox_c - 0.3, 5.0, 0.0), yaw_deg=72.0)
    jj.pose(f0, head=(-4, 0, -24), arm_r=(-35, 0, 8), arm_l=(-28, 0, -8))
    jj.place(f1, (ox_c - 0.5, 4.7, 0.0), yaw_deg=82.0, hold_prev=False)
    jj.pose(f1, head=(-6, 0, -18), arm_r=(-55, 0, 12), arm_l=(-45, 0, -12))
    mikey.place(f0, (ox_c - 5.5, 2.5, 0.0), yaw_deg=90.0)
    zombie.place(f0, (ox_c + 2.8, 6.2, 0.0), yaw_deg=-25.0)
    zombie.pose(f0, arm_r=(-88, 0, 0), arm_l=(-88, 0, 0))
    key_loc_rot(tnt, f0, (ox_c + 2.65, 5.65, 1.35), (0, 0, -25))
    pov.sfx(f0 + 4, 'fire', gain_db=-4.0)
    vox(f0 + 18, 'jj', 'huh_alert')

    # S2 (0:02.2 - 0:04.2, ref #02): Quick whip-pan right to TNT-carrying Zombie lumbering out of trees!
    f0, f1 = pov.add_shot(2.0, hud=True, item='diamond_sword', hearts=10)
    pov.key_cam(f0, (ox_c - 0.6, -0.4, 1.62), (ox_c + 2.5, 5.8, 1.25))
    pov.key_cam(f1, (ox_c - 0.5, -0.3, 1.62), (ox_c + 1.9, 4.8, 1.22))
    zombie.walk(f0, f1, (ox_c + 2.6, 5.9, 0.0), (ox_c + 1.8, 4.6, 0.0), run=False)
    # Keep zombie arms raised holding primed TNT!
    for fr in range(f0, f1 + 1, 10):
        u = (fr - f0) / float(max(1, f1 - f0))
        zx = ox_c + 2.6 + (1.8 - 2.6) * u
        zy = 5.9 + (4.6 - 5.9) * u
        zombie.pose(fr, head=(4, 0, 0), arm_r=(-85, 0, 0), arm_l=(-85, 0, 0),
                    leg_r=(28 if (fr // 10) % 2 == 0 else -28, 0, 0),
                    leg_l=(-28 if (fr // 10) % 2 == 0 else 28, 0, 0))
        key_loc_rot(tnt, fr, (zx - 0.18, zy - 0.52, 1.36), (0, 0, -20))
    pov.sfx(f0 + 6, 'zombie_groan', gain_db=0.0)
    pov.sfx(f0 + 28, 'tnt_fuse', gain_db=-1.0)

    # S3 (0:04.2 - 0:06.2, ref #03): Pan left — Mikey panics & sprints right past the tent!
    f0, f1 = pov.add_shot(2.0, hud=True, item='diamond_sword', hearts=10)
    pov.key_cam(f0, (ox_c - 0.5, -0.3, 1.62), (ox_c - 3.2, 3.2, 1.25))
    pov.key_cam(f1, (ox_c - 0.5, -0.3, 1.62), (ox_c - 2.2, 2.5, 1.28))
    mikey.walk(f0, f1, (ox_c - 3.6, 3.8, 0.0), (ox_c - 2.8, 0.6, 0.0), run=True)
    vox(f0 + 10, 'mikey', 'panic_run')
    pov.sfx(f0 + 8, 'step_grass', gain_db=-2.0)
    pov.sfx(f0 + 24, 'step_grass', gain_db=-2.0)

    # S4 (0:06.2 - 0:08.2, ref #04): POV draws 3D Diamond Sword in right hand & steps forward!
    f0, f1 = pov.add_shot(2.0, hud=True, item='diamond_sword', hearts=10)
    pov.set_hands(f0, 'sword_ready')
    pov._set_vis(pov.sword, f0, True)
    pov.sfx(f0 + 2, 'pop', gain_db=-2.0)
    pov_walk_bob(pov, f0, f1, (ox_c - 0.5, -0.2, 1.62), (ox_c + 0.1, 1.2, 1.62),
                 (ox_c + 0.8, 4.4, 1.25), (ox_c + 1.1, 4.0, 1.22), foot_sfx='step_grass')
    jj.place(f0, (ox_c - 0.5, 4.5, 0.0), yaw_deg=yaw_to((ox_c - 0.5, 4.5), (ox_c + 1.4, 4.0)))
    jj.pose(f0, arm_r=(-70, 0, 0), arm_l=(-40, 0, 0))
    zombie.place(f0, (ox_c + 1.5, 4.2, 0.0), yaw_deg=yaw_to((ox_c + 1.5, 4.2), (ox_c + 0.1, 1.2)))
    zombie.pose(f0, arm_r=(-90, 0, 0), arm_l=(-90, 0, 0))
    key_loc_rot(tnt, f0, (ox_c + 1.25, 3.68, 1.38), (0, 0, -15), scale=(1.0, 1.0, 1.0))
    key_loc_rot(tnt, f1, (ox_c + 1.15, 3.50, 1.42), (0, 0, -15), scale=(1.22, 1.22, 1.22))

    # S5 (0:08.2 - 0:09.8, ref #05): POV swings sword -> giant white TNT explosion sphere fills screen!
    f0, f1 = pov.add_shot(1.6, hud=True, item='diamond_sword', hearts=8)
    pov.set_hands(f0 + 8, 'sword_swing')
    pov.sfx(f0 + 4, 'sweep', gain_db=0.0)
    pov.key_cam(f0, (ox_c + 0.1, 1.2, 1.62), (ox_c + 1.1, 3.7, 1.22))
    pov.key_cam(f0 + 18, (ox_c + 0.2, 1.4, 1.60), (ox_c + 1.0, 3.5, 1.25), roll_deg=-6.0)
    pov.key_cam(f1, (ox_c - 0.1, 0.7, 1.72), (ox_c + 1.0, 3.5, 1.40), roll_deg=9.0)
    set_vis(boom, f0 + 16, True)
    key_loc_rot(boom, f0 + 16, (ox_c + 1.0, 3.4, 1.2), scale=(0.4, 0.4, 0.4), hold_prev=True)
    key_loc_rot(boom, f1 - 4, (ox_c + 0.6, 2.5, 1.4), scale=(3.6, 3.6, 3.6))
    set_lighting(f1 - 6, 'night', flash_white=True)
    pov.sfx(f0 + 16, 'explode', gain_db=2.0)

    # S6 (0:09.8 - 0:11.2, ref #06): Dramatic black screen beat!
    f0, f1 = pov.add_shot(1.4, hud=False)
    set_vis(boom, f0, False)
    pov._set_vis(pov.sword, f0, False)
    pov.set_hands(f0, 'hidden')
    set_lighting(f0, 'black')
    pov.key_cam(f0, (ox_d, -4.0, 1.5), (ox_d, -3.0, 1.5), hold_prev=True)
    pov.key_cam(f1, (ox_d, -4.0, 1.5), (ox_d, -3.0, 1.5))

    # ==================================================================
    # ACT 2: REAL-WORLD DESK MONITOR -> VORTEX PORTAL (0:11.2 - 0:21.4, Shots 7-11)
    # Ref #07-#11: "A few hours earlier..." Pull back from PC monitor -> Vortex Portal -> Sucked in -> White flash!
    # ==================================================================
    # S7 & S8 (0:11.2 - 0:15.4, ref #07-#08): Smooth pull-back from PC monitor playing Maizen video
    f0, f1 = pov.add_shot(4.2, hud=False, caption='A few hours earlier...')
    set_lighting(f0, 'room')
    set_vis(desk['vid_scr'], f0, True)
    set_vis(desk['vor_scr'], f0, False)
    pov.key_cam(f0, (ox_d, -0.05, 1.52), (ox_d, 1.00, 1.50), fov_deg=60.0, hold_prev=True)
    pov.key_cam(f1, (ox_d, -0.82, 1.48), (ox_d, 1.00, 1.46), fov_deg=64.0)
    pov.sfx(f0 + 12, 'click', gain_db=-4.0)

    # S9 (0:15.4 - 0:17.4, ref #09): Slight curious lean toward monitor
    f0, f1 = pov.add_shot(2.0, hud=False)
    pov.key_cam(f0, (ox_d, -0.82, 1.48), (ox_d, 1.00, 1.46), fov_deg=64.0)
    pov.key_cam(f1, (ox_d, -0.68, 1.48), (ox_d, 1.00, 1.48), fov_deg=64.0)

    # S10 (0:17.4 - 0:19.8, ref #10): Monitor screen suddenly turns into swirling Portal Vortex & sucks POV in!
    f0, f1 = pov.add_shot(2.4, hud=False)
    set_vis(desk['vid_scr'], f0, False)
    set_vis(desk['vor_scr'], f0, True)
    pov.sfx(f0, 'portal_trigger', gain_db=0.0)
    pov.key_cam(f0, (ox_d, -0.68, 1.48), (ox_d, 1.00, 1.50), fov_deg=64.0)
    pov.key_cam(f0 + 45, (ox_d, -0.55, 1.49), (ox_d, 1.00, 1.50), roll_deg=-4.0, fov_deg=70.0)
    pov.key_cam(f1, (ox_d, 0.86, 1.52), (ox_d, 1.05, 1.52), roll_deg=16.0, fov_deg=86.0)
    vox(f0 + 28, 'jj', 'whoa_sucked')

    # S11 (0:19.8 - 0:21.2, ref #11): Pure blinding white teleportation flash!
    f0, f1 = pov.add_shot(1.4, hud=False)
    set_lighting(f0, 'day', flash_white=True)
    pov.key_cam(f0, (0.0, 0.2, 1.62), (0.0, 3.0, 0.2), fov_deg=68.0, hold_prev=True)
    pov.key_cam(f1, (0.0, 0.2, 1.62), (0.0, 3.0, 0.2), fov_deg=68.0)
    pov.sfx(f0 + 4, 'levelup', gain_db=-2.0)

    # ==================================================================
    # ACT 3: WAKING UP IN SUNNY MAIZEN VILLAGE + FLYING MELON KNOCKDOWN (0:21.2 - 0:40.2, Shots 12-20)
    # Ref #12-#20: Look down at dirt path + both white hands -> JJ approaches -> pan right to Mikey ->
    #              Flying block hits face -> Tumble onto back seeing legs -> Mikey leans huge over camera & pulls up!
    # ==================================================================
    # S12 (0:21.2 - 0:23.6, ref #12): Looking down at golden dirt path, lifting both blocky white hands!
    f0, f1 = pov.add_shot(2.4, hud=True, item=None, hearts=10)
    set_lighting(f0, 'day', flash_white=False)
    pov.set_hands(f0, 'both_idle')
    pov.set_hands(f0 + 22, 'inspect')
    pov.set_hands(f1, 'inspect')
    pov.key_cam(f0, (0.0, 0.2, 1.58), (0.0, 2.3, 0.05), fov_deg=68.0, hold_prev=True)
    pov.key_cam(f0 + 45, (0.0, 0.2, 1.62), (-0.12, 2.4, 0.12), roll_deg=-2.0, fov_deg=68.0)
    pov.key_cam(f1, (0.0, 0.2, 1.62), (0.08, 2.5, 0.18), roll_deg=1.5, fov_deg=68.0)
    # Stage JJ & Mikey in sunny village square
    jj.place(f0, (-0.35, 3.6, 0.0), yaw_deg=yaw_to((-0.35, 3.6), (0.0, 0.2)))
    jj.pose(f0)
    mikey.place(f0, (2.65, 3.1, 0.0), yaw_deg=yaw_to((2.65, 3.1), (0.0, 0.2)))
    mikey.pose(f0)
    zombie.place(f0, (120.0, 20.0, -10.0), yaw_deg=0.0)  # park zombie off-stage

    # S13 (0:23.6 - 0:25.8, ref #13): Tilt up — JJ in red hoodie walks closer looking curious!
    f0, f1 = pov.add_shot(2.2, hud=True, item=None, hearts=10)
    pov.set_hands(f0 + 14, 'both_idle')
    pov.key_cam(f0, (0.0, 0.2, 1.62), (0.0, 2.8, 0.35))
    pov.key_cam(f0 + 30, (0.0, 0.2, 1.62), (-0.25, 2.8, 1.38))
    pov.key_cam(f1, (0.0, 0.2, 1.62), (-0.22, 2.5, 1.40))
    jj.walk(f0, f0 + 45, (-0.35, 3.6, 0.0), (-0.25, 2.45, 0.0), run=False)
    jj.pose(f0 + 55, head=(6, 0, -8), arm_r=(-25, 0, 6), arm_l=(-12, 0, -6))
    jj.pose(f1, head=(4, 0, 5), arm_r=(-35, 0, 8), arm_l=(-15, 0, -6))
    vox(f0 + 24, 'jj', 'curious_hey')

    # S14 (0:25.8 - 0:28.0, ref #14): Pan right to Mikey waving enthusiastically beside the Hay Bales!
    f0, f1 = pov.add_shot(2.2, hud=True, item=None, hearts=10)
    pov.key_cam(f0, (0.0, 0.2, 1.62), (-0.22, 2.5, 1.40))
    pov.key_cam(f0 + 28, (0.0, 0.2, 1.62), (2.45, 3.0, 1.35))
    pov.key_cam(f1, (0.0, 0.2, 1.62), (2.35, 2.9, 1.36))
    mikey.place(f0, (2.45, 3.0, 0.0), yaw_deg=yaw_to((2.45, 3.0), (0.0, 0.2)))
    # Mikey energetic high wave!
    for k, fr in enumerate(range(f0, f1 + 1, 12)):
        w_ang = -145 if (k % 2 == 0) else -115
        z_ang = -18 if (k % 2 == 0) else 8
        mikey.pose(fr, head=(-5, 0, 4 if k % 2 == 0 else -4), arm_r=(w_ang, 0, z_ang), arm_l=(-18, 0, -8), dz=0.03 if k % 2 == 0 else 0.0)
    vox(f0 + 16, 'mikey', 'happy_wave')

    # S15 (0:28.0 - 0:29.8, ref #15): Mikey accidentally tosses a giant Melon block right at POV's face!
    f0, f1 = pov.add_shot(1.8, hud=True, item=None, hearts=10)
    mikey.pose(f0, arm_r=(-130, 0, 0), arm_l=(-130, 0, 0))
    mikey.pose(f0 + 14, body=(-8, 0, 0), arm_r=(-55, 0, 0), arm_l=(-55, 0, 0))
    key_loc_rot(melon, f0, (2.1, 2.6, 1.55), (0, 0, 0), hold_prev=True)
    key_loc_rot(melon, f1 - 2, (0.06, 0.62, 1.58), (48, 35, 62))
    key_loc_rot(melon, f1 + 2, (0.0, 0.0, -10.0), (0, 0, 0))
    pov.key_cam(f0, (0.0, 0.2, 1.62), (2.1, 2.8, 1.40))
    pov.key_cam(f1, (0.0, 0.2, 1.62), (0.4, 1.5, 1.58))
    pov.sfx(f0 + 10, 'sweep', gain_db=-2.0)
    pov.sfx(f1 - 3, 'slime_bonk', gain_db=2.0)

    # S16 & S17 (0:29.8 - 0:34.0, ref #16-#17): BONK! Hearts drop 10->9, POV tumbles backward onto dirt path seeing own legs!
    f0, f1 = pov.add_shot(4.2, hud=True, item=None, hearts=9)
    pov.set_hands(f0, 'brace_fall')
    pov._set_vis_tree(pov.body_down, f0 + 38, True)
    pov.key_cam(f0, (0.0, 0.2, 1.62), (0.0, 5.0, 2.4), roll_deg=8.0)
    pov.key_cam(f0 + 26, (0.0, -0.35, 0.85), (0.0, 4.5, 3.2), roll_deg=-10.0)
    # Ref #16 (0:30.8): mid-fall seeing house ahead + both white arms up!
    pov.key_cam(f0 + 52, (0.0, -0.75, 0.34), (0.0, 6.0, 1.8), roll_deg=3.0)
    # Ref #17 (0:32.8): flat on ground looking down along dirt path & own legs/arms!
    pov.key_cam(f0 + 95, (0.0, -0.85, 0.28), (0.0, 1.6, 0.18), roll_deg=0.0)
    pov.key_cam(f1, (0.0, -0.85, 0.28), (0.0, 1.6, 0.22), roll_deg=0.0)
    pov.sfx(f0 + 36, 'fall_thud', gain_db=1.0)
    vox(f0 + 42, 'mikey', 'oops_gasp')

    # S18, S19, S20 (0:34.0 - 0:40.0, ref #18-#20): Mikey runs up & leans HUGE right over the camera lens, then pulls POV up!
    f0, f1 = pov.add_shot(6.0, hud=True, item=None, hearts=9)
    pov.set_hands(f0, 'hidden')
    pov._set_vis_tree(pov.body_down, f0 + 18, False)
    # Mikey leans right over camera at (0.0, -0.05) facing -Y (yaw=0) bending forward (body=(-36,0,0), head=(28,0,0))!
    mikey.place(f0, (0.38, 0.15, 0.0), yaw_deg=-25.0)
    mikey.pose(f0, head=(26, 0, 0), body=(-32, 0, 0), arm_r=(-75, 0, 10), arm_l=(-75, 0, -10))
    mikey.place(f0 + 48, (0.0, 0.05, 0.0), yaw_deg=0.0, hold_prev=False)
    mikey.pose(f0 + 48, head=(32, 0, 0), body=(-38, 0, 0), arm_r=(-82, 0, 14), arm_l=(-82, 0, -14))
    mikey.pose(f0 + 115, head=(28, 0, 4), body=(-35, 0, 0), arm_r=(-92, 0, 10), arm_l=(-92, 0, -10))
    # Ref #18 (tilted angle as Mikey steps in) -> Ref #19-#20 (Mikey's big cute green turtle face centered over us!) -> pull up!
    pov.key_cam(f0, (0.0, -0.85, 0.28), (0.32, 0.12, 1.05), roll_deg=-18.0)
    pov.key_cam(f0 + 50, (0.0, -0.72, 0.42), (0.0, 0.02, 1.08), roll_deg=0.0)
    pov.key_cam(f0 + 115, (0.0, -0.70, 0.45), (0.0, 0.02, 1.10), roll_deg=0.0)
    # Pull POV back up to standing height z=1.62!
    pov.key_cam(f1, (0.0, -0.55, 1.62), (0.0, 3.2, 1.35), roll_deg=0.0)
    mikey.place(f1, (0.72, 2.75, 0.0), yaw_deg=yaw_to((0.72, 2.75), (0.0, -0.55)), hold_prev=False)
    mikey.pose(f1, head=(-4, 0, 0), arm_r=(-25, 0, 6), arm_l=(-25, 0, -6))
    pov.set_hands(f1 - 20, 'both_idle')
    vox(f0 + 55, 'mikey', 'hehe_sorry')
    pov.sfx(f0 + 125, 'pop', gain_db=-2.0)

    # ==================================================================
    # ACT 4: GOLDEN APPLE HEAL + SPEECH BUBBLES + VILLAGE PAN (0:40.0 - 0:55.4, Shots 21-28)
    # Ref #21-#28: JJ holds glowing item -> "Mikey" & "JJ" speech bubbles -> Pan fountain left & cottages right -> Follow!
    # ==================================================================
    # S21 (0:40.0 - 0:42.0, ref #21): JJ steps forward holding glowing 3D Golden Apple -> heals POV 9->10 hearts!
    f0, f1 = pov.add_shot(2.0, hud=True, item=None, hearts=10)
    pov.set_hands(f0, 'hidden')
    set_vis(gapple, f0, True)
    jj.place(f0, (-0.55, 2.65, 0.0), yaw_deg=yaw_to((-0.55, 2.65), (0.0, -0.55)))
    jj.pose(f0, head=(4, 0, -6), arm_r=(-78, 0, -12), arm_l=(-20, 0, -5))
    jj.pose(f1, head=(-2, 0, 4), arm_r=(-85, 0, -8), arm_l=(-25, 0, -5))
    mikey.place(f0, (0.78, 2.85, 0.0), yaw_deg=yaw_to((0.78, 2.85), (0.0, -0.55)))
    mikey.pose(f0)
    pov.key_cam(f0, (0.0, -0.55, 1.62), (-0.35, 2.65, 1.32))
    pov.key_cam(f1, (0.0, -0.55, 1.62), (-0.10, 2.75, 1.34))
    pov.sfx(f0 + 18, 'eat', gain_db=-1.0)
    pov.sfx(f0 + 42, 'orb_ding', gain_db=-2.0)

    # S22 (0:42.0 - 0:44.2, ref #22): Mikey points to himself with crisp comic speech bubble "Mikey"!
    f0, f1 = pov.add_shot(2.2, hud=True, item=None, hearts=10)
    pov.key_cam(f0, (0.0, -0.55, 1.62), (0.18, 2.75, 1.35))
    pov.key_cam(f1, (0.0, -0.55, 1.62), (0.18, 2.75, 1.35))
    mikey.pose(f0 + 10, head=(-6, 0, -5), arm_r=(-118, 0, -15), arm_l=(-30, 0, -10), dz=0.04)
    mikey.pose(f1, head=(0, 0, 0), arm_r=(-45, 0, 5), arm_l=(-18, 0, -6), dz=0.0)
    pov.bubble(f0 + 6, f1 - 4, 'Mikey', screen_xy=(0.72, 0.22))
    pov.sfx(f0 + 6, 'pop', gain_db=-3.0)
    vox(f0 + 8, 'mikey', 'intro_mikey')

    # S23 & S24 (0:44.2 - 0:48.0, ref #23-#24): JJ waves with speech bubble "JJ" & puts Golden Apple away
    f0, f1 = pov.add_shot(3.8, hud=True, item=None, hearts=10)
    pov.key_cam(f0, (0.0, -0.55, 1.62), (0.08, 2.75, 1.35))
    pov.key_cam(f1, (0.0, -0.55, 1.62), (-0.15, 2.75, 1.36))
    jj.pose(f0 + 12, head=(-5, 0, 6), arm_r=(-72, 0, -8), arm_l=(-125, 0, 14), dz=0.03)
    jj.pose(f0 + 95, head=(0, 0, -4), arm_r=(-82, 0, -10), arm_l=(-20, 0, -6), dz=0.0)
    jj.pose(f1, head=(0, 0, 0), arm_r=(-18, 0, 5), arm_l=(-18, 0, -5))
    set_vis(gapple, f1 - 12, False)
    pov.bubble(f0 + 8, f0 + 98, 'JJ', screen_xy=(0.28, 0.22))
    pov.sfx(f0 + 8, 'pop', gain_db=-3.0)
    vox(f0 + 10, 'jj', 'intro_jj')

    # S25 & S26 (0:48.0 - 0:52.2, ref #25-#26): Amazed POV look-around: pan left to Cobblestone Water Fountain -> pan right to Library!
    f0, f1 = pov.add_shot(4.2, hud=True, item=None, hearts=10)
    pov.key_cam(f0, (0.0, -0.55, 1.62), (-0.15, 2.75, 1.36))
    pov.key_cam(f0 + 55, (0.0, -0.55, 1.62), (-7.0, 3.5, 1.65))   # Ref #25: Water Fountain!
    pov.key_cam(f0 + 105, (0.0, -0.55, 1.62), (-7.0, 3.5, 1.70))
    pov.key_cam(f0 + 185, (0.0, -0.55, 1.62), (10.5, 5.8, 1.85))  # Ref #26: East Library & Hay!
    pov.key_cam(f1, (0.0, -0.55, 1.62), (0.2, 3.5, 1.40))
    pov.sfx(f0 + 45, 'water_splash', gain_db=-5.0)

    # S27 & S28 (0:52.2 - 0:56.0, ref #27-#28): JJ & Mikey beckon POV ("Come inside!") & jog toward their house!
    f0, f1 = pov.add_shot(3.8, hud=True, item=None, hearts=10)
    pov.key_cam(f0, (0.0, -0.55, 1.62), (0.15, 3.2, 1.38))
    pov.key_cam(f1, (0.0, 1.2, 1.62), (0.0, 9.5, 1.65))
    jj.pose(f0 + 10, head=(-4, 0, 0), arm_r=(-130, 0, 0), arm_l=(-20, 0, 0))
    mikey.pose(f0 + 14, head=(-6, 0, 0), arm_r=(-135, 0, -10), arm_l=(-135, 0, 10), dz=0.05)
    pov.bubble(f0 + 8, f0 + 82, 'Follow us!', screen_xy=(0.52, 0.20))
    vox(f0 + 12, 'jj', 'follow_us')
    jj.walk(f0 + 75, f1, (-0.55, 2.8, 0.0), (-0.45, 9.6, 0.22), run=True)
    mikey.walk(f0 + 82, f1, (0.75, 2.9, 0.0), (0.45, 9.4, 0.22), run=True)

    # ==================================================================
    # ACT 5: WALKING UP STEPS THROUGH DOUBLE DOORS + SISTER COMPASS QUEST (0:56.0 - 1:08.0, Shots 29-34)
    # Ref #29-#32 + 1:25: Walk up cobblestone steps -> Double oak doors swing open -> Inside cozy house ->
    #                     Meet JJ's Sister -> Receive 3D Enchanted Compass into POV hand & Hotbar!
    # ==================================================================
    # S29 & S30 (0:56.0 - 1:00.4, ref #29-#30): POV walks up steps with 60fps step-bob as Double Oak Doors swing wide open!
    f0, f1 = pov.add_shot(4.4, hud=True, item=None, hearts=10)
    pov.set_hands(f0, 'both_idle')
    pov_walk_bob(pov, f0, f1, (0.0, 1.4, 1.62), (0.0, 10.6, 1.84),
                 (0.0, 10.4, 1.75), (0.0, 14.8, 1.65), step_frames=16, foot_sfx='step_stone')
    # Swing Double Oak Doors open inward (+Y): door_l (-Z rot = -92 deg), door_r (+Z rot = +92 deg)
    key_loc_rot(door_l, f0 + 35, (-1.0, 10.38, 0.22), (0, 0, 0), hold_prev=True)
    key_loc_rot(door_l, f0 + 75, (-1.0, 10.38, 0.22), (0, 0, -94))
    key_loc_rot(door_r, f0 + 35, (1.0, 10.38, 0.22), (0, 0, 0), hold_prev=True)
    key_loc_rot(door_r, f0 + 75, (1.0, 10.38, 0.22), (0, 0, 94))
    pov.sfx(f0 + 38, 'door_open', gain_db=0.0)
    jj.walk(f0, f0 + 95, (-0.45, 9.6, 0.22), (-1.15, 13.6, 0.22), run=False)
    mikey.walk(f0, f0 + 105, (0.45, 9.4, 0.22), (1.05, 14.0, 0.22), run=True)

    # S31 & S32 (1:00.4 - 1:04.2, ref #31-#32): Inside cozy sunlit house — JJ gestures to JJ's Sister while Mikey jumps!
    f0, f1 = pov.add_shot(3.8, hud=True, item=None, hearts=10)
    pov_walk_bob(pov, f0, f0 + 70, (0.0, 10.6, 1.84), (0.0, 11.9, 1.84),
                 (0.0, 14.8, 1.62), (0.0, 14.8, 1.60), step_frames=18, foot_sfx='step_wood')
    pov.key_cam(f1, (0.0, 11.9, 1.84), (0.0, 14.6, 1.58))
    jj.place(f0, (-1.15, 13.6, 0.22), yaw_deg=yaw_to((-1.15, 13.6), (0.0, 11.9)))
    jj.pose(f0 + 35, head=(-3, 0, -14), arm_r=(-20, 0, 5), arm_l=(-88, 0, 22))
    sister.place(f0, (0.05, 14.6, 0.22), yaw_deg=yaw_to((0.05, 14.6), (0.0, 11.9)))
    sister.pose(f0 + 25, head=(-4, 0, 0), arm_r=(-125, 0, -12), arm_l=(-20, 0, -6))
    # Mikey happy jump inside house (exact ref #31 energy!)
    for k, fr in enumerate(range(f0, f1, 18)):
        up = (k % 2 == 1)
        mikey.place(fr, (1.15, 14.0, 0.22 + (0.28 if up else 0.0)), yaw_deg=yaw_to((1.15, 14.0), (0.0, 11.9)), hold_prev=False)
        mikey.pose(fr, arm_r=(-145 if up else -35, 0, -12), arm_l=(-145 if up else -35, 0, 12))
    vox(f0 + 25, 'sister', 'welcome_hi')

    # S33 & S34 (1:04.2 - 1:08.2, ref Overview #06-#07): Sister hands over Enchanted Portal Compass -> POV holds 3D Compass & waves!
    f0, f1 = pov.add_shot(4.0, hud=True, item='compass_00', hearts=10)
    sister.walk(f0, f0 + 48, (0.05, 14.6, 0.22), (0.02, 13.85, 0.22), run=False)
    sister.pose(f0 + 56, head=(-2, 0, 0), arm_r=(-82, 0, 8), arm_l=(-82, 0, -8))
    pov.set_hands(f0 + 52, 'compass_wave')
    pov._set_vis(pov.compass, f0 + 52, True)
    pov.sfx(f0 + 52, 'pop', gain_db=0.0)
    pov.sfx(f0 + 62, 'orb_ding', gain_db=0.0)
    pov.bubble(f0 + 48, f1 - 12, 'Portal Compass!', screen_xy=(0.50, 0.18))
    # POV waves right hand in excitement while holding 3D Compass in left hand!
    for k, fr in enumerate(range(f0 + 70, f1 + 1, 14)):
        pov.hand_r.rotation_euler = (math.radians(22), math.radians(14), math.radians(-24 if k % 2 == 0 else 8))
        pov.hand_r.keyframe_insert('rotation_euler', frame=fr)
    pov.key_cam(f0, (0.0, 11.4, 1.84), (0.02, 13.9, 1.50))
    pov.key_cam(f1, (0.0, 11.4, 1.84), (0.02, 13.9, 1.52))
    jj.place(f0 + 50, (-1.05, 14.0, 0.22), yaw_deg=yaw_to((-1.05, 14.0), (0.0, 11.4)), hold_prev=False)
    jj.pose(f0 + 70, head=(-4, 0, -8), arm_r=(-135, 0, -10), arm_l=(-135, 0, 10))
    mikey.place(f0 + 50, (1.05, 14.0, 0.22), yaw_deg=yaw_to((1.05, 14.0), (0.0, 11.4)), hold_prev=False)
    mikey.pose(f0 + 70, head=(-4, 0, 8), arm_r=(-140, 0, -12), arm_l=(-140, 0, 12))
    vox(f0 + 72, 'mikey', 'woohoo_quest')

    total_frames = pov.cur_frame - 1
    scene.frame_start = 1
    scene.frame_end = total_frames

    meta = {
        'fps': FPS,
        'total_frames': total_frames,
        'duration_sec': round(total_frames / float(FPS), 3),
        'shots': pov.shots,
        'hud_state': pov.hud_state,
        'bubbles': pov.bubbles,
        'sfx_events': pov.sfx_events,
        'voice_events': voice_events,
    }
    meta_path = os.path.join(RENDER_DIR, 'ep11_pov_meta.json')
    with open(meta_path, 'w', encoding='utf-8') as f:
        json.dump(meta, f, indent=2)
    print(f'[ep11_pov] Built 34 shots, {total_frames} frames ({meta["duration_sec"]}s @ {FPS}fps) -> {meta_path}')
    return scene, meta


def render_stills(scene, meta):
    """Renders 8 key verification stills across all acts in ~5 seconds."""
    scene.render.image_settings.file_format = 'PNG'
    shots_by_idx = {s['idx']: s for s in meta['shots']}
    # Map shot index + offset -> diagnostic filename matching Kamui reference frames!
    key_shots = [
        (1,  0.50, '01_ref01_camp_tent_jj.png'),
        (4,  0.55, '02_ref04_pov_sword_zombie.png'),
        (7,  0.75, '03_ref08_desk_monitor.png'),
        (9,  0.45, '04_ref10_vortex_portal.png'),
        (11, 0.65, '05_ref12_wake_hands_path.png'),
        (15, 0.78, '06_ref17_knockdown_legs.png'),
        (16, 0.42, '07_ref19_mikey_lean_over.png'),
        (18, 0.50, '08_ref22_jj_mikey_apple.png'),
        (22, 0.72, '09_ref30_open_doors_walkin.png'),
        (24, 0.75, '10_ref33_sister_compass_pov.png'),
    ]
    for s_idx, frac, fname in key_shots:
        sh = shots_by_idx[s_idx]
        fr = int(round(sh['f0'] + (sh['f1'] - sh['f0']) * frac))
        scene.frame_set(fr)
        out_p = os.path.join(STILLS_DIR, fname)
        scene.render.filepath = out_p
        bpy.ops.render.render(write_still=True)
        print(f'  [still] shot {s_idx} frame {fr} -> {out_p}')


def render_full_frames(scene):
    frames_dir = os.path.join(RENDER_DIR, 'frames')
    os.makedirs(frames_dir, exist_ok=True)
    scene.render.image_settings.file_format = 'JPEG'
    scene.render.image_settings.quality = 96
    scene.render.use_overwrite = False
    scene.render.use_placeholder = True
    scene.render.filepath = os.path.join(frames_dir, '')
    print(f'[ep11_pov] Rendering crash-proof 60fps JPEG sequence -> {frames_dir} ...')
    bpy.ops.render.render(animation=True)
    print(f'[ep11_pov] DONE sequence -> {frames_dir}')


if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    if '--full' in argv:
        sc, mt = build_all(width=1280, height=720, samples=4)
        render_full_frames(sc)
    else:
        sc, mt = build_all(width=1280, height=720, samples=12)
        render_stills(sc, mt)
