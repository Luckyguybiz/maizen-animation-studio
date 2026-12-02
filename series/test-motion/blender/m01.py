"""The motion test minute m01 in Blender (the owner, 3 Dec 2026, on sample.png: «Да, анимируй»).

The same story, shots, lengths, lines and takes as the sancho minute (series/test-motion/scenes/m01/plan.json, from
series/test-motion/script/t1.txt): JJ's vampire sister dives on the heroes in the noon yard, carries JJ off, Mikey
chases, falls, throws flowers, JJ drops onto the hay stack, a talk over the shoulder, a second dive, a chase, she
flies off, Mikey drops on his back. The look of sample.png (the whole town, far hills, haze, soft noon).

As Takuto shoots and moves (the coordinator's brief): one story action a shot, the rest of the time a hero stands and
only the eyes and the mouth move; bent elbows and knees; no arms out to the sides; low and high angles, a dutch,
very close, over the shoulder, cuts on the action; no orbit, no camera glued to a hero; no bodies through each other
in the carry; whole heads in the frame.

  blender -b --factory-startup -P m01.py -- <out dir> [--frames 10,200] [--samples 12] [--shots 5,6]
Without --frames: every frame (or every frame of --shots) to <out dir>/f_####.png; mux_m01.py joins them with the
plan's takes and sounds.
"""
import json
import math
import os
import random
import sys
import wave

import bpy
from mathutils import Euler, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import HERE, LIB, ROOT, load_engine

# the look of sample.png, measured against the reference (light-ref.py --check)
for _k, _v in {'SKY': '2.4', 'EXPO': '-0.5', 'LIFT': '0.03', 'SAT': '1.15', 'HAZE': '0.5', 'ZONE_FILL': '0.06'}.items():
    os.environ.setdefault(_k, _v)

load_engine()
from blender_engine.render_setup import reset_scene, MaterialLibrary
from blender_engine.sancho_cast import SanchoHero, to_blender
from blender_engine.sancho_world import load_zone, load_clouds, noon, outdoor, load_hills
from blender_engine.anim import look_quat, anim_hide

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = argv[0] if argv else os.path.join(HERE, 'm01')
FRAMES = [int(v) for v in argv[argv.index('--frames') + 1].split(',')] if '--frames' in argv else None
SAMPLES = int(argv[argv.index('--samples') + 1]) if '--samples' in argv else 12
ONLY = [int(v) for v in argv[argv.index('--shots') + 1].split(',')] if '--shots' in argv else None
os.makedirs(OUT, exist_ok=True)

PLAN = json.load(open(os.path.join(ROOT, 'series', 'test-motion', 'scenes', 'm01', 'plan.json'), encoding='utf-8'))
FPS = 30
R = math.radians
rng = random.Random(11)

# ------------------------------------------------------------------ the shots' frames (the plan's lengths)
SH = {}
t = 0.0
for i, s in enumerate(PLAN['shots']):
    SH[i + 1] = (round(t * FPS) + 1, round((t + s['dur']) * FPS), t)
    t += s['dur']
END = SH[len(SH)][1]


def F(shot, sec):
    """the frame of a time in a shot"""
    return SH[shot][0] + round(sec * FPS)


# ------------------------------------------------------------------ the world and the look
scene = reset_scene(fps=FPS, width=1280, height=720, samples=SAMPLES)
scene.frame_start, scene.frame_end = 1, END
scene.view_settings.exposure = float(os.environ['EXPO'])
noon(scene)
load_zone(os.path.join(HERE, 'cache', 'town.npz'), os.path.join(HERE, 'atlas.png'), fill=float(os.environ['ZONE_FILL']))
load_clouds(os.path.join(LIB, 'zones', 'town.json'), (-900, 900, -900, 900))
load_hills((0.0, 0.0))
outdoor(scene, haze=float(os.environ['HAZE']), sky_light=float(os.environ['SKY']), lift=float(os.environ['LIFT']),
        sat=float(os.environ['SAT']))
mats = MaterialLibrary('ligabka-clean')
PACK = os.path.join(ROOT, 'series', 'texture-packs', 'ligabka-clean', 'block')


def W(x, z, h=0.0):
    """sancho studs (x, z, height) to Blender metres"""
    return Vector(to_blender((x, h, z)))


def RY(sancho_yaw):
    return 180.0 + sancho_yaw


# ------------------------------------------------------------------ props: the hay, the bouquet
def tex_mat(name, png):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = 1.0
    if 'Specular IOR Level' in b.inputs:
        b.inputs['Specular IOR Level'].default_value = 0.0
    tx = nt.nodes.new('ShaderNodeTexImage')
    tx.image = bpy.data.images.load(png, check_existing=True)
    tx.interpolation = 'Closest'
    nt.links.new(tx.outputs['Color'], b.inputs['Base Color'])
    if 'Emission Color' in b.inputs:
        nt.links.new(tx.outputs['Color'], b.inputs['Emission Color'])
        b.inputs['Emission Strength'].default_value = 0.06
    return m


HAY_S = tex_mat('HaySide', os.path.join(PACK, 'hay_block_side.png'))
HAY_T = tex_mat('HayTop', os.path.join(PACK, 'hay_block_top.png'))


def hay_block(x, z, level):
    """a hay block, its centre cell at (x, z) studs, its bottom at level blocks"""
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=tuple(W(x, z, level * 2.5 + 1.25)))
    o = bpy.context.active_object
    o.data.materials.append(HAY_S)
    o.data.materials.append(HAY_T)
    for p in o.data.polygons:
        p.material_index = 1 if abs(p.normal.z) > 0.5 else 0
    return o


for x, z in ((79.75, 3.75), (82.25, 3.75), (79.75, 6.25), (82.25, 6.25)):
    hay_block(x, z, 0)
for x, z in ((79.75, 3.75), (79.75, 6.25)):
    hay_block(x, z, 1)
for x, z in ((74.25, 6.75), (76.75, 6.75), (74.25, 9.25), (76.75, 9.25)):
    hay_block(x, z, 0)
STACK_TOP = 2.0                              # metres: two blocks


