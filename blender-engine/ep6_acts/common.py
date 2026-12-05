"""Shared loader, reusable glossy Minecraft architectural sets, and Act render/audit runner for ep6-prison Blender movie."""
import importlib.util
import json
import math
import os
import sys
import types
import bpy

ROOT = r'E:\Манйкрафт Анимации Майзен'
EP6_DIR = os.path.join(ROOT, 'series', 'ep6-prison')
ACTS_OUT = os.path.join(EP6_DIR, 'render', 'blender_acts')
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
# Mikey's cell bars: exact bar positions, lever reach gap & breakable section
# ------------------------------------------------------------------
MIKEY_BARS_X0, MIKEY_BARS_X1, MIKEY_BARS_N = 0.45, 5.6, 14
MIKEY_BAR_SPACING = (MIKEY_BARS_X1 - MIKEY_BARS_X0) / MIKEY_BARS_N
MIKEY_BAR_XS = [MIKEY_BARS_X0 + i * MIKEY_BAR_SPACING for i in range(MIKEY_BARS_N + 1)]
# Gap 0 = XS[0]..XS[1] (0.487..0.780, right arm reaches lever cleanly!)
# Gap 1 = XS[1]..XS[2] (0.855..1.148, Mikey stands behind bars at x=1.002, y=0.39 -> head stays behind bars, ONLY popout eyes & right arm poke through!)
MIKEY_LEVER_STAND_X = (MIKEY_BAR_XS[1] + MIKEY_BAR_XS[2]) * 0.5
BAR_T = 0.075
# Crossbars leave a clean open window z=0.72..1.98 so Mikey's arm & popout eyes never touch a crossbar!
BAR_CROSS_ZS = [0.0, 0.72, 1.98, 2.80, 3.60, 4.40]
BREAK_BAR_IDX = (2, 3, 4)                 # vertical bars (x=1.19, 1.55, 1.92) that snap out on Shot 26 smash!
BREAK_X0, BREAK_X1 = 1.00, 2.10           # crossbar span that breaks out with them
BREAK_Z0, BREAK_Z1 = 0.72, 2.80           # vertical opening of the smash breach


def _build_mikey_bars(w, mats, broken=False):
    """Static part of Mikey's bars (batched); the breakable section is created separately as real animated objects."""
    metal = mats.iron_metal()
    dark = mats.dark_iron()
    h = BAR_T * 0.5
    for i, bx in enumerate(MIKEY_BAR_XS):
        if i in BREAK_BAR_IDX:
            w.box(bx - h, -h, 0.0, bx + h, h, BREAK_Z0, metal)       # snapped stub below the hole
            w.box(bx - h, -h, BREAK_Z1, bx + h, h, 4.4, metal)       # snapped stub above the hole
        else:
            w.box(bx - h, -h, 0.0, bx + h, h, 4.4, metal)
    hc = BAR_T * 0.44
    for bz in BAR_CROSS_ZS:
        if BREAK_Z0 < bz < BREAK_Z1:
            w.box(MIKEY_BARS_X0, -hc, bz - hc, BREAK_X0, hc, bz + hc, dark)
            w.box(BREAK_X1, -hc, bz - hc, MIKEY_BARS_X1, hc, bz + hc, dark)
        else:
            w.box(MIKEY_BARS_X0, -hc, bz - hc, MIKEY_BARS_X1, hc, bz + hc, dark)


def build_breakable_bars(mats, broken=False):
    """Creates the breakable bar section (root empty at hole center) + 4 bent/broken debris fragments."""
    from blender_engine.world import make_box
    from blender_engine.anim import anim_hide
    metal = mats.iron_metal()
    dark = mats.dark_iron()
    cx = (BREAK_X0 + BREAK_X1) * 0.5
    cz = (BREAK_Z0 + BREAK_Z1) * 0.5
    root = bpy.data.objects.new('BreakBars', None)
    root.location = (cx, 0.0, cz)
    bpy.context.scene.collection.objects.link(root)
    for i in BREAK_BAR_IDX:
        bx = MIKEY_BAR_XS[i]
        make_box(f'BreakBar_{i}', (bx - cx, 0.0, 0.0), (BAR_T, BAR_T, BREAK_Z1 - BREAK_Z0 - 0.02), metal, parent=root)
    for bz in BAR_CROSS_ZS:
        if BREAK_Z0 < bz < BREAK_Z1:
            make_box(f'BreakCross_{bz:.2f}', (0.0, 0.0, bz - cz), (BREAK_X1 - BREAK_X0, BAR_T * 0.88, BAR_T * 0.88), dark, parent=root)
    debris = []
    rest = [
        ((1.05, -0.78, 0.04), (0.0, 1.5708, 0.55), 0.95, metal),
        ((2.05, -1.05, 0.04), (0.0, 1.5708, -0.40), 0.78, metal),
        ((1.48, -1.85, 0.04), (0.0, 1.5708, 1.18), 0.86, dark),
        ((2.35, -0.58, 0.04), (0.0, 1.5708, 0.22), 0.64, metal),
    ]
    for k, (loc, rot, ln, m) in enumerate(rest):
        d = make_box(f'BarDebris_{k}', loc, (BAR_T, BAR_T, ln), m, rot=rot)
        d['rest_loc'] = loc
        d['rest_rot'] = rot
        debris.append(d)
    if broken:
        anim_hide(root, 1, False)
    else:
        for d in debris:
            anim_hide(d, 1, False)
    return root, debris


def animate_bar_break(root, debris, f_hit, fps, impact_xy=(1.45, -0.85)):
    """Physically snaps, bends outward, and shatters the bar section on impact, leaving a permanent breach hole!"""
    from blender_engine.anim import anim_hide
    from blender_engine.rig import apply_key_ease
    sec = lambda s: max(1, int(round(s * fps)))
    root.keyframe_insert('location', frame=max(1, f_hit - 1))
    root.keyframe_insert('rotation_euler', frame=max(1, f_hit - 1))
    root.keyframe_insert('scale', frame=max(1, f_hit - 1))
    # Bend outward violently on Mikey's impact
    root.location = (root.location.x, -0.26, root.location.z)
    root.rotation_euler = (0.55, 0.0, 0.12)
    root.scale = (0.94, 0.94, 0.78)
    root.keyframe_insert('location', frame=f_hit + sec(0.05))
    root.keyframe_insert('rotation_euler', frame=f_hit + sec(0.05))
    root.keyframe_insert('scale', frame=f_hit + sec(0.05))
    apply_key_ease(root, f_hit + sec(0.05), interp='QUART', easing='EASE_OUT')
    # Tear away with Mikey (transfers visually into Mikey's bar collar)
    root.location = (impact_xy[0], impact_xy[1], 1.45)
    root.rotation_euler = (1.35, 0.0, 0.35)
    root.scale = (0.28, 0.28, 0.28)
    root.keyframe_insert('location', frame=f_hit + sec(0.14))
    root.keyframe_insert('rotation_euler', frame=f_hit + sec(0.14))
    root.keyframe_insert('scale', frame=f_hit + sec(0.14))
    anim_hide(root, f_hit + sec(0.14) + 1, False)
    for k, d in enumerate(debris):
        rest_loc = tuple(d['rest_loc'])
        rest_rot = tuple(d['rest_rot'])
        start = (1.15 + 0.25 * k, -0.05, 1.1 + 0.35 * k)
        apex = ((start[0] + rest_loc[0]) * 0.5, (start[1] + rest_loc[1]) * 0.5, start[2] + 0.65)
        f_a = f_hit + sec(0.02)
        f_m = f_hit + sec(0.20 + 0.04 * k)
        f_l = f_hit + sec(0.42 + 0.05 * k)
        anim_hide(d, f_a, True)
        d.location = start; d.rotation_euler = (0.3 * k, 0.4, 0.2)
        d.keyframe_insert('location', frame=f_a); d.keyframe_insert('rotation_euler', frame=f_a)
        apply_key_ease(d, f_a, interp='QUAD', easing='EASE_OUT')
        d.location = apex; d.rotation_euler = (2.2 + k, 1.3, 1.5)
        d.keyframe_insert('location', frame=f_m); d.keyframe_insert('rotation_euler', frame=f_m)
        apply_key_ease(d, f_m, interp='QUAD', easing='EASE_IN')
        d.location = rest_loc; d.rotation_euler = rest_rot
        d.keyframe_insert('location', frame=f_l); d.keyframe_insert('rotation_euler', frame=f_l)
        apply_key_ease(d, f_l, interp='CONSTANT')


