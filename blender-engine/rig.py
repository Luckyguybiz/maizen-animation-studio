"""Engine v3: Continuous Smooth-Bending Minecraft Rigs + Real Blender 2-Bone IK + 3D Cartoon Face System."""
import math
import os
import bpy
import bmesh
import numpy as np
from mathutils import Vector, Euler, Matrix

from . import SKINS_DIR, BASE_SKINS_DIR, ENGINE_DIR
from .render_setup import MaterialLibrary
from .world import make_box, make_star_3d, make_heart_3d

CACHE_SKIN_DIR = os.path.join(ENGINE_DIR, '_skin_cache')
os.makedirs(CACHE_SKIN_DIR, exist_ok=True)


# ------------------------------------------------------------------
# F-Curve Native Blender Easing Helper (Real Mine-imator / Pixar Curves!)
# ------------------------------------------------------------------

def apply_key_ease(anim_obj, frame, data_path_filter=None, interp='QUART', easing='EASE_OUT', back=1.35, exact=False):
    """Sets Blender's REAL native F-Curve interpolation & easing at `frame` (NO sine-wave jitter!)."""
    ad = anim_obj.animation_data
    if not ad or not ad.action:
        return
    want_constraints = bool(data_path_filter and 'constraints' in data_path_filter)
    for fc in ad.action.fcurves:
        if not want_constraints and '.constraints[' in fc.data_path:
            continue
        if data_path_filter:
            if exact:
                if fc.data_path != data_path_filter:
                    continue
            elif data_path_filter not in fc.data_path:
                continue
        for kp in fc.keyframe_points:
            if abs(kp.co.x - frame) < 0.01:
                kp.interpolation = interp
                if interp == 'BEZIER':
                    kp.handle_left_type = 'AUTO_CLAMPED'
                    kp.handle_right_type = 'AUTO_CLAMPED'
                elif interp not in ('CONSTANT', 'LINEAR'):
                    kp.easing = easing
                    if interp == 'BACK':
                        kp.back = back


# ------------------------------------------------------------------
# 64x64 Minecraft Skin UV & Clean-Face Helpers
# ------------------------------------------------------------------

def _find_skin(filename):
    if os.path.isabs(filename) and os.path.exists(filename):
        return filename
    for d in (SKINS_DIR, BASE_SKINS_DIR):
        p = os.path.join(d, filename)
        if os.path.exists(p):
            return p
    raise FileNotFoundError(f'Skin not found: {filename}')


def _load_rgba_topdown(png_path):
    img = bpy.data.images.load(png_path, check_existing=False)
    w, h = img.size[0], img.size[1]
    arr = np.array(img.pixels[:], dtype=np.float32).reshape((h, w, 4))
    bpy.data.images.remove(img)
    return arr[::-1, :, :].copy()


def _save_rgba_topdown(arr, out_path):
    h, w, _ = arr.shape
    img = bpy.data.images.new(os.path.basename(out_path), width=w, height=h, alpha=True)
    img.pixels.foreach_set(arr[::-1, :, :].astype(np.float32).ravel())
    img.filepath_raw = out_path
    img.file_format = 'PNG'
    img.save()
    bpy.data.images.remove(img)
    return out_path


def prepare_clean_skin(skin_name, clean_mode='none'):
    """Returns path to a 64x64 skin PNG with flat 2D eyes/mouth cleanly painted out so 3D eyes/mouth sit crisp."""
    src = _find_skin(skin_name)
    out = os.path.join(CACHE_SKIN_DIR, f'{os.path.splitext(os.path.basename(skin_name))[0]}_{clean_mode}.png')
    arr = _load_rgba_topdown(src)
    if arr.shape[0] == 32 and arr.shape[1] == 64:
        canvas = np.zeros((64, 64, 4), dtype=np.float32)
        canvas[:32, :64, :] = arr
        arr = canvas

    if clean_mode == 'jj':
        skin_c = arr[14, 11].copy()
        for y in (12, 13):
            for x in (9, 10, 13, 14):
                arr[y, x] = skin_c
    elif clean_mode == 'mikey':
        g_mid = arr[12, 11].copy()
        g_edge = arr[13, 8].copy()
        arr[12, 8] = g_edge
        arr[12, 15] = g_edge
        arr[13:15, 10:14] = g_mid
    elif clean_mode == 'guard':
        skin_c = arr[13, 11].copy()
        for x in (9, 10, 13, 14):
            arr[12, x] = skin_c
    return _save_rgba_topdown(arr, out)


def make_bloodshot_eye_texture():
    out = os.path.join(CACHE_SKIN_DIR, 'bloodshot_eye_v3.png')
    if os.path.exists(out):
        return out
    arr = np.ones((16, 16, 4), dtype=np.float32)
    arr[:, :, :3] = (0.99, 0.99, 1.0)
    red = np.array([0.92, 0.10, 0.06, 1.0], dtype=np.float32)
    red2 = np.array([0.84, 0.22, 0.14, 1.0], dtype=np.float32)
    veins = [
        (0, 2), (1, 2), (2, 3), (3, 3), (4, 4), (5, 4), (2, 1), (3, 2), (6, 3), (7, 4),
        (0, 8), (1, 8), (2, 7), (3, 8), (4, 7), (5, 8), (6, 9), (7, 8), (8, 9),
        (0, 13), (1, 13), (2, 12), (3, 12), (4, 11), (5, 12), (6, 11), (1, 14),
        (15, 3), (14, 3), (13, 4), (12, 4), (11, 3), (10, 4), (14, 2), (12, 5),
        (15, 9), (14, 9), (13, 8), (12, 9), (11, 8), (10, 9), (9, 8),
        (15, 12), (14, 12), (13, 13), (12, 12), (11, 13), (13, 14),
        (6, 0), (6, 1), (7, 2), (8, 1), (9, 2), (10, 15), (10, 14), (9, 13), (7, 14), (8, 13),
    ]
    for vx, vy in veins:
        arr[vy, vx] = red if (vx + vy) % 2 == 0 else red2
    return _save_rgba_topdown(arr, out)


def make_cartoon_mouth_decal(kind):
    out = os.path.join(CACHE_SKIN_DIR, f'mouth_{kind}_v2.png')
    if os.path.exists(out):
        return out
    N = 256
    ys, xs = np.mgrid[0:N, 0:N].astype(np.float32)
    u = (xs / (N - 1)) * 2.0 - 1.0
    v = 1.0 - (ys / (N - 1)) * 2.0
    arr = np.zeros((N, N, 4), dtype=np.float32)

    if kind == 'scream':
        y_top = 0.52 - 0.22 * (u ** 2) - 0.14 * np.exp(-((u / 0.30) ** 2))
        y_bot = -0.46 + 0.18 * (u ** 2) + 0.22 * np.exp(-((u / 0.45) ** 2))
        w_lim = 0.72 + 0.12 * (1.0 - np.clip((v + 0.5) / 1.0, 0, 1))
        inside = (v <= y_top) & (v >= y_bot) & (np.abs(u) <= w_lim)
        dist_edge = np.minimum(np.minimum(y_top - v, v - y_bot), (w_lim - np.abs(u)) * 1.1)
        outline = (dist_edge >= -0.075) & (dist_edge <= 0.045) & (np.abs(u) <= w_lim + 0.08) & (v <= y_top + 0.08) & (v >= y_bot - 0.08)
        arr[inside] = (0.34, 0.03, 0.04, 1.0)
        teeth = inside & (v >= y_top - 0.26)
        arr[teeth] = (0.98, 0.99, 1.0, 1.0)
        tng_top = y_bot + 0.36 - 0.18 * (u ** 2)
        tongue = inside & (v <= tng_top) & (np.abs(u) <= 0.62)
        arr[tongue] = (0.94, 0.12, 0.12, 1.0)
        teeth_sep = inside & (np.abs(v - (y_top - 0.26)) < 0.032)
        arr[outline | teeth_sep] = (0.04, 0.03, 0.04, 1.0)
    else:
        y_top = 0.36 - 0.12 * (u ** 2)
        r2 = (u / 0.66) ** 2 + ((v - 0.30) / 0.92) ** 2
        inside = (v <= y_top) & (r2 <= 1.0)
        outer = (v <= y_top + 0.085) & (r2 <= 1.22)
        outline = outer & (~inside | (v >= y_top - 0.055))
        arr[inside] = (0.34, 0.04, 0.05, 1.0)
        teeth = inside & (v >= y_top - 0.22)
        arr[teeth] = (0.98, 0.99, 1.0, 1.0)
        tng_r2 = (u / 0.48) ** 2 + ((v + 0.52) / 0.42) ** 2
        tongue = inside & (tng_r2 <= 1.0)
        arr[tongue] = (0.95, 0.16, 0.14, 1.0)
        teeth_sep = inside & (np.abs(v - (y_top - 0.22)) < 0.028)
        arr[outline | teeth_sep] = (0.04, 0.03, 0.04, 1.0)

    return _save_rgba_topdown(arr, out)


def _skin_material(name, png_path, alpha_clip=False, roughness=0.60, sat=1.0, val=1.00, hue=0.5, flat_fill=None):
    """Pixel-exact skin material. `flat_fill` adds a soft self-lit term (Ligabka/Mine-imator look:
    character faces & bodies are lit evenly, never sinking into muddy dark shading vs the bright set)."""
    if flat_fill is None:
        flat_fill = float(os.environ.get('PAL_CHAR_FILL', '0.32'))
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes['Principled BSDF']
    bsdf.inputs['Roughness'].default_value = roughness
    if 'Specular IOR Level' in bsdf.inputs:
        bsdf.inputs['Specular IOR Level'].default_value = 0.20
    img = bpy.data.images.load(png_path, check_existing=True)
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = img
    tex.interpolation = 'Closest'
    col_out = tex.outputs['Color']
    if abs(sat - 1.0) > 0.005 or abs(val - 1.0) > 0.005 or abs(hue - 0.5) > 0.002:
        hs = nt.nodes.new('ShaderNodeHueSaturation')
        hs.inputs['Hue'].default_value = hue
        hs.inputs['Saturation'].default_value = sat
        hs.inputs['Value'].default_value = val
        nt.links.new(tex.outputs['Color'], hs.inputs['Color'])
        col_out = hs.outputs['Color']
    nt.links.new(col_out, bsdf.inputs['Base Color'])
    if flat_fill > 0.0 and 'Emission Color' in bsdf.inputs:
        nt.links.new(col_out, bsdf.inputs['Emission Color'])
        bsdf.inputs['Emission Strength'].default_value = flat_fill
    if alpha_clip:
        gt = nt.nodes.new('ShaderNodeMath')
        gt.operation = 'GREATER_THAN'
        gt.inputs[1].default_value = 0.5
        nt.links.new(tex.outputs['Alpha'], gt.inputs[0])
        nt.links.new(gt.outputs['Value'], bsdf.inputs['Alpha'])
        if hasattr(mat, 'blend_method'):
            mat.blend_method = 'CLIP'
        if hasattr(mat, 'surface_render_method'):
            mat.surface_render_method = 'BLENDED'
    return mat


