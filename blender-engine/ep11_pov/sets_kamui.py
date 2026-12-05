"""Builds the 3 complete 1-to-1 Kamui-style 3D sets for ep11-pov-isekai:
  1. Night Forest Explorer Camp (X = 120, Shots 1-6: 0:00-0:11)
  2. Real-World Gaming PC Desk Portal Room (X = 240, Shots 7-11: 0:11-0:21)
  3. Sunny Vanilla-16 Minecraft Village + Walk-In JJ & Mikey House (X = 0, Shots 12-34: 0:21-1:12)
"""
import math
import os
import bpy
import numpy as np

from kamui_engine import (
    CACHE_DIR, VANILLA_TEX_DIR, make_tiled_box, _save_rgba_png, _load_img_rgba_u8,
)


def setup_dynamic_sky_and_sun(scene):
    """Creates world sky + Sun light with helper `set_lighting(frame, mode)` ('night', 'room', 'day')."""
    world = bpy.data.worlds.get('World') or bpy.data.worlds.new('World')
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputWorld')
    bg = nt.nodes.new('ShaderNodeBackground')
    nt.links.new(bg.outputs['Background'], out.inputs['Surface'])

    sun_d = bpy.data.lights.new('MainSun', type='SUN')
    sun_d.angle = 0.0
    if hasattr(sun_d, 'use_shadow_jitter'):
        sun_d.use_shadow_jitter = False
    if hasattr(sun_d, 'shadow_filter_radius'):
        sun_d.shadow_filter_radius = 0.0
    sun = bpy.data.objects.new('MainSun', sun_d)
    sun.rotation_euler = (math.radians(48), math.radians(14), math.radians(-32))
    scene.collection.objects.link(sun)

    def set_lighting(frame, mode='day', flash_white=False):
        if frame > 1:
            bg.inputs['Color'].keyframe_insert('default_value', frame=frame - 1)
            bg.inputs['Strength'].keyframe_insert('default_value', frame=frame - 1)
            sun_d.keyframe_insert('energy', frame=frame - 1)
            sun_d.keyframe_insert('color', frame=frame - 1)
        if flash_white:
            bg.inputs['Color'].default_value = (1.0, 1.0, 1.0, 1.0)
            bg.inputs['Strength'].default_value = 6.0
            sun_d.energy = 0.0
        elif mode == 'black':
            bg.inputs['Color'].default_value = (0.0, 0.0, 0.0, 1.0)
            bg.inputs['Strength'].default_value = 0.0
            sun_d.energy = 0.0
        elif mode == 'night':
            bg.inputs['Color'].default_value = (0.04, 0.06, 0.13, 1.0)
            bg.inputs['Strength'].default_value = 0.75
            sun_d.color = (0.55, 0.68, 1.0)
            sun_d.energy = 0.85
        elif mode == 'room':
            bg.inputs['Color'].default_value = (0.85, 0.78, 0.72, 1.0)
            bg.inputs['Strength'].default_value = 0.65
            sun_d.color = (1.0, 0.94, 0.86)
            sun_d.energy = 1.6
        else:  # crisp sunny Mine-imator daylight!
            bg.inputs['Color'].default_value = (0.36, 0.68, 0.99, 1.0)
            bg.inputs['Strength'].default_value = 1.05
            sun_d.color = (1.0, 0.98, 0.92)
            sun_d.energy = 3.25
        bg.inputs['Color'].keyframe_insert('default_value', frame=frame)
        bg.inputs['Strength'].keyframe_insert('default_value', frame=frame)
        sun_d.keyframe_insert('energy', frame=frame)
        sun_d.keyframe_insert('color', frame=frame)

    return set_lighting


def _add_point_light(name, loc, energy, color=(1.0, 0.65, 0.25)):
    ld = bpy.data.lights.new(name, type='POINT')
    ld.energy = energy
    ld.color = color
    ld.use_shadow = False
    obj = bpy.data.objects.new(name, ld)
    obj.location = loc
    bpy.context.scene.collection.objects.link(obj)
    return obj