def build_lava_prison_block(mats, broken_bars=False):
    """1-to-1 Ligabka glossy white-tiled Cell Block A:
      - Hallway: x=-6..6, y=-6..0, z=0..4.5
      - JJ's Cell (left): x=-5.6..-0.4, y=0..5.2, z=0..4.5 (red bed, toilet, pink wall accent)
      - Mikey's Cell (right): x=0.4..5.6, y=0..5.2, z=0..4.5 (toilet, glowing lava window)
      - Center Pillar: x=-0.4..0.4, y=-0.1..5.2 (holds cobblestone Escape Lever on front y=-0.1!)
      - Iron Bars Wall along y=0.0 across both cells
      - Animated Pouring Lava Curtain behind bars + ceiling Lava Hatch
      - Overexposed Bright White Hallway Exit Doorway on right wall (x=5.6, y=-4.5..-2.7)
      - Wall Button on right hallway wall (x=5.5, y=-2.1, z=1.55)
    """
    be = load_engine()
    from blender_engine.render_setup import add_light
    from blender_engine.world import (
        VoxelWorld, make_box, make_prison_toilet, make_minecraft_bed,
        make_wall_button, make_lever, make_hinged_cell_door,
    )

    w = VoxelWorld(mats, 'PrisonBlockA')
    tile = mats.prison_tile()
    fl = mats.prison_floor()
    lava = mats.lava()
    glow = mats.bright_door_glow()
    pink_w = mats.block('pink_wool', roughness=0.68)

    # Floors & ceilings
    w.box(-6.5, -6.5, -0.5, 6.5, 5.8, 0.0, fl)
    w.box(-6.5, -6.5, 4.4, 6.5, 5.8, 4.9, tile)
    # Outer walls
    w.box(-6.2, -6.5, 0.0, -5.6, 5.8, 4.5, tile)  # West wall
    w.box(5.6, -6.5, 0.0, 6.2, 5.8, 4.5, tile)    # East wall
    w.box(-6.5, 5.2, 0.0, 6.5, 5.8, 4.5, tile)    # North back wall of cells
    w.box(-6.5, -6.6, 0.0, 6.5, -6.0, 4.5, tile)  # South back wall of hallway
    # Center dividing pillar between JJ's cell and Mikey's cell
    w.box(-0.45, -0.15, 0.0, 0.45, 5.2, 4.5, tile)

    # Glowing lava windows on Mikey's east wall + north cell walls!
    w.box(5.45, 1.2, 0.7, 5.62, 4.2, 2.7, lava)
    w.iron_bars_wall(5.32, 1.1, 0.6, 5.32, 4.3, 2.8, spacing=0.35)

    # Front Iron Bars across Mikey's cell (x=0.45..5.6, y=0.0) built bar-by-bar so a real section can BREAK OUT
    # (Act 1 Shot 26 smash) and stay as a hole afterwards; JJ's cell sides leave the doorway x=-3.6..-2.0
    _build_mikey_bars(w, mats, broken=broken_bars)
    w.iron_bars_wall(-5.6, 0.0, 0.0, -3.6, 0.0, 4.4, spacing=0.36)
    w.iron_bars_wall(-2.0, 0.0, 0.0, -0.45, 0.0, 4.4, spacing=0.36)
    w.iron_bars_wall(-3.6, 0.0, 2.65, -2.0, 0.0, 4.4, spacing=0.36)

    # Overexposed bright glowing white hallway exit doorway (ref_sheet_1 #12, ref_sheet_2 #42!)
    w.box(5.48, -4.6, 0.0, 5.64, -3.0, 2.85, glow)
    # Subtle cute pink Love-Prison rug inside JJ's cell!
    w.box(-4.8, 1.2, 0.005, -1.2, 4.4, 0.04, pink_w)
    w.build()

    # Breakable section of Mikey's bars + floor debris fragments (Shot 26 smash)
    break_bars, bar_debris = build_breakable_bars(mats, broken=broken_bars)

    # Interactive Props
    door = make_hinged_cell_door(mats, (-3.6, 0.0, 0.0), width=1.6, height=2.65, name='JJ_CellDoor')
    toilet_m = make_prison_toilet(mats, (3.6, 3.6, 0.0), rot_z=-0.15, name='Mikey_Toilet')
    toilet_j = make_prison_toilet(mats, (-4.8, 4.4, 0.0), rot_z=0.0, name='JJ_Toilet')
    bed_j = make_minecraft_bed(mats, (-2.6, 4.1, 0.0), rot_z=0.0, color='red', name='JJ_Bed')
    btn_root, btn_cap = make_wall_button(mats, (5.58, -1.85, 1.55), rot_z=math.pi * 0.5, name='Lava_Button')
    # Escape Lever mounted right on CenterPillar front-right corner (exact ref_sheet_2 #45-#46!)
    # Tilted toward Gap 0 so Mikey's right arm reaches cleanly through Gap 0 (0.49..0.78) while head stays BEHIND bars!
    lev_root, lev_piv = make_lever(mats, (0.42, -0.14, 1.24), rot_z=math.radians(-130.0), name='Escape_Lever')

    # Animated Ceiling Lava Trapdoor + Pouring Lava Curtain behind bars!
    lava_hatch = make_box('LavaHatch', (0.0, 0.28, 4.38), (1.3, 1.3, 0.14), lava)
    lava_curtain = make_box('LavaCurtain', (0.0, 0.25, 6.2), (10.6, 0.26, 3.8), lava)
    # Glowing lava strip on floor beside cells (revealed after lever fails!)
    lava_floor = make_box('LavaFloor', (-2.8, 0.35, -0.35), (4.6, 0.55, 0.20), lava)

    # Balanced dramatic cool-blue vs blazing golden-orange Ligabka interior lighting (zero blown-out white glare!)
    add_light('HallKey',  'AREA', (0.0, -3.2, 4.1), 125, (0.86, 0.94, 1.0), size=4.2, rot=(0.15, 0, 0))
    add_light('JJCellL',  'AREA', (-3.0, 2.6, 4.1), 125, (0.90, 0.95, 1.0), size=3.2)
    add_light('MikCellL', 'AREA', (3.0, 2.6, 4.1),  120, (0.88, 0.94, 1.0), size=3.2)
    add_light('LavaGlow1','POINT',(4.4, 2.6, 1.8),  145, (1.0, 0.46, 0.06), size=0.8)
    add_light('LavaGlow2','POINT',(0.0, -0.8, 2.0), 130, (1.0, 0.48, 0.08), size=1.0)
    add_light('DoorGlow', 'AREA', (5.1, -3.8, 1.6),  55, (1.0, 0.97, 0.92), size=2.0, rot=(0, -math.pi * 0.5, 0))

    # Semantic Collision Stage & Geometry-Derived Anchors (ZERO clipping!)
    from blender_engine.stage import Stage
    stage = Stage('PrisonBlockA')
    stage.add_collider('WestWall',      -6.2, -6.5, 0.0, -5.6,  5.8, 4.5, tags=('wall', 'opaque'))
    stage.add_collider('EastWallSouth',  5.6, -6.5, 0.0,  6.2, -4.6, 4.5, tags=('wall', 'opaque'))
    stage.add_collider('EastWallNorth',  5.6, -3.0, 0.0,  6.2,  5.8, 4.5, tags=('wall', 'opaque'))
    stage.add_collider('NorthWall',     -6.5,  5.2, 0.0,  6.5,  5.8, 4.5, tags=('wall', 'opaque'))
    stage.add_collider('SouthWall',     -6.5, -6.6, 0.0,  6.5, -6.0, 4.5, tags=('wall', 'opaque'))
    stage.add_collider('CenterPillar',  -0.45,-0.15,0.0,  0.45, 5.2, 4.5, tags=('pillar', 'opaque'))
    stage.add_collider('MikeyBars',      0.45,-0.06,0.0,  5.60, 0.06,4.4, tags=('bars',))
    stage.add_collider('JJBarsLeft',    -5.60,-0.06,0.0, -3.60, 0.06,4.4, tags=('bars',))
    stage.add_collider('JJBarsRight',   -2.00,-0.06,0.0, -0.45, 0.06,4.4, tags=('bars',))
    door_col = stage.add_collider('JJDoor', -3.60,-0.06,0.0, -2.00, 0.06, 2.65, tags=('door', 'bars'))
    stage.add_collider('MikeyToiletTank', 3.40, 3.90, 0.25, 3.85, 4.12, 1.10, tags=('prop', 'toilet'))
    stage.add_collider('JJToilet',       -5.15, 4.05, 0.0, -4.45, 4.85, 1.25, tags=('prop', 'toilet'))
    stage.add_collider('JJBed',          -3.10, 3.10, 0.0, -2.10, 5.10, 0.65, tags=('prop', 'bed'))

    # Exact Toilet Seat Anchor: hip sits ON the rim (world.TOILET_SEAT_LOCAL_Y), rotated by the toilet's rot_z
    from blender_engine.world import TOILET_SEAT_LOCAL_Y
    rz_t = -0.15
    seat_x = 3.6 - TOILET_SEAT_LOCAL_Y * math.sin(rz_t)
    seat_y = 3.6 + TOILET_SEAT_LOCAL_Y * math.cos(rz_t)
    stage.add_anchor('toilet_m.seat',     (seat_x, seat_y, 0.0), yaw=math.degrees(rz_t))
    stage.add_anchor('bed_j.sit',         (-2.60, 3.28, 0.04),   yaw=0.0)
    stage.add_anchor('button.stand_wolf', (4.42, -1.42, 0.0),    yaw=90.0, target=(5.42, -1.85, 1.55))
    stage.add_anchor('lever.reach_mikey', (1.005, 0.40, 0.0), yaw=0.0, target=(0.68, -0.34, 1.24))
    stage.add_anchor('lever.reach_hall',  (0.42, -1.05, 0.0),    yaw=180.0, target=(0.42, -0.52, 1.18))
    stage.add_anchor('hall_exit.inside',  (4.65, -3.80, 0.0),    yaw=90.0)
    stage.add_anchor('hall_exit.outside', (7.60, -3.80, 0.0),    yaw=90.0)
    stage.add_anchor('hall_exit.enter',   (4.45, -3.80, 0.0),    yaw=-90.0)
    stage.add_anchor('jj_cell.center',    (-2.80, 1.65, 0.0),    yaw=0.0)
    stage.add_anchor('jj_cell.bars',      (-2.80, 0.58, 0.0),    yaw=0.0)
    stage.add_anchor('jj_cell.left',      (-4.05, 1.75, 0.0),    yaw=22.0)
    stage.add_anchor('jj_cell.right',     (-1.55, 1.75, 0.0),    yaw=-22.0)
    stage.add_anchor('mikey_cell.center', (2.60, 1.65, 0.0),     yaw=0.0)
    stage.add_anchor('mikey_cell.bars',   (2.60, 0.58, 0.0),     yaw=0.0)
    stage.add_anchor('hall.center',       (0.0, -2.50, 0.0),     yaw=180.0)
    stage.add_anchor('hall.jj_front',     (-2.80, -1.75, 0.0),   yaw=180.0)
    stage.add_anchor('hall.mikey_front',  (2.60, -1.75, 0.0),    yaw=180.0)

    return {
        'door': door, 'door_col': door_col, 'toilet_m': toilet_m, 'toilet_j': toilet_j, 'bed_j': bed_j,
        'btn_cap': btn_cap, 'lev_piv': lev_piv,
        'break_bars': break_bars, 'bar_debris': bar_debris,
        'lava_hatch': lava_hatch, 'lava_curtain': lava_curtain, 'lava_floor': lava_floor,
        'stage': stage,
    }