def _decal_quad(name, loc, width, height, png_path, parent):
    mat = bpy.data.materials.new(f'Mat_{name}')
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes['Principled BSDF']
    bsdf.inputs['Roughness'].default_value = 0.45
    if 'Specular IOR Level' in bsdf.inputs:
        bsdf.inputs['Specular IOR Level'].default_value = 0.12
    img = bpy.data.images.load(png_path, check_existing=True)
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = img
    tex.interpolation = 'Linear'
    tex.extension = 'CLIP'  # no edge-wrap bleeding of the opposite border into the quad
    nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    # Hard alpha step (>0.5) -> crisp cartoon edge, no semi-transparent fringe pixels on the face
    gt = nt.nodes.new('ShaderNodeMath')
    gt.operation = 'GREATER_THAN'
    gt.inputs[1].default_value = 0.5
    nt.links.new(tex.outputs['Alpha'], gt.inputs[0])
    nt.links.new(gt.outputs['Value'], bsdf.inputs['Alpha'])
    if hasattr(mat, 'blend_method'):
        mat.blend_method = 'CLIP'
    if hasattr(mat, 'surface_render_method'):
        mat.surface_render_method = 'BLENDED'
    if hasattr(mat, 'use_transparent_shadow'):
        mat.use_transparent_shadow = True

    mesh = bpy.data.meshes.new(f'{name}_m')
    bm = bmesh.new()
    hw, hh = width * 0.5, height * 0.5
    v0 = bm.verts.new((-hw, 0, -hh))
    v1 = bm.verts.new((hw, 0, -hh))
    v2 = bm.verts.new((hw, 0, hh))
    v3 = bm.verts.new((-hw, 0, hh))
    f = bm.faces.new([v0, v1, v2, v3])
    uv = bm.loops.layers.uv.new('UVMap')
    for lp, uv_c in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        lp[uv].uv = uv_c
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.parent = parent
    bpy.context.scene.collection.objects.link(obj)
    return obj


# ------------------------------------------------------------------
# Minecraft UV-Mapped Rigid Box & Continuous Smooth-Bendable Limb Mesh!
# ------------------------------------------------------------------

def _mc_box_mesh(name, size, uv_origin, uv_dims, tex_size=64, mat=None, center=(0, 0, 0)):
    sx, sy, sz = size
    w, h, d = uv_dims
    u0, v0 = uv_origin
    ox, oy, oz = center

    rects = {
        'top':    (u0 + d,         v0,     w, d),
        'bottom': (u0 + d + w,     v0,     w, d),
        'right':  (u0,             v0 + d, d, h),
        'front':  (u0 + d,         v0 + d, w, h),
        'left':   (u0 + d + w,     v0 + d, d, h),
        'back':   (u0 + 2 * d + w, v0 + d, w, h),
    }

    def uv_quad(rx, ry, rw, rh, flip_u=False, flip_v=False):
        eps = 0.0008
        x0 = rx / tex_size + eps
        x1 = (rx + rw) / tex_size - eps
        y_top = 1.0 - (ry / tex_size) - eps
        y_bot = 1.0 - ((ry + rh) / tex_size) + eps
        if flip_u:
            x0, x1 = x1, x0
        if flip_v:
            y_top, y_bot = y_bot, y_top
        return [(x0, y_bot), (x1, y_bot), (x1, y_top), (x0, y_top)]

    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
    v = [
        bm.verts.new((ox - hx, oy - hy, oz - hz)),
        bm.verts.new((ox + hx, oy - hy, oz - hz)),
        bm.verts.new((ox + hx, oy + hy, oz - hz)),
        bm.verts.new((ox - hx, oy + hy, oz - hz)),
        bm.verts.new((ox - hx, oy - hy, oz + hz)),
        bm.verts.new((ox + hx, oy - hy, oz + hz)),
        bm.verts.new((ox + hx, oy + hy, oz + hz)),
        bm.verts.new((ox - hx, oy + hy, oz + hz)),
    ]
    faces = [
        ('front',  (0, 1, 5, 4), False, False),
        ('back',   (2, 3, 7, 6), False, False),
        ('right',  (3, 0, 4, 7), False, False),
        ('left',   (1, 2, 6, 5), False, False),
        ('top',    (4, 5, 6, 7), False, False),
        ('bottom', (3, 2, 1, 0), False, True),
    ]
    uv_layer = bm.loops.layers.uv.verify()
    for fname, idxs, fu, fv in faces:
        f = bm.faces.new([v[i] for i in idxs])
        for loop, uv in zip(f.loops, uv_quad(*rects[fname], flip_u=fu, flip_v=fv)):
            loop[uv_layer].uv = uv
    bm.to_mesh(mesh)
    bm.free()
    if mat is not None:
        mesh.materials.append(mat)
    return mesh


def _make_skinned_rigid_part(name, size, center, uv_origin, uv_dims, mat, arm, bone_name):
    """Creates a rigid box mesh skinned 100% to a single armature bone (clean Dual Quaternion deformation!)."""
    mesh = _mc_box_mesh(name, size, uv_origin, uv_dims, mat=mat, center=center)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = arm
    vg = obj.vertex_groups.new(name=bone_name)
    vg.add([v.index for v in mesh.vertices], 1.0, 'REPLACE')
    mod = obj.modifiers.new('Armature', 'ARMATURE')
    mod.object = arm
    mod.use_deform_preserve_volume = True
    return obj


def _make_smooth_bend_limb(name, center_xy, z_top, z_bot, sx, sy, uv_origin, uv_dims,
                           mat, arm, up_bone, low_bone, inflate=0.0):
    """Builds ONE continuous subdivided Minecraft limb mesh skinned with Dual Quaternion smooth elbow/knee bend!

    ZERO joint cracks, ZERO overlapping boxes, pixel-exact 64x64 Minecraft UV mapping!
    """
    cx, cy = center_xy
    hx = (sx + inflate) * 0.5
    hy = (sy + inflate) * 0.5
    z_top_i = z_top + inflate * 0.45
    z_bot_i = z_bot - inflate * 0.45
    w, h, d = uv_dims
    u0, v0 = uv_origin

    # 9 ring cuts concentrated around the joint (t=0.50) for buttery curved Takuto/BPS Minecraft bends!
    t_rings = [0.00, 0.22, 0.36, 0.43, 0.50, 0.57, 0.64, 0.78, 1.00]
    w_up_map = [0.00, 0.00, 0.00, 0.16, 0.50, 0.84, 1.00, 1.00, 1.00]

    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    rings = []
    for t in t_rings:
        z = z_bot_i + (z_top_i - z_bot_i) * t
        rings.append([
            bm.verts.new((cx - hx, cy - hy, z)),  # 0: Right-Front
            bm.verts.new((cx + hx, cy - hy, z)),  # 1: Left-Front
            bm.verts.new((cx + hx, cy + hy, z)),  # 2: Left-Back
            bm.verts.new((cx - hx, cy + hy, z)),  # 3: Right-Back
        ])

    uv_layer = bm.loops.layers.uv.verify()
    eps = 0.0008

    # Side wall UV horizontal spans (u_left, u_right) in 64px coords
    side_specs = [
        # (corner_a, corner_b, u_start, u_width)
        (0, 1, u0 + d,         w),  # front (-Y)
        (1, 2, u0 + d + w,     d),  # left  (+X)
        (2, 3, u0 + 2 * d + w, w),  # back  (+Y)
        (3, 0, u0,             d),  # right (-X)
    ]

    for k in range(len(t_rings) - 1):
        t0, t1 = t_rings[k], t_rings[k + 1]
        # Top of limb is v0 + d (t=1), bottom is v0 + d + h (t=0)
        py_top = v0 + d + h * (1.0 - t1)
        py_bot = v0 + d + h * (1.0 - t0)
        v_top = 1.0 - (py_top / 64.0) - (eps if k == len(t_rings) - 2 else 0.0)
        v_bot = 1.0 - (py_bot / 64.0) + (eps if k == 0 else 0.0)
        for ca, cb, ux, uw in side_specs:
            u_l = ux / 64.0 + eps
            u_r = (ux + uw) / 64.0 - eps
            f = bm.faces.new([rings[k][ca], rings[k][cb], rings[k + 1][cb], rings[k + 1][ca]])
            for lp, uvc in zip(f.loops, ((u_l, v_bot), (u_r, v_bot), (u_r, v_top), (u_l, v_top))):
                lp[uv_layer].uv = uvc

    # Top cap (+Z)
    f_top = bm.faces.new([rings[-1][0], rings[-1][1], rings[-1][2], rings[-1][3]])
    tx0, tx1 = (u0 + d) / 64.0 + eps, (u0 + d + w) / 64.0 - eps
    ty_top, ty_bot = 1.0 - v0 / 64.0 - eps, 1.0 - (v0 + d) / 64.0 + eps
    for lp, uvc in zip(f_top.loops, ((tx0, ty_bot), (tx1, ty_bot), (tx1, ty_top), (tx0, ty_top))):
        lp[uv_layer].uv = uvc

    # Bottom cap (-Z)
    f_bot = bm.faces.new([rings[0][3], rings[0][2], rings[0][1], rings[0][0]])
    bx0, bx1 = (u0 + d + w) / 64.0 + eps, (u0 + d + 2 * w) / 64.0 - eps
    by_top, by_bot = 1.0 - v0 / 64.0 - eps, 1.0 - (v0 + d) / 64.0 + eps
    for lp, uvc in zip(f_bot.loops, ((bx0, by_top), (bx1, by_top), (bx1, by_bot), (bx0, by_bot))):
        lp[uv_layer].uv = uvc

    bm.to_mesh(mesh)
    bm.free()
    if mat is not None:
        mesh.materials.append(mat)

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = arm

    vg_up = obj.vertex_groups.new(name=up_bone)
    vg_lo = obj.vertex_groups.new(name=low_bone)
    for k, w_up in enumerate(w_up_map):
        w_lo = 1.0 - w_up
        v_indices = [k * 4 + c for c in range(4)]
        if w_up > 0.0:
            vg_up.add(v_indices, w_up, 'REPLACE')
        if w_lo > 0.0:
            vg_lo.add(v_indices, w_lo, 'REPLACE')

    mod = obj.modifiers.new('Armature', 'ARMATURE')
    mod.object = arm
    mod.use_deform_preserve_volume = True
    return obj


