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


GLOW_FROM = None     # (pictures of glowing blocks, pictures of the rest): set by sancho_film for a library


def _colours(paths, bright=False):
    out = set()
    for f in paths:
        im = bpy.data.images.load(f, check_existing=True)
        w, h = im.size
        px = np.asarray(im.pixels[:], np.float32).reshape(-1, 4)
        px = px[px[:, 3] > 0.5]
        if bright:
            px = px[(px[:, 0] + px[:, 1] + px[:, 2]) / 3 > 0.55]
        c = np.round(px[:, :3] * 255).astype(np.int64)
        out |= set(((c[:, 0] << 16) | (c[:, 1] << 8) | c[:, 2]).tolist())
    return out


def _glow_mask(img):
    """the lit pixels of the atlas (a lantern's, a torch's, glowstone's warm yellow): they glow a little"""
    w, h = img.size
    px = np.asarray(img.pixels[:], np.float32).reshape(h, w, 4)
    r, g, b, a = px[..., 0], px[..., 1], px[..., 2], px[..., 3]
    m = ((r > 0.85) & (g > 0.5) & (b < 0.45) & (r - b > 0.5) & (a > 0.5))
    if GLOW_FROM:
        # by the colours of the glowing blocks themselves (their crumbs in the library: a lantern, glowstone), less
        # the colours other blocks share (the yellow wool of an awning went glowing at night with the warm rule)
        glow, other = (_colours(GLOW_FROM[0], bright=True), _colours(GLOW_FROM[1]))
        keep = np.array(sorted(glow - other), np.int64)
        code = (np.round(px[..., 0] * 255).astype(np.int64) << 16) | (np.round(px[..., 1] * 255).astype(np.int64) << 8) | np.round(px[..., 2] * 255).astype(np.int64)
        m = np.isin(code, keep) & (a > 0.5) if keep.size else np.zeros_like(m)
    m = m.astype(np.float32)
    out = np.stack([m, m, m, np.ones_like(m)], axis=-1)
    gimg = bpy.data.images.new('AtlasGlow', w, h, alpha=False)
    gimg.pixels.foreach_set(out.ravel())
    gimg.pack()
    return gimg


def _atlas_material(atlas_png, fill=0.22, ao_gamma=0.8, glow=2.5):
    mat = bpy.data.materials.new('SanchoAtlas')
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes['Principled BSDF']
    bsdf.inputs['Roughness'].default_value = 1.0
    if 'Specular IOR Level' in bsdf.inputs:
        bsdf.inputs['Specular IOR Level'].default_value = 0.0   # (the traced sky on grass at a low angle went pale mint)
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
    # the game's corner darkness (AO), softened: the joints of blocks darken, the faces stay clean
    ao = nt.nodes.new('ShaderNodeVertexColor')
    ao.layer_name = 'ao'
    aog = nt.nodes.new('ShaderNodeGamma')
    aog.inputs['Gamma'].default_value = ao_gamma
    nt.links.new(ao.outputs['Color'], aog.inputs['Color'])
    mul2 = nt.nodes.new('ShaderNodeMix')
    mul2.data_type = 'RGBA'
    mul2.blend_type = 'MULTIPLY'
    mul2.inputs['Factor'].default_value = 1.0
    nt.links.new(mul.outputs['Result'], mul2.inputs['A'])
    nt.links.new(aog.outputs['Color'], mul2.inputs['B'])
    nt.links.new(mul2.outputs['Result'], bsdf.inputs['Base Color'])
    if 'Emission Color' in bsdf.inputs:
        # a faint fill (the shadows are never black) plus the glow of the lanterns
        gl = nt.nodes.new('ShaderNodeTexImage')
        gl.image = _glow_mask(tex.image)
        gl.interpolation = 'Closest'
        gl.image.colorspace_settings.name = 'Non-Color'
        nt.links.new(tex.inputs['Vector'].links[0].from_socket if tex.inputs['Vector'].links else _uv(nt), gl.inputs['Vector'])
        k = nt.nodes.new('ShaderNodeMath')
        k.operation = 'MULTIPLY_ADD'
        k.inputs[1].default_value = glow - fill
        k.inputs[2].default_value = fill
        nt.links.new(gl.outputs['Color'], k.inputs[0])
        nt.links.new(mul2.outputs['Result'], bsdf.inputs['Emission Color'])
        nt.links.new(k.outputs['Value'], bsdf.inputs['Emission Strength'])
    gt = nt.nodes.new('ShaderNodeMath')
    gt.operation = 'GREATER_THAN'
    gt.inputs[1].default_value = 0.5
    nt.links.new(tex.outputs['Alpha'], gt.inputs[0])
    nt.links.new(gt.outputs['Value'], bsdf.inputs['Alpha'])
    if hasattr(mat, 'blend_method'):
        mat.blend_method = 'CLIP'
    return mat


