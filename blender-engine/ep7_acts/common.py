"""Shared Engine v3 loader, custom characters, animated 3D vehicles/props, and all 9 Sky-Obby sets for ep7-giant-obby."""
import importlib.util
import json
import math
import os
import random
import sys
import types
import bpy
from mathutils import Vector

ROOT = r'E:\Манйкрафт Анимации Майзен'
EP7_DIR = os.path.join(ROOT, 'series', 'ep7-giant-obby')
EP7_SKINS = os.path.join(EP7_DIR, 'skins')
ACTS_OUT = os.path.join(EP7_DIR, 'render', 'blender_acts')
os.makedirs(ACTS_OUT, exist_ok=True)


def load_engine():
    if 'blender_engine' in sys.modules:
        return sys.modules['blender_engine']
    pkg = types.ModuleType('blender_engine')
    pkg.__path__ = [os.path.join(ROOT, 'blender-engine')]
    sys.modules['blender_engine'] = pkg
    for mod in ('__init__', 'render_setup', 'world', 'rig', 'anim', 'stage', 'motion'):
        name = 'blender_engine' if mod == '__init__' else f'blender_engine.{mod}'
        spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, 'blender-engine', f'{mod}.py'))
        m = importlib.util.module_from_spec(spec)
        if mod == '__init__':
            m.__path__ = pkg.__path__
        sys.modules[name] = m
        spec.loader.exec_module(m)
    return sys.modules['blender_engine']


# ------------------------------------------------------------------
# Custom Cast Spawners (Giant Love Girl 2.85x, Tiny JJ 0.72x, Mikey, Cured Sister, Guards)
# ------------------------------------------------------------------

def spawn_tiny_jj(mats, name='TinyJJ', scale=0.72):
    load_engine()
    from blender_engine.rig import MinecraftCharacter
    skin = os.path.join(EP7_SKINS, 'jj.png')
    return MinecraftCharacter(
        name, skin, mats, style='jj', clean_mode='jj',
        has_hat=True, scale=scale, extras=['jj_hoodie'],
    )


def spawn_obby_mikey(mats, name='Mikey', scale=0.88):
    load_engine()
    from blender_engine.rig import MinecraftCharacter
    skin = os.path.join(EP7_SKINS, 'mikey.png')
    return MinecraftCharacter(
        name, skin, mats, style='mikey', clean_mode='mikey',
        has_hat=False, scale=scale, extras=['turtle_shell'],
    )


def spawn_giant_girl(mats, name='GiantGirl', scale=2.85):
    """5.7-meter GIANT Love Girl in sporty red-and-white hoodie with 3D hood, brown locks & glowing pink heart eyes!"""
    load_engine()
    from blender_engine.rig import MinecraftCharacter
    from blender_engine.world import make_box
    skin = os.path.join(EP7_SKINS, 'jj_sister_giant_love.png')
    ch = MinecraftCharacter(
        name, skin, mats, style='sister', clean_mode='none',
        has_hat=True, scale=scale, extras=['sister_hair'],
    )
    # Attach 3D sporty red-and-white hoodie hood matching o7b8c-ZP_hE (0:05, 1:17)!
    red_h = mats.solid(f'{name}_SportRed', (0.88, 0.08, 0.12), roughness=0.45)
    wht_h = mats.solid(f'{name}_SportWht', (0.98, 0.98, 1.00), roughness=0.35)
    for sgn, tag in ((-1, 'R'), (1, 'L')):
        hs = make_box(f'{name}_HoodS{tag}', (0, 0, 0), (0.06, 0.42, 0.56), red_h)
        ch._attach_world_extra(hs, 'head', (sgn * 0.285, 0.08, 1.75))
        wt = make_box(f'{name}_HoodTrim{tag}', (0, 0, 0), (0.065, 0.08, 0.56), wht_h)
        ch._attach_world_extra(wt, 'head', (sgn * 0.288, -0.14, 1.75))
    hb = make_box(f'{name}_HoodBack', (0, 0, 0), (0.60, 0.07, 0.56), red_h)
    ch._attach_world_extra(hb, 'head', (0.0, 0.295, 1.75))
    ht = make_box(f'{name}_HoodTop', (0, 0, 0), (0.60, 0.46, 0.06), red_h)
    ch._attach_world_extra(ht, 'head', (0.0, 0.08, 2.04))
    wt_top = make_box(f'{name}_HoodTrimTop', (0, 0, 0), (0.61, 0.09, 0.065), wht_h)
    ch._attach_world_extra(wt_top, 'head', (0.0, -0.14, 2.04))
    ch.face.set_expression(1, eye='hearts', mouth='evil_grin', fx='hearts')
    return ch


def spawn_cured_sister(mats, name='SisterCured', scale=1.0):
    load_engine()
    from blender_engine.rig import MinecraftCharacter
    skin = os.path.join(EP7_SKINS, 'jj_sister.png')
    ch = MinecraftCharacter(
        name, skin, mats, style='sister', clean_mode='none',
        has_hat=True, scale=scale, extras=['sister_hair'],
    )
    ch.face.set_expression(1, eye='normal', mouth='smile', fx='none')
    return ch


def spawn_temple_guard(mats, name='Guard', scale=1.05):
    load_engine()
    from blender_engine.rig import MinecraftCharacter
    skin = os.path.join(EP7_SKINS, 'guard.png')
    return MinecraftCharacter(
        name, skin, mats, style='guard', clean_mode='guard',
        has_hat=False, scale=scale, extras=['villager_nose', 'police_cap'],
    )


# ------------------------------------------------------------------
# Custom Animated 3D Vehicles, Props & Sky Atmosphere
# ------------------------------------------------------------------

def make_sky_clouds(mats, center_xy=(0.0, 8.0), z_high=11.5, z_low=-4.5, seed=7):
    """Puffy crisp Minecraft sky clouds above and far below floating Obby platforms."""
    load_engine()
    from blender_engine.world import VoxelWorld
    rng = random.Random(seed)
    w = VoxelWorld(mats, f'SkyClouds_{seed}')
    cld = mats.solid('CloudWhite', (0.97, 0.99, 1.0), roughness=0.75, emission=0.22)
    cx0, cy0 = center_xy
    # High clouds outside play corridor
    spots = [
        (-16, -8, z_high, 7, 5), (17, 2, z_high + 1.5, 8, 5),
        (-18, 18, z_high + 0.8, 8, 6), (18, 22, z_high + 2.0, 7, 6),
        (-14, 34, z_high + 1.2, 9, 5), (15, -14, z_high + 0.5, 6, 5),
        # Lower cloud bank far beneath obby abyss
        (-15, 6, z_low, 9, 7), (15, 12, z_low - 1.0, 9, 7),
        (0, 38, z_low - 1.5, 12, 7),
    ]
    for x, y, z, sx, sy in spots:
        bx, by = cx0 + x + rng.uniform(-0.8, 0.8), cy0 + y + rng.uniform(-0.8, 0.8)
        w.box(bx - sx * 0.5, by - sy * 0.5, z, bx + sx * 0.5, by + sy * 0.5, z + 1.1, cld)
        w.box(bx - sx * 0.32, by - sy * 0.32, z + 1.1, bx + sx * 0.32, by + sy * 0.32, z + 1.8, cld)
    w.build()
    return w