def _make_tree(vm, cx, cy, z0=0.0, birch=False, tag='T'):
    log_side = vm.block('birch_log' if birch else 'oak_log')
    log_top = vm.block('birch_log_top' if birch else 'oak_log_top')
    leaves = vm.block('oak_leaves')
    make_tiled_box(f'{tag}_Trunk', cx - 0.5, cy - 0.5, z0, cx + 0.5, cy + 0.5, z0 + 4.0, log_top, log_side)
    make_tiled_box(f'{tag}_Leaf1', cx - 2.0, cy - 2.0, z0 + 2.8, cx + 2.0, cy + 2.0, z0 + 4.6, leaves)
    make_tiled_box(f'{tag}_Leaf2', cx - 1.2, cy - 1.2, z0 + 4.6, cx + 1.2, cy + 1.2, z0 + 5.6, leaves)


def build_night_camp_set(vm, ox=120.0, oy=0.0):
    """Set 1 (Cold Open Night Camp): Forest clearing + Blue Explorer Tent + Campfire + Ruined Obsidian Arch."""
    g_top = vm.block('grass_top')
    g_side = vm.block('grass_side')
    dirt = vm.block('dirt')
    make_tiled_box('CampGround', ox - 22, oy - 22, -1.0, ox + 22, oy + 22, 0.0, g_top, g_side, dirt)

    # Surround clearing with dense oak & birch forest
    ring = [
        (-8, 7, False), (-4, 10, True), (2, 11, False), (7, 9, True), (10, 4, False),
        (-10, 2, True), (-9, -5, False), (9, -4, True), (-5, -9, False), (4, -9, True),
        (-12, 8, False), (12, 7, False), (0, 14, True), (-7, 13, False), (7, 13, False),
    ]
    for i, (dx, dy, is_b) in enumerate(ring):
        _make_tree(vm, ox + dx, oy + dy, 0.0, birch=is_b, tag=f'CampTree_{i}')

    # Pitched A-frame Explorer Tent on left (blue_wool + white inner canvas — fresh twist on ref's tent!)
    tent_mat = vm.block('blue_wool')
    canvas = vm.block('white_wool')
    tent_root = bpy.data.objects.new('CampTent', None)
    tent_root.location = (ox - 3.6, oy + 2.8, 0.0)
    tent_root.rotation_euler = (0, 0, math.radians(-26))
    bpy.context.scene.collection.objects.link(tent_root)
    s1 = make_tiled_box('TentSlopeL', -1.25, -1.6, 0.0, -0.05, 1.6, 2.2, tent_mat, parent=tent_root)
    s1.location = (-0.65, 0.0, 1.05)
    s1.rotation_euler = (0, math.radians(28), 0)
    s2 = make_tiled_box('TentSlopeR', 0.05, -1.6, 0.0, 1.25, 1.6, 2.2, tent_mat, parent=tent_root)
    s2.location = (0.65, 0.0, 1.05)
    s2.rotation_euler = (0, math.radians(-28), 0)
    make_tiled_box('TentFloor', -1.1, -1.5, 0.0, 1.1, 1.5, 0.12, canvas, parent=tent_root)

    # Glowing Campfire + warm forest night glow
    cf_log = vm.block('campfire_log_lit', emission=1.4)
    cf_fire = vm.block('campfire_fire', emission=3.2, alpha_clip=True)
    make_tiled_box('CampfireLogs', ox - 1.2, oy + 4.2, 0.0, ox - 0.3, oy + 5.1, 0.28, cf_log)
    make_tiled_box('CampfireFlame', ox - 1.0, oy + 4.4, 0.28, ox - 0.5, oy + 4.9, 0.95, cf_fire)
    _add_point_light('CampfireGlow', (ox - 0.75, oy + 4.65, 1.4), 55.0, (1.0, 0.56, 0.18))
    _add_point_light('CampFill', (ox + 0.5, oy + 1.5, 2.5), 22.0, (0.45, 0.62, 1.0))

    # Ruined Mossy Stone Shrine behind action
    moss = vm.block('mossy_cobblestone')
    obs = vm.block('obsidian')
    make_tiled_box('ShrineBase', ox + 2.2, oy + 6.5, 0.0, ox + 5.2, oy + 8.5, 0.5, moss)
    make_tiled_box('ShrinePillarL', ox + 2.5, oy + 7.2, 0.5, ox + 3.2, oy + 7.9, 3.2, obs)
    make_tiled_box('ShrinePillarR', ox + 4.2, oy + 7.2, 0.5, ox + 4.9, oy + 7.9, 2.6, obs)

    # TNT block carried by Zombie + White Explosion Sphere for S5!
    tnt = make_tiled_box('CampTNT', -0.32, -0.32, -0.32, 0.32, 0.32, 0.32, vm.block('tnt_top'), vm.block('tnt_side'), vm.block('tnt_bottom'))
    flash_mat = vm.solid('ExplosionFlash', (1.0, 1.0, 1.0, 1.0), roughness=0.2, emission=8.0)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1.0, location=(ox + 0.8, oy + 3.8, 1.1))
    boom_sphere = bpy.context.active_object
    boom_sphere.name = 'CampBoomSphere'
    boom_sphere.data.materials.append(flash_mat)
    boom_sphere.hide_render = True
    boom_sphere.keyframe_insert('hide_render', frame=1)

    return {'ox': ox, 'oy': oy, 'tnt': tnt, 'boom_sphere': boom_sphere}


