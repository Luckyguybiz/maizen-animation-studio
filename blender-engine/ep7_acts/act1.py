"""Act 1 (0:00 - 0:58, 36 shots @ 60 FPS): GIANT LOVE GIRL VS TINY JJ ON THE SKY OBBY START PAD!"""
import math
import os
import sys
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (
    load_engine, build_set_act1_start_pad,
    spawn_tiny_jj, spawn_giant_girl, spawn_obby_mikey,
    animate_car_drive, save_and_render_act,
)

be = load_engine()
from blender_engine.render_setup import reset_scene, MaterialLibrary
from blender_engine.world import make_comic_text, make_heart_3d
from blender_engine.rig import apply_key_ease
from blender_engine.anim import Director, anim_hide, anim_pop_in
from blender_engine.motion import ActorMotion


def build_act1(width=1280, height=720, samples=6, render_video=True):
    FPS = 60
    scene = reset_scene(fps=FPS, width=width, height=height, samples=samples, motion_blur=False)
    mats = MaterialLibrary('ligabka-clean')
    props = build_set_act1_start_pad(mats)
    stage = props['stage']
    car = props['car']

    jj = spawn_tiny_jj(mats, 'TinyJJ', scale=0.72)
    giant = spawn_giant_girl(mats, 'GiantGirl', scale=2.85)
    mikey = spawn_obby_mikey(mats, 'Mikey', scale=0.88)
    stage.register_actor(jj, radius=0.30, height=1.90)
    stage.register_actor(giant, radius=0.28, height=1.90)
    stage.register_actor(mikey, radius=0.30, height=1.90)

    d = Director(scene, fps=FPS)
    J = ActorMotion(jj, stage, d, fps=FPS)
    G = ActorMotion(giant, stage, d, fps=FPS)
    M = ActorMotion(mikey, stage, d, fps=FPS)

    txt_huh = make_comic_text(mats, '!?', (-1.2, -1.5, 2.2), size=0.65, color=(1.0, 0.12, 0.22), name='TxtHuh')
    txt_go  = make_comic_text(mats, 'GO!!', (0.0, 7.2, 2.2), size=0.68, color=(1.0, 0.90, 0.15), name='TxtGo')
    heart_fx = make_heart_3d(mats, (0, -3.5, 3.8), scale=1.45, emission=2.6, name='GiantLoveHeart')
    anim_hide(txt_huh, 1, False)
    anim_hide(txt_go, 1, False)
    anim_hide(heart_fx, 1, False)

    J.place(1, (0.0, 1.2, 0.0), yaw=0.0, hold_before=False)
    G.place(1, (-1.6, -4.6, 0.0), yaw=180.0, hold_before=False)
    M.park_offstage(1, loc=(22.0, -22.0, -5.0))
    animate_car_drive(car, 1, 2, (2.2, 6.2, 0.0), (2.2, 6.2, 0.0), yaw0=180.0, yaw1=180.0, spin_wheels=False)

    # 1 (1.5s): COLD HOOK (exact 0:03-0:14 o7b8c-ZP_hE!) — Tiny JJ trembling & wiping tears on Sky Start Pad!
    f0, f1 = d.shot_closeup(1.5, (0.0, 1.2, 0.0), actor_yaw=0.0, scale=0.72,
                            fill=0.45, yaw_off=10.0, fov=38.0, roll=3.0, dof_fstop=2.2)
    J.face_expr(f0, eye='panic_blue', mouth='sad', fx='sweat')
    J.react_pop(f0, f1, 'cower', look_at=(0.2, -0.5, 1.1))
    d.sfx(f0 + d.sec(0.12), 'gasp', -3)

    # 2 (1.8s): ICONIC SCALE REVEAL — Low wide angle: Tiny JJ (1.44m) in foreground while 5.7m GIANT GIRL looms behind!
    f0, f1 = d.add_shot(1.8, eye=(1.6, 4.4, 0.85), look=(-0.8, -3.2, 2.85), fov=54.0, roll=-4.0,
                        shake=0.26, shake_at=0.45, shake_dur=0.30, dof_fstop=4.0)
    J.place(f0, (0.2, 1.4, 0.0), yaw=180.0)
    J.panic_scream(f0, f1, arms_wide=False, flap_mouth=True)
    G.place(f0, (-1.4, -4.8, 0.0), yaw=172.0)
    G.face_expr(f0, eye='hearts', mouth='evil_grin', fx='hearts')
    G.walk_path(f0, f1, [(-1.1, -2.8, 0.0)], style='stomp', end_yaw=172.0)
    anim_pop_in(txt_huh, f0 + d.sec(0.35), f1, loc=(0.85, 0.8, 1.85), scale=0.75, cam_eye=(1.6, 4.4, 0.85), fps=FPS)
    d.sfx(f0 + d.sec(0.45), 'crash', -2); d.sfx(f0 + d.sec(0.55), 'heart_chime', -2)

    # 3 (1.6s): Giant Girl portrait close-up — blazing pink 3D heart eyes & lovestruck grin!
    f0, f1 = d.shot_closeup(1.6, (-1.1, -2.8, 0.0), actor_yaw=172.0, scale=2.85,
                            fill=0.44, yaw_off=-14.0, fov=38.0, fov_end=35.0, roll=4.0, dof_fstop=2.4)
    G.place(f0, (-1.1, -2.8, 0.0), yaw=172.0)
    G.villain_menace_laugh(f0, f1, look_at=(0.2, 1.4, 1.2))
    d.sfx(f0 + d.sec(0.18), 'giggle', -2); d.sfx(f0 + d.sec(0.48), 'heart_chime', -2)

    # 4 (1.4s): Tiny JJ spins around in total popout-eye shock looking WAY UP at Giant Girl!
    f0, f1 = d.add_shot(1.4, eye=(1.15, 0.35, 0.68), look=(0.2, 1.4, 1.22), fov=42.0, roll=-6.0,
                        punch=0.11, punch_at=0.18, dof_fstop=2.4)
    J.place(f0, (0.2, 1.4, 0.0), yaw=0.0)
    J.face_expr(f0, eye='popout', mouth='scream', fx='exclaim')
    J.panic_scream(f0, f1, arms_wide=True, look_at=(-1.1, -2.8, 5.0), flap_mouth=True)
    d.sfx(f0 + d.sec(0.12), 'eye_pop', -1); d.sfx(f0 + d.sec(0.26), 'scream', -2)

    # 5 (1.7s): FLASHBACK BEAT — Potion Table: Mikey trips & knocks Pink Giant Potion + Cyan Shrink Potion!
    f0, f1 = d.add_shot(1.7, eye=(2.0, -5.8, 1.45), look=(4.6, -3.2, 1.15), fov=46.0, roll=3.0, dof_fstop=3.2)
    G.park_offstage(f0, loc=(22.0, -22.0, -5.0))
    J.place(f0, (5.8, -1.6, 0.0), yaw=-35.0)
    J.face_expr(f0, eye='normal', mouth='smile', fx='none')
    J.idle_alive(f0, f1, look_at=(4.6, -3.2, 1.1))
    M.place(f0, (2.2, -3.2, 0.0), yaw=90.0)
    M.face_expr(f0, eye='wide_shock', mouth='tongue_silly', fx='sweat')
    M.knockback_tumble(f0, f1, land_pos=(3.15, -3.2, 0.0), end_yaw=90.0)
    d.sfx(f0 + d.sec(0.35), 'boing', -3); d.sfx(f0 + d.sec(0.75), 'splat', -2)

    # 6 (1.6s): Potions splash! Cyan Shrink Potion shrinks JJ (`1.0 -> 0.72`!) with popout eyes!
    f0, f1 = d.add_shot(1.6, eye=(4.5, 0.4, 1.25), look=(5.8, -1.6, 1.05), fov=42.0, roll=-4.0,
                        shake=0.18, shake_at=0.28, shake_dur=0.25, dof_fstop=2.6)
    anim_hide(props['pot_cyan'], f0 + d.sec(0.25), False)
    anim_hide(props['pot_pink'], f0 + d.sec(0.25), False)
    J.place(f0, (5.8, -1.6, 0.0), yaw=150.0)
    J.face_expr(f0, eye='popout', mouth='gasp_o', fx='stars')
    jj.set_root(f0, scale=(1.35, 1.35, 1.35), interp='EXPO', easing='EASE_OUT')
    jj.set_root(f0 + d.sec(0.55), scale=(1.0, 1.0, 1.0), interp='BACK', easing='EASE_OUT', back=1.6)
    J.react_pop(f0, f1, 'shock')
    d.sfx(f0 + d.sec(0.22), 'slide_down', -2); d.sfx(f0 + d.sec(0.55), 'sparkle', -2)

    # 7 (1.8s): BACK TO PRESENT — Giant Girl grows towering above the Sky Pad (`0.4 -> 1.0` of her 2.85x = 5.7m!!)!
    f0, f1 = d.add_shot(1.8, eye=(2.4, 2.2, 1.05), look=(-1.2, -3.2, 2.95), fov=54.0, roll=4.0,
                        shake=0.30, shake_at=0.55, shake_dur=0.35, dof_fstop=3.8)
    M.park_offstage(f0, loc=(22.0, -22.0, -5.0))
    J.park_offstage(f0, loc=(-22.0, -22.0, -5.0))
    G.place(f0, (-1.2, -3.2, 0.0), yaw=165.0)
    G.face_expr(f0, eye='hearts', mouth='happy_open', fx='hearts')
    giant.set_root(f0, scale=(0.45, 0.45, 0.45), interp='EXPO', easing='EASE_OUT')
    giant.set_root(f0 + d.sec(0.65), scale=(1.0, 1.0, 1.0), interp='BACK', easing='EASE_OUT', back=1.5)
    G.cheer_dance(f0 + d.sec(0.66), f1)
    d.sfx(f0 + d.sec(0.15), 'slide_up', -1); d.sfx(f0 + d.sec(0.65), 'tada', -2)

    # 8 (1.5s): Long establishing shot down the Sky Obby Highway to the distant checkered FINISH arch (exact 0:20!)
    f0, f1 = d.add_shot(1.5, eye=(0.0, 4.5, 2.35), look=(0.0, 39.0, 3.2), fov=48.0,
                        eye_end=(0.0, 6.5, 2.15), dof_fstop=5.6)
    d.sfx(f0 + d.sec(0.15), 'note/bell', -2)

    # 9 (1.4s): Close-up on Golden Starting Bell ringing + `GO!!` 3D text pop-in (`[bell]`, `"Huh? Wa! Go!"`)!
    f0, f1 = d.add_shot(1.4, eye=(-2.2, 5.2, 1.65), look=(-3.8, 7.6, 1.65), fov=42.0, roll=-4.0,
                        shake=0.16, shake_at=0.20, shake_dur=0.22, dof_fstop=2.8)
    props['bell'].rotation_euler = (0, 0.35, 0); props['bell'].keyframe_insert('rotation_euler', frame=f0 + d.sec(0.20))
    props['bell'].rotation_euler = (0, -0.30, 0); props['bell'].keyframe_insert('rotation_euler', frame=f0 + d.sec(0.45))
    props['bell'].rotation_euler = (0, 0.0, 0); props['bell'].keyframe_insert('rotation_euler', frame=f1)
    anim_pop_in(txt_go, f0 + d.sec(0.24), f1, loc=(-3.1, 6.8, 1.85), scale=0.65, cam_eye=(-2.2, 5.2, 1.65), fps=FPS)
    d.sfx(f0 + d.sec(0.18), 'alarm', -1); d.sfx(f0 + d.sec(0.42), 'alarm', -2)

    # 10 (1.6s): Giant Girl bends forward eagerly reaching her giant arms to hug Tiny JJ!
    f0, f1 = d.add_shot(1.6, eye=(3.2, 0.8, 1.45), look=(-1.2, -2.5, 3.1), fov=52.0, roll=-4.0, dof_fstop=3.6)
    G.place(f0, (-1.2, -2.8, 0.0), yaw=160.0)
    G.face_expr(f0, eye='hearts', mouth='happy_open', fx='hearts')
    G.react_pop(f0, f1, 'heart_swoon', look_at=(0.2, 1.8, 1.0))
    J.place(f0, (0.4, 1.8, 0.0), yaw=0.0)
    J.face_expr(f0, eye='panic_blue', mouth='scream', fx='sweat')
    J.react_pop(f0, f1, 'gasp_step_back', look_at=(-1.2, -2.8, 4.5))
    d.sfx(f0 + d.sec(0.20), 'heart_chime', -2); d.sfx(f0 + d.sec(0.55), 'scream', -3)

    # 11 (1.5s): Foot-level quake shot! Giant Girl's pink boot SLAMS onto the grey tiles shaking Tiny JJ off his feet!
    f0, f1 = d.add_shot(1.5, eye=(2.2, 2.8, 0.55), look=(-0.6, -0.5, 0.85), fov=50.0, roll=5.0,
                        shake=0.34, shake_at=0.42, shake_dur=0.30, dof_fstop=3.2)
    G.place(f0, (-1.2, -2.4, 0.0), yaw=175.0)
    G.walk_path(f0, f1, [(-0.9, -0.8, 0.0)], style='stomp', end_yaw=175.0)
    J.place(f0, (0.5, 2.2, 0.0), yaw=180.0)
    J.jump_to(f0 + d.sec(0.38), f1, (0.6, 3.4, 0.0), height=0.65, end_yaw=180.0)
    d.sfx(f0 + d.sec(0.42), 'crash', -1); d.sfx(f0 + d.sec(0.48), 'boing', -3)

    # 12 (1.5s): Tiny JJ sprints frantically across the tiles with IK-locked tiny feet!
    f0, f1 = d.add_shot(1.5, eye=(-1.6, 5.8, 0.95), look=(0.4, 3.8, 0.90), fov=46.0,
                        eye_end=(-1.4, 7.2, 0.95), look_end=(0.4, 5.5, 0.90), dof_fstop=3.0)
    G.park_offstage(f0, loc=(22.0, -22.0, -5.0))
    J.place(f0, (0.6, 3.4, 0.0), yaw=180.0)
    J.face_expr(f0, eye='panic_blue', mouth='scream', fx='sweat')
    J.walk_path(f0, f1, [(0.2, 5.8, 0.0)], style='run', end_yaw=135.0)
    d.sfx(f0 + d.sec(0.15), 'whoosh', -4)

    # 13 (1.6s): Tiny JJ spots the gleaming RED SPORTY RACE CAR parked by the start line -> STAR EYES!!
    f0, f1 = d.shot_closeup(1.6, (0.2, 5.8, 0.0), actor_yaw=115.0, scale=0.72,
                            fill=0.45, yaw_off=-12.0, fov=38.0, fov_end=35.0, roll=-4.0, dof_fstop=2.2)
    J.place(f0, (0.2, 5.8, 0.0), yaw=115.0)
    J.face_expr(f0, eye='stars', mouth='happy_open', fx='none')
    J.star_amazed_bounce(f0, f1, look_at=(2.2, 6.2, 0.6))
    d.sfx(f0 + d.sec(0.12), 'eye_pop', -2); d.sfx(f0 + d.sec(0.26), 'sparkle', -2)

    # 14 (1.6s): Hero showcase glam shot of the custom 3D RED RACE CAR (`StartRaceCar`) gleaming in the sun!
    f0, f1 = d.add_shot(1.6, eye=(0.2, 3.6, 1.05), look=(2.2, 6.2, 0.52), fov=44.0,
                        eye_end=(0.6, 4.0, 0.95), dof_fstop=3.0)
    J.park_offstage(f0, loc=(-22.0, -22.0, -5.0))
    d.sfx(f0 + d.sec(0.15), 'tada', -3)

    # 15 (1.7s): Tiny JJ leaps in a high arc straight into the Red Race Car cockpit (`"Woohoo!"`)!
    f0, f1 = d.add_shot(1.7, eye=(-0.4, 4.2, 1.35), look=(1.8, 6.0, 0.78), fov=48.0, roll=3.0, dof_fstop=3.4)
    J.place(f0, (0.5, 5.6, 0.0), yaw=105.0)
    J.face_expr(f0, eye='normal', mouth='happy_open', fx='none')
    J.jump_to(f0, f0 + d.sec(1.05), (2.2, 6.05, 0.34), height=1.05, end_yaw=180.0)
    J.sit_ride_cart(f0 + d.sec(1.06), f1, (2.2, 6.05, 0.34), (2.2, 6.05, 0.34), yaw=180.0)
    d.sfx(f0 + d.sec(0.15), 'boing', -2); d.sfx(f0 + d.sec(1.05), 'clang', -3)

    # 16 (1.6s): Exact match to o7b8c-ZP_hE `0:45` (`step_20_shot_3.png`)! Front 3/4 close-up of JJ smiling inside Red Race Car!
    f0, f1 = d.add_shot(1.6, eye=(1.15, 8.35, 1.15), look=(2.2, 6.15, 0.92), fov=40.0, roll=-3.0, dof_fstop=2.6)
    J.face_expr(f0, eye='normal', mouth='happy_open', fx='none')
    J.sit_ride_cart(f0, f1, (2.2, 6.05, 0.34), (2.2, 6.05, 0.34), yaw=180.0)
    d.sfx(f0 + d.sec(0.20), 'giggle', -2)

    # 17 (1.6s): Giant Girl casts a huge glowing 3D Pink Love Heart across the start pad!
    f0, f1 = d.add_shot(1.6, eye=(2.8, 2.2, 1.65), look=(-1.0, -1.2, 3.2), fov=52.0, roll=4.0,
                        shake=0.20, shake_at=0.75, shake_dur=0.22, dof_fstop=3.8)
    G.place(f0, (-1.0, -1.2, 0.0), yaw=165.0)
    G.face_expr(f0, eye='hearts', mouth='evil_grin', fx='hearts')
    G.cast_love_magic(f0, f1, target_pos=(1.5, 4.8, 1.2), beam_obj=heart_fx)
    d.sfx(f0 + d.sec(0.55), 'love_beam', -2)

    # 18 (1.4s): Heart projectile explodes right beside the car's rear spoiler — JJ's eyes go WIDE SHOCK!
    f0, f1 = d.add_shot(1.4, eye=(0.8, 7.9, 1.12), look=(2.2, 6.05, 0.95), fov=40.0, roll=5.0,
                        shake=0.24, shake_at=0.18, shake_dur=0.24, punch=0.10, punch_at=0.18, dof_fstop=2.5)
    G.park_offstage(f0, loc=(22.0, -22.0, -5.0))
    J.face_expr(f0, eye='wide_shock', mouth='scream', fx='sweat')
    J.sit_ride_cart(f0, f1, (2.2, 6.05, 0.34), (2.2, 6.05, 0.34), yaw=180.0, duck=True)
    d.sfx(f0 + d.sec(0.16), 'crash', -2); d.sfx(f0 + d.sec(0.30), 'scream', -3)

    # 19 (1.5s): Wheel spin burnout close-up! Rear tires spin furiously kicking car onto center lane!
    f0, f1 = d.add_shot(1.5, eye=(0.6, 4.4, 0.48), look=(2.0, 6.4, 0.36), fov=44.0, roll=-4.0, dof_fstop=2.8)
    animate_car_drive(car, f0, f1, (2.2, 6.2, 0.0), (0.6, 10.5, 0.0), yaw0=180.0, yaw1=168.0, spin_wheels=True)
    J.sit_ride_cart(f0, f1, (2.2, 6.05, 0.34), (0.6, 10.35, 0.34), yaw=168.0)
    d.sfx(f0 + d.sec(0.10), 'minecart_roll', -2); d.sfx(f0 + d.sec(0.55), 'whoosh', -2)

    # 20 (1.8s): Wide dynamic tracking shot — Red Race Car rockets onto the Sky Obby Highway!
    f0, f1 = d.add_shot(1.8, eye=(-3.4, 8.0, 1.65), look=(0.2, 12.0, 0.75), fov=50.0,
                        eye_end=(-3.2, 14.0, 1.65), look_end=(0.0, 19.0, 0.75), dof_fstop=4.0)
    animate_car_drive(car, f0, f1, (0.6, 10.5, 0.0), (0.0, 20.0, 0.0), yaw0=168.0, yaw1=180.0, spin_wheels=True)
    J.face_expr(f0, eye='normal', mouth='happy_open', fx='none')
    J.sit_ride_cart(f0, f1, (0.6, 10.35, 0.34), (0.0, 19.85, 0.34), yaw=180.0)
    d.sfx(f0 + d.sec(0.20), 'slide_up', -3)

    # 21 (1.5s): Rear-view gag — JJ turns back laughing smugly thinking he escaped!
    f0, f1 = d.add_shot(1.5, eye=(0.95, 22.2, 1.18), look=(0.0, 20.0, 0.98), fov=38.0, roll=-3.0, dof_fstop=2.4)
    animate_car_drive(car, f0, f1, (0.0, 20.0, 0.0), (0.0, 24.5, 0.0), yaw0=180.0, yaw1=180.0, spin_wheels=True)
    J.face_expr(f0, eye='normal', mouth='smug', fx='none')
    J.sit_ride_cart(f0, f1, (0.0, 19.85, 0.34), (0.0, 24.35, 0.34), yaw=180.0)
    d.sfx(f0 + d.sec(0.22), 'giggle', -3)

    # 22 (1.7s): Giant Girl steps onto the Sky Highway behind him — her stride covers 5 blocks in ONE step (`1:17` match!)!
    f0, f1 = d.add_shot(1.7, eye=(3.5, 14.5, 1.15), look=(0.0, 8.5, 2.95), fov=52.0, roll=4.0,
                        shake=0.30, shake_at=0.45, shake_dur=0.30, dof_fstop=3.8)
    J.park_offstage(f0, loc=(-22.0, -22.0, -5.0))
    G.place(f0, (0.0, 5.5, 0.0), yaw=180.0)
    G.face_expr(f0, eye='hearts', mouth='evil_grin', fx='hearts')
    G.walk_path(f0, f1, [(0.0, 11.5, 0.0)], style='run', end_yaw=180.0)
    d.sfx(f0 + d.sec(0.35), 'crash', -2); d.sfx(f0 + d.sec(0.85), 'crash', -2)

    # 23 (1.4s): Cockpit close-up — JJ's bloodshot eyes POP OUT as the ground shakes behind him!
    f0, f1 = d.add_shot(1.4, eye=(-0.85, 27.0, 1.15), look=(0.0, 25.0, 0.98), fov=38.0, roll=-5.0,
                        punch=0.12, punch_at=0.16, shake=0.18, shake_at=0.20, shake_dur=0.24, dof_fstop=2.4)
    G.park_offstage(f0, loc=(22.0, -22.0, -5.0))
    animate_car_drive(car, f0, f1, (0.0, 24.5, 0.0), (0.0, 28.5, 0.0), yaw0=180.0, yaw1=180.0)
    J.face_expr(f0, eye='popout', mouth='scream', fx='sweat')
    J.sit_ride_cart(f0, f1, (0.0, 24.35, 0.34), (0.0, 28.35, 0.34), yaw=180.0)
    d.sfx(f0 + d.sec(0.14), 'eye_pop', -1); d.sfx(f0 + d.sec(0.28), 'scream', -2)

    # 24 (1.7s): Side profile tracking shot (exact 1:17 `step_20_shot_4.png`!) — Giant Girl running down road in red-white hoodie!
    f0, f1 = d.add_shot(1.7, eye=(5.6, 15.5, 2.35), look=(0.0, 15.5, 2.65), fov=48.0,
                        eye_end=(5.6, 20.5, 2.35), look_end=(0.0, 20.5, 2.65), dof_fstop=3.6)
    J.park_offstage(f0, loc=(-22.0, -22.0, -5.0))
    G.place(f0, (0.0, 13.0, 0.0), yaw=180.0)
    G.walk_path(f0, f1, [(0.0, 21.5, 0.0)], style='run', end_yaw=180.0)
    d.sfx(f0 + d.sec(0.25), 'crash', -3); d.sfx(f0 + d.sec(0.75), 'heart_chime', -3)

    # 25 (1.6s): Back on Start Pad — Mikey wakes up dizzy from the potion spill, sees Giant Girl chasing JJ!
    f0, f1 = d.shot_closeup(1.6, (2.8, -1.8, 0.0), actor_yaw=180.0, scale=0.88,
                            fill=0.44, yaw_off=12.0, fov=38.0, roll=4.0, dof_fstop=2.3)
    G.park_offstage(f0, loc=(22.0, -22.0, -5.0))
    M.place(f0, (2.8, -1.8, 0.0), yaw=180.0)
    M.face_expr(f0, eye='dizzy', mouth='tongue_silly', fx='stars')
    M.dizzy_wobble(f0, f1, spin_turns=1.8)
    d.sfx(f0 + d.sec(0.15), 'dizzy', -3)

    # 26 (1.5s): Mikey's eyes snap to WIDE SHOCK pointing down the highway (`"Uh-oh!"`)!
    f0, f1 = d.shot_closeup(1.5, (2.8, -1.8, 0.0), actor_yaw=180.0, scale=0.88,
                            fill=0.44, yaw_off=-12.0, fov=38.0, roll=-4.0, punch=0.08, punch_at=0.20, dof_fstop=2.3)
    M.face_expr(f0, eye='wide_shock', mouth='gasp_o', fx='exclaim')
    M.react_pop(f0, f1, 'point_excite', look_at=(0.0, 20.0, 2.0))
    d.sfx(f0 + d.sec(0.18), 'gasp', -2)

    # 27 (1.8s): High dramatic chase 2-shot — Giant Girl gaining fast on Tiny JJ's Red Race Car down the highway!
    f0, f1 = d.add_shot(1.8, eye=(-4.2, 33.5, 2.45), look=(0.0, 25.0, 1.85), fov=54.0, roll=-3.0, dof_fstop=4.5)
    M.park_offstage(f0, loc=(22.0, -22.0, -5.0))
    animate_car_drive(car, f0, f1, (0.0, 28.5, 0.0), (0.0, 34.0, 0.0), yaw0=180.0, yaw1=180.0)
    J.place(f0, (0.0, 28.35, 0.34), yaw=180.0)
    J.face_expr(f0, eye='panic_blue', mouth='scream', fx='sweat')
    J.sit_ride_cart(f0, f1, (0.0, 28.35, 0.34), (0.0, 33.85, 0.34), yaw=180.0)
    G.place(f0, (0.0, 21.0, 0.0), yaw=180.0)
    G.walk_path(f0, f1, [(0.0, 26.2, 0.0)], style='run', end_yaw=180.0)
    d.sfx(f0 + d.sec(0.30), 'crash', -2); d.sfx(f0 + d.sec(0.90), 'crash', -2)

    # 28 (1.5s): Low bumper-cam looking back between the spoiler wings at Giant Girl's giant pink boots pounding asphalt!
    f0, f1 = d.add_shot(1.5, eye=(1.8, 32.5, 0.65), look=(0.0, 27.0, 1.65), fov=52.0, roll=5.0,
                        shake=0.25, shake_at=0.40, shake_dur=0.28, dof_fstop=3.4)
    J.park_offstage(f0, loc=(-22.0, -22.0, -5.0))
    G.place(f0, (0.0, 26.2, 0.0), yaw=180.0)
    G.walk_path(f0, f1, [(0.0, 30.0, 0.0)], style='stomp', end_yaw=180.0)
    d.sfx(f0 + d.sec(0.40), 'crash', -1)

    # 29 (1.4s): Giant Girl blows a giant flying kiss — glowing 3D Heart hurtles straight down the center lane!
    f0, f1 = d.shot_closeup(1.4, (0.0, 30.0, 0.0), actor_yaw=180.0, scale=2.85,
                            fill=0.45, yaw_off=14.0, fov=38.0, roll=-4.0, dof_fstop=2.4)
    G.place(f0, (0.0, 30.0, 0.0), yaw=180.0)
    G.cast_love_magic(f0, f1, target_pos=(0.0, 36.5, 1.2), beam_obj=heart_fx)
    d.sfx(f0 + d.sec(0.25), 'heart_chime', -1)

    # 30 (1.5s): JJ yanks the steering wheel hard left — Red Race Car drifts sideways dodging the giant heart!
    f0, f1 = d.add_shot(1.5, eye=(2.4, 37.8, 1.25), look=(-0.6, 35.0, 0.72), fov=46.0, roll=-6.0, dof_fstop=3.0)
    G.park_offstage(f0, loc=(22.0, -22.0, -5.0))
    animate_car_drive(car, f0, f1, (0.0, 34.0, 0.0), (-1.4, 37.0, 0.0), yaw0=180.0, yaw1=202.0, roll0=0.0, roll1=8.0)
    J.face_expr(f0, eye='panic_blue', mouth='scream', fx='sweat')
    J.sit_ride_cart(f0, f1, (0.0, 33.85, 0.34), (-1.4, 36.85, 0.34), yaw=202.0, duck=True)
    d.sfx(f0 + d.sec(0.18), 'whip', -2); d.sfx(f0 + d.sec(0.45), 'whoosh', -2)

    # 31 (1.5s): Tight close-up JJ switches from panic to determined action hero glare, flooring the turbo pedal!
    f0, f1 = d.add_shot(1.5, eye=(-0.55, 38.8, 1.15), look=(-1.4, 36.85, 0.96), fov=38.0, roll=3.0, dof_fstop=2.4)
    animate_car_drive(car, f0, f1, (-1.4, 37.0, 0.0), (0.0, 39.2, 0.0), yaw0=202.0, yaw1=180.0)
    J.face_expr(f0, eye='normal', mouth='angry', fx='none')
    J.sit_ride_cart(f0, f1, (-1.4, 36.85, 0.34), (0.0, 39.05, 0.34), yaw=180.0)
    d.sfx(f0 + d.sec(0.20), 'note/bassattack', -2)

    # 32 (1.6s): Giant Girl gasps in delight and breaks into a full thunderous sprint (`"Hey! Hey!"`)!
    f0, f1 = d.shot_closeup(1.6, (0.0, 31.5, 0.0), actor_yaw=180.0, scale=2.85,
                            fill=0.44, yaw_off=-14.0, fov=38.0, fov_end=34.0, roll=4.0, dof_fstop=2.4)
    J.park_offstage(f0, loc=(-22.0, -22.0, -5.0))
    G.place(f0, (0.0, 31.5, 0.0), yaw=180.0)
    G.face_expr(f0, eye='hearts', mouth='happy_open', fx='hearts')
    G.villain_menace_laugh(f0, f1, look_at=(0.0, 39.0, 1.5))
    d.sfx(f0 + d.sec(0.22), 'evil_laugh', -2)

    # 33 (1.7s): Cliffhanger wide aerial crane shot — Red Race Car blasts into Sector 2 with Giant Girl right behind!
    f0, f1 = d.add_shot(1.7, eye=(4.8, 41.5, 3.6), look=(0.0, 35.5, 1.8), fov=54.0,
                        eye_end=(5.2, 42.5, 4.0), dof_fstop=4.8)
    animate_car_drive(car, f0, f1, (0.0, 37.5, 0.0), (0.0, 41.5, 0.0), yaw0=180.0, yaw1=180.0)
    J.place(f0, (0.0, 37.35, 0.34), yaw=180.0)
    J.sit_ride_cart(f0, f1, (0.0, 37.35, 0.34), (0.0, 41.35, 0.34), yaw=180.0)
    G.place(f0, (0.0, 30.5, 0.0), yaw=180.0)
    G.walk_path(f0, f1, [(0.0, 34.8, 0.0)], style='run', end_yaw=180.0)
    d.sfx(f0 + d.sec(0.20), 'whoosh', -2); d.sfx(f0 + d.sec(0.85), 'note/bassattack', -2)

    music = [
        (0.0, 16.0, 'Sneaky Snitch', -9.0),
        (16.0, 62.0, 'Run Amok', -8.5),
    ]
    return save_and_render_act('act1', d, music, width=width, height=height, samples=samples, render_video=render_video, stage=stage)


if __name__ == '__main__':
    w = int(os.environ.get('ACT_W', '1280'))
    h = int(os.environ.get('ACT_H', '720'))
    s = int(os.environ.get('ACT_SAMPLES', '6'))
    rv = os.environ.get('ACT_RENDER', '1') != '0'
    build_act1(width=w, height=h, samples=s, render_video=rv)
