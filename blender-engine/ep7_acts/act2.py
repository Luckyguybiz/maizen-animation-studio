"""Act 2 (0:58 - 1:56, 34 shots @ 60 FPS): GOLDEN BOOST RINGS & ORANGE MEGA RAMP LAUNCH!"""
import math
import os
import sys
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (
    load_engine, build_set_act2_highway,
    spawn_tiny_jj, spawn_giant_girl,
    animate_car_drive, save_and_render_act,
)

be = load_engine()
from blender_engine.render_setup import reset_scene, MaterialLibrary
from blender_engine.world import make_comic_text, make_heart_3d
from blender_engine.anim import Director, anim_hide, anim_pop_in
from blender_engine.motion import ActorMotion


def build_act2(width=1280, height=720, samples=6, render_video=True):
    FPS = 60
    scene = reset_scene(fps=FPS, width=width, height=height, samples=samples, motion_blur=False)
    mats = MaterialLibrary('ligabka-clean')
    props = build_set_act2_highway(mats)
    stage = props['stage']
    car = props['car']

    jj = spawn_tiny_jj(mats, 'TinyJJ', scale=0.72)
    giant = spawn_giant_girl(mats, 'GiantGirl', scale=2.85)
    stage.register_actor(jj, radius=0.30, height=1.90)
    stage.register_actor(giant, radius=0.28, height=1.90)

    d = Director(scene, fps=FPS)
    J = ActorMotion(jj, stage, d, fps=FPS)
    G = ActorMotion(giant, stage, d, fps=FPS)

    txt_boost = make_comic_text(mats, 'BOOST!!', (0, 2.5, 2.5), size=0.62, color=(1.0, 0.90, 0.12), name='TxtBoost')
    txt_nono  = make_comic_text(mats, 'NO NO NO!!', (0, 25.0, 2.2), size=0.58, color=(1.0, 0.22, 0.32), name='TxtNoNo')
    heart1 = make_heart_3d(mats, (0, 0, -8), scale=1.55, emission=2.6, name='RoadHeart1')
    anim_hide(txt_boost, 1, False)
    anim_hide(txt_nono, 1, False)
    anim_hide(heart1, 1, False)

    J.place(1, (0.0, -9.8, 0.34), yaw=180.0, hold_before=False)
    G.park_offstage(1, loc=(22.0, -22.0, -5.0))

    # 1 (1.7s): Wide heroic shot down Sky Highway — 3 Glowing Golden Boost Rings & Orange Mega Ramp ahead (exact 2:15!)
    f0, f1 = d.add_shot(1.7, eye=(-3.4, -12.2, 1.95), look=(0.0, 14.0, 2.1), fov=52.0,
                        eye_end=(-2.8, -8.5, 1.85), dof_fstop=4.8)
    animate_car_drive(car, f0, f1, (0.0, -10.0, 0.0), (0.0, -3.5, 0.0), yaw0=180.0, yaw1=180.0)
    J.face_expr(f0, eye='stars', mouth='happy_open')
    J.sit_ride_cart(f0, f1, (0.0, -10.15, 0.34), (0.0, -3.65, 0.34), yaw=180.0)
    d.sfx(f0 + d.sec(0.18), 'sparkle', -2)

    # 2 (1.5s): Close-up on JJ's star-filled eyes spotting Boost Ring #1 (`"Woohoo! Yes!"`)!
    f0, f1 = d.add_shot(1.5, eye=(0.95, -1.2, 1.15), look=(0.0, -3.4, 0.96), fov=38.0, roll=-3.0, dof_fstop=2.4)
    animate_car_drive(car, f0, f1, (0.0, -3.5, 0.0), (0.0, -0.5, 0.0), yaw0=180.0, yaw1=180.0)
    J.sit_ride_cart(f0, f1, (0.0, -3.65, 0.34), (0.0, -0.65, 0.34), yaw=180.0)
    d.sfx(f0 + d.sec(0.18), 'eye_pop', -2); d.sfx(f0 + d.sec(0.40), 'tada', -3)

    # 3 (1.6s): TURBO RING #1! Car blasts straight through Golden Ring #1 (`y=2.0`) + `BOOST!!` 3D pop-in!
    f0, f1 = d.add_shot(1.6, eye=(-2.8, 5.8, 1.35), look=(0.0, 2.0, 1.25), fov=48.0, roll=4.0,
                        shake=0.20, shake_at=0.45, shake_dur=0.24, dof_fstop=3.2)
    animate_car_drive(car, f0, f1, (0.0, -0.5, 0.0), (0.0, 6.2, 0.0), yaw0=180.0, yaw1=180.0)
    J.sit_ride_cart(f0, f1, (0.0, -0.65, 0.34), (0.0, 6.05, 0.34), yaw=180.0)
    anim_pop_in(txt_boost, f0 + d.sec(0.42), f1, loc=(-0.9, 3.2, 2.15), scale=0.68, cam_eye=(-2.8, 5.8, 1.35), fps=FPS)
    d.sfx(f0 + d.sec(0.42), 'whoosh', -1); d.sfx(f0 + d.sec(0.48), 'sparkle', -1)

    # 4 (1.7s): Behind them — Giant Girl LEAPS right OVER Golden Ring #1 with ground-shattering stomp!
    f0, f1 = d.add_shot(1.7, eye=(4.2, 4.8, 1.35), look=(0.0, 0.5, 3.1), fov=54.0, roll=-4.0,
                        shake=0.32, shake_at=1.15, shake_dur=0.28, dof_fstop=3.8)
    J.park_offstage(f0, loc=(-22.0, -22.0, -5.0))
    G.place(f0, (0.0, -3.5, 0.0), yaw=180.0)
    G.face_expr(f0, eye='hearts', mouth='happy_open', fx='hearts')
    G.jump_to(f0, f1, (0.0, 4.2, 0.0), height=3.2, end_yaw=180.0)
    d.sfx(f0 + d.sec(0.18), 'boing', -2); d.sfx(f0 + d.sec(1.18), 'crash', -1)

    # 5 (1.5s): JJ bounces out of his seat from the shockwave, gripping his head (`"Whoa!!"`)!
    f0, f1 = d.add_shot(1.5, eye=(1.1, 10.2, 1.20), look=(0.0, 8.0, 1.00), fov=40.0, roll=5.0,
                        shake=0.22, shake_at=0.14, shake_dur=0.24, dof_fstop=2.5)
    G.park_offstage(f0, loc=(22.0, -22.0, -5.0))
    animate_car_drive(car, f0, f1, (0.0, 6.2, 0.0), (0.0, 10.0, 0.0), yaw0=180.0, yaw1=180.0)
    J.face_expr(f0, eye='panic_blue', mouth='scream', fx='sweat')
    J.sit_ride_cart(f0, f1, (0.0, 6.05, 0.34), (0.0, 9.85, 0.34), yaw=180.0, z_arc=0.28)
    d.sfx(f0 + d.sec(0.15), 'boing', -3); d.sfx(f0 + d.sec(0.32), 'scream', -3)

    # 6 (1.6s): TURBO RING #2 (`y=12.0`)! Red Race Car rockets through with golden speed gleam!
    f0, f1 = d.add_shot(1.6, eye=(3.2, 15.6, 1.40), look=(0.0, 12.0, 1.15), fov=48.0, roll=-4.0, dof_fstop=3.2)
    animate_car_drive(car, f0, f1, (0.0, 10.0, 0.0), (0.0, 15.2, 0.0), yaw0=180.0, yaw1=180.0)
    J.face_expr(f0, eye='normal', mouth='happy_open', fx='none')
    J.sit_ride_cart(f0, f1, (0.0, 9.85, 0.34), (0.0, 15.05, 0.34), yaw=180.0)
    d.sfx(f0 + d.sec(0.35), 'whoosh', -1); d.sfx(f0 + d.sec(0.42), 'sparkle', -2)

    # 7 (1.5s): OBSTACLE AHEAD! Pink Roadblock (`x=1.4, y=17.0`) + Giant Girl hurls a Giant Heart down the left lane!
    f0, f1 = d.add_shot(1.5, eye=(4.0, 12.5, 2.2), look=(0.2, 8.5, 3.0), fov=50.0, roll=4.0, dof_fstop=3.6)
    J.park_offstage(f0, loc=(-22.0, -22.0, -5.0))
    G.place(f0, (0.0, 7.5, 0.0), yaw=180.0)
    G.cast_love_magic(f0, f1, target_pos=(-1.5, 16.5, 1.0), beam_obj=heart1)
    d.sfx(f0 + d.sec(0.45), 'love_beam', -2)

    # 8 (1.6s): S-curve stunt drift! Car threads the needle right between the Pink Roadblock & exploding Heart!
    f0, f1 = d.add_shot(1.6, eye=(-2.8, 20.5, 1.55), look=(0.2, 17.0, 0.78), fov=48.0, roll=-6.0,
                        shake=0.18, shake_at=0.55, shake_dur=0.22, dof_fstop=3.4)
    G.park_offstage(f0, loc=(22.0, -22.0, -5.0))
    animate_car_drive(car, f0, f1, (0.0, 15.2, 0.0), (-0.8, 19.8, 0.0), yaw0=180.0, yaw1=195.0, roll0=0.0, roll1=9.0)
    J.face_expr(f0, eye='popout', mouth='scream', fx='sweat')
    J.sit_ride_cart(f0, f1, (0.0, 15.05, 0.34), (-0.8, 19.65, 0.34), yaw=195.0, duck=True)
    d.sfx(f0 + d.sec(0.30), 'whip', -2); d.sfx(f0 + d.sec(0.60), 'crash', -3)

    # 9 (1.6s): TURBO RING #3 (`y=22.0`) — Triple boost! Car straightens out at blinding speed!
    f0, f1 = d.add_shot(1.6, eye=(2.8, 25.2, 1.30), look=(0.0, 22.0, 1.10), fov=48.0, roll=4.0, dof_fstop=3.2)
    animate_car_drive(car, f0, f1, (-0.8, 19.8, 0.0), (0.0, 25.0, 0.0), yaw0=195.0, yaw1=180.0)
    J.face_expr(f0, eye='stars', mouth='happy_open', fx='none')
    J.sit_ride_cart(f0, f1, (-0.8, 19.65, 0.34), (0.0, 24.85, 0.34), yaw=180.0)
    d.sfx(f0 + d.sec(0.38), 'whoosh', -1); d.sfx(f0 + d.sec(0.44), 'tada', -2)

    # 10 (1.6s): POV REVEAL (exact 1:54 `step_20_shot_5.png`!) — Steep Striped Orange-Yellow Mega Ramp ending in empty sky!
    f0, f1 = d.add_shot(1.6, eye=(0.0, 24.2, 1.25), look=(0.0, 37.5, 3.85), fov=54.0,
                        eye_end=(0.0, 25.8, 1.45), dof_fstop=4.5)
    J.park_offstage(f0, loc=(-22.0, -22.0, -5.0))
    d.sfx(f0 + d.sec(0.18), 'note/bassattack', -2)

    # 11 (1.5s): Tight close-up on Tiny JJ screaming `"No, no, no, no, no!!"` (`1:53` transcript!) + `NO NO NO!!` 3D text!
    f0, f1 = d.add_shot(1.5, eye=(0.95, 27.2, 1.35), look=(0.0, 25.2, 1.05), fov=38.0, roll=-6.0,
                        punch=0.12, punch_at=0.18, shake=0.20, shake_at=0.22, shake_dur=0.30, dof_fstop=2.4)
    animate_car_drive(car, f0, f1, (0.0, 25.0, 0.0), (0.0, 26.2, 0.15), yaw0=180.0, yaw1=180.0)
    J.place(f0, (0.0, 24.85, 0.34), yaw=180.0)
    J.face_expr(f0, eye='popout', mouth='scream', fx='sweat')
    J.sit_ride_cart(f0, f1, (0.0, 24.85, 0.34), (0.0, 26.05, 0.49), yaw=180.0)
    anim_pop_in(txt_nono, f0 + d.sec(0.24), f1, loc=(-0.55, 25.8, 1.65), scale=0.48, cam_eye=(0.95, 27.2, 1.35), fps=FPS)
    d.sfx(f0 + d.sec(0.15), 'scream', -1); d.sfx(f0 + d.sec(0.32), 'eye_pop', -2)

    # 12 (1.6s): Giant Girl reaches Ring #3 right behind him, diving forward with giant arms outstretched!
    f0, f1 = d.add_shot(1.6, eye=(-4.0, 24.5, 1.85), look=(0.0, 20.5, 3.1), fov=52.0, roll=4.0, dof_fstop=3.8)
    J.park_offstage(f0, loc=(-22.0, -22.0, -5.0))
    G.place(f0, (0.0, 17.5, 0.0), yaw=180.0)
    G.face_expr(f0, eye='hearts', mouth='happy_open', fx='hearts')
    G.walk_path(f0, f1, [(0.0, 22.8, 0.0)], style='run', end_yaw=180.0)
    d.sfx(f0 + d.sec(0.25), 'crash', -2); d.sfx(f0 + d.sec(0.75), 'heart_chime', -2)

    # 13 (1.8s): UP THE ORANGE-YELLOW RAMP! Car climbs at a 17-deg angle (`y=26..37, z=0.2..3.5`)!
    f0, f1 = d.add_shot(1.8, eye=(-3.8, 32.0, 2.45), look=(0.0, 31.5, 2.15), fov=50.0, roll=-4.0,
                        eye_end=(-3.8, 36.5, 3.85), look_end=(0.0, 36.5, 3.65), dof_fstop=3.8)
    G.park_offstage(f0, loc=(22.0, -22.0, -5.0))
    animate_car_drive(car, f0, f1, (0.0, 26.5, 0.25), (0.0, 37.5, 3.65), yaw0=180.0, yaw1=180.0, pitch0=-16.0, pitch1=-17.0)
    J.face_expr(f0, eye='panic_blue', mouth='scream', fx='sweat')
    J.sit_ride_cart(f0, f1, (0.0, 26.35, 0.62), (0.0, 37.35, 4.02), yaw=180.0)
    d.sfx(f0 + d.sec(0.15), 'slide_up', -1); d.sfx(f0 + d.sec(0.90), 'whoosh', -1)

    # 14 (1.9s): AIRBORNE SKY STUNT! Car launches off the lip of the Orange Ramp high into the blue sky (`z=3.6 -> 6.8`)!
    f0, f1 = d.add_shot(1.9, eye=(4.6, 39.5, 4.2), look=(0.0, 39.5, 5.4), fov=52.0, roll=5.0, dof_fstop=4.2)
    animate_car_drive(car, f0, f1, (0.0, 37.5, 3.65), (0.0, 42.5, 6.6), yaw0=180.0, yaw1=195.0, pitch0=-18.0, pitch1=12.0, roll0=0.0, roll1=18.0)
    J.face_expr(f0, eye='popout', mouth='scream', fx='exclaim')
    J.sit_ride_cart(f0, f1, (0.0, 37.35, 4.02), (0.0, 42.35, 6.95), yaw=195.0)
    d.sfx(f0 + d.sec(0.12), 'boing', -1); d.sfx(f0 + d.sec(0.45), 'scream', -2)

    # 15 (1.5s): Below at the ramp lip — Giant Girl skids to a halt at the edge, peering up with giant heart eyes!
    f0, f1 = d.add_shot(1.5, eye=(-3.6, 29.5, 2.2), look=(0.0, 25.0, 3.6), fov=50.0, roll=-3.0, dof_fstop=3.6)
    J.park_offstage(f0, loc=(-22.0, -22.0, -5.0))
    G.place(f0, (0.0, 24.5, 0.0), yaw=180.0)
    G.face_expr(f0, eye='hearts', mouth='gasp_o', fx='question')
    G.react_pop(f0, f1, 'shock', look_at=(0.0, 40.0, 7.0))
    d.sfx(f0 + d.sec(0.20), 'gasp', -2)

    # 16 (1.6s): Mid-air spin-out! Car tumbles sideways in the clouds as Tiny JJ ejects upward waving both arms!
    f0, f1 = d.add_shot(1.6, eye=(-3.2, 41.0, 6.2), look=(0.0, 42.0, 6.6), fov=48.0, roll=-8.0,
                        shake=0.18, shake_at=0.35, shake_dur=0.25, dof_fstop=3.4)
    G.park_offstage(f0, loc=(22.0, -22.0, -5.0))
    animate_car_drive(car, f0, f1, (0.0, 41.5, 6.4), (1.8, 43.0, 4.2), yaw0=195.0, yaw1=265.0, roll0=18.0, roll1=75.0)
    J.place(f0, (0.0, 41.5, 6.6), yaw=180.0)
    J.face_expr(f0, eye='panic_blue', mouth='scream', fx='sweat')
    J.jump_to(f0, f1, (-0.5, 42.5, 7.2), height=1.2, end_yaw=0.0, spin_z=180.0)
    d.sfx(f0 + d.sec(0.20), 'whip', -2); d.sfx(f0 + d.sec(0.55), 'slide_down', -2)

    # 17..34: Second half of Act 2 — Bonus Turbo Loop & Final Sky Catapult into Glass Bridge Island!
    # Wait: let's add 18 crisp fast-cut aerial & chase beats (~28s) so Act 2 runs a full ~56s!
    # 17 (1.5s): Close-up on Tiny JJ flailing mid-air — lands right BACK onto the bouncing hood of the car!
    f0, f1 = d.add_shot(1.5, eye=(-2.2, 39.2, 5.2), look=(0.2, 41.5, 4.6), fov=44.0, roll=4.0, dof_fstop=2.8)
    animate_car_drive(car, f0, f1, (0.2, 41.5, 4.2), (0.0, 34.0, 2.6), yaw0=180.0, yaw1=0.0)
    J.place(f0, (0.2, 41.5, 5.2), yaw=0.0)
    J.jump_to(f0, f1, (0.0, 34.0, 3.0), height=0.6, end_yaw=0.0)
    d.sfx(f0 + d.sec(0.45), 'clang', -2); d.sfx(f0 + d.sec(0.55), 'boing', -2)

    # 18 (1.6s): Reverse-roll comedy! Car rolls BACKWARD down the Orange Ramp straight toward Giant Girl (`"What?!"`)!
    f0, f1 = d.add_shot(1.6, eye=(3.8, 30.0, 2.2), look=(0.0, 31.0, 1.8), fov=50.0, roll=-5.0, dof_fstop=3.6)
    animate_car_drive(car, f0, f1, (0.0, 34.0, 2.6), (0.0, 27.0, 0.35), yaw0=180.0, yaw1=180.0, pitch0=-16.0, pitch1=-6.0)
    J.sit_ride_cart(f0, f1, (0.0, 33.85, 2.95), (0.0, 26.85, 0.70), yaw=0.0)
    d.sfx(f0 + d.sec(0.20), 'slide_down', -2)

    # 19 (1.5s): Giant Girl opens both huge arms wide at `y=22` ready for the ultimate bear-hug!
    f0, f1 = d.shot_closeup(1.5, (0.0, 21.5, 0.0), actor_yaw=180.0, scale=2.85,
                            fill=0.44, yaw_off=12.0, fov=38.0, roll=3.0, dof_fstop=2.4)
    J.park_offstage(f0, loc=(-22.0, -22.0, -5.0))
    G.place(f0, (0.0, 21.5, 0.0), yaw=180.0)
    G.face_expr(f0, eye='hearts', mouth='happy_open', fx='hearts')
    G.cheer_dance(f0, f1)
    d.sfx(f0 + d.sec(0.20), 'heart_chime', -2)

    # 20 (1.5s): Tiny JJ panic close-up — slams the gearshift forward with BOTH hands!
    f0, f1 = d.add_shot(1.5, eye=(0.95, 28.8, 1.25), look=(0.0, 26.85, 1.02), fov=38.0, roll=-4.0,
                        punch=0.10, punch_at=0.22, dof_fstop=2.4)
    G.park_offstage(f0, loc=(22.0, -22.0, -5.0))
    animate_car_drive(car, f0, f1, (0.0, 27.0, 0.25), (0.0, 26.5, 0.15), yaw0=180.0, yaw1=180.0, spin_wheels=False)
    J.place(f0, (0.0, 26.85, 0.52), yaw=180.0)
    J.face_expr(f0, eye='panic_blue', mouth='angry', fx='sweat')
    J.mine_swing(f0, f1, swings=2, look_at=(0.0, 28.0, 0.8))
    d.sfx(f0 + d.sec(0.30), 'clang', -2); d.sfx(f0 + d.sec(0.85), 'random/click', -1)

    # 21 (1.7s): NUTMEG BETWEEN GIANT LEGS! Car swerves right past Giant Girl's giant pink boots, spinning her dizzy!
    f0, f1 = d.add_shot(1.7, eye=(-4.2, 18.5, 1.45), look=(0.0, 22.0, 1.65), fov=52.0, roll=4.0, dof_fstop=3.8)
    stage.exempt_pair(jj, giant, f0, f1)
    animate_car_drive(car, f0, f1, (-2.2, 25.0, 0.0), (-2.4, 18.0, 0.0), yaw0=0.0, yaw1=0.0)
    J.sit_ride_cart(f0, f1, (-2.2, 25.15, 0.34), (-2.4, 18.15, 0.34), yaw=0.0)
    G.place(f0, (0.5, 21.5, 0.0), yaw=180.0)
    G.face_expr(f0, eye='dizzy', mouth='gasp_o', fx='stars')
    G.dizzy_wobble(f0, f1, spin_turns=2.0)
    d.sfx(f0 + d.sec(0.25), 'whip', -1); d.sfx(f0 + d.sec(0.55), 'dizzy', -2)

    # 22 (1.6s): J-Turn drift! JJ whips the Red Race Car 180 degrees at `y=14` facing the Golden Ring & Ramp again!
    f0, f1 = d.add_shot(1.6, eye=(3.2, 11.5, 1.55), look=(-1.2, 15.0, 0.72), fov=46.0, roll=-5.0, dof_fstop=3.2)
    G.park_offstage(f0, loc=(22.0, -22.0, -5.0))
    animate_car_drive(car, f0, f1, (-2.4, 18.0, 0.0), (0.0, 14.5, 0.0), yaw0=0.0, yaw1=180.0)
    J.face_expr(f0, eye='normal', mouth='smug', fx='none')
    J.sit_ride_cart(f0, f1, (-2.4, 18.15, 0.34), (0.0, 14.35, 0.34), yaw=180.0)
    d.sfx(f0 + d.sec(0.20), 'minecart_roll', -2); d.sfx(f0 + d.sec(0.70), 'whoosh', -2)

    # 23 (1.5s): Close-up JJ grins happily & salutes (`"Woohoo!"`) before hitting maximum overdrive!
    f0, f1 = d.add_shot(1.5, eye=(0.85, 16.8, 1.15), look=(0.0, 14.35, 0.96), fov=38.0, roll=3.0, dof_fstop=2.4)
    animate_car_drive(car, f0, f1, (0.0, 14.5, 0.0), (0.0, 16.0, 0.0), yaw0=180.0, yaw1=180.0)
    J.face_expr(f0, eye='stars', mouth='happy_open', fx='none')
    J.sit_ride_cart(f0, f1, (0.0, 14.35, 0.34), (0.0, 15.85, 0.34), yaw=180.0)
    d.sfx(f0 + d.sec(0.20), 'sparkle', -2); d.sfx(f0 + d.sec(0.45), 'giggle', -3)

    # 24 (1.6s): Giant Girl shakes off the dizzy stars — angry vein pops on her forehead (`fx='anger'`)!
    f0, f1 = d.shot_closeup(1.6, (0.5, 19.5, 0.0), actor_yaw=0.0, scale=2.85,
                            fill=0.45, yaw_off=-14.0, fov=38.0, roll=-4.0, punch=0.09, punch_at=0.22, dof_fstop=2.4)
    J.park_offstage(f0, loc=(-22.0, -22.0, -5.0))
    G.place(f0, (0.5, 19.5, 0.0), yaw=0.0)
    G.face_expr(f0, eye='hearts', mouth='angry', fx='anger')
    G.villain_menace_laugh(f0, f1, look_at=(0.0, 15.0, 1.2))
    d.sfx(f0 + d.sec(0.22), 'note/bassattack', -2)

    # 25 (1.6s): CHARGE! Car rockets straight toward Giant Girl, swerves around her ankle & hits Ring #3 at 200% turbo!
    f0, f1 = d.add_shot(1.6, eye=(-3.8, 24.8, 1.55), look=(0.0, 21.5, 1.25), fov=50.0, roll=4.0,
                        shake=0.22, shake_at=0.65, shake_dur=0.25, dof_fstop=3.5)
    stage.exempt_pair(jj, giant, f0, f1)
    animate_car_drive(car, f0, f1, (-1.8, 17.5, 0.0), (0.0, 25.5, 0.0), yaw0=180.0, yaw1=180.0)
    J.sit_ride_cart(f0, f1, (-1.8, 17.35, 0.34), (0.0, 25.35, 0.34), yaw=180.0)
    G.place(f0, (1.4, 20.0, 0.0), yaw=-90.0)
    G.react_pop(f0, f1, 'shock', look_at=(0.0, 25.0, 1.0))
    d.sfx(f0 + d.sec(0.55), 'whoosh', -1); d.sfx(f0 + d.sec(0.65), 'sparkle', -1)

    # 26 (1.6s): Low dramatic ramp-climb shot (`2:36` `step_20_shot_6.png`: `"Ow ow ow ow!"`) — sparks & speed up Orange Ramp!
    f0, f1 = d.add_shot(1.6, eye=(2.8, 34.0, 2.2), look=(0.0, 31.5, 1.95), fov=50.0, roll=-5.0, dof_fstop=3.4)
    G.park_offstage(f0, loc=(22.0, -22.0, -5.0))
    animate_car_drive(car, f0, f1, (0.0, 26.0, 0.15), (0.0, 37.2, 3.55), yaw0=180.0, yaw1=180.0, pitch0=-16.0, pitch1=-17.0)
    J.face_expr(f0, eye='panic_blue', mouth='scream', fx='sweat')
    J.sit_ride_cart(f0, f1, (0.0, 25.85, 0.50), (0.0, 37.05, 3.90), yaw=180.0)
    d.sfx(f0 + d.sec(0.15), 'slide_up', -1); d.sfx(f0 + d.sec(0.85), 'boing', -2)

    # 27 (1.8s): FULL CANNONBALL LAUNCH! Tiny JJ leaps clear from the soaring Race Car across the sky abyss!
    f0, f1 = d.add_shot(1.8, eye=(-4.4, 39.5, 4.6), look=(0.0, 39.5, 5.5), fov=52.0, roll=4.0, dof_fstop=4.0)
    animate_car_drive(car, f0, f1, (0.0, 37.2, 3.55), (1.4, 42.8, 1.8), yaw0=180.0, yaw1=230.0, pitch0=-16.0, pitch1=35.0, roll0=0.0, roll1=45.0)
    J.place(f0, (0.0, 37.2, 4.0), yaw=180.0)
    J.face_expr(f0, eye='wide_shock', mouth='scream', fx='exclaim')
    J.jump_to(f0, f1, (-0.4, 42.5, 6.2), height=2.2, end_yaw=180.0)
    d.sfx(f0 + d.sec(0.12), 'boing', -1); d.sfx(f0 + d.sec(0.42), 'scream', -2)

    # 28 (1.5s): Close-up on Tiny JJ soaring Superman-style through white clouds (`"Woohoo!!"`)!
    f0, f1 = d.add_shot(1.5, eye=(1.4, 43.8, 6.4), look=(-0.4, 42.0, 6.1), fov=42.0, roll=-6.0, dof_fstop=2.8)
    anim_hide(car['root'], f0, False)
    J.place(f0, (-0.4, 41.2, 6.0), yaw=180.0)
    J.face_expr(f0, eye='stars', mouth='happy_open', fx='none')
    J.love_float_drift(f0, f1, target_pos=(-0.4, 42.6, 6.1), end_yaw=180.0)
    d.sfx(f0 + d.sec(0.18), 'sparkle', -2); d.sfx(f0 + d.sec(0.45), 'whoosh', -3)

    # 29 (1.5s): Wait — JJ looks DOWN and realizes gravity still works! Eyes POP OUT!
    f0, f1 = d.shot_closeup(1.5, (-0.4, 42.6, 6.1), actor_yaw=180.0, scale=0.72,
                            fill=0.45, yaw_off=14.0, fov=38.0, roll=6.0, punch=0.12, punch_at=0.22, dof_fstop=2.2)
    J.place(f0, (-0.4, 42.6, 6.1), yaw=180.0)
    J.face_expr(f0, eye='popout', mouth='scream', fx='sweat')
    J.panic_scream(f0, f1, arms_wide=True, look_at=(-0.4, 44.0, 1.0), flap_mouth=True)
    d.sfx(f0 + d.sec(0.18), 'eye_pop', -1); d.sfx(f0 + d.sec(0.38), 'slide_down', -1)

    # 30 (1.6s): Back on the Ramp crest — Giant Girl winds up a titanic Olympic long-jump right after him!
    f0, f1 = d.add_shot(1.6, eye=(-4.2, 36.5, 4.2), look=(0.0, 34.5, 4.8), fov=52.0, roll=-4.0,
                        shake=0.26, shake_at=0.85, shake_dur=0.28, dof_fstop=3.8)
    J.park_offstage(f0, loc=(-22.0, -22.0, -5.0))
    G.place(f0, (0.0, 32.5, 2.4), yaw=180.0)
    G.face_expr(f0, eye='hearts', mouth='evil_grin', fx='hearts')
    G.jump_to(f0, f1, (0.0, 39.5, 5.8), height=2.8, end_yaw=180.0)
    d.sfx(f0 + d.sec(0.25), 'crash', -2); d.sfx(f0 + d.sec(0.85), 'boing', -1)

    # 31 (1.6s): Cliffhanger plunge! Tiny JJ plummets downward through the clouds toward the Glass Obby Island!
    f0, f1 = d.add_shot(1.6, eye=(2.2, 42.0, 4.8), look=(0.0, 42.0, 3.2), fov=48.0, roll=8.0, dof_fstop=3.4)
    G.park_offstage(f0, loc=(22.0, -22.0, -5.0))
    J.place(f0, (0.0, 42.0, 5.6), yaw=180.0)
    J.face_expr(f0, eye='panic_blue', mouth='scream', fx='sweat')
    J.knockback_tumble(f0, f1, land_pos=(0.0, 42.0, 1.4), end_yaw=180.0)
    d.sfx(f0 + d.sec(0.15), 'scream', -2); d.sfx(f0 + d.sec(0.95), 'note/bassattack', -2)

    music = [
        (0.0, 32.0, 'Hyperfun', -8.5),
        (32.0, 56.0, 'Run Amok', -8.5),
    ]
    return save_and_render_act('act2', d, music, width=width, height=height, samples=samples, render_video=render_video, stage=stage)


if __name__ == '__main__':
    w = int(os.environ.get('ACT_W', '1280'))
    h = int(os.environ.get('ACT_H', '720'))
    s = int(os.environ.get('ACT_SAMPLES', '6'))
    rv = os.environ.get('ACT_RENDER', '1') != '0'
    build_act2(width=w, height=h, samples=s, render_video=rv)