def make_race_car(mats, loc=(0, 0, 0), rot_z=0.0, name='RedRaceCar'):
    """Sporty Red Voxel Race Car (facing +Y when rot_z=0 so driving down +Y highway is intuitive!)."""
    load_engine()
    from blender_engine.world import make_box
    root = bpy.data.objects.new(name, None)
    root.location = loc
    root.rotation_euler = (0, 0, rot_z)
    bpy.context.scene.collection.objects.link(root)

    red = mats.solid('CarRed', (0.88, 0.07, 0.09), roughness=0.25, metallic=0.12)
    wht = mats.solid('CarStripe', (0.98, 0.99, 1.0), roughness=0.22)
    blk = mats.solid('CarBlack', (0.10, 0.11, 0.14), roughness=0.42)
    gls = mats.solid('CarGlass', (0.58, 0.88, 1.0), roughness=0.10, emission=0.30)
    hl  = mats.solid('CarHeadlight', (1.0, 0.95, 0.50), roughness=0.15, emission=2.2)

    # Facing +Y: front nose at +1.35, rear spoiler at -1.25, open driver cockpit at y=-0.10
    make_box(f'{name}_Chassis', (0, 0, 0.34), (1.56, 2.76, 0.38), red, parent=root)
    make_box(f'{name}_Hood',    (0, 0.86, 0.56), (1.48, 0.96, 0.16), red, parent=root)
    for sx in (-0.22, 0.22):
        make_box(f'{name}_Str{sx}', (sx, 0.86, 0.65), (0.15, 0.94, 0.03), wht, parent=root)
        make_box(f'{name}_StrB{sx}', (sx, -0.95, 0.54), (0.15, 0.72, 0.03), wht, parent=root)
    make_box(f'{name}_FBump',   (0, 1.42, 0.22), (1.64, 0.18, 0.20), blk, parent=root)
    make_box(f'{name}_RBump',   (0, -1.42, 0.22), (1.64, 0.18, 0.20), blk, parent=root)
    make_box(f'{name}_Glass',   (0, 0.38, 0.76), (1.28, 0.10, 0.38), gls, rot=(0.35, 0, 0), parent=root)
    make_box(f'{name}_SideL',   (-0.71, -0.15, 0.64), (0.14, 1.25, 0.28), red, parent=root)
    make_box(f'{name}_SideR',   ( 0.71, -0.15, 0.64), (0.14, 1.25, 0.28), red, parent=root)
    make_box(f'{name}_Seat',    (0, -0.62, 0.72), (0.96, 0.18, 0.50), blk, parent=root)
    for sx in (-0.52, 0.52):
        make_box(f'{name}_SpSt{sx}', (sx, -1.22, 0.72), (0.10, 0.16, 0.36), blk, parent=root)
        make_box(f'{name}_HL{sx}',   (sx, 1.40, 0.38), (0.28, 0.06, 0.15), hl, parent=root)
    make_box(f'{name}_Wing',    (0, -1.26, 0.92), (1.68, 0.32, 0.08), blk, parent=root)

    wheels = []
    for wx in (-0.83, 0.83):
        for wy in (-0.88, 0.88):
            wp = bpy.data.objects.new(f'{name}_WhPiv_{wx}_{wy}', None)
            wp.location = (wx, wy, 0.26)
            wp.parent = root
            bpy.context.scene.collection.objects.link(wp)
            make_box(f'{name}_Tire', (0, 0, 0), (0.24, 0.52, 0.52), blk, parent=wp)
            make_box(f'{name}_Hub',  (0.13 if wx > 0 else -0.13, 0, 0), (0.03, 0.24, 0.24), wht, parent=wp)
            wheels.append(wp)
    return {'root': root, 'wheels': wheels}


def animate_car_drive(car, f0, f1, p0, p1, yaw0=180.0, yaw1=180.0, pitch0=0.0, pitch1=0.0, roll0=0.0, roll1=0.0, spin_wheels=True):
    """Moves RedRaceCar smoothly from p0 -> p1 (note: car +Y nose corresponds to character yaw=180 -> rot_z=0 when yaw=180)."""
    load_engine()
    from blender_engine.rig import apply_key_ease
    root = car['root']
    rz0 = math.radians(yaw0 - 180.0)
    rz1 = math.radians(yaw1 - 180.0)
    root.location = p0
    root.rotation_euler = (math.radians(pitch0), math.radians(roll0), rz0)
    root.keyframe_insert('location', frame=f0)
    root.keyframe_insert('rotation_euler', frame=f0)
    apply_key_ease(root, f0, interp='QUAD', easing='EASE_IN_OUT')

    root.location = p1
    root.rotation_euler = (math.radians(pitch1), math.radians(roll1), rz1)
    root.keyframe_insert('location', frame=f1)
    root.keyframe_insert('rotation_euler', frame=f1)
    apply_key_ease(root, f1, interp='LINEAR')

    if spin_wheels:
        dist = (Vector(p1) - Vector(p0)).length
        turns = max(1.5, dist / (2.0 * math.pi * 0.26))
        for wp in car['wheels']:
            wp.rotation_euler = (0, 0, 0)
            wp.keyframe_insert('rotation_euler', frame=f0)
            apply_key_ease(wp, f0, interp='LINEAR')
            wp.rotation_euler = (-turns * 2.0 * math.pi, 0, 0)
            wp.keyframe_insert('rotation_euler', frame=f1)
            apply_key_ease(wp, f1, interp='LINEAR')


def make_helicopter(mats, loc=(0, 0, 0), rot_z=0.0, name='RedHelicopter'):
    """Iconic Red Rescue Helicopter (nose facing +Y when rot_z=0, open side doors so JJ & Mikey are clearly visible!)."""
    load_engine()
    from blender_engine.world import make_box
    root = bpy.data.objects.new(name, None)
    root.location = loc
    root.rotation_euler = (0, 0, rot_z)
    bpy.context.scene.collection.objects.link(root)

    red = mats.solid('HeliRed', (0.86, 0.08, 0.10), roughness=0.28)
    wht = mats.solid('HeliWht', (0.98, 0.98, 1.00), roughness=0.24)
    blk = mats.solid('HeliBlk', (0.11, 0.12, 0.15), roughness=0.42)
    gls = mats.solid('HeliGls', (0.60, 0.88, 1.00), roughness=0.12, emission=0.28)

    # Skids & struts
    for sx in (-0.78, 0.78):
        make_box(f'{name}_Skid{sx}', (sx, 0.0, 0.08), (0.14, 2.75, 0.12), blk, parent=root)
        for sy in (-0.65, 0.65):
            make_box(f'{name}_Strut{sx}_{sy}', (sx * 0.92, sy, 0.25), (0.10, 0.10, 0.32), blk, parent=root)
    # Cabin floor, nose (+Y), roof, back (-Y)
    make_box(f'{name}_Floor', (0, 0.0, 0.42), (1.76, 2.36, 0.22), red, parent=root)
    make_box(f'{name}_Nose',  (0, 1.34, 0.70), (1.56, 0.54, 0.72), red, parent=root)
    make_box(f'{name}_NoseW', (0, 1.62, 0.62), (1.58, 0.05, 0.16), wht, parent=root)
    make_box(f'{name}_Wind',  (0, 1.15, 1.26), (1.48, 0.12, 0.54), gls, rot=(-0.28, 0, 0), parent=root)
    make_box(f'{name}_Roof',  (0, -0.05, 1.72), (1.72, 2.20, 0.20), red, parent=root)
    make_box(f'{name}_Back',  (0, -1.08, 1.08), (1.72, 0.22, 1.15), red, parent=root)
    for sx in (-0.78, 0.78):
        make_box(f'{name}_FPil{sx}', (sx, 0.96, 1.12), (0.13, 0.13, 1.05), blk, parent=root)
        make_box(f'{name}_SideW{sx}', (sx * 1.12, -0.05, 0.46), (0.04, 2.15, 0.14), wht, parent=root)
    # Tail boom (-Y) & fin
    make_box(f'{name}_Boom', (0, -2.35, 1.18), (0.46, 2.40, 0.42), red, parent=root)
    make_box(f'{name}_BoomW',(0, -2.35, 1.20), (0.48, 2.20, 0.12), wht, parent=root)
    make_box(f'{name}_Fin',  (0, -3.42, 1.56), (0.14, 0.52, 0.88), red, parent=root)
    make_box(f'{name}_Mast', (0, -0.05, 1.94), (0.20, 0.20, 0.28), blk, parent=root)

    # Spinning Main Rotor & Tail Rotor pivots
    main_rotor = bpy.data.objects.new(f'{name}_MainRotor', None)
    main_rotor.location = (0, -0.05, 2.10)
    main_rotor.parent = root
    bpy.context.scene.collection.objects.link(main_rotor)
    make_box(f'{name}_BladeX', (0, 0, 0), (4.50, 0.22, 0.05), blk, parent=main_rotor)
    make_box(f'{name}_BladeY', (0, 0, 0), (0.22, 4.50, 0.05), blk, parent=main_rotor)

    tail_rotor = bpy.data.objects.new(f'{name}_TailRotor', None)
    tail_rotor.location = (0.14, -3.45, 1.62)
    tail_rotor.parent = root
    bpy.context.scene.collection.objects.link(tail_rotor)
    make_box(f'{name}_TBladeZ', (0, 0, 0), (0.04, 0.12, 0.95), blk, parent=tail_rotor)
    make_box(f'{name}_TBladeY', (0, 0, 0), (0.04, 0.95, 0.12), blk, parent=tail_rotor)

    return {'root': root, 'main_rotor': main_rotor, 'tail_rotor': tail_rotor}


