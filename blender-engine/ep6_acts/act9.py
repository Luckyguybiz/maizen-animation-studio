"""Act 9 (~36s, 16 Ligabka Blender shots): ESCAPE GATE UNLOCKED, VICTORY CAKE PICNIC, FIREWORKS, COOKIE RACE & CLASSIC LIGABKA STINGER!!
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
from blender_engine.world import make_heart_3d, make_comic_text, make_star_3d, make_giant_cookie
from blender_engine.rig import spawn_jj, spawn_mikey, spawn_love_sister, spawn_guard, spawn_wolf_warden
from blender_engine.anim import Director, anim_hide, anim_pop_in
from blender_engine.motion import ActorMotion


def build_act9(width=1280, height=720, samples=6, render_video=True):
    scene = reset_scene(fps=60, width=width, height=height, samples=samples, motion_blur=False)
    mats = MaterialLibrary('ligabka-clean')
    props = build_sunlit_courtyard(mats)
    stage = props['stage']

    jj = spawn_jj(mats, 'JJ')
    mikey = spawn_mikey(mats, 'Mikey')
    sis = spawn_love_sister(mats, 'SisterCured', police=False, cured=True)
    guard = spawn_guard(mats, 'Guard')
    wolf = spawn_wolf_warden(mats, 'WolfFriendly', scale=1.18)
    for ac in (jj, mikey, sis, guard, wolf):
        stage.register_actor(ac, radius=0.31, height=1.90)

    d = Director(scene, fps=60)
    J = ActorMotion(jj, stage, d, fps=60)
    M = ActorMotion(mikey, stage, d, fps=60)
    S = ActorMotion(sis, stage, d, fps=60)
    G = ActorMotion(guard, stage, d, fps=60)
    W = ActorMotion(wolf, stage, d, fps=60)

    gate_l = props['gate_l']; gate_r = props['gate_r']
    key = props['key']
    anim_hide(props['crystal'], 1, False)
    anim_hide(props['tnt'], 1, False)
    anim_hide(props['slime'], 1, False)

    fw1 = make_star_3d(mats, loc=(-3.5, 16.0, 7.5), scale=1.45, name='FWStar1')
    fw2 = make_star_3d(mats, loc=(3.8, 17.5, 8.2), scale=1.65, name='FWStar2')
    fw3 = make_star_3d(mats, loc=(0.0, 19.5, 9.0), scale=1.80, name='FWStar3')
    race_c1 = make_giant_cookie(mats, (-1.1, 17.7, 0.92), scale=0.80, name='RaceCookieW')
    race_c2 = make_giant_cookie(mats, (1.1, 17.7, 0.92), scale=0.80, name='RaceCookieG')
    tiny_heart = make_heart_3d(mats, loc=(0.0, 17.7, 1.55), scale=0.35, color=(1.0, 0.04, 0.42), emission=3.0, name='StingerHeart')
    txt_esc = make_comic_text(mats, 'ESCAPED!!', (0.0, 12.0, 2.5), size=0.58, color=(0.32, 1.0, 0.48), name='TxtEscaped')
    txt_yum = make_comic_text(mats, 'YUM!!', (0.0, 16.6, 2.3), size=0.52, color=(1.0, 0.92, 0.16), name='TxtYum9')
    txt_ohno = make_comic_text(mats, 'OH NO!!', (-1.5, 17.0, 1.6), size=0.52, color=(1.0, 0.22, 0.56), name='TxtStinger')
    for o in (fw1, fw2, fw3, tiny_heart, txt_esc, txt_yum, txt_ohno):
        anim_hide(o, 1, False)

    gate_l.rotation_euler = (0, 0, 0); gate_r.rotation_euler = (0, 0, math.pi)
    J.place(1, (0.0, 7.2, 0.0), yaw=180.0, hold_before=False)
    M.place(1, (1.1, 6.2, 0.0), yaw=180.0, hold_before=False)
    S.place(1, (-1.1, 6.2, 0.0), yaw=180.0, hold_before=False)
    G.place(1, (2.6, 17.5, 0.0), yaw=-65.0, hold_before=False)
    G.face_expr(1, eye='normal', mouth='happy_open', fx='none')
    W.place(1, (-2.8, 17.5, 0.0), yaw=65.0, hold_before=False)
    W.face_expr(1, eye='normal', mouth='happy_open', fx='none')

    # SHOT 1 (1.8s): Close hero insert — JJ turns the sparkling GOLDEN KEY in the Escape Gate lock!
    f0, f1 = d.add_shot(1.8, eye=(-1.8, 5.4, 1.65), look=(0.0, 8.2, 1.75), fov=44, roll=-4)
    J.face_expr(f0, eye='stars', mouth='happy_open', fx='none')
    J.react_pop(f0, f1, 'point_excite', look_at=(0.0, 8.0, 1.75))
    key.location = (0.0, 8.0, 1.75); key.rotation_euler = (0, 0, 0)
    key.keyframe_insert('location', frame=f0); key.keyframe_insert('rotation_euler', frame=f0)
    key.rotation_euler = (0, 1.57, 0); key.keyframe_insert('rotation_euler', frame=f0 + 48)
    d.sfx(f0 + 36, 'random/click', -1); d.sfx(f0 + 48, 'tada', -1)

    # SHOT 2 (2.2s): MAJESTIC REVEAL — BOTH TOWERING ESCAPE GATES SWING WIDE OPEN (`ESCAPED!!`)!
    f0, f1 = d.add_shot(2.2, eye=(0.0, 3.0, 1.85), look=(0.0, 14.0, 2.25), fov=54, roll=0,
                        eye_end=(0.0, 6.8, 1.85))
    anim_hide(key, f0, False)
    gate_l.rotation_euler = (0, 0, 0); gate_l.keyframe_insert('rotation_euler', frame=f0 + 4)
    gate_l.rotation_euler = (0, 0, 1.48); gate_l.keyframe_insert('rotation_euler', frame=f0 + 68)
    gate_r.rotation_euler = (0, 0, math.pi); gate_r.keyframe_insert('rotation_euler', frame=f0 + 4)
    gate_r.rotation_euler = (0, 0, math.pi - 1.48); gate_r.keyframe_insert('rotation_euler', frame=f0 + 68)
    J.place(f0, (-1.0, 6.8, 0.0), yaw=180.0)
    J.walk_path(f0 + 28, f1, [(-1.0, 12.2, 0.0)], style='run', end_yaw=180.0)
    M.place(f0, (1.0, 6.8, 0.0), yaw=180.0)
    M.walk_path(f0 + 28, f1, [(1.0, 12.2, 0.0)], style='run', end_yaw=180.0)
    S.place(f0, (0.0, 6.2, 0.0), yaw=180.0)
    S.walk_path(f0 + 32, f1, [(0.0, 11.4, 0.0)], style='walk', end_yaw=180.0)

    d.sfx(f0 + 8, 'door_open', -1); d.sfx(f0 + 48, 'tada', -1)

    # SHOT 3 (1.9s): Joyful Victory Dance outside the fortress in golden sunlight!
    f0, f1 = d.add_shot(1.9, eye=(0.0, 16.5, 1.65), look=(0.0, 12.0, 1.45), fov=49, roll=0)
    J.place(f0, (-1.2, 12.0, 0.0), yaw=180.0); J.face_expr(f0, eye='normal', mouth='happy_open', fx='none')
    J.cheer_dance(f0, f1)
    M.place(f0, (1.2, 12.0, 0.0), yaw=180.0); M.face_expr(f0, eye='stars', mouth='happy_open', fx='none')
    M.cheer_dance(f0, f1)
    S.place(f0, (0.0, 11.6, 0.0), yaw=180.0); S.face_expr(f0, eye='normal', mouth='happy_open', fx='none')
    S.cheer_dance(f0, f1)
    d.sfx(f0 + 12, 'boing', -4); d.sfx(f0 + 32, 'giggle', -3)

    # SHOT 4 (1.8s): GOLDEN CELEBRATION FIREWORKS burst over the cherry trees!
    f0, f1 = d.add_shot(1.8, eye=(0.0, 9.5, 1.85), look=(0.0, 17.5, 7.6), fov=52, roll=0)
    anim_pop_in(fw1, f0 + 12, f1, loc=(-3.5, 16.0, 7.5), scale=3.2)
    anim_pop_in(fw2, f0 + 36, f1, loc=(3.8, 17.5, 8.2), scale=3.6)
    anim_pop_in(fw3, f0 + 60, f1, loc=(0.0, 19.5, 9.0), scale=4.0)
    d.sfx(f0 + 12, 'random/explode1', -3); d.sfx(f0 + 36, 'tada', -2); d.sfx(f0 + 60, 'tada', -2)

    # SHOT 5 (2.0s): SUNNY VICTORY CAKE PICNIC!! Everyone cheers around the oak picnic table!
    f0, f1 = d.add_shot(2.0, eye=(0.0, 13.0, 2.15), look=(0.0, 17.4, 1.35), fov=49, roll=0)
    J.place(f0, (-1.6, 15.8, 0.0), yaw=145.0); J.cheer_dance(f0, f1)
    M.place(f0, (0.0, 15.8, 0.0), yaw=180.0); M.star_amazed_bounce(f0, f1)
    S.place(f0, (1.6, 15.8, 0.0), yaw=-145.0); S.cheer_dance(f0, f1)
    G.place(f0, (2.4, 17.5, 0.0), yaw=-85.0); G.cheer_dance(f0, f1)
    W.place(f0, (-2.5, 17.5, 0.0), yaw=85.0); W.cheer_dance(f0, f1)
    d.sfx(f0 + 8, 'sparkle', -3); d.sfx(f0 + 48, 'villager', -4)

    # SHOT 6 (1.8s): FUNNY COOKIE-EATING RACE! Wolf & Guard chomp giant cookies (`YUM!!`)!
    eye6 = (-2.4, 14.2, 1.55)
    f0, f1 = d.add_shot(1.8, eye=eye6, look=(-0.6, 17.4, 1.35), fov=47, roll=-4)
    W.place(f0, (-2.3, 17.5, 0.0), yaw=95.0); W.face_expr(f0, eye='stars', mouth='happy_open', fx='none')
    W.eat_chomp(f0, f1, chomps=4)
    G.place(f0, (2.3, 17.5, 0.0), yaw=-95.0); G.face_expr(f0, eye='stars', mouth='happy_open', fx='none')
    G.eat_chomp(f0, f1, chomps=4)

    d.sfx(f0 + 48, 'giggle', -3)

    # SHOT 7 (1.7s): *GULP!* Both cookies vanish -> Wolf & Guard cheer joyfully!
    f0, f1 = d.add_shot(1.7, eye=(2.4, 14.2, 1.55), look=(0.4, 17.4, 1.35), fov=47, roll=4)
    anim_hide(race_c1, f0 + 28, False); anim_hide(race_c2, f0 + 36, False)
    W.cheer_dance(f0, f1); G.cheer_dance(f0, f1)
    d.sfx(f0 + 56, 'tada', -4)

    # SHOT 8 (1.7s): JJ & cured JJ Sister laugh warmly watching their friends!
    f0, f1 = d.add_shot(1.7, eye=(0.0, 19.6, 1.52), look=(0.0, 15.8, 1.48), fov=46, roll=0)
    J.place(f0, (-1.5, 15.8, 0.0), yaw=165.0); J.face_expr(f0, eye='normal', mouth='happy_open', fx='none')
    J.cheer_dance(f0, f1)
    S.place(f0, (1.5, 15.8, 0.0), yaw=-165.0); S.face_expr(f0, eye='normal', mouth='happy_open', fx='none')
    S.cheer_dance(f0, f1)
    d.sfx(f0 + 12, 'giggle', -3)

    # SHOT 9 (1.8s): Close-up on Mikey's HUGE STAR EYES bouncing over the Giant Victory Cake!
    f0, f1 = d.add_shot(1.8, eye=(1.4, 19.2, 1.55), look=(0.0, 15.8, 1.35), fov=46, roll=-5)
    M.place(f0, (0.0, 15.8, 0.0), yaw=180.0)
    M.face_expr(f0, eye='stars', mouth='happy_open', fx='none')
    M.star_amazed_bounce(f0, f1, look_at=(0.0, 17.7, 1.4))
    d.sfx(f0 + 16, 'giggle', -3)

    # SHOT 10 (1.9s): *WAIT A SECOND!* Out of the frosting pops ONE TINY GLOWING PINK HEART!!
    f0, f1 = d.add_shot(1.9, eye=(1.8, 14.8, 2.05), look=(0.0, 17.7, 1.60), fov=40, roll=6, fov_end=38)
    anim_pop_in(tiny_heart, f0 + 24, f1, loc=(0.0, 17.7, 1.85), scale=0.65)
    tiny_heart.location = (0.0, 17.7, 1.85); tiny_heart.keyframe_insert('location', frame=f0 + 36)
    tiny_heart.location = (0.0, 16.0, 1.72); tiny_heart.keyframe_insert('location', frame=f1)
    d.sfx(f0 + 24, 'heart_chime', -1); d.sfx(f0 + 48, 'note/bell', -2)

    # SHOT 11 (1.8s): *POP!!* Tiny heart boops Mikey's nose -> INSTANT GLOWING PINK HEART EYES & LEVITATION!!
    f0, f1 = d.add_shot(1.8, eye=(0.0, 13.8, 1.65), look=(0.0, 15.8, 1.65), fov=47, roll=-6,
                        fov_end=38, shake=0.17, shake_at=0.25, shake_dur=0.25)
    anim_hide(tiny_heart, f0 + 16, False)
    M.place(f0, (0.0, 15.8, 0.0), yaw=0.0)
    M.react_pop(f0, f0 + 14, 'shock')
    M.face_expr(f0 + 16, eye='hearts', mouth='evil_grin', fx='hearts')
    M.love_float_drift(f0 + 16, f1, target_pos=(0.0, 15.8, 0.45), end_yaw=0.0)
    d.sfx(f0 + 16, 'eye_pop', -1); d.sfx(f0 + 20, 'heart_chime', -1); d.sfx(f0 + 36, 'note/bassattack', -2)

    # SHOT 12 (1.6s): JJ & cured JJ Sister panic in synchronized bulging POP-OUT SHOCK!
    f0, f1 = d.add_shot(1.6, eye=(0.0, 19.2, 1.55), look=(-0.2, 15.8, 1.55), fov=49, roll=5)
    J.face_expr(f0, eye='popout', mouth='scream', fx='sweat'); J.panic_scream(f0, f1, arms_wide=False, flap_mouth=True)
    S.face_expr(f0, eye='popout', mouth='scream', fx='exclaim'); S.panic_scream(f0, f1, arms_wide=False, flap_mouth=True)
    d.sfx(f0 + 8, 'gasp', -1)

    # SHOT 13 (1.6s): Friendly Wolf & Guard slowly back away FACING Mikey!
    f0, f1 = d.add_shot(1.6, eye=(0.0, 13.8, 1.48), look=(0.0, 17.5, 1.45), fov=49, roll=-4)
    W.place(f0, (-2.3, 17.5, 0.0), yaw=35.0)
    W.face_expr(f0, eye='wide_shock', mouth='gasp_o', fx='sweat')
    W.walk_path(f0, f1, [(-4.6, 19.0, 0.0)], style='sneak', face_yaw=35.0)
    G.place(f0, (2.3, 17.5, 0.0), yaw=-35.0)
    G.face_expr(f0, eye='wide_shock', mouth='gasp_o', fx='sweat')
    G.walk_path(f0, f1, [(4.6, 19.0, 0.0)], style='sneak', face_yaw=-35.0)
    d.sfx(f0 + 12, 'gasp', -2)

    # SHOT 14 (1.9s): WIDE COMEDY CHASE ACROSS SUNLIT MEADOW!! Love-Mikey floats chasing screaming JJ!!
    f0, f1 = d.add_shot(1.9, eye=(0.0, 10.6, 2.35), look=(0.0, 15.8, 1.35), fov=52, roll=5)
    J.place(f0, (-1.6, 15.8, 0.0), yaw=-55.0)
    J.walk_path(f0, f1, [(-4.8, 13.8, 0.0)], style='run', end_yaw=180.0)
    M.place(f0, (0.0, 15.8, 0.45), yaw=-65.0)
    M.love_float_drift(f0, f1, target_pos=(-3.0, 14.2, 0.50), end_yaw=-65.0)
    S.place(f0, (1.6, 15.8, 0.0), yaw=-45.0)
    S.face_expr(f0, eye='normal', mouth='happy_open', fx='none')
    S.cheer_dance(f0, f1)
    d.sfx(f0 + 8, 'scream', -2); d.sfx(f0 + 36, 'heart_chime', -2)

    # SHOT 15 (1.7s): Cured JJ Sister giggles cheering straight into the camera!
    f0, f1 = d.add_shot(1.7, eye=(1.6, 13.6, 1.52), look=(1.6, 15.8, 1.52), fov=42, roll=-4)
    S.place(f0, (1.6, 15.8, 0.0), yaw=0.0)
    S.face_expr(f0, eye='normal', mouth='tongue_silly', fx='none')
    S.cheer_dance(f0, f1)
    d.sfx(f0 + 12, 'giggle', -2)

    # SHOT 16 (2.2s): CLASSIC LIGABKA FUNNY STINGER!! Floating Love-Mikey lunges -> JJ screams into wide lens (`OH NO!!`)!
    eye16 = (-4.8, 16.0, 1.55)
    f0, f1 = d.add_shot(2.2, eye=eye16, look=(-4.8, 13.8, 1.58), fov=54, roll=-7,
                        fov_end=38, shake=0.25, shake_at=0.35, shake_dur=1.2)
    J.place(f0, (-4.8, 13.8, 0.0), yaw=180.0)
    J.face_expr(f0, eye='popout', mouth='scream', fx='sweat')
    J.panic_scream(f0, f1, arms_wide=True, look_at=eye16, flap_mouth=True)
    M.place(f0, (-2.8, 13.8, 0.45), yaw=-90.0)
    M.love_float_drift(f0, f1, target_pos=(-3.9, 13.8, 0.50), end_yaw=-90.0)

    d.sfx(f0 + 12, 'scream', -1); d.sfx(f0 + 84, 'note/bassattack', -1)

    music = [
        (0.0, 18.0, 'Life of Riley', -8.5),
        (18.0, 34.0, 'Monkeys Spinning Monkeys', -8.5),
    ]
    return save_and_render_act('act9', d, music, width=width, height=height, samples=samples, render_video=render_video, stage=stage)


if __name__ == '__main__':
    w = int(os.environ.get('ACT_W', '1280'))
    h = int(os.environ.get('ACT_H', '720'))
    s = int(os.environ.get('ACT_SAMPLES', '6'))
    rv = os.environ.get('ACT_RENDER', '1') != '0'
    build_act9(width=w, height=h, samples=s, render_video=rv)
