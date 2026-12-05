"""Runs Stage.validate() across all 9 Acts of ep7-giant-obby without rendering video (`ACT_RENDER=0`)."""
import os
import subprocess
import sys

ROOT = r'E:\Манйкрафт Анимации Майзен'
ACTS_DIR = os.path.join(ROOT, 'blender-engine', 'ep7_acts')
BLENDER = r'D:\Codex-Video-Production\tools\blender-4.5.9-windows-x64\blender.exe'
ALL_ACTS = ['act1', 'act2', 'act3', 'act4', 'act5', 'act6', 'act7', 'act8', 'act9']


def main():
    targets = sys.argv[1:] if len(sys.argv) > 1 else ALL_ACTS
    env = os.environ.copy()
    env['ACT_RENDER'] = '0'
    failed = []
    for act in targets:
        print(f'\n=== VALIDATING {act} ===', flush=True)
        p = subprocess.run([BLENDER, '-b', '--python', os.path.join(ACTS_DIR, f'{act}.py')], env=env, capture_output=True, text=True)
        for line in p.stdout.splitlines():
            if any(k in line for k in ('STAGE_VALIDATE', 'ACT_META', '  !', 'Error', 'Traceback')):
                print(line, flush=True)
        if p.returncode != 0 or 'ok=True' not in p.stdout:
            print(p.stderr[-1200:], flush=True)
            failed.append(act)
    if failed:
        print(f'\nVALIDATION FAILED ON: {failed}', flush=True)
        sys.exit(1)
    print('\nALL TARGET ACTS PASSED STAGE_VALIDATE (ok=True)!', flush=True)


if __name__ == '__main__':
    main()