# ------------------------------------------------------------------
# Ligabka 3D Cartoon Face & Head-FX Builder
# ------------------------------------------------------------------

class CartoonFaceRig:
    """Authentic 1-to-1 Ligabka 3D cartoon eyes, eyebrows, vector cartoon mouths & head FX."""

    EYE_MODES = ('normal', 'panic_blue', 'squint', 'stars', 'popout', 'popout_long', 'hearts', 'red_glow', 'dizzy', 'wide_shock', 'closed')
    MOUTH_MODES = ('smile', 'happy_open', 'scream', 'gasp_o', 'tongue_silly', 'angry', 'evil_grin', 'sad', 'smug')
    FX_MODES = ('stars', 'hearts', 'sweat', 'anger', 'exclaim', 'question', 'bar_collar')

    def __init__(self, name, arm, head_bone, mats: MaterialLibrary, style='jj', scale=1.0):
        self.name = name
        self.arm = arm
        self.mats = mats
        self.style = style
        self.eye_groups = {}
        self.mouth_groups = {}
        self.fx_groups = {}

        bpy.context.view_layer.update()
        pb = arm.pose.bones[head_bone]
        blen = (pb.tail - pb.head).length
        pmat = arm.matrix_world @ pb.matrix @ Matrix.Translation((0, blen, 0))
        self.face_root = bpy.data.objects.new(f'{name}_FaceRoot', None)
        bpy.context.scene.collection.objects.link(self.face_root)
        self.face_root.parent = arm
        self.face_root.parent_type = 'BONE'
        self.face_root.parent_bone = head_bone
        self.face_root.matrix_parent_inverse = pmat.inverted()
        self.face_root.location = Vector((0.0, -0.252, 1.75)) * scale
        self.face_root.scale = (scale, scale, scale)

        self._build_materials()
        self._build_eyes()
        self._build_mouths()
        self._build_head_fx()
        self._resolve_face_layers()
        self.set_expression(1, eye='normal', mouth='smile', fx='none')

    def _resolve_face_layers(self):
        """Removes ALL coplanar Z-fighting + decal shadow acne on face features.

        Every child inside an eye/mouth group gets its own strictly increasing depth step toward the
        camera (-Y), in creation order (later = intended on top), so no two face parts ever share a plane.
        Face parts also never cast shadows onto the head (EEVEE shadow-map acne showed as dark specks).
        """
        step = 0.0007
        for store in (self.eye_groups, self.mouth_groups):
            for grp in store.values():
                # Keep the designer's intended back->front order (larger y = further back), break ties by name
                kids = sorted(grp.children, key=lambda o: (-o.location.y, o.name))
                for i, ch in enumerate(kids):
                    ch.location.y -= step * (i + 1)
                    for o in [ch] + list(ch.children_recursive):
                        if hasattr(o, 'visible_shadow'):
                            o.visible_shadow = False
        for grp in self.fx_groups.values():
            for o in list(grp.children_recursive):
                if hasattr(o, 'visible_shadow'):
                    o.visible_shadow = False

    def _build_materials(self):
        m = self.mats
        self.m_white = m.solid(f'{self.name}_White', (1.0, 1.0, 1.0), roughness=0.22, emission=0.38)
        self.m_black = m.solid(f'{self.name}_Black', (0.02, 0.02, 0.03), roughness=0.45)
        self.m_red_dark = m.solid(f'{self.name}_MouthIn', (0.30, 0.02, 0.04), roughness=0.55)
        self.m_tongue = m.solid(f'{self.name}_Tongue', (0.98, 0.06, 0.10), roughness=0.32, emission=0.22)
        self.m_brow = m.solid(f'{self.name}_Brow', (0.28, 0.14, 0.09) if self.style != 'mikey' else (0.06, 0.28, 0.04), roughness=0.55)
        self.m_red_glow = m.solid(f'{self.name}_RedGlow', (1.0, 0.0, 0.0), roughness=0.10, emission=2.6)
        self.m_pink_glow = m.solid(f'{self.name}_PinkGlow', (1.0, 0.02, 0.44), roughness=0.14, emission=1.7)
        self.m_sweat = m.solid(f'{self.name}_Sweat', (0.16, 0.72, 1.0), roughness=0.10, emission=0.55)
        self.m_anger = m.solid(f'{self.name}_Anger', (1.0, 0.04, 0.06), roughness=0.22, emission=1.2)
        self.m_yel = m.solid(f'{self.name}_Yel', (1.0, 0.88, 0.0), roughness=0.20, emission=1.20)

        if self.style == 'jj':
            self.m_iris = m.solid(f'{self.name}_Iris', (0.10, 0.68, 1.0), roughness=0.18, emission=0.40)
        elif self.style == 'sister':
            self.m_iris = m.solid(f'{self.name}_Iris', (0.98, 0.16, 0.54), roughness=0.20, emission=0.55)
        elif self.style == 'guard':
            self.m_iris = m.solid(f'{self.name}_Iris', (0.08, 0.65, 0.16), roughness=0.25, emission=0.15)
        elif self.style == 'wolf':
            self.m_iris = self.m_red_glow
        else:
            self.m_iris = self.m_black

        bs_path = make_bloodshot_eye_texture()
        self.m_bloodshot = _skin_material(f'{self.name}_Bloodshot', bs_path, alpha_clip=False, roughness=0.22, sat=1.0, val=1.0, flat_fill=0.25)

    def _grp(self, store, key):
        e = bpy.data.objects.new(f'{self.name}_{key}', None)
        e.parent = self.face_root
        bpy.context.scene.collection.objects.link(e)
        store[key] = e
        return e

    def _build_eyes(self):
        is_mikey = (self.style == 'mikey')
        ex = 0.185 if is_mikey else 0.125
        ez = -0.025 if is_mikey else -0.032

        g_norm = self._grp(self.eye_groups, 'normal')
        self.pupils = []
        self.brows = []
        for sgn, tag in ((-1, 'R'), (1, 'L')):
            if is_mikey:
                eye = make_box(f'{self.name}_m_eye_{tag}', (sgn * ex, -0.004, ez), (0.072, 0.006, 0.072), self.m_black, parent=g_norm)
                make_box(f'{self.name}_m_glint_{tag}', (sgn * (ex - 0.014), -0.008, ez + 0.016), (0.020, 0.004, 0.020), self.m_white, parent=g_norm)
                self.pupils.append(eye)
            else:
                # Exact 2x2 Minecraft pixel eye alignment (z = -0.125..0.000, strictly BELOW JJ's bangs at z=0 -> ZERO white pixel spike!)
                ey_z = -0.063
                make_box(f'{self.name}_scl_{tag}', (sgn * 0.125, -0.005, ey_z), (0.125, 0.004, 0.124), self.m_white, parent=g_norm)
                pup = make_box(f'{self.name}_pup_{tag}', (sgn * 0.094, -0.011, ey_z), (0.063, 0.004, 0.122), self.m_iris, parent=g_norm)
                make_box(f'{self.name}_glint1_{tag}', (sgn * 0.106, -0.017, ey_z + 0.028), (0.028, 0.003, 0.028), self.m_white, parent=g_norm)
                make_box(f'{self.name}_glint2_{tag}', (sgn * 0.080, -0.017, ey_z - 0.026), (0.018, 0.003, 0.018), self.m_white, parent=g_norm)
                self.pupils.append(pup)
            if self.style not in ('jj', 'mikey'):
                brow = make_box(f'{self.name}_brow_{tag}', (sgn * ex, -0.022, ez + 0.072), (0.125, 0.006, 0.024), self.m_brow, parent=g_norm)
                self.brows.append(brow)

        g_pb = self._grp(self.eye_groups, 'panic_blue')
        for sgn, tag in ((-1, 'R'), (1, 'L')):
            ey_z = -0.063
            make_box(f'{self.name}_pb_s_{tag}', (sgn * 0.125, -0.005, ey_z), (0.125, 0.004, 0.124), self.m_white, parent=g_pb)
            make_box(f'{self.name}_pb_i_{tag}', (sgn * 0.094, -0.011, ey_z - 0.002), (0.048, 0.004, 0.082), self.m_iris, parent=g_pb)
            make_box(f'{self.name}_pb_g_{tag}', (sgn * 0.104, -0.017, ey_z + 0.016), (0.020, 0.003, 0.020), self.m_white, parent=g_pb)

        g_shock = self._grp(self.eye_groups, 'wide_shock')
        for sgn, tag in ((-1, 'R'), (1, 'L')):
            make_box(f'{self.name}_sh_b_{tag}', (sgn * (ex * 0.90), -0.005, ez + 0.008), (0.155, 0.004, 0.165), self.m_black, parent=g_shock)
            make_box(f'{self.name}_sh_w_{tag}', (sgn * (ex * 0.90), -0.011, ez + 0.008), (0.138, 0.004, 0.148), self.m_white, parent=g_shock)
            make_box(f'{self.name}_sh_p_{tag}', (sgn * (ex * 0.90), -0.017, ez + 0.008), (0.042, 0.004, 0.042), self.m_black, parent=g_shock)

        g_sq = self._grp(self.eye_groups, 'squint')
        for sgn, tag in ((-1, 'R'), (1, 'L')):
            cx = sgn * (0.155 if is_mikey else 0.125)
            make_box(f'{self.name}_sq_t_{tag}', (cx, -0.005, ez + 0.024), (0.118, 0.004, 0.020), self.m_black, rot=(0, -sgn * 0.45, 0), parent=g_sq)
            make_box(f'{self.name}_sq_b_{tag}', (cx, -0.010, ez - 0.024), (0.118, 0.004, 0.020), self.m_black, rot=(0, sgn * 0.45, 0), parent=g_sq)

        g_st = self._grp(self.eye_groups, 'stars')
        for sgn, tag in ((-1, 'R'), (1, 'L')):
            sx = sgn * (0.155 if is_mikey else 0.130)
            # Star fits cleanly INSIDE crisp dark eye socket (exact _ref_closeup_6.jpg panel 4 — zero overflow!)
            make_box(f'{self.name}_StarSock_{tag}', (sx, -0.005, ez + 0.010), (0.138, 0.004, 0.138), self.m_black, parent=g_st)
            st = make_star_3d(self.mats, loc=(sx, -0.015, ez + 0.010), scale=0.35, emission=1.25, outline=False, name=f'{self.name}_EyeStar_{tag}')
            st.parent = g_st

        g_pop = self._grp(self.eye_groups, 'popout')
        for sgn, tag in ((-1, 'R'), (1, 'L')):
            px = sgn * 0.148
            make_box(f'{self.name}_pop_box_{tag}', (px, -0.086, ez + 0.018), (0.156, 0.170, 0.156), self.m_bloodshot, parent=g_pop, uv_scale=(6.2, 6.2))
            make_box(f'{self.name}_pop_front_{tag}', (px, -0.176, ez + 0.018), (0.154, 0.006, 0.154), self.m_white, parent=g_pop)
            make_box(f'{self.name}_pop_pup_{tag}', (px - sgn * 0.006, -0.184, ez + 0.014), (0.086, 0.006, 0.086), self.m_black, parent=g_pop)

        # Long telescoping popout eyes for peeking THROUGH iron prison bars while head stays behind bars!
        g_popl = self._grp(self.eye_groups, 'popout_long')
        for sgn, tag in ((-1, 'R'), (1, 'L')):
            px = sgn * 0.068  # outer span +-0.129 = 0.258m -> 1.8cm+ air clearance on BOTH sides of 0.293m bar gap!
            make_box(f'{self.name}_popl_box_{tag}', (px, -0.152, ez + 0.016), (0.122, 0.300, 0.132), self.m_bloodshot, parent=g_popl, uv_scale=(6.5, 6.5))
            make_box(f'{self.name}_popl_front_{tag}', (px, -0.307, ez + 0.016), (0.120, 0.006, 0.130), self.m_white, parent=g_popl)
            make_box(f'{self.name}_popl_pup_{tag}', (px - sgn * 0.004, -0.315, ez + 0.012), (0.068, 0.006, 0.072), self.m_black, parent=g_popl)

        g_hrt = self._grp(self.eye_groups, 'hearts')
        for sgn, tag in ((-1, 'R'), (1, 'L')):
            ht = make_heart_3d(self.mats, loc=(sgn * 0.132, -0.014, ez + 0.008), scale=0.34, color=(1.0, 0.02, 0.44), emission=1.65, name=f'{self.name}_EyeHeart_{tag}')
            ht.parent = g_hrt

        g_red = self._grp(self.eye_groups, 'red_glow')
        eye_y_red = -0.016 if self.style == 'wolf' else -0.008
        eye_z_red = (ez + 0.052) if self.style == 'wolf' else (ez + 0.004)
        for sgn, tag in ((-1, 'R'), (1, 'L')):
            make_box(f'{self.name}_rg_{tag}', (sgn * 0.128, eye_y_red, eye_z_red), (0.132, 0.018, 0.068), self.m_red_glow, rot=(0, -sgn * 0.36, 0), parent=g_red)
            if self.style != 'wolf':
                make_box(f'{self.name}_rg_b_{tag}', (sgn * 0.128, eye_y_red + 0.004, eye_z_red + 0.046), (0.148, 0.014, 0.024), self.m_black, rot=(0, -sgn * 0.36, 0), parent=g_red)

        g_dz = self._grp(self.eye_groups, 'dizzy')
        for sgn, tag in ((-1, 'R'), (1, 'L')):
            cx = sgn * 0.135
            make_box(f'{self.name}_dz1_{tag}', (cx, -0.016, ez), (0.115, 0.020, 0.026), self.m_black, rot=(0, 0.78, 0), parent=g_dz)
            make_box(f'{self.name}_dz2_{tag}', (cx, -0.016, ez), (0.115, 0.020, 0.026), self.m_black, rot=(0, -0.78, 0), parent=g_dz)

        g_cl = self._grp(self.eye_groups, 'closed')
        for sgn, tag in ((-1, 'R'), (1, 'L')):
            make_box(f'{self.name}_cl_{tag}', (sgn * ex, -0.014, ez - 0.01), (0.115, 0.018, 0.022), self.m_black, parent=g_cl)

    def _build_mouths(self):
        # Mouth sits on skin rows 14-15 (below the eyes) so it NEVER overlaps the sclera (old -0.145 bled into JJ's eye whites!)
        mz = -0.145 if self.style == 'mikey' else -0.172
        g = self._grp(self.mouth_groups, 'smile')
        make_box(f'{self.name}_sm_c', (0, -0.012, mz - 0.012), (0.13, 0.016, 0.026), self.m_black, parent=g)
        make_box(f'{self.name}_sm_l', (-0.072, -0.012, mz + 0.004), (0.035, 0.016, 0.026), self.m_black, rot=(0, -0.45, 0), parent=g)
        make_box(f'{self.name}_sm_r', (0.072, -0.012, mz + 0.004), (0.035, 0.016, 0.026), self.m_black, rot=(0, 0.45, 0), parent=g)

        g = self._grp(self.mouth_groups, 'happy_open')
        _decal_quad(f'{self.name}_ho_dec', (0, -0.005, mz - 0.010), 0.155, 0.125, make_cartoon_mouth_decal('happy'), g)

        g = self._grp(self.mouth_groups, 'scream')
        _decal_quad(f'{self.name}_sc_dec', (0, -0.005, mz - 0.010), 0.168, 0.130, make_cartoon_mouth_decal('scream'), g)

        g = self._grp(self.mouth_groups, 'gasp_o')
        make_box(f'{self.name}_go_rim', (0, -0.004, mz), (0.110, 0.005, 0.118), self.m_black, parent=g)
        make_box(f'{self.name}_go_in', (0, -0.007, mz), (0.082, 0.004, 0.090), self.m_red_dark, parent=g)
        make_box(f'{self.name}_go_tng', (0, -0.009, mz - 0.024), (0.062, 0.004, 0.034), self.m_tongue, parent=g)

        g = self._grp(self.mouth_groups, 'tongue_silly')
        # Strictly non-overlapping T-mouth (zero vertical overlap between bar and cavity -> zero seam!)
        make_box(f'{self.name}_ts_bar', (0, -0.005, mz + 0.026), (0.195, 0.005, 0.044), self.m_black, parent=g)
        make_box(f'{self.name}_ts_cav', (0, -0.005, mz - 0.026), (0.132, 0.005, 0.060), self.m_black, parent=g)
        make_box(f'{self.name}_ts_tng', (0.032, -0.011, mz - 0.028), (0.070, 0.005, 0.054), self.m_tongue, parent=g)

        g = self._grp(self.mouth_groups, 'angry')
        make_box(f'{self.name}_an_rim', (0, -0.014, mz), (0.195, 0.022, 0.088), self.m_black, parent=g)
        make_box(f'{self.name}_an_t', (0, -0.022, mz), (0.165, 0.014, 0.058), self.m_white, parent=g)
        make_box(f'{self.name}_an_line', (0, -0.028, mz), (0.168, 0.008, 0.012), self.m_black, parent=g)

        g = self._grp(self.mouth_groups, 'evil_grin')
        make_box(f'{self.name}_eg_rim', (0, -0.016, mz + 0.004), (0.220, 0.026, 0.110), self.m_black, parent=g)
        make_box(f'{self.name}_eg_in', (0, -0.024, mz + 0.004), (0.190, 0.016, 0.082), self.m_red_dark, parent=g)
        for fx in (-0.072, -0.024, 0.024, 0.072):
            make_box(f'{self.name}_eg_f', (fx, -0.030, mz + 0.028), (0.030, 0.014, 0.038), self.m_white, parent=g)
        make_box(f'{self.name}_eg_tng', (0, -0.030, mz - 0.020), (0.115, 0.014, 0.032), self.m_tongue, parent=g)

        g = self._grp(self.mouth_groups, 'sad')
        make_box(f'{self.name}_sd_c', (0, -0.012, mz + 0.010), (0.12, 0.016, 0.024), self.m_black, parent=g)
        make_box(f'{self.name}_sd_l', (-0.068, -0.012, mz - 0.008), (0.038, 0.016, 0.024), self.m_black, rot=(0, 0.5, 0), parent=g)
        make_box(f'{self.name}_sd_r', (0.068, -0.012, mz - 0.008), (0.038, 0.016, 0.024), self.m_black, rot=(0, -0.5, 0), parent=g)

        g = self._grp(self.mouth_groups, 'smug')
        make_box(f'{self.name}_sg_c', (0.01, -0.012, mz), (0.12, 0.016, 0.024), self.m_black, rot=(0, 0.16, 0), parent=g)
        make_box(f'{self.name}_sg_u', (0.078, -0.012, mz + 0.018), (0.042, 0.016, 0.024), self.m_black, rot=(0, 0.55, 0), parent=g)

    def _build_head_fx(self):
        g_st = self._grp(self.fx_groups, 'stars')
        g_st.location = (0, 0.252, 0.36)
        self.dizzy_spinner = g_st
        for i in range(3):
            ang = i * (2.0 * math.pi / 3.0)
            st = make_star_3d(self.mats, loc=(math.cos(ang) * 0.24, math.sin(ang) * 0.24, 0.02),
                              scale=0.66, emission=1.25, outline=False, name=f'{self.name}_DizzyStar{i}')
            st.parent = g_st

        g_h = self._grp(self.fx_groups, 'hearts')
        g_h.location = (0, 0.252, 0.32)
        for i, (hx, hy, hz, sc) in enumerate(((-0.28, -0.10, 0.12, 0.42), (0.28, -0.05, 0.24, 0.48), (0.0, 0.05, 0.38, 0.38))):
            ht = make_heart_3d(self.mats, loc=(hx, hy, hz), scale=sc, color=(1.0, 0.02, 0.44), emission=1.65, name=f'{self.name}_FxHeart{i}')
            ht.parent = g_h

        g_sw = self._grp(self.fx_groups, 'sweat')
        make_box(f'{self.name}_sw_b', (0.22, -0.035, 0.10), (0.055, 0.045, 0.095), self.m_sweat, parent=g_sw)
        make_box(f'{self.name}_sw_t', (0.22, -0.035, 0.16), (0.030, 0.030, 0.045), self.m_sweat, parent=g_sw)

        g_an = self._grp(self.fx_groups, 'anger')
        for sx in (-1, 1):
            make_box(f'{self.name}_av_{sx}', (0.19 + sx * 0.032, -0.035, 0.13), (0.050, 0.020, 0.018), self.m_anger, rot=(0, sx * 0.5, 0), parent=g_an)
            make_box(f'{self.name}_av2_{sx}', (0.19, -0.035, 0.13 + sx * 0.032), (0.018, 0.020, 0.050), self.m_anger, rot=(0, sx * 0.5, 0), parent=g_an)

        g_ex = self._grp(self.fx_groups, 'exclaim')
        g_ex.location = (0, 0.252, 0.48)
        make_box(f'{self.name}_ex_top', (0, 0, 0.18), (0.09, 0.06, 0.24), self.m_yel, parent=g_ex)
        make_box(f'{self.name}_ex_dot', (0, 0, 0.0), (0.09, 0.06, 0.08), self.m_yel, parent=g_ex)

        g_q = self._grp(self.fx_groups, 'question')
        g_q.location = (0, 0.252, 0.48)
        make_box(f'{self.name}_q_t', (0, 0, 0.27), (0.18, 0.06, 0.06), self.m_yel, parent=g_q)
        make_box(f'{self.name}_q_r', (0.07, 0, 0.20), (0.06, 0.06, 0.14), self.m_yel, parent=g_q)
        make_box(f'{self.name}_q_m', (0.02, 0, 0.13), (0.12, 0.06, 0.06), self.m_yel, parent=g_q)
        make_box(f'{self.name}_q_d', (0, 0, 0.0), (0.07, 0.06, 0.07), self.m_yel, parent=g_q)

        g_col = self._grp(self.fx_groups, 'bar_collar')
        g_col.location = (0, 0.252, -0.26)
        metal = self.mats.iron_metal()
        dark = self.mats.dark_iron()
        make_box(f'{self.name}_col_f1', (0, -0.26, 0.04), (1.06, 0.095, 0.095), metal, parent=g_col)
        make_box(f'{self.name}_col_f2', (0, -0.26, -0.12), (0.98, 0.085, 0.085), dark, parent=g_col)
        make_box(f'{self.name}_col_b1', (0, 0.26, 0.04), (1.06, 0.095, 0.095), metal, parent=g_col)
        make_box(f'{self.name}_col_l', (-0.35, 0, 0.0), (0.095, 0.64, 0.12), dark, parent=g_col)
        make_box(f'{self.name}_col_r', (0.35, 0, 0.0), (0.095, 0.64, 0.12), dark, parent=g_col)
        for sx in (-0.36, 0.36):
            make_box(f'{self.name}_col_s1', (sx, -0.24, 0.16), (0.085, 0.085, 0.28), metal, rot=(0.18, sx * 0.45, 0), parent=g_col)
            make_box(f'{self.name}_col_s2', (sx, 0.22, -0.10), (0.085, 0.085, 0.22), dark, rot=(-0.18, -sx * 0.40, 0), parent=g_col)

    @staticmethod
    def _set_group_vis(group, visible, frame):
        hide = not visible
        for obj in [group] + list(group.children_recursive):
            obj.hide_viewport = hide
            obj.hide_render = hide
            obj.keyframe_insert('hide_render', frame=frame)
            obj.keyframe_insert('hide_viewport', frame=frame)
            if obj.animation_data and obj.animation_data.action:
                for fc in obj.animation_data.action.fcurves:
                    if fc.data_path in ('hide_render', 'hide_viewport'):
                        for kp in fc.keyframe_points:
                            kp.interpolation = 'CONSTANT'

    def set_expression(self, frame, eye=None, mouth=None, fx=None, brow_tilt=None):
        if eye is not None:
            for k, g in self.eye_groups.items():
                self._set_group_vis(g, k == eye, frame)
        if mouth is not None:
            for k, g in self.mouth_groups.items():
                self._set_group_vis(g, k == mouth, frame)
        if fx is not None:
            wanted = set([fx] if isinstance(fx, str) else (fx or []))
            if 'none' in wanted:
                wanted.clear()
            for k, g in self.fx_groups.items():
                self._set_group_vis(g, k in wanted, frame)
        if brow_tilt is not None and len(self.brows) == 2:
            for idx, b in enumerate(self.brows):
                sgn = -1 if idx == 0 else 1
                b.rotation_euler = (0, -sgn * math.radians(brow_tilt), 0)
                b.keyframe_insert('rotation_euler', frame=frame)

    def spin_dizzy_stars(self, f0, f1, turns=2.0):
        self.dizzy_spinner.rotation_euler = (0, 0, 0)
        self.dizzy_spinner.keyframe_insert('rotation_euler', frame=f0)
        self.dizzy_spinner.rotation_euler = (0, 0, turns * 2.0 * math.pi)
        self.dizzy_spinner.keyframe_insert('rotation_euler', frame=f1)