def animate_helicopter(heli, f0, f1, p0, p1, yaw0=180.0, yaw1=180.0, pitch0=0.0, pitch1=0.0, roll0=0.0, roll1=0.0, rotor_rps=5.5):
    load_engine()
    from blender_engine.rig import apply_key_ease
    root = heli['root']
    rz0 = math.radians(yaw0 - 180.0)
    rz1 = math.radians(yaw1 - 180.0)
    root.location = p0
    root.rotation_euler = (math.radians(pitch0), math.radians(roll0), rz0)
    root.keyframe_insert('location', frame=f0)
    root.keyframe_insert('rotation_euler', frame=f0)
    apply_key_ease(root, f0, interp='QUAD', easing='EASE_IN_OUT')

    root.location = p1
    root.rotation_euler = (math.radians(pitch1), math.radians(roll1), rz1)
    root.keyframe_insert('location', frame=f1)
    root.keyframe_insert('rotation_euler', frame=f1)
    apply_key_ease(root, f1, interp='LINEAR')

    dur = max(0.1, (f1 - f0) / 60.0)
    ang = rotor_rps * dur * 2.0 * math.pi
    mr, tr = heli['main_rotor'], heli['tail_rotor']
    mr.rotation_euler = (0, 0, 0); mr.keyframe_insert('rotation_euler', frame=f0)
    apply_key_ease(mr, f0, interp='LINEAR')
    mr.rotation_euler = (0, 0, ang); mr.keyframe_insert('rotation_euler', frame=f1)
    apply_key_ease(mr, f1, interp='LINEAR')

    tr.rotation_euler = (0, 0, 0); tr.keyframe_insert('rotation_euler', frame=f0)
    apply_key_ease(tr, f0, interp='LINEAR')
    tr.rotation_euler = (ang * 1.4, 0, 0); tr.keyframe_insert('rotation_euler', frame=f1)
    apply_key_ease(tr, f1, interp='LINEAR')


def make_wrench(mats, loc=(0, 0, 0), scale=1.0, name='IronWrench'):
    load_engine()
    from blender_engine.world import make_box
    root = bpy.data.objects.new(name, None)
    root.location = loc
    root.scale = (scale, scale, scale)
    bpy.context.scene.collection.objects.link(root)
    iron = mats.iron_metal()
    dark = mats.dark_iron()
    make_box(f'{name}_Hnd',  (0, 0, 0.24), (0.09, 0.07, 0.48), iron, parent=root)
    make_box(f'{name}_Base', (0, 0, 0.50), (0.26, 0.08, 0.09), iron, parent=root)
    make_box(f'{name}_JawL', (-0.09, 0, 0.60), (0.08, 0.08, 0.15), iron, parent=root)
    make_box(f'{name}_JawR', ( 0.09, 0, 0.60), (0.08, 0.08, 0.15), iron, parent=root)
    make_box(f'{name}_Pom',  (0, 0, 0.02), (0.14, 0.08, 0.09), dark, parent=root)
    return root


def make_emerald_blaster(mats, loc=(0, 0, 0), scale=1.0, name='EmeraldBlaster'):
    load_engine()
    from blender_engine.world import make_box
    root = bpy.data.objects.new(name, None)
    root.location = loc
    root.scale = (scale, scale, scale)
    bpy.context.scene.collection.objects.link(root)
    dark = mats.dark_iron()
    em_body = mats.solid('EmBody', (0.10, 0.58, 0.24), roughness=0.25, metallic=0.35)
    em_glow = mats.solid('EmGlow', (0.18, 1.00, 0.42), roughness=0.14, emission=2.4)
    make_box(f'{name}_Grip', (0, 0.04, 0.12), (0.11, 0.12, 0.26), dark, rot=(0.25, 0, 0), parent=root)
    make_box(f'{name}_Body', (0, -0.14, 0.28), (0.20, 0.52, 0.20), em_body, parent=root)
    make_box(f'{name}_Core', (0, -0.14, 0.30), (0.23, 0.26, 0.12), em_glow, parent=root)
    make_box(f'{name}_Brl',  (0, -0.48, 0.28), (0.13, 0.28, 0.13), em_glow, parent=root)
    make_box(f'{name}_Ring', (0, -0.63, 0.28), (0.21, 0.05, 0.21), em_glow, parent=root)
    return root


def make_trophy(mats, loc=(0, 0, 0), scale=1.0, name='GoldenTrophy'):
    load_engine()
    from blender_engine.world import make_box
    root = bpy.data.objects.new(name, None)
    root.location = loc
    root.scale = (scale, scale, scale)
    bpy.context.scene.collection.objects.link(root)
    gold = mats.solid('TrophyGold', (1.0, 0.84, 0.16), roughness=0.18, metallic=0.88, emission=0.35)
    dark = mats.dark_iron()
    gem  = mats.solid('TrophyGem', (0.20, 0.92, 1.0), roughness=0.14, emission=1.8)
    make_box(f'{name}_Ped', (0, 0, 0.08), (0.44, 0.44, 0.16), dark, parent=root)
    make_box(f'{name}_Stem',(0, 0, 0.32), (0.14, 0.14, 0.28), gold, parent=root)
    make_box(f'{name}_Cup', (0, 0, 0.60), (0.46, 0.46, 0.34), gold, parent=root)
    make_box(f'{name}_HL',  (-0.29, 0, 0.62), (0.11, 0.08, 0.22), gold, parent=root)
    make_box(f'{name}_HR',  ( 0.29, 0, 0.62), (0.11, 0.08, 0.22), gold, parent=root)
    make_box(f'{name}_Gem', (0, 0, 0.86), (0.18, 0.18, 0.18), gem, parent=root)
    return root


