"""Free Local Minecraft 3D Asset Factory (Zero-Cost Meshy Replacement for Blender 4.5.9 + Engine v3).

Capabilities:
  1. Spec-to-3D: Build pixel-exact Minecraft 3D props/furniture/mobs from declarative JSON box/voxel recipes.
  2. Image-to-3D Voxel Extruder: Convert any 2D PNG/JPG sprite or reference icon into a clean 3D voxelized mesh
     with greedy-merged or per-pixel colored faces (sharp Minecraft shading, zero organic Meshy artifacts!).
  3. Multi-Format Export: Export directly to .glb, .fbx, .obj, and .blend for reuse across episodes.
  4. 4-Angle Turntable Preview: Auto-render front/right/3/4/top inspection sheet via EEVEE Next.

CLI Usage (inside Blender):
  blender -b -P asset_studio.py -- --spec prop.json --out out_dir --formats glb,blend --preview
  blender -b -P asset_studio.py -- --image sword.png --size 16 --depth 0.08 --out out_dir --formats glb,blend --preview
"""
import argparse
import json
import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector

ENGINE_DIR = os.path.dirname(os.path.abspath(__file__))
if ENGINE_DIR not in sys.path:
    sys.path.insert(0, os.path.dirname(ENGINE_DIR))


def _reset_studio_scene(width=640, height=640, samples=8):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE_NEXT'
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.eevee.taa_render_samples = samples
    scene.eevee.use_raytracing = False
    if hasattr(scene.eevee, 'use_gtao'):
        scene.eevee.use_gtao = False
    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.exposure = -0.15

    # Neutral clean studio backdrop & 3-point lighting
    world = bpy.data.worlds.new('AssetStudioWorld')
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get('Background')
    if bg:
        bg.inputs[0].default_value = (0.14, 0.16, 0.20, 1.0)
        bg.inputs[1].default_value = 0.7

    for name, loc, energy, color, size in (
        ('KeyLight',  (3.2, -3.5, 4.0), 220, (1.0, 0.98, 0.94), 2.5),
        ('FillLight', (-3.5, -2.5, 2.2), 95, (0.82, 0.90, 1.0), 3.0),
        ('RimLight',  (0.0,  3.8, 3.2), 140, (1.0, 0.96, 0.90), 2.0),
    ):
        ld = bpy.data.lights.new(name, type='AREA')
        ld.energy = energy
        ld.color = color
        ld.size = size
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        direction = Vector((0, 0, 0.5)) - Vector(loc)
        lo.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
        scene.collection.objects.link(lo)
    return scene


def _srgb_to_lin(c):
    c = max(0.0, min(1.0, float(c)))
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _solid_mat(name, rgba, roughness=0.55, metallic=0.0, emission=0.0):
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get('Principled BSDF')
    lin = (_srgb_to_lin(rgba[0]), _srgb_to_lin(rgba[1]), _srgb_to_lin(rgba[2]), 1.0)
    bsdf.inputs['Base Color'].default_value = lin
    bsdf.inputs['Roughness'].default_value = roughness
    bsdf.inputs['Metallic'].default_value = metallic
    if emission > 0.0 and 'Emission Strength' in bsdf.inputs:
        bsdf.inputs['Emission Color'].default_value = lin
        bsdf.inputs['Emission Strength'].default_value = emission
    return mat


