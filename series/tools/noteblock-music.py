"""Background music of episode 1, made from the game's own note block sounds (series/sounds/note/*.ogg): six moods,
each a 100 s piece with a chord progression, a melody in motifs (A A B A), a bass line and drums of note blocks.
Our own music, nothing copied; the instruments are the game's.

    python series/tools/noteblock-music.py   ->  series/sounds/music/<mood>.ogg
"""
import os
import random
import subprocess

import numpy as np
import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
SND = os.path.join(os.path.dirname(HERE), 'sounds')
OUT = os.path.join(SND, 'music')
SR = 48000
# the pitch the sample of each instrument has at ratio 1 (midi), as the game tunes its note blocks
BASE = {'harp': 66, 'bass': 42, 'bell': 90, 'flute': 78, 'guitar': 54, 'icechime': 90, 'iron_xylophone': 66,
        'bit': 66, 'banjo': 66, 'pling': 66, 'didgeridoo': 42, 'cow_bell': 78, 'xylobone': 90, 'harp2': 66}
_cache = {}


def sample(name):
    if name not in _cache:
        x, sr = sf.read(os.path.join(SND, 'note', f'{name}.ogg'), dtype='float32', always_2d=True)
        x = x.mean(axis=1)
        if sr != SR:
            x = np.interp(np.arange(0, len(x), sr / SR), np.arange(len(x)), x).astype(np.float32)
        _cache[name] = x
    return _cache[name]


def note(buf, t, inst, midi, vel=0.6, pan=0.0, length=None):
    x = sample(inst)
    ratio = 2 ** ((midi - BASE.get(inst, 66)) / 12)
    idx = np.arange(0, len(x) - 1, ratio)
    y = np.interp(idx, np.arange(len(x)), x) * vel
    if length:
        n = int(length * SR)
        if len(y) > n:
            fade = np.linspace(1, 0, min(2400, n))
            y = y[:n].copy()
            y[-len(fade):] *= fade
    i = int(t * SR)
    j = min(len(buf), i + len(y))
    if j <= i:
        return
    l, r = (1 - pan) / 2 + 0.25, (1 + pan) / 2 + 0.25
    buf[i:j, 0] += y[:j - i] * l
    buf[i:j, 1] += y[:j - i] * r


def drum(buf, t, kind, vel):
    note(buf, t, kind if kind in ('bd', 'snare', 'hat') else 'bd', 66, vel)


# moods: key (midi of the root), scale, chords (degrees), tempo, melody instrument, pad, bass, drums pattern
MAJOR, MINOR = [0, 2, 4, 5, 7, 9, 11], [0, 2, 3, 5, 7, 8, 10]
MOODS = {
    'playful': dict(root=60, scale=MAJOR, chords=[0, 5, 3, 4], bpm=116, lead='pling', pad='harp', bass='bass', drums='bounce', seed=1),
    'tension': dict(root=57, scale=MINOR, chords=[0, 0, 5, 4], bpm=96, lead='bell', pad='harp', bass='bass', drums='pulse', seed=2),
    'sad': dict(root=57, scale=MINOR, chords=[0, 5, 2, 6], bpm=72, lead='flute', pad='harp', bass='bass', drums='none', seed=3),
    'wedding': dict(root=65, scale=MAJOR, chords=[0, 3, 4, 0], bpm=92, lead='icechime', pad='harp', bass='bass', drums='soft', seed=4),
    'action': dict(root=52, scale=MINOR, chords=[0, 6, 5, 4], bpm=144, lead='bit', pad='guitar', bass='bass', drums='rock', seed=5),
    'finale': dict(root=60, scale=MAJOR, chords=[0, 4, 5, 3], bpm=100, lead='flute', pad='harp', bass='bass', drums='soft', seed=6),
    'night': dict(root=62, scale=MINOR, chords=[0, 5, 3, 6], bpm=84, lead='harp', pad='iron_xylophone', bass='bass', drums='pulse', seed=7),
}