def make_finish_arch(mats, loc=(0.0, 20.0, 0.0), width=7.6, height=5.8, name='FinishArch'):
    """Checkered Black-and-White Minecraft Obby FINISH Arch Banner (exact 0:20 & 2:15 match!)."""
    load_engine()
    from blender_engine.world import VoxelWorld, make_comic_text
    w = VoxelWorld(mats, name)
    blk = mats.solid('ChkBlack', (0.08, 0.09, 0.12), roughness=0.40)
    wht = mats.solid('ChkWhite', (0.97, 0.98, 1.00), roughness=0.35)
    gold = mats.solid('ArchGold', (1.0, 0.82, 0.16), roughness=0.22, metallic=0.8)
    cx, cy, cz = loc
    hw = width * 0.5
    # Left & Right checkered pillars
    for sx in (-hw, hw):
        for iz in range(int(height)):
            m = blk if iz % 2 == 0 else wht
            w.box(cx + sx - 0.45, cy - 0.45, cz + iz, cx + sx + 0.45, cy + 0.45, cz + iz + 1.0, m)
    # Top checkered banner beam (2 rows of 1m checker tiles!)
    x_start = cx - hw - 0.45
    n_tiles = int(round((width + 0.9) / 0.85))
    tw = (width + 0.9) / n_tiles
    for row in (0, 1):
        for i in range(n_tiles):
            m = wht if (i + row) % 2 == 0 else blk
            w.box(x_start + i * tw, cy - 0.50, cz + height + row * 0.75,
                  x_start + (i + 1) * tw, cy + 0.50, cz + height + (row + 1) * 0.75, m)
    w.box(x_start - 0.1, cy - 0.55, cz + height + 1.50, x_start + width + 1.0, cy + 0.55, cz + height + 1.72, gold)
    w.build()
    # Bold 3D FINISH sign facing -Y (toward incoming runners!)
    txt = make_comic_text(mats, 'FINISH', (cx, cy - 0.62, cz + height + 0.75),
                          rot=(math.pi * 0.5, 0.0, 0.0), size=0.95, color=(1.0, 0.92, 0.22), name=f'{name}_Sign')
    return txt


def make_boost_ring(mats, loc=(0.0, 6.0, 0.0), width=4.6, height=3.8, name='BoostRing'):
    """Glowing Golden Obby Speed Ring (exact 2:15 match!)."""
    load_engine()
    from blender_engine.world import make_box
    root = bpy.data.objects.new(name, None)
    root.location = loc
    bpy.context.scene.collection.objects.link(root)
    gold = mats.solid('BoostGold', (1.0, 0.80, 0.10), roughness=0.16, emission=2.1)
    hw = width * 0.5
    make_box(f'{name}_L', (-hw, 0, height * 0.5), (0.36, 0.36, height), gold, parent=root)
    make_box(f'{name}_R', ( hw, 0, height * 0.5), (0.36, 0.36, height), gold, parent=root)
    make_box(f'{name}_T', (0, 0, height), (width + 0.36, 0.36, 0.36), gold, parent=root)
    return root


# ------------------------------------------------------------------
# 9 Sky-Obby 3D Architectural Sets + Semantic Stage Colliders
# ------------------------------------------------------------------

def _setup_sunny_sky(scene):
    load_engine()
    from blender_engine.render_setup import setup_world_lighting, add_light
    setup_world_lighting(scene, mode='outdoor')
    add_light('ObbySun', 'SUN', (14, -16, 26), 3.4, (1.0, 0.97, 0.90), size=0.08, rot=(0.65, 0.22, 0.50))
    add_light('SkyFill', 'AREA', (0, 8, 16), 195, (0.80, 0.91, 1.0), size=16.0, shadow=False)


def build_set_act1_start_pad(mats):
    """Act 1 Set: Sky-high light-grey tiled Starting Platform + Stone-brick guardrails + Potion Table + Race Car!"""
    load_engine()
    from blender_engine.world import VoxelWorld, make_box
    from blender_engine.stage import Stage
    _setup_sunny_sky(bpy.context.scene)
    make_sky_clouds(mats, (0, 10), seed=101)

    w = VoxelWorld(mats, 'SkyStartPad')
    tile = mats.block('smooth_stone', roughness=0.38, bump=0.04)
    wall = mats.block('stone_bricks', roughness=0.58)
    asph = mats.solid('AsphaltRoad', (0.20, 0.22, 0.26), roughness=0.48)
    wht  = mats.solid('RoadLine', (0.96, 0.97, 1.0), roughness=0.35)
    red  = mats.solid('CurbRed', (0.88, 0.12, 0.14), roughness=0.40)
    wood = mats.block('oak_planks', roughness=0.60)
    pink = mats.solid('GiantPotionPink', (1.0, 0.12, 0.58), roughness=0.14, emission=2.2)
    cyan = mats.solid('ShrinkPotionCyan', (0.14, 0.88, 1.0), roughness=0.14, emission=2.0)

    # Main starting terrace x=-8.5..8.5, y=-9.5..8.5
    w.box(-8.5, -9.5, -1.2, 8.5, 8.5, 0.0, tile)
    # Back backdrop wall on west side (-8.5) & low stone-brick guardrails (exact step_8.png 0:14!)
    w.box(-8.8, -9.5, 0.0, -8.0, -1.5, 6.2, tile)
    w.box(-8.5, -9.5, 0.0, 8.5, -8.9, 0.65, wall)
    w.box( 7.9, -9.5, 0.0, 8.5,  8.5, 0.65, wall)
    w.box(-8.5, -1.5, 0.0, -7.9, 8.5, 0.65, wall)
    # Outgoing Sky Obby Highway stretching north y=8.5..42!
    w.box(-4.2, 8.5, -0.8, 4.2, 42.0, 0.0, asph)
    for dy in range(10, 40, 4):
        w.box(-0.18, dy, 0.005, 0.18, dy + 2.0, 0.03, wht)
        w.box(-4.35, dy - 2, 0.0, -3.95, dy, 0.42, red)
        w.box(-4.35, dy, 0.0, -3.95, dy + 2, 0.42, wht)
        w.box( 3.95, dy - 2, 0.0,  4.35, dy, 0.42, red)
        w.box( 3.95, dy, 0.0,  4.35, dy + 2, 0.42, wht)
    # Potion table on east side (x=4.8, y=-3.2)
    w.box(4.0, -4.0, 0.0, 5.6, -2.4, 0.85, wood)
    w.build()

    make_finish_arch(mats, loc=(0.0, 39.0, 0.0), width=7.2, height=5.5, name='DistantFinish')
    pot_pink = make_box('PinkGiantPotion', (4.5, -3.2, 1.08), (0.34, 0.34, 0.44), pink)
    pot_cyan = make_box('CyanShrinkPotion', (5.1, -3.2, 1.04), (0.30, 0.30, 0.38), cyan)
    bell = make_box('StartBell', (-3.8, 7.6, 1.65), (0.48, 0.48, 0.44), mats.solid('BellGold', (1.0, 0.84, 0.14), roughness=0.2, metallic=0.85))
    make_box('BellPost', (-3.8, 7.6, 0.85), (0.18, 0.18, 1.70), wood)
    car = make_race_car(mats, loc=(2.2, 6.2, 0.0), rot_z=0.0, name='StartRaceCar')

    stage = Stage('SkyStartPad')
    stage.add_collider('BackBackdrop', -8.8, -9.5, 0.0, -8.0, -1.5, 6.2, tags=('wall', 'opaque'))
    stage.add_collider('PotionTable',   4.0, -4.0, 0.0,  5.6, -2.4, 0.85, tags=('prop', 'table'))
    return {'stage': stage, 'car': car, 'pot_pink': pot_pink, 'pot_cyan': pot_cyan, 'bell': bell}


