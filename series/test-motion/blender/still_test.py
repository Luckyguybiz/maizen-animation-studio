"""One frame of the yard: the world, the noon, JJ, Mikey and the vampire sister (does the Blender base draw at all)."""
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import HERE, LIB, load_engine

load_engine()
from blender_engine.render_setup import reset_scene, MaterialLibrary
from blender_engine.sancho_cast import SanchoHero, to_blender
from blender_engine.sancho_world import load_zone, load_clouds, noon
from blender_engine.anim import look_quat

out = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else os.path.join(HERE, 'still.png')
scene = reset_scene(fps=30, width=1280, height=720, samples=8)
noon(scene)
load_zone(os.path.join(HERE, 'yard.npz'), os.path.join(HERE, 'atlas.png'))
print('clouds', load_clouds(os.path.join(LIB, 'zones', 'town.json'), (-200, 300, -250, 200)))
mats = MaterialLibrary('ligabka-clean')
jj = SanchoHero('JJ', LIB, 'jj', mats, faces=['calm', 'fear'], face='fear')
mik = SanchoHero('MIK', LIB, 'mikey', mats, faces=['calm', 'fear'], face='fear')
sis = SanchoHero('SISV', LIB, 'jj_sister_vampire', mats, faces=['smug'], face='smug')
jj.place(1, (57, -5), -90)
mik.place(1, (54.5, -1.5), -90)
sis.place(1, (60, -9), 120, height=0)
jj.ch.pose(1, 'scream_arms_out')
mik.ch.bone(1, 'arm_r_up', 80, 0, -20); mik.ch.bone(1, 'arm_r_low', 70)
sis.ch.bone(1, 'arm_r_up', 95, 0, -10); sis.ch.bone(1, 'arm_r_low', 40); sis.ch.bone(1, 'arm_l_up', 95, 0, 10); sis.ch.bone(1, 'arm_l_low', 40)
sis.ch.bone(1, 'leg_r_up', 30); sis.ch.bone(1, 'leg_r_low', 60)
cam_d = bpy.data.cameras.new('Cam')
cam_d.sensor_fit = 'VERTICAL'
cam_d.angle_y = math.radians(50)
cam = bpy.data.objects.new('Cam', cam_d)
scene.collection.objects.link(cam)
eye, look = to_blender((63, 3.6, 2)), to_blender((57, 4.0, -5))
cam.location = eye
cam.rotation_euler = look_quat(tuple(eye), tuple(look))
scene.camera = cam
scene.frame_set(1)
scene.render.image_settings.file_format = 'PNG'
scene.render.filepath = out
bpy.ops.render.render(write_still=True)
print('written', out)
