"""Act 3 (2:00 - 2:56, 34 Ligabka Blender shots): ESCAPE #2 — NEON PINK LASER HALLWAY, LIMBO & SLIME PINBALL!
Rebuilt 100% on AI-Native Collision Stage (`stage.py`) + Living Cartoon Motion Engine (`motion.py`).
"""
import math
import os
import sys
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load_engine, build_laser_corridor, save_and_render_act

be = load_engine()
from blender_engine.render_setup import reset_scene, MaterialLibrary
from blender_engine.world import make_giant_cookie, make_comic_text, make_box
from blender_engine.rig import spawn_jj, spawn_mikey, spawn_love_sister
from blender_engine.anim import Director, anim_hide, anim_pop_in
from blender_engine.motion import ActorMotion


def build_act3(width=1280, height=720, samples=6, render_video=True):
    scene = reset_scene(fps=60, width=width, height=height, samples=samples, motion_blur=False)
    mats = MaterialLibrary('ligabka-clean')
    props = build_laser_corridor(mats)
    stage = props['stage']
    lasers = props['lasers']

    jj = spawn_jj(mats, 'JJ')
    mikey = spawn_mikey(mats, 'Mikey')
    sister = spawn_love_sister(mats, 'LoveSister', police=True, cured=False)
    for ac in (jj, mikey, sister):
        stage.register_actor(ac, radius=0.31, height=1.90)

    d = Director(scene, fps=60)
    J = ActorMotion(jj, stage, d, fps=60)
    M = ActorMotion(mikey, stage, d, fps=60)
    S = ActorMotion(sister, stage, d, fps=60)

    J.place(1, (-0.9, -2.0, 0.0), yaw=180.0, hold_before=False)
    M.place(1, (0.9, -2.2, 0.0), yaw=180.0, hold_before=False)
    S.park_offstage(1, loc=(16.0, -14.0, 0.0))

    test_cookie = make_giant_cookie(mats, (-0.5, 1.5, 1.2), scale=0.55, name='TestCookie')
    zap_cloud = make_box('ZapCloud', (0.0, 3.5, 1.05), (0.85, 0.85, 0.85), mats.neon_pink_laser())
    txt_esc2 = make_comic_text(mats, 'LASER TRAP!', (0.0, 2.5, 2.0), size=0.45, color=(1.0, 0.25, 0.65), name='TxtEsc2')
    txt_zap = make_comic_text(mats, 'ZAP!!', (0.2, 8.2, 1.9), size=0.48, color=(1.0, 0.15, 0.55), name='TxtZap')
    txt_ding = make_comic_text(mats, 'DING!', (2.2, 17.5, 2.6), size=0.46, color=(0.3, 1.0, 0.45), name='TxtDing')
    for o in (test_cookie, zap_cloud, txt_esc2, txt_zap, txt_ding):
        anim_hide(o, 1, False)

    # SHOT 1 (1.8s): Wide symmetrical view down sleek Laser Corridor as JJ & Mikey sprint in and SKID TO A STOP!
    f0, f1 = d.add_shot(1.8, eye=(0.0, -2.5, 1.55), look=(0.0, 8.0, 1.25), fov=52, roll=0,
                        shake=0.15, shake_at=0.65, shake_dur=0.25)
    J.walk_path(f0, f0 + 52, [(-0.9, 1.6, 0.0)], style='run', end_yaw=180.0)
    J.face_expr(f0 + 48, eye='popout', mouth='scream', fx='exclaim')
    J.react_pop(f0 + 54, f1, 'shock')
    M.walk_path(f0, f0 + 56, [(0.9, 1.6, 0.0)], style='run', end_yaw=180.0)
    M.face_expr(f0 + 48, eye='popout', mouth='scream', fx='exclaim')
    M.react_pop(f0 + 58, f1, 'shock')

    d.sfx(f0 + 48, 'laser_zap', -2); d.sfx(f0 + 52, 'alarm', -4)

    # SHOT 2 (1.6s): Low floor shot looking UP through glowing crisscrossing Neon Pink Lasers!
    f0, f1 = d.add_shot(1.6, eye=(-1.6, 2.0, 0.35), look=(0.4, 9.5, 1.45), fov=54, roll=-5,
                        eye_end=(1.6, 2.4, 0.45))
    d.sfx(f0 + 8, 'laser_zap', -4)

    # SHOT 3 (1.7s): Close-up 2-shot of JJ & Mikey's huge popout eyes trembling at the lasers!
    f0, f1 = d.add_shot(1.7, eye=(0.0, 3.1, 1.58), look=(0.0, 1.6, 1.58), fov=49, roll=6)
    J.place(f0, (-0.9, 1.6, 0.0), yaw=180.0)
    J.panic_scream(f0, f1, arms_wide=False, flap_mouth=True)
    M.place(f0, (0.9, 1.6, 0.0), yaw=180.0)
    M.panic_scream(f0, f1, arms_wide=True, flap_mouth=False)
    d.sfx(f0 + 8, 'eye_pop', -2); d.sfx(f0 + 36, 'gasp', -2)

    # SHOT 4 (1.8s): JJ tests the laser by tossing a Cookie straight into Beam #1 -> INSTANT PINK VAPORIZATION!
    f0, f1 = d.add_shot(1.8, eye=(-2.6, 2.2, 1.25), look=(0.2, 3.5, 1.15), fov=47, roll=-4,
                        shake=0.20, shake_at=0.55, shake_dur=0.22)
    J.place(f0, (-0.9, 1.6, 0.0), yaw=165.0)
    J.throw_prop(f0, f0 + 44, test_cookie, (-0.5, 1.9, 1.15), (0.0, 3.5, 1.05), arc_h=0.35, end_hide=True)
    J.react_pop(f0 + 46, f1, 'gasp_step_back')
    anim_pop_in(zap_cloud, f0 + 44, f0 + 72, loc=(0.0, 3.5, 1.05), scale=1.0)
    d.sfx(f0 + 44, 'laser_zap', -1); d.sfx(f0 + 48, 'random/explode1', -3)

    # SHOT 5 (1.4s): Mikey panics dramatically over the vaporized cookie!
    f0, f1 = d.add_shot(1.4, eye=(0.9, 3.0, 1.62), look=(0.9, 1.6, 1.60), fov=49, roll=-5)
    M.place(f0, (0.9, 1.6, 0.0), yaw=180.0)
    M.face_expr(f0, eye='squint', mouth='scream', fx='sweat')
    M.panic_scream(f0, f1, arms_wide=False, flap_mouth=True)
    d.sfx(f0 + 6, 'scream', -3)

    # SHOT 6 (1.6s): JJ smirks coolly, cracks knuckles — Mission Impossible LIMBO TIME!
    f0, f1 = d.add_shot(1.6, eye=(-0.9, 3.1, 1.55), look=(-0.9, 1.6, 1.55), fov=46, roll=4)
    J.place(f0, (-0.9, 1.6, 0.0), yaw=180.0)
    J.face_expr(f0, eye='normal', mouth='smug', fx='none')
    J.react_pop(f0, f1, 'karate_chop', look_at=(-0.9, 3.1, 1.55))
    d.sfx(f0 + 12, 'sparkle', -3)

    # SHOT 7 (2.1s): SLICK SLOW-MO SIDE ANGLE — JJ glides cleanly UNDER Beam #1 & Beam #2 in living LIMBO!
    f0, f1 = d.add_shot(2.1, eye=(-3.0, 4.5, 0.95), look=(0.0, 4.5, 0.95), fov=49, roll=-5,
                        eye_end=(-3.0, 6.8, 0.95), look_end=(0.0, 6.8, 0.95))
    J.place(f0, (-0.5, 2.5, 0.0), yaw=180.0)
    J.face_expr(f0, eye='normal', mouth='smug', fx='none')
    J.duck_limbo(f0, f1, [(-0.5, 6.6, 0.0)], end_yaw=180.0)
    d.sfx(f0 + 8, 'slide_up', -5); d.sfx(f0 + 68, 'whoosh', -4)

    # SHOT 8 (1.7s): JJ leaps gracefully OVER low Beam #3 (`z=0.65`) and cheers!
    f0, f1 = d.add_shot(1.7, eye=(2.4, 7.6, 0.85), look=(-0.3, 7.6, 1.25), fov=49, roll=6)
    J.place(f0, (-0.5, 6.6, 0.0), yaw=180.0)
    J.jump_to(f0 + 8, f0 + 64, (-0.5, 8.6, 0.0), height=1.25, end_yaw=180.0)
    J.face_expr(f0 + 66, eye='normal', mouth='happy_open', fx='none')
    J.cheer_dance(f0 + 66, f1)
    d.sfx(f0 + 8, 'boing', -3); d.sfx(f0 + 68, 'tada', -5)

    # SHOT 9 (1.6s): Mikey grins proudly and tries to copy JJ's limbo!
    f0, f1 = d.add_shot(1.6, eye=(0.8, 3.2, 1.48), look=(0.8, 1.8, 1.45), fov=47, roll=-5)
    M.place(f0, (0.6, 2.0, 0.0), yaw=180.0)
    M.face_expr(f0, eye='stars', mouth='tongue_silly', fx='none')
    M.duck_limbo(f0, f1, [(0.6, 2.9, 0.0)], end_yaw=180.0)
    d.sfx(f0 + 12, 'giggle', -4)

    # SHOT 10 (1.9s): SLAPSTICK GAG — Mikey's shell wobbles stuck under Beam #1 straining!
    f0, f1 = d.add_shot(1.9, eye=(2.8, 3.6, 0.95), look=(0.5, 3.5, 0.95), fov=46, roll=5,
                        shake=0.12, shake_at=0.4, shake_dur=0.8)
    M.place(f0, (0.5, 3.3, 0.0), yaw=180.0)
    M.face_expr(f0, eye='squint', mouth='scream', fx='sweat')
    M.duck_limbo(f0, f1, [(0.5, 3.55, 0.0), (0.5, 3.4, 0.0)], end_yaw=180.0)
    d.sfx(f0 + 20, 'boing', -4); d.sfx(f0 + 52, 'lava_bubble', -5)

    # SHOT 11 (1.7s): *ZAP!!* Mikey bumps pink Love Laser -> EXPLODES INTO PINK HEART EYES & LEVITATION!!
    eye11 = (-2.2, 4.8, 1.35)
    f0, f1 = d.add_shot(1.7, eye=eye11, look=(0.5, 3.6, 1.45), fov=51, roll=-6,
                        shake=0.23, shake_at=0.25, shake_dur=0.30)
    M.place(f0, (0.5, 3.6, 0.0), yaw=165.0)
    M.react_pop(f0, f0 + 16, 'shock')
    M.face_expr(f0 + 16, eye='hearts', mouth='happy_open', fx='hearts')
    M.love_float_drift(f0 + 18, f1, target_pos=(0.5, 3.8, 0.52), end_yaw=165.0)

    d.sfx(f0 + 12, 'laser_zap', -1); d.sfx(f0 + 20, 'heart_chime', -2)

    # SHOT 12 (1.8s): Hypnotized Mikey floats dreamily straight down the corridor toward screaming JJ!
    f0, f1 = d.add_shot(1.8, eye=(-0.5, 10.4, 1.55), look=(0.1, 6.2, 1.45), fov=51, roll=6)
    M.place(f0, (0.5, 4.5, 0.45), yaw=180.0)
    M.love_float_drift(f0, f1, target_pos=(0.3, 7.6, 0.50), end_yaw=180.0)
    J.place(f0, (-0.5, 8.8, 0.0), yaw=0.0)
    J.face_expr(f0, eye='panic_blue', mouth='scream', fx='sweat')
    J.panic_scream(f0, f1, arms_wide=True, flap_mouth=True)
    d.sfx(f0 + 8, 'heart_chime', -3); d.sfx(f0 + 40, 'scream', -3)

    # SHOT 13 (1.6s): JJ bonks hypnotized Mikey gently with a karate chop -> 3 GOLDEN DIZZY STARS RESET!!
    f0, f1 = d.add_shot(1.6, eye=(2.4, 8.6, 1.45), look=(-0.1, 8.4, 1.50), fov=46, roll=-6,
                        shake=0.21, shake_at=0.35, shake_dur=0.22)
    J.place(f0, (-0.8, 8.6, 0.0), yaw=85.0)
    J.react_pop(f0, f1, 'karate_chop', look_at=(0.4, 8.4, 1.5))
    M.place(f0, (0.3, 8.4, 0.42), yaw=-85.0)
    M.face_expr(f0 + 24, eye='dizzy', mouth='gasp_o', fx='stars')
    M.knockback_tumble(f0 + 20, f0 + 48, land_pos=(0.7, 8.4, 0.0), end_yaw=-85.0)
    M.dizzy_wobble(f0 + 50, f1, spin_turns=2.0)
    d.sfx(f0 + 30, 'dizzy', -2)

    # SHOT 14 (1.7s): JJ & cured Mikey sprint down toward the DOUBLE LASER WALL + HIGH WALL SWITCH!
    f0, f1 = d.add_shot(1.7, eye=(0.0, 10.2, 1.55), look=(0.8, 17.0, 1.85), fov=52, roll=0,
                        look_end=(2.8, 17.5, 2.55))
    J.place(f0, (-0.8, 9.8, 0.0), yaw=180.0)
    J.walk_path(f0, f1, [(-0.8, 12.6, 0.0)], style='run', end_yaw=180.0)
    M.place(f0, (0.7, 9.8, 0.0), yaw=180.0)
    M.face_expr(f0, eye='normal', mouth='tongue_silly', fx='none')
    M.walk_path(f0 + 8, f1, [(0.7, 12.6, 0.0)], style='run', end_yaw=180.0)
    d.sfx(f0 + 52, 'note/bell', -3)

    # SHOT 14B (1.7s): Mikey tries sneaking low under Laser #5 wiggling like a turtle!
    f0, f1 = d.add_shot(1.7, eye=(-2.6, 11.5, 0.55), look=(0.6, 11.5, 0.72), fov=49, roll=-5)
    M.place(f0, (0.6, 10.4, 0.0), yaw=180.0)
    M.face_expr(f0, eye='squint', mouth='tongue_silly', fx='sweat')
    M.walk_path(f0, f1, [(0.6, 12.2, 0.0)], style='sneak', end_yaw=180.0)

    # SHOT 14C (1.6s): *BOING!!* Mikey's shell taps Laser #5 — flipping backward dizzy!
    f0, f1 = d.add_shot(1.6, eye=(2.6, 11.2, 1.15), look=(0.5, 11.4, 1.10), fov=49, roll=5,
                        shake=0.19, shake_at=0.25, shake_dur=0.24)
    M.place(f0, (0.6, 11.6, 0.0), yaw=180.0)
    M.face_expr(f0 + 12, eye='popout', mouth='scream', fx='stars')
    M.jump_to(f0 + 8, f0 + 60, (0.6, 10.2, 0.0), height=1.15, end_yaw=180.0, spin_z=180.0)
    M.dizzy_wobble(f0 + 62, f1, spin_turns=1.5)
    d.sfx(f0 + 8, 'laser_zap', -2); d.sfx(f0 + 16, 'boing', -2); d.sfx(f0 + 56, 'dizzy', -3)

    # SHOT 14D (1.6s): JJ throws a spare Cookie STRAIGHT AT THE HIGH WALL SWITCH!
    f0, f1 = d.add_shot(1.6, eye=(-2.4, 12.6, 1.48), look=(0.0, 14.2, 1.55), fov=47, roll=-4)
    J.place(f0, (-0.8, 13.6, 0.0), yaw=145.0)
    J.face_expr(f0, eye='normal', mouth='smug', fx='exclaim')
    J.throw_prop(f0, f0 + 60, test_cookie, (-0.5, 13.8, 1.45), (3.3, 17.5, 2.65), arc_h=0.55, end_hide=False)

    # SHOT 14E (1.6s): *CLANG -> BOING!!* Cookie misses the switch by 1 inch & ricochets straight back!
    f0, f1 = d.add_shot(1.6, eye=(1.2, 15.0, 2.15), look=(3.4, 17.5, 2.55), fov=46, roll=6,
                        shake=0.15, shake_at=0.35, shake_dur=0.20)
    test_cookie.location = (3.3, 17.5, 2.65); test_cookie.keyframe_insert('location', frame=f0 + 16)
    test_cookie.location = (-0.8, 13.6, 1.68); test_cookie.keyframe_insert('location', frame=f1)
    d.sfx(f0 + 16, 'clang', -2); d.sfx(f0 + 24, 'boing', -2)

    # SHOT 14F (1.6s): *BONK!!* Ricocheted cookie smacks JJ right on the forehead -> dizzy wobble!
    f0, f1 = d.add_shot(1.6, eye=(0.8, 15.0, 1.55), look=(-0.8, 13.6, 1.55), fov=47, roll=-5,
                        shake=0.23, shake_at=0.28, shake_dur=0.25)
    anim_hide(test_cookie, f0 + 24, False)
    J.place(f0, (-0.8, 13.6, 0.0), yaw=165.0)
    J.idle_alive(f0, f0 + 18)
    J.face_expr(f0 + 20, eye='dizzy', mouth='scream', fx='stars')
    J.dizzy_wobble(f0 + 20, f1, spin_turns=2.5)
    d.sfx(f0 + 20, 'bonk', -1); d.sfx(f0 + 28, 'dizzy', -2)

    # SHOT 14G (1.5s): Mikey bounces laughing uncontrollably pointing at dizzy JJ!
    f0, f1 = d.add_shot(1.5, eye=(-0.8, 15.2, 1.48), look=(0.7, 13.6, 1.42), fov=47, roll=5)
    M.place(f0, (0.7, 13.6, 0.0), yaw=-150.0)
    M.face_expr(f0, eye='stars', mouth='tongue_silly', fx='none')
    M.cheer_dance(f0, f1)
    d.sfx(f0 + 8, 'giggle', -2)

    # SHOT 14H (1.6s): JJ shakes off dizzy stars, spots glowing GREEN SLIME BLOCK (`exclaim`!)!
    f0, f1 = d.add_shot(1.6, eye=(0.4, 15.2, 1.48), look=(-0.8, 13.6, 1.50), fov=46, roll=-4)
    J.place(f0, (-0.8, 13.6, 0.0), yaw=150.0)
    J.face_expr(f0, eye='stars', mouth='smug', fx='exclaim')
    J.react_pop(f0, f1, 'point_excite', look_at=(-1.8, 14.5, 0.6))
    d.sfx(f0 + 12, 'sparkle', -2)

    # SHOT 14I (1.5s): Behind them — Sister sprints into corridor with glowing red eyes!!
    f0, f1 = d.add_shot(1.5, eye=(0.0, 6.5, 1.25), look=(0.0, 0.5, 1.45), fov=52, roll=6,
                        shake=0.12, shake_at=0.2, shake_dur=0.6)
    S.place(f0, (0.0, -3.5, 0.0), yaw=180.0)
    S.face_expr(f0, eye='red_glow', mouth='angry', fx='anger')
    S.walk_path(f0, f1, [(0.0, 0.5, 0.0)], style='run', end_yaw=180.0)
    d.sfx(f0 + 8, 'alarm', -3); d.sfx(f0 + 36, 'note/bassattack', -3)

    # SHOT 15 (1.5s): Tight close-up on the HIGH Laser Off Switch + green bouncy SLIME BLOCK!
    f0, f1 = d.add_shot(1.5, eye=(0.8, 12.6, 1.35), look=(-1.8, 14.5, 0.65), fov=47, roll=5,
                        look_end=(3.4, 17.5, 2.65))
    d.sfx(f0 + 8, 'sparkle', -3)

    # SHOT 16 (1.6s): JJ grins pointing at Slime Block — Mikey trembles terrified!
    f0, f1 = d.add_shot(1.6, eye=(0.2, 15.6, 1.55), look=(-0.1, 13.8, 1.58), fov=47, roll=-6)
    J.place(f0, (-0.8, 13.8, 0.0), yaw=165.0)
    J.face_expr(f0, eye='normal', mouth='smug', fx='exclaim')
    J.react_pop(f0, f1, 'point_excite', look_at=(-1.8, 14.5, 0.6))
    M.place(f0, (0.6, 13.8, 0.0), yaw=-150.0)
    M.face_expr(f0, eye='popout', mouth='scream', fx='sweat')
    M.panic_scream(f0, f1, arms_wide=False, flap_mouth=True)
    d.sfx(f0 + 8, 'eye_pop', -2); d.sfx(f0 + 28, 'gasp', -2)

    # SHOT 17 (1.8s): BOING!! Mikey jumps ON TOP of Slime Block (`z=1.06`) — launches skyward!
    f0, f1 = d.add_shot(1.8, eye=(1.2, 12.2, 0.95), look=(-1.6, 14.6, 1.55), fov=52, roll=5,
                        shake=0.19, shake_at=0.30, shake_dur=0.25)
    stage.exempt_actor(mikey, f0, f1, 'slime')
    J.place(f0, (-0.8, 12.6, 0.0), yaw=165.0)
    J.idle_alive(f0, f1, look_at=(-1.8, 14.5, 2.0))
    M.place(f0, (0.4, 13.8, 0.0), yaw=-75.0)
    M.jump_to(f0, f0 + 28, (-1.8, 14.5, 1.06), height=0.8, end_yaw=-90.0)
    M.face_expr(f0 + 28, eye='popout', mouth='scream', fx='none')
    M.jump_to(f0 + 28, f1, (-2.8, 15.8, 2.65), height=1.2, end_yaw=60.0, spin_z=180.0)
    d.sfx(f0 + 26, 'slime_bounce', -1); d.sfx(f0 + 32, 'scream', -3)

    # SHOT 18 (1.9s): PINBALL MIKEY!! Bounces off left wall -> SMACKS HIGH LASER SWITCH -> ALL LASERS OFF!
    eye18 = (-1.2, 14.2, 1.85)
    f0, f1 = d.add_shot(1.9, eye=eye18, look=(3.2, 17.5, 2.60), fov=52, roll=-6,
                        shake=0.25, shake_at=0.65, shake_dur=0.28)
    J.place(f0, (-2.6, 12.6, 0.0), yaw=180.0); J.idle_alive(f0, f1)
    M.place(f0, (-2.8, 15.8, 2.65), yaw=90.0)
    M.jump_to(f0, f0 + 56, (3.0, 17.5, 2.45), height=1.1, end_yaw=90.0, spin_z=180.0)
    M.knockback_tumble(f0 + 56, f1, land_pos=(1.6, 17.5, 0.0), end_yaw=0.0)
    props['sw_cap'].location = (0, 0.09, 0); props['sw_cap'].keyframe_insert('location', frame=f0 + 48)
    props['sw_cap'].location = (0, 0.02, 0); props['sw_cap'].keyframe_insert('location', frame=f0 + 60)
    for lb in lasers:
        anim_hide(lb, f0 + 60, False)

    d.sfx(f0 + 4, 'boing', -3); d.sfx(f0 + 58, 'tada', -1)

    # SHOT 19 (1.6s): Wide celebratory hallway shot — ALL LASERS OFF! JJ sprints up cheering while Mikey wobbles dizzy!
    f0, f1 = d.add_shot(1.6, eye=(0.0, 13.5, 1.55), look=(0.0, 19.5, 1.45), fov=52, roll=0)
    J.place(f0, (-0.8, 14.5, 0.0), yaw=180.0)
    J.walk_path(f0, f1, [(-0.5, 18.2, 0.0)], style='run', end_yaw=180.0)
    M.place(f0, (1.6, 17.5, 0.0), yaw=0.0)
    M.face_expr(f0, eye='dizzy', mouth='tongue_silly', fx='stars')
    M.dizzy_wobble(f0, f1, spin_turns=2.0)
    d.sfx(f0 + 8, 'tada', -3)

    # SHOT 20 (1.8s): Dark Love Sister charges down the corridor with glowing RED EYES!
    f0, f1 = d.add_shot(1.8, eye=(0.6, 5.2, 1.15), look=(0.0, 1.0, 1.55), fov=51, roll=-5,
                        punch=0.12, punch_at=0.25)
    S.place(f0, (0.0, -2.5, 0.0), yaw=180.0)
    S.face_expr(f0, eye='red_glow', mouth='angry', fx='anger')
    S.walk_path(f0, f1, [(0.0, 3.5, 0.0)], style='run', end_yaw=180.0)
    d.sfx(f0 + 8, 'alarm', -3); d.sfx(f0 + 24, 'note/bassattack', -3)

    # SHOT 21 (1.6s): JJ panics urging Mikey toward the glowing exit doorway!
    f0, f1 = d.add_shot(1.6, eye=(-2.0, 19.5, 1.35), look=(0.4, 18.0, 1.45), fov=49, roll=6)
    J.place(f0, (-0.6, 18.2, 0.0), yaw=180.0)
    J.face_expr(f0, eye='panic_blue', mouth='scream', fx='sweat')
    J.panic_scream(f0, f1, arms_wide=True, flap_mouth=True)
    M.place(f0, (1.1, 18.0, 0.0), yaw=180.0)
    M.face_expr(f0, eye='normal', mouth='tongue_silly', fx='none')
    M.star_amazed_bounce(f0, f1)
    d.sfx(f0 + 8, 'gasp', -3)

    # SHOT 22 (1.9s): Low-angle chase — JJ & Mikey rocket into the glowing white North Doorway while Sister chases!
    f0, f1 = d.add_shot(1.9, eye=(0.0, 17.5, 0.75), look=(0.0, 22.0, 1.45), fov=54, roll=-4,
                        eye_end=(0.0, 19.2, 0.95))
    stage.exempt_actor(jj, f0, f1, 'wall')
    stage.exempt_actor(mikey, f0, f1, 'wall')
    J.place(f0, (-0.5, 18.4, 0.0), yaw=180.0)
    J.walk_path(f0, f0 + 68, [(-0.4, 23.2, 0.0)], style='run', end_yaw=180.0, ignore_tags=('wall',))
    J.park_offstage(f0 + 72, loc=(-16.0, 24.0, 0.0))
    M.place(f0, (0.7, 18.2, 0.0), yaw=180.0)
    M.walk_path(f0 + 8, f0 + 76, [(0.4, 23.2, 0.0)], style='run', end_yaw=180.0, ignore_tags=('wall',))
    M.park_offstage(f0 + 80, loc=(16.0, 24.0, 0.0))
    S.place(f0, (0.0, 9.5, 0.0), yaw=180.0)
    S.walk_path(f0, f1, [(0.0, 16.5, 0.0)], style='run', end_yaw=180.0)
    d.sfx(f0 + 12, 'whoosh', -3); d.sfx(f0 + 48, 'door_slam', -2)

    # SHOT 23 (1.7s): Sister sprints straight into the closed security doorway -> *BONK!*
    f0, f1 = d.add_shot(1.7, eye=(-2.2, 19.6, 1.45), look=(0.0, 21.8, 1.50), fov=49, roll=5,
                        shake=0.23, shake_at=0.45, shake_dur=0.25)
    S.place(f0, (0.0, 17.2, 0.0), yaw=180.0)
    S.walk_path(f0, f0 + 40, [(0.0, 21.3, 0.0)], style='run', end_yaw=180.0)
    S.face_expr(f0 + 40, eye='dizzy', mouth='scream', fx='stars')
    S.knockback_tumble(f0 + 40, f0 + 68, land_pos=(0.0, 20.3, 0.0), end_yaw=180.0)
    S.dizzy_wobble(f0 + 70, f1, spin_turns=2.0)
    d.sfx(f0 + 44, 'dizzy', -2)

    # SHOT 24 (1.6s): Close-up on Sister furious pulling the Door Lever!
    f0, f1 = d.add_shot(1.6, eye=(-1.6, 18.2, 1.48), look=(-3.4, 19.5, 1.45), fov=46, roll=-6)
    S.place(f0, (-2.7, 19.5, 0.0), yaw=-90.0)
    S.face_expr(f0, eye='red_glow', mouth='angry', fx='anger')
    S.pull_lever(f0, f1, stage.add_anchor('door_lev', (-2.7, 19.5, 0.0), yaw=-90.0), props['lev_piv'], flip=True)
    d.sfx(f0 + 40, 'evil_laugh', -3)

    # SHOT 25 (1.8s): High ceiling CCTV angle watching Sister stomp out through the glowing exit into Act 4!
    f0, f1 = d.add_shot(1.8, eye=(2.8, 16.5, 3.65), look=(0.0, 21.8, 1.35), fov=51, roll=4)
    stage.exempt_actor(sister, f0, f1, 'wall')
    S.place(f0, (-2.2, 19.5, 0.0), yaw=135.0)
    S.walk_path(f0, f1, [(0.0, 21.0, 0.0), (0.0, 23.2, 0.0)], style='run', end_yaw=180.0, ignore_tags=('wall',))
    d.sfx(f0 + 48, 'note/bassattack', -3)

    music = [
        (0.0, 26.0, 'Sneaky Adventure', -9.0),
        (26.0, 58.0, 'Hyperfun', -9.0),
    ]
    return save_and_render_act('act3', d, music, width=width, height=height, samples=samples, render_video=render_video, stage=stage)


if __name__ == '__main__':
    w = int(os.environ.get('ACT_W', '1280'))
    h = int(os.environ.get('ACT_H', '720'))
    s = int(os.environ.get('ACT_SAMPLES', '6'))
    rv = os.environ.get('ACT_RENDER', '1') != '0'
    build_act3(width=w, height=h, samples=s, render_video=rv)