def build_set_act2_highway(mats):
    """Act 2 Set: Sky Obby Highway + 3 Glowing Golden Boost Rings + Striped Orange-Yellow Mega Launch Ramp!"""
    load_engine()
    from blender_engine.world import VoxelWorld, make_box
    from blender_engine.stage import Stage
    _setup_sunny_sky(bpy.context.scene)
    make_sky_clouds(mats, (0, 16), seed=202)

    w = VoxelWorld(mats, 'SkyObbyHighway')
    asph = mats.solid('Asphalt2', (0.20, 0.22, 0.27), roughness=0.46)
    wht  = mats.solid('LineWht', (0.97, 0.98, 1.0), roughness=0.32)
    red  = mats.solid('RailRed', (0.88, 0.10, 0.12), roughness=0.38)
    org  = mats.solid('RampOrange', (1.0, 0.44, 0.06), roughness=0.34, emission=0.22)
    yel  = mats.solid('RampYellow', (1.0, 0.82, 0.08), roughness=0.32, emission=0.28)

    w.box(-4.8, -14.0, -0.8, 4.8, 28.0, 0.0, asph)
    for dy in range(-12, 28, 4):
        w.box(-0.18, dy, 0.006, 0.18, dy + 2.0, 0.03, wht)
        w.box(-4.8, dy, 0.0, -4.4, dy + 2.0, 0.48, red)
        w.box(-4.8, dy + 2.0, 0.0, -4.4, dy + 4.0, 0.48, wht)
        w.box( 4.4, dy, 0.0,  4.8, dy + 2.0, 0.48, red)
        w.box( 4.4, dy + 2.0, 0.0,  4.8, dy + 4.0, 0.48, wht)
    # Striped Orange-Yellow Mega Launch Ramp at y=26..38 rising z=0..3.6 (exact step_20_shot_5/6!)
    for step_i in range(12):
        ry0 = 26.0 + step_i * 1.0
        rz1 = (step_i + 1) * 0.30
        for lane, lm in ((-3.2, org), (-1.6, yel), (0.0, asph), (1.6, yel), (3.2, org)):
            w.box(lane - 0.8, ry0, 0.0, lane + 0.8, ry0 + 1.02, rz1, lm)
    w.build()

    rings = [
        make_boost_ring(mats, (0.0, 2.0, 0.0), name='BoostRing1'),
        make_boost_ring(mats, (0.0, 12.0, 0.0), name='BoostRing2'),
        make_boost_ring(mats, (0.0, 22.0, 0.0), name='BoostRing3'),
    ]
    car = make_race_car(mats, loc=(0.0, -10.0, 0.0), rot_z=0.0, name='HighwayCar')
    pink_bar = make_box('PinkRoadBlock', (1.4, 17.0, 0.55), (2.2, 0.55, 1.10), mats.solid('PinkBar', (1.0, 0.20, 0.62), roughness=0.35))

    stage = Stage('SkyObbyHighway')
    return {'stage': stage, 'car': car, 'rings': rings, 'pink_bar': pink_bar}


def build_set_act3_glass_bridge(mats):
    """Act 3 Set: Tempered Glass Obby Bridge (Cyan safe vs Pink shattering panes) + Swinging Pink Love-Hammers + Slime Pad!"""
    load_engine()
    from blender_engine.world import VoxelWorld, make_box, make_slime_block, make_heart_3d
    from blender_engine.stage import Stage
    _setup_sunny_sky(bpy.context.scene)
    make_sky_clouds(mats, (0, 12), seed=303)

    w = VoxelWorld(mats, 'GlassBridgeObby')
    tile = mats.block('smooth_stone', roughness=0.38)
    gold = mats.block('gold_block', roughness=0.25, metallic=0.7)
    iron = mats.dark_iron()

    # Island A (y=-10..-2) & Island B (y=14..28)
    w.box(-6.5, -10.0, -1.2, 6.5, -2.0, 0.0, tile)
    w.box(-6.5, 14.0, -1.2, 6.5, 28.0, 0.0, tile)
    # Bridge side support rails
    w.box(-3.3, -2.0, -0.35, -2.9, 14.0, 0.0, gold)
    w.box( 2.9, -2.0, -0.35,  3.3, 14.0, 0.0, gold)
    # Overhead hammer gantry frame on Island B (y=18.5 & y=22.0)
    for gy in (18.5, 22.0):
        w.box(-4.8, gy - 0.25, 0.0, -4.2, gy + 0.25, 4.8, iron)
        w.box( 4.2, gy - 0.25, 0.0,  4.8, gy + 0.25, 4.8, iron)
        w.box(-4.8, gy - 0.25, 4.5,  4.8, gy + 0.25, 5.0, iron)
    w.build()

    cyan_g = mats.solid('SafeGlass', (0.25, 0.90, 1.0), roughness=0.10, emission=0.35)
    pink_g = mats.solid('TrapGlass', (1.0, 0.22, 0.66), roughness=0.12, emission=0.40)
    break_panes = []
    safe_panes = []
    for idx, py in enumerate((-0.4, 3.2, 6.8, 10.4)):
        left_safe = (idx % 2 == 0)
        p_l = make_box(f'GlassL_{idx}', (-1.45, py + 1.4, -0.08), (2.4, 3.1, 0.16), cyan_g if left_safe else pink_g)
        p_r = make_box(f'GlassR_{idx}', ( 1.45, py + 1.4, -0.08), (2.4, 3.1, 0.16), pink_g if left_safe else cyan_g)
        if left_safe:
            safe_panes.append(p_l); break_panes.append(p_r)
        else:
            safe_panes.append(p_r); break_panes.append(p_l)

    # 2 Giant Swinging Pink Love-Hammers!
    hammers = []
    pink_h = mats.solid('HammerPink', (1.0, 0.12, 0.54), roughness=0.25, emission=0.8)
    for idx, gy in enumerate((18.5, 22.0)):
        piv = bpy.data.objects.new(f'HammerPiv_{idx}', None)
        piv.location = (0.0, gy, 4.6)
        bpy.context.scene.collection.objects.link(piv)
        make_box(f'HamRod_{idx}', (0, 0, -1.55), (0.18, 0.18, 3.1), iron, parent=piv)
        make_box(f'HamHead_{idx}', (0, 0, -3.15), (1.65, 0.95, 0.95), pink_h, parent=piv)
        ht = make_heart_3d(mats, (0, -0.52, -3.15), scale=0.85, emission=2.2, name=f'HamHrt_{idx}')
        ht.parent = piv
        hammers.append(piv)

    slime = make_slime_block(mats, (0.0, 25.8, 0.0), scale=1.35, name='IslandSlimePad')
    stage = Stage('GlassBridgeObby')
    return {'stage': stage, 'break_panes': break_panes, 'safe_panes': safe_panes, 'hammers': hammers, 'slime': slime}


