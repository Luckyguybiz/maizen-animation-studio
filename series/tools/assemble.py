"""Episode 1 from its scenes to the master: the order of series/episode1/episode.json, the voices put into the three
hand-made scenes, a music bed by the mood of each scene (note block tracks of noteblock-music.py), every scene drawn by
the engine through the studio's GPU queue, the scenes joined, the loudness of the film to -14 LUFS, and a 4K master.

    python series/tools/assemble.py plans          (write the render plans: voices, music, size)
    python series/tools/assemble.py render [s01,s02] [--size 1920x1080]
    python series/tools/assemble.py join            (the film, chapters for the description)
    python series/tools/assemble.py master          (4K, -14 LUFS)
"""
import hashlib
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SERIES = os.path.dirname(HERE)
ROOT = os.path.dirname(SERIES)
ENGINE = os.path.join(ROOT, 'sancho-engine')
EP = os.path.join(SERIES, 'episode1')
WORK = os.path.join(EP, 'render')
LIB = os.path.join(SERIES, 'tests', 'town', 'lib')
SND = os.path.join(SERIES, 'sounds').replace('\\', '/')
# the folder of the voice takes: E:/ai-voice/work on the Windows PC; on another machine the folder copied there, named by
# STUDIO_VOICE_DIR (the variable the studio reads too: studio/lib/common.mjs, VOICE_WORK)
VOICE_ROOT = (os.environ.get('STUDIO_VOICE_DIR') or 'E:/ai-voice/work').replace('\\', '/').rstrip('/')
TAKES = f'{VOICE_ROOT}/ep1/takes'
FIT = f'{VOICE_ROOT}/ep1/fit'
MUSIC_GAIN = -21

MOOD = {
    's00': 'tension', 's01': 'night', 's02': 'playful', 's03': 'playful', 's04': 'playful', 's05': 'playful', 's06': 'tension', 's07': 'action',
    's08': 'action', 's08b': 'action', 's09': 'tension', 's10': 'sad', 'old:scene1': 'playful', 'old:scene2': 'night',
    'old:scene3': 'tension', 's13b': 'night', 's27b': 'wedding', 's31c': 'action', 's35b': 'finale', 's14': 'sad', 's15': 'tension', 's16': 'playful', 's17': 'playful', 's17b': 'playful',
    's17c': 'playful', 's18': 'sad', 's19': 'tension', 's20': 'tension', 's21': 'action', 's21b': 'action', 's22': 'playful',
    's23': 'playful', 's24': 'playful', 's25': 'finale', 's26': 'wedding', 's26b': 'wedding', 's27': 'tension', 's28': 'wedding',
    's29': 'action', 's30': 'action', 's31': 'action', 's31b': 'action', 's32': 'action', 's33': 'tension', 's34': 'sad',
    's35': 'finale', 's36': 'finale', 's36b': 'playful', 's37': 'finale', 's38': 'tension',
    's10b': 'night', 's16b': 'playful', 's21c': 'action', 's25b': 'playful', 's28b': 'wedding', 's36c': 'finale',
}
TRACK = 100.0


def load(p, d=None):
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else d


def plan_of(item):
    if item.startswith('old:'):
        return os.path.join(SERIES, 'scenes', item[4:], 'plan.json')
    return os.path.join(EP, 'scenes', item, 'plan.json')


def fit(src, room, key):
    """a take of a hand-made scene into the room its line has: sped up (pitch kept) up to 1.25 times"""
    import soundfile as sf
    info = sf.info(src)
    sec = info.frames / info.samplerate
    speed = min(1.25, max(1.0, sec / max(room, 0.4)))
    os.makedirs(FIT, exist_ok=True)
    dst = f'{FIT}/{key}.wav'
    flt = f'atempo={speed:.3f},' if speed > 1.001 else ''
    subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', src, '-af', f'{flt}aresample=48000', '-ac', '1', dst], check=True)
    return dst, sec / speed


def voice_old(plan, scene):
    takes = load(os.path.join(EP, 'voice', 'takes.json'), {})
    voice = {'JJ': 'jj', 'JJP': 'jj', 'MIK': 'mikey', 'MIKS': 'mikey', 'MIKC': 'mikey', 'SIS': 'sister'}
    lines = plan.get('lines', [])
    total = sum(s['dur'] for s in plan['shots'])
    starts = sorted(l['t'] for l in lines)
    for l in lines:
        key = 'el-' + hashlib.sha1((voice[l['who']] + '|' + l['text']).encode()).hexdigest()[:16]
        tk = takes.get(key)
        if not tk:
            continue
        later = [t for t in starts if t > l['t'] + 1e-6]
        room = (later[0] if later else total) - l['t'] - 0.08
        f, sec = fit(tk['file'], room, key)
        l['voice'] = f
        l['dur'] = round(sec, 3)
    return plan


