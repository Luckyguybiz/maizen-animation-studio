"""Probe of the Blender way (coordinator, 3 Dec 2026): ten seconds, one dive with a grab, close.

The vampire sister sees JJ in the yard, tips into a dive, flares and takes him under the arms, and carries him off.
Same world, skins and flat faces as the sancho minute m01; JJ's two takes. Cameras as Takuto shoots: low and high
angles, a dutch, very close, a foreground shoulder, a dust burst and a shake on the contact, cuts on the action;
no orbit, no camera glued to a hero.

  blender -b --factory-startup -P probe.py -- <out dir> [--frames 30,90,160] [--samples 8]

Without --frames: every frame to <out dir>/f_####.png (ffmpeg joins them with the takes).
"""
import math
import os
import random
import sys

import bpy
from mathutils import Euler, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import HERE, LIB, load_engine

load_engine()
from blender_engine.render_setup import reset_scene, MaterialLibrary
from blender_engine.sancho_cast import SanchoHero, to_blender
from blender_engine.sancho_world import load_zone, load_clouds, noon, outdoor, load_hills
from blender_engine.anim import look_quat, anim_hide

# the look measured against the reference (light-ref.py --check: brightness 123, saturation 0.55, dark 0.4%)
for _k, _v in {
    'SKY': '2.4', 'EXPO': '-0.5', 'LIFT': '0.03', 'SAT': '1.15', 'HAZE': '0.5', 'ZONE_FILL': '0.06',
}.items():
    os.environ.setdefault(_k, _v)

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = argv[0] if argv else os.path.join(HERE, 'probe')
FRAMES = [int(v) for v in argv[argv.index('--frames') + 1].split(',')] if '--frames' in argv else None
SAMPLES = int(argv[argv.index('--samples') + 1]) if '--samples' in argv else 8
os.makedirs(OUT, exist_ok=True)

FPS = 30
END = 296
scene = reset_scene(fps=FPS, width=1280, height=720, samples=SAMPLES)
scene.frame_start, scene.frame_end = 1, END
if hasattr(scene.render, 'use_motion_blur'):
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.5
scene.view_settings.exposure = float(os.environ['EXPO'])         # the reference's noon band (light-ref.py: brightness 103-126, saturation 0.46-0.57)
noon(scene)
TOWN = os.path.join(HERE, 'cache', 'town.npz')       # crop_world.py ../lib town cache/town.npz --box -400,400,-400,400
load_zone(TOWN, os.path.join(HERE, 'atlas.png'), fill=float(os.environ.get('ZONE_FILL', '0.06')))
load_clouds(os.path.join(LIB, 'zones', 'town.json'), (-900, 900, -900, 900))
if not os.environ.get("NOHILLS"):
    load_hills((0.0, 0.0))
outdoor(scene, haze=float(os.environ.get('HAZE', '0.5')), sky_light=float(os.environ.get('SKY', '1.0')),
        lift=float(os.environ.get('LIFT', '0')), sat=float(os.environ.get('SAT', '1.0')))
mats = MaterialLibrary('ligabka-clean')

jj = SanchoHero('JJ', LIB, 'jj', mats, faces=['calm', 'fear'], face='calm')
mik = SanchoHero('MIK', LIB, 'mikey', mats, faces=['calm', 'worry'], face='calm')
sis = SanchoHero('SISV', LIB, 'jj_sister_vampire', mats, faces=['smug', 'anger'], face='smug')

R = math.radians
J = Vector(to_blender((57, 0, -5)))          # JJ's place in the yard, facing +X (sancho yaw -90)
YAW = 90.0                                   # the rig's yaw that faces +X
CONTACT = 156                                # the hands under the arms
LIFT_END = 204


def lin(ch, f, bones):
    for bn, (rx, ry, rz) in bones.items():
        ch.ch.bone(f, bn, rx, ry, rz, interp='LINEAR')


def ease(ch, f, bones, back=1.2):
    for bn, (rx, ry, rz) in bones.items():
        ch.ch.bone(f, bn, rx, ry, rz, interp='BACK', easing='EASE_OUT', back=back)


