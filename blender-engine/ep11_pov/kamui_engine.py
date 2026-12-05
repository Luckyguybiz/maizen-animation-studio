"""Kamui Animation 1-to-1 First-Person POV Engine for Blender 4.5.9 EEVEE Next (60 FPS).

Reproduces every visual & structural pillar of https://www.youtube.com/watch?v=e3RTbJomStQ:
  1. Authentic Vanilla 16x16 Minecraft textures (closest-neighbor crisp pixels, matte Mine-imator roughness,
     biome-tinted lush green grass_block_top & oak_leaves, golden dirt_path_top, cobblestone, oak_planks, water).
  2. Rigid Classic Mine-imator Character Rigs (6-face rectangular limbs, zero noodle bending) with authentic
     flat 64x64 pixel-art skins & pixel facial expression swaps (JJ, Mikey, JJ Sister, TNT Zombie).
  3. First-Person POV Camera Rig (FOV ~68 deg) with animated Left & Right blocky player hands (white sleeve cuffs),
     3D voxel-extruded handheld Minecraft items (Diamond Sword, Golden Apple, Compass), step-bob, head-pans & knockdown.
"""
import math
import os
import bpy
import bmesh
import numpy as np
from mathutils import Vector, Euler

ROOT = r'E:\Манйкрафт Анимации Майзен'
VANILLA_TEX_DIR = os.path.join(ROOT, 'sancho-engine', '.cache', 'blocky', 'textures')
SKINS_DIR = os.path.join(ROOT, 'series', 'skins')
EP11_DIR = os.path.join(ROOT, 'series', 'ep11-pov-isekai')
CACHE_DIR = os.path.join(EP11_DIR, '_tex_cache')
os.makedirs(CACHE_DIR, exist_ok=True)

FPS = 60


def reset_kamui_scene(width=1280, height=720, samples=12):
    """Configures glass-clean 60fps EEVEE Next matching Mine-imator / Kamui Animation crisp daylight & night looks."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE_NEXT'
    scene.render.fps = FPS
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.use_motion_blur = False
    if hasattr(scene.render, 'dither_intensity'):
        scene.render.dither_intensity = 0.0

    ee = scene.eevee
    ee.taa_render_samples = samples
    ee.use_raytracing = False
    if hasattr(ee, 'use_shadows'):
        ee.use_shadows = True
    if hasattr(ee, 'shadow_ray_count'):
        ee.shadow_ray_count = 1
    if hasattr(ee, 'shadow_step_count'):
        ee.shadow_step_count = 1
    if hasattr(ee, 'use_shadow_jitter_viewport'):
        ee.use_shadow_jitter_viewport = False
    if hasattr(ee, 'use_gtao'):
        ee.use_gtao = False

    scene.view_settings.view_transform = 'Standard'
    try:
        scene.view_settings.look = 'Medium High Contrast'
    except Exception:
        scene.view_settings.look = 'None'
    scene.view_settings.exposure = 0.05
    scene.view_settings.gamma = 1.0

    scene.render.image_settings.file_format = 'FFMPEG'
    scene.render.ffmpeg.format = 'MPEG4'
    scene.render.ffmpeg.codec = 'H264'
    scene.render.ffmpeg.constant_rate_factor = 'HIGH'
    scene.render.ffmpeg.ffmpeg_preset = 'GOOD'
    return scene


def _save_rgba_png(arr_u8, out_path):
    """Writes an (H, W, 4) uint8 RGBA array to PNG via Pillow-free pure zlib PNG writer (works inside Blender Python!)."""
    import struct
    import zlib
    h, w, _ = arr_u8.shape
    raw_rows = b''.join(b'\x00' + arr_u8[y].tobytes() for y in range(h))

    def chunk(tag, data):
        return struct.pack('>I', len(data)) + tag + data + struct.pack('>I', zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0)
    png = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', ihdr) + chunk(b'IDAT', zlib.compress(raw_rows, 6)) + chunk(b'IEND', b'')
    with open(out_path, 'wb') as f:
        f.write(png)
    return out_path


def _load_img_rgba_u8(path):
    """Loads any PNG into top-to-bottom (H, W, 4) uint8 array using Blender's native bpy.data.images."""
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size[0], img.size[1]
    px = np.array(img.pixels[:], dtype=np.float32).reshape((h, w, 4))
    bpy.data.images.remove(img)
    # Blender image pixels are bottom-to-top -> flip vertically to standard top-to-bottom
    px = np.flipud(px)
    return np.clip(np.round(px * 255.0), 0, 255).astype(np.uint8)


