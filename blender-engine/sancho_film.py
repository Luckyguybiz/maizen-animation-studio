"""A sancho plan drawn by Blender: the engine stages, Blender paints (the coordinator, 3 Dec 2026: ep10 whole in
Blender, «план sancho остаётся языком постановки, Blender — рисовальщик»).

The engine's own renderer tells every frame as data (render-blocky.ts --cache-plan --dump-states DIR: the camera,
every actor's root, parts and bends, the face with its mouth, the props and the light; the same states it draws).
This module plays those states back in Blender on the bodies of sancho_bodies.ts (the skins boxed as the engine boxes
them, the halves of the limbs turning at the elbow and the knee), in the world of the zone (the library's mesh, its
clouds, hills to the horizon) under the noon of sample.png or a bright night.

What is carried: the cut and the camera of every frame (place, turn, fovY), the actors (visible or not, every part,
the bends), the face of the frame (the emotion, the mouth m1/m2 of the takes, the blink, the sign `!`), the props of
the library (placed, scaled, held in a hand), the zone, the day or the night of the light. Not carried (yet): the fx
of the engine (dust, poof, hearts), labels, the words of the captions, the beam of the sun.
"""
import glob
import json
import math
import os

import bpy
import numpy as np
from mathutils import Matrix, Vector

from .sancho_cast import STUD, _img
from .sancho_world import _atlas_material, load_clouds, load_hills, noon, outdoor

C3 = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0)))     # sancho (x east, y up, z south) -> Blender (x, -z, y)
PARTS = ('Head', 'Torso', 'Right Arm', 'Left Arm', 'Right Leg', 'Left Leg')
LIMBS = ('Right Arm', 'Left Arm', 'Right Leg', 'Left Leg')


# ---------------------------------------------------------------- states
def read_states(d):
    """the frames of all the shot files in the order of the shots; a state's `frame` counts from the start of its shot
    (render-blocky keeps a shot's key when an edit before it moves it), so the film's frame is laid here"""
    import re
    def key(f):
        m = re.match(r'shot-(\d+)(.*)\.jsonl$', os.path.basename(f))
        return (int(m.group(1)), m.group(2)) if m else (1 << 30, os.path.basename(f))
    frames = []
    for f in sorted(glob.glob(os.path.join(d, 'shot-*.jsonl')), key=key):
        with open(f, encoding='utf-8') as fh:
            part = [json.loads(l) for l in fh if l.strip()]
        part.sort(key=lambda s: s['frame'])
        frames += part
    for i, s in enumerate(frames):
        s['frame'] = i
    return frames


def cf_matrix(cf, k=1.0, camera=False):
    """a CFrame (x, y, z, R row by row) as a Blender world matrix; a camera keeps its own axes (it looks along -Z)"""
    R = Matrix((cf[3:6], cf[6:9], cf[9:12]))
    rot = C3 @ R if camera else C3 @ R @ C3.transposed()
    M = rot.to_4x4()
    M.translation = C3 @ Vector(cf[:3]) / STUD
    if k != 1.0:
        M = M @ Matrix.Scale(k, 4)
    return M


def rot_x(deg):
    a = math.radians(deg)
    return Matrix(((1, 0, 0), (0, math.cos(a), -math.sin(a)), (0, math.sin(a), math.cos(a))))


def cf_mul(cf, R3):
    R = Matrix((cf[3:6], cf[6:9], cf[9:12])) @ R3
    return list(cf[:3]) + [R[i][j] for i in range(3) for j in range(3)]


# ---------------------------------------------------------------- materials
_MATS = {}


def skin_material(png, clip, fill=None):
    """a picture of a body: crisp pixels, matte, a faint fill so the shade side is never black; `clip`: holes where alpha
    is under a half (the second layer, the face)"""
    key = (png, clip)
    if key in _MATS:
        return _MATS[key]
    fill = float(os.environ.get('PAL_CHAR_FILL', '0.18')) if fill is None else fill
    mat = bpy.data.materials.new(os.path.basename(png))
    mat.use_nodes = True
    nt = mat.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = 1.0
    if 'Specular IOR Level' in b.inputs:
        b.inputs['Specular IOR Level'].default_value = 0.0
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = bpy.data.images.load(png, check_existing=True) if os.path.exists(png) else None
    tex.interpolation = 'Closest'
    tex.extension = 'CLIP' if clip else 'REPEAT'
    nt.links.new(tex.outputs['Color'], b.inputs['Base Color'])
    if 'Emission Color' in b.inputs:
        nt.links.new(tex.outputs['Color'], b.inputs['Emission Color'])
        b.inputs['Emission Strength'].default_value = fill
    if clip:
        gt = nt.nodes.new('ShaderNodeMath')
        gt.operation = 'GREATER_THAN'
        gt.inputs[1].default_value = 0.5
        nt.links.new(tex.outputs['Alpha'], gt.inputs[0])
        nt.links.new(gt.outputs['Value'], b.inputs['Alpha'])
        if hasattr(mat, 'surface_render_method'):
            mat.surface_render_method = 'DITHERED'
    _MATS[key] = mat
    return mat


def box_mesh(name, pieces):
    """one mesh of sancho BoxMeshes (studs, the part's frame, uv v down): [(BoxMesh, material)]"""
    V, F, UV, MI, mats = [], [], [], [], []
    for m, mat in pieces:
        if mat not in mats:
            mats.append(mat)
        mi = mats.index(mat)
        base = len(V)
        P = m['positions']
        for i in range(0, len(P), 3):
            V.append(tuple(C3 @ Vector(P[i:i + 3]) / STUD))
        I = m['indices']
        uv = m['uvs']
        for t in range(0, len(I), 3):
            tri = I[t:t + 3]
            F.append(tuple(base + j for j in tri))
            UV += [(uv[2 * j], 1.0 - uv[2 * j + 1]) for j in tri]
            MI.append(mi)
    me = bpy.data.meshes.new(name)
    me.from_pydata(V, [], F)
    lay = me.uv_layers.new(name='UVMap')
    lay.data.foreach_set('uv', np.asarray(UV, np.float32).ravel())
    for mat in mats:
        me.materials.append(mat)
    me.polygons.foreach_set('material_index', MI)
    me.update()
    return me


def new_object(name, me, parent=None):
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    if parent is not None:
        o.parent = parent
    return o


