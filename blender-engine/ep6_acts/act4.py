"""Act 4 (~64s, 34 Ligabka Blender shots): ESCAPE #3 — GUARD LOCKER ROOM, CARDBOARD BOX STEALTH & COOKIE CHASE!
Rebuilt 100% on AI-Native Collision Stage (`stage.py`) + Living Cartoon Motion Engine (`motion.py`).
"""
import math
import os
import sys
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load_engine, build_guard_locker_room, save_and_render_act

be = load_engine()
from blender_engine.render_setup import reset_scene, MaterialLibrary
from blender_engine.world import make_comic_text, make_giant_cookie
from blender_engine.rig import spawn_jj, spawn_mikey, spawn_guard, spawn_love_sister
from blender_engine.anim import Director, anim_hide, anim_pop_in
from blender_engine.motion import ActorMotion


def build_act4(width=1280, height=720, samples=6, render_video=True):
    scene = reset_scene(fps=60, width=width, height=height, samples=samples, motion_blur=False)
    mats = MaterialLibrary('ligabka-clean')
    props = build_guard_locker_room(mats)
    stage = props['stage']

    jj = spawn_jj(mats, 'JJ')
    mikey = spawn_mikey(mats, 'Mikey')
    guard = spawn_guard(mats, 'Guard', scale=1.08)
    sister = spawn_love_sister(mats, 'LoveSister', police=True, cured=False)
    for ac in (jj, mikey, guard, sister):
        stage.register_actor(ac, radius=0.31, height=1.90)

    d = Director(scene, fps=60)
    J = ActorMotion(jj, stage, d, fps=60)
    M = ActorMotion(mikey, stage, d, fps=60)
    G = ActorMotion(guard, stage, d, fps=60)
    S = ActorMotion(sister, stage, d, fps=60)

    J.place(1, (-5.2, -3.6, 0.0), yaw=150.0, hold_before=False)
    M.place(1, (-4.0, -4.0, 0.0), yaw=150.0, hold_before=False)
    G.place(1, (-1.0, 2.5, 0.0), yaw=135.0, hold_before=False)
    S.park_offstage(1, loc=(18.0, -14.0, 0.0))

    box_jj = props['box_jj']
    box_mk = props['box_mk']
    box_trap = props['box_trap']
    cookie = props['cookie']
    cookie_held = make_giant_cookie(mats, (0, 0, 0), scale=0.85, name='HeldCookie')
    cookie_held.parent = mikey.hand_r; cookie_held.location = (0, -0.08, 0)
    anim_hide(cookie_held, 1, False)
    lev_piv = props['lev_piv']

    txt_shh = make_comic_text(mats, 'SHHH!!', (-3.5, -2.2, 1.75), size=0.40, color=(1.0, 0.92, 0.25), name='TxtShh')
    txt_huh = make_comic_text(mats, 'HUH?!',  (0.5, 1.5, 2.25), size=0.44, color=(1.0, 1.0, 1.0), name='TxtHuh')
    txt_run = make_comic_text(mats, 'RUN!!',  (2.5, 4.5, 2.15), size=0.48, color=(1.0, 0.25, 0.20), name='TxtRun')
    txt_bonk = make_comic_text(mats, 'BONK!!', (0.0, 4.2, 2.05), size=0.48, color=(1.0, 0.85, 0.15), name='TxtBonk4')
    for o in (txt_shh, txt_huh, txt_run, txt_bonk):
        anim_hide(o, 1, False)

    # SHOT 1 (1.9s): Wide establishing of Guard Locker Room — sleepy Guard patrols past central stone pillars!
    f0, f1 = d.add_shot(1.9, eye=(0.0, -5.5, 2.25), look=(0.0, 3.5, 1.35), fov=52, roll=0)
    G.face_expr(f0, eye='normal', mouth='smile', fx='none')
    G.walk_path(f0, f1, [(1.6, 3.8, 0.0)], style='walk', end_yaw=135.0)
    J.react_pop(f0, f1, 'cower', look_at=(1.0, 3.0, 1.4))
    M.react_pop(f0, f1, 'cower', look_at=(1.0, 3.0, 1.4))
    d.sfx(f0 + 12, 'villager', -3)

    # SHOT 2 (1.6s): Close-up on JJ & Mikey peeking out behind metal lockers (`SHHH!!`)!
    eye2 = (-3.4, -1.8, 1.45)
    f0, f1 = d.add_shot(1.6, eye=eye2, look=(-4.8, -3.7, 1.42), fov=46, roll=-5)
    J.face_expr(f0, eye='normal', mouth='smug', fx='sweat')
    J.react_pop(f0, f1, 'smug_nod', look_at=(-4.0, -4.0, 1.4))
    M.face_expr(f0, eye='wide_shock', mouth='gasp_o', fx='none')
    M.idle_alive(f0, f1, look_at=(-5.2, -3.6, 1.4))

    d.sfx(f0 + 12, 'note/harp', -4)

    # SHOT 3 (1.7s): Close insert on two Cardboard Boxes — JJ gets a GENIUS lightbulb idea!
    f0, f1 = d.add_shot(1.7, eye=(-2.0, -4.4, 1.25), look=(-3.8, -2.6, 0.85), fov=46, roll=5)
    J.place(f0, (-4.9, -3.2, 0.0), yaw=125.0)
    J.face_expr(f0, eye='stars', mouth='happy_open', fx='exclaim')
    J.cheer_dance(f0, f1)
    d.sfx(f0 + 12, 'sparkle', -2); d.sfx(f0 + 36, 'giggle', -4)

    # SHOT 4 (1.8s): *POP! POP!* JJ & Mikey hop straight INSIDE the two Cardboard Stealth Boxes!
    f0, f1 = d.add_shot(1.8, eye=(-2.2, -4.8, 1.15), look=(-3.8, -2.6, 0.85), fov=49, roll=-4)
    J.place(f0, (-5.2, -3.4, 0.0), yaw=145.0)
    J.jump_to(f0, f0 + 36, (-4.5, -2.5, -0.65), height=1.1, end_yaw=180.0)
    M.place(f0, (-3.6, -4.0, 0.0), yaw=165.0)
    M.jump_to(f0 + 24, f0 + 64, (-3.0, -2.8, -0.65), height=1.1, end_yaw=180.0)
    box_jj.location = (-4.5, -2.5, 0.0); box_jj.keyframe_insert('location', frame=f0 + 36)
    box_jj.location = (-4.5, -2.5, 0.14); box_jj.keyframe_insert('location', frame=f0 + 44)
    box_jj.location = (-4.5, -2.5, 0.0); box_jj.keyframe_insert('location', frame=f0 + 52)
    d.sfx(f0 + 28, 'boing', -3); d.sfx(f0 + 56, 'boing', -3)

    # SHOT 5 (2.0s): Solid-Snake Minecraft Comedy! Two Cardboard Boxes tiptoe-waddle across the shiny floor!
    f0, f1 = d.add_shot(2.0, eye=(0.8, -3.8, 0.72), look=(-2.6, -0.2, 0.65), fov=51, roll=-3)
    for k in range(6):
        fk = f0 + k * 20
        u = k / 5.0
        bx_j = -4.5 + 3.0 * u; by_j = -2.5 + 2.8 * u
        bx_m = -3.0 + 3.1 * u; by_m = -2.8 + 3.1 * u
        tilt = 0.14 if k % 2 else -0.14
        box_jj.location = (bx_j, by_j, 0.06 if k % 2 else 0.0); box_jj.rotation_euler = (0, tilt, math.pi)
        box_jj.keyframe_insert('location', frame=fk); box_jj.keyframe_insert('rotation_euler', frame=fk)
        box_mk.location = (bx_m, by_m, 0.06 if (k + 1) % 2 else 0.0); box_mk.rotation_euler = (0, -tilt, math.pi)
        box_mk.keyframe_insert('location', frame=fk); box_mk.keyframe_insert('rotation_euler', frame=fk)
        J.place(fk, (bx_j, by_j, -0.70), yaw=180.0, hold_before=False)
        M.place(fk, (bx_m, by_m, -0.70), yaw=180.0, hold_before=False)
        d.sfx(fk, 'step/wood1' if k % 2 else 'step/wood3', -5)

    # SHOT 6 (1.6s): Guard spins around suspiciously (`HUH?!`) — BOTH BOXES FREEZE!
    eye6 = (-1.6, 5.2, 1.55)
    f0, f1 = d.add_shot(1.6, eye=eye6, look=(1.2, 3.2, 1.45), fov=47, roll=5, punch=0.10, punch_at=0.22)
    G.place(f0, (1.4, 3.6, 0.0), yaw=180.0)
    G.idle_alive(f0, f0 + 18)
    G.place(f0 + 20, (1.4, 3.6, 0.0), yaw=-35.0, hold_before=False)
    G.face_expr(f0 + 20, eye='wide_shock', mouth='gasp_o', fx='question')
    G.react_pop(f0 + 20, f1, 'shock', look_at=(0.1, 0.3, 0.6))

    d.sfx(f0 + 16, 'villager', -2); d.sfx(f0 + 20, 'note/banjo', -3)

    # SHOT 7 (1.8s): Guard walks right up and pokes Mikey's Cardboard Box suspiciously!
    f0, f1 = d.add_shot(1.8, eye=(-1.8, 2.8, 1.15), look=(0.4, 0.6, 0.95), fov=46, roll=-4)
    G.place(f0, (1.4, 2.6, 0.0), yaw=-35.0)
    G.walk_path(f0, f0 + 52, [(0.8, 1.35, 0.0)], style='walk', end_yaw=-35.0)
    G.react_pop(f0 + 54, f1, 'point_excite', look_at=(0.1, 0.3, 0.5))
    box_mk.rotation_euler = (0, 0, math.pi); box_mk.keyframe_insert('rotation_euler', frame=f0 + 52)
    box_mk.rotation_euler = (0.12, 0.10, math.pi); box_mk.keyframe_insert('rotation_euler', frame=f0 + 68)
    box_mk.rotation_euler = (0, 0, math.pi); box_mk.keyframe_insert('rotation_euler', frame=f1)
    d.sfx(f0 + 56, 'bonk', -4); d.sfx(f0 + 72, 'villager', -3)

    # SHOT 8 (1.6s): ULTRA-CLOSE INSERT on Mikey's box — GIANT BLOODSHOT POP-OUT EYES PEEK OUT!!
    f0, f1 = d.add_shot(1.6, eye=(-0.3, 2.5, 0.92), look=(0.1, 0.3, 0.72), fov=42, roll=6, fov_end=38)
    G.place(f0, (1.8, 1.8, 0.0), yaw=-45.0)
    M.place(f0, (0.1, 0.3, -0.78), yaw=180.0)
    M.face_expr(f0, eye='popout', mouth='gasp_o', fx='sweat')
    M.idle_alive(f0, f1, look_at=(-0.3, 2.5, 0.92))
    d.sfx(f0 + 8, 'eye_pop', -1); d.sfx(f0 + 36, 'gasp', -2)

    # SHOT 9 (1.6s): Guard shrugs and walks off cleanly around PillarLeft toward the lockers — phew!
    f0, f1 = d.add_shot(1.6, eye=(-1.0, -0.5, 1.48), look=(0.8, 1.4, 1.45), fov=46, roll=0)
    G.place(f0, (0.8, 1.4, 0.0), yaw=-20.0)
    G.face_expr(f0, eye='normal', mouth='smile', fx='none')
    G.walk_path(f0 + 16, f1, [(-1.3, 1.10, 0.0), (-4.1, 0.90, 0.0), (-5.2, 2.2, 0.0)], style='walk', end_yaw=-90.0)
    d.sfx(f0 + 8, 'villager', -3)

    # SHOT 9B (1.7s): Guard inspects metal lockers while BOTH boxes scoot sneakily behind his back!
    f0, f1 = d.add_shot(1.7, eye=(-2.6, -0.6, 1.35), look=(-5.6, 1.8, 1.25), fov=49, roll=-4)
    G.place(f0, (-5.2, 2.2, 0.0), yaw=-90.0)
    G.face_expr(f0, eye='normal', mouth='gasp_o', fx='question')
    G.react_pop(f0, f1, 'point_excite', look_at=(-6.2, 2.2, 1.4))
    box_jj.location = (-1.5, 0.3, 0.0); box_jj.keyframe_insert('location', frame=f0)
    box_jj.location = (-1.3, 1.8, 0.06); box_jj.keyframe_insert('location', frame=f1)
    box_mk.location = (0.1, 0.3, 0.0); box_mk.keyframe_insert('location', frame=f0)
    box_mk.location = (0.2, 1.6, 0.06); box_mk.keyframe_insert('location', frame=f1)
    J.place(f1, (-1.3, 1.8, -0.70), yaw=180.0, hold_before=False)
    M.place(f1, (0.2, 1.6, -0.70), yaw=180.0, hold_before=False)
    d.sfx(f0 + 16, 'clang', -4); d.sfx(f0 + 48, 'step/wood1', -5)

    # SHOT 9C (1.5s): Guard whips 180° around -> BOTH BOXES DROP FLAT!
    f0, f1 = d.add_shot(1.5, eye=(-2.8, 3.6, 1.45), look=(-5.2, 2.2, 1.45), fov=46, roll=6, punch=0.12, punch_at=0.25)
    G.place(f0, (-5.2, 2.2, 0.0), yaw=-90.0)
    G.idle_alive(f0, f0 + 18)
    G.place(f0 + 20, (-5.2, 2.2, 0.0), yaw=90.0, hold_before=False)
    G.face_expr(f0 + 20, eye='wide_shock', mouth='gasp_o', fx='exclaim')
    G.react_pop(f0 + 20, f1, 'shock')
    d.sfx(f0 + 16, 'whoosh', -3); d.sfx(f0 + 24, 'villager', -2)

    # SHOT 9D (1.6s): Low floor perspective staring across the two innocent motionless Cardboard Boxes!
    f0, f1 = d.add_shot(1.6, eye=(-4.4, 0.6, 0.72), look=(0.2, 1.6, 0.65), fov=47, roll=0)
    box_jj.location = (-1.3, 1.8, 0.0); box_jj.keyframe_insert('location', frame=f0)
    box_mk.location = (0.2, 1.6, 0.0); box_mk.keyframe_insert('location', frame=f0)
    d.sfx(f0 + 20, 'note/harp', -5)

    # SHOT 9E (1.6s): Guard scratches head and marches north to guard far door!
    f0, f1 = d.add_shot(1.6, eye=(-1.6, 0.2, 1.48), look=(-4.2, 2.8, 1.45), fov=47, roll=-3)
    G.place(f0, (-5.2, 2.2, 0.0), yaw=120.0)
    G.face_expr(f0, eye='normal', mouth='smile', fx='question')
    G.walk_path(f0, f1, [(-4.2, 4.2, 0.0), (0.5, 4.4, 0.0)], style='walk', end_yaw=180.0)
    d.sfx(f0 + 12, 'villager', -3)

    # SHOT 9F (1.6s): JJ peeks out from under his box grinning smugly — coast is clear!
    f0, f1 = d.add_shot(1.6, eye=(0.4, 0.4, 1.25), look=(-1.3, 1.8, 1.15), fov=44, roll=4)
    J.place(f0, (-1.3, 1.8, -0.35), yaw=45.0)
    J.face_expr(f0, eye='normal', mouth='smug', fx='none')
    J.cheer_dance(f0, f0 + 60)
    J.place(f1, (-1.3, 1.8, -0.70), yaw=180.0)
    d.sfx(f0 + 12, 'giggle', -4)

    # SHOT 10 (1.8s): Boxes waddle forward AGAIN cleanly between the pillars!
    f0, f1 = d.add_shot(1.8, eye=(3.8, 0.8, 1.15), look=(-0.4, 2.8, 0.85), fov=49, roll=-4)
    for k in range(5):
        fk = f0 + k * 22
        u = k / 4.0
        bj = (-1.3 + 0.6 * u, 1.8 + 2.1 * u)
        bm = (0.2 + 2.4 * u, 1.6 + 2.3 * u)
        box_jj.location = (bj[0], bj[1], 0.06 if k % 2 else 0.0); box_jj.keyframe_insert('location', frame=fk)
        box_mk.location = (bm[0], bm[1], 0.06 if (k + 1) % 2 else 0.0); box_mk.keyframe_insert('location', frame=fk)
        J.place(fk, (bj[0], bj[1], -0.70), yaw=180.0, hold_before=False)
        M.place(fk, (bm[0], bm[1], -0.70), yaw=180.0, hold_before=False)
        d.sfx(fk, 'step/wood2', -5)

    # SHOT 11 (1.6s): UH-OH! Mikey spots the GIANT CHOCOLATE-CHIP COOKIE gleaming on the east break table!!
    f0, f1 = d.add_shot(1.6, eye=(3.4, 3.6, 1.35), look=(5.5, 5.3, 1.05), fov=44, roll=6, fov_end=38)
    d.sfx(f0 + 8, 'sparkle', -2); d.sfx(f0 + 24, 'heart_chime', -4)

    # SHOT 12 (1.6s): Mikey's head pops straight OUT the top of his cardboard box with HUGE STAR EYES!!
    f0, f1 = d.add_shot(1.6, eye=(4.4, 4.6, 1.55), look=(2.6, 3.9, 1.35), fov=47, roll=-5)
    M.place(f0, (2.6, 3.9, -0.35), yaw=125.0)
    M.face_expr(f0, eye='stars', mouth='tongue_silly', fx='none')
    M.star_amazed_bounce(f0, f1, look_at=(5.5, 5.3, 1.0))
    d.sfx(f0 + 12, 'eye_pop', -1); d.sfx(f0 + 24, 'giggle', -3)

    # SHOT 13 (1.5s): JJ pops out of his box waving frantic arms NO!!
    f0, f1 = d.add_shot(1.5, eye=(1.2, 4.0, 1.55), look=(-0.7, 3.9, 1.35), fov=47, roll=5)
    J.place(f0, (-0.7, 3.9, -0.15), yaw=90.0)
    J.face_expr(f0, eye='panic_blue', mouth='scream', fx='sweat')
    J.panic_scream(f0, f1, arms_wide=False, flap_mouth=True)
    d.sfx(f0 + 8, 'gasp', -2)

    # SHOT 14 (1.8s): Mikey scoots right up to the table and SNATCHES the Giant Cookie cleanly!
    f0, f1 = d.add_shot(1.8, eye=(3.5, 7.2, 1.45), look=(5.2, 5.2, 1.05), fov=47, roll=-5)
    box_mk.location = (2.6, 3.9, 0.0); box_mk.keyframe_insert('location', frame=f0)
    box_mk.location = (4.0, 5.0, 0.0); box_mk.keyframe_insert('location', frame=f0 + 48)
    M.place(f0, (2.6, 3.9, 0.0), yaw=125.0)
    M.walk_path(f0, f0 + 48, [(4.0, 5.1, 0.0)], style='run', end_yaw=90.0)
    M.react_pop(f0 + 50, f1, 'point_excite', look_at=(5.5, 5.3, 1.0))
    cookie.location = (5.5, 5.3, 0.88); cookie.keyframe_insert('location', frame=f0 + 52)
    cookie.location = (4.2, 5.1, 1.35); cookie.keyframe_insert('location', frame=f0 + 76)
    d.sfx(f0 + 56, 'random/pop', -1); d.sfx(f0 + 68, 'giggle', -3)

    # SHOT 15 (1.5s): *ALARM!* Guard catches Mikey red-handed — HUGE ANGER VEIN!!
    f0, f1 = d.add_shot(1.5, eye=(2.4, 5.2, 1.48), look=(0.6, 4.4, 1.52), fov=49, roll=6,
                        punch=0.14, punch_at=0.20, shake=0.17, shake_at=0.20, shake_dur=0.28)
    G.place(f0, (0.6, 4.4, 0.0), yaw=90.0)
    G.face_expr(f0, eye='red_glow', mouth='angry', fx='anger')
    G.react_pop(f0, f1, 'karate_chop', look_at=(4.0, 5.1, 1.5))
    d.sfx(f0 + 8, 'note/bassattack', -1); d.sfx(f0 + 16, 'villager', -1)

    # SHOT 16 (1.4s): Mikey drops the box (`RUN!!` comic popup + `popout` eyes!)
    eye16 = (2.6, 3.4, 1.55)
    f0, f1 = d.add_shot(1.4, eye=eye16, look=(4.0, 5.1, 1.52), fov=52, roll=-6)
    anim_hide(box_mk, f0, False); anim_hide(box_jj, f0, False)
    M.place(f0, (4.0, 5.1, 0.0), yaw=-45.0)
    M.face_expr(f0, eye='popout', mouth='scream', fx='exclaim')
    M.panic_scream(f0, f1, arms_wide=True, flap_mouth=True)
    anim_hide(cookie, f0, False); anim_hide(cookie_held, f0, True)

    d.sfx(f0 + 6, 'scream', -2); d.sfx(f0 + 12, 'eye_pop', -2)

    # SHOT 17 (2.0s): BENNY-HILL CHASE #1! High-speed lap cleanly around the East Pillar!
    f0, f1 = d.add_shot(2.0, eye=(0.2, -2.5, 1.85), look=(3.4, 2.2, 1.25), fov=52, roll=-5)
    M.place(f0, (4.1, 4.8, 0.0), yaw=0.0)
    M.walk_path(f0, f1, [(4.5, 2.0, 0.0), (4.6, -1.2, 0.0)], style='run', end_yaw=0.0)
    J.place(f0, (-0.5, 3.8, 0.0), yaw=25.0)
    J.walk_path(f0, f1, [(1.3, 1.5, 0.0), (1.6, -1.5, 0.0)], style='run', end_yaw=0.0)
    G.place(f0, (1.2, 4.4, 0.0), yaw=55.0)
    G.walk_path(f0 + 8, f1, [(4.2, 3.6, 0.0), (4.2, 0.6, 0.0)], style='run', end_yaw=0.0)
    d.sfx(f0 + 68, 'whoosh', -3)

    # SHOT 18 (1.8s): SLIME PAD LAUNCH! Mikey bounces cleanly HIGH OVER Guard's head!!
    f0, f1 = d.add_shot(1.8, eye=(1.6, -3.5, 0.95), look=(4.6, -1.2, 1.65), fov=52, roll=5,
                        shake=0.17, shake_at=0.30, shake_dur=0.22)
    M.place(f0, (4.8, -1.5, 0.0), yaw=180.0)
    M.jump_to(f0 + 8, f1, (4.0, 3.4, 0.0), height=2.65, end_yaw=180.0, spin_z=360.0)
    G.place(f0, (5.2, 0.6, 0.0), yaw=0.0)
    G.walk_path(f0, f1, [(5.2, -2.4, 0.0)], style='run', end_yaw=0.0)
    G.face_expr(f0 + 36, eye='popout', mouth='gasp_o', fx='question')
    d.sfx(f0 + 16, 'slime_bounce', -1); d.sfx(f0 + 44, 'slide_up', -3)

    # SHOT 19 (1.6s): Guard skids to a stop staring UP in disbelief!
    f0, f1 = d.add_shot(1.6, eye=(4.8, -4.2, 0.65), look=(4.8, -2.2, 1.85), fov=54, roll=-6)
    G.place(f0, (4.8, -2.4, 0.0), yaw=0.0)
    G.panic_scream(f0, f1, arms_wide=False, look_at=(4.6, -1.5, 3.5), flap_mouth=False)
    d.sfx(f0 + 8, 'villager', -2)

    # SHOT 20 (1.8s): JJ sprints to West Pillar Trap Lever (`-1.55, 2.1`) and grins!
    f0, f1 = d.add_shot(1.8, eye=(0.8, 0.6, 1.48), look=(-2.1, 2.1, 1.38), fov=46, roll=4)
    J.place(f0, (0.6, -1.0, 0.0), yaw=-145.0)
    J.walk_path(f0, f0 + 56, [(-1.55, 2.1, 0.0)], style='run', end_yaw=-90.0)
    J.face_expr(f0 + 56, eye='normal', mouth='smug', fx='exclaim')
    J.react_pop(f0 + 58, f1, 'smug_nod', look_at=(-2.25, 2.1, 1.35))
    d.sfx(f0 + 48, 'sparkle', -2)

    # SHOT 21 (1.7s): Mikey waves the Giant Cookie under the overhead Drop Box Trap!
    f0, f1 = d.add_shot(1.7, eye=(0.0, 1.8, 1.35), look=(0.0, 5.0, 1.45), fov=49, roll=-5)
    M.place(f0, (0.0, 5.9, 0.0), yaw=0.0)
    M.face_expr(f0, eye='stars', mouth='tongue_silly', fx='none')
    M.cheer_dance(f0, f1)
    G.place(f0, (1.6, 1.2, 0.0), yaw=165.0)
    G.face_expr(f0, eye='red_glow', mouth='angry', fx='anger')
    G.walk_path(f0, f1, [(0.0, 4.7, 0.0)], style='run', end_yaw=180.0)
    d.sfx(f0 + 12, 'giggle', -3)

    # SHOT 22 (1.3s): TIGHT INSERT — JJ SNAPS THE TRAP LEVER DOWN!!
    f0, f1 = d.add_shot(1.3, eye=(-0.6, 1.0, 1.45), look=(-2.2, 2.1, 1.35), fov=40, roll=-6,
                        shake=0.15, shake_at=0.55, shake_dur=0.2)
    J.pull_lever(f0, f1, stage.anchor('lever.trap'), lev_piv, flip=True)

    # SHOT 23 (1.9s): *WHISTLE -> BONK!!* GIANT CARDBOARD BOX PLUMMETS OVER GUARD'S HEAD!!
    eye23 = (-1.8, 3.2, 1.55)
    f0, f1 = d.add_shot(1.9, eye=eye23, look=(0.0, 4.9, 1.35), fov=51, roll=5,
                        shake=0.28, shake_at=0.45, shake_dur=0.35)
    M.place(f0, (0.0, 5.9, 0.0), yaw=45.0)
    M.jump_to(f0 + 8, f0 + 48, (1.8, 6.8, 0.0), height=1.0, end_yaw=0.0)
    M.cheer_dance(f0 + 50, f1)
    G.place(f0, (0.0, 4.8, 0.0), yaw=180.0)
    G.face_expr(f0 + 16, eye='popout', mouth='scream', fx='exclaim')
    G.panic_scream(f0, f0 + 34, arms_wide=True, flap_mouth=True)
    G.dizzy_wobble(f0 + 36, f1, spin_turns=2.0)
    box_trap.location = (0.0, 4.8, 4.6); box_trap.keyframe_insert('location', frame=f0 + 8)
    box_trap.location = (0.0, 4.8, 0.65); box_trap.keyframe_insert('location', frame=f0 + 36)

    d.sfx(f0 + 8, 'slide_down', -2); d.sfx(f0 + 34, 'bonk', -1); d.sfx(f0 + 40, 'dizzy', -2)

    # SHOT 24 (1.8s): Guard runs blindly inside giant box spinning dizzy toward metal lockers (ZERO locker clip or cam-in-JJ)!
    f0, f1 = d.add_shot(1.8, eye=(-0.5, 1.6, 1.85), look=(-4.8, 5.0, 1.25), fov=51, roll=-5,
                        shake=0.20, shake_at=0.72, shake_dur=0.25)
    G.place(f0, (0.0, 4.9, 0.0), yaw=0.0)
    G.walk_path(f0, f1, [(-2.5, 5.2, 0.0), (-5.4, 5.0, 0.0)], style='run', end_yaw=-90.0)
    for k in range(5):
        fk = f0 + k * 24
        u = k / 4.0
        gx = -5.4 * u; gy = 4.9 + 0.3 * math.sin(u * 4.0)
        box_trap.location = (gx, gy, 0.65); box_trap.rotation_euler = (0, 0, k * 1.6)
        box_trap.keyframe_insert('location', frame=fk); box_trap.keyframe_insert('rotation_euler', frame=fk)
    d.sfx(f0 + 16, 'boing', -4); d.sfx(f0 + 76, 'clang', -1)

    # SHOT 25 (1.7s): JJ cheers & Mikey proudly chomps the Giant Cookie!
    f0, f1 = d.add_shot(1.7, eye=(0.2, 8.8, 1.45), look=(0.2, 6.8, 1.45), fov=46, roll=0)
    J.place(f0, (-0.6, 6.8, 0.0), yaw=165.0)
    J.face_expr(f0, eye='normal', mouth='happy_open', fx='none')
    J.cheer_dance(f0, f1)
    M.place(f0, (0.9, 6.8, 0.0), yaw=-165.0)
    M.face_expr(f0, eye='stars', mouth='happy_open', fx='none')
    M.eat_chomp(f0, f1, chomps=4)
    d.sfx(f0 + 12, 'tada', -3)

    # SHOT 26 (1.8s): JJ & Mikey sprint straight into the glowing white North Doorway!
    f0, f1 = d.add_shot(1.8, eye=(0.0, 6.5, 1.45), look=(0.0, 11.2, 1.45), fov=51, roll=0, fov_end=40)
    stage.exempt_actor(jj, f0, f1, 'wall')
    stage.exempt_actor(mikey, f0, f1, 'wall')
    J.place(f0, (-0.5, 7.2, 0.0), yaw=180.0)
    J.walk_path(f0, f0 + 72, [(-0.4, 12.2, 0.0)], style='run', end_yaw=180.0, ignore_tags=('wall',))
    J.park_offstage(f0 + 76, loc=(-16.0, 14.0, 0.0))
    M.place(f0, (0.8, 7.2, 0.0), yaw=180.0)
    M.walk_path(f0 + 8, f1 - 4, [(0.4, 12.2, 0.0)], style='run', end_yaw=180.0, ignore_tags=('wall',))
    M.park_offstage(f1, loc=(16.0, 14.0, 0.0))
    d.sfx(f0 + 12, 'whoosh', -3); d.sfx(f0 + 56, 'door_open', -2)

    # SHOT 27 (1.8s): Dark Love Sister storms in, sees Guard stuck in box, facepalms!
    f0, f1 = d.add_shot(1.8, eye=(1.5, 2.2, 1.65), look=(-3.2, 4.4, 1.45), fov=51, roll=-6)
    S.place(f0, (0.0, -3.5, 0.0), yaw=180.0)
    S.face_expr(f0, eye='red_glow', mouth='angry', fx='anger')
    S.walk_path(f0, f0 + 60, [(-1.0, 3.4, 0.0)], style='run', end_yaw=-140.0)
    S.panic_scream(f0 + 62, f1, arms_wide=False, flap_mouth=True)
    d.sfx(f0 + 64, 'note/bassattack', -2)

    # SHOT 28 (1.8s): Close-up on Sister casting her teleport spell ahead to the Pink Throne Room!
    f0, f1 = d.add_shot(1.8, eye=(-0.6, 5.2, 1.48), look=(-1.0, 3.4, 1.56), fov=46, roll=6, fov_end=38)
    S.place(f0, (-1.0, 3.4, 0.0), yaw=165.0)
    S.face_expr(f0, eye='hearts', mouth='evil_grin', fx='none')
    S.cast_love_magic(f0, f1, target_pos=(-0.6, 5.2, 1.48), beam_obj=None)

    music = [
        (0.0, 32.0, 'Sneaky Snitch', -9.0),
        (32.0, 62.0, 'Pixel Peeker Polka - faster', -9.0),
    ]
    return save_and_render_act('act4', d, music, width=width, height=height, samples=samples, render_video=render_video, stage=stage)


if __name__ == '__main__':
    w = int(os.environ.get('ACT_W', '1280'))
    h = int(os.environ.get('ACT_H', '720'))
    s = int(os.environ.get('ACT_SAMPLES', '6'))
    rv = os.environ.get('ACT_RENDER', '1') != '0'
    build_act4(width=w, height=h, samples=s, render_video=rv)