def root(ch, f, loc, yaw, pitch=0.0, roll=0.0):
    ch.ch.set_root(f, loc=tuple(loc), yaw=yaw, pitch=pitch, roll=roll, interp='LINEAR')


STAND = {'pelvis': (0, 0, 0), 'torso': (0, 0, 0), 'head': (0, 0, 0),
         'arm_r_up': (4, 0, -5), 'arm_r_low': (8, 0, 0), 'arm_l_up': (4, 0, 5), 'arm_l_low': (8, 0, 0),
         'leg_r_up': (0, 0, 0), 'leg_r_low': (0, 0, 0), 'leg_l_up': (0, 0, 0), 'leg_l_low': (0, 0, 0)}

# ------------------------------------------------------------------ Mikey: beside JJ, still (no line, no reason to move)
mik.place(1, (60.25, -7.375), 126)            # north of JJ, facing him
lin(mik, 1, STAND)
mik.face_at(1, 'calm')
mik.face_at(20, 'worry')

# ------------------------------------------------------------------ JJ on the ground: hears it, looks up
root(jj, 1, J, YAW)
lin(jj, 1, STAND)
jj.ch.bone(4, 'head', 0, 0, 0, interp='LINEAR')
ease(jj, 9, {'head': (-24, 0, 0), 'torso': (-6, 0, 0)})            # the head snaps up to the screech
jj.face_at(9, 'fear')
LINE1 = (12, 12 + round(1.67 * FPS))
jj.talk(*LINE1)
jj.blink(70)
lin(jj, 100, {'head': (-24, 0, 0), 'torso': (-6, 0, 0)})
ease(jj, 112, {'head': (-6, 0, 0), 'torso': (0, 0, 0)})            # looks back down, toward Mikey: doesn't see her come
lin(jj, CONTACT - 1, {'head': (-6, 0, 0), 'torso': (0, 0, 0), 'arm_r_up': (4, 0, -5), 'arm_l_up': (4, 0, 5),
                      'arm_r_low': (8, 0, 0), 'arm_l_low': (8, 0, 0), 'leg_r_up': (0, 0, 0), 'leg_l_up': (0, 0, 0),
                      'leg_r_low': (0, 0, 0), 'leg_l_low': (0, 0, 0)})
root(jj, CONTACT - 1, J, YAW)

# ------------------------------------------------------------------ the sister: hangs high, tips into the dive, flares, grabs
OFF = Vector((0.0, -0.50, -0.74))            # JJ's root in her frame while carried (forward -Y, down)


def carried(s_loc, pitch):
    m = Euler((R(pitch), 0.0, R(YAW)), 'XYZ').to_matrix()
    return Vector(s_loc) + m @ OFF


G = J - (Euler((R(10), 0, R(YAW)), 'XYZ').to_matrix() @ OFF)   # her root at the contact (pitch 10)
P0 = J + Vector((-11.0, 3.5, 7.5))           # high in the sky behind JJ
P1 = J + Vector((-6.5, 1.8, 3.6))
P2 = G + Vector((-1.6, 0.3, 0.9))


CEN = Vector((0.0, 0.0, 1.0))               # her body's middle over the root (the feet): the dive turns about it


def mat(pitch):
    return Euler((R(pitch), 0.0, R(YAW)), 'XYZ').to_matrix()


def bez(t):
    a, b, c, d = P0 + CEN, P1 + CEN, P2 + CEN, G + mat(10) @ CEN
    u = 1 - t
    return a * u ** 3 + b * 3 * u * u * t + c * 3 * u * t * t + d * t ** 3


DIVE0, DIVE1 = 84, CONTACT
for f in range(1, DIVE0 + 1):              # hanging, a slow drift; she turns her head down to him
    root(sis, f, P0 + Vector((0, 0, 0.05 * math.sin(f / 18))), YAW, 0.0)
SIS_HANG = dict(STAND, **{'arm_r_up': (14, 0, -18), 'arm_l_up': (14, 0, 18), 'leg_r_low': (12, 0, 0),
                          'leg_l_low': (12, 0, 0), 'head': (20, 0, 0)})
