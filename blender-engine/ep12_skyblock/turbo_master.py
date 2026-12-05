"""Ultra-Fast 4-Worker Parallel Blender Orchestrator + NumPy Sub-Rect HUD Compositor + NVENC 1080p Master (`ep12-skyblock-pov`).

Modes:
  python turbo_master.py --stills   (Renders 10 Act verification stills in ~5s + stitches 2x5 sheet)
  python turbo_master.py --all      (Renders all 10 Acts in parallel + mixes .ogg audio + NVENC 1080p master!)
"""
import json
import os
import shutil
import subprocess
import sys
import time
import wave
from concurrent.futures import ThreadPoolExecutor, as_completed
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = r'E:\Манйкрафт Анимации Майзен'
BLENDER_EXE = r'D:\Codex-Video-Production\tools\blender-4.5.9-windows-x64\blender.exe'
THIS_DIR = os.path.dirname(os.path.abspath(__file__))
BUILD_ACT_PY = os.path.join(THIS_DIR, 'build_act.py')
EP11_DIR = os.path.join( os.path.dirname(THIS_DIR), 'ep11_pov')
if EP11_DIR not in sys.path:
    sys.path.insert(0, EP11_DIR)

import hud_compositor as hc

EP12_DIR = os.path.join(ROOT, 'series', 'ep12-skyblock-pov')
EP12_RENDER = os.path.join(EP12_DIR, 'render')
STILLS_DIR = os.path.join(EP12_DIR, 'stills')
SOUNDS_DIR = os.path.join(ROOT, 'series', 'sounds')
MUSIC_DIR = os.path.join(SOUNDS_DIR, 'music-km')
PUBLISH_DIR = r'c:\Users\LUCKY\Desktop\Maizen Анимации\publish_out\03_ep12_skyblock_pov'
ARTIFACT_SHEET = r'C:\Users\LUCKY\.gemini\antigravity\brain\ffd7abd7-9b74-419c-9686-66ac2c611868\ep12_skyblock_10acts_audit.jpg'

os.makedirs(EP12_RENDER, exist_ok=True)
os.makedirs(STILLS_DIR, exist_ok=True)
os.makedirs(PUBLISH_DIR, exist_ok=True)

SR = 48000

MC_FOLEY = {
    'step_grass':     ['step/grass1', 'step/grass2', 'step/grass3', 'step/grass4', 'step/grass5', 'step/grass6'],
    'step_stone':     ['step/stone1', 'step/stone2', 'step/stone3', 'step/stone4', 'step/stone5', 'step/stone6'],
    'step_wood':      ['step/wood1', 'step/wood2', 'step/wood3', 'step/wood4', 'step/wood5', 'step/wood6'],
    'dig_stone':      ['dig/stone1', 'dig/stone2', 'dig/stone3', 'dig/stone4'],
    'door_open':      ['tile/piston/out', 'block/iron_door/open1'],
    'pop':            ['random/pop'],
    'sweep':          ['entity/player/attack/strong1', 'entity/player/attack/strong2', 'entity/player/attack/strong3', 'entity/player/attack/strong4'],
    'tnt_fuse':       ['random/fizz'],
    'explode':        ['random/explode1'],
    'click':          ['random/click_stereo', 'tile/piston/out'],
    'portal_trigger': ['random/levelup', 'liquid/lavapop'],
    'levelup':        ['random/levelup'],
    'slime_bonk':     ['damage/hit1', 'mob/slime/big1', 'mob/slime/big2'],
    'fall_thud':      ['damage/fallsmall'],
    'eat':            ['random/eat1', 'random/eat2', 'random/eat3'],
    'orb_ding':       ['random/orb'],
    'water_splash':   ['liquid/splash', 'liquid/splash2'],
    'fire':           ['liquid/lavapop'],
    'lava_pop':       ['liquid/lavapop'],
    'whoosh':         ['random/bow'],
    'crash':          ['random/anvil_land', 'random/glass1'],
    'zombie_step':    ['step/gravel1', 'step/gravel2', 'item/armor/equip_leather1'],
}


def valid_mp4(path):
    if not os.path.exists(path) or os.path.getsize(path) < 50_000:
        return False
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', path], capture_output=True, text=True)
    return r.returncode == 0


