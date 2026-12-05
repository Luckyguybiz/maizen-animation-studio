"""Act 6 (4:50 - 5:48, 34 shots @ 60 FPS): MOSAIC HELIPAD CRASH, UPSIDE-DOWN DIZZY JJ & WRENCH REPAIR!"""
import math
import os
import sys
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (
    load_engine, build_set_act6_mosaic_helipad,
    spawn_tiny_jj, spawn_giant_girl, spawn_obby_mikey,
    animate_helicopter, save_and_render_act,
)

be = load_engine()
from blender_engine.render_setup import reset_scene, MaterialLibrary
from blender_engine.world import make_comic_text
from blender_engine.rig import apply_key_ease
from blender_engine.anim import Director, anim_hide, anim_pop_in
from blender_engine.motion import ActorMotion


def _puff_smoke(smokes, f0, f1):
    for i, sm in enumerate(smokes):
        anim_hide(sm, f0, True)
        z0 = 1.9 + i * 0.45
        sm.location = (-0.6 + (i - 1) * 0.18, 1.0, z0)
        sm.scale = (0.45, 0.45, 0.45)
        sm.keyframe_insert('location', frame=f0)
        sm.keyframe_insert('scale', frame=f0)
        sm.location = (-0.6 + (i - 1) * 0.30, 1.1, z0 + 1.1)
        sm.scale = (0.95, 0.95, 0.95)
        sm.keyframe_insert('location', frame=f1)
        sm.keyframe_insert('scale', frame=f1)