def _make_screen_video_tex():
    """Creates a rich 3D Maizen Minecraft video screenshot with Windows taskbar for the PC monitor (ref #07-#09!)."""
    out = os.path.join(CACHE_DIR, 'monitor_maizen_video.png')
    real_still = os.path.join(os.path.dirname(CACHE_DIR), 'stills_check', '08_ref22_jj_mikey_apple.png')
    if os.path.exists(real_still):
        arr = _load_img_rgba_u8(real_still)
        # Downsample cleanly to 320x180 crisp monitor buffer + add classic Windows blue taskbar + green Start button!
        sh, sw, _ = arr.shape
        ys = np.linspace(0, sh - 1, 180).astype(np.int32)
        xs = np.linspace(0, sw - 1, 320).astype(np.int32)
        img = arr[np.ix_(ys, xs)].copy()
        img[166:, :] = [32, 88, 216, 255]
        img[166:, :38] = [58, 178, 58, 255]
        img[168:178, 292:316] = [24, 68, 175, 255]
        _save_rgba_png(img, out)
        return out
    h, w = 90, 160
    img = np.zeros((h, w, 4), dtype=np.uint8)
    img[:52, :] = [88, 178, 252, 255]
    img[52:, :] = [92, 186, 56, 255]
    img[83:, :] = [28, 64, 156, 255]
    img[83:, :18] = [56, 168, 56, 255]
    _save_rgba_png(img, out)
    return out


def _make_vortex_portal_tex():
    """Creates a deep royal-blue & cyan swirling Minecraft portal vortex texture for the PC monitor (exact ref #10!)."""
    out = os.path.join(CACHE_DIR, 'monitor_vortex_portal.png')
    h, w = 120, 214
    yy, xx = np.mgrid[0:h, 0:w]
    dx = (xx - w * 0.5) / (w * 0.5)
    dy = (yy - h * 0.5) / (h * 0.5)
    r = np.sqrt(dx * dx + dy * dy)
    ang = np.arctan2(dy, dx)
    swirl = 0.5 + 0.5 * np.sin(ang * 2.0 - r * 11.0)
    swirl = np.repeat(np.repeat(swirl[::4, ::4], 4, axis=0), 4, axis=1)[:h, :w]
    img = np.zeros((h, w, 4), dtype=np.uint8)
    img[:, :, 0] = np.clip(28 + 95 * swirl + 55 * np.exp(-r * 2.8), 0, 255).astype(np.uint8)
    img[:, :, 1] = np.clip(78 + 135 * swirl + 45 * np.exp(-r * 2.5), 0, 255).astype(np.uint8)
    img[:, :, 2] = np.clip(215 + 40 * swirl, 0, 255).astype(np.uint8)
    img[:, :, 3] = 255
    _save_rgba_png(img, out)
    return out