def build_prison_cafeteria(mats):
    """Act 2B set: Glossy Minecraft Prison Cafeteria with Cake Tower, Dining Tables, Serving Counter, Pies, Trays & Lava Accent!"""
    load_engine()
    from blender_engine.render_setup import add_light
    from blender_engine.world import (
        VoxelWorld, make_box, make_giant_cake, make_giant_cookie, make_hinged_cell_door,
    )

    w = VoxelWorld(mats, 'PrisonCafeteria')
    tile = mats.prison_tile()
    fl = mats.prison_floor()
    qtz = mats.block('smooth_quartz', roughness=0.16, bump=0.04, specular=0.80)
    wood = mats.block('oak_planks', roughness=0.58)
    cherry = mats.block('cherry_planks', roughness=0.56)
    iron_dk = mats.dark_iron()
    lava = mats.lava()
    glow = mats.bright_door_glow()
    pink_w = mats.block('pink_wool', roughness=0.68)

    # Hall: x=-7.0..7.0, y=-6.2..6.6, z=0..4.6
    w.box(-7.5, -6.8, -0.5, 7.5, 7.2, 0.0, fl)
    w.box(-7.5, -6.8, 4.5, 7.5, 7.2, 5.0, tile)
    w.box(-7.6, -6.8, 0.0, -7.0, 7.2, 4.6, tile)  # West wall (vent entrance)
    w.box(7.0, -6.8, 0.0, 7.6, 7.2, 4.6, tile)    # East wall (exit to Laser Corridor)
    w.box(-7.5, 6.6, 0.0, 7.5, 7.2, 4.6, tile)    # North wall (behind serving counter)
    w.box(-7.5, -6.8, 0.0, 7.5, -6.2, 4.6, tile)  # South wall
    # Glossy quartz dining walkway + pink cafeteria stripes
    w.box(-6.6, -1.6, 0.005, 6.6, 1.4, 0.035, qtz)
    w.box(-6.6, 3.6, 0.005, 6.6, 4.3, 0.035, pink_w)
    # Glowing Lava Display Windows flanking north kitchen wall (keeps lava prison continuity!)
    w.box(-6.2, 6.45, 1.4, -3.2, 6.62, 3.4, lava)
    w.iron_bars_wall(-6.3, 6.32, 1.3, -3.1, 6.32, 3.5, spacing=0.38)
    w.box(3.2, 6.45, 1.4, 6.2, 6.62, 3.4, lava)
    w.iron_bars_wall(3.1, 6.32, 1.3, 6.3, 6.32, 3.5, spacing=0.38)
    # Long Cafeteria Serving Counter (y=4.8..6.2)
    w.box(-5.2, 4.8, 0.0, 5.2, 6.2, 0.95, wood)
    w.box(-5.3, 4.7, 0.95, 5.3, 6.25, 1.05, qtz)
    # Two Minecraft Cafeteria Dining Tables (x=-3.8 & x=3.6, y=-2.8..-1.2)
    for tx in (-3.6, 3.6):
        w.box(tx - 1.35, -3.1, 0.80, tx + 1.35, -1.5, 0.92, cherry)
        for lx in (tx - 1.15, tx + 1.15):
            for ly in (-2.9, -1.7):
                w.box(lx - 0.12, ly - 0.12, 0.0, lx + 0.12, ly + 0.12, 0.80, iron_dk)
        # Benches
        w.box(tx - 1.25, -3.85, 0.42, tx + 1.25, -3.35, 0.50, wood)
        w.box(tx - 1.25, -1.25, 0.42, tx + 1.25, -0.75, 0.50, wood)
    # West Vent Grate (where JJ & Mikey tumble in!) & East Glowing Exit Doorway!
    w.box(-7.04, -0.8, 0.2, -6.92, 0.8, 1.8, iron_dk)
    w.box(6.88, -1.0, 0.0, 7.06, 1.0, 2.85, glow)
    w.build()

    # Giant 3-Tier Cake Tower centerpiece on counter + Hide-Inside Mega Cake on floor!
    cake_b = make_giant_cake(mats, (0.0, 5.4, 1.06), scale=1.25, smashed=False, name='CafCakeBase')
    cake_t = make_giant_cake(mats, (0.0, 5.4, 1.72), scale=0.82, smashed=False, name='CafCakeTop')
    hide_cake = make_giant_cake(mats, (-0.4, 2.1, 0.0), scale=1.85, smashed=False, name='HideCake')
    hide_splat = make_giant_cake(mats, (-0.4, 2.1, 0.0), scale=1.55, smashed=True, name='HideCakeSplat')
    # Flying Pies & Giant Cookies for Food Fight!
    frost = mats.solid('PieFrost', (0.98, 0.94, 0.96), roughness=0.35)
    crust = mats.solid('PieCrust', (0.82, 0.54, 0.22), roughness=0.68)
    pie1 = make_box('FoodPie1', (-2.0, 5.3, 1.18), (0.58, 0.58, 0.22), frost)
    pie2 = make_box('FoodPie2', (2.0, 5.3, 1.18), (0.58, 0.58, 0.22), frost)
    pie3 = make_box('FoodPie3', (-3.2, 5.3, 1.18), (0.58, 0.58, 0.22), crust)
    cookie1 = make_giant_cookie(mats, (-1.8, 5.4, 1.08), scale=0.85, name='CafCookie1')
    cookie2 = make_giant_cookie(mats, (2.4, 5.4, 1.08), scale=0.85, name='CafCookie2')
    # Metallic Cafeteria Trays for floor-surfing escape!
    tray_m = mats.iron_metal()
    tray_jj = make_box('TrayJJ', (-3.6, -2.3, 0.95), (0.85, 1.15, 0.06), tray_m)
    tray_mk = make_box('TrayMK', (3.6, -2.3, 0.95), (0.85, 1.15, 0.06), tray_m)
    # Frosting face-splat pancake for Wolf Warden!
    splat_w = make_box('WolfFrostSplat', (0, 0, 0), (0.72, 0.14, 0.62), frost)
    door = make_hinged_cell_door(mats, (6.9, -1.0, 0.0), width=2.0, height=2.85, name='CafExitDoor')
    door.rotation_euler = (0, 0, math.pi * 0.5)

    for lx, ly in ((-3.5, -2.0), (3.5, -2.0), (0.0, 1.0), (-3.5, 4.2), (3.5, 4.2)):
        add_light(f'CafL_{lx}_{ly}', 'AREA', (lx, ly, 4.2), 125, (1.0, 0.97, 0.93), size=3.4)
    add_light('CafLavaL', 'POINT', (-4.6, 5.4, 2.3), 105, (1.0, 0.45, 0.10), size=0.9)
    add_light('CafLavaR', 'POINT', (4.6, 5.4, 2.3),  105, (1.0, 0.45, 0.10), size=0.9)
    add_light('CafDoorL', 'AREA', (6.2, 0.0, 1.6),    70, (1.0, 0.97, 0.92), size=2.2, rot=(0, -math.pi * 0.5, 0))
    from blender_engine.stage import Stage
    stage = Stage('PrisonCafeteria')
    stage.add_collider('WestWallS', -7.6, -6.8, 0.0, -7.0, -0.9, 4.6, tags=('wall', 'opaque'))
    stage.add_collider('WestWallN', -7.6,  0.9, 0.0, -7.0,  7.2, 4.6, tags=('wall', 'opaque'))
    stage.add_collider('EastWallS',  7.0, -6.8, 0.0,  7.6, -1.1, 4.6, tags=('wall', 'opaque'))
    stage.add_collider('EastWallN',  7.0,  1.1, 0.0,  7.6,  7.2, 4.6, tags=('wall', 'opaque'))
    stage.add_collider('NorthWall', -7.5,  6.6, 0.0,  7.5,  7.2, 4.6, tags=('wall', 'opaque'))
    stage.add_collider('SouthWall', -7.5, -6.8, 0.0,  7.5, -6.2, 4.6, tags=('wall', 'opaque'))
    stage.add_collider('ServingCounter', -5.3, 4.7, 0.0, 5.3, 6.25, 1.05, tags=('prop', 'counter'))
    stage.add_collider('TableLeft',  -4.95, -3.1, 0.0, -2.25, -1.5, 0.92, tags=('prop', 'table'))
    stage.add_collider('TableRight',  2.25, -3.1, 0.0,  4.95, -1.5, 0.92, tags=('prop', 'table'))
    stage.add_collider('HideCakeCol', -1.2, 1.3, 0.0, 0.4, 2.9, 0.95, tags=('prop', 'hide_cake'))
    stage.add_anchor('vent.in',       (-6.0, 0.0, 0.0),  yaw=90.0)
    stage.add_anchor('counter.front', (0.0, 3.85, 0.0),  yaw=180.0)
    stage.add_anchor('cake.hide',     (-0.4, 2.1, 0.0),  yaw=0.0)
    stage.add_anchor('exit.in',       (5.8, 0.0, 0.0),   yaw=90.0)
    stage.add_anchor('exit.out',      (8.2, 0.0, 0.0),   yaw=90.0)

    return {
        'cake_b': cake_b, 'cake_t': cake_t, 'hide_cake': hide_cake, 'hide_splat': hide_splat,
        'pie1': pie1, 'pie2': pie2, 'pie3': pie3, 'cookie1': cookie1, 'cookie2': cookie2,
        'tray_jj': tray_jj, 'tray_mk': tray_mk, 'splat_w': splat_w, 'door': door, 'stage': stage,
    }


