"""1-to-1 Kamui Animation Post-Compositor & Authentic Minecraft .ogg Audio Mixer (`ep11-pov-isekai`).

Overlays onto `ep11_pov_raw.mp4` at 60 FPS:
  1. Authentic Pixel-Art Minecraft Bottom HUD (9-slot translucent Hotbar, Slot-1 selector, 16x16 Vanilla item icons,
     XP bar, 10 pixel Hearts that react to damage/Golden Apple heal, 10 pixel Hunger drumsticks).
  2. Top-left crisp pixelated Minecraft caption ("A few hours earlier...") on Flashback Desk shots.
  3. Rounded white 2D comic speech bubbles with pointer tails & pop-in bounce ("Mikey", "JJ", "Follow us!", "Portal Compass!").
  4. 100% genuine un-pitched Minecraft .ogg physical SFX (RMS-normalized to 0.23 so every footstep, sword slash,
     TNT fizz/explosion, portal shimmer, melon bonk, door creak, crunch & pop is crystal clear — ZERO AI/synth WAVs!)
     + energetic Kevin MacLeod soundtrack (CC BY 4.0), mastered to -14 LUFS.
"""
import json
import math
import os
import subprocess
import wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = r'E:\Манйкрафт Анимации Майзен'
EP11_DIR = os.path.join(ROOT, 'series', 'ep11-pov-isekai')
RENDER_DIR = os.path.join(EP11_DIR, 'render')
VANILLA_ITEM_DIR = os.path.join(ROOT, 'sancho-engine', '.cache', 'blocky', 'textures', 'item')
SOUNDS_DIR = os.path.join(ROOT, 'series', 'sounds')
MUSIC_DIR = os.path.join(SOUNDS_DIR, 'music-km')
ARTIFACT_MP4 = r'C:\Users\LUCKY\.gemini\antigravity\brain\ffd7abd7-9b74-419c-9686-66ac2c611868\ep11-pov-pilot-60fps.mp4'

SR = 48000

# 9x9 pixel-art Minecraft Heart & Hunger Drumstick templates
HEART_9X9 = [
    ".OO...OO.",
    "OWWOOORRO",
    "OWRRRRRRO",
    "ORRRRRRRO",
    "ORRRRRDRO",
    ".ORRRDDO.",
    "..ORDDO..",
    "...ODO...",
    "....O....",
]

HUNGER_9X9 = [
    "....OOOO.",
    "...OLLMOO",
    "..OLMMMOO",
    "..OMMMDO.",
    "..OMMDO..",
    "...OOWO..",
    "....OWWO.",
    "...OWOBWO",
    "...OO..OO",
]


def _build_sprite_9x9(grid, palette, scale=2):
    im = Image.new('RGBA', (9, 9), (0, 0, 0, 0))
    px = im.load()
    for y, row in enumerate(grid):
        for x, ch in enumerate(row):
            if ch in palette:
                px[x, y] = palette[ch]
    return im.resize((9 * scale, 9 * scale), Image.NEAREST)


HEART_FULL = _build_sprite_9x9(HEART_9X9, {
    'O': (18, 14, 18, 255),
    'W': (255, 224, 228, 255),
    'R': (236, 30, 38, 255),
    'D': (168, 16, 24, 255),
}, scale=2)

HEART_EMPTY = _build_sprite_9x9(HEART_9X9, {
    'O': (22, 22, 26, 235),
    'W': (68, 68, 74, 220),
    'R': (42, 42, 48, 220),
    'D': (32, 32, 36, 220),
}, scale=2)

HUNGER_FULL = _build_sprite_9x9(HUNGER_9X9, {
    'O': (20, 16, 14, 255),
    'L': (232, 158, 82, 255),
    'M': (188, 108, 44, 255),
    'D': (136, 72, 26, 255),
    'W': (244, 240, 230, 255),
    'B': (198, 192, 178, 255),
}, scale=2)