# ---------------------------------------------------------------- keys
class Track:
    """the world matrix of an object frame by frame, written as fcurves in one go (keyframe_insert per frame is slow)"""

    def __init__(self, obj):
        self.obj = obj
        obj.rotation_mode = 'QUATERNION'
        self.f, self.loc, self.rot, self.scl = [], [], [], []
        self.vis = []
        self.alpha = None                            # a half-seen prop: its share seen frame by frame (object colour)
        self.rgb = None                              # an effect's piece: its tint frame by frame (object colour)

    def put(self, frame, M, visible=True, alpha=1.0, rgb=(1.0, 1.0, 1.0)):
        loc, q, s = M.decompose()
        if self.rot:
            q.make_compatible(self.rot[-1])
        self.f.append(frame)
        self.loc.append(tuple(loc))
        self.rot.append(q)
        self.scl.append(tuple(s))
        self.vis.append(visible)
        if self.alpha is not None:
            self.alpha.append(alpha)
        if self.rgb is not None:
            self.rgb.append(tuple(rgb))

    def write(self):
        o = self.obj
        if not self.f:
            return
        if self.f[0] > 1:                            # an object born late is hidden before its first frame
            self.f.insert(0, 1)
            self.loc.insert(0, self.loc[0]); self.rot.insert(0, self.rot[0]); self.scl.insert(0, self.scl[0])
            self.vis.insert(0, False)
        o.animation_data_create()
        act = o.animation_data.action or bpy.data.actions.new(o.name + 'Action')
        o.animation_data.action = act
        F = np.asarray(self.f, np.float32)
        chans = [('location', self.loc, 3, 0), ('rotation_quaternion', [tuple(q) for q in self.rot], 4, 0), ('scale', self.scl, 3, 0)]
        if self.alpha is not None:
            if len(self.alpha) < len(F):                     # the hidden frame put in front of a late object
                self.alpha.insert(0, 0.0)
            chans.append(('color', [(a,) for a in self.alpha], 1, 3))
        if self.rgb is not None:
            if len(self.rgb) < len(F):
                self.rgb.insert(0, self.rgb[0])
            chans.append(('color', self.rgb, 3, 0))
        for path, data, n, at in chans:
            A = np.asarray(data, np.float32)
            for i in range(n):
                fc = _fcurve(o, act, path, at + i)
                fc.keyframe_points.add(len(F))
                fc.keyframe_points.foreach_set('co', np.stack([F, A[:, i]], axis=1).ravel())
                fc.keyframe_points.foreach_set('interpolation', np.full(len(F), 1, np.int32))  # LINEAR
                fc.update()
        vis_keys(o, self.f, self.vis)


def _fcurve(o, act, path, i):
    if hasattr(act, 'fcurve_ensure_for_datablock'):           # Blender 4.4+: slotted actions
        return act.fcurve_ensure_for_datablock(o, path, index=i)
    return act.fcurves.new(path, index=i)


def vis_keys(o, frames, vis):
    """hide_render (and the viewport) keyed where the visibility changes"""
    last = None
    for f, v in zip(frames, vis):
        if v != last:
            o.hide_render = not v
            o.hide_viewport = not v
            o.keyframe_insert('hide_render', frame=f)
            o.keyframe_insert('hide_viewport', frame=f)
            last = v


# ---------------------------------------------------------------- bodies
class Body:
    """one actor of the plan on the boxes of its character (sancho_bodies.ts)"""

    def __init__(self, aid, asset, lib):
        self.id, self.a, self.lib = aid, asset, lib
        skin = _img(lib, asset['skin'])
        base, over = skin_material(skin, False), skin_material(skin, True)
        self.obj, self.fore = {}, {}
        for p in PARTS:
            g = asset['parts'][p]
            pieces = [(g['base'], base), (g['over'], over)]
            pieces += [(e['mesh'], skin_material(_img(lib, e['image']), True)) for e in asset['extras'] if e['attach'] == p]
            self.obj[p] = new_object(f'{aid}.{p}', box_mesh(f'{aid}.{p}', pieces))
            if p in LIMBS:
                self.fore[p] = new_object(f'{aid}.{p}.fore', box_mesh(f'{aid}.{p}.fore', [(g['fore'], base), (g['foreOver'], over)]))
        self.track = {p: Track(o) for p, o in self.obj.items()}
        self.track.update({('fore', p): Track(o) for p, o in self.fore.items()})
        self.faces = {}            # image path -> plane on the head
        self.face_of = []          # (frame, image path or None, sticker path or None)

    def face_image(self, face, eyes):
        """player.ts setFace: lids over a half show the blink of the face (with the mouth of the moment)"""
        faces = self.a['faces']
        head, _, mouth = face.partition('.m') if '.m' in face else (face, '', '')
        blink = f'{head}.blink' + (f'.m{mouth}' if mouth else '')
        name = blink if (eyes or 0) >= 0.5 and blink in faces else face
        own = faces.get(name)
        fid = own or faces.get(self.a['defaultFace'])
        st = faces.get(f'{name}!') if own else None
        return (_img(self.lib, fid) if fid else None), (_img(self.lib, st) if st else None)

    def plane(self, png, sticker=False):
        key = (png, sticker)
        if key not in self.faces:
            me = box_mesh(f'{self.id}.face', [(self.a['sticker' if sticker else 'face'], skin_material(png, True))])
            o = new_object(f'{self.id}.face', me, parent=self.obj['Head'])
            o.matrix_parent_inverse = Matrix.Identity(4)
            o.visible_shadow = False
            self.faces[key] = o
        return self.faces[key]

    def put(self, frame, s):
        vis = bool(s.get('visible')) and bool(s.get('parts'))
        k = float(s.get('scale', 1.0))
        parts = s.get('parts') or {}
        bend = s.get('bend') or {}
        for p in PARTS:
            cf = parts.get(p)
            M = cf_matrix(cf, k) if cf else Matrix.Translation((0, 0, -500))
            self.track[p].put(frame, M, vis)
            if p in LIMBS:
                b = float(bend.get(p, 0.0))
                turn = -1.0 if p.endswith('Leg') else 1.0
                Mf = cf_matrix(cf_mul(cf, rot_x(turn * b)), k) if cf else M
                self.track[('fore', p)].put(frame, Mf, vis)
        img, st = self.face_image(s.get('face', 'calm'), s.get('eyes', 0)) if vis else (None, None)
        self.face_of.append((frame, img, st))

    def write(self):
        for t in self.track.values():
            t.write()
        frames = [f for f, _, _ in self.face_of]
        for img in {i for _, i, _ in self.face_of if i}:
            vis_keys(self.plane(img), frames, [i == img for _, i, _ in self.face_of])
        for st in {s for _, _, s in self.face_of if s}:
            vis_keys(self.plane(st, sticker=True), frames, [s == st for _, _, s in self.face_of])