def solid(name, rgb):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = tuple((v / 255) ** 2.2 for v in rgb) + (1,)
    b.inputs['Roughness'].default_value = 1.0
    if 'Specular IOR Level' in b.inputs:
        b.inputs['Specular IOR Level'].default_value = 0.0
    return m


STEM, PETALS = solid('Stem', (70, 150, 40)), [solid('P1', (226, 40, 52)), solid('P2', (250, 214, 40)),
                                               solid('P3', (236, 120, 190)), solid('P4', (96, 120, 240))]


def bouquet(name):
    """a small bunch: green stems and four flower heads, the heads toward -Z (out of a hanging hand)"""
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    parts = [((0, 0, -0.12), (0.07, 0.07, 0.3), STEM)]
    for k, (dx, dy) in enumerate(((-0.06, 0), (0.06, 0), (0, -0.06), (0, 0.06))):
        parts.append(((dx, dy, -0.31), (0.11, 0.11, 0.11), PETALS[k]))
    for loc, sz, m in parts:
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
        c = bpy.context.active_object
        c.scale = sz
        c.data.materials.append(m)
        c.parent = root
    return root


# ------------------------------------------------------------------ the cast
jj = SanchoHero('JJ', LIB, 'jj', mats, faces=['joy', 'fear', 'dizzy', 'surprise'], face='joy')
mik = SanchoHero('MIK', LIB, 'mikey', mats, faces=['joy', 'fear', 'anger', 'smug', 'worry'], face='joy')
sis = SanchoHero('SISV', LIB, 'jj_sister_vampire', mats, faces=['smug', 'joy', 'anger'], face='smug')
# her bouquet rides her right hand (the rig at rest: she faces -Y, her right is -X, the hand's end 0.75 up)
HELD = bouquet('BouquetHeld')
sis.ch._attach_world_extra(HELD, 'arm_r_low', (-0.34, -0.02, 0.80))
anim_hide(HELD, 1, False)
FLY = bouquet('BouquetFly')
anim_hide(FLY, 1, False)

BASE = {'pelvis': (0, 0, 0), 'torso': (0, 0, 0), 'head': (0, 0, 0),
        'arm_r_up': (4, 0, -5), 'arm_r_low': (10, 0, 0), 'arm_l_up': (4, 0, 5), 'arm_l_low': (10, 0, 0),
        'leg_r_up': (0, 0, 0), 'leg_r_low': (0, 0, 0), 'leg_l_up': (0, 0, 0), 'leg_l_low': (0, 0, 0)}


def P(**kw):
    d = dict(BASE)
    d.update(kw)
    return d