def build_laser_corridor(mats):
    """Act 3 set: Glossy high-security Laser Hallway with crisscrossing neon pink Love Lasers, Slime Pad & High Switch!"""
    load_engine()
    from blender_engine.render_setup import add_light
    from blender_engine.world import VoxelWorld, make_box, make_lever, make_slime_block, make_wall_button

    w = VoxelWorld(mats, 'LaserCorridor')
    tile = mats.prison_tile()
    fl = mats.prison_floor()
    obs = mats.block('obsidian', roughness=0.25, metallic=0.15)
    glow = mats.bright_door_glow()
    pink_w = mats.block('pink_wool', roughness=0.65)

    # Long glossy hallway x=-3.6..3.6, y=-4..22, z=0..4.5
    w.box(-4.2, -4.5, -0.5, 4.2, 23.0, 0.0, fl)
    w.box(-4.2, -4.5, 4.4, 4.2, 23.0, 4.9, tile)
    w.box(-4.2, -4.5, 0.0, -3.6, 23.0, 4.5, tile)
    w.box(3.6, -4.5, 0.0, 4.2, 23.0, 4.5, tile)
    w.box(-4.2, -4.8, 0.0, 4.2, -4.2, 4.5, tile)
    w.box(-4.2, 22.2, 0.0, 4.2, 22.8, 4.5, tile)
    # Obsidian vertical tech ribs along walls every 4m
    for ry in (0, 4, 8, 12, 16, 20):
        w.box(-3.65, ry - 0.35, 0.0, -3.35, ry + 0.35, 4.4, obs)
        w.box(3.35, ry - 0.35, 0.0, 3.65, ry + 0.35, 4.4, obs)
    # Pink carpet runner & glowing exit doorway at far end y=22.1
    w.box(-1.2, -3.0, 0.005, 1.2, 21.5, 0.035, pink_w)
    w.box(-1.2, 22.05, 0.0, 1.2, 22.25, 2.85, glow)
    w.build()

    # Crisscrossing Neon Pink & Red Love Laser Beams!
    lasers = []
    l_pink = mats.neon_pink_laser()
    l_red = mats.neon_red_laser()
    specs = [
        (3.5, 1.05, 0.0, l_pink),
        (5.5, 1.45, 0.14, l_red),
        (7.5, 0.65, -0.10, l_pink),
        (9.5, 1.35, 0.0, l_pink),
        (11.5, 0.85, 0.16, l_red),
        (13.5, 1.55, -0.14, l_pink),
        (16.0, 1.05, 0.0, l_red),
        (16.0, 1.75, 0.0, l_pink),
    ]
    for i, (ly, lz, tilt, lm) in enumerate(specs):
        b = make_box(f'LaserBeam_{i}', (0.0, ly, lz), (7.1, 0.075, 0.075), lm, rot=(0, tilt, 0))
        lasers.append(b)

    slime = make_slime_block(mats, (-1.8, 14.5, 0.0), scale=1.05, name='LaserSlime')
    _, sw_cap = make_wall_button(mats, (3.55, 17.5, 2.65), rot_z=math.pi * 0.5, name='LaserOffBtn')
    _, lev_piv = make_lever(mats, (-3.55, 19.5, 1.35), rot_z=-math.pi * 0.5, name='DoorLev')

    for ly in (0, 6, 12, 18):
        add_light(f'CorL_{ly}', 'AREA', (0, ly, 4.1), 120, (0.94, 0.92, 1.0), size=3.4)
    add_light('PinkLaserGlow1', 'POINT', (0, 7.5, 1.6), 110, (1.0, 0.16, 0.56), size=1.0)
    add_light('PinkLaserGlow2', 'POINT', (0, 14.5, 1.6), 110, (1.0, 0.16, 0.56), size=1.0)
    add_light('ExitDoorGlow', 'AREA', (0, 21.4, 1.6), 75, (1.0, 0.97, 0.94), size=2.2, rot=(-math.pi * 0.5, 0, 0))
    from blender_engine.stage import Stage
    stage = Stage('LaserCorridor')
    stage.add_collider('WestWall',  -4.2, -4.5, 0.0, -3.6, 23.0, 4.5, tags=('wall', 'opaque'))
    stage.add_collider('EastWall',   3.6, -4.5, 0.0,  4.2, 23.0, 4.5, tags=('wall', 'opaque'))
    stage.add_collider('SouthWall', -4.2, -4.8, 0.0,  4.2, -4.2, 4.5, tags=('wall', 'opaque'))
    stage.add_collider('NorthWallL',-4.2, 22.2, 0.0, -1.2, 22.8, 4.5, tags=('wall', 'opaque'))
    stage.add_collider('NorthWallR', 1.2, 22.2, 0.0,  4.2, 22.8, 4.5, tags=('wall', 'opaque'))
    stage.add_collider('SlimeBlock',-2.35,13.95,0.0, -1.25,15.05,1.05, tags=('prop', 'slime'))
    stage.add_anchor('corridor.start', (0.0, -2.0, 0.0), yaw=180.0)
    stage.add_anchor('slime.top',     (-1.8, 14.5, 1.05), yaw=90.0)
    stage.add_anchor('exit.north',     (0.0, 21.0, 0.0), yaw=180.0)
    return {'lasers': lasers, 'slime': slime, 'sw_cap': sw_cap, 'lev_piv': lev_piv, 'stage': stage}


