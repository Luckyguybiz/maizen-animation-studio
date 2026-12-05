"""Resumable batch renderer + audio muxer for all 9 Acts of ep7-giant-obby (Blender 4.5.9 EEVEE Next 60fps)."""
import os
import subprocess
import sys
import time

ROOT = r'E:\Манйкрафт Анимации Майзен'
ACTS_DIR = os.path.join(ROOT, 'blender-engine', 'ep7_acts')
ACTS_OUT = os.path.join(ROOT, 'series', 'ep7-giant-obby', 'render', 'blender_acts')
BLENDER = r'D:\Codex-Video-Production\tools\blender-4.5.9-windows-x64\blender.exe'

ALL_ACTS = ['act1', 'act2', 'act3', 'act4', 'act5', 'act6', 'act7', 'act8', 'act9']


def log_event(msg):
    try:
        subprocess.run(
            ['node', os.path.join(ROOT, 'studio', 'bin', 'event.mjs'),
             '--session', 'Antigravity: ep7-giant-obby', '--stage', 'render', '--scene', 'ep7-giant-obby', '--msg', msg],
            check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
    except Exception:
        pass


def main():
    targets = sys.argv[1:] if len(sys.argv) > 1 else ALL_ACTS
    w = os.environ.get('ACT_W', '1280')
    h = os.environ.get('ACT_H', '720')
    samples = os.environ.get('ACT_SAMPLES', '4')
    force = os.environ.get('ACT_FORCE', '0') == '1'

    env = os.environ.copy()
    env['ACT_W'] = w
    env['ACT_H'] = h
    env['ACT_SAMPLES'] = samples
    env['ACT_RENDER'] = '1'

    t_batch = time.time()
    for act in targets:
        muxed = os.path.join(ACTS_OUT, f'{act}_muxed.mp4')
        video = os.path.join(ACTS_OUT, f'{act}_video.mp4')
        if not force and os.path.exists(muxed) and os.path.getsize(muxed) > 200_000:
            print(f'[SKIP] {act}: already muxed ({os.path.getsize(muxed)//1024} KB)', flush=True)
            continue

        t0 = time.time()
        print(f'\n=== RENDERING {act} ({w}x{h}, 60fps, samples={samples}) ===', flush=True)
        if force or not (os.path.exists(video) and os.path.getsize(video) > 200_000):
            rc = subprocess.run(
                [BLENDER, '-b', '--python', os.path.join(ACTS_DIR, f'{act}.py')],
                env=env,
            ).returncode
            if rc != 0:
                print(f'[ERROR] Blender failed on {act} (rc={rc})', flush=True)
                sys.exit(rc)

        print(f'=== MUXING AUDIO {act} ===', flush=True)
        rc = subprocess.run(
            [sys.executable, os.path.join(ACTS_DIR, 'mux_act.py'), act],
            env=env,
        ).returncode
        if rc != 0:
            print(f'[ERROR] Mux failed on {act} (rc={rc})', flush=True)
            sys.exit(rc)

        dt = time.time() - t0
        sz = os.path.getsize(muxed) // 1024 if os.path.exists(muxed) else 0
        print(f'[DONE] {act}: {dt:.1f}s ({sz} KB)', flush=True)
        log_event(f'ep7-giant-obby {act} ready in {dt/60:.1f}m ({sz} KB)')

    print(f'\nALL TARGET ACTS COMPLETE in {(time.time() - t_batch)/60:.1f} min!', flush=True)


if __name__ == '__main__':
    main()