def build_set_act4_sky_cage(mats):
    """Act 4 Set: Wide Sky Tiled Platform + Iron Bars Cage holding Mikey & Diamond Block + Lever + Red Helicopter!"""
    load_engine()
    from blender_engine.world import VoxelWorld, make_box, make_lever, make_hinged_cell_door, make_slime_block
    from blender_engine.stage import Stage
    _setup_sunny_sky(bpy.context.scene)
    make_sky_clouds(mats, (0, 6), seed=404)

    w = VoxelWorld(mats, 'SkyCagePlatform')
    tile = mats.block('smooth_stone', roughness=0.36, bump=0.04)
    wall = mats.block('stone_bricks', roughness=0.58)
    qtz  = mats.block('smooth_quartz', roughness=0.22)
    red  = mats.solid('HeliPadH', (0.88, 0.12, 0.14), roughness=0.35)

    # Main platform x=-9.5..9.5, y=-9.0..15.0 (exact 2:54 & 3:35 match!)
    w.box(-9.5, -9.0, -1.2, 9.5, 15.0, 0.0, tile)
    w.box(-9.5, 14.4, 0.0, 9.5, 15.0, 0.65, wall)
    # Iron Bars Cage on left-center (x=-5.2..-1.2, y=4.0..8.0, z=0..3.6) with front doorway at x=-3.8..-2.2, y=4.0!
    w.box(-5.3, 3.9, 3.6, -1.1, 8.1, 3.95, qtz)  # Cage roof
    w.iron_bars_wall(-5.2, 8.0, 0.0, -1.2, 8.0, 3.6, spacing=0.36)   # Back
    w.iron_bars_wall(-5.2, 4.0, 0.0, -5.2, 8.0, 3.6, spacing=0.36)   # Left
    w.iron_bars_wall(-1.2, 4.0, 0.0, -1.2, 8.0, 3.6, spacing=0.36)   # Right
    w.iron_bars_wall(-5.2, 4.0, 0.0, -3.8, 4.0, 3.6, spacing=0.36)   # Front L
    w.iron_bars_wall(-2.2, 4.0, 0.0, -1.2, 4.0, 3.6, spacing=0.36)   # Front R
    w.iron_bars_wall(-3.8, 4.0, 2.65, -2.2, 4.0, 3.6, spacing=0.36)  # Front top
    # Lever pillar at x=-0.2, y=2.6
    w.box(-0.55, 2.25, 0.0, 0.15, 2.95, 2.1, wall)
    # Helipad H markings on right side (x=4.5, y=4.5)
    w.box(2.2, 2.2, 0.005, 6.8, 6.8, 0.04, qtz)
    w.box(3.4, 3.2, 0.041, 3.8, 5.8, 0.06, red)
    w.box(5.2, 3.2, 0.041, 5.6, 5.8, 0.06, red)
    w.box(3.8, 4.3, 0.041, 5.2, 4.7, 0.06, red)
    w.build()

    cage_door = make_hinged_cell_door(mats, (-3.8, 4.0, 0.0), width=1.6, height=2.65, name='SkyCageDoor')
    _, lev_piv = make_lever(mats, (-0.2, 2.20, 1.05), rot_z=math.pi, name='CageReleaseLever')
    dia_mat = mats.solid('DiamondBlockGlow', (0.18, 0.92, 0.98), roughness=0.14, metallic=0.25, emission=1.1)
    diamond = make_box('PrizeDiamondBlock', (-4.2, 6.6, 0.45), (0.88, 0.88, 0.88), dia_mat)
    decoy_slime = make_slime_block(mats, (-3.0, 5.8, 6.8), scale=0.85, name='CageBonkSlime')
    heli = make_helicopter(mats, loc=(4.5, 4.5, 0.0), rot_z=0.0, name='RescueHeli')

    stage = Stage('SkyCagePlatform')
    stage.add_collider('CageBack',  -5.2, 7.9, 0.0, -1.2, 8.1, 3.6, tags=('bars',))
    stage.add_collider('CageLeft',  -5.3, 4.0, 0.0, -5.1, 8.0, 3.6, tags=('bars',))
    stage.add_collider('CageRight', -1.3, 4.0, 0.0, -1.1, 8.0, 3.6, tags=('bars',))
    stage.add_collider('LeverPost', -0.55, 2.25, 0.0, 0.15, 2.95, 2.1, tags=('pillar', 'opaque'))
    stage.add_anchor('lever.jj', (-0.20, 1.38, 0.0), yaw=180.0)
    return {
        'stage': stage, 'cage_door': cage_door, 'lev_piv': lev_piv,
        'diamond': diamond, 'decoy_slime': decoy_slime, 'heli': heli,
    }


def build_set_act5_cloud_canyon(mats):
    """Act 5 Set: High-Altitude Cloud Canyon + Giant Sky Spire where Giant Girl hurls Homing Love Hearts at Red Helicopter!"""
    load_engine()
    from blender_engine.world import VoxelWorld, make_heart_3d, make_giant_cake
    from blender_engine.stage import Stage
    _setup_sunny_sky(bpy.context.scene)
    make_sky_clouds(mats, (0, 14), z_high=13.0, z_low=-2.2, seed=505)

    w = VoxelWorld(mats, 'CloudCanyonSky')
    stone = mats.block('stone_bricks', roughness=0.58)
    grass = mats.solid('SpireGrass', (0.32, 0.72, 0.22), roughness=0.72)
    gold  = mats.block('gold_block', roughness=0.25, metallic=0.75)

    # Giant Girl's Sky Tower Island at (x=0.0, y=24.0, top at z=0.0 so Giant Girl stands cleanly at z=0!)
    w.box(-5.5, 19.5, -8.0, 5.5, 28.5, -0.4, stone)
    w.box(-5.8, 19.2, -0.4, 5.8, 28.8, 0.0, grass)
    # Scenic side sky pillars outside flight path
    w.box(-12.5, 4.0, -9.0, -8.5, 8.0, 3.5, stone)
    w.box(-12.8, 3.7, 3.5, -8.2, 8.3, 4.1, gold)
    w.box( 8.5, 10.0, -9.0, 12.5, 14.0, 2.8, stone)
    w.box( 8.2,  9.7, 2.8, 12.8, 14.3, 3.4, gold)
    w.build()

    heli = make_helicopter(mats, loc=(0.0, -6.0, 3.2), rot_z=0.0, name='SkyHeli')
    hearts = [
        make_heart_3d(mats, (0, 20, 4), scale=1.65, emission=2.6, name='SkyHeartMissile1'),
        make_heart_3d(mats, (0, 20, 4), scale=1.85, emission=2.8, name='SkyHeartMissile2'),
        make_heart_3d(mats, (0, 20, 4), scale=2.10, emission=3.0, name='SkyHeartMissile3'),
    ]
    pie = make_giant_cake(mats, (0, 0, -9), scale=0.95, smashed=False, name='DroppedHeliCake')

    stage = Stage('CloudCanyonSky')
    return {'stage': stage, 'heli': heli, 'hearts': hearts, 'pie': pie}


