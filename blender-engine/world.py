"""Fast batched Minecraft voxel worlds & animated 3D props (doors, levers, buttons, lava curtains, cakes, lasers, 3D text)."""
import math
import bpy
import bmesh
from mathutils import Vector, Euler

from .render_setup import MaterialLibrary


def _add_uv_box(bm, cx, cy, cz, sx, sy, sz, uv_scale=(1.0, 1.0)):
    """Adds an axis-aligned box with clean per-face 0..1 UVs so 16x16 Minecraft tiles map crisply."""
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
    v = [
        bm.verts.new((cx - hx, cy - hy, cz - hz)),  # 0
        bm.verts.new((cx + hx, cy - hy, cz - hz)),  # 1
        bm.verts.new((cx + hx, cy + hy, cz - hz)),  # 2
        bm.verts.new((cx - hx, cy + hy, cz - hz)),  # 3
        bm.verts.new((cx - hx, cy - hy, cz + hz)),  # 4
        bm.verts.new((cx + hx, cy - hy, cz + hz)),  # 5
        bm.verts.new((cx + hx, cy + hy, cz + hz)),  # 6
        bm.verts.new((cx - hx, cy + hy, cz + hz)),  # 7
    ]
    faces_spec = [
        ((0, 3, 2, 1), sx, sy),  # bottom -Z
        ((4, 5, 6, 7), sx, sy),  # top +Z
        ((0, 1, 5, 4), sx, sz),  # front -Y
        ((2, 3, 7, 6), sx, sz),  # back +Y
        ((1, 2, 6, 5), sy, sz),  # right +X
        ((3, 0, 4, 7), sy, sz),  # left -X
    ]
    uv_layer = bm.loops.layers.uv.verify()
    for idxs, u_len, v_len in faces_spec:
        f = bm.faces.new([v[i] for i in idxs])
        u1 = u_len * uv_scale[0]
        v1 = v_len * uv_scale[1]
        uvs = [(0, 0), (u1, 0), (u1, v1), (0, v1)]
        for loop, uv in zip(f.loops, uvs):
            loop[uv_layer].uv = uv


