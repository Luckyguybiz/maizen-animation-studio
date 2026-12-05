"""Act 2 (1:03 - 1:58, 33 Ligabka Blender shots): ESCAPE #1 — GIANT CAKE, HIDDEN PICKAXE & TOILET GEYSER!
Rebuilt 100% on AI-Native Collision Stage (`stage.py`) + Living Cartoon Motion Engine (`motion.py`).
"""
import math
import os
import sys
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load_engine, build_lava_prison_block, save_and_render_act

be = load_engine()
from blender_engine.render_setup import reset_scene, MaterialLibrary
from blender_engine.world import (
    make_giant_cake, make_diamond_pickaxe, make_box, make_comic_text,
)
from blender_engine.rig import spawn_jj, spawn_mikey, spawn_love_sister
from blender_engine.anim import Director, anim_hide, anim_pop_in
from blender_engine.motion import ActorMotion


def build_act2(width=1280, height=720, samples=6, render_video=True):
    scene = reset_scene(fps=60, width=width, height=height, samples=samples, motion_blur=False)
    mats = MaterialLibrary('ligabka-clean')
    props = build_lava_prison_block(mats, broken_bars=True)
    stage = props['stage']

    jj = spawn_jj(mats, 'JJ')
    mikey = spawn_mikey(mats, 'Mikey')
    sister = spawn_love_sister(mats, 'LoveSister', police=True, cured=False)
    for ac in (jj, mikey, sister):
        stage.register_actor(ac, radius=0.31, height=1.90)

    d = Director(scene, fps=60)
    J = ActorMotion(jj, stage, d, fps=60)
    M = ActorMotion(mikey, stage, d, fps=60)
    S = ActorMotion(sister, stage, d, fps=60)

    cake = make_giant_cake(mats, (-2.8, -1.6, 0.0), scale=1.05, smashed=False, name='Act2Cake')
    cake_splat = make_giant_cake(mats, (-2.4, 2.2, 0.0), scale=1.0, smashed=True, name='Act2CakeSplat')
    pick = make_diamond_pickaxe(mats, (-2.4, 2.2, 0.45), name='HiddenPickaxe')
    pick_m = make_diamond_pickaxe(mats, (0, 0, 0), name='MikeyPickaxe')
    pick_m.parent = mikey.hand_r; pick_m.location = (0, -0.05, 0.0); pick_m.rotation_euler = (1.35, 0.0, 0.0)
    pick_j = make_diamond_pickaxe(mats, (0, 0, 0), name='JJPickaxe')
    pick_j.parent = jj.hand_r; pick_j.location = (0, -0.05, 0.0); pick_j.rotation_euler = (1.35, 0.0, 0.0)
    water_m = mats.solid('GeyserWater', (0.18, 0.68, 1.0), roughness=0.12, emission=0.8, alpha=0.78)
    geyser = make_box('ToiletGeyser', (-4.8, 4.4, 0.2), (0.68, 0.68, 0.2), water_m)
    escape_hole = make_box('EscapeHole', (-5.58, 2.6, 1.25), (0.28, 1.25, 2.15), mats.solid('HoleDark', (0.02, 0.02, 0.04), roughness=0.95))
    crumble1 = make_box('Crumble1', (-5.4, 2.4, 1.4), (0.42, 0.42, 0.42), mats.prison_tile())
    crumble2 = make_box('Crumble2', (-5.4, 2.8, 1.0), (0.36, 0.36, 0.36), mats.prison_tile())
    txt_esc1 = make_comic_text(mats, 'ESCAPE #1', (-2.8, 1.5, 1.6), size=0.42, color=(1.0, 0.92, 0.2), name='TxtEsc1')
    txt_bonk = make_comic_text(mats, 'BONK!', (-2.4, 1.6, 1.55), size=0.45, color=(1.0, 0.35, 0.15), name='TxtBonk')
    txt_boom = make_comic_text(mats, 'WHOOSH!!', (-4.5, 3.2, 2.3), size=0.44, color=(0.35, 0.88, 1.0), name='TxtGeyser')

    for o in (cake_splat, pick, pick_m, pick_j, geyser, escape_hole, crumble1, crumble2, txt_esc1, txt_bonk, txt_boom):
        anim_hide(o, 1, False)

    props['lava_curtain'].location = (0.0, 0.35, 4.15)
    props['lava_curtain'].keyframe_insert('location', frame=1)
    props['lava_floor'].location = (-2.8, 0.35, -0.55)
    props['lava_floor'].keyframe_insert('location', frame=1)

    J.place(1, (-3.9, 2.3, 0.0), yaw=25.0, hold_before=False)
    M.place(1, (-1.2, 2.5, 0.0), yaw=-25.0, hold_before=False)
    S.place(1, (-2.8, -2.3, 0.0), yaw=-25.0, hold_before=False)

    # SHOT 1 (1.8s): Dark Love Sister cheerfully pushes Giant Minecraft Cake toward JJ's cell!
    f0, f1 = d.add_shot(1.8, eye=(-1.2, -3.5, 1.25), look=(-2.7, -1.5, 1.10), fov=52, roll=-4)
    S.face_expr(f0, eye='hearts', mouth='happy_open', fx='none')
    S.cheer_dance(f0, f1)
    cake.location = (-2.8, -1.6, 0.0); cake.keyframe_insert('location', frame=f0)
    cake.location = (-2.6, 1.8, 0.0);  cake.keyframe_insert('location', frame=f1)
    d.sfx(f0 + 8, 'heart_chime', -2); d.sfx(f0 + 36, 'whoosh', -4)

    # SHOT 2 (1.6s): Low floor shot of Giant Cake sliding cleanly right into JJ's pink cell!
    f0, f1 = d.add_shot(1.6, eye=(-0.95, 0.45, 0.68), look=(-2.6, 2.1, 0.60), fov=52, roll=3)
    S.park_offstage(f0, loc=(16.0, -3.8, 0.0))
    cake.location = (-2.6, 0.8, 0.0); cake.keyframe_insert('location', frame=f0)
    cake.location = (-2.5, 2.1, 0.0); cake.keyframe_insert('location', frame=f1 - 28)
    J.place(f0, (-3.9, 2.4, 0.0), yaw=38.0)
    J.face_expr(f0, eye='normal', mouth='gasp_o', fx='question')
    J.idle_alive(f0, f1, look_at=(-2.5, 2.1, 0.5))
    M.place(f0, (-1.2, 2.5, 0.0), yaw=-35.0)
    M.face_expr(f0, eye='hearts', mouth='happy_open', fx=('hearts', 'bar_collar'))
    M.idle_alive(f0, f1, look_at=(-2.5, 2.1, 0.5))
    d.sfx(f0 + 24, 'random/pop', -2); d.sfx(f0 + 36, 'sparkle', -3)

    # SHOT 3 (1.7s): GIANT YELLOW STAR EYES EXPLODE ON MIKEY (breaking his Love Curse instantly for CAKE!!)!
    f0, f1 = d.add_shot(1.7, eye=(-2.0, 1.15, 1.55), look=(-1.2, 2.5, 1.62), fov=56, roll=-6,
                        fov_end=40, shake=0.11, shake_at=0.25, shake_dur=0.25)
    M.place(f0, (-1.2, 2.5, 0.0), yaw=-18.0)
    M.face_expr(f0, eye='hearts', mouth='happy_open', fx=('hearts', 'bar_collar'))
    M.idle_alive(f0, f0 + 18)
    M.face_expr(f0 + 20, eye='stars', mouth='tongue_silly', fx='bar_collar')
    M.star_amazed_bounce(f0 + 20, f1, look_at=(-2.0, 1.15, 1.55))
    d.sfx(f0 + 16, 'eye_pop', -1); d.sfx(f0 + 20, 'sparkle', -2)

    # SHOT 4 (1.5s): JJ desperately waves NO (`ESCAPE #1` comic badge!)
    eye4 = (-3.4, 1.05, 1.62)
    f0, f1 = d.add_shot(1.5, eye=eye4, look=(-3.9, 2.4, 1.60), fov=54, roll=6)
    J.place(f0, (-3.9, 2.4, 0.0), yaw=12.0)
    J.face_expr(f0, eye='panic_blue', mouth='scream', fx='sweat')
    J.panic_scream(f0, f1, arms_wide=False, look_at=eye4, flap_mouth=True)

    d.sfx(f0 + 8, 'gasp', -3)

    # SHOT 5 (1.7s): Mikey DIVES HEAD-FIRST straight into the Giant Cake!
    eye5 = (-0.55, 0.45, 1.25)
    f0, f1 = d.add_shot(1.7, eye=eye5, look=(-2.4, 2.1, 0.90), fov=54, roll=-4,
                        shake=0.14, shake_at=0.55, shake_dur=0.24)
    M.place(f0, (-1.2, 2.5, 0.0), yaw=-70.0)
    M.jump_to(f0, f0 + 44, (-2.35, 2.15, 0.12), height=0.80, end_yaw=-65.0)
    anim_hide(cake, f0 + 40, False)
    anim_hide(cake_splat, f0 + 40, True)
    anim_hide(pick, f0 + 40, True)
    M.face_expr(f0 + 40, eye='popout', mouth='scream', fx='bar_collar')
    M.react_pop(f0 + 46, f1, 'shock')

    d.sfx(f0 + 8, 'slide_up', -4); d.sfx(f0 + 38, 'bonk', -1); d.sfx(f0 + 44, 'clang', -2)

    # SHOT 6 (1.6s): Extreme close-up on Mikey's amazed star eyes + glowing DIAMOND PICKAXE rising from cake!
    f0, f1 = d.add_shot(1.6, eye=(-1.6, 0.85, 0.95), look=(-2.35, 2.15, 0.88), fov=51, roll=6, fov_end=38)
    M.place(f0, (-1.9, 2.45, 0.0), yaw=-20.0)
    M.face_expr(f0, eye='stars', mouth='happy_open', fx='bar_collar')
    M.star_amazed_bounce(f0, f1, look_at=(-2.4, 2.1, 0.8))
    pick.location = (-2.4, 2.1, 0.55); pick.rotation_euler = (0.15, 0.35, 0.2)
    pick.keyframe_insert('location', frame=f0); pick.keyframe_insert('rotation_euler', frame=f0)
    pick.location = (-2.4, 2.1, 0.95); pick.rotation_euler = (0.15, 0.35, 3.14)
    pick.keyframe_insert('location', frame=f1); pick.keyframe_insert('rotation_euler', frame=f1)
    d.sfx(f0 + 12, 'tada', -2)

    # SHOT 7 (1.6s): JJ cheers joyfully with HUGE STAR EYES (clean medium-closeup hold)!
    f0, f1 = d.add_shot(1.6, eye=(-2.35, 0.50, 1.48), look=(-3.75, 2.35, 1.48), fov=50, roll=-4)
    J.place(f0, (-3.8, 2.4, 0.0), yaw=22.0)
    J.face_expr(f0, eye='stars', mouth='happy_open', fx='none')
    J.star_amazed_bounce(f0, f1, look_at=(-2.35, 0.50, 1.48))
    d.sfx(f0 + 8, 'boing', -3); d.sfx(f0 + 20, 'giggle', -3)

    # SHOT 8 (1.8s): Mikey grabs the Diamond Pickaxe proudly — crisp overhead swing + proud hold!
    f0, f1 = d.add_shot(1.8, eye=(-0.75, 0.40, 1.42), look=(-2.3, 2.3, 1.35), fov=52, roll=4)
    anim_hide(pick, f0, False); anim_hide(pick_m, f0, True)
    M.place(f0, (-2.3, 2.3, 0.0), yaw=-20.0)
    M.face_expr(f0, eye='normal', mouth='angry', fx='bar_collar')
    M.mine_swing(f0, f0 + 62, swings=1, look_at=(-0.75, 0.40, 1.42))
    M.idle_alive(f0 + 64, f1, look_at=(-0.75, 0.40, 1.42))
    d.sfx(f0 + 28, 'whoosh', -2)

    # SHOT 9 (1.6s): Low floor comedy shot — Mikey accidentally swings right onto the PRISON TOILET PIPE!!
    f0, f1 = d.add_shot(1.6, eye=(-2.2, 1.9, 1.25), look=(-4.6, 4.1, 0.95), fov=52, roll=-5,
                        shake=0.14, shake_at=0.55, shake_dur=0.22)
    J.place(f0, (-1.4, 1.6, 0.0), yaw=-45.0)
    J.idle_alive(f0, f1, look_at=(-4.6, 4.1, 1.0))
    M.place(f0, (-4.0, 3.65, 0.0), yaw=-45.0)
    M.mine_swing(f0, f0 + 48, swings=1, look_at=(-4.8, 4.4, 0.8))
    M.face_expr(f0 + 40, eye='popout', mouth='gasp_o', fx='bar_collar')
    M.react_pop(f0 + 50, f1, 'shock')
    d.sfx(f0 + 30, 'clang', -1); d.sfx(f0 + 36, 'random/fizz', -2)

    # SHOT 10 (1.5s): JJ stares frozen in dread (`sweat`)!
    f0, f1 = d.add_shot(1.5, eye=(-2.0, 0.60, 1.56), look=(-2.8, 2.3, 1.56), fov=48, roll=4, fov_end=43)
    J.place(f0, (-2.8, 2.3, 0.0), yaw=-45.0)
    J.face_expr(f0, eye='wide_shock', mouth='gasp_o', fx='sweat')
    J.react_pop(f0, f1, 'gasp_step_back', look_at=(-4.8, 4.4, 1.2))
    d.sfx(f0 + 12, 'gasp', -2); d.sfx(f0 + 36, 'note/bassattack', -4)

    # SHOT 11 (2.0s): MASSIVE WATER GEYSER ERUPTS FROM THE TOILET BLASTING MIKEY TO THE CEILING!!
    eye11 = (-2.2, 1.6, 1.20)
    f0, f1 = d.add_shot(2.0, eye=eye11, look=(-4.7, 4.3, 2.35), fov=56, roll=-5,
                        shake=0.16, shake_at=0.10, shake_dur=0.80)
    stage.exempt_actor(mikey, f0, f1, 'toilet')
    J.place(f0, (-1.4, 1.6, 0.0), yaw=-45.0)
    J.panic_scream(f0, f1, arms_wide=True, flap_mouth=False)
    anim_hide(geyser, f0, True)
    geyser.scale = (1.0, 1.0, 1.0); geyser.location = (-4.8, 4.4, 0.5); geyser.keyframe_insert('scale', frame=f0); geyser.keyframe_insert('location', frame=f0)
    geyser.scale = (1.15, 1.15, 18.0); geyser.location = (-4.8, 4.4, 2.2); geyser.keyframe_insert('scale', frame=f0 + 24); geyser.keyframe_insert('location', frame=f0 + 24)
    M.place(f0, (-4.55, 3.85, 0.35), yaw=-20.0)
    M.face_expr(f0 + 8, eye='popout', mouth='scream', fx='bar_collar')
    M.jump_to(f0, f1, (-4.55, 3.85, 2.45), height=0.65, end_yaw=160.0, spin_z=180.0)

    d.sfx(f0 + 4, 'lava_bubble', -1); d.sfx(f0 + 24, 'bonk', -2); d.sfx(f0 + 28, 'clang', -1)

    # SHOT 12 (1.6s): CEILING BONK SHATTERS THE IRON BAR COLLAR OFF MIKEY'S NECK!
    f0, f1 = d.add_shot(1.6, eye=(-2.1, 1.6, 2.35), look=(-4.3, 3.5, 2.15), fov=52, roll=4,
                        shake=0.12, shake_at=0.15, shake_dur=0.22)
    stage.exempt_actor(mikey, f0, f1, 'toilet')
    M.place(f0, (-4.4, 3.7, 2.25), yaw=0.0)
    M.face_expr(f0 + 12, eye='dizzy', mouth='gasp_o', fx='stars')
    M.knockback_tumble(f0 + 8, f1, land_pos=(-4.1, 3.1, 0.0), end_yaw=35.0)
    M.ac.face.spin_dizzy_stars(f0 + 12, f1, turns=1.5)
    anim_hide(geyser, f0 + 24, False)
    d.sfx(f0 + 8, 'clang', -1); d.sfx(f0 + 36, 'slide_down', -4); d.sfx(f1 - 8, 'damage/fallsmall', -2)

    # SHOT 13 (1.6s): Mikey wobbles dizzy -> realizes COLLAR IS GONE -> excited star pose!
    f0, f1 = d.add_shot(1.6, eye=(-2.0, 1.3, 1.40), look=(-4.0, 3.1, 1.38), fov=50, roll=0)
    J.place(f0, (-1.2, 1.4, 0.0), yaw=-45.0); J.idle_alive(f0, f1)
    M.place(f0, (-4.0, 3.1, 0.0), yaw=35.0)
    M.dizzy_wobble(f0, f0 + 36, spin_turns=1.0)
    M.face_expr(f0 + 38, eye='stars', mouth='tongue_silly', fx='none')
    M.react_pop(f0 + 38, f1, 'point_excite', look_at=(-2.0, 1.3, 1.40))
    d.sfx(f0 + 40, 'tada', -3)

    # SHOT 14 (1.7s): JJ grabs the Diamond Pickaxe & marches over spotting a weak spot on the WEST wall!
    f0, f1 = d.add_shot(1.7, eye=(-2.4, 2.0, 1.55), look=(-5.2, 2.6, 1.45), fov=52, roll=-4)
    anim_hide(pick_m, f0, False); anim_hide(pick_j, f0, True)
    J.place(f0, (-3.2, 2.5, 0.0), yaw=-90.0)
    J.face_expr(f0, eye='normal', mouth='smug', fx='exclaim')
    J.walk_path(f0, f0 + 56, [(-4.75, 2.6, 0.0)], style='walk', end_yaw=-90.0)
    J.react_pop(f0 + 58, f1, 'point_excite', look_at=(-5.6, 2.6, 1.4))
    d.sfx(f0 + 48, 'sparkle', -3)

    # SHOT 15 (2.0s): Rapid Minecraft MINING montage — JJ swings Pickaxe 2x smashing wall tiles!
    f0, f1 = d.add_shot(2.0, eye=(-2.8, 0.75, 1.40), look=(-5.2, 2.6, 1.35), fov=52, roll=5,
                        shake=0.10, shake_at=0.45, shake_dur=0.7)
    J.place(f0, (-4.75, 2.6, 0.0), yaw=-90.0)
    J.face_expr(f0, eye='normal', mouth='angry', fx='none')
    J.mine_swing(f0, f0 + 84, swings=2, look_at=(-5.6, 2.6, 1.3))
    J.idle_alive(f0 + 86, f1, look_at=(-5.6, 2.6, 1.3))
    anim_hide(escape_hole, f0 + 72, True)
    anim_hide(crumble1, f0 + 72, True); anim_hide(crumble2, f0 + 72, True)
    crumble1.location = (-5.3, 2.4, 1.4); crumble1.keyframe_insert('location', frame=f0 + 72)
    crumble1.location = (-4.0, 2.0, 0.25); crumble1.keyframe_insert('location', frame=f1)
    crumble2.location = (-5.3, 2.8, 1.0); crumble2.keyframe_insert('location', frame=f0 + 72)
    crumble2.location = (-4.2, 3.2, 0.22); crumble2.keyframe_insert('location', frame=f1)
    d.sfx(f0 + 72, 'random/explode1', -3)

    # SHOT 16 (1.6s): Overhead triumphant shot — JJ & Mikey cheer dance beside the freshly dug ESCAPE TUNNEL!
    f0, f1 = d.add_shot(1.6, eye=(-2.3, 0.8, 2.65), look=(-4.6, 2.6, 1.15), fov=56, roll=-4)
    J.place(f0, (-4.5, 2.2, 0.0), yaw=-20.0)
    J.face_expr(f0, eye='normal', mouth='happy_open', fx='none')
    J.cheer_dance(f0, f1)
    M.place(f0, (-3.6, 2.6, 0.0), yaw=-40.0)
    M.face_expr(f0, eye='stars', mouth='happy_open', fx='none')
    M.cheer_dance(f0, f1)
    d.sfx(f0 + 12, 'tada', -3); d.sfx(f0 + 28, 'giggle', -4)

    # SHOT 17 (1.8s): Hallway shock — Dark Love Sister hears mining rumble & spins around with GLOWING RED EYES!!
    f0, f1 = d.add_shot(1.8, eye=(0.2, -3.6, 1.35), look=(2.0, -2.2, 1.55), fov=52, roll=5,
                        fov_end=38, shake=0.09, shake_at=0.2, shake_dur=0.2)
    S.place(f0, (2.0, -2.2, 0.0), yaw=-150.0)
    S.idle_alive(f0, f0 + 24)
    S.place(f0 + 28, (2.0, -2.2, 0.0), yaw=-35.0, hold_before=False)
    S.face_expr(f0 + 28, eye='red_glow', mouth='angry', fx='anger')
    S.villain_menace_laugh(f0 + 28, f1, look_at=(0.2, -3.6, 1.35))
    d.sfx(f0 + 8, 'note/bassattack', -3); d.sfx(f0 + 28, 'alarm', -4)

    # SHOT 18 (1.8s): Tight low shot inside cell — JJ & Mikey sprint cleanly into the dark escape tunnel!
    f0, f1 = d.add_shot(1.8, eye=(-1.7, 2.3, 1.05), look=(-5.5, 2.6, 1.15), fov=54, roll=-4)
    stage.exempt_actor(jj, f0, f1, 'wall')
    stage.exempt_actor(mikey, f0, f1, 'wall')
    J.place(f0, (-4.1, 2.5, 0.0), yaw=-90.0)
    J.walk_path(f0, f0 + 52, [(-6.4, 2.6, 0.0)], style='run', end_yaw=-90.0, ignore_tags=('wall',))
    J.park_offstage(f0 + 56, loc=(-16.0, 2.6, 0.0))
    M.place(f0, (-3.2, 2.8, 0.0), yaw=-90.0)
    M.walk_path(f0 + 20, f1 - 4, [(-6.4, 2.6, 0.0)], style='run', end_yaw=-90.0, ignore_tags=('wall',))
    M.park_offstage(f1, loc=(-16.0, 4.0, 0.0))
    d.sfx(f0 + 8, 'whoosh', -3); d.sfx(f0 + 44, 'whoosh', -3)

    # SHOT 19 (1.8s): Sister bursts open JJ's hinged cell door — finds ONLY smashed cake & empty cell!
    f0, f1 = d.add_shot(1.8, eye=(-2.8, 3.8, 1.55), look=(-2.8, -0.5, 1.45), fov=56, roll=4,
                        shake=0.14, shake_at=0.20, shake_dur=0.22)
    props['door_col'].active_until = f0 + 8
    props['door'].rotation_euler = (0, 0, 0); props['door'].keyframe_insert('rotation_euler', frame=f0 + 4)
    props['door'].rotation_euler = (0, 0, 1.45); props['door'].keyframe_insert('rotation_euler', frame=f0 + 20)
    S.place(f0, (-2.8, -1.6, 0.0), yaw=180.0)
    S.walk_path(f0 + 12, f0 + 64, [(-2.8, 1.3, 0.0)], style='run', end_yaw=180.0, ignore_tags=('door',))
    S.face_expr(f0 + 60, eye='popout', mouth='scream', fx='anger')
    S.panic_scream(f0 + 66, f1, arms_wide=False, flap_mouth=True)
    d.sfx(f0 + 12, 'door_open', -1); d.sfx(f0 + 60, 'eye_pop', -2)

    # SHOT 20 (1.8s): High diagonal shot — Sister spots the tunnel hole, slams fists, and charges in pursuit!
    f0, f1 = d.add_shot(1.8, eye=(-1.2, 0.8, 2.65), look=(-4.2, 2.6, 1.25), fov=56, roll=-6,
                        punch=0.12, punch_at=0.45)
    stage.exempt_actor(sister, f0, f1, 'wall')
    S.place(f0, (-2.8, 2.2, 0.0), yaw=-85.0)
    S.face_expr(f0, eye='red_glow', mouth='angry', fx='anger')
    S.panic_scream(f0, f0 + 44, arms_wide=False, flap_mouth=True)
    S.walk_path(f0 + 46, f1 - 4, [(-6.2, 2.6, 0.0)], style='run', end_yaw=-90.0, ignore_tags=('wall',))
    S.park_offstage(f1, loc=(-16.0, -6.0, 0.0))
    d.sfx(f0 + 20, 'alarm', -3)

    # SHOT 21 (1.6s): Mikey peeks out in the east hallway sneaking with goofy tongue!
    f0, f1 = d.add_shot(1.6, eye=(2.6, -3.4, 1.18), look=(4.9, -2.0, 1.12), fov=52, roll=5)
    M.place(f0, (4.9, -2.0, 0.0), yaw=-65.0)
    M.face_expr(f0, eye='normal', mouth='tongue_silly', fx='none')
    M.react_pop(f0, f1, 'cower', look_at=(2.6, -3.4, 1.18))
    d.sfx(f0 + 8, 'random/pop', -2)

    # SHOT 22 (1.6s): JJ slips right beside him & shushes Mikey!
    f0, f1 = d.add_shot(1.6, eye=(2.4, -0.9, 1.42), look=(4.4, -2.9, 1.40), fov=49, roll=-3)
    J.place(f0, (4.5, -3.0, 0.0), yaw=-60.0)
    J.face_expr(f0, eye='normal', mouth='smug', fx='sweat')
    J.react_pop(f0, f1, 'smug_nod', look_at=(4.9, -2.0, 1.4))
    d.sfx(f0 + 12, 'step/stone1', -5)

    # SHOT 23 (1.7s): Wide hallway tiptoe sneak toward the bright glowing exit doorway!
    f0, f1 = d.add_shot(1.7, eye=(0.2, -4.8, 1.65), look=(3.4, -3.2, 1.35), fov=56, roll=0)
    J.place(f0, (4.2, -3.4, 0.0), yaw=-90.0)
    J.walk_path(f0, f1, [(1.8, -3.5, 0.0)], style='sneak', end_yaw=-90.0)
    M.place(f0, (4.8, -2.2, 0.0), yaw=-90.0)
    M.walk_path(f0 + 12, f1, [(2.6, -2.4, 0.0)], style='sneak', end_yaw=-90.0)

    # SHOT 24 (1.5s): Mikey spots a spare frosting chunk on floor -> excited star bounce (clean framing, JJ clear of lens!)
    f0, f1 = d.add_shot(1.5, eye=(1.55, -4.15, 1.22), look=(2.6, -2.4, 1.18), fov=50, roll=-4)
    J.place(f0, (0.75, -3.6, 0.0), yaw=65.0)
    J.idle_alive(f0, f1, look_at=(2.6, -2.4, 1.2))
    M.place(f0, (2.6, -2.4, 0.0), yaw=-20.0)
    M.face_expr(f0, eye='stars', mouth='tongue_silly', fx='none')
    M.star_amazed_bounce(f0, f1, look_at=(2.6, -3.4, 0.2))
    d.sfx(f0 + 12, 'eye_pop', -3)

    # SHOT 25 (1.5s): ALARM LIGHTS FLASH — Sister steps back out into hallway blocking them!
    f0, f1 = d.add_shot(1.5, eye=(0.8, -4.4, 0.95), look=(-1.8, -2.8, 1.55), fov=57, roll=5,
                        punch=0.13, punch_at=0.25)
    S.place(f0, (-1.8, -2.8, 0.0), yaw=75.0)
    S.face_expr(f0, eye='red_glow', mouth='evil_grin', fx='anger')
    S.villain_menace_laugh(f0, f1, look_at=(0.8, -4.4, 0.95))
    d.sfx(f0 + 8, 'note/bassattack', -2); d.sfx(f0 + 16, 'evil_laugh', -3)

    # SHOT 26 (1.4s): Double POP-OUT BLOODSHOT EYES on BOTH JJ & Mikey panicking side-by-side!
    f0, f1 = d.add_shot(1.4, eye=(0.2, -3.2, 1.58), look=(2.2, -3.1, 1.56), fov=57, roll=-6,
                        shake=0.12, shake_at=0.10, shake_dur=0.30)
    J.place(f0, (1.8, -3.6, 0.0), yaw=-75.0)
    J.face_expr(f0, eye='popout', mouth='scream', fx='exclaim')
    J.panic_scream(f0, f1, arms_wide=True, flap_mouth=True)
    M.place(f0, (2.2, -2.4, 0.0), yaw=-105.0)
    M.face_expr(f0, eye='popout', mouth='scream', fx='exclaim')
    M.panic_scream(f0, f1, arms_wide=True, flap_mouth=False)
    d.sfx(f0 + 4, 'eye_pop', -1); d.sfx(f0 + 10, 'scream', -2)

    # SHOT 27 (1.8s): High-speed hallway sprint! JJ & Mikey rocket past toward the glowing white exit doorway!
    f0, f1 = d.add_shot(1.8, eye=(4.6, -5.65, 1.55), look=(2.2, -3.3, 1.25), fov=54, roll=4)
    J.place(f0, (1.6, -4.0, 0.0), yaw=90.0)
    J.walk_path(f0, f1, [(4.9, -4.0, 0.0)], style='run', end_yaw=90.0)
    M.place(f0, (2.0, -2.6, 0.0), yaw=90.0)
    M.walk_path(f0 + 8, f1, [(4.9, -3.0, 0.0)], style='run', end_yaw=90.0)
    S.place(f0, (-1.6, -3.0, 0.0), yaw=90.0)
    S.walk_path(f0 + 20, f1, [(2.0, -3.2, 0.0)], style='run', end_yaw=90.0)
    d.sfx(f0 + 8, 'whoosh', -3)

    # SHOT 28 (1.7s): Sister slips straight onto leftover frosting — FLUNG IN AIR with spinning dizzy stars!
    f0, f1 = d.add_shot(1.7, eye=(3.8, -5.4, 1.15), look=(1.6, -3.0, 1.15), fov=54, roll=-4,
                        shake=0.12, shake_at=0.45, shake_dur=0.22)
    S.place(f0, (1.0, -3.0, 0.0), yaw=90.0)
    S.face_expr(f0 + 16, eye='popout', mouth='scream', fx='stars')
    S.jump_to(f0 + 8, f0 + 64, (2.2, -3.0, 0.0), height=0.95, end_yaw=90.0, spin_z=90.0)
    S.dizzy_wobble(f0 + 66, f1, spin_turns=1.2)
    d.sfx(f0 + 12, 'slide_up', -2); d.sfx(f0 + 56, 'bonk', -1); d.sfx(f0 + 64, 'dizzy', -3)

    # SHOT 29 (1.8s): JJ & Mikey burst straight through the blinding glowing white Exit Doorway!
    f0, f1 = d.add_shot(1.8, eye=(2.4, -3.8, 1.48), look=(5.5, -3.8, 1.48), fov=54, roll=0, fov_end=38)
    stage.exempt_actor(jj, f0, f1, 'wall')
    stage.exempt_actor(mikey, f0, f1, 'wall')
    J.place(f0, (3.6, -4.2, 0.0), yaw=90.0)
    J.walk_path(f0, f0 + 68, [(7.2, -4.1, 0.0)], style='run', end_yaw=90.0, ignore_tags=('wall',))
    J.park_offstage(f0 + 72, loc=(16.0, -4.2, 0.0))
    M.place(f0, (3.4, -3.2, 0.0), yaw=90.0)
    M.walk_path(f0 + 8, f1 - 4, [(7.2, -3.3, 0.0)], style='run', end_yaw=90.0, ignore_tags=('wall',))
    M.park_offstage(f1, loc=(16.0, -2.2, 0.0))
    d.sfx(f0 + 12, 'tada', -4); d.sfx(f0 + 48, 'whoosh', -3)

    # SHOT 30 (1.6s): Sister shakes off dizzy stars -> furious red eyes & anger vein!
    f0, f1 = d.add_shot(1.6, eye=(3.8, -4.8, 1.42), look=(2.2, -3.0, 1.38), fov=50, roll=4)
    S.place(f0, (2.2, -3.0, 0.0), yaw=-20.0)
    S.face_expr(f0, eye='dizzy', mouth='gasp_o', fx='stars')
    S.dizzy_wobble(f0, f0 + 40, spin_turns=1.0)
    S.face_expr(f0 + 44, eye='red_glow', mouth='angry', fx='anger')
    S.villain_menace_laugh(f0 + 44, f1, look_at=(3.8, -4.8, 1.42))
    d.sfx(f0 + 48, 'note/bassattack', -3)

    # SHOT 31 (1.6s): Low-angle stomping feet of Sister marching to the Laser Control Button!
    f0, f1 = d.add_shot(1.6, eye=(1.6, -4.9, 0.65), look=(4.2, -1.8, 0.75), fov=50, roll=-4)
    S.place(f0, (2.2, -3.0, 0.0), yaw=70.0)
    S.walk_path(f0, f1, [(4.42, -1.42, 0.0)], style='walk', end_yaw=90.0)

    # SHOT 32 (1.5s): Tight close-up — Sister cleanly slams the dark wall button activating NEON LASERS!
    f0, f1 = d.add_shot(1.5, eye=(3.35, -3.5, 1.58), look=(5.3, -1.85, 1.56), fov=47, roll=-6,
                        shake=0.12, shake_at=0.52, shake_dur=0.25)
    S.press_wall_button(f0, f1, stage.anchor('button.stand_wolf'), props['btn_cap'])
    d.sfx(f0 + 44, 'laser_zap', -2)

    # SHOT 33 (1.7s): Evil close-up on Sister's glowing pink heart eyes & menacing laugh -> cut to Act 2B Cafeteria!
    f0, f1 = d.add_shot(1.7, eye=(3.2, -3.6, 1.55), look=(4.4, -1.8, 1.62), fov=49, roll=6, fov_end=38)
    S.place(f0, (4.4, -1.8, 0.0), yaw=-28.0)
    S.face_expr(f0, eye='hearts', mouth='evil_grin', fx='none')
    S.villain_menace_laugh(f0, f1, look_at=(3.2, -3.6, 1.55))
    d.sfx(f0 + 12, 'evil_laugh', -2); d.sfx(f0 + 40, 'alarm', -4)

    music = [
        (0.0, 22.0, 'Fluffing a Duck', -9.0),
        (22.0, 44.0, 'Quirky Dog', -9.0),
        (44.0, 60.0, 'Run Amok', -9.0),
    ]
    return save_and_render_act('act2', d, music, width=width, height=height, samples=samples, render_video=render_video, stage=stage)


if __name__ == '__main__':
    w = int(os.environ.get('ACT_W', '1280'))
    h = int(os.environ.get('ACT_H', '720'))
    s = int(os.environ.get('ACT_SAMPLES', '6'))
    rv = os.environ.get('ACT_RENDER', '1') != '0'
    build_act2(width=w, height=h, samples=s, render_video=rv)