def build_desk_portal_set(vm, ox=240.0, oy=0.0):
    """Set 2 (Real-World Desk Flashback, ref #07-#10): Bedroom wall, oak desk, PC monitor, tower, cactus pot."""
    wall_mat = vm.solid('RoomWall', (0.94, 0.84, 0.78, 1.0), roughness=0.9)
    desk_mat = vm.block('oak_planks', roughness=0.75)
    black_mat = vm.solid('MonitorBezel', (0.04, 0.04, 0.05, 1.0), roughness=0.4)
    gray_mat = vm.solid('MonitorStand', (0.18, 0.19, 0.22, 1.0), roughness=0.5)

    make_tiled_box('DeskWall', ox - 4.0, oy + 1.45, 0.0, ox + 4.0, oy + 1.65, 3.2, wall_mat)
    make_tiled_box('DeskTop',  ox - 2.4, oy + 0.20, 0.78, ox + 2.4, oy + 1.45, 0.88, desk_mat)

    # Widescreen Monitor Bezel + Stand (centered at x=ox, y=oy+1.05, z=0.88..1.88)
    make_tiled_box('MonStandBase', ox - 0.28, oy + 0.88, 0.88, ox + 0.28, oy + 1.18, 0.92, gray_mat)
    make_tiled_box('MonStandNeck', ox - 0.06, oy + 1.04, 0.92, ox + 0.06, oy + 1.12, 1.12, gray_mat)
    make_tiled_box('MonBezel',     ox - 0.78, oy + 1.00, 1.08, ox + 0.78, oy + 1.08, 1.98, black_mat)

    # Video Screen quad + Vortex Portal Screen quad (swapped on cue at Shot 10!)
    vid_mat = vm.tex_mat('MonVidScreen', _make_screen_video_tex(), roughness=0.45, emission=0.85)
    vor_mat = vm.tex_mat('MonVortexScreen', _make_vortex_portal_tex(), roughness=0.35, emission=1.05)
    vid_scr = make_tiled_box('MonScreenVideo',  ox - 0.71, oy + 0.992, 1.14, ox + 0.71, oy + 0.998, 1.92, vid_mat, vid_mat)
    vor_scr = make_tiled_box('MonScreenVortex', ox - 0.71, oy + 0.990, 1.14, ox + 0.71, oy + 0.996, 1.92, vor_mat, vor_mat)
    vor_scr.hide_render = True
    vor_scr.keyframe_insert('hide_render', frame=1)

    # Fix UVs on front (-Y) face of both monitor screens so full 16:9 image fills 0..1 cleanly!
    for scr_obj in (vid_scr, vor_scr):
        me = scr_obj.data
        uvl = me.uv_layers.active.data
        for poly in me.polygons:
            if poly.normal.y < -0.8:
                xs = [me.vertices[me.loops[li].vertex_index].co.x for li in poly.loop_indices]
                zs = [me.vertices[me.loops[li].vertex_index].co.z for li in poly.loop_indices]
                x0, x1 = min(xs), max(xs)
                z0, z1 = min(zs), max(zs)
                for li in poly.loop_indices:
                    co = me.vertices[me.loops[li].vertex_index].co
                    uvl[li].uv = ((co.x - x0) / max(1e-5, x1 - x0), (co.z - z0) / max(1e-5, z1 - z0))

    # PC Tower on left + Potted Plant on right (exact ref #08-#10 framing!)
    make_tiled_box('PCTower', ox - 1.45, oy + 0.75, 0.88, ox - 0.98, oy + 1.35, 1.72, black_mat)
    pot_mat = vm.block('terracotta')
    leaf_mat = vm.block('oak_leaves')
    make_tiled_box('DeskPot',   ox + 1.02, oy + 0.88, 0.88, ox + 1.34, oy + 1.20, 1.18, pot_mat)
    make_tiled_box('DeskPlant', ox + 0.96, oy + 0.82, 1.18, ox + 1.40, oy + 1.26, 1.56, leaf_mat)
    make_tiled_box('Keyboard',  ox - 0.42, oy + 0.48, 0.88, ox + 0.32, oy + 0.72, 0.91, black_mat)
    make_tiled_box('Mouse',     ox + 0.44, oy + 0.52, 0.88, ox + 0.56, oy + 0.68, 0.91, black_mat)

    _add_point_light('DeskWarmLamp', (ox - 0.6, oy - 0.4, 2.2), 38.0, (1.0, 0.92, 0.82))
    return {'ox': ox, 'oy': oy, 'vid_scr': vid_scr, 'vor_scr': vor_scr}