def build_set_act6_mosaic_helipad(mats):
    """Act 6 Set: Patterned Mosaic Sky Helipad (exact 6:30–8:05 match!) + Crashed Helicopter + Smoke + Iron Wrench!"""
    load_engine()
    from blender_engine.world import VoxelWorld, make_box
    from blender_engine.stage import Stage
    _setup_sunny_sky(bpy.context.scene)
    make_sky_clouds(mats, (0, 6), z_high=12.5, z_low=-5.5, seed=606)

    w = VoxelWorld(mats, 'MosaicHelipad')
    stone = mats.block('cobblestone', roughness=0.68)
    brick = mats.solid('TerracottaCoral', (0.86, 0.42, 0.34), roughness=0.55)
    slate = mats.solid('MosaicSlate', (0.48, 0.56, 0.68), roughness=0.46)
    cream = mats.solid('MosaicCream', (0.92, 0.88, 0.80), roughness=0.45)
    grass = mats.solid('ValleyGrass', (0.28, 0.64, 0.20), roughness=0.80)

    # Distant green valley floor far below at z=-8.5 for authentic aerial parallax (exact 6:30!)
    w.box(-32.0, -24.0, -9.5, 32.0, 40.0, -8.5, grass)
    # Main Mosaic Sky Helipad Island x=-7.5..7.5, y=-7.5..9.5, z=0.0
    w.box(-7.5, -7.5, -1.8, 7.5, 9.5, -0.15, stone)
    for ix in range(-7, 7):
        for iy in range(-7, 9):
            m = brick if (ix + iy) % 3 == 0 else (slate if (ix - iy) % 2 == 0 else cream)
            w.box(ix, iy, -0.15, ix + 1.0, iy + 1.0, 0.0, m)
    # Neighboring Stepping Island behind at y=-19..-11 where Giant Girl lands!
    w.box(-6.0, -19.0, -1.8, 6.0, -11.0, 0.0, stone)
    # Exit stone bridge ahead at y=9.5..24.0
    w.box(-2.4, 9.5, -0.8, 2.4, 24.0, 0.0, stone)
    w.build()

    heli = make_helicopter(mats, loc=(-0.6, 1.2, 0.0), rot_z=0.22, name='CrashedHeli')
    wrench = make_wrench(mats, scale=0.95, name='JJWrench')
    crate = make_box('ToolCrate', (3.6, 2.2, 0.45), (0.92, 0.92, 0.90), mats.block('oak_planks', roughness=0.62))
    smoke_m = mats.solid('EngineSmoke', (0.32, 0.34, 0.38), roughness=0.85)
    smokes = [make_box(f'SmokePuff_{i}', (-0.6, 1.0, 2.0), (0.55, 0.55, 0.55), smoke_m) for i in range(3)]

    stage = Stage('MosaicHelipad')
    stage.add_collider('ToolCrate', 3.1, 1.7, 0.0, 4.1, 2.7, 0.90, tags=('prop', 'crate'))
    return {'stage': stage, 'heli': heli, 'wrench': wrench, 'crate': crate, 'smokes': smokes}


def build_set_act7_shrink_temple(mats):
    """Act 7 Set: Ancient Sky Temple Lab + Chalkboard Shrink Diagram + Guards + Stealth Box + Emerald Blaster Pedestal!"""
    load_engine()
    from blender_engine.world import VoxelWorld, make_box, make_cardboard_box, make_lever, make_slime_block
    from blender_engine.stage import Stage
    _setup_sunny_sky(bpy.context.scene)
    make_sky_clouds(mats, (0, 8), seed=707)

    w = VoxelWorld(mats, 'SkyShrinkTemple')
    grass = mats.solid('TempleGrass', (0.34, 0.74, 0.22), roughness=0.74)
    path  = mats.block('smooth_sandstone' if False else 'smooth_quartz', roughness=0.34)
    stone = mats.block('stone_bricks', roughness=0.58)
    gold  = mats.block('gold_block', roughness=0.22, metallic=0.80)
    wood  = mats.block('oak_planks', roughness=0.60)
    board_blk = mats.solid('ChalkBlack', (0.10, 0.14, 0.12), roughness=0.75)
    yel   = mats.solid('PixelBananaYel', (1.0, 0.88, 0.12), roughness=0.35, emission=0.4)
    em_c  = mats.solid('DiagramEmerald', (0.18, 0.96, 0.42), roughness=0.25, emission=1.2)

    # Courtyard x=-10..10, y=-9..17
    w.box(-10.0, -9.0, -1.2, 10.0, 17.0, 0.0, grass)
    w.box(-2.8, -9.0, 0.005, 2.8, 16.5, 0.04, path)
    # Ancient stone-brick colonnade along back & sides (exact 9:30 & 10:40 temple vibe!)
    for px in (-8.2, -4.5, 4.5, 8.2):
        w.box(px - 0.55, 13.5, 0.0, px + 0.55, 14.7, 5.2, stone)
    w.box(-9.0, 13.3, 4.8, 9.0, 14.9, 5.8, stone)
    # Chalkboard on left side (x=-5.2, y=3.2 — exact nod to 9:06!)
    w.box(-5.4, 3.1, 0.0, -5.2, 3.3, 1.2, wood)
    w.box(-3.6, 3.1, 0.0, -3.4, 3.3, 1.2, wood)
    w.box(-5.8, 3.05, 1.1, -3.0, 3.35, 3.1, wood)
    w.box(-5.6, 3.00, 1.25, -3.2, 3.06, 2.95, board_blk)
    # Pixel Banana + Shrink Arrow drawn on chalkboard!
    w.box(-5.1, 2.97, 1.75, -4.5, 3.01, 2.35, yel)
    w.box(-4.2, 2.97, 2.00, -3.6, 3.01, 2.15, em_c)
    # Golden Vault Pedestal at center-north (x=0.0, y=10.8) & Lever post on right (x=4.2, y=2.5)
    w.box(-0.65, 10.15, 0.0, 0.65, 11.45, 1.15, gold)
    w.box(3.85, 2.15, 0.0, 4.55, 2.85, 1.9, stone)
    w.build()

    blaster = make_emerald_blaster(mats, loc=(0.0, 10.8, 1.22), scale=1.15, name='TempleBlaster')
    box_mk = make_cardboard_box(mats, loc=(-2.2, -3.5, 0.0), name='TempleStealthBox')
    _, lev_piv = make_lever(mats, (3.82, 2.50, 1.05), rot_z=math.pi * 0.5, name='TempleTrapLever')
    slime = make_slime_block(mats, (0.0, 6.2, 0.0), scale=1.15, name='GuardTrapSlime')
    stick = make_box('PointerStick', (0, 0, 0.35), (0.05, 0.05, 0.85), wood)

    stage = Stage('SkyShrinkTemple')
    stage.add_collider('BlasterPedestal', -0.65, 10.15, 0.0, 0.65, 11.45, 1.15, tags=('prop', 'pedestal'))
    stage.add_collider('LeverPost', 3.85, 2.15, 0.0, 4.55, 2.85, 1.9, tags=('pillar', 'opaque'))
    stage.add_collider('Chalkboard', -5.8, 2.95, 0.0, -3.0, 3.40, 3.1, tags=('prop', 'board'))
    stage.add_anchor('lever.mikey', (2.95, 2.50, 0.0), yaw=90.0)
    return {
        'stage': stage, 'blaster': blaster, 'box_mk': box_mk,
        'lev_piv': lev_piv, 'slime': slime, 'stick': stick,
    }


