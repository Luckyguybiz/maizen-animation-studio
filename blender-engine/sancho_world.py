"""The world of a sancho film in Blender: a box of its zone mesh (series/test-motion/blender/crop_world.py makes the npz),
the blocky atlas, its clouds, and the clear noon of the reference (Takuto Vd2wj48og08: a deep blue sky 121, 178, 246,
white clouds, an even bright light; studio/tools/light-ref.py measures it).
"""
import json
import math
import os

import bpy
import numpy as np

from .sancho_cast import STUD


def _atlas_material(atlas_png, fill=0.22):
    mat = bpy.data.materials.new('SanchoAtlas')
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes['Principled BSDF']
    bsdf.inputs['Roughness'].default_value = 0.85
    if 'Specular IOR Level' in bsdf.inputs:
        bsdf.inputs['Specular IOR Level'].default_value = 0.1
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = bpy.data.images.load(atlas_png, check_existing=True)
    tex.interpolation = 'Closest'
    attr = nt.nodes.new('ShaderNodeVertexColor')
    attr.layer_name = 'tint'
    mul = nt.nodes.new('ShaderNodeMix')
    mul.data_type = 'RGBA'
    mul.blend_type = 'MULTIPLY'
    mul.inputs['Factor'].default_value = 1.0
    nt.links.new(tex.outputs['Color'], mul.inputs['A'])
    nt.links.new(attr.outputs['Color'], mul.inputs['B'])
    nt.links.new(mul.outputs['Result'], bsdf.inputs['Base Color'])
    if 'Emission Color' in bsdf.inputs and fill > 0:
        nt.links.new(mul.outputs['Result'], bsdf.inputs['Emission Color'])
        bsdf.inputs['Emission Strength'].default_value = fill
    gt = nt.nodes.new('ShaderNodeMath')
    gt.operation = 'GREATER_THAN'
    gt.inputs[1].default_value = 0.5
    nt.links.new(tex.outputs['Alpha'], gt.inputs[0])
    nt.links.new(gt.outputs['Value'], bsdf.inputs['Alpha'])
    if hasattr(mat, 'blend_method'):
        mat.blend_method = 'CLIP'
    return mat


def load_zone(npz, atlas_png, name='World'):
    d = np.load(npz)
    P = d['positions'].astype(np.float64)
    V = np.stack([P[:, 0], -P[:, 2], P[:, 1]], axis=1) / STUD
    I = d['indices'].astype(np.int64)
    mesh = bpy.data.meshes.new(name)
    mesh.vertices.add(V.shape[0])
    mesh.vertices.foreach_set('co', V.astype(np.float32).ravel())
    mesh.loops.add(I.size)
    mesh.loops.foreach_set('vertex_index', I.ravel().astype(np.int32))
    mesh.polygons.add(I.shape[0])
    mesh.polygons.foreach_set('loop_start', (np.arange(I.shape[0]) * 3).astype(np.int32))
    mesh.polygons.foreach_set('loop_total', np.full(I.shape[0], 3, np.int32))
    mesh.update(calc_edges=True)
    uv = mesh.uv_layers.new(name='UVMap')
    UV = d['uvs'][I.ravel()].astype(np.float32)
    UV[:, 1] = 1.0 - UV[:, 1]  # the atlas rows run down in the sancho mesh
    uv.data.foreach_set('uv', UV.ravel())
    col = mesh.color_attributes.new('tint', 'FLOAT_COLOR', 'CORNER')
    C = d['colors'][I.ravel()].astype(np.float32)
    col.data.foreach_set('color', np.concatenate([C, np.ones((C.shape[0], 1), np.float32)], axis=1).ravel())
    mesh.materials.append(_atlas_material(atlas_png))
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def load_clouds(zone_json, box, y_scale=1.0):
    """the white flat clouds of the zone over the box (x0, x1, z0, z1 in studs, with a margin)"""
    z = json.load(open(zone_json, encoding='utf-8'))
    parts = z if isinstance(z, list) else z['parts']
    mat = bpy.data.materials.new('Cloud')
    mat.use_nodes = True
    b = mat.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (1, 1, 1, 1)
    if 'Emission Color' in b.inputs:
        b.inputs['Emission Color'].default_value = (1, 1, 1, 1)
        b.inputs['Emission Strength'].default_value = 0.9
    x0, x1, z0, z1 = box
    n = 0
    for p in parts:
        if not str(p.get('path', '')).split('.')[-1].startswith('cloud'):
            continue
        cx, cy, cz = p['cf'][:3]
        if not (x0 <= cx <= x1 and z0 <= cz <= z1):
            continue
        sx, sy, sz = p['size']
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(cx / STUD, -cz / STUD, cy / STUD * y_scale))
        o = bpy.context.active_object
        o.scale = (sx / STUD, sz / STUD, sy / STUD)
        o.data.materials.append(mat)
        o.visible_shadow = False
        n += 1
    return n


def noon(scene, sun_energy=4.2):
    """the reference's clear noon: a sky deep blue at the top, paler to the horizon; a high warm-white sun"""
    world = bpy.data.worlds.get('World') or bpy.data.worlds.new('World')
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputWorld')
    bg = nt.nodes.new('ShaderNodeBackground')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    srgb = lambda c: tuple(((v / 255) ** 2.2) for v in c) + (1.0,)
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = srgb((132, 186, 248))
    ramp.color_ramp.elements[1].position = 0.45
    ramp.color_ramp.elements[1].color = srgb((84, 148, 238))
    nt.links.new(tc.outputs['Generated'], sep.inputs['Vector'])
    nt.links.new(sep.outputs['Z'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = 1.0
    nt.links.new(bg.outputs['Background'], out.inputs['Surface'])
    ld = bpy.data.lights.new('Sun', type='SUN')
    ld.energy = sun_energy
    ld.color = (1.0, 0.98, 0.94)
    ld.angle = math.radians(2.0)
    sun = bpy.data.objects.new('Sun', ld)
    sun.rotation_euler = (math.radians(38), math.radians(0), math.radians(-35))
    scene.collection.objects.link(sun)
    return sun