POSE = {
    'stand': P(),
    'look_up': P(head=(-28, 0, 0), torso=(-5, 0, 0)),
    'worried': P(arm_r_up=(24, 0, -8), arm_r_low=(48, 0, 0), arm_l_up=(24, 0, 8), arm_l_low=(48, 0, 0)),
    'hands_up': P(torso=(-4, 0, 0), arm_r_up=(58, 0, -14), arm_r_low=(98, 0, 0), arm_l_up=(58, 0, 14), arm_l_low=(98, 0, 0)),
    'look_up_hands': P(head=(-26, 0, 0), torso=(-6, 0, 0), arm_r_up=(56, 0, -14), arm_r_low=(98, 0, 0),
                       arm_l_up=(56, 0, 14), arm_l_low=(98, 0, 0)),
    # the vampire: claws reaching forward, bent elbows, legs trailing
    'creep': P(torso=(12, 0, 0), head=(-12, 0, 0), arm_r_up=(78, 0, -6), arm_r_low=(38, 0, 0), arm_l_up=(78, 0, 6),
               arm_l_low=(38, 0, 0), leg_r_up=(-6, 0, -2), leg_r_low=(28, 0, 0), leg_l_up=(-14, 0, 2), leg_l_low=(40, 0, 0)),
    'hover': P(head=(10, 0, 0), arm_r_up=(14, 0, -6), arm_r_low=(42, 0, 0), arm_l_up=(14, 0, 6), arm_l_low=(42, 0, 0),
               leg_r_up=(6, 0, -2), leg_r_low=(26, 0, 0), leg_l_up=(-8, 0, 2), leg_l_low=(38, 0, 0)),
    'dive': P(head=(-38, 0, 0), arm_r_up=(160, 0, -6), arm_r_low=(18, 0, 0), arm_l_up=(160, 0, 6), arm_l_low=(18, 0, 0),
              leg_r_up=(-6, 0, -2), leg_r_low=(10, 0, 0), leg_l_up=(-6, 0, 2), leg_l_low=(14, 0, 0)),
    # she holds him under the arms from behind and above (her hands at his armpits, her head over his)
    'carry': P(head=(-16, 0, 0), arm_r_up=(34, 0, 8), arm_r_low=(30, 0, 0), arm_l_up=(34, 0, -8), arm_l_low=(30, 0, 0),
               leg_r_up=(24, 0, -4), leg_r_low=(40, 0, 0), leg_l_up=(10, 0, 4), leg_l_low=(26, 0, 0)),
    # one hand still under his arm, the other has the bouquet up at her face
    'carry_flowers': P(head=(-10, 0, 0), arm_r_up=(64, 0, -4), arm_r_low=(70, 0, 0), arm_l_up=(34, 0, -8), arm_l_low=(30, 0, 0),
                       leg_r_up=(24, 0, -4), leg_r_low=(40, 0, 0), leg_l_up=(10, 0, 4), leg_l_low=(26, 0, 0)),
    'hover_flowers': P(head=(8, 0, 0), arm_r_up=(70, 0, -4), arm_r_low=(80, 0, 0), arm_l_up=(16, 0, 6), arm_l_low=(48, 0, 0),
                       leg_r_up=(6, 0, -2), leg_r_low=(26, 0, 0), leg_l_up=(-8, 0, 2), leg_l_low=(38, 0, 0)),
    'creep_flowers': P(torso=(12, 0, 0), head=(-12, 0, 0), arm_r_up=(70, 0, -4), arm_r_low=(80, 0, 0), arm_l_up=(78, 0, 6),
                       arm_l_low=(38, 0, 0), leg_r_up=(-6, 0, -2), leg_r_low=(28, 0, 0), leg_l_up=(-14, 0, 2), leg_l_low=(40, 0, 0)),
    # JJ held: arms up over her arms (forward, not out to the sides), legs hanging
    'held': P(torso=(-4, 0, 0), head=(-6, 0, 0), arm_r_up=(76, 0, -26), arm_r_low=(46, 0, 0), arm_l_up=(76, 0, 26),
              arm_l_low=(46, 0, 0), leg_r_up=(14, 0, -3), leg_r_low=(30, 0, 0), leg_l_up=(-6, 0, 3), leg_l_low=(14, 0, 0)),
    'flail': P(torso=(-14, 0, 0), head=(-12, 0, 0), arm_r_up=(150, 0, -20), arm_r_low=(40, 0, 0), arm_l_up=(120, 0, 22),
               arm_l_low=(60, 0, 0), leg_r_up=(40, 0, -6), leg_r_low=(70, 0, 0), leg_l_up=(-20, 0, 6), leg_l_low=(30, 0, 0)),
    'sit': P(head=(4, 0, 7), arm_r_up=(12, 0, -14), arm_r_low=(26, 0, 0), arm_l_up=(12, 0, 14), arm_l_low=(26, 0, 0),
             leg_r_up=(86, 0, -6), leg_r_low=(70, 0, 0), leg_l_up=(84, 0, 6), leg_l_low=(74, 0, 0)),
    'sit_joy': P(head=(-6, 0, 0), arm_r_up=(12, 0, -14), arm_r_low=(26, 0, 0), arm_l_up=(12, 0, 14), arm_l_low=(26, 0, 0),
                 leg_r_up=(86, 0, -6), leg_r_low=(70, 0, 0), leg_l_up=(84, 0, 6), leg_l_low=(74, 0, 0)),
    'wind_up': P(torso=(0, -14, 0), arm_r_up=(-48, 0, -10), arm_r_low=(70, 0, 0), arm_l_up=(30, 0, 10), arm_l_low=(40, 0, 0)),
    'throw': P(torso=(6, 12, 0), head=(-14, 0, 0), arm_r_up=(168, 0, -8), arm_r_low=(8, 0, 0), arm_l_up=(10, 0, 10), arm_l_low=(30, 0, 0)),
    'fall_fwd': P(head=(-30, 0, 0), arm_r_up=(118, 0, -14), arm_r_low=(20, 0, 0), arm_l_up=(118, 0, 14), arm_l_low=(20, 0, 0),
                  leg_r_up=(-10, 0, 0), leg_r_low=(20, 0, 0), leg_l_up=(4, 0, 0), leg_l_low=(30, 0, 0)),
    'fall_back': P(head=(18, 0, 0), arm_r_up=(40, 0, -30), arm_r_low=(30, 0, 0), arm_l_up=(40, 0, 30), arm_l_low=(30, 0, 0),
                   leg_r_up=(30, 0, -4), leg_r_low=(20, 0, 0), leg_l_up=(10, 0, 4), leg_l_low=(10, 0, 0)),
    'crouch': P(torso=(34, 0, 0), head=(-10, 0, 0), arm_r_up=(150, 0, -20), arm_r_low=(110, 0, 0), arm_l_up=(150, 0, 20),
                arm_l_low=(110, 0, 0), leg_r_up=(80, 0, -6), leg_r_low=(130, 0, 0), leg_l_up=(80, 0, 6), leg_l_low=(130, 0, 0)),
    'cower': P(torso=(24, 0, 0), head=(-6, 0, 0), arm_r_up=(110, 0, -14), arm_r_low=(120, 0, 0), arm_l_up=(110, 0, 14),
               arm_l_low=(120, 0, 0), leg_r_up=(50, 0, -6), leg_r_low=(90, 0, 0), leg_l_up=(50, 0, 6), leg_l_low=(90, 0, 0)),
}
PLOC = {'sit': (0, -0.355, 0), 'sit_joy': (0, -0.355, 0), 'crouch': (0, -0.5, 0), 'cower': (0, -0.3, 0)}


bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'


def _rot(bname, rx, ry, rz):
    """the rig's bone() degrees (see rig.MinecraftCharacter.bone) to the pose bone's euler"""
    if bname.startswith(('arm_', 'leg_')):
        if bname.endswith('_low'):
            if bname.startswith('arm_'):
                return (-max(0.0, min(140.0, rx if rx >= 0 else 0.0)), -ry, -rz)
            return (max(0.0, min(140.0, abs(rx))), 0.0, 0.0)
        return (-rx, -ry, -rz)
    return (rx, ry, rz)


def _ease(obj, frame, interp, back=1.3):
    """the way INTO the keys just set at frame: Blender eases a segment by its first key, so the key before the
    frame gets the interpolation (searched from the end: the new keys are the last ones)"""
    for fc in obj.animation_data.action.fcurves:
        pts = fc.keyframe_points
        for i in range(len(pts) - 1, -1, -1):
            x = pts[i].co.x
            if x < frame - 0.01:
                break
            if abs(x - frame) < 0.01:
                if i > 0:
                    kp = pts[i - 1]
                    kp.interpolation = interp
                    kp.easing = 'EASE_IN_OUT' if interp == 'SINE' else 'EASE_OUT'
                    if interp == 'BACK':
                        kp.back = back
                break


