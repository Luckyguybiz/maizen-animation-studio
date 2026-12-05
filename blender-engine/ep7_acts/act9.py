"""Act 9 (14 shots @ 60 FPS): CURE TRANSFORMATION, FINISH TROPHY & GIANT MIKEY TWIST ENDING!"""
import math
import os
import sys
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (
    load_engine, build_set_act9_podium_plaza,
    spawn_tiny_jj, spawn_giant_girl, spawn_cured_sister, spawn_obby_mikey,
    save_and_render_act,
)

be = load_engine()
from blender_engine.render_setup import reset_scene, MaterialLibrary
from blender_engine.world import make_comic_text
from blender_engine.anim import Director, anim_hide, anim_pop_in
from blender_engine.motion import ActorMotion


def build_act9(width=1280, height=720, samples=6, render_video=True):
    FPS = 60
    scene = reset_scene(fps=FPS, width=width, height=height, samples=samples, motion_blur=False)
    mats = MaterialLibrary('ligabka-clean')
    props = build_set_act9_podium_plaza(mats)
    stage = props['stage']
    trophy = props['trophy']
    potion = props['potion']
    tape = props['tape']

    jj = spawn_tiny_jj(mats, 'JJ', scale=1.0)
    mikey = spawn_obby_mikey(mats, 'Mikey', scale=1.0)
    giant = spawn_giant_girl(mats, 'GiantGirl', scale=2.85)
    sister = spawn_cured_sister(mats, 'SisterCured', scale=1.0)
    for ac, r in ((jj, 0.30), (mikey, 0.30), (giant, 0.28), (sister, 0.30)):
        stage.register_actor(ac, radius=r, height=1.90)

    d = Director(scene, fps=FPS)
    J = ActorMotion(jj, stage, d, fps=FPS)
    M = ActorMotion(mikey, stage, d, fps=FPS)
    G = ActorMotion(giant, stage, d, fps=FPS)
    S = ActorMotion(sister, stage, d, fps=FPS)

    txt_win  = make_comic_text(mats, 'WINNERS!!', (0.0, 9.6, 3.4), size=0.65, color=(1.0, 0.90, 0.18), name='TxtWinners')
    txt_ohno = make_comic_text(mats, 'OH NO!!', (-1.5, 4.5, 2.2), size=0.68, color=(1.0, 0.18, 0.35), name='TxtEndOhNo')
    anim_hide(txt_win, 1, False)
    anim_hide(txt_ohno, 1, False)

    J.place(1, (-1.2, -6.5, 0.0), yaw=180.0, hold_before=False)
    jj.set_root(1, scale=(0.72, 0.72, 0.72), interp='CONSTANT')
    M.place(1, ( 1.2, -6.5, 0.0), yaw=180.0, hold_before=False)
    G.place(1, ( 0.0, -4.5, 0.0), yaw=0.0, hold_before=False)
    S.park_offstage(1, loc=(22.0, -22.0, -5.0))

    # 1 (2.0s): THE CURE TRANSFORMATION! Giant Girl shrinks step-by-step (`2.85x -> 1.6x -> 1.0x Cured Sister`)!
    f0, f1 = d.add_shot(2.0, eye=(-3.8, -8.5, 1.85), look=(0.0, -4.5, 2.15), fov=50.0,
                        look_end=(0.0, -4.5, 1.25), dof_fstop=3.6)
    G.place(f0, (0.0, -4.5, 0.0), yaw=0.0)
    giant.set_root(f0, scale=(1.0, 1.0, 1.0), interp='EXPO', easing='EASE_OUT')
    giant.set_root(f0 + d.sec(0.55), scale=(0.62, 0.62, 0.62), interp='EXPO', easing='EASE_OUT')
    giant.set_root(f0 + d.sec(1.05), scale=(0.35, 0.35, 0.35), interp='BACK', easing='EASE_OUT', back=1.5)
    G.park_offstage(f0 + d.sec(1.08), loc=(22.0, -22.0, -5.0))
    S.place(f0 + d.sec(1.08), (0.0, -4.5, 0.0), yaw=0.0)
    S.face_expr(f0 + d.sec(1.08), eye='normal', mouth='gasp_o', fx='stars')
    S.idle_alive(f0 + d.sec(1.08), f1)
    d.sfx(f0 + d.sec(0.15), 'slide_down', -1); d.sfx(f0 + d.sec(0.65), 'sparkle', -1); d.sfx(f0 + d.sec(1.08), 'tada', -1)

    # 2 (1.6s): Cured normal-size JJ Sister blinks happily (`"Huh? Wow!"`) — curse 100% broken!
    f0, f1 = d.shot_closeup(1.6, (0.0, -4.5, 0.0), actor_yaw=0.0, scale=1.0,
                            fill=0.45, yaw_off=12.0, fov=38.0, roll=-3.0, dof_fstop=2.2)
    S.place(f0, (0.0, -4.5, 0.0), yaw=0.0)
    S.face_expr(f0, eye='normal', mouth='happy_open', fx='none')
    S.cheer_dance(f0, f1)
    d.sfx(f0 + d.sec(0.20), 'giggle', -2); d.sfx(f0 + d.sec(0.50), 'heart_chime', -3)

    # 3 (1.6s): BONUS POP! Leftover emerald sparkle splashes Tiny JJ — popping him BACK to normal 1.0x height!
    f0, f1 = d.add_shot(1.6, eye=(0.8, -8.5, 1.35), look=(-1.2, -6.5, 1.15), fov=42.0, roll=3.0, dof_fstop=2.8)
    J.place(f0, (-1.2, -6.5, 0.0), yaw=165.0)
    jj.set_root(f0, scale=(0.72, 0.72, 0.72), interp='BACK', easing='EASE_OUT', back=1.8)
    jj.set_root(f0 + d.sec(0.55), scale=(1.0, 1.0, 1.0), interp='CONSTANT')
    J.face_expr(f0, eye='stars', mouth='happy_open', fx='none')
    J.cheer_dance(f0 + d.sec(0.56), f1)
    d.sfx(f0 + d.sec(0.20), 'boing', -1); d.sfx(f0 + d.sec(0.55), 'tada', -2)

    # 4 (1.6s): Sweet family reunion — JJ, Sister & Mikey wave & jump happily before the FINISH Arch!
    f0, f1 = d.add_shot(1.6, eye=(0.0, -8.2, 1.55), look=(0.0, -5.0, 1.35), fov=48.0, dof_fstop=3.4)
    J.place(f0, (-1.4, -5.2, 0.0), yaw=0.0)
    S.place(f0, ( 0.0, -5.0, 0.0), yaw=0.0)
    M.place(f0, ( 1.4, -5.2, 0.0), yaw=0.0)
    J.cheer_dance(f0, f1)
    S.cheer_dance(f0, f1)
    M.cheer_dance(f0, f1)
    d.sfx(f0 + d.sec(0.20), 'giggle', -2)

    # 5 (2.0s): CROSSING THE FINISH LINE TOGETHER! JJ, Sister & Mikey sprint Side-by-Side snapping `FinishRedTape`!
    f0, f1 = d.add_shot(2.0, eye=(0.0, 2.8, 1.65), look=(0.0, -2.5, 1.35), fov=52.0,
                        eye_end=(0.0, 4.2, 1.75), dof_fstop=4.0)
    J.place(f0, (-1.5, -5.2, 0.0), yaw=180.0)
    S.place(f0, ( 0.0, -5.0, 0.0), yaw=180.0)
    M.place(f0, ( 1.5, -5.2, 0.0), yaw=180.0)
    J.walk_path(f0, f1, [(-1.5, 1.2, 0.0)], style='run', end_yaw=180.0)
    S.walk_path(f0, f1, [( 0.0, 1.4, 0.0)], style='run', end_yaw=180.0)
    M.walk_path(f0, f1, [( 1.5, 1.2, 0.0)], style='run', end_yaw=180.0)
    anim_hide(tape, f0 + d.sec(0.95), False)
    d.sfx(f0 + d.sec(0.95), 'whip', -1); d.sfx(f0 + d.sec(1.05), 'tada', -1)

    # 6 (2.0s): CHAMPIONS ON THE PODIUM (`12:15` match!)! JJ (#1 Gold), Sister (#2 Silver) & Mikey (#3 Bronze) + `WINNERS!!`!
    f0, f1 = d.add_shot(2.0, eye=(0.0, 4.2, 1.95), look=(0.0, 9.6, 1.85), fov=50.0,
                        fov_end=44.0, dof_fstop=3.8)
    trophy.location = (0.0, 8.95, 0.86)
    J.place(f0, ( 0.0, 9.6, 0.85), yaw=0.0)
    S.place(f0, (-2.1, 9.5, 0.55), yaw=15.0)
    M.place(f0, ( 2.1, 9.5, 0.40), yaw=-15.0)
    J.face_expr(f0, eye='stars', mouth='happy_open')
    S.face_expr(f0, eye='normal', mouth='happy_open')
    M.face_expr(f0, eye='stars', mouth='happy_open')
    J.cheer_dance(f0, f1)
    S.cheer_dance(f0, f1)
    M.cheer_dance(f0, f1)
    anim_pop_in(txt_win, f0 + d.sec(0.28), f1, loc=(0.0, 8.8, 3.35), scale=0.68, cam_eye=(0.0, 4.2, 1.95), fps=FPS)
    d.sfx(f0 + d.sec(0.18), 'tada', -1); d.sfx(f0 + d.sec(0.60), 'sparkle', -1)

    # 7 (1.5s): Close-up on the gleaming Golden Obby Trophy & beaming JJ!
    f0, f1 = d.shot_closeup(1.5, (0.0, 9.6, 0.85), actor_yaw=0.0, scale=1.0,
                            fill=0.45, yaw_off=-12.0, fov=38.0, roll=3.0, dof_fstop=2.2)
    J.place(f0, (0.0, 9.6, 0.85), yaw=0.0)
    J.star_amazed_bounce(f0, f1, look_at=(0.0, 8.95, 1.4))
    d.sfx(f0 + d.sec(0.20), 'sparkle', -2)

    # 8 (1.7s): VICTORY CAKE BANQUET! JJ & Sister happily eat `PlazaVictoryCake` while thirsty Mikey eyes `MikeyGiantPotion`!
    f0, f1 = d.add_shot(1.7, eye=(1.2, 0.8, 1.55), look=(4.2, 3.5, 1.15), fov=48.0, dof_fstop=3.4)
    J.place(f0, (2.5, 2.8, 0.0), yaw=90.0)
    S.place(f0, (4.6, 1.4, 0.0), yaw=180.0)
    M.place(f0, (2.6, 4.3, 0.0), yaw=90.0)
    J.eat_chomp(f0, f1, chomps=3)
    S.eat_chomp(f0, f1, chomps=3)
    M.face_expr(f0, eye='stars', mouth='tongue_silly', fx='question')
    M.star_amazed_bounce(f0, f1, look_at=(4.6, 4.25, 1.1))
    d.sfx(f0 + d.sec(0.30), 'chomp', -3)

    # 9 (1.5s): Mikey gulps down the glowing Pink Giant Potion (`gulp! gulp!`)!
    f0, f1 = d.shot_closeup(1.5, (2.6, 4.3, 0.0), actor_yaw=0.0, scale=1.0,
                            fill=0.45, yaw_off=12.0, fov=38.0, roll=3.0, dof_fstop=2.2)
    anim_hide(potion, f0 + d.sec(0.45), False)
    M.place(f0, (2.6, 4.3, 0.0), yaw=0.0)
    M.face_expr(f0, eye='squint', mouth='happy_open', fx='hearts')
    M.eat_chomp(f0, f1, chomps=2)
    d.sfx(f0 + d.sec(0.25), 'lava_bubble', -2); d.sfx(f0 + d.sec(0.75), 'boing', -1)

    # 10 (1.5s): JJ & Sister freeze mid-bite as a HUGE shadow falls across the cake table!
    f0, f1 = d.add_shot(1.5, eye=(1.6, 0.6, 1.35), look=(3.4, 2.2, 1.25), fov=44.0, roll=-4.0,
                        punch=0.10, punch_at=0.22, dof_fstop=2.8)
    M.park_offstage(f0, loc=(-20.0, -22.0, -5.0))
    J.place(f0, (2.4, 2.5, 0.0), yaw=180.0)
    S.place(f0, (3.8, 1.4, 0.0), yaw=180.0)
    J.face_expr(f0, eye='popout', mouth='gasp_o', fx='sweat')
    S.face_expr(f0, eye='popout', mouth='gasp_o', fx='sweat')
    J.react_pop(f0, f1, 'shock', look_at=(2.6, 5.5, 4.8))
    S.react_pop(f0, f1, 'shock', look_at=(2.6, 5.5, 4.8))
    d.sfx(f0 + d.sec(0.18), 'eye_pop', -1); d.sfx(f0 + d.sec(0.35), 'note/bassattack', -1)

    # 11 (2.5s): FINAL TWIST GAG!! MIKEY GROWS 2.75X GIANT (`5.5m`!) with GIANT YELLOW STAR EYES while JJ & Sister run screaming `OH NO!!`!
    f0, f1 = d.add_shot(2.5, eye=(-3.8, -1.8, 1.65), look=(0.6, 4.2, 2.55), fov=56.0, roll=-4.0,
                        shake=0.34, shake_at=0.55, shake_dur=0.45, dof_fstop=4.2)
    M.place(f0, (1.6, 5.4, 0.0), yaw=0.0)
    mikey.set_root(f0, scale=(1.0, 1.0, 1.0), interp='EXPO', easing='EASE_OUT')
    mikey.set_root(f0 + d.sec(0.65), scale=(2.75, 2.75, 2.75), interp='BACK', easing='EASE_OUT', back=1.6)
    M.face_expr(f0 + d.sec(0.45), eye='stars', mouth='happy_open', fx='hearts')
    M.cheer_dance(f0 + d.sec(0.66), f1)
    J.place(f0, (-1.8, 2.5, 0.0), yaw=145.0)
    S.place(f0, (-0.3, 2.2, 0.0), yaw=165.0)
    J.face_expr(f0 + d.sec(0.55), eye='popout', mouth='scream', fx='sweat')
    S.face_expr(f0 + d.sec(0.55), eye='popout', mouth='scream', fx='sweat')
    J.panic_scream(f0 + d.sec(0.55), f1, arms_wide=True, flap_mouth=True)
    S.panic_scream(f0 + d.sec(0.55), f1, arms_wide=True, flap_mouth=True)
    anim_pop_in(txt_ohno, f0 + d.sec(0.75), f1, loc=(-1.1, 1.6, 2.15), scale=0.68, cam_eye=(-3.8, -1.8, 1.65), fps=FPS)
    d.sfx(f0 + d.sec(0.20), 'slide_up', -1); d.sfx(f0 + d.sec(0.65), 'crash', -1); d.sfx(f0 + d.sec(0.85), 'scream', -1); d.sfx(f0 + d.sec(1.40), 'note/banjo', -1)

    music = [
        (0.0, 20.0, 'Life of Riley', -8.5),
    ]
    return save_and_render_act('act9', d, music, width=width, height=height, samples=samples, render_video=render_video, stage=stage)


if __name__ == '__main__':
    w = int(os.environ.get('ACT_W', '1280'))
    h = int(os.environ.get('ACT_H', '720'))
    s = int(os.environ.get('ACT_SAMPLES', '6'))
    rv = os.environ.get('ACT_RENDER', '1') != '0'
    build_act9(width=w, height=h, samples=s, render_video=rv)
