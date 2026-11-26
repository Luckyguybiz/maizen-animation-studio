"""What the library of the town holds beyond what the engine's build (cli-blocky.ts) writes: the series' own poses
(poses/poses.json, 103 poses the engine's code does not have), the words font (fonts/*, written by the engine's
tools/font-page.ts on 24.11) and the boxes of costumes of an earlier build (images/blocky_extra-*). A build into a new
folder lacks them: this copies them from the library in use and adds them to the new one's manifest, so that
studio/tools/lib-swap.mjs checks them as its own.

Order of a rebuild of the town (series/tests/town/lib):

    python series/tools/make-town.py                                   -> series/world/town.json
    (from sancho-engine) node packages/assets/src/cli-blocky.ts --scene ../series/world/town.json
        --out ../series/tests/town/lib-new --textures .cache/blocky/textures-26.3/block --skins ../series/skins --look reference
    python series/tools/town-lib-extras.py series/tests/town/lib series/tests/town/lib-new
    node studio/tools/lib-swap.mjs --lib series/tests/town/lib

Checked 25.11.2026: a build so made is the library in use byte for byte, but for these files and the manifest.

On another machine there is no library in use (series/**/lib/ is not in git): the same files are kept in git in
series/tools/town-lib-extras/ (a copy of 26.11.2026, 34 files, 250 KB), and that folder goes as the first argument:

    python series/tools/town-lib-extras.py series/tools/town-lib-extras series/tests/town/lib-new
    (no library yet, so no swap: rename series/tests/town/lib-new to series/tests/town/lib)

Another library of the series takes the words font alone (its poses and costumes are its own):

    python series/tools/town-lib-extras.py series/tools/town-lib-extras series/ep2-beach/lib-new --only fonts

(the beach, 26.11.2026: its library had no fonts/words.json, so its three titles were in the game's pixel font and the
norm `words` named it. The page of the words font is not in the key of a shot without words: the swap makes old only
the shots with titles.)

The game's textures of the build (.cache/blocky/textures-26.3 of the engine) are not in git either: they are unpacked
from the user's own copy of the game (studio/README.md, «Продолжить на другом устройстве»).
A pose added to the library in use by hand must be copied here too, or the other machine will not have it.
"""
import hashlib
import json
import os
import shutil
import sys

KIND = {'fonts': 'font', 'poses': 'data', 'images': 'image', 'props': 'prop'}
# Records of props the engine's build does not write. cake_set: the cake as it stands on the ground. The build's own
# `cake` is turned 55 degrees in its record to lie level on the forearms of the pose carry_front, and a plan has no
# word to turn a prop of the place back: set on the ground it stood on its edge, half in the ground (episode 1, s16,
# s16b, s17, the sheets of 26.11.2026). The same mesh, upright, its bottom on the ground. stagekit.mjs puts it where a
# script sets a cake that does not fly.
SET_PROPS = ('cake_set.json',)


def extras(old, only=None):
    out = []
    for rel in ('poses/poses.json',):
        out.append(rel)
    for f in sorted(os.listdir(os.path.join(old, 'fonts'))):
        out.append(f'fonts/{f}')
    for f in sorted(os.listdir(os.path.join(old, 'images'))):
        if f.startswith('blocky_extra-'):
            out.append(f'images/{f}')
    for f in SET_PROPS:
        if os.path.exists(os.path.join(old, 'props', f)):
            out.append(f'props/{f}')
    return [rel for rel in out if not only or rel.split('/')[0] in only]


def main():
    old, new = sys.argv[1], sys.argv[2]
    only = set(sys.argv[sys.argv.index('--only') + 1].split(',')) if '--only' in sys.argv else None
    man_file = os.path.join(new, 'manifest.json')
    man = json.load(open(man_file, encoding='utf-8'))
    have = {e['path']: e for e in man['entries']}
    added = []
    for rel in extras(old, only):
        dst = os.path.join(new, rel)
        # (a file that is there already is left only when it is the same file: a copy of the library in use, taken to swap
        # one thing, kept the words font of before and the table put right on 26.11.2026 did not reach it)
        if os.path.exists(dst) and open(dst, 'rb').read() == open(os.path.join(old, rel), 'rb').read():
            continue
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(os.path.join(old, rel), dst)
        body = open(dst, 'rb').read()
        e = {'path': rel, 'sha256': hashlib.sha256(body).hexdigest(), 'bytes': len(body), 'kind': KIND[rel.split('/')[0]]}
        if rel in have:
            have[rel].update(e)
        else:
            man['entries'].append(e)
        added.append(rel)
    json.dump(man, open(man_file, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print(f'добавки библиотеки: {len(added)} файлов из {old} в {new}: {", ".join(added)}')


if __name__ == '__main__':
    main()