def _load_item_icon(item_name, size=28):
    if not item_name:
        return None
    p = os.path.join(VANILLA_ITEM_DIR, f'{item_name}.png')
    if not os.path.exists(p):
        return None
    im = Image.open(p).convert('RGBA').crop((0, 0, 16, 16))
    return im.resize((size, size), Image.NEAREST)


def build_hud_layer(w, h, item_name=None, hearts=10):
    """Builds a crisp cached RGBA overlay for a given (item_name, hearts) HUD state."""
    ov = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    dr = ImageDraw.Draw(ov)

    slot_sz = 36
    bar_w = slot_sz * 9  # 324 px
    x0 = (w - bar_w) // 2
    y0 = h - slot_sz - 6  # 678..714

    # Outer dark border behind 9-slot hotbar
    dr.rectangle([x0 - 2, y0 - 2, x0 + bar_w + 1, y0 + slot_sz + 1], fill=(16, 16, 20, 215))
    for i in range(9):
        sx = x0 + i * slot_sz
        dr.rectangle([sx, y0, sx + slot_sz - 1, y0 + slot_sz - 1], fill=(28, 28, 34, 175), outline=(128, 130, 138, 225), width=2)
        dr.rectangle([sx + 2, y0 + 2, sx + slot_sz - 3, y0 + slot_sz - 3], outline=(52, 52, 60, 210), width=1)

    # Crisp white double-pixel active selector on Slot 1 (index 0)
    dr.rectangle([x0 - 2, y0 - 2, x0 + slot_sz + 1, y0 + slot_sz + 1], outline=(246, 248, 252, 255), width=3)
    dr.rectangle([x0 + 1, y0 + 1, x0 + slot_sz - 2, y0 + slot_sz - 2], outline=(182, 186, 196, 255), width=1)

    icon = _load_item_icon(item_name, size=26)
    if icon is not None:
        ov.alpha_composite(icon, (x0 + (slot_sz - 26) // 2, y0 + (slot_sz - 26) // 2))

    # XP Bar just above hotbar
    xp_y = y0 - 9
    dr.rectangle([x0, xp_y, x0 + bar_w - 1, xp_y + 5], fill=(24, 44, 22, 215), outline=(12, 20, 12, 240), width=1)
    for tx in range(x0 + 32, x0 + bar_w - 8, 32):
        dr.line([(tx, xp_y + 1), (tx, xp_y + 4)], fill=(14, 24, 14, 220), width=1)

    # 10 Pixel Hearts on left & 10 Pixel Hunger drumsticks on right
    hy = xp_y - 21
    for i in range(10):
        spr = HEART_FULL if i < hearts else HEART_EMPTY
        ov.alpha_composite(spr, (x0 + i * 15, hy))
    for i in range(10):
        ov.alpha_composite(HUNGER_FULL, (x0 + bar_w - 18 - i * 15, hy))

    return ov


def make_pixel_caption(w, h, text):
    """Renders retro pixelated Minecraft top-left white caption with crisp drop shadow (exact ref #07-#08!)."""
    # Draw small on 1/3 canvas with bitmap/crisp font then nearest-neighbor scale 3x!
    cw, ch = w // 3, h // 3
    small = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))
    dr = ImageDraw.Draw(small)
    dr.fontmode = '1'
    try:
        fnt = ImageFont.truetype(r'C:\Windows\Fonts\consolab.ttf', 11)
    except Exception:
        fnt = ImageFont.load_default()
    dr.text((13, 9), text, font=fnt, fill=(24, 24, 28, 245))
    dr.text((12, 8), text, font=fnt, fill=(252, 252, 255, 255))
    return small.resize((w, h), Image.NEAREST)