lin(sis, 1, SIS_HANG)
lin(sis, 64, SIS_HANG)
sis.face_at(66, 'anger')
SIS_DIVE = {'pelvis': (0, 0, 0), 'torso': (0, 0, 0), 'head': (-35, 0, 0),
            'arm_r_up': (165, 0, -8), 'arm_r_low': (6, 0, 0), 'arm_l_up': (165, 0, 8), 'arm_l_low': (6, 0, 0),
            'leg_r_up': (-6, 0, -2), 'leg_r_low': (8, 0, 0), 'leg_l_up': (-6, 0, 2), 'leg_l_low': (8, 0, 0)}
ease(sis, 80, SIS_DIVE, back=1.4)          # the tip: arms over the head, legs together
for f in range(DIVE0, DIVE1 + 1):
    t = (f - DIVE0) / (DIVE1 - DIVE0)
    s = t * t * (2.2 - 1.2 * t) if t < 0.9 else 1 - (1 - t) ** 2 * 7.9   # speeds up; the flare brakes the last frames
    s = min(1.0, max(0.0, s))
    p = bez(s)
    if f < DIVE1 - 8:
        pitch = 20 + 58 * min(1.0, (f - DIVE0) / 10)                     # tips over to 78
    else:
        pitch = 78 - 68 * ((f - (DIVE1 - 8)) / 8)                        # the flare: upright to 10
    root(sis, f, p - mat(pitch) @ CEN, YAW, pitch)
lin(sis, DIVE1 - 8, SIS_DIVE)
SIS_GRAB = {'pelvis': (0, 0, 0), 'torso': (0, 0, 0), 'head': (-16, 0, 0),
            'arm_r_up': (34, 0, 8), 'arm_r_low': (30, 0, 0), 'arm_l_up': (34, 0, -8), 'arm_l_low': (30, 0, 0),
            'leg_r_up': (24, 0, -4), 'leg_r_low': (40, 0, 0), 'leg_l_up': (10, 0, 4), 'leg_l_low': (26, 0, 0)}
ease(sis, DIVE1, SIS_GRAB, back=1.1)
sis.face_at(DIVE1, 'smug')

# ------------------------------------------------------------------ the carry: up and away, JJ kicks
JJ_HELD = {'pelvis': (0, 0, 0), 'torso': (-4, 0, 0), 'head': (-10, 0, 0),
           'arm_r_up': (62, 0, -62), 'arm_r_low': (30, 0, 0), 'arm_l_up': (62, 0, 62), 'arm_l_low': (30, 0, 0),
           'leg_r_up': (24, 0, -6), 'leg_r_low': (40, 0, 0), 'leg_l_up': (-10, 0, 6), 'leg_l_low': (20, 0, 0)}
ease(jj, CONTACT + 3, JJ_HELD, back=1.6)  # the jolt of the grab: arms fling up, legs leave the ground
jj.face_at(CONTACT, 'fear')
LINE2 = (214, 214 + round(2.48 * FPS))
jj.talk(*LINE2)
for i, f in enumerate(range(CONTACT + 12, END + 1, 7)):               # the kicking: a leg after a leg
    a = 1 if i % 2 == 0 else -1
    jj.ch.bone(f, 'leg_r_up', 30 * a, 0, -6, interp='SINE', easing='EASE_IN_OUT')
    jj.ch.bone(f, 'leg_r_low', 50 if a > 0 else 18, interp='SINE', easing='EASE_IN_OUT')
    jj.ch.bone(f, 'leg_l_up', -30 * a, 0, 6, interp='SINE', easing='EASE_IN_OUT')
    jj.ch.bone(f, 'leg_l_low', 18 if a > 0 else 50, interp='SINE', easing='EASE_IN_OUT')