def _uv(nt):
    uvn = nt.nodes.new('ShaderNodeUVMap')
    uvn.uv_map = 'UVMap'
    for n in nt.nodes:
        if n.bl_idname == 'ShaderNodeTexImage' and not n.inputs['Vector'].links:
            nt.links.new(uvn.outputs['UV'], n.inputs['Vector'])
    return uvn.outputs['UV']


def load_zone(npz, atlas_png, name='World', fill=0.22):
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
    if 'ao' in d.files:
        A = d['ao'][I.ravel()].astype(np.float32)
        aoc = mesh.color_attributes.new('ao', 'FLOAT_COLOR', 'CORNER')
        aoc.data.foreach_set('color', np.stack([A, A, A, np.ones_like(A)], axis=1).ravel())
    mesh.materials.append(_atlas_material(atlas_png, fill=fill))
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


def outdoor(scene, haze=0.5, haze_rgb=(168, 204, 246), mist=(30.0, 260.0), sun_angle=3.0, crisp=0.75, sky_light=1.0,
            lift=0.0, sat=1.0, sky_tint=(214, 226, 244)):
    """the reference's outdoor look on top of reset_scene + noon: crisp pixels, soft sun shadows, the sky's bounce
    and the contact darkness (EEVEE's fast GI), a light haze on the distance (the sky itself is not hazed)"""
    ee = scene.eevee
    scene.render.filter_size = crisp                      # 1.5 px by default: the soap on the 16 px textures
    for k, v in (('use_raytracing', True), ('use_fast_gi', True), ('fast_gi_distance', 2.0),
                 ('fast_gi_step_count', 8), ('fast_gi_ray_count', 4), ('shadow_ray_count', 3), ('shadow_step_count', 6),
                 ('use_shadow_jitter_viewport', False), ('fast_gi_method', 'GLOBAL_ILLUMINATION')):
        if hasattr(ee, k):
            try:
                setattr(ee, k, v)
            except Exception:
                pass
    if hasattr(ee, 'ray_tracing_method'):
        ee.ray_tracing_method = 'SCREEN'
    # the sky's light: the shadows are lit, never black; the camera sees the deep blue sky, the world is lit by a
    # paler one (a blue light pushed the shadows cyan)
    wnt = scene.world.node_tree
    bg = next(n for n in wnt.nodes if n.bl_idname == 'ShaderNodeBackground')
    bg.inputs['Strength'].default_value = sky_light
    src = bg.inputs['Color'].links[0].from_socket if bg.inputs['Color'].links else None
    if src is not None:
        lp = wnt.nodes.new('ShaderNodeLightPath')
        mx = wnt.nodes.new('ShaderNodeMix')
        mx.data_type = 'RGBA'
        mx.inputs['B'].default_value = tuple((v / 255) ** 2.2 for v in sky_tint) + (1.0,)
        mx.inputs['Factor'].default_value = 1.0
        inv = wnt.nodes.new('ShaderNodeMath')
        inv.operation = 'SUBTRACT'
        inv.inputs[0].default_value = 1.0
        wnt.links.new(lp.outputs['Is Camera Ray'], inv.inputs[1])
        wnt.links.new(inv.outputs['Value'], mx.inputs['Factor'])
        wnt.links.new(src, mx.inputs['A'])
        wnt.links.new(mx.outputs['Result'], bg.inputs['Color'])
        # the camera sees the sky at strength 1 whatever the light: a second background for the camera ray
        k = wnt.nodes.new('ShaderNodeMath')
        k.operation = 'MULTIPLY_ADD'
        k.inputs[1].default_value = 1.0 - sky_light
        k.inputs[2].default_value = sky_light
        wnt.links.new(lp.outputs['Is Camera Ray'], k.inputs[0])
        wnt.links.new(k.outputs['Value'], bg.inputs['Strength'])
    sun = bpy.data.objects.get('Sun')
    if sun:
        sun.data.angle = math.radians(sun_angle)
    # the haze: the mist pass mixes the far ground toward the horizon's blue
    vl = scene.view_layers[0]
    vl.use_pass_mist = True
    scene.world.mist_settings.start, scene.world.mist_settings.depth = mist
    scene.world.mist_settings.falloff = 'QUADRATIC'
    nt = scene.node_tree
    rl = next(n for n in nt.nodes if n.bl_idname == 'CompositorNodeRLayers')
    link = rl.outputs['Image'].links[0]
    to = link.to_socket
    nt.links.remove(link)
    lt = nt.nodes.new('CompositorNodeMath')
    lt.operation = 'LESS_THAN'
    lt.inputs[1].default_value = 0.9999                   # the sky's mist is 1: no haze on it
    nt.links.new(rl.outputs['Mist'], lt.inputs[0])
    k = nt.nodes.new('CompositorNodeMath')
    k.operation = 'MULTIPLY'
    nt.links.new(rl.outputs['Mist'], k.inputs[0])
    nt.links.new(lt.outputs['Value'], k.inputs[1])
    k2 = nt.nodes.new('CompositorNodeMath')
    k2.operation = 'MULTIPLY'
    k2.inputs[1].default_value = haze
    nt.links.new(k.outputs['Value'], k2.inputs[0])
    mix = nt.nodes.new('CompositorNodeMixRGB')
    srgb = tuple((v / 255) ** 2.2 for v in haze_rgb) + (1.0,)
    mix.inputs[2].default_value = srgb
    nt.links.new(k2.outputs['Value'], mix.inputs[0])
    nt.links.new(rl.outputs['Image'], mix.inputs[1])
    last = mix.outputs['Image']
    if lift > 0:                                         # the deep shadows lifted (Takuto's dark share is 4%)
        cv = nt.nodes.new('CompositorNodeCurveRGB')
        c = cv.mapping.curves[3]
        c.points[0].location = (0.0, lift)
        c.points.new(0.25, 0.25 + lift * 0.6)
        c.points[-1].location = (1.0, 1.0)
        cv.mapping.update()
        nt.links.new(last, cv.inputs['Image'])
        last = cv.outputs['Image']
    if sat != 1.0:
        hs = nt.nodes.new('CompositorNodeHueSat')
        hs.inputs['Saturation'].default_value = sat
        nt.links.new(last, hs.inputs['Image'])
        last = hs.outputs['Image']
    nt.links.new(last, to)


