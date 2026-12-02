"""The heroes of a sancho library on the bending rig (the owner, 3 Dec 2026: «супер каменные модельки… Да, в Blender»).

The same character as the sancho film: its 64x64 skin, its big head (head.scale), slim arms, its flat faces (the
pictures the library draws for every face: calm, fear, anger..., with .blink and the mouth frames .m1 .m2 of a line)
laid on the front of the head as in Takuto's cartoons, and its extras (hair, cape, collar) as thin textured boxes.

  ch = SanchoHero('JJ', lib_dir, 'jj', mats, faces=['calm', 'fear'])
  ch.face_at(frame, 'fear')           # the face from this frame on
  ch.talk(f0, f1)                     # the mouth frames of a line (m1/m2 by turns every 0.1 s)
  ch.blink(frame)                     # a blink of 0.1 s

Sancho studs to Blender metres: 1 block = 2.5 studs = 1 m; (x, y, z) studs -> (x, -z, y) / 2.5; a sancho yaw (0
north -z, 90 west) is the rig's yaw 180 + yaw.
"""
import json
import math
import os
import re

import bmesh
import bpy
from mathutils import Vector

from .rig import MinecraftCharacter as _MC
from .anim import anim_hide

STUD = 2.5


def to_blender(p):
    """a sancho point in studs (x, y, z) to Blender metres"""
    return Vector((p[0] / STUD, -p[2] / STUD, p[1] / STUD))


def yaw_of(sancho_yaw):
    return 180.0 + sancho_yaw


def _img(lib, ref):
    return os.path.join(lib, 'images', re.sub(r'[^\w.\-]', '_', ref) + '.png')


def _sub(face, part):
    """the key of a face's frame: fear + m1 -> fear.m1, the loud fear! + m1 -> fear.m1!"""
    return f'{face[:-1]}.{part}!' if face.endswith('!') else f'{face}.{part}'


def _extra_box(name, png, w, h, d):
    """a thin box w x h x d metres with the picture on its front and back, its edges stretched on the sides"""
    mat = bpy.data.materials.new(f'Mat_{name}')
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes['Principled BSDF']
    bsdf.inputs['Roughness'].default_value = 0.6
    img = bpy.data.images.load(png, check_existing=True)
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = img
    tex.interpolation = 'Closest'
    nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    if 'Emission Color' in bsdf.inputs:
        nt.links.new(tex.outputs['Color'], bsdf.inputs['Emission Color'])
        bsdf.inputs['Emission Strength'].default_value = float(os.environ.get('PAL_CHAR_FILL', '0.32'))
    gt = nt.nodes.new('ShaderNodeMath')
    gt.operation = 'GREATER_THAN'
    gt.inputs[1].default_value = 0.5
    nt.links.new(tex.outputs['Alpha'], gt.inputs[0])
    nt.links.new(gt.outputs['Value'], bsdf.inputs['Alpha'])
    if hasattr(mat, 'blend_method'):
        mat.blend_method = 'CLIP'
    mesh = bpy.data.meshes.new(f'{name}_m')
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(w, d, h), verts=bm.verts)
    uv = bm.loops.layers.uv.new('UVMap')
    for f in bm.faces:
        n = f.normal
        for lp in f.loops:
            co = lp.vert.co
            u = (co.x / w + 0.5) if abs(n.y) > 0.5 or abs(n.z) > 0.5 else (co.y / d + 0.5)
            v = (co.z / h + 0.5) if abs(n.z) < 0.5 else (co.y / d + 0.5)
            if n.y > 0.5:  # the back: seen from behind, mirrored
                u = 1.0 - u
            lp[uv].uv = (u, v)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