A1 = G + Vector((3.4, 0.4, 3.4))
A2 = G + Vector((10.0, 1.0, 6.0))
for f in range(CONTACT, END + 1):
    if f <= CONTACT + 5:                       # the catch: she sags with his weight
        p, pitch = G + Vector((0.12 * (f - CONTACT) / 5, 0, -0.12 * math.sin(math.pi * (f - CONTACT) / 5))), 10
    elif f <= LIFT_END:
        t = (f - CONTACT - 5) / (LIFT_END - CONTACT - 5)
        p, pitch = G.lerp(A1, t * t), 10 + 14 * t
    else:
        t = (f - LIFT_END) / (END - LIFT_END)
        p, pitch = A1.lerp(A2, t * (0.6 + 0.4 * t) / 1.0), 24
    root(sis, f, p, YAW, pitch)
    if f > CONTACT:
        root(jj, f, carried(p, pitch), YAW, pitch)
# her wings are her cape: she beats it with the legs, slow, after the lift
for i, f in enumerate(range(CONTACT + 18, END + 1, 12)):
    a = 1 if i % 2 == 0 else -1
    sis.ch.bone(f, 'leg_r_up', 20 + 14 * a, 0, -4, interp='SINE', easing='EASE_IN_OUT')
    sis.ch.bone(f, 'leg_l_up', 20 - 14 * a, 0, 4, interp='SINE', easing='EASE_IN_OUT')

# ------------------------------------------------------------------ the dust of the contact and a puff
rng = random.Random(7)
dust_m = bpy.data.materials.new('Dust')
dust_m.use_nodes = True
db = dust_m.node_tree.nodes['Principled BSDF']
db.inputs['Base Color'].default_value = (0.42, 0.33, 0.22, 1)
puff_m = bpy.data.materials.new('Puff')
puff_m.use_nodes = True
pb = puff_m.node_tree.nodes['Principled BSDF']
pb.inputs['Base Color'].default_value = (0.78, 0.78, 0.76, 1)
if 'Emission Color' in pb.inputs:
    pb.inputs['Emission Color'].default_value = (1, 1, 1, 1)
    pb.inputs['Emission Strength'].default_value = 0.25


def particle(mat, size, p0, v, f0, life, grav=9.0, grow=1.0):
    bpy.ops.mesh.primitive_cube_add(size=size, location=tuple(p0))
    o = bpy.context.active_object
    o.data.materials.append(mat)
    o.visible_shadow = False
    anim_hide(o, 1, False)                     # (the helper shows a new object at frame 1 otherwise)
    anim_hide(o, f0, True)
    for k in range(life + 1):
        t = k / FPS
        p = Vector(p0) + v * t + Vector((0, 0, -0.5 * grav * t * t))
        p.z = max(p.z, Vector(p0).z - 0.02)
        o.location = p
        o.rotation_euler = (t * 3, t * 2, t * 4)
        s = (1 + (grow - 1) * k / life) * (1 - (k / life) ** 3)
        o.scale = (s, s, s)
        for dp in ('location', 'rotation_euler', 'scale'):
            o.keyframe_insert(dp, frame=f0 + k)
    anim_hide(o, f0 + life + 1, False)


for i in range(26):
    a = rng.uniform(0, 2 * math.pi)
    sp = rng.uniform(1.2, 3.2)
    particle(dust_m, rng.uniform(0.06, 0.13), J + Vector((math.cos(a) * 0.3, math.sin(a) * 0.3, 0.05)),
             Vector((math.cos(a) * sp, math.sin(a) * sp, rng.uniform(1.0, 3.0))), CONTACT + rng.randint(0, 2),
             rng.randint(14, 24))
for i in range(14):
    a = rng.uniform(0, 2 * math.pi)
    particle(puff_m, rng.uniform(0.15, 0.24), J + Vector((math.cos(a) * 0.7, math.sin(a) * 0.7, rng.uniform(0.2, 1.4))),
             Vector((math.cos(a) * 1.6, math.sin(a) * 1.6, 0.6)), CONTACT - 1, rng.randint(10, 15), grav=0.0, grow=1.8)