# ------------------------------------------------------------------
# Engine v3 Character Rig: Continuous Smooth-Bend + Real 2-Bone IK!
# ------------------------------------------------------------------

class MinecraftCharacter:
    """Engine v3 Smooth-Bending Minecraft Character with Real 2-Bone IK Hands & Feet (height=2.0m, facing -Y)."""

    def __init__(self, name, skin_file, mats: MaterialLibrary, style='jj',
                 clean_mode='none', has_hat=True, scale=1.0, extras=None,
                 cartoon_face=True, slim=False, head_scale=1.0):
        # cartoon_face=False: the skin's own flat face (the Takuto look; sancho_cast.py lays the face pictures on it);
        # slim: the 3-pixel arms of a slim skin; head_scale: the big head of the sancho characters (1.25)
        self.name = name
        self.mats = mats
        self.style = style
        self.scale_base = scale

        # 1. Build true anatomical connected armature (roll=0, tiny pole hints so IK NEVER flips!)
        arm_data = bpy.data.armatures.new(f'{name}_Arm')
        self.arm = bpy.data.objects.new(name, arm_data)
        self.arm.scale = (scale, scale, scale)
        bpy.context.scene.collection.objects.link(self.arm)
        bpy.context.view_layer.objects.active = self.arm
        bpy.ops.object.mode_set(mode='EDIT')

        eb = arm_data.edit_bones

        def add_bone(bname, head, tail, parent=None, connect=False, deform=True):
            b = eb.new(bname)
            b.head = head
            b.tail = tail
            b.roll = 0.0
            b.use_deform = deform
            if parent:
                b.parent = eb[parent]
                b.use_connect = connect
            return b

        add_bone('root',      (0.0, 0.0, 0.00),       (0.0, 0.0, 0.25),      deform=False)
        add_bone('pelvis',    (0.0, 0.0, 0.75),       (0.0, 0.0, 0.95),      'root',   deform=False)
        add_bone('torso',     (0.0, 0.0, 0.75),       (0.0, 0.0, 1.50),      'pelvis', deform=True)
        add_bone('head',      (0.0, 0.0, 1.50),       (0.0, 0.0, 2.00),      'torso',  deform=True)

        # Connected downward 2-segment Arms (tiny +Y elbow hint -> elbow ALWAYS bends forward/natural!)
        add_bone('arm_r_up',  (-0.375, 0.0,   1.4375), (-0.375,  0.005, 1.0625), 'torso',    deform=True)
        add_bone('arm_r_low', (-0.375, 0.005, 1.0625), (-0.375,  0.0,   0.6875), 'arm_r_up', connect=True, deform=True)
        add_bone('arm_l_up',  ( 0.375, 0.0,   1.4375), ( 0.375,  0.005, 1.0625), 'torso',    deform=True)
        add_bone('arm_l_low', ( 0.375, 0.005, 1.0625), ( 0.375,  0.0,   0.6875), 'arm_l_up', connect=True, deform=True)

        # Connected downward 2-segment Legs (tiny -Y knee hint -> knee ALWAYS bends backward/natural!)
        add_bone('leg_r_up',  (-0.125, 0.0,    0.75), (-0.125, -0.006, 0.375), 'pelvis',   deform=True)
        add_bone('leg_r_low', (-0.125, -0.006, 0.375), (-0.125,  0.0,    0.00), 'leg_r_up', connect=True, deform=True)
        add_bone('leg_l_up',  ( 0.125, 0.0,    0.75), ( 0.125, -0.006, 0.375), 'pelvis',   deform=True)
        add_bone('leg_l_low', ( 0.125, -0.006, 0.375), ( 0.125,  0.0,    0.00), 'leg_l_up', connect=True, deform=True)

        bpy.ops.object.mode_set(mode='OBJECT')
        for pb in self.arm.pose.bones:
            # 'ZXY' (R = R_y @ R_x @ R_z) applies Z-abduction FIRST, then X-pitch -> arms stay open V at ALL pitches 0..180!
            pb.rotation_mode = 'ZXY' if pb.name in ('arm_r_up', 'arm_l_up') else 'XYZ'

        # 2. Create REAL Blender 2-Bone IK Targets (World-Space!) & Pole Targets (Armature-Local!)
        self.ik_targets = {}
        self.ik_poles = {}
        self.ik_constraints = {}

        ik_specs = {
            # key: (low_bone, up_bone, target_rest, pole_rest, pole_angle_rad, ik_min_x, ik_max_x)
            'foot_r': ('leg_r_low', 'leg_r_up', (-0.125, 0.0, 0.0),    (-0.14, -1.6, 0.42), -math.pi * 0.5, 0.0, math.radians(135)),
            'foot_l': ('leg_l_low', 'leg_l_up', ( 0.125, 0.0, 0.0),    ( 0.14, -1.6, 0.42), -math.pi * 0.5, 0.0, math.radians(135)),
            'hand_r': ('arm_r_low', 'arm_r_up', (-0.375, 0.0, 0.6875), (-0.65,  0.80, 0.30),  math.pi * 0.5, math.radians(-135), 0.0),
            'hand_l': ('arm_l_low', 'arm_l_up', ( 0.375, 0.0, 0.6875), ( 0.65,  0.80, 0.30),  math.pi * 0.5, math.radians(-135), 0.0),
        }
        for key, (low_bn, up_bn, tgt_rest, pole_rest, pole_ang, min_x, max_x) in ik_specs.items():
            tgt = bpy.data.objects.new(f'{name}_IK_{key}', None)
            tgt.location = Vector(tgt_rest) * scale
            bpy.context.scene.collection.objects.link(tgt)
            self.ik_targets[key] = tgt

            pole = bpy.data.objects.new(f'{name}_Pole_{key}', None)
            pole.parent = self.arm
            pole.location = pole_rest
            bpy.context.scene.collection.objects.link(pole)
            self.ik_poles[key] = pole

            pb_low = self.arm.pose.bones[low_bn]
            pb_low.use_ik_limit_x = True
            pb_low.ik_min_x = min_x
            pb_low.ik_max_x = max_x
            pb_low.lock_ik_y = True
            pb_low.lock_ik_z = True

            c = pb_low.constraints.new('IK')
            c.name = f'IK_{key}'
            c.target = tgt
            c.pole_target = pole
            c.pole_angle = pole_ang
            c.chain_count = 2
            c.influence = 0.0  # Default FK; enabled cleanly per-action for foot-locking & hand-reaching!
            self.ik_constraints[key] = c

        # 3. Load pixel-perfect skin material (warm lime calibration for Mikey matching Ligabka ref!)
        clean_png = prepare_clean_skin(skin_file, clean_mode=clean_mode)
        skin_hue = 0.478 if style == 'mikey' else 0.50
        skin_sat = 1.04 if style == 'mikey' else 1.06
        skin_val = 1.12 if style == 'mikey' else 1.04
        self.mat_base = _skin_material(f'{name}_SkinBase', clean_png, alpha_clip=False, roughness=0.58, sat=skin_sat, val=skin_val, hue=skin_hue)
        self.mat_ovl = _skin_material(f'{name}_SkinOvl', clean_png, alpha_clip=True, roughness=0.58, sat=skin_sat, val=skin_val, hue=skin_hue)

        # 4. Build Skinned Rigid Head/Torso + CONTINUOUS SMOOTH-BENDABLE LIMB MESHES!
        _make_skinned_rigid_part(f'{name}_Head',   (0.50, 0.50, 0.50), (0, 0, 1.75),  (0, 0),   (8, 8, 8),  self.mat_base, self.arm, 'head')
        if has_hat:
            _make_skinned_rigid_part(f'{name}_Hat', (0.555, 0.555, 0.555), (0, 0, 1.75), (32, 0), (8, 8, 8), self.mat_ovl, self.arm, 'head')
        _make_skinned_rigid_part(f'{name}_Torso',  (0.50, 0.25, 0.75), (0, 0, 1.125), (16, 16), (8, 12, 4), self.mat_base, self.arm, 'torso')
        _make_skinned_rigid_part(f'{name}_Jacket', (0.535, 0.285, 0.785), (0, 0, 1.125), (16, 32), (8, 12, 4), self.mat_ovl, self.arm, 'torso')

        # Continuous Smooth-Bending Arms (z: 1.50 down to 0.75 -> centered around elbow at 1.125? Keep shoulder 1.4375 -> wrist 0.6875, mid=1.0625!)
        ax, aw, au = (0.34375, 0.1875, 3) if slim else (0.375, 0.25, 4)
        _make_smooth_bend_limb(f'{name}_ArmR', (-ax, 0.0), 1.4375, 0.6875, aw, 0.25, (40, 16), (au, 12, 4), self.mat_base, self.arm, 'arm_r_up', 'arm_r_low')
        _make_smooth_bend_limb(f'{name}_ArmL', ( ax, 0.0), 1.4375, 0.6875, aw, 0.25, (32, 48), (au, 12, 4), self.mat_base, self.arm, 'arm_l_up', 'arm_l_low')
        _make_smooth_bend_limb(f'{name}_SlvR', (-ax, 0.0), 1.4375, 0.6875, aw, 0.25, (40, 32), (au, 12, 4), self.mat_ovl,  self.arm, 'arm_r_up', 'arm_r_low', inflate=0.026)
        _make_smooth_bend_limb(f'{name}_SlvL', ( ax, 0.0), 1.4375, 0.6875, aw, 0.25, (48, 48), (au, 12, 4), self.mat_ovl,  self.arm, 'arm_l_up', 'arm_l_low', inflate=0.026)

        # Continuous Smooth-Bending Legs (z: 0.75 down to 0.00, knee at 0.375!)
        _make_smooth_bend_limb(f'{name}_LegR', (-0.125, 0.0), 0.75, 0.00, 0.25, 0.25, (0, 16),  (4, 12, 4), self.mat_base, self.arm, 'leg_r_up', 'leg_r_low')
        _make_smooth_bend_limb(f'{name}_LegL', ( 0.125, 0.0), 0.75, 0.00, 0.25, 0.25, (16, 48), (4, 12, 4), self.mat_base, self.arm, 'leg_l_up', 'leg_l_low')
        _make_smooth_bend_limb(f'{name}_PntR', (-0.125, 0.0), 0.75, 0.00, 0.25, 0.25, (0, 32),  (4, 12, 4), self.mat_ovl,  self.arm, 'leg_r_up', 'leg_r_low', inflate=0.024)
        _make_smooth_bend_limb(f'{name}_PntL', ( 0.125, 0.0), 0.75, 0.00, 0.25, 0.25, (0, 48),  (4, 12, 4), self.mat_ovl,  self.arm, 'leg_l_up', 'leg_l_low', inflate=0.024)

        # 5. Build 3D Extras (Sleek Wolf Warden hood/snout/claws, Sister hair/cap, Mikey shell, JJ hoodie)
        self._build_extras(extras or [])
        self._apply_flat_fill_to_extras()

        # 6. Build 3D Cartoon Face Rig
        self.face = CartoonFaceRig(name, self.arm, 'head', mats, style=style, scale=scale) if cartoon_face else None
        if head_scale != 1.0:
            self.arm.pose.bones['head'].scale = (head_scale, head_scale, head_scale)

        # 7. Hand attachment empties (at exact wrist tails of arm_r_low / arm_l_low — follow BOTH FK & IK!)
        self.hand_r = bpy.data.objects.new(f'{name}_HandR', None)
        bpy.context.scene.collection.objects.link(self.hand_r)
        self._attach_world_extra(self.hand_r, 'arm_r_low', (-0.375, -0.06, 0.69))

        self.hand_l = bpy.data.objects.new(f'{name}_HandL', None)
        bpy.context.scene.collection.objects.link(self.hand_l)
        self._attach_world_extra(self.hand_l, 'arm_l_low', (0.375, -0.06, 0.69))

        # Anchor IK influences at frame 1 = 0.0 cleanly
        for key in self.ik_constraints:
            self.set_ik_influence(1, key, 0.0)

    def _apply_flat_fill_to_extras(self):
        """Same even self-lit fill as the skin, applied to solid-color extras (hood, shell, hair, cap, snout)."""
        fill = float(os.environ.get('PAL_CHAR_FILL', '0.30'))
        if fill <= 0.0:
            return
        done = set()
        for o in bpy.data.objects:
            if o.type != 'MESH' or not o.name.startswith(f'{self.name}_'):
                continue
            for mat in o.data.materials:
                if mat is None or mat.name in done or not mat.use_nodes:
                    continue
                done.add(mat.name)
                bsdf = mat.node_tree.nodes.get('Principled BSDF')
                if bsdf is None or 'Emission Color' not in bsdf.inputs:
                    continue
                if bsdf.inputs['Base Color'].is_linked or bsdf.inputs['Emission Strength'].default_value > 0.0:
                    continue
                bsdf.inputs['Emission Color'].default_value = bsdf.inputs['Base Color'].default_value
                bsdf.inputs['Emission Strength'].default_value = fill

    def _attach_world_extra(self, obj, bone_name, world_pos):
        bpy.context.view_layer.update()
        pb = self.arm.pose.bones[bone_name]
        blen = (pb.tail - pb.head).length
        pmat = self.arm.matrix_world @ pb.matrix @ Matrix.Translation((0, blen, 0))
        obj.parent = self.arm
        obj.parent_type = 'BONE'
        obj.parent_bone = bone_name
        obj.matrix_parent_inverse = pmat.inverted()
        obj.location = Vector(world_pos) * self.scale_base
        obj.scale = (self.scale_base, self.scale_base, self.scale_base)

    def _build_extras(self, extras):
        m = self.mats
        if 'sister_hair' in extras:
            hair = m.solid(f'{self.name}_Hair', (0.36, 0.16, 0.10), roughness=0.55)
            pink = m.solid(f'{self.name}_Pink', (1.0, 0.28, 0.64), roughness=0.35, emission=0.35)
            o = make_box(f'{self.name}_BackHair', (0, 0, 0), (0.54, 0.08, 0.68), hair)
            self._attach_world_extra(o, 'torso', (0, 0.165, 1.18))
            for sgn, tag in ((-1, 'R'), (1, 'L')):
                lk = make_box(f'{self.name}_Lock{tag}', (0, 0, 0), (0.11, 0.10, 0.36), hair)
                self._attach_world_extra(lk, 'head', (sgn * 0.23, -0.22, 1.54))
            clip = make_box(f'{self.name}_Clip', (0, 0, 0), (0.13, 0.06, 0.09), pink)
            self._attach_world_extra(clip, 'head', (0.21, -0.27, 1.88))
            bow = make_box(f'{self.name}_Bow', (0, 0, 0), (0.15, 0.06, 0.09), pink)
            self._attach_world_extra(bow, 'torso', (0, -0.155, 1.38))

        if 'police_cap' in extras:
            navy = m.solid(f'{self.name}_CapNavy', (0.12, 0.20, 0.44), roughness=0.42)
            brim = m.solid(f'{self.name}_CapBrim', (0.06, 0.08, 0.12), roughness=0.25)
            gold = m.solid(f'{self.name}_CapGold', (1.0, 0.82, 0.18), roughness=0.22, metallic=0.8)
            pink_band = m.solid(f'{self.name}_CapPink', (1.0, 0.25, 0.62), roughness=0.35, emission=0.4)
            cap = make_box(f'{self.name}_CapTop', (0, 0, 0), (0.58, 0.58, 0.18), navy)
            self._attach_world_extra(cap, 'head', (0, 0.0, 2.06))
            band = make_box(f'{self.name}_CapBand', (0, 0, 0), (0.59, 0.59, 0.05), pink_band if self.style == 'sister' else gold)
            self._attach_world_extra(band, 'head', (0, 0.0, 1.98))
            vb = make_box(f'{self.name}_CapVisor', (0, 0, 0), (0.52, 0.22, 0.05), brim)
            self._attach_world_extra(vb, 'head', (0, -0.34, 1.96))
            bdg = make_box(f'{self.name}_CapBadge', (0, 0, 0), (0.11, 0.05, 0.11), gold)
            self._attach_world_extra(bdg, 'head', (0, -0.30, 2.07))

        if 'villager_nose' in extras:
            nose_m = m.solid(f'{self.name}_Nose', (0.72, 0.48, 0.36), roughness=0.62)
            ns = make_box(f'{self.name}_Nose', (0, 0, 0), (0.13, 0.14, 0.24), nose_m)
            self._attach_world_extra(ns, 'head', (0, -0.30, 1.62))

        if 'turtle_shell' in extras:
            sh_m = m.solid(f'{self.name}_Shell', (0.34, 0.21, 0.08), roughness=0.58)
            sh_rim = m.solid(f'{self.name}_ShellRim', (0.52, 0.38, 0.14), roughness=0.55)
            sb = make_box(f'{self.name}_BackShell', (0, 0, 0), (0.44, 0.10, 0.64), sh_m)
            self._attach_world_extra(sb, 'torso', (0, 0.16, 1.13))
            sr = make_box(f'{self.name}_BackShellRim', (0, 0, 0), (0.48, 0.06, 0.68), sh_rim)
            self._attach_world_extra(sr, 'torso', (0, 0.13, 1.13))

        if 'jj_hoodie' in extras:
            hood_r = m.solid(f'{self.name}_JJHoodRed', (0.86, 0.03, 0.03), roughness=0.50)
            hood_dk = m.solid(f'{self.name}_JJHoodDark', (0.06, 0.01, 0.01), roughness=0.70)
            for sgn, tag in ((-1, 'R'), (1, 'L')):
                hd = make_box(f'{self.name}_HoodSide{tag}', (0, 0, 0), (0.055, 0.34, 0.54), hood_r)
                self._attach_world_extra(hd, 'head', (sgn * 0.285, 0.14, 1.74))
                hi = make_box(f'{self.name}_HoodIn{tag}', (0, 0, 0), (0.020, 0.06, 0.52), hood_dk)
                self._attach_world_extra(hi, 'head', (sgn * 0.262, -0.02, 1.74))
            hb = make_box(f'{self.name}_HoodBack', (0, 0, 0), (0.60, 0.065, 0.54), hood_r)
            self._attach_world_extra(hb, 'head', (0, 0.295, 1.74))

        if 'wolf_warden' in extras:
            # Refined 1-to-1 Ligabka Werewolf Warden: snug layered crimson hood, tapered wolf snout & fierce fangs!
            fur = m.solid(f'{self.name}_WolfFur', (0.58, 0.62, 0.68), roughness=0.62)
            fur_dk = m.solid(f'{self.name}_WolfDark', (0.36, 0.39, 0.44), roughness=0.66)
            hood = m.solid(f'{self.name}_WolfHood', (0.52, 0.02, 0.02), roughness=0.54)
            hood_in = m.solid(f'{self.name}_WolfHoodIn', (0.04, 0.01, 0.01), roughness=0.80)
            jaw_in = m.solid(f'{self.name}_WolfJaw', (0.20, 0.02, 0.03), roughness=0.52)
            fang = m.solid(f'{self.name}_WolfFang', (0.88, 0.84, 0.74), roughness=0.30)
            nose = m.solid(f'{self.name}_WolfNose', (0.03, 0.03, 0.04), roughness=0.25)

            # Snout & open snarling jaw
            for bname, pos, sz, mat, rot in (
                ('SnoutBase', (0, -0.33, 1.69), (0.32, 0.24, 0.17), fur, (0, 0, 0)),
                ('SnoutTip',  (0, -0.47, 1.68), (0.24, 0.22, 0.14), fur, (0, 0, 0)),
                ('Nose',      (0, -0.58, 1.72), (0.13, 0.08, 0.08), nose, (0, 0, 0)),
                ('JawBot',    (0, -0.37, 1.49), (0.24, 0.34, 0.07), fur_dk, (0.26, 0, 0)),
                ('MouthCav',  (0, -0.35, 1.58), (0.22, 0.26, 0.14), jaw_in, (0, 0, 0)),
            ):
                o = make_box(f'{self.name}_{bname}', (0, 0, 0), sz, mat, rot=rot)
                self._attach_world_extra(o, 'head', pos)

            for tx in (-0.095, -0.048, 0.0, 0.048, 0.095):
                t1 = make_box(f'{self.name}_FangU', (0, 0, 0), (0.028, 0.028, 0.095), fang)
                self._attach_world_extra(t1, 'head', (tx, -0.52, 1.59))
                t2 = make_box(f'{self.name}_FangL', (0, 0, 0), (0.026, 0.026, 0.072), fang)
                self._attach_world_extra(t2, 'head', (tx * 0.90, -0.48, 1.52))

            # Sleek, head-hugging tapered crimson hood (NO giant flat red plank box!)
            for sgn in (-1, 1):
                # Fur cheek tufts under hood
                ck = make_box(f'{self.name}_Cheek{sgn}', (0, 0, 0), (0.06, 0.22, 0.20), fur_dk)
                self._attach_world_extra(ck, 'head', (sgn * 0.27, -0.08, 1.62))
                # Snug angled hood sides draping down shoulders
                hs = make_box(f'{self.name}_RedHoodS{sgn}', (0, 0, 0), (0.075, 0.56, 0.56), hood, rot=(0, -sgn * 0.08, 0))
                self._attach_world_extra(hs, 'head', (sgn * 0.295, 0.04, 1.77))
                hi = make_box(f'{self.name}_RedHoodIn{sgn}', (0, 0, 0), (0.025, 0.06, 0.52), hood_in)
                self._attach_world_extra(hi, 'head', (sgn * 0.262, -0.22, 1.76))
                # Peaked wolf ear ridge poking cleanly under hood top!
                er = make_box(f'{self.name}_HoodEar{sgn}', (0, 0, 0), (0.14, 0.18, 0.12), hood, rot=(0, -sgn * 0.22, 0))
                self._attach_world_extra(er, 'head', (sgn * 0.18, 0.06, 2.08))

            h_top = make_box(f'{self.name}_RedHoodT', (0, 0, 0), (0.64, 0.60, 0.09), hood, rot=(-0.12, 0, 0))
            self._attach_world_extra(h_top, 'head', (0, 0.02, 2.04))
            h_top_in = make_box(f'{self.name}_RedHoodTIn', (0, 0, 0), (0.56, 0.08, 0.03), hood_in)
            self._attach_world_extra(h_top_in, 'head', (0, -0.24, 1.98))
            h_bk = make_box(f'{self.name}_RedHoodB', (0, 0, 0), (0.62, 0.08, 0.58), hood)
            self._attach_world_extra(h_bk, 'head', (0, 0.29, 1.77))

            # 4 sharp wolf claws cleanly attached to wrists (follow both FK & IK!)
            for bname, sx in (('arm_r_low', -0.375), ('arm_l_low', 0.375)):
                for cx in (-0.09, -0.03, 0.03, 0.09):
                    cl = make_box(f'{self.name}_Claw', (0, 0, 0), (0.038, 0.17, 0.048), fang)
                    self._attach_world_extra(cl, bname, (sx + cx, -0.16, 0.69))

    # ------------------------------------------------------------------
    # Real IK Control API (World-Space Pinning + Smooth Influence Switch)
    # ------------------------------------------------------------------

    def set_ik_influence(self, frame, key, influence, interp='CONSTANT'):
        """Enables (1.0) or disables (0.0) 2-bone IK for 'foot_r'|'foot_l'|'hand_r'|'hand_l'."""
        c = self.ik_constraints[key]
        c.influence = float(influence)
        low_bn = {'foot_r': 'leg_r_low', 'foot_l': 'leg_l_low', 'hand_r': 'arm_r_low', 'hand_l': 'arm_l_low'}[key]
        dp = f'pose.bones["{low_bn}"].constraints["IK_{key}"].influence'
        self.arm.keyframe_insert(dp, frame=frame)
        apply_key_ease(self.arm, frame, data_path_filter=dp, interp=interp)

    def set_ik_target(self, frame, key, world_loc, interp='QUART', easing='EASE_OUT', back=1.35):
        """Keys world-space IK target empty (foot floor pin or exact hand contact point!)."""
        tgt = self.ik_targets[key]
        tgt.location = world_loc
        tgt.keyframe_insert('location', frame=frame)
        apply_key_ease(tgt, frame, data_path_filter='location', interp=interp, easing=easing, back=back)

    def set_ik_pole_local(self, frame, key, local_loc, interp='LINEAR'):
        pole = self.ik_poles[key]
        pole.location = local_loc
        pole.keyframe_insert('location', frame=frame)
        apply_key_ease(pole, frame, data_path_filter='location', interp=interp)

    # ------------------------------------------------------------------
    # Clean Animation & Pose Helpers (Intuitive Unified Degrees + Real Ease!)
    # ------------------------------------------------------------------

    def set_root(self, frame, loc=None, yaw=None, pitch=0.0, roll=0.0, scale=None,
                 interp='QUART', easing='EASE_OUT', back=1.35):
        """Moves character root in world space (yaw=0 faces -Y, +90 faces +X, 180 faces +Y)."""
        if loc is not None:
            self.arm.location = loc
            self.arm.keyframe_insert('location', frame=frame)
        if yaw is not None:
            self.arm.rotation_euler = (math.radians(pitch), math.radians(roll), math.radians(yaw))
            self.arm.keyframe_insert('rotation_euler', frame=frame)
        if scale is not None:
            s = scale if isinstance(scale, (tuple, list)) else (scale, scale, scale)
            self.arm.scale = (s[0] * self.scale_base, s[1] * self.scale_base, s[2] * self.scale_base)
            self.arm.keyframe_insert('scale', frame=frame)
        for dp in ('location', 'rotation_euler', 'scale'):
            apply_key_ease(self.arm, frame, data_path_filter=dp, interp=interp, easing=easing, back=back, exact=True)

    def bone(self, frame, bname, rx=0.0, ry=0.0, rz=0.0, loc=None,
             interp='QUART', easing='EASE_OUT', back=1.35):
        """Sets bone rotation in unified DEGREES with anatomical safety limits & real F-Curve easing!

          pelvis/torso/head: +rx nods/leans FORWARD (-Y), +ry turns LEFT (+X), +rz tilts sideways.
          arm_*_up/leg_*_up: +rx swings limb FORWARD (-Y), +ry twists, rz<0 raises R outward, rz>0 raises L outward.
          arm_*_low (elbow): +rx bends elbow naturally FORWARD/UP (clamped >= 0 -> NEVER bends backward!).
          leg_*_low (knee):  rx (any sign, magnitude used!) bends knee naturally BACKWARD (NEVER hyperextends!).
        """
        pb = self.arm.pose.bones[bname]
        if bname.startswith(('arm_', 'leg_')):
            if bname.endswith('_low'):
                if bname.startswith('arm_'):
                    # Elbow ALWAYS bends forward/up (-rx around Bone +X)
                    ax = -max(0.0, min(140.0, abs(rx) if rx >= 0 else 0.0))
                    ay, az = -ry, -rz
                else:
                    # Knee ALWAYS bends backward (+rx around Bone +X)
                    ax = max(0.0, min(140.0, abs(rx)))
                    ay, az = 0.0, 0.0
            else:
                # Upper arm/leg: downward bone (+Y = -Z, +Z = +Y)
                ax = -rx
                ay = -ry
                az = -rz
        else:
            # Upward spine bones (pelvis/torso/head): +X=world +X, +Y=world +Z, +Z=world -Y
            ax, ay, az = rx, ry, rz

        pb.rotation_euler = (math.radians(ax), math.radians(ay), math.radians(az))
        pb.keyframe_insert('rotation_euler', frame=frame)
        if loc is not None:
            pb.location = loc
            pb.keyframe_insert('location', frame=frame)
        apply_key_ease(self.arm, frame, data_path_filter=f'pose.bones["{bname}"]', interp=interp, easing=easing, back=back)

    def head_world_pos(self, scene=None, frame=None):
        """Returns exact world 3D center of character's head (for auto-closeup camera framing!)."""
        if scene is not None and frame is not None:
            scene.frame_set(frame)
        bpy.context.view_layer.update()
        pb = self.arm.pose.bones['head']
        mid_local = (pb.head + pb.tail) * 0.5
        return self.arm.matrix_world @ mid_local

    def pose(self, frame, preset, interp='QUART', easing='EASE_OUT', back=1.35):
        """Clean expressive Ligabka/Takuto pose library (verified anatomical angles, ZERO broken elbows!)."""
        p = {
            'pelvis': (0, 0, 0), 'torso': (0, 0, 0), 'head': (0, 0, 0),
            'arm_r_up': (5, 0, -6), 'arm_r_low': (8, 0, 0),
            'arm_l_up': (5, 0, 6),  'arm_l_low': (8, 0, 0),
            'leg_r_up': (0, 0, 0),  'leg_r_low': (0, 0, 0),
            'leg_l_up': (0, 0, 0),  'leg_l_low': (0, 0, 0),
        }
        ploc = (0, 0, 0)

        if preset == 'idle':
            p['arm_r_up'] = (6, 0, -8); p['arm_r_low'] = (10, 0, 0)
            p['arm_l_up'] = (6, 0, 8);  p['arm_l_low'] = (10, 0, 0)
        elif preset == 'scream_arms_out':
            p['torso'] = (-8, 0, 0); p['head'] = (4, 0, 0)
            p['arm_r_up'] = (72, 0, -34); p['arm_r_low'] = (22, 0, 0)
            p['arm_l_up'] = (72, 0, 34);  p['arm_l_low'] = (22, 0, 0)
        elif preset == 'hands_on_head':
            p['torso'] = (-6, 0, 0); p['head'] = (6, 0, -5)
            p['arm_r_up'] = (118, 0, -38); p['arm_r_low'] = (88, 0, 0)
            p['arm_l_up'] = (118, 0, 38);  p['arm_l_low'] = (88, 0, 0)
        elif preset == 'sit_toilet':
            ploc = (0, 0.27 + 0.125 - 0.75, 0)
            p['torso'] = (10, 0, 0); p['head'] = (-6, 0, 0)
            p['arm_r_up'] = (18, 0, -16); p['arm_r_low'] = (18, 0, 0)
            p['arm_l_up'] = (14, 0, 19);  p['arm_l_low'] = (24, 0, 0)
            p['leg_r_up'] = (90, 0, -7);  p['leg_r_low'] = (88, 0, 0)
            p['leg_l_up'] = (88, 0, 9);   p['leg_l_low'] = (92, 0, 0)
        elif preset == 'sit_bed_panic':
            ploc = (0, -0.12, 0)
            p['torso'] = (-5, 0, 0); p['head'] = (3, 0, 0)
            p['arm_r_up'] = (36, 0, -48); p['arm_r_low'] = (24, 0, 0)
            p['arm_l_up'] = (36, 0, 48);  p['arm_l_low'] = (24, 0, 0)
            p['leg_r_up'] = (84, 0, -8);  p['leg_r_low'] = (78, 0, 0)
            p['leg_l_up'] = (84, 0, 8);   p['leg_l_low'] = (78, 0, 0)
        elif preset == 'villain_menace':
            p['torso'] = (14, -10, 0); p['head'] = (-10, 10, -6)
            p['arm_r_up'] = (46, 0, -24); p['arm_r_low'] = (48, 0, 0)
            p['arm_l_up'] = (38, 0, 22);  p['arm_l_low'] = (42, 0, 0)
        elif preset == 'cheer':
            p['torso'] = (-6, 0, 0); p['head'] = (-4, 0, 0)
            p['arm_r_up'] = (144, 0, -28); p['arm_r_low'] = (18, 0, 0)
            p['arm_l_up'] = (144, 0, 28);  p['arm_l_low'] = (18, 0, 0)
        elif preset == 'star_amazed':
            p['torso'] = (-6, 0, 3); p['head'] = (-4, 0, -6)
            p['arm_r_up'] = (64, 0, -44); p['arm_r_low'] = (26, 0, 0)
            p['arm_l_up'] = (64, 0, 44);  p['arm_l_low'] = (26, 0, 0)
        elif preset == 'flung_air':
            p['torso'] = (-32, 0, 12); p['head'] = (-14, 0, -10)
            p['arm_r_up'] = (132, 0, -40); p['arm_r_low'] = (22, 0, 0)
            p['arm_l_up'] = (122, 0, 42);  p['arm_l_low'] = (22, 0, 0)
            p['leg_r_up'] = (42, 0, -14);  p['leg_r_low'] = (48, 0, 0)
            p['leg_l_up'] = (-24, 0, 14);  p['leg_l_low'] = (38, 0, 0)

        for bn, (rx, ry, rz) in p.items():
            self.bone(frame, bn, rx, ry, rz, loc=ploc if bn == 'pelvis' else None, interp=interp, easing=easing, back=back)