def run_act_worker(act_num, render_video=False):
    mp4 = os.path.join(EP12_RENDER, f'act_{act_num:02d}_raw.mp4')
    meta = os.path.join(EP12_RENDER, f'act_{act_num:02d}_meta.json')
    if render_video and valid_mp4(mp4) and os.path.exists(meta):
        print(f'  [Act {act_num:02d}] Cached valid MP4 found -> skipping render!', flush=True)
        return act_num, 0.0
    t0 = time.time()
    flag = '--render' if render_video else '--still'
    cmd = [BLENDER_EXE, '-b', '-P', BUILD_ACT_PY, '--', '--act', str(act_num), flag]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
    if r.returncode != 0:
        raise RuntimeError(f'Act {act_num} failed:\n{r.stdout[-800:]}\n{r.stderr[-800:]}')
    dt = time.time() - t0
    print(f'  [Act {act_num:02d}] {flag} finished in {dt:.1f}s', flush=True)
    return act_num, dt


def render_stills_grid():
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=4) as ex:
        futs = [ex.submit(run_act_worker, a, False) for a in range(1, 11)]
        for f in as_completed(futs):
            f.result()

    cw, ch = 640, 360
    grid = Image.new('RGB', (cw * 2, ch * 5), (16, 18, 24))
    dr = ImageDraw.Draw(grid)
    try:
        fnt = ImageFont.truetype(r'C:\Windows\Fonts\arialbd.ttf', 22)
    except Exception:
        fnt = ImageFont.load_default()

    for a in range(1, 11):
        im = Image.open(os.path.join(STILLS_DIR, f'act_{a:02d}.png')).convert('RGB').resize((cw, ch), Image.LANCZOS)
        r, c = (a - 1) // 2, (a - 1) % 2
        x0, y0 = c * cw, r * ch
        grid.paste(im, (x0, y0))
        dr.rectangle([x0 + 8, y0 + 8, x0 + 210, y0 + 40], fill=(12, 14, 20))
        dr.text((x0 + 16, y0 + 11), f'ACT {a:02d} (~{a-1}:00-{a}:01)', font=fnt, fill=(135, 245, 168))

    out_grid = os.path.join(STILLS_DIR, 'stills_10acts_grid.jpg')
    grid.save(out_grid, quality=92)
    shutil.copy2(out_grid, ARTIFACT_SHEET)
    print(f'[turbo_master] 10-Act Stills Grid built in {time.time()-t0:.1f}s -> {out_grid}', flush=True)