# ------------------------------------------------------------------ cameras: one per shot, cut by markers
def camera(name, f0, eye, look, fov=50, roll=0.0, moves=None, shake=None):
    d = bpy.data.cameras.new(name)
    d.sensor_fit = 'VERTICAL'
    d.angle_y = R(fov)
    d.clip_start = 0.05
    c = bpy.data.objects.new(name, d)
    scene.collection.objects.link(c)
    keys = [(f0, eye, look, roll)] + list(moves or [])
    for f, e, l, r in keys:
        c.location = Vector(e)
        c.rotation_euler = look_quat(tuple(e), tuple(l), r)
        c.keyframe_insert('location', frame=f)
        c.keyframe_insert('rotation_euler', frame=f)
    if shake:
        fs, n, amp = shake
        e0 = Vector(keys[-1][1])
        for k in range(n + 1):
            f = fs + k
            dec = (1 - k / n) ** 2
            c.location = e0 + Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))) * amp * dec
            c.keyframe_insert('location', frame=f)
    if c.animation_data and c.animation_data.action:
        for fc in c.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = 'BEZIER'
                kp.easing = 'AUTO'
    m = scene.timeline_markers.new(name, frame=f0)
    m.camera = c
    return c


H = J + Vector((0, 0, 2.0))                  # JJ's face (the head is 1.25)
# S1: very close, from below; Mikey's shoulder dark in the foreground
camera('S1', 1, J + Vector((1.85, 0.25, 1.0)), H + Vector((0, 0, 0.2)), fov=44, roll=-4)
# S2: from the ground looking up: the sister high in the sky tips into the dive (high angle up, a dutch)
camera('S2', 61, J + Vector((-1.4, -0.4, 1.2)), P0 + Vector((0, 0, 1.0)), fov=17, roll=8)
# S3: in front of JJ, low; he fills the foreground, she dives in behind him and grows
camera('S3', 106, J + Vector((2.1, -2.0, 1.05)), J + Vector((-2.6, 1.9, 2.7)), fov=50, roll=-3)
# S4: side, close on the grab; the dust; a shake on the contact; a tilt up as they lift
S4E = J + Vector((1.9, -2.5, 1.3))
camera('S4', 151, S4E, J + Vector((-0.2, 0, 1.75)), fov=46,
       moves=[(CONTACT + 6, S4E, J + Vector((-0.2, 0, 1.75)), 0),
              (LIFT_END, S4E, J + Vector((1.6, 0.2, 3.4)), 2)],
       shake=(CONTACT, 10, 0.09))
# S5: from below, a dutch: they fly over, he kicks and yells
MID = (A1 + A2) * 0.5
camera('S5', LIFT_END + 1, MID + Vector((-1.0, -3.4, -2.0)), MID + Vector((-0.6, 0, 0.6)), fov=52, roll=8)
scene.camera = bpy.data.objects['S1']

scene.render.image_settings.file_format = 'PNG'
frames = FRAMES or list(range(1, END + 1))
for f in frames:
    scene.frame_set(f)
    for m in sorted(scene.timeline_markers, key=lambda m: m.frame):
        if m.frame <= f:
            scene.camera = m.camera
    if '--cam' in argv:                       # a look from elsewhere (relative to JJ's place), to check the staging
        v = [float(x) for x in argv[argv.index('--cam') + 1].split(',')]
        dbg = bpy.data.objects.get('DBG') or camera('DBG', 99999, J + Vector(v[:3]), J + Vector(v[3:6]), fov=60)
        scene.timeline_markers.clear()
        scene.camera = dbg
    scene.render.filepath = os.path.join(OUT, f'f_{f:04d}.png')
    bpy.ops.render.render(write_still=True)
print('written', len(frames), 'frames to', OUT)
if '--cam' in argv:
    for f in frames:
        scene.frame_set(f)
        print('DBG', f, 'sis', tuple(round(v, 2) for v in sis.arm.location), tuple(round(math.degrees(v)) for v in sis.arm.rotation_euler),
              'jj', tuple(round(v, 2) for v in jj.arm.location), tuple(round(math.degrees(v)) for v in jj.arm.rotation_euler))