# ---------------------------------------------------------------- props
def atlas_mesh(name, d, atlas, fill, material=None):
    """a mesh of the library (meshes/blocky_*.json: positions, uvs of the atlas, colors, indices, light); `material`
    in place of the atlas's for a mesh with a picture of its own (an item of the game, a creature)"""
    P = np.asarray(d['positions'], np.float64).reshape(-1, 3)
    I = np.asarray(d['indices'], np.int64).reshape(-1, 3)
    P = separate_twins(P, I, eps=0.025)[0]   # a flower item, a door: the twins apart
    V = np.stack([P[:, 0], -P[:, 2], P[:, 1]], axis=1) / STUD
    me = bpy.data.meshes.new(name)
    me.from_pydata(V.tolist(), [], I.tolist())
    uv = me.uv_layers.new(name='UVMap')
    UV = np.asarray(d['uvs'], np.float32).reshape(-1, 2)[I.ravel()]
    UV[:, 1] = 1.0 - UV[:, 1]
    uv.data.foreach_set('uv', UV.ravel())
    Cc = np.asarray(d.get('colors') or [1.0] * P.size, np.float32).reshape(-1, 3)[I.ravel()]
    col = me.color_attributes.new('tint', 'FLOAT_COLOR', 'CORNER')
    col.data.foreach_set('color', np.concatenate([Cc, np.ones((Cc.shape[0], 1), np.float32)], axis=1).ravel())
    ao = me.color_attributes.new('ao', 'FLOAT_COLOR', 'CORNER')
    ao.data.foreach_set('color', np.ones(Cc.shape[0] * 4, np.float32))
    me.materials.append(material or _atlas_material(atlas, fill=fill))
    me.update()
    return me


def seen_share(png, uvs, indices, box=False):
    """the share of a mesh's triangles whose middle falls on a pixel you can see (alpha over a half) of its picture: a prop
    whose picture is all air there is drawn and not seen (03.12, video 9 c02: the potion took the atlas).
    `box`: a triangle counts when any pixel of its uv box is seen. For a block of the atlas: bars, a grate, a cross of a
    flower are air between their pixels by design (04.12, video 6: the cell door was 0.67 by the middles, 1.0 by boxes)"""
    img = bpy.data.images.load(png, check_existing=True)
    w, h = img.size
    if not w or not h or not uvs:
        return 0.0
    px = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(px)
    A = px.reshape(h, w, 4)[:, :, 3]
    T = np.asarray(uvs, np.float64).reshape(-1, 2)[np.asarray(indices, np.int64).reshape(-1, 3)]
    if box:
        D = (A[::-1] > 0.5).astype(np.int64)                              # rows top down, as the uvs count them
        S = np.zeros((h + 1, w + 1), np.int64)
        S[1:, 1:] = D.cumsum(0).cumsum(1)
        x0 = np.clip(np.floor(T[:, :, 0].min(1) * w + 1e-6).astype(int), 0, w - 1)
        x1 = np.clip(np.ceil(T[:, :, 0].max(1) * w - 1e-6).astype(int), x0 + 1, w)
        y0 = np.clip(np.floor(T[:, :, 1].min(1) * h + 1e-6).astype(int), 0, h - 1)
        y1 = np.clip(np.ceil(T[:, :, 1].max(1) * h - 1e-6).astype(int), y0 + 1, h)
        return float(((S[y1, x1] - S[y0, x1] - S[y1, x0] + S[y0, x0]) > 0).mean())
    UV = T.mean(axis=1)
    x = np.clip((UV[:, 0] * w).astype(int), 0, w - 1)
    y = np.clip(((1.0 - UV[:, 1]) * h).astype(int), 0, h - 1)          # rows of the file top down, Blender's bottom up
    return float((A[y, x] > 0.5).mean())


# A prop of the atlas whose picture is see-through by halves (a raindrop: a blue tile of alpha 0.4 inside, 0.64 at the
# rim) is drawn as the engine draws it, half-seen, not clipped at a half: clipped, only its rim stayed, and the drops by
# the lens were blue lattice cubes over the frame (video 3 s25, 4 Dec 2026). The films 6-8 and 10 keep their picture;
# video 9 is drawn again from the first frame (24 Dec 2026): its love cloud must be pink and its healing rain blue.
GLASS_FROZEN = {'ep6-prison', 'ep7-giant-obby', 'ep8-vampire', 'ep10-vampire-city'}
GLASS_SHARE = 0.6                  # of a prop's triangles whose uv box is mostly half-seen pixels
AIR_NEAR, AIR_FAR = 5.0, 9.0       # studs: as the engine's particles.ts, a thing of the air is not drawn nearer the lens


def glass_share(png, uvs, indices):
    """the share of a mesh's triangles whose uv box is mostly pixels of alpha between 0.15 and 0.85"""
    img = bpy.data.images.load(png, check_existing=True)
    w, h = img.size
    if not w or not h or not uvs:
        return 0.0
    px = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(px)
    A = px.reshape(h, w, 4)[::-1, :, 3]                                   # rows top down, as the uvs count them
    D = ((A > 0.15) & (A < 0.85)).astype(np.int64)
    S = np.zeros((h + 1, w + 1), np.int64)
    S[1:, 1:] = D.cumsum(0).cumsum(1)
    T = np.asarray(uvs, np.float64).reshape(-1, 2)[np.asarray(indices, np.int64).reshape(-1, 3)]
    x0 = np.clip(np.floor(T[:, :, 0].min(1) * w + 1e-6).astype(int), 0, w - 1)
    x1 = np.clip(np.ceil(T[:, :, 0].max(1) * w - 1e-6).astype(int), x0 + 1, w)
    y0 = np.clip(np.floor(T[:, :, 1].min(1) * h + 1e-6).astype(int), 0, h - 1)
    y1 = np.clip(np.ceil(T[:, :, 1].max(1) * h - 1e-6).astype(int), y0 + 1, h)
    mid = S[y1, x1] - S[y0, x1] - S[y1, x0] + S[y0, x0]
    return float((mid >= 0.5 * (x1 - x0) * (y1 - y0)).mean())