def build_sunny_village_set(vm):
    """Set 3 (X = 0): Sunny Vanilla-16 Minecraft Village Square + Walk-In JJ & Mikey Cozy Oak/Quartz House!"""
    g_top = vm.block('grass_top')
    g_side = vm.block('grass_side')
    dirt = vm.block('dirt')
    p_top = vm.block('dirt_path_top')
    p_side = vm.block('dirt_path_side')
    cobble = vm.block('cobblestone')
    oak = vm.block('oak_planks')
    log_s = vm.block('oak_log')
    log_t = vm.block('oak_log_top')
    w_wall = vm.block('white_terracotta')
    glass = vm.block('glass', alpha_clip=True)
    water = vm.block('water_still', roughness=0.25, alpha_val=0.82)
    hay_s = vm.block('hay_block_side')
    hay_t = vm.block('hay_block_top')

    # Wide green lawn + non-overlapping golden village dirt paths (zero Z-fighting!)
    make_tiled_box('VilGrass', -36, -28, -1.0, 36, 36, 0.0, g_top, g_side, dirt)
    make_tiled_box('PathMainNS',  -2.2, -14.0, -0.02,  2.2, 8.8, 0.02, p_top, p_side)
    make_tiled_box('PathCrossW', -14.0,  -2.2, -0.02, -2.2, 2.2, 0.02, p_top, p_side)
    make_tiled_box('PathCrossE',   2.2,  -2.2, -0.02, 14.0, 2.2, 0.02, p_top, p_side)

    # Classic 1-block grass terrace flanking the house steps OUTSIDE house walls (zero interior overlap!)
    make_tiled_box('TerraceL', -9.5, 6.2, 0.0, -2.3, 10.18, 1.0, g_top, g_side, dirt)
    make_tiled_box('TerraceR',  2.3, 6.2, 0.0,  9.5, 10.18, 1.0, g_top, g_side, dirt)

    # Puffy 3D White Minecraft Clouds high in the sky (exact ref #13-#26!)
    cloud_mat = vm.solid('CloudWhite', (0.98, 0.99, 1.0, 1.0), roughness=0.95, emission=0.35)
    for i, (cx, cy, cz, sx, sy) in enumerate([
        (-14, 24, 18, 9, 5), (8, 28, 19, 11, 6), (-22, 6, 17, 8, 4), (19, 10, 18, 10, 5), (0, -24, 18, 12, 5),
    ]):
        make_tiled_box(f'Cloud_{i}', cx - sx * 0.5, cy - sy * 0.5, cz, cx + sx * 0.5, cy + sy * 0.5, cz + 1.2, cloud_mat)

    # Cobblestone Village Water Fountain on left (-7.0, 3.5) — exact ref #25!
    make_tiled_box('FountBase', -9.2, 1.3, 0.0, -4.8, 5.7, 0.85, cobble)
    make_tiled_box('FountCol',  -7.6, 2.9, 0.85, -6.4, 4.1, 2.65, cobble)
    make_tiled_box('FountWater', -8.3, 2.2, 0.86, -5.7, 4.8, 2.55, water)

    # Hay Bale stack & trees on right (+4.8, 3.2) — exact ref #14!
    make_tiled_box('Hay1', 3.6, 2.6, 0.0, 4.6, 3.6, 1.0, hay_t, hay_s)
    make_tiled_box('Hay2', 4.6, 2.6, 0.0, 5.6, 3.6, 1.0, hay_t, hay_s)
    make_tiled_box('Hay3', 4.1, 2.6, 1.0, 5.1, 3.6, 2.0, hay_t, hay_s)

    # Background Village Cottages (Left & Right) for authentic living Minecraft village skyline
    for side, bx in (('WestCottage', -14.5), ('EastLibrary', 11.5)):
        make_tiled_box(f'{side}_Found', bx - 3.0, 3.0, 0.0, bx + 3.0, 9.0, 0.5, cobble)
        make_tiled_box(f'{side}_Body',  bx - 2.8, 3.2, 0.5, bx + 2.8, 8.8, 3.8, w_wall)
        for px in (bx - 2.85, bx + 2.45):
            for py in (3.15, 8.45):
                make_tiled_box(f'{side}_Log_{px:.1f}_{py:.1f}', px, py, 0.5, px + 0.4, py + 0.4, 3.9, log_t, log_s)
        make_tiled_box(f'{side}_Roof1', bx - 3.3, 2.7, 3.8, bx + 3.3, 9.3, 4.5, oak)
        make_tiled_box(f'{side}_Roof2', bx - 2.3, 3.5, 4.5, bx + 2.3, 8.5, 5.2, oak)

    for i, (tx, ty) in enumerate([(-12, -6), (12, -5), (-18, 12), (18, 13), (-8, 19), (9, 19)]):
        _make_tree(vm, tx, ty, 0.0, birch=(i % 2 == 1), tag=f'VilTree_{i}')

    # ------------------------------------------------------------------
    # HERO WALK-IN HOUSE: JJ & Mikey's Cozy Oak/Terracotta House (y = 10.2 .. 17.6, x = -4.6 .. +4.6)
    # ------------------------------------------------------------------
    make_tiled_box('HouseSteps', -2.3, 8.8, 0.0, 2.3, 10.2, 0.22, cobble)
    make_tiled_box('HouseFloor', -4.6, 10.2, -0.05, 4.6, 17.6, 0.22, oak)
    # Front wall left & right of double doorway (x = -1.0 .. +1.0, z = 0.22 .. 2.42)
    make_tiled_box('HouseFrontL', -4.6, 10.2, 0.22, -1.0, 10.55, 4.0, w_wall)
    make_tiled_box('HouseFrontR',  1.0, 10.2, 0.22,  4.6, 10.55, 4.0, w_wall)
    make_tiled_box('HouseFrontTop', -1.0, 10.2, 2.42, 1.0, 10.55, 4.0, w_wall)
    # Side & Back walls with sunny windows
    make_tiled_box('HouseBack',  -4.6, 17.25, 0.22, 4.6, 17.6, 4.0, w_wall)
    make_tiled_box('HouseLeftB', -4.6, 10.2,  0.22, -4.25, 17.6, 1.2, w_wall)
    make_tiled_box('HouseLeftT', -4.6, 10.2,  2.8,  -4.25, 17.6, 4.0, w_wall)
    make_tiled_box('HouseLeftWin', -4.5, 12.2, 1.2, -4.35, 15.6, 2.8, glass)
    make_tiled_box('HouseRightB', 4.25, 10.2, 0.22, 4.6, 17.6, 1.2, w_wall)
    make_tiled_box('HouseRightT', 4.25, 10.2, 2.8,  4.6, 17.6, 4.0, w_wall)
    make_tiled_box('HouseRightWin', 4.35, 12.2, 1.2, 4.5, 15.6, 2.8, glass)
    # Oak log corner & doorframe pillars + pitched ceiling roof
    for px in (-4.65, -1.35, 0.95, 4.25):
        make_tiled_box(f'HPilF_{px:.1f}', px, 10.12, 0.22, px + 0.4, 10.6, 4.05, log_t, log_s)
    make_tiled_box('HouseRoof1', -5.0, 9.8, 4.0, 5.0, 18.0, 4.6, oak)
    make_tiled_box('HouseRoof2', -3.6, 10.4, 4.6, 3.6, 17.4, 5.3, oak)

    # Working Double Oak Doors (hinged at x=-1.0 and x=+1.0, z=0.22..2.42) — swing open in Shots 29-30!
    d_bot = vm.block('oak_door_bottom')
    d_top = vm.block('oak_door_top')
    door_l = bpy.data.objects.new('HouseDoorL', None)
    door_l.location = (-1.0, 10.38, 0.22)
    bpy.context.scene.collection.objects.link(door_l)
    make_tiled_box('DoorL_Bot', 0.0, -0.08, 0.0, 1.0, 0.08, 1.1, d_bot, parent=door_l)
    make_tiled_box('DoorL_Top', 0.0, -0.08, 1.1, 1.0, 0.08, 2.2, d_top, parent=door_l)

    door_r = bpy.data.objects.new('HouseDoorR', None)
    door_r.location = (1.0, 10.38, 0.22)
    bpy.context.scene.collection.objects.link(door_r)
    make_tiled_box('DoorR_Bot', -1.0, -0.08, 0.0, 0.0, 0.08, 1.1, d_bot, parent=door_r)
    make_tiled_box('DoorR_Top', -1.0, -0.08, 1.1, 0.0, 0.08, 2.2, d_top, parent=door_r)

    # Cozy House Interior Props (Crafting table, Furnace, Bookshelves, Beds, Sister's Recipe Board, Warm Interior Light!)
    make_tiled_box('IntCraft',  -3.9, 15.8, 0.22, -2.9, 16.8, 1.22, vm.block('crafting_table_top'), vm.block('crafting_table_front'))
    make_tiled_box('IntFurn',   -2.9, 15.8, 0.22, -1.9, 16.8, 1.22, vm.block('furnace_top'), vm.block('furnace_front'))
    make_tiled_box('IntShelf',   2.4, 16.1, 0.22,  4.1, 17.1, 2.22, oak, vm.block('bookshelf'))
    make_tiled_box('IntBedRed', -4.0, 12.2, 0.22, -2.9, 14.2, 0.78, vm.block('red_wool'))
    make_tiled_box('IntCarpet', -1.6, 12.4, 0.22,  1.6, 15.4, 0.25, vm.block('white_wool'))
    _add_point_light('HouseWarmLight', (0.0, 14.0, 3.3), 75.0, (1.0, 0.94, 0.84))
    _add_point_light('HouseFrontFill', (0.0, 11.6, 2.5), 55.0, (1.0, 0.96, 0.90))

    # Flying Slime/Melon projectile for the slapstick POV knockdown gag (Shots 15-16)!
    melon = make_tiled_box('FlyingMelon', -0.42, -0.42, -0.42, 0.42, 0.42, 0.42, vm.block('melon_top'), vm.block('melon_side'))
    melon.location = (0, 0, -10)
    melon.keyframe_insert('location', frame=1)

    return {'door_l': door_l, 'door_r': door_r, 'melon': melon}