class Actor:
    def __init__(self, hero):
        self.h, self.ch = hero, hero.ch
        self.loc, self.yaw, self.pitch, self.roll = Vector((0, 0, -80)), 0.0, 0.0, 0.0
        self.pose, self.pname = dict(BASE), 'stand'
        self.hist = {}

    def key(self, f, interp='LINEAR'):
        arm = self.ch.arm
        arm.location = tuple(self.loc)
        arm.rotation_euler = (R(self.pitch), R(self.roll), R(self.yaw))
        arm.keyframe_insert('location', frame=f)
        arm.keyframe_insert('rotation_euler', frame=f)
        pl = PLOC.get(self.pname, (0, 0, 0))
        for bn, (rx, ry, rz) in self.pose.items():
            pb = arm.pose.bones[bn]
            pb.rotation_euler = tuple(math.radians(v) for v in _rot(bn, rx, ry, rz))
            pb.keyframe_insert('rotation_euler', frame=f)
            if bn == 'pelvis':
                pb.location = pl
                pb.keyframe_insert('location', frame=f)
        if interp != 'LINEAR':
            _ease(arm, f, interp)
        self.hist[f] = (Vector(self.loc), self.yaw, self.pitch)

    def set(self, f, at=None, yaw=None, pitch=None, roll=None, pose=None, interp='LINEAR', **bones):
        if at is not None:
            self.loc = Vector(at)
        if yaw is not None:
            self.yaw = yaw
        if pitch is not None:
            self.pitch = pitch
        if roll is not None:
            self.roll = roll
        if pose is not None:
            self.pose, self.pname = dict(POSE[pose]), pose
        for bn, v in bones.items():
            self.pose[bn] = v
        self.key(f, interp)

    def park(self, f):
        self.set(f, at=(0, 0, -80))


A = {'JJ': Actor(jj), 'MIK': Actor(mik), 'SISV': Actor(sis)}
JJ, MIK, SIS = A['JJ'], A['MIK'], A['SISV']


def ease_in(t):
    return t * t


def ease_out(t):
    return 1 - (1 - t) ** 2


def smooth(t):
    return t * t * (3 - 2 * t)


def path(pts, t):
    """a point along a polyline of Vectors at t 0..1 (by length)"""
    seg = [(pts[i + 1] - pts[i]).length for i in range(len(pts) - 1)]
    total = sum(seg) or 1.0
    d = t * total
    for i, L in enumerate(seg):
        if d <= L or i == len(seg) - 1:
            return pts[i].lerp(pts[i + 1], min(1.0, d / L if L else 0))
        d -= L


def yaw_to(d):
    return math.degrees(math.atan2(d.x, -d.y))


def fly(a, f0, f1, pts, ease=smooth, pitch=None, face_move=True, pose_keep=True):
    """a flight along pts (Vectors) from f0 to f1, facing the way she goes; pitch: a number or a function of t"""
    prev = None
    for f in range(f0, f1 + 1):
        t = (f - f0) / max(1, f1 - f0)
        p = path(pts, ease(t))
        y = a.yaw
        if face_move:
            q = path(pts, min(1.0, ease(min(1.0, t + 0.03))))
            if (q - p).length > 1e-3:
                y = yaw_to(q - p)
        pt = pitch(t) if callable(pitch) else (a.pitch if pitch is None else pitch)
        a.set(f, at=p, yaw=y, pitch=pt)
        prev = p
    return prev


OFF = Vector((0.0, -0.50, -0.74))            # JJ's root in her frame while carried: in front of and under her


def carried(s):
    m = Euler((R(s.pitch), 0.0, R(s.yaw)), 'XYZ').to_matrix()
    return s.loc + m @ OFF


def carry_follow(f0, f1, kick=True):
    """JJ hangs from her hands for frames f0..f1 (her root keyed already): his root keyed to hers every frame; his
    legs kick one after the other (the one thing he can do up there)"""
    keys = sorted(SIS.hist)
    for f in range(f0, f1 + 1):
        k = max([k for k in keys if k <= f] or [keys[0]])
        sl, sy, sp = SIS.hist[k]
        m = Euler((R(sp), 0.0, R(sy)), 'XYZ').to_matrix()
        JJ.loc, JJ.yaw, JJ.pitch, JJ.roll = sl + m @ OFF, sy, sp, 0.0
        if kick:
            w = math.sin(2 * math.pi * (f - f0) / 14)
            JJ.pose.update(leg_r_up=(26 * w, 0, -4), leg_r_low=(33 + 17 * w, 0, 0),
                           leg_l_up=(-26 * w, 0, 4), leg_l_low=(33 - 17 * w, 0, 0))
        JJ.key(f)


def gait(a, f0, f1, p0, p1, run=True, brake=0):
    """a walk or a run from p0 to p1 (Vectors), the limbs in a cycle; brake: the last frames slow to a stop"""
    per = 10 if run else 16
    amp, elb, lean = (44, 78, 12) if run else (24, 18, 0)
    y = yaw_to(p1 - p0)
    n = f1 - f0
    for f in range(f0, f1 + 1, 2):
        t = (f - f0) / max(1, n)
        u = t if not brake else min(1.0, t * (1 + 0.5 * brake / n))
        if brake and f > f1 - brake:
            u = 1 - (1 - u) ** 2
        p = p0.lerp(p1, min(1.0, u))
        ph = 2 * math.pi * (f - f0) / per
        s = math.sin(ph)
        bob = 0.05 * abs(s) if run else 0.02 * abs(s)
        a.set(f, at=p + Vector((0, 0, bob)), yaw=y, pitch=0,
              pose='stand', torso=(lean, 0, 0), head=(-lean * 0.5, 0, 0),
              leg_r_up=(amp * s, 0, -2), leg_r_low=(10 + (amp + 10) * max(0.0, -s), 0, 0),
              leg_l_up=(-amp * s, 0, 2), leg_l_low=(10 + (amp + 10) * max(0.0, s), 0, 0),
              arm_r_up=(-amp * 0.9 * s, 0, -6), arm_r_low=(elb, 0, 0), arm_l_up=(amp * 0.9 * s, 0, 6), arm_l_low=(elb, 0, 0))


# ------------------------------------------------------------------ dust and puffs
DUST = solid('Dust', (120, 96, 62))
PUFF = solid('Puff', (206, 206, 200))


def particle(mat, size, p0, v, f0, life, grav=9.0, grow=1.0):
    bpy.ops.mesh.primitive_cube_add(size=size, location=tuple(p0))
    o = bpy.context.active_object
    o.data.materials.append(mat)
    o.visible_shadow = False
    anim_hide(o, 1, False)
    anim_hide(o, f0, True)
    for k in range(life + 1):
        tt = k / FPS
        p = Vector(p0) + v * tt + Vector((0, 0, -0.5 * grav * tt * tt))
        p.z = max(p.z, Vector(p0).z - 0.02)
        o.location = p
        o.rotation_euler = (tt * 3, tt * 2, tt * 4)
        s = (1 + (grow - 1) * k / life) * (1 - (k / life) ** 3)
        o.scale = (s, s, s)
        for dp in ('location', 'rotation_euler', 'scale'):
            o.keyframe_insert(dp, frame=f0 + k)
    anim_hide(o, f0 + life + 1, False)


def burst(at, f0, n=18, puffs=8, mat=DUST, r=0.35):
    for _ in range(n):
        a = rng.uniform(0, 2 * math.pi)
        sp = rng.uniform(1.0, 2.8)
        particle(mat, rng.uniform(0.06, 0.12), at + Vector((math.cos(a) * r, math.sin(a) * r, 0.05)),
                 Vector((math.cos(a) * sp, math.sin(a) * sp, rng.uniform(1.0, 2.6))), f0 + rng.randint(0, 2), rng.randint(12, 20))
    for _ in range(puffs):
        a = rng.uniform(0, 2 * math.pi)
        particle(PUFF, rng.uniform(0.14, 0.22), at + Vector((math.cos(a) * r * 1.6, math.sin(a) * r * 1.6, rng.uniform(0.1, 0.8))),
                 Vector((math.cos(a) * 1.2, math.sin(a) * 1.2, 0.5)), f0, rng.randint(9, 14), grav=0.0, grow=1.6)


# ------------------------------------------------------------------ cameras: one per shot, cut by markers
def camera(shot, eye, look, fov=50, roll=0.0, moves=None, shake=None):
    """eye and look in studs (x, height, z) like the plan's; moves: [(sec, eye, look, roll)]; shake: (sec, amp m)"""
    f0 = SH[shot][0]
    d = bpy.data.cameras.new(f'S{shot}')
    d.sensor_fit = 'VERTICAL'
    d.angle_y = R(fov)
    d.clip_start = 0.05
    c = bpy.data.objects.new(f'S{shot}', d)
    scene.collection.objects.link(c)
    keys = [(0.0, eye, look, roll)] + list(moves or [])
    c.rotation_mode = 'QUATERNION'           # a tilt between two looks must not swing through the euler wrap
    prev = None
    for sec, e, l, r in keys:
        E, L = Vector(to_blender(e)), Vector(to_blender(l))
        q = look_quat(tuple(E), tuple(L), r).to_quaternion()
        if prev is not None:
            q.make_compatible(prev)
        prev = q
        c.location = E
        c.rotation_quaternion = q
        c.keyframe_insert('location', frame=f0 + round(sec * FPS))
        c.keyframe_insert('rotation_quaternion', frame=f0 + round(sec * FPS))
    if shake:
        sec, amp = shake
        e0 = Vector(c.location)
        n = 10
        for k in range(n + 1):
            dec = (1 - k / n) ** 2
            c.location = e0 + Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))) * amp * dec
            c.keyframe_insert('location', frame=f0 + round(sec * FPS) + k)
    m = scene.timeline_markers.new(f'S{shot}', frame=f0)
    m.camera = c
    return c


# ------------------------------------------------------------------ the takes: who says what, when, how long
def wav_len(p):
    try:
        with wave.open(p, 'rb') as w:
            return w.getnframes() / float(w.getframerate())
    except Exception:
        return 2.0


LINES = [(l['who'], round(l['t'] * FPS) + 1, wav_len(l['voice'])) for l in PLAN['lines']]


def say(i, face_from=None, split=None):
    """the mouth of line i (the plan's order); split: (sec, face) the face changes during the line"""
    who, f0, ln = LINES[i]
    h = A[who].h
    f1 = f0 + round(ln * FPS)
    if split:
        fs = f0 + round(split[0] * FPS)
        h.talk(f0, fs)
        h.face_at(fs, split[1])
        h.talk(fs, f1)
    else:
        h.talk(f0, f1)
    return f1


def blinks(h, f0, f1, every=2.4):
    f = f0 + round(0.9 * FPS)
    while f < f1 - 4:
        h.blink(f)
        f += round(every * FPS)


def start(shot, cast):
    """the shot's first frame: those not in it go away (under the ground)"""
    f0 = SH[shot][0]
    for k, a in A.items():
        if k not in cast:
            a.park(f0)
    return f0


def hold(shot):
    f1 = SH[shot][1]
    for a in A.values():
        a.key(f1)


# ================================================================== the shots
# 1. the noon yard: the heroes walk toward us
f0, f1, _ = SH[1]
start(1, ('JJ', 'MIK'))
jj.face_at(f0, 'joy'); mik.face_at(f0, 'joy')
gait(JJ, f0, F(1, 2.1), W(50, -5), W(57, -5), run=False)
gait(MIK, F(1, 0.1), F(1, 2.2), W(47.5, -1.5), W(54.5, -1.5), run=False)
MIK.set(f0, at=W(47.5, -1.5), yaw=RY(-90), pose='stand')
JJ.set(F(1, 2.1) + 1, at=W(57, -5), yaw=RY(-90), pose='stand')
hold(1)
camera(1, (63.5, 2.6, -2.2), (55, 3.6, -3.6), fov=42, roll=-3)

# 2. a shadow over them: JJ looks up and asks; low, very close on his face, Mikey's shoulder in the foreground
f0, f1, _ = SH[2]
start(2, ('JJ', 'MIK'))
JJ.set(f0, at=W(57, -5), yaw=RY(-90), pose='stand')
MIK.set(f0, at=W(54.5, -1.5), yaw=RY(-60), pose='stand')
JJ.set(F(2, 0.1), pose='look_up', interp='BACK')   # the head snaps up to the shriek (the one action)
MIK.set(F(2, 0.25), pose='look_up', interp='BACK')
jj.face_at(F(2, 0.08), 'fear'); mik.face_at(F(2, 0.2), 'fear')
say(0)
hold(2)
camera(2, (62.4, 2.2, -1.8), (56.8, 5.4, -5.0), fov=50, roll=4)

# 3. the sister circles high over the yard: from the ground straight up, a dutch
f0, f1, _ = SH[3]
start(3, ('SISV',))
sis.face_at(f0, 'smug')
SIS.set(f0, pose='hover', pitch=0)
fly(SIS, f0, f1, [W(26, -24, 22), W(30, -17, 18), W(36, -12, 14)], ease=lambda t: t, pitch=8)
SIS.set(F(3, 0.6), pose='creep', interp='SINE')
hold(3)
camera(3, (40, 2.0, -4), (31.5, 16, -15.5), fov=30, roll=12)

# 4. the dive: she comes down out of the sky over the heroes (they look up, still)
f0, f1, _ = SH[4]
start(4, ('SISV', 'JJ', 'MIK'))
JJ.set(f0, at=W(57, -5), yaw=RY(-90), pose='look_up')
MIK.set(f0, at=W(55.5, -2.5), yaw=RY(-75), pose='look_up')
jj.face_at(f0, 'fear'); mik.face_at(f0, 'fear')
SIS.set(f0, pose='dive')
G = W(57, -5) - Euler((R(10), 0, R(RY(-90))), 'XYZ').to_matrix() @ OFF        # her root at the grab
CEN = Vector((0, 0, 1.0))
pts = [W(36, -12, 14), W(48, -8, 8), G + Vector((-1.4, 0, 1.6))]
for f in range(f0, F(4, 1.45) + 1):
    t = (f - f0) / (F(4, 1.45) - f0)
    p = path(pts, ease_in(t) * 0.75 + t * 0.25)
    pt = 70 if t < 0.85 else 70 - 50 * (t - 0.85) / 0.15
    m = Euler((R(pt), 0, R(RY(-90))), 'XYZ').to_matrix()
    SIS.set(f, at=p + CEN - m @ CEN, yaw=RY(-90), pitch=pt)
hold(4)
camera(4, (51.5, 1.6, 6.5), (40.5, 13.0, -11.0), fov=44, roll=-8,
       moves=[(0.25, (51.5, 1.6, 6.5), (41.5, 12.6, -10.6), -8), (1.3, (51.5, 1.6, 6.5), (53.5, 5.0, -5.0), -6)])

# 5. the grab and the take-off: she has him under the arms, dust, a shake, up and away
f0, f1, _ = SH[5]
start(5, ('JJ', 'SISV', 'MIK'))
SIS.set(f0, at=G, yaw=RY(-90), pitch=10, pose='carry')
JJ.set(f0, at=W(57, -5), yaw=RY(-90), pitch=10, pose='held')
MIK.set(f0, at=W(55.5, -2.5), yaw=RY(-75), pose='look_up')
MIK.set(F(5, 0.25), pose='look_up_hands', interp='BACK')
jj.face_at(f0, 'fear'); sis.face_at(f0, 'smug'); mik.face_at(f0, 'fear')
burst(W(57, -5), f0 + 1)
fly(SIS, F(5, 0.1), f1, [G, W(60, -4.3, 6.2), W(64, -3, 9.5)], ease=ease_in, pitch=lambda t: 10 + 14 * t, face_move=False)
carry_follow(f0 + 1, f1)
hold(5)
camera(5, (63.5, 1.6, 6.0), (58.5, 6.0, -4.5), fov=58, roll=-6, shake=(0.05, 0.08),
       moves=[(0.4, (63.5, 1.6, 6.0), (58.5, 6.0, -4.5), -6), (1.8, (63.5, 1.6, 6.0), (61.5, 11.0, -3.5), -4)])

# 6. carried off, JJ shouts: close and level with them in the air
f0, f1, _ = SH[6]
start(6, ('JJ', 'SISV'))
SIS.set(f0, at=W(64, -3, 9.5), yaw=RY(-90), pitch=14, pose='carry')
JJ.set(f0, pose='held')
fly(SIS, f0, f1, [W(64, -3, 9.5), W(67, -2, 10)], ease=lambda t: t, pitch=14, face_move=False)
carry_follow(f0, f1)
jj.face_at(f0, 'fear'); sis.face_at(f0, 'smug')
say(1)
blinks(sis, f0, f1)
hold(6)
camera(6, (72.4, 11.0, 7.4), (65.8, 12.2, -2.4), fov=48, roll=3)

# 7. over the garden: from below, she flies over with JJ hanging
f0, f1, _ = SH[7]
start(7, ('SISV', 'JJ'))
SIS.set(f0, at=W(67, -2, 10), yaw=RY(-90), pitch=14, pose='carry')
fly(SIS, f0, f1, [W(67, -2, 10), W(74, -0.6, 10.7)], ease=lambda t: t, pitch=14, face_move=False)
carry_follow(f0, f1)
hold(7)
camera(7, (71.5, 1.2, 4.2), (70.5, 13, -1.5), fov=56, roll=-10)

# 8. Mikey runs after them and falls on his face (they are small, far up)
f0, f1, _ = SH[8]
start(8, ('MIK', 'JJ', 'SISV'))
mik.face_at(f0, 'anger')
SIS.set(f0, at=W(74, -0.6, 10.7), yaw=RY(-90), pitch=14, pose='carry')
fly(SIS, f0, f1, [W(74, -0.6, 10.7), W(76, -0.2, 11.7)], ease=lambda t: t, pitch=14, face_move=False)
carry_follow(f0, f1, kick=False)
JJ.set(f0, pose='held')
gait(MIK, f0, F(8, 1.2), W(54, -2), W(63, -2), run=True)
fa = F(8, 1.25)
MIK.set(fa, at=W(63.3, -2), yaw=RY(-90), pitch=0, pose='fall_fwd')
for k in range(1, 10):                       # the trip: he pitches forward onto the grass
    t = k / 9
    MIK.set(fa + k, at=W(63.3 + 2.2 * t, -2) + Vector((0, 0, 0.18 * t)), pitch=86 * t * t)
burst(W(65.5, -2), F(8, 1.5), n=14, puffs=6)
mik.face_at(F(8, 1.5), 'fear')
hold(8)
camera(8, (76, 1.6, -1.0), (63, 2.2, -2.2), fov=46, roll=-5)