def build_guard_locker_room(mats):
    """Act 4 set: Guard Patrol Hall & Locker Room with pillars, Giant Cookie table, Stealth Boxes & Trap Lever!"""
    load_engine()
    from blender_engine.render_setup import add_light
    from blender_engine.world import VoxelWorld, make_box, make_giant_cookie, make_cardboard_box, make_lever, make_slime_block

    w = VoxelWorld(mats, 'GuardLockerRoom')
    tile = mats.prison_tile()
    fl = mats.prison_floor()
    stone = mats.block('stone_bricks', roughness=0.58)
    wood = mats.block('oak_planks', roughness=0.62)
    iron_dk = mats.dark_iron()
    glow = mats.bright_door_glow()

    w.box(-7.5, -6.5, -0.5, 7.5, 11.5, 0.0, fl)
    w.box(-7.5, -6.5, 4.4, 7.5, 11.5, 4.9, tile)
    w.box(-7.8, -6.5, 0.0, -7.2, 11.5, 4.5, stone)
    w.box(7.2, -6.5, 0.0, 7.8, 11.5, 4.5, stone)
    w.box(-7.5, 11.2, 0.0, 7.5, 11.8, 4.5, stone)
    w.box(-7.5, -6.8, 0.0, 7.5, -6.2, 4.5, stone)
    # Two chunky patrol pillars for Benny-Hill chase comedy!
    w.box(-3.5, 1.5, 0.0, -2.3, 2.7, 4.5, stone)
    w.box(2.3, 1.5, 0.0, 3.5, 2.7, 4.5, stone)
    # Row of metal guard lockers on west wall
    for ly in (-3.0, -1.6, -0.2, 4.6, 6.0):
        w.box(-7.1, ly, 0.0, -6.2, ly + 1.2, 2.6, iron_dk)
    # Guard break table on east side
    w.box(4.6, 4.4, 0.0, 6.6, 6.4, 0.85, wood)
    # Glowing exit door north center
    w.box(-1.1, 11.05, 0.0, 1.1, 11.25, 2.85, glow)
    w.build()

    cookie = make_giant_cookie(mats, (5.5, 5.3, 0.88), scale=1.15, name='GuardCookie')
    box_jj = make_cardboard_box(mats, (-4.5, -2.5, 0.0), name='StealthBoxJJ')
    box_mk = make_cardboard_box(mats, (-3.0, -2.8, 0.0), name='StealthBoxMK')
    box_trap = make_cardboard_box(mats, (0.0, 5.0, 5.5), name='DropBoxTrap')
    box_trap.scale = (1.35, 1.35, 1.35)
    _, lev_piv = make_lever(mats, (-2.25, 2.1, 1.35), rot_z=-math.pi * 0.5, name='TrapLever')
    slime = make_slime_block(mats, (4.8, -1.5, 0.0), scale=1.0, name='ChaseSlime')

    for lx, ly in ((-3.5, -2), (3.5, -2), (-3.5, 6), (3.5, 6), (0, 2)):
        add_light(f'GL_{lx}_{ly}', 'AREA', (lx, ly, 4.1), 118, (1.0, 0.96, 0.90), size=3.2)
    from blender_engine.stage import Stage
    stage = Stage('GuardLockerRoom')
    stage.add_collider('WestWall',   -7.8, -6.5, 0.0, -7.2, 11.5, 4.5, tags=('wall', 'opaque'))
    stage.add_collider('EastWall',    7.2, -6.5, 0.0,  7.8, 11.5, 4.5, tags=('wall', 'opaque'))
    stage.add_collider('SouthWall',  -7.5, -6.8, 0.0,  7.5, -6.2, 4.5, tags=('wall', 'opaque'))
    stage.add_collider('NorthWallL', -7.5, 11.2, 0.0, -1.2, 11.8, 4.5, tags=('wall', 'opaque'))
    stage.add_collider('NorthWallR',  1.2, 11.2, 0.0,  7.5, 11.8, 4.5, tags=('wall', 'opaque'))
    stage.add_collider('PillarLeft', -3.5,  1.5, 0.0, -2.3,  2.7, 4.5, tags=('pillar', 'opaque'))
    stage.add_collider('PillarRight', 2.3,  1.5, 0.0,  3.5,  2.7, 4.5, tags=('pillar', 'opaque'))
    stage.add_collider('LockersS',   -7.1, -3.0, 0.0, -6.2,  1.0, 2.6, tags=('prop', 'locker'))
    stage.add_collider('LockersN',   -7.1,  4.6, 0.0, -6.2,  7.2, 2.6, tags=('prop', 'locker'))
    stage.add_collider('BreakTable',  4.6,  4.4, 0.0,  6.6,  6.4, 0.85, tags=('prop', 'table'))
    stage.add_anchor('lever.trap',   (-1.55, 2.1, 0.0), yaw=-90.0)
    stage.add_anchor('cookie.stand', (4.10, 5.3, 0.0),  yaw=90.0)
    stage.add_anchor('exit.north',   (0.0, 10.6, 0.0),  yaw=180.0)
    return {'cookie': cookie, 'box_jj': box_jj, 'box_mk': box_mk, 'box_trap': box_trap, 'lev_piv': lev_piv, 'slime': slime, 'stage': stage}


