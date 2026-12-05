"""Renders a 12.0s Bonus Post-Credits Stinger (Mikey popping out of the PC monitor with TNT: 'ROUND 2?!')
in ~6s and losslessly appends it to `ep12-skyblock-pov-10min.mp4` so total runtime is 609.0s (10:09)!
"""
import os
import shutil
import subprocess
import sys
import wave
import numpy as np
from PIL import Image

ROOT = r'E:\Манйкрафт Анимации Майзен'
BLENDER_EXE = r'D:\Codex-Video-Production\tools\blender-4.5.9-windows-x64\blender.exe'
EP12_RENDER = os.path.join(ROOT, 'series', 'ep12-skyblock-pov', 'render')
PUB_MP4 = r'c:\Users\LUCKY\Desktop\Maizen Анимации\publish_out\03_ep12_skyblock_pov\ep12-skyblock-pov-10min.mp4'
THIS_DIR = os.path.dirname(os.path.abspath(__file__))
EP11_DIR = os.path.join(os.path.dirname(THIS_DIR), 'ep11_pov')
if EP11_DIR not in sys.path:
    sys.path.insert(0, EP11_DIR)

import hud_compositor as hc
import turbo_master as tm

STINGER_BLENDER = r"""
import sys, math, bpy
sys.path.insert(0, r'E:\Манйкрафт Анимации Майзен\blender-engine\ep12_skyblock')
from sky_engine import reset_turbo_workbench, VanillaMaterials, TurboPOV, KamuiActor, SKINS_DIR, make_tiled_box, set_sky_color
from build_act import key_obj, wave_loop
import os

sc = reset_turbo_workbench(sky_rgb=(0.86, 0.79, 0.73), exposure=1.02)
vm = VanillaMaterials()
pov = TurboPOV(sc)
mikey = KamuiActor('MikeySting', os.path.join(SKINS_DIR, 'mikey.png'))

make_tiled_box('SWall', -4.0, 1.45, 0.0, 4.0, 1.65, 3.2, vm.block('white_terracotta'))
make_tiled_box('SDesk', -2.4, 0.20, 0.78, 2.4, 1.45, 0.88, vm.block('oak_planks'))
make_tiled_box('SBezel', -0.78, 1.00, 1.08, 0.78, 1.08, 1.98, vm.block('obsidian'))
make_tiled_box('SVor', -0.71, 0.99, 1.14, 0.71, 0.998, 1.92, vm.block('diamond_block'))
tnt = make_tiled_box('STNT', -0.28, -0.28, -0.28, 0.28, 0.28, 0.28, vm.block('tnt_top'), vm.block('tnt_side'), vm.block('tnt_bottom'))

f0, f1 = pov.add_shot(12.0, hud=False)
mikey.place(1, (0.0, 0.85, 0.55), yaw_deg=0.0, hold_prev=False)
wave_loop(mikey, 1, 360, both=True, jump=True, base_loc=(0.0, 0.65, 0.88), yaw=0.0)
key_obj(tnt, 1, (0.55, 0.55, 1.16), (0, 0, 15))
key_obj(tnt, 320, (0.55, 0.55, 1.24), (0, 0, -15), scale=(1.25, 1.25, 1.25))
pov.key_cam(1, (0.0, -0.85, 1.52), (0.0, 0.65, 1.45), fov_deg=64, hold_prev=True)
pov.key_cam(220, (0.0, -0.62, 1.52), (0.0, 0.65, 1.48), fov_deg=58)
pov.key_cam(360, (0.0, -0.95, 1.55), (0.2, 0.60, 1.35), roll_deg=6, fov_deg=72)
set_sky_color(sc, 348, (1.0, 1.0, 1.0))

sc.frame_start = 1
sc.frame_end = 360
sc.render.filepath = r'E:\Манйкрафт Анимации Майзен\series\ep12-skyblock-pov\render\act_11_raw.mp4'
bpy.ops.render.render(animation=True)
"""


def main():
    raw_11 = os.path.join(EP12_RENDER, 'act_11_raw.mp4')
    subprocess.run([BLENDER_EXE, '-b', '--python-expr', STINGER_BLENDER], check=True, capture_output=True)

    meta_11 = [{
        'duration_sec': 12.0,
        'sfx_events': [
            (0.2, 'portal_trigger', 1.5),
            (1.2, 'pop', 1.0),
            (4.5, 'tnt_fuse', 1.5),
            (11.4, 'explode', 2.0),
        ],
    }]
    wav_11 = os.path.join(EP12_RENDER, 'act_11.wav')
    tm.build_full_audio(meta_11, wav_11)

    w, h = 1280, 720
    bub1 = tm._make_bubble_precomp(w, h, 'ROUND 2?!', (0.52, 0.18))
    bub2 = tm._make_bubble_precomp(w, h, 'SUBSCRIBE!!', (0.50, 0.18))
    out_11 = os.path.join(EP12_RENDER, 'act_11_nvenc.mp4')

    dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', raw_11, '-f', 'rawvideo', '-pix_fmt', 'rgb24', 'pipe:1'], stdout=subprocess.PIPE)
    enc = subprocess.Popen([
        'ffmpeg', '-y', '-v', 'error',
        '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}', '-r', '30', '-i', 'pipe:0',
        '-i', wav_11,
        '-vf', 'scale=1920:1080:flags=lanczos',
        '-c:v', 'h264_nvenc', '-preset', 'p4', '-cq', '20', '-b:v', '0', '-pix_fmt', 'yuv420p',
        '-c:a', 'aac', '-b:a', '192k', '-shortest',
        out_11,
    ], stdin=subprocess.PIPE)

    for fi in range(360):
        buf = dec.stdout.read(w * h * 3)
        if len(buf) < w * h * 3:
            break
        arr = np.frombuffer(buf, dtype=np.uint8).reshape((h, w, 3)).copy()
        t = fi / 30.0
        if 0.8 <= t <= 5.5:
            tm._blit_subrect(arr, bub1)
        elif 6.0 <= t <= 11.2:
            tm._blit_subrect(arr, bub2)
        enc.stdin.write(arr.tobytes())

    dec.stdout.close()
    enc.stdin.close()
    dec.wait()
    enc.wait()

    main_mp4 = os.path.join(EP12_RENDER, 'ep12-skyblock-pov-10min.mp4')
    base_mp4 = os.path.join(EP12_RENDER, 'ep12_base_597.mp4')
    shutil.move(main_mp4, base_mp4)
    concat_txt = os.path.join(EP12_RENDER, 'concat_10m.txt')
    with open(concat_txt, 'w', encoding='utf-8') as f:
        f.write(f"file '{base_mp4}'\nfile '{out_11}'\n")

    subprocess.run([
        'ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', concat_txt,
        '-c', 'copy', main_mp4,
    ], check=True)
    os.remove(base_mp4)
    shutil.copy2(main_mp4, PUB_MP4)
    print(f'[stinger] Extended master to 609.0s (10:09) -> {main_mp4}')


if __name__ == '__main__':
    main()
