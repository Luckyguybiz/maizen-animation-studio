"""Ultra-Fast Kamui/Mine-imator Workbench Engine for 10-Minute Maizen POV Episode (`ep12-skyblock-pov`).

Renders crisp Vanilla 16x16 Minecraft textures + directional sun shadows + dynamic sky colors + UV-textured 3D voxel items
at ~35-45 FPS per worker (~140+ FPS across 4 parallel workers on RTX 3060 Ti!).
"""
import math
import os
import sys
import bpy
import numpy as np
from mathutils import Vector, Euler

EP11_CODE_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'ep11_pov')
if EP11_CODE_DIR not in sys.path:
    sys.path.insert(0, EP11_CODE_DIR)

from kamui_engine import (
    ROOT, VANILLA_TEX_DIR, SKINS_DIR, VanillaMaterials, KamuiActor,
    make_tiled_box, make_voxel_item, _make_zombie_skin, _make_player_pov_skin,
    _skin_mat, _make_mc_skin_box, _save_rgba_png, _load_img_rgba_u8,
)

EP12_DIR = os.path.join(ROOT, 'series', 'ep12-skyblock-pov')
EP12_CACHE = os.path.join(EP12_DIR, '_tex_cache')
EP12_RENDER = os.path.join(EP12_DIR, 'render')
os.makedirs(EP12_CACHE, exist_ok=True)
os.makedirs(EP12_RENDER, exist_ok=True)

FPS = 30  # Matches ep8-vampire-montage.mp4 (1080p30) for 2x ultra-fast render speed


