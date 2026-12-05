"""Generates 22 punchy cartoon slapstick SFX WAVs (48kHz) to pair with authentic Minecraft OGGs for non-verbal Ligabka comedy."""
import math
import os
import wave
import numpy as np

try:
    from . import SFX_CUSTOM_DIR
except ImportError:
    SFX_CUSTOM_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sfx_custom')

SR = 48000


def _write_wav(path, sig):
    sig = np.asarray(sig, dtype=np.float64)
    peak = np.max(np.abs(sig)) + 1e-9
    sig = np.clip(sig / max(1.0, peak) * 0.90, -1.0, 1.0)
    pcm = (sig * 32767.0).astype(np.int16)
    with wave.open(path, 'wb') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def _t(dur):
    return np.linspace(0.0, dur, int(SR * dur), endpoint=False)


def _sweep(f0, f1, dur, curve='exp', vib_hz=0.0, vib_amt=0.0):
    t = _t(dur)
    u = t / max(dur, 1e-6)
    if curve == 'exp':
        freq = f0 * ((f1 / max(f0, 1.0)) ** u)
    else:
        freq = f0 + (f1 - f0) * u
    if vib_hz > 0:
        freq = freq * (1.0 + vib_amt * np.sin(2 * np.pi * vib_hz * t))
    phase = 2 * np.pi * np.cumsum(freq) / SR
    return t, phase


def _lp(sig, cutoff_hz):
    # Simple 1-pole lowpass filter
    rc = 1.0 / (2 * np.pi * cutoff_hz)
    dt = 1.0 / SR
    a = dt / (rc + dt)
    out = np.empty_like(sig)
    y = 0.0
    for i in range(len(sig)):
        y += a * (sig[i] - y)
        out[i] = y
    return out