class Props:
    def __init__(self, lib, atlas, fill):
        self.lib, self.atlas, self.fill = lib, atlas, fill
        self.track = {}
        self.glass_mat = None
        film = os.path.basename(os.path.dirname(os.path.abspath(lib)))
        self.glassy = os.environ.get('SANCHO_GLASS_PROPS', '0' if film in GLASS_FROZEN else '1') == '1'
        self.glass = {}                           # a prop drawn half-seen: name -> share of its triangles
        self.missing = set()
        self.blank = {}                           # a prop whose picture is mostly air where its uvs fall: name -> share seen

    def picture(self, name):
        """the picture of a prop: its own (props/<name>.json textureId: an item of the game, a creature) or the atlas"""
        f = os.path.join(self.lib, 'props', f'{name}.json')
        try:
            with open(f, encoding='utf-8') as fh:
                tex = (json.load(fh).get('parts') or [{}])[0].get('textureId')
        except (OSError, ValueError):
            tex = None
        png = _img(self.lib, tex) if tex else None
        return png if png and os.path.exists(png) and os.path.abspath(png) != os.path.abspath(self.atlas) else None

    def obj(self, pid, asset):
        if pid in self.track:
            return self.track[pid]
        name = asset.split(':', 1)[-1]
        f = os.path.join(self.lib, 'meshes', f'blocky_prop-{name}.json')
        if not os.path.exists(f):
            self.missing.add(asset)
            self.track[pid] = None
            return None
        with open(f, encoding='utf-8') as fh:
            d = json.load(fh)
        own = self.picture(name)
        mat = skin_material(own, True) if own else None
        glass = False
        if not own and self.glassy:
            g = glass_share(self.atlas, d.get('uvs') or [], d.get('indices') or [])
            if g >= GLASS_SHARE:
                mat = self.glass_material()
                self.glass[name] = round(g, 2)
                glass = True
        share = seen_share(own or self.atlas, d.get('uvs') or [], d.get('indices') or [], box=not own)
        # (an item of the game is pressed out of its opaque pixels: all its uvs fall on a pixel seen; on the atlas the
        # potion's fell on 38%. Glass and leaves of a block prop may stay under: a warning, read it with the sheet)
        if share < 0.8:
            self.blank[name] = round(share, 2)
        o = new_object(f'prop.{pid}', atlas_mesh(f'prop.{name}', d, self.atlas, self.fill, material=mat))
        self.track[pid] = Track(o)
        if glass:
            self.track[pid].alpha = []
        return self.track[pid]

    def glass_material(self):
        """the atlas's material with its alpha as it is (blended), not clipped at a half"""
        if self.glass_mat is None:
            mat = _atlas_material(self.atlas, fill=self.fill)
            mat.name = 'SanchoAtlasGlass'
            nt = mat.node_tree
            tex = next(n for n in nt.nodes if n.type == 'TEX_IMAGE' and n.image and n.image.colorspace_settings.name != 'Non-Color')
            # the texture's alpha times the object's (a drop near the lens fades out, as the engine's air does)
            info = nt.nodes.new('ShaderNodeObjectInfo')
            mul = nt.nodes.new('ShaderNodeMath')
            mul.operation = 'MULTIPLY'
            nt.links.new(tex.outputs['Alpha'], mul.inputs[0])
            nt.links.new(info.outputs['Alpha'], mul.inputs[1])
            nt.links.new(mul.outputs[0], nt.nodes['Principled BSDF'].inputs['Alpha'])
            if hasattr(mat, 'surface_render_method'):
                mat.surface_render_method = 'BLENDED'
            if hasattr(mat, 'blend_method'):
                mat.blend_method = 'BLEND'
            # only the near faces: front and back over each other made a drop a solid blue bar
            mat.use_backface_culling = True
            if hasattr(mat, 'use_transparency_overlap'):
                mat.use_transparency_overlap = False
            if hasattr(mat, 'show_transparent_back'):
                mat.show_transparent_back = False
            self.glass_mat = mat
        return self.glass_mat

    def put(self, frame, s, actors):
        eye = s['camera']['cf'][:3]
        for p in s.get('props', []):
            t = self.obj(p['id'], p.get('asset', ''))
            if t is None:
                continue
            if t.alpha is not None and not p.get('attachTo'):
                # a half-seen prop of the air (a raindrop) is not drawn nearer the lens than AIR_NEAR studs and comes in
                # to AIR_FAR, as the engine's particles (particles.ts): by the lens it filled the frame, a blue pillar
                # 1.5 blocks tall beside Mikey (video 3 s25 27.4 s, 4 Dec 2026)
                d = sum((a - b) ** 2 for a, b in zip(p['cf'][:3], eye)) ** 0.5
                a = min(1.0, max(0.0, (d - AIR_NEAR) / (AIR_FAR - AIR_NEAR)))
                if a <= 0.0:
                    t.put(frame, Matrix.Translation((0, 0, -500)), False, 0.0)
                    continue
                t.put(frame, cf_matrix(p['cf'], float(p.get('scale') or 1.0)), bool(p.get('visible', True)), a)
                continue
            k = float(p.get('scale') or 1.0)
            at = p.get('attachTo')
            if at:
                a = actors.get(at['actor'])
                part = (a or {}).get('parts', {}).get(at['part'])
                if not part:
                    t.put(frame, Matrix.Translation((0, 0, -500)), False)
                    continue
                M = cf_matrix(part) @ cf_matrix(at['grip'])
                if k != 1.0:
                    M = M @ Matrix.Scale(k, 4)
            else:
                M = cf_matrix(p['cf'], k)
            t.put(frame, M, bool(p.get('visible', True)))
        # a prop of other frames that this one does not name is hidden
        named = {p['id'] for p in s.get('props', [])}
        for pid, t in self.track.items():
            if t is not None and pid not in named:
                t.put(frame, Matrix.Translation((0, 0, -500)), False)

    def write(self):
        for t in self.track.values():
            if t is not None:
                t.write()


# ---------------------------------------------------------------- effects
_UNIT = None


def unit_cube():
    global _UNIT
    if _UNIT is None:
        _UNIT = bpy.data.meshes.new('fxbox')
        v = [(x, y, z) for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)]
        f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        _UNIT.from_pydata(v, [], f)
        uv = _UNIT.uv_layers.new(name='UVMap')
        uv.data.foreach_set('uv', [c for _ in f for c in (0, 0, 1, 0, 1, 1, 0, 1)])
        _UNIT.update()
    return _UNIT