# 9. the throw: the bouquet flies up to her; low, close
f0, f1, _ = SH[9]
start(9, ('MIK',))
MIK.set(f0, at=W(71, -1.5), yaw=RY(-90), pitch=0, pose='worried')
mik.face_at(f0, 'anger')
MIK.set(F(9, 0.2), pose='wind_up', interp='SINE')
MIK.set(F(9, 0.42), pose='throw', interp='BACK')
ft0, ft1 = F(9, 0.42), F(9, 1.22)
anim_hide(FLY, ft0, True)
a0, a1 = W(71.8, -0.8, 4.5), W(76.4, -0.2, 13.5)
for f in range(ft0, min(ft1, f1) + 1):
    t = (f - ft0) / (ft1 - ft0)
    FLY.location = a0.lerp(a1, t) + Vector((0, 0, 1.2 * math.sin(math.pi * t)))
    FLY.rotation_euler = (R(300 * t), R(40 * t), 0)
    FLY.keyframe_insert('location', frame=f)
    FLY.keyframe_insert('rotation_euler', frame=f)
anim_hide(FLY, f1 + 1, False)
hold(9)
camera(9, (75.4, 1.8, 3.0), (71.2, 5.6, -1.6), fov=54, roll=6)

# 10. she has the flowers: hanging still with JJ, joy, then anger: «Come BACK!»
f0, f1, _ = SH[10]
start(10, ('SISV', 'JJ'))
SIS.set(f0, at=W(76, -0.2, 11.7), yaw=RY(-90), pitch=8, pose='carry_flowers')
JJ.set(f0, pose='held')
carry_follow(f0, f1, kick=False)
anim_hide(HELD, f0, True)
sis.face_at(f0, 'joy'); jj.face_at(f0, 'fear')
say(2, split=(1.42, 'anger'))
blinks(jj, f0, f1, 1.9)
hold(10)
camera(10, (83.5, 13.0, 7.2), (76.2, 13.0, -0.3), fov=50, roll=-3)