def build_pink_throne_room(mats):
    """Act 5 set: Dark Love JJ Sister's Grand Pink Throne Room + Glowing Heart Monument + Golden Key Pedestal + Cake Table!"""
    load_engine()
    from blender_engine.render_setup import add_light
    from blender_engine.world import VoxelWorld, make_box, make_heart_3d, make_golden_key, make_giant_cake

    w = VoxelWorld(mats, 'PinkThroneRoom')
    qtz = mats.block('smooth_quartz', roughness=0.18, bump=0.04, specular=0.80)
    pink_w = mats.block('pink_wool', roughness=0.68)
    obs = mats.block('obsidian', roughness=0.25, metallic=0.12)
    gold = mats.block('gold_block', roughness=0.22, metallic=0.75)
    wood = mats.block('cherry_planks', roughness=0.58)

    w.box(-8.5, -7.5, -0.5, 8.5, 10.5, 0.0, qtz)
    w.box(-8.5, -7.5, 5.4, 8.5, 10.5, 5.9, qtz)
    w.box(-8.8, -7.5, 0.0, -8.2, 10.5, 5.5, qtz)
    w.box(8.2, -7.5, 0.0, 8.8, 10.5, 5.5, qtz)
    w.box(-8.5, 10.2, 0.0, 8.5, 10.8, 5.5, obs)
    w.box(-8.5, -7.8, 0.0, 8.5, -7.2, 5.5, qtz)
    # Pink royal carpet runway + raised throne dais
    w.box(-1.8, -6.5, 0.005, 1.8, 8.5, 0.04, pink_w)
    w.box(-3.2, 5.5, 0.0, 3.2, 9.8, 0.55, obs)
    w.box(-1.2, 7.6, 0.55, 1.2, 9.2, 1.35, pink_w)  # Throne seat
    w.box(-1.2, 8.9, 1.35, 1.2, 9.4, 3.25, pink_w)  # Throne backrest
    # Gold columns flanking throne
    for px in (-4.8, 4.8):
        for py in (-2.0, 3.5, 8.0):
            w.box(px - 0.55, py - 0.55, 0.0, px + 0.55, py + 0.55, 5.4, obs)
            w.box(px - 0.65, py - 0.65, 0.0, px + 0.65, py + 0.65, 0.45, gold)
    # Golden key pedestal right side & Cake banquet table left side
    w.box(3.4, 1.2, 0.0, 4.4, 2.2, 1.15, gold)
    w.box(-6.6, 0.5, 0.0, -4.4, 2.8, 0.90, wood)
    w.build()

    # Giant glowing 3D Neon Pink Heart Monument behind throne!
    big_heart = make_heart_3d(mats, loc=(0.0, 9.6, 3.7), scale=3.2, color=(1.0, 0.04, 0.42), emission=2.6, name='ThroneBigHeart')
    key = make_golden_key(mats, loc=(3.9, 1.7, 1.68), scale=1.15, name='ThroneGoldenKey')
    cake = make_giant_cake(mats, (-5.5, 1.6, 0.92), scale=1.15, smashed=False, name='ThroneCake')
    trapdoor = make_box('SecretTrapdoor', (0.0, -3.5, 0.04), (2.2, 2.2, 0.09), mats.block('oak_planks', roughness=0.6))
    # Dark pit illusion under trapdoor
    make_box('TrapPit', (0.0, -3.5, -0.02), (2.0, 2.0, 0.03), mats.solid('DarkPit', (0.02, 0.01, 0.02), roughness=0.9))

    for lx, ly in ((0, -3), (0, 3), (-5, 1.5), (5, 1.5), (0, 7.5)):
        add_light(f'ThrL_{lx}_{ly}', 'AREA', (lx, ly, 5.0), 145, (1.0, 0.90, 0.96), size=3.6)
    add_light('HeartMonumentL', 'POINT', (0, 7.5, 3.6), 175, (1.0, 0.14, 0.54), size=1.4)
    from blender_engine.stage import Stage
    stage = Stage('PinkThroneRoom')
    stage.add_collider('WestWall',  -8.8, -7.5, 0.0, -8.2, 10.5, 5.5, tags=('wall', 'opaque'))
    stage.add_collider('EastWall',   8.2, -7.5, 0.0,  8.8, 10.5, 5.5, tags=('wall', 'opaque'))
    stage.add_collider('NorthWall', -8.5, 10.2, 0.0,  8.5, 10.8, 5.5, tags=('wall', 'opaque'))
    stage.add_collider('SouthWall', -8.5, -7.8, 0.0,  8.5, -7.2, 5.5, tags=('wall', 'opaque'))
    for px in (-4.8, 4.8):
        for py in (-2.0, 3.5, 8.0):
            stage.add_collider(f'Col_{px}_{py}', px - 0.65, py - 0.65, 0.0, px + 0.65, py + 0.65, 5.4, tags=('pillar', 'opaque'))
    stage.add_collider('KeyPedestal', 3.4, 1.2, 0.0, 4.4, 2.2, 1.15, tags=('prop', 'pedestal'))
    stage.add_collider('CakeTable',  -6.6, 0.5, 0.0, -4.4, 2.8, 0.90, tags=('prop', 'table'))
    stage.add_collider('ThroneBack', -1.2, 8.85, 0.55, 1.2, 9.45, 3.25, tags=('prop', 'throne'))
    stage.add_anchor('throne.seat',  (0.0, 7.95, 0.62), yaw=0.0)
    stage.add_anchor('key.stand',    (2.85, 1.7, 0.0),  yaw=90.0)
    stage.add_anchor('cake.stand',   (-3.85, 1.6, 0.0), yaw=-90.0)
    stage.add_anchor('trapdoor.ctr', (0.0, -3.5, 0.0),  yaw=0.0)
    return {'big_heart': big_heart, 'key': key, 'cake': cake, 'trapdoor': trapdoor, 'stage': stage}


