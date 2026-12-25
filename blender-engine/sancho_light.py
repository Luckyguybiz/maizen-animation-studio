"""light_standard.py on the video card's picture: the sky, the room and the lamps shine from the materials, the sun and the
key of a room are lamps. Nothing here runs for a film whose light is old (light_standard.on).

How each light gets into EEVEE:
  soft light of a place   a colour at every corner of the mesh of the place, made from the levels of the library (the attribute
                          ls_soft); the material adds it as its own light
  soft light of a hero    the colour of the object, frame by frame, by the level of the air at the body; the material turns it
                          by the height of the normal
  key and rim             the directions and colours are properties of the scene, keyed once a shot and held to the next; the
                          material reads them (an attribute of the view layer) and adds N.L, without shadows
  key of a room           lamps SUN, on only in the shots under a roof; only what moves throws their shadow (light linking). The first
                          is for heroes and for walls deep under the roof, the weaker ones for walls nearer to a window (BANDS)
  contact                 bodies as a few balls, properties of the scene keyed frame by frame; every material darkens what is
                          close to them and looks at them
  pale                    the colour of sand, quartz and white concrete itself is a little darker (light_standard.pale)
  white                   the last nodes of the compositor: white is reached softly and skin keeps its colour (light_standard.tone)
What is built has one light, of the middle of it. A scene that goes from day to sunset is built and drawn in parts (parts, film_blender.py).
No screen-space effects, no jitter, no GI: a frame costs what it cost before.
"""
import glob
import json
import math
import os

import bpy
import numpy as np
from mathutils import Vector

from . import light_standard as LS
from .sancho_cast import STUD
from .sancho_world import noon, outdoor

LARGE, HERO, SELF = 0, 1, 2                                   # an object's pass_index: lit as the walls; also by key and rim; shines evenly by itself
BANDS = ((.80, 1.0), (.45, .62), (.15, .30))                  # walls by their share of roof: from which share, how strong the lamp of the room is on them; the rest has none
# The memory of shadows is 2048 pages for all the lamps of a frame; when it is full shadows fall out (the sun lit a floor through its roof,
# love curse c01: 2615 pages at 1920x1080). The size of a pixel of a shadow, in blocks: the sun (its edge is wider than that anyway), the
# lamps of a room. The dearest room of three films, vampire city b11, takes 1344 with these; blender_film.py tells when a scene has too little
SUN_PIXEL, ROOM_PIXEL = .004, (.01, .01, .02)


def shots_of(states_dir):
    """(first frame, number of frames, light) of every shot, in the order of sancho_film.read_states."""
    import re

    def key(f):
        m = re.match(r'shot-(\d+)(.*)\.jsonl$', os.path.basename(f))
        return (int(m.group(1)), m.group(2)) if m else (1 << 30, os.path.basename(f))
    out, n = [], 0
    for f in sorted(glob.glob(os.path.join(states_dir, 'shot-*.jsonl')), key=key):
        with open(f, encoding='utf-8') as fh:
            lines = [l for l in fh if l.strip()]
        if lines:
            out.append((n, len(lines), json.loads(lines[0])['light']))
            n += len(lines)
    return out


def film_of(lib):
    return os.path.basename(os.path.dirname(os.path.abspath(lib)))


def parts(states_dir, lib):
    """The frames of a scene as sets, one for each run of shots with one light; [None] (all of them at once) for a scene with one light
    and for a film with the old light."""
    out, was = [], None
    for first, n, light in shots_of(states_dir) if LS.on(film_of(lib)) else ():
        if light != was:
            out.append(set())
        out[-1].update(range(first, first + n))
        was = light
    return out if len(out) > 1 else [None]