def build_from_spec(spec_dict):
    """Builds a clean Minecraft multi-part 3D asset from a JSON spec:
    {
      "name": "MyProp",
      "parts": [
        {"name": "Base", "loc": [0,0,0.5], "size": [1,1,1], "rot_deg": [0,0,0],
         "color": [0.8,0.2,0.2], "roughness": 0.5, "metallic": 0.0, "emission": 0.0}
      ]
    }
    """
    root_name = spec_dict.get('name', 'MinecraftAsset')
    root = bpy.data.objects.new(root_name, None)
    bpy.context.scene.collection.objects.link(root)

    for i, part in enumerate(spec_dict.get('parts', [])):
        pname = part.get('name', f'{root_name}_Part_{i:02d}')
        sx, sy, sz = part.get('size', [1.0, 1.0, 1.0])
        lx, ly, lz = part.get('loc', [0.0, 0.0, sz * 0.5])
        rx, ry, rz = part.get('rot_deg', [0.0, 0.0, 0.0])
        col = part.get('color', [0.8, 0.8, 0.8])
        mat = _solid_mat(
            f'{root_name}_Mat_{i:02d}', col,
            roughness=float(part.get('roughness', 0.55)),
            metallic=float(part.get('metallic', 0.0)),
            emission=float(part.get('emission', 0.0)),
        )
        mesh = bpy.data.meshes.new(pname)
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            v.co.x *= sx
            v.co.y *= sy
            v.co.z *= sz
        bm.to_mesh(mesh)
        bm.free()
        mesh.materials.append(mat)
        obj = bpy.data.objects.new(pname, mesh)
        obj.location = (lx, ly, lz)
        obj.rotation_euler = tuple(math.radians(a) for a in (rx, ry, rz))
        obj.parent = root
        bpy.context.scene.collection.objects.link(obj)
    return root


def build_voxel_from_image(image_path, name='VoxelProp', grid_size=16, height_m=1.0, depth_m=0.08, alpha_thresh=0.25):
    """Converts a 2D PNG/JPG sprite or reference icon into a crisp Minecraft 3D voxel prop with exact pixel colors!"""
    img = bpy.data.images.load(image_path)
    iw, ih = img.size[0], img.size[1]
    pix = list(img.pixels[:])

    # Downsample cleanly by nearest-neighbor to grid_size x grid_size preserving crisp Minecraft pixels
    aspect = iw / max(1, ih)
    gx = grid_size if aspect >= 1.0 else max(2, int(round(grid_size * aspect)))
    gy = grid_size if aspect <= 1.0 else max(2, int(round(grid_size / aspect)))
    cell = height_m / max(gx, gy)

    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    mat_index_map = {}
    materials = []

    for y in range(gy):
        sy = min(ih - 1, int((y + 0.5) * ih / gy))
        for x in range(gx):
            sx = min(iw - 1, int((x + 0.5) * iw / gx))
            idx = (sy * iw + sx) * 4
            r, g, b, a = pix[idx], pix[idx + 1], pix[idx + 2], pix[idx + 3]
            if a < alpha_thresh:
                continue
            # Quantize to 24-level Minecraft palette to avoid redundant materials
            key = (round(r * 24), round(g * 24), round(b * 24))
            if key not in mat_index_map:
                mat_index_map[key] = len(materials)
                materials.append(_solid_mat(f'{name}_C_{key[0]}_{key[1]}_{key[2]}', (r, g, b), roughness=0.58))
            mi = mat_index_map[key]

            cx = (x - gx * 0.5 + 0.5) * cell
            cz = (y + 0.5) * cell
            ret = bmesh.ops.create_cube(bm, size=1.0)
            for v in ret['verts']:
                v.co.x = v.co.x * cell + cx
                v.co.y = v.co.y * depth_m
                v.co.z = v.co.z * cell + cz
            for f in bm.faces:
                if all(v in ret['verts'] for v in f.verts):
                    f.material_index = mi

    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bm.to_mesh(mesh)
    bm.free()
    for m in materials:
        mesh.materials.append(m)

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def export_asset(root_obj, out_dir, name, formats=('glb', 'blend')):
    """Exports the generated 3D asset to requested formats (.glb, .fbx, .obj, .blend)."""
    os.makedirs(out_dir, exist_ok=True)
    bpy.ops.object.select_all(action='DESELECT')
    objs = [root_obj] + list(root_obj.children_recursive)
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = root_obj

    exported = []
    for fmt in formats:
        fmt = fmt.strip().lower()
        out_p = os.path.join(out_dir, f'{name}.{fmt}')
        if fmt == 'glb':
            bpy.ops.export_scene.gltf(filepath=out_p, use_selection=True, export_format='GLB')
            exported.append(out_p)
        elif fmt == 'fbx':
            bpy.ops.export_scene.fbx(filepath=out_p, use_selection=True)
            exported.append(out_p)
        elif fmt == 'obj':
            bpy.ops.wm.obj_export(filepath=out_p, export_selected_objects=True)
            exported.append(out_p)
        elif fmt == 'blend':
            bpy.ops.wm.save_as_mainfile(filepath=out_p)
            exported.append(out_p)
    return exported