def build_lava_minecart_cavern(mats):
    """Act 6 set: Underground Volcanic Lava Cavern with glowing lava lake, stone bridge, rails, minecarts & TNT!"""
    load_engine()
    from blender_engine.render_setup import add_light, setup_world_lighting
    from blender_engine.world import VoxelWorld, make_box, make_minecart, make_tnt, make_slime_block

    setup_world_lighting(bpy.context.scene, mode='cavern')
    w = VoxelWorld(mats, 'LavaCavern')
    cob = mats.block('cobblestone', roughness=0.72)
    obs = mats.block('obsidian', roughness=0.28)
    lava = mats.lava()
    rail = mats.iron_metal()
    wood = mats.block('oak_planks', roughness=0.68)
    glow = mats.bright_door_glow()

    # Fiery emissive lava lake below z = -0.8!
    w.box(-10.0, -6.0, -1.6, 10.0, 44.0, -0.8, lava)
    # Rugged cave walls & ceiling (y=-6..42)
    w.box(-9.5, -6.0, -1.2, -7.2, 44.0, 7.0, cob)
    w.box(7.2, -6.0, -1.2, 9.5, 44.0, 7.0, cob)
    w.box(-9.5, -6.0, 6.4, 9.5, 44.0, 7.4, obs)
    # Hanging stalactites for ducking comedy!
    for sy in (8.0, 18.0, 29.0):
        w.box(-1.6, sy - 0.5, 2.35, 1.6, sy + 0.5, 6.5, cob)
    # Raised stone minecart bridge with dramatic broken lava gap at y=20..24!
    w.box(-1.5, -5.0, -1.0, 1.5, 20.0, 0.0, cob)
    w.box(-1.5, 24.0, -1.0, 1.5, 41.5, 0.0, cob)
    # Iron rails + wood ties along bridge!
    for rx in (-0.52, 0.52):
        w.box(rx - 0.05, -4.5, 0.0, rx + 0.05, 19.9, 0.08, rail)
        w.box(rx - 0.05, 24.1, 0.0, rx + 0.05, 41.0, 0.08, rail)
    for ty in range(-4, 41, 2):
        if 20 <= ty <= 23:
            continue
        w.box(-0.75, ty, 0.0, 0.75, ty + 0.25, 0.05, wood)
    # Cracked exit wall at y=41.5 with bright daylight glow behind it!
    w.box(-7.5, 41.5, -1.0, 7.5, 42.5, 6.5, cob)
    w.box(-2.2, 41.3, 0.0, 2.2, 41.6, 3.2, glow)
    w.build()

    cart_hero = make_minecart(mats, (0.0, 0.0, 0.08), pink=False, name='HeroCart')
    cart_sis = make_minecart(mats, (0.0, -3.5, 0.08), pink=True, name='SisterCart')
    tnt = make_tnt(mats, (0.0, 14.0, 0.08), scale=0.85, name='TrackTNT')
    # 3D cartoon explosion cloud (hidden until TNT boom!)
    boom_m = mats.solid('BoomCloud', (1.0, 0.55, 0.12), roughness=0.42, emission=2.6)
    boom = make_box('BoomCloud', (0.0, 16.0, 1.2), (1.65, 1.65, 1.65), boom_m)
    slime_pad = make_slime_block(mats, (3.2, 16.0, -0.4), scale=1.3, name='LavaSlimePad')

    for ly in (2, 14, 26, 38):
        add_light(f'CavTop_{ly}', 'AREA', (0, ly, 4.6), 340, (1.0, 0.90, 0.80), size=5.5)
    for ly in (0, 10, 20, 30, 39):
        lp = add_light(f'CavL_{ly}', 'POINT', (0, ly, 2.8), 260, (1.0, 0.58, 0.22), size=2.2)
        lp.data.use_shadow = False
    from blender_engine.stage import Stage
    stage = Stage('LavaCavern')
    stage.add_collider('CaveWest', -9.5, -6.0, -1.2, -7.2, 44.0, 7.0, tags=('wall', 'opaque'))
    stage.add_collider('CaveEast',  7.2, -6.0, -1.2,  9.5, 44.0, 7.0, tags=('wall', 'opaque'))
    stage.add_collider('ExitWallL',-7.5, 41.5, -1.0, -2.2, 42.5, 6.5, tags=('wall', 'opaque'))
    stage.add_collider('ExitWallR', 2.2, 41.5, -1.0,  7.5, 42.5, 6.5, tags=('wall', 'opaque'))
    return {'cart_hero': cart_hero, 'cart_sis': cart_sis, 'tnt': tnt, 'boom': boom, 'slime_pad': slime_pad, 'stage': stage}


def build_sunlit_courtyard(mats):
    """Acts 7 & 8 set: Vibrant sunlit Minecraft Prison Courtyard, Fortress Walls, Giant Escape Gate, Love Crystal & Picnic Cake!"""
    load_engine()
    from blender_engine.render_setup import add_light, setup_world_lighting
    from blender_engine.world import (
        VoxelWorld, make_box, make_hinged_cell_door, make_love_crystal,
        make_slime_block, make_tnt, make_giant_cake, make_golden_key,
    )

    setup_world_lighting(bpy.context.scene, mode='outdoor')
    w = VoxelWorld(mats, 'SunlitCourtyard')
    grass = mats.solid('BrightGrass', (0.34, 0.72, 0.20), roughness=0.78)
    stone = mats.block('stone_bricks', roughness=0.56)
    cob = mats.block('cobblestone', roughness=0.68)
    oak_l = mats.block('oak_log', roughness=0.75)
    leaves = mats.solid('CherryLeaves', (1.0, 0.62, 0.78), roughness=0.65)
    oak_lv = mats.solid('OakLeaves', (0.24, 0.58, 0.16), roughness=0.68)
    wood = mats.block('oak_planks', roughness=0.62)

    # Lush sunlit grass meadow + stone courtyard path
    w.box(-26, -18, -0.6, 26, 32, 0.0, grass)
    w.box(-2.8, -12, 0.005, 2.8, 28, 0.04, cob)
    # Medieval stone-brick Prison Fortress Wall along y=8 with towering central Escape Gate arch (x=-2.2..2.2, z=0..4.2)!
    w.box(-14, 7.5, 0.0, -2.2, 9.2, 6.0, stone)
    w.box(2.2, 7.5, 0.0, 14, 9.2, 6.0, stone)
    w.box(-2.6, 7.5, 4.2, 2.6, 9.2, 6.5, stone)
    # Flanking watchtowers
    for tx in (-6.5, 6.5):
        w.box(tx - 1.8, 6.8, 0.0, tx + 1.8, 10.2, 8.5, stone)
    # Pretty Minecraft trees outside & inside courtyard!
    for tx, ty, is_ch in ((-9.5, -2.0, True), (9.5, -1.0, False), (-7.5, 16.5, True), (8.0, 17.0, True), (-12, 12, False), (12, 13, False)):
        w.box(tx - 0.45, ty - 0.45, 0.0, tx + 0.45, ty + 0.45, 3.6, oak_l)
        w.box(tx - 1.8, ty - 1.8, 3.2, tx + 1.8, ty + 1.8, 5.4, leaves if is_ch else oak_lv)
    # Picnic table outside gate (y=17.5) for Act 8 Victory Cake!
    w.box(-1.6, 16.8, 0.0, 1.6, 18.6, 0.88, wood)
    w.build()

    gate_l = make_hinged_cell_door(mats, (-2.2, 8.3, 0.0), width=2.2, height=4.1, name='EscapeGateL')
    gate_r = make_hinged_cell_door(mats, (2.2, 8.3, 0.0), width=2.2, height=4.1, name='EscapeGateR')
    gate_r.rotation_euler = (0, 0, math.pi)
    crystal = make_love_crystal(mats, (0.0, 8.3, 7.3), scale=1.45, name='MegaLoveCrystal')
    slime = make_slime_block(mats, (-3.2, 1.8, 0.0), scale=1.15, name='CatapultSlime')
    tnt = make_tnt(mats, (-3.2, 1.8, 1.15), scale=0.82, name='CatapultTNT')
    cake = make_giant_cake(mats, (0.0, 17.7, 0.90), scale=1.35, smashed=False, name='VictoryCake')
    key = make_golden_key(mats, (0.0, 7.6, 1.8), scale=1.0, name='FinalKey')

    # Bright golden Minecraft sunlight + warm sky fill!
    add_light('Sun', 'SUN', (12, -14, 22), 3.6, (1.0, 0.96, 0.88), size=0.08, rot=(0.68, 0.22, 0.55))
    add_light('SkyFill', 'AREA', (0, 6, 14), 200, (0.78, 0.90, 1.0), size=14.0)
    add_light('CrystalGlow', 'POINT', (0, 7.6, 7.2), 180, (1.0, 0.14, 0.55), size=1.4)
    from blender_engine.stage import Stage
    stage = Stage('SunlitCourtyard')
    stage.add_collider('FortWallL', -14.0, 7.5, 0.0, -2.2, 9.2, 6.0, tags=('wall', 'opaque'))
    stage.add_collider('FortWallR',   2.2, 7.5, 0.0, 14.0, 9.2, 6.0, tags=('wall', 'opaque'))
    stage.add_collider('PicnicTable',-1.6, 16.8, 0.0, 1.6, 18.6, 0.88, tags=('prop', 'table'))
    for tx, ty in ((-9.5, -2.0), (9.5, -1.0), (-7.5, 16.5), (8.0, 17.0), (-12, 12), (12, 13)):
        stage.add_collider(f'Tree_{tx}_{ty}', tx - 0.5, ty - 0.5, 0.0, tx + 0.5, ty + 0.5, 3.6, tags=('prop', 'tree'))
    stage.add_anchor('gate.south', (0.0, 6.2, 0.0),  yaw=180.0)
    stage.add_anchor('gate.north', (0.0, 11.2, 0.0), yaw=180.0)
    stage.add_anchor('picnic.l',   (-2.35, 17.5, 0.0), yaw=75.0)
    stage.add_anchor('picnic.r',   (2.35, 17.5, 0.0),  yaw=-75.0)
    stage.add_anchor('picnic.f',   (0.0, 15.8, 0.0),   yaw=180.0)
    return {'gate_l': gate_l, 'gate_r': gate_r, 'crystal': crystal, 'slime': slime, 'tnt': tnt, 'cake': cake, 'key': key, 'stage': stage}