def color_material(rgb, alpha):
    key = ('rgb', tuple(rgb), round(alpha, 2))
    if key in _MATS:
        return _MATS[key]
    mat = bpy.data.materials.new('fx')
    mat.use_nodes = True
    b = mat.node_tree.nodes['Principled BSDF']
    c = tuple((v / 255) ** 2.2 for v in rgb) + (1.0,)
    b.inputs['Base Color'].default_value = c
    if 'Emission Color' in b.inputs:
        b.inputs['Emission Color'].default_value = c
        b.inputs['Emission Strength'].default_value = 0.3
    b.inputs['Alpha'].default_value = alpha
    if hasattr(mat, 'surface_render_method'):
        mat.surface_render_method = 'DITHERED'
    _MATS[key] = mat
    return mat


class Effects:
    """the engine's effects as it lays them out (dust, sparks, poof, hearts: boxes, crumbs of a block's picture): a pool
    of boxes per effect and instance, each keyed every frame and hidden where the effect has fewer pieces"""

    def __init__(self, lib):
        self.lib = lib
        self.track = {}
        # the pieces with a picture drawn as the engine draws them: the picture's alpha as it is, times the decal's
        # (its transparency frame by frame), tinted by the decal's colour, glowing (the decals are not lit). Clipped at
        # a half and white, the red flash of video 4 s16 (the sister's spell) and the white flash of lightning were
        # a flat opaque square over the frame and the crumbs of video 3 s03 a tan block (4 Dec 2026). Films 6-10 keep
        # their picture (GLASS_FROZEN)
        film = os.path.basename(os.path.dirname(os.path.abspath(lib)))
        self.glow = os.environ.get('SANCHO_FX_GLOW', '0' if film in GLASS_FROZEN else '1') == '1'
        self.mats = {}

    def glow_material(self, png):
        if png not in self.mats:
            mat = bpy.data.materials.new('fxglow.' + os.path.basename(png))
            mat.use_nodes = True
            nt = mat.node_tree
            for n in list(nt.nodes):
                if n.type != 'OUTPUT_MATERIAL':
                    nt.nodes.remove(n)
            out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
            tex = nt.nodes.new('ShaderNodeTexImage')
            tex.image = bpy.data.images.load(png, check_existing=True) if os.path.exists(png) else None
            tex.interpolation = 'Closest'
            tex.extension = 'CLIP'
            info = nt.nodes.new('ShaderNodeObjectInfo')
            tint = nt.nodes.new('ShaderNodeMix')
            tint.data_type = 'RGBA'
            tint.blend_type = 'MULTIPLY'
            tint.inputs['Factor'].default_value = 1.0
            nt.links.new(tex.outputs['Color'], tint.inputs[6])
            nt.links.new(info.outputs['Color'], tint.inputs[7])
            em = nt.nodes.new('ShaderNodeEmission')
            nt.links.new(tint.outputs[2], em.inputs['Color'])
            em.inputs['Strength'].default_value = 1.0
            a = nt.nodes.new('ShaderNodeMath')
            a.operation = 'MULTIPLY'
            nt.links.new(tex.outputs['Alpha'], a.inputs[0])
            nt.links.new(info.outputs['Alpha'], a.inputs[1])
            tr = nt.nodes.new('ShaderNodeBsdfTransparent')
            mix = nt.nodes.new('ShaderNodeMixShader')
            nt.links.new(a.outputs[0], mix.inputs['Fac'])
            nt.links.new(tr.outputs[0], mix.inputs[1])
            nt.links.new(em.outputs[0], mix.inputs[2])
            nt.links.new(mix.outputs[0], out.inputs['Surface'])
            if hasattr(mat, 'surface_render_method'):
                mat.surface_render_method = 'BLENDED'
            if hasattr(mat, 'blend_method'):
                mat.blend_method = 'BLEND'
            mat.use_backface_culling = True
            if hasattr(mat, 'show_transparent_back'):
                mat.show_transparent_back = False
            self.mats[png] = mat
        return self.mats[png]

    def obj(self, key, inst):
        if key not in self.track:
            dec = (inst.get('decals') or [None])[0]
            if dec and dec.get('image') and self.glow:
                mat = self.glow_material(_img(self.lib, dec['image']))
            elif dec and dec.get('image'):
                mat = skin_material(_img(self.lib, dec['image']), True, fill=0.3)
            else:
                mat = color_material(inst.get('color', (255, 255, 255)), 1.0 - float(inst.get('transparency', 0)))
            me = unit_cube().copy()
            me.materials.append(mat)
            o = new_object(f'fx.{key[0]}.{key[1]}', me)
            o.visible_shadow = False
            self.track[key] = Track(o)
            if dec and dec.get('image') and self.glow:
                self.track[key].alpha, self.track[key].rgb = [], []
        return self.track[key]

    def put(self, frame, s):
        seen = set()
        for fx in s.get('fx', []):
            for i, inst in enumerate(fx.get('instances') or []):
                if not inst.get('decals') and float(inst.get('transparency', 0)) >= 0.99:
                    continue
                key = (fx.get('id', fx.get('kind')), i)
                t = self.obj(key, inst)
                sx, sy, sz = inst.get('size', (1, 1, 1))
                M = cf_matrix(inst['cf']) @ Matrix.Diagonal((max(sx, 1e-3) / STUD, max(sz, 1e-3) / STUD, max(sy, 1e-3) / STUD, 1.0))
                if t.alpha is not None:
                    dec = (inst.get('decals') or [{}])[0]
                    rgb = tuple((float(v) / 255) ** 2.2 for v in (dec.get('color') or inst.get('color') or (255, 255, 255))[:3])
                    t.put(frame, M, True, max(0.0, 1.0 - float(dec.get('transparency') or 0)), rgb)
                else:
                    t.put(frame, M, True)
                seen.add(key)
        for key, t in self.track.items():
            if key not in seen:
                t.put(frame, Matrix.Translation((0, 0, -500)), False)

    def write(self):
        for t in self.track.values():
            t.write()


# ---------------------------------------------------------------- camera
def camera_track(scene, width, height):
    d = bpy.data.cameras.new('Cam')
    d.sensor_fit = 'VERTICAL'
    d.clip_start = 0.05
    d.clip_end = float(os.environ.get('CLIP_END', '600'))
    c = bpy.data.objects.new('Cam', d)
    scene.collection.objects.link(c)
    scene.camera = c
    return c, Track(c)