def build_act6(width=1280, height=720, samples=6, render_video=True):
    FPS = 60
    scene = reset_scene(fps=FPS, width=width, height=height, samples=samples, motion_blur=False)
    mats = MaterialLibrary('ligabka-clean')
    props = build_set_act6_mosaic_helipad(mats)
    stage = props['stage']
    heli = props['heli']
    wrench = props['wrench']
    smokes = props['smokes']

    jj = spawn_tiny_jj(mats, 'TinyJJ', scale=0.72)
    mikey = spawn_obby_mikey(mats, 'Mikey', scale=0.88)
    giant = spawn_giant_girl(mats, 'GiantGirl', scale=2.85)
    stage.register_actor(jj, radius=0.30, height=1.90)
    stage.register_actor(mikey, radius=0.30, height=1.90)
    stage.register_actor(giant, radius=0.28, height=1.90)

    wrench.parent = jj.hand_r
    wrench.location = (0, -0.05, -0.15)
    wrench.rotation_euler = (math.radians(85), 0, 0)
    anim_hide(wrench, 1, False)
    for sm in smokes:
        anim_hide(sm, 1, False)

    d = Director(scene, fps=FPS)
    J = ActorMotion(jj, stage, d, fps=FPS)
    M = ActorMotion(mikey, stage, d, fps=FPS)
    G = ActorMotion(giant, stage, d, fps=FPS)

    txt_fix = make_comic_text(mats, 'FIX IT!!', (-0.6, 2.5, 2.2), size=0.52, color=(1.0, 0.88, 0.18), name='TxtFix')
    anim_hide(txt_fix, 1, False)

    J.place(1, (-0.8, 1.5, 0.48), yaw=165.0, hold_before=False)
    M.place(1, (-0.2, 0.8, 0.48), yaw=165.0, hold_before=False)
    G.park_offstage(1, loc=(22.0, -22.0, -5.0))

    # 1 (1.8s): Exact match to 6:30 (`step_40_shot_2.png`)! Red Helicopter comes in hot & skids onto Mosaic Sky Helipad!
    f0, f1 = d.add_shot(1.8, eye=(-5.6, -2.5, 2.25), look=(-0.6, 1.2, 1.15), fov=50.0, roll=4.0,
                        shake=0.34, shake_at=0.65, shake_dur=0.35, dof_fstop=3.8)
    stage.exempt_pair(jj, mikey, f0, f1)
    animate_helicopter(heli, f0, f1, (-0.6, -2.2, 2.4), (-0.6, 1.2, 0.0), yaw0=195.0, yaw1=168.0, pitch0=18.0, pitch1=4.0, roll0=-14.0, roll1=6.0, rotor_rps=2.2)
    J.sit_ride_cart(f0, f1, (-0.85, -1.85, 2.88), (-0.85, 1.55, 0.48), yaw=168.0)
    M.sit_ride_cart(f0, f1, (-0.25, -2.55, 2.88), (-0.25, 0.85, 0.48), yaw=168.0)
    d.sfx(f0 + d.sec(0.65), 'crash', -1); d.sfx(f0 + d.sec(0.80), 'clang', -2)

    # 2 (1.7s): Exact match to 6:45 (`step_147_shot_4.png`)! Inside red cockpit — JJ hangs UPSIDE-DOWN with dizzy swirl eyes & golden stars!
    f0, f1 = d.add_shot(1.7, eye=(-2.35, 2.15, 1.18), look=(-0.85, 1.55, 1.12), fov=38.0, roll=-5.0, dof_fstop=2.4)
    M.park_offstage(f0, loc=(-20.0, -22.0, -5.0))
    animate_helicopter(heli, f0, f1, (-0.6, 1.2, 0.0), (-0.6, 1.2, 0.0), yaw0=168.0, yaw1=168.0, roll0=6.0, roll1=6.0, rotor_rps=0.3)
    J.place(f0, (-0.85, 1.55, 1.65), yaw=95.0, roll=180.0)
    J.face_expr(f0, eye='dizzy', mouth='tongue_silly', fx='stars')
    jj.face.spin_dizzy_stars(f0, f1, turns=2.2)
    d.sfx(f0 + d.sec(0.15), 'dizzy', -2); d.sfx(f0 + d.sec(0.55), 'boing', -3)

    # 3 (1.6s): Outside cockpit — Mikey tumbles out onto the mosaic tiles with his head stuck in the tool crate!
    f0, f1 = d.add_shot(1.6, eye=(1.2, -1.4, 1.25), look=(2.6, 1.8, 0.75), fov=46.0, roll=3.0, dof_fstop=3.0)
    J.park_offstage(f0, loc=(-22.0, -22.0, -5.0))
    M.place(f0, (0.8, 1.2, 0.4), yaw=90.0)
    M.face_expr(f0, eye='dizzy', mouth='scream', fx='stars')
    M.knockback_tumble(f0, f1, land_pos=(2.2, 1.6, 0.0), end_yaw=90.0)
    d.sfx(f0 + d.sec(0.25), 'bonk', -2); d.sfx(f0 + d.sec(0.70), 'splat', -3)

    # 4 (1.6s): Puffs of dark grey smoke billow from the helicopter's rotor hub (`PFSHHH!!`)!
    f0, f1 = d.add_shot(1.6, eye=(-3.8, -1.8, 2.05), look=(-0.6, 1.2, 1.75), fov=46.0, dof_fstop=3.4)
    _puff_smoke(smokes, f0, f1)
    J.place(f0, (-2.0, 1.6, 0.0), yaw=-90.0)
    J.face_expr(f0, eye='panic_blue', mouth='gasp_o', fx='sweat')
    J.react_pop(f0, f1, 'shock', look_at=(-0.6, 1.2, 2.0))
    d.sfx(f0 + d.sec(0.15), 'lava_bubble', -2); d.sfx(f0 + d.sec(0.55), 'gasp', -2)

    # 5 (1.5s): Exact match to 7:09 (`step_22_shot_2.png`)! Tight close-up on JJ panicking beside the damaged red helicopter!
    f0, f1 = d.shot_closeup(1.5, (-2.0, 1.6, 0.0), actor_yaw=0.0, scale=0.72,
                            fill=0.46, yaw_off=10.0, fov=38.0, roll=-4.0, punch=0.09, punch_at=0.20, dof_fstop=2.2)
    J.place(f0, (-2.0, 1.6, 0.0), yaw=0.0)
    J.face_expr(f0, eye='panic_blue', mouth='scream', fx='sweat')
    J.panic_scream(f0, f1, arms_wide=False, flap_mouth=True)
    d.sfx(f0 + d.sec(0.16), 'scream', -2)

    # 6 (1.6s): Mikey rummages in `ToolCrate` & proudly pulls out the shiny 3D IRON WRENCH, tossing it to JJ!
    f0, f1 = d.add_shot(1.6, eye=(1.4, -0.8, 1.35), look=(2.6, 1.8, 0.95), fov=44.0, roll=3.0, dof_fstop=3.0)
    J.place(f0, (-1.6, 1.5, 0.0), yaw=90.0)
    M.place(f0, (2.4, 1.8, 0.0), yaw=-90.0)
    M.face_expr(f0, eye='stars', mouth='happy_open', fx='none')
    M.react_pop(f0, f1, 'point_excite', look_at=(-1.6, 1.5, 1.0))
    d.sfx(f0 + d.sec(0.20), 'clang', -2); d.sfx(f0 + d.sec(0.45), 'tada', -2)

    # 7 (1.7s): Exact match to 7:30 & 8:05 (`step_147_shot_5/6.png`)! JJ holds `IronWrench` & hammers the Red Helicopter!
    f0, f1 = d.add_shot(1.7, eye=(-2.9, -0.5, 1.25), look=(-1.2, 1.3, 0.95), fov=42.0, roll=-3.0,
                        shake=0.14, shake_at=0.55, shake_dur=0.20, dof_fstop=2.8)
    anim_hide(wrench, f0, True)
    _puff_smoke(smokes, f0, f1)
    J.place(f0, (-1.85, 1.35, 0.0), yaw=90.0)
    J.face_expr(f0, eye='normal', mouth='angry', fx='sweat')
    J.mine_swing(f0, f1, swings=3, look_at=(-0.8, 1.2, 1.2))
    anim_pop_in(txt_fix, f0 + d.sec(0.30), f1, loc=(-1.6, 0.8, 1.55), scale=0.46, cam_eye=(-2.9, -0.5, 1.25), fps=FPS)
    d.sfx(f0 + d.sec(0.45), 'clang', -1); d.sfx(f0 + d.sec(0.95), 'clang', -1)

    # 8 (1.5s): Tight close-up on JJ sweating & swinging the 3D Iron Wrench (exact `8:05` `step_147_shot_6.png` framing!)!
    f0, f1 = d.shot_closeup(1.5, (-1.85, 1.35, 0.0), actor_yaw=75.0, scale=0.72,
                            fill=0.45, yaw_off=-22.0, fov=38.0, roll=3.0, dof_fstop=2.2)
    J.place(f0, (-1.85, 1.35, 0.0), yaw=75.0)
    J.face_expr(f0, eye='panic_blue', mouth='sad', fx='sweat')
    J.mine_swing(f0, f1, swings=2, look_at=(-0.6, 1.2, 1.1))
    d.sfx(f0 + d.sec(0.40), 'clang', -2)

    # 9 (1.7s): SLAPSTICK HELPER! Mikey climbs into cockpit "to help" & presses the big horn/rotor button!
    f0, f1 = d.add_shot(1.7, eye=(1.8, 2.8, 1.35), look=(-0.3, 1.1, 1.05), fov=44.0, roll=-4.0, dof_fstop=2.8)
    M.place(f0, (-0.25, 0.85, 0.48), yaw=168.0)
    M.face_expr(f0, eye='stars', mouth='tongue_silly', fx='none')
    M.mine_swing(f0, f1, swings=2, look_at=(-0.4, 2.0, 1.1))
    d.sfx(f0 + d.sec(0.45), 'random/click', -1); d.sfx(f0 + d.sec(0.55), 'alarm', -1)

    # 10 (1.6s): ROTOR SLAP! The spinning main blade suddenly jerks 180 deg, spinning JJ around like a top!
    f0, f1 = d.add_shot(1.6, eye=(-3.4, 2.8, 1.45), look=(-1.2, 1.2, 1.15), fov=46.0, roll=5.0,
                        shake=0.22, shake_at=0.25, shake_dur=0.25, dof_fstop=3.2)
    stage.exempt_pair(jj, mikey, f0, f1)
    animate_helicopter(heli, f0, f1, (-0.6, 1.2, 0.0), (-0.6, 1.2, 0.0), yaw0=168.0, yaw1=168.0, rotor_rps=1.5)
    J.place(f0, (-1.9, 1.35, 0.0), yaw=90.0)
    J.face_expr(f0, eye='dizzy', mouth='scream', fx='stars')
    J.dizzy_wobble(f0, f1, spin_turns=2.5)
    d.sfx(f0 + d.sec(0.20), 'whip', -1); d.sfx(f0 + d.sec(0.40), 'dizzy', -2)

    # 11 (1.8s): THUNDEROUS ARRIVAL! Giant Love Girl lands on the Stepping Island (`y=-14.5`) just one jump away!
    f0, f1 = d.add_shot(1.8, eye=(4.2, -3.5, 1.65), look=(0.0, -14.5, 3.15), fov=54.0, roll=-5.0,
                        shake=0.35, shake_at=0.52, shake_dur=0.32, dof_fstop=4.0)
    J.park_offstage(f0, loc=(-22.0, -22.0, -5.0))
    M.park_offstage(f0, loc=(-20.0, -22.0, -5.0))
    G.place(f0, (0.0, -15.0, 3.6), yaw=180.0)
    G.face_expr(f0, eye='hearts', mouth='evil_grin', fx='hearts')
    G.jump_to(f0, f1, (0.0, -14.5, 0.0), height=1.2, end_yaw=180.0)
    d.sfx(f0 + d.sec(0.52), 'crash', -1); d.sfx(f0 + d.sec(0.72), 'heart_chime', -2)

    # 12 (1.5s): JJ & Mikey look back at Giant Girl — synchronized DOUBLE POPOUT EYES (`"Wait, wait, wait! Come on!"`)!
    f0, f1 = d.add_shot(1.5, eye=(-1.2, -2.2, 1.15), look=(-1.2, 1.2, 0.95), fov=44.0, roll=4.0,
                        punch=0.11, punch_at=0.18, dof_fstop=2.8)
    G.park_offstage(f0, loc=(22.0, -22.0, -5.0))
    J.place(f0, (-1.9, 1.2, 0.0), yaw=0.0)
    M.place(f0, (-0.5, 1.2, 0.0), yaw=0.0)
    J.face_expr(f0, eye='popout', mouth='scream', fx='sweat')
    M.face_expr(f0, eye='popout', mouth='scream', fx='sweat')
    J.panic_scream(f0, f1, arms_wide=True, flap_mouth=True)
    M.panic_scream(f0, f1, arms_wide=True, flap_mouth=True)
    d.sfx(f0 + d.sec(0.15), 'eye_pop', -1); d.sfx(f0 + d.sec(0.32), 'scream', -2)

    # 13..28: Turbo Double-Time Repair Montage & Narrow Escape onto Temple Bridge (~25s -> ~46s crisp Act 6!)
    # 13 (1.6s): ULTRA-FAST REPAIR! JJ swings the Iron Wrench at 3x speed while Mikey pumps the tail fin!
    f0, f1 = d.add_shot(1.6, eye=(-3.2, -0.8, 1.35), look=(-0.8, 0.5, 1.05), fov=48.0, roll=-3.0, dof_fstop=3.2)
    J.place(f0, (-1.85, 1.35, 0.0), yaw=90.0)
    M.place(f0, (-0.6, -2.5, 0.0), yaw=180.0)
    J.face_expr(f0, eye='normal', mouth='angry', fx='none')
    M.face_expr(f0, eye='squint', mouth='tongue_silly', fx='sweat')
    J.mine_swing(f0, f1, swings=4, look_at=(-0.6, 1.2, 1.2))
    M.mine_swing(f0, f1, swings=4, look_at=(-0.6, -1.2, 1.2))
    d.sfx(f0 + d.sec(0.25), 'clang', -1); d.sfx(f0 + d.sec(0.65), 'clang', -1); d.sfx(f0 + d.sec(1.05), 'tada', -1)

    # 14 (1.5s): Smoke vanishes (`anim_hide(sm, False)`)! Main rotor spins smoothly at full power (`8.5 RPS`)!
    f0, f1 = d.add_shot(1.5, eye=(2.8, 3.6, 1.85), look=(-0.6, 1.2, 1.45), fov=46.0, dof_fstop=3.2)
    for sm in smokes:
        anim_hide(sm, f0, False)
    anim_hide(wrench, f0, False)
    animate_helicopter(heli, f0, f1, (-0.6, 1.2, 0.0), (-0.6, 1.2, 0.15), yaw0=168.0, yaw1=180.0, rotor_rps=8.0)
    J.face_expr(f0, eye='stars', mouth='happy_open')
    J.cheer_dance(f0, f1)
    M.face_expr(f0, eye='stars', mouth='happy_open')
    M.cheer_dance(f0, f1)
    d.sfx(f0 + d.sec(0.18), 'sparkle', -1); d.sfx(f0 + d.sec(0.45), 'slide_up', -2)

    # 15 (1.6s): Giant Girl crouches deep on Stepping Island (`y=-14.5`) ready to leap onto Mosaic Helipad!
    f0, f1 = d.shot_closeup(1.6, (0.0, -14.5, 0.0), actor_yaw=180.0, scale=2.85,
                            fill=0.45, yaw_off=14.0, fov=38.0, roll=4.0, dof_fstop=2.4)
    J.park_offstage(f0, loc=(-22.0, -22.0, -5.0))
    M.park_offstage(f0, loc=(-20.0, -22.0, -5.0))
    G.place(f0, (0.0, -14.5, 0.0), yaw=180.0)
    G.face_expr(f0, eye='hearts', mouth='evil_grin', fx='hearts')
    G.villain_menace_laugh(f0, f1, look_at=(-0.6, 1.2, 1.5))
    d.sfx(f0 + d.sec(0.22), 'evil_laugh', -2)

    # 16 (1.6s): JJ & Mikey dive head-first back into the helicopter cockpit!
    f0, f1 = d.add_shot(1.6, eye=(-3.4, 2.4, 1.35), look=(-0.6, 1.2, 0.95), fov=46.0, roll=-3.0, dof_fstop=3.2)
    G.park_offstage(f0, loc=(22.0, -22.0, -5.0))
    stage.exempt_pair(jj, mikey, f0, f1)
    animate_helicopter(heli, f0, f1, (-0.6, 1.2, 0.15), (-0.6, 1.2, 0.45), yaw0=180.0, yaw1=180.0, rotor_rps=8.5)
    J.place(f0, (-2.2, 1.5, 0.0), yaw=90.0)
    M.place(f0, (-1.8, -0.6, 0.0), yaw=135.0)
    J.jump_to(f0, f0 + d.sec(0.90), (-0.85, 1.55, 0.93), height=0.85, end_yaw=180.0)
    M.jump_to(f0 + d.sec(0.12), f0 + d.sec(1.02), (-0.25, 0.85, 0.93), height=0.85, end_yaw=180.0)
    J.sit_ride_cart(f0 + d.sec(0.91), f1, (-0.85, 1.55, 0.93), (-0.85, 1.55, 0.93), yaw=180.0)
    M.sit_ride_cart(f0 + d.sec(1.03), f1, (-0.25, 0.85, 0.93), (-0.25, 0.85, 0.93), yaw=180.0)
    d.sfx(f0 + d.sec(0.15), 'boing', -2); d.sfx(f0 + d.sec(0.90), 'clang', -3)

    # 17 (1.9s): GIANT LEAP VS HELICOPTER ROCKET! Giant Girl crashes onto Mosaic Helipad as Helicopter blasts forward along the Temple Bridge!
    f0, f1 = d.add_shot(1.9, eye=(5.6, 8.5, 2.65), look=(-0.2, 2.5, 2.25), fov=54.0, roll=4.0,
                        shake=0.35, shake_at=0.68, shake_dur=0.32, dof_fstop=4.2)
    stage.exempt_pair(jj, mikey, f0, f1)
    animate_helicopter(heli, f0, f1, (-0.6, 1.2, 0.45), (0.0, 12.5, 2.8), yaw0=180.0, yaw1=180.0, pitch0=-10.0, pitch1=-12.0, rotor_rps=9.0)
    J.sit_ride_cart(f0, f1, (-0.85, 1.55, 0.93), (-0.25, 12.85, 3.28), yaw=180.0)
    M.sit_ride_cart(f0, f1, (-0.25, 0.85, 0.93), ( 0.35, 12.15, 3.28), yaw=180.0)
    G.place(f0, (0.0, -11.5, 0.0), yaw=180.0)
    G.jump_to(f0, f1, (0.0, -1.5, 0.0), height=3.4, end_yaw=180.0)
    d.sfx(f0 + d.sec(0.18), 'whoosh', -1); d.sfx(f0 + d.sec(0.68), 'crash', -1)

    # 18 (1.6s): Mikey sticks his tongue out (`tongue_silly`) waving bye-bye from the speeding helicopter!
    f0, f1 = d.add_shot(1.6, eye=(1.8, 10.5, 3.35), look=(0.1, 13.5, 3.35), fov=40.0, roll=-3.0, dof_fstop=2.6)
    G.park_offstage(f0, loc=(22.0, -22.0, -5.0))
    stage.exempt_pair(jj, mikey, f0, f1)
    animate_helicopter(heli, f0, f1, (0.0, 12.5, 2.8), (0.0, 16.5, 3.1), rotor_rps=9.0)
    M.face_expr(f0, eye='squint', mouth='tongue_silly', fx='none')
    J.face_expr(f0, eye='normal', mouth='happy_open', fx='none')
    J.sit_ride_cart(f0, f1, (-0.25, 12.85, 3.28), (-0.25, 16.85, 3.58), yaw=180.0)
    M.sit_ride_cart(f0, f1, ( 0.35, 12.15, 3.28), ( 0.35, 16.15, 3.58), yaw=0.0)
    d.sfx(f0 + d.sec(0.20), 'boing', -3); d.sfx(f0 + d.sec(0.50), 'giggle', -2)

    # 19 (1.7s): Heroic flyaway down the stone bridge toward the Ancient Sky Shrink-Temple!
    f0, f1 = d.add_shot(1.7, eye=(-3.6, 13.5, 2.45), look=(0.0, 22.0, 3.45), fov=50.0, dof_fstop=4.2)
    stage.exempt_pair(jj, mikey, f0, f1)
    animate_helicopter(heli, f0, f1, (0.0, 16.5, 3.1), (0.0, 23.5, 3.8), rotor_rps=9.0)
    J.sit_ride_cart(f0, f1, (-0.25, 16.85, 3.58), (-0.25, 23.85, 4.28), yaw=180.0)
    M.sit_ride_cart(f0, f1, ( 0.35, 16.15, 3.58), ( 0.35, 23.15, 4.28), yaw=180.0)
    d.sfx(f0 + d.sec(0.20), 'whoosh', -2); d.sfx(f0 + d.sec(0.85), 'tada', -3)

    music = [
        (0.0, 18.0, 'Fluffing a Duck', -8.8),
        (18.0, 35.0, 'Pixel Peeker Polka - faster', -8.5),
    ]
    return save_and_render_act('act6', d, music, width=width, height=height, samples=samples, render_video=render_video, stage=stage)


if __name__ == '__main__':
    w = int(os.environ.get('ACT_W', '1280'))
    h = int(os.environ.get('ACT_H', '720'))
    s = int(os.environ.get('ACT_SAMPLES', '6'))
    rv = os.environ.get('ACT_RENDER', '1') != '0'
    build_act6(width=w, height=h, samples=s, render_video=rv)
