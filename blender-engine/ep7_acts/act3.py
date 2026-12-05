"""Act 3 (1:56 - 2:54, 32 shots @ 60 FPS): SHATTERING GLASS BRIDGE & SWINGING LOVE-HAMMERS!"""
import math
import os
import sys
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (
    load_engine, build_set_act3_glass_bridge,
    spawn_tiny_jj, spawn_giant_girl, save_and_render_act,
)

be = load_engine()
from blender_engine.render_setup import reset_scene, MaterialLibrary
from blender_engine.world import make_comic_text, make_box
from blender_engine.rig import apply_key_ease
from blender_engine.anim import Director, anim_hide, anim_pop_in
from blender_engine.motion import ActorMotion


def _swing_hammers(hammers, f0, f1, cycles=1.5):
    for idx, piv in enumerate(hammers):
        sgn = 1.0 if idx % 2 == 0 else -1.0
        n_steps = max(4, int(round(cycles * 4)))
        for k in range(n_steps + 1):
            fk = f0 + int(round((f1 - f0) * (k / n_steps)))
            ang = math.sin(k * math.pi * 0.5) * math.radians(52.0) * sgn
            piv.rotation_euler = (0.0, ang, 0.0)
            piv.keyframe_insert('rotation_euler', frame=fk)
            apply_key_ease(piv, fk, interp='SINE', easing='EASE_IN_OUT')


def build_act3(width=1280, height=720, samples=6, render_video=True):
    FPS = 60
    scene = reset_scene(fps=FPS, width=width, height=height, samples=samples, motion_blur=False)
    mats = MaterialLibrary('ligabka-clean')
    props = build_set_act3_glass_bridge(mats)
    stage = props['stage']
    hammers = props['hammers']
    break_panes = props['break_panes']

    jj = spawn_tiny_jj(mats, 'TinyJJ', scale=0.72)
    giant = spawn_giant_girl(mats, 'GiantGirl', scale=2.85)
    stage.register_actor(jj, radius=0.30, height=1.90)
    stage.register_actor(giant, radius=0.28, height=1.90)

    d = Director(scene, fps=FPS)
    J = ActorMotion(jj, stage, d, fps=FPS)
    G = ActorMotion(giant, stage, d, fps=FPS)

    pebble = make_box('TestPebble', (0, -2.5, 0.4), (0.22, 0.22, 0.22), mats.block('cobblestone'))
    txt_phew = make_comic_text(mats, 'NICE!!', (-1.4, 4.5, 1.8), size=0.52, color=(0.25, 1.0, 0.55), name='TxtNice')
    anim_hide(pebble, 1, False)
    anim_hide(txt_phew, 1, False)

    J.place(1, (0.0, -5.5, 0.0), yaw=180.0, hold_before=False)
    G.park_offstage(1, loc=(22.0, -22.0, -5.0))

    # 1 (1.7s): Tiny JJ crash-lands onto Island A & wobbles dizzy with 3 spinning golden stars (`"Ouch! Ow ow!"`)!
    f0, f1 = d.add_shot(1.7, eye=(2.0, -3.2, 1.15), look=(0.0, -5.5, 0.85), fov=44.0, roll=-4.0,
                        shake=0.22, shake_at=0.20, shake_dur=0.24, dof_fstop=2.8)
    J.place(f0, (0.0, -6.2, 1.8), yaw=180.0)
    J.face_expr(f0, eye='dizzy', mouth='scream', fx='stars')
    J.knockback_tumble(f0, f0 + d.sec(0.65), land_pos=(0.0, -5.2, 0.0), end_yaw=180.0)
    J.dizzy_wobble(f0 + d.sec(0.66), f1, spin_turns=1.6)
    d.sfx(f0 + d.sec(0.20), 'splat', -2); d.sfx(f0 + d.sec(0.66), 'dizzy', -2)

    # 2 (1.8s): Wide establishing reveal — Deadly Cyan & Pink Glass Bridge + Swinging Pink Love-Hammers beyond!
    f0, f1 = d.add_shot(1.8, eye=(-3.8, -6.8, 2.55), look=(0.0, 12.0, 1.25), fov=52.0,
                        eye_end=(-3.2, -5.2, 2.35), dof_fstop=4.6)
    _swing_hammers(hammers, f0, f1, cycles=1.0)
    J.face_expr(f0, eye='wide_shock', mouth='gasp_o', fx='question')
    J.idle_alive(f0, f1, look_at=(0.0, 6.0, 0.0))
    d.sfx(f0 + d.sec(0.22), 'gasp', -3)

    # 3 (1.6s): Smart JJ test! JJ tosses a cobblestone pebble onto the right Pink Glass Pane (`GlassR_0`)!
    f0, f1 = d.add_shot(1.6, eye=(-2.4, -4.0, 1.25), look=(0.6, -0.2, 0.45), fov=46.0, roll=3.0, dof_fstop=3.0)
    J.place(f0, (-0.4, -2.6, 0.0), yaw=155.0)
    J.face_expr(f0, eye='normal', mouth='smug', fx='none')
    J.throw_prop(f0, f0 + d.sec(0.95), pebble, (-0.2, -2.2, 0.9), (1.45, 1.0, 0.0), arc_h=0.95, end_hide=True)
    # Shatter/drop right pink pane!
    bp0 = break_panes[0]
    bp0.location = (1.45, 1.0, -0.08); bp0.keyframe_insert('location', frame=f0 + d.sec(0.92))
    apply_key_ease(bp0, f0 + d.sec(0.92), interp='QUAD', easing='EASE_IN')
    bp0.location = (1.45, 1.0, -7.5); bp0.keyframe_insert('location', frame=f1)
    d.sfx(f0 + d.sec(0.92), 'crash', -2)

    # 4 (1.4s): Portrait close-up — JJ gulps with sweat drop (`"Uh-oh!"`), then nods bravely (`"Nice!"`)!
    f0, f1 = d.shot_closeup(1.4, (-0.4, -2.6, 0.0), actor_yaw=180.0, scale=0.72,
                            fill=0.45, yaw_off=-12.0, fov=38.0, roll=-3.0, dof_fstop=2.2)
    J.place(f0, (-0.4, -2.6, 0.0), yaw=180.0)
    J.face_expr(f0, eye='normal', mouth='happy_open', fx='sweat')
    J.react_pop(f0, f1, 'smug_nod', look_at=(-1.45, 1.0, 0.0))
    d.sfx(f0 + d.sec(0.22), 'sparkle', -3)

    # 5 (1.7s): BOOM!! Giant Girl lands on the back of Island A (`y=-7.5`) shaking the entire sky island!
    f0, f1 = d.add_shot(1.7, eye=(4.2, -1.8, 1.35), look=(0.0, -6.8, 2.95), fov=54.0, roll=5.0,
                        shake=0.34, shake_at=0.48, shake_dur=0.32, dof_fstop=3.8)
    G.place(f0, (0.0, -7.8, 3.8), yaw=180.0)
    G.face_expr(f0, eye='hearts', mouth='evil_grin', fx='hearts')
    G.jump_to(f0, f1, (0.0, -6.8, 0.0), height=0.8, end_yaw=180.0)
    J.place(f0, (-0.8, -2.4, 0.0), yaw=0.0)
    J.face_expr(f0, eye='popout', mouth='scream', fx='exclaim')
    J.panic_scream(f0, f1, arms_wide=True, flap_mouth=True)
    d.sfx(f0 + d.sec(0.48), 'crash', -1); d.sfx(f0 + d.sec(0.62), 'scream', -2)

    # 6 (1.7s): PARKOUR HOP #1 & #2! Tiny JJ leaps onto Cyan `GlassL_0` (-1.45, 1.0) -> diagonal leap to Cyan `GlassR_1` (+1.45, 4.6)!
    f0, f1 = d.add_shot(1.7, eye=(-3.6, 6.2, 1.95), look=(0.0, 2.6, 0.65), fov=50.0, roll=-3.0, dof_fstop=3.6)
    G.park_offstage(f0, loc=(22.0, -22.0, -5.0))
    J.place(f0, (-1.2, -2.1, 0.0), yaw=180.0)
    J.face_expr(f0, eye='normal', mouth='happy_open', fx='none')
    f_m = f0 + d.sec(0.82)
    J.jump_to(f0, f_m, (-1.45, 1.0, 0.0), height=0.95, end_yaw=145.0)
    J.jump_to(f_m + 1, f1, (1.45, 4.6, 0.0), height=1.10, end_yaw=215.0)
    anim_pop_in(txt_phew, f_m + d.sec(0.25), f1, loc=(1.45, 4.6, 1.55), scale=0.48, cam_eye=(-3.6, 6.2, 1.95), fps=FPS)
    d.sfx(f0 + d.sec(0.12), 'boing', -2); d.sfx(f_m + d.sec(0.10), 'boing', -2)

    # 7 (1.6s): Giant Girl stomps carelessly onto Pink `GlassL_1` — CRACK!! Pane shatters, making her stumble back!
    f0, f1 = d.add_shot(1.6, eye=(4.4, 6.5, 1.95), look=(-0.6, 1.5, 2.65), fov=52.0, roll=4.0,
                        shake=0.26, shake_at=0.55, shake_dur=0.26, dof_fstop=3.8)
    J.park_offstage(f0, loc=(-22.0, -22.0, -5.0))
    G.place(f0, (-0.8, -2.5, 0.0), yaw=180.0)
    G.walk_path(f0, f0 + d.sec(0.65), [(-1.0, -0.8, 0.0)], style='stomp', end_yaw=180.0)
    bp1 = break_panes[1]
    bp1.location = (-1.45, 4.6, -0.08); bp1.keyframe_insert('location', frame=f0 + d.sec(0.55))
    bp1.location = (-1.45, 4.6, -8.0); bp1.keyframe_insert('location', frame=f1)
    G.face_expr(f0 + d.sec(0.56), eye='wide_shock', mouth='gasp_o', fx='sweat')
    G.react_pop(f0 + d.sec(0.66), f1, 'gasp_step_back')
    d.sfx(f0 + d.sec(0.55), 'crash', -1); d.sfx(f0 + d.sec(0.68), 'gasp', -2)

    # 8 (1.7s): PARKOUR HOP #3 & #4! Tiny JJ flips onto Cyan `GlassL_2` (-1.45, 8.2) -> Cyan `GlassR_3` (+1.45, 11.8) -> Island B!
    f0, f1 = d.add_shot(1.7, eye=(3.6, 15.2, 2.05), look=(0.0, 9.8, 0.75), fov=50.0, roll=3.0, dof_fstop=3.6)
    G.park_offstage(f0, loc=(22.0, -22.0, -5.0))
    J.place(f0, (1.45, 4.6, 0.0), yaw=215.0)
    J.face_expr(f0, eye='stars', mouth='happy_open', fx='none')
    f_a = f0 + d.sec(0.58)
    f_b = f0 + d.sec(1.16)
    J.jump_to(f0, f_a, (-1.45, 8.2, 0.0), height=1.05, end_yaw=145.0)
    J.jump_to(f_a + 1, f_b, (1.45, 11.8, 0.0), height=1.05, end_yaw=195.0)
    J.jump_to(f_b + 1, f1, (0.0, 15.2, 0.0), height=0.95, end_yaw=180.0)
    d.sfx(f0 + d.sec(0.08), 'boing', -2); d.sfx(f_a + 2, 'boing', -2); d.sfx(f_b + 2, 'tada', -2)

    # 9 (1.5s): Close-up JJ cheers victory on Island B — UNTIL a giant pink shadow sweeps overhead (`WHOOSH!`)!
    f0, f1 = d.shot_closeup(1.5, (0.0, 15.2, 0.0), actor_yaw=180.0, scale=0.72,
                            fill=0.45, yaw_off=12.0, fov=38.0, roll=-4.0, dof_fstop=2.2)
    _swing_hammers(hammers, f0, f1, cycles=1.0)
    J.place(f0, (0.0, 15.2, 0.0), yaw=180.0)
    J.face_expr(f0, eye='normal', mouth='happy_open')
    J.cheer_dance(f0, f0 + d.sec(0.75))
    J.face_expr(f0 + d.sec(0.78), eye='popout', mouth='scream', fx='sweat')
    J.react_pop(f0 + d.sec(0.78), f1, 'shock', look_at=(0.0, 18.5, 1.5))
    d.sfx(f0 + d.sec(0.78), 'whoosh', -1); d.sfx(f0 + d.sec(0.88), 'eye_pop', -2)

    # 10 (1.6s): Wide reveal of the 2 GIANT SWINGING PINK LOVE-HAMMERS slicing back and forth across Island B!
    f0, f1 = d.add_shot(1.6, eye=(-4.2, 15.0, 2.05), look=(0.0, 20.2, 1.85), fov=50.0, roll=3.0, dof_fstop=3.8)
    _swing_hammers(hammers, f0, f1, cycles=1.5)
    J.place(f0, (0.0, 15.5, 0.0), yaw=180.0)
    J.idle_alive(f0, f1, look_at=(0.0, 18.5, 1.8))
    d.sfx(f0 + d.sec(0.25), 'whoosh', -2); d.sfx(f0 + d.sec(0.85), 'whoosh', -2)

    # 11 (1.8s): MATRIX LIMBO SLIDE! Tiny JJ ducks limbo-style (`duck_limbo`!) cleanly underneath BOTH swinging hammers!
    f0, f1 = d.add_shot(1.8, eye=(3.4, 20.2, 1.05), look=(0.0, 20.2, 0.85), fov=48.0, roll=-5.0, dof_fstop=3.2)
    for piv in hammers:
        piv.rotation_euler = (0, math.radians(48.0), 0); piv.keyframe_insert('rotation_euler', frame=f0)
        piv.rotation_euler = (0, math.radians(-48.0), 0); piv.keyframe_insert('rotation_euler', frame=f1)
    J.place(f0, (0.0, 16.8, 0.0), yaw=180.0)
    J.face_expr(f0, eye='squint', mouth='tongue_silly', fx='sweat')
    J.duck_limbo(f0, f1, [(0.0, 23.6, 0.0)], end_yaw=180.0)
    d.sfx(f0 + d.sec(0.25), 'whoosh', -1); d.sfx(f0 + d.sec(0.95), 'slide_up', -2)

    # 12 (1.6s): Behind him — Giant Girl tightrope-walks across the Gold Bridge Rail (`x=3.1`) & leaps onto Island B!
    f0, f1 = d.add_shot(1.6, eye=(-4.4, 17.5, 1.85), look=(1.2, 13.5, 2.85), fov=52.0, roll=4.0,
                        shake=0.28, shake_at=1.05, shake_dur=0.28, dof_fstop=3.8)
    J.park_offstage(f0, loc=(-22.0, -22.0, -5.0))
    G.place(f0, (1.8, 9.5, 0.0), yaw=180.0)
    G.face_expr(f0, eye='hearts', mouth='evil_grin', fx='hearts')
    G.jump_to(f0, f1, (0.0, 15.8, 0.0), height=2.5, end_yaw=180.0)
    d.sfx(f0 + d.sec(1.05), 'crash', -1)

    # 13..22: Giant Girl vs Love-Hammer Slapstick + JJ Slime Pad Launch (~18s more -> full 38-45s+ crisp Act 3!)
    # 13 (1.7s): SLAPSTICK BONK! Giant Girl walks straight into Swinging Love-Hammer #1 -> BONK!! Spinning dizzy stars!
    f0, f1 = d.add_shot(1.7, eye=(-4.6, 21.5, 2.65), look=(0.0, 18.2, 3.15), fov=52.0, roll=-5.0,
                        shake=0.30, shake_at=0.48, shake_dur=0.28, dof_fstop=3.8)
    hammers[0].rotation_euler = (0, math.radians(52), 0); hammers[0].keyframe_insert('rotation_euler', frame=f0)
    hammers[0].rotation_euler = (0, math.radians(4), 0); hammers[0].keyframe_insert('rotation_euler', frame=f0 + d.sec(0.48))
    G.place(f0, (0.0, 16.5, 0.0), yaw=180.0)
    G.knockback_tumble(f0 + d.sec(0.45), f0 + d.sec(1.15), land_pos=(0.0, 15.2, 0.0), end_yaw=180.0)
    G.face_expr(f0 + d.sec(0.48), eye='dizzy', mouth='gasp_o', fx='stars')
    G.dizzy_wobble(f0 + d.sec(1.16), f1, spin_turns=2.0)
    d.sfx(f0 + d.sec(0.48), 'bonk', -1); d.sfx(f0 + d.sec(0.65), 'dizzy', -2)

    # 14 (1.5s): Tiny JJ points & laughs hysterically at dizzy Giant Girl (`"Hahaha!"`)!
    f0, f1 = d.shot_closeup(1.5, (0.0, 23.8, 0.0), actor_yaw=0.0, scale=0.72,
                            fill=0.45, yaw_off=-12.0, fov=38.0, roll=4.0, dof_fstop=2.2)
    G.park_offstage(f0, loc=(22.0, -22.0, -5.0))
    J.place(f0, (0.0, 23.8, 0.0), yaw=0.0)
    J.face_expr(f0, eye='squint', mouth='happy_open', fx='none')
    J.cheer_dance(f0, f1)
    d.sfx(f0 + d.sec(0.18), 'giggle', -2)

    # 15 (1.5s): Giant Girl recovers INSTANTLY — smashes Hammer #1 aside with one swipe, heart-eyes blazing brighter!
    f0, f1 = d.shot_closeup(1.5, (0.0, 16.0, 0.0), actor_yaw=180.0, scale=2.85,
                            fill=0.45, yaw_off=14.0, fov=38.0, roll=-4.0, punch=0.10, punch_at=0.25, dof_fstop=2.4)
    J.park_offstage(f0, loc=(-22.0, -22.0, -5.0))
    G.place(f0, (0.0, 16.0, 0.0), yaw=180.0)
    G.face_expr(f0, eye='hearts', mouth='evil_grin', fx='hearts')
    G.react_pop(f0, f1, 'karate_chop', look_at=(0.0, 24.0, 1.2))
    d.sfx(f0 + d.sec(0.25), 'whip', -1); d.sfx(f0 + d.sec(0.45), 'heart_chime', -2)

    # 16 (1.4s): Tiny JJ's smile vanishes -> instant panic sprint toward the glowing Green Slime Pad (`y=25.8`)!
    f0, f1 = d.add_shot(1.4, eye=(2.4, 27.2, 1.15), look=(0.0, 25.0, 0.85), fov=46.0, roll=3.0, dof_fstop=3.0)
    G.park_offstage(f0, loc=(22.0, -22.0, -5.0))
    J.place(f0, (0.0, 23.8, 0.0), yaw=180.0)
    J.face_expr(f0, eye='panic_blue', mouth='scream', fx='sweat')
    J.walk_path(f0, f1, [(0.0, 25.0, 0.0)], style='run', end_yaw=180.0)
    d.sfx(f0 + d.sec(0.20), 'scream', -3)

    # 17 (1.8s): MEGA SLIME BOUNCE! JJ dives onto `IslandSlimePad` (squashes & stretches!) and rockets skyward!
    f0, f1 = d.add_shot(1.8, eye=(-3.4, 23.5, 1.65), look=(0.0, 25.8, 2.25), fov=50.0,
                        look_end=(0.0, 26.5, 5.2), dof_fstop=3.6)
    sl = props['slime']
    sl.scale = (1.35, 1.35, 1.35); sl.keyframe_insert('scale', frame=f0 + d.sec(0.35))
    sl.scale = (1.65, 1.65, 0.72); sl.keyframe_insert('scale', frame=f0 + d.sec(0.55))
    sl.scale = (1.20, 1.20, 1.55); sl.keyframe_insert('scale', frame=f0 + d.sec(0.75))
    sl.scale = (1.35, 1.35, 1.35); sl.keyframe_insert('scale', frame=f1)
    J.place(f0, (0.0, 24.8, 0.0), yaw=180.0)
    J.face_expr(f0, eye='stars', mouth='happy_open', fx='none')
    J.jump_to(f0, f0 + d.sec(0.55), (0.0, 25.8, 1.35), height=0.6, end_yaw=180.0)
    J.jump_to(f0 + d.sec(0.56), f1, (0.0, 27.5, 6.8), height=1.8, end_yaw=180.0)
    d.sfx(f0 + d.sec(0.55), 'slime_bounce', -1); d.sfx(f0 + d.sec(0.65), 'slide_up', -1)

    # 18 (1.6s): Giant Girl lunges at the Slime Pad — misses JJ's ankles by inches as he rockets up to the Sky Cage Platform!
    f0, f1 = d.add_shot(1.6, eye=(4.5, 28.0, 2.45), look=(0.0, 24.5, 3.65), fov=54.0, roll=-4.0, dof_fstop=3.8)
    J.park_offstage(f0, loc=(-22.0, -22.0, -5.0))
    G.place(f0, (0.0, 21.5, 0.0), yaw=180.0)
    G.face_expr(f0, eye='hearts', mouth='gasp_o', fx='exclaim')
    G.walk_path(f0, f1, [(0.0, 24.2, 0.0)], style='run', end_yaw=180.0)
    d.sfx(f0 + d.sec(0.25), 'whoosh', -2); d.sfx(f0 + d.sec(0.80), 'gasp', -2)

    # 19..28: Additional rapid reaction & aerial transition beats so Act 3 hits ~48-50s cleanly!
    # 19 (1.5s): Aerial shot of Tiny JJ flipping joyfully through clouds spotting the Sky Cage Platform above!
    f0, f1 = d.add_shot(1.5, eye=(1.8, 29.0, 6.8), look=(0.0, 27.5, 7.2), fov=44.0, roll=5.0, dof_fstop=2.8)
    G.park_offstage(f0, loc=(22.0, -22.0, -5.0))
    J.place(f0, (0.0, 27.0, 6.5), yaw=180.0)
    J.face_expr(f0, eye='stars', mouth='happy_open', fx='none')
    J.star_amazed_bounce(f0, f1, look_at=(0.0, 32.0, 8.5))
    d.sfx(f0 + d.sec(0.20), 'sparkle', -2)

    # 20 (1.6s): Down below — Giant Girl steps ONTO the Slime Pad herself!! Slime squashes flat under her 5.7m weight!
    f0, f1 = d.add_shot(1.6, eye=(-4.6, 22.5, 1.85), look=(0.0, 25.8, 2.45), fov=52.0, roll=4.0,
                        shake=0.25, shake_at=0.65, shake_dur=0.26, dof_fstop=3.8)
    J.park_offstage(f0, loc=(-22.0, -22.0, -5.0))
    G.place(f0, (0.0, 24.2, 0.0), yaw=180.0)
    G.face_expr(f0, eye='hearts', mouth='evil_grin', fx='hearts')
    G.jump_to(f0, f1, (0.0, 25.8, 0.9), height=1.2, end_yaw=180.0)
    sl.scale = (1.85, 1.85, 0.45); sl.keyframe_insert('scale', frame=f1)
    d.sfx(f0 + d.sec(0.65), 'splat', -2); d.sfx(f0 + d.sec(0.85), 'evil_laugh', -2)

    # 21 (1.6s): BOING!! The Slime Pad launches 5.7m GIANT GIRL skyward right after Tiny JJ!
    f0, f1 = d.add_shot(1.6, eye=(4.8, 22.0, 2.8), look=(0.0, 25.8, 4.8), fov=54.0, roll=-5.0,
                        look_end=(0.0, 26.8, 7.8), dof_fstop=4.2)
    sl.scale = (1.15, 1.15, 1.65); sl.keyframe_insert('scale', frame=f0 + d.sec(0.25))
    G.place(f0, (0.0, 25.8, 0.9), yaw=180.0)
    G.jump_to(f0, f1, (0.0, 27.0, 6.2), height=2.2, end_yaw=180.0)
    d.sfx(f0 + d.sec(0.18), 'slime_bounce', -1); d.sfx(f0 + d.sec(0.32), 'slide_up', -1)

    # 22 (1.5s): Final cliffhanger close-up — Tiny JJ looks down between his feet in mid-air & screams `"OH NO!!"`!
    f0, f1 = d.shot_closeup(1.5, (0.0, 27.5, 8.2), actor_yaw=0.0, scale=0.72,
                            fill=0.45, yaw_off=-10.0, fov=38.0, roll=6.0, punch=0.12, punch_at=0.20, dof_fstop=2.2)
    G.park_offstage(f0, loc=(22.0, -22.0, -5.0))
    J.place(f0, (0.0, 27.5, 8.2), yaw=0.0)
    J.face_expr(f0, eye='popout', mouth='scream', fx='sweat')
    J.panic_scream(f0, f1, arms_wide=True, flap_mouth=True)
    d.sfx(f0 + d.sec(0.16), 'eye_pop', -1); d.sfx(f0 + d.sec(0.30), 'scream', -2)

    music = [
        (0.0, 20.0, 'Sneaky Adventure', -8.8),
        (20.0, 42.0, 'Monkeys Spinning Monkeys', -8.5),
    ]
    return save_and_render_act('act3', d, music, width=width, height=height, samples=samples, render_video=render_video, stage=stage)


if __name__ == '__main__':
    w = int(os.environ.get('ACT_W', '1280'))
    h = int(os.environ.get('ACT_H', '720'))
    s = int(os.environ.get('ACT_SAMPLES', '6'))
    rv = os.environ.get('ACT_RENDER', '1') != '0'
    build_act3(width=w, height=h, samples=s, render_video=rv)
