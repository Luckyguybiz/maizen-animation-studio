"""The music of the series: Kevin MacLeod (incompetech.com), CC BY 4.0 (monetisation allowed, the author and the tracks
are named in the description of every video). The owner's library of 24.11.2026: 19 tracks by mood.

    python series/tools/fetch-music.py     ->  series/sounds/music-km/<Title>.mp3 and catalog.json

catalog.json is the catalog of licensed sounds the engine asks for (audio.sources.catalogs of a plan): every asset with
its path on this computer, its title, author, licence, source address and sha256. A track already on disk is not
fetched again. film.py takes the tracks of a mood from MOODS below, one after another.
"""
import hashlib
import json
import os
import subprocess
import sys
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
DIR = os.path.join(os.path.dirname(HERE), 'sounds', 'music-km').replace('\\', '/')
BASE = 'https://incompetech.com/music/royalty-free/mp3-royaltyfree/'
AUTHOR = 'Kevin MacLeod (incompetech.com)'
LICENCE = 'Creative Commons: By Attribution 4.0 License, http://creativecommons.org/licenses/by/4.0/'
# the owner's library by mood (his list of 24.11.2026)
LIBRARY = {
    'comedy': ['Monkeys Spinning Monkeys', 'Fluffing a Duck', 'Quirky Dog', 'Fun in a Bottle', 'Merry Go'],
    'cosy': ['Carefree'],
    'sneak': ['Sneaky Snitch', 'Sneaky Adventure', 'Scheming Weasel faster', 'Marty Gots a Plan', 'Hidden Agenda'],
    'chase': ['Run Amok', 'Hyperfun', 'Pixel Peeker Polka - faster', 'Spazzmatica Polka'],
    'build': ['The Builder'],
    'sad': ['Heartbreaking'],
    'wedding': ['Canon in D Major'],
    'finale': ['Life of Riley'],
}
# the moods of the episode's scenes (assemble.py MOOD) -> the tracks that play under them, in turn
MOODS = {
    'playful': ['Monkeys Spinning Monkeys', 'Quirky Dog', 'Fluffing a Duck', 'Fun in a Bottle', 'Carefree', 'Merry Go', 'The Builder'],
    'night': ['Sneaky Snitch', 'Sneaky Adventure', 'Hidden Agenda'],
    'tension': ['Scheming Weasel faster', 'Marty Gots a Plan', 'Hidden Agenda', 'Sneaky Adventure'],
    'action': ['Run Amok', 'Hyperfun', 'Pixel Peeker Polka - faster', 'Spazzmatica Polka'],
    'sad': ['Heartbreaking'],
    'wedding': ['Canon in D Major'],
    'finale': ['Life of Riley'],
}
TITLES = sorted({t for v in LIBRARY.values() for t in v})


def path_of(title):
    return f'{DIR}/{title}.mp3'


def main():
    os.makedirs(DIR, exist_ok=True)
    assets, bad = [], []
    for t in TITLES:
        f = path_of(t)
        url = BASE + urllib.parse.quote(t) + '.mp3'
        if not (os.path.exists(f) and os.path.getsize(f) > 200_000):
            try:
                # curl: the system's own certificate store (Python's bundle on this computer is out of date)
                data = subprocess.run(['curl', '-sS', '-f', '-L', '--max-time', '180', url], capture_output=True, check=True).stdout
                if len(data) < 200_000 or data[:3] not in (b'ID3', b'\xff\xfb', b'\xff\xf3', b'\xff\xfa'):
                    raise ValueError(f'не mp3 ({len(data)} байт)')
                open(f, 'wb').write(data)
                print('скачан', t, f'{len(data) / 1e6:.1f} МБ', flush=True)
            except Exception as e:  # noqa: BLE001
                bad.append((t, str(e)[:120]))
                continue
        assets.append({'id': t, 'path': f, 'title': t, 'author': AUTHOR, 'licence': LICENCE, 'source': url,
                       'sha256': hashlib.sha256(open(f, 'rb').read()).hexdigest()})
    json.dump({'author': AUTHOR, 'licence': LICENCE, 'assets': assets}, open(f'{DIR}/catalog.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print(f'треков {len(assets)} из {len(TITLES)}')
    for b in bad:
        print('  нет:', b)
    if bad:
        sys.exit(1)


if __name__ == '__main__':
    main()
