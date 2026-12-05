"""Act 5 (~54s, 30 Ligabka Blender shots): ESCAPE #4 — DARK LOVE SISTER'S PINK THRONE ROOM, HYPNOTIZED MIKEY VS CAKE & GOLDEN KEY HEIST!
Rebuilt 100% on AI-Native Collision Stage (`stage.py`) + Living Cartoon Motion Engine (`motion.py`).
"""
import math
import os
import sys
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load_engine, build_pink_throne_room, save_and_render_act

be = load_engine()
from blender_engine.render_setup import reset_scene, MaterialLibrary
from blender_engine.world import make_heart_3d, make_comic_text, make_golden_key
from blender_engine.rig import spawn_jj, spawn_mikey, spawn_love_sister
from blender_engine.anim import Director, anim_hide, anim_pop_in
from blender_engine.motion import ActorMotion


def build_act5(width=1280, height=720, samples=6, render_video=True):
    scene = reset_scene(fps=60, width=width, height=height, samples=samples, motion_blur=False)
    mats = MaterialLibrary('ligabka-clean')
    props = build_pink_throne_room(mats)
    stage = props['stage']

    jj = spawn_jj(mats, 'JJ')
    mikey = spawn_mikey(mats, 'Mikey')
    sister = spawn_love_sister(mats, 'LoveSister', police=False, cured=False, scale=1.06)
    for ac in (jj, mikey, sister):
        stage.register_actor(ac, radius=0.31, height=1.90)

    d = Director(scene, fps=60)
    J = ActorMotion(jj, stage, d, fps=60)
    M = ActorMotion(mikey, stage, d, fps=60)
    S = ActorMotion(sister, stage, d, fps=60)

    J.place(1, (-0.9, -5.8, 0.0), yaw=180.0, hold_before=False)
    M.place(1, (0.9, -5.8, 0.0), yaw=180.0, hold_before=False)
    S.place(1, (0.0, 7.95, 0.76), yaw=0.0, hold_before=False)

    key = props['key']
    key_held = make_golden_key(mats, loc=(0, 0, 0), scale=0.95, name='HeldKey')
    key_held.parent = jj.hand_r; key_held.location = (0, -0.05, 0)
    anim_hide(key_held, 1, False)
    cake = props['cake']
    trapdoor = props['trapdoor']
    cake.location = (-5.5, 1.6, 0.92); cake.keyframe_insert('location', frame=1)
    trapdoor.location = (0.0, -3.5, 0.04); trapdoor.rotation_euler = (0, 0, 0)
    trapdoor.keyframe_insert('location', frame=1); trapdoor.keyframe_insert('rotation_euler', frame=1)

    h_shot1 = make_heart_3d(mats, loc=(0, 6.0, 2.0), scale=0.85, color=(1.0, 0.04, 0.42), emission=2.8, name='HShot1')
    h_shot2 = make_heart_3d(mats, loc=(0, 6.0, 2.0), scale=0.85, color=(1.0, 0.04, 0.42), emission=2.8, name='HShot2')
    txt_boss = make_comic_text(mats, 'LOVE CURSE!', (0.0, 5.2, 2.6), size=0.48, color=(1.0, 0.20, 0.62), name='TxtBoss')
    txt_key = make_comic_text(mats, 'THE KEY!!', (3.9, 1.2, 2.35), size=0.42, color=(1.0, 0.88, 0.12), name='TxtKey')
    txt_cake = make_comic_text(mats, 'CAKE!!', (-5.0, 1.5, 2.1), size=0.46, color=(1.0, 0.92, 0.20), name='TxtCake5')
    for o in (h_shot1, h_shot2, txt_boss, txt_key, txt_cake):
        anim_hide(o, 1, False)

    # SHOT 1 (2.0s): Grand dramatic wide reveal of Dark Love Sister's PINK THRONE ROOM + Giant Glowing Heart Monument!
    f0, f1 = d.add_shot(2.0, eye=(0.0, -6.2, 2.2), look=(0.0, 6.5, 2.4), fov=54, roll=0,
                        eye_end=(0.0, -4.5, 2.0))
    J.walk_path(f0, f1, [(-0.9, -2.5, 0.0)], style='walk', end_yaw=180.0)
    M.walk_path(f0 + 8, f1, [(0.9, -2.5, 0.0)], style='walk', end_yaw=180.0)
    S.face_expr(f0, eye='hearts', mouth='evil_grin', fx='none')
    S.bounce_on_bed(f0, f1, stage.add_anchor('throne_sit', (0.0, 7.95, 0.76), yaw=0.0))
    d.sfx(f0 + 8, 'heart_chime', -2); d.sfx(f0 + 52, 'note/bassattack', -3)

    # SHOT 2 (1.6s): Sparkling insert on floating GOLDEN EXIT KEY spinning on gold pedestal!
    eye2 = (1.6, -0.4, 1.85)
    f0, f1 = d.add_shot(1.6, eye=eye2, look=(3.9, 1.7, 1.65), fov=42, roll=-5, fov_end=38)
    key.rotation_euler = (0, 0, 0); key.keyframe_insert('rotation_euler', frame=f0)
    key.rotation_euler = (0, 0, 6.28); key.keyframe_insert('rotation_euler', frame=f1)

    d.sfx(f0 + 8, 'tada', -2)

    # SHOT 3 (1.5s): Double HUGE STAR EYES bouncing excitedly pointing at Golden Key!
    f0, f1 = d.add_shot(1.5, eye=(0.0, -0.8, 1.55), look=(0.0, -2.5, 1.55), fov=51, roll=6)
    J.place(f0, (-0.9, -2.5, 0.0), yaw=165.0)
    J.face_expr(f0, eye='stars', mouth='happy_open', fx='none')
    J.star_amazed_bounce(f0, f1, look_at=(3.9, 1.7, 1.6))
    M.place(f0, (0.9, -2.5, 0.0), yaw=195.0)
    M.face_expr(f0, eye='stars', mouth='tongue_silly', fx='none')
    M.star_amazed_bounce(f0, f1, look_at=(3.9, 1.7, 1.6))
    d.sfx(f0 + 4, 'eye_pop', -1); d.sfx(f0 + 16, 'sparkle', -2)

    # SHOT 4 (1.9s): *BOOM!* Dark Love Sister leaps DOWN from her throne in dramatic low angle (`LOVE CURSE!`)!
    eye4 = (1.6, 2.2, 1.05)
    f0, f1 = d.add_shot(1.9, eye=eye4, look=(0.0, 5.4, 2.15), fov=54, roll=-6,
                        shake=0.23, shake_at=0.50, shake_dur=0.28)
    S.place(f0, (0.0, 7.6, 0.72), yaw=0.0)
    S.face_expr(f0, eye='hearts', mouth='evil_grin', fx='none')
    S.jump_to(f0 + 8, f0 + 52, (0.0, 5.0, 0.0), height=1.6, end_yaw=0.0)
    S.villain_menace_laugh(f0 + 54, f1, look_at=eye4)

    d.sfx(f0 + 8, 'whoosh', -3); d.sfx(f0 + 48, 'note/bassattack', -1); d.sfx(f0 + 56, 'evil_laugh', -2)

    # SHOT 5 (1.7s): Rapid-fire 3D Glowing Pink Heart Projectiles cast cleanly from Sister's hands!
    f0, f1 = d.add_shot(1.7, eye=(-2.8, 2.8, 1.45), look=(0.2, 4.8, 1.55), fov=49, roll=6,
                        shake=0.15, shake_at=0.35, shake_dur=0.35)
    S.place(f0, (0.0, 5.0, 0.0), yaw=0.0)
    S.cast_love_magic(f0, f0 + 52, target_pos=(-1.2, -2.5, 1.45), beam_obj=h_shot1)
    S.cast_love_magic(f0 + 48, f1, target_pos=(1.1, -2.2, 1.55), beam_obj=h_shot2)

    # SHOT 5B (1.7s): HEART GAUNTLET DODGE #1 — JJ & Mikey leapfrog sideways like acrobats!
    f0, f1 = d.add_shot(1.7, eye=(3.6, -2.2, 1.25), look=(0.0, -2.2, 1.35), fov=51, roll=-6)
    J.place(f0, (-0.9, -2.5, 0.0), yaw=180.0)
    J.face_expr(f0, eye='squint', mouth='scream', fx='sweat')
    J.jump_to(f0 + 8, f0 + 56, (-2.6, -2.5, 0.0), height=1.35, end_yaw=180.0, spin_z=180.0)
    J.idle_alive(f0 + 58, f1)
    M.place(f0, (0.9, -2.5, 0.0), yaw=180.0)
    M.face_expr(f0, eye='stars', mouth='happy_open', fx='none')
    M.jump_to(f0 + 16, f0 + 64, (2.6, -2.5, 0.0), height=1.35, end_yaw=180.0, spin_z=-180.0)
    M.cheer_dance(f0 + 66, f1)
    d.sfx(f0 + 12, 'boing', -3); d.sfx(f0 + 24, 'whoosh', -2)

    # SHOT 5C (1.7s): JJ peeks cautiously near west column while Mikey waves cheerfully near east column!
    f0, f1 = d.add_shot(1.7, eye=(0.0, -5.2, 1.55), look=(0.0, -1.5, 1.45), fov=52, roll=0)
    J.place(f0, (-3.6, -2.2, 0.0), yaw=130.0)
    J.react_pop(f0, f1, 'cower', look_at=(0.0, 5.0, 1.5))
    M.place(f0, (3.6, -2.2, 0.0), yaw=-130.0)
    M.face_expr(f0, eye='normal', mouth='tongue_silly', fx='none')
    M.cheer_dance(f0, f1)
    d.sfx(f0 + 20, 'giggle', -3)

    # SHOT 5D (1.6s): Dark Love Sister fires a curved boomerang Pink Heart around the east column!
    f0, f1 = d.add_shot(1.6, eye=(-2.4, 3.2, 1.55), look=(0.0, 5.0, 1.58), fov=47, roll=5)
    S.place(f0, (0.0, 5.0, 0.0), yaw=-20.0)
    S.face_expr(f0, eye='hearts', mouth='evil_grin', fx='none')
    S.cast_love_magic(f0, f1, target_pos=(3.6, -2.2, 1.55), beam_obj=h_shot2)

    # SHOT 5E (1.6s): Mikey panics watching the glowing pink heart curve RIGHT around the pillar!
    f0, f1 = d.add_shot(1.6, eye=(1.4, -3.6, 1.55), look=(3.6, -2.2, 1.55), fov=47, roll=-6, punch=0.12, punch_at=0.35)
    M.place(f0, (3.6, -2.2, 0.0), yaw=-165.0)
    M.face_expr(f0, eye='popout', mouth='scream', fx='exclaim')
    M.panic_scream(f0, f1, arms_wide=False, flap_mouth=True)
    d.sfx(f0 + 8, 'eye_pop', -1); d.sfx(f0 + 28, 'gasp', -2)

    # SHOT 5F (1.7s): Mikey sprints back toward center trying to outrun the homing pink heart!
    f0, f1 = d.add_shot(1.7, eye=(0.0, -5.8, 1.55), look=(1.2, -2.2, 1.45), fov=51, roll=5)
    M.place(f0, (3.6, -2.2, 0.0), yaw=-90.0)
    M.walk_path(f0, f1, [(1.1, -2.2, 0.0)], style='run', end_yaw=180.0)
    J.place(f0, (-3.6, -2.2, 0.0), yaw=90.0)
    J.walk_path(f0, f1, [(-0.9, -2.5, 0.0)], style='run', end_yaw=180.0)
    anim_hide(h_shot2, f0, True)
    h_shot2.location = (3.6, -2.2, 1.55); h_shot2.keyframe_insert('location', frame=f0)
    h_shot2.location = (1.6, -2.2, 1.55); h_shot2.keyframe_insert('location', frame=f1)
    d.sfx(f0 + 40, 'whoosh', -3)

    # SHOT 6 (1.8s): JJ dodges slickly — BUT Heart #2 SMACKS MIKEY -> DREAMY PINK LEVITATION!!
    f0, f1 = d.add_shot(1.8, eye=(0.0, -5.2, 1.35), look=(0.2, -2.2, 1.45), fov=51, roll=-5,
                        shake=0.23, shake_at=0.55, shake_dur=0.25)
    J.place(f0, (-0.9, -2.5, 0.0), yaw=120.0)
    J.jump_to(f0 + 8, f0 + 52, (-3.2, -1.8, 0.0), height=1.0, end_yaw=120.0)
    J.idle_alive(f0 + 54, f1)
    M.place(f0, (1.1, -2.2, 0.0), yaw=180.0)
    M.react_pop(f0, f0 + 44, 'shock')
    M.face_expr(f0 + 44, eye='hearts', mouth='happy_open', fx='hearts')
    M.love_float_drift(f0 + 46, f1, target_pos=(1.1, -2.2, 0.45), end_yaw=-90.0)
    anim_hide(h_shot2, f0 + 48, False)
    d.sfx(f0 + 12, 'whoosh', -3); d.sfx(f0 + 44, 'eye_pop', -1); d.sfx(f0 + 48, 'heart_chime', -1)

    # SHOT 7 (1.6s): HYPNOTIZED MIKEY floats menacingly toward JJ with joyful PINK HEART EYES!
    f0, f1 = d.add_shot(1.6, eye=(-1.2, -2.0, 1.58), look=(1.1, -2.2, 1.75), fov=47, roll=6, fov_end=38)
    M.place(f0, (1.1, -2.2, 0.45), yaw=-90.0)
    M.face_expr(f0, eye='hearts', mouth='evil_grin', fx='hearts')
    M.love_float_drift(f0, f1, target_pos=(0.6, -2.2, 0.48), end_yaw=-90.0)
    d.sfx(f0 + 8, 'heart_chime', -2); d.sfx(f0 + 32, 'giggle', -2)

    # SHOT 8 (1.4s): JJ screams with bulging POP-OUT EYES!
    f0, f1 = d.add_shot(1.4, eye=(-3.2, -3.6, 1.58), look=(-3.2, -1.8, 1.58), fov=51, roll=-6,
                        shake=0.17, shake_at=0.10, shake_dur=0.4)
    J.place(f0, (-3.2, -1.8, 0.0), yaw=0.0)
    J.face_expr(f0, eye='popout', mouth='scream', fx='sweat')
    J.panic_scream(f0, f1, arms_wide=False, flap_mouth=True)
    d.sfx(f0 + 6, 'scream', -2)

    # SHOT 9 (2.0s): WILD 3-WAY CHASE AROUND THE PINK THRONE ROOM!
    f0, f1 = d.add_shot(2.0, eye=(0.0, -6.2, 3.45), look=(-1.5, 0.8, 1.15), fov=54, roll=0)
    J.place(f0, (-3.2, -1.8, 0.0), yaw=165.0)
    J.walk_path(f0, f1, [(-3.4, 0.5, 0.0), (-3.8, 2.2, 0.0)], style='run', end_yaw=180.0)
    M.place(f0, (0.6, -2.0, 0.45), yaw=-125.0)
    M.love_float_drift(f0, f1, target_pos=(-2.4, 0.8, 0.48), end_yaw=-145.0)
    S.place(f0, (0.0, 5.0, 0.0), yaw=0.0)
    S.villain_menace_laugh(f0, f1)
    d.sfx(f0 + 72, 'evil_laugh', -4)

    # SHOT 9B (1.7s): HILARIOUS GAG — Hypnotized Mikey passionately HUGS THE OBSIDIAN PILLAR thinking it's JJ!!
    f0, f1 = d.add_shot(1.7, eye=(-1.6, 1.6, 1.45), look=(-4.4, 3.4, 1.45), fov=47, roll=6)
    M.place(f0, (-3.75, 3.4, 0.35), yaw=-90.0)
    M.face_expr(f0, eye='hearts', mouth='happy_open', fx='hearts')
    M.react_pop(f0, f1, 'heart_swoon', look_at=(-4.8, 3.5, 1.5))
    d.sfx(f0 + 8, 'heart_chime', -2); d.sfx(f0 + 36, 'giggle', -3)

    # SHOT 9C (1.6s): JJ pauses staring at pillar-hugging Mikey with a deadpan `?` icon!
    f0, f1 = d.add_shot(1.6, eye=(-2.2, -0.2, 1.55), look=(-3.8, 1.8, 1.55), fov=46, roll=-4)
    J.place(f0, (-3.8, 1.8, 0.0), yaw=180.0)
    J.face_expr(f0, eye='normal', mouth='gasp_o', fx='question')
    J.idle_alive(f0, f1, look_at=(-3.75, 3.4, 1.5))
    d.sfx(f0 + 12, 'note/banjo', -3)

    # SHOT 9D (1.7s): Sister claps furiously snapping Mikey's trance right back toward JJ!
    f0, f1 = d.add_shot(1.7, eye=(2.4, 3.2, 1.55), look=(0.0, 5.0, 1.55), fov=47, roll=-6)
    S.place(f0, (0.0, 5.0, 0.0), yaw=-35.0)
    S.face_expr(f0, eye='red_glow', mouth='angry', fx='anger')
    S.react_pop(f0, f1, 'karate_chop', look_at=(-3.75, 3.4, 1.5))
    d.sfx(f0 + 16, 'love_beam', -2); d.sfx(f0 + 28, 'alarm', -4)

    # SHOT 9E (1.7s): Mikey spins floating straight at cornered JJ blowing pink hearts!
    f0, f1 = d.add_shot(1.7, eye=(-4.4, -0.2, 1.48), look=(-2.8, 2.4, 1.52), fov=49, roll=6)
    M.place(f0, (-3.2, 3.2, 0.45), yaw=15.0)
    M.face_expr(f0, eye='hearts', mouth='evil_grin', fx='hearts')
    M.love_float_drift(f0, f1, target_pos=(-2.6, 1.8, 0.45), end_yaw=-35.0)
    d.sfx(f0 + 12, 'heart_chime', -2)

    # SHOT 9F (1.6s): JJ backs up near the banquet table — spots something frosty behind him!
    f0, f1 = d.add_shot(1.6, eye=(-2.2, 2.8, 1.48), look=(-4.0, 1.6, 1.45), fov=46, roll=-5)
    J.place(f0, (-3.9, 1.6, 0.0), yaw=65.0)
    J.face_expr(f0, eye='wide_shock', mouth='gasp_o', fx='exclaim')
    J.react_pop(f0, f1, 'gasp_step_back')
    d.sfx(f0 + 12, 'random/pop', -2)

    # SHOT 10 (1.6s): JJ spots the GIANT MINECRAFT CAKE sitting on the cherry banquet table (`CAKE!!`)!
    eye10 = (-3.0, 0.0, 1.65)
    f0, f1 = d.add_shot(1.6, eye=eye10, look=(-5.5, 1.6, 1.25), fov=44, roll=-5, fov_end=38)

    d.sfx(f0 + 8, 'sparkle', -2)

    # SHOT 11 (1.7s): JJ thrusts the Giant Cake straight in front of Hypnotized Mikey like a shield!
    f0, f1 = d.add_shot(1.7, eye=(-2.2, 3.2, 1.48), look=(-3.9, 1.6, 1.42), fov=47, roll=5)
    J.place(f0, (-3.9, 1.6, 0.0), yaw=75.0)
    J.face_expr(f0, eye='normal', mouth='smug', fx='none')
    J.react_pop(f0, f1, 'point_excite', look_at=(-2.5, 1.4, 1.5))
    cake.location = (-5.5, 1.6, 0.92); cake.keyframe_insert('location', frame=f0)
    cake.location = (-3.4, 1.5, 1.25); cake.keyframe_insert('location', frame=f0 + 16)
    d.sfx(f0 + 16, 'whoosh', -2); d.sfx(f0 + 28, 'random/pop', -2)

    # SHOT 12 (2.2s): HILARIOUS EYE-BATTLE CLOSE-UP! Mikey's HEART EYES fight his STAR EYES!!
    f0, f1 = d.add_shot(2.2, eye=(-3.2, 0.4, 1.65), look=(-2.3, 1.2, 1.72), fov=49, roll=-5,
                        fov_end=38, shake=0.17, shake_at=0.8, shake_dur=1.2)
    M.place(f0, (-2.3, 1.2, 0.35), yaw=-55.0)
    M.star_amazed_bounce(f0, f1, look_at=(-3.2, 0.4, 1.65))
    for idx, fl in enumerate((0, 28, 52, 72, 88, 100, 112)):
        is_star = (idx % 2 == 1) or (idx == 6)
        M.face_expr(f0 + fl, eye='stars' if is_star else 'hearts',
                    mouth='tongue_silly' if is_star else 'happy_open',
                    fx='none' if is_star else 'hearts')
        d.sfx(f0 + fl, 'eye_pop' if is_star else 'heart_chime', -3)

    # SHOT 13 (1.6s): *BOOM!* CAKE WINS!! Love Curse shatters off Mikey -> joyful cheer dance!
    f0, f1 = d.add_shot(1.6, eye=(-1.0, 3.4, 1.35), look=(-3.0, 1.4, 1.35), fov=49, roll=5,
                        shake=0.20, shake_at=0.15, shake_dur=0.25)
    M.place(f0, (-2.3, 1.2, 0.0), yaw=-85.0)
    M.face_expr(f0, eye='stars', mouth='happy_open', fx='none')
    M.cheer_dance(f0, f1)
    cake.location = (-3.2, 1.3, 0.0); cake.keyframe_insert('location', frame=f0 + 20)
    d.sfx(f0 + 8, 'clang', -1); d.sfx(f0 + 24, 'tada', -3)

    # SHOT 14 (1.5s): Dark Love Sister gasps with POP-OUT EYES — her spell failed?!
    f0, f1 = d.add_shot(1.5, eye=(-0.6, 2.8, 1.55), look=(0.0, 5.0, 1.58), fov=46, roll=-5, punch=0.13, punch_at=0.20)
    S.place(f0, (0.0, 5.0, 0.0), yaw=0.0)
    S.face_expr(f0, eye='popout', mouth='scream', fx='anger')
    S.panic_scream(f0, f1, arms_wide=False, flap_mouth=True)
    d.sfx(f0 + 8, 'eye_pop', -1); d.sfx(f0 + 16, 'note/bassattack', -2)

    # SHOT 15 (1.9s): KEY HEIST!! JJ sprints cleanly across the south runway while Mikey distracts Sister!
    f0, f1 = d.add_shot(1.9, eye=(1.2, -3.5, 1.45), look=(2.6, 1.8, 1.35), fov=52, roll=-4)
    J.place(f0, (-3.6, 0.4, 0.0), yaw=90.0)
    J.walk_path(f0, f1, [(0.2, 0.4, 0.0), (2.85, 1.7, 0.0)], style='run', end_yaw=90.0)
    M.place(f0, (-2.3, 1.8, 0.0), yaw=135.0)
    M.walk_path(f0, f1, [(-0.8, 3.2, 0.0)], style='run', end_yaw=165.0)

    # SHOT 16 (1.6s): Tight low hero shot — JJ SNAGS THE SPARKLING GOLDEN KEY right off the pedestal!
    f0, f1 = d.add_shot(1.6, eye=(1.8, -0.2, 1.15), look=(3.6, 1.7, 1.55), fov=46, roll=6, fov_end=38)
    J.place_anchor(f0, stage.anchor('key.stand'))
    J.face_expr(f0, eye='stars', mouth='happy_open', fx='none')
    J.react_pop(f0, f0 + 40, 'point_excite', look_at=(3.9, 1.7, 1.68))
    J.cheer_dance(f0 + 42, f1)
    anim_hide(key, f0 + 20, False); anim_hide(key_held, f0 + 20, True)
    d.sfx(f0 + 20, 'tada', -1)

    # SHOT 17 (1.6s): Sister charges furiously at JJ!
    f0, f1 = d.add_shot(1.6, eye=(3.8, -0.6, 1.25), look=(1.2, 3.8, 1.50), fov=51, roll=-5,
                        shake=0.17, shake_at=0.4, shake_dur=0.3)
    S.place(f0, (0.0, 4.8, 0.0), yaw=45.0)
    S.face_expr(f0, eye='red_glow', mouth='angry', fx='anger')
    S.walk_path(f0, f1, [(1.8, 2.2, 0.0)], style='run', end_yaw=65.0)
    d.sfx(f0 + 12, 'alarm', -3); d.sfx(f0 + 36, 'love_beam', -2)

    # SHOT 18 (1.8s): Mikey sprints to wooden SECRET TRAPDOOR (`0, -3.5`) & yanks it open!
    f0, f1 = d.add_shot(1.8, eye=(-2.4, -5.6, 1.55), look=(0.0, -3.5, 0.65), fov=49, roll=4)
    M.place(f0, (-0.8, 0.5, 0.0), yaw=0.0)
    M.walk_path(f0, f0 + 48, [(-1.0, -3.5, 0.0)], style='run', end_yaw=90.0)
    M.face_expr(f0 + 52, eye='stars', mouth='happy_open', fx='exclaim')
    M.cheer_dance(f0 + 50, f1)
    trapdoor.location = (0.0, -3.5, 0.04); trapdoor.rotation_euler = (0, 0, 0)
    trapdoor.keyframe_insert('location', frame=f0 + 44); trapdoor.keyframe_insert('rotation_euler', frame=f0 + 44)
    trapdoor.rotation_euler = (0, -1.65, 0); trapdoor.location = (-1.1, -3.5, 1.1)
    trapdoor.keyframe_insert('rotation_euler', frame=f0 + 68); trapdoor.keyframe_insert('location', frame=f0 + 68)
    d.sfx(f0 + 48, 'door_open', -1); d.sfx(f0 + 60, 'sparkle', -2)

    # SHOT 19 (1.9s): JJ leaps clutching the Golden Key -> BOTH BOYS DIVE DOWN THE TRAPDOOR!!
    f0, f1 = d.add_shot(1.9, eye=(2.5, -5.6, 1.95), look=(0.0, -3.5, 0.45), fov=52, roll=-6)
    stage.exempt_pair(jj, mikey, f0, f1)
    J.place(f0, (2.4, -1.2, 0.0), yaw=-45.0)
    J.jump_to(f0, f0 + 60, (0.0, -3.5, -2.2), height=1.2, end_yaw=-45.0)
    J.park_offstage(f0 + 64, loc=(0.0, -3.5, -6.0))
    M.place(f0, (-1.0, -3.5, 0.0), yaw=90.0)
    M.jump_to(f0 + 28, f1 - 4, (0.0, -3.5, -2.2), height=0.8, end_yaw=90.0)
    M.park_offstage(f1, loc=(0.0, -3.5, -6.0))
    d.sfx(f0 + 8, 'slide_down', -2); d.sfx(f0 + 44, 'slide_down', -2)

    # SHOT 20 (1.8s): High angle looking down into dark pit — Sister dives RIGHT IN AFTER THEM!!
    f0, f1 = d.add_shot(1.8, eye=(0.0, -5.8, 3.25), look=(0.0, -3.5, 0.2), fov=52, roll=5)
    S.place(f0, (1.5, 0.2, 0.0), yaw=-20.0)
    S.face_expr(f0, eye='red_glow', mouth='evil_grin', fx='none')
    S.walk_path(f0, f0 + 52, [(0.0, -2.8, 0.0)], style='run', end_yaw=0.0)
    S.jump_to(f0 + 52, f1, (0.0, -3.5, -2.2), height=0.9, end_yaw=0.0)
    d.sfx(f0 + 32, 'evil_laugh', -2); d.sfx(f0 + 64, 'whoosh', -2)

    music = [
        (0.0, 22.0, 'Marty Gots a Plan', -9.0),
        (22.0, 58.0, 'Spazzmatica Polka', -9.0),
    ]
    return save_and_render_act('act5', d, music, width=width, height=height, samples=samples, render_video=render_video, stage=stage)


if __name__ == '__main__':
    w = int(os.environ.get('ACT_W', '1280'))
    h = int(os.environ.get('ACT_H', '720'))
    s = int(os.environ.get('ACT_SAMPLES', '6'))
    rv = os.environ.get('ACT_RENDER', '1') != '0'
    build_act5(width=w, height=h, samples=s, render_video=rv)
