"""Ultra-fast 15-second mid-frame visual audit renderer for ANY Act (renders 1 crisp frame per shot -> 2 contact sheets!)."""
import importlib.util
import json
import os
import sys
import bpy

ACTS_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ACTS_DIR)
from common import ACTS_OUT


def main():
    act_name = os.environ.get('ACT_NAME', 'act1')
    spec = importlib.util.spec_from_file_location(act_name, os.path.join(ACTS_DIR, f'{act_name}.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    fn = getattr(mod, f'build_{act_name}')
    _, meta_json = fn(width=640, height=360, samples=10, render_video=False)

    meta = json.load(open(meta_json, encoding='utf-8'))
    scene = bpy.context.scene
    scene.render.resolution_x = 640
    scene.render.resolution_y = 360
    scene.eevee.taa_render_samples = 10
    scene.render.use_motion_blur = False
    scene.render.image_settings.file_format = 'PNG'

    tmp_dir = os.path.join(ACTS_OUT, f'_prev_{act_name}')
    os.makedirs(tmp_dir, exist_ok=True)
    items = []
    for sh in meta['shots']:
        mid = int(round(sh['f0'] + (sh['f1'] - sh['f0']) * 0.52))
        scene.frame_set(mid)
        # Ensure active camera matches timeline marker at mid!
        best_m = None
        for m in scene.timeline_markers:
            if m.frame <= mid and (best_m is None or m.frame > best_m.frame):
                best_m = m
        if best_m and best_m.camera:
            scene.camera = best_m.camera
        fp = os.path.join(tmp_dir, f's_{sh["idx"]:02d}.png')
        scene.render.filepath = fp
        bpy.ops.render.render(write_still=True)
        t0 = (sh['f0'] - 1) / meta['fps']
        items.append({'fp': fp, 'lbl': f'#{sh["idx"]:02d} {t0:.1f}s ({sh["dur"]:.2f}s)'})

    with open(os.path.join(tmp_dir, 'index.json'), 'w', encoding='utf-8') as f:
        json.dump(items, f, indent=1)
    print(f'PREVIEW_DONE: {act_name} ({len(items)} shots)', flush=True)


if __name__ == '__main__':
    main()