def _prepare_tinted_grass_and_leaves():
    """Pre-bakes biome-tinted grass_block_top, composite grass_block_side, and lush oak_leaves PNGs."""
    gt_out = os.path.join(CACHE_DIR, 'grass_top_plains.png')
    gs_out = os.path.join(CACHE_DIR, 'grass_side_plains.png')
    ol_out = os.path.join(CACHE_DIR, 'oak_leaves_plains.png')

    if not os.path.exists(gt_out):
        gt = _load_img_rgba_u8(os.path.join(VANILLA_TEX_DIR, 'block', 'grass_block_top.png'))[:16, :16].astype(np.float32)
        tint = np.array([0.47, 0.80, 0.27, 1.0], dtype=np.float32)
        gt_tinted = np.clip(gt * tint, 0, 255).astype(np.uint8)
        _save_rgba_png(gt_tinted, gt_out)

    if not os.path.exists(gs_out):
        base = _load_img_rgba_u8(os.path.join(VANILLA_TEX_DIR, 'block', 'grass_block_side.png'))[:16, :16].astype(np.float32)
        ov = _load_img_rgba_u8(os.path.join(VANILLA_TEX_DIR, 'block', 'grass_block_side_overlay.png'))[:16, :16].astype(np.float32)
        tint = np.array([0.47, 0.80, 0.27], dtype=np.float32)
        alpha = ov[:, :, 3:4] / 255.0
        comp = base.copy()
        comp[:, :, :3] = base[:, :, :3] * (1.0 - alpha) + (ov[:, :, :3] * tint) * alpha
        comp[:, :, 3] = 255.0
        _save_rgba_png(np.clip(comp, 0, 255).astype(np.uint8), gs_out)

    if not os.path.exists(ol_out):
        ol = _load_img_rgba_u8(os.path.join(VANILLA_TEX_DIR, 'block', 'oak_leaves.png'))[:16, :16].astype(np.float32)
        tint = np.array([0.30, 0.66, 0.18, 1.0], dtype=np.float32)
        ol_t = np.clip(ol * tint, 0, 255).astype(np.uint8)
        ol_t[:, :, 3] = 255  # opaque crisp Mine-imator leaf blocks (zero alpha-dither noise!)
        _save_rgba_png(ol_t, ol_out)

    return gt_out, gs_out, ol_out


class VanillaMaterials:
    """Authentic matte Mine-imator 16x16 Vanilla Minecraft material factory."""

    def __init__(self):
        self._mats = {}
        self.gt_path, self.gs_path, self.ol_path = _prepare_tinted_grass_and_leaves()

    def tex_mat(self, key, png_path, roughness=0.92, emission=0.0, alpha_clip=False, alpha_val=1.0):
        mkey = (key, emission, alpha_clip, alpha_val)
        if mkey in self._mats:
            return self._mats[mkey]
        # Crop animated strip textures (like water_still / campfire / nether_portal) cleanly to top 16x16 frame
        cropped = os.path.join(CACHE_DIR, f'crop_{key}.png')
        if not os.path.exists(cropped):
            arr = _load_img_rgba_u8(png_path)
            h, w, _ = arr.shape
            if h > w and w >= 16:
                arr = arr[:w, :w]
            _save_rgba_png(arr, cropped)

        img = bpy.data.images.load(cropped, check_existing=True)
        mat = bpy.data.materials.new(f'VM_{key}')
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new('ShaderNodeOutputMaterial')
        bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
        bsdf.inputs['Roughness'].default_value = roughness
        if 'Specular IOR Level' in bsdf.inputs:
            bsdf.inputs['Specular IOR Level'].default_value = 0.10
        tex = nt.nodes.new('ShaderNodeTexImage')
        tex.image = img
        tex.interpolation = 'Closest'
        nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
        if emission > 0.0:
            if 'Emission Color' in bsdf.inputs:
                nt.links.new(tex.outputs['Color'], bsdf.inputs['Emission Color'])
                bsdf.inputs['Emission Strength'].default_value = emission
        if alpha_clip:
            nt.links.new(tex.outputs['Alpha'], bsdf.inputs['Alpha'])
            mat.surface_render_method = 'BLENDED'
        elif alpha_val < 0.999:
            bsdf.inputs['Alpha'].default_value = alpha_val
            mat.surface_render_method = 'BLENDED'
        nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
        self._mats[mkey] = mat
        return mat

    def block(self, name, roughness=0.92, emission=0.0, alpha_clip=False, alpha_val=1.0):
        if name == 'grass_top':
            return self.tex_mat('grass_top', self.gt_path, roughness=0.94)
        if name == 'grass_side':
            return self.tex_mat('grass_side', self.gs_path, roughness=0.94)
        if name == 'oak_leaves':
            return self.tex_mat('oak_leaves', self.ol_path, roughness=0.92)
        if name == 'water_still':
            wb_out = os.path.join(CACHE_DIR, 'water_still_blue.png')
            if not os.path.exists(wb_out):
                w_arr = _load_img_rgba_u8(os.path.join(VANILLA_TEX_DIR, 'block', 'water_still.png'))[:16, :16].astype(np.float32)
                w_tint = np.clip(w_arr * np.array([0.24, 0.56, 1.05, 1.0], dtype=np.float32), 0, 255).astype(np.uint8)
                w_tint[:, :, 3] = 255
                _save_rgba_png(w_tint, wb_out)
            return self.tex_mat('water_still_blue', wb_out, roughness=roughness, alpha_val=alpha_val)
        p = os.path.join(VANILLA_TEX_DIR, 'block', f'{name}.png')
        return self.tex_mat(name, p, roughness=roughness, emission=emission, alpha_clip=alpha_clip, alpha_val=alpha_val)

    def solid(self, name, rgba, roughness=0.85, emission=0.0):
        mkey = ('solid', name, rgba, emission)
        if mkey in self._mats:
            return self._mats[mkey]
        mat = bpy.data.materials.new(f'VS_{name}')
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get('Principled BSDF')
        bsdf.inputs['Base Color'].default_value = (rgba[0], rgba[1], rgba[2], 1.0)
        bsdf.inputs['Roughness'].default_value = roughness
        if 'Specular IOR Level' in bsdf.inputs:
            bsdf.inputs['Specular IOR Level'].default_value = 0.12
        if emission > 0.0 and 'Emission Color' in bsdf.inputs:
            bsdf.inputs['Emission Color'].default_value = (rgba[0], rgba[1], rgba[2], 1.0)
            bsdf.inputs['Emission Strength'].default_value = emission
        if len(rgba) > 3 and rgba[3] < 0.999:
            bsdf.inputs['Alpha'].default_value = rgba[3]
            mat.surface_render_method = 'BLENDED'
        self._mats[mkey] = mat
        return mat


