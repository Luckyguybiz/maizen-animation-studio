"""Act 4 (2:54 - 3:52, 26 shots @ 60 FPS): MIKEY IN THE SKY IRON CAGE, DIAMOND HEIST & RED HELICOPTER LIFT-OFF!"""
import math
import os
import sys
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (
    load_engine, build_set_act4_sky_cage,
    spawn_tiny_jj, spawn_giant_girl, spawn_obby_mikey,
    animate_helicopter, save_and_render_act,
)

be = load_engine()
from blender_engine.render_setup import reset_scene, MaterialLibrary
from blender_engine.world import make_comic_text
from blender_engine.rig import apply_key_ease
from blender_engine.anim import Director, anim_hide, anim_pop_in
from blender_engine.motion import ActorMotion


def build_act4(width=1280, height=720, samples=6, render_video=True):
    FPS = 60
    scene = reset_scene(fps=FPS, width=width, height=height, samples=samples, motion_blur=False)
    mats = MaterialLibrary('ligabka-clean')
    props = build_set_act4_sky_cage(mats)
    stage = props['stage']
    heli = props['heli']
    cage_door = props['cage_door']
    decoy_slime = props['decoy_slime']
    diamond = props['diamond']

    jj = spawn_tiny_jj(mats, 'TinyJJ', scale=0.72)
    mikey = spawn_obby_mikey(mats, 'Mikey', scale=0.88)
    giant = spawn_giant_girl(mats, 'GiantGirl', scale=2.85)
    stage.register_actor(jj, radius=0.30, height=1.90)
    stage.register_actor(mikey, radius=0.30, height=1.90)
    stage.register_actor(giant, radius=0.28, height=1.90)

    d = Director(scene, fps=FPS)
    J = ActorMotion(jj, stage, d, fps=FPS)
    M = ActorMotion(mikey, stage, d, fps=FPS)
    G = ActorMotion(giant, stage, d, fps=FPS)

    txt_hey = make_comic_text(mats, 'MIKEY?!', (-1.8, 2.2, 1.65), size=0.48, color=(0.35, 1.0, 0.55), name='TxtMikey')
    anim_hide(txt_hey, 1, False)
    anim_hide(decoy_slime, 1, False)
    animate_helicopter(heli, 1, 2, (4.5, 4.5, 0.0), (4.5, 4.5, 0.0), rotor_rps=0.0)

    J.place(1, (-1.8, -4.5, 0.0), yaw=180.0, hold_before=False)
    M.place(1, (-3.0, 5.6, 0.0), yaw=0.0, hold_before=False)
    G.park_offstage(1, loc=(22.0, -22.0, -5.0))

    # 1 (1.7s): Exact match to 2:54 (`step_147_shot_1`)! Wide reveal of Sky Tiled Platform, Iron Cage & Red Helicopter!
    f0, f1 = d.add_shot(1.7, eye=(0.2, -7.8, 2.35), look=(-0.5, 5.0, 1.55), fov=52.0,
                        eye_end=(0.0, -6.2, 2.15), dof_fstop=4.6)
    J.place(f0, (-1.8, -5.0, 1.4), yaw=180.0)
    J.jump_to(f0, f1, (-1.8, -2.5, 0.0), height=0.8, end_yaw=180.0)
    M.face_expr(f0, eye='normal', mouth='happy_open', fx='none')
    M.cheer_dance(f0, f1)
    d.sfx(f0 + d.sec(0.55), 'step/stone1', -3); d.sfx(f0 + d.sec(0.85), 'giggle', -3)

    # 2 (1.7s): Exact match to 3:35 (`step_147_shot_2.png`)! Close-up of green turtle MIKEY waving happily inside Iron Bars Cage!
    f0, f1 = d.add_shot(1.7, eye=(-2.9, 2.35, 1.45), look=(-3.0, 5.5, 1.32), fov=40.0, roll=4.0, dof_fstop=2.6)
    M.place(f0, (-3.0, 5.5, 0.0), yaw=0.0)
    M.face_expr(f0, eye='normal', mouth='happy_open', fx='none')
    M.cheer_dance(f0, f1)
    d.sfx(f0 + d.sec(0.18), 'giggle', -2); d.sfx(f0 + d.sec(0.55), 'sparkle', -3)

    # 3 (1.5s): Tiny JJ double-take (`"MIKEY?!"`) with 3D comic pop-in!
    f0, f1 = d.shot_closeup(1.5, (-1.8, -2.5, 0.0), actor_yaw=165.0, scale=0.72,
                            fill=0.45, yaw_off=-12.0, fov=38.0, roll=-3.0, punch=0.08, punch_at=0.20, dof_fstop=2.2)
    J.place(f0, (-1.8, -2.5, 0.0), yaw=165.0)
    J.face_expr(f0, eye='wide_shock', mouth='gasp_o', fx='exclaim')
    J.react_pop(f0, f1, 'point_excite', look_at=(-3.0, 5.5, 1.3))
    anim_pop_in(txt_hey, f0 + d.sec(0.24), f1, loc=(-2.2, -1.6, 1.45), scale=0.45, cam_eye=(-1.8, -0.8, 1.2), fps=FPS)
    d.sfx(f0 + d.sec(0.18), 'eye_pop', -2)

    # 4 (1.6s): Inside cage — Mikey hugs the glowing cyan DIAMOND BLOCK (`3:15` match!) with giant yellow STAR EYES!
    f0, f1 = d.add_shot(1.6, eye=(-2.4, 3.1, 1.35), look=(-3.6, 6.2, 0.95), fov=44.0, roll=-3.0, dof_fstop=2.8)
    M.place(f0, (-3.3, 6.2, 0.0), yaw=-45.0)
    M.face_expr(f0, eye='stars', mouth='tongue_silly', fx='none')
    M.star_amazed_bounce(f0, f1, look_at=(-4.2, 6.6, 0.6))
    d.sfx(f0 + d.sec(0.15), 'sparkle', -1); d.sfx(f0 + d.sec(0.45), 'tada', -3)

    # 5 (1.6s): Tiny JJ runs up to the Cage Release Lever (`lever.jj` at `(-0.20, 1.38, 0.0)`)!
    f0, f1 = d.add_shot(1.6, eye=(1.8, -0.8, 1.35), look=(-0.6, 2.2, 1.05), fov=46.0, dof_fstop=3.2)
    J.place(f0, (-1.8, -1.8, 0.0), yaw=145.0)
    J.face_expr(f0, eye='normal', mouth='happy_open', fx='none')
    J.walk_path(f0, f1, [(-0.20, 1.38, 0.0)], style='run', end_yaw=180.0)
    d.sfx(f0 + d.sec(0.20), 'whoosh', -4)

    # 6 (1.7s): REAL 2-BONE HAND-IK LEVER PULL #1! JJ grabs the wooden stick & yanks it down!
    f0, f1 = d.add_shot(1.7, eye=(1.25, 0.25, 1.28), look=(-0.20, 2.15, 1.08), fov=40.0, roll=-4.0,
                        shake=0.16, shake_at=1.15, shake_dur=0.20, dof_fstop=2.6)
    J.pull_lever(f0, f1, stage.anchor('lever.jj'), props['lev_piv'], flip=True)

    # 7 (1.7s): WRONG MECHANISM GAG! Instead of opening the door, a green Slime Block drops & BONKS Mikey dizzy!
    f0, f1 = d.add_shot(1.7, eye=(-2.8, 1.8, 1.55), look=(-3.0, 5.6, 1.25), fov=46.0, roll=4.0,
                        shake=0.22, shake_at=0.45, shake_dur=0.24, dof_fstop=3.2)
    M.place(f0, (-3.0, 5.6, 0.0), yaw=0.0)
    anim_hide(decoy_slime, f0, True)
    decoy_slime.location = (-3.0, 5.6, 3.4); decoy_slime.keyframe_insert('location', frame=f0)
    decoy_slime.location = (-3.0, 5.6, 1.55); decoy_slime.keyframe_insert('location', frame=f0 + d.sec(0.45))
    decoy_slime.location = (-4.4, 5.2, 0.0); decoy_slime.keyframe_insert('location', frame=f0 + d.sec(0.95))
    anim_hide(decoy_slime, f0 + d.sec(1.0), False)
    M.face_expr(f0 + d.sec(0.46), eye='dizzy', mouth='tongue_silly', fx='stars')
    M.dizzy_wobble(f0 + d.sec(0.48), f1, spin_turns=2.0)
    d.sfx(f0 + d.sec(0.45), 'bonk', -1); d.sfx(f0 + d.sec(0.55), 'slime_bounce', -2); d.sfx(f0 + d.sec(0.70), 'dizzy', -2)

    # 8 (1.4s): JJ winces sheepishly (`"Oops!!"`) with sweat drop!
    f0, f1 = d.shot_closeup(1.4, (-0.20, 1.38, 0.0), actor_yaw=0.0, scale=0.72,
                            fill=0.45, yaw_off=14.0, fov=38.0, roll=4.0, dof_fstop=2.2)
    J.place(f0, (-0.20, 1.38, 0.0), yaw=0.0)
    J.face_expr(f0, eye='squint', mouth='smile', fx='sweat')
    J.react_pop(f0, f1, 'cower')
    d.sfx(f0 + d.sec(0.20), 'boing', -4)

    # 9 (1.7s): DANGER! Giant Love Girl rises at the south edge of the Sky Platform (`y=-7.2`) with glowing heart eyes!
    f0, f1 = d.add_shot(1.7, eye=(3.8, -1.5, 1.45), look=(0.0, -7.2, 3.15), fov=54.0, roll=-5.0,
                        shake=0.30, shake_at=0.55, shake_dur=0.30, dof_fstop=3.8)
    J.park_offstage(f0, loc=(-22.0, -22.0, -5.0))
    G.place(f0, (0.0, -7.5, -2.2), yaw=180.0)
    G.face_expr(f0, eye='hearts', mouth='evil_grin', fx='hearts')
    G.jump_to(f0, f1, (0.0, -6.5, 0.0), height=2.4, end_yaw=180.0)
    d.sfx(f0 + d.sec(0.55), 'crash', -1); d.sfx(f0 + d.sec(0.70), 'heart_chime', -2)

    # 10 (1.6s): SECOND LEVER YANK! JJ slams the Lever again -> `SkyCageDoor` swings wide open (`rot_z -> -105 deg`)!
    f0, f1 = d.add_shot(1.6, eye=(-1.6, 0.2, 1.55), look=(-2.2, 3.8, 1.25), fov=48.0, roll=3.0, dof_fstop=3.4)
    G.park_offstage(f0, loc=(22.0, -22.0, -5.0))
    J.pull_lever(f0, f1, stage.anchor('lever.jj'), props['lev_piv'], flip=True)
    cage_door.rotation_euler = (0, 0, 0); cage_door.keyframe_insert('rotation_euler', frame=f0 + d.sec(0.65))
    apply_key_ease(cage_door, f0 + d.sec(0.65), interp='BACK', easing='EASE_OUT', back=1.4)
    cage_door.rotation_euler = (0, 0, math.radians(-105.0)); cage_door.keyframe_insert('rotation_euler', frame=f1)
    d.sfx(f0 + d.sec(0.70), 'door_open', -1); d.sfx(f0 + d.sec(0.85), 'tada', -2)

    # 11 (1.7s): Mikey tucks the Diamond Block under his arm & sprints out of the open cage cheering!
    f0, f1 = d.add_shot(1.7, eye=(0.8, 1.2, 1.45), look=(-2.2, 4.2, 1.05), fov=48.0, dof_fstop=3.4)
    anim_hide(diamond, f0 + d.sec(0.25), False)
    M.place(f0, (-3.0, 5.2, 0.0), yaw=0.0)
    M.face_expr(f0, eye='stars', mouth='happy_open', fx='none')
    M.walk_path(f0, f1, [(-2.6, 1.35, 0.0), (1.2, 1.35, 0.0)], style='run', end_yaw=90.0)
    J.place(f0, (-0.2, 0.55, 0.0), yaw=90.0)
    J.walk_path(f0 + d.sec(0.35), f1, [(2.2, 0.85, 0.0)], style='run', end_yaw=90.0)
    d.sfx(f0 + d.sec(0.20), 'sparkle', -2)

    # 12 (1.6s): Both spot the gleaming RED RESCUE HELICOPTER on the H-Pad (`x=4.5, y=4.5`)!
    f0, f1 = d.add_shot(1.6, eye=(0.8, 0.5, 1.35), look=(4.5, 4.5, 1.15), fov=48.0,
                        eye_end=(1.4, 1.2, 1.35), dof_fstop=3.4)
    J.place(f0, (2.2, 1.8, 0.0), yaw=135.0)
    M.place(f0, (1.1, 2.6, 0.0), yaw=120.0)
    J.star_amazed_bounce(f0, f1, look_at=(4.5, 4.5, 1.2))
    M.star_amazed_bounce(f0, f1, look_at=(4.5, 4.5, 1.2))
    d.sfx(f0 + d.sec(0.18), 'tada', -2)

    # 13 (1.7s): ALL ABOARD! JJ & Mikey leap into the open cockpit of `RescueHeli` (`JJ` pilot front, `Mikey` co-pilot)!
    f0, f1 = d.add_shot(1.7, eye=(1.6, 5.2, 1.45), look=(4.5, 4.5, 0.95), fov=46.0, roll=-3.0, dof_fstop=3.2)
    stage.exempt_pair(jj, mikey, f0, f1)
    J.jump_to(f0, f0 + d.sec(0.95), (4.2, 4.85, 0.48), height=0.95, end_yaw=180.0)
    M.jump_to(f0 + d.sec(0.15), f0 + d.sec(1.10), (4.85, 4.15, 0.48), height=0.95, end_yaw=180.0)
    J.sit_ride_cart(f0 + d.sec(0.96), f1, (4.2, 4.85, 0.48), (4.2, 4.85, 0.48), yaw=180.0)
    M.sit_ride_cart(f0 + d.sec(1.11), f1, (4.85, 4.15, 0.48), (4.85, 4.15, 0.48), yaw=180.0)
    d.sfx(f0 + d.sec(0.15), 'boing', -2); d.sfx(f0 + d.sec(0.95), 'clang', -3)

    # 14 (1.6s): Rotor spin-up! Main blades accelerate as Giant Girl thunders across the platform straight at the Helipad!
    f0, f1 = d.add_shot(1.6, eye=(8.2, 1.2, 1.85), look=(2.8, 2.5, 2.25), fov=54.0, roll=4.0,
                        shake=0.25, shake_at=0.55, shake_dur=0.30, dof_fstop=4.0)
    stage.exempt_pair(jj, mikey, f0, f1)
    animate_helicopter(heli, f0, f1, (4.5, 4.5, 0.0), (4.5, 4.5, 0.25), rotor_rps=4.5)
    J.sit_ride_cart(f0, f1, (4.2, 4.85, 0.48), (4.2, 4.85, 0.73), yaw=180.0)
    M.sit_ride_cart(f0, f1, (4.85, 4.15, 0.48), (4.85, 4.15, 0.73), yaw=180.0)
    G.place(f0, (-0.5, -3.5, 0.0), yaw=135.0)
    G.walk_path(f0, f1, [(1.2, 1.2, 0.0)], style='run', end_yaw=135.0)
    d.sfx(f0 + d.sec(0.15), 'whoosh', -2); d.sfx(f0 + d.sec(0.55), 'crash', -2)

    # 15 (1.5s): Cockpit panic close-up — JJ & Mikey scream in unison pulling the collective stick UP!
    f0, f1 = d.add_shot(1.5, eye=(2.5, 6.2, 1.45), look=(4.5, 4.5, 1.15), fov=40.0, roll=-5.0,
                        punch=0.10, punch_at=0.20, dof_fstop=2.6)
    G.park_offstage(f0, loc=(22.0, -22.0, -5.0))
    stage.exempt_pair(jj, mikey, f0, f1)
    animate_helicopter(heli, f0, f1, (4.5, 4.5, 0.25), (4.5, 4.5, 1.15), rotor_rps=6.5)
    J.face_expr(f0, eye='popout', mouth='scream', fx='sweat')
    M.face_expr(f0, eye='popout', mouth='scream', fx='sweat')
    J.sit_ride_cart(f0, f1, (4.2, 4.85, 0.73), (4.2, 4.85, 1.63), yaw=180.0)
    M.sit_ride_cart(f0, f1, (4.85, 4.15, 0.73), (4.85, 4.15, 1.63), yaw=180.0)
    d.sfx(f0 + d.sec(0.16), 'eye_pop', -1); d.sfx(f0 + d.sec(0.32), 'scream', -2)

    # 16 (1.9s): SPLIT-SECOND LIFT-OFF! Red Helicopter rockets skyward (`z=1.2 -> 6.2`) as Giant Girl slams the empty H-pad!
    f0, f1 = d.add_shot(1.9, eye=(8.6, 8.2, 2.85), look=(3.8, 4.2, 3.15), fov=54.0, roll=4.0,
                        shake=0.32, shake_at=0.65, shake_dur=0.30, dof_fstop=4.2)
    stage.exempt_pair(jj, mikey, f0, f1)
    animate_helicopter(heli, f0, f1, (4.5, 4.5, 1.15), (4.5, 7.5, 6.2), yaw0=180.0, yaw1=180.0, pitch0=-8.0, pitch1=-12.0, rotor_rps=7.5)
    J.sit_ride_cart(f0, f1, (4.2, 4.85, 1.63), (4.2, 7.85, 6.68), yaw=180.0)
    M.sit_ride_cart(f0, f1, (4.85, 4.15, 1.63), (4.85, 7.15, 6.68), yaw=180.0)
    G.place(f0, (1.6, 1.8, 0.0), yaw=135.0)
    G.jump_to(f0, f1, (3.8, 4.0, 0.0), height=1.2, end_yaw=180.0)
    d.sfx(f0 + d.sec(0.20), 'slide_up', -1); d.sfx(f0 + d.sec(0.68), 'crash', -1)

    # 17..24: Aerial celebration & Giant Girl's furious sky vow (~14s more -> full ~42s crisp Act 4!)
    # 17 (1.6s): Exact match to 4:32 (`step_20_shot_9.png`)! Side aerial close-up of Red Helicopter soaring (`"Oh! Woohoo!"`)!
    f0, f1 = d.add_shot(1.6, eye=(1.6, 9.5, 6.8), look=(4.5, 8.5, 6.6), fov=42.0, roll=-4.0, dof_fstop=2.8)
    G.park_offstage(f0, loc=(22.0, -22.0, -5.0))
    stage.exempt_pair(jj, mikey, f0, f1)
    animate_helicopter(heli, f0, f1, (4.5, 7.5, 6.2), (4.5, 10.5, 6.8), rotor_rps=7.5)
    J.face_expr(f0, eye='normal', mouth='happy_open', fx='none')
    M.face_expr(f0, eye='stars', mouth='happy_open', fx='none')
    J.sit_ride_cart(f0, f1, (4.2, 7.85, 6.68), (4.2, 10.85, 7.28), yaw=180.0)
    M.sit_ride_cart(f0, f1, (4.85, 7.15, 6.68), (4.85, 10.15, 7.28), yaw=180.0)
    d.sfx(f0 + d.sec(0.18), 'tada', -2); d.sfx(f0 + d.sec(0.50), 'giggle', -2)

    # 18 (1.6s): Down on the platform — Giant Girl shakes her fist at the sky, heart eyes glowing crimson-pink!
    f0, f1 = d.shot_closeup(1.6, (3.8, 4.0, 0.0), actor_yaw=180.0, scale=2.85,
                            fill=0.45, yaw_off=-14.0, fov=38.0, roll=4.0, dof_fstop=2.4)
    J.park_offstage(f0, loc=(-22.0, -22.0, -5.0))
    M.park_offstage(f0, loc=(-20.0, -22.0, -5.0))
    G.place(f0, (3.8, 4.0, 0.0), yaw=180.0)
    G.face_expr(f0, eye='hearts', mouth='angry', fx='anger')
    G.villain_menace_laugh(f0, f1, look_at=(4.5, 12.0, 8.0))
    d.sfx(f0 + d.sec(0.22), 'evil_laugh', -2)

    # 19 (1.8s): Wide sky beauty shot (exact 5:12 `step_20_shot_10.png`!) — Red Helicopter banking upward against blue sky & clouds!
    f0, f1 = d.add_shot(1.8, eye=(1.2, 8.0, 4.2), look=(4.5, 12.5, 7.8), fov=50.0, roll=-6.0, dof_fstop=4.2)
    G.park_offstage(f0, loc=(22.0, -22.0, -5.0))
    stage.exempt_pair(jj, mikey, f0, f1)
    animate_helicopter(heli, f0, f1, (4.5, 10.5, 6.8), (2.5, 15.5, 8.4), yaw0=180.0, yaw1=196.0, roll0=0.0, roll1=-14.0, rotor_rps=8.0)
    J.sit_ride_cart(f0, f1, (4.2, 10.85, 7.28), (2.2, 15.85, 8.88), yaw=196.0)
    M.sit_ride_cart(f0, f1, (4.85, 10.15, 7.28), (2.85, 15.15, 8.88), yaw=196.0)
    d.sfx(f0 + d.sec(0.20), 'whoosh', -2); d.sfx(f0 + d.sec(0.85), 'sparkle', -3)

    music = [
        (0.0, 18.0, 'Quirky Dog', -8.8),
        (18.0, 36.0, 'Hyperfun', -8.5),
    ]
    return save_and_render_act('act4', d, music, width=width, height=height, samples=samples, render_video=render_video, stage=stage)


if __name__ == '__main__':
    w = int(os.environ.get('ACT_W', '1280'))
    h = int(os.environ.get('ACT_H', '720'))
    s = int(os.environ.get('ACT_SAMPLES', '6'))
    rv = os.environ.get('ACT_RENDER', '1') != '0'
    build_act4(width=w, height=h, samples=s, render_video=rv)