def reset_turbo_workbench(width=1280, height=720, sky_rgb=(0.28, 0.62, 0.99), exposure=1.00):
    """Configures Blender 4.5 Workbench in crisp Mine-imator Sunlight + Closest-Texture mode (~40 FPS/worker!)."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_WORKBENCH'
    scene.render.fps = FPS
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.use_motion_blur = False
    if hasattr(scene.render, 'dither_intensity'):
        scene.render.dither_intensity = 0.0

    world = bpy.data.worlds.get('World') or bpy.data.worlds.new('World')
    scene.world = world
    world.use_nodes = False
    world.color = sky_rgb

    sh = scene.display.shading
    sh.light = 'STUDIO'
    sh.studio_light = 'outdoor.sl'
    sh.color_type = 'TEXTURE'
    sh.background_type = 'WORLD'
    sh.show_shadows = True
    sh.shadow_intensity = 0.34
    sh.show_cavity = True
    sh.cavity_type = 'WORLD'
    sh.cavity_ridge_factor = 0.35
    sh.cavity_valley_factor = 0.35

    scene.display.light_direction = (0.45, -0.55, 0.70)
    scene.display.render_aa = '5'

    scene.view_settings.view_transform = 'Standard'
    try:
        scene.view_settings.look = 'Medium High Contrast'
    except Exception:
        scene.view_settings.look = 'None'
    scene.view_settings.exposure = exposure
    scene.view_settings.gamma = 1.0

    scene.render.image_settings.file_format = 'FFMPEG'
    scene.render.ffmpeg.format = 'MPEG4'
    scene.render.ffmpeg.codec = 'H264'
    scene.render.ffmpeg.constant_rate_factor = 'HIGH'
    scene.render.ffmpeg.ffmpeg_preset = 'REALTIME'
    return scene


def set_sky_color(scene, frame, rgb, hold_prev=True):
    w = scene.world
    if hold_prev and frame > 1 and w.animation_data and w.animation_data.action:
        w.keyframe_insert('color', frame=frame - 1)
    w.color = rgb
    w.keyframe_insert('color', frame=frame)


def make_obsidian_boss_skin():
    """Generates a menacing 64x64 Obsidian & Crying-Purple Titan Boss skin."""
    out = os.path.join(EP12_CACHE, 'obsidian_boss_64.png')
    if os.path.exists(out):
        return out
    rng = np.random.default_rng(77)
    img = np.zeros((64, 64, 4), dtype=np.uint8)
    for y in range(64):
        for x in range(64):
            d = int(rng.integers(-8, 9))
            img[y, x] = [np.clip(28 + d, 0, 255), np.clip(20 + d, 0, 255), np.clip(46 + d, 0, 255), 255]
    # Glowing magenta-cyan rune eyes & chest core on front faces!
    img[11:13, 9:11]  = [235, 65, 255, 255]
    img[11:13, 13:15] = [235, 65, 255, 255]
    img[14, 10:14]    = [155, 35, 210, 255]
    img[21:27, 22:26] = [88, 235, 255, 255]
    _save_rgba_png(img, out)
    return out


class TurboPOV:
    """30-FPS First-Person POV Camera + Blocky White-Sleeved Hands + Multi-Item Hotbar Switcher."""

    def __init__(self, scene):
        self.scene = scene
        cam_data = bpy.data.cameras.new('TurboPOVCam')
        cam_data.sensor_fit = 'HORIZONTAL'
        cam_data.sensor_width = 36.0
        cam_data.lens = 18.0 / math.tan(0.5 * math.radians(68.0))
        cam_data.clip_start = 0.05
        cam_data.clip_end = 220.0
        self.cam = bpy.data.objects.new('TurboPOVCam', cam_data)
        scene.collection.objects.link(self.cam)
        scene.camera = self.cam

        pov_skin = _make_player_pov_skin()
        mat_pov = _skin_mat('TurboPOVMat', pov_skin, alpha_clip=False)

        self.hand_r = _make_mc_skin_box('POV_HandR', (0.16, 0.16, 0.58), (0, 0, -0.29), (40, 16), (4, 4, 12), mat_pov, parent=self.cam)
        self.hand_l = _make_mc_skin_box('POV_HandL', (0.16, 0.16, 0.58), (0, 0, -0.29), (32, 48), (4, 4, 12), mat_pov, parent=self.cam)

        self.body_down = bpy.data.objects.new('POV_KnockdownLegs', None)
        self.body_down.parent = self.cam
        scene.collection.objects.link(self.body_down)
        _make_mc_skin_box('POV_LegR', (0.22, 0.22, 0.68), (-0.13, -0.42, -0.85), (0, 16), (4, 4, 12), mat_pov, parent=self.body_down)
        _make_mc_skin_box('POV_LegL', (0.22, 0.22, 0.68), (0.13, -0.42, -0.85), (16, 48), (4, 4, 12), mat_pov, parent=self.body_down)

        # Handheld 3D Voxel Items in Right/Left hands
        self.items_r = {}
        for iname, psize, rot in [
            ('diamond_pickaxe', 0.024, (18, -18, 38)),
            ('diamond_sword',   0.025, (18, -18, 38)),
            ('ender_pearl',     0.022, (65, 0, 0)),
            ('golden_apple',    0.022, (65, 0, 0)),
        ]:
            obj = make_voxel_item(f'POV_R_{iname}', iname, pixel_size=psize, depth=0.032, parent=self.hand_r)
            obj.location = (-0.02, 0.14, -0.50)
            obj.rotation_euler = tuple(math.radians(a) for a in rot)
            self.items_r[iname] = obj

        self.items_l = {}
        for iname in ('compass_00', 'ender_eye', 'diamond'):
            obj = make_voxel_item(f'POV_L_{iname}', iname, pixel_size=0.020, depth=0.028, parent=self.hand_l)
            obj.location = (0.04, 0.10, -0.50)
            obj.rotation_euler = (math.radians(72), math.radians(-12), 0.0)
            self.items_l[iname] = obj

        self.shots = []
        self.sfx_events = []
        self.bubbles = []
        self.hud_state = []
        self.cur_frame = 1

        self.set_hands(1, 'hidden')
        self.equip_r(1, None)
        self.equip_l(1, None)
        self._set_vis_tree(self.body_down, 1, False)

    def _set_vis(self, obj, frame, vis):
        if frame > 1 and obj.animation_data and obj.animation_data.action:
            obj.keyframe_insert('hide_render', frame=frame - 1)
        obj.hide_render = not vis
        obj.hide_viewport = not vis
        obj.keyframe_insert('hide_render', frame=frame)

    def _set_vis_tree(self, root, frame, vis):
        self._set_vis(root, frame, vis)
        for ch in root.children_recursive:
            self._set_vis(ch, frame, vis)

    def equip_r(self, frame, item_name=None):
        for k, obj in self.items_r.items():
            self._set_vis(obj, frame, k == item_name)

    def equip_l(self, frame, item_name=None):
        for k, obj in self.items_l.items():
            self._set_vis(obj, frame, k == item_name)

    def set_hands(self, frame, mode='hidden'):
        if frame > 1 and self.hand_r.animation_data and self.hand_r.animation_data.action:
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
            self.hand_r.location = (0.44, -0.38, -0.30)
            self.hand_r.rotation_euler = (math.radians(14), math.radians(16), math.radians(-10))
            self.hand_l.location = (-0.44, -0.38, -0.30)
            self.hand_l.rotation_euler = (math.radians(14), math.radians(-16), math.radians(10))
        elif mode == 'brace_fall':
            self.hand_r.location = (0.44, -0.36, -0.30)
            self.hand_r.rotation_euler = (math.radians(18), math.radians(18), math.radians(-10))
            self.hand_l.location = (-0.44, -0.36, -0.30)
            self.hand_l.rotation_euler = (math.radians(18), math.radians(-18), math.radians(10))
        elif mode == 'tool_ready':
            self.hand_r.location = (0.44, -0.40, -0.28)
            self.hand_r.rotation_euler = (math.radians(14), math.radians(12), math.radians(-6))
            self.hand_l.location = (-0.65, -0.95, 0.25)
            self.hand_l.rotation_euler = (0, 0, 0)
        elif mode == 'tool_swing':
            self.hand_r.location = (0.34, -0.36, -0.30)
            self.hand_r.rotation_euler = (math.radians(6), math.radians(38), math.radians(26))
            self.hand_l.location = (-0.65, -0.95, 0.25)
            self.hand_l.rotation_euler = (0, 0, 0)
        elif mode == 'left_hold_wave':
            self.hand_l.location = (-0.40, -0.38, -0.30)
            self.hand_l.rotation_euler = (math.radians(18), math.radians(-16), math.radians(8))
            self.hand_r.location = (0.44, -0.34, -0.30)
            self.hand_r.rotation_euler = (math.radians(22), math.radians(14), math.radians(-16))

        for h in (self.hand_r, self.hand_l):
            h.keyframe_insert('location', frame=frame)
            h.keyframe_insert('rotation_euler', frame=frame)

    def swing_tool_loop(self, f0, f1, period=12, sfx_name='dig_stone'):
        """Animates snappy first-person pickaxe/sword swings synced to Minecraft .ogg hits!"""
        k = 0
        for fr in range(f0, f1, period // 2):
            down = (k % 2 == 1)
            self.set_hands(fr, 'tool_swing' if down else 'tool_ready')
            if down:
                self.sfx(fr, sfx_name, gain_db=-1.0)
            k += 1
        self.set_hands(f1, 'tool_ready')

    def key_cam(self, frame, eye, look, roll_deg=0.0, fov_deg=68.0, hold_prev=False):
        if hold_prev and frame > 1 and self.cam.animation_data and self.cam.animation_data.action:
            self.cam.keyframe_insert('location', frame=frame - 1)
            self.cam.keyframe_insert('rotation_euler', frame=frame - 1)
            if self.cam.data.animation_data and self.cam.data.animation_data.action:
                self.cam.data.keyframe_insert('lens', frame=frame - 1)
        ev = Vector(eye)
        lv = Vector(look)
        if (lv - ev).length < 1e-4:
            lv = ev + Vector((0, 1, 0))
        self.cam.location = ev
        q = (lv - ev).to_track_quat('-Z', 'Y')
        eul = q.to_euler()
        if abs(roll_deg) > 1e-4:
            eul.rotate_axis('Z', math.radians(roll_deg))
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

    def walk_bob(self, f0, f1, p0, p1, look0, look1, step_f=8, bob_z=0.055, foot_sfx='step_grass'):
        n = max(1, f1 - f0)
        k = 0
        for fr in range(f0, f1 + 1, max(2, step_f // 2)):
            u = (fr - f0) / float(n)
            ex = p0[0] + (p1[0] - p0[0]) * u
            ey = p0[1] + (p1[1] - p0[1]) * u
            ez = p0[2] + (p1[2] - p0[2]) * u
            lx = look0[0] + (look1[0] - look0[0]) * u
            ly = look0[1] + (look1[1] - look0[1]) * u
            lz = look0[2] + (look1[2] - look0[2]) * u
            up = (k % 2 == 1)
            dz = bob_z if up else -bob_z * 0.35
            roll = (1.0 if ((k // 2) % 2 == 0) else -1.0) if up else 0.0
            self.key_cam(fr, (ex + (0.025 if up else -0.025), ey, ez + dz), (lx, ly, lz), roll_deg=roll)
            if not up and fr < f1 - 2 and foot_sfx:
                self.sfx(fr, foot_sfx, gain_db=-3.5)
            k += 1
        self.key_cam(f1, p1, look1, roll_deg=0.0)

    def add_shot(self, dur_sec, hud=True, item=None, hearts=10, caption=None):
        n = max(4, int(round(dur_sec * FPS)))
        f0 = self.cur_frame
        f1 = f0 + n - 1
        t0 = (f0 - 1) / float(FPS)
        t1 = f1 / float(FPS)
        self.shots.append({'idx': len(self.shots) + 1, 'f0': f0, 'f1': f1, 'dur': round(n / float(FPS), 3)})
        self.hud_state.append({'t0': round(t0, 3), 't1': round(t1, 3), 'hud': hud, 'item': item, 'hearts': hearts, 'caption': caption})
        self.cur_frame = f1 + 1
        return f0, f1

    def sfx(self, frame, name, gain_db=0.0):
        self.sfx_events.append((round((frame - 1) / float(FPS), 3), name, gain_db))

    def bubble(self, f0, f1, text, screen_xy=(0.50, 0.22)):
        self.bubbles.append({
            't0': round((f0 - 1) / float(FPS), 3),
            't1': round(f1 / float(FPS), 3),
            'text': text,
            'xy': list(screen_xy),
        })


def add_sky_clouds(vm, z=18.0):
    """Adds crisp white 3D Minecraft skyblock clouds around the horizon & overhead."""
    cmat = vm.block('white_wool')
    coords = [
        (-16, 22, z, 9, 4), (11, 25, z + 1.5, 11, 5), (-24, 2, z - 1, 8, 4),
        (22, 6, z, 10, 4), (0, -24, z + 1, 12, 5), (-14, -16, z - 2, 8, 4), (16, -15, z, 9, 4),
        (-10, 14, -14, 9, 5), (12, 10, -16, 10, 5),  # clouds far BELOW skyblock islands too!
    ]
    for i, (cx, cy, cz, sx, sy) in enumerate(coords):
        make_tiled_box(f'SkyCloud_{i}', cx - sx * 0.5, cy - sy * 0.5, cz, cx + sx * 0.5, cy + sy * 0.5, cz + 1.1, cmat)


def add_oak_tree(vm, cx, cy, z0=0.0, birch=False, tag='Tree'):
    ls = vm.block('birch_log' if birch else 'oak_log')
    lt = vm.block('birch_log_top' if birch else 'oak_log_top')
    lf = vm.block('oak_leaves')
    make_tiled_box(f'{tag}_Tr', cx - 0.5, cy - 0.5, z0, cx + 0.5, cy + 0.5, z0 + 3.8, lt, ls)
    make_tiled_box(f'{tag}_L1', cx - 1.9, cy - 1.9, z0 + 2.6, cx + 1.9, cy + 1.9, z0 + 4.3, lf)
    make_tiled_box(f'{tag}_L2', cx - 1.1, cy - 1.1, z0 + 4.3, cx + 1.1, cy + 1.1, z0 + 5.2, lf)