def make_box(name, loc, size, mat, rot=(0, 0, 0), parent=None, uv_scale=(1.0, 1.0)):
    """Creates a single UV-mapped Minecraft box mesh object."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    _add_uv_box(bm, 0, 0, 0, size[0], size[1], size[2], uv_scale=uv_scale)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    bpy.context.scene.collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


class VoxelWorld:
    """Builds crisp tiled Minecraft architectural sets with 1 batched mesh per material (instant build!)."""

    def __init__(self, mats: MaterialLibrary, name='WorldSet'):
        self.mats = mats
        self.name = name
        self.root = bpy.data.objects.new(name, None)
        bpy.context.scene.collection.objects.link(self.root)
        self._batches = {}  # mat_key -> (mat, list of (cx,cy,cz,sx,sy,sz))

    def box(self, x0, y0, z0, x1, y1, z1, mat):
        """Fills a world region [x0..x1, y0..y1, z0..z1] in meters (1 block = 1m). Coordinates can be floats."""
        sx, sy, sz = abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)
        if sx < 1e-4 or sy < 1e-4 or sz < 1e-4:
            return
        cx, cy, cz = (x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5
        key = mat.name
        if key not in self._batches:
            self._batches[key] = (mat, [])
        self._batches[key][1].append((cx, cy, cz, sx, sy, sz))

    def block(self, ix, iy, iz, mat):
        self.box(ix, iy, iz, ix + 1, iy + 1, iz + 1, mat)

    def iron_bars_wall(self, x0, y0, z0, x1, y1, z1, spacing=0.33):
        """Real 3D Minecraft iron prison bars (vertical bars + horizontal crossbars, crisp metallic shine!)."""
        mat = self.mats.iron_metal()
        dark = self.mats.dark_iron()
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        bar_t = 0.075
        if dx >= dy:
            # Bars run along X at y = (y0+y1)/2
            ym = (y0 + y1) * 0.5
            n = max(2, int(round(dx / spacing)))
            for i in range(n + 1):
                bx = x0 + (x1 - x0) * (i / n)
                self.box(bx - bar_t * 0.5, ym - bar_t * 0.5, z0, bx + bar_t * 0.5, ym + bar_t * 0.5, z1, mat)
            # Horizontal crossbars every ~0.55m (exact chunky Minecraft iron_bars lattice from ref_sheet_2 #25-#26!)
            hz_n = max(2, int(round((z1 - z0) / 0.55)))
            for j in range(hz_n + 1):
                bz = z0 + (z1 - z0) * (j / hz_n)
                self.box(x0, ym - bar_t * 0.45, bz - bar_t * 0.45, x1, ym + bar_t * 0.45, bz + bar_t * 0.45, dark)
        else:
            xm = (x0 + x1) * 0.5
            n = max(2, int(round(dy / spacing)))
            for i in range(n + 1):
                by = y0 + (y1 - y0) * (i / n)
                self.box(xm - bar_t * 0.5, by - bar_t * 0.5, z0, xm + bar_t * 0.5, by + bar_t * 0.5, z1, mat)
            hz_n = max(2, int(round((z1 - z0) / 0.55)))
            for j in range(hz_n + 1):
                bz = z0 + (z1 - z0) * (j / hz_n)
                self.box(xm - bar_t * 0.45, y0, bz - bar_t * 0.45, xm + bar_t * 0.45, y1, bz + bar_t * 0.45, dark)

    def build(self):
        objs = []
        for key, (mat, boxes) in self._batches.items():
            mesh = bpy.data.meshes.new(f'{self.name}_{key}')
            bm = bmesh.new()
            for cx, cy, cz, sx, sy, sz in boxes:
                _add_uv_box(bm, cx, cy, cz, sx, sy, sz, uv_scale=(1.0, 1.0))
            bm.to_mesh(mesh)
            bm.free()
            mesh.materials.append(mat)
            obj = bpy.data.objects.new(f'{self.name}_{key}', mesh)
            obj.parent = self.root
            bpy.context.scene.collection.objects.link(obj)
            objs.append(obj)
        return objs


# ------------------------------------------------------------------
# Signature Ligabka Animated Props
# ------------------------------------------------------------------

def make_prison_toilet(mats: MaterialLibrary, loc, rot_z=0.0, name='Toilet'):
    """Iconic white quartz Minecraft prison toilet facing -Y (tank behind at +Y, bowl in front at -Y).

    Seat height matches the blocky rig: seat top at TOILET_SEAT_Z so a sitter's thighs rest ON the rim
    (thigh half-thickness 0.125) and the 0.375 shin reaches the floor with a ~90 deg knee.
    """
    root = bpy.data.objects.new(name, None)
    root.location = loc
    root.rotation_euler = (0, 0, rot_z)
    bpy.context.scene.collection.objects.link(root)
    q = mats.block('smooth_quartz', roughness=0.30, bump=0.03)
    q_dark = mats.solid('ToiletInside', (0.45, 0.72, 0.92), roughness=0.12)
    btn = mats.dark_iron()
    sz = TOILET_SEAT_Z
    make_box(f'{name}_base', (0, 0.0, (sz - 0.10) * 0.5), (0.46, 0.36, sz - 0.10), q, parent=root)
    make_box(f'{name}_bowl', (0, -0.02, sz - 0.07), (0.62, 0.48, 0.14), q, parent=root)
    make_box(f'{name}_water', (0, -0.03, sz - 0.004), (0.42, 0.32, 0.012), q_dark, parent=root)
    make_box(f'{name}_tank', (0, 0.29, 0.62), (0.66, 0.26, 0.74), q, parent=root)
    make_box(f'{name}_lid', (0, 0.29, 1.03), (0.72, 0.32, 0.08), q, parent=root)
    make_box(f'{name}_btn', (0, 0.29, 1.10), (0.16, 0.10, 0.06), btn, parent=root)
    return root


TOILET_SEAT_Z = 0.27
TOILET_SEAT_LOCAL_Y = -0.03


def make_minecraft_bed(mats: MaterialLibrary, loc, rot_z=0.0, color='red', name='Bed'):
    """Authentic Minecraft bed (red or pink blanket, white pillow, oak legs — ref_sheet_3 #51!)."""
    root = bpy.data.objects.new(name, None)
    root.location = loc
    root.rotation_euler = (0, 0, rot_z)
    bpy.context.scene.collection.objects.link(root)
    wood = mats.block('oak_planks', roughness=0.65)
    blanket = mats.block('pink_wool' if color == 'pink' else 'red_wool', roughness=0.72)
    pillow = mats.block('white_wool', roughness=0.78)
    for lx in (-0.42, 0.42):
        for ly in (-0.90, 0.90):
            make_box(f'{name}_leg', (lx, ly, 0.12), (0.14, 0.14, 0.24), wood, parent=root)
    make_box(f'{name}_frame', (0, 0, 0.32), (1.0, 2.0, 0.18), wood, parent=root)
    make_box(f'{name}_blanket', (0, 0.25, 0.52), (0.98, 1.48, 0.26), blanket, parent=root)
    make_box(f'{name}_pillow', (0, -0.74, 0.54), (0.94, 0.48, 0.28), pillow, parent=root)
    return root


def make_wall_button(mats: MaterialLibrary, loc, rot_z=0.0, name='WallButton'):
    """Interactive dark stone/iron Minecraft wall button (ref_sheet_1 #08–#09!)."""
    root = bpy.data.objects.new(name, None)
    root.location = loc
    root.rotation_euler = (0, 0, rot_z)
    bpy.context.scene.collection.objects.link(root)
    m_btn = mats.solid('DarkButton', (0.16, 0.14, 0.14), roughness=0.35, metallic=0.15)
    m_rim = mats.solid('ButtonRim', (0.09, 0.08, 0.08), roughness=0.45)
    make_box(f'{name}_rim', (0, 0.02, 0), (0.44, 0.06, 0.30), m_rim, parent=root)
    cap = make_box(f'{name}_cap', (0, 0.09, 0), (0.36, 0.14, 0.22), m_btn, parent=root)
    return root, cap


def make_lever(mats: MaterialLibrary, loc, rot_z=0.0, name='Lever'):
    """Interactive cobblestone + wooden Minecraft lever (ref_sheet_2 #45–#46, ref_sheet_3 #53, #62!)."""
    root = bpy.data.objects.new(name, None)
    root.location = loc
    root.rotation_euler = (0, 0, rot_z)
    bpy.context.scene.collection.objects.link(root)
    cobble = mats.block('cobblestone', roughness=0.72)
    wood = mats.block('oak_planks', roughness=0.62)
    make_box(f'{name}_base', (0, 0.08, 0), (0.36, 0.16, 0.48), cobble, parent=root)
    pivot = bpy.data.objects.new(f'{name}_pivot', None)
    pivot.location = (0, 0.14, 0)
    pivot.parent = root
    bpy.context.scene.collection.objects.link(pivot)
    make_box(f'{name}_stick', (0, 0.24, 0), (0.11, 0.56, 0.11), wood, parent=pivot)
    # Default UP (+35 deg)
    pivot.rotation_euler = (math.radians(38), 0, 0)
    return root, pivot


def make_hinged_cell_door(mats: MaterialLibrary, hinge_loc, width=1.6, height=2.6, name='CellDoor'):
    """Hinged 3D iron-bar cell door that slams shut with real rotation around its left jamb!"""
    pivot = bpy.data.objects.new(name, None)
    pivot.location = hinge_loc
    bpy.context.scene.collection.objects.link(pivot)
    metal = mats.iron_metal()
    dark = mats.dark_iron()
    # Frame (strictly non-overlapping corners -> ZERO coplanar Z-fighting!)
    make_box(f'{name}_left', (0.05, 0, height * 0.5), (0.10, 0.12, height), dark, parent=pivot)
    make_box(f'{name}_right', (width - 0.05, 0, height * 0.5), (0.10, 0.12, height), dark, parent=pivot)
    inner_w = max(0.2, width - 0.20)
    make_box(f'{name}_top', (width * 0.5, 0, height - 0.06), (inner_w, 0.116, 0.12), dark, parent=pivot)
    make_box(f'{name}_bot', (width * 0.5, 0, 0.06), (inner_w, 0.116, 0.12), dark, parent=pivot)
    make_box(f'{name}_mid', (width * 0.5, 0, height * 0.46), (inner_w, 0.112, 0.14), dark, parent=pivot)
    for i in range(1, 5):
        bx = width * (i / 5.0)
        make_box(f'{name}_bar{i}', (bx, 0, height * 0.5), (0.076, 0.076, height - 0.24), metal, parent=pivot)
    # Gold keyhole lock plate
    gold = mats.solid('LockGold', (0.98, 0.80, 0.22), roughness=0.25, metallic=0.8)
    make_box(f'{name}_lock', (width - 0.16, 0.08, height * 0.46), (0.20, 0.08, 0.26), gold, parent=pivot)
    return pivot


def make_giant_cake(mats: MaterialLibrary, loc, scale=1.0, smashed=False, name='GiantCake'):
    """Authentic Minecraft 16x16 textured cake (or hilarious splattered smashed cake!)."""
    root = bpy.data.objects.new(name, None)
    root.location = loc
    root.scale = (scale, scale, scale)
    bpy.context.scene.collection.objects.link(root)
    c_side = mats.block('cake_side', roughness=0.58)
    c_top = mats.block('cake_top', roughness=0.45)
    sponge = mats.solid('CakeSponge', (0.76, 0.46, 0.22), roughness=0.72)
    frost = mats.solid('CakeFrosting', (0.98, 0.94, 0.96), roughness=0.38)
    cherry = mats.solid('CakeCherry', (0.95, 0.08, 0.12), roughness=0.22, emission=0.2)
    if not smashed:
        make_box(f'{name}_body', (0, 0, 0.25), (0.88, 0.88, 0.50), c_side, parent=root)
        make_box(f'{name}_top', (0, 0, 0.506), (0.885, 0.885, 0.016), c_top, parent=root)
    else:
        make_box(f'{name}_splat1', (0, 0, 0.05), (1.28, 1.12, 0.10), frost, rot=(0, 0, 0.25), parent=root)
        make_box(f'{name}_splat2', (0.28, -0.18, 0.14), (0.58, 0.52, 0.18), c_side, rot=(0.2, 0.1, -0.4), parent=root)
        make_box(f'{name}_splat3', (-0.32, 0.24, 0.10), (0.48, 0.44, 0.14), sponge, rot=(-0.15, 0.2, 0.5), parent=root)
        for cx, cy in ((0.42, 0.35), (-0.42, -0.22), (0.05, 0.42)):
            make_box(f'{name}_ch', (cx, cy, 0.07), (0.12, 0.12, 0.10), cherry, parent=root)
    return root


def make_diamond_pickaxe(mats: MaterialLibrary, loc=(0, 0, 0), name='Pickaxe'):
    """Chunky voxel Diamond Pickaxe."""
    root = bpy.data.objects.new(name, None)
    root.location = loc
    bpy.context.scene.collection.objects.link(root)
    wood = mats.solid('PickWood', (0.52, 0.34, 0.16), roughness=0.68)
    dia = mats.solid('PickDiamond', (0.22, 0.92, 0.96), roughness=0.18, metallic=0.25, emission=0.4)
    make_box(f'{name}_handle', (0, 0, 0.34), (0.09, 0.09, 0.72), wood, parent=root)
    make_box(f'{name}_head_c', (0, 0, 0.70), (0.52, 0.10, 0.12), dia, parent=root)
    make_box(f'{name}_head_l', (-0.28, 0, 0.60), (0.14, 0.10, 0.22), dia, rot=(0, 0.45, 0), parent=root)
    make_box(f'{name}_head_r', (0.28, 0, 0.60), (0.14, 0.10, 0.22), dia, rot=(0, -0.45, 0), parent=root)
    return root


def make_golden_key(mats: MaterialLibrary, loc=(0, 0, 0), scale=1.0, name='GoldenKey'):
    root = bpy.data.objects.new(name, None)
    root.location = loc
    root.scale = (scale, scale, scale)
    bpy.context.scene.collection.objects.link(root)
    gold = mats.solid('KeyGold', (1.0, 0.82, 0.16), roughness=0.18, metallic=0.85, emission=0.6)
    # Non-overlapping ring & shaft slabs (zero coplanar corner Z-fighting!)
    make_box(f'{name}_ring_t', (0, 0, 0.22), (0.26, 0.072, 0.07), gold, parent=root)
    make_box(f'{name}_ring_b', (0, 0, 0.02), (0.26, 0.072, 0.07), gold, parent=root)
    make_box(f'{name}_ring_l', (-0.10, 0, 0.12), (0.07, 0.068, 0.13), gold, parent=root)
    make_box(f'{name}_ring_r', (0.10, 0, 0.12), (0.07, 0.068, 0.13), gold, parent=root)
    make_box(f'{name}_shaft', (0, 0, -0.23), (0.08, 0.070, 0.43), gold, parent=root)
    make_box(f'{name}_t1', (0.11, 0, -0.32), (0.14, 0.066, 0.07), gold, parent=root)
    make_box(f'{name}_t2', (0.10, 0, -0.42), (0.12, 0.066, 0.07), gold, parent=root)
    return root


def make_heart_3d(mats: MaterialLibrary, loc=(0, 0, 0), scale=1.0, color=(1.0, 0.15, 0.55), emission=3.5, name='Heart3D'):
    """Chunky voxel-style 3D glowing pink heart (Love Curse projectile / floating FX!)."""
    root = bpy.data.objects.new(name, None)
    root.location = loc
    root.scale = (scale, scale, scale)
    bpy.context.scene.collection.objects.link(root)
    m = mats.solid(f'Heart_{name}', color, roughness=0.22, emission=emission)
    # 7x6 pixel heart voxel shape centered at (0,0,0)
    px = 0.075
    rows = [
        (-2, 2), (-1, 2), (1, 2), (2, 2),
        (-3, 1), (-2, 1), (-1, 1), (0, 1), (1, 1), (2, 1), (3, 1),
        (-3, 0), (-2, 0), (-1, 0), (0, 0), (1, 0), (2, 0), (3, 0),
        (-2, -1), (-1, -1), (0, -1), (1, -1), (2, -1),
        (-1, -2), (0, -2), (1, -2),
        (0, -3),
    ]
    mesh = bpy.data.meshes.new(f'{name}_m')
    bm = bmesh.new()
    # Exact flush voxel cells (1.00 * px, NOT 1.02 overlapping!) -> ZERO coplanar Z-fighting on every 3D heart!
    for gx, gz in rows:
        _add_uv_box(bm, gx * px, 0, gz * px, px, px * 1.3, px)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(m)
    obj = bpy.data.objects.new(f'{name}_mesh', mesh)
    obj.parent = root
    bpy.context.scene.collection.objects.link(obj)
    return root


def make_star_3d(mats: MaterialLibrary, loc=(0, 0, 0), scale=1.0, emission=1.35, outline=True, name='Star3D'):
    """Bright electric golden-yellow 3D 5-point star (exact ref_sheet_2 #27 & ref_sheet_3 #63!)."""
    root = bpy.data.objects.new(name, None)
    root.location = loc
    root.scale = (scale, scale, scale)
    bpy.context.scene.collection.objects.link(root)

    def _star_mesh(mname, r_out, r_in, thick, mat):
        mesh = bpy.data.meshes.new(mname)
        bm = bmesh.new()
        pts_f, pts_b = [], []
        for i in range(10):
            ang = math.pi * 0.5 + i * math.pi / 5.0
            r = r_out if i % 2 == 0 else r_in
            x, z = math.cos(ang) * r, math.sin(ang) * r
            pts_f.append(bm.verts.new((x, -thick * 0.5, z)))
            pts_b.append(bm.verts.new((x, thick * 0.5, z)))
        cf = bm.verts.new((0, -thick * 0.5, 0))
        cb = bm.verts.new((0, thick * 0.5, 0))
        for i in range(10):
            j = (i + 1) % 10
            bm.faces.new([cf, pts_f[i], pts_f[j]])
            bm.faces.new([cb, pts_b[j], pts_b[i]])
            bm.faces.new([pts_f[i], pts_b[i], pts_b[j], pts_f[j]])
        bm.to_mesh(mesh)
        bm.free()
        mesh.materials.append(mat)
        o = bpy.data.objects.new(mname, mesh)
        o.parent = root
        bpy.context.scene.collection.objects.link(o)
        return o

    m_yel = mats.solid('StarYellow', (1.0, 0.88, 0.0), roughness=0.22, emission=min(1.25, emission))
    _star_mesh(f'{name}_yel', 0.165, 0.078, 0.058, m_yel)
    if outline:
        m_blk = mats.solid('StarOutline', (0.02, 0.02, 0.03), roughness=0.5)
        _star_mesh(f'{name}_blk', 0.205, 0.098, 0.036, m_blk)
    return root


def make_cardboard_box(mats: MaterialLibrary, loc=(0, 0, 0), name='CardboardBox'):
    """Stealth Solid-Snake cardboard box with cut eyeholes for Act 4!"""
    root = bpy.data.objects.new(name, None)
    root.location = loc
    bpy.context.scene.collection.objects.link(root)
    card = mats.solid('Cardboard', (0.68, 0.50, 0.30), roughness=0.82)
    tape = mats.solid('BoxTape', (0.82, 0.68, 0.44), roughness=0.55)
    dark = mats.solid('EyeSlit', (0.04, 0.04, 0.05), roughness=0.8)
    make_box(f'{name}_body', (0, 0, 0.55), (0.95, 0.95, 1.05), card, parent=root)
    make_box(f'{name}_tape', (0, 0, 1.08), (0.96, 0.14, 0.04), tape, parent=root)
    # Two dark eye slits on front (-Y)
    make_box(f'{name}_slitL', (-0.18, -0.48, 0.72), (0.18, 0.04, 0.12), dark, parent=root)
    make_box(f'{name}_slitR', (0.18, -0.48, 0.72), (0.18, 0.04, 0.12), dark, parent=root)
    return root


def make_tnt(mats: MaterialLibrary, loc=(0, 0, 0), scale=0.85, name='TNT'):
    """Authentic Minecraft 16x16 textured TNT block."""
    root = bpy.data.objects.new(name, None)
    root.location = loc
    root.scale = (scale, scale, scale)
    bpy.context.scene.collection.objects.link(root)
    side = mats.block('tnt_side', roughness=0.58)
    top = mats.block('tnt_top', roughness=0.62)
    make_box(f'{name}_body', (0, 0, 0.50), (0.98, 0.98, 0.98), side, parent=root)
    make_box(f'{name}_top', (0, 0, 0.992), (0.97, 0.97, 0.015), top, parent=root)
    return root


def make_slime_block(mats: MaterialLibrary, loc=(0, 0, 0), scale=1.0, name='SlimeBlock'):
    """Glossy translucent green Minecraft Slime Block with inner bouncy core!"""
    root = bpy.data.objects.new(name, None)
    root.location = loc
    root.scale = (scale, scale, scale)
    bpy.context.scene.collection.objects.link(root)
    outer = mats.solid('SlimeOuter', (0.36, 0.88, 0.28), roughness=0.14, alpha=0.58)
    inner = mats.solid('SlimeInner', (0.24, 0.72, 0.18), roughness=0.22, emission=0.25)
    make_box(f'{name}_outer', (0, 0, 0.50), (0.98, 0.98, 0.98), outer, parent=root)
    make_box(f'{name}_inner', (0, 0, 0.50), (0.62, 0.62, 0.62), inner, parent=root)
    return root


def make_giant_cookie(mats: MaterialLibrary, loc=(0, 0, 0), scale=1.0, name='GiantCookie'):
    """Chunky voxel Minecraft chocolate-chip cookie!"""
    root = bpy.data.objects.new(name, None)
    root.location = loc
    root.scale = (scale, scale, scale)
    bpy.context.scene.collection.objects.link(root)
    dough = mats.solid('CookieDough', (0.82, 0.56, 0.26), roughness=0.72)
    chip = mats.solid('CookieChip', (0.22, 0.12, 0.06), roughness=0.52)
    make_box(f'{name}_main', (0, 0, 0.08), (0.58, 0.58, 0.12), dough, parent=root)
    make_box(f'{name}_rim1', (0, 0, 0.08), (0.72, 0.42, 0.112), dough, parent=root)
    make_box(f'{name}_rim2', (0, 0, 0.08), (0.42, 0.72, 0.104), dough, parent=root)
    for cx, cy in ((-0.16, -0.14), (0.14, -0.12), (-0.08, 0.15), (0.18, 0.16), (0.02, -0.02)):
        make_box(f'{name}_ch', (cx, cy, 0.145), (0.09, 0.09, 0.04), chip, parent=root)
    return root


def make_love_crystal(mats: MaterialLibrary, loc=(0, 0, 0), scale=1.0, name='LoveCrystal'):
    """Giant floating neon pink Minecraft End-Crystal / Love-Curse Core!"""
    root = bpy.data.objects.new(name, None)
    root.location = loc
    root.scale = (scale, scale, scale)
    bpy.context.scene.collection.objects.link(root)
    core = mats.love_crystal()
    frame = mats.solid('CrystalFrame', (1.0, 0.45, 0.78), roughness=0.15, emission=0.65, alpha=0.45)
    make_box(f'{name}_core', (0, 0, 0), (0.52, 0.52, 0.52), core, rot=(0.78, 0.62, 0.45), parent=root)
    make_box(f'{name}_f1', (0, 0, 0), (0.78, 0.78, 0.78), frame, rot=(0.45, 0.35, 0.0), parent=root)
    ht = make_heart_3d(mats, loc=(0, 0, 0.78), scale=0.85, emission=5.5, name=f'{name}_HeartTop')
    ht.parent = root
    return root


def make_minecart(mats: MaterialLibrary, loc=(0, 0, 0), pink=False, name='Minecart'):
    root = bpy.data.objects.new(name, None)
    root.location = loc
    bpy.context.scene.collection.objects.link(root)
    hull = mats.solid('CartPink' if pink else 'CartIron',
                      (0.95, 0.30, 0.68) if pink else (0.52, 0.56, 0.62),
                      roughness=0.28, metallic=0.65, emission=0.4 if pink else 0.0)
    dark = mats.dark_iron()
    make_box(f'{name}_floor', (0, 0, 0.22), (1.06, 1.40, 0.14), dark, parent=root)
    make_box(f'{name}_l', (-0.52, 0, 0.58), (0.10, 1.46, 0.68), hull, parent=root)
    make_box(f'{name}_r', (0.52, 0, 0.58), (0.10, 1.46, 0.68), hull, parent=root)
    make_box(f'{name}_f', (0, -0.68, 0.58), (0.94, 0.10, 0.676), hull, parent=root)
    make_box(f'{name}_b', (0, 0.68, 0.58), (0.94, 0.10, 0.676), hull, parent=root)
    for wx in (-0.42, 0.42):
        for wy in (-0.48, 0.48):
            make_box(f'{name}_w', (wx, wy, 0.10), (0.12, 0.22, 0.22), dark, parent=root)
    return root


def make_comic_text(mats: MaterialLibrary, text, loc, rot=(math.pi * 0.5, 0, 0),
                    size=0.48, color=(1.0, 1.0, 1.0), name='ComicText'):
    """Bold outlined 3D cartoon comic popup text (exact `HEEELP!!!` style from ref_sheet_2 #40–#41!)."""
    root = bpy.data.objects.new(name, None)
    root.location = loc
    root.rotation_euler = rot
    bpy.context.scene.collection.objects.link(root)

    # White emissive front text sitting cleanly IN FRONT (+Z = -Y toward camera) of thick black outline!
    for suffix, col, em, extr, bev, dz in (
        ('front', color, 1.35, 0.012, 0.004, 0.072),
        ('back', (0.02, 0.02, 0.03), 0.0, 0.022, 0.032, 0.0),
    ):
        cd = bpy.data.curves.new(f'{name}_{suffix}_c', type='FONT')
        cd.body = text
        cd.align_x = 'CENTER'
        cd.align_y = 'CENTER'
        cd.size = size
        cd.extrude = extr
        cd.bevel_depth = bev
        cd.bevel_resolution = 1
        obj = bpy.data.objects.new(f'{name}_{suffix}', cd)
        obj.location = (0, 0, dz)
        m = mats.solid(f'Txt_{name}_{suffix}', col, roughness=0.3, emission=em)
        obj.data.materials.append(m)
        obj.parent = root
        bpy.context.scene.collection.objects.link(obj)
    return root