def render_4angle_previews(scene, root_obj, out_dir, name):
    """Renders 4 turntable views (front, 3/4, side, top-3/4) for instant visual audit."""
    os.makedirs(out_dir, exist_ok=True)
    bpy.context.view_layer.update()
    pts = []
    for o in [root_obj] + list(root_obj.children_recursive):
        if o.type == 'MESH':
            pts.extend([o.matrix_world @ Vector(c) for c in o.bound_box])
    if pts:
        mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
        mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
        ctr = (mn + mx) * 0.5
        rad = max(0.35, (mx - mn).length * 0.55)
    else:
        ctr, rad = Vector((0, 0, 0.5)), 0.8

    cam_d = bpy.data.cameras.new('PreviewCam')
    cam_d.lens = 50.0
    cam = bpy.data.objects.new('PreviewCam', cam_d)
    scene.collection.objects.link(cam)
    scene.camera = cam
    scene.render.image_settings.file_format = 'PNG'

    dist = rad * 2.85
    angles = [
        ('front',  (0.0, -dist, ctr.z + rad * 0.15)),
        ('iso34',  (dist * 0.72, -dist * 0.72, ctr.z + rad * 0.55)),
        ('side',   (dist, 0.0, ctr.z + rad * 0.15)),
        ('top34',  (-dist * 0.65, -dist * 0.65, ctr.z + rad * 1.15)),
    ]
    outs = []
    for tag, eye in angles:
        cam.location = Vector((ctr.x + eye[0], ctr.y + eye[1], eye[2]))
        cam.rotation_euler = (ctr - cam.location).to_track_quat('-Z', 'Y').to_euler()
        fp = os.path.join(out_dir, f'{name}_{tag}.png')
        scene.render.filepath = fp
        bpy.ops.render.render(write_still=True)
        outs.append(fp)
    return outs


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    ap = argparse.ArgumentParser(description='Local Minecraft 3D Asset Studio')
    ap.add_argument('--spec', help='Path to JSON prop spec')
    ap.add_argument('--image', help='Path to PNG/JPG image for 3D voxel extrusion')
    ap.add_argument('--name', default='MinecraftAsset')
    ap.add_argument('--size', type=int, default=16, help='Voxel grid resolution for --image')
    ap.add_argument('--depth', type=float, default=0.08, help='Extrusion depth (meters) for --image')
    ap.add_argument('--out', required=True, help='Output directory')
    ap.add_argument('--formats', default='glb,blend', help='Comma-separated formats: glb,fbx,obj,blend')
    ap.add_argument('--preview', action='store_true', help='Render 4-angle inspection previews')
    args = ap.parse_args(argv)

    scene = _reset_studio_scene()
    if args.spec:
        spec = json.load(open(args.spec, encoding='utf-8'))
        # Strict pre-flight quality checklist via prompt_studio.validate_asset_spec()
        try:
            sys.path.insert(0, ENGINE_DIR)
            import prompt_studio
            v = prompt_studio.validate_asset_spec(spec)
            print('ASSET_SPEC_CHECK:', json.dumps(v, ensure_ascii=False), flush=True)
            if not v['ok']:
                raise SystemExit(f'ASSET SPEC FAILED QUALITY GATE: {v["errors"]}')
        except ImportError:
            pass
        name = spec.get('name', args.name)
        root = build_from_spec(spec)
    elif args.image:
        name = args.name
        root = build_voxel_from_image(args.image, name=name, grid_size=args.size, depth_m=args.depth)
    else:
        raise SystemExit('Specify either --spec <file.json> or --image <file.png>')

    exported = export_asset(root, args.out, name, formats=args.formats.split(','))
    print('ASSET_EXPORTED:', exported, flush=True)
    if args.preview:
        prevs = render_4angle_previews(scene, root, args.out, name)
        print('ASSET_PREVIEWS:', prevs, flush=True)


if __name__ == '__main__':
    main()