def fov_keys(cam, frames, fovs, hold=True):
    """the angle of the lens keyed where it changes, held to the next change. (Blender 4.5: keyframe_insert puts the
    lens's curve in the channelbag of a slot of a layered action, which `action.fcurves` does not list, so its keys
    stayed BEZIER and the angle of a shot slid to the next shot's over the whole shot: video 4 s22 plan 1 from 62 to 34
    degrees in 4.8 s, the doors grew and JJ went off the left edge, 4 Dec 2026.) hold: the keys of the lens made
    CONSTANT wherever their curve lies; False for the films whose picture is kept (GLASS_FROZEN)"""
    last = None
    for f, v in zip(frames, fovs):
        if v != last:
            cam.data.angle_y = math.radians(v)
            cam.data.keyframe_insert('lens', frame=f)
            last = v
    act = cam.data.animation_data.action if cam.data.animation_data else None
    if act is None:
        return
    curves = list(act.fcurves) if hold else []
    for layer in (getattr(act, 'layers', None) or []) if hold else []:
        for strip in layer.strips:
            for bag in getattr(strip, 'channelbags', []):
                curves += list(bag.fcurves)
    if not hold:                                      # as before: only what the legacy list shows
        curves = list(act.fcurves)
    for fc in curves:
        if hold and fc.data_path != 'lens':
            continue
        for kp in fc.keyframe_points:
            kp.interpolation = 'CONSTANT'


# ---------------------------------------------------------------- the world and the light
def zone_of(lib, frames):
    """the zone of the library whose bounds hold most of the camera's places"""
    idx = json.load(open(os.path.join(lib, 'zones', 'index.json'), encoding='utf-8'))
    best, n = idx[0], -1
    for z in idx:
        lo, hi = z['bounds']['min'], z['bounds']['max']
        c = sum(1 for s in frames if lo[0] <= s['camera']['cf'][0] <= hi[0] and lo[2] <= s['camera']['cf'][2] <= hi[2])
        if c > n:
            best, n = z, c
    return best


def zone_npz(lib, zone, cache):
    """the whole zone mesh of the library as an npz (made once and kept by the mesh file's size and time)"""
    src = os.path.join(lib, 'meshes', f'blocky_zone-{zone}.json')
    st = os.stat(src)
    out = os.path.join(cache, f'zone-{zone}-{st.st_size}-{int(st.st_mtime)}-t1.npz')     # t1: the twins apart (08.12)
    if os.path.exists(out):
        return out
    os.makedirs(cache, exist_ok=True)
    m = json.load(open(src, encoding='utf-8'))
    P = np.asarray(m['positions'], np.float32).reshape(-1, 3)
    N = np.asarray(m['normals'], np.float32).reshape(-1, 3)
    P = separate_twins(P.astype(np.float64), np.asarray(m['indices'], np.int64).reshape(-1, 3))[0].astype(np.float32)
    if 'light' in m:
        L = np.asarray(m['light'], np.float32).reshape(-1, 3)
        face = np.where(N[:, 1] > 0.5, 1.0, np.where(N[:, 1] < -0.5, 0.5, np.where(np.abs(N[:, 0]) > 0.5, 0.6, 0.8)))
        AO = np.clip(L[:, 0] / face, 0.0, 1.0).astype(np.float32)
    else:
        AO = np.ones(P.shape[0], np.float32)
    tmp = out[:-4] + f'.{os.getpid()}.tmp.npz'          # two runs at once: the second never reads a half-written file
    np.savez(tmp, positions=P, uvs=np.asarray(m['uvs'], np.float32).reshape(-1, 2),
             colors=np.asarray(m['colors'], np.float32).reshape(-1, 3), ao=AO,
             indices=np.asarray(m['indices'], np.int32).reshape(-1, 3))
    os.replace(tmp, out)
    return out


