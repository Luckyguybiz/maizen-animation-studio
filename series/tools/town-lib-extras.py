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
"""
import hashlib
import json
import os
import shutil
import sys

KIND = {'fonts': 'font', 'poses': 'data', 'images': 'image'}


def extras(old):
    out = []
    for rel in ('poses/poses.json',):
        out.append(rel)
    for f in sorted(os.listdir(os.path.join(old, 'fonts'))):
        out.append(f'fonts/{f}')
    for f in sorted(os.listdir(os.path.join(old, 'images'))):
        if f.startswith('blocky_extra-'):
            out.append(f'images/{f}')
    return out


def main():
    old, new = sys.argv[1], sys.argv[2]
    man_file = os.path.join(new, 'manifest.json')
    man = json.load(open(man_file, encoding='utf-8'))
    have = {e['path']: e for e in man['entries']}
    added = []
    for rel in extras(old):
        dst = os.path.join(new, rel)
        if os.path.exists(dst) and rel != 'poses/poses.json':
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