def generate_all(force=False):
    os.makedirs(SFX_CUSTOM_DIR, exist_ok=True)
    rng = np.random.default_rng(42)

    def make(name, fn):
        p = os.path.join(SFX_CUSTOM_DIR, f'{name}.wav')
        if force or not os.path.exists(p):
            _write_wav(p, fn())
        return p

    # 1. Boing (spring bounce)
    def s_boing():
        t, ph = _sweep(130, 520, 0.55, 'exp', vib_hz=22, vib_amt=0.14)
        env = np.exp(-t * 4.5) * np.minimum(1.0, t / 0.015)
        return (np.sin(ph) + 0.35 * np.sin(2 * ph) + 0.15 * np.sin(3 * ph)) * env

    # 2. Bonk (hollow cartoon knock)
    def s_bonk():
        t, ph = _sweep(460, 145, 0.24, 'exp')
        env = np.exp(-t * 15.0) * np.minimum(1.0, t / 0.004)
        click = rng.normal(0, 0.5, len(t)) * np.exp(-t * 70.0)
        return (np.sin(ph) + 0.4 * np.sin(2.4 * ph)) * env + click * 0.45

    # 3. Slide whistle up / down
    def s_slide_up():
        t, ph = _sweep(420, 1750, 0.38, 'exp')
        env = np.sin(np.pi * (t / 0.38)) ** 0.4
        return (np.sin(ph) + 0.18 * np.sin(2 * ph)) * env

    def s_slide_down():
        t, ph = _sweep(1680, 320, 0.48, 'exp')
        env = np.sin(np.pi * (t / 0.48)) ** 0.35
        return (np.sin(ph) + 0.18 * np.sin(2 * ph)) * env

    # 4. Whoosh & Whip-crack
    def s_whoosh():
        t = _t(0.32)
        nz = rng.normal(0, 1.0, len(t))
        f1 = _lp(nz, 1800) - _lp(nz, 240)
        env = np.sin(np.pi * t / 0.32) ** 1.4
        return f1 * env * 2.2

    def s_whip():
        t = _t(0.24)
        nz = rng.normal(0, 1.0, len(t))
        sw = _lp(nz, 3400) * np.exp(-((t - 0.10) / 0.045) ** 2)
        crack = rng.normal(0, 1.4, len(t)) * np.exp(-((t - 0.14) / 0.006) ** 2)
        return sw * 1.4 + crack

    # 5. Eye pop (juicy cartoon pop!)
    def s_eye_pop():
        t, ph = _sweep(260, 1480, 0.14, 'exp')
        env = np.exp(-t * 22.0) * np.minimum(1.0, t / 0.005)
        return np.sin(ph) * env

    # 6. Prison Alarm Klaxon
    def s_alarm():
        t = _t(1.1)
        freq = np.where((t % 0.42) < 0.21, 780.0, 560.0)
        ph = 2 * np.pi * np.cumsum(freq) / SR
        sig = np.tanh(2.2 * (np.sin(ph) + 0.35 * np.sin(3 * ph)))
        env = np.minimum(1.0, t / 0.04) * np.minimum(1.0, (1.1 - t) / 0.08)
        return sig * env * 0.55

    # 7. Laser Zap
    def s_laser_zap():
        t, ph = _sweep(2800, 190, 0.34, 'exp', vib_hz=48, vib_amt=0.06)
        env = np.exp(-t * 7.5) * np.minimum(1.0, t / 0.004)
        return np.tanh(1.8 * (np.sin(ph) + 0.5 * np.sin(2 * ph))) * env * 0.75

    # 8. Heart Chime (sparkly love curse arpeggio!)
    def s_heart_chime():
        t = _t(0.75)
        out = np.zeros_like(t)
        for i, f in enumerate((784.0, 987.8, 1174.7, 1568.0, 1975.5)):
            t0 = i * 0.07
            m = t >= t0
            dt = t[m] - t0
            out[m] += (np.sin(2 * np.pi * f * dt) + 0.3 * np.sin(4 * np.pi * f * dt)) * np.exp(-dt * 6.5) * 0.35
        return out

    # 9. Vine Boom (deep dramatic bass shock hit!)
    def s_vine_boom():
        t, ph = _sweep(145, 34, 0.85, 'exp')
        env = np.exp(-t * 3.8) * np.minimum(1.0, t / 0.008)
        punch = np.sin(2 * np.pi * 80 * t) * np.exp(-t * 25.0)
        return np.tanh(1.9 * (np.sin(ph) * env + 0.6 * punch)) * 0.92

    # 10. Lava Sizzle
    def s_sizzle():
        t = _t(0.9)
        nz = rng.normal(0, 1.0, len(t))
        hi = nz - _lp(nz, 2200)
        env = np.sin(np.pi * t / 0.9) ** 0.6
        return hi * env * 0.55

    # 11. Cartoon Gasp (non-verbal high surprise squeak!)
    def s_gasp():
        t, ph = _sweep(480, 1280, 0.22, 'exp')
        env = np.sin(np.pi * t / 0.22) ** 0.7
        return (np.sin(ph) + 0.45 * np.sin(2 * ph) + 0.2 * np.sin(3 * ph)) * env * 0.65

    # 12. Cartoon Yelp/Scream (non-verbal frantic comic yell!)
    def s_scream():
        t, ph = _sweep(960, 620, 0.68, 'lin', vib_hz=18, vib_amt=0.09)
        env = np.minimum(1.0, t / 0.03) * np.exp(-t * 1.6) * np.minimum(1.0, (0.68 - t) / 0.08)
        sig = np.tanh(1.6 * (np.sin(ph) + 0.5 * np.sin(2 * ph) + 0.3 * np.sin(3 * ph)))
        return sig * env * 0.58

    # 13. Evil Villain Laugh (staccato bouncy contour!)
    def s_evil_laugh():
        t = _t(0.95)
        out = np.zeros_like(t)
        for i, f in enumerate((320, 295, 270, 250, 225)):
            t0 = i * 0.165
            m = (t >= t0) & (t < t0 + 0.14)
            dt = t[m] - t0
            ph = 2 * np.pi * f * dt * (1.0 - 0.18 * (dt / 0.14))
            env = np.sin(np.pi * dt / 0.14) ** 0.6
            out[m] += np.tanh(1.5 * (np.sin(ph) + 0.5 * np.sin(2 * ph) + 0.3 * np.sin(3 * ph))) * env * 0.55
        return out

    # 14. Happy Giggle
    def s_giggle():
        t = _t(0.65)
        out = np.zeros_like(t)
        for i, f in enumerate((620, 740, 680, 860)):
            t0 = i * 0.13
            m = (t >= t0) & (t < t0 + 0.11)
            dt = t[m] - t0
            ph = 2 * np.pi * f * dt * (1.0 + 0.15 * (dt / 0.11))
            out[m] += (np.sin(ph) + 0.35 * np.sin(2 * ph)) * np.sin(np.pi * dt / 0.11) * 0.55
        return out

    # 15. Slime Bounce
    def s_slime():
        t, ph = _sweep(180, 660, 0.36, 'exp', vib_hz=28, vib_amt=0.18)
        env = np.exp(-t * 6.5) * np.minimum(1.0, t / 0.008)
        return (np.sin(ph) + 0.4 * np.sin(1.5 * ph)) * env

    # 16. Water Geyser Splash
    def s_geyser():
        t = _t(1.1)
        nz = rng.normal(0, 1.0, len(t))
        band = _lp(nz, 2800) - _lp(nz, 180)
        env = np.minimum(1.0, t / 0.06) * np.exp(-t * 1.8)
        return band * env * 2.0

    # 17. Crystal Shatter
    def s_shatter():
        t = _t(0.85)
        out = np.zeros_like(t)
        for i in range(14):
            t0 = rng.uniform(0.0, 0.32)
            f = rng.uniform(1400, 4800)
            m = t >= t0
            dt = t[m] - t0
            out[m] += np.sin(2 * np.pi * f * dt) * np.exp(-dt * rng.uniform(10, 24)) * 0.22
        return out

    # 18. Tada Victory Fanfare
    def s_tada():
        t = _t(1.15)
        out = np.zeros_like(t)
        notes = [(0.0, 523.25, 0.16), (0.16, 659.25, 0.16), (0.32, 783.99, 0.78), (0.32, 1046.5, 0.78)]
        for t0, f, d in notes:
            m = (t >= t0) & (t < t0 + d)
            dt = t[m] - t0
            env = np.minimum(1.0, dt / 0.015) * np.exp(-dt * (2.2 if d > 0.3 else 6.0))
            out[m] += (np.sin(2 * np.pi * f * dt) + 0.4 * np.sin(4 * np.pi * f * dt) + 0.2 * np.sin(6 * np.pi * f * dt)) * env * 0.32
        return out

    # 19. Minecart Clack
    def s_minecart():
        t = _t(1.2)
        out = np.zeros_like(t)
        for k in range(8):
            t0 = k * 0.145
            m = (t >= t0) & (t < t0 + 0.07)
            dt = t[m] - t0
            out[m] += (np.sin(2 * np.pi * (420 + (k % 2) * 110) * dt) + 0.5 * rng.normal(0, 0.4, len(dt))) * np.exp(-dt * 45)
        return out * 0.7

    # 20. Gulp / Swallow
    def s_gulp():
        t, ph = _sweep(320, 580, 0.20, 'exp')
        env = np.sin(np.pi * t / 0.20) ** 1.2
        return np.sin(ph) * env * 0.75

    # 21. Dizzy Twinkle
    def s_dizzy():
        t = _t(0.9)
        out = np.zeros_like(t)
        for i, f in enumerate((1175, 1397, 1175, 1568, 1397, 1760)):
            t0 = i * 0.12
            m = t >= t0
            dt = t[m] - t0
            out[m] += np.sin(2 * np.pi * f * dt) * np.exp(-dt * 11.0) * 0.3
        return out

    # 22. Heavy Metal Clang (iron bars / collar!)
    def s_clang():
        t = _t(0.55)
        sig = (np.sin(2 * np.pi * 340 * t) + 0.7 * np.sin(2 * np.pi * 587 * t) +
               0.5 * np.sin(2 * np.pi * 912 * t) + 0.35 * np.sin(2 * np.pi * 1430 * t))
        env = np.exp(-t * 7.0) * np.minimum(1.0, t / 0.003)
        return sig * env * 0.5

    catalog = {
        'boing': s_boing, 'bonk': s_bonk, 'slide_up': s_slide_up, 'slide_down': s_slide_down,
        'whoosh': s_whoosh, 'whip': s_whip, 'eye_pop': s_eye_pop, 'alarm': s_alarm,
        'laser_zap': s_laser_zap, 'heart_chime': s_heart_chime, 'vine_boom': s_vine_boom,
        'sizzle': s_sizzle, 'gasp': s_gasp, 'scream': s_scream, 'evil_laugh': s_evil_laugh,
        'giggle': s_giggle, 'slime': s_slime, 'geyser': s_geyser, 'shatter': s_shatter,
        'tada': s_tada, 'minecart': s_minecart, 'gulp': s_gulp, 'dizzy': s_dizzy, 'clang': s_clang,
    }
    for name, fn in catalog.items():
        make(name, fn)
    return list(catalog.keys())


if __name__ == '__main__':
    names = generate_all(force=True)
    print(f'Generated {len(names)} cartoon SFX WAVs -> {SFX_CUSTOM_DIR}')