def _decode_mono(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', str(SR), '-f', 'f32le', 'pipe:1'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).copy()


def _decode_stereo(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '2', '-ar', str(SR), '-f', 'f32le', 'pipe:1'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).reshape((-1, 2)).copy()


def build_full_audio(act_metas, out_wav):
    total_sec = sum(float(m['duration_sec']) for m in act_metas)
    n = int(round(total_sec * SR))
    mix_mus = np.zeros((n, 2), dtype=np.float32)
    mix_sfx = np.zeros((n, 2), dtype=np.float32)

    # 10-Act Dynamic Kevin MacLeod Score (CC BY 4.0)
    act_tracks = [
        'Run Amok',                    # Act 1: Cold Open Fall + One-Block Wake!
        'Carefree',                    # Act 2: Building Sky-Cottage + Sister Spawns!
        'Hyperfun',                    # Act 3: Narrow Sky-Bridge Giant Slime Rescue!
        'Monkeys Spinning Monkeys',    # Act 4: Giant Sky-Cake Trapdoor Gag!
        'Sneaky Snitch',               # Act 5: Crystal Diamond & Lava Cavern!
        'Life of Riley',               # Act 6: Sunset Campfire & Mikey's 0-IQ Board!
        'Run Amok',                    # Act 7: Midnight Zombie Siege & TNT Deflect!
        'Pixel Peeker Polka - faster', # Act 8: Fiery Nether Ender Pearl Clutch!
        'Hidden Agenda',               # Act 9: Giant Obsidian Titan Boss Fight!
        'Carefree',                    # Act 10: Giant Portal Ignition & Desk Surprise!
    ]

    mus_cache = {}
    t_cursor = 0.0
    sfx_count = 0
    sfx_cache = {}

    for idx_a, m in enumerate(act_metas):
        dur = float(m['duration_sec'])
        t0, t1 = t_cursor, t_cursor + dur
        title = act_tracks[idx_a % len(act_tracks)]
        mp3 = os.path.join(MUSIC_DIR, f'{title}.mp3')
        if os.path.exists(mp3):
            if mp3 not in mus_cache:
                mus_cache[mp3] = _decode_stereo(mp3)
            src = mus_cache[mp3]
            i0, i1 = max(0, int(round(t0 * SR))), min(n, int(round(t1 * SR)))
            seg_len = i1 - i0
            if seg_len > 0:
                reps = (seg_len + len(src) - 1) // len(src)
                seg = np.tile(src, (reps, 1))[:seg_len].copy()
                rms = float(np.sqrt(np.mean(seg ** 2)) + 1e-9)
                seg *= min(3.5, 0.125 / rms)
                fade = min(int(0.35 * SR), seg_len // 4)
                if fade > 0:
                    ramp = np.linspace(0.0, 1.0, fade, dtype=np.float32)[:, None]
                    seg[:fade] *= ramp
                    seg[-fade:] *= ramp[::-1]
                mix_mus[i0:i1] += seg

        for s_idx, (rel_t, cue, gdb) in enumerate(m['sfx_events']):
            cands = MC_FOLEY.get(cue, [])
            if not cands:
                continue
            rel_p = cands[(idx_a * 31 + s_idx) % len(cands)]
            ogg = os.path.join(SOUNDS_DIR, *rel_p.split('/')) + '.ogg'
            if not os.path.exists(ogg):
                continue
            if ogg not in sfx_cache:
                arr = _decode_mono(ogg)
                rms = float(np.sqrt(np.mean(arr ** 2)) + 1e-9)
                arr = arr * min(8.0, 0.23 / rms)
                pk = float(np.max(np.abs(arr)) + 1e-9)
                if pk > 0.92:
                    arr *= 0.92 / pk
                sfx_cache[ogg] = arr
            s = sfx_cache[ogg] * (10.0 ** (float(gdb) / 20.0))
            si0 = max(0, int(round((t0 + float(rel_t)) * SR)))
            si1 = min(n, si0 + len(s))
            if si1 > si0:
                mix_sfx[si0:si1, 0] += s[:si1 - si0]
                mix_sfx[si0:si1, 1] += s[:si1 - si0]
                sfx_count += 1

        t_cursor += dur

    full = mix_mus + mix_sfx
    pk = float(np.max(np.abs(full)) + 1e-9)
    if pk > 0.96:
        full *= 0.96 / pk

    raw_wav = out_wav + '.raw.wav'
    pcm16 = np.clip(np.round(full * 32767.0), -32768, 32767).astype(np.int16)
    with wave.open(raw_wav, 'wb') as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm16.tobytes())

    subprocess.run([
        'ffmpeg', '-y', '-v', 'error', '-i', raw_wav,
        '-af', 'loudnorm=I=-14:TP=-1.2:LRA=9',
        '-ar', str(SR), '-ac', '2', out_wav,
    ], check=True)
    os.remove(raw_wav)
    print(f'[turbo_master] Mixed {sfx_count} authentic Minecraft .ogg cues across {total_sec:.1f}s -> {out_wav}', flush=True)
    return total_sec


def _rgba_crop_precomp(pil_rgba):
    """Extracts tight bounding box (y0, y1, x0, x1, rgb_f32, alpha_f32) for ultra-fast NumPy sub-rect blitting!"""
    arr = np.array(pil_rgba, dtype=np.uint8)
    ys, xs = np.where(arr[:, :, 3] > 0)
    if len(ys) == 0:
        return None
    y0, y1 = int(ys.min()), int(ys.max()) + 1
    x0, x1 = int(xs.min()), int(xs.max()) + 1
    sub = arr[y0:y1, x0:x1]
    a = (sub[:, :, 3:4].astype(np.float32)) / 255.0
    rgb = sub[:, :, :3].astype(np.float32) * a
    return (y0, y1, x0, x1, rgb, 1.0 - a)


def _blit_subrect(frame_u8, precomp):
    if precomp is None:
        return
    y0, y1, x0, x1, pre_rgb, inv_a = precomp
    roi = frame_u8[y0:y1, x0:x1]
    frame_u8[y0:y1, x0:x1] = (roi.astype(np.float32) * inv_a + pre_rgb).astype(np.uint8)


def _make_bubble_precomp(w, h, text, norm_xy):
    base = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    bub = hc.draw_speech_bubble(base, text, norm_xy, pop_scale=1.0)
    return _rgba_crop_precomp(bub)


def run_full_10min_pipeline():
    t_start = time.time()
    print('[turbo_master] STEP 1/3: Rendering 10 Skyblock Acts across 4 parallel Blender Workbench workers...', flush=True)
    with ThreadPoolExecutor(max_workers=4) as ex:
        futs = [ex.submit(run_act_worker, a, True) for a in range(1, 11)]
        for f in as_completed(futs):
            f.result()
    print(f'[turbo_master] All 10 Raw Act MP4s ready in {time.time()-t_start:.1f}s!', flush=True)

    act_metas = []
    for a in range(1, 11):
        with open(os.path.join(EP12_RENDER, f'act_{a:02d}_meta.json'), 'r', encoding='utf-8') as f:
            act_metas.append(json.load(f))

    print('[turbo_master] STEP 2/3: Mixing 10-minute Minecraft .ogg foley + Kevin MacLeod score (-14 LUFS)...', flush=True)
    out_wav = os.path.join(EP12_RENDER, 'ep12_master_audio.wav')
    total_sec = build_full_audio(act_metas, out_wav)

    print('[turbo_master] STEP 3/3: Ultra-fast NumPy Sub-Rect HUD + Speech-Bubble Blit -> RTX 3060 Ti h264_nvenc 1080p!', flush=True)
    t_comp = time.time()
    w, h = 1280, 720
    fps = 30
    out_mp4 = os.path.join(EP12_RENDER, 'ep12-skyblock-pov-10min.mp4')

    hud_cache = {}
    cap_cache = {}
    bub_cache = {}

    enc = subprocess.Popen([
        'ffmpeg', '-y', '-v', 'error',
        '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}', '-r', str(fps), '-i', 'pipe:0',
        '-i', out_wav,
        '-vf', 'scale=1920:1080:flags=lanczos',
        '-c:v', 'h264_nvenc', '-preset', 'p4', '-cq', '20', '-b:v', '0', '-pix_fmt', 'yuv420p',
        '-c:a', 'aac', '-b:a', '192k', '-shortest',
        out_mp4,
    ], stdin=subprocess.PIPE)

    frame_bytes = w * h * 3
    total_written = 0

    for a_idx, m in enumerate(act_metas, start=1):
        act_mp4 = os.path.join(EP12_RENDER, f'act_{a_idx:02d}_raw.mp4')
        dec = subprocess.Popen(
            ['ffmpeg', '-v', 'error', '-i', act_mp4, '-f', 'rawvideo', '-pix_fmt', 'rgb24', 'pipe:1'],
            stdout=subprocess.PIPE,
        )
        hs_list = m['hud_state']
        bubbles = m['bubbles']
        hs_i = 0
        n_frames = int(m['total_frames'])

        for fi in range(n_frames):
            buf = dec.stdout.read(frame_bytes)
            if len(buf) < frame_bytes:
                break
            t = fi / float(fps)
            while hs_i + 1 < len(hs_list) and t >= hs_list[hs_i]['t1']:
                hs_i += 1
            st = hs_list[hs_i]

            arr = np.frombuffer(buf, dtype=np.uint8).reshape((h, w, 3)).copy()

            if st.get('hud', True):
                hkey = (st.get('item'), int(st.get('hearts', 10)))
                if hkey not in hud_cache:
                    hud_cache[hkey] = _rgba_crop_precomp(hc.build_hud_layer(w, h, item_name=hkey[0], hearts=hkey[1]))
                _blit_subrect(arr, hud_cache[hkey])

            cap = st.get('caption')
            if cap:
                if cap not in cap_cache:
                    cap_cache[cap] = _rgba_crop_precomp(hc.make_pixel_caption(w, h, cap))
                _blit_subrect(arr, cap_cache[cap])

            for b in bubbles:
                if b['t0'] <= t <= b['t1']:
                    bkey = (b['text'], tuple(b['xy']))
                    if bkey not in bub_cache:
                        bub_cache[bkey] = _make_bubble_precomp(w, h, b['text'], b['xy'])
                    _blit_subrect(arr, bub_cache[bkey])

            enc.stdin.write(arr.tobytes())
            total_written += 1

        dec.stdout.close()
        dec.wait()

    enc.stdin.close()
    rc = enc.wait()
    if rc != 0:
        raise RuntimeError(f'NVENC encode exited with {rc}')

    pub_mp4 = os.path.join(PUBLISH_DIR, 'ep12-skyblock-pov-10min.mp4')
    shutil.copy2(out_mp4, pub_mp4)
    print(
        f'[turbo_master] COMPLETE! {total_written} frames ({total_sec/60:.2f} min) composited via NVENC in {time.time()-t_comp:.1f}s '
        f'(Total pipeline: {time.time()-t_start:.1f}s) -> {out_mp4}',
        flush=True,
    )


if __name__ == '__main__':
    if '--stills' in sys.argv:
        render_stills_grid()
    else:
        run_full_10min_pipeline()
