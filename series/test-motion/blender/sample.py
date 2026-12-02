"""A still of the new look (coordinator, 3 Dec 2026, after the owner on probe.mp4: «можно лучше сделать, именно свет
и окружение… локации должны быть проработаны»): the whole sancho town (streets, houses, fences, flower beds,
trees, lanterns), the far hills and woods under a light haze, a soft noon sun with the sky's bounce and the corner
darkness of the blocks, crisp 16 px textures; JJ and Mikey in the street look up at the vampire sister in the sky.

  blender -b --factory-startup -P sample.py -- <out.png> [--samples 32] [--cam x,y,z,lx,ly,lz]   (metres from JJ)
"""
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import HERE, LIB, load_engine

load_engine()
from blender_engine.render_setup import reset_scene, MaterialLibrary
from blender_engine.sancho_cast import SanchoHero, to_blender
from blender_engine.sancho_world import load_zone, load_clouds, noon, outdoor, load_hills
from blender_engine.anim import look_quat

# the look measured against the reference (light-ref.py --check: brightness 123, saturation 0.55, dark 0.4%) and the shot
for _k, _v in {
    'SKY': '2.4', 'EXPO': '-0.5', 'LIFT': '0.03', 'SAT': '1.15', 'HAZE': '0.5', 'ZONE_FILL': '0.06',
    'SD': '-7', 'SR': '0.3', 'SZ': '5.0', 'JYAW': '185', 'JHX': '-10', 'JHY': '0', 'JARMS': 'fright', 'MYAW': '160',
    'MHX': '-6', 'MHY': '-20', 'MR': '-1.2', 'MF': '-0.5', 'CB': '-4.6', 'CR': '1.4', 'CZ': '0.75', 'LF': '-2.0',
    'LR': '-0.3', 'LZ': '2.7',
}.items():
    os.environ.setdefault(_k, _v)

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = argv[0] if argv else os.path.join(HERE, 'sample.png')
SAMPLES = int(argv[argv.index('--samples') + 1]) if '--samples' in argv else 32

scene = reset_scene(fps=30, width=1280, height=720, samples=SAMPLES)
scene.view_settings.exposure = float(os.environ['EXPO'])
noon(scene)
load_zone(os.path.join(HERE, 'cache', 'town.npz'), os.path.join(HERE, 'atlas.png'),
          fill=float(os.environ.get('ZONE_FILL', '0.06')))
load_clouds(os.path.join(LIB, 'zones', 'town.json'), (-900, 900, -900, 900))
load_hills((0.0, 0.0))
outdoor(scene, haze=float(os.environ.get('HAZE', '0.5')), sky_light=float(os.environ.get('SKY', '1.0')),
        lift=float(os.environ.get('LIFT', '0')), sat=float(os.environ.get('SAT', '1.0')))
mats = MaterialLibrary('ligabka-clean')

J = Vector(to_blender((57, 0, -5))) + Vector((0.0, float(os.environ.get('JY', '-2.0')), float(os.environ.get('JZ', '0'))))   # the middle of the street
jj = SanchoHero('JJ', LIB, 'jj', mats, faces=['fear'], face='fear')
mik = SanchoHero('MIK', LIB, 'mikey', mats, faces=['worry'], face='worry')
sis = SanchoHero('SISV', LIB, 'jj_sister_vampire', mats, faces=['smug'], face='smug')


def at(ch, off, yaw_deg, pitch=0.0):
    ch.ch.set_root(1, loc=tuple(J + Vector(off)), yaw=yaw_deg, pitch=pitch, interp='LINEAR')


def bones(ch, d):
    for bn, (rx, ry, rz) in d.items():
        ch.ch.bone(1, bn, rx, ry, rz, interp='LINEAR')


F = Vector((-1.0, float(os.environ.get('FY', '0.12')), 0.0)).normalized()    # down the street to the west
RT = Vector((F.y, -F.x, 0.0))                # the right of that look
UP = Vector((0, 0, 1))


def yaw_to(d):
    """the rig's yaw that faces the horizontal direction d (yaw 0 faces -Y, 90 faces +X)"""
    return math.degrees(math.atan2(d.x, -d.y))


S = J + F * float(os.environ.get('SD', '6.5')) + RT * float(os.environ.get('SR', '-0.6')) + UP * float(os.environ.get('SZ', '4.6'))
M = J - RT * float(os.environ.get('MR', '1.15')) + F * float(os.environ.get('MF', '0.35'))
# JJ: turned to her, the head up to her, the right arm points at her (the reason: «What was THAT?!»)
at(jj, (0, 0, 0), yaw_to(S - J) + float(os.environ.get('JYAW', '-10')))
JARMS = {'point': {'arm_r_up': (140, 0, -8), 'arm_r_low': (10, 0, 0), 'arm_l_up': (14, 0, 16), 'arm_l_low': (30, 0, 0)},
         'fright': {'arm_r_up': (58, 0, -14), 'arm_r_low': (95, 0, 0), 'arm_l_up': (58, 0, 14), 'arm_l_low': (95, 0, 0)}}
bones(jj, dict({'head': (float(os.environ.get('JHX', '-26')), float(os.environ.get('JHY', '10')), 0), 'torso': (-6, 0, 0)},
               **JARMS[os.environ.get('JARMS', 'point')]))
# Mikey: a step aside, hands up to his chest, looks up too
at(mik, tuple(M - J), yaw_to(S - M) + float(os.environ.get('MYAW', '12')))
bones(mik, {'head': (float(os.environ.get('MHX', '-24')), float(os.environ.get('MHY', '-8')), 0), 'arm_r_up': (52, 0, -10), 'arm_r_low': (90, 0, 0),
            'arm_l_up': (52, 0, 10), 'arm_l_low': (90, 0, 0)})
# the sister: hangs in the air facing them, arms out, legs bent; looks down at JJ
at(sis, tuple(S - J), yaw_to(J - S))
bones(sis, {'head': (22, 0, 0), 'arm_r_up': (40, 0, -55), 'arm_r_low': (25, 0, 0), 'arm_l_up': (40, 0, 55),
            'arm_l_low': (25, 0, 0), 'leg_r_up': (18, 0, -4), 'leg_r_low': (35, 0, 0), 'leg_l_up': (-6, 0, 4),
            'leg_l_low': (20, 0, 0)})

if '--cam' in argv:
    v = [float(x) for x in argv[argv.index('--cam') + 1].split(',')]
    EYE, LOOK = J + Vector(v[:3]), J + Vector(v[3:6])
else:                                        # low, behind JJ's right shoulder, up past them to her
    EYE = J - F * float(os.environ.get('CB', '5.0')) + RT * float(os.environ.get('CR', '1.7')) + UP * float(os.environ.get('CZ', '0.7'))
    LOOK = J + F * float(os.environ.get('LF', '2.6')) + RT * float(os.environ.get('LR', '0.2')) + UP * float(os.environ.get('LZ', '3.0'))
cd = bpy.data.cameras.new('Cam')
cd.sensor_fit = 'VERTICAL'
cd.angle_y = math.radians(float(os.environ.get('FOV', '46')))
cd.clip_start = 0.05
cam = bpy.data.objects.new('Cam', cd)
scene.collection.objects.link(cam)
cam.location = EYE
cam.rotation_euler = look_quat(tuple(EYE), tuple(LOOK), float(os.environ.get('ROLL', '0')))
scene.camera = cam
scene.frame_set(1)
scene.render.image_settings.file_format = 'PNG'
scene.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print('written', OUT)