def separate_twins(P, I, eps=0.02):
    """grass, flowers and other two-sided cutouts of the zone mesh come as two quads in one place facing opposite ways. Both
    sit at one depth, so the camera sees a texture and its mirror fight pixel by pixel and flicker from frame to frame (08.12,
    owner: the grass and the flowers 'lag'). Each quad of such a pair moves `eps` studs along its own normal: from either side
    the face that looks at you is the nearer one, nothing disappears. The mesh keeps the 4 corners of a quad together (a block
    of 4 vertices, two triangles on them); any other layout is left as it is. Returns (P, quads moved)"""
    blk = I // 4
    if P.shape[0] % 4 or not ((blk[:, 0] == blk[:, 1]) & (blk[:, 1] == blk[:, 2])).all():
        return P, 0
    Q = P.reshape(-1, 4, 3)
    n = np.cross(Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    key = np.round(Q.mean(axis=1) * 20).astype(np.int64)
    order = np.lexsort((key[:, 2], key[:, 1], key[:, 0]))
    ks = key[order]
    same = (ks[1:] == ks[:-1]).all(axis=1)
    a, b = order[:-1][same], order[1:][same]
    back = (n[a] * n[b]).sum(axis=1) < -0.99
    a, b = a[back], b[back]
    if not a.size:
        return P, 0
    mark = np.zeros(Q.shape[0], bool)
    mark[a] = mark[b] = True
    Q = Q.copy()
    Q[mark] += (n[mark] * eps)[:, None, :]
    return Q.reshape(-1, 3), int(mark.sum())


def half_seen(atlas, UV, I):
    """the triangles of the world whose uv box is mostly half-seen pixels (alpha from 0.15 to 0.85): the water of a river
    and of a fountain, the veil of a portal"""
    img = bpy.data.images.load(atlas, check_existing=True)
    w, h = img.size
    px = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(px)
    A = px.reshape(h, w, 4)[::-1, :, 3]                                   # rows top down, as the uvs count them
    D = ((A > 0.15) & (A < 0.85)).astype(np.int64)
    S = np.zeros((h + 1, w + 1), np.int64)
    S[1:, 1:] = D.cumsum(0).cumsum(1)
    T = np.asarray(UV, np.float64)[I]
    x0 = np.clip(np.floor(T[:, :, 0].min(1) * w + 1e-6).astype(int), 0, w - 1)
    x1 = np.clip(np.ceil(T[:, :, 0].max(1) * w - 1e-6).astype(int), x0 + 1, w)
    y0 = np.clip(np.floor(T[:, :, 1].min(1) * h + 1e-6).astype(int), 0, h - 1)
    y1 = np.clip(np.ceil(T[:, :, 1].max(1) * h - 1e-6).astype(int), y0 + 1, h)
    mid = S[y1, x1] - S[y0, x1] - S[y1, x0] + S[y0, x0]
    return mid >= 0.5 * (x1 - x0) * (y1 - y0)


def water_material(atlas, fill):
    """the atlas's material with its alpha as it is, a little denser: clipped at a half the water was a blue lattice over
    brown dirt (video 9 c14 to c16 and the fountain, the studio's note 335). Its own light, so the water stays blue in shade"""
    mat = _atlas_material(atlas, fill=max(fill, 0.45))
    mat.name = 'SanchoWater'
    nt = mat.node_tree
    bsdf = nt.nodes['Principled BSDF']
    tex = next(n for n in nt.nodes if n.type == 'TEX_IMAGE' and n.image and n.image.colorspace_settings.name != 'Non-Color')
    k = nt.nodes.new('ShaderNodeMath')
    k.operation = 'MULTIPLY'
    k.inputs[1].default_value = float(os.environ.get('SANCHO_WATER', '1.6'))
    k.use_clamp = True
    nt.links.new(tex.outputs['Alpha'], k.inputs[0])
    nt.links.new(k.outputs[0], bsdf.inputs['Alpha'])
    if hasattr(mat, 'surface_render_method'):
        mat.surface_render_method = 'BLENDED'
    if hasattr(mat, 'blend_method'):
        mat.blend_method = 'BLEND'
    mat.use_backface_culling = True
    if hasattr(mat, 'use_transparency_overlap'):
        mat.use_transparency_overlap = False
    return mat


def load_world(npz, atlas, box, fill):
    """the zone's triangles whose centres are inside box (x0, x1, z0, z1 studs) as one mesh"""
    d = np.load(npz)
    P, I = d['positions'], d['indices'].astype(np.int64)
    c = P[I].mean(axis=1)
    x0, x1, z0, z1 = box
    I = I[(c[:, 0] >= x0) & (c[:, 0] <= x1) & (c[:, 2] >= z0) & (c[:, 2] <= z1)]
    used = np.unique(I)
    remap = np.full(P.shape[0], -1, np.int64)
    remap[used] = np.arange(used.size)
    I = remap[I]
    Pu = P[used].astype(np.float64)
    V = np.stack([Pu[:, 0], -Pu[:, 2], Pu[:, 1]], axis=1) / STUD
    me = bpy.data.meshes.new('World')
    me.vertices.add(V.shape[0])
    me.vertices.foreach_set('co', V.astype(np.float32).ravel())
    me.loops.add(I.size)
    me.loops.foreach_set('vertex_index', I.ravel().astype(np.int32))
    me.polygons.add(I.shape[0])
    me.polygons.foreach_set('loop_start', (np.arange(I.shape[0]) * 3).astype(np.int32))
    me.polygons.foreach_set('loop_total', np.full(I.shape[0], 3, np.int32))
    me.update(calc_edges=True)
    ri = I.ravel()
    UV = d['uvs'][used][ri].astype(np.float32)
    UV[:, 1] = 1.0 - UV[:, 1]
    me.uv_layers.new(name='UVMap').data.foreach_set('uv', UV.ravel())
    Cc = d['colors'][used][ri]
    me.color_attributes.new('tint', 'FLOAT_COLOR', 'CORNER').data.foreach_set(
        'color', np.concatenate([Cc, np.ones((Cc.shape[0], 1), np.float32)], axis=1).ravel())
    A = d['ao'][used][ri]
    me.color_attributes.new('ao', 'FLOAT_COLOR', 'CORNER').data.foreach_set(
        'color', np.stack([A, A, A, np.ones_like(A)], axis=1).ravel())
    me.materials.append(_atlas_material(atlas, fill=fill))
    water = half_seen(atlas, d['uvs'][used], I)
    if water.any():
        me.materials.append(water_material(atlas, fill))
        me.polygons.foreach_set('material_index', water.astype(np.int32))
    o = bpy.data.objects.new('World', me)
    bpy.context.scene.collection.objects.link(o)
    return o, I.shape[0]


def is_night(light):
    t = float(light.get('clockTime', 14))
    return t < 6.0 or t >= 19.0 or 'moon' in str(light.get('preset', '')) or 'night' in str(light.get('preset', ''))


def night(scene, moon_energy=2.2):
    """a bright night (the owner: night only by the story and not darker than video 8): a deep blue sky with a lighter
    horizon, a cold moon from high up, warm lanterns"""
    sun = noon(scene, sun_energy=moon_energy)
    sun.data.color = (0.86, 0.9, 1.0)
    nt = scene.world.node_tree
    ramp = next(n for n in nt.nodes if n.bl_idname == 'ShaderNodeValToRGB')
    srgb = lambda c: tuple(((v / 255) ** 2.2) for v in c) + (1.0,)
    ramp.color_ramp.elements[0].color = srgb((52, 74, 140))
    ramp.color_ramp.elements[1].color = srgb((20, 32, 78))
    return sun


def _aim_sun(sun, d):
    """the sun light shines from the preset's sunDirection (sancho: toward the sun, y up)"""
    v = (C3 @ Vector(d)).normalized()
    sun.rotation_euler = v.to_track_quat('Z', 'Y').to_euler()


def _warm(light):
    """the colour of the preset's sun: its tint, kept bright (golden, sunset, pink, late afternoon)"""
    t = (light.get('colorCorrection') or [{}])[0].get('tint') or [255, 255, 255]
    m = max(t)
    return tuple(c / m for c in t)


def light_scene(scene, light):
    env = os.environ.get
    preset = str(light.get('preset', ''))
    if is_night(light):
        sun = night(scene, float(env('MOON', '2.2')))
        if light.get('sunDirection'):
            _aim_sun(sun, light['sunDirection'])
        outdoor(scene, haze=float(env('HAZE', '0.35')), haze_rgb=(40, 56, 104), sky_light=float(env('NSKY', '1.6')),
                lift=float(env('LIFT', '0.04')), sat=float(env('NSAT', '1.35')), sky_tint=(176, 186, 222))
        scene.view_settings.exposure = float(env('NEXPO', '0.0'))
        return
    sun = noon(scene)
    warm = any(k in preset for k in ('golden', 'sunset', 'pink', 'late'))
    if light.get('sunDirection') and warm:
        # an evening: the sun low from the preset's side, its warm colour, a warm horizon; the sky stays blue above
        _aim_sun(sun, light['sunDirection'])
        sun.data.color = _warm(light)
        sun.data.energy = 4.2 * float(light.get('brightness', 3)) / 3
        ramp = next(n for n in scene.world.node_tree.nodes if n.bl_idname == 'ShaderNodeValToRGB')
        srgb = lambda c: tuple(((v / 255) ** 2.2) for v in c) + (1.0,)
        hz = {'golden': (250, 214, 168), 'sunset': (252, 188, 150), 'pink': (250, 190, 206), 'late': (214, 220, 240)}
        ramp.color_ramp.elements[0].color = srgb(next(v for k, v in hz.items() if k in preset))
    outdoor(scene, haze=float(env('HAZE', '0.5')), sky_light=float(env('SKY', '2.4')),
            lift=float(env('LIFT', '0.03')), sat=float(env('SAT', '1.15')),
            **({'haze_rgb': (236, 206, 186), 'sky_tint': (236, 222, 214)} if warm else {}))
    scene.view_settings.exposure = float(env('EXPO', '-0.5'))


def fast(scene, level):
    """the price of a frame: 0 the look of sample.png, 1 no traced reflections, 2 also simple shadows and no GI"""
    ee = scene.eevee
    if level >= 1:
        for k, v in (('use_raytracing', False),):
            if hasattr(ee, k):
                setattr(ee, k, v)
    if level >= 2:
        for k, v in (('use_fast_gi', False), ('shadow_ray_count', 1), ('shadow_step_count', 2), ('shadow_resolution_scale', 0.5)):
            if hasattr(ee, k):
                setattr(ee, k, v)


# ---------------------------------------------------------------- the whole scene
def build(states_dir, bodies_json, lib, cache, fill=0.06, margin=None, frames=None):
    from .render_setup import reset_scene
    S = read_states(states_dir)
    # the room over the hero's crown on close lenses (the coordinator, 3 Dec 2026: the crowns were cut in every
    # scene of video 10): the look of a shot turned up by one angle, before the frames are picked
    turned = {}
    from . import headroom
    headroom.use_lib(lib)                           # what the heroes wear on their heads (video 6 m13: a cap)
    lens_body = headroom.lens_in_body(S)            # the lens inside a body or at it (video 9 c07): told in SCENE
    if os.environ.get('HEADROOM', '1') != '0':
        turned = headroom.fix(S)
    if frames:
        S = [s for s in S if s['frame'] in frames]
    if not S:
        raise SystemExit('no states in ' + states_dir)
    W = int(os.environ.get('WIDTH', '1280'))
    H = int(os.environ.get('HEIGHT', '720'))
    scene = reset_scene(fps=S[0].get('fps', 30), width=W, height=H, samples=int(os.environ.get('SAMPLES', '4')))
    light_scene(scene, S[len(S) // 2]['light'])
    fast(scene, int(os.environ.get('FAST', '0')))
    atlas = os.path.join(lib, 'images', 'blocky_atlas.png')
    from . import sancho_world
    crumbs = glob.glob(os.path.join(lib, 'images', 'blocky_crumb_*_0.png'))
    lit = ('lantern', 'glowstone', 'torch', 'sea_lantern', 'shroomlight', 'lamp', 'campfire', 'fire')
    is_lit = lambda f: any(k in os.path.basename(f)[len('blocky_crumb_'):] for k in lit)
    sancho_world.GLOW_FROM = ([f for f in crumbs if is_lit(f)], [f for f in crumbs if not is_lit(f)])
    z = zone_of(lib, S)
    cx = [s['camera']['cf'][0] for s in S]
    cz = [s['camera']['cf'][2] for s in S]
    m = float(margin if margin is not None else os.environ.get('MARGIN', '200'))
    lo, hi = z['bounds']['min'], z['bounds']['max']
    box = (max(lo[0], min(cx) - m), min(hi[0], max(cx) + m), max(lo[2], min(cz) - m), min(hi[2], max(cz) + m))
    _, tris = load_world(zone_npz(lib, z['id'], cache), atlas, box, fill)
    zc = z.get('center', [0, 0, 0])
    load_clouds(os.path.join(lib, 'zones', f"{z['id']}.json"), (lo[0] - 300, hi[0] + 300, lo[2] - 300, hi[2] + 300))
    if os.environ.get('NOHILLS') != '1':
        r = max(hi[0] - lo[0], hi[2] - lo[2]) / 2 / STUD
        load_hills((zc[0] / STUD, -zc[2] / STUD), r0=r + 2.0, r1=r + 370.0)
    bodies = json.load(open(bodies_json, encoding='utf-8'))
    actors, props, fx = {}, Props(lib, atlas, fill), Effects(lib)
    cam, ct = camera_track(scene, W, H)
    fovs, fr = [], []
    for s in S:
        f = s['frame'] + 1
        fr.append(f)
        ct.put(f, cf_matrix(s['camera']['cf'], camera=True))
        fovs.append(float(s['camera'].get('fovY', 50)))
        by = {}
        for a in s['actors']:
            by[a['id']] = a
            if a['id'] not in actors:
                ch = bodies.get(a['character'])
                if ch is None:
                    print('NO BODY', a['character'])
                    actors[a['id']] = None
                    continue
                actors[a['id']] = Body(a['id'], ch, lib)
                for g in fr[:-1]:                     # absent in the frames before its first
                    actors[a['id']].put(g, {'visible': False})
            if actors[a['id']] is not None:
                actors[a['id']].put(f, a)
        for aid, b in actors.items():
            if b is not None and aid not in by:
                b.put(f, {'visible': False})
        props.put(f, s, by)
        fx.put(f, s)
    ct.write()
    film = os.path.basename(os.path.dirname(os.path.abspath(lib)))
    fov_keys(cam, fr, fovs, hold=os.environ.get('SANCHO_FOV_HOLD', '0' if film in GLASS_FROZEN else '1') == '1')
    for b in actors.values():
        if b is not None:
            b.write()
    props.write()
    fx.write()
    scene.frame_start, scene.frame_end = fr[0], fr[-1]
    info = {'zone': z['id'], 'tris': int(tris), 'frames': len(S), 'actors': [k for k, v in actors.items() if v],
            'props_missing': sorted(props.missing), 'props_blank': props.blank, 'props_glass': props.glass, 'night': is_night(S[len(S) // 2]['light']),
            'fx_boxes': len(fx.track), 'labels_skipped': sum(len(s.get('labels', [])) for s in S),
            'headroom_deg': turned, 'lens_in_body': lens_body}
    print('SCENE', json.dumps(info, ensure_ascii=False))
    return scene, fr
