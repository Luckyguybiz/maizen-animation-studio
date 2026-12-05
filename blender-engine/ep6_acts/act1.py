"""Act 1 v3 (0:00 - 1:03, 38 shots @ NATIVE 60 FPS): THE LAVA LOVE PRISON TRAP!

Built 100% on Engine v3:
  - Continuous Dual-Quaternion Smooth-Bending Minecraft Rigs (ZERO joint cracks!)
  - Real 2-Bone Foot-IK Floor Locking & Hand-IK Physical Contact (button & lever 0.00m contact!)
  - Real 60fps Pose-to-Pose Beat Choreography with native Blender EXPO/QUART/BACK easing + readable HOLDS
  - Portrait Cinema Framing (`shot_closeup` 36-44 deg FOV, shallow DOF, 50%+ static cameras matching Takuto/Ligabka)
  - Zero-glare cool blue-slate + warm lava prison look
"""
import math
import os
import sys
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load_engine, build_lava_prison_block, animate_bar_break, save_and_render_act

be = load_engine()
from blender_engine.render_setup import reset_scene, MaterialLibrary
from blender_engine.world import make_heart_3d, make_golden_key, make_box
from blender_engine.rig import spawn_jj, spawn_mikey, spawn_wolf_warden, spawn_love_sister, apply_key_ease
from blender_engine.anim import Director, anim_hide
from blender_engine.motion import ActorMotion