# 11. JJ falls, flailing, onto the hay stack (she hangs still above with the flowers)
f0, f1, _ = SH[11]
start(11, ('JJ', 'SISV', 'MIK'))
SIS.set(f0, at=W(76, -0.2, 11.7), yaw=RY(180), pitch=0, pose='hover_flowers')
sis.face_at(f0, 'anger')
MIK.set(f0, at=W(70.9, -1.5), yaw=RY(-90), pitch=0, pose='worried')
mik.face_at(f0, 'fear'); jj.face_at(f0, 'fear')
TOP = W(79.75, 3.75) + Vector((0, 0, STACK_TOP))
SIT = TOP + Vector((0, 0, 0.355 - 0.02))
JJ.set(f0, at=W(77.7, 0.1, 11.5), yaw=RY(30), pitch=0, pose='flail')
fl0, fl1 = F(11, 0.05), F(11, 0.85)
for f in range(fl0, fl1 + 1):
    t = (f - fl0) / (fl1 - fl0)
    p = W(77.7, 0.1, 11.5).lerp(SIT + Vector((0, 0, 0.1)), ease_in(t))
    JJ.set(f, at=p, roll=10 * math.sin(t * 9))
    if (f - fl0) % 4 == 0:                    # flailing: the arms swap
        s = 1 if ((f - fl0) // 4) % 2 == 0 else -1
        JJ.set(f, arm_r_up=(150 if s > 0 else 110, 0, -20), arm_l_up=(110 if s > 0 else 150, 0, 22))
JJ.set(fl1 + 1, at=SIT, yaw=RY(45), roll=0, pose='sit', interp='BACK')
jj.face_at(fl1 + 1, 'dizzy')
burst(TOP, fl1, n=16, puffs=8, mat=solid('HayBits', (220, 184, 70)), r=0.5)
hold(11)
camera(11, (74.4, 3.0, -1.6), (77, 12.5, 0.4), fov=56, roll=-6, shake=(0.85, 0.08),
       moves=[(0.15, (74.4, 3.0, -1.6), (77, 12.5, 0.4), -6), (0.85, (74.4, 3.0, -1.6), (79.5, 6.5, 3.5), -3)])

# 12. Mikey runs into the frame and brakes, then the line standing
f0, f1, _ = SH[12]
start(12, ('MIK', 'JJ'))
JJ.set(f0, at=SIT, yaw=RY(45), pitch=0, roll=0, pose='sit')
jj.face_at(f0, 'dizzy'); mik.face_at(f0, 'smug')
gait(MIK, f0, F(12, 0.8), W(69, 1.0), W(76, 1.5), run=True, brake=6)
MIK.set(F(12, 0.8) + 1, at=W(76, 1.5), yaw=RY(-121), pitch=0, pose='stand', interp='BACK')
say(3)
hold(12)
camera(12, (81.6, 2.8, -3.2), (74.5, 3.8, 1.6), fov=48, roll=3)

# 13-15. the talk over the shoulder: nobody moves, only the mouths and the eyes
f0, f1, _ = SH[13]
start(13, ('JJ', 'MIK'))
JJ.set(f0, at=SIT, yaw=RY(45), pose='sit_joy')
MIK.set(f0, at=W(76, 1.5), yaw=RY(-121), pitch=0, pose='stand')
jj.face_at(f0, 'joy'); mik.face_at(f0, 'smug')
say(4)
blinks(jj, f0 + 40, f1)
hold(13)
camera(13, (74.4, 4.4, -1.2), (79.6, 7.9, 3.7), fov=38, roll=0)

f0, f1, _ = SH[14]
start(14, ('SISV', 'JJ'))
SIS.set(f0, at=W(76.6, -1.6, 10), yaw=RY(-150), pitch=0, pose='creep_flowers')
anim_hide(HELD, f0, True)
JJ.set(f0, at=SIT, yaw=RY(30), pose='sit_joy', head=(-24, 0, 0))
sis.face_at(f0, 'smug'); jj.face_at(f0, 'joy')
say(5)
blinks(sis, f0, f1, 2.0)
hold(14)
camera(14, (86.8, 8.4, 7.6), (76.6, 12.8, -1.6), fov=38, roll=-4)

f0, f1, _ = SH[15]
start(15, ('MIK', 'JJ'))
MIK.set(f0, at=W(76, 1.5), yaw=RY(-121), pitch=0, pose='stand')
JJ.set(f0, at=SIT, yaw=RY(59), pose='sit_joy')
mik.face_at(f0, 'smug'); jj.face_at(f0, 'joy')
say(6)
blinks(mik, f0 + 30, f1)
hold(15)
camera(15, (80.4, 4.6, 0.6), (76, 4.2, 1.5), fov=40, roll=3)

# 16. the second dive at the stack; Mikey shouts standing
f0, f1, _ = SH[16]
start(16, ('SISV', 'JJ', 'MIK'))
SIS.set(f0, at=W(76.6, -1.6, 10), yaw=RY(-135), pitch=0, pose='creep_flowers')
JJ.set(f0, at=SIT, yaw=RY(59), pose='sit_joy')
MIK.set(f0, at=W(76, 1.5), yaw=RY(-121), pitch=0, pose='stand')
sis.face_at(f0, 'anger'); jj.face_at(f0, 'joy'); mik.face_at(f0, 'fear')
MIK.set(F(16, 0.15), pose='hands_up', interp='BACK')
fly(SIS, F(16, 0.2), F(16, 1.1), [W(76.6, -1.6, 10), W(78, 1, 8)], ease=ease_out, pitch=lambda t: 30 * t, face_move=False)
jj.face_at(F(16, 0.6), 'fear')
say(7)
anim_hide(HELD, f1 + 1, False)
hold(16)
camera(16, (68, 8.0, -6.0), (77, 7.4, 2), fov=58, roll=7)

# 17. they run toward us, she flies after them
f0, f1, _ = SH[17]
start(17, ('JJ', 'MIK', 'SISV'))
jj.face_at(f0, 'fear'); mik.face_at(f0, 'fear'); sis.face_at(f0, 'anger')
SIS.set(f0, pose='creep')
gait(JJ, f0, F(17, 2.4), W(78.5, -1.5), W(56, -1), run=True)
gait(MIK, F(17, 0.1), F(17, 2.5), W(72, 1.5), W(54, 1.5), run=True)
JJ.set(f1, at=W(56, -1))
fly(SIS, f0, f1, [W(79.5, 3.6, 6.5), W(64, 1, 5)], ease=lambda t: t, pitch=16)
hold(17)
camera(17, (60, 1.4, -6.5), (72, 3.2, 0), fov=48, roll=-4)

# 18. she swoops over them (down, hiding) and off; from the ground looking up, wide
f0, f1, _ = SH[18]
start(18, ('SISV', 'JJ', 'MIK'))
JJ.set(f0, at=W(56, -1), yaw=RY(90), pitch=0, pose='crouch')
MIK.set(f0, at=W(54, 1.5), yaw=RY(90), pitch=0, pose='cower')
jj.face_at(f0, 'fear'); mik.face_at(f0, 'fear')
SIS.set(f0, pose='creep')
fly(SIS, f0, F(18, 1.7), [W(64, 1, 5), W(56, 0.7, 6.5), W(38, -3, 16)], ease=lambda t: t, pitch=20)
hold(18)
camera(18, (57, 1.0, -8.5), (55, 6.5, 1), fov=60, roll=-9)

# 19. they run into the frame and brake
f0, f1, _ = SH[19]
start(19, ('JJ', 'MIK'))
jj.face_at(f0, 'fear'); mik.face_at(f0, 'fear')
gait(JJ, f0, F(19, 0.9), W(56, -1), W(46, -1), run=True, brake=6)
gait(MIK, F(19, 0.15), F(19, 1.05), W(54, 3), W(44.5, 3), run=True, brake=6)
MIK.set(f0, at=W(54, 3), yaw=RY(90), pose='stand')
JJ.set(F(19, 0.9) + 1, at=W(46, -1), yaw=RY(90), pitch=0, pose='worried', interp='BACK')
MIK.set(F(19, 1.05) + 1, at=W(44.5, 3), yaw=RY(90), pitch=0, pose='worried', interp='BACK')
hold(19)
camera(19, (38.5, 2.0, 0.5), (50, 3.4, 1), fov=52, roll=3)

# 20. far away, she flies off into the sky
f0, f1, _ = SH[20]
start(20, ('SISV',))
SIS.set(f0, pose='creep')
fly(SIS, f0, f1, [W(38, -3, 16), W(22, -12, 26)], ease=ease_in, pitch=24)
hold(20)
camera(20, (44, 1.6, 3), (36.5, 13, -4.5), fov=46, roll=10)

# 21. Mikey drops on his back
f0, f1, _ = SH[21]
start(21, ('MIK', 'JJ'))
JJ.set(f0, at=W(46, -1), yaw=RY(90), pitch=0, pose='look_up')
MIK.set(f0, at=W(44.5, 3), yaw=RY(90), pitch=0, pose='look_up')
jj.face_at(f0, 'fear'); mik.face_at(f0, 'fear')
fb = F(21, 0.4)
MIK.set(fb, pose='fall_back')
for k in range(1, 11):
    t = k / 10
    MIK.set(fb + k, at=W(44.5 - 0.6 * t, 3) + Vector((0, 0, 0.16 * t)), pitch=-86 * t * t)
burst(W(43.5, 3), F(21, 0.8), n=14, puffs=6)
hold(21)
camera(21, (40.6, 1.8, 7.4), (45.4, 2.6, 1.4), fov=50, roll=-4)

# ------------------------------------------------------------------ render
scene.camera = bpy.data.objects['S1']
scene.render.image_settings.file_format = 'PNG'
frames = FRAMES or [f for s in (ONLY or SH.keys()) for f in range(SH[s][0], SH[s][1] + 1)]
for f in frames:
    scene.frame_set(f)
    scene.render.filepath = os.path.join(OUT, f'f_{f:04d}.png')
    bpy.ops.render.render(write_still=True)
print('written', len(frames), 'frames to', OUT, 'of', END)