# ------------------------------------------------------------------
# Convenience Cast Factory (All 5 Reference Characters)
# ------------------------------------------------------------------

def spawn_jj(mats: MaterialLibrary, name='JJ', prisoner=False, scale=1.0):
    return MinecraftCharacter(
        name, 'jj_prisoner.png' if prisoner else 'jj.png', mats,
        style='jj', clean_mode='jj', has_hat=True, scale=scale,
        extras=[] if prisoner else ['jj_hoodie'],
    )


def spawn_mikey(mats: MaterialLibrary, name='Mikey', prisoner=False, scale=1.0):
    return MinecraftCharacter(
        name, 'mikey_prisoner.png' if prisoner else 'mikey.png', mats,
        style='mikey', clean_mode='mikey', has_hat=False, scale=scale, extras=['turtle_shell'],
    )


def spawn_love_sister(mats: MaterialLibrary, name='LoveSister', police=True, cured=False, scale=1.0):
    skin = 'jj_sister.png' if cured else ('jj_sister_police.png' if police else 'jj_sister_dark.png')
    ex = ['sister_hair'] + (['police_cap'] if police and not cured else [])
    ch = MinecraftCharacter(name, skin, mats, style='sister', clean_mode='none', has_hat=True, scale=scale, extras=ex)
    if not cured:
        ch.face.set_expression(1, eye='hearts', mouth='evil_grin')
    return ch


