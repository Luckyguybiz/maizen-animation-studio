"""Act 7 (18 shots @ 60 FPS): ANCIENT OBBY SHRINK-TEMPLE, CHALKBOARD CLUE & EMERALD BLASTER HEIST!"""
import math
import os
import sys
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (
    load_engine, build_set_act7_shrink_temple,
    spawn_tiny_jj, spawn_giant_girl, spawn_obby_mikey, spawn_temple_guard,
    save_and_render_act,
)

be = load_engine()
from blender_engine.render_setup import reset_scene, MaterialLibrary
from blender_engine.world import make_comic_text
from blender_engine.anim import Director, anim_hide, anim_pop_in
from blender_engine.motion import ActorMotion


def build_act7(width=1280, height=720, samples=6, render_video=True):
    FPS = 60
    scene = reset_scene(fps=FPS, width=width, height=height, samples=samples, motion_blur=False)
    mats = MaterialLibrary('ligabka-clean')
    props = build_set_act7_shrink_temple(mats)
    stage = props['stage']
    blaster = props['blaster']
    box_mk = props['box_mk']
    stick = props['stick']

    jj = spawn_tiny_jj(mats, 'TinyJJ', scale=0.72)
    mikey = spawn_obby_mikey(mats, 'Mikey', scale=0.88)
    g1 = spawn_temple_guard(mats, 'Guard1', scale=1.05)
    g2 = spawn_temple_guard(mats, 'Guard2', scale=1.05)
    giant = spawn_giant_girl(mats, 'GiantGirl', scale=2.85)
    for ac, r in ((jj, 0.30), (mikey, 0.30), (g1, 0.31), (g2, 0.31), (giant, 0.28)):
        stage.register_actor(ac, radius=r, height=1.90)

    stick.parent = jj.hand_r
    stick.location = (0, -0.05, -0.15)
    stick.rotation_euler = (math.radians(80), 0, 0)
    anim_hide(stick, 1, False)

    d = Director(scene, fps=FPS)
    J = ActorMotion(jj, stage, d, fps=FPS)
    M = ActorMotion(mikey, stage, d, fps=FPS)
    G1 = ActorMotion(g1, stage, d, fps=FPS)
    G2 = ActorMotion(g2, stage, d, fps=FPS)
    GG = ActorMotion(giant, stage, d, fps=FPS)

    txt_idea = make_comic_text(mats, 'SHRINK RAY!!', (-4.4, 2.2, 2.6), size=0.45, color=(0.25, 1.0, 0.55), name='TxtShrink')
    anim_hide(txt_idea, 1, False)

    J.place(1, (-1.2, -5.5, 0.0), yaw=180.0, hold_before=False)
    M.place(1, ( 1.0, -5.5, 0.0), yaw=180.0, hold_before=False)
    G1.place(1, (-1.6, 8.8, 0.0), yaw=0.0, hold_before=False)
    G2.place(1, ( 1.6, 8.8, 0.0), yaw=0.0, hold_before=False)
    GG.park_offstage(1, loc=(22.0, -22.0, -5.0))

    # 1 (1.8s): Sunlit reveal of Ancient Stone-Brick Sky Temple & Golden Vault (exact 10:40 match!)
    f0, f1 = d.add_shot(1.8, eye=(-4.2, -7.8, 2.35), look=(0.0, 9.5, 1.85), fov=52.0,
                        eye_end=(-3.6, -6.2, 2.15), dof_fstop=4.6)
    J.walk_path(f0, f1, [(-1.4, -2.5, 0.0)], style='run', end_yaw=145.0)
    M.walk_path(f0, f1, [( 0.8, -2.5, 0.0)], style='run', end_yaw=165.0)
    G1.idle_alive(f0, f1)
    G2.idle_alive(f0, f1)
    d.sfx(f0 + d.sec(0.25), 'sparkle', -3)

    # 2 (1.8s): Chalkboard scene (exact 9:06 match!) — JJ points with wooden stick at Shrink Ray & Banana diagram!
    f0, f1 = d.add_shot(1.8, eye=(-4.3, -0.4, 1.75), look=(-4.4, 3.0, 1.85), fov=44.0, roll=-2.0, dof_fstop=3.0)
    anim_hide(stick, f0, True)
    J.place(f0, (-3.1, 1.8, 0.0), yaw=42.0)
    J.face_expr(f0, eye='normal', mouth='happy_open', fx='exclaim')
    J.mine_swing(f0, f1, swings=2, look_at=(-4.4, 3.0, 2.0))
    M.place(f0, (-5.6, 1.6, 0.0), yaw=-32.0)
    M.face_expr(f0, eye='stars', mouth='tongue_silly', fx='none')
    M.star_amazed_bounce(f0, f1, look_at=(-4.8, 3.0, 2.0))
    anim_pop_in(txt_idea, f0 + d.sec(0.35), f1, loc=(-4.4, 2.3, 2.65), scale=0.45, cam_eye=(-4.3, -0.4, 1.75), fps=FPS)
    d.sfx(f0 + d.sec(0.22), 'villager', -3); d.sfx(f0 + d.sec(0.55), 'sparkle', -2)

    # 3 (1.5s): Comedy close-up — Mikey drools over the Pixel Banana drawing instead of the Shrink Ray -> JJ facepalms!
    f0, f1 = d.shot_closeup(1.5, (-5.6, 1.6, 0.0), actor_yaw=-32.0, scale=0.88,
                            fill=0.45, yaw_off=14.0, fov=38.0, roll=3.0, dof_fstop=2.3)
    M.place(f0, (-5.6, 1.6, 0.0), yaw=-32.0)
    M.eat_chomp(f0, f1, chomps=2)
    d.sfx(f0 + d.sec(0.20), 'chomp', -3); d.sfx(f0 + d.sec(0.65), 'boing', -4)

    # 4 (1.6s): Zoom-in on the glowing green EMERALD SHRINK BLASTER resting on the Golden Pedestal (`11:03` match!)!
    f0, f1 = d.add_shot(1.6, eye=(0.0, 6.8, 1.75), look=(0.0, 10.8, 1.45), fov=42.0,
                        fov_end=35.0, dof_fstop=2.8)
    anim_hide(stick, f0, False)
    G1.face_expr(f0, eye='normal', mouth='angry')
    G2.face_expr(f0, eye='normal', mouth='angry')
    G1.idle_alive(f0, f1, look_at=(0.0, 5.0, 1.4))
    G2.idle_alive(f0, f1, look_at=(0.0, 5.0, 1.4))
    d.sfx(f0 + d.sec(0.18), 'tada', -2); d.sfx(f0 + d.sec(0.60), 'villager', -2)

    # 5 (1.5s): JJ whispers the plan to Mikey pointing toward the Stealth Cardboard Box!
    f0, f1 = d.add_shot(1.5, eye=(-0.8, -0.8, 1.25), look=(-2.2, -2.5, 0.95), fov=44.0, dof_fstop=3.0)
    J.place(f0, (-2.8, -2.2, 0.0), yaw=120.0)
    M.place(f0, (-1.6, -2.6, 0.0), yaw=-60.0)
    J.react_pop(f0, f1, 'point_excite', look_at=(-2.2, -3.5, 0.5))
    M.react_pop(f0, f1, 'smug_nod', look_at=(-2.8, -2.2, 1.1))
    d.sfx(f0 + d.sec(0.25), 'giggle', -3)

    # 6 (1.7s): SOLID SNAKE STEALTH GAG! Mikey hops inside `TempleStealthBox` & tip-toes down the center path!
    f0, f1 = d.add_shot(1.7, eye=(2.8, 0.5, 1.25), look=(-0.6, 2.5, 0.85), fov=46.0, roll=3.0, dof_fstop=3.2)
    J.place(f0, (-2.8, 1.2, 0.0), yaw=160.0)
    J.idle_alive(f0, f1, look_at=(-0.5, 3.0, 0.8))
    M.park_offstage(f0, loc=(-20.0, -22.0, -5.0))
    box_mk.location = (-1.2, 0.5, 0.0); box_mk.keyframe_insert('location', frame=f0)
    box_mk.location = (-0.4, 3.8, 0.0); box_mk.keyframe_insert('location', frame=f1)
    d.sfx(f0 + d.sec(0.20), 'step/wood1', -3); d.sfx(f0 + d.sec(0.65), 'step/wood2', -3); d.sfx(f0 + d.sec(1.10), 'boing', -4)

    # 7 (1.5s): Guard 1 & Guard 2 squint suspiciously with yellow `?` above heads (`fx='question'`)!
    f0, f1 = d.shot_closeup(1.5, (-1.6, 8.8, 0.0), actor_yaw=0.0, scale=1.05,
                            fill=0.44, yaw_off=14.0, fov=38.0, roll=-3.0, dof_fstop=2.4)
    G1.place(f0, (-1.6, 8.8, 0.0), yaw=0.0)
    G1.face_expr(f0, eye='squint', mouth='angry', fx='question')
    G1.react_pop(f0, f1, 'point_excite', look_at=(-0.4, 3.8, 0.6))
    d.sfx(f0 + d.sec(0.18), 'villager', -2)

    # 8 (1.6s): Mikey sneezes (`ACHOO!` / `boing`), blowing the cardboard box upward & sprinting to `TempleTrapLever`!
    f0, f1 = d.add_shot(1.6, eye=(0.5, -0.5, 1.45), look=(1.8, 2.8, 1.05), fov=48.0, dof_fstop=3.2)
    box_mk.location = (-0.4, 3.8, 2.5); box_mk.keyframe_insert('location', frame=f0 + d.sec(0.35))
    anim_hide(box_mk, f0 + d.sec(0.40), False)
    M.place(f0, (-0.4, 3.8, 0.0), yaw=90.0)
    M.face_expr(f0, eye='wide_shock', mouth='tongue_silly', fx='sweat')
    M.walk_path(f0, f1, [(2.95, 2.50, 0.0)], style='run', end_yaw=90.0)
    d.sfx(f0 + d.sec(0.15), 'boing', -2); d.sfx(f0 + d.sec(0.45), 'whoosh', -3)

    # 9 (1.6s): REAL 2-BONE HAND-IK! Mikey yanks `TempleTrapLever` down with a mischievous grin!
    f0, f1 = d.add_shot(1.6, eye=(1.85, 0.85, 1.35), look=(3.65, 2.50, 1.10), fov=40.0, roll=4.0,
                        shake=0.16, shake_at=1.05, shake_dur=0.20, dof_fstop=2.6)
    M.face_expr(f0, eye='stars', mouth='evil_grin', fx='none')
    M.pull_lever(f0, f1, stage.anchor('lever.mikey'), props['lev_piv'], flip=True)

    # 10 (1.8s): DOUBLE GUARD BONK! Both Guards charge onto `GuardTrapSlime` -> launched colliding heads into dizzy stars!
    f0, f1 = d.add_shot(1.8, eye=(-3.4, 3.2, 1.65), look=(0.0, 6.8, 1.25), fov=50.0, roll=-4.0,
                        shake=0.28, shake_at=0.68, shake_dur=0.28, dof_fstop=3.6)
    stage.exempt_pair(g1, g2, f0, f1)
    G1.place(f0, (-1.6, 7.6, 0.0), yaw=-45.0)
    G2.place(f0, ( 1.6, 7.6, 0.0), yaw=45.0)
    G1.jump_to(f0, f0 + d.sec(0.70), (-0.45, 6.4, 0.0), height=1.2, end_yaw=90.0)
    G2.jump_to(f0, f0 + d.sec(0.70), ( 0.45, 6.4, 0.0), height=1.2, end_yaw=-90.0)
    G1.knockback_tumble(f0 + d.sec(0.71), f0 + d.sec(1.25), land_pos=(-2.6, 6.8, 0.0), end_yaw=0.0)
    G2.knockback_tumble(f0 + d.sec(0.71), f0 + d.sec(1.25), land_pos=( 2.6, 6.8, 0.0), end_yaw=0.0)
    G1.face_expr(f0 + d.sec(0.72), eye='dizzy', mouth='gasp_o', fx='stars')
    G2.face_expr(f0 + d.sec(0.72), eye='dizzy', mouth='gasp_o', fx='stars')
    G1.dizzy_wobble(f0 + d.sec(1.26), f1, spin_turns=2.0)
    G2.dizzy_wobble(f0 + d.sec(1.26), f1, spin_turns=2.0)
    d.sfx(f0 + d.sec(0.25), 'slime_bounce', -1); d.sfx(f0 + d.sec(0.68), 'bonk', -1); d.sfx(f0 + d.sec(0.85), 'dizzy', -2)

    # 11 (1.5s): Mikey blows a kiss / victory dance beside the lever (`"Ta-da!"`)!
    f0, f1 = d.shot_closeup(1.5, (2.95, 2.50, 0.0), actor_yaw=0.0, scale=0.88,
                            fill=0.45, yaw_off=-12.0, fov=38.0, roll=3.0, dof_fstop=2.3)
    M.place(f0, (2.95, 2.50, 0.0), yaw=0.0)
    M.face_expr(f0, eye='stars', mouth='happy_open')
    M.cheer_dance(f0, f1)
    d.sfx(f0 + d.sec(0.18), 'giggle', -2)

    # 12 (1.6s): Clear path! Tiny JJ sprints straight up the quartz aisle toward the Golden Vault Pedestal!
    f0, f1 = d.add_shot(1.6, eye=(2.4, 7.2, 1.45), look=(0.0, 10.0, 1.25), fov=46.0, dof_fstop=3.2)
    J.place(f0, (0.0, 4.5, 0.0), yaw=180.0)
    J.face_expr(f0, eye='stars', mouth='happy_open', fx='none')
    J.walk_path(f0, f1, [(0.0, 9.1, 0.0)], style='run', end_yaw=180.0)
    d.sfx(f0 + d.sec(0.20), 'whoosh', -3)

    # 13 (1.8s): LEGENDARY LOOT! JJ hoists the glowing green EMERALD SHRINK BLASTER overhead (`tada` + `sparkle`)!
    f0, f1 = d.add_shot(1.8, eye=(-1.8, 7.4, 1.35), look=(0.0, 9.3, 1.35), fov=42.0,
                        fov_end=36.0, roll=-3.0, dof_fstop=2.6)
    anim_hide(blaster, f0 + d.sec(0.25), False)
    J.place(f0, (0.0, 9.1, 0.0), yaw=0.0)
    J.face_expr(f0, eye='stars', mouth='happy_open', fx='none')
    J.cheer_dance(f0, f1)
    M.place(f0, (1.5, 8.8, 0.0), yaw=-25.0)
    M.face_expr(f0, eye='stars', mouth='happy_open', fx='none')
    M.cheer_dance(f0, f1)
    d.sfx(f0 + d.sec(0.22), 'tada', -1); d.sfx(f0 + d.sec(0.55), 'sparkle', -1)

    # 14 (1.8s): EARTHQUAKE CLIFFHANGER! Giant Love Girl steps right into the Temple Archway (`y=15.6`) blocking the way!
    f0, f1 = d.add_shot(1.8, eye=(-3.8, 6.2, 1.45), look=(0.0, 15.2, 3.25), fov=54.0, roll=5.0,
                        shake=0.35, shake_at=0.45, shake_dur=0.35, dof_fstop=4.0)
    GG.place(f0, (0.0, 15.6, 0.0), yaw=0.0)
    GG.face_expr(f0, eye='hearts', mouth='evil_grin', fx='hearts')
    GG.villain_menace_laugh(f0, f1, look_at=(0.0, 9.1, 1.2))
    J.place(f0, (-0.8, 9.0, 0.0), yaw=180.0)
    M.place(f0, ( 0.8, 9.0, 0.0), yaw=180.0)
    J.face_expr(f0, eye='popout', mouth='scream', fx='sweat')
    M.face_expr(f0, eye='popout', mouth='scream', fx='sweat')
    J.react_pop(f0, f1, 'gasp_step_back')
    M.react_pop(f0, f1, 'gasp_step_back')
    d.sfx(f0 + d.sec(0.42), 'crash', -1); d.sfx(f0 + d.sec(0.60), 'note/bassattack', -1)

    # 15 (1.6s): Heroic showdown close-up — Tiny JJ narrows his eyes & charges onto the Final Checkered Bridge!
    f0, f1 = d.shot_closeup(1.6, (-0.8, 9.0, 0.0), actor_yaw=180.0, scale=0.72,
                            fill=0.45, yaw_off=-14.0, fov=38.0, roll=-4.0, dof_fstop=2.2)
    GG.park_offstage(f0, loc=(22.0, -22.0, -5.0))
    J.place(f0, (-0.8, 9.0, 0.0), yaw=180.0)
    J.face_expr(f0, eye='normal', mouth='angry', fx='none')
    J.react_pop(f0, f1, 'smug_nod', look_at=(0.0, 16.0, 3.0))
    d.sfx(f0 + d.sec(0.25), 'laser_zap', -2)

    music = [
        (0.0, 26.0, 'Marty Gots a Plan', -8.8),
    ]
    return save_and_render_act('act7', d, music, width=width, height=height, samples=samples, render_video=render_video, stage=stage)


if __name__ == '__main__':
    w = int(os.environ.get('ACT_W', '1280'))
    h = int(os.environ.get('ACT_H', '720'))
    s = int(os.environ.get('ACT_SAMPLES', '6'))
    rv = os.environ.get('ACT_RENDER', '1') != '0'
    build_act7(width=w, height=h, samples=s, render_video=rv)
