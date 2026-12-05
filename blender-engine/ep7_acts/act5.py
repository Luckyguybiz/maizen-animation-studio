"""Act 5 (22 shots @ 60 FPS): RED HELICOPTER CLOUD CANYON DOGFIGHT & HEART MISSILE HIT!"""
import math
import os
import sys
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (
    load_engine, build_set_act5_cloud_canyon,
    spawn_tiny_jj, spawn_giant_girl, spawn_obby_mikey,
    animate_helicopter, save_and_render_act,
)

be = load_engine()
from blender_engine.render_setup import reset_scene, MaterialLibrary
from blender_engine.world import make_comic_text
from blender_engine.anim import Director, anim_hide, anim_pop_in
from blender_engine.motion import ActorMotion


def build_act5(width=1280, height=720, samples=6, render_video=True):
    FPS = 60
    scene = reset_scene(fps=FPS, width=width, height=height, samples=samples, motion_blur=False)
    mats = MaterialLibrary('ligabka-clean')
    props = build_set_act5_cloud_canyon(mats)
    stage = props['stage']
    heli = props['heli']
    hearts = props['hearts']
    pie = props['pie']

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

    txt_mayday = make_comic_text(mats, 'MAYDAY!!', (0, 12, 5.2), size=0.65, color=(1.0, 0.20, 0.35), name='TxtMayday')
    anim_hide(txt_mayday, 1, False)
    anim_hide(pie, 1, False)
    for h in hearts:
        anim_hide(h, 1, False)

    J.place(1, (-0.3, -5.65, 3.68), yaw=180.0, hold_before=False)
    M.place(1, ( 0.35, -6.35, 3.68), yaw=180.0, hold_before=False)
    G.place(1, (0.0, 24.0, 0.0), yaw=0.0, hold_before=False)

    # 1 (1.8s): Sweeping aerial shot — Red Helicopter cruises through golden-lit Sky Spires & white clouds!
    f0, f1 = d.add_shot(1.8, eye=(-4.8, -1.5, 4.6), look=(0.0, -3.5, 3.8), fov=50.0,
                        eye_end=(-4.2, 3.5, 4.8), look_end=(0.0, 2.5, 4.0), dof_fstop=4.2)
    stage.exempt_pair(jj, mikey, f0, f1)
    animate_helicopter(heli, f0, f1, (0.0, -6.0, 3.2), (0.0, 2.0, 3.6), rotor_rps=7.5)
    J.face_expr(f0, eye='normal', mouth='happy_open')
    M.face_expr(f0, eye='stars', mouth='happy_open')
    J.sit_ride_cart(f0, f1, (-0.3, -5.65, 3.68), (-0.3, 2.35, 4.08), yaw=180.0)
    M.sit_ride_cart(f0, f1, ( 0.35, -6.35, 3.68), ( 0.35, 1.65, 4.08), yaw=180.0)
    d.sfx(f0 + d.sec(0.20), 'whoosh', -3)

    # 2 (1.6s): Cockpit buddy 2-shot — JJ pilots proudly while Mikey leans out cheering (`"Woohoo!"`)!
    f0, f1 = d.add_shot(1.6, eye=(-2.1, 4.8, 4.45), look=(0.0, 3.2, 4.25), fov=40.0, roll=-3.0, dof_fstop=2.6)
    stage.exempt_pair(jj, mikey, f0, f1)
    animate_helicopter(heli, f0, f1, (0.0, 2.0, 3.6), (0.0, 4.5, 3.8), rotor_rps=7.5)
    J.sit_ride_cart(f0, f1, (-0.3, 2.35, 4.08), (-0.3, 4.85, 4.28), yaw=180.0)
    M.sit_ride_cart(f0, f1, ( 0.35, 1.65, 4.08), ( 0.35, 4.15, 4.28), yaw=180.0)
    d.sfx(f0 + d.sec(0.22), 'giggle', -2)

    # 3 (1.6s): Mikey playfully pretends to be an airplane on the helicopter skid until JJ pulls him back!
    f0, f1 = d.add_shot(1.6, eye=(2.4, 6.2, 4.35), look=(0.2, 5.0, 4.15), fov=42.0, roll=3.0, dof_fstop=2.8)
    stage.exempt_pair(jj, mikey, f0, f1)
    animate_helicopter(heli, f0, f1, (0.0, 4.5, 3.8), (0.0, 6.0, 3.9), rotor_rps=7.5)
    M.face_expr(f0, eye='squint', mouth='tongue_silly')
    J.face_expr(f0, eye='panic_blue', mouth='gasp_o', fx='sweat')
    J.sit_ride_cart(f0, f1, (-0.3, 4.85, 4.28), (-0.3, 6.35, 4.38), yaw=180.0)
    M.sit_ride_cart(f0, f1, ( 0.55, 4.15, 4.28), ( 0.35, 5.65, 4.38), yaw=90.0)
    d.sfx(f0 + d.sec(0.20), 'boing', -3); d.sfx(f0 + d.sec(0.65), 'gasp', -3)

    # 4 (1.8s): KING KONG REVEAL! Ahead on the towering Sky Spire (`y=24.0`), 5.7m GIANT LOVE GIRL leaps up onto the summit!
    f0, f1 = d.add_shot(1.8, eye=(4.4, 16.5, 2.45), look=(0.0, 24.0, 3.15), fov=52.0, roll=4.0,
                        shake=0.30, shake_at=0.55, shake_dur=0.28, dof_fstop=3.8)
    J.park_offstage(f0, loc=(-22.0, -22.0, -5.0))
    M.park_offstage(f0, loc=(-20.0, -22.0, -5.0))
    G.place(f0, (0.0, 24.4, -0.35), yaw=0.0)
    G.face_expr(f0, eye='hearts', mouth='evil_grin', fx='hearts')
    G.jump_to(f0, f0 + d.sec(0.85), (0.0, 24.0, 0.0), height=0.95, end_yaw=0.0)
    G.villain_menace_laugh(f0 + d.sec(0.86), f1, look_at=(0.0, 8.0, 4.2))
    d.sfx(f0 + d.sec(0.55), 'crash', -1); d.sfx(f0 + d.sec(0.75), 'evil_laugh', -2)

    # 5 (1.5s): Double cockpit shock! BOTH JJ & Mikey's bloodshot eyes POP OUT (`"What?! Oh, nope!"`)!
    f0, f1 = d.add_shot(1.5, eye=(1.95, 8.2, 4.45), look=(0.0, 6.2, 4.25), fov=40.0, roll=5.0,
                        punch=0.11, punch_at=0.18, dof_fstop=2.6)
    G.park_offstage(f0, loc=(22.0, -22.0, -5.0))
    stage.exempt_pair(jj, mikey, f0, f1)
    animate_helicopter(heli, f0, f1, (0.0, 6.0, 3.9), (0.0, 7.0, 4.0), rotor_rps=7.5)
    J.face_expr(f0, eye='popout', mouth='scream', fx='sweat')
    M.face_expr(f0, eye='popout', mouth='scream', fx='sweat')
    J.sit_ride_cart(f0, f1, (-0.3, 6.35, 4.38), (-0.3, 7.35, 4.48), yaw=180.0)
    M.sit_ride_cart(f0, f1, ( 0.35, 5.65, 4.38), ( 0.35, 6.65, 4.48), yaw=180.0)
    d.sfx(f0 + d.sec(0.16), 'eye_pop', -1); d.sfx(f0 + d.sec(0.32), 'scream', -2)

    # 6 (1.7s): HEART MISSILE #1! Giant Girl hurls a Giant Glowing 3D Love-Heart straight at the helicopter!
    f0, f1 = d.add_shot(1.7, eye=(-5.2, 18.0, 2.85), look=(0.0, 23.5, 3.45), fov=52.0, roll=-4.0, dof_fstop=3.8)
    J.park_offstage(f0, loc=(-22.0, -22.0, -5.0))
    M.park_offstage(f0, loc=(-20.0, -22.0, -5.0))
    G.place(f0, (0.0, 24.0, 0.0), yaw=0.0)
    G.cast_love_magic(f0, f1, target_pos=(-1.8, 11.0, 4.5), beam_obj=hearts[0])
    d.sfx(f0 + d.sec(0.45), 'love_beam', -1)

    # 7 (1.7s): AERIAL BANK RIGHT! JJ banks the Red Helicopter hard right (`roll=22 deg`) dodging Heart Missile #1!
    f0, f1 = d.add_shot(1.7, eye=(4.6, 12.0, 4.8), look=(0.4, 8.5, 4.2), fov=50.0, roll=-6.0, dof_fstop=3.8)
    G.park_offstage(f0, loc=(22.0, -22.0, -5.0))
    stage.exempt_pair(jj, mikey, f0, f1)
    anim_hide(hearts[0], f0, True)
    hearts[0].location = (-0.5, 18.0, 4.4); hearts[0].keyframe_insert('location', frame=f0)
    hearts[0].location = (-2.4, 4.0, 4.0); hearts[0].keyframe_insert('location', frame=f1)
    anim_hide(hearts[0], f1 + 1, False)
    animate_helicopter(heli, f0, f1, (0.0, 7.0, 4.0), (2.6, 9.5, 4.4), yaw0=180.0, yaw1=162.0, roll0=0.0, roll1=22.0, rotor_rps=8.0)
    J.sit_ride_cart(f0, f1, (-0.3, 7.35, 4.48), (2.3, 9.85, 4.88), yaw=162.0, duck=True)
    M.sit_ride_cart(f0, f1, ( 0.35, 6.65, 4.48), (2.95, 9.15, 4.88), yaw=162.0, duck=True)
    d.sfx(f0 + d.sec(0.25), 'whip', -1); d.sfx(f0 + d.sec(0.60), 'whoosh', -1)

    # 8 (1.7s): AERIAL BANK LEFT! Heart Missile #2 streaks past the right skid as JJ whips the helicopter left!
    f0, f1 = d.add_shot(1.7, eye=(-4.6, 13.5, 4.8), look=(0.2, 10.5, 4.3), fov=50.0, roll=6.0, dof_fstop=3.8)
    stage.exempt_pair(jj, mikey, f0, f1)
    anim_hide(hearts[1], f0, True)
    hearts[1].location = (2.2, 19.0, 4.5); hearts[1].keyframe_insert('location', frame=f0)
    hearts[1].location = (3.2, 5.5, 4.1); hearts[1].keyframe_insert('location', frame=f1)
    anim_hide(hearts[1], f1 + 1, False)
    animate_helicopter(heli, f0, f1, (2.6, 9.5, 4.4), (-1.8, 11.2, 4.6), yaw0=162.0, yaw1=198.0, roll0=22.0, roll1=-22.0, rotor_rps=8.0)
    J.sit_ride_cart(f0, f1, (2.3, 9.85, 4.88), (-2.1, 11.55, 5.08), yaw=198.0, duck=True)
    M.sit_ride_cart(f0, f1, (2.95, 9.15, 4.88), (-1.45, 10.85, 5.08), yaw=198.0, duck=True)
    d.sfx(f0 + d.sec(0.25), 'whip', -1); d.sfx(f0 + d.sec(0.65), 'heart_chime', -2)

    # 9 (1.5s): Mikey gets a genius idea (`fx='exclaim'`) holding up a Giant Frosting Cake inside the cabin!
    f0, f1 = d.add_shot(1.5, eye=(-0.2, 13.5, 5.1), look=(-1.8, 11.2, 4.9), fov=40.0, roll=-3.0, dof_fstop=2.6)
    stage.exempt_pair(jj, mikey, f0, f1)
    animate_helicopter(heli, f0, f1, (-1.8, 11.2, 4.6), (-1.2, 12.0, 4.7), rotor_rps=7.8)
    M.face_expr(f0, eye='stars', mouth='happy_open', fx='exclaim')
    J.face_expr(f0, eye='normal', mouth='smug')
    J.sit_ride_cart(f0, f1, (-2.1, 11.55, 5.08), (-1.5, 12.35, 5.18), yaw=180.0)
    M.sit_ride_cart(f0, f1, (-1.45, 10.85, 5.08), (-0.85, 11.65, 5.18), yaw=180.0)
    d.sfx(f0 + d.sec(0.18), 'sparkle', -2)

    # 10 (1.7s): PIE IN THE FACE! Cake flies out of the helicopter & splats squarely onto Giant Girl's nose!
    f0, f1 = d.add_shot(1.7, eye=(5.4, 16.5, 4.6), look=(0.5, 21.5, 4.2), fov=50.0, roll=4.0, dof_fstop=3.8)
    J.park_offstage(f0, loc=(-22.0, -22.0, -5.0))
    M.park_offstage(f0, loc=(-20.0, -22.0, -5.0))
    G.place(f0, (0.0, 23.5, 0.0), yaw=0.0)
    anim_hide(pie, f0, True)
    pie.location = (-1.0, 12.5, 4.8); pie.keyframe_insert('location', frame=f0)
    pie.location = (0.0, 22.7, 4.85); pie.keyframe_insert('location', frame=f0 + d.sec(0.85))
    anim_hide(pie, f0 + d.sec(0.90), False)
    G.face_expr(f0 + d.sec(0.86), eye='squint', mouth='angry', fx='anger')
    G.react_pop(f0 + d.sec(0.86), f1, 'gasp_step_back')
    d.sfx(f0 + d.sec(0.20), 'whoosh', -2); d.sfx(f0 + d.sec(0.85), 'splat', -1)

    # 11 (1.5s): Mikey & JJ laugh so hard they let go of the controls (`"Hahaha!"`)!
    f0, f1 = d.add_shot(1.5, eye=(0.8, 14.2, 5.1), look=(-1.2, 12.2, 4.9), fov=40.0, roll=-3.0, dof_fstop=2.6)
    G.park_offstage(f0, loc=(22.0, -22.0, -5.0))
    stage.exempt_pair(jj, mikey, f0, f1)
    animate_helicopter(heli, f0, f1, (-1.2, 12.0, 4.7), (0.8, 12.8, 4.6), rotor_rps=7.5)
    J.face_expr(f0, eye='squint', mouth='happy_open')
    M.face_expr(f0, eye='squint', mouth='happy_open')
    J.sit_ride_cart(f0, f1, (-1.5, 12.35, 5.18), (0.5, 13.15, 5.08), yaw=180.0)
    M.sit_ride_cart(f0, f1, (-0.85, 11.65, 5.18), (1.15, 12.45, 5.08), yaw=180.0)
    d.sfx(f0 + d.sec(0.18), 'giggle', -2); d.sfx(f0 + d.sec(0.55), 'giggle', -2)

    # 12 (1.6s): ULTRA HEART MISSILE! Furious Giant Girl launches `SkyHeartMissile3` (2.1x MEGA HEART)!
    f0, f1 = d.shot_closeup(1.6, (0.0, 23.5, 0.0), actor_yaw=0.0, scale=2.85,
                            fill=0.45, yaw_off=14.0, fov=38.0, roll=-5.0, dof_fstop=2.4)
    J.park_offstage(f0, loc=(-22.0, -22.0, -5.0))
    M.park_offstage(f0, loc=(-20.0, -22.0, -5.0))
    G.place(f0, (0.0, 23.5, 0.0), yaw=0.0)
    G.face_expr(f0, eye='hearts', mouth='evil_grin', fx='hearts')
    G.cast_love_magic(f0, f1, target_pos=(0.8, 13.0, 4.8), beam_obj=hearts[2])
    d.sfx(f0 + d.sec(0.35), 'love_beam', -1); d.sfx(f0 + d.sec(0.55), 'heart_chime', -1)

    # 13 (1.8s): DIRECT TAIL-ROTOR HIT!! Mega Heart clips the helicopter's tail boom -> sparks & `MAYDAY!!` 3D text!
    f0, f1 = d.add_shot(1.8, eye=(-3.4, 10.5, 4.9), look=(0.8, 12.8, 4.6), fov=48.0, roll=6.0,
                        shake=0.35, shake_at=0.45, shake_dur=0.40, dof_fstop=3.4)
    G.park_offstage(f0, loc=(22.0, -22.0, -5.0))
    stage.exempt_pair(jj, mikey, f0, f1)
    anim_hide(hearts[2], f0, True)
    hearts[2].location = (0.4, 18.0, 4.8); hearts[2].keyframe_insert('location', frame=f0)
    hearts[2].location = (0.8, 9.4, 5.2); hearts[2].keyframe_insert('location', frame=f0 + d.sec(0.45))
    anim_hide(hearts[2], f0 + d.sec(0.50), False)
    animate_helicopter(heli, f0, f1, (0.8, 12.8, 4.6), (0.4, 13.8, 4.0), yaw0=180.0, yaw1=320.0, pitch0=0.0, pitch1=18.0, roll0=0.0, roll1=-22.0, rotor_rps=3.5)
    J.face_expr(f0 + d.sec(0.45), eye='popout', mouth='scream', fx='sweat')
    M.face_expr(f0 + d.sec(0.45), eye='popout', mouth='scream', fx='sweat')
    J.sit_ride_cart(f0, f1, (0.5, 13.15, 5.08), (0.1, 14.15, 4.48), yaw=320.0)
    M.sit_ride_cart(f0, f1, (1.15, 12.45, 5.08), (0.75, 13.45, 4.48), yaw=320.0)
    anim_pop_in(txt_mayday, f0 + d.sec(0.50), f1, loc=(0.2, 12.2, 5.6), scale=0.65, cam_eye=(-3.4, 10.5, 4.9), fps=FPS)
    d.sfx(f0 + d.sec(0.45), 'crash', -1); d.sfx(f0 + d.sec(0.55), 'alarm', -1); d.sfx(f0 + d.sec(0.75), 'scream', -2)

    # 14 (1.6s): Inside spinning cockpit — JJ & Mikey spin wildly with dizzy eyes & stars (`"Wait wait wait!!"`)!
    f0, f1 = d.add_shot(1.6, eye=(-1.8, 15.6, 4.5), look=(0.4, 13.8, 4.2), fov=42.0, roll=-12.0,
                        roll_end=12.0, shake=0.22, shake_at=0.10, shake_dur=0.60, dof_fstop=2.8)
    stage.exempt_pair(jj, mikey, f0, f1)
    animate_helicopter(heli, f0, f1, (0.4, 13.8, 4.0), (0.0, 14.8, 3.1), yaw0=320.0, yaw1=540.0, pitch0=18.0, pitch1=24.0, rotor_rps=2.8)
    J.face_expr(f0, eye='dizzy', mouth='scream', fx='stars')
    M.face_expr(f0, eye='dizzy', mouth='scream', fx='stars')
    J.sit_ride_cart(f0, f1, (0.1, 14.15, 4.48), (-0.3, 15.15, 3.58), yaw=180.0)
    M.sit_ride_cart(f0, f1, (0.75, 13.45, 4.48), (0.35, 14.45, 3.58), yaw=180.0)
    d.sfx(f0 + d.sec(0.15), 'alarm', -2); d.sfx(f0 + d.sec(0.65), 'slide_down', -1)

    # 15 (1.6s): Giant Girl gasps (`"Oops!!"`) covering her mouth with BOTH giant hands!
    f0, f1 = d.shot_closeup(1.6, (0.0, 23.5, 0.0), actor_yaw=0.0, scale=2.85,
                            fill=0.45, yaw_off=-12.0, fov=38.0, roll=3.0, dof_fstop=2.4)
    J.park_offstage(f0, loc=(-22.0, -22.0, -5.0))
    M.park_offstage(f0, loc=(-20.0, -22.0, -5.0))
    G.place(f0, (0.0, 23.5, 0.0), yaw=0.0)
    G.face_expr(f0, eye='hearts', mouth='gasp_o', fx='sweat')
    G.panic_scream(f0, f1, arms_wide=False, flap_mouth=False)
    d.sfx(f0 + d.sec(0.20), 'gasp', -2)

    # 16 (1.8s): Wide dramatic tailspin dive! Red Helicopter corkscrews down through the clouds toward Mosaic Helipad!
    f0, f1 = d.add_shot(1.8, eye=(-5.5, 9.0, 4.8), look=(0.0, 14.8, 2.5), fov=52.0,
                        look_end=(0.0, 16.5, -0.5), dof_fstop=4.2)
    G.park_offstage(f0, loc=(22.0, -22.0, -5.0))
    stage.exempt_pair(jj, mikey, f0, f1)
    animate_helicopter(heli, f0, f1, (0.0, 14.8, 3.1), (0.0, 16.8, -1.2), yaw0=0.0, yaw1=360.0, pitch0=24.0, pitch1=32.0, rotor_rps=2.5)
    J.sit_ride_cart(f0, f1, (-0.3, 15.15, 3.58), (-0.3, 17.15, -0.72), yaw=180.0)
    M.sit_ride_cart(f0, f1, (0.35, 14.45, 3.58), (0.35, 16.45, -0.72), yaw=180.0)
    d.sfx(f0 + d.sec(0.15), 'slide_down', -1); d.sfx(f0 + d.sec(1.15), 'crash', -1)

    music = [
        (0.0, 16.5, 'Carefree', -8.8),
        (16.5, 30.0, 'Run Amok', -8.5),
    ]
    return save_and_render_act('act5', d, music, width=width, height=height, samples=samples, render_video=render_video, stage=stage)


if __name__ == '__main__':
    w = int(os.environ.get('ACT_W', '1280'))
    h = int(os.environ.get('ACT_H', '720'))
    s = int(os.environ.get('ACT_SAMPLES', '6'))
    rv = os.environ.get('ACT_RENDER', '1') != '0'
    build_act5(width=w, height=h, samples=s, render_video=rv)