def chord_tones(m, deg):
    sc, root = m['scale'], m['root']
    return [root + sc[(deg + k) % 7] + 12 * ((deg + k) // 7) for k in (0, 2, 4)]


def compose(name, seconds=100.0):
    m = MOODS[name]
    rnd = random.Random(m['seed'])
    beat = 60 / m['bpm']
    bar = 4 * beat
    bars = int(seconds / bar)
    buf = np.zeros((int(seconds * SR) + SR * 3, 2), dtype=np.float32)
    # two motifs of one bar each: rhythms (in beats) and steps along the chord
    def motif():
        rhythm = rnd.choice([[1, 1, 1, 1], [0.5, 0.5, 1, 1, 1], [1, 0.5, 0.5, 2], [1.5, 0.5, 1, 1], [0.5, 0.5, 0.5, 0.5, 2]])
        steps = [rnd.choice([0, 1, 2, 3, 2, 1, 4]) for _ in rhythm]
        return rhythm, steps
    A, B = motif(), motif()
    form = [A, A, B, A]
    for b in range(bars):
        t0 = b * bar
        deg = m['chords'][b % len(m['chords'])]
        tones = chord_tones(m, deg)
        # pad: the chord broken over the bar
        for k in range(4):
            note(buf, t0 + k * beat, m['pad'], tones[k % 3] - 12 + (12 if k == 3 else 0), 0.28, pan=-0.3)
        # bass: root on 1 and 3, fifth on the and of 4
        note(buf, t0, m['bass'], tones[0] - 12, 0.55, length=beat * 1.8)
        note(buf, t0 + 2 * beat, m['bass'], tones[0] - 12, 0.45, length=beat * 1.5)
        note(buf, t0 + 3.5 * beat, m['bass'], tones[2] - 12, 0.35, length=beat * 0.5)
        # melody: the motif of the bar in the form, over the chord; the last 2 bars of 8 rest (breath)
        if b % 8 < 7:
            rhythm, steps = form[b % 4]
            t = t0
            scale_notes = [m['root'] + 12 + s for s in m['scale']] + [m['root'] + 24 + s for s in m['scale']]
            base_i = min(range(len(scale_notes)), key=lambda i: abs(scale_notes[i] - (tones[0] + 12)))
            for r, st in zip(rhythm, steps):
                n = scale_notes[min(len(scale_notes) - 1, base_i + st + (1 if b % 8 >= 4 and form[b % 4] is B else 0))]
                note(buf, t, m['lead'], n, 0.42, pan=0.25)
                t += r * beat
        # drums
        d = m['drums']
        for k in range(8):
            tt = t0 + k * beat / 2
            if d == 'bounce':
                if k % 4 == 0: drum(buf, tt, 'bd', 0.5)
                if k % 4 == 2: drum(buf, tt, 'snare', 0.35)
                drum(buf, tt, 'hat', 0.12)
            elif d == 'rock':
                if k % 2 == 0: drum(buf, tt, 'bd', 0.55)
                if k % 4 == 2: drum(buf, tt, 'snare', 0.45)
                drum(buf, tt, 'hat', 0.15)
            elif d == 'pulse':
                if k % 4 == 0: drum(buf, tt, 'bd', 0.45)
                if k % 2 == 1: drum(buf, tt, 'hat', 0.08)
            elif d == 'soft':
                if k == 0: drum(buf, tt, 'bd', 0.35)
                if k == 4: drum(buf, tt, 'snare', 0.18)
    buf = buf[:int(seconds * SR)]
    # gentle fade at both ends, the level a quiet bed under voices
    f = int(1.5 * SR)
    buf[:f] *= np.linspace(0, 1, f)[:, None]
    buf[-f:] *= np.linspace(1, 0, f)[:, None]
    peak = np.abs(buf).max()
    buf = buf / max(peak, 1e-6) * 0.7
    os.makedirs(OUT, exist_ok=True)
    # (libsndfile of this machine overflows its stack writing a long OGG: a WAV, then ffmpeg)
    wav = os.path.join(OUT, f'{name}.wav')
    sf.write(wav, buf, SR)
    subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', wav, '-c:a', 'libvorbis', '-q:a', '6', os.path.join(OUT, f'{name}.ogg')], check=True)
    os.remove(wav)
    print(name, f'{seconds:.0f} s', f"{m['bpm']} bpm")


if __name__ == '__main__':
    for mood in MOODS:
        compose(mood)