def draw_speech_bubble(frame_rgba, text, norm_xy, pop_scale=1.0):
    """Draws crisp white Kamui-style rounded comic speech bubble with pointer tail (exact ref #22-#23!)."""
    w, h = frame_rgba.size
    cx = int(round(norm_xy[0] * w))
    cy = int(round(norm_xy[1] * h))
    try:
        fnt = ImageFont.truetype(r'C:\Windows\Fonts\arialbd.ttf', max(14, int(round(26 * pop_scale))))
    except Exception:
        fnt = ImageFont.load_default()

    tmp_dr = ImageDraw.Draw(frame_rgba)
    bb = tmp_dr.textbbox((0, 0), text, font=fnt)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    pad_x = int(round(24 * pop_scale))
    pad_y = int(round(14 * pop_scale))
    bw = tw + pad_x * 2
    bh = th + pad_y * 2

    x0 = cx - bw // 2
    y0 = cy - bh // 2
    x1 = x0 + bw
    y1 = y0 + bh

    bub = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    dr = ImageDraw.Draw(bub)
    rad = max(8, bh // 2)
    # Pointer tail pointing down-left toward character head
    tail = [
        (cx - int(10 * pop_scale), y1 - 3),
        (cx - int(22 * pop_scale), y1 + int(16 * pop_scale)),
        (cx + int(6 * pop_scale), y1 - 3),
    ]
    dr.polygon(tail, fill=(252, 252, 255, 250), outline=(28, 28, 34, 255))
    dr.rounded_rectangle([x0, y0, x1, y1], radius=rad, fill=(252, 252, 255, 250), outline=(28, 28, 34, 255), width=3)
    # Mask inner seam between rounded rect and tail
    dr.polygon([(cx - int(8 * pop_scale), y1 - 5), (cx - int(18 * pop_scale), y1 + int(11 * pop_scale)), (cx + int(4 * pop_scale), y1 - 5)],
               fill=(252, 252, 255, 250))
    dr.text((cx - tw // 2 - bb[0], cy - th // 2 - bb[1]), text, font=fnt, fill=(20, 20, 24, 255))
    return Image.alpha_composite(frame_rgba, bub)


# ----------------------------------------------------------------------
# 100% Authentic Un-Pitched Minecraft .ogg Physical Foley + Kevin MacLeod Mixer
# ----------------------------------------------------------------------
MC_FOLEY_MAP = {
    'step_grass':     ['step/grass1', 'step/grass2', 'step/grass3', 'step/grass4', 'step/grass5', 'step/grass6'],
    'step_stone':     ['step/stone1', 'step/stone2', 'step/stone3', 'step/stone4', 'step/stone5', 'step/stone6'],
    'step_wood':      ['step/wood1', 'step/wood2', 'step/wood3', 'step/wood4', 'step/wood5', 'step/wood6'],
    'door_open':      ['block/wooden_door/open1', 'block/wooden_door/open2', 'random/door_open'],
    'pop':            ['random/pop'],
    'sweep':          ['entity/player/attack/strong1', 'entity/player/attack/strong2', 'entity/player/attack/strong3'],
    'tnt_fuse':       ['random/fizz'],
    'explode':        ['random/explode1'],
    'click':          ['random/click_stereo', 'random/click'],
    'portal_trigger': ['random/levelup', 'liquid/lavapop'],
    'levelup':        ['random/levelup'],
    'slime_bonk':     ['damage/hit1', 'mob/slime/big1'],
    'fall_thud':      ['damage/fallsmall'],
    'eat':            ['random/eat1', 'random/eat2', 'random/eat3'],
    'orb_ding':       ['random/orb'],
    'water_splash':   ['liquid/splash', 'liquid/splash2'],
    'fire':           ['liquid/lavapop'],
    'zombie_groan':   ['step/gravel1', 'item/armor/equip_leather1'],
}


def _decode_mono(path):
    raw = subprocess.run(
        ['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', str(SR), '-f', 'f32le', 'pipe:1'],
        capture_output=True, check=True,
    ).stdout
    return np.frombuffer(raw, dtype=np.float32).copy()


def _decode_stereo(path):
    raw = subprocess.run(
        ['ffmpeg', '-v', 'error', '-i', path, '-ac', '2', '-ar', str(SR), '-f', 'f32le', 'pipe:1'],
        capture_output=True, check=True,
    ).stdout
    return np.frombuffer(raw, dtype=np.float32).reshape((-1, 2)).copy()


def build_ep11_audio(meta, out_wav):
    total_sec = float(meta['duration_sec'])
    n = int(round(total_sec * SR))
    mix_mus = np.zeros((n, 2), dtype=np.float32)
    mix_sfx = np.zeros((n, 2), dtype=np.float32)

    # Dynamic Kevin MacLeod score matched 1-to-1 to the 5 acts of ep11-pov-isekai!
    music_cues = [
        (0.0,  9.8,  'Run Amok',      -2.0),  # Act 1: Night Camp TNT Zombie Ambush!
        # 9.8..11.2 = dramatic silence on black screen!
        (11.2, 21.2, 'Sneaky Snitch', -2.5),  # Act 2: "A few hours earlier..." Desk -> Portal Vortex!
        (21.2, 48.0, 'Carefree',      -2.0),  # Act 3-4: Sunny Maizen Village + Melon Knockdown + Introductions!
        (48.0, total_sec, 'Life of Riley', -2.0),  # Act 5: Village pan + Entering House + Sister Compass Quest!
    ]

    for t0, t1, title, gdb in music_cues:
        mp3 = os.path.join(MUSIC_DIR, f'{title}.mp3')
        if not os.path.exists(mp3):
            continue
        src = _decode_stereo(mp3)
        i0, i1 = max(0, int(round(t0 * SR))), min(n, int(round(t1 * SR)))
        seg_len = i1 - i0
        if seg_len <= 0:
            continue
        reps = (seg_len + len(src) - 1) // len(src)
        seg = np.tile(src, (reps, 1))[:seg_len].copy()
        rms = float(np.sqrt(np.mean(seg ** 2)) + 1e-9)
        seg *= min(3.5, (0.14 * (10.0 ** (gdb / 20.0))) / rms)
        fade = min(int(0.28 * SR), seg_len // 4)
        if fade > 0:
            ramp = np.linspace(0.0, 1.0, fade, dtype=np.float32)[:, None]
            seg[:fade] *= ramp
            seg[-fade:] *= ramp[::-1]
        mix_mus[i0:i1] += seg

    sfx_cache = {}
    used_sfx = 0
    for idx, (t_sec, cue, gdb) in enumerate(meta['sfx_events']):
        cands = MC_FOLEY_MAP.get(cue, [])
        if not cands:
            continue
        rel = cands[idx % len(cands)]
        ogg = os.path.join(SOUNDS_DIR, *rel.split('/')) + '.ogg'
        if not os.path.exists(ogg):
            continue
        if ogg not in sfx_cache:
            arr = _decode_mono(ogg)
            # RMS-normalize raw quiet Minecraft .ogg files to 0.23 RMS so EVERY action pops cleanly!
            rms = float(np.sqrt(np.mean(arr ** 2)) + 1e-9)
            arr = arr * min(8.0, 0.23 / rms)
            pk = float(np.max(np.abs(arr)) + 1e-9)
            if pk > 0.92:
                arr *= 0.92 / pk
            sfx_cache[ogg] = arr
        s = sfx_cache[ogg] * (10.0 ** (float(gdb) / 20.0))
        i0 = max(0, int(round(float(t_sec) * SR)))
        i1 = min(n, i0 + len(s))
        if i1 > i0:
            mix_sfx[i0:i1, 0] += s[:i1 - i0]
            mix_sfx[i0:i1, 1] += s[:i1 - i0]
            used_sfx += 1

    full = mix_mus + mix_sfx
    pk = float(np.max(np.abs(full)) + 1e-9)
    if pk > 0.96:
        full *= 0.96 / pk

    pcm16 = np.clip(np.round(full * 32767.0), -32768, 32767).astype(np.int16)
    raw_wav = out_wav + '.raw.wav'
    with wave.open(raw_wav, 'wb') as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm16.tobytes())

    # Broadcast loudness normalize cleanly to -14 LUFS
    subprocess.run([
        'ffmpeg', '-y', '-v', 'error', '-i', raw_wav,
        '-af', 'loudnorm=I=-14:TP=-1.2:LRA=9',
        '-ar', str(SR), '-ac', '2', out_wav,
    ], check=True)
    os.remove(raw_wav)
    print(f'[hud_compositor] Mixed {used_sfx} authentic Minecraft .ogg cues + 4 KM tracks -> {out_wav}')


def composite_full_video():
    frames_dir = os.path.join(RENDER_DIR, 'frames')
    raw_mp4 = os.path.join(RENDER_DIR, 'ep11_pov_raw.mp4')
    meta_path = os.path.join(RENDER_DIR, 'ep11_pov_meta.json')
    out_wav = os.path.join(RENDER_DIR, 'ep11_pov_master.wav')
    out_mp4 = os.path.join(RENDER_DIR, 'ep11-pov-pilot-60fps.mp4')

    with open(meta_path, 'r', encoding='utf-8') as f:
        meta = json.load(f)

    build_ep11_audio(meta, out_wav)

    w, h = 1280, 720
    fps = int(meta['fps'])
    total_frames = int(meta['total_frames'])

    hud_cache = {}
    cap_cache = {}

    use_seq = os.path.exists(os.path.join(frames_dir, '0001.jpg'))
    dec_cmd = (
        ['ffmpeg', '-v', 'error', '-framerate', str(fps), '-i', os.path.join(frames_dir, '%04d.jpg'), '-f', 'rawvideo', '-pix_fmt', 'rgb24', 'pipe:1']
        if use_seq else
        ['ffmpeg', '-v', 'error', '-i', raw_mp4, '-f', 'rawvideo', '-pix_fmt', 'rgb24', 'pipe:1']
    )
    dec = subprocess.Popen(dec_cmd, stdout=subprocess.PIPE)
    enc = subprocess.Popen([
        'ffmpeg', '-y', '-v', 'error',
        '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}', '-r', str(fps), '-i', 'pipe:0',
        '-i', out_wav,
        '-c:v', 'libx264', '-preset', 'fast', '-crf', '17', '-pix_fmt', 'yuv420p',
        '-c:a', 'aac', '-b:a', '192k', '-shortest',
        out_mp4,
    ], stdin=subprocess.PIPE)

    frame_bytes = w * h * 3
    hud_states = meta['hud_state']
    bubbles = meta['bubbles']
    hs_idx = 0

    for fi in range(total_frames):
        buf = dec.stdout.read(frame_bytes)
        if len(buf) < frame_bytes:
            break
        t = fi / float(fps)
        while hs_idx + 1 < len(hud_states) and t >= hud_states[hs_idx]['t1']:
            hs_idx += 1
        st = hud_states[hs_idx]

        im = Image.frombytes('RGB', (w, h), buf).convert('RGBA')

        if st.get('hud', True):
            hkey = (st.get('item'), int(st.get('hearts', 10)))
            if hkey not in hud_cache:
                hud_cache[hkey] = build_hud_layer(w, h, item_name=hkey[0], hearts=hkey[1])
            im = Image.alpha_composite(im, hud_cache[hkey])

        cap = st.get('caption')
        if cap:
            if cap not in cap_cache:
                cap_cache[cap] = make_pixel_caption(w, h, cap)
            im = Image.alpha_composite(im, cap_cache[cap])

        for b in bubbles:
            if b['t0'] <= t <= b['t1']:
                dt = t - b['t0']
                pop = min(1.0, 0.55 + 0.45 * (dt / 0.10)) if dt < 0.10 else 1.0
                im = draw_speech_bubble(im, b['text'], b['xy'], pop_scale=pop)

        enc.stdin.write(im.convert('RGB').tobytes())

    dec.stdout.close()
    enc.stdin.close()
    dec.wait()
    enc.wait()

    import shutil
    shutil.copy2(out_mp4, ARTIFACT_MP4)
    print(f'[hud_compositor] DONE 60fps Master -> {out_mp4} (copied to {ARTIFACT_MP4})')


if __name__ == '__main__':
    composite_full_video()
