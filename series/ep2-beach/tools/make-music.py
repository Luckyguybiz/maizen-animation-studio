"""The music of the second video, composed here from the note-block sounds of the game (our own tunes, no one else's
music): every part gets one track made of sections, each a mood (beach, tense, fanfare, epic, sunset), timed to the
part's own moments. Chords and a melody built from a motif, bass, drums; samples pitched by resampling.

    E:\\ai-voice\\.venv\\Scripts\\python.exe make-music.py        ->  E:/ai-voice/work/ep2/music/<part>.wav
"""
import json
import os
import random

import numpy as np
import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
SND = os.path.join(os.path.dirname(HERE), 'sounds', 'note')
OUT = 'E:/ai-voice/work/ep2-11labs/music'
SR = 48000

# the pitch each sample has as recorded (MIDI), as the game's note blocks have them (F#)
BASE = {'harp': 66, 'pling': 66, 'bell': 90, 'flute': 78, 'guitar': 54, 'iron_xylophone': 66, 'xylobone': 90, 'bit': 66,
        'banjo': 66, 'bass': 42, 'didgeridoo': 42, 'cow_bell': 78, 'trumpet': 66, 'icechime': 90}
_cache = {}


def sample(name):
    if name not in _cache:
        x, sr = sf.read(os.path.join(SND, f'{name}.ogg'), always_2d=True)
        x = x.mean(axis=1)
        if sr != SR:
            x = np.interp(np.arange(0, len(x) * SR / sr) * sr / SR, np.arange(len(x)), x)
        _cache[name] = x.astype(np.float32)
    return _cache[name]


def pitched(name, midi):
    x = sample(name)
    if name not in BASE:
        return x
    r = 2 ** ((midi - BASE[name]) / 12)
    idx = np.arange(0, len(x) - 1, r)
    return np.interp(idx, np.arange(len(x)), x).astype(np.float32)


class Track:
    def __init__(self, seconds):
        self.buf = np.zeros(int(seconds * SR) + SR * 3, dtype=np.float32)

    def hit(self, t, name, midi=None, gain=1.0):
        x = pitched(name, midi) if midi is not None else sample(name)
        i = int(t * SR)
        if i >= len(self.buf):
            return
        n = min(len(x), len(self.buf) - i)
        self.buf[i:i + n] += x[:n] * gain


# chords as scale degrees in a key; a mood is how a bar is played
MAJOR = [0, 2, 4, 5, 7, 9, 11]
MINOR = [0, 2, 3, 5, 7, 8, 10]


def chord(scale, root_deg):
    return [scale[(root_deg + k) % 7] + 12 * ((root_deg + k) // 7) for k in (0, 2, 4)]


MOODS = {
    #           bpm  key scale  progression       lead      pad        drums
    'beach':   (124, 60, MAJOR, [0, 4, 5, 3], 'pling', 'guitar', 'bright'),
    'fanfare': (118, 62, MAJOR, [0, 3, 4, 0], 'trumpet', 'harp', 'march'),
    'tense':   (132, 57, MINOR, [0, 0, 5, 4], 'bit', 'bass', 'pulse'),
    'epic':    (140, 57, MINOR, [0, 5, 3, 4], 'flute', 'harp', 'big'),
    'sunset':  (84, 60, MAJOR, [0, 5, 3, 4], 'harp', 'bell', 'none'),
    'silly':   (128, 65, MAJOR, [0, 3, 0, 4], 'banjo', 'xylobone', 'bright'),
}


def motif(rng, scale, length=8):
    """a little tune of scale steps: mostly steps, a leap now and then, rests on the off beats"""
    deg, out = 4, []
    for i in range(length):
        if i % 4 == 3 and rng.random() < 0.5:
            out.append(None)
            continue
        deg += rng.choice([-1, 1, 1, 2, -2, 0, 3])
        deg = max(0, min(9, deg))
        out.append(deg)
    return out


def play(tr, t0, t1, mood, seed):
    bpm, key, scale, prog, lead, pad, drums = MOODS[mood]
    rng = random.Random(seed)
    beat = 60 / bpm
    m = motif(rng, scale)
    m2 = motif(rng, scale)
    t, bar = t0, 0
    while t < t1 - 0.05:
        root = prog[bar % len(prog)]
        ch = chord(scale, root)
        # bass on 1 and 3 (and a walk on 4 in the bright moods)
        bass_note = key - 24 + scale[root % 7]
        for b in (0, 2):
            tr.hit(t + b * beat, 'bass', bass_note, 0.55)
        if drums in ('bright', 'march'):
            tr.hit(t + 3.5 * beat, 'bass', bass_note + 7, 0.35)
        if drums == 'pulse':
            for b in range(8):
                tr.hit(t + b * beat / 2, 'bass', bass_note, 0.35)
        # the chord: strummed on the off beats (bright), held (sunset, epic), stabs (march)
        if drums == 'bright':
            for b in (0.5, 1.5, 2.5, 3.5):
                for k, n in enumerate(ch):
                    tr.hit(t + b * beat + k * 0.012, pad, key + n, 0.22)
        elif drums in ('none', 'big'):
            for k, n in enumerate(ch):
                tr.hit(t + k * 0.03, pad, key + n, 0.28)
                tr.hit(t + 2 * beat + k * 0.03, pad, key + n + 12, 0.16)
        elif drums == 'march':
            for b in (0, 1, 2, 3):
                for n in ch:
                    tr.hit(t + b * beat, pad, key + n, 0.15)
        # the melody: the motif over the first half of every two bars, its answer over the second
        mel = m if bar % 2 == 0 else m2
        if mood != 'tense' or bar % 2 == 1:
            for i, d in enumerate(mel):
                if d is None:
                    continue
                n = key + 12 + scale[d % 7] + 12 * (d // 7)
                tr.hit(t + i * beat / 2, lead, n, 0.30 if mood != 'sunset' else 0.24)
        # drums
        if drums in ('bright', 'march', 'big', 'pulse'):
            for b in range(4):
                if drums != 'pulse' or b % 2 == 0:
                    tr.hit(t + b * beat, 'bd', None, 0.5 if b % 2 == 0 else 0.3)
                if b % 2 == 1:
                    tr.hit(t + b * beat, 'snare', None, 0.32)
                for h in (0, 0.5):
                    tr.hit(t + (b + h) * beat, 'hat', None, 0.12)
        if drums == 'big' and bar % 2 == 1:
            tr.hit(t + 3.5 * beat, 'snare', None, 0.4)
            tr.hit(t + 3.75 * beat, 'snare', None, 0.4)
        t += 4 * beat
        bar += 1


# the sections of every part as shares of its length (the plan's own length is read, so the music follows the shots)
PARTS = {
    'part12': [(0, 0.33, 'tense'), (0.33, 0.68, 'silly'), (0.68, 0.80, 'tense'), (0.80, 1.0, 'beach')],
    'part2v': [(0, 0.10, 'tense'), (0.10, 0.82, 'silly'), (0.82, 1.0, 'beach')],
    'part3': [(0, 1.0, 'beach')],
    'part4': [(0, 1.0, 'fanfare')],
    'part5': [(0, 0.77, 'silly'), (0.77, 1.0, 'tense')],
    'part6': [(0, 0.63, 'epic'), (0.63, 1.0, 'silly')],
    'part7': [(0, 0.33, 'tense'), (0.33, 1.0, 'silly')],
    'part4m': [(0, 0.45, 'silly'), (0.45, 1.0, 'beach')],
    'part8': [(0, 1.0, 'fanfare')],
    'part8s': [(0, 0.62, 'beach'), (0.62, 0.85, 'silly'), (0.85, 1.0, 'sunset')],
    'part8b': [(0, 1.0, 'sunset')],
    'part9': [(0, 0.25, 'sunset'), (0.25, 0.78, 'tense'), (0.78, 1.0, 'sunset')],
}
PLANS = os.path.join(os.path.dirname(HERE), 'scenes')


def length_of(pid):
    plan = json.load(open(os.path.join(PLANS, pid, 'plan.json'), encoding='utf-8'))
    return sum(s['dur'] for s in plan['shots'])


# the music of the series: the library of Kevin MacLeod (incompetech.com, CC BY 4.0; series/sounds/music-km), the
# owner's choice of 25.11; the tracks of a mood by turns, so parts do not repeat one another
KM_DIR = os.path.join(os.path.dirname(os.path.dirname(HERE)), 'sounds', 'music-km')
KM = {
    'beach': ['Carefree', 'Fun in a Bottle'],
    'silly': ['Monkeys Spinning Monkeys', 'Quirky Dog', 'Fluffing a Duck', 'Merry Go'],
    'tense': ['Sneaky Snitch', 'Hidden Agenda', 'Scheming Weasel faster', 'Sneaky Adventure'],
    'fanfare': ['The Builder', 'Hyperfun'],
    'epic': ['Run Amok', 'Pixel Peeker Polka - faster'],
    'sunset': ['Life of Riley', 'Carefree'],
}
USED = []
_km = {}


def mood_track(mood, k=0, j=0):
    """a track of the mood from the library, mono 48 kHz; which one goes by the part and the section"""
    names = KM.get(mood)
    if not names:
        return None
    name = names[(k + j) % len(names)]
    if name not in _km:
        import subprocess, tempfile
        tmp = os.path.join(tempfile.gettempdir(), 'km-' + name.replace(' ', '_') + '.wav')
        if not os.path.exists(tmp):
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', os.path.join(KM_DIR, name + '.mp3'), '-ac', '1', '-ar', str(SR), tmp], check=True)
        x, _ = sf.read(tmp)
        _km[name] = x.astype(np.float32)
    if name not in USED:
        USED.append(name)
    return _km[name]


def fade(x, t0, t1, up):
    i0, i1 = int(t0 * SR), int(t1 * SR)
    ramp = np.linspace(0, 1, max(1, i1 - i0)) if up else np.linspace(1, 0, max(1, i1 - i0))
    x[i0:i1] *= ramp[:len(x[i0:i1])]


def main():
    os.makedirs(OUT, exist_ok=True)
    for k, (pid, shares) in enumerate(PARTS.items()):
        end = length_of(pid)
        secs = [(a * end, b * end, m) for a, b, m in shares]
        tr = Track(end)
        for j, (a, b, mood) in enumerate(secs):
            part = Track(end)
            mt = mood_track(mood, k, j)
            if mt is not None:
                # the section is a slice of the mood's ElevenLabs track (the owner, 25.11: real music), each part and
                # section taking it from another place so the film does not repeat the same opening
                need = int((b - a + 0.6) * SR)
                off = 0
                piece = mt[off:off + need]
                i0 = int(a * SR)
                n = min(len(piece), len(part.buf) - i0)
                part.buf[i0:i0 + n] += piece[:n]
            else:
                play(part, a, b + 0.6, mood, seed=100 * k + j)
            seg = part.buf
            # each section fades in over a beat and out over half a second past its end
            mask = np.zeros_like(seg)
            i0, i1 = int(a * SR), int((b + 0.5) * SR)
            mask[i0:i1] = 1
            fade(mask, a, a + 0.15, True)
            fade(mask, b, b + 0.5, False)
            tr.buf += seg * mask
        x = tr.buf[:int((end + 1.0) * SR)]
        x /= max(1e-6, np.abs(x).max()) / 0.8
        fade(x, end - 1.0, end + 1.0, False)
        sf.write(f'{OUT}/{pid}.wav', np.stack([x, x], axis=1), SR)
        print(pid, f'{end:.1f} s', [s[2] for s in secs])
    # the credits the licence asks for (CC BY 4.0): every track used, by its author
    with open(os.path.join(os.path.dirname(HERE), 'music', 'CREDITS.txt'), 'w', encoding='utf-8') as f:
        f.write('Music by Kevin MacLeod (incompetech.com), licensed under Creative Commons: By Attribution 4.0, http://creativecommons.org/licenses/by/4.0/' + chr(10))
        for n in USED:
            f.write(f'"{n}" Kevin MacLeod (incompetech.com)' + chr(10))
    print('tracks:', ', '.join(USED))


if __name__ == '__main__':
    main()
