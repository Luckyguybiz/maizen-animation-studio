"""Act 6 (~44s, 25 Ligabka Blender shots): ESCAPE #5 — UNDERGROUND VOLCANIC LAVA CAVERN, HIGH-SPEED MINECART CHASE & TNT BLAST!
Rebuilt 100% on AI-Native Collision Stage (`stage.py`) + Living Cartoon Motion Engine (`motion.py`).
"""
import math
import os
import sys
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load_engine, build_lava_minecart_cavern, save_and_render_act

be = load_engine()
from blender_engine.render_setup import reset_scene, MaterialLibrary
from blender_engine.world import make_comic_text, make_heart_3d
from blender_engine.rig import spawn_jj, spawn_mikey, spawn_love_sister
from blender_engine.anim import Director, anim_hide, anim_pop_in
from blender_engine.motion import ActorMotion


def build_act6(width=1280, height=720, samples=6, render_video=True):
    scene = reset_scene(fps=60, width=width, height=height, samples=samples, motion_blur=False)
    mats = MaterialLibrary('ligabka-clean')
    props = build_lava_minecart_cavern(mats)
    stage = props['stage']

    jj = spawn_jj(mats, 'JJ')
    mikey = spawn_mikey(mats, 'Mikey')
    sister = spawn_love_sister(mats, 'LoveSister', police=False, cured=False)
    for ac in (jj, mikey, sister):
        stage.register_actor(ac, radius=0.31, height=1.90)
    # JJ & Mikey intentionally ride side-by-side inside the SAME HeroCart!
    stage.exempt_pair(jj, mikey, 1, 19999)

    cart_h = props['cart_hero']
    cart_s = props['cart_sis']
    tnt = props['tnt']
    boom = props['boom']

    # Parent JJ & Mikey cleanly inside HeroCart, Sister inside SisterCart — local ActorMotion gives full living rollercoaster animation!
    jj.arm.parent = cart_h
    mikey.arm.parent = cart_h
    sister.arm.parent = cart_s

    d = Director(scene, fps=60)
    J = ActorMotion(jj, None, d, fps=60)
    M = ActorMotion(mikey, None, d, fps=60)
    S = ActorMotion(sister, None, d, fps=60)

    J.place(1, (-0.22, 0.22, 0.24), yaw=180.0, hold_before=False)
    M.place(1, (0.22, -0.22, 0.24), yaw=180.0, hold_before=False)
    S.place(1, (0.0, 0.0, 0.26), yaw=180.0, hold_before=False)

    h_proj = make_heart_3d(mats, loc=(0, 0, 1.5), scale=0.72, color=(1.0, 0.04, 0.42), emission=2.8, name='CartHeart')
    txt_hot = make_comic_text(mats, 'LAVA!!', (0.0, 2.5, 2.2), size=0.50, color=(1.0, 0.42, 0.08), name='TxtLava6')
    txt_duck = make_comic_text(mats, 'DUCK!!', (0.0, 7.6, 2.4), size=0.50, color=(1.0, 0.92, 0.15), name='TxtDuck6')
    txt_bonk = make_comic_text(mats, 'BONK!!', (0.0, 8.2, 2.5), size=0.52, color=(1.0, 0.30, 0.48), name='TxtBonk6')
    txt_jump = make_comic_text(mats, 'JUMP!!', (0.0, 21.5, 2.8), size=0.54, color=(1.0, 0.92, 0.15), name='TxtJump')
    txt_boom = make_comic_text(mats, 'BOOM!!', (0.0, 15.5, 2.9), size=0.58, color=(1.0, 0.35, 0.08), name='TxtBoom6')
    for o in (tnt, boom, h_proj, txt_hot, txt_duck, txt_bonk, txt_jump, txt_boom):
        anim_hide(o, 1, False)

    def move_cart(cart, f0, f1, y0, y1, z0=0.08, z1=0.08, pitch=0.0, x0=0.0, x1=0.0):
        cart.location = (x0, y0, z0); cart.rotation_euler = (math.radians(pitch), 0, 0)
        cart.keyframe_insert('location', frame=f0); cart.keyframe_insert('rotation_euler', frame=f0)
        cart.location = (x1, y1, z1); cart.rotation_euler = (math.radians(pitch), 0, 0)
        cart.keyframe_insert('location', frame=f1); cart.keyframe_insert('rotation_euler', frame=f1)

    # SHOT 1 (1.8s): Dramatic reveal of Volcanic Lava Cavern as HeroCart drops onto iron rails!
    eye1 = (-3.4, 5.5, 2.2)
    f0, f1 = d.add_shot(1.8, eye=eye1, look=(0.0, 0.0, 0.8), fov=52, roll=-5,
                        shake=0.23, shake_at=0.25, shake_dur=0.28)
    cart_h.location = (0.0, -1.5, 3.8); cart_h.keyframe_insert('location', frame=f0)
    cart_h.location = (0.0, 0.0, 0.08); cart_h.keyframe_insert('location', frame=f0 + 24)
    cart_h.location = (0.0, 2.0, 0.08); cart_h.keyframe_insert('location', frame=f1)
    cart_s.location = (0.0, -5.8, 0.08); cart_s.keyframe_insert('location', frame=f0)
    J.face_expr(f0, eye='panic_blue', mouth='scream', fx='sweat')
    J.panic_scream(f0, f1, arms_wide=True, flap_mouth=True)
    M.face_expr(f0, eye='stars', mouth='tongue_silly', fx='none')
    M.cheer_dance(f0, f1)

    d.sfx(f0 + 20, 'clang', -1); d.sfx(f0 + 28, 'minecart_roll', -3); d.sfx(f0 + 48, 'lava_bubble', -4)

    # SHOT 2 (1.6s): Low fiery look across the glowing volcanic lava lake bubbling under the cobble bridge!
    f0, f1 = d.add_shot(1.6, eye=(4.2, 4.5, 0.45), look=(0.0, 1.5, 0.35), fov=54, roll=6,
                        eye_end=(4.2, 7.2, 0.65))
    move_cart(cart_h, f0, f1, 2.0, 4.0)
    d.sfx(f0 + 8, 'lava_bubble', -2); d.sfx(f0 + 32, 'minecart_roll', -3)

    # SHOT 3 (1.6s): Front-on rollercoaster reaction — Mikey cheers wildly while JJ clings in terror!
    f0, f1 = d.add_shot(1.6, eye=(0.0, 8.2, 1.75), look=(0.0, 4.4, 1.45), fov=49, roll=-5,
                        eye_end=(0.0, 9.8, 1.75), look_end=(0.0, 6.0, 1.45))
    move_cart(cart_h, f0, f1, 4.0, 5.8)
    J.face_expr(f0, eye='panic_blue', mouth='scream', fx='sweat')
    J.panic_scream(f0, f1, arms_wide=False, flap_mouth=True)
    M.face_expr(f0, eye='stars', mouth='happy_open', fx='none')
    M.cheer_dance(f0, f1)
    d.sfx(f0 + 8, 'giggle', -3); d.sfx(f0 + 28, 'scream', -3)

    # SHOT 4 (1.7s): Tight low tracking shot behind HeroCart — PINK LOVE MINECART ROARS UP BEHIND THEM!!
    f0, f1 = d.add_shot(1.7, eye=(2.0, 6.2, 1.35), look=(0.0, 0.5, 1.25), fov=51, roll=5,
                        eye_end=(2.0, 8.8, 1.35), look_end=(0.0, 3.5, 1.25))
    move_cart(cart_h, f0, f1, 5.8, 7.0)
    move_cart(cart_s, f0, f1, -2.5, 2.5)
    S.face_expr(f0, eye='hearts', mouth='evil_grin', fx='none')
    S.villain_menace_laugh(f0, f1)
    d.sfx(f0 + 8, 'evil_laugh', -2); d.sfx(f0 + 20, 'minecart_roll', -3)

    # SHOT 5 (1.5s): JJ whips around spotting Pink Love Minecart -> POP-OUT BLOODSHOT EYES!!
    f0, f1 = d.add_shot(1.5, eye=(-2.4, 8.2, 1.65), look=(0.0, 6.4, 1.48), fov=47, roll=-6, punch=0.12, punch_at=0.25)
    move_cart(cart_h, f0, f1, 6.2, 6.8)
    J.place(f0, (-0.22, 0.22, 0.24), yaw=0.0)
    J.face_expr(f0, eye='popout', mouth='scream', fx='exclaim')
    J.panic_scream(f0, f1, arms_wide=True, flap_mouth=True)
    d.sfx(f0 + 8, 'eye_pop', -1); d.sfx(f0 + 24, 'alarm', -3)

    # SHOT 6 (1.8s): LOW STALACTITE #1 AHEAD (`y=8.0`)! JJ & Mikey DUCK FLAT (`DUCK!!`)!
    eye6 = (-2.6, 10.6, 1.45)
    f0, f1 = d.add_shot(1.8, eye=eye6, look=(0.0, 8.0, 1.55), fov=51, roll=-5, eye_end=(-2.6, 13.4, 1.45), look_end=(0.0, 10.8, 1.55))
    move_cart(cart_h, f0, f1, 6.4, 11.2)
    move_cart(cart_s, f0, f1, 2.5, 6.8)
    J.place(f0, (-0.22, 0.22, 0.24), yaw=180.0)
    J.face_expr(f0, eye='squint', mouth='scream', fx='sweat')
    J.react_pop(f0, f1, 'cower')
    M.face_expr(f0, eye='squint', mouth='scream', fx='none')
    M.react_pop(f0, f1, 'cower')

    d.sfx(f0 + 24, 'whoosh', -2); d.sfx(f0 + 52, 'minecart_roll', -4)

    # SHOT 7 (1.6s): Sister forgets to duck -> *BONK!!* Hits Stalactite #1 with 3 spinning golden stars!
    eye7 = (2.4, 10.2, 1.65)
    f0, f1 = d.add_shot(1.6, eye=eye7, look=(0.0, 8.0, 1.75), fov=47, roll=5, eye_end=(2.4, 12.2, 1.65), look_end=(0.0, 9.8, 1.75),
                        shake=0.20, shake_at=0.35, shake_dur=0.25)
    move_cart(cart_s, f0, f1, 6.6, 9.8)
    S.face_expr(f0 + 24, eye='dizzy', mouth='scream', fx='stars')
    S.dizzy_wobble(f0 + 24, f1, spin_turns=2.5)

    d.sfx(f0 + 24, 'bonk', -1); d.sfx(f0 + 30, 'dizzy', -2)

    # SHOT 8 (1.7s): Mikey looks back laughing & cheering mocking dizzy Sister!
    f0, f1 = d.add_shot(1.7, eye=(1.8, 12.6, 1.55), look=(0.0, 11.4, 1.52), fov=46, roll=-4, eye_end=(1.8, 13.8, 1.55), look_end=(0.0, 12.4, 1.52))
    move_cart(cart_h, f0, f1, 11.0, 12.2)
    M.place(f0, (0.22, -0.22, 0.24), yaw=0.0)
    M.face_expr(f0, eye='stars', mouth='tongue_silly', fx='none')
    M.cheer_dance(f0, f1)
    d.sfx(f0 + 12, 'giggle', -2)

    # SHOT 9 (1.7s): Sister shakes off dizzy stars FURIOUSLY & launches a homing Pink Heart down the rail!
    f0, f1 = d.add_shot(1.7, eye=(-2.4, 12.0, 1.55), look=(0.0, 9.8, 1.55), fov=49, roll=5, eye_end=(-2.4, 13.8, 1.55), look_end=(0.0, 11.4, 1.55),
                        shake=0.14, shake_at=0.35, shake_dur=0.25)
    move_cart(cart_h, f0, f1, 13.0, 14.5)
    move_cart(cart_s, f0, f1, 9.6, 11.4)
    S.face_expr(f0 + 12, eye='red_glow', mouth='angry', fx='anger')
    S.cast_love_magic(f0 + 12, f1, target_pos=(0.0, 14.5, 1.55), beam_obj=h_proj)

    # SHOT 10 (1.7s): JJ & Mikey duck cleanly as the Glowing Pink Heart whizzes 1 inch over their heads!
    f0, f1 = d.add_shot(1.7, eye=(2.4, 14.2, 1.48), look=(0.0, 13.0, 1.52), fov=49, roll=-5, eye_end=(2.4, 15.8, 1.48), look_end=(0.0, 14.4, 1.52))
    move_cart(cart_h, f0, f1, 12.2, 13.8)
    M.place(f0, (0.22, -0.22, 0.24), yaw=180.0)
    J.face_expr(f0, eye='squint', mouth='scream', fx='sweat')
    J.react_pop(f0, f1, 'cower')
    M.react_pop(f0, f1, 'cower')
    anim_hide(h_proj, f0, True)
    h_proj.location = (0.0, 11.6, 1.85); h_proj.keyframe_insert('location', frame=f0)
    h_proj.location = (0.0, 17.5, 1.85); h_proj.keyframe_insert('location', frame=f1)
    anim_hide(h_proj, f1, False)
    d.sfx(f0 + 24, 'whoosh', -1); d.sfx(f0 + 44, 'heart_chime', -3)

    # SHOT 11 (1.7s): STALACTITE #2 (`y=18.0`)! HeroCart zips under while Sister ducks in Pink Cart!
    f0, f1 = d.add_shot(1.7, eye=(-2.8, 19.6, 1.55), look=(0.0, 17.5, 1.55), fov=51, roll=5, eye_end=(-2.8, 21.6, 1.55), look_end=(0.0, 19.2, 1.55))
    move_cart(cart_h, f0, f1, 13.8, 16.5)
    move_cart(cart_s, f0, f1, 11.6, 14.0)
    S.react_pop(f0 + 16, f1, 'cower')
    d.sfx(f0 + 16, 'minecart_roll', -3); d.sfx(f0 + 44, 'whoosh', -3)

    # SHOT 12 (1.7s): Front-on rollercoaster panic — JJ & Mikey spot BROKEN LAVA BRIDGE GAP (`y=20..24`)!!
    f0, f1 = d.add_shot(1.7, eye=(0.0, 19.2, 1.65), look=(0.0, 16.2, 1.45), fov=54, roll=-6,
                        eye_end=(0.0, 20.5, 1.65), look_end=(0.0, 17.6, 1.45), shake=0.12, shake_at=0.1, shake_dur=1.4)
    move_cart(cart_h, f0, f1, 16.0, 17.6)
    J.face_expr(f0, eye='popout', mouth='scream', fx='exclaim')
    J.panic_scream(f0, f1, arms_wide=True, flap_mouth=True)
    M.face_expr(f0, eye='popout', mouth='scream', fx='exclaim')
    M.panic_scream(f0, f1, arms_wide=False, flap_mouth=True)
    d.sfx(f0 + 4, 'eye_pop', -1); d.sfx(f0 + 12, 'scream', -2)

    # SHOT 13 (1.6s): Dramatic low-angle look at FIERY BROKEN BRIDGE GAP over bubbling orange lava!
    f0, f1 = d.add_shot(1.6, eye=(-3.6, 22.0, 0.85), look=(0.0, 21.8, -0.35), fov=54, roll=5)
    d.sfx(f0 + 8, 'lava_bubble', -2); d.sfx(f0 + 28, 'note/bassattack', -3)

    # SHOT 14 (1.8s): Mikey pulls out TNT BLOCK with HUGE STAR EYES and drops it right behind their cart!!
    f0, f1 = d.add_shot(1.8, eye=(2.6, 16.0, 1.45), look=(0.0, 17.2, 1.15), fov=47, roll=-4, eye_end=(2.6, 18.2, 1.45), look_end=(0.0, 19.2, 1.15))
    move_cart(cart_h, f0, f1, 17.4, 19.4)
    move_cart(cart_s, f0, f1, 12.2, 14.6)
    M.face_expr(f0, eye='stars', mouth='tongue_silly', fx='none')
    M.cheer_dance(f0, f1)
    anim_hide(tnt, f0 + 28, True)
    tnt.location = (0.0, 17.2, 0.95); tnt.keyframe_insert('location', frame=f0 + 28)
    tnt.location = (0.0, 15.6, 0.08); tnt.keyframe_insert('location', frame=f0 + 52)
    d.sfx(f0 + 28, 'random/pop', -2); d.sfx(f0 + 48, 'random/fizz', -1)

    # SHOT 15 (1.5s): Tight close-up on hissing TNT block as Pink Cart rockets straight toward it!
    f0, f1 = d.add_shot(1.5, eye=(-2.2, 16.5, 0.95), look=(0.0, 15.6, 0.65), fov=47, roll=5, fov_end=38)
    move_cart(cart_s, f0, f1, 13.8, 15.1)
    S.face_expr(f0, eye='popout', mouth='scream', fx='exclaim')
    S.panic_scream(f0, f1, arms_wide=False, flap_mouth=True)
    d.sfx(f0 + 8, 'random/fizz', -1); d.sfx(f0 + 36, 'gasp', -2)

    # SHOT 16 (2.2s): EPIC SLOW-MO LAVA BRIDGE JUMP!! HeroCart launches cleanly over fiery chasm (`JUMP!!`)!
    eye16 = (-4.8, 22.0, 1.85)
    f0, f1 = d.add_shot(2.2, eye=eye16, look=(0.0, 20.5, 1.65), fov=52, roll=-5, eye_end=(-4.8, 24.4, 1.85), look_end=(0.0, 24.4, 1.65),
                        shake=0.18, shake_at=0.82, shake_dur=0.28)
    cart_h.location = (0.0, 19.4, 0.08); cart_h.rotation_euler = (0.28, 0, 0)
    cart_h.keyframe_insert('location', frame=f0); cart_h.keyframe_insert('rotation_euler', frame=f0)
    cart_h.location = (0.0, 22.0, 2.25); cart_h.rotation_euler = (0.0, 0, 0)
    cart_h.keyframe_insert('location', frame=f0 + 60); cart_h.keyframe_insert('rotation_euler', frame=f0 + 60)
    cart_h.location = (0.0, 25.0, 0.08); cart_h.rotation_euler = (-0.18, 0, 0)
    cart_h.keyframe_insert('location', frame=f1); cart_h.keyframe_insert('rotation_euler', frame=f1)
    J.panic_scream(f0, f1, arms_wide=True, flap_mouth=True)
    M.cheer_dance(f0, f1)

    d.sfx(f0 + 8, 'slide_up', -2); d.sfx(f0 + 100, 'clang', -1); d.sfx(f0 + 108, 'tada', -4)

    # SHOT 17 (1.6s): MID-AIR VICTORY CHEER — JJ & Mikey celebrate after clearing the lava gap!
    f0, f1 = d.add_shot(1.6, eye=(2.4, 26.8, 1.55), look=(0.0, 25.6, 1.45), fov=47, roll=4, eye_end=(2.4, 28.4, 1.55), look_end=(0.0, 27.0, 1.45))
    move_cart(cart_h, f0, f1, 25.0, 26.6)
    J.face_expr(f0, eye='stars', mouth='happy_open', fx='none'); J.cheer_dance(f0, f1)
    M.face_expr(f0, eye='stars', mouth='happy_open', fx='none'); M.cheer_dance(f0, f1)
    d.sfx(f0 + 12, 'giggle', -3); d.sfx(f0 + 36, 'tada', -3)

    # SHOT 18 (1.9s): *BOOM!!* Sister hits TNT BLOCK -> HUGE EXPLOSION sends Pink Cart onto Slime Pad!!
    eye18 = (3.8, 18.8, 1.65)
    f0, f1 = d.add_shot(1.9, eye=eye18, look=(0.0, 15.6, 1.35), fov=54, roll=6,
                        shake=0.32, shake_at=0.32, shake_dur=0.55)
    move_cart(cart_s, f0, f0 + 36, 14.5, 15.6)
    cart_s.location = (0.0, 15.6, 0.08); cart_s.keyframe_insert('location', frame=f0 + 36)
    cart_s.location = (3.2, 16.0, 2.85); cart_s.rotation_euler = (0.5, 0.4, 1.4)
    cart_s.keyframe_insert('location', frame=f0 + 80); cart_s.keyframe_insert('rotation_euler', frame=f0 + 80)
    cart_s.location = (3.2, 16.0, 0.95); cart_s.rotation_euler = (0.0, 0.0, 0.0)
    cart_s.keyframe_insert('location', frame=f1); cart_s.keyframe_insert('rotation_euler', frame=f1)
    anim_hide(tnt, f0 + 36, False)
    anim_pop_in(boom, f0 + 36, f0 + 72, loc=(0.0, 15.6, 1.45), scale=1.25)

    S.face_expr(f0 + 32, eye='popout', mouth='scream', fx='stars')
    S.panic_scream(f0 + 32, f1, arms_wide=True, flap_mouth=True)
    d.sfx(f0 + 34, 'random/explode1', -1); d.sfx(f0 + 40, 'note/bassattack', -1); d.sfx(f0 + 88, 'slime_bounce', -2)

    # SHOT 19 (1.7s): *BOING!!* Sister's Pink Cart bounces off Slime Pad straight OVER lava gap!!
    f0, f1 = d.add_shot(1.7, eye=(-3.6, 20.5, 3.25), look=(1.5, 17.5, 2.55), fov=52, roll=-5, eye_end=(-3.6, 25.2, 2.85), look_end=(0.2, 24.5, 1.85))
    move_cart(cart_h, f0, f1, 27.6, 29.0)
    cart_s.location = (3.2, 16.0, 0.95); cart_s.rotation_euler = (0.2, 0.0, 0.0)
    cart_s.keyframe_insert('location', frame=f0); cart_s.keyframe_insert('rotation_euler', frame=f0)
    cart_s.location = (1.6, 21.0, 4.15); cart_s.keyframe_insert('location', frame=f0 + 48)
    cart_s.location = (0.0, 26.0, 0.08); cart_s.rotation_euler = (0.0, 0.0, 0.0)
    cart_s.keyframe_insert('location', frame=f1); cart_s.keyframe_insert('rotation_euler', frame=f1)
    S.face_expr(f0, eye='red_glow', mouth='angry', fx='anger')
    S.villain_menace_laugh(f0, f1)
    d.sfx(f0 + 8, 'slime_bounce', -1); d.sfx(f0 + 48, 'slide_up', -2); d.sfx(f1 - 8, 'clang', -1)

    # SHOT 20 (1.6s): STALACTITE #3 (`y=29.0`)! JJ & Mikey duck cleanly in time!
    f0, f1 = d.add_shot(1.6, eye=(-2.6, 31.4, 1.55), look=(0.0, 29.0, 1.55), fov=49, roll=5, eye_end=(-2.6, 34.4, 1.55), look_end=(0.0, 32.0, 1.55))
    move_cart(cart_h, f0, f1, 28.8, 33.4)
    J.face_expr(f0 + 12, eye='squint', mouth='scream', fx='sweat'); J.react_pop(f0 + 12, f1, 'cower')
    M.face_expr(f0 + 12, eye='squint', mouth='tongue_silly', fx='none'); M.react_pop(f0 + 12, f1, 'cower')
    d.sfx(f0 + 28, 'whoosh', -2)

    # SHOT 21 (1.6s): Sister hits Stalactite #3 TOO -> *BONK!!*
    f0, f1 = d.add_shot(1.6, eye=(2.4, 31.2, 1.65), look=(0.0, 29.0, 1.75), fov=47, roll=-6,
                        shake=0.23, shake_at=0.35, shake_dur=0.25)
    move_cart(cart_h, f0, f1, 33.4, 34.5)
    move_cart(cart_s, f0, f1, 26.8, 30.8)
    S.face_expr(f0 + 24, eye='dizzy', mouth='scream', fx='stars')
    S.dizzy_wobble(f0 + 24, f1, spin_turns=2.5)
    d.sfx(f0 + 24, 'bonk', -1); d.sfx(f0 + 32, 'dizzy', -2)

    # SHOT 22 (1.8s): DAYLIGHT AHEAD!! Wide front view of the blinding white daylight exit at `y=41.5`!
    f0, f1 = d.add_shot(1.8, eye=(-2.2, 32.8, 2.15), look=(0.0, 41.3, 1.65), fov=52, roll=0,
                        eye_end=(-2.0, 36.2, 1.95))
    move_cart(cart_h, f0, f1, 34.4, 37.6)
    J.face_expr(f0, eye='stars', mouth='happy_open', fx='none'); J.cheer_dance(f0, f1)
    M.face_expr(f0, eye='stars', mouth='happy_open', fx='none'); M.cheer_dance(f0, f1)
    d.sfx(f0 + 8, 'tada', -3); d.sfx(f0 + 36, 'minecart_roll', -3)

    # SHOT 23 (1.7s): Final speed-push! Mikey flaps arms excitedly!
    f0, f1 = d.add_shot(1.7, eye=(2.0, 37.8, 1.48), look=(0.0, 36.0, 1.42), fov=46, roll=-5, eye_end=(2.0, 39.6, 1.48), look_end=(0.0, 37.8, 1.42))
    move_cart(cart_h, f0, f1, 35.8, 37.8)
    M.face_expr(f0, eye='stars', mouth='tongue_silly', fx='none')
    M.star_amazed_bounce(f0, f1)
    d.sfx(f0 + 12, 'giggle', -3); d.sfx(f0 + 40, 'whoosh', -3)

    # SHOT 24 (1.9s): HEROES ROCKET UP THE FINAL RAIL STRAIGHT INTO BLINDING DAYLIGHT EXIT!!
    f0, f1 = d.add_shot(1.9, eye=(-2.6, 36.4, 1.55), look=(0.0, 39.0, 1.55), fov=52, roll=-4, eye_end=(-2.6, 39.2, 1.55), look_end=(0.0, 41.6, 1.55))
    stage.exempt_actor(jj, f0, f1, 'wall')
    stage.exempt_actor(mikey, f0, f1, 'wall')
    move_cart(cart_h, f0, f1, 37.6, 42.4)
    J.cheer_dance(f0, f1); M.cheer_dance(f0, f1)
    d.sfx(f0 + 8, 'minecart_roll', -3); d.sfx(f0 + 68, 'random/explode1', -2); d.sfx(f0 + 76, 'tada', -2)

    # SHOT 25 (1.7s): High cavern shot — Furious Sister rockets in her Pink Cart right after them into daylight!!
    f0, f1 = d.add_shot(1.7, eye=(3.2, 33.5, 3.25), look=(0.0, 36.0, 1.65), fov=52, roll=5, eye_end=(3.2, 38.0, 2.85), look_end=(0.0, 41.2, 1.65))
    stage.exempt_actor(sister, f0, f1, 'wall')
    # HeroCart already zoomed out into daylight beyond y=50!
    move_cart(cart_h, f0, f1, 50.0, 56.0)
    move_cart(cart_s, f0, f1, 32.0, 42.2)
    S.face_expr(f0, eye='red_glow', mouth='evil_grin', fx='none')
    S.cast_love_magic(f0, f1, target_pos=(0.0, 42.0, 1.6), beam_obj=None)
    d.sfx(f0 + 40, 'evil_laugh', -2)

    music = [
        (0.0, 46.0, 'Run Amok', -9.0),
    ]
    return save_and_render_act('act6', d, music, width=width, height=height, samples=samples, render_video=render_video, stage=stage)


if __name__ == '__main__':
    w = int(os.environ.get('ACT_W', '1280'))
    h = int(os.environ.get('ACT_H', '720'))
    s = int(os.environ.get('ACT_SAMPLES', '6'))
    rv = os.environ.get('ACT_RENDER', '1') != '0'
    build_act6(width=w, height=h, samples=s, render_video=rv)
