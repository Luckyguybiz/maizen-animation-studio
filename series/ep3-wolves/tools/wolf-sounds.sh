#!/bin/zsh
# The game's sounds this video needs and git has not (Minecraft 26.3, by the launcher's own way: the version's asset
# index from Mojang's server, each file by its SHA1), into ~/maizen-game/sounds; and the wolf's howl, which 26.3 has
# not: its whine drawn out and echoed. The sounds stay out of git (the game's files).
#   zsh series/ep3-wolves/tools/wolf-sounds.sh
set -e
D=~/maizen-game/mc; OUT=~/maizen-game/sounds
mkdir -p $D $OUT
curl -sS -f -o $D/version_manifest_v2.json https://piston-meta.mojang.com/mc/game/version_manifest_v2.json
python3 - $D $OUT <<'PY'
import json, os, subprocess, hashlib, sys
D, OUT = sys.argv[1:]
m = json.load(open(f'{D}/version_manifest_v2.json'))
v = next(x for x in m['versions'] if x['id'] == '26.3')
subprocess.run(['curl', '-sS', '-f', '-o', f'{D}/26.3.json', v['url']], check=True)
ai = json.load(open(f'{D}/26.3.json'))['assetIndex']
subprocess.run(['curl', '-sS', '-f', '-o', f'{D}/index.json', ai['url']], check=True)
assert hashlib.sha1(open(f'{D}/index.json', 'rb').read()).hexdigest() == ai['sha1']
idx = json.load(open(f'{D}/index.json'))['objects']
names = ['mob/chicken/say1', 'mob/chicken/hurt1', 'ambient/weather/rain1', 'ambient/weather/thunder1', 'ambient/weather/thunder2', 'liquid/splash', 'liquid/swim1', 'liquid/water',
         'minecart/base', 'block/iron_door/close1', 'block/iron_door/open1', 'fire/fire', 'random/wood_click', 'random/eat1', 'random/eat2', 'random/break', 'dig/grass1',
         'mob/villager/hit1', 'mob/villager/no1', 'mob/wolf/shake']
for var in ('classic', 'big', 'sad'):
    names += [f'mob/wolf/{var}/{n}' for n in ('bark1', 'bark2', 'bark3', 'growl1', 'growl2', 'growl3', 'whine', 'panting')]
names += [f'mob/wolf/baby/{n}' for n in ('ambient1', 'ambient2', 'ambient3', 'angry1', 'angry2', 'whine1', 'whine2', 'pant1')]
for name in names:
    o = idx.get(f'minecraft/sounds/{name}.ogg')
    if not o: print('нет в 26.3:', name); continue
    h, out = o['hash'], f'{OUT}/{name}.ogg'
    os.makedirs(os.path.dirname(out), exist_ok=True)
    if not os.path.exists(out) or hashlib.sha1(open(out, 'rb').read()).hexdigest() != h:
        subprocess.run(['curl', '-sS', '-f', '-o', out, f'https://resources.download.minecraft.net/{h[:2]}/{h}'], check=True)
    assert hashlib.sha1(open(out, 'rb').read()).hexdigest() == h, name
print('звуки игры на месте')
PY
for var in classic big sad; do for k in 1 2; do
  ffmpeg -hide_banner -loglevel error -y -i $OUT/mob/wolf/$var/whine.ogg -af "atempo=0.5,atempo=0.8,asetrate=44100*0.92,aresample=44100,aecho=0.8:0.6:120|260:0.35|0.2,afade=t=out:st=1.8:d=0.6,volume=1.4" -c:a libvorbis -q:a 5 $OUT/mob/wolf/$var/howl$k.ogg
done; done
echo "вой сделан"
# the catalog of these sounds for the plans (render-blocky takes a sound from a catalog of the library, the game's sound
# folder of the plan or the voice takes)
python3 - $OUT <<'PY'
import json, os, sys, hashlib
OUT = sys.argv[1]
assets = []
for root, _, files in os.walk(OUT):
    for f in sorted(files):
        if f.endswith('.ogg'):
            p = os.path.join(root, f)
            assets.append({'id': os.path.relpath(p, OUT)[:-4], 'path': p, 'title': os.path.relpath(p, OUT), 'author': 'Mojang (Minecraft 26.3)', 'source': 'the game\'s asset index (resources.download.minecraft.net)', 'sha256': hashlib.sha256(open(p, 'rb').read()).hexdigest()})
json.dump({'author': 'Mojang', 'licence': 'the game\'s own sounds, from the user\'s copy of the game', 'assets': assets}, open(os.path.join(OUT, 'catalog.json'), 'w'), indent=1)
print('каталог звуков:', len(assets))
PY