class SanchoHero:
    def __init__(self, name, lib, cid, mats, faces=('calm',), face='calm'):
        self.name, self.lib, self.cid = name, lib, cid
        c = json.load(open(os.path.join(lib, 'characters', f'{cid}.json'), encoding='utf-8'))
        self.spec = c
        hs = float((c.get('head') or {}).get('scale', [1, 1, 1])[0])
        slim = (c.get('skin') or {}).get('model') == 'slim'
        self.ch = _MC(name, _img(lib, c['skin']['image']), mats, style='plain', clean_mode='none', has_hat=True,
                      extras=[], cartoon_face=False, slim=slim, head_scale=hs)
        self.arm = self.ch.arm
        self.head_scale = hs
        # (the extras and the faces are set on the head at its rest size; the head's scale carries them after)
        self.arm.pose.bones['head'].scale = (1, 1, 1)
        bpy.context.view_layer.update()
        self.faces = {}
        keys = set()
        for f in faces:
            keys.update({f, _sub(f, 'blink'), _sub(f, 'm1'), _sub(f, 'm2')})
        for k in sorted(keys):
            ref = c['faces'].get(k)
            if not ref:
                continue
            q = self._decal(f'{name}_Face_{k}', _img(lib, ref))
            self.faces[k] = q
            anim_hide(q, 1, False)
        for e in c.get('extras', []):
            self._extra(e)
        self.arm.pose.bones['head'].scale = (hs, hs, hs)
        bpy.context.view_layer.update()
        self.cur = None
        self.face_at(1, face)

    # ---------------------------------------------------------------- the flat face
    def _decal(self, name, png):
        mat = bpy.data.materials.new(f'Mat_{name}')
        mat.use_nodes = True
        nt = mat.node_tree
        bsdf = nt.nodes['Principled BSDF']
        bsdf.inputs['Roughness'].default_value = 0.6
        img = bpy.data.images.load(png, check_existing=True)
        tex = nt.nodes.new('ShaderNodeTexImage')
        tex.image = img
        tex.interpolation = 'Closest'
        tex.extension = 'CLIP'
        nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
        if 'Emission Color' in bsdf.inputs:
            nt.links.new(tex.outputs['Color'], bsdf.inputs['Emission Color'])
            bsdf.inputs['Emission Strength'].default_value = float(os.environ.get('PAL_CHAR_FILL', '0.32'))
        gt = nt.nodes.new('ShaderNodeMath')
        gt.operation = 'GREATER_THAN'
        gt.inputs[1].default_value = 0.5
        nt.links.new(tex.outputs['Alpha'], gt.inputs[0])
        nt.links.new(gt.outputs['Value'], bsdf.inputs['Alpha'])
        if hasattr(mat, 'blend_method'):
            mat.blend_method = 'CLIP'
        mesh = bpy.data.meshes.new(f'{name}_m')
        bm = bmesh.new()
        hw = 0.25
        vs = [bm.verts.new(p) for p in ((-hw, 0, -hw), (hw, 0, -hw), (hw, 0, hw), (-hw, 0, hw))]
        f = bm.faces.new(vs)
        uv = bm.loops.layers.uv.new('UVMap')
        for lp, c in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
            lp[uv].uv = c
        bm.to_mesh(mesh)
        bm.free()
        mesh.materials.append(mat)
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        # the front of the head (it faces -Y), just over the skin, under the hat layer
        self.ch._attach_world_extra(obj, 'head', (0.0, -0.2515, 1.75))
        return obj

    def _show(self, key, frame):
        if key == self.cur or key not in self.faces:
            return
        for k, q in self.faces.items():
            anim_hide(q, frame, k == key)
        self.cur = key

    def face_at(self, frame, face):
        self.base = face if face in self.faces else 'calm'
        self._show(self.base, frame)

    def blink(self, frame, fps=30):
        k = _sub(self.base, 'blink')
        if k in self.faces:
            self._show(k, frame)
            self._show(self.base, frame + max(2, round(0.1 * fps)))

    def talk(self, f0, f1, fps=30):
        step, i, f = max(2, round(0.1 * fps)), 0, f0
        while f < f1:
            self._show(_sub(self.base, 'm1') if i % 2 == 0 else _sub(self.base, 'm2'), f)
            f += step
            i += 1
        self._show(self.base, f1)

    # ---------------------------------------------------------------- the extras
    def _extra(self, e):
        png = _img(self.lib, e['image'])
        if not os.path.exists(png):
            return
        w, h, d = [v / 16.0 for v in e['size']]
        ox, oy, oz = [v / 16.0 for v in e.get('offset', [0, 0, 0])]
        obj = _extra_box(f'{self.name}_X_{e["name"]}', png, w, h, d)
        rot = e.get('rot')
        if rot:
            obj.rotation_euler = (math.radians(-rot[0]), math.radians(rot[2]), math.radians(rot[1]))
        # the part's centre at rest; the sancho part's (x right of the screen seen from the front, y up, z back) is
        # the rig's (-x, +z, +y): the hero faces -Y, its right is -X
        bone, centre = ('head', (0.0, 0.0, 1.75)) if e['attach'] == 'Head' else ('torso', (0.0, 0.0, 1.125))
        self.ch._attach_world_extra(obj, bone, (centre[0] - ox, centre[1] + oz, centre[2] + oy))
        if rot:
            obj.rotation_euler = (math.radians(-rot[0]), 0.0, 0.0)

    # ---------------------------------------------------------------- the place
    def place(self, frame, at_studs, yaw, height=0.0, **kw):
        p = to_blender((at_studs[0], height, at_studs[1]))
        self.ch.set_root(frame, loc=tuple(p), yaw=yaw_of(yaw), **kw)