def build_act1(width=1280, height=720, samples=6, render_video=True):
    FPS = 60
    scene = reset_scene(fps=FPS, width=width, height=height, samples=samples, motion_blur=False)
    mats = MaterialLibrary('ligabka-clean')
    props = build_lava_prison_block(mats)
    stage = props['stage']

    # Spawn v3 Smooth-Bend IK Cast & register with Stage collision validator
    jj = spawn_jj(mats, 'JJ')
    mikey = spawn_mikey(mats, 'Mikey')
    wolf = spawn_wolf_warden(mats, 'WolfWarden', scale=1.24)
    sister = spawn_love_sister(mats, 'LoveSister', police=True, cured=False)
    for ac in (jj, mikey, wolf, sister):
        stage.register_actor(ac, radius=0.31, height=1.90)

    d = Director(scene, fps=FPS)
    J = ActorMotion(jj, stage, d, fps=FPS)
    M = ActorMotion(mikey, stage, d, fps=FPS)
    W = ActorMotion(wolf, stage, d, fps=FPS)
    S = ActorMotion(sister, stage, d, fps=FPS)

    # Dynamic FX props for Act 1 (zero floating 3D AI-style text overlays!)
    love_beam = make_heart_3d(mats, loc=(-2.6, -1.2, 1.55), scale=0.65, color=(1.0, 0.04, 0.42), emission=2.6, name='LoveBeam')
    key_prop = make_golden_key(mats, loc=(0, 0, 0), scale=0.68, name='PrisonKey')
    key_prop.parent = sister.hand_r
    anim_hide(love_beam, 1, False)
    anim_hide(key_prop, 1, False)

    # Volumetric staggered pouring lava columns (more dramatic & organic than a single flat window blind!)
    lava_mat = mats.lava()
    lava_cols = []
    for idx, cx in enumerate((-4.4, -2.8, -1.2, 1.2, 2.8, 4.4)):
        col = make_box(f'LavaCol_{idx}', (cx, 0.26, 6.4), (1.35, 0.30, 4.2), lava_mat)
        col.keyframe_insert('location', frame=1)
        lava_cols.append((col, cx, idx))

    # Initial clean Stage placements
    J.place_anchor(1, stage.anchor('jj_cell.center'), hold_before=False)
    M.strain_on_toilet(1, 300, stage.anchor('toilet_m.seat'))  # seated ON the rim from frame 1 (visible in background of shots 1-3)
    W.place(1, (-0.8, -2.5, 0.0), yaw=90.0, hold_before=False)
    S.park_offstage(1, loc=(16.0, -3.8, 0.0))

    props['lava_curtain'].location = (0.0, 0.28, 8.6)
    props['lava_curtain'].keyframe_insert('location', frame=1)
    props['lava_floor'].location = (-2.8, 0.35, -0.55)
    props['lava_floor'].keyframe_insert('location', frame=1)
    props['lava_hatch'].scale = (0.05, 0.05, 1.0)
    props['lava_hatch'].keyframe_insert('scale', frame=1)

    # ------------------------------------------------------------------
    # SHOT 1 (1.6s): Low foot-level tracking shot — Wolf Warden's IK-planted paws stomping cleanly down hallway!
    f0, f1 = d.add_shot(1.6, eye=(0.3, -4.65, 0.52), look=(1.1, -2.5, 0.68), fov=44, roll=-3,
                        eye_end=(1.1, -4.65, 0.54), look_end=(2.1, -2.5, 0.72), dof_fstop=3.2)
    W.walk_path(f0, f1, [(2.20, -2.45, 0.0)], style='stomp', end_yaw=90.0)
    d.sfx(f0 + d.sec(0.08), 'note/bassattack', -4)

    # SHOT 2 (1.8s): Tight Ligabka close-up of Wolf Warden laughing menacingly (head fills ~44%, glowing red eyes!)
    f0, f1 = d.shot_closeup(1.8, (2.20, -2.45, 0.0), actor_yaw=-18.0, scale=1.24,
                            fill=0.44, yaw_off=24.0, eye_dz=-0.06, fov=36.0, fov_end=33.5, roll=-4.0, dof_fstop=2.2)
    W.place(f0, (2.20, -2.45, 0.0), yaw=-18.0)
    W.face_expr(f0, eye='red_glow', mouth='evil_grin', fx='none')
    W.villain_menace_laugh(f0, f1, look_at=(1.2, -4.3, 2.0))
    d.sfx(f0 + d.sec(0.22), 'evil_laugh', -2)

    # SHOT 3 (1.6s): Tight Ligabka close-up of JJ screaming (head+shoulders framed cleanly!)
    f0, f1 = d.shot_closeup(1.6, (-2.8, 2.1, 0.0), actor_yaw=0.0, scale=1.0,
                            fill=0.43, yaw_off=6.0, fov=38.0, roll=4.0, dof_fstop=2.2,
                            punch=0.07, punch_at=0.18)
    J.place(f0, (-2.8, 2.1, 0.0), yaw=0.0)
    J.face_expr(f0, eye='panic_blue', mouth='scream', fx='none')
    J.panic_scream(f0, f1, arms_wide=True, look_at=(-2.8, 0.8, 1.72), flap_mouth=True)
    d.sfx(f0 + d.sec(0.14), 'scream', -3)

    # SHOT 4 (1.8s): Crisp 3/4 medium-close — Mikey sitting cleanly ON TOP of white toilet rim (ref_sheet_1 #06-#07!)
    f0, f1 = d.add_shot(1.8, eye=(1.82, 1.92, 1.26), look=(3.56, 3.55, 0.84), fov=43.0, roll=-3.0, dof_fstop=3.0)
    M.face_expr(f0, eye='squint', mouth='tongue_silly', fx='none')
    M.strain_on_toilet(f0, f1, stage.anchor('toilet_m.seat'))
    d.sfx(f0 + d.sec(0.16), 'lava_bubble', -7); d.sfx(f0 + d.sec(0.55), 'boing', -6)

    # SHOT 5 (1.6s): Tight Hand-IK insert — Wolf Warden's clawed hand PHYSICALLY presses dark wall button (0.000m error!)
    f0, f1 = d.add_shot(1.6, eye=(3.35, -3.50, 1.60), look=(5.12, -1.85, 1.56), fov=40.0, roll=-4.0,
                        shake=0.19, shake_at=0.88, shake_dur=0.20, dof_fstop=2.8)
    W.press_wall_button(f0, f1, stage.anchor('button.stand_wolf'), props['btn_cap'])
    d.sfx(f0 + d.sec(0.92), 'alarm', -4)

    # SHOT 6 (1.5s): Snappy JJ close-up shock beat — BOTH curved arms clamped onto head in dread!
    f0, f1 = d.shot_closeup(1.5, (-2.8, 2.1, 0.0), actor_yaw=0.0, scale=1.0,
                            fill=0.42, yaw_off=-8.0, fov=38.0, roll=-4.0, dof_fstop=2.2,
                            punch=0.07, punch_at=0.42)
    J.face_expr(f0, eye='panic_blue', mouth='scream', fx='sweat')
    J.panic_scream(f0, f1, arms_wide=False, flap_mouth=True)
    d.sfx(f0 + d.sec(0.12), 'gasp', -3); d.sfx(f0 + d.sec(0.50), 'note/bell', -5)

    # SHOT 7 (1.5s): Wolf Warden close-up grinning evilly before backlit white hallway doorway!
    f0, f1 = d.shot_closeup(1.5, (4.0, -2.4, 0.0), actor_yaw=-28.0, scale=1.24,
                            fill=0.43, yaw_off=20.0, eye_dz=-0.05, fov=38.0, roll=4.0, dof_fstop=2.4)
    W.place(f0, (4.0, -2.4, 0.0), yaw=-28.0)
    W.face_expr(f0, eye='red_glow', mouth='evil_grin', fx='none')
    W.villain_menace_laugh(f0, f1, look_at=(2.4, -4.1, 2.0))
    d.sfx(f0 + d.sec(0.18), 'evil_laugh', -3)

    # SHOT 8 (1.5s): Tight portrait close-up on Mikey straining >< on toilet with blue sweat drop (ref_sheet_1 #14-#19!)
    f0, f1 = d.add_shot(1.5, eye=(2.42, 2.28, 1.12), look=(3.56, 3.55, 1.08), fov=37.0, roll=4.0, dof_fstop=2.2)
    M.face_expr(f0, eye='squint', mouth='tongue_silly', fx='sweat')
    M.strain_on_toilet(f0, f1, stage.anchor('toilet_m.seat'))
    d.sfx(f0 + d.sec(0.15), 'slide_up', -6)

    # SHOT 9 (1.2s): Smug villain nod beside the pressed wall button!
    f0, f1 = d.add_shot(1.2, eye=(3.30, -3.40, 1.72), look=(4.65, -1.55, 1.88), fov=42.0, roll=-4.0, dof_fstop=2.8)
    W.place_anchor(f0, stage.anchor('button.stand_wolf'))
    W.react_pop(f0, f1, 'smug_nod', look_at=(3.30, -3.40, 1.72))
    d.sfx(f0 + d.sec(0.28), 'random/click', -1); d.sfx(f0 + d.sec(0.35), 'note/bassattack', -3)

    # SHOT 10 (1.3s): Low-angle looking UP at ceiling lava hatch snapping open with orange glow!
    f0, f1 = d.add_shot(1.3, eye=(0.8, -1.65, 1.45), look=(0.0, 0.28, 4.35), fov=48.0, roll=6.0,
                        shake=0.28, shake_at=0.22, shake_dur=0.28, dof_fstop=4.0)
    props['lava_hatch'].scale = (0.05, 0.05, 1.0); props['lava_hatch'].keyframe_insert('scale', frame=f0 + d.sec(0.16))
    apply_key_ease(props['lava_hatch'], f0 + d.sec(0.16), interp='EXPO', easing='EASE_OUT')
    props['lava_hatch'].scale = (1.35, 1.35, 1.0); props['lava_hatch'].keyframe_insert('scale', frame=f0 + d.sec(0.45))
    d.sfx(f0 + d.sec(0.18), 'door_open', -2); d.sfx(f0 + d.sec(0.30), 'lava_bubble', -3)

    # SHOT 11 (1.3s): Dramatic low-angle portrait close-up of JJ staring UP at ceiling lava in terror!
    f0, f1 = d.add_shot(1.3, eye=(-2.55, 1.02, 1.24), look=(-2.80, 2.10, 1.78), fov=40.0, roll=-9.0,
                        punch=0.14, punch_at=0.18, dof_fstop=2.2)
    J.face_expr(f0, eye='panic_blue', mouth='scream', fx='exclaim')
    J.panic_scream(f0, f1, arms_wide=True, look_at=(-2.8, 0.5, 4.2), flap_mouth=True)
    d.sfx(f0 + d.sec(0.10), 'note/bassattack', -3); d.sfx(f0 + d.sec(0.20), 'gasp', -2)

    # SHOT 12 (2.2s): Architectural reveal — STAGGERED GLOWING LAVA COLUMNS POURING BEHIND IRON BARS!!
    f0, f1 = d.add_shot(2.2, eye=(0.0, -4.45, 1.85), look=(0.0, 0.25, 2.25), fov=52.0, roll=0.0,
                        look_end=(0.0, 0.25, 1.65), shake=0.22, shake_at=0.18, shake_dur=0.65, dof_fstop=5.0)
    for col, cx, idx in lava_cols:
        delay = d.sec(0.08 * (idx % 3))
        col.location = (cx, 0.26, 6.4); col.keyframe_insert('location', frame=f0 + delay)
        apply_key_ease(col, f0 + delay, interp='QUAD', easing='EASE_IN')
        col.location = (cx, 0.26, 2.15); col.keyframe_insert('location', frame=f0 + delay + d.sec(1.15))
    J.panic_scream(f0, f1, arms_wide=True, flap_mouth=False)
    M.place(f0, (2.6, 2.3, 0.0), yaw=0.0)
    M.star_amazed_bounce(f0, f1, look_at=(2.6, 0.2, 2.2))
    d.sfx(f0 + d.sec(0.08), 'lava_bubble', -2); d.sfx(f0 + d.sec(0.75), 'random/fizz', -3)

    # SHOT 13 (1.8s): HUGE GLOWING YELLOW STAR-EYES PORTRAIT CLOSE-UP ON MIKEY!
    f0, f1 = d.shot_closeup(1.8, (2.6, 2.3, 0.0), actor_yaw=0.0, scale=1.0,
                            fill=0.43, yaw_off=-8.0, fov=38.0, fov_end=35.0, roll=-5.0, roll_end=-2.5, dof_fstop=2.2)
    M.face_expr(f0, eye='stars', mouth='tongue_silly', fx='none')
    M.star_amazed_bounce(f0, f1, look_at=(2.4, 1.1, 1.70))
    d.sfx(f0 + d.sec(0.08), 'eye_pop', -2); d.sfx(f0 + d.sec(0.20), 'sparkle', -2)

    # SHOT 14 (1.8s): Dramatic portrait zoom-in on JJ screaming for help (ref_sheet_2 #40-#41 — zero floating 3D AI text!)
    f0, f1 = d.shot_closeup(1.8, (-2.8, 2.1, 0.0), actor_yaw=0.0, scale=1.0,
                            fill=0.45, yaw_off=-4.0, fov=40.0, fov_end=34.5, roll=3.5, dof_fstop=2.2,
                            shake=0.14, shake_at=0.28, shake_dur=0.35)
    eye14 = (-2.65, 0.72, 1.68)
    J.face_expr(f0, eye='panic_blue', mouth='scream', fx='none')
    J.panic_scream(f0, f1, arms_wide=True, look_at=eye14, flap_mouth=True)
    d.sfx(f0 + d.sec(0.25), 'scream', -2); d.sfx(f0 + d.sec(0.38), 'note/bassattack', -4)

    # SHOT 15 (1.4s): Backlit white doorway — Wolf Warden stomps OUT leaving the block (exact ref_sheet_2 #42!)
    f0, f1 = d.add_shot(1.4, eye=(1.6, -3.8, 1.48), look=(5.4, -3.8, 1.46), fov=46.0, roll=0.0,
                        eye_end=(2.1, -3.8, 1.48), dof_fstop=3.4)
    W.place(f0, (3.8, -3.8, 0.0), yaw=90.0)
    W.walk_path(f0, f1 - 4, [(7.8, -3.8, 0.0)], style='stomp', end_yaw=90.0, ignore_tags=('wall',))
    W.park_offstage(f1 - 2, loc=(18.0, -12.0, 0.0))
    d.sfx(f0 + d.sec(0.10), 'door_slam', -4)

    # SHOT 16 (1.6s — 0:25-0:27): Dynamic tracking push-in! Mikey spots the Escape Lever, sprints to the bars & lunges for it!
    # Replaces the boring static distant wide shot (matches ref_sheet_2 #43-#45 momentum!)
    f0, f1 = d.add_shot(1.6, eye=(1.95, -2.55, 1.48), look=(1.55, 0.85, 1.38), fov=48.0, roll=-2.5,
                        eye_end=(1.35, -1.75, 1.44), look_end=(0.88, 0.20, 1.36), dof_fstop=3.6)
    for col, cx, idx in lava_cols:
        col.location = (cx, 0.26, 4.15); col.keyframe_insert('location', frame=f0)
    J.place(f0, (-2.8, 2.1, 0.0), yaw=0.0)
    J.panic_scream(f0, f1, arms_wide=True, flap_mouth=False)
    M.place(f0, (2.35, 1.55, 0.0), yaw=-48.0)
    M.face_expr(f0, eye='stars', mouth='tongue_silly', fx='none')
    M.walk_path(f0, f1, [(1.00, 0.42, 0.0)], style='run', end_yaw=16.0)
    d.sfx(f0 + d.sec(0.14), 'note/harp', -4); d.sfx(f0 + d.sec(0.60), 'sparkle', -5)

    # SHOT 17 (1.8s): Clean 3/4 Hand-IK Lever insert — Mikey stays BEHIND bars while ONLY his arm reaches cleanly through Gap 0!
    f0, f1 = d.add_shot(1.8, eye=(1.22, -1.58, 1.48), look=(0.82, -0.02, 1.42), fov=42.0, roll=-2.5, dof_fstop=2.8)
    M.face_expr(f0, eye='stars', mouth='tongue_silly', fx='none')
    M.pull_lever(f0, f1, stage.anchor('lever.reach_mikey'), props['lev_piv'], flip=False, behind_bars=True)
    d.sfx(f0 + d.sec(0.22), 'whoosh', -4); d.sfx(f0 + d.sec(0.75), 'boing', -5)

    # SHOT 18 (1.7s): Portrait close-up JJ reaction: terror -> smooth BIG HOPEFUL HAPPY SMILE & OPEN V-CHEER!
    f0, f1 = d.shot_closeup(1.7, (-2.8, 2.1, 0.0), actor_yaw=0.0, scale=1.0,
                            fill=0.44, yaw_off=-6.0, fov=38.0, roll=3.0, dof_fstop=2.2)
    f_sw = f0 + d.sec(0.50)
    J.face_expr(f0, eye='panic_blue', mouth='scream')
    J.panic_scream(f0, f_sw, arms_wide=True, flap_mouth=False)
    J.face_expr(f_sw + d.sec(0.18), eye='normal', mouth='happy_open')
    J.cheer_dance(f_sw + d.sec(0.26), f1)
    d.sfx(f_sw + d.sec(0.18), 'sparkle', -2); d.sfx(f_sw + d.sec(0.28), 'giggle', -3)

    # SHOT 19 (1.6s): Diagonal cell shot — JJ joyfully hopping on red bed (smooth curved knees + wide V-arms!)
    f0, f1 = d.add_shot(1.6, eye=(-4.65, 1.25, 1.85), look=(-2.60, 3.35, 1.38), fov=48.0, roll=-3.0, dof_fstop=3.4)
    stage.exempt_actor(jj, f0, f1, 'bed')
    J.face_expr(f0, eye='normal', mouth='happy_open')
    J.bounce_on_bed(f0, f1, stage.anchor('bed_j.sit'))
    d.sfx(f0 + d.sec(0.25), 'boing', -4); d.sfx(f0 + d.sec(0.85), 'boing', -4)

    # SHOT 20 (1.6s): Tight Hand-IK Lever shot — head stays BEHIND bars while ONLY Mikey's bloodshot eyes (`popout_long`) & arm poke through!
    f0, f1 = d.add_shot(1.6, eye=(1.18, -1.54, 1.50), look=(0.86, -0.04, 1.48), fov=40.0, roll=3.5,
                        shake=0.14, shake_at=0.24, shake_dur=0.22, dof_fstop=2.6)
    J.place(f0, (-2.8, 2.2, 0.0), yaw=0.0)
    M.face_expr(f0 + d.sec(0.20), eye='popout_long', mouth='tongue_silly', fx='none')
    M.pull_lever(f0, f1, stage.anchor('lever.reach_mikey'), props['lev_piv'], flip=False, behind_bars=True)
    d.sfx(f0 + d.sec(0.22), 'eye_pop', -1); d.sfx(f0 + d.sec(0.50), 'slide_up', -5)

    # SHOT 21 (1.5s): Tight snap of Mikey's IK hand YANKING the Escape Lever DOWN (head cleanly behind bars, eyes out!)
    f0, f1 = d.add_shot(1.5, eye=(1.15, -1.50, 1.44), look=(0.80, -0.10, 1.34), fov=39.0, roll=-2.5,
                        shake=0.18, shake_at=0.98, shake_dur=0.20, dof_fstop=2.6)
    M.pull_lever(f0, f1, stage.anchor('lever.reach_mikey'), props['lev_piv'], flip=True, behind_bars=True)

    # SHOT 22 (1.5s): Portrait close-up — JJ slams BOTH curved arms onto his head in panic!
    f0, f1 = d.shot_closeup(1.5, (-2.8, 2.2, 0.0), actor_yaw=0.0, scale=1.0,
                            fill=0.42, yaw_off=14.0, eye_dz=0.12, fov=40.0, roll=4.0, dof_fstop=2.4)
    J.place(f0, (-2.8, 2.2, 0.0), yaw=0.0)
    J.face_expr(f0, eye='panic_blue', mouth='scream', fx='sweat')
    J.panic_scream(f0, f1, arms_wide=False, flap_mouth=True)
    d.sfx(f0 + d.sec(0.10), 'gasp', -2); d.sfx(f0 + d.sec(0.28), 'note/bassattack', -4)

    # SHOT 23 (1.8s): Hallway depth 2-shot: JJ screaming left behind bars, Mikey revving up right!
    f0, f1 = d.add_shot(1.8, eye=(-2.15, -2.85, 1.56), look=(-0.35, 0.55, 1.48), fov=48.0, roll=-4.0, dof_fstop=3.8)
    J.place(f0, (-2.45, 1.15, 0.0), yaw=28.0)
    J.panic_scream(f0, f1, arms_wide=True, flap_mouth=False)
    M.place(f0, (1.35, 0.72, 0.0), yaw=-32.0)
    M.face_expr(f0, eye='popout', mouth='tongue_silly', fx='none')
    M.react_pop(f0, f1, 'shock', look_at=(-2.45, 1.15, 1.5), intensity=1.12)
    d.sfx(f0 + d.sec(0.20), 'whoosh', -4); d.sfx(f0 + d.sec(0.75), 'boing', -4)

    # SHOT 24 (1.2s): Low hallway angle looking UP at blazing lava looming above the prison bars!
    f0, f1 = d.add_shot(1.2, eye=(2.45, -1.85, 1.15), look=(1.85, 0.25, 2.95), fov=48.0, roll=4.0, dof_fstop=4.0)
    d.sfx(f0 + d.sec(0.08), 'lava_bubble', -2)

    # SHOT 25 (1.7s): Dramatic portrait push-in on Mikey's GIANT popout bloodshot eyes (clean inside cell, ZERO bar across eye!)
    f0, f1 = d.shot_closeup(1.7, (2.15, 1.75, 0.0), actor_yaw=0.0, scale=1.0,
                            fill=0.46, yaw_off=14.0, fov=40.0, fov_end=33.0, roll=-5.0, roll_end=2.0,
                            shake=0.16, shake_at=0.14, shake_dur=0.32, whip_deg=8.0, dof_fstop=2.2)
    M.place(f0, (2.15, 1.75, 0.0), yaw=0.0)
    M.face_expr(f0, eye='popout', mouth='tongue_silly', fx='none')
    M.react_pop(f0, f1, 'shock', look_at=(1.85, 0.55, 1.66), intensity=1.12)
    d.sfx(f0 + d.sec(0.08), 'whip', -3); d.sfx(f0 + d.sec(0.26), 'note/bassattack', -3)

    # SHOT 26 (1.6s — 0:41): REAL PHYSICAL BAR SMASH! Mikey blasts through BREAKABLE iron bars -> bars bend, snap & shatter leaving a permanent hole!
    f0, f1 = d.add_shot(1.6, eye=(-0.95, -4.15, 2.15), look=(1.50, -0.25, 1.25), fov=48.0, roll=3.5,
                        shake=0.26, shake_at=0.78, shake_dur=0.25, dof_fstop=4.0)
    stage.exempt_actor(mikey, f0, f1, 'bars')
    M.place(f0, (1.55, 0.72, 0.0), yaw=0.0)
    M.smash_through_bars(f0, f1, crash_pos=(1.45, -1.35, 0.0), target_yaw=-15.0)
    f_bar_hit = f0 + d.sec(0.76)
    animate_bar_break(props['break_bars'], props['bar_debris'], f_bar_hit, FPS, impact_xy=(1.45, -0.95))
    M.face_expr(f0 + d.sec(0.82), eye='popout', mouth='tongue_silly', fx='bar_collar')
    d.sfx(f_bar_hit, 'alarm', -4)

    # SHOT 27 (1.8s): Mikey crashes into JJ's cell -> BONKS JJ dizzy with 3 SPINNING GOLDEN STARS (wide clear inside-cell angle!)
    f0, f1 = d.add_shot(1.8, eye=(-4.15, 0.65, 1.88), look=(-2.15, 2.15, 1.38), fov=50.0, roll=0.0,
                        shake=0.22, shake_at=0.14, shake_dur=0.24, dof_fstop=3.4)
    stage.exempt_actor(mikey, f0, f0 + d.sec(0.76), 'door')
    stage.exempt_actor(mikey, f0, f0 + d.sec(0.76), 'bars')
    stage.exempt_pair(mikey, jj, f0, f0 + d.sec(0.68))
    f_tumb = f0 + d.sec(0.75)
    M.place(f0, (-2.1, 0.5, 0.0), yaw=165.0)
    M.knockback_tumble(f0, f_tumb, land_pos=(-1.45, 2.15, 0.0), end_yaw=0.0)
    M.dizzy_wobble(f_tumb + d.sec(0.08), f1, spin_turns=1.0)
    J.place(f0, (-2.65, 1.85, 0.0), yaw=0.0)
    J.knockback_tumble(f0 + d.sec(0.10), f0 + d.sec(0.70), land_pos=(-2.95, 2.20, 0.0), end_yaw=0.0)
    J.face_expr(f0 + d.sec(0.16), eye='panic_blue', mouth='scream', fx='stars')
    J.dizzy_wobble(f0 + d.sec(0.76), f1, spin_turns=2.2)
    d.sfx(f0 + d.sec(0.20), 'dizzy', -3)

    # SHOT 28 (2.0s): Comedic side-by-side 2-shot: stunned JJ & collar-trapped Mikey!
    f0, f1 = d.add_shot(2.0, eye=(-1.95, 0.25, 1.56), look=(-2.15, 2.20, 1.48), fov=48.0, roll=-5.0, dof_fstop=3.2)
    J.place(f0, (-2.85, 2.20, 0.0), yaw=0.0)
    J.face_expr(f0, eye='panic_blue', mouth='gasp_o', fx='none')
    J.react_pop(f0, f1, 'gasp_step_back', look_at=(-1.45, 2.20, 1.6))
    M.place(f0, (-1.45, 2.20, 0.0), yaw=0.0)
    M.face_expr(f0, eye='popout', mouth='tongue_silly', fx='bar_collar')
    M.idle_alive(f0, f1, look_at=(-1.95, 0.25, 1.56), sway=1.2)
    d.sfx(f0 + d.sec(0.14), 'clang', -2); d.sfx(f0 + d.sec(0.45), 'note/banjo', -3)

    # SHOT 29 (1.4s): High-angle looking down at glowing lava channel lighting up prison floor!
    f0, f1 = d.add_shot(1.4, eye=(-1.8, 1.45, 2.85), look=(-2.1, 0.35, 0.15), fov=48.0, roll=4.0, dof_fstop=4.0)
    props['lava_floor'].location = (-2.8, 0.35, -0.02); props['lava_floor'].keyframe_insert('location', frame=f0)
    d.sfx(f0 + d.sec(0.10), 'lava_bubble', -2)

    # SHOT 30 (1.9s): Low Takuto-style foot/waist shot — JJ & Mikey step backward in unison (IK feet!) facing lava!
    f0, f1 = d.add_shot(1.9, eye=(-1.85, 0.35, 1.15), look=(-2.15, 2.20, 0.68), fov=48.0, roll=-6.0, dof_fstop=3.2)
    J.place(f0, (-2.85, 1.95, 0.0), yaw=0.0)
    J.walk_path(f0 + d.sec(0.14), f1 - d.sec(0.14), [(-3.05, 2.55, 0.0)], style='sneak', face_yaw=0.0)
    M.place(f0, (-1.45, 1.95, 0.0), yaw=0.0)
    M.walk_path(f0 + d.sec(0.14), f1 - d.sec(0.14), [(-1.45, 2.55, 0.0)], style='sneak', face_yaw=0.0)
    d.sfx(f0 + d.sec(0.72), 'gasp', -4)

    # SHOT 31 (1.8s): Portrait close-up of Mikey yanking at the iron bar collar stuck around his neck!
    f0, f1 = d.shot_closeup(1.8, (-1.45, 2.55, 0.0), actor_yaw=0.0, scale=1.0,
                            fill=0.43, yaw_off=-10.0, fov=40.0, roll=4.5, dof_fstop=2.4)
    M.place(f0, (-1.45, 2.55, 0.0), yaw=0.0)
    M.face_expr(f0, eye='popout', mouth='tongue_silly', fx='bar_collar')
    M.panic_scream(f0, f1, arms_wide=False, flap_mouth=False)
    d.sfx(f0 + d.sec(0.20), 'clang', -3); d.sfx(f0 + d.sec(0.75), 'boing', -4)

    # SHOT 32 (1.8s): Dramatic low-angle reveal of DARK LOVE JJ SISTER strutting up with glowing pink heart eyes!
    f0, f1 = d.add_shot(1.8, eye=(-1.25, -3.75, 1.05), look=(-2.6, -1.6, 1.56), fov=44.0, roll=-3.5,
                        fov_end=38.0, roll_end=-1.5, dof_fstop=2.8)
    S.place(f0, (-1.1, -2.2, 0.0), yaw=-65.0)
    S.face_expr(f0, eye='hearts', mouth='evil_grin', fx='none')
    f_swk = f0 + d.sec(0.88)
    S.walk_path(f0, f_swk, [(-2.6, -1.6, 0.0)], style='walk', end_yaw=-25.0)
    S.villain_menace_laugh(f_swk + d.sec(0.10), f1, look_at=(-1.25, -3.75, 1.05))
    d.sfx(f0 + d.sec(0.14), 'heart_chime', -2); d.sfx(f_swk, 'evil_laugh', -3)

    # SHOT 33 (1.5s): Tight portrait shock on JJ (zero floating 3D AI text!)
    f0, f1 = d.shot_closeup(1.5, (-3.05, 2.55, 0.0), actor_yaw=0.0, scale=1.0,
                            fill=0.43, yaw_off=8.0, fov=40.0, roll=3.5,
                            punch=0.10, punch_at=0.22, shake=0.15, shake_at=0.22, shake_dur=0.24, dof_fstop=2.2)
    eye33 = (-2.85, 1.25, 1.66)
    J.place(f0, (-3.05, 2.55, 0.0), yaw=0.0)
    J.face_expr(f0, eye='popout', mouth='scream', fx='sweat')
    J.panic_scream(f0, f1, arms_wide=True, look_at=eye33, flap_mouth=True)
    d.sfx(f0 + d.sec(0.14), 'eye_pop', -2); d.sfx(f0 + d.sec(0.28), 'note/bassattack', -2)

    # SHOT 34 (1.7s): Medium-close low angle — Dark Love Sister casts glowing 3D Pink Heart Beam!
    f0, f1 = d.add_shot(1.7, eye=(-4.70, -0.90, 1.30), look=(-2.6, -1.55, 1.52), fov=45.0, roll=3.0,
                        shake=0.16, shake_at=0.85, shake_dur=0.22, dof_fstop=3.0)
    S.place(f0, (-2.6, -1.55, 0.0), yaw=165.0)
    S.face_expr(f0, eye='hearts', mouth='evil_grin', fx='none')
    S.cast_love_magic(f0, f1, target_pos=(-1.45, 2.55, 1.55), beam_obj=love_beam)

    # SHOT 35 (1.8s): Heart beam hits MIKEY -> smooth shock pop -> dreamy PINK HEART EYES levitation!
    f0, f1 = d.shot_closeup(1.8, (-1.45, 2.55, 0.0), actor_yaw=0.0, scale=1.0,
                            fill=0.42, yaw_off=-14.0, fov=42.0, roll=-3.5,
                            shake=0.16, shake_at=0.20, shake_dur=0.22, dof_fstop=2.6)
    M.place(f0, (-1.45, 2.55, 0.0), yaw=0.0)
    f_hit_m = f0 + d.sec(0.36)
    M.react_pop(f0, f_hit_m, 'shock')
    M.face_expr(f_hit_m, eye='hearts', mouth='happy_open', fx='bar_collar')
    M.love_float_drift(f_hit_m + d.sec(0.20), f1, target_pos=(-1.45, 2.55, 0.28), end_yaw=-22.0)
    d.sfx(f0 + d.sec(0.28), 'eye_pop', -1); d.sfx(f_hit_m, 'heart_chime', -2)

    # SHOT 36 (1.9s): Hypnotized floating Mikey chases panicking JJ cleanly around the cell (camera 100% clear inside cell!)
    f0, f1 = d.add_shot(1.9, eye=(-4.85, 1.25, 2.15), look=(-2.35, 2.15, 1.28), fov=52.0, roll=2.5, dof_fstop=4.0)
    J.place(f0, (-3.15, 2.35, 0.0), yaw=-125.0)
    J.face_expr(f0, eye='panic_blue', mouth='scream', fx='sweat')
    J.walk_path(f0, f1, [(-4.15, 1.85, 0.0), (-3.65, 1.15, 0.0)], style='run', end_yaw=75.0)
    M.place(f0, (-1.40, 2.35, 0.28), yaw=-90.0)
    M.love_float_drift(f0, f1, target_pos=(-2.55, 1.80, 0.32), end_yaw=-112.0)
    d.sfx(f0 + d.sec(0.14), 'slide_up', -5); d.sfx(f0 + d.sec(0.68), 'scream', -4)

    # SHOT 37 (1.8s): Portrait close-up — Love Sister celebrates evilly holding the sparkling Golden Key!
    f0, f1 = d.shot_closeup(1.8, (-2.6, -1.35, 0.0), actor_yaw=25.0, scale=1.0,
                            fill=0.43, yaw_off=-18.0, fov=40.0, roll=-3.0, dof_fstop=2.5)
    S.place(f0, (-2.6, -1.35, 0.0), yaw=25.0)
    S.face_expr(f0, eye='hearts', mouth='evil_grin', fx='none')
    anim_hide(key_prop, f0, True)
    S.cheer_dance(f0, f1)
    d.sfx(f0 + d.sec(0.20), 'random/click', -1); d.sfx(f0 + d.sec(0.42), 'evil_laugh', -3)

    # SHOT 38 (2.0s): Wide architectural cutaway of glowing Lava Love Prison — JJ dizzy while Sister struts away!
    f0, f1 = d.add_shot(2.0, eye=(0.0, -5.4, 2.05), look=(0.0, 1.4, 1.44), fov=52.0, roll=0.0,
                        eye_end=(0.0, -5.65, 2.15), dof_fstop=5.0)
    J.place(f0, (-3.1, 1.9, 0.0), yaw=0.0)
    J.face_expr(f0, eye='panic_blue', mouth='scream', fx='stars')
    J.dizzy_wobble(f0, f1, spin_turns=2.0)
    M.place(f0, (-1.4, 2.1, 0.36), yaw=-90.0)
    M.love_float_drift(f0, f1, target_pos=(-1.8, 1.9, 0.38), end_yaw=-90.0)
    S.place(f0, (-2.2, -1.6, 0.0), yaw=90.0)
    S.walk_path(f0, f1, [(2.0, -2.6, 0.0)], style='walk', end_yaw=90.0)
    d.sfx(f0 + d.sec(0.60), 'door_slam', -1); d.sfx(f0 + d.sec(1.00), 'note/bassattack', -3)

    music = [
        (0.0, 18.4, 'Scheming Weasel faster', -9.0),
        (18.4, 48.0, 'Monkeys Spinning Monkeys', -9.0),
        (48.0, 65.0, 'Scheming Weasel faster', -8.5),
    ]
    return save_and_render_act('act1', d, music, width=width, height=height, samples=samples, render_video=render_video, stage=stage)


if __name__ == '__main__':
    w = int(os.environ.get('ACT_W', '1280'))
    h = int(os.environ.get('ACT_H', '720'))
    s = int(os.environ.get('ACT_SAMPLES', '6'))
    rv = os.environ.get('ACT_RENDER', '1') != '0'
    build_act1(width=w, height=h, samples=s, render_video=rv)