def build_set_act8_finish_bridge(mats):
    """Act 8 Set: Final Checkered Runway + Pink Love Lasers + Team Slime Pad + Giant Girl Boss Showdown at FINISH Arch!"""
    load_engine()
    from blender_engine.world import VoxelWorld, make_box, make_slime_block, make_heart_3d
    from blender_engine.stage import Stage
    _setup_sunny_sky(bpy.context.scene)
    make_sky_clouds(mats, (0, 12), seed=808)

    w = VoxelWorld(mats, 'FinalFinishBridge')
    asph = mats.solid('FinalRoad', (0.18, 0.20, 0.25), roughness=0.42)
    wht  = mats.solid('FinalWhite', (0.97, 0.98, 1.0), roughness=0.32)
    pink = mats.solid('FinalPink', (1.0, 0.22, 0.62), roughness=0.38)
    gold = mats.block('gold_block', roughness=0.22, metallic=0.80)

    w.box(-6.2, -12.0, -1.2, 6.2, 26.0, 0.0, asph)
    # Pink & Gold royal runway stripes leading to FINISH arch at y=20!
    w.box(-2.0, -11.5, 0.005, 2.0, 25.0, 0.035, pink)
    for dy in range(-10, 24, 4):
        w.box(-6.2, dy, 0.0, -5.7, dy + 2.0, 0.55, gold)
        w.box( 5.7, dy, 0.0,  6.2, dy + 2.0, 0.55, gold)
        w.box(-0.2, dy, 0.036, 0.2, dy + 1.8, 0.05, wht)
    w.build()

    make_finish_arch(mats, loc=(0.0, 20.5, 0.0), width=8.2, height=6.2, name='BossFinishArch')
    l_pink = mats.neon_pink_laser()
    lasers = [
        make_box(f'BossLaser_{i}', (0.0, ly, lz), (11.2, 0.08, 0.08), l_pink)
        for i, (ly, lz) in enumerate(((-2.0, 0.85), (1.0, 1.45), (4.0, 0.75)))
    ]
    slime = make_slime_block(mats, (-3.4, 6.5, 0.0), scale=1.20, name='BossPassSlime')
    blaster = make_emerald_blaster(mats, scale=1.05, name='HeroBlaster')
    cure_beam = make_box('EmeraldCureBeam', (0, 10, 1.5), (0.42, 10.0, 0.42),
                         mats.solid('CureBeamMat', (0.18, 1.0, 0.45), roughness=0.1, emission=3.2))
    shock_heart = make_heart_3d(mats, (0, 14, 1.2), scale=2.2, emission=2.8, name='BossShockHeart')

    stage = Stage('FinalFinishBridge')
    return {
        'stage': stage, 'lasers': lasers, 'slime': slime,
        'blaster': blaster, 'cure_beam': cure_beam, 'shock_heart': shock_heart,
    }


def build_set_act9_podium_plaza(mats):
    """Act 9 Set: Sunlit FINISH Winner's Plaza + Gold/Silver/Bronze Podium + Trophy + Victory Cake + Giant Potion Gag!"""
    load_engine()
    from blender_engine.world import VoxelWorld, make_box, make_giant_cake
    from blender_engine.stage import Stage
    _setup_sunny_sky(bpy.context.scene)
    make_sky_clouds(mats, (0, 8), seed=909)

    w = VoxelWorld(mats, 'FinishPodiumPlaza')
    qtz   = mats.block('smooth_quartz', roughness=0.24)
    grass = mats.solid('PlazaGrass', (0.34, 0.74, 0.22), roughness=0.72)
    gold  = mats.block('gold_block', roughness=0.20, metallic=0.82)
    iron  = mats.block('iron_block', roughness=0.28, metallic=0.65)
    copp  = mats.solid('BronzeBlock', (0.82, 0.46, 0.20), roughness=0.30, metallic=0.70)
    wood  = mats.block('oak_planks', roughness=0.60)
    pink  = mats.solid('LeftoverGiantPotion', (1.0, 0.12, 0.58), roughness=0.12, emission=2.4)

    w.box(-11.0, -10.0, -1.2, 11.0, 18.0, 0.0, grass)
    w.box(-6.8, -8.0, 0.005, 6.8, 14.5, 0.04, qtz)
    # Winner's Podium at y=9.5 (#1 Gold center z=0.85, #2 Silver left z=0.55, #3 Bronze right z=0.40)
    w.box(-1.1, 8.6, 0.0,  1.1, 10.6, 0.85, gold)
    w.box(-3.1, 8.6, 0.0, -1.1, 10.6, 0.55, iron)
    w.box( 1.1, 8.6, 0.0,  3.1, 10.6, 0.40, copp)
    # Celebration Banquet Table on right (x=4.6, y=3.5)
    w.box(3.4, 2.3, 0.0, 5.8, 4.7, 0.86, wood)
    w.build()

    make_finish_arch(mats, loc=(0.0, -2.5, 0.0), width=8.0, height=5.8, name='PlazaFinishArch')
    trophy = make_trophy(mats, loc=(0.0, 9.6, 0.86), scale=1.25, name='WinnerTrophy')
    cake = make_giant_cake(mats, loc=(4.6, 3.2, 0.88), scale=1.25, smashed=False, name='PlazaVictoryCake')
    potion = make_box('MikeyGiantPotion', (4.6, 4.25, 1.08), (0.34, 0.34, 0.44), pink)
    tape = make_box('FinishRedTape', (0.0, -2.5, 1.15), (7.2, 0.06, 0.18),
                    mats.solid('RedTape', (0.96, 0.12, 0.18), roughness=0.35, emission=0.4))

    stage = Stage('FinishPodiumPlaza')
    stage.add_collider('BanquetTable', 3.4, 2.3, 0.0, 5.8, 4.7, 0.86, tags=('prop', 'table'))
    return {'stage': stage, 'trophy': trophy, 'cake': cake, 'potion': potion, 'tape': tape}


# ------------------------------------------------------------------
# Act Validation, Metadata Export & 60 FPS EEVEE Next Renderer
# ------------------------------------------------------------------

def save_and_render_act(act_id, director, music_tracks, width=1280, height=720, samples=6, render_video=True, stage=None):
    n_frames = director.finalize()
    total_sec = n_frames / director.fps
    video_mp4 = os.path.join(ACTS_OUT, f'{act_id}_video.mp4')
    meta_json = os.path.join(ACTS_OUT, f'{act_id}_meta.json')

    val_res = None
    if stage is not None:
        val_res = stage.validate(director.scene, director, verbose=True)

    meta = {
        'act_id': act_id,
        'fps': director.fps,
        'frames': n_frames,
        'seconds': round(total_sec, 3),
        'shots': [{'idx': s['idx'], 'name': s['name'], 'f0': s['f0'], 'f1': s['f1'], 'dur': round(s['dur'], 3)} for s in director.shots],
        'music': music_tracks,
        'sfx': [(round(t, 3), n, g) for (t, n, g) in director.sfx_events],
        'stage_validate': {
            'ok': val_res['ok'],
            'clips': len(val_res['clips']),
            'overlaps': len(val_res['overlaps']),
            'cam_issues': len(val_res['cam_issues']),
            'teleports': len(val_res['teleports']),
        } if val_res is not None else None,
    }
    with open(meta_json, 'w', encoding='utf-8') as f:
        json.dump(meta, f, indent=1, ensure_ascii=False)
    print(f'ACT_META: {act_id} shots={len(director.shots)} frames={n_frames} sec={total_sec:.2f}s ({len(director.shots)/(total_sec/60):.1f} cuts/min)', flush=True)

    if render_video:
        scene = director.scene
        scene.render.resolution_x = width
        scene.render.resolution_y = height
        scene.eevee.taa_render_samples = samples
        scene.render.image_settings.file_format = 'FFMPEG'
        scene.render.ffmpeg.format = 'MPEG4'
        scene.render.ffmpeg.codec = 'H264'
        scene.render.ffmpeg.constant_rate_factor = 'HIGH'
        scene.render.ffmpeg.ffmpeg_preset = 'REALTIME'
        scene.render.filepath = video_mp4
        bpy.ops.render.render(animation=True)
        print(f'ACT_RENDERED: {video_mp4}', flush=True)
    return video_mp4, meta_json