def spawn_wolf_warden(mats: MaterialLibrary, name='WolfWarden', scale=1.24):
    wf_path = os.path.join(CACHE_SKIN_DIR, 'wolf_warden_skin_v2.png')
    if not os.path.exists(wf_path):
        arr = np.zeros((64, 64, 4), dtype=np.float32)
        fur_hi = np.array([0.56, 0.60, 0.66, 1.0], dtype=np.float32)
        fur_lo = np.array([0.44, 0.48, 0.54, 1.0], dtype=np.float32)
        red = np.array([0.56, 0.03, 0.03, 1.0], dtype=np.float32)
        white = np.array([0.82, 0.85, 0.90, 1.0], dtype=np.float32)
        dark = np.array([0.14, 0.15, 0.18, 1.0], dtype=np.float32)
        for x0, y0, w, h in ((0, 0, 32, 16), (16, 16, 24, 16), (40, 16, 16, 16), (32, 48, 16, 16), (0, 16, 16, 16), (16, 48, 16, 16)):
            for y in range(y0, y0 + h):
                for x in range(x0, x0 + w):
                    arr[y, x] = fur_hi if ((x * 7 + y * 13) % 5) else fur_lo
        arr[20:32, 20:22] = red
        arr[20:32, 26:28] = red
        arr[20:32, 22:26] = white
        arr[20:32, 32:40] = red
        arr[29:32, 40:56] = red
        arr[61:64, 32:48] = red
        arr[29:32, 0:16] = dark
        arr[61:64, 16:32] = dark
        _save_rgba_topdown(arr, wf_path)
    ch = MinecraftCharacter(name, wf_path, mats, style='wolf', clean_mode='none', has_hat=False, scale=scale, extras=['wolf_warden'])
    ch.face.set_expression(1, eye='red_glow', mouth='evil_grin')
    return ch


def spawn_guard(mats: MaterialLibrary, name='Guard', scale=1.05):
    return MinecraftCharacter(
        name, 'guard.png', mats, style='guard', clean_mode='guard',
        has_hat=False, scale=scale, extras=['villager_nose', 'police_cap'],
    )