def start(states_dir, S, lib, zone, frames=None):
    """The light of the film, or None if it keeps the old one. S: every frame of the scene, before a part of it (frames) is picked."""
    if not LS.on(film_of(lib)):
        return None
    pick = [s for s in S if not frames or s['frame'] in frames] or S
    runs = [[pick[0]['frame'], pick[0]['frame'], pick[0]['light']]]
    for s in pick[1:]:
        if s['light'] != runs[-1][2]:
            runs.append([s['frame'], s['frame'], s['light']])
        runs[-1][1] = s['frame']
    if len(runs) > 1:
        print('MIXED_LIGHT', json.dumps({'parts': [[a + 1, b + 1, str(l.get('preset'))] for a, b, l in runs],
                                         'drawn_with': str(pick[len(pick) // 2]['light'].get('preset'))}), flush=True)
    return Light([s[0] for s in shots_of(states_dir)], S, lib, zone, pick[len(pick) // 2]['light'])


def _node(nt, kind, op=None, **values):
    n = nt.nodes.new(kind)
    if op:
        n.operation = op
    for k, v in values.items():
        n.inputs[int(k[1:])].default_value = v
    return n


class _Net:
    """Arithmetic of sockets: enough to write the light of a surface as a formula."""

    def __init__(self, nt):
        self.nt = nt

    def _put(self, n, i, v):
        if hasattr(v, 'is_output'):
            self.nt.links.new(v, n.inputs[i])
        elif isinstance(v, (int, float)) and n.inputs[i].type == 'VECTOR':
            n.inputs[i].default_value = (v, v, v)
        else:
            n.inputs[i].default_value = v

    def m(self, op, *a):
        n = _node(self.nt, 'ShaderNodeMath', op)
        for i, v in enumerate(a):
            self._put(n, i, v)
        return n.outputs[0]

    def v(self, op, *a):
        n = _node(self.nt, 'ShaderNodeVectorMath', op)
        for i, v in enumerate(a):
            self._put(n, i, v)
        return n.outputs['Value' if op == 'DOT_PRODUCT' else 'Vector']

    def times(self, c, k):
        n = _node(self.nt, 'ShaderNodeVectorMath', 'SCALE')
        self._put(n, 0, c)
        self._put(n, 3, k)
        return n.outputs['Vector']

    def attr(self, name, kind='GEOMETRY'):
        n = self.nt.nodes.new('ShaderNodeAttribute')
        n.attribute_type, n.attribute_name = kind, name
        return n.outputs['Vector']

    def normal(self):
        return self.nt.nodes.new('ShaderNodeNewGeometry').outputs['Normal']

    def facing(self, N, prop):
        return self.m('MAXIMUM', self.v('DOT_PRODUCT', N, self.attr(prop, 'VIEW_LAYER')), 0.0)


class Light:
    def __init__(self, cuts, S, lib, zone, light):
        self.S, self.lib, self.zone = S, lib, zone
        self.light = light
        self.t = LS.table(self.light)
        self.cuts = cuts
        self.lamps = []                                       # the lamps of a room, by BANDS
        self.hero_net = None

    # ---------------- sun, sky, haze, curves
    def scene(self, scene):
        from .sancho_film import _aim_sun
        t, light = self.t, self.light
        srgb = lambda c: tuple(255 * float(v) ** (1 / 2.2) for v in c)
        sun = noon(scene)
        if light.get('sunDirection') and t['kind'] != 'day':
            _aim_sun(sun, light['sunDirection'])
        self._colour(sun.data, t['sun'])
        sun.data.shadow_maximum_resolution = SUN_PIXEL
        ramp = next(n for n in scene.world.node_tree.nodes if n.bl_idname == 'ShaderNodeValToRGB').color_ramp.elements
        ramp[0].color, ramp[1].color = (*t['hor'], 1.0), (*t['zen'], 1.0)
        outdoor(scene, haze=t['haze'], haze_rgb=srgb(t['haze_rgb']), sky_light=0.0, lift=t['lift'], sat=t['sat'])
        nt = scene.node_tree
        curve = next(n for n in nt.nodes if n.bl_idname == 'CompositorNodeCurveRGB')
        to = [l.to_socket for l in curve.outputs['Image'].links]
        g = nt.nodes.new('CompositorNodeGamma')
        g.inputs['Gamma'].default_value = t['gamma']
        nt.links.new(curve.outputs['Image'], g.inputs['Image'])
        for s in to:
            nt.links.new(g.outputs['Image'], s)
        self._soft_white(nt)
        ee = scene.eevee
        for k in ('use_raytracing', 'use_fast_gi', 'use_gtao', 'use_shadow_jitter_viewport'):
            if hasattr(ee, k):
                setattr(ee, k, False)
        scene.view_settings.exposure = t['exposure']
        scene.view_settings.look = 'None'
        U = np.array(sun.rotation_euler.to_matrix() @ Vector((0, 0, 1)))
        self.std = LS.Standard(self.S, self.cuts, self.lib, self.zone, light, U)
        self._shots(scene)

    def _soft_white(self, nt):
        """light_standard.tone, the last step before the picture is written; the brightness of the film (exposure) comes after it, so
        the nodes count in units of the screen by themselves."""
        end = next(n for n in nt.nodes if n.bl_idname == 'CompositorNodeComposite').inputs['Image']
        img, e, knee = end.links[0].from_socket, 2.0 ** self.t['exposure'], float(self.t['knee'])

        def m(op, *a):
            n = nt.nodes.new('CompositorNodeMath')
            n.operation = op
            for i, v in enumerate(a):
                if hasattr(v, 'is_output'):
                    nt.links.new(v, n.inputs[i])
                else:
                    n.inputs[i].default_value = v
            return n.outputs[0]

        def bent(v):                                          # shoulder: tanh(x) > x below 0, so the smaller of the two is the line itself under the knee
            return m('MINIMUM', v, m('ADD', knee, m('MULTIPLY', 1 - knee, m('TANH', m('MULTIPLY', m('SUBTRACT', v, knee), 1 / (1 - knee))))))
        sep, com = nt.nodes.new('CompositorNodeSeparateColor'), nt.nodes.new('CompositorNodeCombineColor')
        nt.links.new(img, sep.inputs[0])
        c = [m('MULTIPLY', m('MAXIMUM', sep.outputs[i], 0.0), e) for i in range(3)]
        top = m('MAXIMUM', m('MAXIMUM', m('MAXIMUM', c[0], c[1]), c[2]), 1e-6)
        k, hue = m('DIVIDE', bent(top), top), float(self.t['hue'])
        for i in range(3):
            nt.links.new(m('MULTIPLY', m('ADD', m('MULTIPLY', bent(c[i]), 1 - hue), m('MULTIPLY', m('MULTIPLY', c[i], k), hue)), 1 / e), com.inputs[i])
        nt.links.new(sep.outputs[3], com.inputs[3])
        nt.links.new(com.outputs[0], end)

    @staticmethod
    def _colour(d, c, soft=None):
        """A lamp SUN that gives the light c: white paper square to it becomes c."""
        m = max(float(max(c)), 1e-9)
        d.color = tuple(float(v) / m for v in c)
        d.energy = m * math.pi if max(c) > 0 else 0.0
        if hasattr(d, 'use_shadow_jitter'):
            d.use_shadow_jitter = False
        if soft is not None:
            d.angle = 2 * math.atan(soft)

    def _shots(self, scene):
        """The light of every shot as keys that hold: K and R the directions of key and rim, own and rim their colours, key the room's."""
        names = ('K', 'R', 'own', 'rim', 'key')
        for n in names:
            scene[f'ls_{n}'] = [0.0, 0.0, 0.0]
        rooms = any(s['room'] for s in self.std.shots)
        for (_, k), pixel in zip(BANDS, ROOM_PIXEL) if rooms else ():
            d = bpy.data.lights.new('RoomKey', type='SUN')
            o = bpy.data.objects.new('RoomKey', d)
            scene.collection.objects.link(o)
            self._colour(d, k * self.t['key_room'], .004)     # (a soft edge of a shadow is dots at 4 samples a pixel: the edge is sharp, the balls of contact are soft)
            d.shadow_maximum_resolution = pixel
            o.rotation_mode = 'QUATERNION'
            self.lamps.append((o, k, d.energy))
        for s in self.std.shots:
            f = s['first'] + 1
            for n in names:
                scene[f'ls_{n}'] = [float(v) for v in s[n]]
                scene.keyframe_insert(f'["ls_{n}"]', frame=f)
            for o, _, power in self.lamps:
                o.data.energy = power if s['room'] else 0.0
                o.data.keyframe_insert('energy', frame=f)
                o.hide_render = not s['room']                 # (a lamp of no strength takes memory of shadows too)
                o.keyframe_insert('hide_render', frame=f)
                o.rotation_quaternion = Vector(s['K']).to_track_quat('Z', 'Y')
                o.keyframe_insert('rotation_quaternion', frame=f)
        for o in (scene, *(x for l in self.lamps for x in (l[0], l[0].data))):
            self._hold(o)

    @staticmethod
    def _hold(owner):
        act = owner.animation_data.action
        curves = list(act.fcurves)
        for layer in getattr(act, 'layers', None) or []:
            for strip in layer.strips:
                for bag in getattr(strip, 'channelbags', []):
                    curves += list(bag.fcurves)
        for fc in curves:
            for k in fc.keyframe_points:
                k.interpolation = 'CONSTANT'

    # ---------------- the place
    def levels(self, npz):
        """Levels of the sky and of the lamps at the corners of the mesh of the place (made once, beside the mesh's own cache)."""
        out = npz[:-4] + '-light1.npz'
        if not os.path.exists(out):
            m = json.load(open(os.path.join(self.lib, 'meshes', f'blocky_zone-{self.zone}.json'), encoding='utf-8'))
            L = np.asarray(m['light'], np.float32).reshape(-1, 3)[:, 1:] if 'light' in m else np.tile(np.float32([15, 0]), (len(m['positions']) // 3, 1))
            tmp = out[:-4] + f'.{os.getpid()}.tmp.npz'
            np.savez(tmp, light=L)
            os.replace(tmp, out)
        return np.load(out)['light']

    @staticmethod
    def _bright(atlas, UV):
        """The mean brightness (linear) of the picture of every triangle; what is cut out of it counts as black. UV: (n, 3, 2), y down."""
        im = bpy.data.images.load(atlas, check_existing=True)
        w, h = im.size
        a = np.empty(w * h * 4, np.float32)
        im.pixels.foreach_get(a)
        a = a.reshape(h, w, 4)[::-1].astype(np.float64)
        c = np.where(a[..., :3] <= .04045, a[..., :3] / 12.92, ((a[..., :3] + .055) / 1.055) ** 2.4)
        y = c @ np.array([.2126, .7152, .0722]) * (a[..., 3] > .5)
        A = np.zeros((h + 1, w + 1))
        A[1:, 1:] = y.cumsum(0).cumsum(1)
        lo, hi = UV.min(1).astype(np.float64) * (w, h), UV.max(1).astype(np.float64) * (w, h)
        x0, y0 = (np.clip(np.floor(lo[:, i] + 1e-4).astype(int), 0, n - 1) for i, n in ((0, w), (1, h)))
        x1, y1 = (np.clip(np.ceil(hi[:, i] - 1e-4).astype(int), v + 1, n) for i, n, v in ((0, w, x0), (1, h, y0)))
        return (A[y1, x1] - A[y0, x1] - A[y1, x0] + A[y0, x0]) / ((x1 - x0) * (y1 - y0))

    def world(self, npz, atlas, box, fill, load_world):
        """load_world in a few parts by the share of roof (so that each has its own lamp of the room and the street none), with the soft
        light at the corners."""
        d, t, std = np.load(npz), self.t, self.std
        P, I, ao, L = d['positions'], d['indices'].astype(np.int64), d['ao'], self.levels(npz)
        c = P[I].mean(axis=1)
        I = I[(c[:, 0] >= box[0]) & (c[:, 0] <= box[1]) & (c[:, 2] >= box[2]) & (c[:, 2] <= box[3])]
        T = P[I]
        N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]).astype(np.float64)
        N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
        q = I[:, 0] // 4                                      # four corners of a face stand together (sancho_film.separate_twins)
        four = len(P) % 4 == 0 and (I // 4 == q[:, None]).all()
        face = lambda v: v.reshape(-1, 4, *v.shape[1:]).mean(1)[q] if four else v[I].mean(1)
        roof = face(1 - std.open(L[:, 0]))
        tint = np.array([.2126, .7152, .0722])
        pale = std.pale(self._bright(atlas, d['uvs'][I]) * (face(d['colors']) @ tint), face(L[:, 0]))
        parts, left = [], np.ones(len(I), bool)
        for i, (frm, k) in enumerate(BANDS if self.lamps else ()):
            parts.append((left & (roof >= frm), k, i))
            left &= roof < frm
        parts.append((left, 0.0, None))
        self.walls, tris = [], 0
        for keep, lit, band in parts:
            if not keep.any():
                continue
            J = I[keep]
            tmp = os.path.join(os.path.dirname(npz), f'part-{os.getpid()}.npz')
            np.savez(tmp, **{k: (J if k == 'indices' else d[k]) for k in d.files})
            o, n = load_world(tmp, atlas, box, fill)
            os.remove(tmp)
            assert n == len(J)
            tris += n
            r = J.ravel()
            soft = std.world(np.repeat(N[keep], 3, 0), L[r, 0], L[r, 1])
            wet = np.zeros(len(J), bool)
            if len(o.data.materials) > 1:                     # water: a little of the sky's light more, as if from inside
                mi = np.empty(len(J), np.int32)
                o.data.polygons.foreach_get('material_index', mi)
                wet = mi > 0
            less = np.repeat(np.where(wet, 1.0, pale[keep]), 3)[:, None]
            col = d['colors'][r] * (ao[r] ** t['ao_all'])[:, None] * less
            o.data.color_attributes['tint'].data.foreach_set('color', np.concatenate([d['colors'][r] * less, np.ones((len(r), 1))], 1).astype(np.float32).ravel())
            E = col * (soft * (ao[r] ** t['ao_soft'])[:, None] + np.where(np.repeat(wet, 3), .35, 0)[:, None] * t['sky'])
            for name, C in (('ls_soft', E), ('ls_col', col), ('ls_in', np.repeat((roof[keep] - lit)[:, None], 3, 0).repeat(3, 1))):
                at = o.data.attributes.new(name, 'FLOAT_VECTOR', 'CORNER')
                at.data.foreach_set('vector', C.astype(np.float32).ravel())
            for m in o.data.materials:
                self._world_material(m)
            self.walls.append((o, band))
        return tris

    def _parts(self, mat):
        nt = mat.node_tree
        b = nt.nodes['Principled BSDF']
        pic = next((n for n in nt.nodes if n.type == 'TEX_IMAGE' and n.image and n.image.colorspace_settings.name != 'Non-Color'), None)
        glow = next((n for n in nt.nodes if n.type == 'TEX_IMAGE' and n.image and n.image.colorspace_settings.name == 'Non-Color'), None)
        return nt, b, pic, glow

    @property
    def balls(self):
        return max((len(s['near']) for s in self.std.shots), default=0) * len(LS.BALLS)

    def _beside(self):
        """The group of nodes: how much of the light of all sides the bodies beside a point leave (light_standard.BALLS)."""
        g = bpy.data.node_groups.get('ls_beside')
        if g:
            return g
        g = bpy.data.node_groups.new('ls_beside', 'ShaderNodeTree')
        g.interface.new_socket('left', in_out='OUTPUT', socket_type='NodeSocketFloat')
        n = _Net(g)
        at = g.nodes.new('ShaderNodeNewGeometry')
        left = 1.0
        for i in range(self.balls):
            ball = g.nodes.new('ShaderNodeAttribute')
            ball.attribute_type, ball.attribute_name = 'VIEW_LAYER', f'ls_b{i}'
            d = n.v('SUBTRACT', ball.outputs['Vector'], at.outputs['Position'])
            l2 = n.m('ADD', n.v('DOT_PRODUCT', d, d), 1e-9)
            r2 = n.m('MULTIPLY', ball.outputs['Alpha'], ball.outputs['Alpha'])
            turn = n.m('DIVIDE', n.v('DOT_PRODUCT', at.outputs['Normal'], d), n.m('SQRT', l2))
            a = n.m('MULTIPLY_ADD', turn, n.m('MINIMUM', n.m('DIVIDE', r2, l2), 1.0), -1 / LS.REACH ** 2)
            left = n.m('MULTIPLY', left, n.m('SUBTRACT', 1.0, n.m('MAXIMUM', a, 0.0)))
        g.links.new(left, g.nodes.new('NodeGroupOutput').inputs[0])
        return g

    def _finish(self, nt, b, pic, glow, light, keep=1.0, own=1.0):
        """Own light of a surface: picture x light, the lit pixels of lanterns shine by themselves and take no other light.
        own: the share of the darkness beside bodies that the surface takes (heroes and things less than the place)."""
        n = _Net(nt)
        base = b.inputs['Base Color'].links[0].from_socket if b.inputs['Base Color'].links else None
        if self.balls:
            q = nt.nodes.new('ShaderNodeGroup')
            q.node_tree = self._beside()
            soft, lamp, _ = self.t['contact']
            a = n.m('MULTIPLY', n.m('MULTIPLY', n.m('SUBTRACT', 1.0, q.outputs[0]), own), keep)
            light = n.times(light, n.m('MULTIPLY_ADD', a, -soft, 1.0))
            keep = n.m('MULTIPLY', keep, n.m('MULTIPLY_ADD', a, -lamp, 1.0))
        if glow is not None:
            g = n.m('GREATER_THAN', glow.outputs['Color'], .5)
            dark = n.m('SUBTRACT', 1.0, g)
            light = n.v('ADD', n.times(light, dark), n.times((self.t['glow'],) * 3, g))
            keep = n.m('MULTIPLY', keep, dark)
        light = n.v('MAXIMUM', light, 0.0)
        nt.links.new(n.v('MULTIPLY', pic.outputs['Color'], light) if pic else light, b.inputs['Emission Color'])
        for l in list(b.inputs['Emission Strength'].links):
            nt.links.remove(l)
        b.inputs['Emission Strength'].default_value = 1.0
        if hasattr(keep, 'is_output') and base is not None:
            nt.links.new(n.times(base, keep), b.inputs['Base Color'])

    def _world_material(self, mat):
        nt, b, pic, glow = self._parts(mat)
        n = _Net(nt)
        next(x for x in nt.nodes if x.bl_idname == 'ShaderNodeGamma').inputs['Gamma'].default_value = self.t['ao_all']
        light = n.attr('ls_soft')
        if self.lamps:                                        # the lamps of a room are of three strengths: the difference to the wall's own share of roof
            sep = nt.nodes.new('ShaderNodeSeparateXYZ')
            nt.links.new(n.attr('ls_in'), sep.inputs[0])
            part = n.m('MULTIPLY', n.facing(n.normal(), 'ls_K'), sep.outputs[0])
            light = n.v('ADD', light, n.times(n.v('MULTIPLY', n.attr('ls_col'), n.attr('ls_key', 'VIEW_LAYER')), part))
        self._finish(nt, b, pic, glow, light)

    # ---------------- what moves
    def _hero_light(self, n):
        """Light and what is left of the colour for the lamps, for an object lit by its own colour (pass_index: LARGE, HERO, SELF)."""
        up, side, dn = self.t['cast']
        info = n.nt.nodes.new('ShaderNodeObjectInfo')
        N = n.normal()
        sep = n.nt.nodes.new('ShaderNodeSeparateXYZ')
        n.nt.links.new(N, sep.inputs[0])
        z = sep.outputs[2]
        turn = n.m('ADD', n.m('MULTIPLY_ADD', n.m('MAXIMUM', z, 0.0), up - side, side), n.m('MULTIPLY', n.m('MINIMUM', z, 0.0), side - dn))
        hero = n.m('COMPARE', info.outputs['Object Index'], float(HERO), .1)
        own = n.m('COMPARE', info.outputs['Object Index'], float(SELF), .1)
        keep = n.m('SUBTRACT', 1.0, own)
        soft = n.times(info.outputs['Color'], n.m('ADD', n.m('MULTIPLY', turn, keep), own))
        side_light = n.v('ADD', n.times(n.attr('ls_rim', 'VIEW_LAYER'), n.facing(N, 'ls_R')), n.times(n.attr('ls_own', 'VIEW_LAYER'), n.facing(N, 'ls_K')))
        return n.v('ADD', soft, n.times(side_light, hero)), keep

    def _thing_material(self, mat):
        """A skin, a face, an item with its own picture, a block of the atlas in the air or in a hand."""
        nt, b, pic, glow = self._parts(mat)
        n = _Net(nt)
        light, keep = self._hero_light(n)
        tint = next((x for x in nt.nodes if x.bl_idname == 'ShaderNodeVertexColor' and x.layer_name == 'tint'), None)
        if tint is not None:
            light = n.v('MULTIPLY', light, tint.outputs['Color'])
        self._finish(nt, b, pic, glow, light, keep, self.t['contact'][2])

    def _plain(self, mat, c, base=False):
        b = mat.node_tree.nodes['Principled BSDF']
        for l in list(b.inputs['Emission Color'].links):
            mat.node_tree.links.remove(l)
        b.inputs['Emission Color'].default_value = (*[float(v) for v in c], 1.0)
        b.inputs['Emission Strength'].default_value = 1.0
        if not base:
            b.inputs['Base Color'].default_value = (0, 0, 0, 1)

    def _far(self):
        t = self.t
        for name, steps in (('Cloud', (1.0, .9, .78)), ('Hills', None)):
            for mat in [m for m in bpy.data.materials if m.name.split('.')[0] == name]:
                nt = mat.node_tree
                b, n = nt.nodes['Principled BSDF'], _Net(nt)
                sep = nt.nodes.new('ShaderNodeSeparateXYZ')
                nt.links.new(n.normal(), sep.inputs[0])
                z = sep.outputs[2]
                if steps:
                    up, side, dn = steps
                    k = n.m('ADD', side, n.m('ADD', n.m('MULTIPLY', n.m('GREATER_THAN', z, .5), up - side), n.m('MULTIPLY', n.m('LESS_THAN', z, -.5), dn - side)))
                    nt.links.new(n.times(tuple(float(v) for v in t['cloud']), k), b.inputs['Emission Color'])
                    b.inputs['Base Color'].default_value = (0, 0, 0, 1)
                else:
                    up, ns, ew, dn = t['faces']
                    k = n.m('MULTIPLY_ADD', n.m('GREATER_THAN', z, .5), up - (ns + ew) / 2, (ns + ew) / 2)
                    nt.links.new(n.v('MULTIPLY', b.inputs['Base Color'].links[0].from_socket, n.times(tuple(float(v) for v in t['sky']), k)), b.inputs['Emission Color'])
                b.inputs['Emission Strength'].default_value = 1.0

    @staticmethod
    def _keys(o, frames, colours):
        """The colour of an object frame by frame; an even one is only set."""
        from .sancho_film import _fcurve
        C = np.asarray(colours, np.float32)
        o.color[:3] = tuple(float(v) for v in C[0])
        if len(C) < 2 or (np.abs(C - C[0]) < 1e-5).all():
            return
        o.animation_data_create()
        act = o.animation_data.action or bpy.data.actions.new(o.name + 'Action')
        o.animation_data.action = act
        for i in range(3):
            fc = _fcurve(o, act, 'color', i)
            fc.keyframe_points.add(len(frames))
            fc.keyframe_points.foreach_set('co', np.stack([np.asarray(frames, np.float32), C[:, i]], 1).ravel())
            fc.keyframe_points.foreach_set('interpolation', np.full(len(frames), 1, np.int32))
            fc.update()

    def _bodies(self, S, fr):
        """The balls of the bodies as properties of the scene, frame by frame."""
        from .sancho_film import _fcurve
        if not self.balls:
            return
        scene = bpy.context.scene
        B = np.stack([self.std.contact(s, self.std.of(s['frame'])) for s in S]).astype(np.float32)
        act = scene.animation_data.action
        for i in range(self.balls):
            scene[f'ls_b{i}'] = [float(v) for v in B[0, i]]
            for k in range(4):
                fc = _fcurve(scene, act, f'["ls_b{i}"]', k)
                fc.keyframe_points.add(len(fr))
                fc.keyframe_points.foreach_set('co', np.stack([np.asarray(fr, np.float32), B[:, i, k]], 1).ravel())
                fc.keyframe_points.foreach_set('interpolation', np.zeros(len(fr), np.int32))
                fc.update()

    def finish(self, S, actors, props, fx):
        """After everything is keyed: the colours of the light on heroes, things and effects, their materials, who throws a shadow."""
        std, fxc, scale = self.std, tuple(float(v) for v in self.t['fx']), LS.sizes(self.S)
        fr = [s['frame'] + 1 for s in S]
        moving = []
        soft = {}
        for aid, b in actors.items():
            if b is None:
                continue
            last, C = np.zeros(3), []
            for s in S:
                a = next((x for x in s['actors'] if x['id'] == aid), None)
                if a and a.get('visible') and a.get('parts'):
                    last = std.soft((a['parts'].get('Torso') or a['root'])[:3])
                C.append(last)
            soft[aid] = C
            for o in [*b.obj.values(), *b.fore.values()]:
                o.pass_index = HERO
                self._keys(o, fr, C)
                moving.append(o)
            for (png, sticker), o in b.faces.items():
                o.pass_index = SELF if sticker else HERO
                self._keys(o, fr, [fxc] if sticker else C)
        for pid, t in props.track.items():
            if t is None:
                continue
            o, C, last, name, hand = t.obj, [], None, None, False
            for i, s in enumerate(S):
                p = next((x for x in s.get('props', []) if x['id'] == pid), None)
                if p is not None:
                    name = p.get('asset', '').split(':', 1)[-1]
                    at = p.get('attachTo')
                    if at and at['actor'] in soft:
                        last, hand = soft[at['actor']][i], True
                    elif not at:
                        c = p['cf']
                        last = std.soft((c[0], c[1] + STUD / 2, c[2]))
                C.append(last)
            first = next((c for c in C if c is not None), np.zeros(3))
            C = [first if c is None else c for c in C]
            size = max((max(v.co[k] for v in o.data.vertices) - min(v.co[k] for v in o.data.vertices)) for k in range(3)) * STUD * scale.get(pid, 1.0)
            o.pass_index = SELF if name in LS.SHINES else HERO if hand or LS.small(name or '', size) else LARGE
            self._keys(o, fr, [fxc] if name in LS.SHINES else C)
            if t.alpha is None:
                moving.append(o)
        self._bodies(S, fr)
        for t in fx.track.values():
            if t.rgb is None:                                 # (a piece that glows by the engine's own tint keeps it)
                t.obj.pass_index = SELF
                t.obj.color[:3] = fxc
        done = set()
        for o in bpy.data.objects:
            for m in getattr(o.data, 'materials', None) or []:
                if m is None or m.name in done or m.name.split('.')[0] in ('Cloud', 'Hills') or any(o == w for w, _ in self.walls):
                    continue
                done.add(m.name)
                if m.name.startswith('fxglow'):
                    continue
                if m.name.split('.')[0] == 'fx':              # a plain box of an effect
                    c = m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value
                    self._plain(m, [c[i] * fxc[i] for i in range(3)])
                else:
                    self._thing_material(m)
        self._far()
        if self.lamps:
            by = bpy.data.collections.new('RoomKeyShadows')
            for o in moving:
                by.objects.link(o)
            for i, (lamp, _, _) in enumerate(self.lamps):
                on = bpy.data.collections.new('RoomKeyLights')
                own = [o for o, band in self.walls if band == i]
                for o in own + ([] if i else moving + [o for b in actors.values() if b for o in b.faces.values()]):
                    on.objects.link(o)
                if not on.objects:                            # no wall of this band in the place: a lamp less to count
                    bpy.data.objects.remove(lamp)
                    continue
                lamp.light_linking.receiver_collection = on
                lamp.light_linking.blocker_collection = by
        return {'light': self.t['kind'], 'version': LS.VERSION, 'rooms': sum(1 for s in std.shots if s['room']), 'shots': len(std.shots)}
