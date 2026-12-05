"""Act 7 (~48s, 27 Ligabka Blender shots): SUNLIT COURTYARD SHOWDOWN, MEGA LOVE CURSE BOSS & HEART-TENNIS RALLY!
Rebuilt 100% on AI-Native Collision Stage (`stage.py`) + Living Cartoon Motion Engine (`motion.py`).
"""
import math
import os
import sys
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load_engine, build_sunlit_courtyard, save_and_render_act

be = load_engine()
from blender_engine.render_setup import reset_scene, MaterialLibrary
from blender_engine.world import make_heart_3d, make_comic_text, make_box, make_cardboard_box
from blender_engine.rig import spawn_jj, spawn_mikey, spawn_love_sister, spawn_guard, spawn_wolf_warden
from blender_engine.anim import Director, anim_hide, anim_pop_in
from blender_engine.motion import ActorMotion


def build_act7(width=1280, height=720, samples=6, render_video=True):
    scene = reset_scene(fps=60, width=width, height=height, samples=samples, motion_blur=False)
    mats = MaterialLibrary('ligabka-clean')
    props = build_sunlit_courtyard(mats)
    stage = props['stage']

    jj = spawn_jj(mats, 'JJ')
    mikey = spawn_mikey(mats, 'Mikey')
    sister = spawn_love_sister(mats, 'LoveSister', police=False, cured=False, scale=1.12)
    guard = spawn_guard(mats, 'Guard', scale=1.06)
    wolf = spawn_wolf_warden(mats, 'WolfBackup', scale=1.20)
    for ac in (jj, mikey, sister, guard, wolf):
        stage.register_actor(ac, radius=0.31, height=1.90)

    d = Director(scene, fps=60)
    J = ActorMotion(jj, stage, d, fps=60)
    M = ActorMotion(mikey, stage, d, fps=60)
    S = ActorMotion(sister, stage, d, fps=60)
    G = ActorMotion(guard, stage, d, fps=60)
    W = ActorMotion(wolf, stage, d, fps=60)

    J.place(1, (-0.9, -8.0, 0.0), yaw=180.0, hold_before=False)
    M.place(1, (0.9, -8.2, 0.0), yaw=180.0, hold_before=False)
    S.park_offstage(1, loc=(0.0, 28.0, 0.0))
    G.place(1, (4.8, 4.2, 0.0), yaw=-45.0, hold_before=False)
    W.park_offstage(1, loc=(-18.0, 5.2, 0.0))

    gate_l = props['gate_l']; gate_r = props['gate_r']
    crystal = props['crystal']
    anim_hide(props['tnt'], 1, False)
    anim_hide(props['slime'], 1, False)

    shield = make_box('SlimeShield', (0, 0, 0), (0.85, 0.14, 0.95), mats.solid('ShieldSlime', (0.34, 0.88, 0.26), roughness=0.14, alpha=0.65))
    shield.parent = mikey.hand_r
    shield.location = (0, -0.18, 0.0)
    anim_hide(shield, 1, False)

    heart_b = make_heart_3d(mats, loc=(0, 6.0, 2.2), scale=0.95, color=(1.0, 0.04, 0.42), emission=2.8, name='BossHeart')
    heart_g = make_heart_3d(mats, loc=(0, 6.0, 2.2), scale=0.80, color=(1.0, 0.04, 0.42), emission=2.8, name='StrayHeart')
    make_cardboard_box(mats, (5.4, 1.8, 0.0), name='BoxCrush')
    txt_free = make_comic_text(mats, 'FREEDOM!!', (0.0, -2.5, 2.4), size=0.52, color=(0.35, 1.0, 0.45), name='TxtFree')
    txt_boss = make_comic_text(mats, 'BOSS MODE!!', (0.0, 4.5, 3.3), size=0.54, color=(1.0, 0.18, 0.58), name='TxtBoss7')
    txt_boing = make_comic_text(mats, 'BOING!!', (0.5, 1.5, 2.2), size=0.50, color=(0.38, 1.0, 0.30), name='TxtBoing7')
    for o in (heart_b, heart_g, txt_free, txt_boss, txt_boing):
        anim_hide(o, 1, False)

    gate_l.rotation_euler = (0, 0, 1.35); gate_l.keyframe_insert('rotation_euler', frame=1)
    gate_r.rotation_euler = (0, 0, math.pi - 1.35); gate_r.keyframe_insert('rotation_euler', frame=1)

    # SHOT 1 (2.0s): SUNLIT OUTDOOR REVEAL! JJ & Mikey burst out into the sunlit Courtyard (`FREEDOM!!`)!
    f0, f1 = d.add_shot(2.0, eye=(0.0, -9.5, 2.2), look=(0.0, 6.5, 2.0), fov=52, roll=0,
                        eye_end=(0.0, -6.5, 1.85))
    J.face_expr(f0, eye='stars', mouth='happy_open', fx='none')
    J.walk_path(f0, f1, [(-0.9, -2.5, 0.0)], style='run', end_yaw=180.0)
    M.face_expr(f0, eye='stars', mouth='happy_open', fx='none')
    M.walk_path(f0 + 8, f1, [(0.9, -2.5, 0.0)], style='run', end_yaw=180.0)

    d.sfx(f0 + 8, 'tada', -2); d.sfx(f0 + 48, 'giggle', -3)

    # SHOT 2 (1.7s): Slow-mo joyful sprint side-by-side toward the wide-open Escape Gate!
    f0, f1 = d.add_shot(1.7, eye=(3.8, 1.2, 1.25), look=(0.0, -1.5, 1.35), fov=49, roll=-4)
    J.walk_path(f0, f1, [(-0.9, 1.8, 0.0)], style='run', end_yaw=180.0)
    M.walk_path(f0, f1, [(0.9, 1.8, 0.0)], style='run', end_yaw=180.0)

    # SHOT 3 (1.8s): *CLANG!! BOOM!!* BOTH GIANT ESCAPE GATES SLAM SHUT RIGHT IN FRONT OF THEM!!
    f0, f1 = d.add_shot(1.8, eye=(0.0, 2.2, 1.65), look=(0.0, 8.3, 2.25), fov=52, roll=5,
                        shake=0.30, shake_at=0.25, shake_dur=0.40)
    gate_l.rotation_euler = (0, 0, 1.35); gate_l.keyframe_insert('rotation_euler', frame=f0 + 4)
    gate_l.rotation_euler = (0, 0, 0.0);  gate_l.keyframe_insert('rotation_euler', frame=f0 + 20)
    gate_r.rotation_euler = (0, 0, math.pi - 1.35); gate_r.keyframe_insert('rotation_euler', frame=f0 + 4)
    gate_r.rotation_euler = (0, 0, math.pi);        gate_r.keyframe_insert('rotation_euler', frame=f0 + 20)
    d.sfx(f0 + 16, 'door_slam', -1); d.sfx(f0 + 20, 'clang', -1); d.sfx(f0 + 24, 'note/bassattack', -1)

    # SHOT 4 (2.0s): MEGA LOVE CURSE BOSS REVEAL!! Boss Sister levitates down from gatehouse (`BOSS MODE!!`)!
    eye4 = (2.4, 1.2, 1.05)
    f0, f1 = d.add_shot(2.0, eye=eye4, look=(0.0, 5.8, 3.05), fov=54, roll=-6,
                        look_end=(0.0, 5.8, 2.35), shake=0.17, shake_at=0.4, shake_dur=0.5)
    S.place(f0, (0.0, 5.8, 4.8), yaw=0.0)
    S.face_expr(f0, eye='hearts', mouth='evil_grin', fx='none')
    S.love_float_drift(f0, f1, target_pos=(0.0, 5.8, 1.55), end_yaw=0.0)

    d.sfx(f0 + 8, 'love_beam', -1); d.sfx(f0 + 36, 'evil_laugh', -2); d.sfx(f0 + 56, 'heart_chime', -2)

    # SHOT 5 (1.5s): Double bulging POP-OUT BLOODSHOT EYES on JJ & Mikey staring UP at levitating Boss Sister!
    f0, f1 = d.add_shot(1.5, eye=(0.0, 3.8, 1.65), look=(0.0, 1.8, 1.55), fov=52, roll=6, punch=0.12, punch_at=0.20)
    J.place(f0, (-0.9, 1.8, 0.0), yaw=180.0)
    J.face_expr(f0, eye='popout', mouth='scream', fx='sweat')
    J.panic_scream(f0, f1, arms_wide=False, look_at=(0.0, 5.8, 3.0), flap_mouth=True)
    M.place(f0, (0.9, 1.8, 0.0), yaw=180.0)
    M.face_expr(f0, eye='popout', mouth='scream', fx='exclaim')
    M.panic_scream(f0, f1, arms_wide=True, look_at=(0.0, 5.8, 3.0), flap_mouth=False)
    d.sfx(f0 + 4, 'eye_pop', -1); d.sfx(f0 + 12, 'scream', -2)

    # SHOT 6 (1.8s): High-angle look UP at glowing MEGA LOVE CRYSTAL spinning atop the Gatehouse!
    f0, f1 = d.add_shot(1.8, eye=(-3.5, 2.5, 2.2), look=(0.0, 8.3, 7.2), fov=46, roll=-5, fov_end=38)
    crystal.rotation_euler = (0, 0, 0); crystal.keyframe_insert('rotation_euler', frame=f0)
    crystal.rotation_euler = (0, 0, 6.28); crystal.keyframe_insert('rotation_euler', frame=f1)
    d.sfx(f0 + 8, 'heart_chime', -2); d.sfx(f0 + 40, 'note/bell', -3)

    # SHOT 7 (1.8s): Boss Sister fires GIANT GLOWING PINK HEART #1 straight down at JJ & Mikey!
    f0, f1 = d.add_shot(1.8, eye=(-2.8, 3.2, 2.2), look=(0.0, 5.8, 2.3), fov=49, roll=6,
                        shake=0.17, shake_at=0.35, shake_dur=0.25)
    S.place(f0, (0.0, 5.8, 1.55), yaw=0.0)
    S.cast_love_magic(f0, f1, target_pos=(0.8, 1.5, 1.45), beam_obj=heart_b)

    # SHOT 8 (1.7s): JJ dives left — Mikey whips out GREEN SLIME SHIELD and bounces Heart RIGHT BACK!!
    eye8 = (-2.2, -1.2, 1.35)
    f0, f1 = d.add_shot(1.7, eye=eye8, look=(0.8, 1.6, 1.35), fov=49, roll=-6,
                        shake=0.23, shake_at=0.40, shake_dur=0.25)
    anim_hide(shield, f0, True)
    J.place(f0, (-0.9, 1.8, 0.0), yaw=120.0)
    J.jump_to(f0 + 4, f0 + 52, (-3.2, 1.0, 0.0), height=0.95, end_yaw=120.0)
    J.idle_alive(f0 + 54, f1)
    M.place(f0, (0.9, 1.5, 0.0), yaw=180.0)
    M.face_expr(f0, eye='normal', mouth='angry', fx='anger')
    M.react_pop(f0, f1, 'karate_chop', look_at=(0.0, 5.8, 2.3))
    anim_hide(heart_b, f0, True)
    heart_b.location = (0.8, 2.4, 1.45); heart_b.keyframe_insert('location', frame=f0)
    heart_b.location = (0.8, 1.75, 1.45); heart_b.keyframe_insert('location', frame=f0 + 28)
    heart_b.location = (0.0, 5.6, 2.35); heart_b.keyframe_insert('location', frame=f1)

    d.sfx(f0 + 26, 'slime_bounce', -1); d.sfx(f0 + 32, 'boing', -1)

    # SHOT 9 (1.6s): HEART-TENNIS RALLY! Boss Sister swats the heart RIGHT BACK!
    f0, f1 = d.add_shot(1.6, eye=(2.8, 3.8, 2.2), look=(0.0, 5.8, 2.3), fov=49, roll=5,
                        shake=0.17, shake_at=0.45, shake_dur=0.2)
    S.face_expr(f0, eye='red_glow', mouth='angry', fx='anger')
    S.react_pop(f0, f1, 'karate_chop', look_at=(0.9, 1.6, 1.45))
    heart_b.location = (0.0, 5.0, 2.35); heart_b.keyframe_insert('location', frame=f0 + 28)
    heart_b.location = (0.9, 1.6, 1.45); heart_b.keyframe_insert('location', frame=f1)
    d.sfx(f0 + 28, 'crash', -1)

    # SHOT 10 (1.6s): Mikey smacks it BACK AGAIN faster — ping-pong tennis rhythm!
    f0, f1 = d.add_shot(1.6, eye=(-2.0, -0.5, 1.45), look=(0.9, 1.6, 1.45), fov=49, roll=-5,
                        shake=0.19, shake_at=0.35, shake_dur=0.2)
    M.face_expr(f0, eye='stars', mouth='happy_open', fx='none')
    M.react_pop(f0, f1, 'karate_chop', look_at=(0.0, 5.5, 2.35))
    heart_b.location = (0.9, 1.8, 1.45); heart_b.keyframe_insert('location', frame=f0 + 24)
    heart_b.location = (0.0, 5.5, 2.35); heart_b.keyframe_insert('location', frame=f1)
    d.sfx(f0 + 24, 'slime_bounce', -1)

    # SHOT 11 (1.5s): Stray Pink Heart zips sideways straight into the patrolling GUARD!!
    f0, f1 = d.add_shot(1.5, eye=(0.0, 1.8, 1.65), look=(4.8, 4.0, 1.45), fov=51, roll=6,
                        shake=0.17, shake_at=0.55, shake_dur=0.25)
    anim_hide(heart_b, f0, False); anim_hide(heart_g, f0, True)
    heart_g.location = (0.4, 5.2, 2.2); heart_g.keyframe_insert('location', frame=f0)
    heart_g.location = (4.8, 4.2, 1.55); heart_g.keyframe_insert('location', frame=f0 + 36)
    anim_hide(heart_g, f0 + 38, False)
    G.place(f0, (4.8, 4.2, 0.0), yaw=-45.0)
    G.idle_alive(f0, f0 + 34)
    G.face_expr(f0 + 36, eye='hearts', mouth='happy_open', fx='hearts')
    G.love_float_drift(f0 + 36, f1, target_pos=(4.9, 3.6, 0.35), end_yaw=-15.0)
    d.sfx(f0 + 8, 'whoosh', -2); d.sfx(f0 + 36, 'eye_pop', -1); d.sfx(f0 + 40, 'heart_chime', -1)

    # SHOT 12 (1.9s): HILARIOUS SIDE GAG — Love-Cursed Guard floats down and swoons over a CARDBOARD BOX!!
    f0, f1 = d.add_shot(1.9, eye=(2.4, 0.6, 1.35), look=(5.2, 2.2, 1.15), fov=46, roll=-5)
    G.place(f0, (4.9, 3.4, 0.25), yaw=-15.0)
    G.face_expr(f0, eye='hearts', mouth='happy_open', fx='hearts')
    G.love_float_drift(f0, f0 + 56, target_pos=(5.2, 2.7, 0.0), end_yaw=0.0)
    G.react_pop(f0 + 58, f1, 'heart_swoon', look_at=(5.4, 1.8, 0.6))
    d.sfx(f0 + 12, 'villager', -2); d.sfx(f0 + 48, 'heart_chime', -2)

    # SHOT 12B (1.7s): BACKUP VILLAIN ARRIVES!! Wolf Warden leaps in from the west tower roaring angrily!
    f0, f1 = d.add_shot(1.7, eye=(-1.2, 2.4, 1.35), look=(-4.6, 3.8, 1.55), fov=49, roll=5,
                        shake=0.17, shake_at=0.25, shake_dur=0.22)
    W.place(f0, (-5.8, 5.2, 0.0), yaw=40.0)
    W.face_expr(f0, eye='red_glow', mouth='angry', fx='anger')
    W.jump_to(f0, f0 + 44, (-4.4, 3.4, 0.0), height=1.25, end_yaw=40.0)
    W.villain_menace_laugh(f0 + 46, f1, look_at=(-1.2, 2.4, 1.35))
    d.sfx(f0 + 12, 'evil_laugh', -1); d.sfx(f0 + 44, 'note/bassattack', -2)

    # SHOT 12C (1.6s): Stray Pink Heart zaps WOLF WARDEN -> instant heart eyes!
    f0, f1 = d.add_shot(1.6, eye=(-0.6, -0.8, 1.35), look=(-4.2, 3.2, 1.45), fov=51, roll=-6,
                        shake=0.17, shake_at=0.55, shake_dur=0.22)
    anim_hide(heart_g, f0, True)
    heart_g.location = (0.8, 1.6, 1.45); heart_g.keyframe_insert('location', frame=f0)
    heart_g.location = (-4.4, 3.4, 1.65); heart_g.keyframe_insert('location', frame=f0 + 36)
    anim_hide(heart_g, f0 + 38, False)
    W.face_expr(f0 + 36, eye='hearts', mouth='happy_open', fx='hearts')
    W.love_float_drift(f0 + 36, f1, target_pos=(-3.8, 3.4, 0.40), end_yaw=65.0)
    d.sfx(f0 + 8, 'slime_bounce', -2); d.sfx(f0 + 36, 'eye_pop', -1); d.sfx(f0 + 40, 'heart_chime', -1)

    # SHOT 12D (1.9s): COMEDY GOLD — Love-Cursed Wolf Warden floats over to swoon beside Guard & Cardboard Box!
    f0, f1 = d.add_shot(1.9, eye=(1.8, -0.8, 1.45), look=(4.6, 2.4, 1.35), fov=47, roll=5)
    W.place(f0, (2.6, 3.2, 0.45), yaw=70.0)
    W.love_float_drift(f0, f0 + 64, target_pos=(4.1, 2.7, 0.0), end_yaw=75.0)
    W.react_pop(f0 + 66, f1, 'heart_swoon')
    G.place(f0, (5.3, 2.6, 0.0), yaw=-45.0)
    G.cheer_dance(f0, f1)
    d.sfx(f0 + 12, 'heart_chime', -2); d.sfx(f0 + 48, 'giggle', -3)

    # SHOT 12E (1.6s): Boss Sister stares down at her two hopeless minions facepalming in rage!
    f0, f1 = d.add_shot(1.6, eye=(1.2, 3.2, 2.35), look=(0.0, 5.8, 2.55), fov=46, roll=-6)
    S.place(f0, (0.0, 5.8, 1.55), yaw=35.0)
    S.face_expr(f0, eye='red_glow', mouth='scream', fx='anger')
    S.panic_scream(f0, f1, arms_wide=False, flap_mouth=True)
    d.sfx(f0 + 12, 'note/bassattack', -2)

    # SHOT 13 (1.6s): JJ & Mikey pause mid-battle blinking with deadpan `?` icons!
    f0, f1 = d.add_shot(1.6, eye=(-0.8, 3.6, 1.48), look=(-0.8, 1.4, 1.48), fov=47, roll=0)
    J.place(f0, (-1.8, 1.4, 0.0), yaw=145.0)
    J.face_expr(f0, eye='normal', mouth='gasp_o', fx='question')
    J.idle_alive(f0, f1, look_at=(4.8, 2.6, 1.4))
    M.place(f0, (0.2, 1.4, 0.0), yaw=130.0)
    M.face_expr(f0, eye='normal', mouth='tongue_silly', fx='question')
    M.idle_alive(f0, f1, look_at=(4.8, 2.6, 1.4))
    d.sfx(f0 + 12, 'note/banjo', -3)

    # SHOT 14 (1.8s): Boss Sister charges a MASSIVE MEGA HEART BLAST!
    f0, f1 = d.add_shot(1.8, eye=(-1.6, 2.0, 1.15), look=(0.0, 5.8, 2.35), fov=54, roll=-6,
                        fov_end=44, shake=0.17, shake_at=0.2, shake_dur=1.4)
    S.place(f0, (0.0, 5.8, 1.85), yaw=0.0)
    S.face_expr(f0, eye='red_glow', mouth='evil_grin', fx='none')
    S.villain_menace_laugh(f0, f1, look_at=(-0.5, 0.5, 1.2))
    anim_hide(heart_b, f0 + 12, True)
    heart_b.location = (0.0, 4.9, 2.35); heart_b.scale = (0.3, 0.3, 0.3)
    heart_b.keyframe_insert('location', frame=f0 + 12); heart_b.keyframe_insert('scale', frame=f0 + 12)
    heart_b.scale = (2.1, 2.1, 2.1); heart_b.keyframe_insert('scale', frame=f1)
    d.sfx(f0 + 8, 'love_beam', -1); d.sfx(f0 + 44, 'alarm', -3)

    # SHOT 15 (1.7s): *BOOM!* Mega Heart Blast knocks both boys tumbling backward across the lawn!
    f0, f1 = d.add_shot(1.7, eye=(3.5, -1.5, 1.45), look=(-0.5, 0.5, 1.25), fov=52, roll=6,
                        shake=0.30, shake_at=0.35, shake_dur=0.40)
    heart_b.location = (0.0, 4.9, 2.35); heart_b.keyframe_insert('location', frame=f0)
    heart_b.location = (-0.5, 0.5, 1.25); heart_b.keyframe_insert('location', frame=f0 + 28)
    anim_hide(heart_b, f0 + 32, False)
    anim_hide(shield, f0 + 32, False)
    J.place(f0, (-1.8, 1.4, 0.0), yaw=180.0)
    J.knockback_tumble(f0 + 28, f1, land_pos=(-2.8, -2.5, 0.0), end_yaw=180.0)
    M.place(f0, (0.2, 1.4, 0.0), yaw=180.0)
    M.knockback_tumble(f0 + 28, f1, land_pos=(1.2, -2.5, 0.0), end_yaw=180.0)
    d.sfx(f0 + 28, 'random/explode1', -1)

    # SHOT 16 (1.8s): JJ looks UP from grass spotting the glowing MEGA LOVE CRYSTAL on the gatehouse!!
    f0, f1 = d.add_shot(1.8, eye=(-1.4, -3.9, 0.95), look=(-0.2, 8.3, 6.2), fov=51, roll=-5, fov_end=38)
    J.place(f0, (-2.8, -2.5, 0.0), yaw=180.0)
    J.face_expr(f0, eye='stars', mouth='gasp_o', fx='exclaim')
    J.react_pop(f0, f1, 'point_excite', look_at=(0.0, 8.3, 7.3))
    d.sfx(f0 + 16, 'sparkle', -1); d.sfx(f0 + 36, 'heart_chime', -3)

    # SHOT 17 (1.8s): JJ cheers excitedly pointing out the Slime + TNT plan to puzzled Mikey!
    f0, f1 = d.add_shot(1.8, eye=(-1.0, -0.4, 1.48), look=(-2.2, -2.5, 1.48), fov=47, roll=5)
    J.place(f0, (-2.8, -2.5, 0.0), yaw=155.0)
    J.face_expr(f0, eye='stars', mouth='happy_open', fx='exclaim')
    J.cheer_dance(f0, f1)
    M.place(f0, (-1.2, -2.5, 0.0), yaw=-150.0)
    M.face_expr(f0, eye='normal', mouth='gasp_o', fx='question')
    M.idle_alive(f0, f1, look_at=(-2.8, -2.5, 1.5))
    d.sfx(f0 + 12, 'sparkle', -2); d.sfx(f0 + 44, 'giggle', -3)

    # SHOT 18 (1.8s): Wide sunlit courtyard pan revealing Slime Block + TNT Catapult vs Mega Crystal!
    f0, f1 = d.add_shot(1.8, eye=(2.5, -5.5, 2.2), look=(-3.0, 1.8, 1.45), fov=51, roll=0,
                        look_end=(0.0, 8.2, 6.8))
    anim_hide(props['slime'], f0, True); anim_hide(props['tnt'], f0, True)
    d.sfx(f0 + 16, 'whoosh', -3); d.sfx(f0 + 48, 'note/bassattack', -2)

    # SHOT 19 (1.8s): JJ dashes to set up the Slime Block while Mikey dances wildly taunting Boss Sister!
    f0, f1 = d.add_shot(1.8, eye=(-1.5, -4.5, 1.45), look=(1.0, 1.2, 1.45), fov=51, roll=-5)
    J.place(f0, (-2.8, -2.5, 0.0), yaw=165.0)
    J.walk_path(f0, f1, [(-4.2, 1.6, 0.0)], style='run', end_yaw=90.0)
    M.place(f0, (1.2, 0.5, 0.0), yaw=180.0)
    M.face_expr(f0, eye='normal', mouth='tongue_silly', fx='none')
    M.cheer_dance(f0, f1)
    d.sfx(f0 + 12, 'giggle', -2); d.sfx(f0 + 44, 'boing', -4)

    # SHOT 20 (1.7s): Mikey jumps & cartwheels acrobatically dodging Boss Sister's shots!
    f0, f1 = d.add_shot(1.7, eye=(4.2, -1.5, 1.25), look=(0.8, 1.5, 1.35), fov=51, roll=5)
    M.place(f0, (1.2, 0.5, 0.0), yaw=180.0)
    M.face_expr(f0, eye='stars', mouth='happy_open', fx='none')
    M.jump_to(f0 + 8, f0 + 52, (-0.4, 0.5, 0.0), height=1.35, end_yaw=180.0, spin_z=360.0)
    M.jump_to(f0 + 52, f1, (1.8, 0.5, 0.0), height=1.25, end_yaw=180.0, spin_z=-360.0)
    d.sfx(f0 + 8, 'boing', -3); d.sfx(f0 + 52, 'boing', -3)

    # SHOT 21 (1.8s): JJ finishes placing TNT onto Slime Block -> waves Mikey over!
    f0, f1 = d.add_shot(1.8, eye=(-0.8, -1.2, 1.35), look=(-3.6, 1.8, 1.15), fov=47, roll=-4)
    J.place(f0, (-4.3, 1.8, 0.0), yaw=90.0)
    J.face_expr(f0, eye='stars', mouth='happy_open', fx='exclaim')
    J.cheer_dance(f0, f1)
    d.sfx(f0 + 16, 'random/click', -2); d.sfx(f0 + 36, 'sparkle', -2)

    # SHOT 22 (1.8s): Mikey skids up next to Slime+TNT Launcher -> sees TNT -> HUGE POP-OUT EYES!!
    f0, f1 = d.add_shot(1.8, eye=(-2.6, 4.2, 1.48), look=(-2.0, 2.0, 1.48), fov=49, roll=5, punch=0.13, punch_at=0.45)
    M.place(f0, (1.2, 0.8, 0.0), yaw=-70.0)
    M.walk_path(f0, f0 + 44, [(-2.0, 2.0, 0.0)], style='run', end_yaw=165.0)
    M.face_expr(f0 + 44, eye='popout', mouth='scream', fx='sweat')
    M.panic_scream(f0 + 46, f1, arms_wide=False, flap_mouth=True)
    d.sfx(f0 + 48, 'eye_pop', -1); d.sfx(f0 + 56, 'gasp', -2)

    # SHOT 23 (1.8s): Dramatic high aerial shot of the entire sunlit Courtyard showdown -> Act 8 Catapult Finale!
    f0, f1 = d.add_shot(1.8, eye=(7.5, -6.5, 6.2), look=(-0.5, 4.5, 2.2), fov=51, roll=-3)
    S.place(f0, (0.0, 5.8, 2.1), yaw=0.0)
    S.villain_menace_laugh(f0, f1)
    d.sfx(f0 + 12, 'note/bassattack', -2); d.sfx(f0 + 40, 'evil_laugh', -3)

    music = [
        (0.0, 8.0, 'Life of Riley', -9.0),
        (8.0, 50.0, 'Hyperfun', -9.0),
    ]
    return save_and_render_act('act7', d, music, width=width, height=height, samples=samples, render_video=render_video, stage=stage)


if __name__ == '__main__':
    w = int(os.environ.get('ACT_W', '1280'))
    h = int(os.environ.get('ACT_H', '720'))
    s = int(os.environ.get('ACT_SAMPLES', '6'))
    rv = os.environ.get('ACT_RENDER', '1') != '0'
    build_act7(width=w, height=h, samples=s, render_video=rv)