def apply_lip_sync(act_id, stage, fps=60):
    """Drives 3D character mouth shapes frame-by-frame from the real RMS syllable envelope of ElevenLabs dialogue WAVs."""
    manifest_p = os.path.join(EP6_DIR, 'voices', 'ep6_dialogue_manifest.json')
    if stage is None or not os.path.exists(manifest_p):
        return 0
    try:
        man = json.load(open(manifest_p, encoding='utf-8')).get(act_id, {})
    except Exception:
        return 0
    voices = man.get('voices', [])
    if not voices:
        return 0

    import wave
    import numpy as np

    actor_map = {}
    for info in getattr(stage, 'actors', []):
        ac = info['actor']
        nm = getattr(ac, 'name', '').lower()
        if nm == 'jj' or nm.startswith('jj'):
            actor_map['jj'] = ac
        elif 'mikey' in nm:
            actor_map['mikey'] = ac
        elif 'wolf' in nm:
            actor_map['wolf'] = ac
        elif 'sister' in nm:
            actor_map['sister'] = ac

    total_keys = 0
    step_fr = max(3, int(round(fps / 12.0)))  # ~12 Hz natural cartoon syllable animation
    for ev in voices:
        char = ev.get('char', '')
        wp = ev.get('wav', '')
        ac = actor_map.get(char)
        if ac is None or not getattr(ac, 'face', None) or not os.path.exists(wp):
            continue
        try:
            with wave.open(wp, 'rb') as wf:
                sr = wf.getframerate()
                ch = wf.getnchannels()
                raw = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
                if ch > 1:
                    raw = raw.reshape(-1, ch).mean(axis=1)
        except Exception:
            continue
        if len(raw) < 64:
            continue
        pk = float(np.max(np.abs(raw)) + 1e-6)
        raw = raw / pk

        t0 = float(ev.get('t', 0.0))
        dur = len(raw) / float(sr)
        f_start = max(1, int(round(t0 * fps)))
        f_end = max(f_start + step_fr, int(round((t0 + dur) * fps)))
        is_villain = char in ('wolf', 'sister')
        closed_m = 'angry' if char == 'wolf' else 'smile'
        prev_m = None
        alt = 0
        for fr in range(f_start, f_end, step_fr):
            rel = (fr - f_start) / float(fps)
            s0 = int(rel * sr)
            s1 = min(len(raw), int((rel + step_fr / float(fps)) * sr))
            if s1 <= s0:
                continue
            seg_rms = float(np.sqrt(np.mean(raw[s0:s1] ** 2)))
            if seg_rms > 0.24:
                m = 'evil_grin' if is_villain else ('scream' if alt % 2 == 0 else 'happy_open')
                alt += 1
            elif seg_rms > 0.08:
                m = 'gasp_o' if alt % 2 == 0 else 'happy_open'
                alt += 1
            else:
                m = closed_m
            if m != prev_m:
                ac.face.set_expression(fr, mouth=m)
                prev_m = m
                total_keys += 1
        ac.face.set_expression(f_end + 1, mouth=closed_m)
        total_keys += 1

    print(f'LIPSYNC_APPLIED: {act_id} lines={len(voices)} mouth_keys={total_keys}', flush=True)
    return total_keys


def save_and_render_act(act_id, director, music_tracks, width=1280, height=720, samples=6, render_video=True, stage=None):
    """Finalizes timeline, applies 3D lip-sync, validates 3D collision & camera occlusion via Stage, writes metadata JSON, and renders MP4."""
    apply_lip_sync(act_id, stage, fps=director.fps)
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

    stills = os.environ.get('ACT_STILLS', '').strip()
    if stills:
        # Fast verification mode: render only the requested frames to PNG (no video)
        scene = director.scene
        out_dir = os.environ.get('ACT_STILLS_DIR', os.path.join(ACTS_OUT, 'stills'))
        os.makedirs(out_dir, exist_ok=True)
        scene.render.resolution_x = width
        scene.render.resolution_y = height
        scene.eevee.taa_render_samples = samples
        scene.render.image_settings.file_format = 'PNG'
        for tok in stills.split(','):
            fr = int(tok)
            scene.frame_set(fr)
            for mk in sorted(scene.timeline_markers, key=lambda m: m.frame):
                if mk.frame <= fr and mk.camera is not None:
                    scene.camera = mk.camera
            scene.render.filepath = os.path.join(out_dir, f'{act_id}_f{fr:05d}.png')
            bpy.ops.render.render(write_still=True)
            print(f'ACT_STILL: {scene.render.filepath}', flush=True)
        return video_mp4, meta_json

    if render_video:
        scene = director.scene
        scene.render.resolution_x = width
        scene.render.resolution_y = height
        scene.eevee.taa_render_samples = samples
        scene.render.image_settings.file_format = 'FFMPEG'
        scene.render.ffmpeg.format = 'MPEG4'
        scene.render.ffmpeg.codec = 'H264'
        scene.render.ffmpeg.constant_rate_factor = 'HIGH'
        scene.render.filepath = video_mp4
        bpy.ops.render.render(animation=True)
        print(f'ACT_RENDERED: {video_mp4}', flush=True)
    return video_mp4, meta_json
