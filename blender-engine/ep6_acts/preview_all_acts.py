"""Generates 1-frame-per-shot visual audit contact sheets for Acts 2..9 (takes ~15-20s per act!)."""
import os
import subprocess
import sys

ROOT = r'E:\Манйкрафт Анимации Майзен'
ACTS_DIR = os.path.join(ROOT, 'blender-engine', 'ep6_acts')
BLENDER = r'D:\Codex-Video-Production\tools\blender-4.5.9-windows-x64\blender.exe'

acts = sys.argv[1:] if len(sys.argv) > 1 else ['act2', 'act2b', 'act3', 'act4', 'act5', 'act6', 'act7', 'act8', 'act9']
for act in acts:
    env = os.environ.copy()
    env['ACT_NAME'] = act
    print(f'=== PREVIEWING {act} ===', flush=True)
    r = subprocess.run([BLENDER, '-b', '--python', os.path.join(ACTS_DIR, 'preview_act.py')], env=env)
    if r.returncode != 0:
        print(f'[FAIL] preview {act} rc={r.returncode}', flush=True)
        sys.exit(r.returncode)
    r2 = subprocess.run([sys.executable, os.path.join(ACTS_DIR, 'mux_act.py'), 'stitch', act])
    if r2.returncode != 0:
        print(f'[FAIL] stitch {act} rc={r2.returncode}', flush=True)
        sys.exit(r2.returncode)
print('ALL PREVIEWS DONE!', flush=True)
