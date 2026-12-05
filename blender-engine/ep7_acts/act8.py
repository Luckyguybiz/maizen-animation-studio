"""Act 8 (18 shots @ 60 FPS): FINAL LASER BRIDGE, TEAM SLIME PASS & EMERALD CURE BEAM!"""
import math
import os
import sys
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (
    load_engine, build_set_act8_finish_bridge,
    spawn_tiny_jj, spawn_giant_girl, spawn_obby_mikey,
    save_and_render_act,
)

be = load_engine()
from blender_engine.render_setup import reset_scene, MaterialLibrary
from blender_engine.world import make_comic_text
from blender_engine.rig import apply_key_ease
from blender_engine.anim import Director, anim_hide, anim_pop_in
from blender_engine.motion import ActorMotion


def build_act8(width=1280, height=720, samples=6, render_video=True):
    FPS = 60
    scene = reset_scene(fps=FPS, width=width, height=height, samples=samples, motion_blur=False)
    mats = MaterialLibrary('ligabka-clean')
    props = build_set_act8_finish_bridge(mats)
    stage = props['stage']
    blaster = props['blaster']
    cure_beam = props['cure_beam']
    shock_heart = props['shock_heart']
    slime = props['slime']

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

    txt_fire = make_comic_text(mats, 'CURE BEAM!!', (-0.8, 8.5, 2.1), size=0.58, color=(0.22, 1.0, 0.50), name='TxtCure')
    anim_hide(txt_fire, 1, False)
    anim_hide(cure_beam, 1, False)
    anim_hide(shock_heart, 1, False)
    blaster.location = (-0.8, -5.0, 0.9)
    anim_hide(blaster, 1, False)

    J.place(1, (-1.2, -6.5, 0.0), yaw=180.0, hold_before=False)
    M.place(1, ( 1.2, -6.5, 0.0), yaw=180.0, hold_before=False)
    G.place(1, ( 0.0, 17.5, 0.0), yaw=0.0, hold_before=False)

    # 1 (1.8s): Epic Final Arena Reveal — Pink-and-Gold Runway, Neon Pink Love-Lasers, Giant Girl guarding `FINISH` Arch!
    f0, f1 = d.add_shot(1.8, eye=(-3.8, -9.5, 2.35), look=(0.0, 18.0, 3.15), fov=54.0,
                        eye_end=(-3.2, -7.2, 2.15), dof_fstop=4.8)
    J.walk_path(f0, f1, [(-1.2, -3.5, 0.0)], style='run', end_yaw=180.0)
    M.walk_path(f0, f1, [( 1.2, -3.5, 0.0)], style='run', end_yaw=180.0)
    G.villain_menace_laugh(f0, f1, look_at=(0.0, -4.0, 1.2))
    d.sfx(f0 + d.sec(0.20), 'laser_zap', -2); d.sfx(f0 + d.sec(0.65), 'note/bassattack', -2)

    # 2 (1.7s): LASER ACROBATICS! JJ leaps OVER Laser #1 while Mikey limbo-slides UNDER Laser #2!
    f0, f1 = d.add_shot(1.7, eye=(4.4, 1.0, 1.45), look=(0.0, 1.0, 0.95), fov=48.0, roll=-4.0, dof_fstop=3.4)
    G.park_offstage(f0, loc=(22.0, -22.0, -5.0))
    J.place(f0, (-1.4, -3.2, 0.0), yaw=180.0)
    M.place(f0, ( 1.4, -0.5, 0.0), yaw=180.0)
    J.jump_to(f0, f1, (-1.4, 5.2, 0.0), height=1.75, end_yaw=180.0)
    M.duck_limbo(f0, f1, [(1.4, 5.2, 0.0)], end_yaw=180.0)
    d.sfx(f0 + d.sec(0.20), 'boing', -2); d.sfx(f0 + d.sec(0.55), 'laser_zap', -2)

    # 3 (1.5s): Mikey's turtle shell barely grazes the top pink laser -> tiny comedic hop rubbing his shell (`"Ow ow!"`)!
    f0, f1 = d.shot_closeup(1.5, (1.4, 5.2, 0.0), actor_yaw=180.0, scale=0.88,
                            fill=0.45, yaw_off=-14.0, fov=38.0, roll=4.0, dof_fstop=2.3)
    M.place(f0, (1.4, 5.2, 0.0), yaw=180.0)
    M.face_expr(f0, eye='popout', mouth='scream', fx='sweat')
    M.react_pop(f0, f1, 'shock')
    d.sfx(f0 + d.sec(0.18), 'laser_zap', -1); d.sfx(f0 + d.sec(0.32), 'boing', -2)

    # 4 (1.7s): BOSS SHOCKWAVE (`"Are you ready?!"` 10:32 transcript!)! Giant Girl slams the runway!
    f0, f1 = d.add_shot(1.7, eye=(-4.6, 10.5, 1.65), look=(0.0, 15.8, 2.85), fov=54.0, roll=5.0,
                        shake=0.36, shake_at=0.52, shake_dur=0.35, dof_fstop=4.0)
    G.place(f0, (0.0, 16.5, 0.0), yaw=0.0)
    G.face_expr(f0, eye='hearts', mouth='angry', fx='hearts')
    G.jump_to(f0, f0 + d.sec(0.55), (0.0, 15.5, 0.0), height=1.4, end_yaw=0.0)
    G.cast_love_magic(f0 + d.sec(0.56), f1, target_pos=(0.0, 7.5, 1.0), beam_obj=shock_heart)
    d.sfx(f0 + d.sec(0.52), 'crash', -1); d.sfx(f0 + d.sec(0.75), 'love_beam', -1)

    # 5 (1.6s): JJ tumbles right (`x: 0.8 -> 2.2`) while Mikey is safely left (`x: -1.8`), and `HeroBlaster` skids toward Slime Pad!
    f0, f1 = d.add_shot(1.6, eye=(3.6, 3.2, 1.35), look=(0.0, 6.0, 0.75), fov=48.0, roll=-4.0,
                        shake=0.22, shake_at=0.18, shake_dur=0.24, dof_fstop=3.2)
    G.park_offstage(f0, loc=(22.0, -22.0, -5.0))
    M.place(f0, (-1.8, 5.2, 0.0), yaw=180.0)
    M.react_pop(f0, f1, 'cower')
    J.place(f0, (0.8, 6.2, 0.0), yaw=180.0)
    J.face_expr(f0, eye='panic_blue', mouth='scream', fx='sweat')
    J.knockback_tumble(f0, f1, land_pos=(2.0, 4.8, 0.0), end_yaw=180.0)
    anim_hide(blaster, f0, True)
    blaster.location = (0.4, 6.2, 0.35); blaster.keyframe_insert('location', frame=f0)
    blaster.location = (-2.4, 6.5, 0.18); blaster.keyframe_insert('location', frame=f1)
    d.sfx(f0 + d.sec(0.18), 'bonk', -2); d.sfx(f0 + d.sec(0.65), 'clang', -2)

    # 6 (1.5s): Giant Girl's giant pink boot steps dangerously close to the fallen Emerald Blaster — she grins in triumph!
    f0, f1 = d.shot_closeup(1.5, (0.0, 14.2, 0.0), actor_yaw=0.0, scale=2.85,
                            fill=0.45, yaw_off=14.0, fov=38.0, roll=3.0, dof_fstop=2.4)
    J.park_offstage(f0, loc=(-22.0, -22.0, -5.0))
    M.park_offstage(f0, loc=(-20.0, -22.0, -5.0))
    G.place(f0, (0.0, 14.2, 0.0), yaw=0.0)
    G.face_expr(f0, eye='hearts', mouth='evil_grin', fx='hearts')
    G.villain_menace_laugh(f0, f1, look_at=(-2.4, 6.5, 0.2))
    d.sfx(f0 + d.sec(0.22), 'evil_laugh', -2)

    # 7 (1.6s): HEROIC TEAMWORK! Mikey dives, scoops up the Emerald Blaster & jumps onto `BossPassSlime` (`-3.4, 6.5`)!
    f0, f1 = d.add_shot(1.6, eye=(-1.2, 2.6, 1.35), look=(-2.8, 6.5, 1.15), fov=48.0, roll=3.0, dof_fstop=3.2)
    G.park_offstage(f0, loc=(22.0, -22.0, -5.0))
    M.place(f0, (-1.8, 5.2, 0.0), yaw=-90.0)
    M.face_expr(f0, eye='stars', mouth='happy_open', fx='none')
    anim_hide(blaster, f0 + d.sec(0.45), False)
    M.jump_to(f0, f0 + d.sec(0.65), (-3.4, 6.5, 1.15), height=0.85, end_yaw=90.0)
    M.jump_to(f0 + d.sec(0.66), f1, (-2.8, 6.8, 3.8), height=1.4, end_yaw=90.0)
    d.sfx(f0 + d.sec(0.65), 'slime_bounce', -1); d.sfx(f0 + d.sec(0.75), 'slide_up', -2)

    # 8 (1.7s): ALLEY-OOP SKY PASS! Airborne Mikey hurls `HeroBlaster` across the sky straight to Tiny JJ!
    f0, f1 = d.add_shot(1.7, eye=(0.0, 1.6, 1.65), look=(-0.4, 5.8, 1.85), fov=50.0, dof_fstop=3.6)
    M.place(f0, (-2.8, 6.8, 3.2), yaw=90.0)
    M.throw_prop(f0, f1, blaster, (-2.4, 6.8, 3.2), (1.4, 5.8, 1.1), arc_h=1.2, end_hide=True)
    J.place(f0, (2.0, 4.8, 0.0), yaw=-75.0)
    J.face_expr(f0, eye='stars', mouth='happy_open', fx='none')
    J.jump_to(f0 + d.sec(0.55), f1, (1.2, 5.8, 0.0), height=0.95, end_yaw=180.0)
    d.sfx(f0 + d.sec(0.35), 'whoosh', -1); d.sfx(f0 + d.sec(1.25), 'clang', -2)

    # 9 (1.6s): ACTION HERO CLOSE-UP! Tiny JJ locks the glowing green Emerald Blaster forward (`CURE BEAM!!`)!
    f0, f1 = d.shot_closeup(1.6, (1.2, 5.8, 0.0), actor_yaw=180.0, scale=0.72,
                            fill=0.46, yaw_off=-15.0, fov=36.0, roll=-4.0, dof_fstop=2.2)
    M.park_offstage(f0, loc=(-20.0, -22.0, -5.0))
    blaster.parent = jj.hand_r
    blaster.location = (0, -0.08, -0.18)
    blaster.rotation_euler = (math.radians(90), 0, 0)
    anim_hide(blaster, f0, True)
    J.place(f0, (1.2, 5.8, 0.0), yaw=180.0)
    J.face_expr(f0, eye='normal', mouth='angry', fx='none')
    J.react_pop(f0, f1, 'point_excite', look_at=(0.0, 15.5, 3.2))
    anim_pop_in(txt_fire, f0 + d.sec(0.25), f1, loc=(0.5, 6.5, 1.55), scale=0.48, cam_eye=(1.2, 7.2, 1.2), fps=FPS)
    d.sfx(f0 + d.sec(0.22), 'sparkle', -1); d.sfx(f0 + d.sec(0.50), 'laser_zap', -1)

    # 10 (1.5s): Giant Girl gasps (`"Huh?!"`) as green emerald light reflects in her giant pink heart eyes!
    f0, f1 = d.shot_closeup(1.5, (0.0, 15.5, 0.0), actor_yaw=0.0, scale=2.85,
                            fill=0.45, yaw_off=12.0, fov=38.0, roll=4.0, punch=0.10, punch_at=0.22, dof_fstop=2.4)
    J.park_offstage(f0, loc=(-22.0, -22.0, -5.0))
    G.place(f0, (0.0, 15.5, 0.0), yaw=0.0)
    G.face_expr(f0, eye='wide_shock', mouth='gasp_o', fx='exclaim')
    G.react_pop(f0, f1, 'shock', look_at=(1.2, 5.8, 1.0))
    d.sfx(f0 + d.sec(0.20), 'eye_pop', -1); d.sfx(f0 + d.sec(0.35), 'gasp', -2)

    # 11 (2.2s): BLAZING EMERALD CURE BEAM!! Tiny JJ fires a dazzling green energy beam straight into Giant Love Girl!
    f0, f1 = d.add_shot(2.2, eye=(-4.4, 3.5, 1.85), look=(0.2, 12.0, 2.45), fov=54.0, roll=-3.0,
                        shake=0.28, shake_at=0.35, shake_dur=0.65, dof_fstop=4.2)
    J.place(f0, (0.4, 5.8, 0.0), yaw=180.0)
    J.react_pop(f0, f1, 'point_excite', look_at=(0.0, 15.5, 3.0))
    G.place(f0, (0.0, 15.5, 0.0), yaw=0.0)
    G.face_expr(f0 + d.sec(0.40), eye='stars', mouth='gasp_o', fx='stars')
    G.dizzy_wobble(f0 + d.sec(0.40), f1, spin_turns=2.5)
    anim_hide(cure_beam, f0 + d.sec(0.30), True)
    cure_beam.location = (0.2, 10.6, 1.85)
    cure_beam.scale = (0.2, 0.1, 0.2); cure_beam.keyframe_insert('scale', frame=f0 + d.sec(0.30))
    apply_key_ease(cure_beam, f0 + d.sec(0.30), interp='EXPO', easing='EASE_OUT')
    cure_beam.scale = (1.35, 1.0, 1.35); cure_beam.keyframe_insert('scale', frame=f0 + d.sec(0.65))
    d.sfx(f0 + d.sec(0.30), 'laser_zap', -1); d.sfx(f0 + d.sec(0.45), 'sparkle', -1); d.sfx(f0 + d.sec(0.85), 'tada', -1)

    # 12 (1.6s): Mikey lands beside JJ cheering with star-eyes as golden cure light envelops the FINISH Arch!
    f0, f1 = d.add_shot(1.6, eye=(0.0, 2.8, 1.25), look=(0.0, 6.2, 1.15), fov=46.0, dof_fstop=3.2)
    G.park_offstage(f0, loc=(22.0, -22.0, -5.0))
    anim_hide(cure_beam, f0, False)
    J.place(f0, (-0.8, 5.8, 0.0), yaw=180.0)
    M.place(f0, ( 0.8, 5.8, 0.0), yaw=180.0)
    J.face_expr(f0, eye='stars', mouth='happy_open')
    M.face_expr(f0, eye='stars', mouth='happy_open')
    J.cheer_dance(f0, f1)
    M.cheer_dance(f0, f1)
    d.sfx(f0 + d.sec(0.18), 'sparkle', -1); d.sfx(f0 + d.sec(0.55), 'giggle', -2)

    music = [
        (0.0, 22.0, 'Run Amok', -8.2),
    ]
    return save_and_render_act('act8', d, music, width=width, height=height, samples=samples, render_video=render_video, stage=stage)


if __name__ == '__main__':
    w = int(os.environ.get('ACT_W', '1280'))
    h = int(os.environ.get('ACT_H', '720'))
    s = int(os.environ.get('ACT_SAMPLES', '6'))
    rv = os.environ.get('ACT_RENDER', '1') != '0'
    build_act8(width=w, height=h, samples=s, render_video=rv)
