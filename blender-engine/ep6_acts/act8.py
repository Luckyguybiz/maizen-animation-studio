"""Act 8 (~36s, 20 Ligabka Blender shots): RULE-OF-THREE TNT + SLIME CATAPULT, SKY-DIVE SMASH & SHATTERING THE LOVE CURSE!!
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
from blender_engine.world import make_giant_cookie, make_comic_text, make_box, make_tnt
from blender_engine.rig import spawn_jj, spawn_mikey, spawn_love_sister
from blender_engine.anim import Director, anim_hide, anim_pop_in
from blender_engine.motion import ActorMotion


def build_act8(width=1280, height=720, samples=6, render_video=True):
    scene = reset_scene(fps=60, width=width, height=height, samples=samples, motion_blur=False)
    mats = MaterialLibrary('ligabka-clean')
    props = build_sunlit_courtyard(mats)
    stage = props['stage']

    jj = spawn_jj(mats, 'JJ')
    mikey = spawn_mikey(mats, 'Mikey')
    sister = spawn_love_sister(mats, 'LoveSister', police=False, cured=False, scale=1.12)
    sis_cured = spawn_love_sister(mats, 'SisterCured', police=False, cured=True, scale=1.0)
    for ac in (jj, mikey, sister, sis_cured):
        stage.register_actor(ac, radius=0.31, height=1.90)

    d = Director(scene, fps=60)
    J = ActorMotion(jj, stage, d, fps=60)
    M = ActorMotion(mikey, stage, d, fps=60)
    S = ActorMotion(sister, stage, d, fps=60)
    SC = ActorMotion(sis_cured, stage, d, fps=60)

    J.place(1, (-4.3, 1.8, 0.0), yaw=90.0, hold_before=False)
    M.place(1, (-2.0, 1.5, 0.0), yaw=-80.0, hold_before=False)
    S.place(1, (0.0, 5.8, 1.8), yaw=0.0, hold_before=False)
    SC.park_offstage(1, loc=(24.0, 24.0, 0.0))

    gate_l = props['gate_l']; gate_r = props['gate_r']
    gate_l.rotation_euler = (0, 0, 0); gate_r.rotation_euler = (0, 0, math.pi)
    crystal = props['crystal']; tnt = props['tnt']
    tnt_mega = make_tnt(mats, (-3.2, 1.8, 1.15), scale=1.08, name='MegaCatapultTNT')

    test_cookie = make_giant_cookie(mats, (-3.2, 1.8, 2.0), scale=0.85, name='LaunchCookie')
    flash_orb = make_box('CureFlash', (0.0, 8.3, 7.3), (1.8, 1.8, 1.8), mats.solid('CureRainbow', (1.0, 0.96, 0.72), roughness=0.1, emission=4.2))
    shard1 = make_box('Shard1', (0.0, 8.3, 7.3), (0.45, 0.45, 0.45), mats.love_crystal())
    shard2 = make_box('Shard2', (0.0, 8.3, 7.3), (0.42, 0.42, 0.42), mats.love_crystal())
    txt_t1 = make_comic_text(mats, 'TEST #1!', (-3.0, 0.8, 2.6), size=0.46, color=(1.0, 0.92, 0.15), name='TxtTest1')
    txt_splat = make_comic_text(mats, 'SPLAT!!', (0.0, 4.6, 3.6), size=0.52, color=(1.0, 0.35, 0.12), name='TxtSplat8')
    txt_uhoh = make_comic_text(mats, 'UH OH!!', (-3.2, 0.6, 2.9), size=0.50, color=(1.0, 0.25, 0.48), name='TxtUhOh8')
    txt_bonk = make_comic_text(mats, 'BONK!!', (-4.2, 0.8, 2.3), size=0.52, color=(1.0, 0.85, 0.15), name='TxtBonk8')
    txt_launch = make_comic_text(mats, '3.. 2.. 1..', (-3.2, 0.5, 2.5), size=0.46, color=(1.0, 0.92, 0.15), name='TxtCount')
    txt_help = make_comic_text(mats, 'HEEELP!!!', (-1.5, 4.0, 7.2), size=0.58, color=(1.0, 1.0, 1.0), name='TxtHelp8')
    txt_smash = make_comic_text(mats, 'SMASH!!', (0.0, 7.0, 7.6), size=0.62, color=(1.0, 0.88, 0.12), name='TxtSmash')
    txt_cured = make_comic_text(mats, 'CURED!!', (0.0, 4.6, 2.4), size=0.56, color=(0.35, 1.0, 0.55), name='TxtCured')
    for o in (tnt_mega, test_cookie, flash_orb, shard1, shard2, txt_t1, txt_splat, txt_uhoh, txt_bonk, txt_launch, txt_help, txt_smash, txt_cured):
        anim_hide(o, 1, False)

    # SHOT 1 (1.8s): TEST #1! JJ launches a Giant Cookie off the Slime+TNT Catapult (`TEST #1!`)!
    eye1 = (0.2, -1.4, 1.55)
    f0, f1 = d.add_shot(1.8, eye=eye1, look=(-3.2, 1.8, 1.45), fov=49, roll=-4,
                        shake=0.17, shake_at=0.55, shake_dur=0.22)
    J.face_expr(f0, eye='normal', mouth='smug', fx='none')
    J.react_pop(f0, f1, 'point_excite', look_at=(-3.2, 1.8, 2.0))
    M.face_expr(f0, eye='stars', mouth='tongue_silly', fx='none')
    M.star_amazed_bounce(f0, f1, look_at=(-3.2, 1.8, 2.0))
    anim_hide(test_cookie, f0, True)
    test_cookie.location = (-3.2, 1.8, 2.05); test_cookie.keyframe_insert('location', frame=f0 + 28)
    test_cookie.location = (0.0, 5.8, 3.25);  test_cookie.keyframe_insert('location', frame=f1)

    d.sfx(f0 + 28, 'slime_bounce', -1); d.sfx(f0 + 36, 'slide_up', -2)

    # SHOT 2 (1.6s): *SPLAT!!* Giant Cookie smacks Boss Sister SQUARE IN THE FACE!!
    eye2 = (-1.6, 2.8, 2.55)
    f0, f1 = d.add_shot(1.6, eye=eye2, look=(0.0, 5.8, 3.15), fov=46, roll=6,
                        shake=0.23, shake_at=0.22, shake_dur=0.28)
    test_cookie.location = (0.0, 5.1, 3.25); test_cookie.keyframe_insert('location', frame=f0 + 12)
    anim_hide(test_cookie, f0 + 20, False)
    S.place(f0, (0.0, 5.8, 1.8), yaw=0.0)
    S.face_expr(f0 + 16, eye='popout', mouth='scream', fx='anger')
    S.dizzy_wobble(f0 + 12, f1, spin_turns=1.8)

    d.sfx(f0 + 12, 'bonk', -1); d.sfx(f0 + 20, 'eye_pop', -1)

    # SHOT 3 (1.6s): JJ & Mikey burst out laughing cheering side-by-side!
    f0, f1 = d.add_shot(1.6, eye=(-1.6, -0.6, 1.48), look=(-3.4, 1.6, 1.45), fov=47, roll=4)
    J.place(f0, (-4.3, 1.8, 0.0), yaw=65.0); J.face_expr(f0, eye='normal', mouth='happy_open', fx='none')
    J.cheer_dance(f0, f1)
    M.place(f0, (-2.2, 1.5, 0.0), yaw=-65.0); M.face_expr(f0, eye='stars', mouth='happy_open', fx='none')
    M.cheer_dance(f0, f1)
    d.sfx(f0 + 12, 'giggle', -2)

    # SHOT 4 (1.7s): TEST #2!! Mikey climbs ON TOP of Slime+TNT Launcher cheering proudly!
    f0, f1 = d.add_shot(1.7, eye=(-0.6, -0.6, 1.65), look=(-3.2, 1.8, 2.05), fov=49, roll=-5)
    M.place(f0, (-3.2, 1.8, 2.0), yaw=155.0)
    M.face_expr(f0, eye='stars', mouth='tongue_silly', fx='none')
    M.cheer_dance(f0, f1)
    J.place(f0, (-4.4, 1.6, 0.0), yaw=85.0)
    J.react_pop(f0, f1, 'point_excite', look_at=(-3.2, 1.8, 2.0))
    d.sfx(f0 + 12, 'random/click', -2); d.sfx(f0 + 36, 'boing', -3)

    # SHOT 5 (1.8s): *BOING!!* WRONG ANGLE! Mikey shoots STRAIGHT VERTICAL UP (`UH OH!!`)!
    eye5 = (0.4, -1.2, 1.25)
    f0, f1 = d.add_shot(1.8, eye=eye5, look=(-3.2, 1.8, 3.25), fov=52, roll=5,
                        shake=0.20, shake_at=0.20, shake_dur=0.22)
    M.place(f0, (-3.2, 1.8, 2.0), yaw=155.0)
    M.face_expr(f0 + 8, eye='popout', mouth='scream', fx='exclaim')
    M.jump_to(f0 + 4, f1, (-3.2, 1.8, 10.5), height=0.4, end_yaw=155.0, spin_z=360.0)

    d.sfx(f0 + 8, 'slime_bounce', -1); d.sfx(f0 + 16, 'slide_up', -1); d.sfx(f0 + 24, 'scream', -2)

    # SHOT 6 (1.6s): JJ looks around puzzled (`?`) — where did Mikey go?!
    f0, f1 = d.add_shot(1.6, eye=(-2.0, -0.4, 1.48), look=(-4.3, 1.6, 1.52), fov=46, roll=0)
    J.place(f0, (-4.3, 1.6, 0.0), yaw=45.0)
    J.face_expr(f0, eye='normal', mouth='gasp_o', fx='question')
    J.idle_alive(f0, f1, look_at=(-4.3, 1.6, 6.0))
    d.sfx(f0 + 12, 'note/banjo', -3); d.sfx(f0 + 56, 'slide_down', -2)

    # SHOT 7 (1.8s): *WHISTLE -> BONK!!* Mikey drops straight onto JJ -> TWIN DIZZY WOBBLE!!
    eye7 = (-1.8, -0.6, 1.45)
    f0, f1 = d.add_shot(1.8, eye=eye7, look=(-4.0, 1.6, 1.55), fov=49, roll=-6,
                        shake=0.29, shake_at=0.35, shake_dur=0.30)
    stage.exempt_pair(jj, mikey, f0, f0 + 44)
    M.place(f0, (-4.1, 1.6, 8.5), yaw=45.0)
    M.knockback_tumble(f0, f0 + 48, land_pos=(-3.2, 1.1, 0.0), end_yaw=45.0)
    M.face_expr(f0 + 32, eye='dizzy', mouth='tongue_silly', fx='stars')
    M.dizzy_wobble(f0 + 50, f1, spin_turns=2.0)
    J.place(f0, (-4.3, 1.6, 0.0), yaw=45.0)
    J.face_expr(f0 + 32, eye='dizzy', mouth='scream', fx='stars')
    J.dizzy_wobble(f0 + 32, f1, spin_turns=2.5)

    d.sfx(f0 + 36, 'dizzy', -2)

    # SHOT 8 (1.6s): Boss Sister bursts out laughing floating above them!
    f0, f1 = d.add_shot(1.6, eye=(1.6, 2.8, 2.25), look=(0.0, 5.8, 2.65), fov=47, roll=6)
    S.place(f0, (0.0, 5.8, 1.8), yaw=0.0)
    S.face_expr(f0, eye='hearts', mouth='evil_grin', fx='none')
    S.villain_menace_laugh(f0, f1)
    d.sfx(f0 + 8, 'evil_laugh', -2)

    # SHOT 9 (1.7s): TEST #3 — MEGA UPGRADE!! JJ swaps in MEGA TNT BLOCK onto Slime Launcher!
    f0, f1 = d.add_shot(1.7, eye=(-0.8, -0.4, 1.35), look=(-3.2, 1.8, 1.35), fov=46, roll=-4)
    anim_hide(tnt, f0, False); anim_hide(tnt_mega, f0, True)
    J.place(f0, (-4.3, 1.8, 0.0), yaw=90.0)
    J.face_expr(f0, eye='stars', mouth='smug', fx='exclaim')
    J.react_pop(f0, f1, 'karate_chop', look_at=(-3.2, 1.8, 1.4))
    d.sfx(f0 + 12, 'random/pop', -2); d.sfx(f0 + 32, 'sparkle', -2)

    # SHOT 10 (1.7s): JJ counts down `3.. 2.. 1..` while Mikey trembles atop MEGA Launcher!
    eye10 = (-0.6, -0.8, 1.65)
    f0, f1 = d.add_shot(1.7, eye=eye10, look=(-3.2, 1.8, 1.95), fov=49, roll=-5)
    M.place(f0, (-3.2, 1.8, 2.15), yaw=155.0)
    M.face_expr(f0, eye='popout', mouth='scream', fx='sweat')
    M.panic_scream(f0, f1, arms_wide=False, flap_mouth=True)
    J.place(f0, (-4.4, 1.6, 0.0), yaw=85.0)
    J.face_expr(f0, eye='stars', mouth='happy_open', fx='none')
    J.cheer_dance(f0, f1)

    d.sfx(f0 + 16, 'note/bd', -2); d.sfx(f0 + 44, 'note/bd', -2); d.sfx(f0 + 72, 'random/fizz', -1)

    # SHOT 11 (2.0s): *KABOOM + BOING!!* MEGA TNT LAUNCHES MIKEY SKY-HIGH!!
    f0, f1 = d.add_shot(2.0, eye=(0.2, -1.5, 0.85), look=(-3.2, 1.8, 2.25), fov=56, roll=-6,
                        look_end=(-1.2, 4.5, 9.5), shake=0.32, shake_at=0.18, shake_dur=0.45)
    anim_hide(tnt_mega, f0 + 12, False)
    M.place(f0, (-3.2, 1.8, 2.15), yaw=155.0)
    M.jump_to(f0 + 8, f1, (-1.2, 5.2, 11.0), height=1.2, end_yaw=155.0, spin_z=360.0)
    d.sfx(f0 + 10, 'random/explode1', -1); d.sfx(f0 + 14, 'slime_bounce', -1); d.sfx(f0 + 24, 'slide_up', -1)

    # SHOT 12 (1.8s): HIGH IN THE SKY!! Mikey screams `HEEELP!!!` -> spots Crystal -> `stars` eyes!
    eye12 = (-2.8, 3.8, 10.6)
    f0, f1 = d.add_shot(1.8, eye=eye12, look=(-0.8, 6.2, 10.6), fov=52, roll=7,
                        eye_end=(-2.2, 5.4, 9.8), look_end=(-0.4, 7.2, 9.6))
    M.place(f0, (-0.8, 6.2, 10.8), yaw=-35.0)
    M.face_expr(f0, eye='popout', mouth='scream', fx='none')
    M.face_expr(f0 + 60, eye='stars', mouth='angry', fx='exclaim')
    M.jump_to(f0, f1, (-0.2, 7.6, 9.5), height=0.35, end_yaw=-15.0)

    d.sfx(f0 + 6, 'scream', -2); d.sfx(f0 + 60, 'sparkle', -1)

    # SHOT 13 (1.6s): Boss Sister below looks UP in sheer terror!
    f0, f1 = d.add_shot(1.6, eye=(1.2, 3.6, 2.2), look=(0.0, 5.8, 3.45), fov=49, roll=-6, punch=0.13, punch_at=0.25)
    S.place(f0, (0.0, 5.8, 1.8), yaw=0.0)
    S.face_expr(f0, eye='popout', mouth='scream', fx='exclaim')
    S.panic_scream(f0, f1, arms_wide=False, look_at=(0.0, 7.8, 9.5), flap_mouth=True)
    d.sfx(f0 + 8, 'gasp', -1); d.sfx(f0 + 20, 'note/bassattack', -2)

    # SHOT 14 (1.6s): JJ down on grass cheering Mikey on!
    f0, f1 = d.add_shot(1.6, eye=(-2.4, 0.2, 1.25), look=(-4.2, 1.6, 1.55), fov=47, roll=5)
    J.place(f0, (-4.2, 1.6, 0.0), yaw=125.0)
    J.face_expr(f0, eye='stars', mouth='happy_open', fx='none')
    J.cheer_dance(f0, f1)
    d.sfx(f0 + 12, 'sparkle', -3)

    # SHOT 15 (2.2s): HEROIC METEOR SKY-DIVE!! Mikey smashes straight through MEGA LOVE CRYSTAL (`SMASH!!`)!!
    eye15 = (-3.4, 4.4, 7.6)
    f0, f1 = d.add_shot(2.2, eye=eye15, look=(0.0, 8.3, 7.3), fov=51, roll=-6,
                        shake=0.32, shake_at=0.45, shake_dur=0.65)
    M.place(f0, (0.0, 8.3, 10.5), yaw=0.0)
    M.jump_to(f0, f0 + 36, (0.0, 8.3, 7.4), height=0.1, end_yaw=0.0)
    M.jump_to(f0 + 36, f1, (-1.4, 6.2, 5.2), height=0.4, end_yaw=0.0, spin_z=180.0)
    anim_hide(crystal, f0 + 32, False)
    anim_pop_in(flash_orb, f0 + 32, f0 + 48, loc=(0.0, 8.3, 7.3), scale=1.2)
    anim_hide(shard1, f0 + 32, True); anim_hide(shard2, f0 + 32, True)
    shard1.location = (0.0, 8.3, 7.3); shard1.keyframe_insert('location', frame=f0 + 32)
    shard1.location = (-3.6, 6.5, 2.0); shard1.keyframe_insert('location', frame=f1)
    shard2.location = (0.0, 8.3, 7.3); shard2.keyframe_insert('location', frame=f0 + 32)
    shard2.location = (3.8, 6.0, 2.2); shard2.keyframe_insert('location', frame=f1)

    d.sfx(f0 + 8, 'slide_down', -2); d.sfx(f0 + 30, 'clang', -1); d.sfx(f0 + 32, 'random/explode1', -1); d.sfx(f0 + 40, 'tada', -2)

    # SHOT 16 (2.0s): THE LOVE CURSE BREAKS!! Dark Sister transforms cleanly into sweet CURED JJ SISTER!
    eye16 = (0.0, 2.4, 1.75)
    f0, f1 = d.add_shot(2.0, eye=eye16, look=(0.0, 5.8, 1.85), fov=47, roll=0, fov_end=40)
    S.place(f0, (0.0, 5.8, 1.8), yaw=0.0)
    S.love_float_drift(f0, f0 + 44, target_pos=(0.0, 5.8, 0.2), end_yaw=0.0)
    S.park_offstage(f0 + 46, loc=(24.0, 24.0, 0.0))
    SC.place(f0 + 48, (0.0, 5.8, 0.0), yaw=0.0)
    SC.face_expr(f0 + 48, eye='dizzy', mouth='gasp_o', fx='stars')
    SC.dizzy_wobble(f0 + 48, f1, spin_turns=2.0)

    d.sfx(f0 + 12, 'heart_chime', -2); d.sfx(f0 + 44, 'tada', -1); d.sfx(f0 + 52, 'dizzy', -3)

    # SHOT 17 (1.8s): Cured JJ Sister blinks awake & cheers happily waving to JJ!
    f0, f1 = d.add_shot(1.8, eye=(0.4, 3.6, 1.55), look=(0.0, 5.8, 1.55), fov=42, roll=0)
    SC.place(f0, (0.0, 5.8, 0.0), yaw=0.0)
    SC.face_expr(f0, eye='normal', mouth='smile', fx='none')
    SC.idle_alive(f0, f0 + 36, look_at=(0.4, 3.6, 1.55))
    SC.face_expr(f0 + 40, eye='normal', mouth='happy_open', fx='none')
    SC.cheer_dance(f0 + 40, f1)
    d.sfx(f0 + 36, 'giggle', -3); d.sfx(f0 + 48, 'note/harp2', -3)

    # SHOT 18 (1.8s): Mikey drops from the sky & lands *BOING* onto Slime Block bouncing cleanly to grass!
    f0, f1 = d.add_shot(1.8, eye=(0.4, -0.4, 1.65), look=(-3.2, 1.8, 1.65), fov=49, roll=-5)
    J.place(f0, (-4.4, 2.4, 0.0), yaw=110.0)
    J.cheer_dance(f0, f1)
    M.place(f0, (-3.2, 1.8, 6.2), yaw=135.0)
    M.face_expr(f0, eye='stars', mouth='happy_open', fx='none')
    M.jump_to(f0, f0 + 44, (-3.2, 1.8, 1.15), height=0.2, end_yaw=135.0)
    M.jump_to(f0 + 44, f1, (-0.8, 2.0, 0.0), height=1.5, end_yaw=135.0)
    d.sfx(f0 + 42, 'slime_bounce', -1); d.sfx(f0 + 72, 'tada', -3)

    # SHOT 19 (1.8s): JJ sprints up to his cured sister — joyful reunion cheer!
    f0, f1 = d.add_shot(1.8, eye=(2.4, 3.2, 1.48), look=(0.0, 5.4, 1.48), fov=46, roll=0)
    J.place(f0, (-3.6, 2.6, 0.0), yaw=145.0)
    J.face_expr(f0, eye='stars', mouth='happy_open', fx='none')
    J.walk_path(f0, f0 + 52, [(-1.0, 5.2, 0.0)], style='run', end_yaw=110.0)
    J.cheer_dance(f0 + 54, f1)
    SC.place(f0, (0.0, 5.8, 0.0), yaw=-45.0)
    SC.cheer_dance(f0, f1)
    d.sfx(f0 + 48, 'heart_chime', -3); d.sfx(f0 + 60, 'giggle', -3)

    # SHOT 20 (2.0s): Heartwarming group cheer in the sunlit courtyard — ready to unlock Escape Gate!
    f0, f1 = d.add_shot(2.0, eye=(0.0, -0.4, 1.55), look=(0.0, 4.6, 1.48), fov=49, roll=0)
    J.place(f0, (-1.1, 4.6, 0.0), yaw=0.0); J.cheer_dance(f0, f1)
    M.place(f0, (1.1, 2.2, 0.0), yaw=180.0)
    M.walk_path(f0, f0 + 48, [(1.1, 4.6, 0.0)], style='run', end_yaw=0.0)
    M.cheer_dance(f0 + 50, f1)
    SC.place(f0, (0.0, 5.2, 0.0), yaw=0.0); SC.cheer_dance(f0, f1)
    d.sfx(f0 + 52, 'tada', -2)

    music = [
        (0.0, 24.0, 'Run Amok', -9.0),
        (24.0, 38.0, 'Life of Riley', -8.5),
    ]
    return save_and_render_act('act8', d, music, width=width, height=height, samples=samples, render_video=render_video, stage=stage)


if __name__ == '__main__':
    w = int(os.environ.get('ACT_W', '1280'))
    h = int(os.environ.get('ACT_H', '720'))
    s = int(os.environ.get('ACT_SAMPLES', '6'))
    rv = os.environ.get('ACT_RENDER', '1') != '0'
    build_act8(width=w, height=h, samples=s, render_video=rv)