def plans(size):
    order = load(os.path.join(EP, 'episode.json'))['order']
    os.makedirs(WORK, exist_ok=True)
    w, h = map(int, size.split('x'))
    pos = {}
    for item in order:
        plan = load(plan_of(item))
        if item.startswith('old:'):
            plan = voice_old(plan, item[4:])
        dur = sum(s['dur'] for s in plan['shots'])
        mood = MOOD.get(item, 'playful')
        start = pos.get(mood, 0.0)
        if start + dur > TRACK - 2:
            start = 0.0
        pos[mood] = start + dur
        audio = plan.setdefault('audio', {})
        audio['music'] = [{'t': 0, 'file': f'{SND}/music/{mood}.ogg', 'gain': MUSIC_GAIN, 'from': round(start, 2)}]
        src = audio.setdefault('sources', {})
        src['game'] = SND
        src['voice'] = f'{VOICE_ROOT}/ep1'
        plan['width'], plan['height'] = w, h
        name = item.replace('old:', '')
        json.dump(plan, open(os.path.join(WORK, f'{name}.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
        print(f'{name}: {dur:.1f} s, музыка {mood} с {start:.0f} с')


def render(only):
    order = load(os.path.join(EP, 'episode.json'))['order']
    for item in order:
        name = item.replace('old:', '')
        if only and name not in only:
            continue
        plan = os.path.join(WORK, f'{name}.json')
        out = os.path.join(WORK, f'{name}.mp4')
        cmd = ['node', os.path.join(ROOT, 'studio', 'bin', 'gpu.mjs'), 'run', '--session', 'Minecraft Maizen видео генератор',
               '--label', f'рендер эпизода 1: {name}', '--stage', 'render', '--scene', name, '--need-vram', '2', '--',
               'node', 'packages/backends/own/tools/render-blocky.ts', plan, out, '--lib', LIB]
        print('рендер', name, flush=True)
        r = subprocess.run(cmd, cwd=ENGINE, capture_output=True, text=True, encoding='utf-8', errors='replace')
        open(os.path.join(WORK, f'{name}.log'), 'w', encoding='utf-8').write(r.stdout + r.stderr)
        print('  ', 'готово' if r.returncode == 0 and os.path.exists(out) else f'ОШИБКА {r.returncode}', flush=True)


def join():
    order = load(os.path.join(EP, 'episode.json'))['order']
    titles = {}
    for f in os.listdir(os.path.join(EP, 'script')):
        for line in open(os.path.join(EP, 'script', f), encoding='utf-8'):
            if line.startswith('==='):
                parts = [x.strip() for x in line[3:].split('|')]
                titles[parts[0]] = parts[1]
    CHAPTERS = {'s00': 'What Happened?!', 's01': 'The Book of Love Spells', 's02': 'A Letter from a Bat', 's05': 'The Whole Town Knows',
                's06': 'The Ring', 's07': 'Love Spell Missed!', 's08b': 'Peekaboo Chase', 's10': 'Alone at Sunset',
                'old:scene1': 'Bodyguard Mikey', 'old:scene2': 'The Night Guard', 'old:scene3': 'Mikey Is Charmed',
                's16': 'The Cake Trap', 's17b': 'Plan B and Plan C', 's18': 'A Villager Helps', 's19': 'Into the Pink House',
                's20': 'The Cure', 's22': 'Collecting the Ingredients', 's25': 'Brewing the Potion', 's26': 'The Wedding',
                's29': 'The Potion Throw', 's31': 'Battle at the Fountain', 's32': 'Cake in the Face', 's34': 'The Real Sister',
                's36': 'The Party', 's37': 'Sunset', 's38': 'One More Letter...'}
    lst, t, chapters = [], 0.0, []
    for item in order:
        name = item.replace('old:', '')
        mp4 = os.path.join(WORK, f'{name}.mp4')
        if not os.path.exists(mp4):
            print('нет', mp4)
            continue
        if item in CHAPTERS:
            chapters.append(f'{int(t // 60)}:{int(t % 60):02d} {CHAPTERS[item]}')
        lst.append(f"file '{mp4}'")
        d = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', mp4], capture_output=True, text=True).stdout)
        t += d
    os.makedirs(os.path.join(EP, 'master'), exist_ok=True)
    open(os.path.join(WORK, 'list.txt'), 'w', encoding='utf-8').write('\n'.join(lst))
    out = os.path.join(EP, 'master', 'episode1-joined.mp4')
    subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', os.path.join(WORK, 'list.txt'), '-c', 'copy', out], check=True)
    if chapters and not chapters[0].startswith('0:00'):
        chapters.insert(0, '0:00 Intro')
    open(os.path.join(EP, 'publish', 'chapters.txt'), 'w', encoding='utf-8').write('\n'.join(chapters) + '\n')
    desc = os.path.join(EP, 'publish', 'description.md')
    d = open(desc, encoding='utf-8').read()
    if '{CHAPTERS}' in d:
        open(desc, 'w', encoding='utf-8').write(d.replace('{CHAPTERS}', 'Chapters:\n' + '\n'.join(chapters)))
    print(f'фильм: {t / 60:.1f} мин -> {out}')


def master():
    src = os.path.join(EP, 'master', 'episode1-joined.mp4')
    out = os.path.join(EP, 'master', 'episode1-4k.mp4')
    # the loudness measured first, then applied in one pass with the picture scaled to 4K (lanczos, a light sharpening)
    m = subprocess.run(['ffmpeg', '-hide_banner', '-i', src, '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'], capture_output=True, text=True, encoding='utf-8', errors='replace').stderr
    j = json.loads(m[m.rindex('{'):m.rindex('}') + 1])
    ln = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}"
          f":measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true,aresample=48000")
    subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-stats', '-y', '-i', src,
                    '-vf', 'scale=3840:2160:flags=lanczos,unsharp=5:5:0.45:5:5:0.0,format=yuv420p',
                    '-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-profile:v', 'high', '-level', '5.2',
                    '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709',
                    '-af', ln, '-c:a', 'aac', '-b:a', '320k', '-movflags', '+faststart', out], check=True)
    print('мастер:', out)


if __name__ == '__main__':
    a = sys.argv[1:]
    size = a[a.index('--size') + 1] if '--size' in a else '1920x1080'
    if a[0] == 'plans':
        plans(size)
    elif a[0] == 'render':
        render(set(a[1].split(',')) if len(a) > 1 and not a[1].startswith('--') else None)
    elif a[0] == 'join':
        join()
    elif a[0] == 'master':
        master()
