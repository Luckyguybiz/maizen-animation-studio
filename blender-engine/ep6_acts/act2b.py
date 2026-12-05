"""Act 2B (~56s, 33 Ligabka Blender shots): PRISON CAFETERIA — GIANT CAKE HIDE-AND-SEEK, WOLF WARDEN FOOD FIGHT & TRAY SURFING!
Rebuilt 100% on AI-Native Collision Stage (`stage.py`) + Living Cartoon Motion Engine (`motion.py`).
"""
import math
import os
import sys
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load_engine, build_prison_cafeteria, save_and_render_act

be = load_engine()
from blender_engine.render_setup import reset_scene, MaterialLibrary
from blender_engine.world import make_comic_text
from blender_engine.rig import spawn_jj, spawn_mikey, spawn_wolf_warden, spawn_love_sister
from blender_engine.anim import Director, anim_hide, anim_pop_in
from blender_engine.motion import ActorMotion


def build_act2b(width=1280, height=720, samples=6, render_video=True):
    scene = reset_scene(fps=60, width=width, height=height, samples=samples, motion_blur=False)
    mats = MaterialLibrary('ligabka-clean')
    props = build_prison_cafeteria(mats)
    stage = props['stage']

    jj = spawn_jj(mats, 'JJ')
    mikey = spawn_mikey(mats, 'Mikey')
    wolf = spawn_wolf_warden(mats, 'WolfWarden', scale=1.22)
    sister = spawn_love_sister(mats, 'LoveSister', police=True, cured=False)
    for ac in (jj, mikey, wolf, sister):
        stage.register_actor(ac, radius=0.31, height=1.90)

    d = Director(scene, fps=60)
    J = ActorMotion(jj, stage, d, fps=60)
    M = ActorMotion(mikey, stage, d, fps=60)
    W = ActorMotion(wolf, stage, d, fps=60)
    S = ActorMotion(sister, stage, d, fps=60)

    J.place(1, (-6.4, -0.3, 0.85), yaw=90.0, hold_before=False)
    M.place(1, (-6.4, 0.4, 0.85), yaw=90.0, hold_before=False)
    W.park_offstage(1, loc=(18.0, 0.0, 0.0))
    S.park_offstage(1, loc=(-18.0, 0.0, 0.0))

    hide_cake = props['hide_cake']
    hide_splat = props['hide_splat']
    pie1, pie2, pie3 = props['pie1'], props['pie2'], props['pie3']
    cookie1 = props['cookie1']
    tray_jj, tray_mk = props['tray_jj'], props['tray_mk']
    splat_w = props['splat_w']
    door = props['door']

    txt_yum = make_comic_text(mats, 'CAKE!!', (0.0, 4.6, 2.7), size=0.48, color=(1.0, 0.92, 0.16), name='TxtCafYum')
    txt_splat = make_comic_text(mats, 'SPLAT!!', (-0.4, 1.4, 2.4), size=0.52, color=(1.0, 0.25, 0.45), name='TxtCafSplat')
    txt_fight = make_comic_text(mats, 'FOOD FIGHT!!', (0.0, 3.8, 2.5), size=0.46, color=(1.0, 0.85, 0.12), name='TxtFoodFight')
    txt_bonk = make_comic_text(mats, 'BONK!!', (2.2, 0.2, 2.3), size=0.50, color=(1.0, 0.38, 0.12), name='TxtCafBonk')
    txt_surf = make_comic_text(mats, 'WOOHOO!!', (1.2, 0.2, 2.2), size=0.50, color=(0.30, 0.96, 1.0), name='TxtCafSurf')

    for o in (hide_splat, splat_w, txt_yum, txt_splat, txt_fight, txt_bonk, txt_surf):
        anim_hide(o, 1, False)

    # SHOT 1 (1.7s): JJ & Mikey tumble out of the West Vent Grate onto the glossy Prison Cafeteria floor!
    f0, f1 = d.add_shot(1.7, eye=(-3.4, -2.2, 1.25), look=(-6.2, 0.0, 0.95), fov=51, roll=-5,
                        shake=0.17, shake_at=0.45, shake_dur=0.22)
    stage.exempt_actor(jj, f0, f1, 'wall')
    stage.exempt_actor(mikey, f0, f1, 'wall')
    J.face_expr(f0, eye='normal', mouth='gasp_o', fx='none')
    J.jump_to(f0, f0 + 44, (-5.2, -0.4, 0.0), height=0.55, end_yaw=90.0)
    J.idle_alive(f0 + 46, f1)
    M.face_expr(f0, eye='dizzy', mouth='tongue_silly', fx='stars')
    M.jump_to(f0 + 20, f0 + 68, (-4.4, 0.6, 0.0), height=0.65, end_yaw=90.0, spin_z=180.0)
    M.dizzy_wobble(f0 + 70, f1, spin_turns=1.0)
    d.sfx(f0 + 12, 'clang', -3); d.sfx(f0 + 40, 'damage/fallsmall', -2); d.sfx(f0 + 64, 'boing', -3)

    # SHOT 2 (1.9s): GRAND CAFETERIA REVEAL — gleaming quartz floor, dining tables, lava windows & GIANT CAKE TOWER!
    f0, f1 = d.add_shot(1.9, eye=(0.0, -4.6, 2.15), look=(0.0, 5.2, 1.65), fov=52, roll=0,
                        eye_end=(0.0, -2.5, 1.95))

    d.sfx(f0 + 12, 'tada', -3); d.sfx(f0 + 36, 'sparkle', -2)

    # SHOT 3 (1.6s): HUGE YELLOW STAR EYES EXPLODE ON MIKEY bouncing excitedly over the Cake Tower!
    f0, f1 = d.add_shot(1.6, eye=(-2.6, 1.6, 1.55), look=(-4.4, 0.6, 1.55), fov=49, roll=-5, fov_end=38)
    M.place(f0, (-4.4, 0.6, 0.0), yaw=125.0)
    M.face_expr(f0, eye='stars', mouth='tongue_silly', fx='none')
    M.star_amazed_bounce(f0, f1, look_at=(0.0, 5.4, 1.7))
    J.place(f0, (-5.4, -0.4, 0.0), yaw=110.0)
    J.face_expr(f0, eye='panic_blue', mouth='scream', fx='sweat')
    J.panic_scream(f0, f1, arms_wide=False, flap_mouth=True)
    d.sfx(f0 + 8, 'eye_pop', -1); d.sfx(f0 + 24, 'giggle', -3)

    # SHOT 4 (1.7s): Mikey bolts straight across the shiny cafeteria toward the Mega Cake while JJ chases!
    f0, f1 = d.add_shot(1.7, eye=(2.5, -1.8, 1.35), look=(-1.8, 1.2, 1.15), fov=51, roll=4)
    M.place(f0, (-4.2, 0.6, 0.0), yaw=110.0)
    M.walk_path(f0, f1, [(-1.6, 1.3, 0.0)], style='run', end_yaw=110.0)
    J.place(f0, (-5.2, -0.4, 0.0), yaw=110.0)
    J.walk_path(f0 + 12, f1, [(-2.6, 0.7, 0.0)], style='run', end_yaw=110.0)
    d.sfx(f0 + 8, 'whoosh', -3)

    # SHOT 5 (1.8s): *SLAM!!* THE RED-HOODIE WOLF WARDEN BURSTS THROUGH THE EAST DOOR SNIFFING ANGRILY!!
    f0, f1 = d.add_shot(1.8, eye=(2.4, -2.2, 1.15), look=(6.2, 0.0, 1.65), fov=52, roll=-6,
                        punch=0.13, punch_at=0.22, shake=0.23, shake_at=0.18, shake_dur=0.28)
    stage.exempt_actor(wolf, f0, f1, 'wall')
    door.rotation_euler = (0, 0, math.pi * 0.5); door.keyframe_insert('rotation_euler', frame=f0 + 4)
    door.rotation_euler = (0, 0, math.pi * 1.18); door.keyframe_insert('rotation_euler', frame=f0 + 20)
    W.place(f0 + 8, (6.5, 0.0, 0.0), yaw=-90.0)
    W.face_expr(f0 + 8, eye='red_glow', mouth='angry', fx='anger')
    W.walk_path(f0 + 8, f1, [(3.8, 0.2, 0.0)], style='stomp', end_yaw=-90.0, ignore_tags=('wall',))
    d.sfx(f0 + 8, 'door_open', -1); d.sfx(f0 + 16, 'note/bassattack', -1); d.sfx(f0 + 36, 'evil_laugh', -2)

    # SHOT 6 (1.4s): Double POP-OUT BLOODSHOT EYES on JJ & Mikey panicking in their tracks!
    f0, f1 = d.add_shot(1.4, eye=(0.8, 0.2, 1.58), look=(-2.0, 1.0, 1.56), fov=52, roll=6,
                        shake=0.17, shake_at=0.10, shake_dur=0.25)
    J.place(f0, (-2.6, 0.7, 0.0), yaw=75.0)
    J.face_expr(f0, eye='popout', mouth='scream', fx='sweat')
    J.panic_scream(f0, f1, arms_wide=False, flap_mouth=True)
    M.place(f0, (-1.6, 1.3, 0.0), yaw=65.0)
    M.face_expr(f0, eye='popout', mouth='scream', fx='exclaim')
    M.panic_scream(f0, f1, arms_wide=True, flap_mouth=False)
    d.sfx(f0 + 4, 'eye_pop', -1); d.sfx(f0 + 12, 'scream', -2)

    # SHOT 7 (1.7s): QUICK HIDE!! JJ leaps cleanly OVER left Dining Table — Mikey leaps straight INSIDE THE GIANT CAKE!
    f0, f1 = d.add_shot(1.7, eye=(-2.8, -4.6, 1.65), look=(-0.6, 1.8, 1.05), fov=51, roll=-5)
    stage.exempt_actor(mikey, f0, f1, 'hide_cake')
    J.place(f0, (-2.6, 0.7, 0.0), yaw=-15.0)
    J.jump_to(f0, f0 + 48, (-3.6, -3.7, 0.0), height=2.25, end_yaw=165.0)
    J.react_pop(f0 + 50, f1, 'cower')
    M.place(f0, (-1.6, 1.3, 0.0), yaw=60.0)
    M.jump_to(f0 + 8, f0 + 48, (-0.4, 2.1, -0.95), height=1.25, end_yaw=0.0)
    hide_cake.scale = (1.85, 1.85, 1.85); hide_cake.keyframe_insert('scale', frame=f0 + 44)
    hide_cake.scale = (2.05, 2.05, 1.65); hide_cake.keyframe_insert('scale', frame=f0 + 52)
    hide_cake.scale = (1.85, 1.85, 1.85); hide_cake.keyframe_insert('scale', frame=f0 + 64)
    d.sfx(f0 + 12, 'whoosh', -3); d.sfx(f0 + 46, 'boing', -2)

    # SHOT 8 (1.8s): Wolf Warden prowls toward center sniffing suspiciously — spots the Giant Cake wiggling!
    f0, f1 = d.add_shot(1.8, eye=(-2.6, 3.6, 1.45), look=(1.6, 1.2, 1.35), fov=49, roll=4)
    stage.exempt_actor(mikey, f0, f1, 'hide_cake')
    W.place(f0, (3.8, 0.2, 0.0), yaw=-130.0)
    W.walk_path(f0, f1, [(1.1, 1.9, 0.0)], style='stomp', end_yaw=-85.0)
    W.face_expr(f0 + 48, eye='normal', mouth='gasp_o', fx='question')
    d.sfx(f0 + 52, 'note/banjo', -3)

    # SHOT 9 (1.6s): Hilarious close-up — Mikey's huge POP-OUT EYES peek straight out of the cherry frosting!
    f0, f1 = d.add_shot(1.6, eye=(1.2, 0.4, 1.35), look=(-0.4, 2.1, 1.05), fov=44, roll=-6)
    stage.exempt_actor(mikey, f0, f1, 'hide_cake')
    M.place(f0, (-0.4, 2.1, -0.45), yaw=55.0)
    M.face_expr(f0, eye='popout', mouth='gasp_o', fx='sweat')
    M.jump_to(f0 + 12, f0 + 48, (-0.4, 2.1, -0.22), height=0.12, end_yaw=55.0)
    M.place(f1, (-0.4, 2.1, -0.95), yaw=55.0)
    d.sfx(f0 + 24, 'random/pop', -2); d.sfx(f0 + 44, 'gasp', -2)

    # SHOT 10 (1.6s): JJ peeks nervously over the oak dining table sweating bullets!
    f0, f1 = d.add_shot(1.6, eye=(-2.0, -0.8, 1.38), look=(-3.6, -3.7, 1.25), fov=46, roll=5)
    stage.exempt_actor(mikey, f0, f1, 'hide_cake')
    J.place(f0, (-3.6, -3.7, 0.0), yaw=150.0)
    J.face_expr(f0, eye='panic_blue', mouth='gasp_o', fx='sweat')
    J.react_pop(f0, f1, 'cower', look_at=(0.8, 2.0, 1.5))
    d.sfx(f0 + 12, 'gasp', -3)

    # SHOT 11 (1.7s): Wolf Warden leans straight over the Giant Cake laughing wickedly to CHOMP IT!!
    f0, f1 = d.add_shot(1.7, eye=(-2.2, 0.4, 1.45), look=(1.0, 2.0, 1.35), fov=47, roll=-5, fov_end=38)
    stage.exempt_actor(mikey, f0, f1, 'hide_cake')
    W.place(f0, (1.1, 2.0, 0.0), yaw=-90.0)
    W.face_expr(f0, eye='stars', mouth='evil_grin', fx='none')
    W.villain_menace_laugh(f0, f1, look_at=(-0.4, 2.1, 0.8))
    d.sfx(f0 + 12, 'evil_laugh', -2)

    # SHOT 12 (1.9s): *BOOM!! SPLAT!!* MIKEY EXPLODES OUT OF THE CAKE SMASHING FROSTING ON WOLF'S FACE!!
    eye12 = (-2.2, -0.5, 1.55)
    f0, f1 = d.add_shot(1.9, eye=eye12, look=(0.4, 2.0, 1.55), fov=52, roll=6,
                        shake=0.29, shake_at=0.22, shake_dur=0.38)
    stage.exempt_actor(mikey, f0, f1, 'hide_cake')
    anim_hide(hide_cake, f0 + 16, False)
    anim_hide(hide_splat, f0 + 16, True)
    M.place(f0, (-0.4, 2.1, 0.0), yaw=120.0)
    M.face_expr(f0 + 16, eye='stars', mouth='happy_open', fx='none')
    M.jump_to(f0 + 16, f0 + 72, (0.6, 3.6, 0.0), height=1.8, end_yaw=120.0, spin_z=360.0)
    M.cheer_dance(f0 + 74, f1)
    anim_hide(splat_w, f0 + 20, True)
    splat_w.location = (0.85, 2.0, 1.72); splat_w.rotation_euler = (0, 0, math.pi * 0.5)
    splat_w.keyframe_insert('location', frame=f0 + 20); splat_w.keyframe_insert('rotation_euler', frame=f0 + 20)
    splat_w.location = (2.15, 1.8, 1.72); splat_w.keyframe_insert('location', frame=f1)
    W.place(f0, (1.1, 2.0, 0.0), yaw=-90.0)
    W.face_expr(f0 + 24, eye='dizzy', mouth='scream', fx='stars')
    W.knockback_tumble(f0 + 20, f0 + 64, land_pos=(2.3, 1.8, 0.0), end_yaw=-90.0)
    W.dizzy_wobble(f0 + 66, f1, spin_turns=2.0)

    d.sfx(f0 + 16, 'boing', -1); d.sfx(f0 + 20, 'splat', -1); d.sfx(f0 + 28, 'dizzy', -2)

    # SHOT 13 (1.6s): Blinded Wolf Warden stumbles backward and BONKS into the East Dining Table!
    f0, f1 = d.add_shot(1.6, eye=(0.4, -3.2, 1.35), look=(3.0, -0.6, 1.25), fov=49, roll=-6,
                        shake=0.23, shake_at=0.50, shake_dur=0.25)
    anim_hide(splat_w, f0 + 52, False)
    W.place(f0, (2.3, 1.2, 0.0), yaw=-45.0)
    W.walk_path(f0, f0 + 44, [(3.0, -0.7, 0.0)], style='stomp', face_yaw=-45.0)
    W.face_expr(f0 + 48, eye='red_glow', mouth='angry', fx='anger')
    W.react_pop(f0 + 46, f1, 'shock')
    d.sfx(f0 + 40, 'bonk', -1); d.sfx(f0 + 52, 'evil_laugh', -1)

    # SHOT 14 (1.7s): JJ leaps onto the Serving Counter with a GENIUS grin (`FOOD FIGHT!!`)!
    eye14 = (-1.6, 2.2, 1.85)
    f0, f1 = d.add_shot(1.7, eye=eye14, look=(-2.0, 5.2, 1.95), fov=47, roll=5)
    J.place(f0, (-3.2, 3.4, 0.0), yaw=180.0)
    J.face_expr(f0, eye='stars', mouth='smug', fx='exclaim')
    J.jump_to(f0, f0 + 36, (-2.0, 5.3, 1.06), height=1.2, end_yaw=0.0)
    J.cheer_dance(f0 + 38, f1)

    d.sfx(f0 + 32, 'tada', -3); d.sfx(f0 + 44, 'sparkle', -2)

    # SHOT 15 (1.6s): Mikey jumps right onto the counter beside JJ ready to hurl a Giant Cookie!
    f0, f1 = d.add_shot(1.6, eye=(0.4, 2.4, 1.85), look=(1.8, 5.2, 1.85), fov=47, roll=-5)
    M.place(f0, (0.6, 3.6, 0.0), yaw=145.0)
    M.face_expr(f0, eye='stars', mouth='tongue_silly', fx='none')
    M.jump_to(f0, f0 + 36, (1.8, 5.3, 1.06), height=1.1, end_yaw=0.0)
    M.react_pop(f0 + 38, f1, 'karate_chop')
    d.sfx(f0 + 28, 'boing', -3); d.sfx(f0 + 44, 'giggle', -3)

    # SHOT 16 (1.8s): PIE VOLLEY #1!! JJ hurls Frosting Pie #1 straight across the hall into Wolf's snout!!
    f0, f1 = d.add_shot(1.8, eye=(-3.8, 1.6, 1.65), look=(1.4, 1.2, 1.55), fov=51, roll=-6,
                        shake=0.23, shake_at=0.60, shake_dur=0.25)
    J.place(f0, (-2.0, 5.3, 1.06), yaw=-30.0)
    J.throw_prop(f0, f0 + 60, pie1, (-2.0, 4.8, 1.85), (2.4, -0.2, 1.72), arc_h=0.65, end_hide=True)
    W.place(f0, (2.6, -0.4, 0.0), yaw=150.0)
    W.villain_menace_laugh(f0, f0 + 54)
    W.face_expr(f0 + 56, eye='popout', mouth='scream', fx='stars')
    W.dizzy_wobble(f0 + 56, f1, spin_turns=2.0)
    d.sfx(f0 + 56, 'splat', -1); d.sfx(f0 + 60, 'bonk', -2)

    # SHOT 17 (1.7s): Wolf ducks slickly under Pie #2...
    f0, f1 = d.add_shot(1.7, eye=(0.2, -1.6, 1.45), look=(2.6, 0.2, 1.45), fov=47, roll=5)
    W.place(f0, (2.6, -0.4, 0.0), yaw=165.0)
    W.face_expr(f0, eye='red_glow', mouth='evil_grin', fx='anger')
    W.react_pop(f0, f1, 'cower')
    pie2.location = (1.8, 4.8, 1.95); pie2.keyframe_insert('location', frame=f0 + 8)
    pie2.location = (2.8, -5.5, 1.85); pie2.keyframe_insert('location', frame=f1)
    d.sfx(f0 + 12, 'whoosh', -2); d.sfx(f0 + 48, 'evil_laugh', -3)

    # SHOT 18 (1.7s): ...AND STANDS UP STRAIGHT INTO MIKEY'S GIANT COOKIE FRISBEE -> *MEGA BONK!!*
    eye18 = (0.4, 2.2, 1.55)
    f0, f1 = d.add_shot(1.7, eye=eye18, look=(2.6, -0.2, 1.55), fov=49, roll=-6,
                        shake=0.25, shake_at=0.45, shake_dur=0.28)
    W.place(f0, (2.6, -0.4, 0.0), yaw=165.0)
    W.idle_alive(f0, f0 + 38)
    M.throw_prop(f0, f0 + 44, cookie1, (1.8, 4.8, 1.85), (2.5, -0.3, 1.70), arc_h=0.4, end_hide=False)
    cookie1.location = (3.8, -1.0, 0.12); cookie1.keyframe_insert('location', frame=f1)
    W.face_expr(f0 + 40, eye='popout', mouth='scream', fx='stars')
    W.dizzy_wobble(f0 + 40, f1, spin_turns=2.5)

    d.sfx(f0 + 40, 'bonk', -1); d.sfx(f0 + 48, 'dizzy', -2)

    # SHOT 19 (1.6s): JJ & Mikey high-five laughing uncontrollably on the serving counter!
    f0, f1 = d.add_shot(1.6, eye=(0.0, 2.2, 1.85), look=(0.0, 5.3, 1.95), fov=47, roll=0)
    J.place(f0, (-0.9, 5.3, 1.06), yaw=-20.0); J.face_expr(f0, eye='normal', mouth='happy_open', fx='none')
    J.cheer_dance(f0, f1)
    M.place(f0, (0.9, 5.3, 1.06), yaw=20.0); M.face_expr(f0, eye='stars', mouth='happy_open', fx='none')
    M.cheer_dance(f0, f1)
    d.sfx(f0 + 12, 'giggle', -2); d.sfx(f0 + 32, 'tada', -4)

    # SHOT 20 (1.7s): ROAR!! Furious Wolf Warden hurls Pie #3 like a cannonball STRAIGHT BACK AT JJ!!
    f0, f1 = d.add_shot(1.7, eye=(0.2, 1.6, 1.25), look=(2.4, -0.4, 1.55), fov=51, roll=6,
                        shake=0.17, shake_at=0.35, shake_dur=0.25)
    W.place(f0, (2.4, -0.4, 0.0), yaw=150.0)
    W.face_expr(f0, eye='red_glow', mouth='angry', fx='anger')
    W.throw_prop(f0, f0 + 68, pie3, (2.2, 0.0, 1.65), (-0.9, 5.2, 1.95), arc_h=0.55, end_hide=False)
    d.sfx(f0 + 8, 'evil_laugh', -1)

    # SHOT 21 (1.6s): JJ Matrix-limbos cleanly UNDER the speeding pie — splats on back wall!
    f0, f1 = d.add_shot(1.6, eye=(-3.2, 3.8, 1.85), look=(-0.9, 5.3, 1.85), fov=47, roll=-6)
    J.place(f0, (-0.9, 5.3, 1.06), yaw=0.0)
    J.face_expr(f0, eye='squint', mouth='scream', fx='sweat')
    J.duck_limbo(f0, f1, [(-0.9, 5.3, 1.06)], end_yaw=0.0)
    pie3.location = (-0.9, 3.6, 2.05); pie3.keyframe_insert('location', frame=f0 + 8)
    pie3.location = (-0.9, 6.45, 2.05); pie3.keyframe_insert('location', frame=f0 + 48)
    anim_hide(pie3, f0 + 52, False)
    d.sfx(f0 + 48, 'splat', -2)

    # SHOT 22 (1.8s): Wolf charges the counter — JJ & Mikey leap DOWN cleanly onto the glossy floor!
    f0, f1 = d.add_shot(1.8, eye=(0.0, -5.2, 2.35), look=(0.0, 1.2, 1.25), fov=54, roll=0)
    J.place(f0, (-0.9, 5.3, 1.06), yaw=0.0)
    J.jump_to(f0, f0 + 48, (-3.6, -0.8, 0.0), height=1.2, end_yaw=90.0)
    J.idle_alive(f0 + 50, f1)
    M.place(f0, (0.9, 5.3, 1.06), yaw=0.0)
    M.jump_to(f0 + 8, f0 + 56, (-2.6, 0.5, 0.0), height=1.2, end_yaw=90.0)
    M.idle_alive(f0 + 58, f1)
    W.place(f0, (2.4, -0.4, 0.0), yaw=150.0)
    W.walk_path(f0, f1, [(0.8, 3.4, 0.0)], style='run', end_yaw=180.0)
    d.sfx(f0 + 12, 'boing', -3)

    # SHOT 23 (1.6s): Close-up on JJ & Mikey dropping Metal Trays onto floor -> surfing time!
    f0, f1 = d.add_shot(1.6, eye=(-1.2, -3.2, 0.85), look=(-3.4, -0.5, 0.55), fov=46, roll=-5)
    J.place(f0, (-3.6, -0.8, 0.08), yaw=90.0); J.face_expr(f0, eye='normal', mouth='smug', fx='exclaim')
    J.react_pop(f0, f1, 'karate_chop')
    tray_jj.location = (-3.6, -0.8, 0.04); tray_jj.keyframe_insert('location', frame=f0)
    M.place(f0, (-3.6, 0.5, 0.08), yaw=90.0); M.face_expr(f0, eye='stars', mouth='happy_open', fx='none')
    M.cheer_dance(f0, f1)
    tray_mk.location = (-3.6, 0.5, 0.04); tray_mk.keyframe_insert('location', frame=f0)
    d.sfx(f0 + 8, 'clang', -3); d.sfx(f0 + 24, 'sparkle', -2)

    # SHOT 24 (2.0s): EPIC TRAY-SURFING SLALOM!! Living surfer balance arms across glossy cafeteria floor!
    f0, f1 = d.add_shot(2.0, eye=(3.5, -2.8, 1.15), look=(-0.5, -0.2, 0.95), fov=52, roll=5,
                        eye_end=(5.2, -2.2, 1.15), look_end=(2.4, 0.0, 0.95))
    J.place(f0, (-3.6, -0.8, 0.0), yaw=90.0)
    J.surf_on_tray(f0, f1, tray_jj, [(2.4, -0.6, 0.0)], end_yaw=90.0)
    M.place(f0, (-3.6, 0.5, 0.0), yaw=90.0)
    M.surf_on_tray(f0, f1, tray_mk, [(2.8, 0.6, 0.0)], end_yaw=90.0)

    d.sfx(f0 + 8, 'slide_up', -2); d.sfx(f0 + 48, 'whoosh', -2)

    # SHOT 25 (1.7s): Wolf lunges & slips straight onto the smashed cake frosting launching head-over-heels!
    f0, f1 = d.add_shot(1.7, eye=(2.5, -1.5, 0.72), look=(-0.4, 2.0, 0.85), fov=52, roll=-6,
                        shake=0.20, shake_at=0.45, shake_dur=0.25)
    stage.exempt_actor(wolf, f0, f1, 'hide_cake')
    W.place(f0, (0.6, 3.6, 0.0), yaw=-15.0)
    W.walk_path(f0, f0 + 36, [(-0.4, 2.1, 0.0)], style='run', end_yaw=0.0, ignore_tags=('hide_cake',))
    W.face_expr(f0 + 36, eye='popout', mouth='scream', fx='exclaim')
    W.jump_to(f0 + 36, f1, (0.0, 5.1, 1.08), height=1.55, end_yaw=180.0, spin_z=360.0)
    d.sfx(f0 + 36, 'slide_up', -1); d.sfx(f0 + 44, 'scream', -2)

    # SHOT 26 (1.8s): *CRASH!!* Wolf lands cleanly ON TOP of the Serving Counter wobbling dizzy beside Cake Tower!
    f0, f1 = d.add_shot(1.8, eye=(-2.6, 2.4, 1.95), look=(0.0, 5.2, 1.75), fov=49, roll=5,
                        shake=0.28, shake_at=0.25, shake_dur=0.35)
    W.place(f0, (0.0, 5.2, 1.08), yaw=0.0)
    W.face_expr(f0, eye='dizzy', mouth='gasp_o', fx='stars')
    W.dizzy_wobble(f0, f1, spin_turns=2.5)
    props['cake_t'].location = (0.0, 5.4, 1.72); props['cake_t'].keyframe_insert('location', frame=f0 + 20)
    props['cake_t'].location = (0.0, 5.4, 2.55); props['cake_t'].keyframe_insert('location', frame=f0 + 44)
    props['cake_t'].location = (0.0, 5.4, 1.72); props['cake_t'].keyframe_insert('location', frame=f1)
    d.sfx(f0 + 20, 'bonk', -1); d.sfx(f0 + 28, 'clang', -2); d.sfx(f0 + 40, 'dizzy', -2)

    # SHOT 27 (1.6s): Close-up on Mikey tray-surfing past waving bye-bye to dizzy Wolf!
    f0, f1 = d.add_shot(1.6, eye=(4.8, 1.8, 1.45), look=(3.4, 0.5, 1.42), fov=46, roll=-6)
    M.place(f0, (2.8, 0.6, 0.0), yaw=80.0)
    M.face_expr(f0, eye='stars', mouth='tongue_silly', fx='none')
    M.surf_on_tray(f0, f1, tray_mk, [(4.4, 0.4, 0.0)], end_yaw=80.0)
    d.sfx(f0 + 8, 'giggle', -2)

    # SHOT 28 (1.8s): HEROIC EXIT!! JJ & Mikey surf straight into the blinding white East Doorway!
    f0, f1 = d.add_shot(1.8, eye=(2.4, 0.0, 1.45), look=(6.8, 0.0, 1.45), fov=51, roll=0, fov_end=38)
    stage.exempt_actor(jj, f0, f1, 'wall')
    stage.exempt_actor(mikey, f0, f1, 'wall')
    J.place(f0, (3.6, -0.5, 0.0), yaw=90.0)
    J.surf_on_tray(f0, f0 + 72, tray_jj, [(8.0, -0.4, 0.0)], end_yaw=90.0)
    J.park_offstage(f0 + 76, loc=(18.0, -3.0, 0.0))
    M.place(f0, (4.2, 0.5, 0.0), yaw=90.0)
    M.surf_on_tray(f0, f1 - 4, tray_mk, [(8.0, 0.4, 0.0)], end_yaw=90.0)
    M.park_offstage(f1, loc=(18.0, 3.0, 0.0))
    d.sfx(f0 + 12, 'tada', -3); d.sfx(f0 + 52, 'whoosh', -2)

    # SHOT 29 (1.6s): *SLAM!* The heavy iron Cafeteria Door swings shut behind them!
    f0, f1 = d.add_shot(1.6, eye=(4.0, -1.8, 1.45), look=(6.8, 0.0, 1.45), fov=47, roll=5,
                        shake=0.17, shake_at=0.35, shake_dur=0.22)
    door.rotation_euler = (0, 0, math.pi * 1.18); door.keyframe_insert('rotation_euler', frame=f0 + 8)
    door.rotation_euler = (0, 0, math.pi * 0.50); door.keyframe_insert('rotation_euler', frame=f0 + 32)
    d.sfx(f0 + 28, 'door_slam', -1); d.sfx(f0 + 32, 'clang', -2)

    # SHOT 30 (1.8s): Dark Love Sister marches into wrecked Cafeteria glaring at dizzy Wolf!
    f0, f1 = d.add_shot(1.8, eye=(-1.6, -2.5, 1.55), look=(-3.4, 0.2, 1.45), fov=49, roll=-5)
    S.place(f0, (-5.8, 0.0, 0.0), yaw=90.0)
    S.face_expr(f0, eye='red_glow', mouth='angry', fx='anger')
    S.walk_path(f0, f1, [(-2.2, 0.4, 0.0)], style='stomp', end_yaw=75.0)
    d.sfx(f0 + 52, 'note/bassattack', -2)

    # SHOT 31 (1.5s): Wolf Warden sheepishly sits dizzy ON TOP of the counter (`z=1.08`, ZERO counter clip!)
    f0, f1 = d.add_shot(1.5, eye=(0.0, 2.6, 2.25), look=(0.0, 5.2, 2.35), fov=44, roll=5)
    W.place(f0, (0.0, 5.2, 1.08), yaw=0.0)
    W.face_expr(f0, eye='dizzy', mouth='smile', fx='stars')
    W.dizzy_wobble(f0, f1, spin_turns=1.5)
    d.sfx(f0 + 12, 'gasp', -2)

    # SHOT 32 (1.6s): Sister panics facepalming with giant anger vein!
    f0, f1 = d.add_shot(1.6, eye=(0.2, -0.2, 1.55), look=(-2.0, 0.4, 1.58), fov=46, roll=5, fov_end=38)
    S.place(f0, (-2.0, 0.4, 0.0), yaw=80.0)
    S.face_expr(f0, eye='red_glow', mouth='scream', fx='anger')
    S.panic_scream(f0, f1, arms_wide=False, flap_mouth=True)
    d.sfx(f0 + 12, 'alarm', -3)

    # SHOT 33 (1.7s): High-angle sprint — Sister kicks open East Door chasing them into Laser Corridor!
    f0, f1 = d.add_shot(1.7, eye=(2.4, -3.5, 3.25), look=(5.8, 0.0, 1.35), fov=51, roll=-4)
    stage.exempt_actor(sister, f0, f1, 'wall')
    S.place(f0, (1.8, 0.0, 0.0), yaw=90.0)
    S.walk_path(f0, f1, [(7.8, 0.0, 0.0)], style='run', end_yaw=90.0, ignore_tags=('wall',))
    door.rotation_euler = (0, 0, math.pi * 0.50); door.keyframe_insert('rotation_euler', frame=f0 + 44)
    door.rotation_euler = (0, 0, math.pi * 1.15); door.keyframe_insert('rotation_euler', frame=f0 + 60)
    d.sfx(f0 + 44, 'door_open', -1); d.sfx(f0 + 56, 'evil_laugh', -2)

    music = [
        (0.0, 16.0, 'Fluffing a Duck', -9.0),
        (16.0, 38.0, 'Pixel Peeker Polka - faster', -9.0),
        (38.0, 58.0, 'Run Amok', -9.0),
    ]
    return save_and_render_act('act2b', d, music, width=width, height=height, samples=samples, render_video=render_video, stage=stage)


if __name__ == '__main__':
    w = int(os.environ.get('ACT_W', '1280'))
    h = int(os.environ.get('ACT_H', '720'))
    s = int(os.environ.get('ACT_SAMPLES', '6'))
    rv = os.environ.get('ACT_RENDER', '1') != '0'
    build_act2b(width=w, height=h, samples=s, render_video=rv)