def load_hills(center, r0=152.0, r1=520.0, cell=4.0, seed=3, ground=0.0):
    """the far land: blocky green hills and dark tree clumps from the town's edge to the horizon, and a grass floor
    under all of it (the haze softens them; they are the far plan of every shot)"""
    rng = np.random.default_rng(seed)
    cx, cy = center
    n = int(2 * r1 / cell)
    xs = cx - r1 + (np.arange(n) + 0.5) * cell
    ys = cy - r1 + (np.arange(n) + 0.5) * cell
    X, Y = np.meshgrid(xs, ys)
    D = np.hypot(X - cx, Y - cy)
    ph = rng.uniform(0, 2 * np.pi, 6)
    H = (np.sin(X / 37 + ph[0]) + np.sin(Y / 41 + ph[1]) + 0.6 * np.sin((X + Y) / 19 + ph[2])
         + 0.5 * np.sin((X - Y) / 13 + ph[3])) * 0.5 + 1.2
    H = np.clip(H, 0, None) * np.clip((D - r0) / 60, 0, 1) * (6 + 14 * np.clip((D - r0) / 250, 0, 1))
    H = np.round(H / 2) * 2
    tree = (rng.random(H.shape) < 0.22) & (D > r0 + 4)
    keep = (D > r0) & (D < r1)
    verts, cols, faces = [], [], []
    grass = [np.array(c) / 255 for c in ((92, 160, 58), (104, 172, 64), (84, 150, 54))]
    leaf = [np.array(c) / 255 for c in ((46, 104, 34), (56, 118, 40), (40, 92, 30))]
    side = np.array((120, 92, 60)) / 255

    def box(x0, y0, z0, x1, y1, z1, top, sidec):
        b = len(verts)
        verts.extend([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)])
        for f, c in (((4, 5, 6, 7), top), ((0, 1, 5, 4), sidec), ((1, 2, 6, 5), sidec), ((2, 3, 7, 6), sidec), ((3, 0, 4, 7), sidec)):
            faces.append(tuple(b + i for i in f))
            cols.append(c)

    for j, i in zip(*np.nonzero(keep)):
        x, y, h = X[j, i], Y[j, i], H[j, i]
        g = grass[rng.integers(3)] * rng.uniform(0.92, 1.06)
        if True:                                          # every cell: the flat ones are the meadow at the town's level
            box(x - cell / 2, y - cell / 2, ground - 3.4, x + cell / 2, y + cell / 2, ground + h, g, side * 0.9 + g * 0.1)
        if tree[j, i]:
            t = h + ground
            lc = leaf[rng.integers(3)] * rng.uniform(0.9, 1.1)
            box(x - 0.5, y - 0.5, t, x + 0.5, y + 0.5, t + 3, np.array((98, 74, 44)) / 255, np.array((98, 74, 44)) / 255)
            s = rng.uniform(2.0, 3.0)
            box(x - s, y - s, t + 2.5, x + s, y + s, t + 2.5 + rng.uniform(3, 5), lc, lc * 0.85)
    # the floor under the town and to the horizon
    R = r1 * 1.6
    b = len(verts)
    fz = ground - 3.3                                    # under the town's own ground (its paths are lower than 0)
    verts.extend([(cx - R, cy - R, fz), (cx + R, cy - R, fz), (cx + R, cy + R, fz), (cx - R, cy + R, fz)])
    faces.append((b, b + 1, b + 2, b + 3))
    cols.append(grass[0])
    mesh = bpy.data.meshes.new('Hills')
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    ca = mesh.color_attributes.new('col', 'FLOAT_COLOR', 'CORNER')
    lc = np.repeat(np.array([np.append(np.clip(c, 0, 1) ** 2.2, 1.0) for c in cols], np.float32), 4, axis=0)  # sRGB -> linear
    ca.data.foreach_set('color', lc.ravel())
    mat = bpy.data.materials.new('Hills')
    mat.use_nodes = True
    bs = mat.node_tree.nodes['Principled BSDF']
    bs.inputs['Roughness'].default_value = 1.0
    if 'Specular IOR Level' in bs.inputs:
        bs.inputs['Specular IOR Level'].default_value = 0.0
    vc = mat.node_tree.nodes.new('ShaderNodeVertexColor')
    vc.layer_name = 'col'
    mat.node_tree.links.new(vc.outputs['Color'], bs.inputs['Base Color'])
    mesh.materials.append(mat)
    obj = bpy.data.objects.new('Hills', mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj
