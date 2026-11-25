"""The music of the new scenes of the beach (x01 ...), made as make-music.py makes the music of the parts (its functions,
imported as they are): one track per scene, sections by mood as shares of the scene's length, read from its plan.

    E:\\ai-voice\\.venv\\Scripts\\python.exe ext_music.py [x01 x02 ...]   ->  E:/ai-voice/work/ep2-11labs/music/<scene>.wav

The tracks are of the same library and licence as make-music.py's (Kevin MacLeod, CC BY 4.0); the ones used here are
written to ../music/CREDITS-new-scenes.txt (make-music.py's CREDITS.txt is its own).
"""
import importlib.util
import os
import sys

import numpy as np
import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('make_music', os.path.join(HERE, 'make-music.py'))
mm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mm)

PARTS = {
    'x01': [(0, 0.55, 'silly'), (0.55, 0.9, 'beach'), (0.9, 1.0, 'tense')],
    'x02': [(0, 0.65, 'tense'), (0.65, 1.0, 'silly')],
    'x03': [(0, 1.0, 'silly')],
    'x04': [(0, 0.45, 'fanfare'), (0.45, 0.8, 'tense'), (0.8, 1.0, 'silly')],
    'x05': [(0, 0.15, 'fanfare'), (0.15, 0.85, 'silly'), (0.85, 1.0, 'beach')],
    'x06': [(0, 0.2, 'fanfare'), (0.2, 0.8, 'epic'), (0.8, 1.0, 'tense')],
    'x07': [(0, 0.7, 'silly'), (0.7, 1.0, 'tense')],
    'x08': [(0, 0.6, 'epic'), (0.6, 1.0, 'tense')],
    'x09': [(0, 0.75, 'epic'), (0.75, 1.0, 'silly')],
    'x10': [(0, 0.6, 'fanfare'), (0.6, 1.0, 'beach')],
    'x11': [(0, 0.3, 'fanfare'), (0.3, 0.85, 'silly'), (0.85, 1.0, 'tense')],
    'x12': [(0, 1.0, 'silly')],
}


def main():
    want = sys.argv[1:] or list(PARTS)
    os.makedirs(mm.OUT, exist_ok=True)
    for k, pid in enumerate(PARTS):
        if pid not in want or not os.path.exists(os.path.join(mm.PLANS, pid, 'plan.json')):
            continue
        end = mm.length_of(pid)
        tr = mm.Track(end)
        for j, (a, b, mood) in enumerate(PARTS[pid]):
            a, b = a * end, b * end
            part = mm.Track(end)
            # another place of the library's tracks than the parts take (k + 3): the new scenes do not open alike
            mt = mm.mood_track(mood, k + 3, j)
            if mt is not None:
                need = int((b - a + 0.6) * mm.SR)
                off = int(((7 * k + 11 * j) % 40) * mm.SR) % max(1, len(mt) - need)
                piece = mt[off:off + need]
                i0 = int(a * mm.SR)
                n = min(len(piece), len(part.buf) - i0)
                part.buf[i0:i0 + n] += piece[:n]
            else:
                mm.play(part, a, b + 0.6, mood, seed=500 + 100 * k + j)
            mask = np.zeros_like(part.buf)
            mask[int(a * mm.SR):int((b + 0.5) * mm.SR)] = 1
            mm.fade(mask, a, a + 0.15, True)
            mm.fade(mask, b, b + 0.5, False)
            tr.buf += part.buf * mask
        x = tr.buf[:int((end + 1.0) * mm.SR)]
        x /= max(1e-6, np.abs(x).max()) / 0.8
        # the music plays to the very end of the scene and only dips at the cut (the manager, 25.11: a quiet tail
        # after a scene gives the film away as generated)
        x = x[:int((end + 0.05) * mm.SR)]
        mm.fade(x, end - 0.3, end + 0.05, False)
        sf.write(f'{mm.OUT}/{pid}.wav', np.stack([x, x], axis=1), mm.SR)
        print(pid, f'{end:.1f} s', [s[2] for s in PARTS[pid]])
    with open(os.path.join(os.path.dirname(HERE), 'music', 'CREDITS-new-scenes.txt'), 'w', encoding='utf-8') as f:
        f.write('Music by Kevin MacLeod (incompetech.com), licensed under Creative Commons: By Attribution 4.0, http://creativecommons.org/licenses/by/4.0/' + chr(10))
        for n in mm.USED:
            f.write(f'"{n}" Kevin MacLeod (incompetech.com)' + chr(10))
    print('tracks:', ', '.join(mm.USED))


if __name__ == '__main__':
    main()