def make_tiled_box(name, x0, y0, z0, x1, y1, z1, mat_top, mat_side=None, mat_bot=None, parent=None):
    """Creates a crisp world-aligned UV-tiled rectangular box (1 UV repeat per 1.0m Minecraft block!)."""
    if mat_side is None:
        mat_side = mat_top
    if mat_bot is None:
        mat_bot = mat_side

    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    sx, sy, sz = (x1 - x0), (y1 - y0), (z1 - z0)
    cx, cy, cz = (x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5
    for v in bm.verts:
        v.co.x *= sx
        v.co.y *= sy
        v.co.z *= sz

    mats_list = []
    mat_idx_map = {}
    for m in (mat_top, mat_side, mat_bot):
        if m.name not in mat_idx_map:
            mat_idx_map[m.name] = len(mats_list)
            mats_list.append(m)

    uv_layer = bm.loops.layers.uv.new('UVMap')
    for f in bm.faces:
        n = f.normal
        if n.z > 0.8:
            f.material_index = mat_idx_map[mat_top.name]
            for lp in f.loops:
                lp[uv_layer].uv = (lp.vert.co.x + sx * 0.5, lp.vert.co.y + sy * 0.5)
        elif n.z < -0.8:
            f.material_index = mat_idx_map[mat_bot.name]
            for lp in f.loops:
                lp[uv_layer].uv = (lp.vert.co.x + sx * 0.5, lp.vert.co.y + sy * 0.5)
        elif abs(n.y) > 0.8:
            f.material_index = mat_idx_map[mat_side.name]
            for lp in f.loops:
                lp[uv_layer].uv = (lp.vert.co.x + sx * 0.5, lp.vert.co.z + sz * 0.5)
        else:
            f.material_index = mat_idx_map[mat_side.name]
            for lp in f.loops:
                lp[uv_layer].uv = (lp.vert.co.y + sy * 0.5, lp.vert.co.z + sz * 0.5)

    bm.to_mesh(mesh)
    bm.free()
    for m in mats_list:
        mesh.materials.append(m)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = (cx, cy, cz)
    if parent is not None:
        obj.parent = parent
    bpy.context.scene.collection.objects.link(obj)
    return obj


def make_voxel_item(name, item_png_name, pixel_size=0.042, depth=0.048, emission=0.0, parent=None):
    """Extrudes an official 16x16 Minecraft item PNG into a 3D UV-textured voxel prop (works in BOTH EEVEE & Workbench!)."""
    p = os.path.join(VANILLA_TEX_DIR, 'item', f'{item_png_name}.png')
    cropped = os.path.join(CACHE_DIR, f'item16_{item_png_name}.png')
    arr = _load_img_rgba_u8(p)[:16, :16]
    if not os.path.exists(cropped):
        _save_rgba_png(arr, cropped)
    h, w, _ = arr.shape

    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new('UVMap')

    for py in range(h):
        for px in range(w):
            if arr[py, px, 3] < 40:
                continue
            x0 = (px - w * 0.5) * pixel_size
            z0 = ((h - 1 - py) - h * 0.5) * pixel_size
            res = bmesh.ops.create_cube(bm, size=1.0)
            for v in res['verts']:
                v.co.x = x0 + (v.co.x + 0.5) * pixel_size
                v.co.y = v.co.y * depth
                v.co.z = z0 + (v.co.z + 0.5) * pixel_size
            u_c = (px + 0.5) / float(w)
            v_c = 1.0 - (py + 0.5) / float(h)
            for f in bm.faces[-6:]:
                for lp in f.loops:
                    lp[uv_layer].uv = (u_c, v_c)

    bm.to_mesh(mesh)
    bm.free()

    img = bpy.data.images.load(cropped, check_existing=True)
    mat = bpy.data.materials.new(f'VItem_{name}')
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.inputs['Roughness'].default_value = 0.65
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = img
    tex.interpolation = 'Closest'
    nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    if emission > 0.0 and 'Emission Color' in bsdf.inputs:
        nt.links.new(tex.outputs['Color'], bsdf.inputs['Emission Color'])
        bsdf.inputs['Emission Strength'].default_value = emission
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    mesh.materials.append(mat)

    obj = bpy.data.objects.new(name, mesh)
    if parent is not None:
        obj.parent = parent
    bpy.context.scene.collection.objects.link(obj)
    return obj


# ----------------------------------------------------------------------
# Authentic Classic Mine-imator Rigid 64x64 Skin Character Rigs
# ----------------------------------------------------------------------
def _make_zombie_skin():
    """Generates a pixel-exact 64x64 Vanilla Minecraft Zombie skin PNG."""
    out = os.path.join(CACHE_DIR, 'zombie_vanilla_64.png')
    if os.path.exists(out):
        return out
    img = np.zeros((64, 64, 4), dtype=np.uint8)
    rng = np.random.default_rng(42)

    def fill_rect(x, y, w, h, rgb, jitter=10):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                d = int(rng.integers(-jitter, jitter + 1)) if jitter else 0
                img[yy, xx] = [
                    np.clip(rgb[0] + d, 0, 255),
                    np.clip(rgb[1] + d, 0, 255),
                    np.clip(rgb[2] + d, 0, 255),
                    255,
                ]

    z_green = (76, 118, 60)
    z_dark = (52, 86, 40)
    cyan_shirt = (0, 158, 158)
    indigo_pants = (58, 46, 126)
    shoes = (82, 82, 86)

    # Head (0,0..32,16)
    fill_rect(0, 0, 32, 16, z_green, 9)
    # Zombie face at (8,8..16,16): dark eyes + nose + grim mouth
    fill_rect(9, 11, 2, 1, (22, 34, 18), 0)
    fill_rect(13, 11, 2, 1, (22, 34, 18), 0)
    fill_rect(11, 12, 2, 1, z_dark, 0)
    fill_rect(10, 14, 4, 1, (32, 48, 26), 0)

    # Torso (16,16..40,32) -> cyan shirt
    fill_rect(16, 16, 24, 16, cyan_shirt, 8)
    # Right & Left Legs (0,16..16,32 & 16,48..32,64) -> indigo pants + gray shoes
    for lx, ly in ((0, 16), (16, 48)):
        fill_rect(lx, ly, 16, 14, indigo_pants, 7)
        fill_rect(lx, ly + 14, 16, 2, shoes, 3)
    # Right & Left Arms (40,16..56,32 & 32,48..48,64) -> cyan sleeve top + green zombie arms
    for ax, ay in ((40, 16), (32, 48)):
        fill_rect(ax, ay, 16, 8, cyan_shirt, 6)
        fill_rect(ax, ay + 8, 16, 8, z_green, 8)

    _save_rgba_png(img, out)
    return out


def _make_player_pov_skin():
    """Generates a clean 64x64 POV Player skin with crisp white sleeves (matching Kamui ref #05/#12/#16!)."""
    out = os.path.join(CACHE_DIR, 'pov_player_64.png')
    # Always write deterministic crisp white-sleeved POV skin
    img = np.zeros((64, 64, 4), dtype=np.uint8)
    # Right & Left Arms (40,16..56,32 & 32,48..48,64): crisp white Mine-imator POV arms with subtle cuff shading
    for ax, ay in ((40, 16), (32, 48)):
        img[ay:ay + 14, ax:ax + 16] = [245, 247, 252, 255]
        img[ay + 13:ay + 14, ax:ax + 16] = [218, 224, 234, 255]
        img[ay + 14:ay + 16, ax:ax + 16] = [242, 244, 250, 255]
    # Legs (dark denim/charcoal + white cuffs for knockdown shot #17!)
    for lx, ly in ((0, 16), (16, 48)):
        img[ly:ly + 14, lx:lx + 16] = [56, 88, 156, 255]
        img[ly + 14:ly + 16, lx:lx + 16] = [240, 242, 248, 255]
    img[16:32, 16:40] = [245, 247, 252, 255]
    _save_rgba_png(img, out)
    return out


def _skin_mat(name, skin_png, alpha_clip=False):
    img = bpy.data.images.load(skin_png, check_existing=True)
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.inputs['Roughness'].default_value = 0.85
    if 'Specular IOR Level' in bsdf.inputs:
        bsdf.inputs['Specular IOR Level'].default_value = 0.10
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = img
    tex.interpolation = 'Closest'
    tex.extension = 'CLIP'
    nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    if alpha_clip:
        nt.links.new(tex.outputs['Alpha'], bsdf.inputs['Alpha'])
        mat.surface_render_method = 'BLENDED'
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    return mat


def _make_mc_skin_box(name, size_xyz, pivot_offset_xyz, uv_box_origin, box_px_dims, mat, tex_size=64, parent=None):
    """Creates a rigid 6-face Minecraft body part mapped pixel-accurately to standard 64x64 Minecraft skin UVs.

    box_px_dims = (w_px, d_px, h_px), uv_box_origin = (u0, v0) top-left of standard Minecraft cuboid unfold.
    Front of character faces -Y in local space!
    """
    sx, sy, sz = size_xyz
    ox, oy, oz = pivot_offset_xyz
    u0, v0 = uv_box_origin
    wp, dp, hp = box_px_dims

    # Minecraft standard cuboid UV rects (x_px, y_px_from_top, w_px, h_px):
    rects = {
        'top':    (u0 + dp,            v0,      wp, dp),
        'bottom': (u0 + dp + wp,       v0,      wp, dp),
        'right':  (u0,                 v0 + dp, dp, hp),   # character's right (-X)
        'front':  (u0 + dp,            v0 + dp, wp, hp),   # character's front (-Y)
        'left':   (u0 + dp + wp,       v0 + dp, dp, hp),   # character's left (+X)
        'back':   (u0 + dp + wp + dp,  v0 + dp, wp, hp),   # character's back (+Y)
    }

    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x = v.co.x * sx + ox
        v.co.y = v.co.y * sy + oy
        v.co.z = v.co.z * sz + oz

    uv_layer = bm.loops.layers.uv.new('UVMap')

    def set_face_uv(face, rx, ry, rw, rh, u_axis, v_axis, flip_u=False):
        u_min = (rx + 0.02) / tex_size
        u_max = (rx + rw - 0.02) / tex_size
        v_top = 1.0 - (ry + 0.02) / tex_size
        v_bot = 1.0 - (ry + rh - 0.02) / tex_size
        if flip_u:
            u_min, u_max = u_max, u_min
        cs = [u_axis(lp.vert.co) for lp in face.loops]
        zs = [v_axis(lp.vert.co) for lp in face.loops]
        c0, c1 = min(cs), max(cs)
        z0, z1 = min(zs), max(zs)
        for lp in face.loops:
            tu = (u_axis(lp.vert.co) - c0) / max(1e-6, c1 - c0)
            tv = (v_axis(lp.vert.co) - z0) / max(1e-6, z1 - z0)
            lp[uv_layer].uv = (u_min + tu * (u_max - u_min), v_bot + tv * (v_top - v_bot))

    for f in bm.faces:
        n = f.normal
        if n.y < -0.8:    # front (-Y): left-to-right from viewer = -X to +X
            set_face_uv(f, *rects['front'], lambda c: c.x, lambda c: c.z)
        elif n.y > 0.8:   # back (+Y)
            set_face_uv(f, *rects['back'], lambda c: -c.x, lambda c: c.z)
        elif n.x < -0.8:  # right side (-X)
            set_face_uv(f, *rects['right'], lambda c: -c.y, lambda c: c.z)
        elif n.x > 0.8:   # left side (+X)
            set_face_uv(f, *rects['left'], lambda c: c.y, lambda c: c.z)
        elif n.z > 0.8:   # top (+Z)
            set_face_uv(f, *rects['top'], lambda c: c.x, lambda c: c.y)
        else:             # bottom (-Z)
            set_face_uv(f, *rects['bottom'], lambda c: c.x, lambda c: -c.y)

    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    if parent is not None:
        obj.parent = parent
    bpy.context.scene.collection.objects.link(obj)
    return obj


class KamuiActor:
    """Classic Mine-imator Rigid Minecraft Character (flat pixel face, crisp shoulder/hip/neck pivots, zero joint cracks!)."""

    def __init__(self, name, skin_path, slim=False):
        self.name = name
        # Normalize 64x32 legacy skins cleanly to 64x64 if needed
        arr = _load_img_rgba_u8(skin_path)
        if arr.shape[0] == 32 and arr.shape[1] == 64:
            full = np.zeros((64, 64, 4), dtype=np.uint8)
            full[:32, :64] = arr
            full[48:64, 16:32] = arr[16:32, 0:16]   # copy right leg -> left leg
            full[48:64, 32:48] = arr[16:32, 40:56]  # copy right arm -> left arm
            skin_path = os.path.join(CACHE_DIR, f'norm64_{name}.png')
            _save_rgba_png(full, skin_path)
        else:
            # Force main body zones fully opaque so 1px skin alpha bugs never cause holes
            fixed = arr.copy()
            fixed[0:16, 0:32, 3] = 255
            fixed[16:32, 0:56, 3] = 255
            fixed[48:64, 16:48, 3] = 255
            # Ensure blank-face rig skins (like jj_sister.png) get authentic 2x2 Maizen cyan-sparkle eyes!
            face_eyes = fixed[12:14, 9:15, :3]
            if np.std(face_eyes.astype(np.float32), axis=(0, 1)).max() < 5.0:
                fixed[12, 9]  = [232, 234, 255, 255]
                fixed[12, 10] = [88, 198, 245, 255]
                fixed[13, 9]  = [255, 255, 255, 255]
                fixed[13, 10] = [72, 185, 240, 255]
                fixed[12, 13] = [88, 198, 245, 255]
                fixed[12, 14] = [232, 234, 255, 255]
                fixed[13, 13] = [72, 185, 240, 255]
                fixed[13, 14] = [255, 255, 255, 255]
                fixed[14, 9]  = [255, 166, 152, 255]
                fixed[14, 14] = [255, 166, 152, 255]
            skin_path = os.path.join(CACHE_DIR, f'opaque64_{name}.png')
            _save_rgba_png(fixed, skin_path)

        self.mat_body = _skin_mat(f'{name}_Body', skin_path, alpha_clip=False)
        self.mat_hat = _skin_mat(f'{name}_Hat', skin_path, alpha_clip=True)

        self.root = bpy.data.objects.new(f'{name}_Root', None)
        bpy.context.scene.collection.objects.link(self.root)

        self.body_piv = bpy.data.objects.new(f'{name}_BodyPiv', None)
        self.body_piv.location = (0, 0, 0.72)
        self.body_piv.parent = self.root
        bpy.context.scene.collection.objects.link(self.body_piv)

        # Torso (8x4x12 px -> 0.48 x 0.24 x 0.72m)
        self.torso = _make_mc_skin_box(f'{name}_Torso', (0.48, 0.24, 0.72), (0, 0, 0.36), (16, 16), (8, 4, 12), self.mat_body, parent=self.body_piv)
        _make_mc_skin_box(f'{name}_Jacket', (0.51, 0.27, 0.74), (0, 0, 0.36), (16, 32), (8, 4, 12), self.mat_hat, parent=self.body_piv)

        # Head + Hat 2nd layer (8x8x8 px -> 0.48 x 0.48 x 0.48m, pivot at neck z=0.72 above hip)
        self.head = _make_mc_skin_box(f'{name}_Head', (0.48, 0.48, 0.48), (0, 0, 0.24), (0, 0), (8, 8, 8), self.mat_body, parent=self.body_piv)
        self.head.location = (0, 0, 0.72)
        _make_mc_skin_box(f'{name}_Hat', (0.525, 0.525, 0.525), (0, 0, 0.24), (32, 0), (8, 8, 8), self.mat_hat, parent=self.head)

        # Arms (4x4x12 or 3x4x12 slim)
        aw_px = 3 if slim else 4
        aw_m = 0.18 if slim else 0.24
        ax_off = 0.24 + aw_m * 0.5
        self.arm_r = _make_mc_skin_box(f'{name}_ArmR', (aw_m, 0.24, 0.72), (0, 0, -0.30), (40, 16), (aw_px, 4, 12), self.mat_body, parent=self.body_piv)
        self.arm_r.location = (-ax_off, 0, 0.66)
        _make_mc_skin_box(f'{name}_SleeveR', (aw_m + 0.025, 0.265, 0.74), (0, 0, -0.30), (40, 32), (aw_px, 4, 12), self.mat_hat, parent=self.arm_r)

        self.arm_l = _make_mc_skin_box(f'{name}_ArmL', (aw_m, 0.24, 0.72), (0, 0, -0.30), (32, 48), (aw_px, 4, 12), self.mat_body, parent=self.body_piv)
        self.arm_l.location = (ax_off, 0, 0.66)
        _make_mc_skin_box(f'{name}_SleeveL', (aw_m + 0.025, 0.265, 0.74), (0, 0, -0.30), (48, 48), (aw_px, 4, 12), self.mat_hat, parent=self.arm_l)

        # Legs (4x4x12 -> 0.24 x 0.24 x 0.72m, pivot at hip z=0.72)
        self.leg_r = _make_mc_skin_box(f'{name}_LegR', (0.24, 0.24, 0.72), (0, 0, -0.36), (0, 16), (4, 4, 12), self.mat_body, parent=self.root)
        self.leg_r.location = (-0.12, 0, 0.72)
        self.leg_l = _make_mc_skin_box(f'{name}_LegL', (0.24, 0.24, 0.72), (0, 0, -0.36), (16, 48), (4, 4, 12), self.mat_body, parent=self.root)
        self.leg_l.location = (0.12, 0, 0.72)

    def place(self, frame, loc, yaw_deg=0.0, hold_prev=True):
        if hold_prev and frame > 1 and self.root.animation_data and self.root.animation_data.action:
            self.root.keyframe_insert('location', frame=frame - 1)
            self.root.keyframe_insert('rotation_euler', frame=frame - 1)
        self.root.location = loc
        self.root.rotation_euler = (0.0, 0.0, math.radians(yaw_deg))
        self.root.keyframe_insert('location', frame=frame)
        self.root.keyframe_insert('rotation_euler', frame=frame)

    def pose(self, frame, head=(0, 0, 0), body=(0, 0, 0), arm_r=(0, 0, 0), arm_l=(0, 0, 0), leg_r=(0, 0, 0), leg_l=(0, 0, 0), dz=0.0):
        self.body_piv.location = (0, 0, 0.72 + dz)
        self.body_piv.rotation_euler = tuple(math.radians(a) for a in body)
        self.head.rotation_euler = tuple(math.radians(a) for a in head)
        self.arm_r.rotation_euler = tuple(math.radians(a) for a in arm_r)
        self.arm_l.rotation_euler = tuple(math.radians(a) for a in arm_l)
        self.leg_r.rotation_euler = tuple(math.radians(a) for a in leg_r)
        self.leg_l.rotation_euler = tuple(math.radians(a) for a in leg_l)
        self.body_piv.keyframe_insert('location', frame=frame)
        for obj in (self.body_piv, self.head, self.arm_r, self.arm_l, self.leg_r, self.leg_l):
            obj.keyframe_insert('rotation_euler', frame=frame)

    def walk(self, f0, f1, p0, p1, run=False):
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        # Front is -Y, so yaw_deg for direction (dx, dy): atan2(dx, -dy)
        yaw = math.degrees(math.atan2(dx, -dy)) if (abs(dx) + abs(dy)) > 1e-4 else 0.0
        self.place(f0, p0, yaw_deg=yaw)
        self.place(f1, p1, yaw_deg=yaw, hold_prev=False)
        step_f = 10 if run else 15
        amp = 52 if run else 34
        lean = -10 if run else -3
        k = 0
        for fr in range(f0, f1, step_f):
            sgn = 1 if (k % 2 == 0) else -1
            self.pose(
                fr,
                head=(4, 0, sgn * 2),
                body=(lean, 0, 0),
                arm_r=(sgn * amp, 0, -4),
                arm_l=(-sgn * amp, 0, 4),
                leg_r=(-sgn * amp, 0, 0),
                leg_l=(sgn * amp, 0, 0),
                dz=0.04 if run else 0.02,
            )
            mid = min(f1, fr + step_f // 2)
            if mid < f1:
                self.pose(mid, body=(lean, 0, 0), dz=0.0)
            k += 1
        self.pose(f1)


class FirstPersonPOV:
    """First-Person POV Camera + Animated Blocky Player Hands + Handheld 3D Voxel Items (1-to-1 Kamui Animation style!)."""

    def __init__(self, scene):
        self.scene = scene
        cam_data = bpy.data.cameras.new('KamuiPOVCam')
        cam_data.sensor_fit = 'HORIZONTAL'
        cam_data.sensor_width = 36.0
        cam_data.lens = 18.0 / math.tan(0.5 * math.radians(68.0))
        cam_data.clip_start = 0.05
        cam_data.clip_end = 180.0
        self.cam = bpy.data.objects.new('KamuiPOVCam', cam_data)
        scene.collection.objects.link(self.cam)
        scene.camera = self.cam

        pov_skin = _make_player_pov_skin()
        mat_pov = _skin_mat('POVHandMat', pov_skin, alpha_clip=False)

        # Left & Right First-Person Blocky Arms parented directly to the POV Camera!
        # Camera looks along -Z, +X is screen-right, +Y is screen-up.
        # Proportioned cleanly so hands sit in bottom corners without crowding characters (exact ref #12/#16!)
        self.hand_r = _make_mc_skin_box('POV_HandR', (0.16, 0.16, 0.58), (0, 0, -0.29), (40, 16), (4, 4, 12), mat_pov, parent=self.cam)
        self.hand_l = _make_mc_skin_box('POV_HandL', (0.16, 0.16, 0.58), (0, 0, -0.29), (32, 48), (4, 4, 12), mat_pov, parent=self.cam)

        # First-person lower torso/legs visible ONLY when knocked flat on back (exact ref #17!)
        self.body_down = bpy.data.objects.new('POV_KnockdownLegs', None)
        self.body_down.parent = self.cam
        scene.collection.objects.link(self.body_down)
        _make_mc_skin_box('POV_LegR', (0.22, 0.22, 0.68), (-0.13, -0.42, -0.85), (0, 16), (4, 4, 12), mat_pov, parent=self.body_down)
        _make_mc_skin_box('POV_LegL', (0.22, 0.22, 0.68), (0.13, -0.42, -0.85), (16, 48), (4, 4, 12), mat_pov, parent=self.body_down)

        # Held 3D Voxel Items parented to right/left POV hands (hand tip is around z = -0.52)
        self.sword = make_voxel_item('POV_DiamondSword', 'diamond_sword', pixel_size=0.025, depth=0.032, emission=0.35, parent=self.hand_r)
        self.sword.location = (-0.02, 0.14, -0.50)
        self.sword.rotation_euler = (math.radians(18), math.radians(-18), math.radians(38))

        self.compass = make_voxel_item('POV_Compass', 'compass_00', pixel_size=0.020, depth=0.028, emission=0.22, parent=self.hand_l)
        self.compass.location = (0.04, 0.10, -0.50)
        self.compass.rotation_euler = (math.radians(72), math.radians(-12), 0.0)

        self.shots = []
        self.sfx_events = []
        self.bubbles = []   # list of (t0, t1, text, screen_xy)
        self.hud_state = [] # list of (t0, t1, visible, slot_item, hearts, caption)
        self.cur_frame = 1

        self.set_hands(1, mode='hidden')
        self._set_vis(self.sword, 1, False)
        self._set_vis(self.compass, 1, False)
        self._set_vis_tree(self.body_down, 1, False)

    def _set_vis(self, obj, frame, vis):
        if frame > 1:
            obj.keyframe_insert('hide_render', frame=frame - 1)
        obj.hide_render = not vis
        obj.hide_viewport = not vis
        obj.keyframe_insert('hide_render', frame=frame)

    def _set_vis_tree(self, root, frame, vis):
        self._set_vis(root, frame, vis)
        for ch in root.children_recursive:
            self._set_vis(ch, frame, vis)

    def set_hands(self, frame, mode='hidden'):
        """Modes: 'hidden', 'both_idle', 'inspect', 'brace_fall', 'sword_ready', 'compass_wave'."""
        if frame > 1:
            for h in (self.hand_r, self.hand_l):
                h.keyframe_insert('location', frame=frame - 1)
                h.keyframe_insert('rotation_euler', frame=frame - 1)

        if mode == 'hidden':
            self.hand_r.location = (0.65, -0.95, 0.25)
            self.hand_l.location = (-0.65, -0.95, 0.25)
            self.hand_r.rotation_euler = (0, 0, 0)
            self.hand_l.rotation_euler = (0, 0, 0)
        elif mode == 'both_idle':
            self.hand_r.location = (0.48, -0.44, -0.32)
            self.hand_r.rotation_euler = (math.radians(10), math.radians(14), math.radians(-8))
            self.hand_l.location = (-0.48, -0.44, -0.32)
            self.hand_l.rotation_euler = (math.radians(10), math.radians(-14), math.radians(8))
        elif mode == 'inspect':
            # Exact ref #12 (0:22.8) & #16 (0:30.8): both blocky white arms clearly in lower-left/right corners!
            self.hand_r.location = (0.44, -0.38, -0.30)
            self.hand_r.rotation_euler = (math.radians(14), math.radians(16), math.radians(-10))
            self.hand_l.location = (-0.44, -0.38, -0.30)
            self.hand_l.rotation_euler = (math.radians(14), math.radians(-16), math.radians(10))
        elif mode == 'brace_fall':
            self.hand_r.location = (0.44, -0.36, -0.30)
            self.hand_r.rotation_euler = (math.radians(18), math.radians(18), math.radians(-10))
            self.hand_l.location = (-0.44, -0.36, -0.30)
            self.hand_l.rotation_euler = (math.radians(18), math.radians(-18), math.radians(10))
        elif mode == 'sword_ready':
            # Exact ref #04 (0:06.8): 1st-person right hand holding sword on right side!
            self.hand_r.location = (0.44, -0.40, -0.28)
            self.hand_r.rotation_euler = (math.radians(14), math.radians(12), math.radians(-6))
            self.hand_l.location = (-0.65, -0.95, 0.25)
            self.hand_l.rotation_euler = (0, 0, 0)
        elif mode == 'sword_swing':
            # Exact ref #05 (0:08.8): slash inward across lower-right toward explosion!
            self.hand_r.location = (0.34, -0.36, -0.30)
            self.hand_r.rotation_euler = (math.radians(8), math.radians(36), math.radians(24))
            self.hand_l.location = (-0.65, -0.95, 0.25)
            self.hand_l.rotation_euler = (0, 0, 0)
        elif mode == 'compass_wave':
            # Exact ref Overview #06-#07: left hand holds quest compass in lower-left, right hand waves in lower-right!
            self.hand_l.location = (-0.40, -0.38, -0.30)
            self.hand_l.rotation_euler = (math.radians(18), math.radians(-16), math.radians(8))
            self.hand_r.location = (0.44, -0.34, -0.30)
            self.hand_r.rotation_euler = (math.radians(22), math.radians(14), math.radians(-16))

        for h in (self.hand_r, self.hand_l):
            h.keyframe_insert('location', frame=frame)
            h.keyframe_insert('rotation_euler', frame=frame)

    def key_cam(self, frame, eye, look, roll_deg=0.0, fov_deg=68.0, hold_prev=False):
        if hold_prev and frame > 1 and self.cam.animation_data and self.cam.animation_data.action:
            self.cam.keyframe_insert('location', frame=frame - 1)
            self.cam.keyframe_insert('rotation_euler', frame=frame - 1)
            if self.cam.data.animation_data and self.cam.data.animation_data.action:
                self.cam.data.keyframe_insert('lens', frame=frame - 1)
        ev = Vector(eye)
        lv = Vector(look)
        self.cam.location = ev
        q = (lv - ev).to_track_quat('-Z', 'Y')
        eul = q.to_euler()
        if abs(roll_deg) > 1e-4:
            eul.rotate_axis('Z', math.radians(roll_deg))
        # Ensure continuous Euler interpolation without 360-deg wrap flips!
        if self.cam.animation_data and self.cam.animation_data.action:
            prev = self.cam.rotation_euler
            eul = Euler((
                prev.x + ((eul.x - prev.x + math.pi) % (2 * math.pi) - math.pi),
                prev.y + ((eul.y - prev.y + math.pi) % (2 * math.pi) - math.pi),
                prev.z + ((eul.z - prev.z + math.pi) % (2 * math.pi) - math.pi),
            ), 'XYZ')
        self.cam.rotation_euler = eul
        self.cam.data.lens = 18.0 / math.tan(0.5 * math.radians(fov_deg))
        self.cam.keyframe_insert('location', frame=frame)
        self.cam.keyframe_insert('rotation_euler', frame=frame)
        self.cam.data.keyframe_insert('lens', frame=frame)

    def add_shot(self, dur_sec, hud=True, item=None, hearts=10, caption=None):
        n = max(6, int(round(dur_sec * FPS)))
        f0 = self.cur_frame
        f1 = f0 + n - 1
        t0 = (f0 - 1) / float(FPS)
        t1 = f1 / float(FPS)
        self.shots.append({'idx': len(self.shots) + 1, 'f0': f0, 'f1': f1, 'dur': round(dur_sec, 3)})
        self.hud_state.append({'t0': round(t0, 3), 't1': round(t1, 3), 'hud': hud, 'item': item, 'hearts': hearts, 'caption': caption})
        self.cur_frame = f1 + 1
        return f0, f1

    def sfx(self, frame, name, gain_db=0.0):
        self.sfx_events.append((round((frame - 1) / float(FPS), 3), name, gain_db))

    def bubble(self, f0, f1, text, screen_xy=(0.50, 0.24)):
        self.bubbles.append({
            't0': round((f0 - 1) / float(FPS), 3),
            't1': round(f1 / float(FPS), 3),
            'text': text,
            'xy': list(screen_xy),
        })
